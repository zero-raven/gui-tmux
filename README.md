# Terminal Multiplexer with Job Control

An educational Operating Systems course project demonstrating:
- Pseudo-terminal (PTY) management
- Process abstraction and lifecycle
- Job control (foreground/background execution)
- Session management
- Non-blocking I/O
- GUI-based terminal multiplexing

## Project Structure

```
terminal_multiplexer/
├── main.py                     # Application entry point
├── requirements.txt            # Python dependencies
├── ARCHITECTURE.md             # Detailed architecture documentation
├── VIVA_GUIDE.md              # Viva preparation guide
├── README.md                   # This file
│
├── core/                       # Core logic layer
│   ├── __init__.py
│   ├── models.py              # Data structures (Job, Pane, Session)
│   ├── job_manager.py         # Job control and state machine
│   ├── session_manager.py     # Session grouping
│   └── pane_manager.py        # Pane lifecycle management
│
├── pty_layer/                  # PTY and process abstraction
│   ├── __init__.py
│   ├── pty_process.py         # PTY creation and process spawning
│   └── output_poller.py       # Non-blocking I/O polling
│
└── gui/                        # GUI layer
    ├── __init__.py
    ├── main_window.py         # Main application window
    ├── pane_widget.py         # Terminal pane widget
    ├── job_tree.py            # Job/pane tree widget
    └── styles.py              # Dark theme styling
```

## Key Features

### 1. PTY-Backed Terminal Panes
- Each pane is backed by a real pseudo-terminal
- Interactive commands (bash, python, vim) work correctly
- Real terminal emulation using `pty.openpty()`

### 2. Job Control
- **Foreground/Background**: Only active pane receives input
- **Suspend/Resume**: Pause and resume job output
- **Detach/Reattach**: Disconnect job from pane, reattach later
- **Job State Machine**: CREATED → RUNNING → SUSPENDED/DETACHED → TERMINATED

### 3. Session Management
- Group related jobs and panes
- Maintain context for detached jobs
- Similar to Unix process groups

### 4. Modern Dark-Themed GUI
- Professional dashboard-style interface
- Real-time job status display
- Visual state indicators
- Intuitive controls

## Installation

### Requirements
- **Python**: 3.10 or higher
- **Operating System**: Linux or macOS (PTYs are Unix-specific)
- **Dependencies**: PySide6

### Setup

1. **Clone or extract the project:**
```bash
cd terminal_multiplexer
```

2. **Create virtual environment (recommended):**
```bash
python3 -m venv venv
source venv/bin/activate  # On Linux/macOS
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

## Running the Application

```bash
python main.py
```

The application will start with an initial pane running `/bin/bash`.

## Usage Guide

### Creating a New Pane

1. Click **"+ New Pane"** button in the toolbar
2. Enter a command (default: `/bin/bash`)
3. Press OK

The new pane will appear in the terminal area.

### Switching Active Pane

- Click on any pane to make it active
- Active pane has a **blue border**
- Only active pane receives keyboard input

### Job Control Operations

Select a job from the tree or click a pane, then use the control buttons:

- **⏸ Suspend**: Pause job output (simulates Ctrl+Z)
- **▶ Resume**: Resume suspended job
- **🔄 Detach**: Disconnect job from pane (keeps running)
- **⏹ Kill**: Terminate the job

### Keyboard Input

Type normally in the active pane. Special keys:
- **Enter**: Send newline
- **Backspace**: Delete character
- **Tab**: Tab character
- **Ctrl+C**: Send interrupt signal
- **Ctrl+D**: Send EOF

### Viewing Job Status

The job tree on the left shows:
- **Sessions** (📁): Groups of related jobs
- **Panes** (● active, ○ inactive): Terminal panes
- **Jobs**: With PID, command, and state

States are color-coded:
- **Green (RUNNING)**: Job is executing
- **Orange (SUSPENDED)**: Job is paused
- **Blue (DETACHED)**: Job running without pane
- **Red (TERMINATED)**: Job has exited

### Status Bar

Bottom right shows:
- Total number of jobs
- Number of running jobs
- Number of active panes

## Testing Scenarios

### 1. Basic Terminal Operation
```bash
# In a pane, try:
ls -la
pwd
echo "Hello, World!"
```

### 2. Interactive Commands
```bash
# Start Python REPL:
python3

# Then type Python code:
>>> print("Hello from PTY!")
>>> for i in range(5): print(i)
>>> exit()
```

### 3. Long-Running Commands
```bash
# Start continuous output:
ping 8.8.8.8

