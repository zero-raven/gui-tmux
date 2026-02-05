"""
Pane Manager - Pane lifecycle and focus management
Manages terminal panes and active pane tracking
"""

from typing import Dict, Optional, List
from core.models import Pane


class PaneManager:
    """
    Manages terminal panes in the GUI.

    Key invariants:
    - Pane IDs are unique and never reused
    - At most ONE pane is active at a time
    - Active pane == foreground job
    """

    def __init__(self):
        self._panes: Dict[int, Pane] = {}
        self._next_pane_id: int = 1
        self._active_pane_id: Optional[int] = None

    # ------------------------------------------------------------------
    # Creation / Lookup
    # ------------------------------------------------------------------

    def create_pane(self, pty_master: int, job_id: int, session_id: int) -> Pane:
        """
        Create a new pane.
        """
        pane = Pane(
            pane_id=self._next_pane_id,
            pty_master=pty_master,
            job_id=job_id,
            output_buffer="",
            is_active=False,
            session_id=session_id,
        )

        self._panes[pane.pane_id] = pane
        self._next_pane_id += 1

        # Auto-activate first pane only
        if self._active_pane_id is None:
            self.set_active_pane(pane.pane_id)

        return pane

    def get_pane(self, pane_id: int) -> Optional[Pane]:
        return self._panes.get(pane_id)

    def get_all_panes(self) -> List[Pane]:
        return list(self._panes.values())

    def get_panes_in_session(self, session_id: int) -> List[Pane]:
        return [p for p in self._panes.values() if p.session_id == session_id]

    def get_pane_by_job(self, job_id: int) -> Optional[Pane]:
        for pane in self._panes.values():
            if pane.job_id == job_id:
                return pane
        return None

    # ------------------------------------------------------------------
    # Active pane handling
    # ------------------------------------------------------------------

    def set_active_pane(self, pane_id: int) -> bool:
        pane = self.get_pane(pane_id)
        if not pane:
            return False

        # Deactivate old pane
        if self._active_pane_id and self._active_pane_id != pane_id:
            old = self.get_pane(self._active_pane_id)
            if old:
                old.is_active = False

        pane.is_active = True
        self._active_pane_id = pane_id
        return True

    def get_active_pane(self) -> Optional[Pane]:
        if self._active_pane_id is None:
            return None
        return self.get_pane(self._active_pane_id)

    # ------------------------------------------------------------------
    # Deletion / Detach safety
    # ------------------------------------------------------------------

    def delete_pane(self, pane_id: int) -> bool:
        pane = self.get_pane(pane_id)
        if not pane:
            return False

        was_active = pane.is_active
        del self._panes[pane_id]

        # Fix active pane if needed
        if was_active:
            self._active_pane_id = None
            remaining = list(self._panes.values())
            if remaining:
                self.set_active_pane(remaining[0].pane_id)

        return True

    # ------------------------------------------------------------------
    # Output buffering
    # ------------------------------------------------------------------

    def append_output(self, pane_id: int, output: str):
        pane = self.get_pane(pane_id)
        if pane:
            pane.append_output(output)

    def get_output(self, pane_id: int) -> str:
        pane = self.get_pane(pane_id)
        return pane.output_buffer if pane else ""

    def clear_output(self, pane_id: int):
        pane = self.get_pane(pane_id)
        if pane:
            pane.output_buffer = ""
