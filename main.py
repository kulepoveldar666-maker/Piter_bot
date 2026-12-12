import os
import random
import requests
from datetime import datetime, timezone
from urllib.parse import quote

TG_TOKEN = "9006325385:AAFk_QlwN6UAIndt1I6zTEUbuJqFg-cbjH4"
TG_CHANNEL = "-1005899827517"


RUBRICS = {
    "08": {"type": "afisha",  "prompt": "Афиша Санкт-Петербурга: интересное событие, выставка или концерт на сегодня"},
    "12": {"type": "news",    "prompt": "Городские новости Санкт-Петербурга: что важного произошло"},
    "14": {"type": "culture", "prompt": "Культурное событие Петербурга: театр, фестиваль или выставка"},
    "17": {"type": "infra",   "prompt": "Что изменилось в Петербурге: транспорт, тарифы, благоустройство"},
    "19": {"type": "fact",    "prompt": "Интересный факт или статистика о Санкт-Петербурге"},
    "21": {"type": "evening", "prompt": "Вечерний Петербург: идея для прогулки или вечернего события"},
}

FALLBACK_TOPICS = {
    "afisha": ["Рождественская ярмарка на Дворцовой, Манежной и Московской площадях — работает до 10 января, вход свободный", "Выставка Айвазовского в Русском музее — продлена до мая 2027 года"],
    "news": ["Трамвай до Славянки официально запущен — дорога до метро занимает вдвое меньше времени", "Тарифы на ЗСД снижены для автомобилей с транспондером на 24 маршрутах"],
    "culture": ["Премьера спектакля «Живет такой парень» в Театре Ленсовета", "Фестиваль Pianissimo в Эрмитаже — фортепианная музыка до февраля"],
    "infra": ["Снижение тарифов на ЗСД — экономия до 50% на популярных маршрутах", "Завершён второй этап трамвайной линии «Славянка» — 11 км новых путей"],
    "fact": ["Население Петербурга — около 5,65 млн человек (данные Петростата на 2026 год)", "В городе более 580 мостов, из них 20 разводных"],
    "evening": ["Вечерняя прогулка по набережным Фонтанки и Мойки — огни и тишина", "Закат у Ростральных колонн — один из лучших видов на Неву"],
}

EMOJI = {"afisha": "🎭", "news": "📰", "culture": "🎨", "infra": "🚋", "fact": "🧊", "evening": "🌆"}

def generate_text(rubric_type, topic):
    prompt = f"""Ты — редактор Telegram-канала о Санкт-Петербурге.
Напиши красивый пост на тему: «{topic}».
Стиль: живой, дружелюбный. Объем: 500-700 символов.
Структура: Заголовок, 2 абзаца сути, вопрос к читателям в конце.
Эмодзи: 2-3 штуки. Хештеги: #спб #петербург #{rubric_type}"""

    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_KEY}"},
            json={"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "temperature": 0.85},
            timeout=30,
        )
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"Ошибка текста: {e}")
        return f"{EMOJI[rubric_type]} {topic}\n\nА что вы думаете? 👇\n\n#спб"

def generate_image(topic):
    try:
        en_prompt = f"Saint Petersburg Russia, {topic[:100]}, photorealistic, beautiful, no text"
        url = f"https://image.pollinations.ai/prompt/{quote(en_prompt)}?width=1024&height=1024&nologo=true"
        img_data = requests.get(url, timeout=60).content
        if len(img_data) < 5000: return None
        filename = "temp_post.jpg"
        with open(filename, "wb") as f:
            f.write(img_data)
        return filename
    except:
        return None

def send_to_telegram(text, img=None):
    if not 9006325385:AAFk_QlwN6UAIndt1I6zTEUbuJqFg-cbjH4 or not -1005899827517: return
    # Отправляем с фото
    if img:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendPhoto"
        with open(img, "rb") as photo:
            resp = requests.post(url, data={"chat_id": TG_CHANNEL, "caption": text, "parse_mode": "HTML"}, files={"photo": photo})
    # Или просто текстом
    else:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
        resp = requests.post(url, data={"chat_id": TG_CHANNEL, "text": text, "parse_mode": "HTML"})

    if resp.json().get("ok"):
        print("✅ Отправлено!")
    else:
        print(f"❌ Ошибка: {resp.text}")

def main():
    import sys
    hour = sys.argv[1].zfill(2) if len(sys.argv) > 1 else f"{(datetime.now(timezone.utc).hour + 3) % 24:02d}"
    rubric = RUBRICS.get(hour)
    if not rubric: return

    print(f"=== Запуск на {hour}:00 ===")
    topic = random.choice(FALLBACK_TOPICS[rubric["type"]])
    
    post_text = generate_text(rubric["type"], topic)
    img_path = generate_image(post_text[:150])
    
    send_to_telegram(post_text, img_path)
    
    if img_path and os.path.exists(img_path):
        os.remove(img_path)

if __name__ == "__main__":
    main()
