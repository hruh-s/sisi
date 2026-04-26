import telebot
from telebot import types
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from db import (
    init_db, add_record, get_today, get_month, get_all,
    set_rate, get_rate, add_expense, get_all_expenses
)

TOKEN = "8748478060:AAHJrK2QO1lHWiS627DjNYhK30vDKHPGrec"
YOUR_CHAT_ID = 7812857304  # вставь свой chat_id

bot = telebot.TeleBot(TOKEN)
init_db()

user_state = {}

# ---------- категории расходов (автоопределение) ----------

CATEGORIES = {
    "🍔 Еда": ["еда", "обед", "завтрак", "ужин", "бургер", "пицца", "суши", "продукты"],
    "🚌 Транспорт": ["проезд", "автобус", "такси", "транспорт", "билет", "метро"],
    "🛠 Инструменты": ["инструмент", "дрель", "молоток", "шуруповерт", "инструменты"],
    "🛒 Покупки": ["магазин", "покупка", "одежда", "обувь", "товар"],
}

DEFAULT_CATEGORY = "🧾 Другое"


def detect_category(description: str) -> str:
    text = description.lower()
    for cat, keywords in CATEGORIES.items():
        for k in keywords:
            if k in text:
                return cat
    return DEFAULT_CATEGORY

# ---------- клавиатуры ----------

def yes_no_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add("✅ Да", "❌ Нет")
    return kb

def main_menu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("📅 Сегодня", "📆 Месяц", "📈 Всё")
    kb.add("🗓 Добавить прошедший день")
    kb.add("💸 Добавить расход", "📊 Расходы")
    kb.add("⚙ Изменить ставку")
    return kb

# ---------- ежедневный вопрос ----------

def ask_daily():
    bot.send_message(YOUR_CHAT_ID, "Ты работал сегодня?", reply_markup=yes_no_kb())

scheduler = BackgroundScheduler()
scheduler.add_job(ask_daily, "cron", hour=9, minute=0)
scheduler.start()

# ---------- команды ----------

@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "Привет! Я считаю твои рабочие часы и расходы.",
        reply_markup=main_menu()
    )

@bot.message_handler(commands=["today"])
def today_cmd(message):
    today = datetime.now().strftime("%Y-%m-%d")
    row = get_today(today)
    if row:
        bot.send_message(message.chat.id, f"Сегодня: {row[0]} ч, ставка {row[1]}, зарплата {row[2]}")
    else:
        bot.send_message(message.chat.id, "Сегодня ещё нет записи.")

@bot.message_handler(commands=["month"])
def month_cmd(message):
    month = datetime.now().strftime("%Y-%m")
    row = get_month(month)
    bot.send_message(message.chat.id, f"Месяц: {row[0] or 0} ч, зарплата {row[1] or 0}")

@bot.message_handler(commands=["all"])
def all_cmd(message):
    row = get_all()
    bot.send_message(message.chat.id, f"Всего: {row[0] or 0} ч, зарплата {row[1] or 0}")

# ---------- обработка текста ----------

