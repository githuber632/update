import os
import sys
import subprocess

# --- АВТО-УСТАНОВКА ЗАВИСИМОСТЕЙ ---
def install_packages():
    packages = ["telethon", "requests", "cryptg", "hachoir"]
    for package in packages:
        try:
            __import__(package)
        except ImportError:
            print(f"📦 Installing {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])

try:
    import telethon
except ImportError:
    print("⚠️ Telethon not found. Starting auto-install...")
    install_packages()
    print("✅ Packages installed. Restarting script...")
    os.execv(sys.executable, ['python'] + sys.argv)

# --- ОСНОВНОЙ КОД ---
import re
import time
import asyncio
import json
import hashlib
import requests
from datetime import datetime, timedelta
from telethon import TelegramClient, events, types, functions
from telethon.tl.types import KeyboardButtonCallback, ReplyKeyboardMarkup, KeyboardButton, KeyboardButtonRow, UpdateBotPrecheckoutQuery, UpdateNewMessage, MessageActionPaymentSentMe, PeerChannel, MessageEntityUrl, MessageEntityTextUrl
from telethon.tl.functions.messages import SetBotPrecheckoutResultsRequest
from telethon.tl.functions.channels import LeaveChannelRequest, GetParticipantRequest, GetFullChannelRequest
from telethon.tl.types import ChannelParticipantCreator, ChannelParticipantAdmin
from telethon import Button
from telethon.errors.rpcerrorlist import MessageNotModifiedError, MessageDeleteForbiddenError

# --- 1. НАСТРОЙКИ И КЛЮЧИ ---
API_ID = 32900701
API_HASH = "a21bf02b688abe26cb666a994fe378c1"
BOT_TOKEN = "7687831973:AAGbSvCWGJ_19R3TlbsqcYDbcYmUqyUng8o"
ADMIN_ID = 7517039097

# Ключи API
VT_API_KEY = "e03047b6bca2a89fbe8fd48f314b926ccd8df917d18ba554ff7f0aa4adaa0a22"
URLSCAN_API_KEY = "0195b3db-a4d7-766a-8cd0-0b7838ea529a"
METADEFENDER_API_KEY = "fe8ae372ade03fc4c048945d5b7629d2"

DATA_FILE = "user_data.json"
CONFIG_FILE = "config.json"
MAX_FILE_SIZE = 50 * 1024 * 1024 # 50 MB Limit
TEMP_DIR = "downloads"

if not os.path.exists(TEMP_DIR):
    os.makedirs(TEMP_DIR)

# --- 2. ТЕКСТЫ ---
MESSAGES = {
    'ru': {
        'welcome': "👋 **Добро пожаловать!**\n\nЯ бот-защитник. Я проверяю файлы и ссылки через топовые мировые антивирусы.\n\nПожалуйста, выберите язык:",
        'language_selected': "🇷🇺 Язык установлен. Вы в главном меню.",
        'btn_buy_pro': "💎 Купить Pro",
        'btn_about': "ℹ️ О боте",
        'btn_support': "👨‍💻 Поддержка",
        'btn_lang': "🌐 Сменить язык",
        'btn_profile': "👤 Профиль",
        'btn_admin': "👑 Админ-панель",
        'btn_add_group': "➕ Добавить в группу",
        'about_text': "🤖 **TofrChecker Bot**\n\nЯ использую мощные движки для защиты вашего устройства.\n\nПросто отправьте мне файл или ссылку!",
        'support_text': "💬 **Поддержка**\n\nПо всем вопросам пишите создателю:\n👉 @tofr_uz",
        'ad_text': "🚀 **TOFR CHECKER PRO**\n\nЗачем рисковать безопасностью?\n\n⚡️ **Моментальная проверка**\nМы используем выделенные сервера для Pro-пользователей.\n\n🛡 **Тройная защита**\nВаш файл проверяется сразу через 3 мощнейших движка:\n1. VirusTotal (70+ антивирусов)\n2. URLScan.io (Глубокий анализ ссылок)\n3. MetaDefender (Корпоративная защита)\n\n🌍 **Дополнительно**\nДоступ к английскому языку и приоритетная поддержка.\n\n💎 **Цена: всего {} Stars** (навсегда)",
        'btn_pay': "Купить за {} ⭐️",
        'pro_title': "TofrChecker PRO",
        'pro_desc': "Доступ ко всем функциям защиты",
        'pro_thanks': "🎉 **УРА! Спасибо за покупку!** 🥳\n\nТеперь вы **PRO**-пользователь! Вам доступны все уровни защиты (Level 1, 2, 3). Бот стал быстрее и мощнее! 🚀",
        'pro_already': "✅ У вас уже активирован Pro-статус.",
        'scan_started': "🔍 **Инициализация TofrChecker...**",
        'downloading': "📥 **Скачивание:** {}%",
        'hashing': "🔢 **Сверка хеш-суммы...**",
        'uploading': "☁️ **Загрузка в облако...**",
        'analyzing': "⏳ **Анализ данных...**",
        'report_safe': "✅ **БЕЗОПАСНО**",
        'report_danger': "🔴 **ОБНАРУЖЕНА УГРОЗА**",
        'report_error': "🟡 **Ошибка проверки**",
        'file_too_big': "❌ **Файл слишком большой!**\nЛимит: 50 МБ.",
        'profile_text': "👤 **Ваш профиль**\n\n🆔 ID: `{}`\n🔰 Статус: **{}**\n📅 Регистрация: {}\n🌐 Язык: {}",
        'danger_warning': "\n⛔️ **НЕ ОТКРЫВАЙТЕ ЭТОТ ФАЙЛ!** ⛔️",
        # Группы
        'group_lang_select': "👋 **Привет! Я TofrChecker.**\nПожалуйста, выберите язык группы (только владелец):",
        'group_welcome': "✅ **Язык выбран!**\n\nЯ буду защищать эту группу.\nДля работы мне нужны права **Администратора**.\n\nНастройки:",
        'group_checking': "⚠️ **ОСТОРОЖНО! ИДЕТ ПРОВЕРКА...**",
        'group_safe': "✅ **Безопасно** | TofrChecker",
        'group_danger_deleted': "🚫 **Вредоносное сообщение удалено!**\n\n👤 Пользователь: {}\n🦠 Угроза: {}",
        'btn_group_on': "✅ Включить защиту",
        'btn_group_off': "❌ Выключить защиту",
        'group_protection_on': "🛡 **Защита ВКЛЮЧЕНА.** Я слежу за чатом.",
        'group_protection_off': "💤 **Защита ВЫКЛЮЧЕНА.** Я сплю.",
        'only_owner': "❌ Это может делать только владелец группы (или Админ бота)!",
        'group_bye': "😔 К сожалению, мне пора...",
        'btn_group_settings': "⚙️ Настройки",
        'group_settings_menu': "⚙️ **Настройки группы**\n\nЗащита: {}\nУдаление ссылок: {}\nУдаление файлов: {}",
        'btn_toggle_delete_links': "🔗 Удалять ссылки: {}",
        'btn_toggle_delete_files': "📁 Удалять файлы: {}",
        'group_setting_on': "ВКЛ",
        'group_setting_off': "ВЫКЛ",
        # Админка
        'admin_give_pro_msg': "✅ Pro статус выдан `{}`",
        'admin_remove_pro_msg': "➖ Pro статус забран у `{}`",
        'admin_price_set_msg': "✅ Новая цена Pro: **{} ⭐️**",
        'admin_promo_create_code_prompt': "✍️ Введите промокод (например, `NEWYEAR2025`):",
        'admin_promo_create_uses_prompt': "🔢 Сколько раз можно использовать промокод?",
        'admin_promo_create_duration_prompt': "🗓 На сколько дней давать Pro (число дней)?",
        'admin_promo_created_msg': "✅ Промокод `{}` создан: {} использований, {} дней.",
        'admin_promo_error': "❌ Ошибка создания промокода.",
        'admin_broadcast_prompt': "✍️ Введите текст рассылки (всем):",
        'admin_broadcast_done': "✅ Рассылка завершена: {} пользователей.",
        'admin_dm_id_prompt': "✍️ Введите ID пользователя для ЛС:",
        'admin_dm_text_prompt': "✍️ Введите сообщение:",
        'admin_dm_sent': "✅ Отправлено",
        'admin_error_id': "❌ Некорректный ID.",
        'admin_error_price': "❌ Некорректная цена. Введите число больше 0.",
        'admin_error_promo_uses': "❌ Некорректное количество использований.",
        'admin_error_promo_duration': "❌ Некорректное количество дней.",
        'admin_no_groups': "❌ Бот не состоит ни в одной группе.",
        'admin_group_leave_success': "✅ Вышел из `{}`",
        'admin_group_leave_error': "❌ Ошибка выхода: {}",
        'btn_download_db': "⬇️ Скачать DB",
        'btn_create_promo': "➕ Промокод",
        'btn_broadcast': "📢 Рассылка",
        'btn_dm': "📩 ЛС",
        # Промокод для юзера
        'btn_activate_promo': "🎁 Активировать промокод",
        'promo_enter_code_prompt': "🎁 Введите промокод:",
        'promo_invalid': "❌ Неверный промокод или истек срок действия.",
        'promo_activated': "🎉 Промокод активирован! Pro на {} дней.",
        'promo_already_pro': "✅ У вас уже есть Pro-статус."
    },
    'uz': {
        'welcome': "👋 **Xush kelibsiz!**\n\nMen TofrChecker himoyachi botman.\n\nIltimos, tilni tanlang:",
        'language_selected': "🇺🇿 Til tanlandi. Asosiy menyudasiz.",
        'btn_buy_pro': "💎 Pro sotib olish",
        'btn_about': "ℹ️ Bot haqida",
        'btn_support': "👨‍💻 Qo'llab-quvvatlash",
        'btn_lang': "🌐 Tilni o'zgartirish",
        'btn_profile': "👤 Profil",
        'btn_admin': "👑 Admin Panel",
        'btn_add_group': "➕ Guruhga qo'shish",
        'about_text': "🤖 **TofrChecker Bot**\n\nMen qurilmangizni himoya qilish uchun kuchli tizimlardan foydalanaman.\n\nShunchaki menga fayl yoki havola yuboring!",
        'support_text': "💬 **Yordam**\n\nBarcha savollar bo'yicha yaratuvchiga yozing:\n👉 @tofr_uz",
        'ad_text': "🚀 **TOFR CHECKER PRO**\n\nXavfsizlik bilan tavakkal qilmang!\n\n⚡️ **Tezkor tekshiruv**\nPro-foydalanuvchilar uchun alohida serverlar.\n\n🛡 **Uch karra himoya**\nFaylingiz birdaniga 3 ta kuchli tizim orqali tekshiriladi:\n1. VirusTotal (70+ antiviruslar)\n2. URLScan.io (Havolalar tahlili)\n3. MetaDefender (Korporativ himoya)\n\n🌍 **Qo'shimcha**\nIngliz tili va ustuvor yordam.\n\n💎 **Narxi: atigi {} Stars** (bir umrga)",
        'btn_pay': "{} ⭐️ ga sotib olish",
        'pro_title': "TofrChecker PRO",
        'pro_desc': "Barcha himoya funksiyalariga kirish",
        'pro_thanks': "🎉 **URA! Xaridingiz uchun rahmat!** 🥳\n\nEndi siz **PRO** foydalanuvchisiz! Sizga barcha himoya darajalari (Level 1, 2, 3) mavjud. Bot tezroq va kuchliroq bo'ldi! 🚀",
        'pro_already': "✅ Sizda Pro-status allaqachon mavjud.",
        'scan_started': "🔍 **TofrChecker ishga tushmoqda...**",
        'downloading': "📥 **Yuklanmoqda:** {}%",
        'hashing': "🔢 **Xesh tekshirilmoqda...**",
        'uploading': "☁️ **Bulutga yuklanmoqda...**",
        'analyzing': "⏳ **Tahlil qilinmoqda...**",
        'report_safe': "✅ **XAVFSIZ**",
        'report_danger': "🔴 **XAVF ANIQLANDI**",
        'report_error': "🟡 **Tekshirish xatosi**",
        'file_too_big': "❌ **Fayl juda katta!**\nLimit: 50 MB.",
        'profile_text': "👤 **Sizning profilingiz**\n\n🆔 ID: `{}`\n🔰 Status: **{}**\n📅 Ro'yxatdan o'tish: {}\n🌐 Til: {}",
        'danger_warning': "\n⛔️ **BU FAYLNI OCHMANG!** ⛔️",
        'group_lang_select': "👋 **Salom! Men TofrChecker.**\nIltimos, guruh tilini tanlang (faqat egasi):",
        'group_welcome': "✅ **Til tanlandi!**\n\nMen ushbu guruhni himoya qilaman.\nIshlashim uchun menga **Admin** huquqlari kerak.\n\nSozlamalar:",
        'group_checking': "⚠️ **EHTIYOT BO'LING! TEKSHIRILMOQDA...**",
        'group_safe': "✅ **Xavfsiz** | TofrChecker",
        'group_danger_deleted': "🚫 **Zararli xabar o'chirildi!**\n\n👤 Foydalanuvchi: {}\n🦠 Xavf: {}",
        'btn_group_on': "✅ Himoyani yoqish",
        'btn_group_off': "❌ Himoyani o'chirish",
        'group_protection_on': "🛡 **Himoya YOQILDI.** Men chatni kuzatmoqdaman.",
        'group_protection_off': "💤 **Himoya O'CHIRILDI.** Men uxlayapman.",
        'only_owner': "❌ Buni faqat guruh egasi qilishi mumkin!",
        'group_bye': "😔 Afsuski, men ketishim kerak...",
        'btn_group_settings': "⚙️ Sozlamalar",
        'group_settings_menu': "⚙️ **Guruh sozlamalari**\n\nHimoya holati: {}\nHavolalarni o'chirish: {}\nFayllarni o'chirish: {}",
        'btn_toggle_delete_links': "🔗 Havolalarni o'chirish: {}",
        'btn_toggle_delete_files': "📁 Fayllarni o'chirish: {}",
        'group_setting_on': "YOQILGAN",
        'group_setting_off': "O'CHIRILGAN",
        # Админка
        'admin_give_pro_msg': "✅ Pro holati `{}` ga berildi",
        'admin_remove_pro_msg': "➖ Pro holati `{}` dan olindi",
        'admin_price_set_msg': "✅ Yangi Pro narxi: **{} ⭐️**",
        'admin_promo_create_code_prompt': "✍️ Promokodni kiriting (masalan, `NEWYEAR2025`):",
        'admin_promo_create_uses_prompt': "🔢 Promokoddan necha marta foydalanish mumkin?",
        'admin_promo_create_duration_prompt': "🗓 Pro necha kunga beriladi (kunlar soni)?",
        'admin_promo_created_msg': "✅ Promokod `{}` yaratildi: {} foydalanish, {} kun.",
        'admin_promo_error': "❌ Promokod yaratishda xato.",
        'admin_broadcast_prompt': "✍️ Tarqatish matnini kiriting (hammaga):",
        'admin_broadcast_done': "✅ Tarqatish yakunlandi: {} foydalanuvchi.",
        'admin_dm_id_prompt': "✍️ Xabar yuborish uchun foydalanuvchi ID sini kiriting:",
        'admin_dm_text_prompt': "✍️ Xabarni kiriting:",
        'admin_dm_sent': "✅ Yuborildi",
        'admin_error_id': "❌ Noto'g'ri ID.",
        'admin_error_price': "❌ Noto'g'ri narx. 0 dan katta raqam kiriting.",
        'admin_error_promo_uses': "❌ Noto'g'ri foydalanish soni.",
        'admin_error_promo_duration': "❌ Noto'g'ri kunlar soni.",
        'admin_no_groups': "❌ Bot hech qaysi guruhda emas.",
        'admin_group_leave_success': "✅ `{}` dan chiqdi",
        'admin_group_leave_error': "❌ Chiqishda xato: {}",
        'btn_download_db': "⬇️ DB yuklab olish",
        'btn_create_promo': "➕ Promokod",
        'btn_broadcast': "📢 Tarqatish",
        'btn_dm': "📩 Shaxsiy xabar",
        # Promokod uchun
        'btn_activate_promo': "🎁 Promokodni faollashtirish",
        'promo_enter_code_prompt': "🎁 Promokodni kiriting:",
        'promo_invalid': "❌ Noto'g'ri promokod yoki muddati tugagan.",
        'promo_activated': "🎉 Promokod faollashtirildi! {} kunga Pro.",
        'promo_already_pro': "✅ Sizda allaqachon Pro-holat mavjud."
    }
}

# --- 3. ХРАНИЛИЩЕ ДАННЫХ (JSON) ---
user_data = {}
config_data = {"pro_price": 100, "promo_codes": {}}
admin_states = {}
user_states = {} # Для пользовательских состояний (промокод)
bot_username = ""

def load_data():
    global user_data, config_data
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                user_data = {int(k): v for k, v in data.items()}
        except: user_data = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
        except: pass

def save_data():
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(user_data, f, ensure_ascii=False, indent=4)
    except: pass

def save_config():
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=4)
    except: pass

