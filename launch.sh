#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/venv/bin/activate"
nohup python "$DIR/app.py" &> /tmp/ollama-menubar.log &
disown
echo "✅ Ollama Menubar launched (pid $!)"
