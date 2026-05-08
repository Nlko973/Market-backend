import base64
import hashlib
import os

from cryptography.fernet import Fernet

from app.core.config import settings


def _buildCipher() -> Fernet:
    if settings.encryptionKey:
        key = settings.encryptionKey.encode("utf-8")
    else:
        digest = hashlib.sha256(settings.secretKey.encode("utf-8")).digest()
        key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


cipher = _buildCipher()


def encryptText(plainText: str) -> str:
    return cipher.encrypt(plainText.encode("utf-8")).decode("utf-8")


def decryptText(cipherText: str) -> str:
    return cipher.decrypt(cipherText.encode("utf-8")).decode("utf-8")
