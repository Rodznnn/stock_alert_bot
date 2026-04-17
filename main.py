import asyncio
import os
from datetime import datetime

import discord
import yfinance as yf
from discord.ext import commands, tasks
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
DISCORD_CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID", "0"))
INDEX_SYMBOL = os.getenv("INDEX_SYMBOL", "^GSPC")
CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "30"))
DROP_PERCENT_THRESHOLD = float(os.getenv("DROP_PERCENT_THRESHOLD", "5"))

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

last_checked_ath = None
last_notified_at = None


def fetch_index_data(symbol: str):
    ticker = yf.Ticker(symbol)
    history = ticker.history(period="max", interval="1d")
    if history.empty:
        raise ValueError(f"No price history found for symbol: {symbol}")
    close_prices = history["Close"].dropna()
    ath = close_prices.max()
    latest_price = close_prices.iloc[-1]
    latest_time = history.index[-1].to_pydatetime()
    return latest_price, ath, latest_time


def format_alert(symbol: str, current: float, ath: float, drop_pct: float, timestamp: datetime):
    return (
        f"📉 Index Alert for {symbol}\n"
        f"Current Price: {current:.2f}\n"
        f"Last ATH: {ath:.2f}\n"
        f"Drop from ATH: {drop_pct:.2f}%\n"
        f"Checked at: {timestamp:%Y-%m-%d %H:%M UTC}"
    )


@bot.event
async def on_ready():
    print(f"Bot is ready as {bot.user}")
    if not check_price_drop.is_running():
        check_price_drop.start()


@tasks.loop(minutes=CHECK_INTERVAL_MINUTES)
async def check_price_drop():
    global last_checked_ath, last_notified_at

    channel = bot.get_channel(DISCORD_CHANNEL_ID)
    if channel is None:
        print(f"Unable to find channel ID {DISCORD_CHANNEL_ID}. Check DISCORD_CHANNEL_ID.")
        return

    try:
        current_price, ath_price, price_time = await asyncio.to_thread(fetch_index_data, INDEX_SYMBOL)
    except Exception as error:
        await channel.send(f"⚠️ Failed to fetch index data: {error}")
        return

    drop_pct = (ath_price - current_price) / ath_price * 100
    should_alert = drop_pct >= DROP_PERCENT_THRESHOLD
    timestamp = datetime.utcnow()

    if should_alert:
        is_new_ath = last_checked_ath is None or ath_price > last_checked_ath
        if last_notified_at is None or is_new_ath or drop_pct != (ath_price - current_price) / ath_price * 100:
            await channel.send(format_alert(INDEX_SYMBOL, current_price, ath_price, drop_pct, timestamp))
            last_notified_at = timestamp

    last_checked_ath = ath_price
    print(f"Checked {INDEX_SYMBOL} at {timestamp:%Y-%m-%d %H:%M UTC}: price={current_price:.2f}, ATH={ath_price:.2f}, drop={drop_pct:.2f}%")


@bot.command(name="status")
async def status(ctx):
    try:
        current_price, ath_price, price_time = await asyncio.to_thread(fetch_index_data, INDEX_SYMBOL)
    except Exception as error:
        await ctx.send(f"⚠️ Could not fetch status: {error}")
        return

    drop_pct = (ath_price - current_price) / ath_price * 100
    await ctx.send(
        f"📊 {INDEX_SYMBOL} status\n"
        f"Current Price: {current_price:.2f}\n"
        f"Last ATH: {ath_price:.2f}\n"
        f"Drop from ATH: {drop_pct:.2f}%"
    )


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        raise RuntimeError("DISCORD_TOKEN environment variable is required.")
    if DISCORD_CHANNEL_ID == 0:
        raise RuntimeError("DISCORD_CHANNEL_ID environment variable is required and must be a valid channel ID.")
    bot.run(DISCORD_TOKEN)
