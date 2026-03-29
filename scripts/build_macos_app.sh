#!/bin/sh
set -eu

REPO_ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$REPO_ROOT"

python3 -m pip install -e .[build]

python3 -m PyInstaller \
  --noconfirm \
  --clean \
  --windowed \
  --name Video2PPT \
  --paths src \
  --collect-all cv2 \
  --hidden-import PIL._tkinter_finder \
  src/video2ppt/gui.py

printf '\nBuilt app at: %s\n' "$REPO_ROOT/dist/Video2PPT.app"
