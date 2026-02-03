# Terminal Multiplexer with Job Control - Architecture Document

## Project Overview

A GUI-based terminal multiplexer demonstrating core Operating Systems concepts including process abstraction, pseudo-terminals, job control, and session management.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        GUI Layer                             │
│  - MainWindow (PySide6)                                      │
│  - Terminal Panes (QTextEdit widgets)                        │
│  - Job Control Dashboard                                     │
│  - Event capture (keyboard, mouse)                           │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                   Controller Layer                           │
│  - Event routing                                             │
│  - Pane focus management                                     │
│  - Command dispatch                                          │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                  Core Logic Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ JobManager   │  │SessionManager│  │  PaneManager │      │
│  │              │  │              │  │              │      │
│  │ - Job table  │  │ - Sessions   │  │ - Active pane│      │
│  │ - State FSM  │  │ - Attach/Det │  │ - Pane list  │      │
│  │ - FG enforce │  │              │  │              │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│            PTY / Process Abstraction Layer                   │
│  - PTY creation (pty.openpty)                                │
│  - Process spawning (subprocess with PTY)                    │
│  - Non-blocking I/O (select/threading)                       │
│  - Output buffering                                          │
└──────────────────────────────────────────────────────────────┘
```

---

## Core OS Concepts Demonstrated

### 1. Pseudo-Terminals (PTYs)

**What is a PTY?**
A pseudo-terminal is a software abstraction that emulates a physical terminal device. It consists of:
- **Master side**: Controlled by the terminal emulator (our application)
- **Slave side**: Connected to the running process (bash, ping, etc.)

**How it works:**
```
User types → GUI → Master PTY → Slave PTY → Process (stdin)
Process (stdout) → Slave PTY → Master PTY → GUI → Display
```

**Implementation:**
```python
import pty
import os

# Create PTY pair
master_fd, slave_fd = pty.openpty()

# Spawn process with slave as its terminal
process = subprocess.Popen(
    ['/bin/bash'],
    stdin=slave_fd,
    stdout=slave_fd,
    stderr=slave_fd,
    preexec_fn=os.setsid  # Create new session
)

# Close slave in parent (only child needs it)
os.close(slave_fd)

# Read from master to get process output
output = os.read(master_fd, 1024)
```

### 2. Process Abstraction

Each pane represents:
- One OS process (PID)
- One PTY (master/slave pair)
- One job in our job control system

### 3. Foreground vs Background Execution

**Foreground:**
- Active pane receives keyboard input
- Simulates Unix foreground process group
- Only ONE pane can be foreground at a time

**Background:**
- Inactive panes continue executing
- Input blocked (not sent to PTY master)
- Output continues to be read and displayed

### 4. Job Control

Jobs have states managed by a finite state machine:
```
CREATED → RUNNING → SUSPENDED → RUNNING
                  ↓          ↓
                DETACHED   TERMINATED
```

### 5. Session Abstraction

Sessions group related jobs and panes:
- Similar to Unix sessions (process groups)
- Detached jobs can be reattached to new panes
- Session leader concept (first pane)

---

## Detailed Component Design

### JobManager

**Responsibility:** Maintain job table and enforce state transitions

**Data Structure:**
```python
class Job:
    job_id: int
    command: str
    pid: int
    state: JobState  # RUNNING, SUSPENDED, DETACHED, TERMINATED
    start_time: float
    cpu_time: float
    pane_id: Optional[int]
    is_foreground: bool
```

**Job State Machine:**
```
         start()
CREATED --------→ RUNNING
                    ↓  ↑
        suspend()   ↓  ↑  resume()
                    ↓  ↑
                 SUSPENDED
                    ↓
        detach()    ↓
                    ↓
                 DETACHED ←─ Can reattach to new pane
                    
    RUNNING/SUSPENDED/DETACHED → TERMINATED (process dies)
```

**Foreground Enforcement:**
- Only one job can be foreground at a time
- Setting job A to foreground automatically backgrounds others
- Foreground job receives keyboard input

### SessionManager

**Responsibility:** Group jobs, handle attach/detach

**Data Structure:**
```python
class Session:
    session_id: int
    name: str
    job_ids: List[int]
    creation_time: float
    leader_job_id: int
```

**Operations:**
- `create_session()`: New session for new panes
- `detach_job(job_id)`: Remove job from pane, keep running
- `attach_job(job_id, pane_id)`: Attach detached job to pane

### PaneManager

**Responsibility:** Manage terminal panes and active pane

**Data Structure:**
```python
class Pane:
    pane_id: int
    pty_master: int  # File descriptor
    job_id: int
    output_buffer: str
    is_active: bool
    widget: QTextEdit  # GUI reference