def is_user_pro(user_id):
    user_info = user_data.get(user_id)
    if not user_info: return False
    
    if user_id == ADMIN_ID: return True
    
    if user_info.get('is_pro'):
        if 'pro_expires_at' in user_info:
            expires_at = datetime.strptime(user_info['pro_expires_at'], "%Y-%m-%d %H:%M:%S")
            if datetime.now() < expires_at:
                return True
            else:
                user_info['is_pro'] = False
                del user_info['pro_expires_at']
                save_data()
                return False
        return True
    return False

def get_lang(user_id):
    return user_data.get(user_id, {}).get('lang', 'ru')

def get_text(key, user_id):
    lang = get_lang(user_id)
    if lang not in MESSAGES: lang = 'ru'
    return MESSAGES[lang].get(key, MESSAGES['ru'].get(key, key))

def update_user_info(user):
    if not user: return
    if user.id not in user_data:
        user_data[user.id] = {'lang': 'ru', 'is_pro': False, 'reg_date': datetime.now().strftime("%Y-%m-%d")}
    
    first = user.first_name or ""
    last = user.last_name or ""
    full_name = (first + " " + last).strip() or "User"
    user_data[user.id]['name'] = full_name
    user_data[user.id]['username'] = user.username or ""
    save_data()

# --- 4. ЛОГИКА АНТИВИРУСОВ ---

