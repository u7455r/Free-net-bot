import os
import json
import time
import threading
from datetime import datetime
from flask import Flask
import telebot
from telebot import types

# ================= CONFIGURATION =================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8554794071:AAE6iSN-j-TFfSrvTqoZel0g0xx-edufXlY")
SUPER_ADMIN_ID = 8298133943
SECOND_ADMIN_ID = 8129066193
NAGAD_NUMBER = "01726836941"
DB_FILE = "freenet_store_db.json"

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
app = Flask(__name__)

# ================= DEFAULT DATABASE =================
DEFAULT_BRONZE_FOLDERS = [
    "🇧🇩Http injector Apk Freenet File📁",
    "🇧🇩Suraya Tunnel Freenet File📁",
    "🌐Robi Airtel BYPASS📁",
    "🌐Grameenphone (GP) Free Net📁",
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
    "🌐Grameenphone (GP) VIP Free Net📁",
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
                data = json.load(f)
                data.setdefault("store_categories", {"Netflix": [], "VPN": []})
                data.setdefault("free_store", [])
                data.setdefault("ideas", [])
                data.setdefault("pending_deposits", {})
                data.setdefault("settings", {}).setdefault("nagad_number", NAGAD_NUMBER)
                data.setdefault("settings", {}).setdefault("maintenance", False)
                return data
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
            "nagad_number": NAGAD_NUMBER,
            "deposit_note": "উপরের নগদ (Nagad) পার্সোনাল নাম্বারে Send Money করে নিচের বাটনে চাপ দিয়ে টাকার পরিমাণ ও TrxID পাঠান।",
            "tutorial_video_id": None,
            "tutorial_caption": "🎬 How to Use — Video Tutorial",
            "force_channels": [],
            "maintenance": False
        },
        "bronze_files": {folder: [] for folder in DEFAULT_BRONZE_FOLDERS},
        "silver_files": {folder: [] for folder in DEFAULT_SILVER_FOLDERS},
        "premium_packages": [],
        "store_categories": {"Netflix": [], "VPN": []},
        "free_store": [],
        "ideas": [],
        "pending_deposits": {},
        "redeem_codes": {},
        "earn_tasks": []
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

def is_maintenance(user_id):
    if is_admin(user_id):
        return False
    return bool(db["settings"].get("maintenance", False))

def send_maintenance_msg(chat_id):
    bot.send_message(
        chat_id,
        "🚧 <b>বটটি বর্তমানে মেইনটেন্যান্সে (আপডেটের কাজে) আছে!</b>\n\nনতুন ফাইল ও ফিচার অ্যাড করার কাজ চলছে। কিছুক্ষণ পর আবার চেষ্টা করুন। ধন্যবাদ! 🙏"
    )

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

def notify_all_users(text, btn_text=None, callback_data=None):
    def _send():
        markup = None
        if btn_text and callback_data:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton(btn_text, callback_data=callback_data))
        for uid in list(db["users"].keys()):
            try:
                bot.send_message(int(uid), text, reply_markup=markup)
                time.sleep(0.05)
            except Exception:
                pass
    threading.Thread(target=_send, daemon=True).start()

