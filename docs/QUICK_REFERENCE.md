# Quick Reference Cheat Sheet
## Terminal Multiplexer with Job Control - Viva Preparation

---

## 1-Sentence Answers

| Question | Answer |
|----------|--------|
| What is a PTY? | A software abstraction with master/slave sides that emulates a terminal, connecting our app to processes. |
| How does foreground work? | Only the active pane's job receives keyboard input; we route keyPressEvent to its PTY master. |
| What's the job state machine? | CREATED → RUNNING ⇄ SUSPENDED → DETACHED → TERMINATED with validation on transitions. |
| How handle multiple PTYs? | Background thread uses select() to poll all PTYs non-blockingly, emitting signals for GUI updates. |
| What's detach/attach? | Keep PTY alive but remove pane GUI; can reconnect to new pane later while process continues. |
| Real vs simulated? | PTYs, processes, and select() are real OS; foreground enforcement and job table are user-space. |
| Why this architecture? | Four layers (GUI, controller, core logic, PTY) separate concerns for clarity and explainability. |
| Compare to tmux? | Both use PTYs; we're GUI-based with explicit job control, tmux is terminal-based with keybindings. |

---

## Critical Code Locations

### PTY Creation
```python
# pty_layer/pty_process.py line ~45
master_fd, slave_fd = pty.openpty()
process = subprocess.Popen(command, stdin=slave_fd, 
                          stdout=slave_fd, stderr=slave_fd,
                          preexec_fn=os.setsid)
os.close(slave_fd)  # Parent only uses master
```

### Non-blocking Read
```python
# pty_layer/pty_process.py line ~110
readable, _, _ = select.select([master_fd], [], [], timeout)
if readable:
    data = os.read(master_fd, 4096)
```

### Foreground Enforcement
```python
# gui/main_window.py line ~460
active_pane = self.pane_manager.get_active_pane()
if active_pane and active_pane.job.is_foreground:
    pty_proc.write_input(text)  # Only active gets input
```

### State Transition
```python
# core/job_manager.py line ~65
if not is_valid_transition(job.state, new_state):
    return False
job.state = new_state
```

---

## Key Data Structures

```python
# Job: Represents a process
job_id, command, pid, state, start_time, pane_id, is_foreground

# Pane: Represents a terminal pane
pane_id, pty_master, job_id, output_buffer, is_active, session_id

# Session: Groups related jobs
session_id, name, job_ids, creation_time, leader_job_id
```

---

## State Machine Transitions

```
CREATED --[start]--> RUNNING
RUNNING --[suspend]--> SUSPENDED
SUSPENDED --[resume]--> RUNNING
RUNNING --[detach]--> DETACHED
SUSPENDED --[detach]--> DETACHED
DETACHED --[attach]--> RUNNING
ANY --[process exits]--> TERMINATED
```

Valid: Any transition above
Invalid: TERMINATED → anything, DETACHED → SUSPENDED, etc.

---

## Architecture Layers (Bottom to Top)

```
4. GUI Layer: MainWindow, TerminalPane, JobTreeWidget
   - User interaction, display, key capture
   
3. Controller: Event routing methods in MainWindow
   - _on_new_pane, _on_suspend, keyPressEvent
   
2. Core Logic: JobManager, SessionManager, PaneManager
   - State machine, foreground enforcement, job table
   
1. PTY Layer: PTYProcess, OutputPoller
   - pty.openpty(), subprocess.Popen, select()
```

---

## System Call Usage

| System Call | Purpose | Location |
|-------------|---------|----------|
| `pty.openpty()` | Create PTY pair | pty_process.py |
| `os.setsid()` | Create new session | pty_process.py |
| `select.select()` | Non-blocking I/O check | pty_process.py |
| `os.read()` | Read from PTY master | pty_process.py |
| `os.write()` | Write to PTY master | pty_process.py |
| `os.waitpid()` | Reap zombie process | main_window.py |
| `os.close()` | Close file descriptor | pty_process.py |

