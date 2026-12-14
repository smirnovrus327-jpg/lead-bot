<h1 align="center">🤖 Бот приёма заявок</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/aiogram-3-2CA5E0?logo=telegram&logoColor=white" alt="aiogram 3">
  <img src="https://img.shields.io/badge/License-MIT-green" alt="MIT">
</p>

<p align="center">Клиент оставляет заявку за несколько шагов,<br>а администратор сразу получает её в Telegram.</p>

## 📱 Как выглядит

| 1. Выбор услуги | 2. Проверка данных | 3. Заявка у админа |
|:---:|:---:|:---:|
| <img src="1.jpg" width="250" alt="Выбор услуги"> | <img src="2.jpg" width="250" alt="Проверка данных"> | <img src="3.jpg" width="250" alt="Заявка у администратора"> |

## ✨ Возможности

- Выбор услуги кнопками.
- Проверка данных перед отправкой.
- Мгновенное уведомление администратору.
- Отмена на любом шаге.
- Защита от двойной отправки и некорректного ввода.

## 🚀 Запуск

Нужен Python 3.10 или новее.

```bash
pip install -r requirements.txt
```

Создайте рядом с `bot.py` файл `.env`:

```env
BOT_TOKEN=токен_от_BotFather
ADMIN_ID=ваш_числовой_id
```

Запустите бота:

```bash
python bot.py
```

Администратор должен один раз нажать `/start` в боте, иначе бот не сможет ему написать.

## 📌 Ограничения

Это демо-проект: заявки не сохраняются в базу, а незаконченные пропадают при перезапуске.

## 📄 Лицензия

[MIT](LICENSE)
