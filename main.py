
import os
import asyncio
import logging

import discord
from discord.ext import commands
import yt_dlp
import imageio_ffmpeg


# Discord-Grundeinstellungen
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()

YDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "no_warnings": True,
}


# Zeigt an, ob FFmpeg tatsächlich Audiopakete liefert
class DebugAudioSource(discord.AudioSource):
    def __init__(self, source):
        self.source = source
        self.packet_count = 0
        self.first_packet_logged = False

    def read(self):
        data = self.source.read()

        if data:
            self.packet_count += 1

            if not self.first_packet_logged:
                print(
                    "AUDIO-DIAGNOSE: Erstes Audiopaket empfangen. "
                    f"Groesse: {len(data)} Bytes",
                    flush=True,
                )
                self.first_packet_logged = True

            if self.packet_count % 250 == 0:
                print(
                    f"AUDIO-DIAGNOSE: {self.packet_count} Audiopakete "
                    "empfangen.",
                    flush=True,
                )
        else:
            print(
                "AUDIO-DIAGNOSE: Audiostream beendet. "
                f"Pakete insgesamt: {self.packet_count}",
                flush=True,
            )

        return data

    def is_opus(self):
        return True

    def cleanup(self):
        self.source.cleanup()


def find_soundcloud_track():
    with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
        result = ydl.extract_info(
            "scsearch1: techno mix",
            download=False,
        )

        entries = result.get("entries") or []

        if not entries:
            raise RuntimeError("SoundCloud hat keinen Track gefunden.")

        return entries[0]


async def get_voice_client(ctx):
    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.send("Du musst zuerst selbst in einem Sprachkanal sein.")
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
        self_deaf=True,
    )


@bot.event
async def on_ready():
    print(f"Techno-DJ online: {bot.user}", flush=True)
    print(f"DISCORD.PY VERSION: {discord.__version__}", flush=True)
    print(f"FFMPEG: {FFMPEG_PATH}", flush=True)


@bot.command()
async def join(ctx):
    try:
        voice = await get_voice_client(ctx)
        if voice:
            await ctx.send("Bin im Sprachkanal!")
    except Exception as error:
        print(f"JOIN-FEHLER: {repr(error)}", flush=True)
        await ctx.send(f"Beitreten fehlgeschlagen: {error}")


@bot.command()
async def play(ctx):
    voice = await get_voice_client(ctx)
    if not voice:
        return

    if voice.is_playing() or voice.is_paused():
        voice.stop()

    await ctx.send("Ich suche einen SoundCloud-Track ...")

    try:
        info = await asyncio.to_thread(find_soundcloud_track)

        track_title = info.get("title", "Unbekannter Track")
        stream_url = info.get("url")

        if not stream_url:
            raise RuntimeError("SoundCloud hat keine Audio-URL geliefert.")

        print(f"GEFUNDENER TRACK: {track_title}", flush=True)
        print(
            "STREAM-DATEN: "
            f"Format={info.get('format')} | "
            f"Ext={info.get('ext')} | "
            f"Protokoll={info.get('protocol')} | "
            f"Audio-Codec={info.get('acodec')} | "
            f"Dauer={info.get('duration')}",
            flush=True,
        )
        print("URL GEFUNDEN – Adresse wird nicht ausgegeben.", flush=True)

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
                print("AUDIO-ENDE: Wiedergabe beendet.", flush=True)

        voice.play(source, after=after_play)

        await ctx.send(f"SoundCloud gestartet: **{track_title}**")

    except Exception as error:
        print(f"ECHTER PLAY-FEHLER: {repr(error)}", flush=True)
        logging.exception("Fehler beim Abspielen")
        await ctx.send(f"Fehler beim Abspielen: {error}")


@bot.command()
async def stop(ctx):
    voice = ctx.guild.voice_client

    if voice and (voice.is_playing() or voice.is_paused()):
        voice.stop()
        await ctx.send("Musik gestoppt.")
    else:
        await ctx.send("Gerade läuft keine Musik.")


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

    await ctx.send(f"Da ist ein Fehler aufgetreten: {error}")


token = os.getenv("DISCORD_TOKEN")

if not token:
    raise RuntimeError("DISCORD_TOKEN fehlt in den Railway-Variablen.")

bot.run(token)
