from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from starlette import status

from ..config import get_settings

settings = get_settings()

api_key_header = APIKeyHeader(name="X-API-KEY", auto_error=True)


async def validate_api_key(key: str = Security(api_key_header)) -> None:
    """Validate X-API-KEY header against configured API key.

    Returns None on success. Raises HTTPException(401) on invalid key.
    If no API key is configured (empty string), the check is bypassed.
    """

    # If no API key configured, do not enforce
    if not settings.api_key and not settings.superuser_api_key:
        return None

    # Accept either regular API key or superuser API key
    valid_keys = [k for k in [settings.api_key, settings.superuser_api_key] if k]
    if key not in valid_keys:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized - Missing or invalid API key",
        )

    return None
