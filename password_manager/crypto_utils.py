"""
crypto_utils.py

Отвечает за:
  - генерацию ключа шифрования (фернет) из мастер-пароля пользователя
    с использованием PBKDF2-HMAC-SHA256 и случайной "соли" ;
  - непосредственно шифрование и расшифровку данных.

Мастер-пароль нигде не хранится — он вводится пользователем каждый раз
и используется только для получения ключа шифрования .
"""

import base64
import os
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Количество итераций для PBKDF2. Чем больше — тем медленнее подбор
# мастер-пароля методом перебора (brute-force), но и тем дольше вход.
KDF_ITERATIONS = 480_000
SALT_SIZE = 16  # байт


def generate_salt() -> bytes:
    """Генерирует случайную соль для последующего вывода ключа."""
    return os.urandom(SALT_SIZE)


def derive_key(master_password: str, salt: bytes) -> bytes:
    """
    Выводит ключ шифрования Fernet (32 байта, base64-encoded)
    из мастер-пароля и соли методом PBKDF2-HMAC-SHA256.

    :param master_password: мастер-пароль, введённый пользователем
    :param salt: случайная соль (хранится вместе с базой, не секретна)
    :return: ключ, пригодный для передачи в Fernet(...)
    """
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=KDF_ITERATIONS,
    )
    key_bytes = kdf.derive(master_password.encode("utf-8"))
    return base64.urlsafe_b64encode(key_bytes)


def encrypt_bytes(data: bytes, key: bytes) -> bytes:
    """Шифрует произвольные байты методом Fernet."""
    fernet = Fernet(key)
    return fernet.encrypt(data)


def decrypt_bytes(token: bytes, key: bytes) -> bytes:
    """
    Расшифровывает данные, зашифрованные encrypt_bytes().
    :raises ValueError: если ключ неверен или данные повреждены
    """
    fernet = Fernet(key)
    try:
        return fernet.decrypt(token)
    except InvalidToken:
        raise ValueError("Неверный мастер-пароль или проблемы с базой данных .")
