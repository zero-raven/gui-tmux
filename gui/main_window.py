"""
Main Window - Terminal Multiplexer GUI
Integrates all components: PTY layer, job control, and GUI
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QSplitter, QGridLayout,
    QInputDialog, QMessageBox, QStatusBar
)
from PySide6.QtCore import Qt, QTimer, Signal, Slot

from gui.pane_widget import TerminalPane
from gui.job_tree import JobTreeWidget
from gui.styles import get_main_stylesheet, COLORS
from gui.ansi_filter import strip_ansi

from core.job_manager import JobManager
from core.session_manager import SessionManager
from core.pane_manager import PaneManager
from core.models import JobState

from pty_layer.pty_process import PTYProcess
from pty_layer.output_poller import OutputPoller


class MainWindow(QMainWindow):
    """
    Main application window.
    """

    output_ready = Signal(int, str)  # pane_id, output

    def __init__(self):
        super().__init__()

        # Core managers
        self.job_manager = JobManager()
        self.session_manager = SessionManager()
        self.pane_manager = PaneManager()
        self.output_poller = OutputPoller()

        # Track PTY processes and pane widgets
        self.pty_processes = {}   # pane_id -> PTYProcess
        self.pane_widgets = {}    # pane_id -> TerminalPane

        self.selected_pane_id = None
        self.selected_job_id = None

        # UI setup
        self._init_ui()

        # Start poller and connect signal
        self.output_ready.connect(self._update_pane_output)
        self.output_poller.start()

        # Initial session + pane
        self._create_initial_pane()

        # Status timer
        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self._update_status)
        self.status_timer.start(1000)

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _init_ui(self):
        self.setWindowTitle("Terminal Multiplexer with Job Control")
        self.setGeometry(100, 100, 1200, 800)
        self.setStyleSheet(get_main_stylesheet())

        central = QWidget(self)
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        main_layout.addWidget(self._create_toolbar())

        splitter = QSplitter(Qt.Horizontal, self)

        # Job tree
        self.job_tree = JobTreeWidget()
        self.job_tree.pane_selected.connect(self._on_pane_selected)
        self.job_tree.job_selected.connect(self._on_job_selected)
        splitter.addWidget(self.job_tree)

        # Pane area
        pane_area = QWidget()
        self.pane_layout = QGridLayout(pane_area)
        self.pane_layout.setSpacing(8)
        self.pane_layout.setContentsMargins(8, 8, 8, 8)
        splitter.addWidget(pane_area)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        main_layout.addWidget(splitter)

        main_layout.addWidget(self._create_control_panel())

        self.status_bar = QStatusBar(self)
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel("Ready")
        self.status_bar.addPermanentWidget(self.status_label)

    def _create_toolbar(self) -> QWidget:
        toolbar = QWidget()
        toolbar.setMaximumHeight(50)
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(8, 8, 8, 8)

        btn_new_pane = QPushButton("+ New Pane")
        btn_new_pane.setProperty("type", "primary")
        btn_new_pane.clicked.connect(self._on_new_pane)
        layout.addWidget(btn_new_pane)

        btn_close_pane = QPushButton("× Close Pane")
        btn_close_pane.clicked.connect(self._on_close_pane)
        layout.addWidget(btn_close_pane)

        layout.addStretch()

        title = QLabel("Terminal Multiplexer")
        title.setStyleSheet(
            f"font-size:14pt;font-weight:bold;color:{COLORS['text_primary']};"
        )
        layout.addWidget(title)

        layout.addStretch()
        return toolbar

    def _create_control_panel(self) -> QWidget:
        panel = QWidget()
        panel.setMaximumHeight(80)
        panel.setStyleSheet(
            f"background-color:{COLORS['bg_widget']};"
            f"border-top:1px solid {COLORS['border_inactive']};"
        )

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 12, 12, 12)

        self.job_info_label = QLabel("No job selected")
        self.job_info_label.setProperty("type", "secondary")
        layout.addWidget(self.job_info_label)

        btn_layout = QHBoxLayout()

        self.btn_suspend = QPushButton("⏸ Suspend")
        self.btn_suspend.clicked.connect(self._on_suspend)
        btn_layout.addWidget(self.btn_suspend)

        self.btn_resume = QPushButton("▶ Resume")
        self.btn_resume.clicked.connect(self._on_resume)
        btn_layout.addWidget(self.btn_resume)

        self.btn_detach = QPushButton("🔄 Detach")
        self.btn_detach.clicked.connect(self._on_detach)
        btn_layout.addWidget(self.btn_detach)

        self.btn_kill = QPushButton("⏹ Kill")
        self.btn_kill.setProperty("type", "danger")
        self.btn_kill.clicked.connect(self._on_kill)
        btn_layout.addWidget(self.btn_kill)

        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self._update_control_buttons()
        return panel

    # ------------------------------------------------------------------
    # Pane / Job creation
    # ------------------------------------------------------------------

    def _create_initial_pane(self):
        session = self.session_manager.create_session("Session 1")
        self.job_tree.add_session(session.session_id, session.name)
        self._create_pane_with_command("/bin/bash", session.session_id)

    def _create_pane_with_command(self, command: str, session_id: int):
        try:
            pty_proc = PTYProcess(command)
            master_fd, pid = pty_proc.spawn()

            job = self.job_manager.create_job(command, pid, pane_id=None)
            self.job_manager.transition_job(job.job_id, JobState.RUNNING)

            pane = self.pane_manager.create_pane(master_fd, job.job_id, session_id)
            job.pane_id = pane.pane_id

            self.pty_processes[pane.pane_id] = pty_proc

            pane_widget = TerminalPane(pane.pane_id)
            pane_widget.clicked.connect(self._on_pane_clicked)
            pane_widget.line_submitted.connect(self._on_line_submitted)
            self.pane_widgets[pane.pane_id] = pane_widget

            num = len(self.pane_widgets)
            row, col = (num - 1) // 2, (num - 1) % 2
            self.pane_layout.addWidget(pane_widget, row, col)

            self.output_poller.register_pty(
                pane.pane_id,
                master_fd,
                lambda pid, out: self.output_ready.emit(pid, out),
            )

            self.job_tree.add_pane(
                pane.pane_id,
                session_id,
                job.job_id,
                command,
                pid,
                job.state.value,
            )
            self.session_manager.add_job_to_session(session_id, job.job_id)

            if num == 1:
                self._activate_pane(pane.pane_id)

            self.status_label.setText(f"Created pane {pane.pane_id} (PID {pid})")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to create pane: {e}")

    # ------------------------------------------------------------------
    # Foreground / activation
    # ------------------------------------------------------------------

    def _activate_pane(self, pane_id: int):
        pane = self.pane_manager.get_pane(pane_id)
        if not pane:
            return

        self.pane_manager.set_active_pane(pane_id)
        self.job_manager.set_foreground(pane.job_id)

        for pid, widget in self.pane_widgets.items():
            widget.update_active_state(pid == pane_id)
            self.job_tree.update_pane_active(pid, pid == pane_id)

        self.selected_pane_id = pane_id
        self.selected_job_id = pane.job_id
        self._update_job_info()
        self._update_control_buttons()

    # ------------------------------------------------------------------
    # Input / Output
    # ------------------------------------------------------------------

    @Slot(int, str)
    def _on_line_submitted(self, pane_id: int, line: str):
        active = self.pane_manager.get_active_pane()
        if not active or active.pane_id != pane_id:
            return

        job = self.job_manager.get_job(active.job_id)
        if not job or not job.is_foreground:
            return

        pty_proc = self.pty_processes.get(pane_id)
        if pty_proc:
            pty_proc.write_input(line + "\n")

    @Slot(int, str)
    def _update_pane_output(self, pane_id: int, output: str):
        widget = self.pane_widgets.get(pane_id)
        if widget:
            widget.append_output(strip_ansi(output))
        self.pane_manager.append_output(pane_id, output)

    # ------------------------------------------------------------------
    # Event handlers (buttons / tree)
    # ------------------------------------------------------------------

    def _on_new_pane(self):
        cmd, ok = QInputDialog.getText(self, "New Pane", "Enter command:", text="/bin/bash")
        if ok and cmd:
            sessions = self.session_manager.get_all_sessions()
            if sessions:
                self._create_pane_with_command(cmd, sessions[0].session_id)

    def _on_close_pane(self):
        if not self.selected_pane_id:
            QMessageBox.information(self, "Info", "No pane selected")
            return

        pane = self.pane_manager.get_pane(self.selected_pane_id)
        if not pane:
            return

        pty = self.pty_processes.pop(self.selected_pane_id, None)
        if pty:
            pty.cleanup()

        self.output_poller.unregister_pty(self.selected_pane_id)
        self.job_manager.terminate_job(pane.job_id)

        widget = self.pane_widgets.pop(self.selected_pane_id, None)
        if widget:
            self.pane_layout.removeWidget(widget)
            widget.deleteLater()

        self.job_tree.remove_pane(self.selected_pane_id)
        self.pane_manager.delete_pane(self.selected_pane_id)

        self.selected_pane_id = None
        self._update_job_info()
        self._update_control_buttons()

    def _on_pane_clicked(self, pane_id: int):
        self._activate_pane(pane_id)

    def _on_pane_selected(self, pane_id: int):
        self._activate_pane(pane_id)

    def _on_job_selected(self, job_id: int):
        self.selected_job_id = job_id
        job = self.job_manager.get_job(job_id)
        if job and job.pane_id:
            self.selected_pane_id = job.pane_id
        self._update_job_info()
        self._update_control_buttons()

    # ------------------------------------------------------------------
    # Job control buttons
    # ------------------------------------------------------------------

    def _on_suspend(self):
        if self.selected_job_id:
            job = self.job_manager.get_job(self.selected_job_id)
            if job and job.state == JobState.RUNNING:
                self.job_manager.suspend_job(job.job_id)
                if job.pane_id:
                    self.output_poller.suspend_pty(job.pane_id)
                self._update_control_buttons()

    def _on_resume(self):
        if self.selected_job_id:
            job = self.job_manager.get_job(self.selected_job_id)
            if job and job.state == JobState.SUSPENDED:
                self.job_manager.resume_job(job.job_id)
                if job.pane_id:
                    self.output_poller.resume_pty(job.pane_id)
                self._update_control_buttons()

    def _on_detach(self):
        if not self.selected_job_id:
            return

        job = self.job_manager.get_job(self.selected_job_id)
        if not job or not job.is_active():
            return

        self.job_manager.detach_job(job.job_id)

        if job.pane_id:
            pane_id = job.pane_id
            self.output_poller.unregister_pty(pane_id)

            widget = self.pane_widgets.pop(pane_id, None)
            if widget:
                self.pane_layout.removeWidget(widget)
                widget.deleteLater()

            self.job_tree.remove_pane(pane_id)
            self.pane_manager.delete_pane(pane_id)

        self.job_tree.add_detached_job(job.job_id, job.command, "detached")
        self.selected_pane_id = None
        self._update_job_info()
        self._update_control_buttons()

    def _on_kill(self):
        if not self.selected_pane_id:
            return
        if QMessageBox.question(self, "Confirm", "Kill this job?") == QMessageBox.Yes:
            self._on_close_pane()

    # ------------------------------------------------------------------
    # Status / cleanup
    # ------------------------------------------------------------------

    def _update_job_info(self):
        if not self.selected_job_id:
            self.job_info_label.setText("No job selected")
            return

        job = self.job_manager.get_job(self.selected_job_id)
        if not job:
            self.job_info_label.setText("Job not found")
            return

        mins, secs = divmod(int(job.runtime()), 60)
        self.job_info_label.setText(
            f"Job #{job.job_id} | PID {job.pid} | "
            f"{job.command[:30]} | "
            f"{mins:02d}:{secs:02d} | "
            f"{job.state.value.upper()}"
        )

    def _update_control_buttons(self):
        job = self.job_manager.get_job(self.selected_job_id) if self.selected_job_id else None
        self.btn_suspend.setEnabled(bool(job and job.state == JobState.RUNNING))
        self.btn_resume.setEnabled(bool(job and job.state == JobState.SUSPENDED))
        self.btn_detach.setEnabled(bool(job and job.is_active()))
        self.btn_kill.setEnabled(bool(job and job.is_active()))

    def _update_status(self):
        self.status_label.setText(
            f"Jobs: {len(self.job_manager.get_all_jobs())} | "
            f"Running: {len(self.job_manager.get_jobs_by_state(JobState.RUNNING))} | "
            f"Panes: {len(self.pane_widgets)}"
        )

    def closeEvent(self, event):
        self.output_poller.stop()
        for p in self.pty_processes.values():
            p.cleanup()
        event.accept()
