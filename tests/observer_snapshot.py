"""Capture a complete JSON observation from a concurrently rewritten file."""
import json
from pathlib import Path
import time


def capture_json(source, destination, *, timeout=2.0):
    """Retry incomplete bytes, never filter or replace an observed value."""
    source, destination = Path(source), Path(destination)
    deadline = time.monotonic() + timeout
    while True:
        try:
            payload = source.read_bytes()
            json.loads(payload)
        except (OSError, ValueError, UnicodeError) as error:
            if time.monotonic() >= deadline:
                raise TimeoutError(f'No complete JSON observation from {source}') from error
            time.sleep(.01)
            continue
        with destination.open('xb') as stream:
            stream.write(payload)
        return
