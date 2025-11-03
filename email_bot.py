import os
import random
import smtplib
import ssl
import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.types import InlineKeyboardButton, KeyboardButton

# --- Configuration ---
TELEGRAM_BOT_TOKEN = "8256393968:AAGtC-j82YuREUqwznAfDELiuM_hRMhdb2g"

SENDER_ACCOUNTS = [
    ("yfyfuftu39@gmail.com", "zbrt paph xwjf vkoa"),
]

# --- States for FSM ---
class EmailStates(StatesGroup):
    main_menu = State()
    choosing_sender = State()
    entering_recipient = State()
    entering_subject = State()
    entering_body = State()
    confirming_send = State()

# --- Storage for draft emails (per user) ---
user_drafts = {}
user_settings = {}
email_history = {}

# --- Helper Functions ---
def get_user_draft(user_id: int) -> dict:
    """Get or create draft for user"""
    if user_id not in user_drafts:
        user_drafts[user_id] = {
            "sender": None,
            "recipient": None,
            "subject": None,
            "body": None
        }
    return user_drafts[user_id]

def get_user_settings(user_id: int) -> dict:
    """Get or create settings for user"""
    if user_id not in user_settings:
        user_settings[user_id] = {"default_sender": None}
    return user_settings[user_id]

def get_email_history(user_id: int) -> list:
    """Get email history for user"""
    if user_id not in email_history:
        email_history[user_id] = []
    return email_history[user_id]

def add_to_history(user_id: int, email_data: dict):
    """Add sent email to history"""
    if user_id not in email_history:
        email_history[user_id] = []

    email_data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    email_history[user_id].insert(0, email_data)  # Most recent first

    # Keep only last 20 emails
    if len(email_history[user_id]) > 20:
        email_history[user_id] = email_history[user_id][:20]

# --- Keyboard Builders ---
def main_menu_keyboard():
    """Main menu with inline buttons"""
    builder = InlineKeyboardBuilder()
    builder.button(text="📧 Отправить письмо", callback_data="send_email")
    builder.button(text="⚙️ Настройки", callback_data="settings")
    builder.button(text="📊 История отправок", callback_data="history")
    builder.button(text="❓ Помощь", callback_data="help")
    builder.adjust(1)
    return builder.as_markup()

def sender_selection_keyboard(user_id: int):
    """Keyboard for selecting sender"""
    builder = InlineKeyboardBuilder()
    settings = get_user_settings(user_id)

    for email, _ in SENDER_ACCOUNTS:
        marker = "✅ " if email == settings.get("default_sender") else ""
        builder.button(text=f"{marker}{email}", callback_data=f"sender_{email}")

    builder.button(text="🔀 Случайный", callback_data="sender_random")
    builder.button(text="◀️ Назад", callback_data="back_to_menu")
    builder.adjust(1)
    return builder.as_markup()

def settings_keyboard(user_id: int):
    """Settings menu keyboard"""
    builder = InlineKeyboardBuilder()
    settings = get_user_settings(user_id)

    if settings.get("default_sender"):
        builder.button(text="📨 Изменить отправителя по умолчанию", callback_data="change_default")
        builder.button(text="❌ Удалить отправителя по умолчанию", callback_data="remove_default")
    else:
        builder.button(text="📨 Установить отправителя по умолчанию", callback_data="set_default")

    builder.button(text="📋 Список аккаунтов", callback_data="list_accounts")
    builder.button(text="◀️ Назад", callback_data="back_to_menu")
    builder.adjust(1)
    return builder.as_markup()

def confirmation_keyboard():
    """Confirmation keyboard before sending"""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Отправить", callback_data="confirm_send")
    builder.button(text="✏️ Изменить письмо", callback_data="edit_email")
    builder.button(text="❌ Отменить", callback_data="cancel_send")
    builder.adjust(2, 1)
    return builder.as_markup()

def edit_options_keyboard():
    """Options for editing email"""
    builder = InlineKeyboardBuilder()
    builder.button(text="📧 Получатель", callback_data="edit_recipient")
    builder.button(text="📝 Тема", callback_data="edit_subject")
    builder.button(text="📄 Текст письма", callback_data="edit_body")
    builder.button(text="👤 Отправитель", callback_data="edit_sender")
    builder.button(text="◀️ Назад", callback_data="back_to_confirm")
    builder.adjust(2, 2, 1)
    return builder.as_markup()

