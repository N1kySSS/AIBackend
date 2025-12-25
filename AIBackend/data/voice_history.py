import json
import os

from config import VOICE_HISTORY_FILE

voice_dialog_history = []


def load_voice_history():
    global voice_dialog_history

    if os.path.exists(VOICE_HISTORY_FILE):
        try:
            with open(VOICE_HISTORY_FILE, "r", encoding="utf-8") as f:
                voice_dialog_history = json.load(f)
        except Exception:
            voice_dialog_history = []


def save_voice_history():
    with open(VOICE_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(voice_dialog_history, f, ensure_ascii=False, indent=2)


def add_voice_message(role: str, content: str):
    voice_dialog_history.append({"role": role, "content": content})


def get_voice_history():
    return voice_dialog_history


def clear_voice_history():
    voice_dialog_history.clear()
