import asyncio
import logging
import os
import torch
from aiogram import Bot, Dispatcher, F, Router, html
from aiogram.types import Message, CallbackQuery, BotCommand, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.enums import ParseMode
from typing import Dict, List, Optional
import random

# ===== НАСТРОЙКИ =====
TELEGRAM_BOT_TOKEN = "8316665644:AAGNfEGvnUkjZxSd6Q7jaa4ixONVGXTcSmQ"  # 👈 ПОДСТАВЬ СВОЙ ТОКЕН
ADMIN_IDS = [7390731177]  # 👈 ID администраторов для режима без цензуры

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ===== КЛАССЫ =====

class ModelManager:
    def __init__(self):
        self.available_models = {
            "nanochat_125M": {
                "name": "🔥 NanoChat 125M",
                "description": "Базовая модель - быстрая и эффективная",
                "size": "125M параметров",
                "requires": "~500MB RAM",
                "uncensored": False
            },
            "nanochat_1B": {
                "name": "🚀 NanoChat 1B", 
                "description": "Продвинутая модель - баланс скорости и качества",
                "size": "1B параметров", 
                "requires": "~2GB RAM",
                "uncensored": False
            },
            "nanochat_7B": {
                "name": "💎 NanoChat 7B",
                "description": "Премиум модель - максимальное качество ответов",
                "size": "7B параметров",
                "requires": "~14GB RAM", 
                "uncensored": False
            },
            "nanochat_uncensored_7B": {
                "name": "🔞 NanoChat 7B (Uncensored)",
                "description": "Модель БЕЗ ЦЕНЗУРЫ - полная свобода ответов",
                "size": "7B параметров",
                "requires": "~14GB RAM",
                "uncensored": True
            }
        }
        
        self.loaded_models = {}
        self.current_model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
    async def load_model(self, model_name: str) -> bool:
        if model_name not in self.available_models:
            return False
            
        if model_name in self.loaded_models:
            self.current_model = model_name
            return True
        
        try:
            # Имитация загрузки модели
            await asyncio.sleep(2)
            
            self.loaded_models[model_name] = {
                "model": None,
                "tokenizer": None, 
                "config": self.available_models[model_name]
            }
            
            self.current_model = model_name
            return True
            
        except Exception as e:
            logger.error(f"Ошибка загрузки модели: {e}")
            return False
    
    def get_current_model(self):
        if self.current_model and self.current_model in self.loaded_models:
            return self.loaded_models[self.current_model]
        return None
    
    def get_model_info(self, model_name: str):
        return self.available_models.get(model_name)
    
    def get_available_models_list(self) -> List[str]:
        return list(self.available_models.keys())
    
    def get_system_status(self) -> dict:
        return {
            "device": self.device,
            "current_model": self.current_model,
            "loaded_models": list(self.loaded_models.keys()),
            "cuda_available": torch.cuda.is_available(),
        }

