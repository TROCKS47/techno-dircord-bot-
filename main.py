
import os
import logging
import asyncio

import discord
from discord.ext import commands
import imageio_ffmpeg


intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()

RADIO_URL = (
    "https://streams.fluxfm.de/"
    "technoug/mp3-128/streams.fluxfm.de/"
)


async def get_voice_client(ctx):
    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.send("Bitte zuerst einem Sprachkanal beitreten.")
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


def print_voice_status(voice, label):
    print(f"--- {label} STATUS ---", flush=True)
    print(f"Verbunden: {voice.is_connected()}", flush=True)
    print(f"Spielt Audio: {voice.is_playing()}", flush=True)
    print(f"Pausiert: {voice.is_paused()}", flush=True)
    print(f"Kanal: {voice.channel}", flush=True)

    try:
        print(f"Sprach-Latenz: {voice.latency}", flush=True)
        print(f"Durchschnittliche Latenz: {voice.average_latency}", flush=True)
    except Exception as error:
        print(f"LATENZ-FEHLER: {repr(error)}", flush=True)

    print(f"--- ENDE {label} STATUS ---", flush=True)


def play_audio(voice, audio, label):
    if voice.is_playing() or voice.is_paused():
        voice.stop()

    def after_play(error):
        if error:
            print(f"{label} AUDIO-FEHLER: {repr(error)}", flush=True)
        else:
            print(f"{label}: Wiedergabe beendet.", flush=True)

        print_voice_status(voice, f"{label} NACHHER")

    voice.play(audio, after=after_play)
    print(f"{label}: Wiedergabe gestartet.", flush=True)
    print_voice_status(voice, f"{label} SOFORT")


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
            print_voice_status(voice, "JOIN")
            await ctx.send("Bin im Sprachkanal!")
    except Exception as error:
        print(f"JOIN-FEHLER: {repr(error)}", flush=True)
        await ctx.send("Fehler beim Beitreten.")


@bot.command()
async def testton(ctx):
    voice = await get_voice_client(ctx)
    if not voice:
        return

    try:
        audio = discord.FFmpegOpusAudio(
            "sine=frequency=440:sample_rate=48000:duration=8",
            executable=FFMPEG_PATH,
            before_options="-f lavfi",
            options="-af volume=0.15 -vn",
        )

        play_audio(voice, audio, "TESTTON")
        await ctx.send("Testton läuft jetzt für 8 Sekunden.")

        await asyncio.sleep(2)
        print_voice_status(voice, "TESTTON NACH 2 SEKUNDEN")

        await asyncio.sleep(4)
        print_voice_status(voice, "TESTTON NACH 6 SEKUNDEN")

    except Exception as error:
        print(f"TESTTON-FEHLER: {repr(error)}", flush=True)
        logging.exception("Testton-Fehler")
        await ctx.send("Testton konnte nicht gestartet werden.")


@bot.command()
async def play(ctx):
    voice = await get_voice_client(ctx)
    if not voice:
        return

    try:
        audio = discord.FFmpegOpusAudio(
            RADIO_URL,
            executable=FFMPEG_PATH,
            before_options=(
                "-reconnect 1 "
                "-reconnect_streamed 1 "
                "-reconnect_delay_max 5"
            ),
            options="-vn",
        )

        play_audio(voice, audio, "FLUXFM")
        await ctx.send("FluxFM Techno Underground läuft!")

    except Exception as error:
        print(f"RADIO-FEHLER: {repr(error)}", flush=True)
        logging.exception("Radio-Fehler")
        await ctx.send("Radio konnte nicht gestartet werden.")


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
