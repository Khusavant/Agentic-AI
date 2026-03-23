import queue
from enum import Enum
from dataclasses import dataclass
from typing import Any

class EventType(Enum):
    ASSISTANT_STATE   = "assistant_state"     # "Listening", "Thinking", "Speaking"
    ASSISTANT_MESSAGE = "assistant_message"   # Chat logs (User/Agent conversation)
    TOOL_EXECUTION    = "tool_execution"      # The tool activity log
    NOTIFICATION      = "notification"        # Non-chat system notifications

@dataclass
class Event:
    type: EventType
    data: Any

class EventManager:
    """
    A thread-safe Singleton queue for communicating between the Assistant thread
    and the Main UI thread.
    """
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EventManager, cls).__new__(cls)
            cls._instance.q = queue.Queue()
        return cls._instance

    def publish(self, event_type: EventType, data: Any):
        """Push an event into the queue."""
        self.q.put(Event(type=event_type, data=data))

    def poll(self) -> Event | None:
        """Fetch the next event if available, otherwise return None."""
        try:
            return self.q.get_nowait()
        except queue.Empty:
            return None

# Global instance for easy importing
events = EventManager()
