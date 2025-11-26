"""NBA game prediction calculations using SRS + efficiency metrics."""

from .config import (
    HOME_COURT_ADVANTAGE,
    BACK_TO_BACK_PENALTY,
    SRS_WEIGHT,
    MATCHUP_WEIGHT,
    LEAGUE_AVG_TS,
    B2B_TOTAL_REDUCTION,
)
from .models import TeamStats, TeamProfile, PlayerStats, Prediction

# Injury impact on spread: rank -> points adjustment
INJURY_PENALTIES = {1: 5, 2: 4, 3: 3, 4: 2, 5: 1}


class NBAPredictor:
    """Calculates predictions for NBA games using SRS + efficiency metrics."""

    def predict(
        self,
        home: TeamStats,
        away: TeamStats,
        home_profile: TeamProfile | None = None,
        away_profile: TeamProfile | None = None,
        home_injuries: list[str] | None = None,
        away_injuries: list[str] | None = None,
        home_is_b2b: bool = False,
        away_is_b2b: bool = False,
    ) -> Prediction:
        """Generate full prediction for a game.

        Args:
            home: Home team stats
            away: Away team stats
            home_profile: Home team player profile (for injury adjustments)
            away_profile: Away team player profile (for injury adjustments)
            home_injuries: List of injured home player last names
            away_injuries: List of injured away player last names
            home_is_b2b: True if home team is on a back-to-back
            away_is_b2b: True if away team is on a back-to-back

        Returns:
            Prediction with total and spread
        """
        predicted_total = self.predict_total(home, away, home_is_b2b, away_is_b2b)
        predicted_spread = self.predict_spread(home, away)

        # Apply injury adjustments to spread
        if home_profile and home_injuries:
            home_adj = self.calculate_injury_adjustment(
                home_injuries, home_profile.top_players
            )
            predicted_spread += home_adj  # Home injury = less favorable to home

        if away_profile and away_injuries:
            away_adj = self.calculate_injury_adjustment(
                away_injuries, away_profile.top_players
            )
            predicted_spread -= away_adj  # Away injury = more favorable to home

        # Apply back-to-back fatigue adjustments to spread
        if home_is_b2b and not away_is_b2b:
            predicted_spread += BACK_TO_BACK_PENALTY
        elif away_is_b2b and not home_is_b2b:
            predicted_spread -= BACK_TO_BACK_PENALTY

        return Prediction(
            home_team=home.name,
            away_team=away.name,
            predicted_total=predicted_total,
            predicted_spread=predicted_spread,
        )

    def calculate_injury_adjustment(
        self, injuries: list[str], top_players: list[PlayerStats]
    ) -> float:
        """Calculate total spread adjustment for injured players.

        Args:
            injuries: List of injured player names (F. LastName format)
            top_players: Top 5 players by PPG for the team

        Returns:
            Total adjustment (positive value)
        """
        adjustment = 0.0
        injury_names = [name.lower() for name in injuries]

        for player in top_players:
            if player.name.lower() in injury_names:
                adjustment += INJURY_PENALTIES.get(player.rank, 0)

        return adjustment

    def predict_total(
        self,
        home: TeamStats,
        away: TeamStats,
        home_is_b2b: bool = False,
        away_is_b2b: bool = False,
    ) -> float:
        """Estimate total points using TS%-adjusted base scoring.

        Formula:
            base_home = (home.pts_per_g + away.opp_pts_per_g) / 2
            base_away = (away.pts_per_g + home.opp_pts_per_g) / 2
            ts_modifier = ((home.ts + away.ts) / 2) / LEAGUE_AVG_TS
            total = (base_home + base_away) * ts_modifier

        B2B fatigue reduces total by 1.5 points per fatigued team.
        """
        # Use scoring averages if available, otherwise fall back to pace-based
        if home.pts_per_g > 0 and away.pts_per_g > 0:
            base_home = (home.pts_per_g + away.opp_pts_per_g) / 2
            base_away = (away.pts_per_g + home.opp_pts_per_g) / 2
            base_total = base_home + base_away

            # Apply TS% modifier if available
            if home.ts_pct > 0 and away.ts_pct > 0:
                avg_ts = (home.ts_pct + away.ts_pct) / 2
                ts_modifier = avg_ts / LEAGUE_AVG_TS
                total = base_total * ts_modifier
            else:
                total = base_total
        else:
            # Fallback to pace-based calculation
            avg_pace = (home.pace + away.pace) / 2

            def expected_points(off_rtg: float, opp_drtg: float) -> float:
                eff = 0.6 * off_rtg + 0.4 * opp_drtg
                return eff * avg_pace / 100.0

            home_expected = expected_points(home.ortg, away.drtg)
            away_expected = expected_points(away.ortg, home.drtg)
            total = home_expected + away_expected

        # Apply B2B fatigue reduction to total
        if home_is_b2b:
            total -= B2B_TOTAL_REDUCTION
        if away_is_b2b:
            total -= B2B_TOTAL_REDUCTION

        return total

    def predict_spread(self, home: TeamStats, away: TeamStats) -> float:
        """Calculate spread using SRS + efficiency matchup.

        Formula:
            SRS_diff = home.srs - away.srs
            eFG_diff = (home.efg - away.efg) * 100
            TOV_diff = away.tov - home.tov  (lower TOV% is better)

            matchup_score = (eFG_diff * 0.5) + (TOV_diff * 0.3)
            combined = (SRS_diff * SRS_WEIGHT) + (matchup_score * MATCHUP_WEIGHT)

            spread = -(combined + HOME_COURT_ADVANTAGE)

        Falls back to net rating if SRS not available.

        Returns:
            Negative value means home team is favored (e.g., -3.5)
        """
        # Use SRS-based calculation if available
        if home.srs != 0 or away.srs != 0:
            srs_diff = home.srs - away.srs

            # Calculate matchup score from efficiency stats
            matchup_score = 0.0
            if home.efg_pct > 0 and away.efg_pct > 0:
                efg_diff = (home.efg_pct - away.efg_pct) * 100
                matchup_score += efg_diff * 0.5

            if home.tov_pct > 0 and away.tov_pct > 0:
                tov_diff = away.tov_pct - home.tov_pct  # Lower is better
                matchup_score += tov_diff * 0.3

            combined = (srs_diff * SRS_WEIGHT) + (matchup_score * MATCHUP_WEIGHT)
            return -(combined + HOME_COURT_ADVANTAGE)
        else:
            # Fallback to net rating
            net_diff = home.net_rating - away.net_rating
            return -(net_diff / 2 + HOME_COURT_ADVANTAGE)