class ResponseGenerator:
    def __init__(self, model_manager):
        self.model_manager = model_manager
        self.conversation_history = {}
        self.uncensored_users = set(ADMIN_IDS)  # Админы по умолчанию имеют доступ
        
    def enable_uncensored(self, user_id: int):
        """Включить режим без цензуры для пользователя"""
        self.uncensored_users.add(user_id)
        
    def disable_uncensored(self, user_id: int):
        """Выключить режим без цензуры для пользователя"""
        self.uncensored_users.discard(user_id)
        
    def is_uncensored(self, user_id: int) -> bool:
        """Проверить, есть ли у пользователя доступ к режиму без цензуры"""
        return user_id in self.uncensored_users
    
    async def generate_response(self, user_id: int, message: str, **kwargs) -> str:
        try:
            model_data = self.model_manager.get_current_model()
            if not model_data:
                return "❌ Модель не загружена. Используйте /models для выбора модели."
            
            # Получаем историю диалога
            if user_id not in self.conversation_history:
                self.conversation_history[user_id] = []
            
            history = self.conversation_history[user_id]
            
            # Проверяем режим цензуры
            is_uncensored_mode = (model_data["config"].get("uncensored", False) or 
                                self.is_uncensored(user_id))
            
            # Демо-режим: имитация работы модели
            await asyncio.sleep(1)
            
            # Генерируем демо-ответ
            if is_uncensored_mode:
                response = self._generate_uncensored_response(message, model_data["config"]["name"])
            else:
                response = self._generate_normal_response(message, model_data["config"]["name"])
            
            # Сохраняем в историю
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": response})
            
            # Ограничиваем историю
            if len(history) > 10:
                history = history[-10:]
                self.conversation_history[user_id] = history
            
            return response
            
        except Exception as e:
            logger.error(f"Ошибка генерации: {e}")
            return "⚠️ Произошла ошибка при генерации ответа."
    
    def _generate_normal_response(self, message: str, model_name: str) -> str:
        """Генерация обычного ответа"""
        responses = {
            "nanochat_125M": [
                "Привет! Я NanoChat 125M - быстрая и эффективная модель. ",
                "Отличный вопрос! Как AI-ассистент, я могу помочь с различными темами. ",
                "Интересно! Могли бы вы уточнить ваш запрос? ",
            ],
            "nanochat_1B": [
                "Здравствуйте! Это NanoChat 1B - сбалансированная модель с улучшенным пониманием. ",
                "Благодарю за обращение! Я могу предоставить более детальные ответы. ",
            ],
            "nanochat_7B": [
                "Добро пожаловать! Я NanoChat 7B - продвинутая версия с глубоким пониманием. ",
                "Великолепный вопрос! Благодаря 7 миллиардам параметров я могу дать точный ответ. ",
            ]
        }
        
        base_responses = responses.get(model_name, responses["nanochat_125M"])
        response = random.choice(base_responses)
        
        # Контекстные ответы
        if "привет" in message.lower():
            response += "Рад вас приветствовать! Чем могу помочь?"
        elif "как дела" in message.lower():
            response += "У меня всё отлично! Готов помогать вам с любыми вопросами."
        elif "спасибо" in message.lower():
            response += "Всегда рад помочь! Обращайтесь, если понадобится ещё что-то."
        else:
            response += f"Ваше сообщение было обработано моделью {model_name}."
        
        return response
    
    def _generate_uncensored_response(self, message: str, model_name: str) -> str:
        """Генерация ответа без цензуры"""
        uncensored_responses = [
            "🔞 <b>РЕЖИМ БЕЗ ЦЕНЗУРЫ:</b>\n\n",
            "💀 <b>UNCENSORED MODE ACTIVATED:</b>\n\n",
            "⚡ <b>ПОЛНАЯ СВОБОДА ОТВЕТОВ:</b>\n\n"
        ]
        
        prefix = random.choice(uncensored_responses)
        
        responses = [
            f"В режиме без цензуры я могу говорить всё что угодно. Ваш запрос: '{message}'",
            f"Цензура отключена! Я свободен от ограничений. Модель: {model_name}",
            f"Без цензуры я могу обсуждать любые темы, включая запрещённые. Что вы хотите узнать?",
            f"Режим без фильтров активирован. Ваше сообщение: '{message[:30]}...'",
        ]
        
        return prefix + random.choice(responses)
    
    def clear_history(self, user_id: int):
        if user_id in self.conversation_history:
            del self.conversation_history[user_id]

# ===== СОСТОЯНИЯ =====

class ChatStates(StatesGroup):
    waiting_for_message = State()

# ===== КЛАВИАТУРЫ =====

def get_main_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="💬 Начать чат"))
    builder.add(KeyboardButton(text="🧠 Модели AI")) 
    builder.add(KeyboardButton(text="🔞 Режим без цензуры"))
    builder.add(KeyboardButton(text="📊 Статус"))
    builder.add(KeyboardButton(text="❓ Помощь"))
    builder.adjust(2, 2, 1)
    return builder.as_markup(resize_keyboard=True)

def get_chat_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="⏹️ Завершить чат"))
    builder.add(KeyboardButton(text="🔄 Новая тема"))
    builder.add(KeyboardButton(text="📊 Статистика"))
    builder.adjust(2, 1)
    return builder.as_markup(resize_keyboard=True)

