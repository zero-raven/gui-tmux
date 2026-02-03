"""
Dark Theme Styles for Terminal Multiplexer
Modern, dashboard-style UI with muted colors
"""

# Color Palette
COLORS = {
    # Backgrounds
    'bg_main': '#1e1e1e',
    'bg_pane': '#252526',
    'bg_widget': '#2d2d30',
    'bg_hover': '#3e3e42',
    'bg_selected': '#094771',
    
    # Borders
    'border_inactive': '#3e3e42',
    'border_active': '#007acc',
    'border_light': '#454545',
    
    # Text
    'text_primary': '#d4d4d4',
    'text_secondary': '#969696',
    'text_disabled': '#656565',
    
    # Status colors
    'status_running': '#4ec9b0',    # Teal/green
    'status_suspended': '#ce9178',   # Orange
    'status_terminated': '#f48771',  # Red
    'status_detached': '#9cdcfe',    # Light blue
    
    # Accent colors
    'accent_primary': '#007acc',     # Blue
    'accent_success': '#4ec9b0',     # Green
    'accent_warning': '#dcdcaa',     # Yellow
    'accent_danger': '#f48771',      # Red
}


def get_main_stylesheet() -> str:
    """Main application stylesheet"""
    return f"""
    QMainWindow {{
        background-color: {COLORS['bg_main']};
        color: {COLORS['text_primary']};
    }}
    
    QWidget {{
        background-color: {COLORS['bg_main']};
        color: {COLORS['text_primary']};
        font-family: 'Segoe UI', 'SF Pro', 'Roboto', sans-serif;
        font-size: 11pt;
    }}
    
    /* Buttons */
    QPushButton {{
        background-color: {COLORS['bg_widget']};
        color: {COLORS['text_primary']};
        border: 1px solid {COLORS['border_inactive']};
        border-radius: 4px;
        padding: 6px 12px;
        font-weight: 500;
    }}
    
    QPushButton:hover {{
        background-color: {COLORS['bg_hover']};
        border-color: {COLORS['border_light']};
    }}
    
    QPushButton:pressed {{
        background-color: {COLORS['bg_selected']};
    }}
    
    QPushButton:disabled {{
        color: {COLORS['text_disabled']};
        background-color: {COLORS['bg_widget']};
    }}
    
    /* Primary action buttons */
    QPushButton[type="primary"] {{
        background-color: {COLORS['accent_primary']};
        color: white;
        border: none;
    }}
    
    QPushButton[type="primary"]:hover {{
        background-color: #1a86d0;
    }}
    
    /* Danger buttons */
    QPushButton[type="danger"] {{
        background-color: {COLORS['accent_danger']};
        color: white;
        border: none;
    }}
    
    QPushButton[type="danger"]:hover {{
        background-color: #f76b53;
    }}
    
    /* Tree Widget (Job/Pane List) */
    QTreeWidget {{
        background-color: {COLORS['bg_pane']};
        color: {COLORS['text_primary']};
        border: 1px solid {COLORS['border_inactive']};
        border-radius: 4px;
        outline: none;
    }}
    
    QTreeWidget::item {{
        padding: 4px;
        border-radius: 2px;
    }}
    
    QTreeWidget::item:hover {{
        background-color: {COLORS['bg_hover']};
    }}
    
    QTreeWidget::item:selected {{
        background-color: {COLORS['bg_selected']};
    }}
    
    /* Text Edit (Terminal Panes) */
    QTextEdit {{
        background-color: {COLORS['bg_pane']};
        color: {COLORS['text_primary']};
        border: 2px solid {COLORS['border_inactive']};
        border-radius: 4px;
        font-family: 'Consolas', 'Monaco', 'DejaVu Sans Mono', monospace;
        font-size: 10pt;
        padding: 8px;
    }}
    
    QTextEdit[active="true"] {{
        border-color: {COLORS['border_active']};
    }}
    
    /* Labels */
    QLabel {{
        color: {COLORS['text_primary']};
    }}
    
    QLabel[type="secondary"] {{
        color: {COLORS['text_secondary']};
        font-size: 10pt;
    }}
    
    /* Status bar */
    QStatusBar {{
        background-color: {COLORS['bg_widget']};
        color: {COLORS['text_secondary']};
        border-top: 1px solid {COLORS['border_inactive']};
    }}
    
    /* Toolbar */
    QToolBar {{
        background-color: {COLORS['bg_widget']};
        border-bottom: 1px solid {COLORS['border_inactive']};
        spacing: 8px;
        padding: 4px;
    }}
    
    /* Splitter */
    QSplitter::handle {{
        background-color: {COLORS['border_inactive']};
    }}
    
    QSplitter::handle:horizontal {{
        width: 2px;
    }}
    
    QSplitter::handle:vertical {{
        height: 2px;
    }}
    
    /* Scroll bars */
    QScrollBar:vertical {{
        background: {COLORS['bg_pane']};
        width: 12px;
        border: none;
    }}
    
    QScrollBar::handle:vertical {{
        background: {COLORS['bg_hover']};
        border-radius: 6px;
        min-height: 20px;
    }}
    
    QScrollBar::handle:vertical:hover {{
        background: {COLORS['border_light']};
    }}
    
    QScrollBar:horizontal {{
        background: {COLORS['bg_pane']};
        height: 12px;
        border: none;
    }}
    
    QScrollBar::handle:horizontal {{
        background: {COLORS['bg_hover']};
        border-radius: 6px;
        min-width: 20px;
    }}
    
    QScrollBar::add-line, QScrollBar::sub-line {{
        border: none;
        background: none;
    }}
    
    /* Combo box */
    QComboBox {{
        background-color: {COLORS['bg_widget']};
        color: {COLORS['text_primary']};
        border: 1px solid {COLORS['border_inactive']};
        border-radius: 4px;
        padding: 4px 8px;
        min-width: 100px;
    }}
    
    QComboBox:hover {{
        border-color: {COLORS['border_light']};
    }}
    
    QComboBox::drop-down {{
        border: none;
    }}
    
    QComboBox QAbstractItemView {{
        background-color: {COLORS['bg_widget']};
        color: {COLORS['text_primary']};
        border: 1px solid {COLORS['border_inactive']};
        selection-background-color: {COLORS['bg_selected']};
    }}
    """


def get_state_color(state: str) -> str:
    """Get color for job state"""
    state_colors = {
        'running': COLORS['status_running'],
        'suspended': COLORS['status_suspended'],
        'terminated': COLORS['status_terminated'],
        'detached': COLORS['status_detached'],
        'created': COLORS['text_secondary']
    }
    return state_colors.get(state.lower(), COLORS['text_primary'])


def format_state_badge(state: str) -> str:
    """Format state as colored badge text"""
    color = get_state_color(state)
    return f'<span style="color: {color}; font-weight: bold;">[{state.upper()}]</span>'
