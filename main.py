
import os
import asyncio
import discord
import yt_dlp
import imageio_ffmpeg
from discord.ext import commands

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

YDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "default_search": "scsearch",
    "quiet": True
}

FFMPEG_OPTIONS = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn"
}

@bot.event
async def on_ready():
    print(f"Musikbot ist online: {bot.user}")

@bot.command()
async def join(ctx):
    if ctx.author.voice is None:
        await ctx.send("Du musst zuerst in einem Sprachkanal sein!")
        return

    channel = ctx.author.voice.channel

    if ctx.voice_client is None:
        await channel.connect()
    else:
        await ctx.voice_client.move_to(channel)

    await ctx.send("Bin im Sprachkanal! 🎧")

@bot.command()
async def play(ctx, *, suche):
    if ctx.author.voice is None:
        await ctx.send("Du musst zuerst in einem Sprachkanal sein!")
        return

    try:
        voice = ctx.voice_client
        if voice is None:
            voice = await ctx.author.voice.channel.connect()

        await ctx.send("🔎 Ich suche deine Musik ...")

        info = await asyncio.to_thread(
            lambda: yt_dlp.YoutubeDL(YDL_OPTIONS).extract_info(
                suche, download=False
            )
        )

        if "entries" in info:
            info = next(iter(info["entries"]), None)

        if not info:
            await ctx.send("Leider nichts gefunden.")
            return

        if voice.is_playing():
            voice.stop()

        audio = discord.FFmpegPCMAudio(
            info["url"],
            executable=imageio_ffmpeg.get_ffmpeg_exe(),
            **FFMPEG_OPTIONS
        )

        voice.play(audio)
        await ctx.send(f"🎶 Jetzt läuft: **{info['title']}**")

    except Exception as e:
        await ctx.send(f"Fehler beim Abspielen: {e}")

@bot.command()
async def stop(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        await ctx.send("⏹️ Musik gestoppt!")

@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
        await ctx.send("Bin wieder draußen!")

bot.run(os.environ["DISCORD_TOKEN"])
