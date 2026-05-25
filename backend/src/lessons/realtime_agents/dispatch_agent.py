"""Script to dispatch the English teacher agent to a room with real user/lesson data.

Usage:
    uv run src/lessons/realtime_agents/dispatch_agent.py test-room --user-id 1 --lesson-id 5
    uv run src/lessons/realtime_agents/dispatch_agent.py test-room --user-id 1
"""

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import aiohttp
from livekit.api import agent_dispatch_service

from config import settings

logger = logging.getLogger(__name__)


async def dispatch(
    room_name: str,
    user_id: int | None = None,
    lesson_id: int | None = None,
) -> None:
    """Dispatch agent to a room with metadata."""
    metadata: dict[str, object] = {}
    if user_id is not None:
        metadata["user_id"] = user_id
    if lesson_id is not None:
        metadata["lesson_id"] = lesson_id

    logger.info("Dispatching agent to room: %s", room_name)
    logger.info("Metadata: %s", json.dumps(metadata, indent=2))

    http_url = settings.livekit_url.replace("ws://", "http://").replace("wss://", "https://")

    async with aiohttp.ClientSession() as session:
        client = agent_dispatch_service.AgentDispatchService(
            session,
            http_url,
            settings.livekit_api_key,
            settings.livekit_api_secret,
        )

        await client.create_dispatch(
            agent_dispatch_service.CreateAgentDispatchRequest(
                room=room_name,
                agent_name="english-teacher",
                metadata=json.dumps(metadata) if metadata else "{}",
            )
        )
    logger.info("Agent dispatched successfully")


def main() -> None:
    """Run the dispatch CLI."""
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Dispatch English Teacher Agent")
    parser.add_argument("room", nargs="?", default="test-room", help="Room name")
    parser.add_argument("--user-id", type=int, help="Student user ID (loads real profile)")
    parser.add_argument("--lesson-id", type=int, help="Lesson ID (loads real lesson data)")
    args = parser.parse_args()

    asyncio.run(dispatch(args.room, args.user_id, args.lesson_id))


if __name__ == "__main__":
    main()
