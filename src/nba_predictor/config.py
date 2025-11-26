"""Configuration constants and team mappings."""

from pathlib import Path

# URLs
BASKETBALL_REFERENCE_URL = "https://www.basketball-reference.com/leagues/NBA_2026.html"

# Prediction constants
HOME_COURT_ADVANTAGE = 2.7  # points
BACK_TO_BACK_PENALTY = 2.5  # points penalty for teams on back-to-back

# SRS-based prediction weights
SRS_WEIGHT = 0.70
MATCHUP_WEIGHT = 0.30
LEAGUE_AVG_TS = 0.580  # League average True Shooting %

# B2B impact on total points
B2B_TOTAL_REDUCTION = 1.5  # points reduction when team is fatigued

# Rate limiting
RATE_LIMIT_CALLS = 1
RATE_LIMIT_PERIOD = 5  # seconds

# Paths
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
GAMES_DIR = DATA_DIR / "games"
PROFILES_DIR = DATA_DIR / "profiles"
PREDICTIONS_DIR = DATA_DIR / "predictions"
TEAM_STATS_FILE = DATA_DIR / "team_stats.json"
METADATA_FILE = DATA_DIR / ".metadata.json"

# Team URL codes for Basketball Reference team pages
# URL pattern: https://www.basketball-reference.com/teams/{CODE}/2026.html
TEAM_URL_CODES = {
    "Atlanta Hawks": "ATL",
    "Boston Celtics": "BOS",
    "Brooklyn Nets": "BKN",
    "Charlotte Hornets": "CHA",
    "Chicago Bulls": "CHI",
    "Cleveland Cavaliers": "CLE",
    "Dallas Mavericks": "DAL",
    "Denver Nuggets": "DEN",
    "Detroit Pistons": "DET",
    "Golden State Warriors": "GSW",
    "Houston Rockets": "HOU",
    "Indiana Pacers": "IND",
    "Los Angeles Clippers": "LAC",
    "Los Angeles Lakers": "LAL",
    "Memphis Grizzlies": "MEM",
    "Miami Heat": "MIA",
    "Milwaukee Bucks": "MIL",
    "Minnesota Timberwolves": "MIN",
    "New Orleans Pelicans": "NOP",
    "New York Knicks": "NYK",
    "Oklahoma City Thunder": "OKC",
    "Orlando Magic": "ORL",
    "Philadelphia 76ers": "PHI",
    "Phoenix Suns": "PHX",
    "Portland Trail Blazers": "POR",
    "Sacramento Kings": "SAC",
    "San Antonio Spurs": "SAS",
    "Toronto Raptors": "TOR",
    "Utah Jazz": "UTA",
    "Washington Wizards": "WAS",
}