```

**Active Pane Logic:**
- Only active pane highlighted in GUI
- Only active pane's job receives input
- Switching panes = changing foreground job

### PTY Layer

**Responsibility:** Low-level PTY and process management

**Operations:**
```python
def create_pty_process(command: str) -> Tuple[int, int, subprocess.Popen]:
    """
    Returns: (master_fd, slave_fd, process)
    """
    master_fd, slave_fd = pty.openpty()
    
    process = subprocess.Popen(
        command,
        shell=True,
        stdin=slave_fd,
        stdout=slave_fd,
        stderr=slave_fd,
        preexec_fn=os.setsid,
        start_new_session=True
    )
    
    os.close(slave_fd)  # Parent doesn't need slave
    return master_fd, process.pid, process
```

**Non-blocking I/O:**
```python
import select

def poll_pty_output(master_fd: int, timeout: float = 0.01) -> str:
    """
    Non-blocking read from PTY master
    """
    readable, _, _ = select.select([master_fd], [], [], timeout)
    if readable:
        try:
            return os.read(master_fd, 4096).decode('utf-8', errors='replace')
        except OSError:
            return ""
    return ""
```

---

## GUI Design

### Layout

```
┌──────────────────────────────────────────────────────────────┐
│  [Sessions ▼]  [+ New Pane]  [× Close Pane]    [Detach Job]  │
├─────────────────┬────────────────────────────────────────────┤
│                 │                                             │
│  Job/Pane Tree  │         Terminal Pane Area                  │
│                 │                                             │
│  📁 Session 1   │   ┌─────────────────┐ ┌─────────────────┐  │
│   ├─ Pane 1 ●   │   │ bash            │ │ ping 8.8.8.8    │  │
│   │   Job #1    │   │ $ ls            │ │ 64 bytes...     │  │
│   │   [RUNNING] │   │ file1.txt       │ │ 64 bytes...     │  │
│   │             │   │ file2.txt       │ │                 │  │
│   └─ Pane 2 ○   │   │ $█              │ │                 │  │
│       Job #2    │   └─────────────────┘ └─────────────────┘  │
│       [RUNNING] │                                             │
│                 │                                             │
│  📁 Detached    │                                             │
│   └─ Job #3    │                                             │
│      [DETACHED] │                                             │
├─────────────────┴────────────────────────────────────────────┤
│  Selected Job: #1 (PID: 1234) | Runtime: 00:45 | State: RUN  │
│  [⏸ Suspend] [▶ Resume] [🔄 Reattach] [⏹ Kill]              │
└──────────────────────────────────────────────────────────────┘
```

### Dark Theme Specifications

**Colors:**
- Background: `#1e1e1e` (dark gray)
- Pane background: `#252526`
- Active pane border: `#007acc` (blue)
- Inactive pane border: `#3e3e42`
- Text: `#d4d4d4`
- Accent (running): `#4ec9b0` (teal/green)
- Warning (suspended): `#ce9178` (orange)
- Error (terminated): `#f48771` (red)

**Fonts:**
- Terminal: `Consolas`, `Monaco`, or `DejaVu Sans Mono`
- UI: `Segoe UI`, `SF Pro`, or `Roboto`

---

## What is Real vs Simulated

### Real OS Behavior:
1. **PTY creation** - Uses actual `pty.openpty()` system call
2. **Process spawning** - Creates real processes via `fork/exec`
3. **Process groups** - Uses `os.setsid()` for session creation
4. **Non-blocking I/O** - Uses `select()` system call
5. **Process signals** - Can send real SIGSTOP/SIGCONT/SIGTERM

### Simulated Behavior:
1. **Foreground enforcement** - We control input routing (not kernel)
2. **Freeze/Resume** - We pause/resume polling (not true SIGSTOP)
3. **Job table** - User-space data structure (not kernel job table)
4. **Session management** - Application-level abstraction

---

## Relationship to tmux and Unix Job Control

### Similar to tmux:
- Multiple terminal panes in one window
- PTY-backed panes (real terminals)
- Detach/reattach functionality
- Session concept

### Different from tmux:
- **tmux**: Terminal multiplexer in terminal (uses ncurses)
- **Our project**: GUI application (uses Qt/PySide)
- **tmux**: Keybinding-based control
- **Our project**: Button/mouse-based control

### Similar to Unix Job Control (bash jobs):
- Foreground/background job concept
- Job suspension (Ctrl+Z equivalent)
- Job listing (`jobs` command equivalent)
- Bringing jobs to foreground (`fg` equivalent)

### Different from Unix Job Control:
- **Unix**: Shell built-in, terminal-based
- **Our project**: GUI application
- **Unix**: Keybinding (Ctrl+Z, Ctrl+C)
- **Our project**: GUI buttons
- **Unix**: Terminal signals (SIGTSTP, SIGCONT)
- **Our project**: Polling control

