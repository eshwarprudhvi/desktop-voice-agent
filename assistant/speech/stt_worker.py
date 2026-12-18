import queue
import re
import threading

import numpy as np

from assistant.audio.capture import SAMPLE_RATE, convert_to_wav
from assistant.audio.speech_pipeline import recognized_text_queue, speech_queue
from assistant.speech.stt import transcribe_audio


MIN_SEGMENT_SEC = 0.5
MIN_SEGMENT_RMS = 120 # int16 scale; raise if noise still gets through

# Phrases Whisper commonly invents from silence/noise
HALLUCINATIONS = {
    "thank you", "thanks", "thanks for watching", "thank you for watching",
    "bye", "goodbye", "you", "okay", "so", "the end", "um", "uh", "hmm",
}


class STTWorker:
    """Consumes completed audio segments from speech_queue and enqueues transcripts."""

    def __init__(self) -> None:
        self.running = False
        self.worker_thread: threading.Thread | None = None

    def start(self) -> None:
        """Start the background STT worker thread."""
        if self.running:
            return

        self.running = True
        self.worker_thread = threading.Thread(
            target=self.process_speech,
            name="STTWorker",
            daemon=True,
        )
        self.worker_thread.start()

    def stop(self) -> None:
        """Stop the background STT worker thread."""
        self.running = False
        if self.worker_thread is not None:
            self.worker_thread.join(timeout=2)
            self.worker_thread = None

    def process_speech(self) -> None:
        """Transcribe queued audio segments and push recognized text to recognized_text_queue."""
        while self.running:
            try:
                audio_segment = speech_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                samples = audio_segment.astype(np.float32)
                duration = len(samples) / SAMPLE_RATE
                rms = float(np.sqrt(np.mean(samples**2))) if len(samples) else 0.0
                if duration < MIN_SEGMENT_SEC or rms < MIN_SEGMENT_RMS:
                    print(f"Ignored segment (duration={duration:.2f}s, rms={rms:.0f})")
                    continue

                wav_audio = convert_to_wav(audio_segment.reshape(-1, 1))
                text = transcribe_audio(wav_audio)
                normalized = re.sub(r"[^a-z ]", "", (text or "").lower()).strip()
                if normalized in HALLUCINATIONS:
                    print(f"Ignored likely hallucination: {text!r}")
                    continue
                if text and text.strip():
                    cleaned = text.strip()
                    recognized_text_queue.put(cleaned)
                    print("Recognized:", cleaned)
                else:
                    print("No speech recognized.")
            except Exception as error:
                print(f"STT worker error: {error}")
