import os
import random
import smtplib
import ssl
import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

# --- Configuration ---
# Your Telegram bot token. Get it from @BotFather.
TELEGRAM_BOT_TOKEN = "8256393968:AAGtC-j82YuREUqwznAfDELiuM_hRMhdb2g"

# List of email sender credentials.
# Each entry is a tuple: (email_address, gmail_app_password)
# You need to generate an "app password" in your Google account security settings.
# DO NOT USE your regular account password!
SENDER_ACCOUNTS = [
    ("yfyfuftu39@gmail.com", "zbrt paph xwjf vkoa"),  # NEW SENDER ACCOUNT
]

# --- States for FSM ---
class UserEmailSettings(StatesGroup):
    setting_default_sender = State()

class SendEmailStates(StatesGroup):
    choosing_sender = State()
    entering_recipient = State()
    entering_subject = State()
    entering_body = State()
    confirming = State()

# --- Email Sending Function ---
def send_email_sync(sender_email: str, sender_password: str, receiver_email: str, subject: str, body: str) -> None:
    """Sends an email synchronously via Google SMTP."""
    smtp_server = "smtp.gmail.com"
    port = 587  # For TLS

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

# --- Keyboard Builders ---
def get_main_menu():
    """Creates the main menu keyboard."""
    builder = ReplyKeyboardBuilder()
    builder.button(text="✉️ Отправить письмо")
    builder.button(text="⚙️ Настройки")
    builder.button(text="📊 Статистика")
    builder.button(text="❓ Помощь")
    builder.adjust(2, 2)
    return builder.as_markup(resize_keyboard=True)

def get_sender_selection_keyboard():
    """Creates inline keyboard for sender selection."""
    builder = InlineKeyboardBuilder()

    # Add button for each sender account
    for email, _ in SENDER_ACCOUNTS:
        builder.button(text=f"📧 {email}", callback_data=f"sender_{email}")

    # Add option to use default sender
    builder.button(text="⭐ Использовать аккаунт по умолчанию", callback_data="sender_default")
    builder.button(text="🎲 Случайный отправитель", callback_data="sender_random")
    builder.button(text="❌ Отмена", callback_data="cancel")

    builder.adjust(1)  # One button per row
    return builder.as_markup()

