import os
import re
import random
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from urllib.parse import quote

# Токены берутся из настроек GitHub (Secrets)
TG_TOKEN = "9006325385:AAFk_QlwN6UAIndt1I6zTEUbuJqFg-cbjH4"
TG_CHANNEL = "-1005899827517"

# RSS-ленты (самый надежный способ получать новости без блокировок)
SOURCES = {
    "afisha": ["https://piter.tv/rss/", "https://www.fontanka.ru/fontanka.rss"],
    "news": ["https://lenta.ru/rss/news", "https://78.ru/rss", "https://piter.tv/rss/"],
    "culture": ["https://piter.tv/rss/", "https://78.ru/rss"],
    "infra": ["https://www.fontanka.ru/fontanka.rss", "https://78.ru/rss"],
    "fact": ["https://piter.tv/rss/", "https://78.ru/rss"],
    "evening": ["https://piter.tv/rss/", "https://78.ru/rss"]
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

def get_news_from_rss(url):
    """Парсит RSS-ленту, достает заголовок, описание и картинку"""
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code != 200:
            return None
        
        root = ET.fromstring(r.content)
        items = root.findall(".//item")
        if not items:
            return None
            
        # Берем случайную новость из свежих (чтобы не спамить одним и тем же)
        random.shuffle(items)
        
        for item in items:
            title = item.findtext("title") or ""
            desc = item.findtext("description") or ""
            link = item.findtext("link") or ""
            
            # Ищем картинку в описании или в тегах enclosure
            img_url = ""
            img_match = re.search(r'<img[^>]+src="([^"]+)"', desc)
            if img_match:
                img_url = img_match.group(1)
            else:
                enc = item.find("enclosure")
                if enc is not None and enc.get("type", "").startswith("image"):
                    img_url = enc.get("url", "")
            
            # Чистим описание от HTML
            clean_desc = re.sub(r"<[^>]+>", "", desc).strip()
            
            if title and len(title) > 10:
                return {
                    "title": title.strip(),
                    "desc": clean_desc[:250] + "..." if len(clean_desc) > 250 else clean_desc,
                    "image": img_url,
                    "link": link
                }
    except Exception as e:
        print(f"Ошибка RSS {url}: {e}")
    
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
        
        # Если фото битое, отправляем текстом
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

    urls_to_try = SOURCES.get(rubric["type"], SOURCES["news"])
    random.shuffle(urls_to_try)
    
    news_data = None
    for url in urls_to_try:
        print(f"Пробуем RSS: {url}...")
        news_data = get_news_from_rss(url)
        if news_data:
            break
    
    if not news_data:
        print("Не удалось спарсить новости. Используем заглушку.")
        news_data = {
            "title": "Новости Петербурга",
            "desc": "Самые свежие события города. Следите за обновлениями!",
            "image": None,
            "link": ""
        }

    # Собираем текст поста
    emoji = EMOJI.get(rubric["type"], "📰")
    text = f"{emoji} <b>{rubric['prompt']}</b>\n\n"
    text += f"🔥 {news_data['title']}\n\n"
    if news_data['desc']:
        text += f"{news_data['desc']}\n\n"
    
    # Добавляем ссылку на источник
    if news_data['link']:
        text += f"🔗 <a href='{news_data['link']}'>Читать полностью</a>\n\n"
        
    text += f"А что вы думаете? 👇\n\n#спб #петербург #{rubric['type']}"

    send_to_telegram(text, news_data.get("image"))

if __name__ == "__main__":
    main()
