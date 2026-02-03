"""
Session Manager - Session grouping and management
Groups related jobs and handles detach/attach operations
"""

from typing import Dict, Optional, List
from core.models import Session
import time


class SessionManager:
    """
    Manages sessions (groups of related jobs/panes).
    
    Sessions provide:
    1. Logical grouping of related jobs
    2. Context for detach/reattach operations
    3. Similar to Unix sessions (process groups)
    
    In Unix:
    - A session is a collection of process groups
    - Has a controlling terminal
    - Session leader is first process
    
    In our system:
    - Session groups panes and their jobs
    - First job is session leader
    - Sessions can outlive panes (detached jobs)
    """
    
    def __init__(self):
        self._sessions: Dict[int, Session] = {}
        self._next_session_id = 1
    
    def create_session(self, name: str = None) -> Session:
        """
        Create a new session.
        
        Args:
            name: Optional human-readable name
        
        Returns:
            Created Session object
        """
        if name is None:
            name = f"Session {self._next_session_id}"
        
        session = Session(
            session_id=self._next_session_id,
            name=name,
            job_ids=[],
            creation_time=time.time()
        )
        
        self._sessions[session.session_id] = session
        self._next_session_id += 1
        
        return session
    
    def get_session(self, session_id: int) -> Optional[Session]:
        """Get session by ID"""
        return self._sessions.get(session_id)
    
    def get_all_sessions(self) -> List[Session]:
        """Get all sessions"""
        return list(self._sessions.values())
    
    def add_job_to_session(self, session_id: int, job_id: int) -> bool:
        """
        Add job to session.
        
        Args:
            session_id: Target session
            job_id: Job to add
        
        Returns:
            True if successful
        """
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.add_job(job_id)
        return True
    
    def remove_job_from_session(self, session_id: int, job_id: int) -> bool:
        """
        Remove job from session.
        
        Called when job is terminated or moved to another session.
        """
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.remove_job(job_id)
        return True
    
    def delete_session(self, session_id: int) -> bool:
        """
        Delete a session.
        
        Should only be called when session has no active jobs.
        """
        session = self.get_session(session_id)
        if not session:
            return False
        
        if len(session.job_ids) > 0:
            print(f"Cannot delete session {session_id}: still has jobs")
            return False
        
        del self._sessions[session_id]
        return True
    
    def get_session_for_job(self, job_id: int) -> Optional[Session]:
        """Find which session contains a job"""
        for session in self._sessions.values():
            if job_id in session.job_ids:
                return session
        return None
    
    def rename_session(self, session_id: int, new_name: str) -> bool:
        """Rename a session"""
        session = self.get_session(session_id)
        if not session:
            return False
        
        session.name = new_name
        return True
