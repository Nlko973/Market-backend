import random
import uuid
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import CaptchaChallenge


passwordHasher = PasswordHasher()


def createCaptcha(db: Session) -> tuple[str, str, int]:
    left = random.randint(1, 9)
    right = random.randint(1, 9)
    answer = str(left + right)

    captchaId = uuid.uuid4().hex
    expiresAt = datetime.now(timezone.utc) + timedelta(seconds=settings.captchaTtlSeconds)

    record = CaptchaChallenge(
        captchaId=captchaId,
        answerHash=passwordHasher.hash(answer),
        expiresAt=expiresAt,
        isUsed=False,
    )
    db.add(record)
    db.commit()

    return captchaId, f"{left} + {right} = ?", settings.captchaTtlSeconds


def verifyCaptcha(db: Session, captchaId: str, answer: str) -> bool:
    challenge = db.query(CaptchaChallenge).filter(CaptchaChallenge.captchaId == captchaId).first()
    if challenge is None or challenge.isUsed:
        return False
    if challenge.expiresAt.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        return False

    try:
        isValid = passwordHasher.verify(challenge.answerHash, answer.strip())
    except Exception:
        return False

    if isValid:
        challenge.isUsed = True
        db.commit()

    return isValid
