"""
news_fetcher.py

Простой модуль для демонстрации возможности подключения  интернету и
 получения одного новостного заголовка из интернета.(Для рекламы)

Используется библиотека (urllib + xml.etree),


"""

import urllib.request
import xml.etree.ElementTree as ET

# Публичная RSS-лента новостей (можно заменить на любую другую RSS-ссылку)
NEWS_RSS_URL = "https://lenta.ru/rss/news"

REQUEST_TIMEOUT = 5  # секунд


def fetch_latest_headline(url: str = NEWS_RSS_URL) -> str:
    """
    Скачивает RSS-ленту и возвращает заголовок первой новости.
    :raises RuntimeError: если нет соединения с инетом

    """
    request = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (PasswordManagerApp)"}
    )

    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            raw_data = response.read()
    except Exception as e:
        raise RuntimeError(f"Нет подключения к интернету ({e})")

    try:
        root = ET.fromstring(raw_data)
        first_item = root.find(".//item")
        title = first_item.find("title").text
        return title.strip()
    except Exception as e:
        raise RuntimeError(f"Не удалось разобрать новостную ленту ({e})")


if __name__ == "__main__":
    # Небольшой тест модуля отдельно от GUI
    try:
        headline = fetch_latest_headline()
        print("Новость:", headline)
    except RuntimeError as e:
        print("Ошибка:", e)
