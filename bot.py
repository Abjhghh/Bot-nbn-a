import logging
import os
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from database import BingoDatabase
import asyncio
from typing import Optional

# Enable logging
logging.basicConfig(
    format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level = logging.INFO
)
logger = logging.getLogger(__name__)

class BingoBot:
def __init__(self, token: str, webapp_url: str):
self.token = token
self.webapp_url = webapp_url
self.db = BingoDatabase()
self.current_game_id = None

async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle /start command - registration or game entry"""
user = update.effective_user
telegram_id = user.id

# Check if user exists in database
db_user = self.db.get_user(telegram_id)

if not db_user:
# New user - request phone number for registration
keyboard = [[KeyboardButton("Share Phone Number", request_contact = True)]]
reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard = True, resize_keyboard = True)

await update.message.reply_text(
f"Welcome to Bingo Bot, {
    user.first_name
}!\n\n"
    "To get started, please share your phone number for registration.\n"
    "This will create your wallet with an initial balance of 0 birr.",
    reply_markup = reply_markup
)
else :
# Existing user - show game entry options
await self.show_main_menu(update, context)

async def handle_contact(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle phone number sharing for registration"""
contact = update.message.contact
user = update.effective_user

if contact.user_id == user.id:
# Valid contact from the user
phone = contact.phone_number
telegram_id = user.id

# Create user in database
success = self.db.create_user(telegram_id, phone)

if success:
await update.message.reply_text(
f"Registration successful!\n\n"
f"Phone: {
    phone
}\n"
f"Initial Balance: 0.00 birr\n\n"
    "Use /balance to check your wallet\n"
    "Use /deposit <amount> to add funds\n"
    "Use /play to start playing bingo!",
    reply_markup = ReplyKeyboardMarkup([[]], resize_keyboard = True)
)
await self.show_main_menu(update, context)
else :
await update.message.reply_text(
    "You are already registered! Use /play to start playing.",
    reply_markup = ReplyKeyboardMarkup([[]], resize_keyboard = True)
)
else :
await update.message.reply_text(
    "Please share your own phone number for registration."
)

async def show_main_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Show main menu with game options"""
user = update.effective_user
db_user = self.db.get_user(user.id)

if not db_user:
await update.message.reply_text("Please register first using /start")
return

# Create or get current game
if not self.current_game_id:
self.current_game_id = self.db.create_game()

game_info = self.db.get_game_info(self.current_game_id)

# Create WebApp button for playing
webapp_button = InlineKeyboardButton(
    "🎮 Play Bingo (10 birr)",
    web_app = WebAppInfo(url = f" {
        self.webapp_url
    }?game_id= {
        self.current_game_id
    }&user_id= {
        user.id
    }")
)

keyboard = [
    [webapp_button],
    [InlineKeyboardButton("💰 Check Balance", callback_data = "balance")],
    [InlineKeyboardButton("📊 Game Info", callback_data = "game_info")]
]
reply_markup = InlineKeyboardMarkup(keyboard)

await update.message.reply_text(
f"🎯 **Bingo Game Ready!**\n\n"
f"💰 Your Balance: {
    db_user['balance']:.2f
} birr\n"
f"🎮 Entry Fee: 10 birr (2 birr fee + 8 birr to prize pool)\n"
f"👥 Current Players: {
    game_info['current_players']}\n"
f"🏆 Prize Pool: {
    game_info['prize_pool']:.2f
} birr\n\n"
f"Click 'Play Bingo' to join the game!",
    reply_markup = reply_markup,
    parse_mode = 'Markdown'
)

async def balance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle /balance command"""
user = update.effective_user
db_user = self.db.get_user(user.id)

if not db_user:
await update.message.reply_text("Please register first using /start")
return

await update.message.reply_text(
f"💰 **Your Wallet**\n\n"
f"Balance: {
    db_user['balance']:.2f
} birr\n"
f"Phone: {
    db_user['phone']}\n\n"
f"Commands:\n"
f"• /deposit <amount> - Add funds\n"
f"• /withdraw <amount> - Withdraw funds\n"
f"• /transfer <phone> <amount> - Send to another user",
    parse_mode = 'Markdown'
)

async def deposit_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle /deposit <amount> command"""
user = update.effective_user
db_user = self.db.get_user(user.id)

if not db_user:
await update.message.reply_text("Please register first using /start")
return

if not context.args or len(context.args) != 1:
await update.message.reply_text(
    "Usage: /deposit <amount>\n"
    "Example: /deposit 50"
)
return

try:
amount = float(context.args[0])
if amount <= 0:
await update.message.reply_text("Amount must be positive")
return

# Simulate deposit (in real app, integrate with payment gateway)
new_balance = db_user['balance'] + amount
success = self.db.update_balance(
    user.id, new_balance, 'deposit', amount,
    description = f"Simulated deposit of {
        amount
    } birr"
)

if success:
await update.message.reply_text(
f"✅ **Deposit Successful**\n\n"
f"Amount: + {
    amount:.2f
} birr\n"
f"New Balance: {
    new_balance:.2f
} birr\n\n"
f"*Note: This is a simulated deposit for demo purposes*",
    parse_mode = 'Markdown'
)
else :
await update.message.reply_text("❌ Deposit failed. Please try again.")

except ValueError:
await update.message.reply_text("Invalid amount. Please enter a number.")

async def withdraw_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle /withdraw <amount> command"""
user = update.effective_user
db_user = self.db.get_user(user.id)

if not db_user:
await update.message.reply_text("Please register first using /start")
return

if not context.args or len(context.args) != 1:
await update.message.reply_text(
    "Usage: /withdraw <amount>\n"
    "Example: /withdraw 25"
)
return

