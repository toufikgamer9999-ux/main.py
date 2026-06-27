# Source: Hossain's Custom Format Code
import telebot, instaloader, time, os, pyotp, threading, sys, requests, base64, uuid, re
from telebot import types, apihelper
from concurrent.futures import ThreadPoolExecutor
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask, request

# মিডলওয়্যার চালু রাখা হচ্ছে
apihelper.ENABLE_MIDDLEWARE = True

# ================= [ টোকন ইনপুট নেওয়া ] =================
BOT_TOKEN = os.environ.get("BOT_TOKEN")

# ================= [ বোট চালু ] =================
try:
    bot = telebot.TeleBot(BOT_TOKEN)
    print(f"✅ বোট সফলভাবে চালু হয়েছে!")
    print(f"📡 বট টেস্ট করা হচ্ছে...")
    bot.get_me()  # টোকন ভ্যালিড কিনা চেক করা
    print(f"✅ টোকন ভ্যালিড!")
except Exception as e:
    print(f"❌ টোকন ইনভ্যালিড বা বোট চালু হয়নি: {e}")
    sys.exit(1)

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
user_sessions = {}

# প্রগ্রেস বার কন্ট্রোল করার গ্লোবাল লক ও টাইম ট্র্যাকার
progress_lock = threading.Lock()
last_update_time = {}

# ================= [ বাটন ও সিকিউরিটি ফিল্টার ] =================
def get_start_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("🚀 START EXTRACTING"))
    return markup

def get_cancel_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("❌ CANCEL"))
    return markup

# ================= [ লাইভ প্রগ্রেস বার ইঞ্জিন ] =================
def send_progress(chat_id, message_id, current, total):
    global last_update_time
    now = time.time()
    
    if current < total and chat_id in last_update_time and (now - last_update_time[chat_id]) < 1.0:
        return
        
    last_update_time[chat_id] = now
    
    percentage = int((current / total) * 100) if total > 0 else 0
    block = int(percentage / 10)
    progress_bar = "██" * block + "░░" * (10 - block)
    
    status_text = f"""╔════════════════════════╗
║ 𖣠 𝐏𝐑𝐎𝐂𝐄𝐒𝐒𝐈𝐍𝐆 𝐃𝐀𝐓𝐀 :                        ║
╚════════════════════════╝
𝐋𝐢𝐯𝐞 **𝐏𝐫𝐨𝐠𝐫𝐞𝐬𝐬 :** [{progress_bar}]  `{percentage}%`
𒀭**𝐒𝐭𝐚𝐭𝐮𝐬 ❯❯** `{current}` / `{total}` Processed
───────────────────────
⚙️ `Engine Running In Background`..."""
    
    try:
        with progress_lock:
            bot.edit_message_text(status_text, chat_id, message_id, parse_mode="Markdown")
    except Exception:
        pass

# ================= [ লগইন ইঞ্জিন ] =================
def login_worker(chat_id, u, p, k):
    if chat_id not in user_sessions: return
    L = instaloader.Instaloader(quiet=True, max_connection_attempts=1)
    L.context._session.headers.update({'User-Agent': UA})
    try:
        L.login(u, p)
        save_success(chat_id, L, u, p)
    except:
        try:
            # 2FA কি থেকে সব স্পেস রিমুভ করে কোড জেনারেট করা হচ্ছে
            totp = pyotp.TOTP(k.replace(" ", "").replace("\t", ""))
            L.two_factor_login(totp.now())
            save_success(chat_id, L, u, p)
        except:
            if chat_id in user_sessions:
                user_sessions[chat_id]['failed_list'].append(u)
                user_sessions[chat_id]['current_count'] += 1
                
                send_progress(
                    chat_id, 
                    user_sessions[chat_id]['active_msg_id'], 
                    user_sessions[chat_id]['current_count'], 
                    user_sessions[chat_id]['total_accounts']
                )

def save_success(chat_id, L, u, p):
    if chat_id in user_sessions:
        cookies = L.context._session.cookies.get_dict()
        ck_str = "; ".join([f"{key}={val}" for key, val in cookies.items()])
        user_sessions[chat_id]['results'].append(f"{u}|{p}|{ck_str}")
        
        user_sessions[chat_id]['current_count'] += 1
        
        send_progress(
            chat_id, 
            user_sessions[chat_id]['active_msg_id'], 
            user_sessions[chat_id]['current_count'], 
            user_sessions[chat_id]['total_accounts']
        )

