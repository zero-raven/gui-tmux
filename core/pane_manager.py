"""
Pane Manager - Pane lifecycle and focus management
Manages terminal panes and active pane tracking
"""

from typing import Dict, Optional, List
from core.models import Pane


class PaneManager:
    """
    Manages terminal panes in the GUI.
    
    Responsibilities:
    1. Track all panes and their PTY masters
    2. Manage active pane (focus)
    3. Coordinate with JobManager for foreground enforcement
    
    Key concept:
    - Only ONE pane is active at a time
    - Active pane = foreground job = receives input
    - This simulates Unix terminal foreground process group
    """
    
    def __init__(self):
        self._panes: Dict[int, Pane] = {}
        self._next_pane_id = 1
        self._active_pane_id: Optional[int] = None
    
    def create_pane(self, pty_master: int, job_id: int, session_id: int) -> Pane:
        """
        Create a new pane.
        
        Args:
            pty_master: PTY master file descriptor
            job_id: Associated job ID
            session_id: Parent session ID
        
        Returns:
            Created Pane object
        """
        pane = Pane(
            pane_id=self._next_pane_id,
            pty_master=pty_master,
            job_id=job_id,
            output_buffer="",
            is_active=False,
            session_id=session_id
        )
        
        self._panes[pane.pane_id] = pane
        self._next_pane_id += 1
        
        # If this is the first pane, make it active
        if self._active_pane_id is None:
            self.set_active_pane(pane.pane_id)
        
        return pane
    
    def get_pane(self, pane_id: int) -> Optional[Pane]:
        """Get pane by ID"""
        return self._panes.get(pane_id)
    
    def get_pane_by_job(self, job_id: int) -> Optional[Pane]:
        """Find pane associated with a job"""
        for pane in self._panes.values():
            if pane.job_id == job_id:
                return pane
        return None
    
    def get_all_panes(self) -> List[Pane]:
        """Get all panes"""
        return list(self._panes.values())
    
    def get_panes_in_session(self, session_id: int) -> List[Pane]:
        """Get all panes in a session"""
        return [pane for pane in self._panes.values() if pane.session_id == session_id]
    
    def delete_pane(self, pane_id: int) -> bool:
        """
        Delete a pane.
        
        Should be called after job is terminated or detached.
        """
        pane = self.get_pane(pane_id)
        if not pane:
            return False
        
        # If this was the active pane, clear active status
        if self._active_pane_id == pane_id:
            self._active_pane_id = None
            
            # Try to activate another pane
            remaining_panes = [p for p in self._panes.values() if p.pane_id != pane_id]
            if remaining_panes:
                self.set_active_pane(remaining_panes[0].pane_id)
        
        del self._panes[pane_id]
        return True
    
    def set_active_pane(self, pane_id: int) -> bool:
        """
        Set the active pane (receives keyboard input).
        
        This demonstrates foreground enforcement:
        - Only one pane can be active
        - Active pane's job becomes foreground
        - Other panes are background
        
        Args:
            pane_id: Pane to activate
        
        Returns:
            True if successful
        """
        pane = self.get_pane(pane_id)
        if not pane:
            return False
        
        # Deactivate current active pane
        if self._active_pane_id and self._active_pane_id != pane_id:
            old_pane = self.get_pane(self._active_pane_id)
            if old_pane:
                old_pane.is_active = False
        
        # Activate new pane
        pane.is_active = True
        self._active_pane_id = pane_id
        
        return True
    
    def get_active_pane(self) -> Optional[Pane]:
        """Get the currently active pane"""
        if self._active_pane_id:
            return self.get_pane(self._active_pane_id)
        return None
    
    def append_output(self, pane_id: int, output: str):
        """
        Append output to pane's buffer.
        
        Called by output poller when new output is available.
        """
        pane = self.get_pane(pane_id)
        if pane:
            pane.append_output(output)
    
    def get_output(self, pane_id: int) -> str:
        """Get pane's output buffer"""
        pane = self.get_pane(pane_id)
        return pane.output_buffer if pane else ""
    
    def clear_output(self, pane_id: int):
        """Clear pane's output buffer"""
        pane = self.get_pane(pane_id)
        if pane:
            pane.output_buffer = ""