---

## Common Pitfalls to Avoid

❌ **Don't say**: "PTY is just a pipe"
✅ **Do say**: "PTY is a terminal emulator with master/slave, handling line editing, echo, control sequences"

❌ **Don't say**: "We send SIGSTOP to suspend"
✅ **Do say**: "We simulate suspend by pausing our polling; process keeps running"

❌ **Don't say**: "Same as tmux"
✅ **Do say**: "Similar PTY concept, but GUI vs terminal-based, different control mechanisms"

❌ **Don't say**: "Kernel manages our jobs"
✅ **Do say**: "User-space job table; we use kernel PTYs and processes but manage state ourselves"

---

## Demo Flow for Viva

1. **Start app** → Shows bash in one pane
2. **Type `ls`** → Explain keyboard routing to PTY master
3. **Create new pane** → Show PTY creation, job creation
4. **Start `ping 8.8.8.8`** → Continuous output from background thread
5. **Switch panes** → Only new active gets input (foreground enforcement)
6. **Suspend ping** → Output stops (polling paused, not SIGSTOP)
7. **Resume ping** → Output continues
8. **Check job tree** → Show state machine visually

---

## Numbers to Remember

- **Polling interval**: 10ms (100 Hz)
- **Buffer limit**: 10,000 characters per pane
- **Layers**: 4 (GUI, Controller, Core, PTY)
- **Managers**: 3 (Job, Session, Pane)
- **Job states**: 5 (Created, Running, Suspended, Detached, Terminated)
- **Threads**: 2 (Main GUI, Background poller)

---

## Comparison Table

| Feature | Our Project | tmux | bash jobs |
|---------|-------------|------|-----------|
| PTYs | ✅ Real | ✅ Real | ✅ Real |
| Interface | GUI | Terminal | CLI |
| State Machine | Explicit | Implicit | Built-in |
| Foreground | User-space | Terminal-level | Kernel+Shell |
| Detach | ✅ Yes | ✅ Yes | ❌ No |
| Session | Application | Server-based | Shell session |

---

## What Makes This Academic vs Production?

**Academic Focus** (What we emphasize):
- Clear OS concept demonstration
- Explainable architecture
- Correct terminology
- Educational value

**Production Features** (What we skip):
- Advanced terminal emulation
- Scrollback buffer management
- Complex pane resizing
- Persistent sessions
- Error recovery

---

## 30-Second Elevator Pitch

"A GUI terminal multiplexer demonstrating OS concepts: real PTYs for process I/O, explicit job control with state machine for foreground/background/suspend/detach operations, non-blocking I/O with select(), and four-layer architecture separating concerns. Similar to tmux but GUI-based and focused on teaching OS mechanisms rather than production use."

---

## Critical Success Factors for Viva

1. ✅ Can explain PTY master/slave communication
2. ✅ Can draw the state machine
3. ✅ Can trace keyboard input to PTY to process
4. ✅ Can explain select() for non-blocking I/O
5. ✅ Can distinguish real OS vs user-space behavior
6. ✅ Can explain each layer's responsibility
7. ✅ Can handle "why not X?" questions
8. ✅ Can demo working system

---

## Backup Answers for Tricky Questions

**Q: "Why not async/await instead of threads?"**
A: "Threading with select() is more direct for OS course—shows explicit system calls and traditional Unix patterns."

**Q: "Why not just use subprocess.PIPE?"**
A: "Pipes don't provide terminal semantics—no line editing, echo, or control sequences. PTYs are necessary for interactive programs."

**Q: "How is this better than existing solutions?"**
A: "Not 'better'—it's educational. Demonstrates OS concepts clearly with explicit job control, unlike tmux which optimizes for production use."

**Q: "Can you add feature X?"**
A: "The architecture supports it: [explain where it would fit]. Out of scope for this educational project, but the design is extensible."

---

**Print this sheet and have it during viva for quick reference!**
