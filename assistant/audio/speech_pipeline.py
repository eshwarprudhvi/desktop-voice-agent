import queue
import threading

# Completed audio segments waiting for transcription
speech_queue = queue.Queue()

# Recognized text waiting for the AI agent
recognized_text_queue = queue.Queue()

# Queued (int16 16kHz audio, done_event) items for full-duplex speaker playback
playback_queue = queue.Queue()

# Indicates whether the full-duplex audio stream is active
duplex_stream_active = threading.Event()
