from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from starlette import status

from .settings import get_settings

settings = get_settings()

api_key_header = APIKeyHeader(name="X-API-KEY", auto_error=True)


async def validate_api_key(key: str = Security(api_key_header)) -> None:
    """Validate X-API-KEY header against configured API key.

    Returns None on success. Raises HTTPException(401) on invalid key.
    If no API key is configured (empty string), the check is bypassed.
    """

    # If no API key configured, do not enforce
    if not settings.api_key:
        return None

    if key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized - Missing or invalid API key",
        )

    return None
