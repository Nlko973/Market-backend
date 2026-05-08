import smtplib
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText
from random import randint

from argon2 import PasswordHasher
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import VerificationCode


passwordHasher = PasswordHasher()


def _sendEmail(recipient: str, purpose: str, code: str) -> None:
    purposeText = "регистрации" if purpose == "register" else "сброса пароля"
    if not settings.smtpHost or not settings.smtpFrom:
        print(f"КОД ДЛЯ {purposeText.upper()} [{recipient}]: {code}")
        return

    text = (
        f"Здравствуйте!\n\n"
        f"Ваш код для {purposeText}: {code}\n\n"
        f"Код действует 10 минут. Если вы не запрашивали этот код, просто проигнорируйте письмо.\n\n"
        f"С уважением,\n"
        f"Market"
    )
    message = MIMEText(text, "plain", "utf-8")
    message["Subject"] = f"Market: код для {purposeText}"
    message["From"] = settings.smtpFrom
    message["To"] = recipient

    with smtplib.SMTP(settings.smtpHost, settings.smtpPort) as smtp:
        smtp.starttls()
        if settings.smtpUsername:
            smtp.login(settings.smtpUsername, settings.smtpPassword)
        smtp.sendmail(settings.smtpFrom, [recipient], message.as_string())


def sendCode(db: Session, email: str, purpose: str) -> None:
    db.query(VerificationCode).filter(
        VerificationCode.email == email,
        VerificationCode.purpose == purpose,
        VerificationCode.isUsed == False,
    ).update({"isUsed": True}, synchronize_session=False)

    plainCode = f"{randint(100000, 999999)}"
    expiresAt = datetime.now(timezone.utc) + timedelta(seconds=settings.codeTtlSeconds)

    code = VerificationCode(
        email=email,
        purpose=purpose,
        codeHash=passwordHasher.hash(plainCode),
        expiresAt=expiresAt,
        isUsed=False,
    )
    db.add(code)
    db.commit()

    _sendEmail(email, purpose, plainCode)


def verifyCode(db: Session, email: str, purpose: str, codeValue: str) -> bool:
    latest = (
        db.query(VerificationCode)
        .filter(VerificationCode.email == email, VerificationCode.purpose == purpose)
        .order_by(VerificationCode.id.desc())
        .first()
    )

    if latest is None or latest.isUsed:
        return False
    if latest.expiresAt.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        return False

    try:
        isValid = passwordHasher.verify(latest.codeHash, codeValue)
    except Exception:
        return False

    if isValid:
        latest.isUsed = True
        db.commit()

    return isValid
