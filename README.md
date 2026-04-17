# Discord Index Alert Bot

A Python Discord bot that checks an index price and notifies a channel when the price drops at least 5% from the last all-time high (ATH).

## Setup

1. Create a Python virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set your values:

   ```powershell
   copy .env.example .env
   ```

4. Add your Discord bot token and numeric channel ID to `.env`.

## Run

```powershell
python main.py
```

## Commands

- `!status` — returns current price, ATH, and percent drop from the ATH.

## Configuration

- `INDEX_SYMBOL` — index ticker to track (for example `^GSPC` or `^IXIC`).
- `CHECK_INTERVAL_MINUTES` — how often the bot checks the index.
- `DROP_PERCENT_THRESHOLD` — percent drop from ATH to trigger an alert.
