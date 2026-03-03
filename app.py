#!/usr/bin/env python3
"""Ollama Menubar — macOS status bar app to control Ollama"""

# AppKit must be imported first to suppress the Dock icon
import AppKit

AppKit.NSBundle.mainBundle().infoDictionary()["LSUIElement"] = "1"

import fcntl
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import requests
import rumps

OLLAMA_API = "http://localhost:11434"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(SCRIPT_DIR, "ollama-icon.png")
VENV_PYTHON = os.path.join(SCRIPT_DIR, "venv/bin/python")
LOCK_FILE = "/tmp/ollama-menubar.lock"
PLIST_APP = Path.home() / "Library/LaunchAgents/com.ollama.menubar.plist"
PLIST_OLLAMA = Path.home() / "Library/LaunchAgents/com.ollama.serve.plist"


def acquire_lock():
    lock = open(LOCK_FILE, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock
    except OSError:
        print("Already running — exiting.")
        sys.exit(0)


def is_app_autostart_enabled() -> bool:
    return PLIST_APP.exists()


def enable_app_autostart():
    PLIST_APP.parent.mkdir(parents=True, exist_ok=True)
    python = xml_escape(VENV_PYTHON)
    script = xml_escape(SCRIPT_DIR)
    PLIST_APP.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>com.ollama.menubar</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python}</string>
        <string>{script}/app.py</string>
    </array>
    <key>RunAtLoad</key><true/>
    <key>KeepAlive</key><false/>
    <key>StandardOutPath</key><string>/tmp/ollama-menubar.log</string>
    <key>StandardErrorPath</key><string>/tmp/ollama-menubar.log</string>
</dict>
</plist>""")
    subprocess.run(["launchctl", "load", str(PLIST_APP)], capture_output=True)


def disable_app_autostart():
    if PLIST_APP.exists():
        # Unlink first so launchctl doesn't kill the running process
        PLIST_APP.unlink()
        subprocess.run(["launchctl", "remove", "com.ollama.menubar"], capture_output=True)


def is_ollama_autostart_enabled() -> bool:
    return PLIST_OLLAMA.exists()


def enable_ollama_autostart():
    ollama_bin = (
        subprocess.run(["which", "ollama"], capture_output=True, text=True).stdout.strip()
        or "/usr/local/bin/ollama"
    )
    bin_path = xml_escape(ollama_bin)
    PLIST_OLLAMA.parent.mkdir(parents=True, exist_ok=True)
    PLIST_OLLAMA.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>com.ollama.serve</string>
    <key>ProgramArguments</key>
    <array>
        <string>{bin_path}</string>
        <string>serve</string>
    </array>
    <key>RunAtLoad</key><true/>
    <key>KeepAlive</key><true/>
    <key>StandardOutPath</key><string>/tmp/ollama-serve.log</string>
    <key>StandardErrorPath</key><string>/tmp/ollama-serve.log</string>
</dict>
</plist>""")
    subprocess.run(["launchctl", "load", str(PLIST_OLLAMA)], capture_output=True)


def disable_ollama_autostart():
    if PLIST_OLLAMA.exists():
        subprocess.run(["launchctl", "unload", str(PLIST_OLLAMA)], capture_output=True)
        PLIST_OLLAMA.unlink()


def is_ollama_running() -> bool:
    try:
        return requests.get(f"{OLLAMA_API}/api/tags", timeout=2).status_code == 200
    except Exception:
        return False


def get_installed_models() -> list[str]:
    try:
        data = requests.get(f"{OLLAMA_API}/api/tags", timeout=2).json()
        return [m["name"] for m in data.get("models", [])]
    except Exception:
        return []


class OllamaMenuBar(rumps.App):
    def __init__(self):
        super().__init__("", icon=ICON_PATH, template=True, quit_button="Quit")

        self.status_item = rumps.MenuItem("", callback=None)
        self.model_item = rumps.MenuItem("", callback=None)
        self.start_item = rumps.MenuItem("▶   Start Ollama", callback=self.start_ollama)
        self.stop_item = rumps.MenuItem("⏹   Stop Ollama", callback=self.stop_ollama)
        self.app_autostart_item = rumps.MenuItem("", callback=self.toggle_app_autostart)
        self.ollama_autostart_item = rumps.MenuItem("", callback=self.toggle_ollama_autostart)

        self.menu = [
            self.status_item,
            self.model_item,
            None,
            self.start_item,
            self.stop_item,
            None,
            self.app_autostart_item,
            self.ollama_autostart_item,
            None,
        ]

        self.update_status()
        self.update_autostart_items()
        rumps.Timer(self.poll, 5).start()

    def poll(self, _):
        self.update_status()

    def update_autostart_items(self):
        self.app_autostart_item.title = (
            "✓   Launch app at login" if is_app_autostart_enabled() else "○   Launch app at login"
        )
        self.ollama_autostart_item.title = (
            "✓   Start Ollama at login" if is_ollama_autostart_enabled() else "○   Start Ollama at login"
        )

    def toggle_app_autostart(self, _):
        if is_app_autostart_enabled():
            disable_app_autostart()
        else:
            enable_app_autostart()
        self.update_autostart_items()

    def toggle_ollama_autostart(self, _):
        if is_ollama_autostart_enabled():
            disable_ollama_autostart()
        else:
            enable_ollama_autostart()
        self.update_autostart_items()

    def update_status(self):
        running = is_ollama_running()
        models = get_installed_models() if running else []

        if running:
            self.status_item.title = "🟢   Ollama is running"
            names = "  ·  ".join(m.split(":")[0] for m in models)
            self.model_item.title = f"◦   Installed: {names}" if models else "◦   No models installed"
            self.model_item._menuitem.setHidden_(False)
        else:
            self.status_item.title = "🔴   Ollama is stopped"
            self.model_item._menuitem.setHidden_(True)

        self.start_item.set_callback(None if running else self.start_ollama)
        self.stop_item.set_callback(self.stop_ollama if running else None)

    def start_ollama(self, _):
        self.status_item.title = "🟡   Starting..."
        self.model_item._menuitem.setHidden_(True)

        def run():
            subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(12):
                time.sleep(1)
                if is_ollama_running():
                    break
            self.update_status()

        threading.Thread(target=run, daemon=True).start()

    def stop_ollama(self, _):
        self.status_item.title = "🟡   Stopping..."
        self.model_item._menuitem.setHidden_(True)
        subprocess.run(["pkill", "-f", "ollama serve"], capture_output=True)
        subprocess.run(["pkill", "-f", "ollama runner"], capture_output=True)
        time.sleep(1)
        self.update_status()


if __name__ == "__main__":
    _lock = acquire_lock()
    OllamaMenuBar().run()
