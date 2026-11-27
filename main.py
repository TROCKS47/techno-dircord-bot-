
import os
import asyncio
import urllib.request
import discord
import imageio_ffmpeg
from discord.ext import commands

print("DISCORD.PY VERSION:", discord.__version__)

try:
    import davey
    print("DAVEY IST INSTALLIERT")
except ImportError:
    print("DAVEY FEHLT!")
    
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

RADIO_URL = "https://www.radioguide.fm/listen/deutschland/mabu-beatz-radio-techno.m3u"

def get_stream_url():
    request = urllib.request.Request(
        RADIO_URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        content = response.read().decode("utf-8", errors="ignore")

    for line in content.splitlines():
        line = line.strip()
        if line.startswith("http://") or line.startswith("https://"):
            return line

    raise Exception("Kein Audiostream in der Radio-Playlist gefunden.")

@bot.event
async def on_ready():
    print(f"Techno-DJ online: {bot.user}")

@bot.command()
async def join(ctx):
    if ctx.author.voice is None:
        await ctx.send("Du musst zuerst im Sprachkanal sein!")
        return

    if ctx.voice_client is None:
        await ctx.author.voice.channel.connect()

    await ctx.send("Bin im Sprachkanal! 🎧")

@bot.command()
async def play(ctx):
    if ctx.author.voice is None:
        await ctx.send("Du musst zuerst im Sprachkanal sein!")
        return

    try:
        voice = ctx.voice_client
        if voice is None:
            voice = await ctx.author.voice.channel.connect()

        await ctx.send("🎧 Verbinde mit dem Techno-Radiosender ...")

        stream = await asyncio.to_thread(get_stream_url)

        if voice.is_playing():
            voice.stop()

        audio = discord.FFmpegPCMAudio(
            stream,
            executable=imageio_ffmpeg.get_ffmpeg_exe(),
            before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            options="-vn"
        )

        voice.play(audio)
        await ctx.send("🔥 Techno-Radio läuft!")

    except Exception as e:
        await ctx.send(f"Fehler beim Abspielen: {e}")

@bot.command()
async def stop(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        await ctx.send("Musik gestoppt!")

@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect()
        await ctx.send("DJ ist raus!")

bot.run(os.environ["DISCORD_TOKEN"])
