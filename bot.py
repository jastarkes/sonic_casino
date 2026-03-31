import logging
import os
from dotenv import load_dotenv
load_dotenv()

from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from db import init_db, get_team, register_team, set_bet, update_balance, get_all_teams, reset_round_bets, set_balance
from game import get_current_round, set_current_round, get_round_answer, set_round_answer
from checker import check_answer

logging.basicConfig(level=logging.INFO)

ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))


async def handle_registration(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    team_name = update.message.text.strip()
    chat_id = update.effective_chat.id
    team = get_team(chat_id)
    if team:
        await update.message.reply_text(f"Команда «{team['name']}» уже зарегистрирована. Баланс: {team['balance']}")
        return
    register_team(chat_id, team_name)
    await update.message.reply_text(f"✅ Команда «{team_name}» зарегистрирована! Начальный баланс: 500")


async def cmd_bet(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    team = get_team(chat_id)
    if not team:
        await update.message.reply_text("Сначала зарегистрируйтесь: напишите название своей команды.")
        return
    if len(ctx.args) < 1:
        await update.message.reply_text("Формат: /bet <ставка>")
        return
    try:
        bet_amount = int(ctx.args[0])
    except ValueError:
        await update.message.reply_text("Ставка должна быть числом.")
        return
    if bet_amount <= 0 or bet_amount > team["balance"]:
        await update.message.reply_text(f"Некорректная ставка. Ваш баланс: {team['balance']}")
        return
    set_bet(chat_id, bet_amount)
    await update.message.reply_text(f"💰 Ставка {bet_amount} принята! Теперь: /answer <исполнитель> - <песня>")


async def cmd_answer(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    team = get_team(chat_id)
    if not team:
        await update.message.reply_text("Сначала зарегистрируйтесь.")
        return
    if team["bet"] is None:
        await update.message.reply_text("Сначала сделайте ставку: /bet <название> <сумма>")
        return

    answer_text = " ".join(ctx.args)
    correct_answer = get_round_answer(get_current_round())
    if not correct_answer:
        await update.message.reply_text("Ведущий ещё не установил правильный ответ для этого раунда.")
        return

    result = await check_answer(answer_text, correct_answer)
    bet = team["bet"]

    if result == "win":
        update_balance(chat_id, bet, answer_text, result)
    elif result == "partial":
        update_balance(chat_id, 0, answer_text, result)
    else:
        update_balance(chat_id, -bet, answer_text, result)

    await update.message.reply_text("✅ Ответ принят!")


async def cmd_setbalance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if len(ctx.args) < 2:
        await update.message.reply_text("Формат: /setbalance <название_команды> <баланс>")
        return
    team_name = " ".join(ctx.args[:-1])
    try:
        amount = int(ctx.args[-1])
    except ValueError:
        await update.message.reply_text("Баланс должен быть числом.")
        return
    if set_balance(team_name, amount):
        await update.message.reply_text(f"✅ Баланс команды «{team_name}» установлен: {amount}")
    else:
        await update.message.reply_text(f"Команда «{team_name}» не найдена.")


async def cmd_set_answer(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    answer = " ".join(ctx.args)
    round_num = get_current_round()
    set_round_answer(round_num, answer)
    await update.message.reply_text(f"✅ Ответ для раунда {round_num}: «{answer}»")


async def cmd_next_round(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    reset_round_bets()
    new_round = get_current_round() + 1
    set_current_round(new_round)
    await update.message.reply_text(f"▶️ Раунд {new_round} начался!")


async def cmd_scores(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    teams = get_all_teams()
    if not teams:
        await update.message.reply_text("Нет зарегистрированных команд.")
        return
    lines = [f"📊 Раунд {get_current_round()} — Счёт:"]
    for t in teams:
        last = t["last_answer"] or "—"
        mark = {"win": "✅", "partial": "🔶", "lose": "❌"}.get(t["last_correct"], "❓")
        lines.append(f"{mark} {t['name']}: {t['balance']} | Ответ: {last}")
    await update.message.reply_text("\n".join(lines))


async def main():
    init_db()
    token = os.getenv("BOT_TOKEN")
    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("bet", cmd_bet))
    app.add_handler(CommandHandler("answer", cmd_answer))
    app.add_handler(CommandHandler("setbalance", cmd_setbalance))
    app.add_handler(CommandHandler("setanswer", cmd_set_answer))
    app.add_handler(CommandHandler("nextround", cmd_next_round))
    app.add_handler(CommandHandler("scores", cmd_scores))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_registration))

    async with app:
        await app.start()
        await app.updater.start_polling()
        await asyncio.sleep(float("inf"))


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
