# DotConnector

A keyboard-driven, symmetrical dot-and-line drawing tool built with PyQt6.

## Screenshots

| | |
|:---:|:---:|
| ![](screenshots/1.png) | ![](screenshots/2.png) |

## Description

DotConnector is a grid-snapping vector sketchpad focused on creating symmetrical patterns. You place dots and draw lines on an infinite, pannable canvas. Symmetry modes mirror your strokes in real time across horizontal, vertical, and rotational axes. An HSV color picker lets you color each line. Drawings are saved as LZMA-compressed JSON (`.dct2`).

## Requirements

- Python 3.10+
- PyQt6

```
pip install PyQt6
```

## Usage

```
python main_app.py
```

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| Left Click | Place / start / end line (snaps to grid) |
| Right Click | Place / remove dot (snaps to grid) |
| Middle Click + Drag | Pan canvas |
| Scroll Wheel | Zoom in / out |
| `Z` or `X` | Undo last line / cancel current drawing |
| `S` | Save to timestamped `.dct2` file |
| `O` | Open file dialog |
| `A` | Toggle A-Mode (continuous line) |
| `B` | Toggle B-Mode (anchored line) |
| `J` | Toggle horizontal symmetry |
| `K` | Toggle vertical symmetry |
| `L` | Toggle four-way symmetry (both axes) |
| `R` | Toggle rotational symmetry (90° steps) |
| `D` | Erase all dots |
| `Y` | Connect all visible dots |
| `C` | Toggle color picker |
| `H` or `F1` | Toggle help overlay |

## File Format

`.dct2` files are LZMA-compressed JSON containing line data (start, end, HSV color) and dot positions. Example files are in the `examples/` folder.

## License

MIT