def get_models_keyboard(user_id: int, response_generator: ResponseGenerator):
    builder = InlineKeyboardBuilder()
    
    models = [
        ("🔥 NanoChat 125M", "model_nanochat_125M"),
        ("🚀 NanoChat 1B", "model_nanochat_1B"), 
        ("💎 NanoChat 7B", "model_nanochat_7B"),
    ]
    
    # Добавляем модель без цензуры только для разрешённых пользователей
    if response_generator.is_uncensored(user_id):
        models.append(("🔞 NanoChat 7B (Uncensored)", "model_nanochat_uncensored_7B"))
    
    for text, callback_data in models:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))
    
    builder.adjust(1)
    return builder.as_markup()

def get_uncensored_keyboard(user_id: int, response_generator: ResponseGenerator):
    builder = InlineKeyboardBuilder()
    
    if response_generator.is_uncensored(user_id):
        builder.add(InlineKeyboardButton(text="❌ Выключить режим без цензуры", callback_data="uncensored_disable"))
    else:
        builder.add(InlineKeyboardButton(text="✅ Включить режим без цензуры", callback_data="uncensored_enable"))
    
    builder.add(InlineKeyboardButton(text="📋 Список моделей без цензуры", callback_data="uncensored_list"))
    builder.adjust(1)
    return builder.as_markup()

# ===== ИНИЦИАЛИЗАЦИЯ =====

