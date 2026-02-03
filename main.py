"""
Terminal Multiplexer with Job Control
Main application entry point
"""

import sys
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow


def main():
    """
    Main application entry point.
    
    This is an educational OS project demonstrating:
    - Pseudo-terminals (PTYs)
    - Process management
    - Job control (foreground/background)
    - Session management
    - Non-blocking I/O
    """
    
    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("Terminal Multiplexer")
    app.setOrganizationName("OS Course Project")
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    # Run event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