@bot.message_handler(func=lambda m: True)
def handle_message(message):
    text = message.text
    low = text.lower()
    chat_id = message.chat.id

    # меню
    if text == "📅 Сегодня":
        today_cmd(message)
        return
    if text == "📆 Месяц":
        month_cmd(message)
        return
    if text == "📈 Всё":
        all_cmd(message)
        return

    if text == "⚙ Изменить ставку":
        user_state[chat_id] = {"step": "new_rate"}
        bot.send_message(chat_id, "Введи новую ставку:")
        return

    if text == "🗓 Добавить прошедший день":
        user_state[chat_id] = {"step": "past_date"}
        bot.send_message(chat_id, "Введи дату прошедшего дня в формате YYYY-MM-DD:")
        return

    if text == "💸 Добавить расход":
        user_state[chat_id] = {"step": "expense_amount"}
        bot.send_message(chat_id, "Введи сумму расхода:")
        return

    if text == "📊 Расходы":
        show_expenses(chat_id)
        return

    # изменение ставки
    if chat_id in user_state and user_state[chat_id].get("step") == "new_rate":
        try:
            rate = float(low.replace(",", "."))
            set_rate(rate)
            bot.send_message(chat_id, f"Ставка обновлена: {rate}", reply_markup=main_menu())
            user_state.pop(chat_id)
        except:
            bot.send_message(chat_id, "Введи число.")
        return

    # прошедший день: дата
    if chat_id in user_state and user_state[chat_id].get("step") == "past_date":
        try:
            datetime.strptime(low, "%Y-%m-%d")
            user_state[chat_id]["past_date"] = low
            user_state[chat_id]["step"] = "past_hours"
            bot.send_message(chat_id, "Сколько часов ты тогда работал?")
        except:
            bot.send_message(chat_id, "Неверный формат. Пример: 2026-04-26")
        return

    # прошедший день: часы
    if chat_id in user_state and user_state[chat_id].get("step") == "past_hours":
        try:
            hours = float(low.replace(",", "."))
            user_state[chat_id]["past_hours"] = hours
            rate = get_rate()
            if rate:
                date = user_state[chat_id]["past_date"]
                salary = add_record(date, hours, rate)
                bot.send_message(
                    chat_id,
                    f"Записал прошедший день {date}: {hours} ч × {rate} = {salary}",
                    reply_markup=main_menu()
                )
                user_state.pop(chat_id)
            else:
                user_state[chat_id]["step"] = "past_rate"
                bot.send_message(chat_id, "Какая ставка была в тот день?")
        except:
            bot.send_message(chat_id, "Введи число.")
        return

    # прошедший день: ставка
    if chat_id in user_state and user_state[chat_id].get("step") == "past_rate":
        try:
            rate = float(low.replace(",", "."))
            hours = user_state[chat_id]["past_hours"]
            date = user_state[chat_id]["past_date"]
            salary = add_record(date, hours, rate)
            bot.send_message(
                chat_id,
                f"Записал прошедший день {date}: {hours} ч × {rate} = {salary}",
                reply_markup=main_menu()
            )
            user_state.pop(chat_id)
        except:
            bot.send_message(chat_id, "Введи число.")
        return

    # расходы: сумма
    if chat_id in user_state and user_state[chat_id].get("step") == "expense_amount":
        try:
            amount = float(low.replace(",", "."))
            user_state[chat_id]["expense_amount"] = amount
            user_state[chat_id]["step"] = "expense_desc"
            bot.send_message(chat_id, "Напиши, на что ушли деньги (описание):")
        except:
            bot.send_message(chat_id, "Введи число.")
        return

    # расходы: описание
    if chat_id in user_state and user_state[chat_id].get("step") == "expense_desc":
        desc = text.strip()
        amount = user_state[chat_id]["expense_amount"]
        date = datetime.now().strftime("%Y-%m-%d")
        category = detect_category(desc)
        add_expense(date, amount, desc, category)
        bot.send_message(
            chat_id,
            f"Записал расход: {amount} — {category} — {desc}",
            reply_markup=main_menu()
        )
        user_state.pop(chat_id)
        return

    # основной вопрос: работал ли сегодня
    if low in ["да", "нет", "✅ да", "❌ нет"]:
        is_yes = "да" in low
        if not is_yes:
            user_state[chat_id] = {"step": "work_later"}
            bot.send_message(chat_id, "Будешь сегодня работать?", reply_markup=yes_no_kb())
            return

        user_state[chat_id] = {"step": "hours"}
        bot.send_message(chat_id, "Сколько часов работал?", reply_markup=types.ReplyKeyboardRemove())
        return

    # ответ на "будешь сегодня работать?"
    if chat_id in user_state and user_state[chat_id].get("step") == "work_later":
        if "нет" in low:
            bot.send_message(chat_id, "Хорошо, отмечаю выходной.", reply_markup=main_menu())
            user_state.pop(chat_id)
            return
        if "да" in low:
            user_state[chat_id] = {"step": "hours"}
            bot.send_message(chat_id, "Сколько часов работал?", reply_markup=types.ReplyKeyboardRemove())
            return

    # ввод часов (сегодня)
    if chat_id in user_state and user_state[chat_id].get("step") == "hours":
        try:
            hours = float(low.replace(",", "."))
            user_state[chat_id]["hours"] = hours
            rate = get_rate()
            if rate:
                today = datetime.now().strftime("%Y-%m-%d")
                salary = add_record(today, hours, rate)
                bot.send_message(
                    chat_id,
                    f"Записал: {hours} ч × {rate} = {salary}",
                    reply_markup=main_menu()
                )
                user_state.pop(chat_id)
            else:
                user_state[chat_id]["step"] = "rate"
                bot.send_message(chat_id, "Какая ставка?")
        except:
            bot.send_message(chat_id, "Введи число.")
        return

    # ввод ставки (если нет фиксированной)
    if chat_id in user_state and user_state[chat_id].get("step") == "rate":
        try:
            rate = float(low.replace(",", "."))
            hours = user_state[chat_id]["hours"]
            today = datetime.now().strftime("%Y-%m-%d")
            salary = add_record(today, hours, rate)
            bot.send_message(
                chat_id,
                f"Записал: {hours} ч × {rate} = {salary}",
                reply_markup=main_menu()
            )
            user_state.pop(chat_id)
        except:
            bot.send_message(chat_id, "Введи число.")
        return


def show_expenses(chat_id: int):
    rows = get_all_expenses()
    if not rows:
        bot.send_message(chat_id, "Пока нет записанных расходов.")
        return

    grouped = {}
    total = 0.0
    for date, amount, desc, category in rows:
        total += amount
        grouped.setdefault(category, [])
        grouped[category].append((date, amount, desc))

    lines = ["📊 Расходы:"]
    for category, items in grouped.items():
        lines.append(f"\n{category}:")
        for date, amount, desc in items:
            lines.append(f"{date} — {amount} — {desc}")

    lines.append(f"\nИТОГО: {round(total, 2)}")
    bot.send_message(chat_id, "\n".join(lines))

bot.infinity_polling()