def sanitize_filename(filename):
    return re.sub(r'[^\w\._-]', '_', filename)

def calculate_sha256(file_path):
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

# --- LOCAL GUARD ---
async def scan_local_guard_file(file_path):
    try:
        ext = os.path.splitext(file_path)[1].lower()
        dangerous_exts = ['.exe', '.bat', '.cmd', '.vbs', '.ps1', '.scr', '.com', '.apk']
        suspicious_patterns = [b'powershell', b'cmd.exe', b'eval(', b'base64_decode', b'WScript.Shell']
        with open(file_path, 'rb') as f:
            head = f.read(4096)
            for pattern in suspicious_patterns:
                if pattern in head: return "TofrChecker Basic: ⚠️ **Suspicious code!**"
        if ext in dangerous_exts: return f"TofrChecker Basic: ⚠️ **Caution:** Executable ({ext})"
        return "TofrChecker Basic: 🟢 Clean"
    except: return "TofrChecker Basic: Error"

async def scan_local_guard_url(url):
    try:
        suspicious_words = ['login', 'signin', 'bank', 'secure', 'account', 'update', 'verify', 'wallet']
        if any(word in url.lower() for word in suspicious_words): return "TofrChecker Basic: ⚠️ **Suspicious URL!**"
        return "TofrChecker Basic: 🟢 Clean"
    except: return "TofrChecker Basic: Error"

# --- VIRUSTOTAL (Level 1) ---
async def scan_virustotal(content, is_file=False, status_callback=None):
    base_url = "https://www.virustotal.com/api/v3"
    headers = {"x-apikey": VT_API_KEY}
    try:
        if is_file:
            if status_callback: await status_callback("hashing")
            file_hash = await asyncio.to_thread(calculate_sha256, content)
            res = await asyncio.to_thread(requests.get, f"{base_url}/files/{file_hash}", headers=headers)
            if res.status_code == 200:
                stats = res.json()["data"]["attributes"]["last_analysis_stats"]
                if stats["malicious"] > 0: return f"TofrChecker Level 1: 🔴 {stats['malicious']} threats!"
                return "TofrChecker Level 1: 🟢 Clean"
            
            if status_callback: await status_callback("uploading")
            with open(content, "rb") as f:
                files = {"file": (os.path.basename(content), f)}
                response = await asyncio.to_thread(requests.post, f"{base_url}/files", headers=headers, files=files, timeout=120)
        else:
            response = await asyncio.to_thread(requests.post, f"{base_url}/urls", headers=headers, data={"url": content}, timeout=15)
        
        if response.status_code != 200: return f"TofrChecker Level 1: Error {response.status_code}"
        analysis_id = response.json()["data"]["id"]
        
        if status_callback: await status_callback("analyzing")
        await asyncio.sleep(10)
        for _ in range(5):
            res = await asyncio.to_thread(requests.get, f"{base_url}/analyses/{analysis_id}", headers=headers, timeout=10)
            if res.status_code == 200:
                data = res.json()["data"]["attributes"]
                if data["status"] == "completed":
                    if data["stats"]["malicious"] > 0: return f"TofrChecker Level 1: 🔴 {data['stats']['malicious']} threats!"
                    return "TofrChecker Level 1: 🟢 Clean"
            await asyncio.sleep(5)
        return "TofrChecker Level 1: ⏳ Timeout"
    except Exception as e: return f"TofrChecker Level 1: Error"

