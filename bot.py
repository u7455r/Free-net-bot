import os
import json
import time
import threading
from datetime import datetime
from flask import Flask
import telebot
from telebot import types

# ================= CONFIGURATION =================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8554794071:AAGolxqNKcXR_AinyGW1b5h5lsaIwn2deBM")
SUPER_ADMIN_ID = 8298133943
SECOND_ADMIN_ID = 8129066193
DB_FILE = "freenet_bot_db.json"

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
app = Flask(__name__)

# ================= DEFAULT DATABASE =================
DEFAULT_BRONZE_FOLDERS = [
    "🇧🇩Http injector Apk Freenet File📁",
    "🇧🇩Suraya Tunnel Freenet File📁",
    "🌐Robi Airtel BYPASS📁",
    "🌐Banglink RYZE BYPASS📁",
    "🇧🇩SSH Custom Freenet File📁",
    "🇧🇩 Http custom Freenet File Only Old apk📁",
    "🇧🇩Netmod Freenet File📁",
    "🇧🇩Dark tunnel Freenet File📁"
]

DEFAULT_SILVER_FOLDERS = [
    "🇸🇬Http Injector VIP Freenet File📁",
    "🇸🇬Surya Tunnel VIP Freenet File📁",
    "🌐Robi Airtel BYPASS VIP File📁",
    "🌐Banglink RYZE BYPASS VIP📁",
    "📁 Netmod VIP Freenet File📁",
    "🇸🇬SSH Custom VIP Freenet File📁",
    "🇸🇬Http custom Freenet VIP File Old apk📁",
    "🇸🇬Dark tunnel VIP Freenet File📁"
]

def load_db():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "users": {},
        "admins": {
            str(SUPER_ADMIN_ID): {"role": "super", "full_access": True},
            str(SECOND_ADMIN_ID): {"role": "sub", "full_access": False}
        },
        "settings": {
            "silver_ref_req": 2,
            "ref_bonus_first5": 10,
            "ref_bonus_after5": 11,
            "support_user": "@rafimhossen",
            "deposit_info": "Payment method এখনো Admin সেট করেননি।",
            "tutorial_video_id": None,
            "tutorial_caption": "🎬 How to Use — Video Tutorial",
            "force_channels": []  # [{"id": "@channel", "link": "https://t.me/channel", "name": "Channel"}]
        },
        "bronze_files": {folder: [] for folder in DEFAULT_BRONZE_FOLDERS},
        "silver_files": {folder: [] for folder in DEFAULT_SILVER_FOLDERS},
        "premium_packages": [],  # [{"id": 1, "name": "...", "price": 200, "file_id": "...", "sold": False}]
        "redeem_codes": {},      # {"CODE123": {"amount": 20, "uses": 1, "used_by": []}}
        "earn_tasks": []         # [{"title": "...", "link": "...", "reward": 5}]
    }

db_lock = threading.Lock()
db = load_db()

def save_db():
    with db_lock:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)

# ================= HELPER FUNCTIONS =================
def is_admin(user_id):
    return str(user_id) in db["admins"]

def has_full_access(user_id):
    if user_id == SUPER_ADMIN_ID:
        return True
    adm = db["admins"].get(str(user_id))
    return bool(adm and adm.get("full_access", False))

def get_user(user_id, name="User", username=""):
    uid = str(user_id)
    if uid not in db["users"]:
        db["users"][uid] = {
            "name": name,
            "username": f"@{username}" if username else "None",
            "bot_balance": 0,
            "ref_balance": 0,
            "referrals": 0,
            "referred_by": None,
            "downloads": [],
            "total_credited": 0,
            "completed_tasks": []
        }
        save_db()
    else:
        db["users"][uid]["name"] = name
        if username:
            db["users"][uid]["username"] = f"@{username}"
    return db["users"][uid]

def check_force_join(user_id):
    if is_admin(user_id):
        return True, []
    missing = []
    for ch in db["settings"]["force_channels"]:
        try:
            member = bot.get_chat_member(ch["id"], user_id)
            if member.status in ["left", "kicked"]:
                missing.append(ch)
        except Exception:
            missing.append(ch)
    return len(missing) == 0, missing

def send_force_join_msg(chat_id, missing):
    markup = types.InlineKeyboardMarkup(row_width=1)
    for ch in missing:
        markup.add(types.InlineKeyboardButton(f"📢 Join {ch.get('name', 'Channel')}", url=ch["link"]))
    markup.add(types.InlineKeyboardButton("✅ Joined / Verify", callback_data="verify_join"))
    bot.send_message(
        chat_id,
        "⚠️ <b>বটটি ব্যবহার করতে হলে নিচের চ্যানেল/গ্রুপগুলোতে জয়েন করতে হবে!</b>\n\nজয়েন করার পর <b>✅ Joined / Verify</b> বাটনে চাপ দিন।",
        reply_markup=markup
    )

