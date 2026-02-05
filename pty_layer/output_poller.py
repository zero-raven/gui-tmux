"""
Output Poller - Non-blocking I/O for multiple PTYs

Runs a background thread that polls PTY master file descriptors
and forwards output to the GUI using callbacks (Qt-safe via signals).
"""

import threading
import time
from typing import Dict, Callable, Set
from pty_layer.pty_process import read_pty_output


class OutputPoller:
    """
    Background PTY polling service.

    Design guarantees:
    - No polling of closed PTYs
    - No callbacks for suspended panes
    - Thread-safe register / unregister
    - No busy-loop CPU spinning
    """

    def __init__(self):
        self._ptys: Dict[int, int] = {}          # pane_id -> master_fd
        self._callbacks: Dict[int, Callable] = {}  # pane_id -> callback
        self._suspended: Set[int] = set()        # suspended pane_ids

        self._lock = threading.Lock()
        self._running = False
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def register_pty(self, pane_id: int, master_fd: int, callback: Callable):
        """
        Register a PTY for polling.

        Args:
            pane_id: Pane identifier
            master_fd: PTY master FD
            callback: Function(pane_id, output)
        """
        with self._lock:
            self._ptys[pane_id] = master_fd
            self._callbacks[pane_id] = callback
            self._suspended.discard(pane_id)

    def unregister_pty(self, pane_id: int):
        """
        Stop polling a PTY.
        Safe to call multiple times.
        """
        with self._lock:
            self._ptys.pop(pane_id, None)
            self._callbacks.pop(pane_id, None)
            self._suspended.discard(pane_id)

    # ------------------------------------------------------------------
    # Job control integration
    # ------------------------------------------------------------------

    def suspend_pty(self, pane_id: int):
        """Suspend output polling for a pane."""
        with self._lock:
            if pane_id in self._ptys:
                self._suspended.add(pane_id)

    def resume_pty(self, pane_id: int):
        """Resume output polling for a pane."""
        with self._lock:
            self._suspended.discard(pane_id)

    # ------------------------------------------------------------------
    # Thread lifecycle
    # ------------------------------------------------------------------

    def start(self):
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop,
            daemon=True,
            name="OutputPollerThread",
        )
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
            self._thread = None

    # ------------------------------------------------------------------
    # Polling loop
    # ------------------------------------------------------------------

    def _poll_loop(self):
        """
        Background polling loop.

        Strategy:
        - Snapshot current PTYs under lock
        - Skip suspended panes
        - Use select-based non-blocking reads
        - Dispatch output via callbacks
        """
        while self._running:
            with self._lock:
                snapshot = [
                    (pane_id, self._ptys[pane_id], self._callbacks.get(pane_id))
                    for pane_id in list(self._ptys.keys())
                    if pane_id not in self._suspended
                ]

            for pane_id, master_fd, callback in snapshot:
                if not callback:
                    continue

                try:
                    output = read_pty_output(master_fd, timeout=0.01)
                    if output:
                        callback(pane_id, output)
                except Exception:
                    # PTY likely closed; unregister safely
                    self.unregister_pty(pane_id)

            # Prevent CPU spin (≈100 Hz)
            time.sleep(0.01)
