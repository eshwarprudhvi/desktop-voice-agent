from enum import Enum


class RecordingState(Enum):
    IDLE = "idle"
    RECORDING = "recording"
    FINISHED = "finished"
