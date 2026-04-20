import asyncio
import os
from datetime import datetime

import discord
import yfinance as yf
from discord.ext import commands, tasks
from dotenv import load_dotenv

from config import (
    get_drop_threshold,
    set_drop_threshold,
    get_indexes,
    add_index,
    remove_index,
    load_config,
    get_index_threshold,
    set_index_threshold,
)

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
DISCORD_CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID", "0"))
CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "30"))

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

last_checked_ath = {}  # Dictionary to track ATH per index
last_notified_at = {}  # Dictionary to track last notification time per index


def format_number(value: float, decimals: int = 2) -> str:
    """Format a number with space as thousands separator."""
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", " ")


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
        f"Current Price: {format_number(current)}\n"
        f"Last ATH: {format_number(ath)}\n"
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

    indexes = get_indexes()
    timestamp = datetime.utcnow()

    for symbol in indexes:
        # Get the threshold for this specific index
        drop_threshold = get_index_threshold(symbol)
        
        # Skip notification if threshold is 0 (disabled)
        if drop_threshold == 0:
            print(f"Skipped {symbol} - notifications disabled (threshold: 0)")
            continue
        
        try:
            current_price, ath_price, price_time = await asyncio.to_thread(fetch_index_data, symbol)
        except Exception as error:
            await channel.send(f"⚠️ Failed to fetch data for {symbol}: {error}")
            continue

        drop_pct = (ath_price - current_price) / ath_price * 100
        should_alert = drop_pct >= drop_threshold

        if should_alert:
            is_new_ath = symbol not in last_checked_ath or ath_price > last_checked_ath.get(symbol, 0)
            if symbol not in last_notified_at or is_new_ath:
                await channel.send(format_alert(symbol, current_price, ath_price, drop_pct, timestamp))
                last_notified_at[symbol] = timestamp

        last_checked_ath[symbol] = ath_price
        print(f"Checked {symbol} at {timestamp:%Y-%m-%d %H:%M UTC}: price={current_price:.2f}, ATH={ath_price:.2f}, drop={drop_pct:.2f}%")


@bot.command(name="status")
async def status(ctx):
    indexes = get_indexes()
    
    if not indexes:
        await ctx.send("⚠️ No indexes configured to monitor.")
        return
    
    status_messages = ["📊 **Current Status**\n"]
    index_num = 1
    
    for symbol in indexes:
        threshold = get_index_threshold(symbol)
        threshold_str = "📵 Disabled" if threshold == 0 else f"{threshold}%"
        
        try:
            current_price, ath_price, price_time = await asyncio.to_thread(fetch_index_data, symbol)
            drop_pct = (ath_price - current_price) / ath_price * 100
            status_messages.append(
                f"{index_num}. **{symbol}** (Threshold: {threshold_str})\n"
                f"   └─ Current: {format_number(current_price)} | ATH: {format_number(ath_price)} | Drop: {drop_pct:.2f}%\n"
            )
        except Exception as error:
            status_messages.append(f"{index_num}. **{symbol}** (Threshold: {threshold_str}) — ⚠️ Error: {error}\n")
        
        index_num += 1
    
    await ctx.send("\n".join(status_messages))


@bot.command(name="setthreshold")
async def set_threshold(ctx, threshold: float):
    """Set the drop percentage threshold for all indexes."""
    if threshold < 0 or threshold > 100:
        await ctx.send("❌ Threshold must be between 0 and 100.")
        return
    
    set_drop_threshold(threshold)
    status_text = "disabled" if threshold == 0 else f"set to {threshold}%"
    await ctx.send(f"✅ Drop threshold {status_text} for all indexes")


@bot.command(name="setindexthreshold")
async def set_index_threshold_cmd(ctx, symbol: str, threshold: float):
    """Set the drop percentage threshold for a specific index. Use 0 to disable notifications."""
    if threshold < 0 or threshold > 100:
        await ctx.send("❌ Threshold must be between 0 and 100.")
        return
    
    if set_index_threshold(symbol, threshold):
        status_text = "disabled" if threshold == 0 else f"set to {threshold}%"
        await ctx.send(f"✅ Alert threshold for {symbol} {status_text}")
    else:
        await ctx.send(f"❌ {symbol} not found in monitoring list.")


@bot.command(name="addindex")
async def add_index_cmd(ctx, symbol: str, threshold: float = 5.0):
    """Add a new index to monitor (default threshold: 5%)."""
    if threshold < 0 or threshold > 100:
        await ctx.send("❌ Threshold must be between 0 and 100.")
        return
    
    # Validate the symbol by trying to fetch data
    try:
        await asyncio.to_thread(fetch_index_data, symbol)
    except Exception as error:
        await ctx.send(f"❌ Invalid index symbol: {error}")
        return
    
    if add_index(symbol, threshold):
        threshold_text = "disabled" if threshold == 0 else f"{threshold}%"
        await ctx.send(f"✅ Added {symbol} to monitoring list (threshold: {threshold_text})")
    else:
        await ctx.send(f"⚠️ {symbol} is already being monitored.")


@bot.command(name="removeindex")
async def remove_index_cmd(ctx, symbol: str):
    """Remove an index from monitoring."""
    if remove_index(symbol):
        await ctx.send(f"✅ Removed {symbol} from monitoring list.")
    else:
        await ctx.send(f"⚠️ {symbol} was not found in the monitoring list.")


@bot.command(name="listindexes")
async def list_indexes_cmd(ctx):
    """List all currently monitored indexes and their thresholds."""
    indexes = get_indexes()
    if not indexes:
        await ctx.send("⚠️ No indexes are currently being monitored.")
        return
    
    index_list = []
    for idx in indexes:
        threshold = get_index_threshold(idx)
        if threshold == 0:
            index_list.append(f"  • {idx} — 📵 Disabled")
        else:
            index_list.append(f"  • {idx} — {threshold}%")
    
    indexes_str = "\n".join(index_list)
    await ctx.send(f"📋 **Monitored Indexes**\n{indexes_str}")


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        raise RuntimeError("DISCORD_TOKEN environment variable is required.")
    if DISCORD_CHANNEL_ID == 0:
        raise RuntimeError("DISCORD_CHANNEL_ID environment variable is required and must be a valid channel ID.")
    bot.run(DISCORD_TOKEN)
