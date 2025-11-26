"""Data models for NBA predictor."""

from dataclasses import dataclass, field


@dataclass
class TeamStats:
    """Team statistics scraped from Basketball Reference."""

    name: str
    # Core ratings
    ortg: float  # Offensive rating (points per 100 possessions)
    drtg: float  # Defensive rating (points allowed per 100 possessions)
    pace: float  # Possessions per game
    net_rating: float  # ORtg - DRtg
    # Advanced stats for SRS-based prediction
    srs: float  # Simple Rating System (accounts for SOS)
    efg_pct: float  # Effective FG% (0.540 format)
    tov_pct: float  # Turnover % (13.5 format)
    ts_pct: float  # True Shooting %
    ftr: float  # Free Throw Rate (FTA/FGA)
    opp_efg_pct: float  # Opponent eFG%
    pts_per_g: float  # Points per game
    opp_pts_per_g: float  # Opponent points per game

    @classmethod
    def from_dict(cls, data: dict) -> "TeamStats":
        """Create TeamStats from dictionary."""
        return cls(
            name=data["name"],
            ortg=float(data["ortg"]),
            drtg=float(data["drtg"]),
            pace=float(data["pace"]),
            net_rating=float(data["net_rating"]),
            srs=float(data.get("srs", 0)),
            efg_pct=float(data.get("efg_pct", 0)),
            tov_pct=float(data.get("tov_pct", 0)),
            ts_pct=float(data.get("ts_pct", 0)),
            ftr=float(data.get("ftr", 0)),
            opp_efg_pct=float(data.get("opp_efg_pct", 0)),
            pts_per_g=float(data.get("pts_per_g", 0)),
            opp_pts_per_g=float(data.get("opp_pts_per_g", 0)),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "ortg": self.ortg,
            "drtg": self.drtg,
            "pace": self.pace,
            "net_rating": self.net_rating,
            "srs": self.srs,
            "efg_pct": self.efg_pct,
            "tov_pct": self.tov_pct,
            "ts_pct": self.ts_pct,
            "ftr": self.ftr,
            "opp_efg_pct": self.opp_efg_pct,
            "pts_per_g": self.pts_per_g,
            "opp_pts_per_g": self.opp_pts_per_g,
        }


@dataclass
class PlayerStats:
    """Player statistics for injury impact calculation."""

    name: str  # Last name only
    ppg: float  # Points per game
    rank: int  # 1-5 ranking on team

    @classmethod
    def from_dict(cls, data: dict) -> "PlayerStats":
        """Create PlayerStats from dictionary."""
        return cls(
            name=data["name"],
            ppg=float(data["ppg"]),
            rank=int(data["rank"]),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "ppg": self.ppg,
            "rank": self.rank,
        }


@dataclass
class TeamProfile:
    """Team player profile with top scorers."""

    team: str
    last_scraped: str
    top_players: list[PlayerStats]

    @classmethod
    def from_dict(cls, data: dict) -> "TeamProfile":
        """Create TeamProfile from dictionary."""
        return cls(
            team=data["team"],
            last_scraped=data["last_scraped"],
            top_players=[PlayerStats.from_dict(p) for p in data["top_players"]],
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "team": self.team,
            "last_scraped": self.last_scraped,
            "top_players": [p.to_dict() for p in self.top_players],
        }


@dataclass
class Game:
    """A game to predict."""

    home: str
    away: str
    home_injuries: list[str] = field(default_factory=list)  # Last names
    away_injuries: list[str] = field(default_factory=list)  # Last names

    @classmethod
    def from_dict(cls, data: dict) -> "Game":
        """Create Game from dictionary."""
        return cls(
            home=data["home"],
            away=data["away"],
            home_injuries=data.get("home_injuries", []),
            away_injuries=data.get("away_injuries", []),
        )


@dataclass
class Prediction:
    """Prediction output for a game."""

    home_team: str
    away_team: str
    predicted_total: float
    predicted_spread: float  # Negative = home favored

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "home": self.home_team,
            "away": self.away_team,
            "predicted_total": round(self.predicted_total, 1),
            "predicted_spread": round(self.predicted_spread, 1),
        }
