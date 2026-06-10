"""
Telegram Wordle Bot
-------------------
A fully functional Wordle game playable via Telegram.
Each user gets their own game session with a random 5-letter word.

Commands:
  /start   - Welcome message
  /play    - Start a new game
  /guess   - Guess a word (or just send the word)
  /hint    - Reveal one letter position
  /giveup  - Reveal the answer and end the game
  /stats   - Show your win/loss statistics
  /help    - Show instructions
"""

import logging
import random
import json
import os
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ── Word list ─────────────────────────────────────────────────────────────────
# 100 common 5-letter English words used as answers
WORD_LIST = [
    "apple", "crane", "flame", "grape", "house", "plant", "smile", "stone",
    "brave", "chess", "drive", "earth", "fairy", "globe", "heart", "irony",
    "joker", "knife", "lemon", "mango", "night", "ocean", "piano", "queen",
    "river", "shark", "tiger", "uncle", "viper", "whale", "xenon", "yacht",
    "zebra", "abbey", "blaze", "chunk", "derby", "eagle", "flair", "gnome",
    "hedge", "inlet", "jumbo", "karma", "lathe", "maple", "noble", "ozone",
    "pilot", "quota", "racer", "scout", "talon", "umbra", "valor", "wrist",
    "yearn", "zonal", "abyss", "bloom", "crest", "dwarf", "ebony", "feast",
    "groan", "hatch", "ivory", "jewel", "kneel", "lance", "mirth", "nerve",
    "optic", "prism", "quail", "rainy", "stump", "thorn", "ultra", "vivid",
    "waltz", "xerox", "yield", "zilch", "adapt", "boxer", "civic", "depot",
    "elect", "flint", "glyph", "humid", "ideal", "joist", "knack", "lyric",
    "mimic", "notch", "onset", "perch", "quirk", "repay", "shelf", "tithe",
]

# ── Emoji helpers ─────────────────────────────────────────────────────────────
GREEN  = "🟩"
YELLOW = "🟨"
GRAY   = "⬜"
MAX_GUESSES = 6

def evaluate_guess(secret: str, guess: str) -> list[str]:
    """Return a list of 5 emoji squares for the guess."""
    result = [GRAY] * 5
    secret_chars = list(secret)
    guess_chars  = list(guess)

    # First pass: greens
    for i in range(5):
        if guess_chars[i] == secret_chars[i]:
            result[i] = GREEN
            secret_chars[i] = None
            guess_chars[i]  = None

    # Second pass: yellows
    for i in range(5):
        if guess_chars[i] is None:
            continue
        if guess_chars[i] in secret_chars:
            result[i] = YELLOW
            secret_chars[secret_chars.index(guess_chars[i])] = None

    return result


def render_board(guesses: list[tuple[str, list[str]]]) -> str:
    """Render all past guesses as a nice board string."""
    lines = []
    for word, tiles in guesses:
        row = " ".join(tiles)
        lines.append(f"{row}   {word.upper()}")
    return "\n".join(lines) if lines else "_(no guesses yet)_"


def keyboard_state(guesses: list[tuple[str, list[str]]]) -> str:
    """Show which letters are green/yellow/gray."""
    letter_state: dict[str, str] = {}
    for word, tiles in guesses:
        for ch, tile in zip(word, tiles):
            prev = letter_state.get(ch)
            if tile == GREEN:
                letter_state[ch] = GREEN
            elif tile == YELLOW and prev != GREEN:
                letter_state[ch] = YELLOW
            elif prev is None:
                letter_state[ch] = GRAY

    rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
    lines = []
    for row in rows:
        parts = []
        for ch in row:
            emoji = letter_state.get(ch, "⬛")
            parts.append(f"{emoji}{ch.upper()}")
        lines.append(" ".join(parts))
    return "\n".join(lines)


# ── Game state helpers ────────────────────────────────────────────────────────
def get_game(context: ContextTypes.DEFAULT_TYPE) -> dict | None:
    return context.user_data.get("game")

def new_game(context: ContextTypes.DEFAULT_TYPE) -> dict:
    game = {
        "secret": random.choice(WORD_LIST),
        "guesses": [],          # list of (word, tiles)
        "won": False,
        "over": False,
        "hint_used": False,
    }
    context.user_data["game"] = game
    return game

def get_stats(context: ContextTypes.DEFAULT_TYPE) -> dict:
    if "stats" not in context.user_data:
        context.user_data["stats"] = {"wins": 0, "losses": 0, "streak": 0}
    return context.user_data["stats"]

def record_result(context: ContextTypes.DEFAULT_TYPE, won: bool):
    stats = get_stats(context)
    if won:
        stats["wins"] += 1
        stats["streak"] += 1
    else:
        stats["losses"] += 1
        stats["streak"] = 0


# ── Command handlers ──────────────────────────────────────────────────────────
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *Welcome to Wordle Bot!*\n\n"
        "Guess the hidden 5-letter word in 6 tries.\n\n"
        "🟩 = correct letter & position\n"
        "🟨 = correct letter, wrong position\n"
        "⬜ = letter not in word\n\n"
        "Type /play to start a new game, or /help for instructions.",
        parse_mode="Markdown",
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 *How to play*\n\n"
        "1. Use /play to start a new game.\n"
        "2. Send any 5-letter word as your guess.\n"
        "3. You have *6 attempts* to find the secret word.\n\n"
        "*Commands*\n"
        "/play — start a new game\n"
        "/guess <word> — make a guess\n"
        "/hint — reveal one correct letter\n"
        "/giveup — reveal the answer\n"
        "/stats — your win/loss record\n"
        "/help — this message",
        parse_mode="Markdown",
    )


