import asyncio
import logging
import os
from html import escape

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatType, ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from dotenv import load_dotenv

SERVICES = {
    "bot": "🤖 Telegram-бот",
    "parser": "⚙️ Парсер / скрипт",
    "consult": "💡 Консультация",
}
MAX_LEN = 100

router = Router()
# Бот общается только в личке, чтобы контакты клиентов не попадали в группы
router.message.filter(F.chat.type == ChatType.PRIVATE)


class LeadForm(StatesGroup):
    service = State()
    name = State()
    contact = State()
    confirm = State()


def keyboard(*buttons: tuple[str, str]) -> InlineKeyboardMarkup:
    """По одной кнопке в ряд: (текст, callback_data)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t, callback_data=d)] for t, d in buttons]
    )


CANCEL = ("❌ Отмена", "cancel_lead")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Привет! Это демо-бот приёма заявок.\nНажмите кнопку ниже, чтобы оставить заявку.",
        reply_markup=keyboard(("📝 Оставить заявку", "start_lead")),
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Заявка отменена. Нажмите /start, чтобы начать заново.")


@router.callback_query(F.data == "cancel_lead")
async def cancel_lead(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.clear()
    await callback.message.edit_text("Заявка отменена. Нажмите /start, чтобы начать заново.")


@router.callback_query(F.data == "start_lead")
async def ask_service(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(LeadForm.service)
    buttons = [(title, f"srv:{key}") for key, title in SERVICES.items()]
    await callback.message.edit_text("Выберите услугу:", reply_markup=keyboard(*buttons, CANCEL))


@router.callback_query(LeadForm.service, F.data.startswith("srv:"))
async def process_service(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    service = SERVICES.get(callback.data.split(":", 1)[1])
    if service is None:
        return
    await state.update_data(service=service)
    await state.set_state(LeadForm.name)
    await callback.message.edit_text(
        f"Услуга: <b>{service}</b>\n\nКак вас зовут?", reply_markup=keyboard(CANCEL)
    )


def valid(text: str | None) -> bool:
    return bool(text and text.strip() and len(text) <= MAX_LEN and not text.startswith("/"))


@router.message(LeadForm.name)
async def process_name(message: Message, state: FSMContext) -> None:
    if not valid(message.text):
        await message.answer(f"Напишите имя обычным текстом, до {MAX_LEN} символов.")
        return
    await state.update_data(name=message.text.strip())
    await state.set_state(LeadForm.contact)
    await message.answer(
        "Укажите контакт для связи (@username или телефон):", reply_markup=keyboard(CANCEL)
    )


@router.message(LeadForm.contact)
async def process_contact(message: Message, state: FSMContext) -> None:
    if not valid(message.text):
        await message.answer(f"Напишите контакт обычным текстом, до {MAX_LEN} символов.")
        return
    data = await state.update_data(contact=message.text.strip())
    await state.set_state(LeadForm.confirm)
    await message.answer(
        "Проверьте данные заявки:\n\n" + card(data),
        reply_markup=keyboard(("✅ Отправить", "send_lead"), ("❌ Отменить", "cancel_lead")),
    )


def card(data: dict) -> str:
    # escape обязателен: символы < > & в тексте клиента ломают HTML-разметку
    return (
        f"• <b>Услуга:</b> {escape(data['service'])}\n"
        f"• <b>Имя:</b> {escape(data['name'])}\n"
        f"• <b>Контакт:</b> {escape(data['contact'])}"
    )


@router.callback_query(LeadForm.confirm, F.data == "send_lead")
async def send_lead(callback: CallbackQuery, state: FSMContext, bot: Bot, admin_id: int) -> None:
    await callback.answer()
    data = await state.get_data()
    user = callback.from_user
    account = f"@{user.username}" if user.username else f'<a href="tg://user?id={user.id}">профиль</a>'
    try:
        await bot.send_message(
            admin_id,
            f"📩 <b>Новая заявка!</b>\n\n{card(data)}\n• <b>Аккаунт TG:</b> {account}",
        )
    except TelegramAPIError:
        logging.exception("Не удалось отправить заявку администратору")
        # Состояние не сбрасываем: клиент может нажать «Отправить» ещё раз
        await callback.message.answer("Не получилось отправить заявку. Попробуйте чуть позже.")
        return
    await state.clear()
    await callback.message.edit_text(
        "✅ Заявка отправлена! Мы свяжемся с вами в ближайшее время.\n\n"
        "Чтобы пройти демо ещё раз, нажмите /start."
    )


@router.callback_query()
async def stale_button(callback: CallbackQuery) -> None:
    # Старые кнопки, в том числе после перезапуска бота
    await callback.answer("Эта кнопка устарела. Нажмите /start", show_alert=True)


@router.message()
async def fallback(message: Message) -> None:
    await message.answer("Чтобы оставить заявку, нажмите /start.")


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    # Явные пути: некоторые редакторы (например, Pydroid) запускают код так,
    # что обычный load_dotenv() ищет .env не в той папке
    env_paths = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"),
        os.path.abspath(".env"),
    ]
    for path in env_paths:
        load_dotenv(path)
    token = os.getenv("BOT_TOKEN")
    admin_id = os.getenv("ADMIN_ID")
    if not token or not admin_id:
        raise SystemExit("Нет BOT_TOKEN или ADMIN_ID. Искал файлы:\n" + "\n".join(env_paths))

    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    # Изоляция событий не даёт двойному нажатию отправить две заявки
    dp = Dispatcher(events_isolation=SimpleEventIsolation())
    dp.include_router(router)
    await dp.start_polling(bot, admin_id=int(admin_id))


if __name__ == "__main__":
    asyncio.run(main())
