from groq import Groq
from dotenv import load_dotenv
import os
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

STT_MODEL = "whisper-large-v3-turbo"


def transcribe_audio(wav_audio):
    transcription = client.audio.transcriptions.create(
        file=("audio.wav", wav_audio.getvalue(), "audio/wav"),
        model=STT_MODEL,
        response_format="verbose_json",
        language="en",
        temperature=0.0,
    )

    # Drop Whisper hallucinations on silence/noise using its own confidence data
    segments = getattr(transcription, "segments", None) or []
    kept = []
    for seg in segments:
        get = seg.get if isinstance(seg, dict) else lambda k, d=None: getattr(seg, k, d)
        # Whisper's standard rule: drop only if BOTH signals say "not speech"
        no_speech = get("no_speech_prob", 0.0)
        logprob = get("avg_logprob", 0.0)
        if (no_speech > 0.5 and logprob < -0.9) or no_speech > 0.85:
            print(f"STT dropped segment (no_speech={no_speech:.2f}, logprob={logprob:.2f}): {get('text', '')!r}")
            continue
        kept.append(get("text", ""))

    if segments:
        return " ".join(kept).strip()
    return transcription.text
