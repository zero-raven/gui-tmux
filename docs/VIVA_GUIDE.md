# Viva Preparation Guide
## Terminal Multiplexer with Job Control

This guide contains concise explanations for every major component. Each explanation is designed to be delivered in under 2 minutes during viva.

---

## 1. Project Overview (< 2 minutes)

**Question: "Explain your project"**

**Answer:**
"This is a GUI-based terminal multiplexer that demonstrates key Operating Systems concepts. It allows users to run multiple terminal sessions in panes, each backed by a real pseudo-terminal. The system provides explicit job control through a GUI dashboard, letting users manage foreground/background execution, suspend/resume jobs, and detach/reattach running processes. 

The architecture has four layers: the GUI layer handles display and user interaction; the controller layer routes events; the core logic layer manages jobs, sessions, and panes; and the PTY layer handles pseudo-terminal creation and process spawning. The project shows how terminal emulators work, how job control is implemented, and how to handle multiple I/O sources concurrently without blocking."

---

## 2. Pseudo-Terminals (PTYs) (< 2 minutes)

**Question: "What is a PTY and how does it work?"**

**Answer:**
"A pseudo-terminal is a software abstraction that emulates a physical terminal. It has two sides: a master and a slave. The master side is controlled by the terminal emulator—our application. The slave side is connected to the running process, like bash or ping.

When you type on the keyboard, our application writes the characters to the PTY master. This data appears as standard input to the process through the PTY slave. When the process writes to standard output, it goes through the slave to the master, where we read and display it.

We create PTYs using pty.openpty() which returns both file descriptors. Then we spawn the process with subprocess.Popen, passing the slave descriptor for stdin, stdout, and stderr. This makes the process think it's running in a real terminal, so features like line editing, echoing, and control sequences work correctly. The parent process closes the slave side and only uses the master for all communication."

---

## 3. Job State Machine (< 2 minutes)

**Question: "Explain your job state machine"**

**Answer:**
"Jobs in our system follow a finite state machine with five states. Jobs start in CREATED state when first registered. When we spawn the process, they transition to RUNNING. 

From RUNNING, we can suspend them by transitioning to SUSPENDED—this simulates pressing Ctrl+Z. In our implementation, we stop polling the PTY for output, but the process keeps running. We can resume from SUSPENDED back to RUNNING, which is like the 'fg' command.

At any point from RUNNING or SUSPENDED, we can detach a job, moving it to DETACHED state. In this state, the job continues running but without a visible pane. Later, we can reattach it to a new pane, transitioning back to RUNNING.

Finally, when the process exits or is killed, the job becomes TERMINATED, which is a terminal state. We also enforce that only one job can be foreground at a time—the foreground job is the one that receives keyboard input."

---

## 4. Foreground vs Background (< 2 minutes)

**Question: "How do you implement foreground/background execution?"**

**Answer:**
"In Unix, only the foreground process group in a terminal can receive keyboard input. We simulate this at the application level. We track which pane is currently active—this is our foreground pane. The active pane's job is marked as foreground.

In our keyPressEvent handler, we check if a pane is active and if its job is foreground. If so, we write the keyboard input to that pane's PTY master. All other panes don't receive input—they're effectively background.

However, all jobs continue executing regardless of foreground status. Background panes still read output from their PTYs and update their displays. This is the key distinction: foreground jobs receive input, but all jobs can produce output. This matches Unix terminal behavior where you might run a long computation in the background while working on something else in the foreground."

---

## 5. Non-blocking I/O and Output Polling (< 2 minutes)

**Question: "How do you handle multiple panes without blocking?"**

**Answer:**
"We use non-blocking I/O with the select() system call. We have a background thread called OutputPoller that continuously monitors all active PTY masters.

For each polling iteration, we use select() with a short timeout—10 milliseconds. Select checks which PTY file descriptors have data available to read without blocking. When a PTY is ready, we read the output and emit a Qt signal to update the GUI on the main thread.

The key is the timeout: it prevents blocking when no data is available, letting us check all PTYs quickly in a round-robin fashion. This gives us responsive updates—100 polls per second means at most 10ms latency for displaying new output.

Suspended panes are excluded from polling. When we suspend a job, we add its pane ID to a 'suspended' set, and the poller skips it. This simulates SIGSTOP—output stops appearing, but the process keeps running and buffering output in the kernel. When we resume, we remove it from the suspended set and polling resumes."

