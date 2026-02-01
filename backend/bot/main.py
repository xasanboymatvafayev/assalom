import asyncio
import os
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.storage.memory import MemoryStorage
from datetime import datetime
import jwt

from database.models import User, VIPLevel
from database.connection import get_db_context

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
FRONTEND_URL = os.getenv("FRONTEND_URL", "https://app.yourdomain.com")
JWT_SECRET = os.getenv("JWT_SECRET", "your-jwt-secret")
ADMIN_IDS = [int(id.strip()) for id in os.getenv("ADMIN_TELEGRAM_IDS", "").split(",") if id.strip()]
CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "-1003676045511")

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)


def generate_jwt_token(telegram_id: str, username: str = None) -> str:
    """Generate JWT token for web app authentication"""
    payload = {
        "telegram_id": telegram_id,
        "username": username,
        "exp": datetime.utcnow().timestamp() + (7 * 24 * 60 * 60)  # 7 days
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def get_or_create_user(telegram_id: str, username: str = None, first_name: str = None, last_name: str = None):
    """Get existing user or create new one"""
    with get_db_context() as db:
        user = db.query(User).filter(User.telegram_id == telegram_id).first()
        
        if not user:
            user = User(
                telegram_id=telegram_id,
                username=username,
                first_name=first_name,
                last_name=last_name,
                balance=0.0,
                vip_level=VIPLevel.BRONZE,
                is_active=True,
                created_at=datetime.utcnow(),
                last_active=datetime.utcnow()
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            logger.info(f"✅ New user created: {telegram_id} ({username})")
        else:
            # Update last active
            user.last_active = datetime.utcnow()
            if username:
                user.username = username
            db.commit()
        
        return user


def get_main_menu_keyboard(telegram_id: str) -> InlineKeyboardMarkup:
    """Create main menu keyboard"""
    # Generate JWT token
    token = generate_jwt_token(telegram_id)
    web_app_url = f"{FRONTEND_URL}?token={token}"
    
    keyboard = [
        [InlineKeyboardButton(text="🎰 O'ynash", web_app=WebAppInfo(url=web_app_url))],
        [InlineKeyboardButton(text="💰 Balans", callback_data="balance")],
        [
            InlineKeyboardButton(text="➕ To'ldirish", callback_data="deposit"),
            InlineKeyboardButton(text="➖ Yechish", callback_data="withdraw")
        ],
        [
            InlineKeyboardButton(text="🎁 Promo", callback_data="promo"),
            InlineKeyboardButton(text="📊 Statistika", callback_data="stats")
        ],
        [InlineKeyboardButton(text="👤 Profil", callback_data="profile")],
        [InlineKeyboardButton(text="💬 Support", callback_data="support")]
    ]
    
    # Add admin button for admins
    if int(telegram_id) in ADMIN_IDS:
        keyboard.append([InlineKeyboardButton(text="⚙️ Admin Panel", callback_data="admin_panel")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


@dp.message(CommandStart())
async def cmd_start(message: Message):
    """Handle /start command"""
    user = get_or_create_user(
        telegram_id=str(message.from_user.id),
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name
    )
    
    welcome_text = f"""
🎰 <b>LuckyBet Casino'ga xush kelibsiz!</b>

Salom, {message.from_user.first_name}! 👋

🎮 <b>Bizda mavjud o'yinlar:</b>
✈️ Aviator - Real-time multiplier o'yini
🍎 Apple Fortune - Omadli slot
💣 Mines - Strategik o'yin

💰 <b>Sizning balansingiz:</b> {user.balance:,.0f} UZS
👑 <b>VIP darajangiz:</b> {user.vip_level.value.upper()}

<i>O'ynashni boshlash uchun pastdagi tugmani bosing! 🎲</i>
"""
    
    keyboard = get_main_menu_keyboard(str(message.from_user.id))
    await message.answer(welcome_text, reply_markup=keyboard, parse_mode="HTML")


@dp.message(Command("balance"))
async def cmd_balance(message: Message):
    """Handle /balance command"""
    with get_db_context() as db:
        user = db.query(User).filter(User.telegram_id == str(message.from_user.id)).first()
        
        if not user:
            await message.answer("❌ Foydalanuvchi topilmadi. /start buyrug'ini yuboring.")
            return
        
        balance_text = f"""
💰 <b>Balansingiz:</b>

💵 Asosiy: <b>{user.balance:,.0f} UZS</b>
🎁 Bonus: <b>{user.bonus_balance:,.0f} UZS</b>
💸 Jami: <b>{user.balance + user.bonus_balance:,.0f} UZS</b>

📊 <b>Statistika:</b>
📥 To'ldirilgan: {user.total_deposited:,.0f} UZS
📤 Yechildi: {user.total_withdrawn:,.0f} UZS
🎲 O'ynalgan: {user.total_wagered:,.0f} UZS

👑 <b>VIP:</b> {user.vip_level.value.upper()}
⭐ VIP ball: {user.vip_points:,}
"""
        await message.answer(balance_text, parse_mode="HTML")


@dp.message(Command("deposit"))
async def cmd_deposit(message: Message):
    """Handle /deposit command"""
    deposit_text = """
💳 <b>Hisobni to'ldirish</b>

<b>To'lov usullari:</b>

1️⃣ <b>Click</b> (Uzcard/Humo) - 0% komissiya
2️⃣ <b>Payme</b> - 1.2% komissiya
3️⃣ <b>Apelsin</b> - 1.5% komissiya
4️⃣ <b>USDT (TRC20)</b> - 0% komissiya
5️⃣ <b>Bank kartalar</b> - 2% komissiya

<b>Minimal to'lov:</b> 10,000 UZS
<b>Maksimal:</b> Cheklanmagan

<i>To'lov usulini tanlash uchun pastdagi tugmalarni bosing 👇</i>
"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Click", callback_data="deposit_click")],
        [InlineKeyboardButton(text="💰 Payme", callback_data="deposit_payme")],
        [InlineKeyboardButton(text="🍊 Apelsin", callback_data="deposit_apelsin")],
        [InlineKeyboardButton(text="₮ USDT", callback_data="deposit_usdt")],
        [InlineKeyboardButton(text="💳 Karta", callback_data="deposit_card")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_menu")]
    ])
    
    await message.answer(deposit_text, reply_markup=keyboard, parse_mode="HTML")


@dp.message(Command("withdraw"))
async def cmd_withdraw(message: Message):
    """Handle /withdraw command"""
    with get_db_context() as db:
        user = db.query(User).filter(User.telegram_id == str(message.from_user.id)).first()
        
        if not user:
            await message.answer("❌ Foydalanuvchi topilmadi.")
            return
        
        withdraw_text = f"""
💸 <b>Pulni yechish</b>

💰 <b>Mavjud balans:</b> {user.balance:,.0f} UZS

<b>Shartlar:</b>
• Minimal: 50,000 UZS
• Kunlik limit: 3 ta so'rov
• Komissiya: 1.5%
• Vaqt: 1-24 soat

<i>Yechish uchun summani kiriting:</i>
(Masalan: 100000)
"""
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_menu")]
        ])
        
        await message.answer(withdraw_text, reply_markup=keyboard, parse_mode="HTML")


@dp.message(Command("promo"))
async def cmd_promo(message: Message):
    """Handle /promo command"""
    promo_text = """
🎁 <b>Promo kodlar</b>

Promo kodni kiritish uchun quyidagi formatda yuboring:
<code>/promo KOD</code>

<b>Masalan:</b> <code>/promo WELCOME100</code>

<b>Shartlar:</b>
• Kanal obunachisi bo'lishingiz kerak
• Har bir kodni faqat 1 marta ishlatish mumkin
• Minimal to'lov talabi bo'lishi mumkin

📢 <b>Bizning kanal:</b> <a href="https://t.me/+channel_link">LuckyBet News</a>
"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Kanalga a'zo bo'lish", url=f"https://t.me/c/{CHANNEL_ID.replace('-100', '')}")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_menu")]
    ])
    
    await message.answer(promo_text, reply_markup=keyboard, parse_mode="HTML")


@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    """Handle /stats command"""
    with get_db_context() as db:
        user = db.query(User).filter(User.telegram_id == str(message.from_user.id)).first()
        
        if not user:
            await message.answer("❌ Foydalanuvchi topilmadi.")
            return
        
        # Calculate stats from games
        from database.models import Game
        total_games = db.query(Game).filter(Game.user_id == user.id).count()
        total_wins = db.query(Game).filter(Game.user_id == user.id, Game.is_win == True).count()
        win_rate = (total_wins / total_games * 100) if total_games > 0 else 0
        
        stats_text = f"""
📊 <b>Sizning statistikangiz</b>

🎮 <b>O'yinlar:</b>
• Jami o'yinlar: {total_games}
• G'alabalar: {total_wins}
• Yutish foizi: {win_rate:.1f}%

💰 <b>Moliyaviy:</b>
• To'ldirilgan: {user.total_deposited:,.0f} UZS
• Yechildi: {user.total_withdrawn:,.0f} UZS
• O'ynalgan: {user.total_wagered:,.0f} UZS

👑 <b>VIP tizimi:</b>
• Daraja: {user.vip_level.value.upper()}
• VIP ball: {user.vip_points:,}

📅 <b>Profil:</b>
• Ro'yxatdan o'tgan: {user.created_at.strftime('%d.%m.%Y')}
• Oxirgi faollik: {user.last_active.strftime('%d.%m.%Y %H:%M')}
"""
        
        await message.answer(stats_text, parse_mode="HTML")


@dp.message(Command("profile"))
async def cmd_profile(message: Message):
    """Handle /profile command"""
    with get_db_context() as db:
        user = db.query(User).filter(User.telegram_id == str(message.from_user.id)).first()
        
        if not user:
            await message.answer("❌ Foydalanuvchi topilmadi.")
            return
        
        # VIP benefits based on level
        vip_benefits = {
            VIPLevel.BRONZE: "1% cashback",
            VIPLevel.SILVER: "2% cashback + 2,000 UZS kunlik bonus",
            VIPLevel.GOLD: "3% cashback + 5,000 UZS kunlik bonus + Shaxsiy menejer",
            VIPLevel.DIAMOND: "5% cashback + 10,000 UZS kunlik bonus + 24/7 support"
        }
        
        profile_text = f"""
👤 <b>Profil ma'lumotlari</b>

<b>Ism:</b> {user.first_name or 'N/A'}
<b>Username:</b> @{user.username or 'N/A'}
<b>Telegram ID:</b> <code>{user.telegram_id}</code>

💰 <b>Balans:</b> {user.balance:,.0f} UZS
🎁 <b>Bonus:</b> {user.bonus_balance:,.0f} UZS

👑 <b>VIP Daraja:</b> {user.vip_level.value.upper()}
⭐ <b>VIP ball:</b> {user.vip_points:,}
🎯 <b>Imtiyozlar:</b> {vip_benefits.get(user.vip_level, 'N/A')}

📅 <b>Ro'yxatdan:</b> {user.created_at.strftime('%d.%m.%Y')}
🌐 <b>Til:</b> {user.language.upper()}
"""
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_menu")]
        ])
        
        await message.answer(profile_text, reply_markup=keyboard, parse_mode="HTML")


