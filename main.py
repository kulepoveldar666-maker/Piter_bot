import os
import re
import time
import random
import requests
from datetime import datetime, timezone
from bs4 import BeautifulSoup

# Токены берутся из настроек GitHub (Secrets)
TG_TOKEN = "9006325385:AAFk_QlwN6UAIndt1I6zTEUbuJqFg-cbjH4"
TG_CHANNEL = "-1005899827517"

# Сайты, откуда берем новости (добавлены новые)
SOURCES = {
    "afisha": ["https://piter.tv/", "https://www.fontanka.ru/", "https://www.afisha.ru/spb/events/na-segodnya/"],
    "news": ["https://lenta.ru/tags/geo/sankt-peterburg/", "https://78.ru/news", "https://www.fontanka.ru/", "https://piter.tv/"],
    "culture": ["https://piter.tv/", "https://www.fontanka.ru/", "https://78.ru/topic/sanktpeterburg"],
    "infra": ["https://www.fontanka.ru/", "https://piter.tv/", "https://78.ru/news"],
    "fact": ["https://piter.tv/", "https://78.ru/news"],
    "evening": ["https://piter.tv/", "https://78.ru/topic/sanktpeterburg", "https://www.afisha.ru/spb/events/na-segodnya/"]
}

RUBRICS = {
    "08": {"type": "afisha",  "prompt": "Афиша и события"},
    "12": {"type": "news",    "prompt": "Городские новости"},
    "14": {"type": "culture", "prompt": "Культурная жизнь"},
    "17": {"type": "infra",   "prompt": "Инфраструктура и транспорт"},
    "19": {"type": "fact",    "prompt": "Интересные факты"},
    "21": {"type": "evening", "prompt": "Вечерний Петербург"},
}

EMOJI = {"afisha": "🎭", "news": "📰", "culture": "🎨", "infra": "🚋", "fact": "🧊", "evening": "🌆"}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def get_news(url):
    """Парсит новость и картинку с сайта"""
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return None
        
        soup = BeautifulSoup(r.text, "html.parser")
        
        # Ищем первую крупную картинку
        img_tag = soup.find("img")
        img_url = img_tag.get("src") if img_tag else None
        if img_url and not img_url.startswith("http"):
            img_url = "https:" + img_url if img_url.startswith("//") else url + img_url

        # Ищем первый заголовок (h1 или h2)
        title_tag = soup.find("h1") or soup.find("h2")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # Ищем описание (первый абзац)
        p_tag = soup.find("p")
        desc = p_tag.get_text(strip=True) if p_tag else ""

        # Если нашли заголовок и картинку — возвращаем
        if title and len(title) > 10:
            return {"title": title, "desc": desc, "image": img_url}
            
    except Exception as e:
        print(f"Ошибка парсинга {url}: {e}")
    
    return None

def send_to_telegram(text, img_url=None):
    if not TG_TOKEN or not TG_CHANNEL:
        print("Ошибка: нет токенов")
        return

    # Если есть картинка, отправляем с ней
    if img_url and img_url.startswith("http"):
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendPhoto"
        payload = {
            "chat_id": TG_CHANNEL,
            "photo": img_url,
            "caption": text,
            "parse_mode": "HTML"
        }
        resp = requests.post(url, json=payload, timeout=20)
        
        # Если фото не загрузилось (битая ссылка), отправляем текстом
        if not resp.json().get("ok"):
            print("Фото не загрузилось, отправляем текстом")
            url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
            resp = requests.post(url, json={"chat_id": TG_CHANNEL, "text": text, "parse_mode": "HTML"})
    else:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
        resp = requests.post(url, json={"chat_id": TG_CHANNEL, "text": text, "parse_mode": "HTML"})
        
    if resp.json().get("ok"):
        print("✅ Пост отправлен!")
    else:
        print(f"❌ Ошибка: {resp.text}")

def main():
    import sys
    hour = sys.argv[1].zfill(2) if len(sys.argv) > 1 else f"{(datetime.now(timezone.utc).hour + 3) % 24:02d}"
    rubric = RUBRICS.get(hour)
    if not rubric:
        print(f"Нет рубрики для часа {hour}")
        return

    print(f"=== Запуск на {hour}:00 — {rubric['type']} ===")

    # Берем случайный сайт из списка для этой рубрики
    urls_to_try = SOURCES.get(rubric["type"], SOURCES["news"])
    random.shuffle(urls_to_try)
    
    news_data = None
    for url in urls_to_try:
        print(f"Пробуем {url}...")
        news_data = get_news(url)
        if news_data:
            break
    
    # Если не смогли спарсить, пишем запасной текст
    if not news_data:
        print("Не удалось спарсить новости. Используем заглушку.")
        news_data = {
            "title": "Новости Петербурга",
            "desc": "Самые свежие события города. Следите за обновлениями!",
            "image": None
        }

    # Собираем текст поста
    emoji = EMOJI.get(rubric["type"], "📰")
    text = f"{emoji} <b>{rubric['prompt']}</b>\n\n"
    text += f"🔥 {news_data['title']}\n\n"
    if news_data['desc']:
        # Обрезаем описание, если оно слишком длинное
        desc = news_data['desc'][:300] + "..." if len(news_data['desc']) > 300 else news_data['desc']
        text += f"{desc}\n\n"
    text += f"А что вы думаете? 👇\n\n#спб #петербург #{rubric['type']}"

    send_to_telegram(text, news_data.get("image"))

if __name__ == "__main__":
    main()