def main_menu_keyboard(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("💠 Bronze Free Net", "🆘 Silver Free Net")
    markup.row("💠 Premium Packages")
    markup.row("📁 My Files", "💵 Deposit")
    markup.row("👥 Profile & Balance", "👥 Refer & Earn")
    markup.row("🔑 Redeem Code", "📌 Earn Bot Money")
    markup.row("💠 Leaderboard", "▶️ How to Use")
    if is_admin(user_id):
        markup.row("🙋‍♂️ Support", "👑 Admin Panel")
    else:
        markup.row("🙋‍♂️ Support")
    return markup

def get_all_available_files_summary():
    lines = []
    # Bronze files
    for folder, files in db["bronze_files"].items():
        for f in files:
            lines.append(f"• [Bronze] {f['name']}")
    # Silver files
    for folder, files in db["silver_files"].items():
        for f in files:
            lines.append(f"• [Silver VIP] {f['name']}")
    # Premium files
    for pkg in db["premium_packages"]:
        status = "SOLD" if pkg.get("sold") else f"৳{pkg['price']}"
        lines.append(f"• [Premium] {pkg['name']} ({status})")
    if not lines:
        return "বর্তমানে কোনো ফাইল আপলোড করা নেই।"
    return "\n".join(lines[:20])  # Show up to 20 latest file names

# ================= START & REFERRAL =================
@bot.message_handler(commands=["start"])
def cmd_start(message):
    user_id = message.from_user.id
    name = message.from_user.first_name or "User"
    username = message.from_user.username or ""
    is_new = str(user_id) not in db["users"]
    user = get_user(user_id, name, username)

    # Handle Referral
    args = message.text.split()
    if is_new and len(args) > 1 and args[1].isdigit():
        ref_id = args[1]
        if ref_id != str(user_id) and ref_id in db["users"]:
            user["referred_by"] = ref_id
            ref_user = db["users"][ref_id]
            ref_user["referrals"] += 1
            bonus = (
                db["settings"]["ref_bonus_first5"]
                if ref_user["referrals"] <= 5
                else db["settings"]["ref_bonus_after5"]
            )
            ref_user["ref_balance"] += bonus
            ref_user["total_credited"] += bonus
            save_db()
            try:
                bot.send_message(
                    int(ref_id),
                    f"🎉 <b>নতুন রেফার সফল হয়েছে!</b>\n👤 ইউজার: {name}\n💰 বোনাস যুক্ত হয়েছে: ৳{bonus}"
                )
            except Exception:
                pass

    joined, missing = check_force_join(user_id)
    if not joined:
        send_force_join_msg(message.chat.id, missing)
        return

    ref_req = db["settings"]["silver_ref_req"]
    available_files = get_all_available_files_summary()

    welcome_text = (
        f"👑 <b>Internet Service Bot</b> 🌠\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 স্বাগতম! আপনার প্রয়োজনীয় সার্ভিসটি নিচের মেনু থেকে নির্বাচন করুন।\n"
        f"ফ্রি ইন্টারনেট রবি এয়ারটেল আনলিমিটেড ব্যবহার করুন। এখানে\n\n"
        f"1. 🖤 <b>Bronze</b> তুলনামূলক কম speed ফাইল দেওয়া হবে এবং সবসময় ফাইল নাও পাওয়া যেতে পারে কিন্তু সবাই ব্যবহার করতে পারবে 😁।\n\n"
        f"2. 💟 <b>Silver Freenet</b> ভালো ফাইল দেওয়া হবে বেশি speed কিন্তু public ইউজার যার কারনে ২-৭ দিন পর পর ফাইল change করা লাগবে। <b>{ref_req} রেফার</b> লাইফটাইম ব্যবহার করতে পারবেন 🥰\n\n"
        f"3. 🔥 <b>Premium Freenet</b> আপনাকে বট টাকা দিয়ে কিনতে হবে অথবা task completed অথবা রেফার করে। এইটা জিবি লিমিট থাকবে personal ফাইল নষ্ট হবেনা 😘\n"
        f"🆙 <i>Fast • Secure • Reliable</i>\n\n"
        f"📂 <b>বর্তমানে উপলব্ধ ফাইলসমূহ:</b>\n{available_files}"
    )
    bot.send_message(message.chat.id, welcome_text, reply_markup=main_menu_keyboard(user_id))

@bot.callback_query_handler(func=lambda c: c.data == "verify_join")
def cb_verify_join(call):
    joined, missing = check_force_join(call.from_user.id)
    if joined:
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.send_message(
            call.message.chat.id,
            "✅ ভেরিফিকেশন সফল হয়েছে! নিচের মেনু থেকে সার্ভিস নিন।",
            reply_markup=main_menu_keyboard(call.from_user.id)
        )
    else:
        bot.answer_callback_query(call.id, "❌ আপনি এখনো সব চ্যানেলে জয়েন করেননি!", show_alert=True)

# ================= MAIN MENU HANDLERS =================
@bot.message_handler(func=lambda m: m.text == "💠 Bronze Free Net")
def menu_bronze(message):
    joined, missing = check_force_join(message.from_user.id)
    if not joined:
        return send_force_join_msg(message.chat.id, missing)

    folders = list(db["bronze_files"].keys())
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, folder in enumerate(folders):
        count = len(db["bronze_files"][folder])
        markup.add(types.InlineKeyboardButton(f"{folder} ({count})", callback_data=f"bfolder_{idx}"))

    text = (
        f"🥉 <b>Bronze Free Net</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"Free configuration files\n\n"
        f"📁 Folders: {len(folders)} | Page 1/1\n"
        f"কোনো ফোল্ডারে চাপ দিয়ে ভিতরের ফাইল দেখুন।"
    )
    bot.send_message(message.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("bfolder_"))
def cb_bronze_folder(call):
    idx = int(call.data.split("_")[1])
    folders = list(db["bronze_files"].keys())
    if idx >= len(folders):
        return
    folder_name = folders[idx]
    files = db["bronze_files"][folder_name]
    if not files:
        bot.answer_callback_query(call.id, "⚠️ এই ফোল্ডারে বর্তমানে কোনো ফাইল নেই!", show_alert=True)
        return

    markup = types.InlineKeyboardMarkup(row_width=1)
    for f_idx, f in enumerate(files):
        markup.add(types.InlineKeyboardButton(f"📄 {f['name']}", callback_data=f"getb_{idx}_{f_idx}"))
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="back_bronze"))
    bot.edit_message_text(
        f"📂 <b>{folder_name}</b>\n\nনিচের ফাইলে ক্লিক করে ডাউনলোড করুন:",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data == "back_bronze")
