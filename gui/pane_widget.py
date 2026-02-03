"""
Terminal Pane Widget
Displays PTY output and handles input for a single pane
(Line-oriented input, no terminal emulation)
"""

from PySide6.QtWidgets import QTextEdit
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QTextCursor


class TerminalPane(QTextEdit):
    """
    Terminal pane widget.

    Design choice (important):
    - This widget performs *basic line editing*
    - Input is buffered locally
    - Complete lines are sent to the PTY on Enter
    - No ANSI cursor handling or readline emulation
    """

    # Emitted when pane is clicked (focus switch)
    clicked = Signal(int)          # pane_id

    # Emitted when a full line is ready to send
    line_submitted = Signal(int, str)  # pane_id, line

    def __init__(self, pane_id: int, parent=None):
        super().__init__(parent)

        self.pane_id = pane_id
        self.is_pane_active = False

        # Input buffer for line editing
        self._input_buffer: str = ""

        # Configure display
        self.setReadOnly(True)
        self.setUndoRedoEnabled(False)
        self.setAcceptRichText(False)

        # Monospace font
        font = QFont("Consolas", 10)
        if not font.exactMatch():
            font = QFont("DejaVu Sans Mono", 10)
        font.setStyleHint(QFont.Monospace)
        self.setFont(font)

        self.update_active_state(False)

    # ───────────────────────────────
    # Output handling
    # ───────────────────────────────

    def append_output(self, text: str):
        """
        Append output from PTY.

        This should only be called with *already filtered*
        (non-ANSI) output.
        """
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(text)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def clear_terminal(self):
        """Clear terminal output and input buffer."""
        self.clear()
        self._input_buffer = ""

    # ───────────────────────────────
    # Input handling (GUI-side)
    # ───────────────────────────────

    def keyPressEvent(self, event):
        """
        Handle keyboard input.

        Rules:
        - Printable characters → add to buffer
        - Backspace → delete from buffer
        - Enter → emit full line
        - All editing is GUI-side
        """
        if not self.is_pane_active:
            event.ignore()
            return

        key = event.key()
        text = event.text()

        # ENTER / RETURN
        if key in (Qt.Key_Return, Qt.Key_Enter):
            self._commit_line()
            return

        # BACKSPACE
        if key == Qt.Key_Backspace:
            self._handle_backspace()
            return

        # Ignore control keys (arrows, etc.)
        if key < Qt.Key_Space:
            return

        # Printable characters
        if text and text.isprintable():
            self._input_buffer += text
            self._append_to_current_line(text)

    def _commit_line(self):
        """Send buffered line to PTY."""
        line = self._input_buffer
        self._input_buffer = ""

        # Move to new line visually
        self._append_to_current_line("\n")

        # Emit to controller / PTY
        self.line_submitted.emit(self.pane_id, line)

    def _handle_backspace(self):
        """Handle backspace locally."""
        if not self._input_buffer:
            return

        self._input_buffer = self._input_buffer[:-1]

        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.deletePreviousChar()
        self.setTextCursor(cursor)

    def _append_to_current_line(self, text: str):
        """Append user-typed text to display."""
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(text)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    # ───────────────────────────────
    # Focus & visual state
    # ───────────────────────────────

    def update_active_state(self, is_active: bool):
        """Update visual appearance for active pane."""
        self.is_pane_active = is_active
        self.setProperty("active", str(is_active).lower())

        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def mousePressEvent(self, event):
        """Click to activate pane."""
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.pane_id)
        super().mousePressEvent(event)