async def cmd_play(update: Update, context: ContextTypes.DEFAULT_TYPE):
    game = new_game(context)
    await update.message.reply_text(
        "🎮 *New game started!*\n\n"
        f"Guess the secret 5-letter word. You have {MAX_GUESSES} attempts.\n"
        "Just type your guess (or use /guess <word>).",
        parse_mode="Markdown",
    )


async def process_guess(update: Update, context: ContextTypes.DEFAULT_TYPE, word: str):
    game = get_game(context)

    if game is None or game["over"]:
        await update.message.reply_text("No active game! Type /play to start one.")
        return

    word = word.lower().strip()

    if len(word) != 5:
        await update.message.reply_text("❌ Please enter exactly 5 letters.")
        return

    if not word.isalpha():
        await update.message.reply_text("❌ Only letters please.")
        return

    # Check for duplicate guess
    past_words = [g[0] for g in game["guesses"]]
    if word in past_words:
        await update.message.reply_text(f"⚠️ You already guessed *{word.upper()}*!", parse_mode="Markdown")
        return

    tiles = evaluate_guess(game["secret"], word)
    game["guesses"].append((word, tiles))

    board = render_board(game["guesses"])
    keys  = keyboard_state(game["guesses"])
    attempt_num = len(game["guesses"])

    if word == game["secret"]:
        game["won"] = True
        game["over"] = True
        record_result(context, True)
        await update.message.reply_text(
            f"{board}\n\n"
            f"🎉 *Brilliant!* You got it in {attempt_num}/6!\n"
            f"The word was *{game['secret'].upper()}*.\n\n"
            "Type /play to play again.",
            parse_mode="Markdown",
        )
    elif attempt_num >= MAX_GUESSES:
        game["over"] = True
        record_result(context, False)
        await update.message.reply_text(
            f"{board}\n\n"
            f"😔 *Game over!* You used all {MAX_GUESSES} guesses.\n"
            f"The word was *{game['secret'].upper()}*.\n\n"
            "Type /play to try again.",
            parse_mode="Markdown",
        )
    else:
        remaining = MAX_GUESSES - attempt_num
        await update.message.reply_text(
            f"{board}\n\n"
            f"*Keyboard:*\n{keys}\n\n"
            f"_{remaining} guess{'es' if remaining != 1 else ''} remaining._",
            parse_mode="Markdown",
        )


async def cmd_guess(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /guess <word>  e.g. /guess crane")
        return
    await process_guess(update, context, context.args[0])


async def cmd_hint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    game = get_game(context)
    if game is None or game["over"]:
        await update.message.reply_text("No active game! Type /play to start one.")
        return
    if game["hint_used"]:
        await update.message.reply_text("🙅 You can only use one hint per game.")
        return

    secret = game["secret"]
    # Reveal a position not yet correctly guessed
    correct_positions = set()
    for word, tiles in game["guesses"]:
        for i, tile in enumerate(tiles):
            if tile == GREEN:
                correct_positions.add(i)

    unknown = [i for i in range(5) if i not in correct_positions]
    if not unknown:
        await update.message.reply_text("✨ You've already found all letters!")
        return

    pos = random.choice(unknown)
    game["hint_used"] = True
    await update.message.reply_text(
        f"💡 *Hint:* Position {pos + 1} is the letter *{secret[pos].upper()}*",
        parse_mode="Markdown",
    )


async def cmd_giveup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    game = get_game(context)
    if game is None or game["over"]:
        await update.message.reply_text("No active game! Type /play to start one.")
        return
    game["over"] = True
    record_result(context, False)
    await update.message.reply_text(
        f"🏳️ You gave up! The word was *{game['secret'].upper()}*.\n\n"
        "Type /play to try again.",
        parse_mode="Markdown",
    )


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = get_stats(context)
    total = stats["wins"] + stats["losses"]
    pct = round(stats["wins"] / total * 100) if total else 0
    await update.message.reply_text(
        f"📊 *Your Stats*\n\n"
        f"🏆 Wins:   {stats['wins']}\n"
        f"💀 Losses: {stats['losses']}\n"
        f"📈 Win %:  {pct}%\n"
        f"🔥 Streak: {stats['streak']}",
        parse_mode="Markdown",
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Treat any plain text message as a guess if a game is active."""
    text = update.message.text.strip()
    game = get_game(context)
    if game and not game["over"] and len(text) == 5 and text.isalpha():
        await process_guess(update, context, text)
    else:
        await update.message.reply_text(
            "Type /play to start a game, or /help for instructions."
        )


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN environment variable is not set.\n"
            "Set it with: export TELEGRAM_BOT_TOKEN=your_token_here"
        )

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start",  cmd_start))
    app.add_handler(CommandHandler("help",   cmd_help))
    app.add_handler(CommandHandler("play",   cmd_play))
    app.add_handler(CommandHandler("guess",  cmd_guess))
    app.add_handler(CommandHandler("hint",   cmd_hint))
    app.add_handler(CommandHandler("giveup", cmd_giveup))
    app.add_handler(CommandHandler("stats",  cmd_stats))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