try:
amount = float(context.args[0])
if amount <= 0:
await update.message.reply_text("Amount must be positive")
return

if db_user['balance'] < amount:
await update.message.reply_text(
f"❌ Insufficient balance\n"
f"Your balance: {
    db_user['balance']:.2f
} birr\n"
f"Requested: {
    amount:.2f
} birr"
)
return

# Process withdrawal
new_balance = db_user['balance'] - amount
success = self.db.update_balance(
    user.id, new_balance, 'withdraw', -amount,
    description = f"Withdrawal of {
        amount
    } birr"
)

if success:
await update.message.reply_text(
f"✅ **Withdrawal Successful**\n\n"
f"Amount: - {
    amount:.2f
} birr\n"
f"New Balance: {
    new_balance:.2f
} birr\n\n"
f"*Note: This is a simulated withdrawal for demo purposes*",
    parse_mode = 'Markdown'
)
else :
await update.message.reply_text("❌ Withdrawal failed. Please try again.")

except ValueError:
await update.message.reply_text("Invalid amount. Please enter a number.")

async def transfer_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle /transfer <phone> <amount> command"""
user = update.effective_user
db_user = self.db.get_user(user.id)

if not db_user:
await update.message.reply_text("Please register first using /start")
return

if not context.args or len(context.args) != 2:
await update.message.reply_text(
    "Usage: /transfer <phone> <amount>\n"
    "Example: /transfer +251911234567 25"
)
return

try:
phone = context.args[0]
amount = float(context.args[1])

if amount <= 0:
await update.message.reply_text("Amount must be positive")
return

# Process transfer
success, message = self.db.transfer_balance(user.id, phone, amount)

if success:
await update.message.reply_text(
f"✅ **Transfer Successful**\n\n"
f"To: {
    phone
}\n"
f"Amount: {
    amount:.2f
} birr\n"
f"Your new balance: {
    db_user['balance'] - amount:.2f
} birr",
    parse_mode = 'Markdown'
)
else :
await update.message.reply_text(f"❌ Transfer failed: {
    message
}")

except ValueError:
await update.message.reply_text("Invalid amount. Please enter a number.")

async def play_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle /play command - show game entry"""
await self.show_main_menu(update, context)

async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle inline button callbacks"""
query = update.callback_query
await query.answer()

user = query.from_user
data = query.data

if data == "balance":
db_user = self.db.get_user(user.id)
if db_user:
await query.edit_message_text(
f"💰 **Your Wallet**\n\n"
f"Balance: {
    db_user['balance']:.2f
} birr\n"
f"Phone: {
    db_user['phone']}\n\n"
f"Use /deposit, /withdraw, or /transfer commands to manage your wallet.",
    parse_mode = 'Markdown'
)

elif data == "game_info":
if self.current_game_id:
game_info = self.db.get_game_info(self.current_game_id)
await query.edit_message_text(
f"🎮 **Current Game Info**\n\n"
f"Game ID: {
    self.current_game_id
}\n"
f"Status: {
    game_info['status'].title()}\n"
f"Players: {
    game_info['current_players']}/400\n"
f"Prize Pool: {
    game_info['prize_pool']:.2f
} birr\n"
f"Entry Fee: {
    game_info['entry_fee']:.2f
} birr\n\n"
f"Game starts when 2+ players join!",
    parse_mode = 'Markdown'
)

async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
"""Handle /help command"""
help_text = """
🎯 **Bingo Bot Commands**

**Getting Started:**
• /start - Register or enter game
• /help - Show this help message

**Wallet Management:**
• /balance - Check your balance
• /deposit <amount> - Add funds (simulated)
• /withdraw <amount> - Withdraw funds
• /transfer <phone> <amount> - Send money to another user

**Game Commands:**
• /play - Join bingo game (10 birr entry fee)

**How to Play:**
1. Register with /start and share your phone number
2. Add funds with /deposit <amount>
3. Use /play to join a bingo game
4. Click "Play Bingo" to open the game interface
5. Select a unique card (1-400) and wait for the game to start
6. Numbers are drawn every 30 seconds
7. Click "BINGO!" when you complete your card

**Prize System:**
• Entry fee: 10 birr (2 birr platform fee + 8 birr to prize pool)
• Winners share the prize pool equally
• Minimum 2 players to start a game

Good luck! 🍀
        """

await update.message.reply_text(help_text, parse_mode = 'Markdown')

def run(self):
"""Start the bot"""
# Create application
application = Application.builder().token(self.token).build()

# Add handlers
application.add_handler(CommandHandler("start", self.start_command))
application.add_handler(CommandHandler("balance", self.balance_command))
application.add_handler(CommandHandler("deposit", self.deposit_command))
application.add_handler(CommandHandler("withdraw", self.withdraw_command))
application.add_handler(CommandHandler("transfer", self.transfer_command))
application.add_handler(CommandHandler("play", self.play_command))
application.add_handler(CommandHandler("help", self.help_command))

# Handle contact sharing for registration
application.add_handler(MessageHandler(filters.CONTACT, self.handle_contact))

# Handle inline button callbacks
application.add_handler(CallbackQueryHandler(self.button_callback))

# Start the bot
print("🤖 Bingo Bot is starting...")
application.run_polling(allowed_updates = Update.ALL_TYPES)

if __name__ == "__main__":
# Configuration
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://your-webapp-url.com")

if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
print("❌ Please set BOT_TOKEN environment variable")
exit(1)

# Create and run bot
bot = BingoBot(BOT_TOKEN, WEBAPP_URL)
bot.run()