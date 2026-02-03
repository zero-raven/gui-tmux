"""
Data models for Terminal Multiplexer with Job Control
Represents jobs, panes, and sessions in the system
"""

from enum import Enum
from dataclasses import dataclass
from typing import Optional
import time


class JobState(Enum):
    """Job state machine states"""
    CREATED = "created"
    RUNNING = "running"
    SUSPENDED = "suspended"
    DETACHED = "detached"
    TERMINATED = "terminated"


@dataclass
class Job:
    """
    Represents a job (process) in the system.
    
    Attributes:
        job_id: Unique job identifier
        command: Command string that was executed
        pid: Process ID
        state: Current job state (FSM)
        start_time: When job was created (Unix timestamp)
        cpu_time: Accumulated CPU time (seconds)
        pane_id: Associated pane (None if detached)
        is_foreground: Whether this job receives keyboard input
    """
    job_id: int
    command: str
    pid: int
    state: JobState
    start_time: float
    cpu_time: float = 0.0
    pane_id: Optional[int] = None
    is_foreground: bool = False
    
    def runtime(self) -> float:
        """Calculate total runtime in seconds"""
        if self.state == JobState.TERMINATED:
            return self.cpu_time
        return time.time() - self.start_time
    
    def is_active(self) -> bool:
        """Check if job is in an active state"""
        return self.state in [JobState.RUNNING, JobState.SUSPENDED]


@dataclass
class Pane:
    """
    Represents a terminal pane in the GUI.
    
    Attributes:
        pane_id: Unique pane identifier
        pty_master: File descriptor for PTY master side
        job_id: Associated job ID
        output_buffer: Accumulated output text
        is_active: Whether this is the currently focused pane
        session_id: Parent session ID
    """
    pane_id: int
    pty_master: int
    job_id: int
    output_buffer: str
    is_active: bool
    session_id: int
    
    def append_output(self, text: str):
        """Append output to buffer (with size limit)"""
        self.output_buffer += text
        # Keep last 10000 characters to prevent memory issues
        if len(self.output_buffer) > 10000:
            self.output_buffer = self.output_buffer[-10000:]


@dataclass
class Session:
    """
    Represents a session grouping multiple jobs/panes.
    
    Attributes:
        session_id: Unique session identifier
        name: Human-readable session name
        job_ids: List of job IDs in this session
        creation_time: When session was created
        leader_job_id: First job in session (session leader)
    """
    session_id: int
    name: str
    job_ids: list[int]
    creation_time: float
    leader_job_id: Optional[int] = None
    
    def add_job(self, job_id: int):
        """Add job to session"""
        if job_id not in self.job_ids:
            self.job_ids.append(job_id)
            if self.leader_job_id is None:
                self.leader_job_id = job_id
    
    def remove_job(self, job_id: int):
        """Remove job from session"""
        if job_id in self.job_ids:
            self.job_ids.remove(job_id)


# State transition validation
VALID_TRANSITIONS = {
    JobState.CREATED: [JobState.RUNNING, JobState.TERMINATED],
    JobState.RUNNING: [JobState.SUSPENDED, JobState.DETACHED, JobState.TERMINATED],
    JobState.SUSPENDED: [JobState.RUNNING, JobState.DETACHED, JobState.TERMINATED],
    JobState.DETACHED: [JobState.RUNNING, JobState.TERMINATED],
    JobState.TERMINATED: []  # Terminal state
}


def is_valid_transition(from_state: JobState, to_state: JobState) -> bool:
    """Check if state transition is valid"""
    return to_state in VALID_TRANSITIONS.get(from_state, [])
