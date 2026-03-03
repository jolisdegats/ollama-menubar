#!/bin/bash
# Installs the Ollama Menubar app to launch at login (without starting Ollama)

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST="$HOME/Library/LaunchAgents/com.ollama.menubar.plist"
VENV_PYTHON="$SCRIPT_DIR/venv/bin/python"

# Check venv exists
if [ ! -f "$VENV_PYTHON" ]; then
  echo "❌ venv not found. Run first:"
  echo "   cd $SCRIPT_DIR && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

mkdir -p "$HOME/Library/LaunchAgents"

cat > "$PLIST" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.ollama.menubar</string>
    <key>ProgramArguments</key>
    <array>
        <string>$VENV_PYTHON</string>
        <string>$SCRIPT_DIR/app.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <false/>
    <key>StandardOutPath</key>
    <string>/tmp/ollama-menubar.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/ollama-menubar.log</string>
</dict>
</plist>
PLIST

launchctl load "$PLIST"
echo "✅ Ollama Menubar will now launch at login"
echo "   To remove: launchctl unload $PLIST && rm $PLIST"
