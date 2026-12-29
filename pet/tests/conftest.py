import socket
import sys
import time
from pathlib import Path

PET_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PET_DIR))


def connect(port, timeout=10):
    """Connect to the pet, retrying while the machine is short of ephemeral ports."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            return socket.create_connection(("127.0.0.1", port), timeout=timeout)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 10048 or time.monotonic() > deadline:
                raise
            time.sleep(0.05)