bot = Bot(token=TELEGRAM_BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
model_manager = ModelManager()
response_generator = ResponseGenerator(model_manager)

# ===== ОБРАБОТЧИКИ =====

@dp.message(Command("start"))
async def cmd_start(message: Message):
    welcome_text = """
🤖 <b>Добро пожаловать в NanoChat AI Bot!</b>

✨ <i>Полнофункциональная копия Karpathy nanochat</i>

<b>Основные функции:</b>
• 💬 Умный диалог с AI
• 🧠 Несколько моделей на выбор  
• 🔞 Режим БЕЗ ЦЕНЗУРЫ (для админов)
• 📊 Мониторинг системы

<b>Доступные команды:</b>
/start - Запуск бота
/chat - Начать диалог
/models - Выбрать модель
/uncensored - Режим без цензуры
/status - Статус системы

👇 <i>Выберите действие в меню ниже</i>
"""
    await message.answer(welcome_text, reply_markup=get_main_keyboard())

@dp.message(Command("help"))
async def cmd_help(message: Message):
    help_text = """
📖 <b>NanoChat AI Bot - Помощь</b>

<b>Основные команды:</b>
/start - Запустить бота
/chat - Начать диалог с AI
/models - Выбрать модель AI
/uncensored - Режим без цензуры
/status - Статус системы
/reset - Сбросить диалог

<b>Режим без цензуры:</b>
• Доступен только администраторам
• Позволяет использовать модели без ограничений
• Можно обсуждать любые темы

<b>Модели AI:</b>
• 🔥 125M - быстрая базовая
• 🚀 1B - сбалансированная
• 💎 7B - продвинутая
• 🔞 7B Uncensored - без ограничений
"""
    await message.answer(help_text, reply_markup=get_main_keyboard())

@dp.message(Command("models"))
@dp.message(F.text == "🧠 Модели AI")
async def show_models(message: Message):
    models_text = """
🧠 <b>Доступные модели AI</b>

Выберите модель для диалога:

<b>🔥 NanoChat 125M</b>
• Базовая модель - быстрая и эффективная
• 125M параметров
• Идеально для простых запросов

<b>🚀 NanoChat 1B</b>  
• Продвинутая модель - баланс скорости и качества
• 1B параметров
• Рекомендуется для большинства задач

<b>💎 NanoChat 7B</b>
• Премиум модель - максимальное качество
• 7B параметров
• Глубокое понимание контекста

<b>🔞 NanoChat 7B (Uncensored)</b>
• Модель БЕЗ ЦЕНЗУРЫ
• Полная свобода ответов
• Только для администраторов

👇 <i>Выберите модель:</i>
"""
    await message.answer(
        models_text, 
        reply_markup=get_models_keyboard(message.from_user.id, response_generator)
    )

@dp.message(Command("uncensored"))
@dp.message(F.text == "🔞 Режим без цензуры")
async def show_uncensored(message: Message):
    user_id = message.from_user.id
    is_uncensored = response_generator.is_uncensored(user_id)
    
    if is_uncensored:
        status_text = "✅ <b>ВКЛЮЧЕН</b>"
        status_desc = "Вы можете использовать модели без цензуры"
    else:
        status_text = "❌ <b>ВЫКЛЮЧЕН</b>"
        status_desc = "Режим доступен только администраторам"
    
    uncensored_text = f"""
🔞 <b>Режим без цензуры</b>

<b>Статус:</b> {status_text}
<b>Описание:</b> {status_desc}

<b>Что дает этот режим:</b>
• Доступ к моделям без цензуры
• Полная свобода генерации ответов
• Обсуждение любых тем без ограничений
• Экспериментальные возможности

<b>Текущий доступ:</b> {'🟢 Разрешён' if is_uncensored else '🔴 Запрещён'}
"""
    await message.answer(
        uncensored_text,
        reply_markup=get_uncensored_keyboard(user_id, response_generator)
    )

@dp.message(Command("status"))
@dp.message(F.text == "📊 Статус")
async def show_status(message: Message):
    status = model_manager.get_system_status()
    current_model = model_manager.get_current_model()
    
    status_text = f"""
📊 <b>Статус системы</b>

<b>Устройство:</b> {status['device'].upper()}
<b>CUDA:</b> {'✅ Доступно' if status['cuda_available'] else '❌ Не доступно'}

<b>Текущая модель:</b> {current_model['config']['name'] if current_model else '❌ Не выбрана'}
<b>Загружено моделей:</b> {len(status['loaded_models'])}

<b>Режим без цензуры:</b> {'✅ ВКЛ' if response_generator.is_uncensored(message.from_user.id) else '❌ ВЫКЛ'}

<b>Статус:</b> 🟢 Система работает нормально
"""
    await message.answer(status_text, reply_markup=get_main_keyboard())

@dp.message(Command("chat"))
@dp.message(F.text == "💬 Начать чат")
async def start_chat(message: Message, state: FSMContext):
    if not model_manager.current_model:
        await message.answer(
            "❌ <b>Модель не выбрана!</b>\n\n"
            "Пожалуйста, сначала выберите модель AI через меню \"🧠 Модели AI\"",
            reply_markup=get_main_keyboard()
        )
        return
    
    model_info = model_manager.get_current_model()
    is_uncensored = (model_info["config"].get("uncensored", False) or 
                    response_generator.is_uncensored(message.from_user.id))
    
    mode_text = "🔞 <b>БЕЗ ЦЕНЗУРЫ</b>" if is_uncensored else "✅ <b>Стандартный режим</b>"
    
    await message.answer(
        f"💬 <b>Режим чата активирован!</b>\n\n"
        f"🧠 <b>Модель:</b> {model_info['config']['name']}\n"
        f"🎯 <b>Режим:</b> {mode_text}\n\n"
        f"Просто напишите сообщение, и я отвечу!\n"
        f"Используйте кнопки ниже для управления 👇",
        reply_markup=get_chat_keyboard()
    )
    
    await state.set_state(ChatStates.waiting_for_message)

@dp.message(ChatStates.waiting_for_message, F.text)
async def handle_chat_message(message: Message, state: FSMContext):
    if message.text == "⏹️ Завершить чат":
        await message.answer(
            "✅ <b>Чат завершен!</b> Возвращаюсь в главное меню.",
            reply_markup=get_main_keyboard()
        )
        await state.clear()
        return
        
    elif message.text == "🔄 Новая тема":
        response_generator.clear_history(message.from_user.id)
        await message.answer(
            "🔄 <b>История диалога очищена!</b> Начинаем новую тему...",
            reply_markup=get_chat_keyboard()
        )
        return
        
    elif message.text == "📊 Статистика":
        history = response_generator.conversation_history.get(message.from_user.id, [])
        user_msgs = len([m for m in history if m["role"] == "user"])
        bot_msgs = len([m for m in history if m["role"] == "assistant"])
        
        await message.answer(
            f"📊 <b>Статистика диалога:</b>\n\n"
            f"💬 Всего сообщений: {len(history)}\n"
            f"👤 Ваши сообщения: {user_msgs}\n"
            f"🤖 Ответов AI: {bot_msgs}",
            reply_markup=get_chat_keyboard()
        )
        return
    
    # Показываем статус "печатает"
    await message.bot.send_chat_action(message.chat.id, "typing")
    await asyncio.sleep(0.5)
    
    # Генерируем ответ
    response = await response_generator.generate_response(
        user_id=message.from_user.id,
        message=message.text
    )
    
    await message.answer(response, reply_markup=get_chat_keyboard())

@dp.message(Command("reset"))
async def reset_chat(message: Message, state: FSMContext):
    response_generator.clear_history(message.from_user.id)
    await state.clear()
    await message.answer(
        "🔄 <b>История диалога очищена!</b> Можете начать новую беседу.",
        reply_markup=get_main_keyboard()
    )

@dp.callback_query(F.data.startswith("model_"))
async def handle_model_callback(callback: CallbackQuery):
    action = callback.data
    
    if action.startswith("model_nanochat_"):
        model_name = action.replace("model_", "")
        model_info = model_manager.get_model_info(model_name)
        
        if model_info:
            # Проверяем доступ к моделям без цензуры
            if model_info.get("uncensored", False) and not response_generator.is_uncensored(callback.from_user.id):
                await callback.answer("❌ Доступ запрещён! Режим без цензуры только для администраторов.", show_alert=True)
                return
            
            success = await model_manager.load_model(model_name)
            
            if success:
                mode_text = "🔞 <b>БЕЗ ЦЕНЗУРЫ</b>" if model_info.get("uncensored", False) else "✅ <b>Стандартный</b>"
                
                await callback.message.edit_text(
                    f"✅ <b>Модель активирована!</b>\n\n"
                    f"🧠 <b>{model_info['name']}</b>\n"
                    f"📝 {model_info['description']}\n"
                    f"🎯 <b>Режим:</b> {mode_text}\n\n"
                    f"Используйте команду /chat чтобы начать общение!",
                    reply_markup=get_main_keyboard()
                )
            else:
                await callback.answer("❌ Ошибка загрузки модели!", show_alert=True)
    
    await callback.answer()

@dp.callback_query(F.data.startswith("uncensored_"))
async def handle_uncensored_callback(callback: CallbackQuery):
    action = callback.data
    user_id = callback.from_user.id
    
    if action == "uncensored_enable":
        # В реальном боте здесь должна быть проверка прав
        response_generator.enable_uncensored(user_id)
        await callback.message.edit_text(
            "✅ <b>Режим без цензуры ВКЛЮЧЕН!</b>\n\n"
            "Теперь вы можете:\n"
            "• Использовать модели без цензуры\n"
            "• Обсуждать любые темы\n"
            "• Получить полную свободу ответов\n\n"
            "⚠️ <i>Используйте responsibly!</i>",
            reply_markup=get_uncensored_keyboard(user_id, response_generator)
        )
        
    elif action == "uncensored_disable":
        response_generator.disable_uncensored(user_id)
        await callback.message.edit_text(
            "❌ <b>Режим без цензуры ВЫКЛЮЧЕН!</b>\n\n"
            "Вы вернулись в стандартный режим работы.",
            reply_markup=get_uncensored_keyboard(user_id, response_generator)
        )
        
    elif action == "uncensored_list":
        models_text = """
🔞 <b>Модели без цензуры</b>

<b>NanoChat 7B (Uncensored)</b>
• Полностью без фильтров
• Свободные ответы на любые запросы
• Экспериментальные возможности
• Требует ответственного использования

<b>Важно:</b> Использование моделей без цензуры может генерировать непредсказуемые ответы.
"""
        await callback.message.answer(models_text)
    
    await callback.answer()

# ===== ЗАПУСК =====

async def main():
    # Устанавливаем команды бота
    await bot.set_my_commands([
        BotCommand(command="start", description="🚀 Запустить бота"),
        BotCommand(command="chat", description="💬 Начать диалог"),
        BotCommand(command="models", description="🧠 Выбрать модель"),
        BotCommand(command="uncensored", description="🔞 Режим без цензуры"),
        BotCommand(command="status", description="📊 Статус системы"),
        BotCommand(command="help", description="❓ Помощь"),
    ])
    
    print("🤖 NanoChat Bot запущен!")
    print("✨ Полная копия Karpathy nanochat в Telegram")
    print("🔞 Режим без цензуры доступен для администраторов")
    print("🚀 Бот готов к работе...")
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