def cancel_keyboard():
    """Simple cancel keyboard"""
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отменить", callback_data="back_to_menu")
    builder.adjust(1)
    return builder.as_markup()

# --- Email Sending Function ---
def send_email_sync(sender_email: str, sender_password: str, receiver_email: str, subject: str, body: str) -> None:
    """Sends an email synchronously via Google SMTP."""
    smtp_server = "smtp.gmail.com"
    port = 587

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = receiver_email
    msg["Subject"] = subject

    msg.attach(MIMEText(body, "plain"))

    context = ssl.create_default_context()
    with smtplib.SMTP(smtp_server, port) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(sender_email, sender_password)
        server.send_message(msg)

# --- Bot Handlers ---
async def start_command(message: types.Message, state: FSMContext):
    """Welcome message with main menu"""
    user = message.from_user

    welcome_text = (
        f"👋 Привет, <b>{user.full_name}</b>!\n\n"
        f"📧 Я бот для удобной отправки email-писем через Telegram.\n\n"
        f"<b>Что я умею:</b>\n"
        f"✉️ Отправка писем через Gmail\n"
        f"⚙️ Управление аккаунтами отправителей\n"
        f"📊 История всех отправленных писем\n"
        f"🎯 Простой интерфейс с кнопками\n\n"
        f"Выберите действие:"
    )

    await message.answer(welcome_text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    await state.set_state(EmailStates.main_menu)

async def help_callback(callback: types.CallbackQuery):
    """Show help information"""
    help_text = (
        "<b>📖 Справка по боту</b>\n\n"
        "<b>Как отправить письмо:</b>\n"
        "1. Нажмите 'Отправить письмо'\n"
        "2. Выберите отправителя (или используйте случайный)\n"
        "3. Введите email получателя\n"
        "4. Введите тему письма\n"
        "5. Введите текст письма\n"
        "6. Подтвердите отправку\n\n"
        "<b>Настройки:</b>\n"
        "• Установите отправителя по умолчанию для быстрой отправки\n"
        "• Просматривайте список всех доступных аккаунтов\n\n"
        "<b>История:</b>\n"
        "• Просматривайте последние 20 отправленных писем\n"
        "• История сохраняется на время сессии бота\n\n"
        "<b>Команды:</b>\n"
        "/start - Главное меню\n"
        "/cancel - Отменить текущую операцию"
    )

    await callback.message.edit_text(help_text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    await callback.answer()

async def send_email_callback(callback: types.CallbackQuery, state: FSMContext):
    """Start email sending process"""
    user_id = callback.from_user.id
    draft = get_user_draft(user_id)

    # Reset draft
    draft.update({"sender": None, "recipient": None, "subject": None, "body": None})

    text = (
        "<b>📧 Новое письмо</b>\n\n"
        "Выберите аккаунт отправителя:"
    )

    await callback.message.edit_text(text, reply_markup=sender_selection_keyboard(user_id), parse_mode="HTML")
    await state.set_state(EmailStates.choosing_sender)
    await callback.answer()

async def sender_selected_callback(callback: types.CallbackQuery, state: FSMContext):
    """Handle sender selection"""
    user_id = callback.from_user.id
    draft = get_user_draft(user_id)
    settings = get_user_settings(user_id)

    data = callback.data.replace("sender_", "")

    if data == "random":
        # Use default if set, otherwise random
        if settings.get("default_sender"):
            sender_email = settings["default_sender"]
        else:
            sender_email = random.choice(SENDER_ACCOUNTS)[0]
        draft["sender"] = sender_email
        sender_text = f"🔀 <i>Случайный</i>: {sender_email}"
    else:
        draft["sender"] = data
        sender_text = data

    text = (
        f"<b>📧 Новое письмо</b>\n\n"
        f"<b>Отправитель:</b> {sender_text}\n\n"
        f"Теперь введите <b>email получателя</b>:"
    )

    await callback.message.edit_text(text, reply_markup=cancel_keyboard(), parse_mode="HTML")
    await state.set_state(EmailStates.entering_recipient)
    await callback.answer()

async def recipient_entered(message: types.Message, state: FSMContext):
    """Handle recipient email entry"""
    user_id = message.from_user.id
    draft = get_user_draft(user_id)
    recipient = message.text.strip()

    # Basic email validation
    if "@" not in recipient or "." not in recipient:
        await message.answer("❌ Некорректный email! Попробуйте ещё раз:", reply_markup=cancel_keyboard())
        return

    draft["recipient"] = recipient

    text = (
        f"<b>📧 Новое письмо</b>\n\n"
        f"<b>Отправитель:</b> {draft['sender']}\n"
        f"<b>Получатель:</b> {recipient}\n\n"
        f"Теперь введите <b>тему письма</b>:"
    )

    await message.answer(text, reply_markup=cancel_keyboard(), parse_mode="HTML")
    await state.set_state(EmailStates.entering_subject)

async def subject_entered(message: types.Message, state: FSMContext):
    """Handle subject entry"""
    user_id = message.from_user.id
    draft = get_user_draft(user_id)
    subject = message.text.strip()

    draft["subject"] = subject

    text = (
        f"<b>📧 Новое письмо</b>\n\n"
        f"<b>Отправитель:</b> {draft['sender']}\n"
        f"<b>Получатель:</b> {draft['recipient']}\n"
        f"<b>Тема:</b> {subject}\n\n"
        f"Теперь введите <b>текст письма</b>:"
    )

    await message.answer(text, reply_markup=cancel_keyboard(), parse_mode="HTML")
    await state.set_state(EmailStates.entering_body)

async def body_entered(message: types.Message, state: FSMContext):
    """Handle body entry and show confirmation"""
    user_id = message.from_user.id
    draft = get_user_draft(user_id)
    body = message.text.strip()

    draft["body"] = body

    # Show preview with truncated body if too long
    body_preview = body[:200] + "..." if len(body) > 200 else body

    text = (
        f"<b>📧 Предпросмотр письма</b>\n\n"
        f"<b>От:</b> {draft['sender']}\n"
        f"<b>Кому:</b> {draft['recipient']}\n"
        f"<b>Тема:</b> {draft['subject']}\n\n"
        f"<b>Текст:</b>\n{body_preview}\n\n"
        f"Всё верно?"
    )

    await message.answer(text, reply_markup=confirmation_keyboard(), parse_mode="HTML")
    await state.set_state(EmailStates.confirming_send)

async def confirm_send_callback(callback: types.CallbackQuery, state: FSMContext):
    """Send the email"""
    user_id = callback.from_user.id
    draft = get_user_draft(user_id)

    # Find sender credentials
    sender_info = next((acc for acc in SENDER_ACCOUNTS if acc[0] == draft["sender"]), None)

    if not sender_info:
        await callback.answer("❌ Ошибка: отправитель не найден!", show_alert=True)
        return

    sender_email, sender_password = sender_info

    try:
        await callback.message.edit_text("⏳ <b>Отправка письма...</b>", parse_mode="HTML")

        # Send email in background thread
        await asyncio.to_thread(
            send_email_sync,
            sender_email,
            sender_password,
            draft["recipient"],
            draft["subject"],
            draft["body"]
        )

        # Add to history
        add_to_history(user_id, draft.copy())

        success_text = (
            f"✅ <b>Письмо успешно отправлено!</b>\n\n"
            f"<b>От:</b> {draft['sender']}\n"
            f"<b>Кому:</b> {draft['recipient']}\n"
            f"<b>Тема:</b> {draft['subject']}"
        )

        await callback.message.edit_text(success_text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
        await state.set_state(EmailStates.main_menu)

    except Exception as e:
        error_text = f"❌ <b>Ошибка при отправке:</b>\n\n{str(e)}"
        await callback.message.edit_text(error_text, reply_markup=main_menu_keyboard(), parse_mode="HTML")

    await callback.answer()

async def edit_email_callback(callback: types.CallbackQuery, state: FSMContext):
    """Show edit options"""
    text = "<b>✏️ Редактирование письма</b>\n\nЧто вы хотите изменить?"
    await callback.message.edit_text(text, reply_markup=edit_options_keyboard(), parse_mode="HTML")
    await callback.answer()

async def edit_field_callback(callback: types.CallbackQuery, state: FSMContext):
    """Handle edit field selection"""
    user_id = callback.from_user.id
    draft = get_user_draft(user_id)
    field = callback.data.replace("edit_", "")

    field_names = {
        "sender": ("отправителя", EmailStates.choosing_sender),
        "recipient": ("получателя", EmailStates.entering_recipient),
        "subject": ("тему", EmailStates.entering_subject),
        "body": ("текст письма", EmailStates.entering_body)
    }

    if field == "sender":
        await callback.message.edit_text(
            "<b>Выберите нового отправителя:</b>",
            reply_markup=sender_selection_keyboard(user_id),
            parse_mode="HTML"
        )
        await state.set_state(EmailStates.choosing_sender)
    else:
        field_name, new_state = field_names[field]
        current_value = draft.get(field, "Не указано")

        text = (
            f"<b>Текущее значение:</b>\n{current_value}\n\n"
            f"Введите новое значение для <b>{field_name}</b>:"
        )

        await callback.message.edit_text(text, reply_markup=cancel_keyboard(), parse_mode="HTML")
        await state.set_state(new_state)

    await callback.answer()

async def settings_callback(callback: types.CallbackQuery, state: FSMContext):
    """Show settings menu"""
    user_id = callback.from_user.id
    settings = get_user_settings(user_id)

    default_sender = settings.get("default_sender", "Не установлен")

    text = (
        f"<b>⚙️ Настройки</b>\n\n"
        f"<b>Отправитель по умолчанию:</b>\n{default_sender}\n\n"
        f"Выберите действие:"
    )

    await callback.message.edit_text(text, reply_markup=settings_keyboard(user_id), parse_mode="HTML")
    await callback.answer()

async def set_default_callback(callback: types.CallbackQuery, state: FSMContext):
    """Set default sender"""
    user_id = callback.from_user.id

    text = "<b>📨 Выберите отправителя по умолчанию:</b>"
    await callback.message.edit_text(text, reply_markup=sender_selection_keyboard(user_id), parse_mode="HTML")

    # Store that we're setting default
    await state.update_data(setting_default=True)
    await callback.answer()

async def sender_for_default_callback(callback: types.CallbackQuery, state: FSMContext):
    """Handle sender selection for default"""
    user_id = callback.from_user.id
    state_data = await state.get_data()

    # Check if we're setting default
    if state_data.get("setting_default"):
        settings = get_user_settings(user_id)
        data = callback.data.replace("sender_", "")

        if data != "random":
            settings["default_sender"] = data

            text = (
                f"✅ <b>Отправитель по умолчанию установлен!</b>\n\n"
                f"<b>Email:</b> {data}"
            )

            await callback.message.edit_text(text, reply_markup=settings_keyboard(user_id), parse_mode="HTML")
            await state.update_data(setting_default=False)
        else:
            await callback.answer("❌ Нельзя установить 'Случайный' как отправителя по умолчанию!", show_alert=True)
    else:
        # Normal sender selection for email
        await sender_selected_callback(callback, state)

async def remove_default_callback(callback: types.CallbackQuery, state: FSMContext):
    """Remove default sender"""
    user_id = callback.from_user.id
    settings = get_user_settings(user_id)
    settings["default_sender"] = None

    text = "✅ <b>Отправитель по умолчанию удалён!</b>"
    await callback.message.edit_text(text, reply_markup=settings_keyboard(user_id), parse_mode="HTML")
    await callback.answer()

async def list_accounts_callback(callback: types.CallbackQuery):
    """List all sender accounts"""
    accounts_text = "<b>📋 Список доступных аккаунтов:</b>\n\n"

    for idx, (email, _) in enumerate(SENDER_ACCOUNTS, 1):
        accounts_text += f"{idx}. {email}\n"

    accounts_text += f"\n<b>Всего:</b> {len(SENDER_ACCOUNTS)} аккаунтов"

    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад", callback_data="settings")

    await callback.message.edit_text(accounts_text, reply_markup=builder.as_markup(), parse_mode="HTML")
    await callback.answer()

async def history_callback(callback: types.CallbackQuery):
    """Show email history"""
    user_id = callback.from_user.id
    history = get_email_history(user_id)

    if not history:
        text = "<b>📊 История отправок</b>\n\n❌ История пуста"
    else:
        text = f"<b>📊 История отправок</b>\n\nПоследние {len(history)} писем:\n\n"

        for idx, email in enumerate(history[:10], 1):  # Show last 10
            text += (
                f"<b>{idx}.</b> {email['timestamp']}\n"
                f"   От: {email['sender']}\n"
                f"   Кому: {email['recipient']}\n"
                f"   Тема: {email['subject'][:50]}...\n\n"
            )

    await callback.message.edit_text(text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    await callback.answer()

async def back_to_menu_callback(callback: types.CallbackQuery, state: FSMContext):
    """Return to main menu"""
    text = "<b>📧 Главное меню</b>\n\nВыберите действие:"
    await callback.message.edit_text(text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    await state.set_state(EmailStates.main_menu)
    await callback.answer()

async def back_to_confirm_callback(callback: types.CallbackQuery, state: FSMContext):
    """Return to confirmation"""
    user_id = callback.from_user.id
    draft = get_user_draft(user_id)

    body_preview = draft["body"][:200] + "..." if len(draft["body"]) > 200 else draft["body"]

    text = (
        f"<b>📧 Предпросмотр письма</b>\n\n"
        f"<b>От:</b> {draft['sender']}\n"
        f"<b>Кому:</b> {draft['recipient']}\n"
        f"<b>Тема:</b> {draft['subject']}\n\n"
        f"<b>Текст:</b>\n{body_preview}\n\n"
        f"Всё верно?"
    )

    await callback.message.edit_text(text, reply_markup=confirmation_keyboard(), parse_mode="HTML")
    await state.set_state(EmailStates.confirming_send)
    await callback.answer()

async def cancel_send_callback(callback: types.CallbackQuery, state: FSMContext):
    """Cancel email sending"""
    text = "❌ <b>Отправка письма отменена</b>"
    await callback.message.edit_text(text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    await state.set_state(EmailStates.main_menu)
    await callback.answer()

# --- Main function ---
async def main() -> None:
    """Start the bot"""
    bot = Bot(TELEGRAM_BOT_TOKEN)
    dp = Dispatcher()

    # Command handlers
    dp.message.register(start_command, CommandStart())

    # Callback handlers
    dp.callback_query.register(help_callback, F.data == "help")
    dp.callback_query.register(send_email_callback, F.data == "send_email")
    dp.callback_query.register(settings_callback, F.data == "settings")
    dp.callback_query.register(history_callback, F.data == "history")
    dp.callback_query.register(set_default_callback, F.data == "set_default")
    dp.callback_query.register(set_default_callback, F.data == "change_default")
    dp.callback_query.register(remove_default_callback, F.data == "remove_default")
    dp.callback_query.register(list_accounts_callback, F.data == "list_accounts")
    dp.callback_query.register(sender_for_default_callback, F.data.startswith("sender_"))
    dp.callback_query.register(confirm_send_callback, F.data == "confirm_send")
    dp.callback_query.register(edit_email_callback, F.data == "edit_email")
    dp.callback_query.register(edit_field_callback, F.data.startswith("edit_"))
    dp.callback_query.register(back_to_menu_callback, F.data == "back_to_menu")
    dp.callback_query.register(back_to_confirm_callback, F.data == "back_to_confirm")
    dp.callback_query.register(cancel_send_callback, F.data == "cancel_send")

    # Message handlers for states
    dp.message.register(recipient_entered, EmailStates.entering_recipient)
    dp.message.register(subject_entered, EmailStates.entering_subject)
    dp.message.register(body_entered, EmailStates.entering_body)

    print("🚀 Email Bot запущен!")
    print("📧 Готов к отправке писем...")

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
