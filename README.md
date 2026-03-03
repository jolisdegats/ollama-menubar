# Ollama Menubar

A minimal macOS status bar app to control [Ollama](https://ollama.com) from the menu bar.

## Features

- Status indicator: 🔴 stopped · 🟡 starting · 🟢 running
- Shows installed models when Ollama is running
- Start / Stop Ollama with one click
- Toggle **Launch app at login** — registers the app as a LaunchAgent
- Toggle **Start Ollama at login** — registers `ollama serve` as a LaunchAgent

## Requirements

- macOS
- Python 3.11+
- [Ollama](https://ollama.com) installed

## Installation

```bash
git clone https://github.com/your-username/ollama-menubar
cd ollama-menubar
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
bash launch.sh
```

This starts the app in the background. Logs go to `/tmp/ollama-menubar.log`.

To start it manually in the foreground (useful for debugging):

```bash
source venv/bin/activate
python app.py
```

## Autostart

Use the menu toggles — no manual plist editing needed:

- **Launch app at login** — the menubar app starts automatically on login
- **Start Ollama at login** — `ollama serve` starts automatically on login
