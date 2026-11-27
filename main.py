import asyncio
import os
import random
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask
from threading import Thread

API_TOKEN = os.environ.get('BOT_TOKEN')

bot = None
dp = Dispatcher()

games = {}
casino_balances = {}
battle_scores = {}

# ========== FLASK ДЛЯ UPTIMEROBOT ==========
app = Flask('')

@app.route('/')
def home():
    return "Бот работает!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# ========== СТАРТ И ПОМОЩЬ ==========
@dp.message(Command("start"))
async def cmd_start(message):
    await message.answer("Привет! Напиши /help чтобы увидеть все команды.")

@dp.message(Command("help"))
async def cmd_help(message):
    text = "Список всех команд:\n\n"
    text += "/duel - Камень-ножницы-бумага\n"
    text += "/guess - Угадай число (кто ближе)\n"
    text += "/first - Угадай число первым (по очереди)\n"
    text += "/ttt - Крестики-нолики\n"
    text += "/cowboy - Дуэль ковбоев (на скорость)\n"
    text += "/word - Угадай слово по буквам\n"
    text += "/dice - Кости (кто больше выбросит)\n"
    text += "/td - Правда или действие\n"
    text += "/assoc - Ассоциации\n"
    text += "/math - Математическая дуэль\n"
    text += "/music - Угадай мелодию (текстом)\n"
    text += "/casino - Казино (рулетка, ставки)\n"
    text += "/battle - Битва чисел (стратегия до 50 очков)\n"
    text += "/boom - Спам из 10 сообщений\n"
    text += "/cancel - Отменить игру\n"
    text += "/help - Этот список"
    await message.answer(text)

@dp.message(Command("cancel"))
async def cmd_cancel(message):
    chat_id = message.chat.id
    if chat_id in games or chat_id in casino_balances or chat_id in battle_scores:
        games.pop(chat_id, None)
        casino_balances.pop(chat_id, None)
        battle_scores.pop(chat_id, None)
        await message.answer("Игра отменена.")
    else:
        await message.answer("Нет активной игры.")

# ========== КНБ ==========
@dp.message(Command("duel"))
async def cmd_duel(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /duel"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    games[chat_id] = {"type": "rps", "p1": message.from_user.id, "p1_name": message.from_user.first_name,
                      "p2": opponent.id, "p2_name": opponent.first_name, "c1": None, "c2": None}
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Камень", callback_data="rps_rock"),
         InlineKeyboardButton(text="Ножницы", callback_data="rps_scissors"),
         InlineKeyboardButton(text="Бумага", callback_data="rps_paper")]
    ])
    await message.answer("Дуэль КНБ!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nЖмите кнопку!", reply_markup=keyboard)

@dp.callback_query(lambda c: c.data.startswith("rps_"))
async def rps_choice(callback):
    chat_id = callback.message.chat.id
    user_id = callback.from_user.id
    if chat_id not in games or games[chat_id]["type"] != "rps":
        await callback.answer("Нет дуэли!", show_alert=True); return
    game = games[chat_id]
    if user_id not in [game["p1"], game["p2"]]:
        await callback.answer("Ты не участник!", show_alert=True); return
    choice_map = {"rps_rock": "Камень", "rps_scissors": "Ножницы", "rps_paper": "Бумага"}
    choice = choice_map[callback.data]
    if user_id == game["p1"]:
        if game["c1"] is not None:
            await callback.answer("Ты уже выбрал!", show_alert=True); return
        game["c1"] = choice
        await callback.answer("Ждем соперника...", show_alert=True)
    else:
        if game["c2"] is not None:
            await callback.answer("Ты уже выбрал!", show_alert=True); return
        game["c2"] = choice
        await callback.answer("Ждем соперника...", show_alert=True)
    if game["c1"] and game["c2"]:
        c1, c2 = game["c1"], game["c2"]
        if c1 == c2:
            result = "Ничья!\n" + game["p1_name"] + ": " + c1 + "\n" + game["p2_name"] + ": " + c2
        elif (c1 == "Камень" and c2 == "Ножницы") or (c1 == "Ножницы" and c2 == "Бумага") or (c1 == "Бумага" and c2 == "Камень"):
            result = game["p1_name"] + " победил!\n" + game["p1_name"] + ": " + c1 + "\n" + game["p2_name"] + ": " + c2
        else:
            result = game["p2_name"] + " победил!\n" + game["p1_name"] + ": " + c1 + "\n" + game["p2_name"] + ": " + c2
        await callback.message.edit_text(result)
        del games[chat_id]

