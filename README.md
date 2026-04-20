# Discord Index Alert Bot

A Python Discord bot that monitors index prices and notifies a channel when prices drop from their all-time high (ATH). Supports multiple indexes with configurable alert thresholds per index.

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

- `!status` — Show current price, ATH, and percent drop for all monitored indexes with their individual thresholds
- `!setthreshold <percentage>` — Set the drop percentage threshold for all indexes (e.g., `!setthreshold 3`)
- `!setindexthreshold <symbol> <percentage>` — Set threshold for a specific index (e.g., `!setindexthreshold ^IXIC 2`). Use `0` to disable notifications for that index
- `!addindex <symbol> [threshold]` — Add a new index to monitor (e.g., `!addindex ^IXIC 3`, default threshold: 5%)
- `!removeindex <symbol>` — Remove an index from monitoring
- `!listindexes` — Display all monitored indexes and their individual thresholds

## Configuration

Settings are stored in `bot_config.json` and can be modified via Discord commands:

- **Monitored Indexes** — List of index symbols to track with per-index thresholds
- **Per-Index Thresholds** — Each index can have its own drop percentage threshold (0 = disabled)

You can also manually edit `.env` for:
- `DISCORD_TOKEN` — Your Discord bot token from https://discord.com/developers/applications
- `DISCORD_CHANNEL_ID` — Numeric channel ID where alerts will be posted
- `CHECK_INTERVAL_MINUTES` — How often the bot checks indexes (default: 30 minutes)

## Example Usage

1. Add S&P 500 with 5% alert threshold:
   ```
   !addindex ^GSPC 5
   ```

2. Add NASDAQ with 3% alert threshold:
   ```
   !addindex ^IXIC 3
   ```

3. Disable notifications for an index:
   ```
   !setindexthreshold ^GSPC 0
   ```

4. Re-enable with 7% threshold:
   ```
   !setindexthreshold ^GSPC 7
   ```

5. View all indexes and thresholds:
   ```
   !listindexes
   ```

## Example Index Symbols

- `^GSPC` — S&P 500
- `^IXIC` — NASDAQ Composite
- `^DJI` — Dow Jones Industrial Average
- `IS3R.DE` — iShares MSCI World ETF
