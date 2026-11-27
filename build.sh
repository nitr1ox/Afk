#!/usr/bin/env bash
set -euo pipefail

pip install --upgrade pip setuptools wheel

# on repart propre : aucun discord.py concurrent ne doit cohabiter
pip uninstall -y discord.py discord.py-self discord-native-voice || true
pip cache purge || true

pip install -r requirements.txt

# vérification dure : build rouge plutôt que crash au runtime
python - <<'PY'
import discord
assert discord.__version__.startswith("2.2"), f"mauvais discord : {discord.__version__}"
assert "self" in discord.__title__, discord.__title__
print("dpy-self OK", discord.__version__, discord.__file__)
PY

pip install --no-deps \
  "https://files.pythonhosted.org/packages/ad/4e/9f51087d500417f7f4f33ab5b72d9cad5c66ee20f23e4569dc4131f5f313/discord_native_voice-0.1.1-cp310-abi3-manylinux_2_28_x86_64.whl"

python - <<'PY'
from discord.ext.native_voice import VoiceClient, StreamClient, FFmpegMediaSource
print("native_voice OK")
PY

ffmpeg -version > /dev/null
