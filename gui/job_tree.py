"""
Job Tree Widget
Displays hierarchical view of sessions, panes, and jobs
"""

from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from core.models import JobState


def state_to_qcolor(state: str) -> QColor:
    """
    Convert job state to QColor.
    Qt requires QColor/QBrush, NOT strings.
    """
    state = state.lower()
    if state in ("running", "foreground"):
        return QColor("#4caf50")   # green
    elif state in ("paused", "stopped"):
        return QColor("#ff9800")   # orange
    elif state in ("background",):
        return QColor("#03a9f4")   # blue
    elif state in ("completed", "done"):
        return QColor("#9e9e9e")   # gray
    else:
        return QColor("#ffffff")   # default white


class JobTreeWidget(QTreeWidget):
    """
    Tree widget showing:
    - Sessions (top level)
      - Panes (second level)
        - Job info (displayed with pane)
    - Detached jobs section
    """

    # Signals
    pane_selected = Signal(int)  # pane_id
    job_selected = Signal(int)   # job_id

    def __init__(self, parent=None):
        super().__init__(parent)

        # Configure tree
        self.setHeaderLabels(["Jobs & Panes", "State"])
        self.setColumnWidth(0, 240)
        self.setRootIsDecorated(True)
        self.setAnimated(True)

        # Track items
        self.session_items = {}  # session_id -> QTreeWidgetItem
        self.pane_items = {}     # pane_id -> QTreeWidgetItem
        self.detached_root = None

        # Create detached jobs section
        self._create_detached_section()

        # Connect signals
        self.itemClicked.connect(self._on_item_clicked)

    def _create_detached_section(self):
        """Create 'Detached Jobs' root item"""
        self.detached_root = QTreeWidgetItem(self)
        self.detached_root.setText(0, "📦 Detached Jobs")
        self.detached_root.setExpanded(True)

    def add_session(self, session_id: int, name: str):
        """Add a session to the tree"""
        if session_id in self.session_items:
            return

        item = QTreeWidgetItem(self)
        item.setText(0, f"📁 {name}")
        item.setExpanded(True)
        item.setData(0, Qt.UserRole, {"type": "session", "id": session_id})

        self.session_items[session_id] = item

        # Ensure detached section stays at bottom
        self.takeTopLevelItem(self.indexOfTopLevelItem(self.detached_root))
        self.addTopLevelItem(self.detached_root)

    def add_pane(
        self,
        pane_id: int,
        session_id: int,
        job_id: int,
        command: str,
        pid: int,
        state: str,
    ):
        """Add a pane to its session"""
        if pane_id in self.pane_items:
            return

        session_item = self.session_items.get(session_id)
        if not session_item:
            return

        pane_item = QTreeWidgetItem(session_item)
        pane_item.setText(0, f"○ Pane {pane_id}")
        pane_item.setData(0, Qt.UserRole, {"type": "pane", "id": pane_id})

        job_item = QTreeWidgetItem(pane_item)
        job_item.setText(0, f"  Job #{job_id}: {command[:30]}")
        job_item.setText(1, state.upper())
        job_item.setForeground(1, state_to_qcolor(state))
        job_item.setData(0, Qt.UserRole, {"type": "job", "id": job_id})

        self.pane_items[pane_id] = pane_item
        pane_item.setExpanded(True)

    def add_detached_job(self, job_id: int, command: str, state: str):
        """Add a detached job to the detached section"""
        if not self.detached_root:
            return

        job_item = QTreeWidgetItem(self.detached_root)
        job_item.setText(0, f"Job #{job_id}: {command[:30]}")
        job_item.setText(1, state.upper())
        job_item.setForeground(1, state_to_qcolor(state))
        job_item.setData(0, Qt.UserRole, {"type": "detached_job", "id": job_id})

    def update_pane_active(self, pane_id: int, is_active: bool):
        """Update pane active indicator"""
        pane_item = self.pane_items.get(pane_id)
        if not pane_item:
            return

        indicator = "●" if is_active else "○"
        text = pane_item.text(0)
        if text.startswith(("●", "○")):
            pane_item.setText(0, f"{indicator}{text[1:]}")

    def update_job_state(self, job_id: int, state: str):
        """Update job state display"""
        color = state_to_qcolor(state)

        for pane_item in self.pane_items.values():
            for i in range(pane_item.childCount()):
                job_item = pane_item.child(i)
                data = job_item.data(0, Qt.UserRole)
                if data and data.get("type") == "job" and data.get("id") == job_id:
                    job_item.setText(1, state.upper())
                    job_item.setForeground(1, color)
                    return

        if self.detached_root:
            for i in range(self.detached_root.childCount()):
                job_item = self.detached_root.child(i)
                data = job_item.data(0, Qt.UserRole)
                if data and data.get("id") == job_id:
                    job_item.setText(1, state.upper())
                    job_item.setForeground(1, color)
                    return

    def remove_pane(self, pane_id: int):
        """Remove a pane from the tree"""
        pane_item = self.pane_items.pop(pane_id, None)
        if pane_item and pane_item.parent():
            pane_item.parent().removeChild(pane_item)

    def remove_session(self, session_id: int):
        """Remove a session from the tree"""
        session_item = self.session_items.pop(session_id, None)
        if session_item:
            index = self.indexOfTopLevelItem(session_item)
            if index >= 0:
                self.takeTopLevelItem(index)

    def clear_detached_jobs(self):
        """Clear all detached jobs"""
        if self.detached_root:
            self.detached_root.takeChildren()

    def _on_item_clicked(self, item, column):
        """Handle item click"""
        data = item.data(0, Qt.UserRole)
        if not data:
            return

        if data["type"] == "pane":
            self.pane_selected.emit(data["id"])
        elif data["type"] in ("job", "detached_job"):
            self.job_selected.emit(data["id"])
