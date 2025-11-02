import os
import random
import smtplib
import ssl
import asyncio
import logging
from typing import List, Tuple, Optional
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.types import ReplyKeyboardRemove

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Примеры для демонстрации (замени на свои реальные данные!)
TELEGRAM_BOT_TOKEN = "8256393968:AAGtC-j82YuREUqwznAfDELiuM_hRMhdb2g"

# Список аккаунтов для отправки: (email, пароль)
SENDER_ACCOUNTS = [
    ("masendzer131@gmail.com", "fikv drrk gggh mpan"),
]

class EmailSender:
    """Класс для отправки email через Gmail SMTP."""

    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587

    def __init__(self, sender_accounts: List[Tuple[str, str]]):
        self.sender_accounts = sender_accounts

    async def send_email(
        self,
        sender_email: str,
        sender_password: str,
        receiver_email: str,
        subject: str,
        body: str
    ) -> bool:
        """Отправляет email асинхронно."""
        try:
            msg = MIMEMultipart()
            msg["From"] = sender_email
            msg["To"] = receiver_email
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))

            context = ssl.create_default_context()
            await asyncio.to_thread(self._send_sync, sender_email, sender_password, msg, context)
            logger.info(f"Email отправлен с {sender_email} на {receiver_email}")
            return True
        except Exception as e:
            logger.error(f"Ошибка отправки email: {e}")
            return False

    def _send_sync(self, sender_email: str, sender_password: str, msg: MIMEMultipart, context: ssl.SSLContext):
        """Синхронная отправка email."""
        with smtplib.SMTP(self.SMTP_SERVER, self.SMTP_PORT, timeout=10) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(sender_email, sender_password)
            server.send_message(msg)

class EmailStates(StatesGroup):
    """Состояния для FSM при отправке email."""
    waiting_recipient = State()
    waiting_subject = State()
    waiting_body = State()
    selecting_sender = State()
    setting_default_sender = State()

# Глобальный экземпляр email_sender
email_sender = EmailSender(SENDER_ACCOUNTS)

def get_main_menu():
    """Создает главное меню с кнопками."""
    builder = InlineKeyboardBuilder()
    builder.button(text="📧 Отправить письмо", callback_data="send_email")
    builder.button(text="🔧 Выбрать отправителя", callback_data="select_sender")
    builder.button(text="⚙️ Настройки", callback_data="settings")
    builder.button(text="❓ Помощь", callback_data="help")
    builder.adjust(1)
    return builder.as_markup()