# ================= [ প্রসেস হ্যান্ডলার ] =================
@bot.message_handler(commands=['start'])
def start_cmd(message):
    bot.send_chat_action(message.chat.id, 'typing')
    
    import datetime
    current_time = datetime.datetime.now().strftime("%H:%M:%S")
    
    welcome_text = f"""╔════════════════════════╗
║       👑 𝗩𝗜𝗣 𝗖𝗢𝗢𝗞𝗜𝗘𝗦 𝗕𝗢𝗧 👑          ║
╚════════════════════════╝
•                    ── ⋆⋅𖤓⋅⋆ ──                    •
⚡ **𝐒𝐭𝐚𝐭𝐮𝐬:** ONLINE 🟢
🛡 **𝐌𝐨𝐨𝐝:** `DIRECT EXPRESS ACTIVE`
───────────────────────
👤 **𝐔𝐬𝐞𝐫:** `{message.from_user.first_name}`
🆔 **𝐈𝐃:** `{message.from_user.id}`
⏰ **𝐓𝐢𝐦𝐞:** `{current_time}`
───────────────────────
`নিচের অপশন থেকে আপনার কাজ শুরু করুন`:"""
    
    bot.send_message(message.chat.id, welcome_text, parse_mode="Markdown", reply_markup=get_start_markup())

@bot.message_handler(func=lambda m: m.text == "❌ CANCEL")
def cancel_work(message):
    user_sessions.pop(message.chat.id, None)
    bot.clear_step_handler_by_chat_id(message.chat.id)
    bot.send_chat_action(message.chat.id, 'typing')
    bot.send_message(message.chat.id, """╔════════════════════════╗
║🔴𝗧𝗔𝗦𝗞 𝗖𝗔𝗡𝗖𝗘𝗟𝗟𝗘𝗗 :                          ║
╚════════════════════════╝
🚫 Operation successfully cancelled.
🔄 Click below to start over.
… … …
… !""", reply_markup=get_start_markup())

@bot.message_handler(func=lambda m: m.text == "🚀 START EXTRACTING")
def step1(message):
    bot.send_chat_action(message.chat.id, 'typing')
    msg = bot.send_message(message.chat.id, """╔════════════════════════╗
║📝 𝗔𝗖𝗖𝗢𝗨𝗡𝗧 𝗟𝗜𝗦𝗧 𝗜𝗡𝗣𝗨𝗧:                  ║
╚════════════════════════╝
আপনার অ্যাকাউন্ট লিস্ট দিন (প্রতি লাইনে একটি):

`username  password  2FA_KEY_WITH_SPACES`""", parse_mode="Markdown", reply_markup=get_cancel_markup())
    bot.register_next_step_handler(msg, process_bulk_input)

