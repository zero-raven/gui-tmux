"""
Job Manager - Core job control logic
Manages job table, state machine, and foreground enforcement
"""

from typing import Dict, Optional, List
from core.models import Job, JobState, is_valid_transition
import time


class JobManager:
    """
    Manages all jobs in the system.
    
    Responsibilities:
    1. Maintain job table (all jobs and their states)
    2. Enforce job state machine transitions
    3. Foreground job enforcement (only one at a time)
    4. Job lifecycle management
    
    This demonstrates OS job control concepts:
    - Job table (similar to kernel process table)
    - Foreground/background distinction
    - State machine for job lifecycle
    - Job accounting (runtime tracking)
    """
    
    def __init__(self):
        self._jobs: Dict[int, Job] = {}
        self._next_job_id = 1
        self._foreground_job_id: Optional[int] = None
    
    def create_job(self, command: str, pid: int, pane_id: int) -> Job:
        """
        Create a new job in CREATED state.
        
        Args:
            command: Command string
            pid: Process ID
            pane_id: Associated pane ID
        
        Returns:
            Created Job object
        """
        job = Job(
            job_id=self._next_job_id,
            command=command,
            pid=pid,
            state=JobState.CREATED,
            start_time=time.time(),
            pane_id=pane_id,
            is_foreground=False
        )
        
        self._jobs[job.job_id] = job
        self._next_job_id += 1
        
        return job
    
    def get_job(self, job_id: int) -> Optional[Job]:
        """Get job by ID"""
        return self._jobs.get(job_id)
    
    def get_all_jobs(self) -> List[Job]:
        """Get all jobs"""
        return list(self._jobs.values())
    
    def get_jobs_by_state(self, state: JobState) -> List[Job]:
        """Get all jobs in a specific state"""
        return [job for job in self._jobs.values() if job.state == state]
    
    def transition_job(self, job_id: int, new_state: JobState) -> bool:
        """
        Transition job to new state.
        
        Validates state transition according to FSM.
        
        State Machine:
        CREATED → RUNNING
        RUNNING → SUSPENDED, DETACHED, TERMINATED
        SUSPENDED → RUNNING, DETACHED, TERMINATED
        DETACHED → RUNNING, TERMINATED
        TERMINATED → (terminal state)
        
        Returns:
            True if transition successful, False otherwise
        """
        job = self.get_job(job_id)
        if not job:
            return False
        
        # Validate transition
        if not is_valid_transition(job.state, new_state):
            print(f"Invalid transition: {job.state} -> {new_state}")
            return False
        
        # Update state
        old_state = job.state
        job.state = new_state
        
        # Handle state-specific logic
        if new_state == JobState.TERMINATED:
            # Job is done, remove from foreground if needed
            if job.is_foreground:
                job.is_foreground = False
                self._foreground_job_id = None
        
        elif new_state == JobState.DETACHED:
            # Detached jobs are no longer foreground
            if job.is_foreground:
                job.is_foreground = False
                self._foreground_job_id = None
            job.pane_id = None
        
        print(f"Job {job_id} transitioned: {old_state.value} → {new_state.value}")
        return True
    
    def set_foreground(self, job_id: int) -> bool:
        """
        Set job as foreground (receives keyboard input).
        
        Foreground enforcement:
        - Only ONE job can be foreground at a time
        - Setting a job to foreground backgrounds all others
        - Similar to Unix terminal foreground process group
        
        Args:
            job_id: Job to set as foreground
        
        Returns:
            True if successful, False otherwise
        """
        job = self.get_job(job_id)
        if not job or not job.is_active():
            return False
        
        # Background current foreground job
        if self._foreground_job_id and self._foreground_job_id != job_id:
            old_fg_job = self.get_job(self._foreground_job_id)
            if old_fg_job:
                old_fg_job.is_foreground = False
        
        # Set new foreground job
        job.is_foreground = True
        self._foreground_job_id = job_id
        
        print(f"Job {job_id} set to foreground")
        return True
    
    def get_foreground_job(self) -> Optional[Job]:
        """Get the current foreground job"""
        if self._foreground_job_id:
            return self.get_job(self._foreground_job_id)
        return None
    
    def suspend_job(self, job_id: int) -> bool:
        """
        Suspend a running job.
        
        Similar to Ctrl+Z in Unix shells (SIGTSTP).
        In our implementation, we stop polling output.
        """
        job = self.get_job(job_id)
        if not job or job.state != JobState.RUNNING:
            return False
        
        return self.transition_job(job_id, JobState.SUSPENDED)
    
    def resume_job(self, job_id: int) -> bool:
        """
        Resume a suspended job.
        
        Similar to 'fg' command in Unix shells (SIGCONT).
        """
        job = self.get_job(job_id)
        if not job or job.state != JobState.SUSPENDED:
            return False
        
        return self.transition_job(job_id, JobState.RUNNING)
    
    def detach_job(self, job_id: int) -> bool:
        """
        Detach job from its pane.
        
        Job continues running in background without visible pane.
        Can be reattached later to a new pane.
        """
        job = self.get_job(job_id)
        if not job or not job.is_active():
            return False
        
        return self.transition_job(job_id, JobState.DETACHED)
    
    def attach_job(self, job_id: int, pane_id: int) -> bool:
        """
        Attach a detached job to a pane.
        
        Args:
            job_id: Job to attach
            pane_id: Target pane ID
        
        Returns:
            True if successful
        """
        job = self.get_job(job_id)
        if not job or job.state != JobState.DETACHED:
            return False
        
        job.pane_id = pane_id
        return self.transition_job(job_id, JobState.RUNNING)
    
    def terminate_job(self, job_id: int) -> bool:
        """Mark job as terminated"""
        return self.transition_job(job_id, JobState.TERMINATED)
    
    def cleanup_terminated_jobs(self):
        """Remove old terminated jobs from table"""
        terminated_ids = [
            job_id for job_id, job in self._jobs.items()
            if job.state == JobState.TERMINATED and job.runtime() > 60
        ]
        
        for job_id in terminated_ids:
            del self._jobs[job_id]
    
    def get_job_statistics(self, job_id: int) -> Optional[dict]:
        """Get statistics for a job"""
        job = self.get_job(job_id)
        if not job:
            return None
        
        return {
            'job_id': job.job_id,
            'command': job.command,
            'pid': job.pid,
            'state': job.state.value,
            'runtime': job.runtime(),
            'is_foreground': job.is_foreground,
            'pane_id': job.pane_id
        }
