"""
Output Poller - Non-blocking I/O for multiple PTYs
Demonstrates concurrent I/O handling without blocking
"""

import threading
import time
from typing import Dict, Callable
from pty_layer.pty_process import read_pty_output


class OutputPoller:
    """
    Background thread that polls multiple PTY masters for output.

    This demonstrates how to handle multiple I/O sources concurrently:
    - Each pane has its own PTY master file descriptor
    - We need to read from all of them without blocking
    - select() allows checking multiple FDs efficiently
    - Background thread prevents blocking the GUI
    """

    def __init__(self):
        self._ptys: Dict[int, int] = {}                 # pane_id -> master_fd
        self._callbacks: Dict[int, Callable] = {}       # pane_id -> callback
        self._suspended: set[int] = set()               # suspended pane_ids
        self._running = False
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def register_pty(
        self,
        pane_id: int,
        master_fd: int,
        callback: Callable[[int, str], None],
    ):
        """Register a PTY to be polled."""
        with self._lock:
            self._ptys[pane_id] = master_fd
            self._callbacks[pane_id] = callback

    def unregister_pty(self, pane_id: int):
        """Unregister a PTY (pane closed)."""
        with self._lock:
            self._ptys.pop(pane_id, None)
            self._callbacks.pop(pane_id, None)
            self._suspended.discard(pane_id)

    def suspend_pty(self, pane_id: int):
        """
        Suspend polling for a pane (simulates SIGSTOP).
        Process continues running; output stays buffered in kernel.
        """
        with self._lock:
            self._suspended.add(pane_id)

    def resume_pty(self, pane_id: int):
        """Resume polling for a pane (simulates SIGCONT)."""
        with self._lock:
            self._suspended.discard(pane_id)

    def start(self):
        """Start the polling thread."""
        if not self._running:
            self._running = True
            self._thread = threading.Thread(
                target=self._poll_loop, daemon=True
            )
            self._thread.start()

    def stop(self):
        """Stop the polling thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)

    def _poll_loop(self):
        """
        Main polling loop — runs in background thread.

        Correctness guarantees:
        - callback is always defined or skipped
        - lock is held only while snapshotting
        - no blocking calls on GUI thread
        """
        while self._running:
            # Take a consistent snapshot under lock
            with self._lock:
                snapshot = [
                    (
                        pane_id,
                        master_fd,
                        self._callbacks.get(pane_id),
                    )
                    for pane_id, master_fd in self._ptys.items()
                    if pane_id not in self._suspended
                ]

            # Poll each PTY independently
            for pane_id, master_fd, callback in snapshot:
                if callback is None:
                    continue

                try:
                    output = read_pty_output(master_fd, timeout=0.01)
                    if output:
                        callback(pane_id, output)
                except (OSError, ValueError):
                    # PTY closed or invalid — safe to ignore
                    continue

            # Prevent CPU spinning
            time.sleep(0.01)
