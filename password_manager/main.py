"""
main.py

Консольный варик

Команды:
    python main.py init                 - создать новое хранилище
    python main.py add                  - добавить новую запись (сервис/логин/пароль)
    python main.py get <service>        - показать пароль(и) для сервиса
    python main.py list                 - показать список всех сервисов
    python main.py delete <service>     - удалить запись
    python main.py generate [длина]     - сгенерировать случайный пароль

"""

import sys
import secrets
import string
import getpass

import storage
from storage import DEFAULT_VAULT_PATH


def ask_master_password(confirm: bool = False) -> str:
    password = getpass.getpass("Введите мастер-пароль: ")
    if confirm:
        password2 = getpass.getpass("Повторите мастер-пароль: ")
        if password != password2:
            print("Пароли не совпадают.")
            sys.exit(1)
    return password


def cmd_init():
    if storage.vault_exists():
        print(f"Хранилище '{DEFAULT_VAULT_PATH}' уже существует.")
        return
    master_password = ask_master_password(confirm=True)
    storage.create_vault(master_password)
    print(f"Хранилище создано: {DEFAULT_VAULT_PATH}")


def cmd_add():
    master_password = ask_master_password()
    try:
        entries = storage.load_entries(master_password)
    except (ValueError, FileNotFoundError) as e:
        print(f"Ошибка: {e}")
        return

    service = input("Сервис (например, gmail.com): ").strip()
    username = input("Логин/e-mail: ").strip()
    password = getpass.getpass("Пароль (оставьте пустым, чтобы сгенерировать): ")
    if not password:
        password = generate_password()
        print(f"Сгенерирован пароль: {password}")

    entries.append({"service": service, "username": username, "password": password})
    storage.save_entries(entries, master_password)
    print("Запись сохранена.")


def cmd_get(service: str):
    master_password = ask_master_password()
    try:
        entries = storage.load_entries(master_password)
    except (ValueError, FileNotFoundError) as e:
        print(f"Ошибка: {e}")
        return

    found = [e for e in entries if e["service"].lower() == service.lower()]
    if not found:
        print(f"Записей для '{service}' не найдено.")
        return

    for entry in found:
        print("-" * 40)
        print(f"Сервис:  {entry['service']}")
        print(f"Логин:   {entry['username']}")
        print(f"Пароль:  {entry['password']}")


def cmd_list():
    master_password = ask_master_password()
    try:
        entries = storage.load_entries(master_password)
    except (ValueError, FileNotFoundError) as e:
        print(f"Ошибка: {e}")
        return

    if not entries:
        print("Хранилище пусто.")
        return

    print(f"{'Сервис':<25} {'Логин':<30}")
    print("-" * 55)
    for entry in entries:
        print(f"{entry['service']:<25} {entry['username']:<30}")


def cmd_delete(service: str):
    master_password = ask_master_password()
    try:
        entries = storage.load_entries(master_password)
    except (ValueError, FileNotFoundError) as e:
        print(f"Ошибка: {e}")
        return

    new_entries = [e for e in entries if e["service"].lower() != service.lower()]
    if len(new_entries) == len(entries):
        print(f"Записей для '{service}' не найдено.")
        return

    storage.save_entries(new_entries, master_password)
    print(f"Записи для '{service}' удалены.")


def generate_password(length: int = 16) -> str:
    """Генерирует криптографически стойкий случайный пароль."""
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def cmd_generate(length: int = 16):
    print(generate_password(length))


def print_usage():
    print(__doc__)


def main():
    if len(sys.argv) < 2:
        print_usage()
        return

    command = sys.argv[1]

    if command == "init":
        cmd_init()
    elif command == "add":
        cmd_add()
    elif command == "get":
        if len(sys.argv) < 3:
            print("Использование: python main.py get <service>")
            return
        cmd_get(sys.argv[2])
    elif command == "list":
        cmd_list()
    elif command == "delete":
        if len(sys.argv) < 3:
            print("Использование: python main.py delete <service>")
            return
        cmd_delete(sys.argv[2])
    elif command == "generate":
        length = int(sys.argv[2]) if len(sys.argv) > 2 else 16
        cmd_generate(length)
    else:
        print_usage()


if __name__ == "__main__":
    main()
