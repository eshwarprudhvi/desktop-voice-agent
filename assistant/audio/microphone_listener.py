import queue
import threading
import time

import numpy as np
import sounddevice as sd

from assistant.audio.aec import EchoCancellation
from assistant.audio.capture import (
    BLOCK_SIZE,
    CHANNELS,
    DEVICE_ID,
    DTYPE,
    FRAME_SIZE,
    SAMPLE_RATE,
)
from assistant.audio.interrupt import assistant_speaking, is_interrupted, trigger_interrupt
from assistant.audio.recording_controller import RecordingController
from assistant.audio.recording_state import RecordingState
from assistant.audio.speech_pipeline import duplex_stream_active, playback_queue, speech_queue

POST_TTS_COOLDOWN_SEC = 0.6

# Barge-in (interrupting the assistant) must be deliberate, not echo or noise:
# ~15 consecutive frames (~0.5 s) that are both VAD-speech AND loud enough.
BARGE_IN_MIN_FRAMES = 12
BARGE_IN_MIN_RMS = 550 # int16 scale, measured after echo cancellation


class MicrophoneListener:
    """Full-duplex audio stream with synchronized WebRTC AEC, VAD, and barge-in."""

    def __init__(self) -> None:
        self._audio_queue: queue.Queue[tuple[np.ndarray, np.ndarray]] = queue.Queue()
        self.running = False
        self.audio_stream: sd.Stream | None = None
        self.worker_thread: threading.Thread | None = None

        self._current_playback: np.ndarray | None = None
        self._playback_pos = 0
        self._current_done_event: threading.Event | None = None
        self._aec = EchoCancellation()

    def _clear_playback(self) -> None:
        """Discard any active or queued TTS audio and unblock waiting speak() calls."""
        if self._current_done_event is not None:
            self._current_done_event.set()
            self._current_done_event = None
        self._current_playback = None
        self._playback_pos = 0

        while not playback_queue.empty():
            try:
                _, done_event = playback_queue.get_nowait()
                done_event.set()
            except queue.Empty:
                break

    def _audio_callback(self, indata, outdata, frames, time_info, status) -> None:
        if status:
            print("Audio status:", status)

        if is_interrupted():
            self._clear_playback()
            outdata.fill(0)
        else:
            out_pos = 0
            while out_pos < frames:
                if self._current_playback is None:
                    try:
                        audio_data, done_event = playback_queue.get_nowait()
                        self._current_playback = audio_data
                        self._playback_pos = 0
                        self._current_done_event = done_event
                    except queue.Empty:
                        outdata[out_pos:, 0] = 0
                        break

                remaining_out = frames - out_pos
                remaining_buf = len(self._current_playback) - self._playback_pos
                to_copy = min(remaining_out, remaining_buf)

                outdata[out_pos:out_pos + to_copy, 0] = self._current_playback[
                    self._playback_pos:self._playback_pos + to_copy
                ]
                out_pos += to_copy
                self._playback_pos += to_copy

                if self._playback_pos >= len(self._current_playback):
                    if self._current_done_event is not None:
                        self._current_done_event.set()
                        self._current_done_event = None
                    self._current_playback = None
                    self._playback_pos = 0

        mic_audio = indata[:, 0].copy()
        speaker_ref = outdata[:, 0].copy()
        self._audio_queue.put((mic_audio, speaker_ref))

    def start(self) -> None:
        """Start the full-duplex audio stream and background AEC/VAD worker."""
        if self.running:
            return

        while not self._audio_queue.empty():
            self._audio_queue.get_nowait()

        self._aec.reset()
        self.running = True

        output_device = sd.default.device[1]
        self.audio_stream = sd.Stream(
            device=(DEVICE_ID, output_device),
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype=DTYPE,
            callback=self._audio_callback,
            blocksize=BLOCK_SIZE,
        )
        self.audio_stream.start()
        duplex_stream_active.set()

        self.worker_thread = threading.Thread(
            target=self.process_audio,
            name="MicrophoneAudioWorker",
            daemon=True,
        )
        self.worker_thread.start()

    def stop(self) -> None:
        """Stop the background worker and close the full-duplex audio stream."""
        self.running = False
        duplex_stream_active.clear()
        self._clear_playback()

        if self.worker_thread is not None:
            self.worker_thread.join(timeout=2)
            self.worker_thread = None

        if self.audio_stream is not None:
            self.audio_stream.stop()
            self.audio_stream.close()
            self.audio_stream = None

    def process_audio(self) -> None:
        """Run WebRTC AEC on synchronized mic/speaker pairs, then VAD and barge-in."""
        controller = RecordingController()
        controller.reset()

        pending_audio = np.array([], dtype=np.int16)
        was_speaking = False
        cooldown_until = 0.0
        barge_in_frames = 0

        while self.running:
            speaking_now = assistant_speaking.is_set()
            if was_speaking and not speaking_now and not is_interrupted():
                controller.reset()
                pending_audio = np.array([], dtype=np.int16)
                barge_in_frames = 0
                cooldown_until = time.monotonic() + POST_TTS_COOLDOWN_SEC
            was_speaking = speaking_now

            try:
                mic_audio, speaker_ref = self._audio_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            # Always feed AEC so its adaptive filter stays synchronized
            clean_audio = self._aec.process(mic_audio, speaker_ref)

            if time.monotonic() < cooldown_until:
                continue

            pending_audio = np.concatenate((pending_audio, clean_audio))

            while len(pending_audio) >= FRAME_SIZE:
                frame = pending_audio[:FRAME_SIZE]
                pending_audio = pending_audio[FRAME_SIZE:]

                audio_segment = controller.process_frame(frame)

                if (
                    controller.state == RecordingState.RECORDING
                    and assistant_speaking.is_set()
                ):
                    frame_rms = float(
                        np.sqrt(np.mean(frame.astype(np.float32) ** 2))
                    )
                    if frame_rms >= BARGE_IN_MIN_RMS:
                        barge_in_frames += 1
                    else:
                        barge_in_frames = 0  # must be consecutive

                    if barge_in_frames >= BARGE_IN_MIN_FRAMES:
                        print(f"Barge-in (rms={frame_rms:.0f})")
                        trigger_interrupt()
                else:
                    barge_in_frames = 0

                if audio_segment is not None:
                    # A segment that ended while the assistant was still
                    # talking, without a real barge-in, is echo/noise: drop it
                    # instead of sending it to the agent as a new turn.
                    if assistant_speaking.is_set() and not is_interrupted():
                        print("Ignored noise during assistant speech.")
                    else:
                        print("Speech segment completed.")
                        speech_queue.put(audio_segment.copy())
                    controller.reset()
                    barge_in_frames = 0