def main_menu_keyboard(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("🛒 Store", "🎁 Free Store")
    markup.row("💠 Bronze Free Net", "🆘 Silver Free Net")
    markup.row("💠 Premium Packages")
    markup.row("📁 My Files", "💵 Deposit")
    markup.row("👥 Profile & Balance", "👥 Refer & Earn")
    markup.row("🔑 Redeem Code", "📌 Earn Bot Money")
    markup.row("💠 Leaderboard", "▶️ How to Use")
    if is_admin(user_id):
        markup.row("💡 Idea / Feedback", "🙋‍♂️ Support")
        markup.row("👑 Admin Panel")
    else:
        markup.row("💡 Idea / Feedback", "🙋‍♂️ Support")
    return markup

def get_all_available_files_summary():
    lines = []
    for cat, items in db["store_categories"].items():
        avail = sum(1 for x in items if not x.get("sold"))
        if avail > 0:
            lines.append(f"• [Store] {cat} ({avail} stock)")
    for folder, files in db["bronze_files"].items():
        for f in files:
            lines.append(f"• [Bronze] {f['name']}")
    for folder, files in db["silver_files"].items():
        for f in files:
            lines.append(f"• [Silver VIP] {f['name']}")
    for pkg in db["premium_packages"]:
        status = "SOLD" if pkg.get("sold") else f"৳{pkg['price']}"
        lines.append(f"• [Premium] {pkg['name']} ({status})")
    if not lines:
        return "বর্তমানে কোনো ফাইল বা প্রোডাক্ট আপলোড করা নেই।"
    return "\n".join(lines[:20])

# ================= START & REFERRAL =================
@bot.message_handler(commands=["start"])
def cmd_start(message):
    user_id = message.from_user.id
    if is_maintenance(user_id):
        return send_maintenance_msg(message.chat.id)

    name = message.from_user.first_name or "User"
    username = message.from_user.username or ""
    is_new = str(user_id) not in db["users"]
    user = get_user(user_id, name, username)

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
        return send_force_join_msg(message.chat.id, missing)

    ref_req = db["settings"]["silver_ref_req"]
    available_files = get_all_available_files_summary()

    welcome_text = (
        f"👑 <b>Internet Service & Digital Store Bot</b> 🌠\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 স্বাগতম! আপনার প্রয়োজনীয় সার্ভিসটি নিচের মেনু থেকে নির্বাচন করুন।\n\n"
        f"🛒 <b>Store:</b> নেটফ্লিক্স, ভিপিএন, কুকি ও প্রিমিয়াম একাউন্ট কিনুন।\n"
        f"🎁 <b>Free Store:</b> রেফার করে ফ্রিতে প্রোডাক্ট/কুকি নিন।\n"
        f"1. 🖤 <b>Bronze</b> — রবি/এয়ারটেল/গ্রামীণফোন ফ্রি নেট (সবার জন্য)।\n"
        f"2. 💟 <b>Silver VIP</b> — হাই-স্পিড ফাইল (<b>{ref_req} রেফার</b> করলে আনলক)।\n"
        f"3. 🔥 <b>Premium Packages</b> — পার্সোনাল ও প্রাইভেট ফাইল।\n\n"
        f"📂 <b>বর্তমানে উপলব্ধ স্টক:</b>\n{available_files}"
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

# ================= MANUAL DEPOSIT (ADMIN APPROVE / REJECT) =================
@bot.message_handler(func=lambda m: m.text == "💵 Deposit")
def menu_deposit(message):
    if is_maintenance(message.from_user.id):
        return send_maintenance_msg(message.chat.id)
    nagad = db["settings"].get("nagad_number", NAGAD_NUMBER)
    note = db["settings"].get("deposit_note", "")
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📤 Submit Deposit Request", callback_data="submit_dep_req"))
    text = (
        f"💵 <b>Deposit (Nagad Only)</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🟠 <b>Nagad Personal:</b> <code>{nagad}</code>\n\n"
        f"📌 {note}\n"
        f"রিকোয়েস্ট পাঠানোর পর এডমিন চেক করে আপনার ব্যালেন্সে টাকা অ্যাড করে দেবেন।"
    )
    bot.send_message(message.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data == "submit_dep_req")
def cb_submit_dep(call):
    msg = bot.send_message(
        call.message.chat.id,
        "💰 আপনি কত টাকা পাঠিয়েছেন? (শুধু সংখ্যা লিখুন, যেমন: <code>100</code>)\nবাতিল করতে /cancel লিখুন।"
    )
    bot.register_next_step_handler(msg, dep_step_amount)

def dep_step_amount(message):
    if message.text == "/cancel":
        return bot.send_message(message.chat.id, "❌ বাতিল করা হয়েছে।")
    if not message.text.isdigit():
        return bot.send_message(message.chat.id, "❌ ভুল! শুধু ইংরেজি সংখ্যা লিখুন (যেমন: 100)।")
    amount = int(message.text)
    msg = bot.send_message(
        message.chat.id,
        "🔢 এখন আপনার Nagad <b>TrxID</b> অথবা যে নাম্বার থেকে টাকা পাঠিয়েছেন তা লিখুন:"
    )
    bot.register_next_step_handler(msg, dep_step_trx, amount)

def dep_step_trx(message, amount):
    if message.text == "/cancel":
        return bot.send_message(message.chat.id, "❌ বাতিল করা হয়েছে।")
    trx_info = message.text.strip()
    user_id = message.from_user.id
    user_name = message.from_user.first_name or "User"
    dep_id = f"DEP{int(time.time())}"

    db["pending_deposits"][dep_id] = {
        "user_id": user_id,
        "name": user_name,
        "amount": amount,
        "trx": trx_info,
        "status": "pending",
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    save_db()

    bot.send_message(
        message.chat.id,
        f"✅ <b>আপনার ডিপোজিট রিকোয়েস্ট জমা হয়েছে!</b>\n"
        f"🆔 Request ID: <code>{dep_id}</code>\n"
        f"💰 পরিমাণ: <b>৳{amount}</b>\n"
        f"💳 TrxID/Number: <code>{trx_info}</code>\n\n"
        f"⏳ এডমিন চেক করে দ্রুত Approve করে দেবেন।"
    )

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ Approve", callback_data=f"depapp_{dep_id}"),
        types.InlineKeyboardButton("❌ Reject", callback_data=f"deprej_{dep_id}")
    )
    admin_msg = (
        f"🔔 <b>নতুন Deposit Request!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 ID: <code>{dep_id}</code>\n"
        f"👤 User: {user_name} (<code>{user_id}</code>)\n"
        f"💰 Amount: <b>৳{amount}</b>\n"
        f"💳 TrxID/Info: <code>{trx_info}</code>"
    )
    for aid_str in list(db["admins"].keys()):
        if has_full_access(int(aid_str)):
            try:
                bot.send_message(int(aid_str), admin_msg, reply_markup=markup)
            except Exception:
                pass

@bot.callback_query_handler(func=lambda c: c.data.startswith(("depapp_", "deprej_")))
def cb_admin_dep_action(call):
    if not has_full_access(call.from_user.id):
        return bot.answer_callback_query(call.id, "❌ আপনার পারমিশন নেই!", show_alert=True)
    action, dep_id = call.data.split("_", 1)
    dep = db["pending_deposits"].get(dep_id)
    if not dep:
        return bot.answer_callback_query(call.id, "⚠️ রিকোয়েস্ট পাওয়া যায়নি!", show_alert=True)
    if dep["status"] != "pending":
        return bot.answer_callback_query(call.id, f"⚠️ এটি ইতিমধ্যে {dep['status']} হয়ে গেছে!", show_alert=True)

    target_uid = dep["user_id"]
    amount = dep["amount"]

    if action == "depapp":
        dep["status"] = "approved"
        user = get_user(target_uid, dep["name"])
        user["bot_balance"] += amount
        user["total_credited"] += amount
        save_db()
        bot.edit_message_text(
            f"✅ <b>APPROVED</b> | {dep_id}\n👤 {dep['name']} (<code>{target_uid}</code>)\n💰 ৳{amount} ব্যালেন্সে যোগ করা হয়েছে।",
            call.message.chat.id, call.message.message_id
        )
        try:
            bot.send_message(
                target_uid,
                f"🎉 <b>আপনার Deposit Approved হয়েছে!</b>\n🆔 ID: <code>{dep_id}</code>\n💰 যুক্ত হয়েছে: <b>৳{amount}</b>\n💳 বর্তমান Bot Balance: <b>৳{user['bot_balance']}</b>"
            )
        except Exception:
            pass
    else:
        dep["status"] = "rejected"
        save_db()
        bot.edit_message_text(
            f"❌ <b>REJECTED</b> | {dep_id}\n👤 {dep['name']} (<code>{target_uid}</code>)\n💰 ৳{amount} বাতিল করা হয়েছে।",
            call.message.chat.id, call.message.message_id
        )
        try:
            bot.send_message(
                target_uid,
                f"❌ <b>আপনার Deposit Request টি Reject করা হয়েছে।</b>\n🆔 ID: <code>{dep_id}</code>\n💰 পরিমাণ: ৳{amount}\n\nসাপোর্টে যোগাযোগ করুন: {db['settings']['support_user']}"
            )
        except Exception:
            pass

# ================= STORE SYSTEM =================
@bot.message_handler(func=lambda m: m.text == "🛒 Store")
def menu_store(message):
    if is_maintenance(message.from_user.id):
        return send_maintenance_msg(message.chat.id)
    joined, missing = check_force_join(message.from_user.id)
    if not joined:
        return send_force_join_msg(message.chat.id, missing)
    show_store_categories(message.chat.id)

def show_store_categories(chat_id, msg_id=None):
    cats = list(db["store_categories"].keys())
    markup = types.InlineKeyboardMarkup(row_width=2)
    for c in cats:
        avail = sum(1 for x in db["store_categories"][c] if not x.get("sold"))
        markup.add(types.InlineKeyboardButton(f"🛍 {c} ({avail})", callback_data=f"stcat_{c}"))
    text = "🛒 <b>Digital Store</b>\n━━━━━━━━━━━━━━━━━━━━\nনেটফ্লিক্স, ভিপিএন, কুকি ও প্রিমিয়াম অ্যাকাউন্ট কিনতে ক্যাটাগরি সিলেক্ট করুন:"
    if not cats:
        text += "\n\n⚠️ বর্তমানে কোনো ক্যাটাগরি নেই।"
    if msg_id:
        bot.edit_message_text(text, chat_id, msg_id, reply_markup=markup)
    else:
        bot.send_message(chat_id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data == "open_store_cb")
def cb_open_store_cb(call):
    if is_maintenance(call.from_user.id):
        return bot.answer_callback_query(call.id, "🚧 বট মেইনটেন্যান্সে আছে!", show_alert=True)
    show_store_categories(call.message.chat.id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("stcat_"))
def cb_store_category(call):
    cat = call.data.replace("stcat_", "", 1)
    items = db["store_categories"].get(cat, [])
    if not items:
        return bot.answer_callback_query(call.id, "⚠️ এই ক্যাটাগরিতে বর্তমানে কোনো প্রোডাক্ট নেই!", show_alert=True)
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, item in enumerate(items):
        status = "SOLD" if item.get("sold") else f"৳{item['price']} • BUY"
        markup.add(types.InlineKeyboardButton(f"📦 {item['name']} — {status}", callback_data=f"stbuy_{cat}_{idx}"))
    markup.add(types.InlineKeyboardButton("🔙 Back to Store", callback_data="open_store_cb"))
    bot.edit_message_text(f"🛍 <b>Category: {cat}</b>\n\nনিচের প্রোডাক্ট সিলেক্ট করে কিনুন:", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("stbuy_"))
def cb_store_buy(call):
    parts = call.data.split("_", 2)
    cat, idx = parts[1], int(parts[2])
    items = db["store_categories"].get(cat, [])
    if idx >= len(items): return
    item = items[idx]
    if item.get("sold"):
        return bot.answer_callback_query(call.id, "❌ ইতিমধ্যে বিক্রি (SOLD) হয়ে গেছে!", show_alert=True)
    user = get_user(call.from_user.id, call.from_user.first_name, call.from_user.username)
    price = item["price"]
    total_bal = user["bot_balance"] + user["ref_balance"]
    if total_bal < price:
        return bot.answer_callback_query(call.id, f"❌ পর্যাপ্ত ব্যালেন্স নেই! প্রয়োজন ৳{price}, আছে ৳{total_bal}।", show_alert=True)
    if user["bot_balance"] >= price:
        user["bot_balance"] -= price
    else:
        rem = price - user["bot_balance"]
        user["bot_balance"] = 0
        user["ref_balance"] -= rem
    item["sold"] = True
    user["downloads"].insert(0, {"name": f"[Store] {item['name']}", "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    save_db()
    bot.answer_callback_query(call.id, "🎉 Purchase সফল হয়েছে!")
    if item["type"] == "file":
        bot.send_document(call.message.chat.id, item["content"], caption=f"🎉 <b>Order Delivered!</b>\n🛍 {cat} | {item['name']}\n💰 Paid: ৳{price}")
    else:
        bot.send_message(call.message.chat.id, f"🎉 <b>Order Delivered!</b>\n🛍 {cat} | {item['name']}\n💰 Paid: ৳{price}\n\n🔑 <b>Details:</b>\n<code>{item['content']}</code>")

# ================= FREE STORE =================
@bot.message_handler(func=lambda m: m.text == "🎁 Free Store")
def menu_free_store(message):
    if is_maintenance(message.from_user.id):
        return send_maintenance_msg(message.chat.id)
    joined, missing = check_force_join(message.from_user.id)
    if not joined:
        return send_force_join_msg(message.chat.id, missing)
    show_free_store(message.chat.id, message.from_user.id)

def show_free_store(chat_id, user_id, msg_id=None):
    user = get_user(user_id)
    items = db["free_store"]
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, item in enumerate(items):
        btn = f"🎁 {item['name']} • CLAIMED" if item.get("sold") else f"🎁 {item['name']} — {item['ref_req']} Refer"
        markup.add(types.InlineKeyboardButton(btn, callback_data=f"frclaim_{idx}"))
    text = f"🎁 <b>Free Store (Refer Rewards)</b>\n━━━━━━━━━━━━━━━━━━━━\n👥 আপনার বর্তমান রেফার: <b>{user['referrals']}</b>"
    if not items:
        text += "\n\n⚠️ বর্তমানে ফ্রি স্টোরে কোনো প্রোডাক্ট নেই।"
    if msg_id:
        bot.edit_message_text(text, chat_id, msg_id, reply_markup=markup)
    else:
        bot.send_message(chat_id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data == "open_freestore_cb")
def cb_open_freestore(call):
    show_free_store(call.message.chat.id, call.from_user.id, call.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("frclaim_"))
def cb_free_claim(call):
    idx = int(call.data.split("_")[1])
    if idx >= len(db["free_store"]): return
    item = db["free_store"][idx]
    if item.get("sold"):
        return bot.answer_callback_query(call.id, "❌ এটি ইতিমধ্যে নেওয়া হয়ে গেছে!", show_alert=True)
    user = get_user(call.from_user.id)
    if not is_admin(call.from_user.id) and user["referrals"] < item["ref_req"]:
        return bot.answer_callback_query(call.id, f"🔒 এটি নিতে {item['ref_req']}টি রেফার লাগবে!", show_alert=True)
    item["sold"] = True
    user["downloads"].insert(0, {"name": f"[Free Store] {item['name']}", "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    save_db()
    bot.answer_callback_query(call.id, "🎉 ক্লেইম সফল হয়েছে!")
    if item["type"] == "file":
        bot.send_document(call.message.chat.id, item["content"], caption=f"🎁 <b>{item['name']}</b>")
    else:
        bot.send_message(call.message.chat.id, f"🎁 <b>{item['name']}</b>\n\n🔑 <code>{item['content']}</code>")

# ================= IDEA / FEEDBACK =================
@bot.message_handler(func=lambda m: m.text == "💡 Idea / Feedback")
def menu_idea(message):
    if is_maintenance(message.from_user.id):
        return send_maintenance_msg(message.chat.id)
    msg = bot.send_message(message.chat.id, "💡 <b>আপনার আইডিয়া বা মতামত লিখুন!</b> (বাতিল করতে /cancel):")
    bot.register_next_step_handler(msg, save_user_idea)

def save_user_idea(message):
    if message.text == "/cancel":
        return bot.send_message(message.chat.id, "❌ বাতিল করা হয়েছে।")
    idea_id = len(db["ideas"]) + 1
    db["ideas"].append({"id": idea_id, "user_id": message.from_user.id, "name": message.from_user.first_name or "User", "text": message.text, "replied": False})
    save_db()
    bot.send_message(message.chat.id, "✅ ধন্যবাদ! আপনার আইডিয়া এডমিনের কাছে পাঠানো হয়েছে।")
    try:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("✉️ Reply User", callback_data=f"replyidea_{message.from_user.id}_{idea_id}"))
        bot.send_message(SUPER_ADMIN_ID, f"💡 <b>নতুন আইডিয়া (#{idea_id})</b>\n👤 {message.from_user.first_name}\n💬 {message.text}", reply_markup=markup)
    except Exception:
        pass

@bot.callback_query_handler(func=lambda c: c.data.startswith("replyidea_"))
def cb_reply_idea(call):
    if not has_full_access(call.from_user.id): return
    _, uid, idea_id = call.data.split("_")
    msg = bot.send_message(call.message.chat.id, f"ইউজার <code>{uid}</code> কে উত্তর লিখুন:")
    bot.register_next_step_handler(msg, send_idea_reply, int(uid), int(idea_id))

def send_idea_reply(message, target_uid, idea_id):
    try:
        bot.send_message(target_uid, f"📩 <b>Admin Reply (#{idea_id}):</b>\n\n{message.text}")
        bot.send_message(message.chat.id, "✅ উত্তর পাঠানো হয়েছে!")
    except Exception:
        bot.send_message(message.chat.id, "❌ পাঠানো যায়নি।")

# ================= BRONZE, SILVER & PREMIUM =================
@bot.message_handler(func=lambda m: m.text == "💠 Bronze Free Net")
def menu_bronze(message):
    if is_maintenance(message.from_user.id): return send_maintenance_msg(message.chat.id)
    joined, missing = check_force_join(message.from_user.id)
    if not joined: return send_force_join_msg(message.chat.id, missing)
    folders = list(db["bronze_files"].keys())
    if not folders: return bot.send_message(message.chat.id, "⚠️ বর্তমানে কোনো ফোল্ডার নেই।")
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, folder in enumerate(folders):
        markup.add(types.InlineKeyboardButton(f"{folder} ({len(db['bronze_files'][folder])})", callback_data=f"bfolder_{idx}"))
    bot.send_message(message.chat.id, f"🥉 <b>Bronze Free Net</b>\n━━━━━━━━━━━━━━━━━━━━\nFree configuration files", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("bfolder_"))
def cb_bronze_folder(call):
    idx = int(call.data.split("_")[1])
    folders = list(db["bronze_files"].keys())
    if idx >= len(folders): return
    folder_name = folders[idx]
    files = db["bronze_files"][folder_name]
    if not files: return bot.answer_callback_query(call.id, "⚠️ ফোল্ডার খালি!", show_alert=True)
    markup = types.InlineKeyboardMarkup(row_width=1)
    for f_idx, f in enumerate(files):
        markup.add(types.InlineKeyboardButton(f"📄 {f['name']}", callback_data=f"getb_{idx}_{f_idx}"))
    bot.edit_message_text(f"📂 <b>{folder_name}</b>", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("getb_"))
def cb_get_bronze_file(call):
    _, idx, f_idx = call.data.split("_")
    folder_name = list(db["bronze_files"].keys())[int(idx)]
    file_obj = db["bronze_files"][folder_name][int(f_idx)]
    user = get_user(call.from_user.id)
    user["downloads"].insert(0, {"name": file_obj["name"], "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    save_db()
    bot.send_document(call.message.chat.id, file_obj["file_id"], caption=f"✅ <b>{file_obj['name']}</b>")

@bot.message_handler(func=lambda m: m.text == "🆘 Silver Free Net")
def menu_silver(message):
    user_id = message.from_user.id
    if is_maintenance(user_id): return send_maintenance_msg(message.chat.id)
    joined, missing = check_force_join(user_id)
    if not joined: return send_force_join_msg(message.chat.id, missing)
    user = get_user(user_id)
    req_refs = db["settings"]["silver_ref_req"]
    if not is_admin(user_id) and user["referrals"] < req_refs:
        ref_link = f"https://t.me/{bot.get_me().username}?start={user_id}"
        return bot.send_message(message.chat.id, f"🔒 <b>Silver VIP লক!</b> কমপক্ষে <b>{req_refs}টি রেফার</b> লাগবে।\n🔗 <code>{ref_link}</code>")
    folders = list(db["silver_files"].keys())
    if not folders: return bot.send_message(message.chat.id, "⚠️ বর্তমানে কোনো ফোল্ডার নেই।")
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, folder in enumerate(folders):
        markup.add(types.InlineKeyboardButton(f"{folder} ({len(db['silver_files'][folder])})", callback_data=f"sfolder_{idx}"))
    bot.send_message(message.chat.id, f"🥈 <b>Silver Free Net</b>\n━━━━━━━━━━━━━━━━━━━━\nSilver configuration files", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("sfolder_"))
def cb_silver_folder(call):
    idx = int(call.data.split("_")[1])
    folders = list(db["silver_files"].keys())
    if idx >= len(folders): return
    folder_name = folders[idx]
    files = db["silver_files"][folder_name]
    if not files: return bot.answer_callback_query(call.id, "⚠️ ফোল্ডার খালি!", show_alert=True)
    markup = types.InlineKeyboardMarkup(row_width=1)
    for f_idx, f in enumerate(files):
        markup.add(types.InlineKeyboardButton(f"🔥 {f['name']}", callback_data=f"gets_{idx}_{f_idx}"))
    bot.edit_message_text(f"📂 <b>{folder_name}</b>", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("gets_"))
def cb_get_silver_file(call):
    _, idx, f_idx = call.data.split("_")
    folder_name = list(db["silver_files"].keys())[int(idx)]
    file_obj = db["silver_files"][folder_name][int(f_idx)]
    user = get_user(call.from_user.id)
    user["downloads"].insert(0, {"name": file_obj["name"], "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    save_db()
    bot.send_document(call.message.chat.id, file_obj["file_id"], caption=f"🔥 <b>{file_obj['name']}</b>")

@bot.message_handler(func=lambda m: m.text == "💠 Premium Packages")
def menu_premium(message):
    if is_maintenance(message.from_user.id): return send_maintenance_msg(message.chat.id)
    joined, missing = check_force_join(message.from_user.id)
    if not joined: return send_force_join_msg(message.chat.id, missing)
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, p in enumerate(db["premium_packages"]):
        markup.add(types.InlineKeyboardButton(f"🧾 {p['name']} — ৳{p['price']} • {'SOLD' if p.get('sold') else 'BUY'}", callback_data=f"buypkg_{idx}"))
    bot.send_message(message.chat.id, "💠 <b>Premium Packages</b>\n━━━━━━━━━━━━━━━━━━━━", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("buypkg_"))
def cb_buy_pkg(call):
    idx = int(call.data.split("_")[1])
    pkg = db["premium_packages"][idx]
    if pkg.get("sold"): return bot.answer_callback_query(call.id, "❌ SOLD!", show_alert=True)
    user = get_user(call.from_user.id)
    price = pkg["price"]
    if user["bot_balance"] + user["ref_balance"] < price:
        return bot.answer_callback_query(call.id, f"❌ পর্যাপ্ত ব্যালেন্স নেই! প্রয়োজন ৳{price}", show_alert=True)
    if user["bot_balance"] >= price:
        user["bot_balance"] -= price
    else:
        rem = price - user["bot_balance"]
        user["bot_balance"] = 0
        user["ref_balance"] -= rem
    pkg["sold"] = True
    save_db()
    bot.send_document(call.message.chat.id, pkg["file_id"], caption=f"💎 <b>{pkg['name']}</b> | Paid: ৳{price}")

# ================= OTHER USER MENUS =================
@bot.message_handler(func=lambda m: m.text == "📁 My Files")
def menu_my_files(message):
    user = get_user(message.from_user.id)
    dls = user["downloads"][:15]
    body = "\n".join([f"• <b>{d['name']}</b> — {d['time']}" for d in dls]) if dls else "কোনো ফাইল নেই।"
    bot.send_message(message.chat.id, f"📁 <b>My Files / Downloads</b>\n━━━━━━━━━━━━━━━━━━━━\n{body}")

@bot.message_handler(func=lambda m: m.text == "👥 Profile & Balance")
def menu_profile(message):
    user_id = message.from_user.id
    user = get_user(user_id, message.from_user.first_name, message.from_user.username)
    bot.send_message(
        message.chat.id,
        f"👥 <b>Profile & Balance</b>\n━━━━━━━━━━━━━━━━━━━━\n"
        f"Name: {user['name']}\nID: <code>{user_id}</code>\n"
        f"💳 Bot Balance: ৳{user['bot_balance']}\n🎁 Referral Balance: ৳{user['ref_balance']}\n"
        f"👥 Referrals: {user['referrals']}\n🔥 Total credited: ৳{user['total_credited']}"
    )

@bot.message_handler(func=lambda m: m.text == "👥 Refer & Earn")
def menu_refer(message):
    user_id = message.from_user.id
    user = get_user(user_id)
    ref_link = f"https://t.me/{bot.get_me().username}?start={user_id}"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📤 Share Link", url=f"https://t.me/share/url?url={ref_link}"))
    bot.send_message(message.chat.id, f"👥 <b>Refer & Earn</b>\n🔗 <code>{ref_link}</code>\n👥 Referrals: {user['referrals']}\n🎁 Bonus: ৳{user['ref_balance']}", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text == "🔑 Redeem Code")
def menu_redeem(message):
    if is_maintenance(message.from_user.id): return send_maintenance_msg(message.chat.id)
    msg = bot.send_message(message.chat.id, "🎟 আপনার Redeem Code পাঠান:")
    bot.register_next_step_handler(msg, process_redeem_code)

def process_redeem_code(message):
    code = message.text.strip()
    uid = str(message.from_user.id)
    if code not in db["redeem_codes"]: return bot.send_message(message.chat.id, "❌ ভুল কোড!")
    rc = db["redeem_codes"][code]
    if uid in rc["used_by"] or rc["uses"] <= 0: return bot.send_message(message.chat.id, "⚠️ কোডটি ব্যবহৃত!")
    rc["uses"] -= 1
    rc["used_by"].append(uid)
    user = get_user(message.from_user.id)
    user["bot_balance"] += rc["amount"]
    user["total_credited"] += rc["amount"]
    save_db()
    bot.send_message(message.chat.id, f"🎉 ৳{rc['amount']} যোগ হয়েছে!")

@bot.message_handler(func=lambda m: m.text == "📌 Earn Bot Money")
def menu_earn(message):
    if is_maintenance(message.from_user.id): return send_maintenance_msg(message.chat.id)
    tasks = db["earn_tasks"]
    if not tasks: return bot.send_message(message.chat.id, "এখনো কোনো Earn Task নেই।")
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, t in enumerate(tasks):
        markup.add(types.InlineKeyboardButton(f"🎯 {t['title']} (+৳{t['reward']})", callback_data=f"task_{idx}"))
    bot.send_message(message.chat.id, "📌 <b>Earn Bot Money Tasks</b>", reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("task_"))
def cb_do_task(call):
    idx = int(call.data.split("_")[1])
    task = db["earn_tasks"][idx]
    user = get_user(call.from_user.id)
    if idx in user["completed_tasks"]: return bot.answer_callback_query(call.id, "✅ ইতিমধ্যে সম্পন্ন!", show_alert=True)
    user["completed_tasks"].append(idx)
    user["bot_balance"] += task["reward"]
    user["total_credited"] += task["reward"]
    save_db()
    bot.send_message(call.message.chat.id, f"🔗 লিংক: {task['link']}\n✅ +৳{task['reward']} যোগ হয়েছে!")

@bot.message_handler(func=lambda m: m.text == "💠 Leaderboard")
def menu_leaderboard(message):
    sorted_users = sorted(db["users"].items(), key=lambda x: x[1].get("referrals", 0), reverse=True)[:10]
    medals = ["🥇", "🥈", "🥉"]
    lines = ["🏆 <b>Leaderboard</b>\n━━━━━━━━━━━━━━━━━━━━"]
    for i, (uid, u) in enumerate(sorted_users):
        lines.append(f"{medals[i] if i < 3 else '💠'} <b>{u['name']}</b> — {u['referrals']} referrals | ৳{u['total_credited']}")
    bot.send_message(message.chat.id, "\n".join(lines))

@bot.message_handler(func=lambda m: m.text == "▶️ How to Use")
def menu_how_to_use(message):
    vid = db["settings"].get("tutorial_video_id")
    if vid: bot.send_video(message.chat.id, vid, caption=db["settings"].get("tutorial_caption", "🎬 How to Use"))
    else: bot.send_message(message.chat.id, "🎬 <b>How to Use</b>\n1. Store থেকে প্রোডাক্ট কিনুন।\n2. Free Store ও Silver VIP আনলক করতে রেফার করুন।")

@bot.message_handler(func=lambda m: m.text == "🙋‍♂️ Support")
def menu_support(message):
    bot.send_message(message.chat.id, f"🇧🇩 Support: {db['settings']['support_user']}")

# ================= DUAL ADMIN PANEL (WITH DELETE CATEGORIES) =================
def admin_panel_markup(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🛍 Add Store Cat", callback_data="adm_st_cat"),
        types.InlineKeyboardButton("➕ Add Store Product", callback_data="adm_st_add")
    )
    markup.add(
        types.InlineKeyboardButton("🎁 Add Free Store Item", callback_data="adm_fr_add"),
        types.InlineKeyboardButton("💎 Add Premium Pkg", callback_data="adm_add_prem")
    )
    markup.add(
        types.InlineKeyboardButton("📤 Upload Bronze File", callback_data="adm_up_bronze"),
        types.InlineKeyboardButton("📤 Upload Silver File", callback_data="adm_up_silver")
    )
    markup.add(
        types.InlineKeyboardButton("🗑 Delete Cat/Folders", callback_data="adm_del_cats"),
        types.InlineKeyboardButton("🧹 Clear Files/Stock", callback_data="adm_del_files")
    )
    if has_full_access(user_id):
        m_status = "ON 🔴" if db["settings"].get("maintenance") else "OFF 🟢"
        markup.add(
            types.InlineKeyboardButton(f"🚧 Maintenance: {m_status}", callback_data="adm_toggle_maint"),
            types.InlineKeyboardButton("📢 Force Join Add/Del", callback_data="adm_fsub")
        )
        markup.add(
            types.InlineKeyboardButton("🔢 Set Silver Ref Req", callback_data="adm_set_ref"),
            types.InlineKeyboardButton("🎟 Create Redeem Code", callback_data="adm_redeem")
        )
        markup.add(
            types.InlineKeyboardButton("📌 Add Earn Task", callback_data="adm_task"),
            types.InlineKeyboardButton("🎬 Set Tutorial Video", callback_data="adm_video")
        )
        markup.add(
            types.InlineKeyboardButton("📣 Broadcast All", callback_data="adm_broadcast"),
            types.InlineKeyboardButton("📊 Bot Stats", callback_data="adm_stats")
        )
    if user_id == SUPER_ADMIN_ID:
        markup.add(types.InlineKeyboardButton("👮‍♂️ Manage 2nd Admin", callback_data="adm_manage_2nd"))
    return markup

@bot.message_handler(commands=["admin"])
@bot.message_handler(func=lambda m: m.text == "👑 Admin Panel")
def open_admin_panel(message):
    if not is_admin(message.from_user.id): return
    bot.send_message(message.chat.id, "👑 <b>Admin Control Panel</b>", reply_markup=admin_panel_markup(message.from_user.id))

# --- DELETE ANY CATEGORY / FOLDER ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_del_cats")
def cb_del_cats_menu(call):
    if not is_admin(call.from_user.id): return
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🛒 Delete Store Category", callback_data="dcmenu_store"),
        types.InlineKeyboardButton("🥉 Delete Bronze Folder", callback_data="dcmenu_bronze"),
        types.InlineKeyboardButton("🥈 Delete Silver Folder", callback_data="dcmenu_silver"),
        types.InlineKeyboardButton("🔙 Back", callback_data="adm_home_cb")
    )
    bot.edit_message_text("🗑 <b>কোন ক্যাটাগরি/ফোল্ডার ডিলিট করতে চান?</b>", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data == "adm_home_cb")
def cb_adm_home(call):
    bot.edit_message_text("👑 <b>Admin Control Panel</b>", call.message.chat.id, call.message.message_id, reply_markup=admin_panel_markup(call.from_user.id))

@bot.callback_query_handler(func=lambda c: c.data.startswith("dcmenu_"))
def cb_show_deletable_cats(call):
    if not is_admin(call.from_user.id): return
    cat_type = call.data.split("_")[1]
    if cat_type == "store":
        keys = list(db["store_categories"].keys())
    elif cat_type == "bronze":
        keys = list(db["bronze_files"].keys())
    else:
        keys = list(db["silver_files"].keys())

    if not keys:
        return bot.answer_callback_query(call.id, "⚠️ ডিলিট করার মতো কোনো ক্যাটাগরি নেই!", show_alert=True)

    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, k in enumerate(keys):
        markup.add(types.InlineKeyboardButton(f"❌ {k}", callback_data=f"dodelcat_{cat_type}_{idx}"))
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="adm_del_cats"))
    bot.edit_message_text(f"ডিলিট করতে নামের ওপর ক্লিক করুন ({cat_type.upper()}):", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("dodelcat_"))
def cb_do_delete_cat(call):
    if not is_admin(call.from_user.id): return
    _, cat_type, idx = call.data.split("_")
    idx = int(idx)
    if cat_type == "store":
        target_dict = db["store_categories"]
    elif cat_type == "bronze":
        target_dict = db["bronze_files"]
    else:
        target_dict = db["silver_files"]

    keys = list(target_dict.keys())
    if idx < len(keys):
        removed = keys[idx]
        del target_dict[removed]
        save_db()
        bot.answer_callback_query(call.id, f"✅ ডিলিট হয়েছে: {removed}", show_alert=True)
    # Refresh list
    call.data = f"dcmenu_{cat_type}"
    cb_show_deletable_cats(call)

# --- Maintenance Toggle ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_toggle_maint")
def cb_toggle_maint(call):
    if not has_full_access(call.from_user.id): return
    db["settings"]["maintenance"] = not db["settings"].get("maintenance", False)
    save_db()
    status_txt = "চালু (ON 🔴)" if db["settings"]["maintenance"] else "বন্ধ (OFF 🟢)"
    bot.answer_callback_query(call.id, f"🚧 Maintenance Mode এখন {status_txt}", show_alert=True)
    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=admin_panel_markup(call.from_user.id))

# --- Store Category & Products ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_st_cat")
def cb_adm_st_cat(call):
    msg = bot.send_message(call.message.chat.id, "🛍 নতুন Store Category এর নাম লিখুন:")
    bot.register_next_step_handler(msg, lambda m: (db["store_categories"].setdefault(m.text.strip(), []), save_db(), bot.send_message(m.chat.id, f"✅ ক্যাটাগরি <b>{m.text.strip()}</b> তৈরি হয়েছে!")))

@bot.callback_query_handler(func=lambda c: c.data == "adm_st_add")
def cb_adm_st_add(call):
    cats = list(db["store_categories"].keys())
    if not cats: return bot.answer_callback_query(call.id, "আগে Category তৈরি করুন!", show_alert=True)
    markup = types.InlineKeyboardMarkup(row_width=2)
    for c in cats: markup.add(types.InlineKeyboardButton(c, callback_data=f"staddc_{c}"))
    bot.edit_message_text("কোন ক্যাটাগরিতে প্রোডাক্ট অ্যাড করবেন?", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("staddc_"))
def cb_st_add_name(call):
    cat = call.data.replace("staddc_", "", 1)
    msg = bot.send_message(call.message.chat.id, f"🛍 <b>{cat}</b>-এ প্রোডাক্টের নাম লিখুন:")
    bot.register_next_step_handler(msg, lambda m: bot.register_next_step_handler(bot.send_message(m.chat.id, "💰 দাম কত টাকা? (সংখ্যা):"), st_step_content, cat, m.text.strip()))

def st_step_content(message, cat, name):
    if not message.text.isdigit(): return bot.send_message(message.chat.id, "❌ শুধু সংখ্যা দিন।")
    msg = bot.send_message(message.chat.id, "📤 এখন Account Details (Text) অথবা Cookie File (Document) পাঠান:")
    bot.register_next_step_handler(msg, st_step_save, cat, name, int(message.text))

def st_step_save(message, cat, name, price):
    ptype, content = ("file", message.document.file_id) if message.document else ("text", message.text)
    db["store_categories"][cat].append({"name": name, "price": price, "type": ptype, "content": content, "sold": False})
    save_db()
    bot.send_message(message.chat.id, f"✅ স্টোরে যুক্ত হয়েছে: {name} — ৳{price}")
    notify_all_users(f"🆕 <b>নতুন প্রোডাক্ট!</b>\n🛍 {cat} | {name}\n💰 ৳{price}", "🛒 View Store", "open_store_cb")

@bot.callback_query_handler(func=lambda c: c.data == "adm_fr_add")
def cb_adm_fr_add(call):
    msg = bot.send_message(call.message.chat.id, "🎁 Free Store প্রোডাক্টের নাম লিখুন:")
    bot.register_next_step_handler(msg, lambda m: bot.register_next_step_handler(bot.send_message(m.chat.id, "🔢 কয়টি রেফার লাগবে?:"), fr_step_content, m.text.strip()))

def fr_step_content(message, name):
    if not message.text.isdigit(): return
    msg = bot.send_message(message.chat.id, "📤 Account Details (Text) অথবা Cookie File পাঠান:")
    bot.register_next_step_handler(msg, fr_step_save, name, int(message.text))

def fr_step_save(message, name, ref_req):
    ptype, content = ("file", message.document.file_id) if message.document else ("text", message.text)
    db["free_store"].append({"name": name, "ref_req": ref_req, "type": ptype, "content": content, "sold": False})
    save_db()
    bot.send_message(message.chat.id, f"✅ Free Store-এ যুক্ত হয়েছে: {name}")
    notify_all_users(f"🎁 <b>Free Store-এ নতুন আইটেম!</b>\n📦 {name} ({ref_req} Refer)", "🎁 Open Free Store", "open_freestore_cb")

# --- Admin Management, Files, FSub, Settings ---
@bot.callback_query_handler(func=lambda c: c.data == "adm_manage_2nd")
def cb_manage_2nd(call):
    if call.from_user.id != SUPER_ADMIN_ID: return
    sec_str = str(SECOND_ADMIN_ID)
    exists = sec_str in db["admins"]
    full = db["admins"].get(sec_str, {}).get("full_access", False)
    markup = types.InlineKeyboardMarkup(row_width=1)
    if exists:
        markup.add(types.InlineKeyboardButton("⬇️ Set Limited" if full else "⬆️ Give Full Permission", callback_data="sec_full_off" if full else "sec_full_on"))
        markup.add(types.InlineKeyboardButton("🗑 Remove 2nd Admin", callback_data="sec_remove"))
    else:
        markup.add(types.InlineKeyboardButton("➕ Re-Add 2nd Admin", callback_data="sec_readd"))
    bot.edit_message_text(f"👮‍♂️ <b>2nd Admin:</b> <code>{SECOND_ADMIN_ID}</code>\nStatus: {'Active' if exists else 'Removed'}\nFull Access: {full}", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("sec_"))
def cb_sec_actions(call):
    if call.from_user.id != SUPER_ADMIN_ID: return
    sec_str = str(SECOND_ADMIN_ID)
    if call.data == "sec_full_on": db["admins"][sec_str]["full_access"] = True
    elif call.data == "sec_full_off": db["admins"][sec_str]["full_access"] = False
    elif call.data == "sec_remove": db["admins"].pop(sec_str, None)
    elif call.data == "sec_readd": db["admins"][sec_str] = {"role": "sub", "full_access": False}
    save_db()
    cb_manage_2nd(call)

@bot.callback_query_handler(func=lambda c: c.data in ["adm_up_bronze", "adm_up_silver"])
def cb_choose_upload_folder(call):
    cat = "bronze" if call.data == "adm_up_bronze" else "silver"
    markup = types.InlineKeyboardMarkup(row_width=1)
    for idx, f in enumerate(db[f"{cat}_files"].keys()):
        markup.add(types.InlineKeyboardButton(f, callback_data=f"upcat_{cat}_{idx}"))
    bot.edit_message_text(f"📂 ফোল্ডার সিলেক্ট করুন ({cat.upper()}):", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("upcat_"))
def cb_ask_file(call):
    _, cat, idx = call.data.split("_")
    folder_name = list(db[f"{cat}_files"].keys())[int(idx)]
    msg = bot.send_message(call.message.chat.id, f"📤 <b>{folder_name}</b>-এর জন্য ফাইল পাঠান:")
    bot.register_next_step_handler(msg, save_uploaded_file, cat, folder_name)

def save_uploaded_file(message, cat, folder_name):
    if not message.document: return bot.send_message(message.chat.id, "❌ Document পাঠান।")
    fname = message.caption.strip() if message.caption else message.document.file_name
    db[f"{cat}_files"][folder_name].append({"name": fname, "file_id": message.document.file_id})
    save_db()
    bot.send_message(message.chat.id, f"✅ ফাইল যুক্ত হয়েছে: {fname}")
    notify_all_users(f"🆕 <b>নতুন ফ্রি নেট ফাইল!</b>\n📂 {folder_name}\n📄 {fname}")

@bot.callback_query_handler(func=lambda c: c.data == "adm_add_prem")
def cb_add_prem(call):
    msg = bot.send_message(call.message.chat.id, "💎 প্রিমিয়াম প্যাকেজের নাম লিখুন:")
    bot.register_next_step_handler(msg, lambda m: bot.register_next_step_handler(bot.send_message(m.chat.id, "💰 দাম (সংখ্যা):"), prem_step_file, m.text.strip()))

def prem_step_file(message, pkg_name):
    if not message.text.isdigit(): return
    msg = bot.send_message(message.chat.id, "📤 ফাইলটি আপলোড করুন:")
    bot.register_next_step_handler(msg, prem_step_save, pkg_name, int(message.text))

def prem_step_save(message, pkg_name, price):
    if not message.document: return
    db["premium_packages"].append({"name": pkg_name, "price": price, "file_id": message.document.file_id, "sold": False})
    save_db()
    bot.send_message(message.chat.id, f"✅ Premium Package যুক্ত হয়েছে: {pkg_name}")

@bot.callback_query_handler(func=lambda c: c.data == "adm_del_files")
def cb_del_files(call):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🧹 Clear All Bronze Files", callback_data="clr_bronze"),
        types.InlineKeyboardButton("🧹 Clear All Silver Files", callback_data="clr_silver"),
        types.InlineKeyboardButton("🧹 Clear All Premium Packages", callback_data="clr_prem"),
        types.InlineKeyboardButton("🧹 Clear All Free Store Items", callback_data="clr_freestore"),
        types.InlineKeyboardButton("🔙 Back", callback_data="adm_home_cb")
    )
    bot.edit_message_text("কোনটি ক্লিয়ার করবেন?", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data.startswith("clr_"))
def cb_clear_cat(call):
    t = call.data.split("_")[1]
    if t == "bronze":
        for k in db["bronze_files"]: db["bronze_files"][k] = []
    elif t == "silver":
        for k in db["silver_files"]: db["silver_files"][k] = []
    elif t == "prem":
        db["premium_packages"] = []
    elif t == "freestore":
        db["free_store"] = []
    save_db()
    bot.answer_callback_query(call.id, "✅ ক্লিয়ার করা হয়েছে!", show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data == "adm_fsub")
def cb_adm_fsub(call):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("➕ Add", callback_data="fsub_add"), types.InlineKeyboardButton("🗑 Clear", callback_data="fsub_clear"))
    bot.edit_message_text("📢 Force Join Channels:", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda c: c.data == "fsub_add")
def cb_fsub_add(call):
    msg = bot.send_message(call.message.chat.id, "<code>@username | https://t.me/username | Name</code>")
    bot.register_next_step_handler(msg, lambda m: (db["settings"]["force_channels"].append({"id": m.text.split("|")[0].strip(), "link": m.text.split("|")[1].strip(), "name": m.text.split("|")[2].strip() if len(m.text.split("|")) > 2 else "Channel"}), save_db(), bot.send_message(m.chat.id, "✅ যুক্ত হয়েছে!")))

@bot.callback_query_handler(func=lambda c: c.data == "fsub_clear")
def cb_fsub_clear(call):
    db["settings"]["force_channels"] = []
    save_db()
    bot.answer_callback_query(call.id, "✅ রিমুভ করা হয়েছে!", show_alert=True)

@bot.callback_query_handler(func=lambda c: c.data == "adm_set_ref")
def cb_adm_set_ref(call):
    msg = bot.send_message(call.message.chat.id, "Silver রেফার সংখ্যা লিখুন:")
    bot.register_next_step_handler(msg, lambda m: (db["settings"].__setitem__("silver_ref_req", int(m.text)), save_db(), bot.send_message(m.chat.id, "✅ আপডেট হয়েছে!")) if m.text.isdigit() else None)

@bot.callback_query_handler(func=lambda c: c.data == "adm_redeem")
def cb_adm_redeem(call):
    msg = bot.send_message(call.message.chat.id, "<code>CODE | AMOUNT | LIMIT</code>")
    bot.register_next_step_handler(msg, save_redeem_code)

def save_redeem_code(message):
    p = [x.strip() for x in message.text.split("|")]
    if len(p) == 3 and p[1].isdigit() and p[2].isdigit():
        db["redeem_codes"][p[0]] = {"amount": int(p[1]), "uses": int(p[2]), "used_by": []}
        save_db()
        bot.send_message(message.chat.id, f"✅ কোড তৈরি: <code>{p[0]}</code>")

@bot.callback_query_handler(func=lambda c: c.data == "adm_task")
def cb_adm_task(call):
    msg = bot.send_message(call.message.chat.id, "<code>Title | Link | Reward</code>")
    bot.register_next_step_handler(msg, save_earn_task)

def save_earn_task(message):
    p = [x.strip() for x in message.text.split("|")]
    if len(p) == 3 and p[2].isdigit():
        db["earn_tasks"].append({"title": p[0], "link": p[1], "reward": int(p[2])})
        save_db()
        bot.send_message(message.chat.id, "✅ টাস্ক যুক্ত হয়েছে!")

@bot.callback_query_handler(func=lambda c: c.data == "adm_video")
def cb_adm_video(call):
    msg = bot.send_message(call.message.chat.id, "🎬 How to Use ভিডিও পাঠান:")
    bot.register_next_step_handler(msg, lambda m: (db["settings"].__setitem__("tutorial_video_id", m.video.file_id), save_db(), bot.send_message(m.chat.id, "✅ সেট হয়েছে!")) if m.video else None)

@bot.callback_query_handler(func=lambda c: c.data == "adm_broadcast")
def cb_adm_broadcast(call):
    msg = bot.send_message(call.message.chat.id, "📣 ব্রডকাস্ট মেসেজ লিখুন:")
    bot.register_next_step_handler(msg, lambda m: (notify_all_users(f"📢 <b>Admin Notice:</b>\n\n{m.text}"), bot.send_message(m.chat.id, "✅ ব্রডকাস্ট শুরু হয়েছে!")))

@bot.callback_query_handler(func=lambda c: c.data == "adm_stats")
def cb_adm_stats(call):
    bot.answer_callback_query(call.id, f"👥 Users: {len(db['users'])} | Store Cats: {len(db['store_categories'])} | Pending Dep: {sum(1 for x in db['pending_deposits'].values() if x['status']=='pending')}", show_alert=True)

# ================= RENDER KEEP-ALIVE & AUTO MENU =================
@app.route("/", methods=["GET"])
def health_check():
    return "FREE NET & STORE BOT RUNNING 24/7!", 200

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

def run_bot():
    bot.remove_webhook()
    try:
        bot.set_my_commands([
            types.BotCommand("start", "Start the bot & open main menu"),
            types.BotCommand("admin", "Open Admin Panel (Admins only)")
        ])
    except Exception:
        pass
    while True:
        try:
            bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except Exception as e:
            print("Polling error:", e)
            time.sleep(5)

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    run_bot()
