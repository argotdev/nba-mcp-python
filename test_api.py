#!/usr/bin/env python3
"""Simple test script for NBA API."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from nba_mcp_server.nba_api import get_games_by_date


async def main():
    """Test the NBA API."""
    try:
        print("Testing NBA API with October 21, 2025...")
        games = await get_games_by_date("2025-10-21")
        print(f"Found {len(games)} games:\n")

        for game in games:
            print(f"  {game.away_team} @ {game.home_team}")
            print(f"  Score: {game.away_score} - {game.home_score}")
            print(f"  Status: {game.game_status}")
            print(f"  Date: {game.game_date}")
            print()

        print("Testing with October 22, 2024...")
        games = await get_games_by_date("2024-10-22")
        print(f"Found {len(games)} games from season opener")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
