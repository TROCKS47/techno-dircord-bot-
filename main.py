
import os
import asyncio
import traceback
import discord
import imageio_ffmpeg
import yt_dlp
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

FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()

YDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "no_warnings": True,
    "default_search": "scsearch1",
}


def find_soundcloud_track():
    with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
        info = ydl.extract_info(
            "scsearch1: techno mix",
            download=False
        )

        if "entries" in info:
            entries = list(info["entries"])
            if not entries:
                raise Exception("Keine SoundCloud-Tracks gefunden.")
            info = entries[0]

        if not info.get("url"):
            raise Exception("Kein Audiostream gefunden.")

        print("TRACK:", info.get("title"))
        print("URL GEFUNDEN")

        return info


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

        voice = await channel.connect(
            timeout=30,
            reconnect=True
        )

        await asyncio.sleep(2)

        if voice.is_connected():
            await ctx.send("Bin im Sprachkanal! 🎧")
        else:
            await ctx.send("Sprachverbindung fehlgeschlagen.")

    except Exception as e:
        print("JOIN-FEHLER:", repr(e))
        traceback.print_exc()
        await ctx.send(f"Join-Fehler: {type(e).__name__}: {e}")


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

        await ctx.send("🔎 Suche Techno auf SoundCloud ...")

        info = await asyncio.to_thread(find_soundcloud_track)

        print("GEFUNDENER TRACK:", info.get("title"))

        if voice.is_playing():
            voice.stop()

        audio = discord.FFmpegOpusAudio(
            info["url"],
            executable=FFMPEG_PATH,
            before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            options="-vn"
        )

        voice.play(
            audio,
            after=lambda error: print("AUDIO-FEHLER:", repr(error))
        )

        await ctx.send(
            f"🔥 SoundCloud gestartet: **{info.get('title', 'Techno-Track')}**"
        )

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
        await ctx.send("Der Bot ist nicht im Sprachkanal.")


bot.run(os.environ["DISCORD_TOKEN"])
