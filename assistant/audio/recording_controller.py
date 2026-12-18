import numpy as np

from collections import deque
from assistant.audio.recording_state import RecordingState
from assistant.audio.vad import process_audio_frame, vad_iterator


class RecordingController:

    def __init__(self):
        self.state = RecordingState.IDLE

        self.pre_buffer = deque(maxlen=10)
        self.recorded_frames = []

    def process_frame(self, frame):
        normalized_frame = frame.astype(np.float32) / 32768.0
        event = process_audio_frame(normalized_frame)

        if self.state == RecordingState.IDLE:

            self.pre_buffer.append(frame.copy())

            if event and "start" in event:

                self.state = RecordingState.RECORDING

                self.recorded_frames.extend(self.pre_buffer)

                self.pre_buffer.clear()

                print("Speech started")

        elif self.state == RecordingState.RECORDING:

            self.recorded_frames.append(frame.copy())

            if event and "end" in event:

                self.state = RecordingState.FINISHED

                print("Speech finished")

        if self.state == RecordingState.FINISHED:

            audio = np.concatenate(self.recorded_frames)

            return audio

        return None

    def reset(self):

        self.state = RecordingState.IDLE

        self.pre_buffer.clear()
        self.recorded_frames.clear()

        vad_iterator.reset_states()
