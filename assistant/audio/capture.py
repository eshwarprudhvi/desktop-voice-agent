import sounddevice as sd
import queue
import numpy as np
import wave
import io
from assistant.speech.stt import transcribe_audio
from assistant.audio.recording_controller import RecordingController

SAMPLE_RATE = 16000
CHANNELS = 1
DEVICE_ID = 1
DTYPE = "int16"
FRAME_SIZE = 512
BLOCK_SIZE = 1600

audio_queue = queue.Queue()


def audio_callback(indata, frames, time, status):
    if status:
        print("Audio status:", status)

    audio_queue.put(indata.copy())


def convert_to_wav(audio_segment):

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(CHANNELS)
        wav_file.setsampwidth(2)  # 16-bit = 2 bytes
        wav_file.setframerate(SAMPLE_RATE)

        wav_file.writeframes(audio_segment.tobytes())

    buffer.seek(0)

    return buffer


def get_voice_input() -> str:
    """Capture a spoken utterance using RecordingController and return its transcript."""
    while not audio_queue.empty():
        audio_queue.get_nowait()

    controller = RecordingController()
    controller.reset()

    pending_audio = np.array([], dtype=np.int16)
    audio_segment = None

    print("\nListening... Speak now.")

    with sd.InputStream(
        device=DEVICE_ID,
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype=DTYPE,
        callback=audio_callback,
        blocksize=BLOCK_SIZE,
    ):
        while audio_segment is None:
            audio_chunk = audio_queue.get()

            pending_audio = np.concatenate(
                (pending_audio, audio_chunk.flatten())
            )

            while len(pending_audio) >= FRAME_SIZE:
                frame = pending_audio[:FRAME_SIZE]
                pending_audio = pending_audio[FRAME_SIZE:]

                audio_segment = controller.process_frame(frame)
                if audio_segment is not None:
                    break

    wav_audio = convert_to_wav(audio_segment.reshape(-1, 1))
    return transcribe_audio(wav_audio).strip()


def start_audio_capture():
    print("Starting microphone... Speak now. Press Ctrl+C to stop.")

    audio_chunks = []
    chunks_per_segment = 20

    try:
        with sd.InputStream(
            device=DEVICE_ID,
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype=DTYPE,
            callback=audio_callback,
            blocksize=1600
        ):
            while True:
                audio_chunk = audio_queue.get()
                audio_chunks.append(audio_chunk)

                if len(audio_chunks) >= chunks_per_segment:

                    audio_segment = np.concatenate(
                        audio_chunks,
                        axis=0
                    )

                    wav_audio = convert_to_wav(audio_segment)

                    text = transcribe_audio(wav_audio)
                    if text:
                        print("You said:", text)

                    audio_chunks.clear()

    except KeyboardInterrupt:
        print("\nMicrophone stopped.")

    except Exception as error:
        print(f"Audio capture error: {error}")


if __name__ == "__main__":
    start_audio_capture()
