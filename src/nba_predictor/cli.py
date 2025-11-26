"""CLI entry point for NBA predictor."""

import json
import sys
from datetime import date
from pathlib import Path

import click

from .config import normalize_team_name, PROJECT_ROOT
from .models import Game
from .predictor import NBAPredictor
from .scraper import TeamStatsScraper
from .team_profiles import TeamProfileScraper, is_back_to_back

PREDICTIONS_DIR = PROJECT_ROOT / "predictions"


@click.command()
@click.argument("games_file", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--force-scrape",
    is_flag=True,
    help="Force refresh stats from Basketball Reference",
)
def main(games_file: Path, force_scrape: bool):
    """Generate NBA predictions for games in GAMES_FILE.

    GAMES_FILE should be a JSON file with format:
    {
      "date": "2025-11-25",
      "games": [
        {"home": "Lakers", "away": "Celtics"}
      ]
    }
    """
    # Load games from file
    with open(games_file) as f:
        data = json.load(f)

    game_date = data.get("date", date.today().isoformat())
    games = [Game.from_dict(g) for g in data.get("games", [])]

    if not games:
        click.echo("No games found in input file.", err=True)
        sys.exit(1)

    # Get team stats (will auto-scrape if stale)
    scraper = TeamStatsScraper()
    try:
        stats = scraper.get_stats(force_scrape=force_scrape)
    except Exception as e:
        click.echo(f"Error fetching stats: {e}", err=True)
        sys.exit(1)

    # Generate predictions
    predictor = NBAPredictor()
    profile_scraper = TeamProfileScraper()
    predictions = []
    errors = []

    for game in games:
        try:
            home_name = normalize_team_name(game.home)
            away_name = normalize_team_name(game.away)

            if home_name not in stats:
                errors.append(f"No stats found for home team: {game.home}")
                continue
            if away_name not in stats:
                errors.append(f"No stats found for away team: {game.away}")
                continue

            # Fetch team profiles if there are injuries
            home_profile = None
            away_profile = None

            if game.home_injuries:
                try:
                    home_profile = profile_scraper.get_profile(home_name)
                except Exception as e:
                    errors.append(f"Could not fetch profile for {home_name}: {e}")

            if game.away_injuries:
                try:
                    away_profile = profile_scraper.get_profile(away_name)
                except Exception as e:
                    errors.append(f"Could not fetch profile for {away_name}: {e}")

            # Check back-to-back status for both teams
            home_is_b2b = is_back_to_back(home_name, game_date)
            away_is_b2b = is_back_to_back(away_name, game_date)

            if home_is_b2b:
                click.echo(f"  {home_name} is on a back-to-back", err=True)
            if away_is_b2b:
                click.echo(f"  {away_name} is on a back-to-back", err=True)

            prediction = predictor.predict(
                stats[home_name],
                stats[away_name],
                home_profile=home_profile,
                away_profile=away_profile,
                home_injuries=game.home_injuries,
                away_injuries=game.away_injuries,
                home_is_b2b=home_is_b2b,
                away_is_b2b=away_is_b2b,
            )
            predictions.append(prediction.to_dict())

        except ValueError as e:
            errors.append(str(e))

    # Print errors to stderr
    for error in errors:
        click.echo(f"Warning: {error}", err=True)

    # Output predictions as JSON
    output = {
        "date": game_date,
        "predictions": predictions,
        "stats_last_updated": scraper.metadata.load().get("last_scraped", "unknown"),
    }

    # Save to predictions folder
    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    output_file = PREDICTIONS_DIR / f"{game_date}.json"
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2)

    click.echo(json.dumps(output, indent=2))
    click.echo(f"\nSaved to: {output_file}", err=True)


if __name__ == "__main__":
    main()