def cb_back_bronze(call):
    folders = list(db["bronze_files"].keys())
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, folder in enumerate(folders):
        count = len(db["bronze_files"][folder])
        markup.add(types.InlineKeyboardButton(f"{folder} ({count})", callback_data=f"bfolder_{idx}"))
    text = (
        f"🥉 <b>Bronze Free Net</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"Free configuration files\n\n"
        f"📁 Folders: {len(folders)} | Page 1/1\n"
        f"কোনো ফোল্ডারে চাপ দিয়ে ভিতরের ফাইল দেখুন।"
    )
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("getb_"))
def cb_get_bronze_file(call):
    _, idx, f_idx = call.data.split("_")
    idx, f_idx = int(idx), int(f_idx)
    folders = list(db["bronze_files"].keys())
    folder_name = folders[idx]
    file_obj = db["bronze_files"][folder_name][f_idx]

    user = get_user(call.from_user.id, call.from_user.first_name, call.from_user.username)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user["downloads"].insert(0, {"name": file_obj["name"], "time": now_str})
    save_db()

    bot.answer_callback_query(call.id, "✅ ফাইল পাঠানো হচ্ছে...")
    bot.send_document(
        call.message.chat.id,
        file_obj["file_id"],
        caption=f"✅ <b>{file_obj['name']}</b>\n📂 Category: Bronze Free Net"
    )

# --- SILVER FREE NET ---
@bot.message_handler(func=lambda m: m.text == "🆘 Silver Free Net")
def menu_silver(message):
    user_id = message.from_user.id
    joined, missing = check_force_join(user_id)
    if not joined:
        return send_force_join_msg(message.chat.id, missing)

    user = get_user(user_id, message.from_user.first_name, message.from_user.username)
    req_refs = db["settings"]["silver_ref_req"]

    if not is_admin(user_id) and user["referrals"] < req_refs:
        bot_username = bot.get_me().username
        ref_link = f"https://t.me/{bot_username}?start={user_id}"
        bot.send_message(
            message.chat.id,
            f"🔒 <b>Silver Free Net লক করা আছে!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"Silver VIP ফাইল নিতে হলে আপনাকে কমপক্ষে <b>{req_refs}টি রেফার</b> করতে হবে।\n\n"
            f"👥 আপনার বর্তমান রেফার: <b>{user['referrals']} / {req_refs}</b>\n"
            f"🔗 আপনার রেফার লিংক:\n<code>{ref_link}</code>"
        )
        return

    folders = list(db["silver_files"].keys())
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, folder in enumerate(folders):
        count = len(db["silver_files"][folder])
        markup.add(types.InlineKeyboardButton(f"{folder} ({count})", callback_data=f"sfolder_{idx}"))

    text = (
        f"🥈 <b>Silver Free Net</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"Silver configuration files\n\n"
        f"📁 Folders: {len(folders)} | Page 1/1\n"
        f"কোনো ফোল্ডারে চাপ দিয়ে ভিতরের ফাইল দেখুন।"
    )
    bot.send_message(message.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("sfolder_"))
def cb_silver_folder(call):
    idx = int(call.data.split("_")[1])
    folders = list(db["silver_files"].keys())
    if idx >= len(folders):
        return
    folder_name = folders[idx]
    files = db["silver_files"][folder_name]
    if not files:
        bot.answer_callback_query(call.id, "⚠️ এই ফোল্ডারে বর্তমানে কোনো VIP ফাইল নেই!", show_alert=True)
        return

    markup = types.InlineKeyboardMarkup(row_width=1)
    for f_idx, f in enumerate(files):
        markup.add(types.InlineKeyboardButton(f"🔥 {f['name']}", callback_data=f"gets_{idx}_{f_idx}"))
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="back_silver"))
    bot.edit_message_text(
        f"📂 <b>{folder_name}</b>\n\nনিচের VIP ফাইলে ক্লিক করে ডাউনলোড করুন:",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data == "back_silver")
def cb_back_silver(call):
    folders = list(db["silver_files"].keys())
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, folder in enumerate(folders):
        count = len(db["silver_files"][folder])
        markup.add(types.InlineKeyboardButton(f"{folder} ({count})", callback_data=f"sfolder_{idx}"))
    text = (
        f"🥈 <b>Silver Free Net</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"Silver configuration files\n\n"
        f"📁 Folders: {len(folders)} | Page 1/1\n"
        f"কোনো ফোল্ডারে চাপ দিয়ে ভিতরের ফাইল দেখুন।"
    )
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("gets_"))
def cb_get_silver_file(call):
    _, idx, f_idx = call.data.split("_")
    idx, f_idx = int(idx), int(f_idx)
    folders = list(db["silver_files"].keys())
    folder_name = folders[idx]
    file_obj = db["silver_files"][folder_name][f_idx]

    user = get_user(call.from_user.id, call.from_user.first_name, call.from_user.username)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user["downloads"].insert(0, {"name": file_obj["name"], "time": now_str})
    save_db()

    bot.answer_callback_query(call.id, "✅ VIP ফাইল পাঠানো হচ্ছে...")
    bot.send_document(
        call.message.chat.id,
        file_obj["file_id"],
        caption=f"🔥 <b>{file_obj['name']}</b>\n📂 Category: Silver VIP Free Net"
    )

