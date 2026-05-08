from datetime import datetime, timedelta, timezone
from jose import jwt

from app.core.config import settings


def createAccessToken(subject: str, storeId: int, role: str) -> str:
    expireAt = datetime.now(timezone.utc) + timedelta(minutes=settings.jwtExpireMinutes)
    payload = {"sub": subject, "storeId": storeId, "role": role, "exp": expireAt}
    return jwt.encode(payload, settings.secretKey, algorithm="HS256")