@dp.message(Command("support"))
async def cmd_support(message: Message):
    """Handle /support command"""
    support_text = """
💬 <b>Yordam va qo'llab-quvvatlash</b>

<b>Qanday yordam bera olamiz?</b>
• To'lov masalalari
• O'yin savollari
• Hisob masalalari
• Texnik muammolar

<b>Bog'lanish:</b>
📞 Support: @LuckyBet_Support
📧 Email: support@luckybet.uz
⏰ Ish vaqti: 24/7

<i>Savolingizni yuboring, biz tez orada javob beramiz!</i>
"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Support yozish", url="https://t.me/LuckyBet_Support")],
        [InlineKeyboardButton(text="📚 FAQ", callback_data="faq")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_menu")]
    ])
    
    await message.answer(support_text, reply_markup=keyboard, parse_mode="HTML")


@dp.message(Command("admin"))
async def cmd_admin(message: Message):
    """Handle /admin command - only for admins"""
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("❌ Sizda admin huquqlari yo'q.")
        return
    
    admin_text = """
⚙️ <b>Admin Panel</b>

<b>Mavjud funksiyalar:</b>
• 👥 Foydalanuvchilar boshqaruvi
• 🎯 G'alaba manipulyatsiyasi
• 📢 Reklama yuborish
• 🚫 Blacklist boshqaruvi
• 🎁 Promo kodlar
• 📊 Statistika
• 💰 To'lovlar

