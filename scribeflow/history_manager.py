import os
import json
import uuid
from datetime import datetime

class HistoryManager:
    def __init__(self):
        config_dir = os.path.expanduser("~/.config/scribeflow")
        os.makedirs(config_dir, exist_ok=True)
        self.history_file = os.path.join(config_dir, "history.json")
        self.entries = self.load_history()

    def load_history(self) -> list:
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"[HistoryManager] Error loading history: {e}")
        return []

    def save_history(self):
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.entries, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[HistoryManager] Error saving history: {e}")

    def add_entry(self, raw_text: str, cleaned_text: str, was_cleaned: bool) -> dict:
        entry = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "raw_text": raw_text,
            "cleaned_text": cleaned_text,
            "was_cleaned": was_cleaned
        }
        self.entries.insert(0, entry) # Most recent first
        self.save_history()
        return entry

    def clear_history(self):
        self.entries = []
        self.save_history()
