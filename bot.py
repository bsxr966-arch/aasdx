import telebot
from telebot import types
import sqlite3
import secrets
import string
import time
from datetime import datetime

BOT_TOKEN = "8871228631:AAGJB3pUJGPaY5Q_l0WlCA7AB7_NVcBT39k"

bot = telebot.TeleBot(BOT_TOKEN)

conn = sqlite3.connect("licenses.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS licenses (
    key TEXT PRIMARY KEY,
    hwid TEXT DEFAULT NULL,
    expires_at REAL DEFAULT NULL,
    created_at REAL NOT NULL,
    created_by INTEGER NOT NULL
)
""")
conn.commit()

user_states = {}

def generate_key(length=24):
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def parse_duration(text):
    text = text.strip().lower()
    now = time.time()
    if text in ("life", "lifetime", "forever", "0"):
        return None
    if text.endswith("d"):
        return now + int(text[:-1]) * 86400
    if text.endswith("m"):
        return now + int(text[:-1]) * 30 * 86400
    if text.endswith("y"):
        return now + int(text[:-1]) * 365 * 86400
    if text.endswith("h"):
        return now + int(text[:-1]) * 3600
    try:
        return now + int(text) * 86400
    except:
        return None

def format_expiry(expires_at):
    if expires_at is None:
        return "دائم"
    remaining = expires_at - time.time()
    if remaining <= 0:
        return "منتهي"
    days = int(remaining // 86400)
    hours = int((remaining % 86400) // 3600)
    parts = []
    if days > 0:
        parts.append(f"{days} يوم")
    if hours > 0:
        parts.append(f"{hours} ساعة")
    return ' '.join(parts) if parts else "اقل من ساعة"

@bot.message_handler(commands=["start"])
def start_handler(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("انشاء مفتاح 30 يوم")
    btn2 = types.KeyboardButton("انشاء مفتاح 3 شهور")
    btn3 = types.KeyboardButton("انشاء مفتاح دائم")
    btn4 = types.KeyboardButton("حذف مفتاح")
    btn5 = types.KeyboardButton("عرض المفاتيح")
    btn6 = types.KeyboardButton("معلومات مفتاح")
    btn7 = types.KeyboardButton("اعادة تعيين HWID")
    markup.add(btn1, btn2, btn3, btn4, btn5, btn6, btn7)
    bot.reply_to(message, "اهلا بك في بوت التراخيص - اختر من الازرار بالاسفل", reply_markup=markup)

# ===== معالجة الأزرار =====
@bot.message_handler(func=lambda message: message.text == "انشاء مفتاح 30 يوم")
def btn_gen_30d(message):
    key = generate_key()
    expires_at = parse_duration("30d")
    c = conn.cursor()
    c.execute("INSERT INTO licenses (key, expires_at, created_at, created_by) VALUES (?, ?, ?, ?)",
              (key, expires_at, time.time(), message.chat.id))
    conn.commit()
    bot.reply_to(message, f"تم انشاء المفتاح لمدة 30 يوم:\n<code>{key}</code>", parse_mode="HTML")

@bot.message_handler(func=lambda message: message.text == "انشاء مفتاح 3 شهور")
def btn_gen_3m(message):
    key = generate_key()
    expires_at = parse_duration("3m")
    c = conn.cursor()
    c.execute("INSERT INTO licenses (key, expires_at, created_at, created_by) VALUES (?, ?, ?, ?)",
              (key, expires_at, time.time(), message.chat.id))
    conn.commit()
    bot.reply_to(message, f"تم انشاء المفتاح لمدة 3 شهور:\n<code>{key}</code>", parse_mode="HTML")

@bot.message_handler(func=lambda message: message.text == "انشاء مفتاح دائم")
def btn_gen_life(message):
    key = generate_key()
    expires_at = parse_duration("life")
    c = conn.cursor()
    c.execute("INSERT INTO licenses (key, expires_at, created_at, created_by) VALUES (?, ?, ?, ?)",
              (key, expires_at, time.time(), message.chat.id))
    conn.commit()
    bot.reply_to(message, f"تم انشاء مفتاح دائم:\n<code>{key}</code>", parse_mode="HTML")

@bot.message_handler(func=lambda message: message.text == "حذف مفتاح")
def btn_delete(message):
    user_states[message.chat.id] = "awaiting_delete_key"
    bot.send_message(message.chat.id, "ارسل المفتاح الذي تريد حذفه:")

@bot.message_handler(func=lambda message: message.text == "عرض المفاتيح")
def btn_list(message):
    c = conn.cursor()
    c.execute("SELECT key, expires_at FROM licenses ORDER BY created_at DESC LIMIT 30")
    rows = c.fetchall()
    if not rows:
        bot.reply_to(message, "لا توجد تراخيص")
        return
    lines = ["اخر 30 ترخيص:\n"]
    for key, expires_at in rows:
        lines.append(f"- <code>{key}</code> -- {format_expiry(expires_at)}")
    bot.reply_to(message, "\n".join(lines), parse_mode="HTML")

@bot.message_handler(func=lambda message: message.text == "معلومات مفتاح")
def btn_info(message):
    user_states[message.chat.id] = "awaiting_info_key"
    bot.send_message(message.chat.id, "ارسل المفتاح لعرض معلوماته:")

@bot.message_handler(func=lambda message: message.text == "اعادة تعيين HWID")
def btn_reset(message):
    user_states[message.chat.id] = "awaiting_reset_key"
    bot.send_message(message.chat.id, "ارسل المفتاح لاعادة تعيين HWID:")

# ===== معالجة النصوص المرسلة (الانتظار) =====
@bot.message_handler(func=lambda message: message.chat.id in user_states)
def handle_states(message):
    chat_id = message.chat.id
    state = user_states[chat_id]
    text = message.text.strip().upper()

    if state == "awaiting_delete_key":
        c = conn.cursor()
        c.execute("DELETE FROM licenses WHERE key = ?", (text,))
        conn.commit()
        changed = c.rowcount
        if changed:
            bot.reply_to(message, f"تم حذف المفتاح <code>{text}</code>", parse_mode="HTML")
        else:
            bot.reply_to(message, "المفتاح غير موجود")
        user_states.pop(chat_id, None)

    elif state == "awaiting_info_key":
        c = conn.cursor()
        c.execute("SELECT * FROM licenses WHERE key = ?", (text,))
        row = c.fetchone()
        if not row:
            bot.reply_to(message, "المفتاح غير موجود")
        else:
            key, hwid, expires_at, created_at, created_by = row
            expiry_str = format_expiry(expires_at)
            hwid_str = hwid if hwid else "غير مرتبط"
            created_str = datetime.fromtimestamp(created_at).strftime("%Y-%m-%d %H:%M")
            msg = f"المفتاح: <code>{key}</code>\nHWID: {hwid_str}\nالمدة: {expiry_str}\nتاريخ الانشاء: {created_str}\nتم بواسطة: {created_by}"
            bot.reply_to(message, msg, parse_mode="HTML")
        user_states.pop(chat_id, None)

    elif state == "awaiting_reset_key":
        c = conn.cursor()
        c.execute("UPDATE licenses SET hwid = NULL WHERE key = ?", (text,))
        conn.commit()
        changed = c.rowcount
        if changed:
            bot.reply_to(message, f"تم اعادة تعيين HWID للمفتاح <code>{text}</code>", parse_mode="HTML")
        else:
            bot.reply_to(message, "المفتاح غير موجود")
        user_states.pop(chat_id, None)

    else:
        bot.reply_to(message, "غير مفهوم")
        user_states.pop(chat_id, None)

# ===== أوامر / (تبقى شغالة) =====
@bot.message_handler(commands=["gen"])
def gen_license(message):
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, "استخدم: /gen 30d  او  /gen 3m  او  /gen life")
        return
    duration_text = args[1]
    expires_at = parse_duration(duration_text)
    if expires_at is None and duration_text.lower() not in ("life", "lifetime", "forever", "0"):
        bot.reply_to(message, "مدة غير صالحة")
        return
    key = generate_key()
    c = conn.cursor()
    c.execute("INSERT INTO licenses (key, expires_at, created_at, created_by) VALUES (?, ?, ?, ?)",
              (key, expires_at, time.time(), message.chat.id))
    conn.commit()
    expiry_str = format_expiry(expires_at)
    bot.reply_to(message, f"تم انشاء المفتاح:\n<code>{key}</code>\nالمدة: {expiry_str}", parse_mode="HTML")

@bot.message_handler(commands=["info"])
def info_license(message):
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, "استخدم: /info KEY")
        return
    key = args[1].upper()
    c = conn.cursor()
    c.execute("SELECT * FROM licenses WHERE key = ?", (key,))
    row = c.fetchone()
    if not row:
        bot.reply_to(message, "المفتاح غير موجود")
        return
    key, hwid, expires_at, created_at, created_by = row
    expiry_str = format_expiry(expires_at)
    hwid_str = hwid if hwid else "غير مرتبط"
    created_str = datetime.fromtimestamp(created_at).strftime("%Y-%m-%d %H:%M")
    msg = f"المفتاح: <code>{key}</code>\nHWID: {hwid_str}\nالمدة: {expiry_str}\nتاريخ الانشاء: {created_str}\nتم بواسطة: {created_by}"
    bot.reply_to(message, msg, parse_mode="HTML")

@bot.message_handler(commands=["reset"])
def reset_hwid(message):
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, "استخدم: /reset KEY")
        return
    key = args[1].upper()
    c = conn.cursor()
    c.execute("UPDATE licenses SET hwid = NULL WHERE key = ?", (key,))
    conn.commit()
    changed = c.rowcount
    if changed:
        bot.reply_to(message, f"تم اعادة تعيين HWID للمفتاح <code>{key}</code>", parse_mode="HTML")
    else:
        bot.reply_to(message, "المفتاح غير موجود")

@bot.message_handler(commands=["delete"])
def delete_license(message):
    args = message.text.split()
    if len(args) < 2:
        bot.reply_to(message, "استخدم: /delete KEY")
        return
    key = args[1].upper()
    c = conn.cursor()
    c.execute("DELETE FROM licenses WHERE key = ?", (key,))
    conn.commit()
    changed = c.rowcount
    if changed:
        bot.reply_to(message, f"تم حذف المفتاح <code>{key}</code>", parse_mode="HTML")
    else:
        bot.reply_to(message, "المفتاح غير موجود")

@bot.message_handler(commands=["list"])
def list_licenses(message):
    c = conn.cursor()
    c.execute("SELECT key, expires_at FROM licenses ORDER BY created_at DESC LIMIT 30")
    rows = c.fetchall()
    if not rows:
        bot.reply_to(message, "لا توجد تراخيص")
        return
    lines = ["اخر 30 ترخيص:\n"]
    for key, expires_at in rows:
        lines.append(f"- <code>{key}</code> -- {format_expiry(expires_at)}")
    bot.reply_to(message, "\n".join(lines), parse_mode="HTML")

print("Bot is running...")
bot.polling(none_stop=True)