import numpy as np
import torch
from silero_vad import load_silero_vad, VADIterator

SAMPLE_RATE = 16000

# Load the VAD model
model = load_silero_vad()

# Create streaming VAD iterator
vad_iterator = VADIterator(
    model,
    threshold=0.58,
    sampling_rate=SAMPLE_RATE,
    min_silence_duration_ms=1000,
    speech_pad_ms=300,
)


def reset_vad_states() -> None:
    """Reset Silero VAD internal states between utterances."""
    model.reset_states()
    vad_iterator.reset_states()


def speech_probability(audio_chunk: np.ndarray) -> float:
    """Return speech probability (0.0 to 1.0) for a 512-sample int16 chunk at 16kHz."""
    float_audio = audio_chunk.flatten().astype(np.float32) / 32768.0
    tensor = torch.from_numpy(float_audio)
    with torch.no_grad():
        return float(model(tensor, SAMPLE_RATE).item())


def is_speech(audio_chunk: np.ndarray, threshold: float = 0.5) -> bool:
    """Return True if the audio chunk exceeds the speech probability threshold."""
    return speech_probability(audio_chunk) >= threshold


def process_audio_frame(frame: np.ndarray):
    tensor = torch.from_numpy(frame.copy())
    return vad_iterator(tensor)
