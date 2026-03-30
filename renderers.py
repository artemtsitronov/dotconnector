"""Rendering functions for UI components"""

from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QImage, QPixmap
from PyQt6.QtCore import Qt

from config import (
    PICKER_WIDTH, PICKER_HEIGHT,
    COLOR_PICKER_BG, COLOR_PICKER_BORDER, COLOR_PICKER_TEXT, HELP_LINES
)
from colors import hsv_to_rgb


def draw_color_picker_panel(painter, canvas):
    """Draw the color picker panel"""
    panel_x = canvas.picker_x
    panel_y = canvas.picker_y
    panel_width = PICKER_WIDTH
    panel_height = PICKER_HEIGHT
    
    # Panel background
    painter.setBrush(QBrush(QColor(*COLOR_PICKER_BG)))
    painter.setPen(QPen(QColor(*COLOR_PICKER_BORDER), 1))
    painter.drawRoundedRect(panel_x, panel_y, panel_width, panel_height, 8, 8)
    
    # Title
    painter.setFont(canvas.font)
    painter.setPen(QPen(QColor(*COLOR_PICKER_TEXT)))
    painter.drawText(panel_x + 10, panel_y + 20, "COLOR")
    
    # Hue slider
    _draw_hue_slider(painter, canvas, panel_x, panel_y, panel_width)
    
    # S/V square
    _draw_sv_square(painter, canvas, panel_x, panel_y, panel_width)
    
    # Color preview
    _draw_color_preview(painter, canvas, panel_x, panel_y, panel_width)


def _draw_hue_slider(painter, canvas, panel_x, panel_y, panel_width):
    """Draw hue slider"""
    slider_y = panel_y + 35
    slider_w = panel_width - 20
    slider_x_start = panel_x + 10
    
    for i in range(int(slider_w)):
        h = (i / slider_w) * 360
        rgb = hsv_to_rgb(h, 1.0, 1.0)
        painter.setPen(QPen(QColor(*rgb), 1))
        painter.drawLine(slider_x_start + i, slider_y, slider_x_start + i, slider_y + 12)
    
    painter.setPen(QPen(QColor(100, 100, 100), 1))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRect(slider_x_start, slider_y, slider_w, 12)
    
    # Hue indicator
    hue_pos = slider_x_start + (canvas.color_picker_hue / 360) * slider_w
    painter.setPen(QPen(QColor(255, 255, 255), 2))
    painter.drawLine(int(hue_pos), slider_y - 2, int(hue_pos), slider_y + 14)


def _draw_sv_square(painter, canvas, panel_x, panel_y, panel_width):
    """Draw saturation/value square"""
    slider_y = panel_y + 35
    slider_w = panel_width - 20
    slider_x_start = panel_x + 10
    
    square_y = slider_y + 25
    square_size = slider_w
    square_x = slider_x_start
    
    # Create or reuse cached pixmap
    if canvas.picker_pixmap is None or canvas.picker_cache_hue != canvas.color_picker_hue:
        canvas.picker_pixmap = QPixmap(int(square_size), int(square_size))
        image = QImage(int(square_size), int(square_size), QImage.Format.Format_RGB32)
        
        for sy in range(int(square_size)):
            for sx in range(int(square_size)):
                s = sx / square_size
                v = 1 - (sy / square_size)
                rgb = hsv_to_rgb(canvas.color_picker_hue, s, v)
                image.setPixel(sx, sy, QColor(*rgb).rgb())
        
        canvas.picker_pixmap.convertFromImage(image)
        canvas.picker_cache_hue = canvas.color_picker_hue
    
    painter.drawPixmap(int(square_x), int(square_y), canvas.picker_pixmap)
    
    painter.setPen(QPen(QColor(100, 100, 100), 1))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRect(square_x, square_y, square_size, square_size)
    
    # Crosshair
    cross_x = square_x + canvas.color_picker_sat * square_size
    cross_y = square_y + (1 - canvas.color_picker_val) * square_size
    painter.setPen(QPen(QColor(255, 255, 255), 1))
    painter.drawLine(int(cross_x - 5), int(cross_y), int(cross_x + 5), int(cross_y))
    painter.drawLine(int(cross_x), int(cross_y - 5), int(cross_x), int(cross_y + 5))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawEllipse(int(cross_x - 6), int(cross_y - 6), 12, 12)


def _draw_color_preview(painter, canvas, panel_x, panel_y, panel_width):
    """Draw color preview box"""
    slider_y = panel_y + 35
    slider_w = panel_width - 20
    slider_x_start = panel_x + 10
    square_y = slider_y + 25
    square_size = slider_w
    square_x = slider_x_start
    
    preview_y = square_y + square_size + 10
    rgb = hsv_to_rgb(canvas.color_picker_hue, canvas.color_picker_sat, canvas.color_picker_val)
    painter.setBrush(QBrush(QColor(*rgb)))
    painter.setPen(QPen(QColor(100, 100, 100), 1))
    painter.drawRect(square_x, preview_y, square_size, 20)


def draw_help_overlay(painter, canvas):
    """Draw help overlay"""
    overlay_w = 420
    overlay_h = 10 + (len(HELP_LINES) + 1) * 22
    
    ox = (canvas.window_width - overlay_w) // 2
    oy = (canvas.window_height - overlay_h) // 2
    
    # Semi-transparent background
    painter.setBrush(QBrush(QColor(20, 20, 20, 220)))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRect(ox, oy, overlay_w, overlay_h)
    
    # Text
    painter.setFont(canvas.font)
    pad_x, pad_y = 12, 12
    y = pad_y
    
    for i, line in enumerate(HELP_LINES):
        if i == 0:
            painter.setPen(QPen(QColor(255, 230, 180)))
        else:
            painter.setPen(QPen(QColor(255, 255, 255)))
        
        painter.drawText(ox + pad_x, oy + y + 14, line)
        y += 22
