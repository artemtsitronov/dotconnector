# Window configuration
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 600
GRID_SIZE = 20

# Color picker configuration
PICKER_WIDTH = 160
PICKER_HEIGHT = 240

# Zoom configuration
MIN_ZOOM = 0.25
MAX_ZOOM = 4.0

# UI Colors
COLOR_BACKGROUND = (230, 230, 230)
COLOR_GRID = (200, 200, 200)
COLOR_PICKER_BG = (35, 35, 35)
COLOR_PICKER_BORDER = (60, 60, 60)
COLOR_PICKER_TEXT = (200, 200, 200)

# Help text
HELP_LINES = [
    "Shortcuts:",
    "Left Click: place/start/end line (snaps to grid)",
    "Right Click: place/remove dot (snaps to grid)",
    "Z or X: undo last line / cancel current drawing",
    "S: save to timestamped file",
    "O: open file (file dialog)",
    "A: toggle A-Mode (affects line placement)",
    "B: toggle B-Mode (affects line placement)",
    "J: toggle horizontal symmetry",
    "K: toggle vertical symmetry",
    "L: toggle four-way symmetry (both axes)",
    "R: toggle rotational symmetry (90° steps)",
    "D: erase all dots",
    "Y: connect all visible dots",
    "C: toggle color picker visibility",
    "H or F1: toggle this help",
    "Esc or close window: exit",
]
