import os, subprocess, threading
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

client = discord.Client()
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

@client.event
async def on_ready():
    print(f"Connecté : {client.user}")
    make_placeholder()
    keep_online.start()
    voice_loop.start()

@tasks.loop(minutes=5)
async def keep_online():
    await client.change_presence(status=discord.Status.online)

@tasks.loop(seconds=30)
async def voice_loop():
    channel = client.get_channel(CHANNEL_ID)
    if channel is None:
        return
    vc = discord.utils.get(client.voice_clients, guild=channel.guild)
    try:
        if vc is None or not vc.is_connected():
            vc = await channel.connect(cls=VoiceClient)
            state["stream"] = await vc.create_stream(cls=StreamClient)
            state["stream"].play(source())
        elif state["stream"] is None:
            state["stream"] = await vc.create_stream(cls=StreamClient)
            state["stream"].play(source())
    except Exception as e:
        print(f"Voix : {e}")

client.run(os.environ["TOKEN"], reconnect=True)
