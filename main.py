import os
import re
import time
import random
import json
import requests
from datetime import datetime, timezone

# ============ НАСТРОЙКИ ============
TG_TOKEN = os.getenv("TG_BOT_TOKEN")
TG_CHANNEL = os.getenv("TG_CHANNEL_ID")
GROQ_KEY = os.getenv("GROQ_API_KEY")

# Файл, где мы будем хранить историю отправленных постов (чтобы не было повторов)
HISTORY_FILE = "history.json"

# Рубрики по времени (МСК)
RUBRICS = {
    "08": {"type": "afisha",  "prompt": "Афиша Санкт-Петербурга: интересное событие, выставка или концерт на сегодня"},
    "12": {"type": "news",    "prompt": "Городские новости Санкт-Петербурга: что важного произошло"},
    "14": {"type": "culture", "prompt": "Культурное событие Петербурга: театр, фестиваль или выставка"},
    "17": {"type": "infra",   "prompt": "Что изменилось в Петербурге: транспорт, тарифы, благоустройство"},
    "19": {"type": "fact",    "prompt": "Интересный факт или статистика о Санкт-Петербурге"},
    "21": {"type": "evening", "prompt": "Вечерний Петербург: идея для прогулки или вечернего события"},
}

# Запрещенные слова (реклама, мусор)
BAN_WORDS = ["реклама", "купить", "акция", "скидка", "продажа", "магазин", "заказать", "доставка", "цена", "тарифы", "услуги"]

# Пул тем-заглушек (расширенный, если парсинг не сработал)
FALLBACK_TOPICS = {
    "afisha": [
        "Рождественская ярмарка на Дворцовой, Манежной и Московской площадях — работает до 10 января, вход свободный",
        "Выставка Айвазовского в Русском музее — продлена до мая 2027 года",
        "Балет «Щелкунчик» в Мариинском театре — классика новогоднего Петербурга",
        "Фестиваль «Площадь Искусств» — концерты до 25 декабря в Филармонии",
        "Каток в Новой Голландии открыт — музыка, огни и горячий чай",
        "Выставка «Мир искусства» в Русском музее — шедевры начала XX века",
        "Концерт «Виртуозы Москвы» в Большом зале Филармонии",
        "Новогоднее шоу на Дворцовой площади — свет, музыка и фейерверк"
    ],
    "news": [
        "Трамвай до Славянки официально запущен — дорога до метро занимает вдвое меньше времени",
        "Тарифы на ЗСД снижены для автомобилей с транспондером на 24 маршрутах",
        "Станция метро «Броневая» перешла на новый этап работ",
        "Петербург и Вологодская область договорились о сотрудничестве в туризме",
        "В Петербурге открыли новый сквер на набережной реки Смоленки",
        "На Васильевском острове отремонтировали фасады исторических зданий",
        "Петербург вошел в топ-5 городов России по качеству городской среды",
        "Аэропорт Пулково запустил новые прямые рейсы в Азию"
    ],
    "culture": [
        "Премьера спектакля «Живет такой парень» в Театре Ленсовета",
        "Выставка «Серебряный клад Тиверского городка» открылась в Кунсткамере",
        "Фестиваль Pianissimo в Эрмитаже — фортепианная музыка до февраля",
        "Выставка «Изразцы Великого Новгорода» в Петропавловской крепости",
        "В Эрмитаже открылась выставка современного искусства «Новые имена»",
        "Александринский театр представил новую постановку «Ревизор»",
        "Музей Фаберже открыл выставку ювелирного искусства XIX века",
        "Фестиваль уличного искусства «Арт-Остров» пройдет на Васильевском"
    ],
    "infra": [
        "Снижение тарифов на ЗСД — экономия до 50% на популярных маршрутах",
        "Завершён второй этап трамвайной линии «Славянка» — 11 км новых путей",
        "Дополнительные 10 млрд рублей направлены на строительство метро",
        "Новый этап работ на станции «Броневая» — что изменится для пассажиров",
        "В Петербурге обновили парк автобусов на 100 машин",
        "Открыто движение по новому мосту через реку Охта",
        "На Лиговском проспекте завершили реконструкцию трамвайных путей",
        "В Приморском районе построят новую поликлинику"
    ],
    "fact": [
        "Население Петербурга — около 5,65 млн человек (данные Петростата на 2026 год)",
        "В городе более 580 мостов, из них 20 разводных",
        "Белые ночи длятся с 25 мая по 17 июля — почти 19 часов светлого времени",
        "Петербург занимает 1,4 тыс. кв. км, а внутренние воды — около 10% территории",
        "Петербург — единственный город в мире, где есть метро с платформами закрытого типа на всех станциях",
        "В Петербурге более 200 музеев и 80 театров",
        "Средняя температура зимой в Петербурге — около -5°C, но бывают и морозы до -25°C",
        "Самый высокий небоскреб в Петербурге — Лахта Центр (462 метра)"
    ],
    "evening": [
        "Вечерняя прогулка по набережным Фонтанки и Мойки — огни и тишина",
        "Концерт при свечах во Дворце Кваренги — рок-хиты в симфонической обработке",
        "Органное шоу «Призрак Оперы» в Петрикирхе — атмосфера и музыка",
        "Закат у Ростральных колонн — один из лучших видов на Неву",
        "Ночная экскурсия по разводным мостам с борта катера",
        "Джазовый вечер в клубе «Грибоедов» — живая музыка и атмосфера",
        "Прогулка по крышам Петербурга с видом на Исаакиевский собор",
        "Вечерний спектакль в Театре имени Комиссаржевской"
    ],
}

# Эмодзи для рубрик
EMOJI = {
    "afisha": "🎭", "news": "📰", "culture": "🎨",
    "infra": "🚋", "fact": "🧊", "evening": "🌆",
}