<i>Kerakli bo'limni tanlang:</i>
"""
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="admin_users")],
        [InlineKeyboardButton(text="🎯 Manipulyatsiya", callback_data="admin_manipulation")],
        [InlineKeyboardButton(text="📢 Reklama", callback_data="admin_ads")],
        [InlineKeyboardButton(text="🚫 Blacklist", callback_data="admin_blacklist")],
        [InlineKeyboardButton(text="🎁 Promo", callback_data="admin_promo")],
        [InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_menu")]
    ])
    
    await message.answer(admin_text, reply_markup=keyboard, parse_mode="HTML")


@dp.callback_query(F.data == "back_to_menu")
async def callback_back_to_menu(callback: CallbackQuery):
    """Handle back to menu button"""
    keyboard = get_main_menu_keyboard(str(callback.from_user.id))
    
    await callback.message.edit_text(
        "🎰 <b>Asosiy menyu</b>\n\nKerakli bo'limni tanlang:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


@dp.callback_query(F.data == "balance")
async def callback_balance(callback: CallbackQuery):
    """Handle balance button"""
    with get_db_context() as db:
        user = db.query(User).filter(User.telegram_id == str(callback.from_user.id)).first()
        
        if not user:
            await callback.answer("❌ Foydalanuvchi topilmadi.", show_alert=True)
            return
        
        balance_text = f"""
💰 <b>Balansingiz:</b>

💵 Asosiy: <b>{user.balance:,.0f} UZS</b>
🎁 Bonus: <b>{user.bonus_balance:,.0f} UZS</b>
💸 Jami: <b>{user.balance + user.bonus_balance:,.0f} UZS</b>

👑 VIP: {user.vip_level.value.upper()}
"""
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="➕ To'ldirish", callback_data="deposit"),
                InlineKeyboardButton(text="➖ Yechish", callback_data="withdraw")
            ],
            [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_to_menu")]
        ])
        
        await callback.message.edit_text(balance_text, reply_markup=keyboard, parse_mode="HTML")
        await callback.answer()


async def main():
    """Start bot"""
    logger.info("🤖 Starting LuckyBet Casino Bot...")
    
    # Initialize database
    from database.connection import init_db
    init_db()
    
    logger.info(f"✅ Bot started successfully!")
    logger.info(f"📱 Frontend URL: {FRONTEND_URL}")
    logger.info(f"👑 Admin IDs: {ADMIN_IDS}")
    
    # Start polling
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