# --- PREMIUM PACKAGES ---
@bot.message_handler(func=lambda m: m.text == "💠 Premium Packages")
def menu_premium(message):
    joined, missing = check_force_join(message.from_user.id)
    if not joined:
        return send_force_join_msg(message.chat.id, missing)

    pkgs = db["premium_packages"]
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, p in enumerate(pkgs):
        if p.get("sold"):
            btn_text = f"🧾 {p['name']} — ৳{p['price']} • SOLD"
        else:
            btn_text = f"🧾 {p['name']} — ৳{p['price']} • BUY"
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"buypkg_{idx}"))

    text = (
        f"💠 <b>Premium Packages</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"প্রতিটি Package-এ সীমিত সংখ্যক unique file থাকে। একটি Purchase-এ আপনি একটি file পাবেন; একই file আর কারো কাছে যাবে না।\n"
        f"পেমেন্ট: Bot Balance অথবা Referral Balance।"
    )
    if not pkgs:
        text += "\n\n⚠️ বর্তমানে কোনো Premium Package স্টকে নেই।"
    bot.send_message(message.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("buypkg_"))
def cb_buy_pkg(call):
    idx = int(call.data.split("_")[1])
    if idx >= len(db["premium_packages"]):
        return
    pkg = db["premium_packages"][idx]
    if pkg.get("sold"):
        bot.answer_callback_query(call.id, "❌ এই ফাইলটি ইতিমধ্যে বিক্রি (SOLD) হয়ে গেছে!", show_alert=True)
        return

    user = get_user(call.from_user.id, call.from_user.first_name, call.from_user.username)
    price = pkg["price"]
    total_bal = user["bot_balance"] + user["ref_balance"]

    if total_bal < price:
        bot.answer_callback_query(
            call.id,
            f"❌ পর্যাপ্ত ব্যালেন্স নেই! প্রয়োজন ৳{price}, আপনার আছে ৳{total_bal}।",
            show_alert=True
        )
        return

    # Deduct balance
    if user["bot_balance"] >= price:
        user["bot_balance"] -= price
    else:
        rem = price - user["bot_balance"]
        user["bot_balance"] = 0
        user["ref_balance"] -= rem

    pkg["sold"] = True
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user["downloads"].insert(0, {"name": f"[VIP] {pkg['name']}", "time": now_str})
    save_db()

    bot.answer_callback_query(call.id, "🎉 Purchase সফল হয়েছে!")
    bot.send_document(
        call.message.chat.id,
        pkg["file_id"],
        caption=f"💎 <b>Premium File Purchased!</b>\n📦 Package: {pkg['name']}\n💰 Paid: ৳{price}\n✅ এটি শুধুমাত্র আপনার পার্সোনাল ফাইল।"
    )

# --- MY FILES ---
@bot.message_handler(func=lambda m: m.text == "📁 My Files")
def menu_my_files(message):
    user = get_user(message.from_user.id, message.from_user.first_name, message.from_user.username)
    dls = user["downloads"][:15]
    if not dls:
        body = "আপনি এখনো কোনো ফাইল ডাউনলোড করেননি।"
    else:
        body = "\n".join([f"• <b>{d['name']}</b> — {d['time']}" for d in dls])

    text = f"📁 <b>My Files / Downloads</b>\n━━━━━━━━━━━━━━━━━━━━\n{body}"
    bot.send_message(message.chat.id, text)

# --- DEPOSIT ---
@bot.message_handler(func=lambda m: m.text == "💵 Deposit")
def menu_deposit(message):
    bot.send_message(message.chat.id, db["settings"]["deposit_info"])

# --- PROFILE & BALANCE ---
@bot.message_handler(func=lambda m: m.text == "👥 Profile & Balance")
def menu_profile(message):
    user_id = message.from_user.id
    user = get_user(user_id, message.from_user.first_name, message.from_user.username)
    req_refs = db["settings"]["silver_ref_req"]
    access_status = "Silver VIP Unlocked" if (is_admin(user_id) or user["referrals"] >= req_refs) else "None"

    text = (
        f"👥 <b>Profile & Balance</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"Name: {user['name']}\n"
        f"User ID: <code>{user_id}</code>\n"
        f"Username: {user['username']}\n"
        f"💳 Bot Balance: ৳{user['bot_balance']}\n"
        f"🎁 Referral Balance: ৳{user['ref_balance']}\n"
        f"👥 Referrals: {user['referrals']}\n"
        f"📥 Downloads: {len(user['downloads'])}\n"
        f"🔑 Access: {access_status}\n"
        f"🔥 Total credited: ৳{user['total_credited']}"
    )
    bot.send_message(message.chat.id, text)

# --- REFER & EARN ---
@bot.message_handler(func=lambda m: m.text == "👥 Refer & Earn")
def menu_refer(message):
    user_id = message.from_user.id
    user = get_user(user_id, message.from_user.first_name, message.from_user.username)
    bot_username = bot.get_me().username
    ref_link = f"https://t.me/{bot_username}?start={user_id}"
    b1 = db["settings"]["ref_bonus_first5"]
    b2 = db["settings"]["ref_bonus_after5"]

    markup = types.InlineKeyboardMarkup()
    share_url = f"https://t.me/share/url?url={ref_link}&text=Free%20Internet%20VIP%20Files%20Bot!"
    markup.add(types.InlineKeyboardButton("📤 Share Referral Link", url=share_url))

    text = (
        f"👥 <b>Refer & Earn</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🌐 আপনার লিংক:\n<code>{ref_link}</code>\n\n"
        f"👥 Total referrals: {user['referrals']}\n"
        f"🎁 Referral Balance: ৳{user['ref_balance']}\n"
        f"💳 Referral income: ৳{user['ref_balance']}\n\n"
        f"প্রথম 5টি Referral: ৳{b1} করে\n"
        f"পরবর্তী Referral: ৳{b2} করে"
    )
    bot.send_message(message.chat.id, text, reply_markup=markup)

# --- REDEEM CODE ---
@bot.message_handler(func=lambda m: m.text == "🔑 Redeem Code")
def menu_redeem(message):
    msg = bot.send_message(message.chat.id, "🎟 আপনার Redeem Code পাঠান। বাতিল করতে /cancel লিখুন।")
    bot.register_next_step_handler(msg, process_redeem_code)

