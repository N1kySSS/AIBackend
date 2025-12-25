import json
import os

from config import HISTORY_FILE

dialog_history = []


def load_history():
    global dialog_history

    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                dialog_history = json.load(f)
        except:
            dialog_history = []


def save_history():
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(dialog_history, f, ensure_ascii=False, indent=2)


def add_message(role: str, content: str):
    dialog_history.append({"role": role, "content": content})


def get_history():
    return dialog_history


def clear_history():
    dialog_history.clear()
