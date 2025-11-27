from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
import sqlite3
import logging

# Loggerni yoqish
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = "8586614911:AAE_4xIiPX1XYHzfgvZmcdUFtCq_mgpNuEU"
ADMIN_IDS = [7800649803]  # ✅ O'ZINGIZNING ID NI QO'YING

PREMIUM_PRICE = 40000
YOUR_CARD = "9860 3501 4676 3007"
YOUR_NAME = "Rustamov Bahrombek"

# Ma'lumotlar bazasini yaratish
def init_db():
    conn = sqlite3.connect('premium_bot.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY, 
                  full_name TEXT,
                  status TEXT DEFAULT 'pending',
                  photo_id TEXT,
                  created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

# Foydalanuvchi ma'lumotlarini saqlash
def save_user_data(user_id, full_name, photo_id=None):
    conn = sqlite3.connect('premium_bot.db')
    c = conn.cursor()
    c.execute('''INSERT OR REPLACE INTO users 
                 (user_id, full_name, photo_id) 
                 VALUES (?, ?, ?)''',
              (user_id, full_name, photo_id))
    conn.commit()
    conn.close()

# Start komandasi
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    first_name = update.effective_user.first_name
    
    keyboard = [
        [InlineKeyboardButton("💎   olish  ", callback_data="buy_premium")],
        [InlineKeyboardButton("ℹ️ Ma'lumot", callback_data="info")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"👋 Salom {first_name}!\n\n"
        f"💎   Foydalanish narxi:   {PREMIUM_PRICE:,} so'm\n\n"
        f"Premium xususiyatlari:\n"
        f"• 18+ rasm vedeolar\n"
        f"• 18+ hohlaganlar uchun tel raqamlar\n"
        f"• joy tekin\n\n"
        f"To'lov qilish uchun 'Premium olish' tugmasini bosing👇",
        reply_markup=reply_markup
    )

# ID ni olish uchun yangi komanda
async def myid_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text(f"Sizning ID ingiz: {user_id}")

# Callback query handler
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "buy_premium":
        await show_payment_info(query, context)
    
    elif data == "info":
        await query.edit_message_text(
            f"💎   foydalanish haqida  \n\n"
            f"• Narxi: {PREMIUM_PRICE:,} so'm\n"
            f"• To'lov: kartaga o'tkazma\n"
            f"• Tasdiqlash: 1-24 soat ichida\n\n"
            f"To'lov qilish uchun 'Premium olish' tugmasini bosing"
        )
    
    elif data == "confirm_payment":
        context.user_data['waiting_photo'] = True
        await query.edit_message_text(
            "📸 **To'lov chekini yuboring**\n\n"
            "Iltimos, to'lov qilganligingizni tasdiqlovchi chek rasmini yuboring.\n"
            "(screenshot yoki foto shaklida)\n\n"
            "Adminlar tekshirib, Premium hisobingizni ochishadi."
        )
    
    elif data == "back_to_start":
        await start_command_from_callback(query, context)
    
    elif data.startswith('admin_'):
        await handle_admin_actions(query, context, data)

# Start komandasi callback uchun
async def start_command_from_callback(query, context):
    user_id = query.from_user.id
    first_name = query.from_user.first_name
    
    keyboard = [
        [InlineKeyboardButton("💎     olish", callback_data="buy_premium")],
        [InlineKeyboardButton("ℹ️ Ma'lumot", callback_data="info")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"👋 Salom {first_name}!\n\n"
        f"💎   foydalanish narxi:   {PREMIUM_PRICE:,} so'm\n\n"
        f"Premium xususiyatlari:\n"
        f"• 18+ rasm vedeolar\n"
        f"• 18+ hohlaganlar uchun tel raqamlar\n"
        f"• joy tekin\n\n"
        f"To'lov qilish uchun 'Premium olish' tugmasini bosing👇",
        reply_markup=reply_markup
    )

# To'lov ma'lumotlarini ko'rsatish
async def show_payment_info(query, context):
    payment_text = f"""
💳 **To'lov ma'lumotlari:**

🏦 **Karta raqami:** `{YOUR_CARD}`
👤 **Karta egasi:** {YOUR_NAME}
💰 **Summa:** {PREMIUM_PRICE:,} so'm

💡 **Eslatma:** To'lov qilgach, pastdagi \"To'lovni qildim\" tugmasini bosing va to'lov chekini (screenshot) yuboring.
    """
    
    keyboard = [
        [InlineKeyboardButton("✅ To'lovni qildim", callback_data="confirm_payment")],
        [InlineKeyboardButton("🔙 Orqaga", callback_data="back_to_start")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(payment_text, reply_markup=reply_markup)

# Rasm (chek) qabul qilish
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if context.user_data.get('waiting_photo'):
        # Rasm ID sini olish
        photo_id = update.message.photo[-1].file_id
        user_name = update.effective_user.first_name
        
        logger.info(f"Chek qabul qilindi: User {user_id}, Photo ID: {photo_id}")
        
        # Ma'lumotlarni saqlash
        save_user_data(user_id, user_name, photo_id)
        
        # Adminlarga xabar yuborish
        await notify_admins(update, context, user_id, user_name, photo_id)
        
        context.user_data['waiting_photo'] = False
        
        await update.message.reply_text(
            "✅ **To'lov cheki qabul qilindi!**\n\n"
            "Admin tomonidan tekshirilmoqda...\n"
            "Tasdiqlangandan so'ng sizga xabar beramiz.\n"
            "⏳ Tasdiqlash: 1-24 soat"
        )
    else:
        await update.message.reply_text("❌ Iltimos, avval 'To'lovni qildim' tugmasini bosing.")

# Adminlarga bildirishnoma yuborish - BU YERDA XATO BO'LGAN
async def notify_admins(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int, user_name: str, photo_id: str):
    user_info = f"""
🆕 **Yangi Premium so'rovi**

👤 Foydalanuvchi: {user_name}
🆔 User ID: {user_id}
💰 Summa: {PREMIUM_PRICE:,} so'm
💳 To'lov kartasi: {YOUR_CARD}
👤 Qabul qiluvchi: {YOUR_NAME}
📅 Vaqt: {update.message.date}
    """
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"admin_approve_{user_id}"),
            InlineKeyboardButton("❌ Rad etish", callback_data=f"admin_reject_{user_id}")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_photo(
                chat_id=admin_id,
                photo=photo_id,
                caption=user_info,
                reply_markup=reply_markup
            )
            logger.info(f"Chek admin {admin_id} ga yuborildi")
        except Exception as e:
            logger.error(f"Adminga xabar yuborishda xato: {e}")
            # Xatolik bo'lsa, faqat text yuborish
            try:
                await context.bot.send_message(
                    chat_id=admin_id,
                    text=f"{user_info}\n\n❌ CHEK YUBORILMADI - XATO: {e}",
                    reply_markup=reply_markup
                )
            except Exception as e2:
                logger.error(f"Text xabar ham yuborilmadi: {e2}")

# Admin harakatlari
async def handle_admin_actions(query, context, data):
    user_id = int(data.split('_')[2])
    
    conn = sqlite3.connect('premium_bot.db')
    c = conn.cursor()
    
    if data.startswith('admin_approve'):
        # Premiumni tasdiqlash
        c.execute('''UPDATE users SET status = ? WHERE user_id = ?''', 
                  ('approved', user_id))
        
        # Foydalanuvchiga tabrik xabari
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text="🎉 **Tabriklaymiz! Premium hisobingiz ochildi!**\n\n"
                     "💎 Endi siz Premium foydalanuvchisiz!\n"
                     "🚀 Barcha funksiyalar ochildi!\n\n"
                     "Botdan to'liq foydalanishingiz mumkin."
            )
            logger.info(f"Premium tasdiqlandi: User {user_id}")
        except Exception as e:
            logger.error(f"Foydalanuvchiga xabar yuborishda xato: {e}")
        
        await query.edit_message_text(
            text=f"✅ Premium tasdiqlandi\n👤 User: {user_id}"
        )
        
    elif data.startswith('admin_reject'):
        # Rad etish
        c.execute('''UPDATE users SET status = ? WHERE user_id = ?''', 
                  ('rejected', user_id))
        
        # Foydalanuvchiga xabar
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text="❌ **To'lovingiz tasdiqlanmadi!**\n\n"
                     "Iltimos, quyidagilarni tekshiring:\n"
                     "• To'lov summasini\n"
                     "• Karta raqamini\n"
                     "• Chek rasmining aniqligini\n\n"
                     "Agar xato bo'lsa, qaytadan urinib ko'ring."
            )
            logger.info(f"Premium rad etildi: User {user_id}")
        except Exception as e:
            logger.error(f"Foydalanuvchiga xabar yuborishda xato: {e}")
        
        await query.edit_message_text(
            text=f"❌ Premium rad etildi\n👤 User: {user_id}"
        )
    
    conn.commit()
    conn.close()

# Admin komandalari
async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("❌ Siz admin emassiz!")
        return
    
    conn = sqlite3.connect('premium_bot.db')
    c = conn.cursor()
    
    c.execute('''SELECT status, COUNT(*) FROM users GROUP BY status''')
    stats = c.fetchall()
    
    text = "👨‍💻 **Admin Panel - Premium Bot**\n\n"
    for status, count in stats:
        text += f"{status}: {count} ta\n"
    
    conn.close()
    
    text += f"\n💰 Premium narxi: {PREMIUM_PRICE:,} so'm"
    text += f"\n💳 Karta: {YOUR_CARD}"
    text += f"\n👤 Egasi: {YOUR_NAME}"
    
    await update.message.reply_text(text)

# Xatoliklarni qayta ishlash
async def error(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Xato: {context.error}")

if __name__ == '__main__':
    # Ma'lumotlar bazasini ishga tushirish
    init_db()
    
    print("💎 Premium Bot ishga tushmoqda...")
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Command handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("myid", myid_command))
    
    # Message handlers
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    
    # Callback query handler
    app.add_handler(CallbackQueryHandler(button_handler))
    
    # Error handlers
    app.add_error_handler(error)
    
    # Botni ishga tushirish
    print("Polling...")
    app.run_polling(poll_interval=3)