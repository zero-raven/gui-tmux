# Installation and Setup Guide
## Terminal Multiplexer with Job Control

This guide provides step-by-step instructions for setting up and running the project.

---

## System Requirements

### Operating System
- **Linux** (Ubuntu 20.04+, Debian 11+, Fedora 35+, etc.)
- **macOS** (10.15+)
- **NOT Windows** - PTYs (pseudo-terminals) are Unix-specific

### Software Requirements
- **Python**: 3.10 or higher
- **pip**: Python package installer
- **Virtual environment** (recommended)

---

## Installation Steps

### Step 1: Verify Python Version

```bash
python3 --version
```

Should show Python 3.10.0 or higher. If not:

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install python3.10 python3-pip python3-venv
```

**macOS:**
```bash
brew install python@3.10
```

### Step 2: Extract Project Files

If you have a zip file:
```bash
unzip terminal_multiplexer.zip
cd terminal_multiplexer
```

Or if you have individual files, ensure the directory structure is:
```
terminal_multiplexer/
├── main.py
├── requirements.txt
├── core/
├── gui/
└── pty_layer/
```

### Step 3: Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # Linux/macOS
```

You should see `(venv)` in your terminal prompt.

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs PySide6 (Qt for Python).

**If you encounter errors**, try:
```bash
pip install --upgrade pip
pip install PySide6
```

**On some Linux systems**, you may need additional packages:
```bash
# Ubuntu/Debian
sudo apt install python3-pyqt6 libxcb-xinerama0

# Fedora
sudo dnf install python3-qt6
```

### Step 5: Verify Installation

```bash
python3 -c "from PySide6.QtWidgets import QApplication; print('PySide6 OK')"
```

Should print: `PySide6 OK`

---

## Running the Application

### Basic Run

```bash
python3 main.py
```

The application should start with a window showing one terminal pane running bash.

### If It Doesn't Start

**Check for errors:**
```bash
python3 main.py 2>&1 | tee error.log
```

**Common issues:**

1. **"No module named PySide6"**
   - Solution: `pip install PySide6`

2. **"Display not found" / DISPLAY error**
   - You need a graphical environment
   - If on SSH: `ssh -X user@host` or run locally

3. **Permission denied errors**
   - PTYs require process creation permissions
   - Should work for normal users (not root required)

4. **"ModuleNotFoundError: No module named 'core'"**
   - Make sure you're in the project root directory
   - Check that `__init__.py` files exist in all package folders

---

## First Time Usage

### 1. Initial State
When the app starts, you'll see:
- One terminal pane with bash running
- Job tree on the left showing "Session 1" with "Pane 1"
- Control buttons at the bottom

### 2. Try Basic Commands
Click in the pane and type:
```bash
ls
pwd
echo "Hello, World!"
```

### 3. Create a Second Pane
- Click **"+ New Pane"** button
- Leave default command as `/bin/bash`
- Click OK
- You now have two panes

### 4. Test Foreground Switching
- Click on the first pane (should get blue border)
- Type something - it appears in that pane
- Click on the second pane
- Type something - appears in second pane
- This demonstrates foreground enforcement!

### 5. Test Long-Running Command
In one pane:
```bash
ping 8.8.8.8
```

Watch continuous output. This demonstrates:
- Real-time output from PTY
- Background thread polling

### 6. Test Suspend/Resume
- Select the pane with ping running
- Click **⏸ Suspend** button
- Output stops (but process still runs)
- Click **▶ Resume** button
- Output continues

### 7. Test Detach
- Click **🔄 Detach** button
- Pane disappears but job continues
- Check "Detached Jobs" section in tree
- The process is still running!

---

## Testing Checklist

Before viva or demonstration, verify these work:

- [ ] Application starts without errors
- [ ] Can create new panes with bash
- [ ] Can type in panes and see output
- [ ] Only active pane (blue border) receives input
- [ ] Can run interactive commands (python3, vi)
- [ ] Can run long commands (ping, top)
- [ ] All panes update output simultaneously
- [ ] Suspend stops output display
- [ ] Resume continues output display
- [ ] Detach removes pane but keeps process
- [ ] Kill button terminates process
- [ ] Job tree shows correct states
- [ ] Status bar updates

---

## Troubleshooting Guide

### Application Crashes on Startup

**Symptom:** Window appears briefly then crashes