---

## 6. Session Management (< 2 minutes)

**Question: "Explain session management and detach/reattach"**

**Answer:**
"Sessions group related jobs and panes, similar to Unix process groups. Each session has a unique ID, a name, and a list of job IDs. When we create a pane, it belongs to a session.

The detach/reattach feature lets jobs outlive their panes. When you detach a job, we remove its pane from the GUI and unregister it from the output poller, but the PTY process object stays alive. The job transitions to DETACHED state. The process continues running—it's just not visible.

To reattach, we create a new pane with the existing PTY master file descriptor. We re-register it with the output poller and update the job state back to RUNNING. The accumulated output buffer can be displayed in the new pane.

This is inspired by tmux's detach/attach feature, which lets you disconnect from a session and reconnect later, perhaps from a different terminal or after network disconnection. In our case, it demonstrates that processes can outlive their display contexts."

---

## 7. Architecture Layers (< 2 minutes)

**Question: "Explain your system architecture"**

**Answer:**
"The system has four layers following separation of concerns.

The PTY layer is at the bottom. It handles pseudo-terminal creation, process spawning, and non-blocking I/O. It uses pty.openpty() and subprocess.Popen with PTY slaves. The OutputPoller runs here.

Above that is the core logic layer with three managers. JobManager maintains the job table and enforces the state machine. SessionManager groups jobs and handles detach/reattach. PaneManager tracks which pane is active and coordinates with JobManager for foreground enforcement.

The controller layer routes events from the GUI to the appropriate manager methods. When you click 'Suspend', it calls job_manager.suspend_job() and output_poller.suspend_pty().

The GUI layer is on top. It uses PySide6 with QTextEdit widgets for terminal panes, a QTreeWidget for the job hierarchy, and control buttons. It captures keyboard input and routes it only to the active pane.

This layering makes the system modular and easy to understand—each layer has a clear responsibility and communicates through well-defined interfaces."

---

## 8. Real vs Simulated Behavior (< 2 minutes)

**Question: "What's real OS behavior vs simulated?"**

**Answer:**
"Several things use real OS mechanisms. PTY creation uses actual pty.openpty() system calls. Process spawning creates real processes with fork/exec through subprocess. The os.setsid() call creates actual Unix sessions. Non-blocking I/O uses the real select() system call. We can send real signals like SIGTERM to kill processes.

However, some aspects are simulated in user space. Foreground enforcement is our application logic—we decide which PTY gets keyboard input, not the kernel. The kernel doesn't know about our concept of foreground jobs. 

Freeze/resume is simulated by pausing our polling thread, not by sending SIGSTOP/SIGCONT to the process. The process keeps running; we just stop reading its output. 

The job table is a user-space data structure, not the kernel's process table. Our session concept is application-level, not actual kernel session IDs, though we do use os.setsid().

The distinction is important: we use real kernel features where appropriate but implement job control logic ourselves, which is how shells like bash actually work."

---

## 9. Comparison to tmux (< 2 minutes)

**Question: "How does this compare to tmux?"**

**Answer:**
"The core similarity is PTY-backed panes. Both tmux and our project create real pseudo-terminals for processes, so commands like vim, top, or interactive REPLs work correctly.

The main differences are in interface and architecture. Tmux is terminal-based using ncurses for text-mode UI, while we're GUI-based using Qt widgets. Tmux uses keybindings like Ctrl+B for control, we use buttons and mouse clicks. Tmux has true client-server architecture with Unix sockets, we're a standalone application.

Tmux supports advanced features like pane resizing, scrollback buffers, and window management that we don't implement. However, we add explicit GUI-based job control that tmux doesn't have—tmux focuses on multiplexing, while we emphasize educational demonstration of OS concepts.

Fundamentally, tmux is a terminal multiplexer running inside a terminal, while we're a terminal multiplexer with a graphical interface. Both create real terminal environments for processes using PTYs."

---

## 10. Input Routing Implementation (< 2 minutes)

**Question: "How do you route keyboard input to the correct process?"**

**Answer:**
"We override Qt's keyPressEvent in the main window. Every keypress comes to this handler first. 

We ask PaneManager for the active pane—this is the one the user last clicked on. Then we get that pane's associated job from JobManager and check if it's marked as foreground. If both conditions are true, we proceed to write the input.

