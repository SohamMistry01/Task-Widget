"""Windows 11 Mica / Acrylic Dark Theme stylesheets and UI constants."""

# Windows 11 Theme Color Palette
COLOR_BG_CARD = "rgba(28, 28, 30, 230)"
COLOR_BG_SURFACE = "rgba(40, 40, 44, 220)"
COLOR_BG_HOVER = "rgba(55, 55, 60, 220)"
COLOR_BG_INPUT = "rgba(20, 20, 22, 200)"
COLOR_BORDER = "rgba(255, 255, 255, 0.12)"
COLOR_BORDER_FOCUS = "#0078D4"  # Windows 11 Accent Blue

COLOR_TEXT_PRIMARY = "#FFFFFF"
COLOR_TEXT_SECONDARY = "#A0A0A5"
COLOR_TEXT_MUTED = "#707075"

COLOR_ACCENT_BLUE = "#0078D4"
COLOR_ACCENT_HOVER = "#1E90FF"
COLOR_SUCCESS = "#10B981"  # Emerald green
COLOR_ADVANCED = "#8B5CF6" # Violet / Purple for Banked Early
COLOR_DELAYED = "#F59E0B"  # Amber / Gold for Delayed
COLOR_DANGER = "#EF4444"   # Red

MAIN_WIDGET_STYLE = f"""
QWidget#widgetRoot {{
    background-color: {COLOR_BG_CARD};
    border: 1px solid {COLOR_BORDER};
    border-radius: 18px;
    color: {COLOR_TEXT_PRIMARY};
    font-family: 'Segoe UI', Arial, sans-serif;
}}

/* Top drag bar */
QFrame#titleBar {{
    background-color: transparent;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    border-top-left-radius: 18px;
    border-top-right-radius: 18px;
}}

QWidget#widgetRoot[isMaxView="true"] {{
    border-radius: 0px;
    border: none;
}}

QFrame#titleBar[isMaxView="true"] {{
    border-top-left-radius: 0px;
    border-top-right-radius: 0px;
}}

/* Chrome-style Goal Tabs in Maximized Title Bar */
QTabBar#goalTabBar {{
    background-color: transparent;
    border: none;
    qproperty-drawBase: 0;
}}
QTabBar#goalTabBar::tab {{
    background-color: rgba(255, 255, 255, 0.05);
    color: {COLOR_TEXT_SECONDARY};
    border: 1px solid rgba(255, 255, 255, 0.06);
    border-bottom: 2px solid transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 5px 14px;
    margin-right: 4px;
    min-width: 90px;
    max-width: 240px;
    font-size: 9pt;
    font-weight: 500;
}}
QTabBar#goalTabBar::tab:hover {{
    background-color: rgba(255, 255, 255, 0.11);
    color: {COLOR_TEXT_PRIMARY};
}}
QTabBar#goalTabBar::tab:selected {{
    background-color: rgba(45, 48, 58, 240);
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-bottom: 2px solid {COLOR_ACCENT_BLUE};
    font-weight: 600;
}}
QTabBar#goalTabBar QToolButton {{
    background-color: rgba(255, 255, 255, 0.06);
    color: {COLOR_TEXT_SECONDARY};
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 4px;
    margin: 2px 1px;
}}
QTabBar#goalTabBar QToolButton:hover {{
    background-color: rgba(255, 255, 255, 0.16);
    color: {COLOR_TEXT_PRIMARY};
}}

/* Compact-view hint banner for switching goals */
QFrame#multiGoalHint {{
    background-color: rgba(0, 120, 212, 0.14);
    border: 1px solid rgba(0, 120, 212, 0.35);
    border-radius: 8px;
}}

QLabel#appTitle {{
    font-weight: 600;
    font-size: 10pt;
    color: {COLOR_TEXT_PRIMARY};
}}

/* Icon Buttons in Title Bar */
QPushButton.titleBtn {{
    background-color: transparent;
    color: {COLOR_TEXT_SECONDARY};
    border: none;
    border-radius: 6px;
    padding: 4px;
    font-size: 10pt;
}}
QPushButton.titleBtn:hover {{
    background-color: {COLOR_BG_HOVER};
    color: {COLOR_TEXT_PRIMARY};
}}

/* Cards inside widget */
QFrame.contentCard {{
    background-color: {COLOR_BG_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 12px;
}}

/* Buttons */
QPushButton.primaryBtn {{
    background-color: {COLOR_ACCENT_BLUE};
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 600;
    font-size: 9pt;
}}
QPushButton.primaryBtn:hover {{
    background-color: {COLOR_ACCENT_HOVER};
}}
QPushButton.primaryBtn:pressed {{
    background-color: #005A9E;
}}

QPushButton.secondaryBtn {{
    background-color: {COLOR_BG_SURFACE};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: 500;
    font-size: 9pt;
}}
QPushButton.secondaryBtn:hover {{
    background-color: {COLOR_BG_HOVER};
    border-color: rgba(255, 255, 255, 0.22);
}}

QPushButton.actionBtn {{
    background-color: rgba(255, 255, 255, 0.08);
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 8.5pt;
}}
QPushButton.actionBtn:hover {{
    background-color: rgba(255, 255, 255, 0.14);
}}

/* Progress Bar */
QProgressBar {{
    background-color: rgba(0, 0, 0, 0.35);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 6px;
    text-align: center;
    color: #FFFFFF;
    font-size: 8pt;
    font-weight: 600;
    height: 12px;
}}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {COLOR_ACCENT_BLUE}, stop:1 #06B6D4);
    border-radius: 5px;
}}

/* Status Badges */
QLabel.badgePending {{
    background-color: rgba(160, 160, 165, 0.2);
    color: #D1D5DB;
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 8pt;
    font-weight: 600;
}}
QLabel.badgeCompleted {{
    background-color: rgba(16, 185, 129, 0.2);
    color: #34D399;
    border: 1px solid rgba(16, 185, 129, 0.4);
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 8pt;
    font-weight: 600;
}}
QLabel.badgeAdvanced {{
    background-color: rgba(139, 92, 246, 0.25);
    color: #C4B5FD;
    border: 1px solid rgba(139, 92, 246, 0.45);
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 8pt;
    font-weight: 600;
}}
QLabel.badgeDelayed {{
    background-color: rgba(245, 158, 11, 0.22);
    color: #FCD34D;
    border: 1px solid rgba(245, 158, 11, 0.45);
    border-radius: 6px;
    padding: 2px 8px;
    font-size: 8pt;
    font-weight: 600;
}}

/* Sleek ScrollBar */
QScrollArea {{
    background-color: transparent;
    border: none;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: rgba(255, 255, 255, 0.2);
    border-radius: 3px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: rgba(255, 255, 255, 0.4);
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
"""

