"""Team profile scraper for individual player stats and schedules."""

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright, Page
from ratelimit import limits, sleep_and_retry

from .config import (
    PROFILES_DIR,
    TEAM_URL_CODES,
    RATE_LIMIT_CALLS,
    RATE_LIMIT_PERIOD,
)
from .models import TeamProfile, PlayerStats


def get_team_url(team_name: str) -> str:
    """Get Basketball Reference URL for a team's page."""
    code = TEAM_URL_CODES.get(team_name)
    if not code:
        raise ValueError(f"Unknown team: {team_name}")
    return f"https://www.basketball-reference.com/teams/{code}/2026.html"


def get_profile_path(team_name: str) -> Path:
    """Get the cache file path for a team's profile."""
    code = TEAM_URL_CODES.get(team_name)
    if not code:
        raise ValueError(f"Unknown team: {team_name}")
    return PROFILES_DIR / f"{code}.json"


class TeamProfileScraper:
    """Scrapes player stats from individual team pages."""

    def get_profile(self, team_name: str, force_scrape: bool = False) -> TeamProfile:
        """Get team profile, scraping if needed.

        Args:
            team_name: Canonical team name (e.g., "Detroit Pistons")
            force_scrape: Force refresh even if cached data exists for today

        Returns:
            TeamProfile with top 5 players by PPG
        """
        profile_path = get_profile_path(team_name)

        if not force_scrape and profile_path.exists():
            profile = self._load_cached_profile(profile_path)
            if profile.last_scraped == date.today().isoformat():
                return profile

        return self._scrape_and_save(team_name, profile_path)

    def _load_cached_profile(self, profile_path: Path) -> TeamProfile:
        """Load profile from cache."""
        with open(profile_path) as f:
            data = json.load(f)
        return TeamProfile.from_dict(data)

    def _scrape_and_save(self, team_name: str, profile_path: Path) -> TeamProfile:
        """Scrape profile and save to cache."""
        profile = self._scrape_profile(team_name)
        self._save_profile(profile, profile_path)
        return profile

    def _save_profile(self, profile: TeamProfile, profile_path: Path):
        """Save profile to JSON file."""
        PROFILES_DIR.mkdir(parents=True, exist_ok=True)
        with open(profile_path, "w") as f:
            json.dump(profile.to_dict(), f, indent=2)

    @sleep_and_retry
    @limits(calls=RATE_LIMIT_CALLS, period=RATE_LIMIT_PERIOD)
    def _scrape_profile(self, team_name: str) -> TeamProfile:
        """Scrape player stats from team page."""
        url = get_team_url(team_name)
        print(f"Scraping profile for {team_name} from {url}...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)  # Wait for JS tables to render

            # Extract player stats from the per game table (has PPG directly)
            players_data = self._extract_per_game_table(page)

            browser.close()

        if not players_data:
            raise RuntimeError(
                f"No player stats extracted for {team_name}. Check table structure."
            )

        # Sort by PPG and get top 5
        players_data.sort(key=lambda x: x["ppg"], reverse=True)
        top_5 = players_data[:5]

        # Create PlayerStats objects with ranks
        top_players = [
            PlayerStats(
                name=self._extract_short_name(p["name"]),
                ppg=round(p["ppg"], 1),
                rank=i + 1,
            )
            for i, p in enumerate(top_5)
        ]

        print(f"Found top 5 players: {[p.name for p in top_players]}")

        return TeamProfile(
            team=team_name,
            last_scraped=date.today().isoformat(),
            top_players=top_players,
        )

    def _extract_short_name(self, full_name: str) -> str:
        """Extract first initial + last name from full player name.

        Examples:
            "Franz Wagner" -> "F. Wagner"
            "LeBron James" -> "L. James"
            "Jaren Jackson Jr." -> "J. Jackson"
        """
        parts = full_name.strip().split()
        if len(parts) >= 2:
            first_initial = parts[0][0].upper()
            last = parts[-1]
            # Skip suffixes like Jr., III
            if last in ("Jr.", "Jr", "III", "II", "IV"):
                last = parts[-2] if len(parts) > 2 else parts[0]
            return f"{first_initial}. {last}"
        return full_name

    def _extract_per_game_table(self, page: Page) -> list[dict]:
        """Extract player stats from the per game table."""
        try:
            # The per game table has id="per_game_stats" on team pages
            return page.evaluate(
                """
                () => {
                    // Use per_game_stats table for PPG
                    let table = document.getElementById('per_game_stats');

                    // If not found, look in HTML comments (BR hides some tables)
                    if (!table) {
                        const comments = [];
                        const walker = document.createTreeWalker(
                            document.body, NodeFilter.SHOW_COMMENT, null, false
                        );
                        while (walker.nextNode()) {
                            comments.push(walker.currentNode.textContent);
                        }

                        for (const comment of comments) {
                            if (comment.includes('id="per_game_stats"')) {
                                const div = document.createElement('div');
                                div.innerHTML = comment;
                                table = div.querySelector('table');
                                break;
                            }
                        }
                    }

                    if (!table) return [];

                    const players = [];
                    const rows = table.querySelectorAll('tbody tr');

                    for (const row of rows) {
                        // Skip header rows and partial rows
                        if (row.classList.contains('thead') ||
                            row.classList.contains('partial_table')) continue;

                        // Player name is in data-stat="name_display"
                        const nameCell = row.querySelector('[data-stat="name_display"]');
                        const gamesCell = row.querySelector('[data-stat="games"]');
                        const ppgCell = row.querySelector('[data-stat="pts_per_g"]');

                        if (!nameCell || !gamesCell || !ppgCell) continue;

                        const name = nameCell.textContent.trim();
                        const games = parseFloat(gamesCell.textContent) || 0;
                        const ppg = parseFloat(ppgCell.textContent) || 0;

                        // Skip players with 0 games or "Team Totals"
                        if (games === 0 || name.includes('Team')) continue;

                        players.push({ name, ppg, games });
                    }

                    return players;
                }
                """
            )
        except Exception as e:
            print(f"Error extracting per game table: {e}")
            return []


def get_schedule_url(team_name: str) -> str:
    """Get Basketball Reference URL for a team's game log."""
    code = TEAM_URL_CODES.get(team_name)
    if not code:
        raise ValueError(f"Unknown team: {team_name}")
    return f"https://www.basketball-reference.com/teams/{code}/2026_games.html"


def get_schedule_path(team_name: str) -> Path:
    """Get the cache file path for a team's schedule."""
    code = TEAM_URL_CODES.get(team_name)
    if not code:
        raise ValueError(f"Unknown team: {team_name}")
    return PROFILES_DIR / f"{code}_schedule.json"


class ScheduleScraper:
    """Scrapes team game schedules for back-to-back detection."""

    def get_schedule(self, team_name: str, force_scrape: bool = False) -> list[str]:
        """Get team's game dates, scraping if needed.

        Args:
            team_name: Canonical team name
            force_scrape: Force refresh even if cached

        Returns:
            List of game dates in YYYY-MM-DD format
        """
        schedule_path = get_schedule_path(team_name)

        if not force_scrape and schedule_path.exists():
            cached = self._load_cached_schedule(schedule_path)
            if cached.get("last_scraped") == date.today().isoformat():
                return cached.get("game_dates", [])

        return self._scrape_and_save(team_name, schedule_path)

    def _load_cached_schedule(self, schedule_path: Path) -> dict:
        """Load schedule from cache."""
        with open(schedule_path) as f:
            return json.load(f)

    def _scrape_and_save(self, team_name: str, schedule_path: Path) -> list[str]:
        """Scrape schedule and save to cache."""
        game_dates = self._scrape_schedule(team_name)
        self._save_schedule(team_name, game_dates, schedule_path)
        return game_dates

    def _save_schedule(self, team_name: str, game_dates: list[str], schedule_path: Path):
        """Save schedule to JSON file."""
        PROFILES_DIR.mkdir(parents=True, exist_ok=True)
        data = {
            "team": team_name,
            "last_scraped": date.today().isoformat(),
            "game_dates": game_dates,
        }
        with open(schedule_path, "w") as f:
            json.dump(data, f, indent=2)

    @sleep_and_retry
    @limits(calls=RATE_LIMIT_CALLS, period=RATE_LIMIT_PERIOD)
    def _scrape_schedule(self, team_name: str) -> list[str]:
        """Scrape game dates from team's game log page."""
        url = get_schedule_url(team_name)
        print(f"Scraping schedule for {team_name} from {url}...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)

            game_dates = self._extract_game_dates(page)

            browser.close()

        print(f"Found {len(game_dates)} games played for {team_name}")
        return game_dates

    def _extract_game_dates(self, page: Page) -> list[str]:
        """Extract game dates from the games table."""
        try:
            return page.evaluate(
                """
                () => {
                    const table = document.getElementById('games');
                    if (!table) return [];

                    const dates = [];
                    const rows = table.querySelectorAll('tbody tr');

                    for (const row of rows) {
                        // Skip header rows
                        if (row.classList.contains('thead')) continue;

                        const dateCell = row.querySelector('[data-stat="date_game"]');
                        const resultCell = row.querySelector('[data-stat="game_result"]');

                        // Only include played games (have a result)
                        if (!dateCell || !resultCell) continue;
                        const result = resultCell.textContent.trim();
                        if (!result || result === '') continue;

                        const dateStr = dateCell.textContent.trim();
                        // Parse "Wed, Oct 22, 2025" format
                        dates.push(dateStr);
                    }

                    return dates;
                }
                """
            )
        except Exception as e:
            print(f"Error extracting game dates: {e}")
            return []


def parse_game_date(date_str: str) -> str:
    """Parse 'Wed, Oct 22, 2025' to 'YYYY-MM-DD' format."""
    try:
        # Remove day of week and parse
        parts = date_str.split(", ", 1)
        if len(parts) == 2:
            date_str = parts[1]  # "Oct 22, 2025"
        dt = datetime.strptime(date_str, "%b %d, %Y")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return ""


def is_back_to_back(team_name: str, game_date: str) -> bool:
    """Check if team is playing on a back-to-back.

    Args:
        team_name: Canonical team name
        game_date: Date of game being predicted (YYYY-MM-DD)

    Returns:
        True if team played the previous day
    """
    scraper = ScheduleScraper()

    try:
        raw_dates = scraper.get_schedule(team_name)
    except Exception as e:
        print(f"Could not get schedule for {team_name}: {e}")
        return False

    # Parse all game dates to YYYY-MM-DD format
    played_dates = set()
    for raw_date in raw_dates:
        parsed = parse_game_date(raw_date)
        if parsed:
            played_dates.add(parsed)

    # Check if team played yesterday
    try:
        game_dt = datetime.strptime(game_date, "%Y-%m-%d")
        yesterday = (game_dt - timedelta(days=1)).strftime("%Y-%m-%d")
        return yesterday in played_dates
    except ValueError:
        return False
