import threading
from pathlib import Path

import numpy as np
import sounddevice as sd
from piper.voice import PiperVoice

from assistant.audio.capture import SAMPLE_RATE as TARGET_SAMPLE_RATE
from assistant.audio.interrupt import assistant_speaking, is_interrupted, reset_interrupt
from assistant.audio.speech_pipeline import duplex_stream_active, playback_queue

MODEL_PATH = str(
    Path(__file__).resolve().parent.parent.parent / "models" / "en_US-lessac-medium.onnx"
)

voice = PiperVoice.load(MODEL_PATH)


def _to_16k_int16(audio: np.ndarray, source_rate: int) -> np.ndarray:
    """Resample float32 mono audio to 16 kHz int16 for the full-duplex AEC stream."""
    if source_rate != TARGET_SAMPLE_RATE and len(audio) > 0:
        num_samples = int(len(audio) * TARGET_SAMPLE_RATE / source_rate)
        x_old = np.linspace(0.0, 1.0, len(audio), endpoint=False)
        x_new = np.linspace(0.0, 1.0, num_samples, endpoint=False)
        audio = np.interp(x_new, x_old, audio).astype(np.float32)

    return np.clip(audio * 32767.0, -32768, 32767).astype(np.int16)


def speak(text: str) -> None:
    """Synthesize text to speech using Piper and play it with interrupt and AEC support."""
    if not text or not text.strip():
        return

    audio_chunks = [
        chunk.audio_float_array
        for chunk in voice.synthesize(text)
    ]

    if not audio_chunks:
        return

    raw_audio = np.concatenate(audio_chunks).astype(np.float32, copy=False)

    reset_interrupt()
    assistant_speaking.set()

    try:
        if duplex_stream_active.is_set():
            audio_16k = _to_16k_int16(raw_audio, voice.config.sample_rate)
            done_event = threading.Event()
            playback_queue.put((audio_16k, done_event))

            while not done_event.wait(timeout=0.05):
                if is_interrupted():
                    print("Assistant speech interrupted.")
                    break
        else:
            chunk_size = 1024
            with sd.OutputStream(
                samplerate=voice.config.sample_rate,
                channels=1,
                dtype="float32",
            ) as stream:
                for i in range(0, len(raw_audio), chunk_size):
                    if is_interrupted():
                        print("Assistant speech interrupted.")
                        break

                    chunk = raw_audio[i:i + chunk_size]
                    stream.write(chunk)
    finally:
        assistant_speaking.clear()


if __name__ == "__main__":
    speak("System MCP Server voice output is ready.")
