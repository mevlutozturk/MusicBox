from dataclasses import dataclass
from typing import Optional
@dataclass
class NoteEvent:
    start: float
    end: float
    note: int
    velocity: int
    channel: int
    program: int = 0
    instrument_name: str = "Unknown"
    group_name: str = "Unassigned"
    motor: Optional[int] = None
    played: bool = False
    off_sent: bool = False
    @property
    def duration(self) -> float:
        return max(0.03, self.end - self.start)
