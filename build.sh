#!/usr/bin/env bash
set -euo pipefail

pip install --upgrade pip setuptools wheel

# la lib, depuis master : c'est la 2.2.0a contre laquelle 0.1.1 est construite
pip install "discord.py-self @ git+https://github.com/dolfies/discord.py-self"

# l'extension : wheel manylinux x86_64 en URL directe, aucun build possible
pip install --no-deps \
  "https://files.pythonhosted.org/packages/ad/4e/9f51087d500417f7f4f33ab5b72d9cad5c66ee20f23e4569dc4131f5f313/discord_native_voice-0.1.1-cp310-abi3-manylinux_2_28_x86_64.whl"

# échoue tout de suite si ffmpeg manque, plutôt qu'au premier démarrage
ffmpeg -version > /dev/null
