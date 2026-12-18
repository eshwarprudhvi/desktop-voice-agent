import numpy as np
from pywebrtc_audio import AudioProcessor


class EchoCancellation:
    """WebRTC acoustic echo cancellation and noise suppression wrapper."""

    def __init__(self) -> None:
        self.processor = AudioProcessor(
            sample_rate=16000,
            num_channels=1,
            echo_cancellation=True,
            noise_suppression=True,
            auto_gain_control=False,
            stream_delay_ms=0,
        )

    def process(
        self,
        microphone_audio: np.ndarray,
        speaker_audio: np.ndarray,
    ) -> np.ndarray:
        """Process near-end microphone audio using far-end speaker reference."""
        return self.processor.process(microphone_audio, speaker_audio)

    def reset(self) -> None:
        """Reset internal WebRTC audio processor state."""
        self.processor.reset()