# --- URLSCAN (Level 2) ---
async def scan_urlscan(url):
    headers = {'API-Key': URLSCAN_API_KEY, 'Content-Type': 'application/json'}
    try:
        response = await asyncio.to_thread(requests.post, 'https://urlscan.io/api/v1/scan/', headers=headers, json={"url": url, "visibility": "private"}, timeout=15)
        if response.status_code != 200: return "TofrChecker Level 2: Error"
        result_url = response.json()['api']
        for _ in range(12): 
            await asyncio.sleep(5)
            res = await asyncio.to_thread(requests.get, result_url, timeout=10)
            if res.status_code == 200:
                verdicts = res.json().get('verdicts', {})
                if verdicts and verdicts.get('overall', {}).get('malicious'): return "TofrChecker Level 2: 🔴 Malicious"
                return "TofrChecker Level 2: 🟢 Clean"
            if res.status_code == 404: continue 
        return "TofrChecker Level 2: ⏳ Timeout"
    except: return "TofrChecker Level 2: Error"

# --- METADEFENDER (Level 3) ---
async def scan_metadefender_file(file_path):
    headers = {'apikey': METADEFENDER_API_KEY}
    try:
        with open(file_path, 'rb') as f:
            response = await asyncio.to_thread(requests.post, "https://api.metadefender.com/v4/file", headers=headers, data=f, timeout=60)
        if response.status_code != 200: return None 
        data_id = response.json()['data_id']
        await asyncio.sleep(5)
        for _ in range(10): 
            res = await asyncio.to_thread(requests.get, f"https://api.metadefender.com/v4/file/{data_id}", headers=headers, timeout=10)
            if res.status_code == 200:
                if res.json()['scan_results']['progress_percentage'] == 100:
                    if res.json()['scan_results']['scan_all_result_a'] != "No Threat Detected":
                        return f"TofrChecker Level 3: 🔴 Threat Detected"
                    return "TofrChecker Level 3: 🟢 Clean"
            await asyncio.sleep(3)
        return None
    except: return None

# --- 5. ЛОГИКА БОТА ---

client = TelegramClient("bot_session", API_ID, API_HASH)

# Проверка владельца группы (или Админа бота)
async def is_group_owner(chat_id, user_id):
    if user_id == ADMIN_ID: return True # Админ бота всегда главный
    try:
        # Получаем информацию об участнике
        participant = await client(GetParticipantRequest(chat_id, user_id))
        # Проверяем, является ли он создателем
        return isinstance(participant.participant, ChannelParticipantCreator)
    except Exception as e:
        # print(f"Error checking group owner for {chat_id}, user {user_id}: {e}")
        return False

@client.on(events.NewMessage(pattern=r'/start(?: (.*))?'))
async def start(event):
    if event.is_group: return
    user = await event.get_sender()
    update_user_info(user) 
    
    # Обработка start-параметра для покупки Pro из группы
    start_param = event.pattern_match.group(1)
    if start_param and start_param == 'buy_pro_from_group':
        await pro_ad_handler(event)
        return

    if event.sender_id in user_data and user_data[event.sender_id].get('lang'): await show_main_menu(event)
    else: await show_lang_selection(event)

@client.on(events.NewMessage(pattern='/givepro'))
async def give_pro_handler(event):
    if event.sender_id != ADMIN_ID: return
    try:
        target_id = int(event.message.text.split()[1])
        if target_id not in user_data: user_data[target_id] = {'lang': 'ru', 'is_pro': True, 'reg_date': datetime.now().strftime("%Y-%m-%d")}
        else: user_data[target_id]['is_pro'] = True
        save_data()
        await event.reply(f"✅ Pro статус выдан `{target_id}`")
    except: await event.reply("❌ Usage: `/givepro USER_ID`")

async def show_lang_selection(event):
    buttons = [[KeyboardButtonCallback("Русский 🇷🇺", b"lang_ru")], [KeyboardButtonCallback("O'zbekcha 🇺🇿", b"lang_uz")]]
    await event.respond(get_text('welcome', event.sender_id), buttons=buttons)

async def show_main_menu(event):
    user_id = event.sender_id
    btn_pro = KeyboardButton(get_text('btn_buy_pro', user_id))
    btn_about = KeyboardButton(get_text('btn_about', user_id))
    btn_support = KeyboardButton(get_text('btn_support', user_id))
    btn_lang = KeyboardButton(get_text('btn_lang', user_id))
    btn_profile = KeyboardButton(get_text('btn_profile', user_id))
    btn_add_group = Button.url(get_text('btn_add_group', user_id), f"https://t.me/{bot_username}?startgroup=true")
    
    rows = []
    if not is_user_pro(user_id): rows.append(KeyboardButtonRow([btn_pro]))
    rows.append(KeyboardButtonRow([btn_about, btn_support]))
    rows.append(KeyboardButtonRow([btn_profile, btn_lang]))
    if user_id == ADMIN_ID: rows.append(KeyboardButtonRow([KeyboardButton(get_text('btn_admin', user_id))]))

    await event.respond(get_text('language_selected', user_id), buttons=ReplyKeyboardMarkup(rows=rows, resize=True))
    await event.respond("👇", buttons=[btn_add_group])

# --- АДМИН ПАНЕЛЬ ---
@client.on(events.NewMessage(func=lambda e: e.text and (e.text == MESSAGES['ru']['btn_admin'] or e.text == MESSAGES['uz']['btn_admin'])))
async def admin_panel_handler(event):
    if event.sender_id != ADMIN_ID: return
    current_price = config_data.get("pro_price", 100)
    buttons = [
        [KeyboardButtonCallback("➕ Выдать Pro", b"admin_give_pro"), KeyboardButtonCallback("➖ Забрать Pro", b"admin_remove_pro")],
        [KeyboardButtonCallback(f"💰 Изменить цену ({current_price} ⭐️)", b"admin_set_price")],
        [KeyboardButtonCallback("👥 Группы", b"admin_groups"), KeyboardButtonCallback("📊 База данных", b"admin_db")],
        [KeyboardButtonCallback("📢 Рассылка", b"admin_broadcast"), KeyboardButtonCallback("📩 ЛС", b"admin_dm")],
        [KeyboardButtonCallback("➕ Промокод", b"admin_create_promo")]
    ]
    await event.respond("👑 **Админ-панель**", buttons=buttons)

