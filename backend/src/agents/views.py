import json
from typing import Any

from fastapi import APIRouter, HTTPException
from livekit.api import AccessToken, VideoGrants
from pydantic import BaseModel

from config import settings

router = APIRouter(tags=["agents"])


class LiveKitTokenRequest(BaseModel):
    """Request body for creating a LiveKit access token."""

    room_name: str
    participant_name: str
    metadata: dict[str, Any] | None = None


@router.post("/livekit-token")
async def create_livekit_token(request: LiveKitTokenRequest) -> dict[str, str]:
    """Create a LiveKit access token for connecting to an agent."""
    try:
        metadata = json.dumps(request.metadata) if request.metadata else ""
        token = (
            AccessToken(settings.livekit_api_key, settings.livekit_api_secret)
            .with_identity(request.participant_name)
            .with_name(request.participant_name)
            .with_metadata(metadata)
            .with_grants(
                VideoGrants(
                    room=request.room_name,
                    room_join=True,
                    can_publish=True,
                    can_subscribe=True,
                )
            )
        )

        return {
            "token": token.to_jwt(),
            "room_name": request.room_name,
            "participant_name": request.participant_name,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