def process_redeem_code(message):
    if message.text == "/cancel":
        bot.send_message(message.chat.id, "❌ বাতিল করা হয়েছে।", reply_markup=main_menu_keyboard(message.from_user.id))
        return
    code = message.text.strip()
    user_id = str(message.from_user.id)
    if code not in db["redeem_codes"]:
        bot.send_message(message.chat.id, "❌ ভুল বা মেয়াদোত্তীর্ণ Redeem Code!")
        return
    rc = db["redeem_codes"][code]
    if user_id in rc["used_by"] or rc["uses"] <= 0:
        bot.send_message(message.chat.id, "⚠️ এই কোডটি ইতিমধ্যে ব্যবহৃত হয়ে গেছে!")
        return

    rc["uses"] -= 1
    rc["used_by"].append(user_id)
    user = get_user(message.from_user.id)
    user["bot_balance"] += rc["amount"]
    user["total_credited"] += rc["amount"]
    save_db()
    bot.send_message(message.chat.id, f"🎉 অভিনন্দন! আপনার ব্যালেন্সে <b>৳{rc['amount']}</b> যোগ হয়েছে।")

# --- EARN BOT MONEY ---
@bot.message_handler(func=lambda m: m.text == "📌 Earn Bot Money")
def menu_earn(message):
    tasks = db["earn_tasks"]
    if not tasks:
        bot.send_message(message.chat.id, "এখনো কোনো Earn Task নেই।")
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, t in enumerate(tasks):
        markup.add(types.InlineKeyboardButton(f"🎯 {t['title']} (+৳{t['reward']})", callback_data=f"task_{idx}"))
    bot.send_message(message.chat.id, "📌 <b>Earn Bot Money Tasks</b>\nনিচের টাস্কগুলো সম্পন্ন করে টাকা আয় করুন:", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("task_"))
def cb_do_task(call):
    idx = int(call.data.split("_")[1])
    if idx >= len(db["earn_tasks"]):
        return
    task = db["earn_tasks"][idx]
    user = get_user(call.from_user.id)
    if idx in user["completed_tasks"]:
        bot.answer_callback_query(call.id, "✅ আপনি এই টাস্কটি ইতিমধ্যে সম্পন্ন করেছেন!", show_alert=True)
        return
    user["completed_tasks"].append(idx)
    user["bot_balance"] += task["reward"]
    user["total_credited"] += task["reward"]
    save_db()
    bot.answer_callback_query(call.id, f"🎉 +৳{task['reward']} যোগ হয়েছে!", show_alert=True)
    bot.send_message(call.message.chat.id, f"🔗 টাস্ক লিংক: {task['link']}\n✅ রিওয়ার্ড ৳{task['reward']} আপনার একাউন্টে যোগ হয়েছে!")

# --- LEADERBOARD ---
@bot.message_handler(func=lambda m: m.text == "💠 Leaderboard")
def menu_leaderboard(message):
    sorted_users = sorted(
        db["users"].items(),
        key=lambda x: x[1].get("referrals", 0),
        reverse=True
    )[:10]

    medals = ["🥇", "🥈", "🥉"]
    lines = ["🏆 <b>Leaderboard</b>\n━━━━━━━━━━━━━━━━━━━━"]
    for i, (uid, u) in enumerate(sorted_users):
        prefix = medals[i] if i < 3 else "💠"
        lines.append(f"{prefix} <b>{u['name']}</b> — {u['referrals']} referrals | ৳{u['total_credited']}")

    if len(lines) == 1:
        lines.append("এখনো কোনো ডাটা নেই।")
    bot.send_message(message.chat.id, "\n".join(lines))

# --- HOW TO USE ---
@bot.message_handler(func=lambda m: m.text == "▶️ How to Use")
def menu_how_to_use(message):
    vid = db["settings"].get("tutorial_video_id")
    cap = db["settings"].get("tutorial_caption", "🎬 How to Use — Video Tutorial")
    if vid:
        bot.send_video(message.chat.id, vid, caption=cap)
    else:
        bot.send_message(
            message.chat.id,
            f"🎬 <b>How to Use — Guide</b>\n━━━━━━━━━━━━━━━━━━━━\n"
            f"1️⃣ <b>Bronze Free Net:</b> সবার জন্য ফ্রি ফাইল।\n"
            f"2️⃣ <b>Silver Free Net:</b> {db['settings']['silver_ref_req']}টি রেফার করলে আনলক হবে।\n"
            f"3️⃣ <b>Premium Packages:</b> ব্যালেন্স দিয়ে ইউনিক প্রাইভেট ফাইল কিনুন।"
        )

# --- SUPPORT ---
@bot.message_handler(func=lambda m: m.text == "🙋‍♂️ Support")
def menu_support(message):
    sup = db["settings"]["support_user"]
    bot.send_message(
        message.chat.id,
        f"🇧🇩 যেকোনো সমস্যা সমাধানের জন্য এডমিন যোগাযোগ করুন 💛\n\nSupport: {sup}"
    )

