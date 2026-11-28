
import os
import logging

import discord
from discord.ext import commands
import imageio_ffmpeg


# Discord-Einstellungen
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()

# FluxFM Techno Underground – direkter MP3-Livestream
RADIO_URL = (
    "https://streams.fluxfm.de/"
    "technoug/mp3-128/streams.fluxfm.de/"
)


async def get_voice_client(ctx):
    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.send(
            "Du musst zuerst selbst in einem Sprachkanal sein."
        )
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

    await ctx.send("Ich verbinde mich mit FluxFM Techno Underground ...")

    try:
        audio = discord.FFmpegOpusAudio(
            RADIO_URL,
            executable=FFMPEG_PATH,
            before_options=(
                "-reconnect 1 "
                "-reconnect_streamed 1 "
                "-reconnect_delay_max 5"
            ),
            options="-vn -loglevel warning",
        )

        def after_play(error):
            if error:
                print(
                    f"AUDIO-FEHLER: {repr(error)}",
                    flush=True,
                )
            else:
                print(
                    "Radiostream beendet.",
                    flush=True,
                )

        voice.play(audio, after=after_play)

        print("FLUXFM: Wiedergabe gestartet.", flush=True)

        await ctx.send(
            "Techno-Radio läuft! 🔊"
        )

    except Exception as error:
        print(
            f"RADIO-PLAY-FEHLER: {repr(error)}",
            flush=True,
        )
        logging.exception("Radio-Wiedergabefehler")

        await ctx.send(
            "Radio konnte nicht gestartet werden. "
            "Bitte schau in die Railway-Logs."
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
    raise RuntimeError(
        "DISCORD_TOKEN fehlt in den Railway-Variablen."
    )

bot.run(token)