**Diagnosis:**
```bash
python3 main.py
# Look for Python tracebacks
```

**Common causes:**
- Missing dependencies: Install PySide6
- PTY creation fails: Check /dev/pts/ exists
- Display issues: Ensure X11 or Wayland running

### Keyboard Input Not Working

**Symptom:** Typing doesn't appear in pane

**Check:**
1. Is pane active? (Blue border?)
2. Click on the pane to focus it
3. Check console for PTY write errors

**Debug:**
```python
# Add to main_window.py keyPressEvent:
print(f"Key pressed: {event.text()}, active: {active_pane}")
```

### Panes Not Updating

**Symptom:** Command runs but no output appears

**Check:**
1. Output poller running: Look for thread errors
2. PTY readable: `ls -la /dev/pts/`
3. Process still alive: `ps aux | grep <PID>`

**Debug:**
```python
# Add to output_poller.py:
print(f"Polling pane {pane_id}, got: {len(output)} bytes")
```

### High CPU Usage

**Symptom:** Python process uses lots of CPU

**Cause:** Polling loop running too fast

**Fix:** Already set to 10ms interval, should be fine.
If needed, adjust in `output_poller.py`:
```python
time.sleep(0.01)  # Increase to 0.05 for lower CPU
```

### Memory Growing

**Symptom:** Memory usage increases over time

**Cause:** Output buffers not limited

**Already handled:** Buffers limited to 10,000 characters per pane.

If issue persists:
```python
# In pane_manager.py, adjust buffer size:
if len(self.output_buffer) > 5000:  # Reduce from 10000
```

---

## Development Setup

For modifying or extending the project:

### Enable Debug Output

Add to `main.py`:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Run with Verbose Mode

```bash
python3 -u main.py 2>&1 | tee debug.log
```

### Code Formatting

```bash
pip install black
black *.py core/*.py gui/*.py pty_layer/*.py
```

### Type Checking

```bash
pip install mypy
mypy main.py
```

---

## Uninstallation

### Remove Virtual Environment
```bash
deactivate  # Exit venv first
rm -rf venv
```

### Remove Project Files
```bash
cd ..
rm -rf terminal_multiplexer
```

### Remove PySide6 (if installed globally)
```bash
pip uninstall PySide6
```

---

## Platform-Specific Notes

### Ubuntu 22.04 LTS

Works out of the box with:
```bash
sudo apt install python3.10 python3-pip python3-venv
```

### macOS

May need:
```bash
xcode-select --install  # For compilation tools
brew install python@3.10
```

### Arch Linux

```bash
sudo pacman -S python python-pip python-pyqt6
```

### WSL2 (Windows Subsystem for Linux)

**Requires X server on Windows:**

1. Install VcXsrv or Xming on Windows
2. In WSL:
```bash
export DISPLAY=:0
python3 main.py
```

Note: WSL2 PTYs may have quirks. Native Linux is preferred.

---

## Performance Expectations

On a typical system (4-core CPU, 8GB RAM):
- **Startup time**: < 1 second
- **CPU usage (idle)**: < 1%
- **CPU usage (active)**: 2-5%
- **Memory usage**: 50-100 MB
- **Latency**: < 10ms for keyboard input
- **Throughput**: Handles 1000+ lines/sec output

---

## Getting Help

### Check Console Output
The application prints helpful debug information:
```
Created pane 1 with PID 12345
Job 1 transitioned: created → running
Job 1 set to foreground
```

### Common Error Messages

**"Failed to spawn process"**
- Command doesn't exist or isn't executable
- Try with `/bin/bash` first

**"Invalid transition: running -> detached"**
- State machine validation error
- Check current job state first

**"PTY closed or error"**
- Process died unexpectedly
- Check process logs or try different command

---

## Next Steps

After successful installation:

1. **Read README.md** - Complete project overview
2. **Read ARCHITECTURE.md** - Detailed design documentation
3. **Read VIVA_GUIDE.md** - Preparation for demonstration
4. **Read QUICK_REFERENCE.md** - Quick facts and cheat sheet

---

## Quick Start Commands Summary

```bash
# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run
python3 main.py

# Test
# (In the application, try the commands mentioned in "First Time Usage")

# Debug
python3 -u main.py 2>&1 | tee debug.log

# Exit
# Click the X button or Ctrl+C in terminal
```

---

Good luck with your demonstration!
