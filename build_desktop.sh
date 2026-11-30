#!/usr/bin/env bash
# Build the standalone PAC-MA'AM desktop application.
set -e

# Work from the project root, regardless of where the script is called.
cd "$(dirname "$0")"

# Collect Python, game code, dependencies, and supporting assets.
uv run pyinstaller \
    --noconfirm \
    --clean \
    --onedir \
    --windowed \
    --name Pac-Maam \
    --paths src \
    --collect-all pacman \
    --collect-all mazegenerator \
    --hidden-import pygame \
    --hidden-import numpy \
    --add-data "src:src" \
    --add-data "config.json:." \
    desktop_launcher.py