We have to convert Qt key events to terminal characters. Regular typing gives us text directly. Special keys need translation: Return becomes newline, Backspace becomes DEL character, Ctrl+C becomes Control-C. We handle these conversions carefully to match terminal behavior.

Finally, we get the PTYProcess object for this pane and call write_input(), which does os.write() to the PTY master file descriptor. The kernel handles the rest—the data appears at the slave side as stdin to the process.

This demonstrates foreground enforcement: keyboard input only goes to one process at a time, determined by which pane is active. All other processes continue running but don't receive input."

---

## 11. Process Cleanup (< 2 minutes)

**Question: "How do you handle process cleanup and zombie processes?"**

**Answer:**
"When a process terminates or when we close a pane, we need to clean up resources properly to avoid zombies.

First, we terminate the process if it's still running. We call terminate() which sends SIGTERM, then wait with a timeout. If it doesn't exit gracefully, we send SIGKILL and wait again.

Then we reap the zombie with os.waitpid(). When a process exits, it becomes a zombie until the parent calls wait. This removes the process from the kernel's process table. We use WNOHANG flag so we don't block if the process already exited.

We close the PTY master file descriptor with os.close(). This releases the PTY device back to the system. We also unregister from the output poller so it stops trying to read from this PTY.

Finally, we update our data structures: mark the job as TERMINATED in JobManager, remove the pane from PaneManager, delete the GUI widget, and remove from the job tree.

This careful cleanup prevents resource leaks and zombie processes. The order matters—terminate process, wait for exit, close file descriptors, update application state."

---

## 12. Threading Model (< 2 minutes)

**Question: "Explain your threading model"**

**Answer:**
"We use a simple threading model with two threads: the main GUI thread and one background poller thread.

The main thread runs Qt's event loop, handles all GUI operations, user input, and widget updates. It must never block for I/O because that would freeze the interface.

The background poller thread runs the OutputPoller's polling loop. It continuously checks all PTY file descriptors using select() and reads available output. This is an I/O-bound task that can safely run in a background thread.

Communication between threads uses Qt signals, which are thread-safe. When the poller reads output, it calls a callback that emits a Qt signal. This signal is queued and delivered on the main thread, where we safely update the GUI widget.

This model keeps the GUI responsive while handling multiple I/O sources. The alternative would be using Qt's event loop for I/O, but managing multiple file descriptors in Qt's event loop is more complex. Our approach is simpler and demonstrates the classic producer-consumer pattern with thread-safe queues, which Qt signals provide."

---

## 13. Key Data Structures (< 2 minutes)

**Question: "What are your main data structures?"**

**Answer:**
"We have three core data structures corresponding to our main concepts.

Job is a dataclass representing a process. It holds job_id, the command string, process PID, current state from the FSM, start time for runtime calculation, associated pane_id which can be None if detached, and is_foreground flag.

Pane represents a GUI terminal pane. It has pane_id, the PTY master file descriptor, the job_id it's displaying, an output buffer for accumulated text, is_active flag for foreground status, and session_id for grouping.

Session groups related items. It contains session_id, a human-readable name, a list of job_ids, creation timestamp, and leader_job_id pointing to the first job.

These structures are managed by their respective managers. JobManager maintains a dictionary of job_id to Job. PaneManager maintains pane_id to Pane. SessionManager maintains session_id to Session. This separation keeps responsibilities clear and makes the system easy to reason about."

---

## 14. Error Handling (< 2 minutes)

**Question: "How do you handle errors and edge cases?"**

**Answer:**
"We handle several categories of errors. PTY creation can fail, so we wrap it in try-except and show an error dialog if pty.openpty() fails. Process spawning can fail, so we catch exceptions from subprocess.Popen.

When reading from PTYs, OSError can occur if the process died or the PTY closed. We catch this in the polling loop and just return empty string—the next poll will detect the process is dead.

For state transitions, we validate using is_valid_transition() before changing state. Invalid transitions are rejected and logged rather than raising exceptions, making the system more robust.

When closing PTYs, we use try-except because the descriptor might already be closed. Same for os.waitpid()—the process might already be reaped.

Edge cases we handle: process exits immediately after spawning; process produces massive output (we limit buffer size); multiple rapid pane switches (we synchronize with locks); terminal size queries (we set PTY size with ioctl). We also handle the case where a detached job's process dies—we detect this and mark it TERMINATED even though it has no pane."

