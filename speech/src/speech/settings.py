from os import environ
from pathlib import Path


def model_directory() -> Path:
    return Path(environ.get("SPEECH_MODEL_DIR", "~/.cache/gigaam")).expanduser()


def speech_threads() -> int:
    try:
        threads = int(environ.get("SPEECH_THREADS", "2"))
        if threads > 0:
            return threads
    except ValueError:
        pass
    raise ValueError("SPEECH_THREADS must be a positive integer")
