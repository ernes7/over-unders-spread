"""NBA game prediction calculations."""

from .config import HOME_COURT_ADVANTAGE, BACK_TO_BACK_PENALTY
from .models import TeamStats, TeamProfile, PlayerStats, Prediction

# Injury impact on spread: rank -> points adjustment
INJURY_PENALTIES = {1: 5, 2: 4, 3: 3, 4: 2, 5: 1}


class NBAPredictor:
    """Calculates predictions for NBA games."""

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
        predicted_total = self.predict_total(home, away)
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

        # Apply back-to-back fatigue adjustments
        # Only apply if one team is on B2B and the other isn't
        if home_is_b2b and not away_is_b2b:
            predicted_spread += BACK_TO_BACK_PENALTY  # Home fatigued = less favorable
        elif away_is_b2b and not home_is_b2b:
            predicted_spread -= BACK_TO_BACK_PENALTY  # Away fatigued = more favorable to home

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
            injuries: List of injured player last names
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

    def predict_total(self, home: TeamStats, away: TeamStats) -> float:
        """Estimate total points using pace and efficiency matchups.

        Weights offense (60%) heavier than defense (40%) since offense
        is more stable and predictive. Scales by pace.
        """
        avg_pace = (home.pace + away.pace) / 2

        def expected_points(off_rtg: float, opp_drtg: float) -> float:
            eff = 0.6 * off_rtg + 0.4 * opp_drtg
            return eff * avg_pace / 100.0

        home_expected = expected_points(home.ortg, away.drtg)
        away_expected = expected_points(away.ortg, home.drtg)

        return home_expected + away_expected

    def predict_spread(self, home: TeamStats, away: TeamStats) -> float:
        """Calculate spread from net rating differential.

        Formula:
            net_diff = home_net_rating - away_net_rating
            spread = -(net_diff / 2 + HOME_COURT_ADVANTAGE)

        Returns:
            Negative value means home team is favored (e.g., -3.5)
        """
        net_diff = home.net_rating - away.net_rating
        return -(net_diff / 2 + HOME_COURT_ADVANTAGE)