# ================= DUAL ADMIN PANEL =================
def admin_panel_markup(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    # Available to both Super Admin & Sub-Admin
    markup.add(
        types.InlineKeyboardButton("📤 Upload Bronze File", callback_data="adm_up_bronze"),
        types.InlineKeyboardButton("📤 Upload Silver File", callback_data="adm_up_silver")
    )
    markup.add(
        types.InlineKeyboardButton("💎 Add Premium Pkg", callback_data="adm_add_prem"),
        types.InlineKeyboardButton("🗑 Delete Files", callback_data="adm_del_files")
    )

    # Full Permission Only
    if has_full_access(user_id):
        markup.add(
            types.InlineKeyboardButton("📢 Force Join Add/Del", callback_data="adm_fsub"),
            types.InlineKeyboardButton("🔢 Set Silver Ref Req", callback_data="adm_set_ref")
        )
        markup.add(
            types.InlineKeyboardButton("🎟 Create Redeem Code", callback_data="adm_redeem"),
            types.InlineKeyboardButton("📌 Add Earn Task", callback_data="adm_task")
        )
        markup.add(
            types.InlineKeyboardButton("💵 Set Deposit Info", callback_data="adm_deposit"),
            types.InlineKeyboardButton("🎬 Set Tutorial Video", callback_data="adm_video")
        )
        markup.add(
            types.InlineKeyboardButton("📣 Broadcast All", callback_data="adm_broadcast"),
            types.InlineKeyboardButton("📊 Bot Stats", callback_data="adm_stats")
        )

    # Super Admin Only (Manage 2nd Admin)
    if user_id == SUPER_ADMIN_ID:
        markup.add(types.InlineKeyboardButton("👮‍♂️ Manage 2nd Admin", callback_data="adm_manage_2nd"))

    return markup

@bot.message_handler(commands=["admin"])
@bot.message_handler(func=lambda m: m.text == "👑 Admin Panel")
def open_admin_panel(message):
    user_id = message.from_user.id
    if not is_admin(user_id):
        return
    role_text = "Super Admin (Full Control)" if user_id == SUPER_ADMIN_ID else (
        "Admin (Full Access)" if has_full_access(user_id) else "Sub-Admin (Limited Access)"
    )
    bot.send_message(
        message.chat.id,
        f"👑 <b>Admin Control Panel</b>\n━━━━━━━━━━━━━━━━━━━━\n👤 Role: <b>{role_text}</b>\nনিচের বাটন থেকে অপশন সিলেক্ট করুন:",
        reply_markup=admin_panel_markup(user_id)
    )

# --- Manage 2nd Admin (Super Admin Exclusive) ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_manage_2nd")
def cb_manage_2nd(call):
    if call.from_user.id != SUPER_ADMIN_ID:
        return
    sec_str = str(SECOND_ADMIN_ID)
    exists = sec_str in db["admins"]
    full = db["admins"].get(sec_str, {}).get("full_access", False)

    status = "Active" if exists else "Removed ❌"
    perm = "Full Admin ✅" if full else "Limited (Upload Only) ⚠️"

    markup = types.InlineKeyboardMarkup(row_width=1)
    if exists:
        if not full:
            markup.add(types.InlineKeyboardButton("⬆️ Give Full Admin Permission", callback_data="sec_full_on"))
        else:
            markup.add(types.InlineKeyboardButton("⬇️ Set Limited Permission", callback_data="sec_full_off"))
        markup.add(types.InlineKeyboardButton("🗑 Remove 2nd Admin", callback_data="sec_remove"))
    else:
        markup.add(types.InlineKeyboardButton("➕ Re-Add 2nd Admin", callback_data="sec_readd"))
    markup.add(types.InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="adm_home"))

    bot.edit_message_text(
        f"👮‍♂️ <b>2nd Admin Management</b>\n━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 Admin ID: <code>{SECOND_ADMIN_ID}</code>\n"
        f"📌 Status: <b>{status}</b>\n"
        f"🔑 Permission: <b>{perm}</b>",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data.startswith("sec_"))
def cb_sec_actions(call):
    if call.from_user.id != SUPER_ADMIN_ID:
        return
    sec_str = str(SECOND_ADMIN_ID)
    act = call.data
    if act == "sec_full_on":
        db["admins"][sec_str]["full_access"] = True
        bot.answer_callback_query(call.id, "✅ ২য় এডমিনকে ফুল পারমিশন দেওয়া হয়েছে!")
    elif act == "sec_full_off":
        db["admins"][sec_str]["full_access"] = False
        bot.answer_callback_query(call.id, "✅ ২য় এডমিনের ফুল পারমিশন সরানো হয়েছে!")
    elif act == "sec_remove":
        db["admins"].pop(sec_str, None)
        bot.answer_callback_query(call.id, "🗑 ২য় এডমিনকে রিমুভ করা হয়েছে!")
    elif act == "sec_readd":
        db["admins"][sec_str] = {"role": "sub", "full_access": False}
        bot.answer_callback_query(call.id, "✅ ২য় এডমিনকে পুনরায় যুক্ত করা হয়েছে!")
    save_db()
    cb_manage_2nd(call)

@bot.callback_query_handler(func=lambda c: c.data == "adm_home")
def cb_adm_home(call):
    user_id = call.from_user.id
    if not is_admin(user_id):
        return
    bot.edit_message_text(
        "👑 <b>Admin Control Panel</b>\nনিচের বাটন থেকে অপশন সিলেক্ট করুন:",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=admin_panel_markup(user_id)
    )

# --- Upload Bronze / Silver Files ---
@bot.callback_query_handler(func=lambda c: c.data in ["adm_up_bronze", "adm_up_silver"])
def cb_choose_upload_folder(call):
    if not is_admin(call.from_user.id):
        return
    cat = "bronze" if call.data == "adm_up_bronze" else "silver"
    folders = list(db[f"{cat}_files"].keys())
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, f in enumerate(folders):
        markup.add(types.InlineKeyboardButton(f, callback_data=f"upcat_{cat}_{idx}"))
    bot.edit_message_text(
        f"📂 কোন ফোল্ডারে ফাইল আপলোড করবেন সিলেক্ট করুন ({cat.upper()}):",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data.startswith("upcat_"))
def cb_ask_file(call):
    if not is_admin(call.from_user.id):
        return
    _, cat, idx = call.data.split("_")
    idx = int(idx)
    folder_name = list(db[f"{cat}_files"].keys())[idx]
    msg = bot.send_message(
        call.message.chat.id,
        f"📤 <b>{folder_name}</b> ফোল্ডারে আপলোডের জন্য এখন ফাইলটি পাঠান (Document হিসেবে)।"
    )
    bot.register_next_step_handler(msg, save_uploaded_file, cat, folder_name)

