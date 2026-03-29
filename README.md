# Video2PPT

`Video2PPT` is now a standalone, buildable project rather than a thin compatibility shim.

It includes:

- A reusable Python conversion backend
- A CLI compatible with the macOS `Video2PPT.app` command shape
- A desktop GUI you can run locally
- A macOS build script for packaging the GUI into an `.app`

## What It Does

The project extracts representative frames from a video and exports either:

- `PPTX`
- `PDF`

The same backend powers both the CLI and the GUI.

## Quick Start

```bash
cd video2ppt_compat
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Run the GUI:

```bash
video2ppt-gui
```

Run the CLI:

```bash
video2ppt --output ./output ./demo.mp4
video2ppt --format pdf --output ./output ./demo.mp4
```

## CLI Notes

The CLI keeps compatibility with the older macOS app invocation pattern:

```bash
python3 -m video2ppt --format png --similarity 0.6 --output ./output ./demo.mp4
python3 -m video2ppt --format pdf --similarity 0.6 --output ./output ./demo.mp4
```

Behavior:

- `--format png|jpg|jpeg` writes extracted images and produces a `.pptx`
- `--format pdf` writes extracted images and produces a `.pdf`

## GUI

The GUI lets you:

- Choose an input video
- Choose an output folder
- Switch between `PPTX` and `PDF`
- Tune the frame similarity threshold
- Open the output folder after conversion

Launch it directly with:

```bash
python -m video2ppt.gui
```

## Build A macOS App

Install build dependencies:

```bash
pip install -e .[build]
```

Then run:

```bash
./scripts/build_macos_app.sh
```

The packaged app will be emitted under `dist/Video2PPT.app`.

## Project Layout

```text
video2ppt_compat/
├── pyproject.toml
├── README.md
├── scripts/
│   └── build_macos_app.sh
└── src/
    └── video2ppt/
        ├── __main__.py
        ├── cli.py
        ├── core.py
        └── gui.py
```

## Notes

- The original third-party GUI app you used had hardcoded runtime assumptions.
- This repository is self-contained and intended to be understandable, editable, and rebuildable.
