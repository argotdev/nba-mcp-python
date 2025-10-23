#!/usr/bin/env python3
"""NBA MCP Server - Main server implementation."""

import asyncio
import json
import sys
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .nba_api import (
    get_todays_games,
    get_games_by_date,
    get_player_stats,
    get_team_standings,
    get_historical_player_stats,
    get_team_stats,
)


# Define available tools
TOOLS: list[Tool] = [
    Tool(
        name="get_todays_games",
        description=(
            "Get today's NBA games with live scores and game status. "
            "Returns current game information including teams, scores, and "
            "game status (scheduled, in-progress, or final)."
        ),
        inputSchema={
            "type": "object",
            "properties": {},
            "required": [],
        },
    ),
    Tool(
        name="get_games_by_date",
        description=(
            "Get NBA games for a specific date with scores and game status. "
            "Useful for checking past games or future scheduled games."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Date in YYYY-MM-DD format (e.g., 2024-10-13)",
                },
            },
            "required": ["date"],
        },
    ),
    Tool(
        name="get_player_stats",
        description=(
            "Get current season player statistics including points, rebounds, "
            "assists, steals, blocks, and shooting percentages. "
            "Can filter by player name or get top players."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "playerName": {
                    "type": "string",
                    "description": "Optional: Filter by player name (partial match supported)",
                },
                "limit": {
                    "type": "number",
                    "description": "Optional: Maximum number of players to return (default: 50)",
                },
            },
            "required": [],
        },
    ),
    Tool(
        name="get_team_standings",
        description=(
            "Get current NBA team standings including wins, losses, "
            "win percentage, and conference rankings for the current season."
        ),
        inputSchema={
            "type": "object",
            "properties": {},
            "required": [],
        },
    ),
    Tool(
        name="get_historical_player_stats",
        description=(
            "Get historical player statistics for a specific player and season. "
            "Useful for comparing player performance across different years."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "playerId": {
                    "type": "string",
                    "description": 'NBA player ID (e.g., "2544" for LeBron James)',
                },
                "season": {
                    "type": "string",
                    "description": 'Season in YYYY-YY format (e.g., "2023-24")',
                },
            },
            "required": ["playerId", "season"],
        },
    ),
    Tool(
        name="get_team_stats",
        description=(
            "Get team statistics for a specific season including offensive and "
            "defensive ratings, pace, and other advanced metrics."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "season": {
                    "type": "string",
                    "description": "Optional: Season in YYYY-YY format (default: current season)",
                },
            },
            "required": [],
        },
    ),
]


async def handle_call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool execution requests."""
    try:
        if name == "get_todays_games":
            games = await get_todays_games()
            result = [game.__dict__ for game in games]
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "get_games_by_date":
            date = arguments.get("date")
            if not date:
                raise ValueError("Date parameter is required")

            games = await get_games_by_date(date)
            result = [game.__dict__ for game in games]
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "get_player_stats":
            player_name = arguments.get("playerName")
            limit = arguments.get("limit", 50)

            players = await get_player_stats(player_name, limit)
            result = [player.__dict__ for player in players]
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "get_team_standings":
            standings = await get_team_standings()
            result = [standing.__dict__ for standing in standings]
            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "get_historical_player_stats":
            player_id = arguments.get("playerId")
            season = arguments.get("season")

            if not player_id or not season:
                raise ValueError("Both playerId and season parameters are required")

            stats = await get_historical_player_stats(player_id, season)
            return [TextContent(type="text", text=json.dumps(stats, indent=2))]

        elif name == "get_team_stats":
            season = arguments.get("season", "2024-25")
            stats = await get_team_stats(season)
            return [TextContent(type="text", text=json.dumps(stats, indent=2))]

        else:
            raise ValueError(f"Unknown tool: {name}")

    except Exception as error:
        error_message = str(error)
        return [TextContent(type="text", text=f"Error: {error_message}")]


async def main():
    """Main entry point for the NBA MCP server."""
    server = Server("nba-mcp-server")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        """List available tools."""
        return TOOLS

    @server.call_tool()
    async def call_tool(name: str, arguments: Any) -> list[TextContent]:
        """Handle tool calls."""
        return await handle_call_tool(name, arguments or {})

    # Run the server
    async with stdio_server() as (read_stream, write_stream):
        print("NBA MCP Server running on stdio", file=sys.stderr)
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