@client.on(events.CallbackQuery)
async def callback_handler(event):
    user_id = event.sender_id
    data = event.data.decode('utf-8')
    
    if data.startswith('lang_'):
        lang_code = data.split('_')[1]
        if user_id not in user_data: user_data[user_id] = {'lang': lang_code, 'is_pro': False, 'reg_date': datetime.now().strftime("%Y-%m-%d")}
        else: user_data[user_id]['lang'] = lang_code
        user = await event.get_sender()
        update_user_info(user)
        await event.delete()
        await show_main_menu(event)
    
    elif data == 'pay_100':
        price = config_data.get("pro_price", 100)
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendInvoice"
        payload = {"chat_id": user_id, "title": get_text('pro_title', user_id), "description": get_text('pro_desc', user_id), "payload": "pro_purchase_100", "provider_token": "", "currency": "XTR", "prices": [{"label": "Pro Access", "amount": price}]}
        await asyncio.to_thread(requests.post, url, json=payload)
    
    # Админ
    elif data == 'admin_give_pro':
        if user_id != ADMIN_ID: return
        admin_states[user_id] = 'waiting_for_id_give'
        await event.respond("✍️ Введите ID для выдачи Pro:")
    elif data == 'admin_remove_pro':
        if user_id != ADMIN_ID: return
        admin_states[user_id] = 'waiting_for_id_remove'
        await event.respond("✍️ Введите ID для снятия Pro:")
    elif data == 'admin_set_price':
        if user_id != ADMIN_ID: return
        admin_states[user_id] = 'waiting_for_price'
        await event.respond("✍️ Введите новую цену:")
    elif data == 'admin_broadcast':
        if user_id != ADMIN_ID: return
        admin_states[user_id] = 'waiting_for_broadcast'
        await event.respond("✍️ Введите текст рассылки (всем):")
    elif data == 'admin_dm':
        if user_id != ADMIN_ID: return
        admin_states[user_id] = 'waiting_for_dm_id'
        await event.respond("✍️ Введите ID пользователя для ЛС:")
    elif data == 'admin_db':
        if user_id != ADMIN_ID: return
        msg_lines = []
        for uid, info in user_data.items():
            if uid < 0: continue
            is_pro = info.get('is_pro', False)
            status_icon = "💎" if is_pro else "👤"
            name = info.get('name', 'User')
            username = info.get('username', '')
            user_display = f"[{name}](tg://user?id={uid}) (@{username})" if username else f"[{name}](tg://user?id={uid})"
            msg_lines.append(f"{status_icon} {user_display} | `{uid}`")
        full_text = f"📊 **Пользователи ({len(msg_lines)})**\n\n" + "\n".join(msg_lines)
        if len(full_text) > 4000:
            for x in range(0, len(full_text), 4000): await event.respond(full_text[x:x+4000])
        else: await event.respond(full_text)
    
    elif data == 'admin_groups':
        if user_id != ADMIN_ID: return
        groups = [uid for uid, info in user_data.items() if uid < 0 and info.get('active')]
        if not groups: await event.respond("❌ Нет групп."); return
        for gid in groups:
            title = user_data[gid].get('title', 'Unknown')
            invite_link = user_data[gid].get('invite_link', '')
            link_text = f" ([ссылка]({invite_link}))" if invite_link else ""
            btn = Button.inline("❌ Выйти", data=f"leave_{gid}")
            await event.respond(f"📢 **{title}**{link_text}\nID: `{gid}`", buttons=[[btn]])
    elif data.startswith('leave_'):
        if user_id != ADMIN_ID: return
        gid = int(data.split('_')[1])
        try:
            lang = user_data.get(gid, {}).get('lang', 'ru')
            await client.send_message(gid, MESSAGES[lang]['group_bye'])
            await client.delete_dialog(gid) # Используем delete_dialog для надежного выхода
            user_data[gid]['active'] = False
            save_data()
            await event.edit(f"✅ Вышел из `{gid}`")
        except Exception as e: await event.respond(f"❌ Ошибка: {e}")
    
    elif data == 'admin_create_promo':
        if user_id != ADMIN_ID: return
        admin_states[user_id] = 'waiting_for_promo_code'
        await event.respond(get_text('admin_promo_create_code_prompt', user_id))

    # ГРУППЫ (Язык и Настройки)
    elif data.startswith('glang_'):
        chat_id = event.chat_id
        if not await is_group_owner(chat_id, user_id):
            await event.answer(get_text('only_owner', user_id), alert=True)
            return
        
        lang = data.split('_')[1]
        if chat_id not in user_data: user_data[chat_id] = {'active': True, 'lang': lang, 'title': 'Group', 'delete_links': False, 'delete_files': False}
        else: user_data[chat_id]['lang'] = lang
        save_data()
        await show_group_settings(event, chat_id)

    elif data == 'group_on':
        chat_id = event.chat_id
        if not await is_group_owner(chat_id, user_id):
            await event.answer(get_text('only_owner', user_id), alert=True)
            return
        user_data[chat_id]['active'] = True
        save_data()
        await show_group_settings(event, chat_id)

    elif data == 'group_off':
        chat_id = event.chat_id
        if not await is_group_owner(chat_id, user_id):
            await event.answer(get_text('only_owner', user_id), alert=True)
            return
        user_data[chat_id]['active'] = False
        save_data()
        await show_group_settings(event, chat_id)
    
    elif data == 'btn_group_settings': # Кнопка "Настройки" в группе
        chat_id = event.chat_id
        if not await is_group_owner(chat_id, user_id):
            await event.answer(get_text('only_owner', user_id), alert=True)
            return
        await show_group_settings(event, chat_id)

    elif data == 'toggle_delete_links':
        chat_id = event.chat_id
        if not await is_group_owner(chat_id, user_id):
            await event.answer(get_text('only_owner', user_id), alert=True)
            return
        user_data[chat_id]['delete_links'] = not user_data[chat_id].get('delete_links', False)
        save_data()
        await show_group_settings(event, chat_id)

    elif data == 'toggle_delete_files':
        chat_id = event.chat_id
        if not await is_group_owner(chat_id, user_id):
            await event.answer(get_text('only_owner', user_id), alert=True)
            return
        user_data[chat_id]['delete_files'] = not user_data[chat_id].get('delete_files', False)
        save_data()
        await show_group_settings(event, chat_id)

    # Активация промокода
    elif data == 'activate_promo':
        user_states[user_id] = 'waiting_for_promo_code_activation'
        await event.respond(get_text('promo_enter_code_prompt', user_id))