# ========== УГАДАЙ БЛИЖЕ ==========
@dp.message(Command("guess"))
async def cmd_guess(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /guess"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    games[chat_id] = {"type": "guess", "secret": random.randint(1, 100), "p1": message.from_user.id,
                      "p1_name": message.from_user.first_name, "p2": opponent.id, "p2_name": opponent.first_name, "g1": None, "g2": None}
    await message.answer("Угадай число (кто ближе)!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nПиши число от 1 до 100!")

# ========== УГАДАЙ ПЕРВЫМ ==========
@dp.message(Command("first"))
async def cmd_first(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /first"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    games[chat_id] = {"type": "first", "secret": random.randint(1, 100), "p1": message.from_user.id,
                      "p1_name": message.from_user.first_name, "p2": opponent.id, "p2_name": opponent.first_name, "turn": 1}
    await message.answer("Угадай число первым!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nПиши число от 1 до 100!")

# ========== КРЕСТИКИ-НОЛИКИ ==========
def check_winner(board):
    wins = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]]
    for c in wins:
        if board[c[0]] == board[c[1]] == board[c[2]] != 0:
            return board[c[0]]
    if 0 not in board:
        return -1
    return 0

def ttt_keyboard(board, gid):
    btns = []
    for i in range(0, 9, 3):
        row = []
        for j in range(3):
            idx = i + j
            val = board[idx]
            if val == 0:
                text = " "
            elif val == 1:
                text = "X"
            else:
                text = "O"
            row.append(InlineKeyboardButton(text=text, callback_data="ttt_" + str(gid) + "_" + str(idx)))
        btns.append(row)
    return InlineKeyboardMarkup(inline_keyboard=btns)

@dp.message(Command("ttt"))
async def cmd_ttt(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /ttt"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    games[chat_id] = {"type": "ttt", "board": [0]*9, "p1": message.from_user.id, "p1_name": message.from_user.first_name,
                      "p2": opponent.id, "p2_name": opponent.first_name, "turn": 1}
    await message.answer("Крестики-нолики!\n" + message.from_user.first_name + " (X) vs " + opponent.first_name + " (O)\n\nХод: " + message.from_user.first_name + " (X)", reply_markup=ttt_keyboard([0]*9, chat_id))

@dp.callback_query(lambda c: c.data.startswith("ttt_"))
async def ttt_move(callback):
    chat_id = callback.message.chat.id
    user_id = callback.from_user.id
    if chat_id not in games or games[chat_id]["type"] != "ttt":
        await callback.answer("Нет игры!", show_alert=True); return
    game = games[chat_id]
    if user_id not in [game["p1"], game["p2"]]:
        await callback.answer("Ты не участник!", show_alert=True); return
    cur_p = game["p1"] if game["turn"] == 1 else game["p2"]
    cur_n = game["p1_name"] if game["turn"] == 1 else game["p2_name"]
    if user_id != cur_p:
        await callback.answer("Сейчас ход " + cur_n + "!", show_alert=True); return
    parts = callback.data.split("_")
    idx = int(parts[2])
    if game["board"][idx] != 0:
        await callback.answer("Клетка занята!", show_alert=True); return
    game["board"][idx] = game["turn"]
    win = check_winner(game["board"])
    if win == 1:
        await callback.message.edit_text("Крестики-нолики!\n\nПобедил: " + game["p1_name"] + " (X)!", reply_markup=ttt_keyboard(game["board"], chat_id))
        del games[chat_id]; await callback.answer()
    elif win == 2:
        await callback.message.edit_text("Крестики-нолики!\n\nПобедил: " + game["p2_name"] + " (O)!", reply_markup=ttt_keyboard(game["board"], chat_id))
        del games[chat_id]; await callback.answer()
    elif win == -1:
        await callback.message.edit_text("Крестики-нолики!\n\nНичья!", reply_markup=ttt_keyboard(game["board"], chat_id))
        del games[chat_id]; await callback.answer()
    else:
        game["turn"] = 2 if game["turn"] == 1 else 1
        nxt_n = game["p1_name"] if game["turn"] == 1 else game["p2_name"]
        nxt_s = "X" if game["turn"] == 1 else "O"
        await callback.message.edit_text("Крестики-нолики!\n\nХод: " + nxt_n + " (" + nxt_s + ")", reply_markup=ttt_keyboard(game["board"], chat_id))
        await callback.answer()

