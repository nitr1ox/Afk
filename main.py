import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import discord
from discord.ext import tasks

PRESENCE_REFRESH = 4  # minutes


class Ping(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


# Render exige un port ouvert pour le health check, sinon le service est tué.
threading.Thread(
    target=lambda: HTTPServer(
        ("0.0.0.0", int(os.environ.get("PORT", 8080))), Ping
    ).serve_forever(),
    daemon=True,
).start()

client = discord.Client()


async def go_online() -> None:
    await client.change_presence(
        status=discord.Status.online,
        activity=None,
        afk=False,
    )


@tasks.loop(minutes=PRESENCE_REFRESH)
async def stay_online():
    try:
        await go_online()
    except Exception as exc:
        print(f"Presence : {exc}")


@client.event
async def on_ready():
    print(f"Connecté : {client.user} ({client.user.id})")
    await go_online()
    if not stay_online.is_running():
        stay_online.start()


@client.event
async def on_disconnect():
    print("Déconnecté du gateway, reconnexion…")


@client.event
async def on_resumed():
    print("Session reprise")


if __name__ == "__main__":
    client.run(os.environ["TOKEN"], reconnect=True)