# NBA team name variations -> canonical name
# Basketball Reference uses full city + team name
TEAM_NAME_MAP = {
    # Atlanta Hawks
    "atlanta hawks": "Atlanta Hawks",
    "hawks": "Atlanta Hawks",
    "atl": "Atlanta Hawks",
    # Boston Celtics
    "boston celtics": "Boston Celtics",
    "celtics": "Boston Celtics",
    "bos": "Boston Celtics",
    # Brooklyn Nets
    "brooklyn nets": "Brooklyn Nets",
    "nets": "Brooklyn Nets",
    "bkn": "Brooklyn Nets",
    # Charlotte Hornets
    "charlotte hornets": "Charlotte Hornets",
    "hornets": "Charlotte Hornets",
    "cha": "Charlotte Hornets",
    # Chicago Bulls
    "chicago bulls": "Chicago Bulls",
    "bulls": "Chicago Bulls",
    "chi": "Chicago Bulls",
    # Cleveland Cavaliers
    "cleveland cavaliers": "Cleveland Cavaliers",
    "cavaliers": "Cleveland Cavaliers",
    "cavs": "Cleveland Cavaliers",
    "cle": "Cleveland Cavaliers",
    # Dallas Mavericks
    "dallas mavericks": "Dallas Mavericks",
    "mavericks": "Dallas Mavericks",
    "mavs": "Dallas Mavericks",
    "dal": "Dallas Mavericks",
    # Denver Nuggets
    "denver nuggets": "Denver Nuggets",
    "nuggets": "Denver Nuggets",
    "den": "Denver Nuggets",
    # Detroit Pistons
    "detroit pistons": "Detroit Pistons",
    "pistons": "Detroit Pistons",
    "det": "Detroit Pistons",
    # Golden State Warriors
    "golden state warriors": "Golden State Warriors",
    "warriors": "Golden State Warriors",
    "gsw": "Golden State Warriors",
    # Houston Rockets
    "houston rockets": "Houston Rockets",
    "rockets": "Houston Rockets",
    "hou": "Houston Rockets",
    # Indiana Pacers
    "indiana pacers": "Indiana Pacers",
    "pacers": "Indiana Pacers",
    "ind": "Indiana Pacers",
    # LA Clippers
    "los angeles clippers": "Los Angeles Clippers",
    "la clippers": "Los Angeles Clippers",
    "clippers": "Los Angeles Clippers",
    "lac": "Los Angeles Clippers",
    # LA Lakers
    "los angeles lakers": "Los Angeles Lakers",
    "la lakers": "Los Angeles Lakers",
    "lakers": "Los Angeles Lakers",
    "lal": "Los Angeles Lakers",
    # Memphis Grizzlies
    "memphis grizzlies": "Memphis Grizzlies",
    "grizzlies": "Memphis Grizzlies",
    "mem": "Memphis Grizzlies",
    # Miami Heat
    "miami heat": "Miami Heat",
    "heat": "Miami Heat",
    "mia": "Miami Heat",
    # Milwaukee Bucks
    "milwaukee bucks": "Milwaukee Bucks",
    "bucks": "Milwaukee Bucks",
    "mil": "Milwaukee Bucks",
    # Minnesota Timberwolves
    "minnesota timberwolves": "Minnesota Timberwolves",
    "timberwolves": "Minnesota Timberwolves",
    "wolves": "Minnesota Timberwolves",
    "min": "Minnesota Timberwolves",
    # New Orleans Pelicans
    "new orleans pelicans": "New Orleans Pelicans",
    "pelicans": "New Orleans Pelicans",
    "nop": "New Orleans Pelicans",
    # New York Knicks
    "new york knicks": "New York Knicks",
    "knicks": "New York Knicks",
    "nyk": "New York Knicks",
    # Oklahoma City Thunder
    "oklahoma city thunder": "Oklahoma City Thunder",
    "thunder": "Oklahoma City Thunder",
    "okc": "Oklahoma City Thunder",
    # Orlando Magic
    "orlando magic": "Orlando Magic",
    "magic": "Orlando Magic",
    "orl": "Orlando Magic",
    # Philadelphia 76ers
    "philadelphia 76ers": "Philadelphia 76ers",
    "76ers": "Philadelphia 76ers",
    "sixers": "Philadelphia 76ers",
    "phi": "Philadelphia 76ers",
    # Phoenix Suns
    "phoenix suns": "Phoenix Suns",
    "suns": "Phoenix Suns",
    "phx": "Phoenix Suns",
    # Portland Trail Blazers
    "portland trail blazers": "Portland Trail Blazers",
    "trail blazers": "Portland Trail Blazers",
    "blazers": "Portland Trail Blazers",
    "por": "Portland Trail Blazers",
    # Sacramento Kings
    "sacramento kings": "Sacramento Kings",
    "kings": "Sacramento Kings",
    "sac": "Sacramento Kings",
    # San Antonio Spurs
    "san antonio spurs": "San Antonio Spurs",
    "spurs": "San Antonio Spurs",
    "sas": "San Antonio Spurs",
    # Toronto Raptors
    "toronto raptors": "Toronto Raptors",
    "raptors": "Toronto Raptors",
    "tor": "Toronto Raptors",
    # Utah Jazz
    "utah jazz": "Utah Jazz",
    "jazz": "Utah Jazz",
    "uta": "Utah Jazz",
    # Washington Wizards
    "washington wizards": "Washington Wizards",
    "wizards": "Washington Wizards",
    "was": "Washington Wizards",
}


def normalize_team_name(name: str) -> str:
    """Convert any team name variation to canonical form."""
    normalized = name.strip().lower()
    if normalized in TEAM_NAME_MAP:
        return TEAM_NAME_MAP[normalized]
    # If not found, try to find partial match
    for key, canonical in TEAM_NAME_MAP.items():
        if normalized in key or key in normalized:
            return canonical
    raise ValueError(f"Unknown team: {name}")