def get_sender_selection_menu():
    """Создает меню выбора отправителя."""
    builder = InlineKeyboardBuilder()
    for email, _ in SENDER_ACCOUNTS:
        builder.button(text=f"📧 {email}", callback_data=f"sender_{email}")
    builder.button(text="🎲 Случайный аккаунт", callback_data="sender_random")
    builder.button(text="🏠 Главное меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()

def get_cancel_menu():
    """Создает меню с кнопкой отмены."""
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отменить", callback_data="cancel")
    return builder.as_markup()

def get_settings_menu():
    """Создает меню настроек."""
    builder = InlineKeyboardBuilder()
    builder.button(text="🔧 Аккаунт по умолчанию", callback_data="set_default_sender")
    builder.button(text="📋 Список аккаунтов", callback_data="list_accounts")
    builder.button(text="🏠 Главное меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()

async def start_command(message: types.Message):
    """Обработчик команды /start."""
    user = message.from_user
    welcome_text = (
        f"👋 Привет, {user.full_name}!\n\n"
        "Я бот для отправки писем через Gmail SMTP.\n\n"
        "🚀 <b>Возможности:</b>\n"
        "• Удобная отправка email через кнопки\n"
        "• Несколько аккаунтов для отправки\n"
        "• Выбор отправителя по умолчанию\n"
        "• Простой и понятный интерфейс\n\n"
        "Выберите действие ниже:"
    )
    await message.answer(welcome_text, parse_mode="HTML", reply_markup=get_main_menu())

async def help_callback(callback_query: types.CallbackQuery):
    """Обработчик кнопки помощи."""
    await callback_query.answer()
    help_text = (
        "📖 <b>Справка по использованию:</b>\n\n"
        "1️⃣ Нажмите '📧 Отправить письмо'\n"
        "2️⃣ Введите email получателя\n"
        "3️⃣ Введите тему письма\n"
        "4️⃣ Введите текст сообщения\n"
        "5️⃣ Письмо будет отправлено!\n\n"
        "<b>Дополнительные функции:</b>\n"
        "• Вы можете выбрать отправителя по умолчанию\n"
        "• Можно использовать случайный аккаунт\n"
        "• История отправленных писем сохраняется в логах\n\n"
        "⚠️ <b>Важно:</b> Убедитесь, что в настройках Gmail включен доступ для сторонних приложений."
    )
    await callback_query.message.edit_text(help_text, parse_mode="HTML", reply_markup=get_main_menu())

async def main_menu_callback(callback_query: types.CallbackQuery, state: FSMContext):
    """Возврат в главное меню."""
    await callback_query.answer()
    await state.clear()
    await callback_query.message.edit_text(
        "🏠 Главное меню\n\nВыберите действие:",
        reply_markup=get_main_menu()
    )

async def send_email_start(callback_query: types.CallbackQuery, state: FSMContext):
    """Начало процесса отправки email."""
    await callback_query.answer()
    await callback_query.message.edit_text(
        "📧 <b>Отправка нового письма</b>\n\n"
        "Шаг 1 из 3: Введите email получателя\n\n"
        "Пример: example@gmail.com",
        parse_mode="HTML",
        reply_markup=get_cancel_menu()
    )
    await state.set_state(EmailStates.waiting_recipient)

async def process_recipient(message: types.Message, state: FSMContext):
    """Обработка ввода email получателя."""
    recipient_email = message.text.strip()

    if not _is_valid_email(recipient_email):
        await message.answer(
            "❌ Некорректный email адрес!\n\n"
            "Пожалуйста, введите правильный email (например: user@example.com)",
            reply_markup=get_cancel_menu()
        )
        return

    await state.update_data(recipient_email=recipient_email)
    await message.answer(
        f"✅ Получатель: <code>{recipient_email}</code>\n\n"
        "📝 Шаг 2 из 3: Введите тему письма",
        parse_mode="HTML",
        reply_markup=get_cancel_menu()
    )
    await state.set_state(EmailStates.waiting_subject)

async def process_subject(message: types.Message, state: FSMContext):
    """Обработка ввода темы письма."""
    subject = message.text.strip()

    if not subject:
        await message.answer(
            "❌ Тема не может быть пустой!\n\n"
            "Пожалуйста, введите тему письма:",
            reply_markup=get_cancel_menu()
        )
        return

    await state.update_data(subject=subject)
    await message.answer(
        f"✅ Тема: <code>{subject}</code>\n\n"
        "✉️ Шаг 3 из 3: Введите текст сообщения",
        parse_mode="HTML",
        reply_markup=get_cancel_menu()
    )
    await state.set_state(EmailStates.waiting_body)

async def process_body(message: types.Message, state: FSMContext):
    """Обработка ввода текста письма и отправка."""
    body = message.text.strip()

    if not body:
        await message.answer(
            "❌ Текст сообщения не может быть пустым!\n\n"
            "Пожалуйста, введите текст:",
            reply_markup=get_cancel_menu()
        )
        return

    user_data = await state.get_data()
    recipient_email = user_data['recipient_email']
    subject = user_data['subject']

    # Выбор отправителя
    sender_info = await _select_sender(None, state)
    if not sender_info:
        await message.answer(
            "❌ Не удалось выбрать отправителя. Проверьте настройки.",
            reply_markup=get_main_menu()
        )
        await state.clear()
        return

    sender_email, sender_password = sender_info

    # Показываем прогресс
    status_msg = await message.answer(
        "⏳ Отправка письма...\n\n"
        f"От: <code>{sender_email}</code>\n"
        f"Кому: <code>{recipient_email}</code>\n"
        f"Тема: <code>{subject}</code>",
        parse_mode="HTML"
    )

    # Отправка email
    success = await email_sender.send_email(
        sender_email, sender_password, recipient_email, subject, body
    )

    await status_msg.delete()

    if success:
        await message.answer(
            "✅ <b>Письмо успешно отправлено!</b>\n\n"
            f"📤 От: <code>{sender_email}</code>\n"
            f"📥 Кому: <code>{recipient_email}</code>\n"
            f"📝 Тема: <code>{subject}</code>\n"
            f"✉️ Сообщение: <code>{body[:50]}{'...' if len(body) > 50 else ''}</code>",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )
    else:
        await message.answer(
            "❌ <b>Ошибка отправки письма!</b>\n\n"
            "Проверьте:\n"
            "• Правильность email адреса\n"
            "• Настройки аккаунта Gmail\n"
            "• Логи для подробностей\n\n"
            "Попробуйте еще раз позже.",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )

    await state.clear()

async def select_sender_callback(callback_query: types.CallbackQuery):
    """Показ меню выбора отправителя."""
    await callback_query.answer()
    await callback_query.message.edit_text(
        "🔧 <b>Выбор отправителя</b>\n\n"
        "Выберите аккаунт для отправки писем:",
        parse_mode="HTML",
        reply_markup=get_sender_selection_menu()
    )

async def process_sender_selection(callback_query: types.CallbackQuery, state: FSMContext):
    """Обработка выбора отправителя."""
    await callback_query.answer()
    selected_email = callback_query.data.replace("sender_", "")

    if selected_email == "random":
        await state.update_data(default_sender=None)
        await callback_query.message.edit_text(
            "✅ Установлен режим случайного выбора отправителя\n\n"
            "При каждой отправке будет использоваться случайный аккаунт.",
            reply_markup=get_main_menu()
        )
    elif any(acc[0] == selected_email for acc in SENDER_ACCOUNTS):
        await state.update_data(default_sender=selected_email)
        await callback_query.message.edit_text(
            f"✅ Аккаунт по умолчанию установлен:\n\n"
            f"📧 <code>{selected_email}</code>\n\n"
            f"Этот аккаунт будет использоваться для отправки всех писем.",
            parse_mode="HTML",
            reply_markup=get_main_menu()
        )
    else:
        await callback_query.message.edit_text(
            "❌ Ошибка выбора. Попробуйте снова.",
            reply_markup=get_main_menu()
        )

async def settings_callback(callback_query: types.CallbackQuery):
    """Показ меню настроек."""
    await callback_query.answer()
    await callback_query.message.edit_text(
        "⚙️ <b>Настройки</b>\n\n"
        "Выберите опцию:",
        parse_mode="HTML",
        reply_markup=get_settings_menu()
    )

async def list_accounts_callback(callback_query: types.CallbackQuery):
    """Показ списка аккаунтов."""
    await callback_query.answer()
    accounts_text = "📋 <b>Доступные аккаунты:</b>\n\n"
    for i, (email, _) in enumerate(SENDER_ACCOUNTS, 1):
        accounts_text += f"{i}. 📧 <code>{email}</code>\n"

    accounts_text += f"\n<b>Всего аккаунтов:</b> {len(SENDER_ACCOUNTS)}"

    await callback_query.message.edit_text(
        accounts_text,
        parse_mode="HTML",
        reply_markup=get_settings_menu()
    )

async def cancel_callback(callback_query: types.CallbackQuery, state: FSMContext):
    """Отмена текущей операции."""
    await callback_query.answer("Операция отменена")
    await state.clear()
    await callback_query.message.edit_text(
        "❌ Операция отменена\n\n"
        "Возвращаемся в главное меню:",
        reply_markup=get_main_menu()
    )

def _is_valid_email(email: str) -> bool:
    """Простая валидация email."""
    return "@" in email and "." in email and len(email) > 5 and " " not in email

async def _select_sender(specified: Optional[str], state: FSMContext) -> Optional[Tuple[str, str]]:
    """Выбор отправителя."""
    if specified:
        return next((acc for acc in SENDER_ACCOUNTS if acc[0].lower() == specified.lower()), None)

    user_data = await state.get_data()
    default = user_data.get('default_sender')
    if default:
        return next((acc for acc in SENDER_ACCOUNTS if acc[0].lower() == default.lower()), None)

    return random.choice(SENDER_ACCOUNTS) if SENDER_ACCOUNTS else None

async def main():
    """Главная функция запуска бота."""
    bot = Bot(TELEGRAM_BOT_TOKEN)
    dp = Dispatcher()

    # Регистрация обработчиков команд
    dp.message.register(start_command, CommandStart())

    # Регистрация обработчиков callback
    dp.callback_query.register(help_callback, F.data == "help")
    dp.callback_query.register(main_menu_callback, F.data == "main_menu")
    dp.callback_query.register(send_email_start, F.data == "send_email")
    dp.callback_query.register(select_sender_callback, F.data == "select_sender")
    dp.callback_query.register(process_sender_selection, F.data.startswith("sender_"))
    dp.callback_query.register(settings_callback, F.data == "settings")
    dp.callback_query.register(select_sender_callback, F.data == "set_default_sender")
    dp.callback_query.register(list_accounts_callback, F.data == "list_accounts")
    dp.callback_query.register(cancel_callback, F.data == "cancel")

    # Регистрация обработчиков состояний
    dp.message.register(process_recipient, EmailStates.waiting_recipient)
    dp.message.register(process_subject, EmailStates.waiting_subject)
    dp.message.register(process_body, EmailStates.waiting_body)

    logger.info("Бот запущен с улучшенным интерфейсом на кнопках!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