---

## 15. Why This Design? (< 2 minutes)

**Question: "Why did you make these architectural choices?"**

**Answer:**
"The design prioritizes clarity and educational value over completeness.

We chose a layered architecture because it clearly separates concerns—PTY management, job control logic, and GUI are independent. This makes each component easy to understand and explain in viva.

We used real PTYs rather than just piping stdin/stdout because PTYs demonstrate an important OS concept and allow interactive programs to work correctly. Simple pipes wouldn't handle programs that check if they're running in a terminal.

We made job control explicit in the GUI rather than keyboard-based because it's clearer pedagogically. You can see the state machine visually and understand what each operation does.

We kept the threading simple—just one poller thread—because complex threading is hard to explain and debug. This model is sufficient for the demonstration.

We didn't implement features like pane resizing, scrollback buffers, or complex window management because they're not core OS concepts. We focused on PTYs, job control, and process management, which are the learning objectives.

The goal is a system you can explain completely in a viva, demonstrating OS concepts clearly rather than building production software."

---

## Common Viva Questions - Quick Answers

**Q: "What happens when you press Ctrl+C?"**
A: "In the keyPressEvent handler, we detect Ctrl+C as Control modifier with Key_C. We convert this to ASCII character 3 (^C) and write it to the active pane's PTY master. The kernel delivers this to the process as SIGINT through terminal signal handling."

**Q: "How does bash know the terminal size?"**
A: "We use ioctl with TIOCSWINSZ to set the window size on the PTY. We pass a structure with rows and columns. Programs like bash, vim, or top query this with TIOCGWINSZ to know how to format their output."

**Q: "What if two panes try to write at once?"**
A: "They can't—only the foreground pane receives input. Our keyPressEvent checks is_foreground before writing. This simulates Unix's terminal foreground process group behavior."

**Q: "Why use select() instead of threads for each PTY?"**
A: "Select is more efficient for multiple file descriptors. One thread can monitor many PTYs, checking them all in one system call. Thread-per-PTY would require more synchronization and resources."

**Q: "Can you explain fork() and exec() in your system?"**
A: "subprocess.Popen does fork/exec internally. Fork duplicates our process, creating a child. Exec replaces the child's program with bash or whatever command we specified. The child inherits file descriptors, which is how it gets the PTY slave."

---

## Diagram Explanations

### PTY Communication Flow
```
User Keyboard → GUI keyPressEvent → os.write(master) → [KERNEL] → read(slave) → Process stdin
Process stdout → write(slave) → [KERNEL] → os.read(master) → OutputPoller → GUI Display
```

### Job State Transitions
```
CREATED → start() → RUNNING ⇄ suspend()/resume() ⇄ SUSPENDED
                      ↓                              ↓
                  detach()                      detach()
                      ↓                              ↓
                  DETACHED → attach() → RUNNING
                      ↓
                 (process exits)
                      ↓
                  TERMINATED
```

### Component Interaction
```
GUI Layer: MainWindow, TerminalPane, JobTreeWidget
    ↓ events
Controller: Event routing, command dispatch
    ↓ calls
Core Logic: JobManager, SessionManager, PaneManager
    ↓ uses
PTY Layer: PTYProcess, OutputPoller
    ↓ uses
OS: pty.openpty(), subprocess, select()
```

---

## Technical Terms Reference

- **PTY (Pseudo-Terminal)**: Software terminal emulation with master/slave pair
- **Master**: Side controlled by terminal emulator
- **Slave**: Side connected to the process
- **Job**: A process with associated metadata and state
- **Foreground Job**: Job that receives keyboard input
- **Background Job**: Job that runs but doesn't receive input
- **Session**: Group of related jobs/panes
- **Detach**: Disconnect job from pane while keeping it running
- **State Machine**: Formal model of state transitions
- **Non-blocking I/O**: Reading/writing without waiting
- **select()**: System call to monitor multiple file descriptors
- **File Descriptor**: Integer handle to open file or device
- **Zombie Process**: Terminated process waiting for parent to reap
- **os.setsid()**: Create new session, becoming session leader
- **SIGTERM/SIGKILL**: Signals to terminate processes
- **ioctl**: System call for device-specific operations

---

Remember: Every component should be explainable in under 2 minutes with clear, correct OS terminology!