def save_uploaded_file(message, cat, folder_name):
    if not is_admin(message.from_user.id):
        return
    if not message.document:
        bot.send_message(message.chat.id, "❌ দয়া করে একটি ফাইল (Document) পাঠান।")
        return
    file_id = message.document.file_id
    file_name = message.caption.strip() if message.caption else message.document.file_name
    db[f"{cat}_files"][folder_name].append({"name": file_name, "file_id": file_id})
    save_db()
    bot.send_message(message.chat.id, f"✅ ফাইল সফলভাবে যুক্ত হয়েছে!\n📂 Folder: {folder_name}\n📄 Name: {file_name}")

# --- Add Premium Package ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_add_prem")
def cb_add_prem(call):
    if not is_admin(call.from_user.id):
        return
    msg = bot.send_message(call.message.chat.id, "💎 প্রিমিয়াম প্যাকেজের নাম লিখুন (যেমন: <code>Slowdns 500GB Personal</code>):")
    bot.register_next_step_handler(msg, prem_step_price)

def prem_step_price(message):
    pkg_name = message.text.strip()
    msg = bot.send_message(message.chat.id, "💰 এই প্যাকেজটির দাম কত টাকা হবে? (শুধু সংখ্যা লিখুন, যেমন: <code>200</code>):")
    bot.register_next_step_handler(msg, prem_step_file, pkg_name)

def prem_step_file(message, pkg_name):
    if not message.text.isdigit():
        bot.send_message(message.chat.id, "❌ ভুল দাম! শুধু ইংরেজি সংখ্যা দিন।")
        return
    price = int(message.text)
    msg = bot.send_message(message.chat.id, "📤 এখন এই প্যাকেজের ফাইলটি (Document) আপলোড করুন:")
    bot.register_next_step_handler(msg, prem_step_save, pkg_name, price)

def prem_step_save(message, pkg_name, price):
    if not message.document:
        bot.send_message(message.chat.id, "❌ ফাইল পাওয়া যায়নি। আবার চেষ্টা করুন।")
        return
    db["premium_packages"].append({
        "name": pkg_name,
        "price": price,
        "file_id": message.document.file_id,
        "sold": False
    })
    save_db()
    bot.send_message(message.chat.id, f"✅ Premium Package যুক্ত হয়েছে!\n📦 {pkg_name} — ৳{price}")

# --- Delete Files ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_del_files")
def cb_del_files(call):
    if not is_admin(call.from_user.id):
        return
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🗑 Clear All Bronze Files", callback_data="clr_bronze"),
        types.InlineKeyboardButton("🗑 Clear All Silver Files", callback_data="clr_silver"),
        types.InlineKeyboardButton("🗑 Clear All Premium Packages", callback_data="clr_prem")
    )
    bot.edit_message_text("কোন ক্যাটাগরির ফাইল ডিলিট/ক্লিয়ার করবেন?", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("clr_"))
def cb_clear_cat(call):
    if not is_admin(call.from_user.id):
        return
    target = call.data.split("_")[1]
    if target == "bronze":
        for k in db["bronze_files"]:
            db["bronze_files"][k] = []
    elif target == "silver":
        for k in db["silver_files"]:
            db["silver_files"][k] = []
    elif target == "prem":
        db["premium_packages"] = []
    save_db()
    bot.answer_callback_query(call.id, "✅ সব ফাইল ডিলিট করা হয়েছে!", show_alert=True)

# --- Force Join Management ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_fsub")
def cb_adm_fsub(call):
    if not has_full_access(call.from_user.id):
        return
    chs = db["settings"]["force_channels"]
    text = "📢 <b>Force Join Channels:</b>\n" + ("\n".join([f"• {c['name']} ({c['id']})" for c in chs]) if chs else "কোনো চ্যানেল নেই।")
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("➕ Add Channel", callback_data="fsub_add"),
        types.InlineKeyboardButton("🗑 Clear All", callback_data="fsub_clear")
    )
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data == "fsub_add")
def cb_fsub_add(call):
    if not has_full_access(call.from_user.id):
        return
    msg = bot.send_message(
        call.message.chat.id,
        "চ্যানেলের ইউজারনেম বা আইডি এবং লিংক এভাবে পাঠান:\n<code>@channelusername | https://t.me/channelusername | Channel Name</code>\n\n(বটকে অবশ্যই চ্যানেলের এডমিন বানাতে হবে)"
    )
    bot.register_next_step_handler(msg, save_fsub_channel)

def save_fsub_channel(message):
    parts = [p.strip() for p in message.text.split("|")]
    if len(parts) < 2:
        bot.send_message(message.chat.id, "❌ ফরম্যাট সঠিক হয়নি।")
        return
    cid = parts[0]
    link = parts[1]
    cname = parts[2] if len(parts) > 2 else "Official Channel"
    db["settings"]["force_channels"].append({"id": cid, "link": link, "name": cname})
    save_db()
    bot.send_message(message.chat.id, f"✅ Force Join চ্যানেল যুক্ত হয়েছে: {cname}")

@bot.callback_query_handler(func=lambda c: c.data == "fsub_clear")
def cb_fsub_clear(call):
    if not has_full_access(call.from_user.id):
        return
    db["settings"]["force_channels"] = []
    save_db()
    bot.answer_callback_query(call.id, "✅ সব Force Join চ্যানেল রিমুভ করা হয়েছে!", show_alert=True)

