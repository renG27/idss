import json
import os

class EventLogger:
    def __init__(self):
        self.events = []

    def log(self, tick: int, event_type: str, actor: str, location: str, details: dict = None):
        event = {
            "tick": tick,
            "type": event_type,
            "actor": actor,
            "location": location
        }
        if details:
            event["details"] = details
        self.events.append(event)

    def get_logs(self):
        return self.events
        
    def save_to_file(self, filepath: str):
        # Opsional: Berguna jika kamu ingin menyimpan backup log di server
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w") as f:
            json.dump(self.events, f, indent=2)