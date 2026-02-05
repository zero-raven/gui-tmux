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
    """
    state = state.lower()
    if state == JobState.RUNNING.value:
        return QColor("#4caf50")   # green
    if state == JobState.SUSPENDED.value:
        return QColor("#ff9800")   # orange
    if state == JobState.DETACHED.value:
        return QColor("#03a9f4")   # blue
    if state == JobState.TERMINATED.value:
        return QColor("#9e9e9e")   # gray
    return QColor("#ffffff")


class JobTreeWidget(QTreeWidget):
    """
    Tree widget showing:
    - Sessions
      - Panes
        - Jobs
    - Detached jobs section
    """

    pane_selected = Signal(int)
    job_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setHeaderLabels(["Jobs & Panes", "State"])
        self.setColumnWidth(0, 240)
        self.setRootIsDecorated(True)
        self.setAnimated(True)

        self.session_items = {}
        self.pane_items = {}
        self.detached_root = None

        self._create_detached_section()
        self.itemClicked.connect(self._on_item_clicked)

    # ------------------------------------------------------------------
    # Sections
    # ------------------------------------------------------------------

    def _create_detached_section(self):
        self.detached_root = QTreeWidgetItem(self)
        self.detached_root.setText(0, "📦 Detached Jobs")
        self.detached_root.setExpanded(True)

    # ------------------------------------------------------------------
    # Adders
    # ------------------------------------------------------------------

    def add_session(self, session_id: int, name: str):
        if session_id in self.session_items:
            return

        item = QTreeWidgetItem(self)
        item.setText(0, f"📁 {name}")
        item.setExpanded(True)
        item.setData(0, Qt.UserRole, {"type": "session", "id": session_id})

        self.session_items[session_id] = item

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
        if not self.detached_root:
            return

        job_item = QTreeWidgetItem(self.detached_root)
        job_item.setText(0, f"Job #{job_id}: {command[:30]}")
        job_item.setText(1, state.upper())
        job_item.setForeground(1, state_to_qcolor(state))
        job_item.setData(0, Qt.UserRole, {"type": "detached_job", "id": job_id})

    # ------------------------------------------------------------------
    # Updates
    # ------------------------------------------------------------------

    def update_pane_active(self, pane_id: int, is_active: bool):
        pane_item = self.pane_items.get(pane_id)
        if not pane_item:
            return

        indicator = "●" if is_active else "○"
        text = pane_item.text(0)
        if text.startswith(("●", "○")):
            pane_item.setText(0, f"{indicator}{text[1:]}")

    def update_job_state(self, job_id: int, state: str):
        color = state_to_qcolor(state)

        for pane_item in self.pane_items.values():
            for i in range(pane_item.childCount()):
                job_item = pane_item.child(i)
                data = job_item.data(0, Qt.UserRole)
                if data and data["type"] == "job" and data["id"] == job_id:
                    job_item.setText(1, state.upper())
                    job_item.setForeground(1, color)
                    return

        if self.detached_root:
            for i in range(self.detached_root.childCount()):
                job_item = self.detached_root.child(i)
                data = job_item.data(0, Qt.UserRole)
                if data and data["id"] == job_id:
                    job_item.setText(1, state.upper())
                    job_item.setForeground(1, color)
                    return

    # ------------------------------------------------------------------
    # Removers
    # ------------------------------------------------------------------

    def remove_pane(self, pane_id: int):
        pane_item = self.pane_items.pop(pane_id, None)
        if pane_item and pane_item.parent():
            pane_item.parent().removeChild(pane_item)

    def clear_detached_jobs(self):
        if self.detached_root:
            self.detached_root.takeChildren()

    # ------------------------------------------------------------------
    # Interaction
    # ------------------------------------------------------------------

    def _on_item_clicked(self, item, column):
        data = item.data(0, Qt.UserRole)
        if not data:
            return

        if data["type"] == "pane":
            self.pane_selected.emit(data["id"])
        elif data["type"] in ("job", "detached_job"):
            self.job_selected.emit(data["id"])
