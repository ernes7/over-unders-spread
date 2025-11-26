# NBA Over/Under & Spread Predictor

A lean Python CLI for predicting NBA game totals (O/U) and spreads using efficiency metrics from Basketball Reference.

## Installation

```bash
poetry install
poetry run playwright install chromium
```

## Usage

```bash
# Create a games JSON file
cat > games/today.json << 'EOF'
{
  "date": "2025-11-25",
  "games": [
    {"home": "Lakers", "away": "Celtics"},
    {"home": "Warriors", "away": "Nuggets"}
  ]
}
EOF

# Run predictions
poetry run nba-predict games/today.json

# Force refresh stats
poetry run nba-predict games/today.json --force-scrape
```

## Output

```json
{
  "date": "2025-11-25",
  "predictions": [
    {
      "home": "Los Angeles Lakers",
      "away": "Boston Celtics",
      "predicted_total": 202.5,
      "predicted_spread": -1.5
    }
  ],
  "stats_last_updated": "2025-11-25"
}
```

## How It Works

**Stats Used:**
- Offensive Rating (ORtg): Points per 100 possessions
- Defensive Rating (DRtg): Points allowed per 100 possessions
- Pace: Possessions per game
- Net Rating: ORtg - DRtg

**Formulas:**

*Total Points:*
```
avg_pace = (home_pace + away_pace) / 2
home_pts = (home_ortg / away_drtg) × avg_pace
away_pts = (away_ortg / home_drtg) × avg_pace
total = home_pts + away_pts
```

*Spread:*
```
spread = -(net_diff / 2 + 2.5)  # 2.5 = home court advantage
```