# --- Set Silver Referral Requirement ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_set_ref")
def cb_adm_set_ref(call):
    if not has_full_access(call.from_user.id):
        return
    msg = bot.send_message(
        call.message.chat.id,
        f"বর্তমান Silver Free Net রেফার শর্ত: <b>{db['settings']['silver_ref_req']}</b>\nনতুন সংখ্যা লিখুন (যেমন: <code>2</code>):"
    )
    bot.register_next_step_handler(msg, save_silver_ref_req)

def save_silver_ref_req(message):
    if not message.text.isdigit():
        bot.send_message(message.chat.id, "❌ শুধু সংখ্যা লিখুন।")
        return
    db["settings"]["silver_ref_req"] = int(message.text)
    save_db()
    bot.send_message(message.chat.id, f"✅ Silver Free Net রেফার শর্ত এখন <b>{message.text}টি</b> সেট করা হয়েছে।")

# --- Redeem Code Creator ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_redeem")
def cb_adm_redeem(call):
    if not has_full_access(call.from_user.id):
        return
    msg = bot.send_message(
        call.message.chat.id,
        "🎟 কোড তৈরি করতে এভাবে লিখুন:\n<code>CODE | টাকার_পরিমাণ | কতজন_ব্যবহার_করবে</code>\nউদাহরণ: <code>RAFIM50 | 50 | 10</code>"
    )
    bot.register_next_step_handler(msg, save_redeem_code)

def save_redeem_code(message):
    parts = [p.strip() for p in message.text.split("|")]
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        bot.send_message(message.chat.id, "❌ ফরম্যাট ভুল হয়েছে।")
        return
    code, amt, uses = parts[0], int(parts[1]), int(parts[2])
    db["redeem_codes"][code] = {"amount": amt, "uses": uses, "used_by": []}
    save_db()
    bot.send_message(message.chat.id, f"✅ Redeem Code তৈরি হয়েছে: <code>{code}</code> (৳{amt}, Limit: {uses})")

# --- Add Earn Task ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_task")
def cb_adm_task(call):
    if not has_full_access(call.from_user.id):
        return
    msg = bot.send_message(
        call.message.chat.id,
        "📌 নতুন টাস্ক যোগ করতে লিখুন:\n<code>টাস্কের_নাম | লিংক | রিওয়ার্ড_টাকা</code>\nউদাহরণ: <code>Join Telegram | https://t.me/bdgiveaways24 | 5</code>"
    )
    bot.register_next_step_handler(msg, save_earn_task)

def save_earn_task(message):
    parts = [p.strip() for p in message.text.split("|")]
    if len(parts) != 3 or not parts[2].isdigit():
        bot.send_message(message.chat.id, "❌ ফরম্যাট ভুল হয়েছে।")
        return
    db["earn_tasks"].append({"title": parts[0], "link": parts[1], "reward": int(parts[2])})
    save_db()
    bot.send_message(message.chat.id, f"✅ Earn Task যুক্ত হয়েছে: {parts[0]} (+৳{parts[2]})")

# --- Set Deposit Info ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_deposit")
def cb_adm_deposit(call):
    if not has_full_access(call.from_user.id):
        return
    msg = bot.send_message(call.message.chat.id, "💵 আপনার bKash / Nagad নাম্বার ও ডিপোজিট নিয়মাবলি লিখে পাঠান:")
    bot.register_next_step_handler(msg, save_deposit_info)

def save_deposit_info(message):
    db["settings"]["deposit_info"] = message.text
    save_db()
    bot.send_message(message.chat.id, "✅ Deposit তথ্য আপডেট করা হয়েছে!")

# --- Set Tutorial Video ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_video")
def cb_adm_video(call):
    if not has_full_access(call.from_user.id):
        return
    msg = bot.send_message(call.message.chat.id, "🎬 How to Use সেকশনের জন্য একটি ভিডিও পাঠান:")
    bot.register_next_step_handler(msg, save_tutorial_video)

def save_tutorial_video(message):
    if not message.video:
        bot.send_message(message.chat.id, "❌ দয়া করে একটি ভিডিও ফাইল পাঠান।")
        return
    db["settings"]["tutorial_video_id"] = message.video.file_id
    save_db()
    bot.send_message(message.chat.id, "✅ Tutorial Video সেট করা হয়েছে!")

# --- Broadcast ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_broadcast")
def cb_adm_broadcast(call):
    if not has_full_access(call.from_user.id):
        return
    msg = bot.send_message(call.message.chat.id, "📣 সব ইউজারকে পাঠানোর জন্য মেসেজটি লিখুন:")
    bot.register_next_step_handler(msg, run_broadcast)

def run_broadcast(message):
    sent = 0
    for uid in list(db["users"].keys()):
        try:
            bot.send_message(int(uid), f"📢 <b>Admin Notice:</b>\n\n{message.text}")
            sent += 1
            time.sleep(0.05)
        except Exception:
            pass
    bot.send_message(message.chat.id, f"✅ মোট {sent} জন ইউজারকে ব্রডকাস্ট পাঠানো হয়েছে।")

# --- Stats ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_stats")
def cb_adm_stats(call):
    if not has_full_access(call.from_user.id):
        return
    total_users = len(db["users"])
    b_count = sum(len(v) for v in db["bronze_files"].values())
    s_count = sum(len(v) for v in db["silver_files"].values())
    p_count = len(db["premium_packages"])
    bot.answer_callback_query(
        call.id,
        f"👥 Users: {total_users} | Bronze: {b_count} | Silver: {s_count} | Premium: {p_count}",
        show_alert=True
    )

# ================= RENDER KEEP-ALIVE & POLLING =================
@app.route("/")
def health_check():
    return "FREE NET VIP TRICK BOT IS RUNNING 24/7!", 200

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

def run_bot():
    bot.remove_webhook()
    while True:
        try:
            bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except Exception as e:
            print("Polling error:", e)
            time.sleep(5)

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    run_bot()
