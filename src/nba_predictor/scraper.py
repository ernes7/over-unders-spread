"""Basketball Reference scraper with daily caching."""

import json
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright, Page
from ratelimit import limits, sleep_and_retry

from .config import (
    BASKETBALL_REFERENCE_URL,
    DATA_DIR,
    TEAM_STATS_FILE,
    METADATA_FILE,
    RATE_LIMIT_CALLS,
    RATE_LIMIT_PERIOD,
)
from .models import TeamStats


class MetadataManager:
    """Manages metadata to track when data was last scraped."""

    def __init__(self, metadata_file: Path):
        self.metadata_file = metadata_file

    def load(self) -> dict:
        """Load metadata file."""
        if self.metadata_file.exists():
            with open(self.metadata_file) as f:
                return json.load(f)
        return {}

    def save(self, metadata: dict):
        """Save metadata file."""
        self.metadata_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.metadata_file, "w") as f:
            json.dump(metadata, f, indent=2)

    def was_scraped_today(self) -> bool:
        """Check if data was scraped today."""
        metadata = self.load()
        return metadata.get("last_scraped") == date.today().isoformat()

    def mark_scraped_today(self):
        """Mark data as scraped today."""
        self.save({"last_scraped": date.today().isoformat()})


class TableExtractor:
    """Extracts HTML tables using JavaScript evaluation."""

    @staticmethod
    def extract(page: Page, table_id: str) -> dict | None:
        """Extract a table from the page by ID."""
        try:
            return page.evaluate(
                f"""
                () => {{
                    const table = document.getElementById('{table_id}');
                    if (!table) return null;

                    const headers = [];
                    const headerRows = table.querySelectorAll('thead tr');
                    const mainHeaderRow = headerRows[headerRows.length - 1];
                    mainHeaderRow.querySelectorAll('th').forEach(th => {{
                        const dataStat = th.getAttribute('data-stat');
                        headers.push(dataStat || th.textContent.trim());
                    }});

                    const rows = [];
                    table.querySelectorAll('tbody tr:not(.thead)').forEach(tr => {{
                        if (tr.classList.contains('partial_table')) return;
                        const row = {{}};
                        tr.querySelectorAll('th, td').forEach((cell, index) => {{
                            const dataStat = cell.getAttribute('data-stat');
                            const header = dataStat || headers[index];
                            if (header) {{
                                row[header] = cell.textContent.trim();
                            }}
                        }});
                        if (Object.keys(row).length > 0) {{
                            rows.push(row);
                        }}
                    }});

                    return {{ headers, data: rows }};
                }}
                """
            )
        except Exception as e:
            print(f"Error extracting table '{table_id}': {e}")
            return None


