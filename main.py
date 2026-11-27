import os
import subprocess
import threading
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer

import discord
from discord.ext import tasks
from discord.ext.native_voice import FFmpegMediaSource, StreamClient, VoiceClient

CHANNEL_ID = 1571988829974437999
VIDEO = "clip.mp4"
WIDTH, HEIGHT, FPS, BITRATE = 854, 480, 15, 1_500_000
LOOP_SECONDS = 30


class Ping(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


threading.Thread(
    target=lambda: HTTPServer(
        ("0.0.0.0", int(os.environ.get("PORT", 8080))), Ping
    ).serve_forever(),
    daemon=True,
).start()

# Token user : le fork self applique Intents.all() par défaut, rien à déclarer.
client = discord.Client()
state = {"stream": None}


def make_placeholder() -> None:
    if os.path.exists(VIDEO):
        return
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"testsrc=size={WIDTH}x{HEIGHT}:rate={FPS}:duration=10",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=10",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", VIDEO,
        ],
        check=True,
    )


def source() -> FFmpegMediaSource:
    return FFmpegMediaSource.from_file(
        VIDEO, "H264", width=WIDTH, height=HEIGHT, fps=FPS, bitrate=BITRATE
    )


def stream_active(stream) -> bool:
    """Vrai si le stream joue encore, quelle que soit la variante d'API."""
    if stream is None:
        return False
    for attr in ("is_playing", "is_active", "playing"):
        value = getattr(stream, attr, None)
        if value is None:
            continue
        try:
            return bool(value() if callable(value) else value)
        except Exception:
            continue
    return False


@tasks.loop(seconds=LOOP_SECONDS)
async def voice_loop():
    channel = client.get_channel(CHANNEL_ID)
    if channel is None or getattr(channel, "guild", None) is None:
        return

    vc = discord.utils.get(client.voice_clients, guild=channel.guild)

    # une connexion morte laisse un stream fantôme derrière elle
    if vc is not None and not vc.is_connected():
        state["stream"] = None
        vc = None

    try:
        if vc is None:
            vc = await channel.connect(cls=VoiceClient)
            state["stream"] = None
            print(f"Connecté au vocal : {channel}")

        if state["stream"] is None:
            state["stream"] = await vc.create_stream(cls=StreamClient)
            print("Stream créé")

        if not stream_active(state["stream"]):
            state["stream"].play(source())
    except Exception:
        traceback.print_exc()
        state["stream"] = None


@client.event
async def on_ready():
    print(f"Connecté : {client.user} ({client.user.id})")
    make_placeholder()
    await client.change_presence(status=discord.Status.online)
    if not voice_loop.is_running():
        voice_loop.start()


if __name__ == "__main__":
    client.run(os.environ["TOKEN"], reconnect=True)