DIALOG_STYLE = f"""
QDialog {{
    background-color: #1F1F23;
    color: #FFFFFF;
    font-family: 'Segoe UI', Arial, sans-serif;
}}

QLabel {{
    color: #FFFFFF;
    font-size: 9.5pt;
}}

QLineEdit, QTextEdit, QSpinBox, QDateEdit {{
    background-color: {COLOR_BG_INPUT};
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 6px 10px;
    color: #FFFFFF;
    font-size: 9.5pt;
}}
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDateEdit:focus {{
    border: 1px solid {COLOR_ACCENT_BLUE};
}}

QPushButton {{
    background-color: {COLOR_BG_SURFACE};
    color: #FFFFFF;
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 7px 16px;
    font-size: 9pt;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: {COLOR_BG_HOVER};
}}

QPushButton#primaryAction {{
    background-color: {COLOR_ACCENT_BLUE};
    font-weight: 600;
}}
QPushButton#primaryAction:hover {{
    background-color: {COLOR_ACCENT_HOVER};
}}

/* Calendar Widget */
QCalendarWidget {{
    background-color: #1F1F23;
    color: #FFFFFF;
}}
QCalendarWidget QTableView {{
    selection-background-color: {COLOR_ACCENT_BLUE};
    selection-color: #FFFFFF;
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
}}
QCalendarWidget QToolButton {{
    background-color: transparent;
    color: #FFFFFF;
    border-radius: 4px;
    font-size: 9.5pt;
    font-weight: bold;
}}
QCalendarWidget QToolButton:hover {{
    background-color: {COLOR_BG_HOVER};
}}
QCalendarWidget QMenu {{
    background-color: #2D2D32;
    color: #FFFFFF;
}}
QCalendarWidget QSpinBox {{
    background-color: {COLOR_BG_INPUT};
    color: #FFFFFF;
    border: 1px solid {COLOR_BORDER};
}}
"""