class TeamStatsScraper:
    """Scrapes NBA team statistics from Basketball Reference."""

    def __init__(self):
        self.metadata = MetadataManager(METADATA_FILE)
        self.stats_file = TEAM_STATS_FILE

    def get_stats(self, force_scrape: bool = False) -> dict[str, TeamStats]:
        """Get team stats, scraping if needed.

        Args:
            force_scrape: Force refresh even if data exists for today

        Returns:
            Dictionary mapping team name to TeamStats
        """
        if not force_scrape and self.metadata.was_scraped_today():
            return self._load_cached_stats()

        stats = self._scrape_stats()
        self._save_stats(stats)
        self.metadata.mark_scraped_today()
        return stats

    def _load_cached_stats(self) -> dict[str, TeamStats]:
        """Load stats from cache."""
        if not self.stats_file.exists():
            return self._scrape_and_save()

        with open(self.stats_file) as f:
            data = json.load(f)

        return {name: TeamStats.from_dict(stats) for name, stats in data.items()}

    def _scrape_and_save(self) -> dict[str, TeamStats]:
        """Scrape stats and save to cache."""
        stats = self._scrape_stats()
        self._save_stats(stats)
        self.metadata.mark_scraped_today()
        return stats

    def _save_stats(self, stats: dict[str, TeamStats]):
        """Save stats to JSON file."""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        data = {name: s.to_dict() for name, s in stats.items()}
        with open(self.stats_file, "w") as f:
            json.dump(data, f, indent=2)

    @sleep_and_retry
    @limits(calls=RATE_LIMIT_CALLS, period=RATE_LIMIT_PERIOD)
    def _scrape_stats(self) -> dict[str, TeamStats]:
        """Scrape team stats from Basketball Reference."""
        print(f"Scraping stats from {BASKETBALL_REFERENCE_URL}...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(BASKETBALL_REFERENCE_URL, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)  # Wait for JS tables to render

            stats = {}

            # Basketball Reference "advanced_team" table contains ORtg, DRtg, Pace, NRtg
            # Try multiple possible table IDs
            table_ids = ["advanced-team", "advanced_team", "misc_stats"]
            table_data = None

            for table_id in table_ids:
                table_data = TableExtractor.extract(page, table_id)
                if table_data and table_data.get("data"):
                    print(f"Found data in table: {table_id}")
                    break

            # If no table found, try extracting directly from the advanced stats section
            if not table_data or not table_data.get("data"):
                # Basketball Reference sometimes uses comment-wrapped tables
                # Try to extract from the page content directly
                table_data = self._extract_advanced_stats(page)

            if table_data and table_data.get("data"):
                for row in table_data["data"]:
                    # Try different possible column names
                    team_name = (
                        row.get("team_name")
                        or row.get("team")
                        or row.get("Team")
                        or ""
                    )
                    if not team_name or "League" in team_name:
                        continue

                    # Clean team name (remove asterisks for playoff teams)
                    team_name = team_name.replace("*", "").strip()

                    try:
                        # Try different column name variations
                        ortg = float(
                            row.get("off_rtg")
                            or row.get("ortg")
                            or row.get("ORtg")
                            or 0
                        )
                        drtg = float(
                            row.get("def_rtg")
                            or row.get("drtg")
                            or row.get("DRtg")
                            or 0
                        )
                        pace = float(
                            row.get("pace") or row.get("Pace") or 0
                        )
                        # Net rating might be pre-calculated or we calculate it
                        net_rating = float(
                            row.get("net_rtg")
                            or row.get("nrtg")
                            or row.get("NRtg")
                            or (ortg - drtg)
                        )

                        if ortg > 0 and drtg > 0:  # Only add if we have valid data
                            stats[team_name] = TeamStats(
                                name=team_name,
                                ortg=ortg,
                                drtg=drtg,
                                pace=pace,
                                net_rating=net_rating,
                            )
                    except (ValueError, TypeError) as e:
                        print(f"Error parsing stats for {team_name}: {e}")

            browser.close()

        if not stats:
            raise RuntimeError(
                "No stats extracted. Check if table IDs have changed on Basketball Reference."
            )

        print(f"Scraped stats for {len(stats)} teams.")
        return stats

    def _extract_advanced_stats(self, page: Page) -> dict | None:
        """Extract advanced stats from comment-wrapped table."""
        try:
            # Basketball Reference wraps some tables in HTML comments
            # This extracts them by looking for the table in page content
            return page.evaluate(
                """
                () => {
                    // First try to find the table directly
                    let table = document.querySelector('#advanced-team, #advanced_team');

                    // If not found, look inside comment nodes (BR hides tables in comments)
                    if (!table) {
                        const comments = [];
                        const walker = document.createTreeWalker(
                            document.body, NodeFilter.SHOW_COMMENT, null, false
                        );
                        while (walker.nextNode()) {
                            comments.push(walker.currentNode.textContent);
                        }

                        for (const comment of comments) {
                            if (comment.includes('id="advanced-team"') ||
                                comment.includes('id="advanced_team"')) {
                                // Parse the comment as HTML
                                const div = document.createElement('div');
                                div.innerHTML = comment;
                                table = div.querySelector('table');
                                break;
                            }
                        }
                    }

                    if (!table) return null;

                    const headers = [];
                    const headerRows = table.querySelectorAll('thead tr');
                    if (headerRows.length === 0) return null;

                    const mainHeaderRow = headerRows[headerRows.length - 1];
                    mainHeaderRow.querySelectorAll('th').forEach(th => {
                        const dataStat = th.getAttribute('data-stat');
                        headers.push(dataStat || th.textContent.trim());
                    });

                    const rows = [];
                    table.querySelectorAll('tbody tr').forEach(tr => {
                        if (tr.classList.contains('thead') ||
                            tr.classList.contains('partial_table')) return;

                        const row = {};
                        tr.querySelectorAll('th, td').forEach((cell, index) => {
                            const dataStat = cell.getAttribute('data-stat');
                            const header = dataStat || headers[index];
                            if (header) {
                                row[header] = cell.textContent.trim();
                            }
                        });
                        if (Object.keys(row).length > 0) {
                            rows.push(row);
                        }
                    });

                    return { headers, data: rows };
                }
                """
            )
        except Exception as e:
            print(f"Error extracting advanced stats: {e}")
            return None