def get_confirmation_keyboard():
    """Creates confirmation keyboard."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Отправить", callback_data="confirm_send")
    builder.button(text="✏️ Редактировать получателя", callback_data="edit_recipient")
    builder.button(text="✏️ Редактировать тему", callback_data="edit_subject")
    builder.button(text="✏️ Редактировать сообщение", callback_data="edit_body")
    builder.button(text="❌ Отмена", callback_data="cancel")
    builder.adjust(1, 2, 1, 1)
    return builder.as_markup()

def get_cancel_keyboard():
    """Creates a simple cancel keyboard."""
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отмена", callback_data="cancel")
    return builder.as_markup()

def get_settings_keyboard():
    """Creates settings menu keyboard."""
    builder = InlineKeyboardBuilder()
    builder.button(text="⭐ Установить аккаунт по умолчанию", callback_data="set_default")
    builder.button(text="📋 Показать аккаунты", callback_data="show_accounts")
    builder.button(text="🔙 Назад в меню", callback_data="back_to_menu")
    builder.adjust(1)
    return builder.as_markup()

# --- Bot Handlers ---
async def start_command(message: types.Message, state: FSMContext):
    """Sends a welcome message upon /start."""
    await state.clear()
    user = message.from_user

    welcome_text = (
        f"👋 <b>Привет, {user.full_name}!</b>\n\n"
        f"🤖 Я современный бот для отправки писем через Gmail.\n\n"
        f"<b>Возможности:</b>\n"
        f"✉️ Отправка писем через удобное меню\n"
        f"⚙️ Настройка аккаунта по умолчанию\n"
        f"🎲 Случайный выбор отправителя\n"
        f"📊 Статистика отправленных писем\n\n"
        f"👇 <b>Выберите действие из меню:</b>"
    )

    await message.answer(welcome_text, parse_mode="HTML", reply_markup=get_main_menu())

async def help_command(message: types.Message):
    """Shows help information."""
    help_text = (
        "📖 <b>Справка по использованию бота</b>\n\n"
        "<b>Как отправить письмо:</b>\n"
        "1. Нажмите кнопку <b>\"✉️ Отправить письмо\"</b>\n"
        "2. Выберите отправителя или используйте аккаунт по умолчанию\n"
        "3. Введите email получателя\n"
        "4. Введите тему письма\n"
        "5. Введите текст сообщения\n"
        "6. Подтвердите отправку\n\n"
        "<b>Настройки:</b>\n"
        "Вы можете установить аккаунт по умолчанию, чтобы не выбирать его каждый раз.\n\n"
        "<b>Важно:</b> Для работы бота используются app-пароли Gmail. "
        "Обычные пароли не поддерживаются из соображений безопасности."
    )
    await message.answer(help_text, parse_mode="HTML", reply_markup=get_main_menu())

async def settings_command(message: types.Message, state: FSMContext):
    """Shows settings menu."""
    user_data = await state.get_data()
    default_sender = user_data.get('default_sender', 'Не установлен')

    settings_text = (
        "⚙️ <b>Настройки бота</b>\n\n"
        f"<b>Аккаунт по умолчанию:</b>\n"
        f"📧 {default_sender}\n\n"
        f"<b>Доступных аккаунтов:</b> {len(SENDER_ACCOUNTS)}\n\n"
        f"Выберите действие:"
    )

    await message.answer(settings_text, parse_mode="HTML", reply_markup=get_settings_keyboard())

async def stats_command(message: types.Message, state: FSMContext):
    """Shows statistics."""
    user_data = await state.get_data()
    emails_sent = user_data.get('emails_sent', 0)
    default_sender = user_data.get('default_sender', 'Не установлен')

    stats_text = (
        "📊 <b>Статистика</b>\n\n"
        f"✉️ <b>Отправлено писем:</b> {emails_sent}\n"
        f"📧 <b>Аккаунт по умолчанию:</b> {default_sender}\n"
        f"🔧 <b>Настроено аккаунтов:</b> {len(SENDER_ACCOUNTS)}\n\n"
        f"💡 <i>Продолжайте использовать бота для отправки писем!</i>"
    )

    await message.answer(stats_text, parse_mode="HTML", reply_markup=get_main_menu())

# --- Email Sending Flow ---
async def start_email_flow(message: types.Message, state: FSMContext):
    """Starts the email sending flow."""
    if not SENDER_ACCOUNTS:
        await message.answer(
            "❌ <b>Ошибка!</b>\n\n"
            "Не настроены аккаунты для отправки писем. "
            "Обратитесь к администратору бота.",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )
        return

    selection_text = (
        "📧 <b>Шаг 1 из 4: Выбор отправителя</b>\n\n"
        "Выберите аккаунт, с которого будет отправлено письмо:\n\n"
        "⭐ <i>Аккаунт по умолчанию</i> - использует ваш сохраненный аккаунт\n"
        "🎲 <i>Случайный отправитель</i> - выбирается автоматически\n\n"
        "Или выберите конкретный аккаунт из списка:"
    )

    await message.answer(
        selection_text,
        parse_mode="HTML",
        reply_markup=get_sender_selection_keyboard()
    )
    await state.set_state(SendEmailStates.choosing_sender)

async def process_sender_selection(callback_query: types.CallbackQuery, state: FSMContext):
    """Processes sender selection."""
    await callback_query.answer()

    sender_data = callback_query.data
    user_data = await state.get_data()

    if sender_data == "sender_default":
        default_sender = user_data.get('default_sender')
        if not default_sender:
            await callback_query.message.edit_text(
                "❌ <b>Аккаунт по умолчанию не установлен!</b>\n\n"
                "Пожалуйста, выберите конкретный аккаунт или установите аккаунт "
                "по умолчанию в настройках.",
                parse_mode="HTML",
                reply_markup=get_sender_selection_keyboard()
            )
            return
        sender_email = default_sender
    elif sender_data == "sender_random":
        sender_email = random.choice(SENDER_ACCOUNTS)[0]
    else:
        sender_email = sender_data.replace("sender_", "")

    # Verify sender exists
    if not any(acc[0] == sender_email for acc in SENDER_ACCOUNTS):
        await callback_query.message.edit_text(
            "❌ <b>Ошибка!</b>\n\nВыбранный аккаунт не найден.",
            parse_mode="HTML",
            reply_markup=get_sender_selection_keyboard()
        )
        return

    await state.update_data(sender_email=sender_email)

    await callback_query.message.edit_text(
        f"✅ <b>Отправитель выбран:</b>\n"
        f"📧 {sender_email}\n\n"
        f"📧 <b>Шаг 2 из 4: Email получателя</b>\n\n"
        f"Введите email адрес получателя:",
        parse_mode="HTML",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(SendEmailStates.entering_recipient)

async def process_recipient(message: types.Message, state: FSMContext):
    """Processes recipient email."""
    recipient_email = message.text.strip()

    # Basic email validation
    if "@" not in recipient_email or "." not in recipient_email:
        await message.answer(
            "❌ <b>Неверный формат email!</b>\n\n"
            "Пожалуйста, введите корректный email адрес:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        return

    await state.update_data(recipient_email=recipient_email)

    await message.answer(
        f"✅ <b>Получатель:</b> {recipient_email}\n\n"
        f"📝 <b>Шаг 3 из 4: Тема письма</b>\n\n"
        f"Введите тему письма:",
        parse_mode="HTML",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(SendEmailStates.entering_subject)

async def process_subject(message: types.Message, state: FSMContext):
    """Processes email subject."""
    subject = message.text.strip()

    if not subject:
        await message.answer(
            "❌ <b>Тема не может быть пустой!</b>\n\n"
            "Пожалуйста, введите тему письма:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        return

    await state.update_data(subject=subject)

    await message.answer(
        f"✅ <b>Тема:</b> {subject}\n\n"
        f"✍️ <b>Шаг 4 из 4: Текст письма</b>\n\n"
        f"Введите текст письма:",
        parse_mode="HTML",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(SendEmailStates.entering_body)

async def process_body(message: types.Message, state: FSMContext):
    """Processes email body and shows confirmation."""
    body = message.text.strip()

    if not body:
        await message.answer(
            "❌ <b>Текст письма не может быть пустым!</b>\n\n"
            "Пожалуйста, введите текст письма:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        return

    await state.update_data(body=body)

    # Get all data for confirmation
    user_data = await state.get_data()

    confirmation_text = (
        "📋 <b>Подтверждение отправки</b>\n\n"
        f"<b>От:</b> {user_data['sender_email']}\n"
        f"<b>Кому:</b> {user_data['recipient_email']}\n"
        f"<b>Тема:</b> {user_data['subject']}\n\n"
        f"<b>Сообщение:</b>\n{body[:200]}{'...' if len(body) > 200 else ''}\n\n"
        f"✅ Всё верно? Отправить письмо?"
    )

    await message.answer(
        confirmation_text,
        parse_mode="HTML",
        reply_markup=get_confirmation_keyboard()
    )
    await state.set_state(SendEmailStates.confirming)

async def process_confirmation(callback_query: types.CallbackQuery, state: FSMContext):
    """Processes confirmation actions."""
    await callback_query.answer()

    action = callback_query.data

    if action == "confirm_send":
        await send_email_action(callback_query, state)
    elif action == "edit_recipient":
        await callback_query.message.edit_text(
            "📧 <b>Редактирование получателя</b>\n\n"
            "Введите новый email адрес получателя:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(SendEmailStates.entering_recipient)
    elif action == "edit_subject":
        await callback_query.message.edit_text(
            "📝 <b>Редактирование темы</b>\n\n"
            "Введите новую тему письма:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(SendEmailStates.entering_subject)
    elif action == "edit_body":
        await callback_query.message.edit_text(
            "✍️ <b>Редактирование текста</b>\n\n"
            "Введите новый текст письма:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(SendEmailStates.entering_body)

async def send_email_action(callback_query: types.CallbackQuery, state: FSMContext):
    """Sends the email."""
    user_data = await state.get_data()

    sender_email = user_data['sender_email']
    recipient_email = user_data['recipient_email']
    subject = user_data['subject']
    body = user_data['body']

    # Find sender credentials
    sender_info = next((acc for acc in SENDER_ACCOUNTS if acc[0] == sender_email), None)

    if not sender_info:
        await callback_query.message.edit_text(
            "❌ <b>Ошибка!</b>\n\n"
            "Аккаунт отправителя не найден.",
            parse_mode="HTML"
        )
        await state.clear()
        return

    sender_password = sender_info[1]

    # Show sending status
    await callback_query.message.edit_text(
        "📤 <b>Отправка письма...</b>\n\n"
        "Пожалуйста, подождите...",
        parse_mode="HTML"
    )

    try:
        # Send email in thread to avoid blocking
        await asyncio.to_thread(
            send_email_sync,
            sender_email,
            sender_password,
            recipient_email,
            subject,
            body
        )

        # Update statistics
        emails_sent = user_data.get('emails_sent', 0) + 1
        await state.update_data(emails_sent=emails_sent)

        success_text = (
            "✅ <b>Письмо успешно отправлено!</b>\n\n"
            f"<b>От:</b> {sender_email}\n"
            f"<b>Кому:</b> {recipient_email}\n"
            f"<b>Тема:</b> {subject}\n\n"
            f"📊 <b>Всего отправлено:</b> {emails_sent}"
        )

        await callback_query.message.edit_text(
            success_text,
            parse_mode="HTML"
        )

        # Send main menu
        await callback_query.message.answer(
            "👇 <b>Выберите следующее действие:</b>",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )

    except Exception as e:
        error_text = (
            "❌ <b>Ошибка при отправке письма!</b>\n\n"
            f"<b>Описание ошибки:</b>\n<code>{str(e)}</code>\n\n"
            f"Пожалуйста, проверьте настройки и попробуйте снова."
        )

        await callback_query.message.edit_text(
            error_text,
            parse_mode="HTML"
        )

        await callback_query.message.answer(
            "👇 <b>Вернуться в меню:</b>",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )

    await state.clear()

# --- Settings Handlers ---
async def process_settings_callback(callback_query: types.CallbackQuery, state: FSMContext):
    """Processes settings menu callbacks."""
    await callback_query.answer()

    action = callback_query.data

    if action == "set_default":
        builder = InlineKeyboardBuilder()
        for email, _ in SENDER_ACCOUNTS:
            builder.button(text=f"📧 {email}", callback_data=f"default_{email}")
        builder.button(text="🔙 Назад", callback_data="back_to_settings")
        builder.adjust(1)

        await callback_query.message.edit_text(
            "⭐ <b>Установка аккаунта по умолчанию</b>\n\n"
            "Выберите аккаунт, который будет использоваться по умолчанию:",
            parse_mode="HTML",
            reply_markup=builder.as_markup()
        )
        await state.set_state(UserEmailSettings.setting_default_sender)

    elif action == "show_accounts":
        accounts_text = "📋 <b>Настроенные аккаунты:</b>\n\n"
        for i, (email, _) in enumerate(SENDER_ACCOUNTS, 1):
            accounts_text += f"{i}. 📧 {email}\n"

        await callback_query.message.edit_text(
            accounts_text,
            parse_mode="HTML",
            reply_markup=get_settings_keyboard()
        )

    elif action == "back_to_menu":
        await callback_query.message.edit_text(
            "🏠 <b>Главное меню</b>\n\n"
            "Выберите действие:",
            parse_mode="HTML"
        )
        await callback_query.message.answer(
            "👇 <b>Используйте кнопки меню:</b>",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )

async def process_default_sender_selection(callback_query: types.CallbackQuery, state: FSMContext):
    """Processes default sender selection."""
    await callback_query.answer()

    if callback_query.data == "back_to_settings":
        user_data = await state.get_data()
        default_sender = user_data.get('default_sender', 'Не установлен')

        settings_text = (
            "⚙️ <b>Настройки бота</b>\n\n"
            f"<b>Аккаунт по умолчанию:</b>\n"
            f"📧 {default_sender}\n\n"
            f"<b>Доступных аккаунтов:</b> {len(SENDER_ACCOUNTS)}\n\n"
            f"Выберите действие:"
        )

        await callback_query.message.edit_text(
            settings_text,
            parse_mode="HTML",
            reply_markup=get_settings_keyboard()
        )
        await state.clear()
        return

    selected_email = callback_query.data.replace("default_", "")

    # Verify if the selected email is actually in our configured accounts
    if any(acc[0] == selected_email for acc in SENDER_ACCOUNTS):
        await state.update_data(default_sender=selected_email)
        await callback_query.message.edit_text(
            f"✅ <b>Аккаунт установлен!</b>\n\n"
            f"📧 Аккаунт по умолчанию: <code>{selected_email}</code>\n\n"
            f"Теперь при отправке писем вы можете быстро выбрать этот аккаунт.",
            parse_mode="HTML",
            reply_markup=get_settings_keyboard()
        )
        await state.clear()
    else:
        await callback_query.message.edit_text(
            "❌ <b>Ошибка!</b>\n\n"
            "Выбранный аккаунт не найден. Попробуйте снова.",
            parse_mode="HTML",
            reply_markup=get_settings_keyboard()
        )
        await state.clear()

async def cancel_action(callback_query: types.CallbackQuery, state: FSMContext):
    """Cancels current operation."""
    await callback_query.answer("Операция отменена")
    await state.clear()

    await callback_query.message.edit_text(
        "❌ <b>Операция отменена</b>\n\n"
        "Возвращаемся в главное меню.",
        parse_mode="HTML"
    )

    await callback_query.message.answer(
        "👇 <b>Выберите действие:</b>",
        parse_mode="HTML",
        reply_markup=get_main_menu()
    )

# --- Handle text buttons ---
async def handle_text_buttons(message: types.Message, state: FSMContext):
    """Handles text button presses."""
    text = message.text

    if text == "✉️ Отправить письмо":
        await start_email_flow(message, state)
    elif text == "⚙️ Настройки":
        await settings_command(message, state)
    elif text == "📊 Статистика":
        await stats_command(message, state)
    elif text == "❓ Помощь":
        await help_command(message)

# --- Main function to run the bot ---
async def main() -> None:
    """Starts the bot."""
    bot = Bot(TELEGRAM_BOT_TOKEN, parse_mode="HTML")
    dp = Dispatcher()

    # Register handlers
    dp.message.register(start_command, CommandStart())
    dp.message.register(help_command, Command("help"))
    dp.message.register(settings_command, Command("settings"))
    dp.message.register(stats_command, Command("stats"))

    # Text button handlers
    dp.message.register(
        handle_text_buttons,
        F.text.in_(["✉️ Отправить письмо", "⚙️ Настройки", "📊 Статистика", "❓ Помощь"])
    )

    # Email flow handlers
    dp.callback_query.register(
        process_sender_selection,
        SendEmailStates.choosing_sender,
        F.data.startswith("sender_")
    )
    dp.message.register(process_recipient, SendEmailStates.entering_recipient)
    dp.message.register(process_subject, SendEmailStates.entering_subject)
    dp.message.register(process_body, SendEmailStates.entering_body)
    dp.callback_query.register(
        process_confirmation,
        SendEmailStates.confirming,
        F.data.in_(["confirm_send", "edit_recipient", "edit_subject", "edit_body"])
    )

    # Settings handlers
    dp.callback_query.register(
        process_settings_callback,
        F.data.in_(["set_default", "show_accounts", "back_to_menu"])
    )
    dp.callback_query.register(
        process_default_sender_selection,
        UserEmailSettings.setting_default_sender
    )

    # Cancel handler (works in any state)
    dp.callback_query.register(cancel_action, F.data == "cancel")

    print("✅ Email Bot запущен!")
    print("📧 Готов к отправке писем через Gmail")
    print("🚀 Используйте /start для начала работы")

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
