import os, subprocess, threading, traceback
from http.server import BaseHTTPRequestHandler, HTTPServer

import discord
from discord.ext import tasks
from discord.ext.native_voice import FFmpegMediaSource, StreamClient, VoiceClient

CHANNEL_ID = 1571988829974437999
VIDEO = "clip.mp4"
WIDTH, HEIGHT, FPS, BITRATE = 854, 480, 15, 1_500_000

class Ping(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a):
        pass

threading.Thread(
    target=lambda: HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8080))), Ping).serve_forever(),
    daemon=True,
).start()

intents = discord.Intents.default()
client = discord.Client(intents=intents)
state = {"stream": None}

def make_placeholder():
    if os.path.exists(VIDEO):
        return
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"testsrc=size={WIDTH}x{HEIGHT}:rate={FPS}:duration=10",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=10",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", VIDEO,
    ], check=True)

def source():
    return FFmpegMediaSource.from_file(
        VIDEO, "H264", width=WIDTH, height=HEIGHT, fps=FPS, bitrate=BITRATE,
    )

def ensure_stream(vc):
    """(Re)crée le StreamClient et relance la lecture si besoin."""
    if state["stream"] is None:
        # create_stream est async
        return None
    return state["stream"]

@tasks.loop(seconds=30)
async def voice_loop():
    channel = client.get_channel(CHANNEL_ID)
    if channel is None or channel.guild is None:
        return

    vc = discord.utils.get(client.voice_clients, guild=channel.guild)

    # 3. purge l'état si la connexion est morte
    if vc is not None and not vc.is_connected():
        state["stream"] = None
        vc = None

    try:
        if vc is None:
            vc = await channel.connect(cls=VoiceClient)
            state["stream"] = None

        if state["stream"] is None:
            state["stream"] = await vc.create_stream(cls=StreamClient)

        # 2. rejoue quand le clip est terminé
        if not state["stream"].is_playing():
            state["stream"].play(source())
    except Exception:
        traceback.print_exc()          # 4.
        state["stream"] = None

@client.event
async def on_ready():
    print(f"Connecté : {client.user}")
    make_placeholder()
    await client.change_presence(status=discord.Status.online)
    if not voice_loop.is_running():    # 1.
        voice_loop.start()

client.run(os.environ["TOKEN"], reconnect=True)
