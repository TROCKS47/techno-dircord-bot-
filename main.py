
import os
import asyncio
import logging

import discord
from discord.ext import commands
import yt_dlp
import imageio_ffmpeg


# Discord
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()

# Fest ausgewählter Techno-Mix
YOUTUBE_URL = "https://www.youtube.com/watch?v=MoLSQPtyLWE"

YDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "no_warnings": False,
    "extractor_args": {
        "youtube": {
            "player_client": ["web_safari"]
        }
    },
}


class DebugAudioSource(discord.AudioSource):
    def __init__(self, source):
        self.source = source
        self.packet_count = 0

    def read(self):
        data = self.source.read()

        if data:
            self.packet_count += 1

            if self.packet_count == 1:
                print(
                    f"AUDIO: Erstes Paket ({len(data)} Bytes)",
                    flush=True,
                )

            if self.packet_count % 1000 == 0:
                print(
                    f"AUDIO: {self.packet_count} Pakete gesendet",
                    flush=True,
                )
        else:
            print(
                f"AUDIO: Stream beendet nach {self.packet_count} Paketen",
                flush=True,
            )

        return data

    def is_opus(self):
        return True

    def cleanup(self):
        self.source.cleanup()


def get_youtube_audio():
    with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
        info = ydl.extract_info(YOUTUBE_URL, download=False)

        if not info or not info.get("url"):
            raise RuntimeError("YouTube hat keinen Audiostream geliefert.")

        return info


async def get_voice_client(ctx):
    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.send("Du musst zuerst in einem Sprachkanal sein.")
        return None

    channel = ctx.author.voice.channel
    voice = ctx.guild.voice_client

    if voice and voice.is_connected():
        if voice.channel != channel:
            await voice.move_to(channel)
        return voice

    if voice:
        try:
            await voice.disconnect(force=True)
        except Exception:
            pass

    return await channel.connect(
        timeout=30,
        reconnect=True,
        self_deaf=False,
        self_mute=False,
    )


@bot.event
async def on_ready():
    print(f"Techno-DJ online: {bot.user}", flush=True)
    print(f"discord.py: {discord.__version__}", flush=True)
    print(f"FFmpeg: {FFMPEG_PATH}", flush=True)


@bot.command()
async def join(ctx):
    try:
        voice = await get_voice_client(ctx)

        if voice:
            await ctx.send("Bin im Sprachkanal!")
    except Exception as error:
        print(f"JOIN-FEHLER: {repr(error)}", flush=True)
        await ctx.send("Fehler beim Beitreten.")


@bot.command()
async def play(ctx):
    voice = await get_voice_client(ctx)

    if not voice:
        return

    if voice.is_playing() or voice.is_paused():
        voice.stop()

    await ctx.send("Ich lade deinen Techno-Mix von YouTube ...")

    try:
        info = await asyncio.to_thread(get_youtube_audio)

        title = info.get("title", "Techno-Mix")
        stream_url = info["url"]

        print(f"YOUTUBE TRACK: {title}", flush=True)
        print(
            f"FORMAT: {info.get('format')} | "
            f"CODEC: {info.get('acodec')} | "
            f"PROTOKOLL: {info.get('protocol')}",
            flush=True,
        )

        audio = discord.FFmpegOpusAudio(
            stream_url,
            executable=FFMPEG_PATH,
            before_options=(
                "-reconnect 1 "
                "-reconnect_streamed 1 "
                "-reconnect_delay_max 5"
            ),
            options="-vn -loglevel warning",
        )

        source = DebugAudioSource(audio)

        def after_play(error):
            if error:
                print(f"AUDIO-FEHLER: {repr(error)}", flush=True)
            else:
                print("WIEDERGABE BEENDET", flush=True)

        voice.play(source, after=after_play)

        await ctx.send(f"Techno-Mix gestartet: **{title}**")

    except Exception as error:
        print(f"YOUTUBE-PLAY-FEHLER: {repr(error)}", flush=True)
        logging.exception("YouTube-Wiedergabefehler")
        await ctx.send(
            "YouTube konnte den Mix gerade nicht laden. "
            "Schau bitte in die Railway-Logs."
        )


@bot.command()
async def stop(ctx):
    voice = ctx.guild.voice_client

    if voice and (voice.is_playing() or voice.is_paused()):
        voice.stop()
        await ctx.send("Musik gestoppt.")
    else:
        await ctx.send("Es läuft gerade keine Musik.")


@bot.command()
async def leave(ctx):
    voice = ctx.guild.voice_client

    if voice:
        await voice.disconnect(force=True)
        await ctx.send("Bin aus dem Sprachkanal raus.")
    else:
        await ctx.send("Ich bin gerade in keinem Sprachkanal.")


@bot.event
async def on_command_error(ctx, error):
    print(f"COMMAND-FEHLER: {repr(error)}", flush=True)

    if isinstance(error, commands.CommandNotFound):
        return

    await ctx.send(f"Fehler: {error}")


token = os.getenv("DISCORD_TOKEN")

if not token:
    raise RuntimeError("DISCORD_TOKEN fehlt in Railway.")

bot.run(token)
