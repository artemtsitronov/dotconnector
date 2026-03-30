"""Main entry point for DotConnector application"""

import sys
from PyQt6.QtWidgets import QApplication, QMainWindow

from canvas import Canvas


class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DotConnector")
        self.canvas = Canvas()
        self.setCentralWidget(self.canvas)
        self.setFixedSize(1200, 600)


def main():
    """Application entry point"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
