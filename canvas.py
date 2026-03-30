"""Drawing canvas widget - main application logic"""

import json
import lzma
from datetime import datetime

from PyQt6.QtWidgets import QWidget, QFileDialog
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont

from config import (
    WINDOW_WIDTH, WINDOW_HEIGHT, GRID_SIZE,
    PICKER_WIDTH, PICKER_HEIGHT, MIN_ZOOM, MAX_ZOOM,
    COLOR_BACKGROUND, COLOR_GRID
)
from colors import hsv_to_rgb


class Canvas(QWidget):
    """Main drawing canvas with all drawing and UI logic"""
    
    def __init__(self):
        super().__init__()
        self._init_window()
        self._init_drawing_state()
        self._init_camera()
        self._init_color_picker()
        self._init_ui()
    
    def _init_window(self):
        """Initialize window properties"""
        self.window_width = WINDOW_WIDTH
        self.window_height = WINDOW_HEIGHT
        self.setFixedSize(self.window_width, self.window_height)
        self.grid_size = GRID_SIZE
    
    def _init_drawing_state(self):
        """Initialize drawing state"""
        self.lines = []  # Each line: ((x1, y1), (x2, y2), (h, s, v))
        self.dots = [(0, 0)]
        self.drawing_pos = None
        self.is_drawing = False
        self.holding_a = False
        self.holding_b = False
        
        # Symmetry modes
        self.sym_h = False
        self.sym_v = False
        self.sym_rot = False
    
    def _init_camera(self):
        """Initialize camera/view settings"""
        self.offset_x = -(self.window_width / 2.0)
        self.offset_y = -(self.window_height / 2.0)
        self.zoom = 1.0
        self.min_zoom = MIN_ZOOM
        self.max_zoom = MAX_ZOOM
        self.is_panning = False
        self.pan_start = None
        self.pan_start_offset = (0.0, 0.0)
    
    def _init_color_picker(self):
        """Initialize color picker"""
        self.color_picker_hue = 0
        self.color_picker_sat = 1.0
        self.color_picker_val = 1.0
        self.picker_x = 20
        self.picker_y = 60
        self.picker_dragging = False
        self.picker_drag_offset = (0, 0)
        self.picker_pixmap = None
        self.picker_cache_hue = None
        self.picker_visible = True
        self.show_help = False

    def _init_ui(self):
        """Initialize UI settings"""
        self.font = QFont("Consolas", 10)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    
    # ========================================
    # COLOR PICKER COLLISION DETECTION
    # ========================================
    
    def mouse_in_color_picker(self, pos):
        """Check if mouse is inside color picker area"""
        x, y = pos.x(), pos.y()
        return (self.picker_x <= x <= self.picker_x + PICKER_WIDTH and
                self.picker_y <= y <= self.picker_y + PICKER_HEIGHT)
    
    def mouse_in_picker_titlebar(self, pos):
        """Check if mouse is in color picker title bar (top 25px)"""
        x, y = pos.x(), pos.y()
        return (self.picker_x <= x <= self.picker_x + PICKER_WIDTH and
                self.picker_y <= y <= self.picker_y + 25)
    
    def handle_color_picker_input(self, pos):
        """Handle mouse input for color picker"""
        slider_y = self.picker_y + 35
        slider_w = PICKER_WIDTH - 20
        slider_x_start = self.picker_x + 10
        
        square_y = slider_y + 25
        square_size = slider_w
        square_x = slider_x_start
        
        x, y = pos.x(), pos.y()
        
        # Check if clicking on hue slider
        if (slider_x_start <= x <= slider_x_start + slider_w and 
            slider_y <= y <= slider_y + 12):
            new_hue = ((x - slider_x_start) / slider_w) * 360
            if self.color_picker_hue != new_hue:
                self.color_picker_hue = new_hue
                self.picker_pixmap = None  # Invalidate cache
            self.update()
            return True
        
        # Check if clicking on S/V square
        if (square_x <= x <= square_x + square_size and 
            square_y <= y <= square_y + square_size):
            self.color_picker_sat = (x - square_x) / square_size
            self.color_picker_val = 1 - (y - square_y) / square_size
            self.update()
            return True
        
        return False
    
    # ========================================
    # COORDINATE TRANSFORMS
    # ========================================
    
    def screen_to_world(self, pos):
        """Convert screen coordinates to world coordinates"""
        sx, sy = pos.x(), pos.y()
        wx = sx / max(self.zoom, 1e-6) + self.offset_x
        wy = sy / max(self.zoom, 1e-6) + self.offset_y
        return wx, wy
    
    def world_to_screen(self, pos):
        """Convert world coordinates to screen coordinates"""
        wx, wy = pos
        sx = int(round((wx - self.offset_x) * self.zoom))
        sy = int(round((wy - self.offset_y) * self.zoom))
        return sx, sy
    
    def snap_to_grid(self, pos):
        """Snap screen position to grid in world coordinates"""
        wx, wy = self.screen_to_world(pos)
        gx = round(wx / self.grid_size) * self.grid_size
        gy = round(wy / self.grid_size) * self.grid_size
        return gx, gy
    
    # ========================================
    # DRAWING OPERATIONS
    # ========================================
    
    def draw_line(self, pos):
        """Draw a line with optional symmetry"""
        pos = self.snap_to_grid(pos)
        
        if not self.is_drawing:
            self.drawing_pos = pos
        else:
            current_color = (self.color_picker_hue, self.color_picker_sat, self.color_picker_val)
            self._add_symmetry_lines(self.drawing_pos, pos, current_color)
        
        # Handle drawing modes
        if self.holding_a:
            return
        if self.holding_b:
            self.drawing_pos = pos
            return
        self.is_drawing = not self.is_drawing
        self.update()
    
    def _add_symmetry_lines(self, w1, w2, color):
        """Add symmetry variants of a line"""
        to_add = [(w1, w2)]
        
        if self.sym_h:
            to_add.append(((w1[0], -w1[1]), (w2[0], -w2[1])))
        if self.sym_v:
            to_add.append(((-w1[0], w1[1]), (-w2[0], w2[1])))
        if self.sym_h and self.sym_v:
            to_add.append(((-w1[0], -w1[1]), (-w2[0], -w2[1])))
        
        if self.sym_rot:
            r90 = ((-w1[1], w1[0]), (-w2[1], w2[0]))
            r180 = ((-w1[0], -w1[1]), (-w2[0], -w2[1]))
            r270 = ((w1[1], -w1[0]), (w2[1], -w2[0]))
            to_add.extend([r90, r180, r270])
        
        # Avoid duplicates
        seen = set()
        for a, b in to_add:
            key = (int(a[0]), int(a[1]), int(b[0]), int(b[1]))
            if key not in seen:
                seen.add(key)
                self.lines.append((a, b, color))
    
    def place_dot(self, pos):
        """Place or remove a dot with optional symmetry"""
        pos = self.snap_to_grid(pos)
        
        to_add = [pos]
        
        if self.sym_h:
            to_add.append((pos[0], -pos[1]))
        if self.sym_v:
            to_add.append((-pos[0], pos[1]))
        if self.sym_h and self.sym_v:
            to_add.append((-pos[0], -pos[1]))
        
        if self.sym_rot:
            r90 = (-pos[1], pos[0])
            r180 = (-pos[0], -pos[1])
            r270 = (pos[1], -pos[0])
            to_add.extend([r90, r180, r270])
        
        # Toggle behavior
        if pos in self.dots:
            for p in to_add:
                if p in self.dots:
                    self.dots.remove(p)
        else:
            for p in to_add:
                if p not in self.dots:
                    self.dots.append(p)
        self.update()
    
    # ========================================
    # FILE OPERATIONS
    # ========================================
    
    def save(self):
        """Save current drawing to a timestamped file"""
        filename = datetime.now().strftime("[%d%m%Y %H%M%S].dct2")
        
        data = {
            'lines': [
                {'start': list(start), 'end': list(end), 'color': list(color)}
                for start, end, color in self.lines
            ],
            'dots': [list(pos) for pos in self.dots]
        }
        
        json_str = json.dumps(data)
        compressed = lzma.compress(json_str.encode('utf-8'))
        
        with open(filename, "wb") as f:
            f.write(compressed)
    
    def load(self, filename):
        """Load a drawing file"""
        try:
            with open(filename, "rb") as f:
                compressed = f.read()
            
            json_str = lzma.decompress(compressed).decode('utf-8')
            data = json.loads(json_str)
            
            self.lines = []
            self.dots = []
            
            for line in data.get('lines', []):
                self.lines.append((
                    tuple(line['start']),
                    tuple(line['end']),
                    tuple(line['color'])
                ))
            
            for pos in data.get('dots', []):
                self.dots.append(tuple(pos))
            
            self.update()
        except Exception as e:
            print(f"Error loading file: {e}")
    
    def open_file_dialog(self):
        """Open file dialog to load a file"""
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open DotConnector file",
            "",
            "DotConnector (*.dct2);;All files (*)"
        )
        
        if filename:
            self.load(filename)
    
    # ========================================
    # EVENT HANDLERS
    # ========================================
    
    def mousePressEvent(self, event):
        pos = event.pos()
        
        if self.picker_visible and self.mouse_in_picker_titlebar(pos):
            self.picker_dragging = True
            self.picker_drag_offset = (pos.x() - self.picker_x, pos.y() - self.picker_y)
            return
        
        if self.picker_visible and self.mouse_in_color_picker(pos):
            self.handle_color_picker_input(pos)
            return
        
        if event.button() == Qt.MouseButton.LeftButton:
            self.draw_line(pos)
        elif event.button() == Qt.MouseButton.RightButton:
            self.place_dot(pos)
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.is_panning = True
            self.pan_start = pos
            self.pan_start_offset = (self.offset_x, self.offset_y)
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.MiddleButton:
            self.is_panning = False
        if event.button() == Qt.MouseButton.LeftButton:
            self.picker_dragging = False
    
    def mouseMoveEvent(self, event):
        if self.picker_visible and self.picker_dragging:
            self.picker_x = event.pos().x() - self.picker_drag_offset[0]
            self.picker_y = event.pos().y() - self.picker_drag_offset[1]
            self.picker_x = max(0, min(self.window_width - PICKER_WIDTH, self.picker_x))
            self.picker_y = max(0, min(self.window_height - PICKER_HEIGHT, self.picker_y))
            self.update()
            return
        
        if self.picker_visible and event.buttons() & Qt.MouseButton.LeftButton:
            if self.mouse_in_color_picker(event.pos()):
                self.handle_color_picker_input(event.pos())
                return
        
        if self.is_panning and self.pan_start is not None:
            dx = event.pos().x() - self.pan_start.x()
            dy = event.pos().y() - self.pan_start.y()
            self.offset_x = self.pan_start_offset[0] - dx / max(self.zoom, 1e-6)
            self.offset_y = self.pan_start_offset[1] - dy / max(self.zoom, 1e-6)
        
        self.update()
    
    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        mx, my = event.position().x(), event.position().y()
        world_before = self.screen_to_world(QPoint(int(mx), int(my)))
        
        new_zoom = self.zoom * 1.1 if delta > 0 else self.zoom / 1.1
        self.zoom = max(self.min_zoom, min(self.max_zoom, new_zoom))
        
        self.offset_x = world_before[0] - mx / max(self.zoom, 1e-6)
        self.offset_y = world_before[1] - my / max(self.zoom, 1e-6)
        self.update()
    
    def keyPressEvent(self, event):
        key = event.key()
        
        if key in (Qt.Key.Key_Z, Qt.Key.Key_X):
            self.holding_a = False
            self.holding_b = False
            if self.is_drawing:
                self.is_drawing = False
            elif self.lines:
                self.lines.pop()
        elif key == Qt.Key.Key_S:
            self.save()
        elif key == Qt.Key.Key_O:
            self.open_file_dialog()
        elif key in (Qt.Key.Key_H, Qt.Key.Key_F1):
            self.show_help = not self.show_help
        elif key == Qt.Key.Key_A:
            self.holding_a = not self.holding_a
        elif key == Qt.Key.Key_B:
            self.holding_b = not self.holding_b
        elif key == Qt.Key.Key_J:
            self.sym_h = not self.sym_h
        elif key == Qt.Key.Key_K:
            self.sym_v = not self.sym_v
        elif key == Qt.Key.Key_L:
            both = not (self.sym_h and self.sym_v)
            self.sym_h = both
            self.sym_v = both
        elif key == Qt.Key.Key_R:
            self.sym_rot = not self.sym_rot
        elif key == Qt.Key.Key_D:
            self.dots = []
        elif key == Qt.Key.Key_C:
            self.picker_visible = not self.picker_visible
        elif key == Qt.Key.Key_Y:
            # Connect all visible dots to each other
            self.connect_visible_dots()

        self.update()
    
    # ========================================
    # RENDERING
    # ========================================
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        self._draw_background(painter)
        self._draw_grid(painter)
        self._draw_dots(painter)
        self._draw_lines(painter)
        self._draw_preview(painter)
        self._draw_ui(painter)
    
    def _draw_background(self, painter):
        """Draw canvas background"""
        painter.fillRect(0, 0, self.window_width, self.window_height, 
                        QColor(*COLOR_BACKGROUND))
    
    def _draw_grid(self, painter):
        """Draw grid"""
        world_left = self.offset_x
        world_top = self.offset_y
        world_right = self.offset_x + self.window_width / max(self.zoom, 1e-6)
        world_bottom = self.offset_y + self.window_height / max(self.zoom, 1e-6)
        
        painter.setPen(QPen(QColor(*COLOR_GRID), 1))
        
        x = (int(world_left) // self.grid_size) * self.grid_size
        while x <= world_right:
            sx = int(round((x - self.offset_x) * self.zoom))
            painter.drawLine(sx, 0, sx, self.window_height)
            x += self.grid_size
        
        y = (int(world_top) // self.grid_size) * self.grid_size
        while y <= world_bottom:
            sy = int(round((y - self.offset_y) * self.zoom))
            painter.drawLine(0, sy, self.window_width, sy)
            y += self.grid_size
    
    def _draw_dots(self, painter):
        """Draw all dots"""
        painter.setPen(QPen(QColor(0, 0, 0), 1))
        painter.setBrush(QBrush(QColor(0, 0, 0)))
        
        for pos in self.dots:
            sx = int(round((pos[0] - self.offset_x) * self.zoom))
            sy = int(round((pos[1] - self.offset_y) * self.zoom))
            r = max(1, int(round(4 * self.zoom)))
            painter.drawEllipse(sx - r, sy - r, r * 2, r * 2)
    
    def _draw_lines(self, painter):
        """Draw all lines with their colors"""
        for start, end, color in self.lines:
            rgb = hsv_to_rgb(color[0], color[1], color[2])
            painter.setPen(QPen(QColor(*rgb), 1))
            
            s1x = int(round((start[0] - self.offset_x) * self.zoom))
            s1y = int(round((start[1] - self.offset_y) * self.zoom))
            s2x = int(round((end[0] - self.offset_x) * self.zoom))
            s2y = int(round((end[1] - self.offset_y) * self.zoom))
            painter.drawLine(s1x, s1y, s2x, s2y)
    
    def _draw_preview(self, painter):
        """Draw preview line and symmetry previews"""
        if not (self.is_drawing and self.drawing_pos):
            return
        
        mouse_pos = self.mapFromGlobal(self.cursor().pos())
        if self.mouse_in_color_picker(mouse_pos):
            return
        
        s1x = int(round((self.drawing_pos[0] - self.offset_x) * self.zoom))
        s1y = int(round((self.drawing_pos[1] - self.offset_y) * self.zoom))
        
        end_world = self.snap_to_grid(mouse_pos)
        s2x = int(round((end_world[0] - self.offset_x) * self.zoom))
        s2y = int(round((end_world[1] - self.offset_y) * self.zoom))
        
        painter.setPen(QPen(QColor(100, 100, 100), 1))
        painter.drawLine(s1x, s1y, s2x, s2y)
        
        self._draw_symmetry_preview(painter, self.drawing_pos, end_world)
    
    def _draw_symmetry_preview(self, painter, w1, w2):
        """Draw symmetry preview lines"""
        preview_lines = []
        
        if self.sym_h or self.sym_v:
            if self.sym_h:
                preview_lines.append(((w1[0], -w1[1]), (w2[0], -w2[1])))
            if self.sym_v:
                preview_lines.append(((-w1[0], w1[1]), (-w2[0], w2[1])))
            if self.sym_h and self.sym_v:
                preview_lines.append(((-w1[0], -w1[1]), (-w2[0], -w2[1])))
            
            painter.setPen(QPen(QColor(150, 150, 150), 1))
            for mw1, mw2 in preview_lines:
                ms1x = int(round((mw1[0] - self.offset_x) * self.zoom))
                ms1y = int(round((mw1[1] - self.offset_y) * self.zoom))
                ms2x = int(round((mw2[0] - self.offset_x) * self.zoom))
                ms2y = int(round((mw2[1] - self.offset_y) * self.zoom))
                painter.drawLine(ms1x, ms1y, ms2x, ms2y)
        
        if self.sym_rot:
            rot_lines = [
                ((-w1[1], w1[0]), (-w2[1], w2[0])),
                ((-w1[0], -w1[1]), (-w2[0], -w2[1])),
                ((w1[1], -w1[0]), (w2[1], -w2[0]))
            ]
            
            painter.setPen(QPen(QColor(120, 120, 200), 1))
            for rw1, rw2 in rot_lines:
                rs1x = int(round((rw1[0] - self.offset_x) * self.zoom))
                rs1y = int(round((rw1[1] - self.offset_y) * self.zoom))
                rs2x = int(round((rw2[0] - self.offset_x) * self.zoom))
                rs2y = int(round((rw2[1] - self.offset_y) * self.zoom))
                painter.drawLine(rs1x, rs1y, rs2x, rs2y)
    
    def _draw_ui(self, painter):
        """Draw UI elements"""
        self._draw_tooltip(painter)
        self._draw_status(painter)
        
        if self.picker_visible:
            self._draw_color_picker(painter)

        if self.show_help:
            self._draw_help(painter)
    
    def _draw_tooltip(self, painter):
        """Draw coordinate tooltip"""
        mouse_pos = self.mapFromGlobal(self.cursor().pos())
        
        if self.mouse_in_color_picker(mouse_pos):
            return
        
        grid_pos = self.snap_to_grid(mouse_pos)
        text = f"{int(grid_pos[0] // self.grid_size)},{int(grid_pos[1] // self.grid_size)}"
        
        posx, posy = mouse_pos.x() + 10, mouse_pos.y() + 10
        painter.setFont(self.font)
        metrics = painter.fontMetrics()
        text_width = metrics.horizontalAdvance(text)
        text_height = metrics.height()
        
        painter.setBrush(QBrush(QColor(0, 0, 0)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(posx, posy, text_width + 20, text_height + 8, 4, 4)
        
        painter.setPen(QPen(QColor(255, 255, 255)))
        painter.drawText(posx + 10, posy + text_height, text)
    
    def _draw_status(self, painter):
        """Draw status bar"""
        painter.setFont(self.font)
        painter.setPen(QPen(QColor(50, 50, 50)))
        painter.drawText(10, self.window_height - 6, "Press H for help")
        
        sym_text = (
            f"Sym H:{'1' if self.sym_h else '0'} "
            f"V:{'1' if self.sym_v else '0'} "
            f"R:{'1' if self.sym_rot else '0'}"
        )
        painter.drawText(10, 20, sym_text)
    
    def _draw_color_picker(self, painter):
        """Draw color picker panel"""
        from renderers import draw_color_picker_panel
        draw_color_picker_panel(painter, self)

    def _draw_help(self, painter):
        """Draw help overlay"""
        from renderers import draw_help_overlay
        draw_help_overlay(painter, self)

    # ========================================
    # BULK OPERATIONS
    # ========================================

    def connect_visible_dots(self):
        """Connect every visible dot to every other visible dot.

        Uses existing symmetry logic via `_add_symmetry_lines` so behavior
        matches the normal line creation path.
        """
        # Collect visible dots (screen-space inside window)
        visible = []
        for p in self.dots:
            sx = int(round((p[0] - self.offset_x) * self.zoom))
            sy = int(round((p[1] - self.offset_y) * self.zoom))
            if 0 <= sx <= self.window_width and 0 <= sy <= self.window_height:
                visible.append(p)

        if len(visible) < 2:
            return

        current_color = (self.color_picker_hue, self.color_picker_sat, self.color_picker_val)

        # Add a line for each unique pair
        n = len(visible)
        for i in range(n):
            for j in range(i + 1, n):
                self._add_symmetry_lines(visible[i], visible[j], current_color)

        self.update()
