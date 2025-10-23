"""NBA API client using ESPN's public API."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
import httpx


ESPN_API_BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"


@dataclass
class GameScore:
    """Represents an NBA game with scores and status."""
    game_id: str
    game_date: str
    home_team: str
    away_team: str
    home_score: int
    away_score: int
    game_status: str


@dataclass
class PlayerStats:
    """Represents NBA player statistics."""
    player_id: str
    player_name: str
    team_abbreviation: str
    points: float
    rebounds: float
    assists: float
    steals: float
    blocks: float
    field_goal_percentage: float
    games_played: int


@dataclass
class TeamStanding:
    """Represents NBA team standings."""
    team_id: str
    team_name: str
    wins: int
    losses: int
    win_percentage: float
    conference: str
    division: str


async def get_todays_games() -> list[GameScore]:
    """Fetch today's NBA games and scores."""
    async with httpx.AsyncClient() as client:
        url = f"{ESPN_API_BASE}/scoreboard"
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

        return _parse_games_from_espn(data)


async def get_games_by_date(date: str) -> list[GameScore]:
    """
    Fetch games for a specific date.

    Args:
        date: Date in YYYY-MM-DD format

    Returns:
        List of GameScore objects
    """
    # Convert YYYY-MM-DD to YYYYMMDD for ESPN API
    date_str = date.replace("-", "")

    async with httpx.AsyncClient() as client:
        url = f"{ESPN_API_BASE}/scoreboard?dates={date_str}"
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

        return _parse_games_from_espn(data)


def _parse_games_from_espn(data: dict) -> list[GameScore]:
    """Parse games from ESPN API response."""
    games = []

    events = data.get("events", [])
    for event in events:
        competitions = event.get("competitions", [])
        if not competitions:
            continue

        competition = competitions[0]
        competitors = competition.get("competitors", [])

        home_team = next((c for c in competitors if c.get("homeAway") == "home"), None)
        away_team = next((c for c in competitors if c.get("homeAway") == "away"), None)

        if home_team and away_team:
            games.append(GameScore(
                game_id=event.get("id", ""),
                game_date=event.get("date", ""),
                home_team=home_team.get("team", {}).get("displayName", "Unknown"),
                away_team=away_team.get("team", {}).get("displayName", "Unknown"),
                home_score=int(home_team.get("score", 0)),
                away_score=int(away_team.get("score", 0)),
                game_status=event.get("status", {}).get("type", {}).get("description", "Unknown")
            ))

    return games


async def get_player_stats(player_name: Optional[str] = None, limit: int = 50) -> list[PlayerStats]:
    """
    Fetch current season player statistics.

    Args:
        player_name: Optional filter by player name (partial match)
        limit: Maximum number of players to return

    Returns:
        List of PlayerStats objects
    """
    async with httpx.AsyncClient() as client:
        # Get all teams first
        teams_url = f"{ESPN_API_BASE}/teams"
        teams_response = await client.get(teams_url)
        teams_response.raise_for_status()
        teams_data = teams_response.json()

        players = []

        # Navigate to teams list
        sports = teams_data.get("sports", [])
        if not sports:
            return players

        leagues = sports[0].get("leagues", [])
        if not leagues:
            return players

        teams = leagues[0].get("teams", [])

        # Fetch roster for each team (limit to avoid rate limiting)
        for team_obj in teams[:10]:
            team = team_obj.get("team", {})
            team_id = team.get("id")
            team_abbr = team.get("abbreviation", "")

            try:
                roster_url = f"{ESPN_API_BASE}/teams/{team_id}/roster"
                roster_response = await client.get(roster_url)
                roster_response.raise_for_status()
                roster_data = roster_response.json()

                athletes = roster_data.get("athletes", [])
                for athlete_group in athletes:
                    items = athlete_group.get("items", [])
                    for athlete in items:
                        # Get stats if available
                        stats = athlete.get("stats", [{}])[0] if athlete.get("stats") else {}

                        player = PlayerStats(
                            player_id=str(athlete.get("id", "")),
                            player_name=athlete.get("displayName", ""),
                            team_abbreviation=team_abbr,
                            points=float(stats.get("ppg", 0)),
                            rebounds=float(stats.get("rpg", 0)),
                            assists=float(stats.get("apg", 0)),
                            steals=float(stats.get("spg", 0)),
                            blocks=float(stats.get("bpg", 0)),
                            field_goal_percentage=float(stats.get("fgPct", 0)),
                            games_played=int(stats.get("gp", 0))
                        )

                        if not player_name or player_name.lower() in player.player_name.lower():
                            players.append(player)
                            if len(players) >= limit:
                                return players

            except Exception:
                # Continue with next team if one fails
                continue

        return players[:limit]


async def get_team_standings() -> list[TeamStanding]:
    """Fetch current NBA team standings."""
    async with httpx.AsyncClient() as client:
        url = f"{ESPN_API_BASE}/standings"
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

        standings = []

        children = data.get("children", [])
        for conference in children:
            conference_name = conference.get("name", "")

            standings_data = conference.get("standings", {})
            entries = standings_data.get("entries", [])

            for entry in entries:
                team = entry.get("team", {})
                stats = entry.get("stats", [])

                # Extract specific stats
                wins = next((int(s.get("value", 0)) for s in stats if s.get("name") == "wins"), 0)
                losses = next((int(s.get("value", 0)) for s in stats if s.get("name") == "losses"), 0)
                win_pct = next((float(s.get("value", 0)) for s in stats if s.get("name") == "winPercent"), 0.0)

                standings.append(TeamStanding(
                    team_id=str(team.get("id", "")),
                    team_name=team.get("displayName", ""),
                    wins=wins,
                    losses=losses,
                    win_percentage=win_pct,
                    conference=conference_name,
                    division=team.get("displayName", "")
                ))

        return standings


async def get_historical_player_stats(player_id: str, season: str) -> dict:
    """
    Fetch historical player statistics for a specific season.

    Args:
        player_id: NBA player ID
        season: Season in YYYY-YY format (e.g., "2023-24")

    Returns:
        Dictionary with player statistics
    """
    # ESPN uses year for season (e.g., 2024 for 2023-24 season)
    season_year = season.split("-")[0]

    async with httpx.AsyncClient() as client:
        url = f"{ESPN_API_BASE}/athletes/{player_id}/statistics?season={season_year}"
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


async def get_team_stats(season: str = "2024-25") -> dict:
    """
    Fetch team statistics for a specific season.

    Args:
        season: Season in YYYY-YY format (default: current season)

    Returns:
        Dictionary with team statistics
    """
    async with httpx.AsyncClient() as client:
        url = f"{ESPN_API_BASE}/standings"
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

        team_stats = []

        children = data.get("children", [])
        for conference in children:
            standings_data = conference.get("standings", {})
            entries = standings_data.get("entries", [])

            for entry in entries:
                team = entry.get("team", {})
                stats = entry.get("stats", [])

                # Convert stats array to dictionary
                stats_dict = {stat.get("name"): stat.get("value") for stat in stats}

                team_stats.append({
                    "teamId": str(team.get("id", "")),
                    "teamName": team.get("displayName", ""),
                    "abbreviation": team.get("abbreviation", ""),
                    "stats": stats_dict
                })

        return {"teams": team_stats}