---

## Key Implementation Challenges

### 1. Input Routing
**Challenge:** Ensure only foreground pane receives keyboard input

**Solution:**
```python
def on_key_press(self, event):
    active_pane = self.pane_manager.get_active_pane()
    if active_pane and active_pane.job.is_foreground:
        os.write(active_pane.pty_master, event.text().encode())
```

### 2. Output Polling
**Challenge:** Read from multiple PTYs without blocking

**Solution:** Use threading or event loop with `select()`
```python
def output_poller_thread(self):
    while self.running:
        for pane in self.active_panes:
            if not pane.is_suspended:
                output = poll_pty_output(pane.pty_master)
                if output:
                    self.update_pane_display(pane, output)
        time.sleep(0.01)  # 10ms polling interval
```

### 3. Process Cleanup
**Challenge:** Clean up zombie processes

**Solution:**
```python
def cleanup_terminated_job(self, job_id):
    job = self.jobs[job_id]
    try:
        os.waitpid(job.pid, os.WNOHANG)  # Reap zombie
        os.close(job.pty_master)         # Close PTY
    except (OSError, ProcessLookupError):
        pass
    job.state = JobState.TERMINATED
```

---

## Testing Strategy

### Manual Testing Scenarios:

1. **Basic execution:** Start bash in pane, run `ls`, verify output
2. **Interactive commands:** Run `python` REPL, verify interactive input/output
3. **Long-running:** Start `ping 8.8.8.8`, verify continuous output
4. **Foreground switching:** Create 2 panes, verify only active receives input
5. **Suspend/Resume:** Suspend pane, verify output stops, resume, verify continues
6. **Detach/Reattach:** Detach running job, verify continues, reattach to new pane
7. **Job termination:** Kill process, verify cleanup and state update

### Edge Cases:

- Process exits immediately
- Process produces massive output
- Process requires terminal size (fix with `ioctl` to set window size)
- Multiple rapid pane switches

---

## Viva Preparation - Key Explanations

### 1. "Explain what a PTY is" (< 2 minutes)

"A pseudo-terminal emulates a physical terminal in software. It has two sides: the master, controlled by our application, and the slave, connected to the process. When we type, our app writes to the master, which appears as stdin to the process through the slave. When the process writes to stdout, it goes through the slave to the master, where we read and display it. This allows processes that expect a terminal to work correctly, handling things like line buffering, echo, and control characters."

### 2. "Explain your job state machine" (< 2 minutes)

"Jobs start in CREATED state. When we spawn the process, they transition to RUNNING. From RUNNING, we can suspend them (pause output polling), making them SUSPENDED. We can resume from SUSPENDED back to RUNNING. At any point, we can detach a job, moving it to DETACHED state where it continues running but without a visible pane. Finally, when the process exits, the job becomes TERMINATED. We enforce that only one job is foreground at a time by routing keyboard input only to the active pane's job."

### 3. "What's the difference between your implementation and real tmux?" (< 2 minutes)

"The core similarity is PTY-backed panes—both create real terminals for processes. The key differences are: tmux is terminal-based using ncurses, we're GUI-based using Qt; tmux uses keybindings for control, we use buttons and mouse; tmux has true server-client architecture with sockets, we're a standalone application. Fundamentally, tmux is a terminal multiplexer *in* a terminal, while we're a terminal multiplexer *with* a GUI."

### 4. "How do you handle multiple panes without blocking?" (< 2 minutes)

"We use non-blocking I/O with select(). A background thread continuously polls all active PTY masters using select() with a short timeout. When data is available on a PTY, we read it and emit a signal to update the GUI on the main thread. This way, all panes update their output independently without blocking the GUI or each other. Only suspended panes are excluded from polling."

---

## File Structure

```
terminal_multiplexer/
├── main.py                 # Entry point
├── gui/
│   ├── main_window.py      # Main GUI window
│   ├── pane_widget.py      # Terminal pane widget
│   ├── job_tree.py         # Job/pane tree widget
│   └── styles.py           # Dark theme styles
├── core/
│   ├── job_manager.py      # Job control logic
│   ├── session_manager.py  # Session management
│   ├── pane_manager.py     # Pane management
│   └── models.py           # Data structures (Job, Pane, Session)
├── pty_layer/
│   ├── pty_process.py      # PTY creation and process spawning
│   └── output_poller.py    # Non-blocking I/O polling
└── requirements.txt
```

---

## Summary

This architecture demonstrates:
- **Process abstraction** through job management
- **PTYs** for real terminal emulation
- **Job control** with foreground/background distinction
- **Session management** for grouping and detach/reattach
- **User-space I/O routing** for input control

All components are explainable in viva, with clear separation between real OS mechanisms (PTYs, processes) and simulated behavior (our job control logic).
