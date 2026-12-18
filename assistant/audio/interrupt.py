import threading

_interrupt_event = threading.Event()
assistant_speaking = threading.Event()


def trigger_interrupt() -> None:
    """Signal that assistant speech playback should stop."""
    _interrupt_event.set()


def reset_interrupt() -> None:
    """Clear any pending interrupt signal before starting new playback."""
    _interrupt_event.clear()


def is_interrupted() -> bool:
    """Return True if an interrupt has been triggered."""
    return _interrupt_event.is_set()