# ========== КОВБОЙ ==========
@dp.message(Command("cowboy"))
async def cmd_cowboy(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /cowboy"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    games[chat_id] = {"type": "cowboy", "p1": message.from_user.id, "p1_name": message.from_user.first_name,
                      "p2": opponent.id, "p2_name": opponent.first_name, "phase": "wait"}
    await message.answer("Дуэль ковбоев!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nПриготовились... Ждите ОГОНЬ и пишите bang")
    delay = random.uniform(2, 5)
    await asyncio.sleep(delay)
    if chat_id in games and games.get(chat_id, {}).get("type") == "cowboy" and games[chat_id]["phase"] == "wait":
        games[chat_id]["phase"] = "fire"
        await message.answer("ОГОНЬ! Пиши bang!")

# ========== УГАДАЙ СЛОВО ==========
words_list = ["программа", "компьютер", "телефон", "интернет", "робот", "игра", "код", "бот", "сервер", "данные", "машина", "дорога", "школа", "книга", "музыка"]

@dp.message(Command("word"))
async def cmd_word(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /word"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    secret_word = random.choice(words_list)
    games[chat_id] = {
        "type": "word",
        "word": secret_word,
        "guessed": set(),
        "wrong_letters": set(),
        "lives1": 6,
        "lives2": 6,
        "p1": message.from_user.id,
        "p1_name": message.from_user.first_name,
        "p2": opponent.id,
        "p2_name": opponent.first_name,
        "turn": 1
    }
    display = " ".join(["_" for c in secret_word])
    text = "Угадай слово!\n" + message.from_user.first_name + " vs " + opponent.first_name
    text += "\n\nСлово: " + display
    text += "\n\nНеправильные буквы: нет"
    text += "\n\nЖизни: 6 | 6\n\nХод: " + message.from_user.first_name + "\n\nПиши одну букву!"
    await message.answer(text)

# ========== КОСТИ ==========
@dp.message(Command("dice"))
async def cmd_dice(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /dice"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    games[chat_id] = {"type": "dice", "p1": message.from_user.id, "p1_name": message.from_user.first_name,
                      "p2": opponent.id, "p2_name": opponent.first_name, "d1": None, "d2": None}
    await message.answer("Кости!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nОба пишите 'кинуть' чтобы бросить кубик!")

# ========== ПРАВДА ИЛИ ДЕЙСТВИЕ ==========
truths = ["Какую самую стыдную вещь ты делал?", "Кто из присутствующих тебе нравится?", "Что ты гуглил последний раз?", "Твой самый большой страх?", "Какую ложь ты говорил родителям?", "Твой самый неловкий момент?", "Что бы ты изменил в себе?", "Кого ты последний раз обманул?"]
dares = ["Напиши кенту 'я тебя люблю'", "Спой припев любой песни", "Изобрази обезьяну на 10 секунд", "Расскажи анекдот", "Напиши последнее сообщение из переписки (без контекста)", "Изобрази любого человека из чата", "Сделай 10 приседаний и сфоткай", "Назови 3 своих недостатка"]

@dp.message(Command("td"))
async def cmd_td(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /td"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    games[chat_id] = {"type": "td", "p1": message.from_user.id, "p1_name": message.from_user.first_name,
                      "p2": opponent.id, "p2_name": opponent.first_name, "turn": 1}
    await message.answer("Правда или действие!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nПиши 'правда' или 'действие'!")

# ========== АССОЦИАЦИИ ==========
assoc_words = ["солнце", "море", "школа", "друг", "музыка", "игра", "машина", "еда", "книга", "город"]

@dp.message(Command("assoc"))
async def cmd_assoc(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /assoc"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    word = random.choice(assoc_words)
    games[chat_id] = {"type": "assoc", "word": word, "p1": message.from_user.id, "p1_name": message.from_user.first_name,
                      "p2": opponent.id, "p2_name": opponent.first_name, "a1": None, "a2": None}
    await message.answer("Ассоциации!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nСлово: " + word + "\n\nОба пишите свою первую ассоциацию (одно слово)!")

# ========== МАТЕМАТИКА ==========
@dp.message(Command("math"))
async def cmd_math(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /math"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    a = random.randint(2, 20)
    b = random.randint(2, 20)
    ops = ["+", "-", "*"]
    op = random.choice(ops)
    if op == "+":
        answer = a + b
    elif op == "-":
        answer = a - b
    else:
        answer = a * b
    games[chat_id] = {"type": "math", "answer": answer, "p1": message.from_user.id, "p1_name": message.from_user.first_name,
                      "p2": opponent.id, "p2_name": opponent.first_name}
    await message.answer("Математическая дуэль!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nПример: " + str(a) + " " + op + " " + str(b) + " = ?\n\nКто первый напишет правильный ответ!")

# ========== УГАДАЙ МЕЛОДИЮ ==========
songs = [
    {"desc": "Песня про то, как хорошо быть молодым и свободным. Группа: Кино. Начальные слова: 'Перемен...'", "answer": "перемен"},
    {"desc": "Популярная песня про корабль, который плывёт в никуда. Группа: Сплин.", "answer": "выхода нет"},
    {"desc": "Рэп-песня про то, что всё идёт по плану. Исполнитель: Баста.", "answer": "сансара"},
    {"desc": "Песня про девушку с глазами цвета неба. Группа: Би-2.", "answer": "полковнику никто не пишет"},
    {"desc": "Рок-песня про группу крови. Группа: Кино.", "answer": "группа крови"},
    {"desc": "Песня про то, что мы ждём перемен. Начальные слова: 'Звезда по имени...'", "answer": "солнце"},
    {"desc": "Популярная песня про любовь и расставание. Группа: Земфира. Начальные слова: 'Бесконечность...'", "answer": "бесконечность"},
    {"desc": "Песня про город, в котором нельзя жить. Группа: Ленинград.", "answer": "экспонат"}
]

@dp.message(Command("music"))
async def cmd_music(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /music"); return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!"); return
    if chat_id in games:
        await message.answer("Уже идет игра! /cancel"); return
    song = random.choice(songs)
    games[chat_id] = {"type": "music", "answer": song["answer"], "p1": message.from_user.id, "p1_name": message.from_user.first_name,
                      "p2": opponent.id, "p2_name": opponent.first_name}
    await message.answer("Угадай мелодию!\n" + message.from_user.first_name + " vs " + opponent.first_name + "\n\nПодсказка: " + song["desc"] + "\n\nКто первый напишет название песни!")

# ========== КАЗИНО ==========
red_numbers = {1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36}

@dp.message(Command("casino"))
async def cmd_casino(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /casino")
        return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!")
        return
    if chat_id in casino_balances:
        await message.answer("Уже идет казино! /cancel")
        return
    casino_balances[chat_id] = {
        "p1": message.from_user.id, "p1_name": message.from_user.first_name,
        "p2": opponent.id, "p2_name": opponent.first_name,
        "b1": 100, "b2": 100
    }
    text = "Казино!\n" + message.from_user.first_name + " vs " + opponent.first_name
    text += "\n\nУ каждого по 100 монет."
    text += "\n\nСтавьте на: красное, чёрное или число (0-36)."
    text += "\nПример: 'красное 10' или '15'"
    text += "\n\nКрасное: 1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36"
    text += "\nЧёрное: все остальные (кроме 0)"
    text += "\n\n" + message.from_user.first_name + ", делай ставку!"
    await message.answer(text)

# ========== БИТВА ЧИСЕЛ ==========
@dp.message(Command("battle"))
async def cmd_battle(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /battle")
        return
    opponent = message.reply_to_message.from_user
    chat_id = message.chat.id
    if opponent.id == message.from_user.id:
        await message.answer("Нельзя с собой!")
        return
    if chat_id in battle_scores:
        await message.answer("Уже идет битва! /cancel")
        return
    battle_scores[chat_id] = {
        "p1": message.from_user.id, "p1_name": message.from_user.first_name,
        "p2": opponent.id, "p2_name": opponent.first_name,
        "s1": 0, "s2": 0, "n1": None, "n2": None
    }
    text = "Битва чисел!\n" + message.from_user.first_name + " vs " + opponent.first_name
    text += "\n\nПишите число от 1 до 10."
    text += "\nЕсли числа разные — получаете свои очки."
    text += "\nЕсли одинаковые — оба получают 0!"
    text += "\n\nДо 50 очков. Кто первый наберёт — победил."
    text += "\n\n" + message.from_user.first_name + ", пиши число!"
    await message.answer(text)

# ========== СПАМ ==========
@dp.message(Command("boom"))
async def cmd_boom(message):
    if not message.reply_to_message:
        await message.answer("Ответь на кента: /boom"); return
    target = message.reply_to_message.from_user
    phrases = [target.first_name + ", тебя взорвали!", "БУМ!", "Ещё один!", "Держи!", "Не убежишь!",
               "Лови!", "Ещё!", "И ещё!", "Последний!", target.first_name + ", ты проиграл!"]
    await message.answer("Запускаю серию для " + target.first_name + "...")
    for phrase in phrases:
        await message.answer(phrase)
        await asyncio.sleep(1)
    await message.answer("Готово!")

# ========== ОДИН УНИВЕРСАЛЬНЫЙ ОБРАБОТЧИК ВСЕХ ТЕКСТОВЫХ СООБЩЕНИЙ ==========
@dp.message(lambda m: m.text and not m.text.startswith('/'))
async def handle_text(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    text = message.text.strip()

    # 1. КОВБОЙ
    if chat_id in games and games[chat_id].get("type") == "cowboy":
        if user_id in [games[chat_id]["p1"], games[chat_id]["p2"]]:
            game = games[chat_id]
            if text.lower() in ["bang", "огонь"]:
                shooter = message.from_user.first_name
                loser = game["p2_name"] if user_id == game["p1"] else game["p1_name"]
                if game["phase"] == "wait":
                    await message.answer(shooter + " выстрелил раньше времени и проиграл!\nПобедил: " + loser)
                elif game["phase"] == "fire":
                    await message.answer(shooter + " оказался быстрее и победил!")
                del games[chat_id]
        return

    # 2. УГАДАЙ СЛОВО
    if chat_id in games and games[chat_id].get("type") == "word":
        game = games[chat_id]
        if user_id not in [game["p1"], game["p2"]]:
            return
        if len(text) != 1 or not text.isalpha():
            return
        letter = text.lower()
        current_p = game["p1"] if game["turn"] == 1 else game["p2"]
        current_n = game["p1_name"] if game["turn"] == 1 else game["p2_name"]
        if user_id != current_p:
            await message.answer("Сейчас ход " + current_n + "!"); return
        if letter in game["guessed"]:
            await message.answer("Эта буква уже была!"); return
        game["guessed"].add(letter)
        display = " ".join(["_" if c not in game["guessed"] else c for c in game["word"]])
        wrong_list = ", ".join(sorted(game["wrong_letters"])) if game["wrong_letters"] else "нет"
        if letter in game["word"]:
            if "_" not in display:
                await message.answer("Слово: " + display + "\n\n" + current_n + " угадал слово '" + game["word"] + "' и победил!")
                del games[chat_id]
            else:
                next_n = game["p2_name"] if game["turn"] == 1 else game["p1_name"]
                text_resp = "Слово: " + display
                text_resp += "\n\nНеправильные буквы: " + wrong_list
                text_resp += "\n\nБуква '" + letter + "' есть! Ход переходит к " + next_n
                text_resp += "\n\nЖизни: " + str(game["lives1"]) + " | " + str(game["lives2"])
                text_resp += "\n\nПиши букву!"
                await message.answer(text_resp)
                game["turn"] = 2 if game["turn"] == 1 else 1
        else:
            game["wrong_letters"].add(letter)
            if game["turn"] == 1:
                game["lives1"] -= 1
            else:
                game["lives2"] -= 1
            if game["lives1"] <= 0 or game["lives2"] <= 0:
                loser = game["p1_name"] if game["lives1"] <= 0 else game["p2_name"]
                winner = game["p2_name"] if game["lives1"] <= 0 else game["p1_name"]
                text_resp = "Слово было: " + game["word"]
                text_resp += "\n\nНеправильные буквы: " + wrong_list
                text_resp += "\n\n" + loser + " потерял все жизни!\nПобедил: " + winner
                await message.answer(text_resp)
                del games[chat_id]
            else:
                next_n = game["p2_name"] if game["turn"] == 1 else game["p1_name"]
                text_resp = "Слово: " + display
                text_resp += "\n\nНеправильные буквы: " + wrong_list
                text_resp += "\n\nБуквы '" + letter + "' нет! Минус жизнь."
                text_resp += "\n\nЖизни: " + str(game["lives1"]) + " | " + str(game["lives2"])
                text_resp += "\n\nХод: " + next_n
                text_resp += "\n\nПиши букву!"
                await message.answer(text_resp)
                game["turn"] = 2 if game["turn"] == 1 else 1
        return

    # 3. КОСТИ
    if chat_id in games and games[chat_id].get("type") == "dice":
        game = games[chat_id]
        if user_id not in [game["p1"], game["p2"]]:
            return
        if text.lower() in ["кинуть", "бросить", "dice"]:
            roll = random.randint(1, 6)
            if user_id == game["p1"]:
                if game["d1"] is not None:
                    await message.answer("Ты уже бросал!"); return
                game["d1"] = roll
                await message.answer(game["p1_name"] + " выбросил: " + str(roll))
            else:
                if game["d2"] is not None:
                    await message.answer("Ты уже бросал!"); return
                game["d2"] = roll
                await message.answer(game["p2_name"] + " выбросил: " + str(roll))
            if game["d1"] is not None and game["d2"] is not None:
                if game["d1"] > game["d2"]:
                    res = game["p1_name"] + " (" + str(game["d1"]) + ") vs " + game["p2_name"] + " (" + str(game["d2"]) + ")\n\n" + game["p1_name"] + " победил!"
                elif game["d2"] > game["d1"]:
                    res = game["p1_name"] + " (" + str(game["d1"]) + ") vs " + game["p2_name"] + " (" + str(game["d2"]) + ")\n\n" + game["p2_name"] + " победил!"
                else:
                    res = game["p1_name"] + " (" + str(game["d1"]) + ") vs " + game["p2_name"] + " (" + str(game["d2"]) + ")\n\nНичья!"
                await message.answer(res)
                del games[chat_id]
        return

    # 4. ПРАВДА ИЛИ ДЕЙСТВИЕ
    if chat_id in games and games[chat_id].get("type") == "td":
        game = games[chat_id]
        if user_id not in [game["p1"], game["p2"]]:
            return
        current_p = game["p1"] if game["turn"] == 1 else game["p2"]
        current_n = game["p1_name"] if game["turn"] == 1 else game["p2_name"]
        if user_id != current_p:
            await message.answer("Сейчас ход " + current_n + "!"); return
        if text.lower() in ["правда", "действие"]:
            if text.lower() == "правда":
                task = random.choice(truths)
                await message.answer(current_n + " выбрал ПРАВДУ:\n\n" + task)
            else:
                task = random.choice(dares)
                await message.answer(current_n + " выбрал ДЕЙСТВИЕ:\n\n" + task)
            game["turn"] = 2 if game["turn"] == 1 else 1
            next_n = game["p1_name"] if game["turn"] == 1 else game["p2_name"]
            await message.answer("Следующий ход: " + next_n + ". Пиши 'правда' или 'действие'!")
        return

    # 5. АССОЦИАЦИИ
    if chat_id in games and games[chat_id].get("type") == "assoc":
        game = games[chat_id]
        if user_id not in [game["p1"], game["p2"]]:
            return
        if len(text.split()) != 1 or not text.isalpha():
            return
        if user_id == game["p1"]:
            if game["a1"] is not None:
                await message.answer("Ты уже писал!"); return
            game["a1"] = text
            await message.answer(game["p1_name"] + ": принял!")
        else:
            if game["a2"] is not None:
                await message.answer("Ты уже писал!"); return
            game["a2"] = text
            await message.answer(game["p2_name"] + ": принял!")
        if game["a1"] is not None and game["a2"] is not None:
            res = "Слово: " + game["word"] + "\n\n" + game["p1_name"] + ": " + game["a1"] + "\n" + game["p2_name"] + ": " + game["a2"] + "\n\nГолосуйте в чате, чья ассоциация круче!"
            await message.answer(res)
            del games[chat_id]
        return

    # 6. МАТЕМАТИКА
    if chat_id in games and games[chat_id].get("type") == "math":
        game = games[chat_id]
        if user_id not in [game["p1"], game["p2"]]:
            return
        try:
            answer = int(text.lstrip("-"))
            if answer == game["answer"]:
                await message.answer(message.from_user.first_name + " ответил правильно (" + str(answer) + ") и победил!")
                del games[chat_id]
            else:
                await message.answer(message.from_user.first_name + ": " + str(answer) + " - неправильно! Продолжаем.")
        except ValueError:
            pass
        return

    # 7. УГАДАЙ МЕЛОДИЮ
    if chat_id in games and games[chat_id].get("type") == "music":
        game = games[chat_id]
        if user_id not in [game["p1"], game["p2"]]:
            return
        guess = text.lower()
        if game["answer"] in guess or guess in game["answer"]:
            await message.answer(message.from_user.first_name + " угадал! Правильный ответ: '" + game["answer"] + "'\n" + message.from_user.first_name + " победил!")
            del games[chat_id]
        return

    # 8. УГАДАЙ ЧИСЛО (БЛИЖЕ и ПЕРВЫМ)
    if chat_id in games and games[chat_id].get("type") in ["guess", "first"]:
        game = games[chat_id]
        if user_id not in [game["p1"], game["p2"]]:
            return
        try:
            guess = int(text)
            if guess < 1 or guess > 100:
                return
        except ValueError:
            return
        if game["type"] == "guess":
            if user_id == game["p1"]:
                if game["g1"] is not None:
                    await message.answer("Ты уже писал!"); return
                game["g1"] = guess
                await message.answer(game["p1_name"] + ": " + str(guess) + ". Ждем " + game["p2_name"] + "...")
                if game["g2"] is None:
                    await message.answer(game["p2_name"] + ", твоя очередь!")
            elif user_id == game["p2"]:
                if game["g2"] is not None:
                    await message.answer("Ты уже писал!"); return
                game["g2"] = guess
                await message.answer(game["p2_name"] + ": " + str(guess) + ". Считаем...")
            if game["g1"] is not None and game["g2"] is not None:
                secret = game["secret"]
                d1 = abs(game["g1"] - secret)
                d2 = abs(game["g2"] - secret)
                if d1 < d2:
                    res = "Число: " + str(secret) + "\n" + game["p1_name"] + ": " + str(game["g1"]) + " (" + str(d1) + ")\n" + game["p2_name"] + ": " + str(game["g2"]) + " (" + str(d2) + ")\n\n" + game["p1_name"] + " победил!"
                elif d2 < d1:
                    res = "Число: " + str(secret) + "\n" + game["p1_name"] + ": " + str(game["g1"]) + " (" + str(d1) + ")\n" + game["p2_name"] + ": " + str(game["g2"]) + " (" + str(d2) + ")\n\n" + game["p2_name"] + " победил!"
                else:
                    res = "Число: " + str(secret) + "\n" + game["p1_name"] + ": " + str(game["g1"]) + " (" + str(d1) + ")\n" + game["p2_name"] + ": " + str(game["g2"]) + " (" + str(d2) + ")\n\nНичья!"
                await message.answer(res)
                del games[chat_id]
        elif game["type"] == "first":
            current_p = game["p1"] if game["turn"] == 1 else game["p2"]
            current_n = game["p1_name"] if game["turn"] == 1 else game["p2_name"]
            if user_id != current_p:
                await message.answer("Сейчас ход " + current_n + "!"); return
            if guess == game["secret"]:
                await message.answer(current_n + " угадал! Число было " + str(game["secret"]) + "!\n" + current_n + " победил!")
                del games[chat_id]
            else:
                hint = "больше" if guess < game["secret"] else "меньше"
                next_n = game["p2_name"] if game["turn"] == 1 else game["p1_name"]
                await message.answer(current_n + " назвал " + str(guess) + ". Не угадал! Нужно " + hint + ".\nХод " + next_n + ".")
                game["turn"] = 2 if game["turn"] == 1 else 1
        return

    # 9. КАЗИНО
    if chat_id in casino_balances:
        bal = casino_balances[chat_id]
        if user_id not in [bal["p1"], bal["p2"]]:
            return
        parts = text.lower().split()
        bet_type = None
        bet_amount = None
        if len(parts) == 2:
            color_part = parts[0]
            try:
                bet_amount = int(parts[1])
            except ValueError:
                await message.answer("Неправильный формат! Пример: 'красное 10' или '15'"); return
            if "красн" in color_part or "red" in color_part:
                bet_type = "красное"
            elif "чёрн" in color_part or "черн" in color_part or "black" in color_part:
                bet_type = "чёрное"
            else:
                await message.answer("Ставь на 'красное' или 'чёрное'! Или просто напиши число."); return
        elif len(parts) == 1:
            try:
                bet_amount = int(parts[0])
                bet_type = "number"
            except ValueError:
                return
        else:
            return
        current_balance = bal["b1"] if user_id == bal["p1"] else bal["b2"]
        if bet_amount < 1 or bet_amount > current_balance:
            await message.answer("Недостаточно монет! У тебя " + str(current_balance)); return
        result_num = random.randint(0, 36)
        is_red = result_num in red_numbers
        result_color = "красное" if is_red else ("чёрное" if result_num != 0 else "зелёное (0)")
        won = False
        multiplier = 0
        if bet_type == "красное" and is_red:
            won = True; multiplier = 2
        elif bet_type == "чёрное" and not is_red and result_num != 0:
            won = True; multiplier = 2
        elif bet_type == "number" and bet_amount == result_num:
            won = True; multiplier = 36
        if user_id == bal["p1"]:
            if won:
                bal["b1"] += bet_amount * (multiplier - 1)
            else:
                bal["b1"] -= bet_amount
            current_balance = bal["b1"]
        else:
            if won:
                bal["b2"] += bet_amount * (multiplier - 1)
            else:
                bal["b2"] -= bet_amount
            current_balance = bal["b2"]
        res = "Рулетка: " + str(result_num) + " (" + result_color + ")\n\n"
        res += message.from_user.first_name + ": ставка " + str(bet_amount) + " на " + bet_type + "\n"
        res += "Результат: " + ("+" + str(bet_amount * multiplier) if won else "-" + str(bet_amount)) + "\n"
        res += "Баланс: " + str(current_balance) + "\n\n"
        res += bal["p1_name"] + ": " + str(bal["b1"]) + " | " + bal["p2_name"] + ": " + str(bal["b2"])
        if bal["b1"] <= 0:
            res += "\n\n" + bal["p2_name"] + " победил! У " + bal["p1_name"] + " закончились монеты!"
            del casino_balances[chat_id]
        elif bal["b2"] <= 0:
            res += "\n\n" + bal["p1_name"] + " победил! У " + bal["p2_name"] + " закончились монеты!"
            del casino_balances[chat_id]
        else:
            next_player = bal["p2_name"] if user_id == bal["p1"] else bal["p1_name"]
            res += "\n\n" + next_player + ", делай ставку!"
        await message.answer(res)
        return

    # 10. БИТВА ЧИСЕЛ
    if chat_id in battle_scores:
        bs = battle_scores[chat_id]
        if user_id not in [bs["p1"], bs["p2"]]:
            return
        try:
            num = int(text)
            if num < 1 or num > 10:
                return
        except ValueError:
            return
        if user_id == bs["p1"]:
            if bs["n1"] is not None:
                await message.answer("Ты уже написал число! Ждём соперника."); return
            bs["n1"] = num
            await message.answer(bs["p1_name"] + ", твоё число принято! Ждём " + bs["p2_name"] + "...")
        else:
            if bs["n2"] is not None:
                await message.answer("Ты уже написал число! Ждём соперника."); return
            bs["n2"] = num
            await message.answer(bs["p2_name"] + ", твоё число принято! Ждём " + bs["p1_name"] + "...")
        if bs["n1"] is not None and bs["n2"] is not None:
            n1, n2 = bs["n1"], bs["n2"]
            if n1 == n2:
                points1, points2 = 0, 0
                reason = "Одинаковые числа! Оба получают 0."
            else:
                points1, points2 = n1, n2
                reason = "Разные числа! Каждый получает своё."
            bs["s1"] += points1
            bs["s2"] += points2
            res = bs["p1_name"] + ": " + str(n1) + " (+ " + str(points1) + ")\n"
            res += bs["p2_name"] + ": " + str(n2) + " (+ " + str(points2) + ")\n\n"
            res += reason + "\n\n"
            res += "Счёт: " + bs["p1_name"] + " " + str(bs["s1"]) + " | " + bs["p2_name"] + " " + str(bs["s2"]) + "\n\n"
            if bs["s1"] >= 50:
                res += bs["p1_name"] + " победил! Набрал 50 очков первым!"
                del battle_scores[chat_id]
            elif bs["s2"] >= 50:
                res += bs["p2_name"] + " победил! Набрал 50 очков первым!"
                del battle_scores[chat_id]
            else:
                res += "Пишите следующие числа!"
            bs["n1"] = None
            bs["n2"] = None
            await message.answer(res)
        return

# ========== ЗАПУСК ==========
async def main():
    global bot
    keep_alive()
    bot = Bot(token=API_TOKEN)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
