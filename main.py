import os
import random
import requests
from datetime import datetime, timezone

# Берет токены из секретов GitHub
TG_TOKEN = "9006325385:AAFk_QlwN6UAIndt1I6zTEUbuJqFg-cbjH4"
TG_CHANNEL = "-1005899827517"

RUBRICS = {
    "08": {"type": "afisha",  "prompt": "Афиша Санкт-Петербурга"},
    "12": {"type": "news",    "prompt": "Городские новости"},
    "14": {"type": "culture", "prompt": "Культурное событие"},
    "17": {"type": "infra",   "prompt": "Изменения в инфраструктуре"},
    "19": {"type": "fact",    "prompt": "Интересный факт"},
    "21": {"type": "evening", "prompt": "Вечерний Петербург"},
}

TOPICS = {
    "afisha": ["Рождественская ярмарка на Дворцовой площади", "Выставка Айвазовского в Русском музее", "Балет «Щелкунчик» в Мариинском театре"],
    "news": ["Трамвай до Славянки официально запущен", "Тарифы на ЗСД снижены", "Станция метро «Броневая» обновляется"],
    "culture": ["Премьера в Театре Ленсовета", "Выставка в Кунсткамере", "Фестиваль Pianissimo в Эрмитаже"],
    "infra": ["Снижение тарифов на ЗСД", "Новые трамвайные пути в Славянке", "Ремонт станции метро"],
    "fact": ["Население Петербурга — 5,65 млн человек", "В городе 580 мостов", "Белые ночи длятся 19 часов"],
    "evening": ["Прогулка по Фонтанке", "Концерт при свечах", "Закат у Ростральных колонн"],
}

EMOJI = {"afisha": "🎭", "news": "📰", "culture": "🎨", "infra": "🚋", "fact": "🧊", "evening": "🌆"}

def send_to_telegram(text):
    if not TG_TOKEN or not TG_CHANNEL:
        print("Ошибка: не заданы секреты TG_BOT_TOKEN или TG_CHANNEL_ID в GitHub")
        return

    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    payload = {"chat_id": TG_CHANNEL, "text": text, "disable_web_page_preview": True}
    
    response = requests.post(url, data=payload, timeout=30)
    if response.status_code == 200:
        print("✅ Пост отправлен!")
    else:
        print(f"❌ Ошибка Telegram: {response.text}")

def main():
    import sys
    if len(sys.argv) > 1:
        hour = sys.argv[1].zfill(2)
    else:
        hour = f"{(datetime.now(timezone.utc).hour + 3) % 24:02d}"

    rubric = RUBRICS.get(hour)
    if not rubric:
        print(f"Нет рубрики для часа {hour}")
        return

    print(f"=== {hour}:00 — {rubric['type']} ===")
    
    topic = random.choice(TOPICS.get(rubric["type"], ["Новости Петербурга"]))
    emoji = EMOJI.get(rubric["type"], "📰")
    
    post_text = f"{emoji} <b>{rubric['prompt']}</b>\n\n{topic}\n\nА что вы думаете? 👇\n\n#спб #петербург"

    send_to_telegram(post_text)

if __name__ == "__main__":
    main()
