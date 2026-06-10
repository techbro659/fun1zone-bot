# 🟩 Telegram Wordle Bot

A fully functional Wordle game bot for Telegram, built with Python and `python-telegram-bot`.

---

## Features

- 🎮 Classic Wordle rules — 6 attempts, 5-letter words
- 🟩🟨⬜ Color-coded emoji feedback per guess
- ⌨️ Live keyboard state showing used letters
- 💡 One hint per game (reveals a letter position)
- 📊 Per-user win/loss/streak statistics
- 🔁 Unlimited replays with random words
- 🙅 Duplicate guess detection

---

## Setup

### 1. Create a Telegram Bot

1. Open Telegram and search for **@BotFather**
2. Send `/newbot` and follow the prompts
3. Copy the **API token** you receive

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set your token

```bash
export TELEGRAM_BOT_TOKEN=your_token_here
```

Or create a `.env` file and load it:

```bash
echo "TELEGRAM_BOT_TOKEN=your_token_here" > .env
```

Then in Python (optional, if you add `python-dotenv`):
```python
from dotenv import load_dotenv
load_dotenv()
```

### 4. Run the bot

```bash
python bot.py
```

---

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/play` | Start a new game |
| `/guess <word>` | Make a guess |
| `/hint` | Reveal one letter (once per game) |
| `/giveup` | Reveal the answer |
| `/stats` | Your win/loss record |
| `/help` | Show instructions |

> You can also just **type your 5-letter guess directly** — no `/guess` needed!

---

## How it works

- Each user gets their own isolated game state via `context.user_data`
- State is in-memory (resets on bot restart); for persistence, swap in a database
- Words are randomly drawn from a built-in list of 100 common 5-letter words

---

## Extending the bot

- **Larger word list** — Replace `WORD_LIST` in `bot.py` with a full dictionary file
- **Persistent storage** — Use `PicklePersistence` or a DB (SQLite/Postgres) to save stats across restarts
- **Daily word** — Set a fixed word per calendar day using `datetime.date.today().toordinal() % len(WORD_LIST)`
- **Inline mode** — Add inline query handlers to play in group chats