# --- НОВАЯ ФУНКЦИЯ ДЛЯ НАСТРОЕК ГРУППЫ ---
async def show_group_settings(event, chat_id):
    lang = user_data[chat_id].get('lang', 'ru')
    protection_status = get_text('group_setting_on', chat_id) if user_data[chat_id].get('active', False) else get_text('group_setting_off', chat_id)
    delete_links_status = get_text('group_setting_on', chat_id) if user_data[chat_id].get('delete_links', False) else get_text('group_setting_off', chat_id)
    delete_files_status = get_text('group_setting_on', chat_id) if user_data[chat_id].get('delete_files', False) else get_text('group_setting_off', chat_id)
    
    text = get_text('group_settings_menu', chat_id).format(
        protection_status, delete_links_status, delete_files_status
    )

    buttons = [
        [Button.inline(get_text('btn_group_on', chat_id), b'group_on'), Button.inline(get_text('btn_group_off', chat_id), b'group_off')],
        [Button.inline(get_text('btn_toggle_delete_links', chat_id).format(delete_links_status), b'toggle_delete_links')],
        [Button.inline(get_text('btn_toggle_delete_files', chat_id).format(delete_files_status), b'toggle_delete_files')]
    ]
    
    try:
        # Если это callback, редактируем. Если команда - отвечаем.
        if isinstance(event, events.CallbackQuery.Event):
            await event.edit(text, buttons=buttons)
        else:
            await event.reply(text, buttons=buttons)
    except MessageNotModifiedError:
        pass # Игнорируем ошибку, если сообщение не изменилось

# Обработка ввода админа
@client.on(events.NewMessage(func=lambda e: e.sender_id == ADMIN_ID and admin_states.get(e.sender_id)))
async def admin_input_handler(event):
    state = admin_states.get(event.sender_id)
    
    if state == 'waiting_for_id_give':
        try:
            target_id = int(event.text)
            if target_id not in user_data: user_data[target_id] = {'lang': 'ru', 'is_pro': True, 'reg_date': datetime.now().strftime("%Y-%m-%d")}
            else: user_data[target_id]['is_pro'] = True
            save_data()
            await event.reply(get_text('admin_give_pro_msg', event.sender_id).format(target_id))
            try: await client.send_message(target_id, "🎉 **Вам выдан Pro-статус!**")
            except: pass
        except: await event.reply(get_text('admin_error_id', event.sender_id))
        finally: admin_states[event.sender_id] = None

    elif state == 'waiting_for_id_remove':
        try:
            target_id = int(event.text)
            if target_id in user_data:
                user_data[target_id]['is_pro'] = False
                if 'pro_expires_at' in user_data[target_id]: del user_data[target_id]['pro_expires_at']
                save_data()
                await event.reply(get_text('admin_remove_pro_msg', event.sender_id).format(target_id))
            else: await event.reply("❌ Нет в базе")
        except: await event.reply(get_text('admin_error_id', event.sender_id))
        finally: admin_states[event.sender_id] = None

    elif state == 'waiting_for_price':
        try:
            new_price = int(event.text)
            config_data["pro_price"] = new_price
            save_config()
            await event.reply(get_text('admin_price_set_msg', event.sender_id).format(new_price))
        except: await event.reply(get_text('admin_error_price', event.sender_id))
        finally: admin_states[event.sender_id] = None

    elif state == 'waiting_for_broadcast':
        text = event.text
        count = 0
        for uid in user_data:
            if uid > 0:
                try:
                    await client.send_message(uid, text)
                    count += 1
                    await asyncio.sleep(0.1)
                except: pass
        await event.reply(get_text('admin_broadcast_done', event.sender_id).format(count))
        admin_states[event.sender_id] = None
    
    elif state == 'waiting_for_dm_id':
        try:
            admin_states[event.sender_id] = f'waiting_for_dm_text_{event.text}'
            await event.reply(get_text('admin_dm_text_prompt', event.sender_id))
            return
        except: await event.reply(get_text('admin_error_id', event.sender_id))
        finally: admin_states[event.sender_id] = None # Сброс, если ошибка ID

    elif state.startswith('waiting_for_dm_text_'):
        target_id = int(state.split('_')[-1])
        try:
            await client.send_message(target_id, f"📩 **Сообщение от админа:**\n\n{event.text}")
            await event.reply(get_text('admin_dm_sent', event.sender_id))
        except Exception as e: await event.reply(f"❌ Ошибка: {e}")
        finally: admin_states[event.sender_id] = None

    elif state == 'waiting_for_promo_code':
        promo_code = event.text.strip()
        if not promo_code: await event.reply(get_text('admin_promo_error', event.sender_id)); admin_states[event.sender_id] = None; return
        admin_states[event.sender_id] = f'waiting_for_promo_uses_{promo_code}'
        await event.reply(get_text('admin_promo_create_uses_prompt', event.sender_id))
    
    elif state.startswith('waiting_for_promo_uses_'):
        promo_code = state.split('_')[-1]
        try:
            uses = int(event.text)
            if uses < 1: raise ValueError
            admin_states[event.sender_id] = f'waiting_for_promo_duration_{promo_code}_{uses}'
            await event.reply(get_text('admin_promo_create_duration_prompt', event.sender_id))
        except ValueError: await event.reply(get_text('admin_error_promo_uses', event.sender_id))
        finally: admin_states[event.sender_id] = None if not admin_states.get(event.sender_id, '').startswith('waiting_for_promo_duration') else admin_states[event.sender_id]

    elif state.startswith('waiting_for_promo_duration_'):
        parts = state.split('_')
        promo_code = parts[-2]
        uses = int(parts[-1])
        try:
            duration = int(event.text)
            if duration < 1: raise ValueError
            
            if "promo_codes" not in config_data: config_data["promo_codes"] = {}
            config_data["promo_codes"][promo_code] = {"uses_left": uses, "duration_days": duration}
            save_config()
            await event.reply(get_text('admin_promo_created_msg', event.sender_id).format(promo_code, uses, duration))
        except ValueError: await event.reply(get_text('admin_error_promo_duration', event.sender_id))
        finally: admin_states[event.sender_id] = None

# Обработка ввода пользователя для промокода
@client.on(events.NewMessage(func=lambda e: e.is_private and user_states.get(e.sender_id) == 'waiting_for_promo_code_activation'))
async def user_promo_input_handler(event):
    user_id = event.sender_id
    promo_code = event.text.strip()
    
    if is_user_pro(user_id):
        await event.reply(get_text('promo_already_pro', user_id))
        user_states[user_id] = None
        return

    promo_info = config_data.get("promo_codes", {}).get(promo_code)
    
    if promo_info and promo_info['uses_left'] > 0:
        promo_info['uses_left'] -= 1
        
        # Выдаем Pro
        user_data[user_id]['is_pro'] = True
        expires_at = datetime.now() + timedelta(days=promo_info['duration_days'])
        user_data[user_id]['pro_expires_at'] = expires_at.strftime("%Y-%m-%d %H:%M:%S")
        
        save_data()
        save_config()
        
        await event.reply(get_text('promo_activated', user_id).format(promo_info['duration_days']))
    else:
        await event.reply(get_text('promo_invalid', user_id))
    
    user_states[user_id] = None # Сброс состояния