# ============ РАБОТА С ИСТОРИЕЙ (чтобы не было повторов) ============
def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(history):
    # Оставляем только последние 100 записей, чтобы файл не разрастался
    history = history[-100:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

def is_ad(text):
    """Проверяет, есть ли в тексте рекламные слова"""
    text_lower = text.lower()
    return any(word in text_lower for word in BAN_WORDS)

# ============ ГЕНЕРАЦИЯ ТЕКСТА ============
def generate_text(rubric_type: str, topic_hint: str = "") -> str:
    if not topic_hint:
        pool = FALLBACK_TOPICS.get(rubric_type, FALLBACK_TOPICS["news"])
        topic_hint = random.choice(pool)

    prompt = f"""Ты — редактор Telegram-канала о Санкт-Петербурге.
Напиши пост на тему: «{topic_hint}».
Стиль: живой, дружелюбный, без официоза.
Длина: 500–700 символов.
Структура: заголовок, 2 абзаца, вопрос или призыв в конце.
Эмодзи: 1–2 по смыслу. Без markdown. Хештеги: #спб #петербург #{rubric_type}"""

    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_KEY}"},
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.85,
            },
            timeout=30,
        )
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"Text error: {e}")
        return f"{EMOJI.get(rubric_type, '📰')} {topic_hint}\n\nПодробности скоро. #спб"


# ============ ГЕНЕРАЦИЯ КАРТИНКИ ============
def generate_image(topic: str) -> str | None:
    try:
        from urllib.parse import quote
        en_prompt = f"Saint Petersburg Russia, {topic[:100]}, photorealistic, beautiful, no text"
        url = f"https://image.pollinations.ai/prompt/{quote(en_prompt)}?width=1024&height=1024&nologo=true"
        img_data = requests.get(url, timeout=60).content
        filename = "temp_post.jpg"
        with open(filename, "wb") as f:
            f.write(img_data)
        if len(img_data) < 5000:
            return None
        return filename
    except Exception as e:
        print(f"Image error: {e}")
        return None


# ============ ОТПРАВКА В TELEGRAM ============
def send_post(text: str, image_path: str | None = None):
    if not TG_TOKEN or not TG_CHANNEL:
        print("Нет TG_BOT_TOKEN или TG_CHANNEL_ID")
        return

    if image_path:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendPhoto"
        with open(image_path, "rb") as photo:
            resp = requests.post(url, data={
                "chat_id": TG_CHANNEL, "caption": text, "parse_mode": "HTML"
            }, files={"photo": photo}, timeout=30)
    else:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
        resp = requests.post(url, data={
            "chat_id": TG_CHANNEL, "text": text, "disable_web_page_preview": True
        }, timeout=30)

    if resp.json().get("ok"):
        print("✅ Отправлено")
    else:
        print(f"❌ Ошибка: {resp.text}")


# ============ ГЛАВНАЯ ============
def main():
    import sys
    # Определяем час (МСК = UTC+3)
    if len(sys.argv) > 1:
        hour = sys.argv[1].zfill(2)
    else:
        hour = f"{(datetime.now(timezone.utc).hour + 3) % 24:02d}"

    rubric = RUBRICS.get(hour)
    if not rubric:
        print(f"Нет рубрики для часа {hour}")
        return

    print(f"=== {hour}:00 — {rubric['type']} ===")

    history = load_history()
    topic_hint = ""

    # 1. Пытаемся спарсить заголовок с сайта
    try:
        if rubric["type"] in ("afisha", "culture", "evening"):
            r = requests.get("https://visit-petersburg.ru/event/", timeout=10,
                             headers={"User-Agent": "Mozilla/5.0"})
            titles = re.findall(r'<h[23][^>]*>([^<]{20,80})</h[23]>', r.text)
            # Фильтруем рекламу и уже отправленные
            titles = [t.strip() for t in titles if not is_ad(t) and t.strip() not in history]
            if titles:
                topic_hint = random.choice(titles)
        elif rubric["type"] in ("news", "infra"):
            r = requests.get("https://spbdnevnik.ru/", timeout=10,
                             headers={"User-Agent": "Mozilla/5.0"})
            titles = re.findall(r'<h[23][^>]*>([^<]{20,80})</h[23]>', r.text)
            titles = [t.strip() for t in titles if not is_ad(t) and t.strip() not in history]
            if titles:
                topic_hint = random.choice(titles)
    except Exception as e:
        print(f"Scrape skip: {e}")

    # 2. Если парсинг не дал результатов или все темы уже были, берем из заглушек
    if not topic_hint:
        pool = FALLBACK_TOPICS.get(rubric["type"], [])
        # Оставляем только те темы, которых нет в истории
        available_topics = [t for t in pool if t not in history]
        
        if available_topics:
            topic_hint = random.choice(available_topics)
        else:
            # Если все темы из пула уже были, берем любую (или можно сбрасывать историю)
            print("Все темы из пула использованы, берем случайную.")
            topic_hint = random.choice(pool)

    # 3. Генерация текста
    post_text = generate_text(rubric["type"], topic_hint)
    print(f"Тема: {topic_hint}")
    print(f"Текст: {len(post_text)} симв.")

    # 4. Генерация картинки
    img = generate_image(post_text[:200])
    print(f"Картинка: {'да' if img else 'нет'}")

    # 5. Отправка
    send_post(post_text, img)

    # 6. Сохраняем тему в историю, чтобы она больше не попадалась
    history.append(topic_hint)
    save_history(history)

    # 7. Уборка
    if img and os.path.exists(img):
        os.remove(img)


if __name__ == "__main__":
    main()