# Watch it update in real-time
# Try suspending and resuming
```

### 4. Multiple Panes
1. Create 2-3 panes with different commands
2. Switch between them by clicking
3. Verify only active pane receives input
4. Watch all panes update output simultaneously

### 5. Suspend and Resume
1. Start a long-running command (e.g., `ping`)
2. Click **⏸ Suspend**
3. Watch output stop (but command still runs)
4. Click **▶ Resume**
5. Watch output resume

### 6. Detach and Reattach
1. Start a command (e.g., `ping 8.8.8.8`)
2. Click **🔄 Detach**
3. Pane closes but job continues (check tree)
4. Future enhancement: Reattach to new pane

## Architecture Highlights

### Four-Layer Design

```
┌─────────────────────────────────────┐
│         GUI Layer                   │  User interaction, display
│  (MainWindow, Widgets)              │
├─────────────────────────────────────┤
│      Controller Layer               │  Event routing
│  (Event handlers)                   │
├─────────────────────────────────────┤
│      Core Logic Layer               │  Business logic
│  (JobManager, PaneManager, etc.)    │
├─────────────────────────────────────┤
│      PTY Layer                      │  OS interface
│  (PTYProcess, OutputPoller)         │
└─────────────────────────────────────┘
```

### Key OS Concepts Demonstrated

1. **Pseudo-Terminals**
   - Master/slave architecture
   - Terminal emulation
   - Process communication

2. **Process Management**
   - Process creation with `fork/exec`
   - Process groups and sessions
   - Signal handling
   - Zombie process reaping

3. **Job Control**
   - Foreground/background distinction
   - Job state machine
   - Input routing

4. **Non-blocking I/O**
   - `select()` system call
   - Multiplexing multiple file descriptors
   - Thread-safe GUI updates

5. **Session Abstraction**
   - Process grouping
   - Detach/attach operations
   - Resource management

## What's Real vs Simulated

### Real OS Mechanisms
✅ PTY creation (`pty.openpty()`)
✅ Process spawning (`subprocess.Popen`)
✅ Session creation (`os.setsid()`)
✅ Non-blocking I/O (`select()`)
✅ Process signals (SIGTERM, SIGKILL)

### User-Space Simulation
⚠️ Foreground enforcement (application logic)
⚠️ Suspend/resume (polling control, not SIGSTOP)
⚠️ Job table (application data structure)
⚠️ Session management (application-level abstraction)

## Comparison with tmux

### Similarities
- PTY-backed terminal panes
- Multiple terminals in one window
- Detach/attach concept
- Session management

### Differences
- **Interface**: GUI vs terminal-based (ncurses)
- **Control**: Mouse/buttons vs keybindings
- **Architecture**: Standalone app vs client-server
- **Focus**: Educational OS concepts vs production tool

## Known Limitations

1. **Basic pane layout**: Fixed 2x2 grid, no dynamic resizing
2. **Limited terminal features**: No scrollback buffer management
3. **Simple reattach**: Detached jobs shown but reattach not fully implemented
4. **No persistence**: Sessions don't survive application restart
5. **Platform**: Linux/macOS only (PTYs are Unix-specific)

These limitations are intentional—the focus is on demonstrating OS concepts clearly, not building a production multiplexer.

## Troubleshooting

### Application won't start
- Ensure Python 3.10+ is installed
- Check PySide6 is installed: `pip list | grep PySide6`
- On some systems, you may need: `sudo apt-get install python3-pyqt6`

### Panes not responding
- Check that processes are running: `ps aux | grep bash`
- Verify PTYs are created: Check console for errors

### Keyboard input not working
- Ensure pane is active (blue border)
- Check console for PTY write errors

### Process becomes zombie
- This shouldn't happen with proper cleanup
- If it does, manually kill: `kill -9 <PID>`

## For Viva Preparation

1. **Read ARCHITECTURE.md** for detailed component explanations
2. **Read VIVA_GUIDE.md** for concise 2-minute explanations
3. **Practice explaining**:
   - PTY creation and communication flow
   - Job state machine transitions
   - Foreground enforcement mechanism
   - Non-blocking I/O with select()
   - Differences between real and simulated behavior

## Academic Context

This project demonstrates:
- ✅ Process abstraction
- ✅ Pseudo-terminals
- ✅ Job control mechanisms
- ✅ Session management
- ✅ Non-blocking I/O
- ✅ Clean architecture
- ✅ Proper OS terminology

**Not demonstrated** (intentionally out of scope):
- ❌ Kernel hacking
- ❌ Low-level terminal handling
- ❌ Complex window management
- ❌ Production-quality terminal emulator

## Code Statistics

- **Total Lines**: ~2000 (including comments)
- **Python Files**: 12
- **Core Logic**: ~600 lines
- **PTY Layer**: ~300 lines
- **GUI Layer**: ~900 lines
- **Documentation**: ~200 lines

## License

Educational project for OS course. Feel free to study and learn from the code.

## Author

OS Course Project - Terminal Multiplexer with Job Control

---

**Remember**: Every component is designed to be explainable in under 2 minutes!