@client.on(events.NewMessage(func=lambda e: e.text and (e.text == MESSAGES['ru']['btn_about'] or e.text == MESSAGES['uz']['btn_about'])))
async def about_handler(event):
    user_id = event.sender_id
    text = get_text('about_text', user_id)
    if os.path.exists("img.png"): await event.respond(text, file="img.png")
    else: await event.respond(text)

@client.on(events.NewMessage(func=lambda e: e.text and (e.text == MESSAGES['ru']['btn_support'] or e.text == MESSAGES['uz']['btn_support'])))
async def support_handler(event): await event.respond(get_text('support_text', event.sender_id))

@client.on(events.NewMessage(func=lambda e: e.text and (e.text == MESSAGES['ru']['btn_lang'] or e.text == MESSAGES['uz']['btn_lang'])))
async def lang_handler(event): await show_lang_selection(event)

@client.on(events.NewMessage(func=lambda e: e.text and (e.text == MESSAGES['ru']['btn_profile'] or e.text == MESSAGES['uz']['btn_profile'])))
async def profile_handler(event):
    user_id = event.sender_id
    status = "Pro 💎" if is_user_pro(user_id) else "Free"
    reg_date = user_data.get(user_id, {}).get('reg_date', 'N/A')
    lang = user_data.get(user_id, {}).get('lang', 'ru').upper()
    
    pro_expires_at = user_data.get(user_id, {}).get('pro_expires_at')
    if pro_expires_at:
        status += f" (до {pro_expires_at.split(' ')[0]})" # Показываем только дату
    
    await event.respond(get_text('profile_text', user_id).format(user_id, status, reg_date, lang), buttons=[[Button.inline(get_text('btn_activate_promo', user_id), b'activate_promo')]])

@client.on(events.NewMessage(func=lambda e: e.text and (e.text == MESSAGES['ru']['btn_buy_pro'] or e.text == MESSAGES['uz']['btn_buy_pro'])))
async def pro_ad_handler(event):
    user_id = event.sender_id
    if is_user_pro(user_id): await event.respond(get_text('pro_already', user_id)); return
    price = config_data.get("pro_price", 100)
    ad_text = get_text('ad_text', user_id).format(price)
    btn_text = get_text('btn_pay', user_id).format(price)
    await event.respond(ad_text, buttons=[[Button.inline(btn_text, data=b'pay_100')]])

@client.on(events.Raw)
async def raw_handler(event):
    if isinstance(event, types.UpdateBotPrecheckoutQuery):
        await client(SetBotPrecheckoutResultsRequest(query_id=event.query_id, success=True, error=None))
    elif isinstance(event, types.UpdateNewMessage):
        if isinstance(event.message.action, types.MessageActionPaymentSentMe):
            user_id = event.message.sender_id
            if user_id not in user_data: user_data[user_id] = {'lang': 'ru', 'is_pro': True, 'reg_date': datetime.now().strftime("%Y-%m-%d")}
            else: user_data[user_id]['is_pro'] = True
            save_data()
            await client.send_message(user_id, get_text('pro_thanks', user_id))
            
            btn_pro = KeyboardButton(get_text('btn_buy_pro', user_id))
            btn_about = KeyboardButton(get_text('btn_about', user_id))
            btn_support = KeyboardButton(get_text('btn_support', user_id))
            btn_lang = KeyboardButton(get_text('btn_lang', user_id))
            btn_profile = KeyboardButton(get_text('btn_profile', user_id))
            
            rows = []
            rows.append(KeyboardButtonRow([btn_about, btn_support]))
            rows.append(KeyboardButtonRow([btn_profile, btn_lang]))
            if user_id == ADMIN_ID: rows.append(KeyboardButtonRow([KeyboardButton(get_text('btn_admin', user_id))]))
            await client.send_message(user_id, get_text('language_selected', user_id), buttons=ReplyKeyboardMarkup(rows=rows, resize=True))

# --- ОБРАБОТЧИК ГРУПП (ЛЮБОЕ ДОБАВЛЕНИЕ) ---
@client.on(events.ChatAction)
async def group_join_handler(event):
    if event.user_added and event.user_id == (await client.get_me()).id:
        chat_id = event.chat_id
        chat_title = event.chat.title if event.chat else "Unknown Group"
        
        if chat_id not in user_data:
            user_data[chat_id] = {'active': False, 'lang': 'ru', 'title': chat_title, 'delete_links': False, 'delete_files': False}
            save_data()
        
        buttons = [
            [Button.inline("Русский 🇷🇺", b'glang_ru'), Button.inline("O'zbekcha 🇺🇿", b'glang_uz')]
        ]
        await event.respond("👋 **TofrChecker**\n\nSelect language / Выберите язык:", buttons=buttons)

# --- КОМАНДЫ ГРУПП ---
@client.on(events.NewMessage(pattern='/on'))
async def on_command(event):
    if not event.is_group: return
    if not await is_group_owner(event.chat_id, event.sender_id):
        await event.reply(get_text('only_owner', event.sender_id))
        return
    user_data[event.chat_id]['active'] = True
    save_data()
    await event.reply(get_text('group_protection_on', event.chat_id))

@client.on(events.NewMessage(pattern='/off'))
async def off_command(event):
    if not event.is_group: return
    if not await is_group_owner(event.chat_id, event.sender_id):
        await event.reply(get_text('only_owner', event.sender_id))
        return
    user_data[event.chat_id]['active'] = False
    save_data()
    await event.reply(get_text('group_protection_off', event.chat_id))

@client.on(events.NewMessage(pattern='/lang'))
async def lang_command(event):
    if not event.is_group: return
    if not await is_group_owner(event.chat_id, event.sender_id):
        await event.reply(get_text('only_owner', event.sender_id))
        return
    
    buttons = [
        [Button.inline("Русский 🇷🇺", b'glang_ru'), Button.inline("O'zbekcha 🇺🇿", b'glang_uz')]
    ]
    await event.reply("🌐 Select language / Выберите язык:", buttons=buttons)

@client.on(events.NewMessage(pattern='/settings'))
async def settings_command(event):
    if not event.is_group: return
    if not await is_group_owner(event.chat_id, event.sender_id):
        await event.reply(get_text('only_owner', event.sender_id))
        return
    await show_group_settings(event, event.chat_id)

