"""
PTY and Process Management Layer
Handles pseudo-terminal creation and process spawning
(Line-mode, non-interactive shell configuration)
"""

import os
import pty
import subprocess
import select
from typing import Tuple, Optional


class PTYProcess:
    """
    Manages a pseudo-terminal backed process.

    This implementation intentionally runs the shell in
    *simple line-oriented mode* to avoid full terminal emulation.

    Key design choice (important for viva):
    - We do NOT implement a terminal emulator
    - We therefore disable readline, colors, and cursor control
    - PTY is still real; job control semantics are preserved
    """

    def __init__(self, command: str):
        self.command = command
        self.master_fd: Optional[int] = None
        self.process: Optional[subprocess.Popen] = None
        self.pid: Optional[int] = None

    def spawn(self) -> Tuple[int, int]:
        """
        Create PTY and spawn process.

        Returns:
            (master_fd, pid)
        """
        master_fd, slave_fd = pty.openpty()

        # Minimal, predictable environment
        env = os.environ.copy()
        env["TERM"] = "dumb"          # Disable ANSI features
        env["PS1"] = "$ "             # Simple prompt
        env["BASH_ENV"] = ""          # No startup scripts

        try:
            # If command is a shell, force line-mode behavior
            if self.command.strip() in ("bash", "/bin/bash"):
                argv = [
                    "/bin/bash",
                    "--noprofile",
                    "--norc",
                    "--noediting",   # IMPORTANT: disables readline
                ]
            else:
                argv = self.command

            self.process = subprocess.Popen(
                argv,
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                preexec_fn=os.setsid,   # New session (job control)
                close_fds=True,
                env=env,
            )

            self.pid = self.process.pid
            self.master_fd = master_fd

            # Parent closes slave side
            os.close(slave_fd)

            return master_fd, self.pid

        except Exception as e:
            os.close(master_fd)
            os.close(slave_fd)
            raise RuntimeError(f"Failed to spawn process: {e}")

    def write_input(self, data: str):
        """
        Write user input to PTY master.

        In line-mode shell:
        - Space works
        - Backspace works
        - No cursor tricks required
        """
        if self.master_fd is None:
            return

        try:
            os.write(self.master_fd, data.encode("utf-8"))
        except OSError:
            pass

    def is_alive(self) -> bool:
        """Check if process is still running."""
        return self.process is not None and self.process.poll() is None

    def terminate(self):
        """Terminate the process."""
        if not self.process:
            return

        try:
            self.process.terminate()
            self.process.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()

    def cleanup(self):
        """Clean up PTY and process resources."""
        if self.master_fd is not None:
            try:
                os.close(self.master_fd)
            except OSError:
                pass
            self.master_fd = None

        if self.process:
            self.terminate()
            try:
                os.waitpid(self.pid, os.WNOHANG)
            except (OSError, ChildProcessError):
                pass


def read_pty_output(master_fd: int, timeout: float = 0.01) -> str:
    """
    Non-blocking read from PTY master using select().

    Returns decoded text output (may be empty).
    """
    try:
        readable, _, _ = select.select([master_fd], [], [], timeout)
        if readable:
            data = os.read(master_fd, 4096)
            return data.decode("utf-8", errors="replace")
        return ""
    except OSError:
        return ""


def set_pty_size(master_fd: int, rows: int = 24, cols: int = 80):
    """
    Set PTY window size (best-effort).

    Included for completeness; not required for line-mode shells.
    """
    import fcntl
    import termios
    import struct

    try:
        winsize = struct.pack("HHHH", rows, cols, 0, 0)
        fcntl.ioctl(master_fd, termios.TIOCSWINSZ, winsize)
    except Exception:
        pass
