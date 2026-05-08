from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

passwordHasher = PasswordHasher()


def hashPassword(password: str) -> str:
    return passwordHasher.hash(password)


def verifyPassword(hashValue: str, password: str) -> bool:
    try:
        return passwordHasher.verify(hashValue, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False