@client.on(events.NewMessage(incoming=True))
async def scan_handler(event):
    if event.message.action: return
    
    # --- ГРУППЫ ---
    if event.is_group:
        chat_id = event.chat_id
        
        if chat_id not in user_data:
            user_data[chat_id] = {'active': True, 'lang': 'ru', 'title': event.chat.title, 'delete_links': False, 'delete_files': False}
            save_data()
        else:
            user_data[chat_id]['title'] = event.chat.title
            save_data()

        if not user_data[chat_id].get('active'): return
        
        is_file = event.message.file is not None
        urls = []
        
        text_content = event.text or ""
        
        if event.message.entities:
            for entity in event.message.entities:
                if isinstance(entity, (MessageEntityUrl, MessageEntityTextUrl)):
                    if isinstance(entity, MessageEntityTextUrl):
                        urls.append(entity.url)
                    else:
                        url = text_content[entity.offset : entity.offset + entity.length]
                        urls.append(url)
        
        regex_urls = re.findall(r'(?:http[s]?://)?(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+\.[a-zA-Z]{2,}', text_content)
        for u in regex_urls:
            if u not in urls: urls.append(u)

        if not is_file and not urls: return
        
        if is_file:
            ext = event.message.file.ext or ""
            if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp']: return

        lang = user_data[chat_id].get('lang', 'ru')
        check_msg = await event.reply(MESSAGES[lang]['group_checking'])
        
        is_pro = False
        try:
            if event.sender_id == ADMIN_ID: is_pro = True
            else:
                if is_user_pro(event.sender_id): is_pro = True
        except: pass

        results = []
        is_danger = False
        threat_name = "Unknown"

        if is_file:
            if user_data[chat_id].get('delete_files', False):
                if event.message.file.size > MAX_FILE_SIZE:
                    await check_msg.delete()
                    return
                safe_name = sanitize_filename(event.message.file.name or 'file')
                file_name = f"{TEMP_DIR}/group_{chat_id}_{int(time.time())}_{safe_name}"
                try:
                    await event.download_media(file=file_name)
                    if os.path.exists(file_name):
                        tasks = [scan_local_guard_file(file_name), scan_virustotal(file_name, is_file=True)]
                        if is_pro: tasks.append(scan_metadefender_file(file_name))
                        results = await asyncio.gather(*tasks)
                        os.remove(file_name)
                except: pass
            else:
                await check_msg.delete()
                return
            
        elif urls:
            if user_data[chat_id].get('delete_links', False):
                url = urls[0]
                if not url.startswith('http'): url = 'http://' + url
                tasks = [scan_local_guard_url(url), scan_virustotal(url)]
                if is_pro: tasks.append(scan_urlscan(url))
                results = await asyncio.gather(*tasks)
            else:
                await check_msg.delete()
                return

        for res in results:
            if res and ("🔴" in res or ("⚠️" in res and "Suspicious" in res)):
                is_danger = True
                threat_name = res
                break
        
        if is_danger:
            try:
                await event.delete()
                user = await event.get_sender()
                name = user.first_name if user else "Unknown"
                await check_msg.edit(MESSAGES[lang]['group_danger_deleted'].format(name, threat_name))
            except:
                await check_msg.edit(f"🚫 **DANGER!**\nThreat: {threat_name}\n(Give me Admin rights to delete!)")
        else:
            await check_msg.edit(MESSAGES[lang]['group_safe'])
        return

    # --- ЛС ---
    user_id = event.sender_id
    if user_id == ADMIN_ID and admin_states.get(user_id): return 
    user = await event.get_sender()
    update_user_info(user)

    msg_text = event.text or ""
    menu_texts = [MESSAGES['ru']['btn_about'], MESSAGES['uz']['btn_about'], MESSAGES['ru']['btn_support'], MESSAGES['uz']['btn_support'], MESSAGES['ru']['btn_buy_pro'], MESSAGES['uz']['btn_buy_pro'], MESSAGES['ru']['btn_lang'], MESSAGES['uz']['btn_lang'], MESSAGES['ru']['btn_profile'], MESSAGES['uz']['btn_profile'], MESSAGES['ru']['btn_admin'], MESSAGES['uz']['btn_admin'], MESSAGES['ru']['btn_add_group'], MESSAGES['uz']['btn_add_group']]
    if msg_text in menu_texts: return
    if user_id not in user_data: await start(event); return

    is_file = event.message.file is not None
    
    urls = []
    if event.message.entities:
        for entity in event.message.entities:
            if isinstance(entity, (MessageEntityUrl, MessageEntityTextUrl)):
                if isinstance(entity, MessageEntityTextUrl):
                    urls.append(entity.url)
                else:
                    text_content = event.text or ""
                    url = text_content[entity.offset : entity.offset + entity.length]
                    urls.append(url)
    
    text_content = event.text or ""
    regex_urls = re.findall(r'(?:http[s]?://)?(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+\.[a-zA-Z]{2,}', text_content)
    for u in regex_urls:
        if u not in urls: urls.append(u)

    if not is_file and not urls: return
    
    if is_file:
        ext = event.message.file.ext or ""
        if ext.lower() in ['.jpg', '.jpeg', '.png', '.webp']: return

    msg = await event.reply(get_text('scan_started', user_id))
    is_pro = is_user_pro(user_id)
    results = []

    if is_file:
        if event.message.file.size > MAX_FILE_SIZE: await msg.edit(get_text('file_too_big', user_id)); return
        safe_name = sanitize_filename(event.message.file.name or 'file')
        file_name = f"{TEMP_DIR}/{user_id}_{int(time.time())}_{safe_name}"
        
        last_edit_time = 0
        async def progress_callback(current, total):
            nonlocal last_edit_time
            now = time.time()
            if now - last_edit_time > 2:
                try: await msg.edit(get_text('downloading', user_id).format(int(current * 100 / total))); last_edit_time = now
                except: pass

        try:
            await event.download_media(file=file_name, progress_callback=progress_callback)
            if not os.path.exists(file_name): raise Exception("File not found")
            
            async def update_status(status_key):
                try: await msg.edit(get_text(status_key, user_id))
                except: pass

            tasks = [scan_local_guard_file(file_name), scan_virustotal(file_name, is_file=True, status_callback=update_status)]
            if is_pro: tasks.append(scan_metadefender_file(file_name))
            
            try: results = await asyncio.wait_for(asyncio.gather(*tasks), timeout=120)
            except asyncio.TimeoutError: results = ["⚠️ **Timeout:** Scan took too long."]
        except Exception as e: await msg.edit(f"❌ Error: {str(e)}"); return
        finally:
            if os.path.exists(file_name): os.remove(file_name)

    elif urls:
        url = urls[0]
        if not url.startswith('http'): url = 'http://' + url
        await msg.edit(get_text('analyzing', user_id))
        tasks = [scan_local_guard_url(url), scan_virustotal(url)]
        if is_pro: tasks.append(scan_urlscan(url))
        try: results = await asyncio.wait_for(asyncio.gather(*tasks), timeout=60)
        except asyncio.TimeoutError: results = ["⚠️ **Timeout:** Scan took too long."]

    report = []
    is_danger = False
    for res in results:
        if res and ("🔴" in res or ("⚠️" in res and "Suspicious" in res)):
            is_danger = True
            break
    
    for res in results:
        if not res: continue
        if is_danger and ("Error" in res or "Timeout" in res): continue
        report.append(f"• {res}")
    
    header = get_text('report_danger', user_id) if is_danger else get_text('report_safe', user_id)
    warning = get_text('danger_warning', user_id) if is_danger else ""
    footer = "" if is_pro else "\n\n🔒 *Хотите больше проверок? Купите Pro!*"
    
    await msg.edit(f"{header}\n\n" + "\n".join(report) + warning + footer)

async def main():
    global bot_username
    load_data()
    await client.start(bot_token=BOT_TOKEN)
    bot_info = await client.get_me()
    bot_username = bot_info.username
    print(f"🤖 Бот @{bot_username} запущен...")
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
