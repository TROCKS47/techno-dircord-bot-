
import os
import asyncio
import urllib.request
import traceback
import discord
import imageio_ffmpeg
from discord.ext import commands

print("DISCORD.PY VERSION:", discord.__version__)

try:
    import davey
    print("DAVEY IST INSTALLIERT")
except ImportError:
    print("DAVEY FEHLT!")

print("OPUS IN PYTHON GELADEN:", discord.opus.is_loaded())

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

RADIO_URL = "https://www.radioguide.fm/listen/deutschland/mabu-beatz-radio-techno.m3u"

FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()


def get_stream_url():
    request = urllib.request.Request(
        RADIO_URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        content = response.read().decode("utf-8", errors="ignore")

    for line in content.splitlines():
        line = line.strip()
        if line.startswith(("http://", "https://")):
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

    try:
        channel = ctx.author.voice.channel
        voice = ctx.voice_client

        if voice is not None:
            await voice.disconnect(force=True)

        print(f"Verbinde mit Sprachkanal: {channel.name}")

        voice = await channel.connect(
            timeout=30,
            reconnect=True
        )

        await asyncio.sleep(2)

        print("JOIN-STATUS:", voice.is_connected())

        if voice.is_connected():
            await ctx.send("Bin wirklich im Sprachkanal! 🎧")
        else:
            await ctx.send("Sprachverbindung wurde wieder getrennt.")

    except Exception as e:
        print("JOIN-FEHLER:", repr(e))
        traceback.print_exc()
        await ctx.send(f"Join fehlgeschlagen: {type(e).__name__}: {e}")


@bot.command()
async def play(ctx):
    if ctx.author.voice is None:
        await ctx.send("Du musst zuerst im Sprachkanal sein!")
        return

    try:
        voice = ctx.voice_client

        if voice is None or not voice.is_connected():
            voice = await ctx.author.voice.channel.connect(
                timeout=30,
                reconnect=True
            )

        await ctx.send("🎧 Verbinde mit dem Techno-Radiosender ...")

        stream = await asyncio.to_thread(get_stream_url)

        print("GEFUNDENER STREAM:", stream)

        if voice.is_playing():
            voice.stop()

        audio = discord.FFmpegOpusAudio(
            stream,
            executable=FFMPEG_PATH,
            before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            options="-vn"
        )

        voice.play(
            audio,
            after=lambda error: print("AUDIO-FEHLER:", repr(error))
        )

        await ctx.send("🔥 Techno-Radio wurde gestartet!")

    except Exception as e:
        print("ECHTER PLAY-FEHLER:", repr(e))
        traceback.print_exc()
        await ctx.send(
            f"Fehler beim Abspielen: {type(e).__name__}: {e}"
        )


@bot.command()
async def stop(ctx):
    if ctx.voice_client and ctx.voice_client.is_playing():
        ctx.voice_client.stop()
        await ctx.send("Musik gestoppt!")
    else:
        await ctx.send("Es läuft gerade keine Musik.")


@bot.command()
async def leave(ctx):
    if ctx.voice_client:
        await ctx.voice_client.disconnect(force=True)
        await ctx.send("DJ ist raus!")
    else:
        await ctx.send("Der Bot ist gerade nicht im Sprachkanal.")


bot.run(os.environ["DISCORD_TOKEN"])
