"""
storage.py

Отвечает за формат хранилища на диске (vault-файл) и за чтение/запись
зашифрованных данных.

Формат файла (JSON):
{
    "salt": "<base64 соль>",
    "data": "<base64 зашифрованный JSON со всеми записями>"
}

Само поле "data" после расшифровки — это JSON-список записей вида:
[
    {"service": "gmail", "username": "user@gmail.com", "password": "..."},
    ...
]
"""

import base64
import json
import os
from typing import List, Dict

from crypto_utils import (
    generate_salt,
    derive_key,
    encrypt_bytes,
    decrypt_bytes,
)

DEFAULT_VAULT_PATH = "vault.enc"


def vault_exists(vault_path: str = DEFAULT_VAULT_PATH) -> bool:
    return os.path.exists(vault_path)


def create_vault(master_password: str, vault_path: str = DEFAULT_VAULT_PATH) -> None:
    """
    Создаёт новое пустое зашифрованное хранилище, защищённое мастер-паролем.
    """
    salt = generate_salt()
    key = derive_key(master_password, salt)

    empty_entries: List[Dict] = []
    plaintext = json.dumps(empty_entries, ensure_ascii=False).encode("utf-8")
    encrypted = encrypt_bytes(plaintext, key)

    _write_vault_file(vault_path, salt, encrypted)


def load_entries(master_password: str, vault_path: str = DEFAULT_VAULT_PATH) -> List[Dict]:
    """
    Загружает и расшифровывает список записей из хранилища.

    :raises ValueError: если мастер-пароль неверен
    :raises FileNotFoundError: если файл хранилища не найден
    """
    salt, encrypted = _read_vault_file(vault_path)
    key = derive_key(master_password, salt)
    plaintext = decrypt_bytes(encrypted, key)
    return json.loads(plaintext.decode("utf-8"))


def save_entries(
    entries: List[Dict], master_password: str, vault_path: str = DEFAULT_VAULT_PATH
) -> None:
    """
    Шифрует и сохраняет список записей обратно в хранилище.
    Соль переиспользуется существующая (чтобы не менять мастер-пароль).
    """
    salt, _ = _read_vault_file(vault_path)
    key = derive_key(master_password, salt)

    plaintext = json.dumps(entries, ensure_ascii=False).encode("utf-8")
    encrypted = encrypt_bytes(plaintext, key)

    _write_vault_file(vault_path, salt, encrypted)


def _write_vault_file(vault_path: str, salt: bytes, encrypted: bytes) -> None:
    payload = {
        "salt": base64.b64encode(salt).decode("ascii"),
        "data": base64.b64encode(encrypted).decode("ascii"),
    }
    with open(vault_path, "w", encoding="utf-8") as f:
        json.dump(payload, f)


def _read_vault_file(vault_path: str):
    if not os.path.exists(vault_path):
        raise FileNotFoundError(
            f"Файл хранилища '{vault_path}' не найден. Сначала выполните инициализацию."
        )
    with open(vault_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    salt = base64.b64decode(payload["salt"])
    encrypted = base64.b64decode(payload["data"])
    return salt, encrypted
