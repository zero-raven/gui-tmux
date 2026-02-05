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
    1. Maintain job table
    2. Enforce job state machine transitions
    3. Enforce single foreground job
    4. Track job lifecycle and runtime
    """

    def __init__(self):
        self._jobs: Dict[int, Job] = {}
        self._next_job_id = 1
        self._foreground_job_id: Optional[int] = None

    # ------------------------------------------------------------------
    # Job creation / lookup
    # ------------------------------------------------------------------

    def create_job(self, command: str, pid: int, pane_id: Optional[int]) -> Job:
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
        return self._jobs.get(job_id)

    def get_all_jobs(self) -> List[Job]:
        return list(self._jobs.values())

    def get_jobs_by_state(self, state: JobState) -> List[Job]:
        return [j for j in self._jobs.values() if j.state == state]

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------

    def transition_job(self, job_id: int, new_state: JobState) -> bool:
        job = self.get_job(job_id)
        if not job:
            return False

        if not is_valid_transition(job.state, new_state):
            print(f"Invalid transition: {job.state} -> {new_state}")
            return False

        old_state = job.state
        job.state = new_state

        # ---------- state side effects ----------
        if new_state in (JobState.SUSPENDED, JobState.DETACHED, JobState.TERMINATED):
            if job.is_foreground:
                job.is_foreground = False
                self._foreground_job_id = None

        if new_state == JobState.DETACHED:
            job.pane_id = None

        if new_state == JobState.TERMINATED:
            job.pane_id = None

        print(f"Job {job_id} transitioned: {old_state.value} → {new_state.value}")
        return True

    # ------------------------------------------------------------------
    # Foreground handling
    # ------------------------------------------------------------------

    def set_foreground(self, job_id: int) -> bool:
        job = self.get_job(job_id)
        if not job or job.state != JobState.RUNNING:
            return False

        # remove old foreground
        if self._foreground_job_id:
            old = self.get_job(self._foreground_job_id)
            if old:
                old.is_foreground = False

        job.is_foreground = True
        self._foreground_job_id = job_id
        return True

    def get_foreground_job(self) -> Optional[Job]:
        if self._foreground_job_id:
            return self.get_job(self._foreground_job_id)
        return None

    # ------------------------------------------------------------------
    # Job control operations
    # ------------------------------------------------------------------

    def suspend_job(self, job_id: int) -> bool:
        job = self.get_job(job_id)
        if not job or job.state != JobState.RUNNING:
            return False
        return self.transition_job(job_id, JobState.SUSPENDED)

    def resume_job(self, job_id: int) -> bool:
        job = self.get_job(job_id)
        if not job or job.state != JobState.SUSPENDED:
            return False
        return self.transition_job(job_id, JobState.RUNNING)

    def detach_job(self, job_id: int) -> bool:
        job = self.get_job(job_id)
        if not job or job.state not in (JobState.RUNNING, JobState.SUSPENDED):
            return False
        return self.transition_job(job_id, JobState.DETACHED)

    def attach_job(self, job_id: int, pane_id: int) -> bool:
        job = self.get_job(job_id)
        if not job or job.state != JobState.DETACHED:
            return False

        job.pane_id = pane_id
        return self.transition_job(job_id, JobState.RUNNING)

    def terminate_job(self, job_id: int) -> bool:
        return self.transition_job(job_id, JobState.TERMINATED)

    # ------------------------------------------------------------------
    # Cleanup / stats
    # ------------------------------------------------------------------

    def cleanup_terminated_jobs(self):
        now = time.time()
        to_delete = [
            jid for jid, job in self._jobs.items()
            if job.state == JobState.TERMINATED and (now - job.start_time) > 60
        ]
        for jid in to_delete:
            del self._jobs[jid]

    def get_job_statistics(self, job_id: int) -> Optional[dict]:
        job = self.get_job(job_id)
        if not job:
            return None

        return {
            "job_id": job.job_id,
            "command": job.command,
            "pid": job.pid,
            "state": job.state.value,
            "runtime": job.runtime(),
            "is_foreground": job.is_foreground,
            "pane_id": job.pane_id
        }