def process_bulk_input(message):
    if message.text == "❌ CANCEL": return
    chat_id = message.chat.id
    
    lines = [line.strip() for line in message.text.splitlines() if line.strip()]
    
    u_list = []
    p_list = []
    keys_list = []
    
    for line in lines:
        # রেগুলার এক্সপ্রেশন দিয়ে প্রথম দুটি অংশ (username ও password) আলাদা করা হচ্ছে
        # এটি ট্যাব (\t) অথবা একাধিক স্পেস উভয়ক্ষেত্রেই নিখুঁত কাজ করবে
        parts = re.split(r'\s+', line, maxsplit=2)
        if len(parts) == 3:
            u_list.append(parts[0].strip())
            p_list.append(parts[1].strip())
            keys_list.append(parts[2].strip())
            
    if not u_list:
        bot.send_message(chat_id, "❌ সঠিক ফরম্যাটে কোনো অ্যাকাউন্ট পাওয়া যায়নি! আবার চেষ্টা করুন।", reply_markup=get_start_markup())
        return

    user_sessions[chat_id] = {
        'u_list': u_list, 
        'p_list': p_list,
        'keys_list': keys_list,
        'results': [], 
        'failed_list': [], 
        'current_count': 0,
        'total_accounts': len(u_list)
    }
    
    bot.send_chat_action(chat_id, 'typing')
    prog_msg = bot.send_message(chat_id, "⏳ **𝐈𝐧𝐢𝐭𝐢𝐚𝐥𝐢𝐳𝐢𝐧𝐠 𝐄𝐱𝐭𝐫𝐚𝐜𝐭𝐢𝐨ൻ 𝐒𝐲𝐬𝐭𝐞𝐦...**", parse_mode="Markdown")
    user_sessions[chat_id]['active_msg_id'] = prog_msg.message_id
    
    def keep_typing():
        while chat_id in user_sessions:
            if user_sessions[chat_id].get('current_count', 0) >= len(u_list):
                break
            bot.send_chat_action(chat_id, 'typing')
            time.sleep(3)

    threading.Thread(target=keep_typing, daemon=True).start()
    executor = ThreadPoolExecutor(max_workers=100)
    
    for i in range(len(u_list)):
        if chat_id in user_sessions:
            executor.submit(login_worker, chat_id, u_list[i], p_list[i], keys_list[i])
            time.sleep(0.1)
    
    def finalize():
        executor.shutdown(wait=True)
        if chat_id in user_sessions:
            res = user_sessions[chat_id]['results']
            failed_res = user_sessions[chat_id]['failed_list']
            
            send_progress(chat_id, user_sessions[chat_id]['active_msg_id'], len(u_list), len(u_list))
            time.sleep(1)
            
            if failed_res:
                fail_fname = f"Failed_ID_List_999.txt"
                with open(fail_fname, "w") as f: f.write("\n".join(failed_res))
                bot.send_chat_action(chat_id, 'upload_document')
                bot.send_document(chat_id, open(fail_fname, "rb"), caption=f"🚫𝗙𝗮𝗶𝗹𝗱 𝗨𝘀𝗲𝗿𝗻𝗮𝗺𝗲 𝗟𝗶𝘀𝘁!\n" + f" 𝐓𝐨𝐭𝐚𝐥 𝐅𝐚𝐢𝐥𝐝: {len(failed_res)}")
                try: os.remove(fail_fname)
                except: pass
            
            if res:
                fname = f"Your_Cookies_File.txt"
                with open(fname, "w") as f: f.write("\n".join(res))
                
                markup = InlineKeyboardMarkup()
                submit_button = InlineKeyboardButton(text="📤 𝗦𝗨𝗕𝗠𝗜𝗧 𝗡𝗢𝗪 ", url="http://skysysx.net/e/boss")
                markup.add(submit_button)
                
                caption_text = f"""╔════════════════════════╗
║ 📊 𝗧𝗔𝗦𝗞 𝗥𝗘𝗣𝗢𝗥𝗧 𝗖𝗢𝗠𝗣𝗟𝗘𝗧𝗘𝗗        ║
╚════════════════════════╝
───────────────────────
🏁 **𝐒𝐮𝐜𝐞𝐬𝐬:** `{len(res)}`  ✅
❌ **𝐅𝐚𝐢𝐥𝐞𝐝:** `{len(failed_res)}`  🛑
───────────────────────
Your files are ready! Please submit it:"""
                
                bot.send_chat_action(chat_id, 'upload_document')
                with open(fname, "rb") as d:
                    bot.send_document(chat_id, d, caption=caption_text, parse_mode="Markdown", reply_markup=markup)
                    bot.send_chat_action(chat_id, 'typing')
                    bot.send_message(chat_id, """╔════════════════════════╗
║ ✅ 𝗧𝗔𝗦𝗞 𝗙𝗜𝗡𝗜𝗦𝗛𝗘𝗗                                ║
╚════════════════════════╝
• All processes are done.
• Tap the button below to start a new task.""", parse_mode="Markdown", reply_markup=get_start_markup())
                try: os.remove(fname)
                except: pass
            else:
                caption_text = f"""╔════════════════════════╗
║ 📊 𝗧𝗔𝗦𝗞 𝗥𝗘𝗣𝗢𝗥𝗧 𝗖𝗢𝗠𝗣𝗟𝗘𝗧𝗘𝗗        ║
╚════════════════════════╝
───────────────────────
🏁 **𝐒𝐮𝐜𝐞𝐬𝐬:** `0`  ✅
❌ **𝐅𝐚𝐢𝐥𝐞𝐝:** `{len(failed_res)}`  🛑
───────────────────────
🚫`No! Cookies extracted. Please try again`!"""
                bot.send_chat_action(chat_id, 'typing')
                bot.send_message(chat_id, caption_text, parse_mode="Markdown", reply_markup=get_start_markup())
                
            user_sessions.pop(chat_id, None)

    threading.Thread(target=finalize).start()

app = Flask(__name__)

WEBHOOK_URL_BASE = os.environ.get("WEBHOOK_URL_BASE") 
WEBHOOK_URL_PATH = f"/{BOT_TOKEN}/"

@app.route(WEBHOOK_URL_PATH, methods=['POST'])
def webhook():
    if request.headers.get('content-type') == 'application/json':
        json_string = request.get_data().decode('utf-8')
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return '', 200
    else:
        return 'Forbidden', 403

if __name__ == "__main__":
    bot.remove_webhook()
    bot.set_webhook(url=WEBHOOK_URL_BASE + WEBHOOK_URL_PATH)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

