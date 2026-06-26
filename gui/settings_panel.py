from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QSlider, QCheckBox, QFrame,
    QScrollArea, QWidget
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

BG     = "#0B1120"
CARD   = "#111827"
CARD2  = "#1A2234"
BORDER = "#1E293B"
WHITE  = "#F8FAFC"
MUTED  = "#64748B"
BLUE   = "#1D4ED8"
LBLU   = "#3B82F6"
TEAL   = "#0D9488"
TEALL  = "#2DD4BF"
GREEN  = "#10B981"


def make_slider(mn, mx, val):
    s = QSlider(Qt.Horizontal)
    s.setMinimum(mn)
    s.setMaximum(mx)
    s.setValue(val)
    s.setStyleSheet("""
        QSlider::groove:horizontal {
            height: 6px; background: #1E293B; border-radius: 3px;
        }
        QSlider::handle:horizontal {
            background: #2DD4BF; width: 16px; height: 16px;
            margin: -5px 0; border-radius: 8px;
        }
        QSlider::sub-page:horizontal {
            background: #0D9488; border-radius: 3px;
        }
    """)
    return s


def section_label(text):
    l = QLabel(text)
    l.setFont(QFont("Calibri", 9, QFont.Bold))
    l.setStyleSheet(f"color: #2DD4BF; letter-spacing: 2px;")
    return l


def separator():
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet("background: #1E293B; margin: 4px 0;")
    return f


class SettingsPanel(QDialog):
    settings_saved = pyqtSignal(dict)

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config.copy()
        self.setWindowTitle("Ramtech Gesture — Settings")
        self.setFixedSize(500, 600)
        self.setStyleSheet(f"background: {BG}; color: {WHITE};")
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # header
        header = QWidget()
        header.setStyleSheet(f"background: {CARD};")
        hl = QVBoxLayout(header)
        hl.setContentsMargins(28, 18, 28, 14)
        title = QLabel("Settings")
        title.setFont(QFont("Calibri", 18, QFont.Bold))
        title.setStyleSheet(f"color: {WHITE};")
        sub = QLabel("Adjust sensitivity, gestures, and behaviour")
        sub.setFont(QFont("Calibri", 11))
        sub.setStyleSheet(f"color: {MUTED};")
        hl.addWidget(title)
        hl.addWidget(sub)
        root.addWidget(header)
        root.addWidget(separator())

        # scrollable body
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"border: none; background: {BG};")
        inner = QWidget()
        inner.setStyleSheet(f"background: {BG};")
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(28, 18, 28, 18)
        layout.setSpacing(12)

        # SENSITIVITY
        layout.addWidget(section_label("SENSITIVITY"))

        # cursor speed
        self.cursor_val = QLabel(f"{self.config.get('cursor_speed', 1.0):.1f}x")
        self.cursor_val.setStyleSheet(f"color: {TEALL}; font-size: 11px; font-weight: bold;")
        layout.addLayout(self._row("Cursor Speed", self.cursor_val))
        self.cursor_slider = make_slider(5, 30, int(self.config.get("cursor_speed", 1.0) * 10))
        self.cursor_slider.valueChanged.connect(lambda v: self.cursor_val.setText(f"{v/10:.1f}x"))
        layout.addWidget(self.cursor_slider)

        # pinch threshold
        self.pinch_val = QLabel(f"{self.config.get('pinch_threshold', 42)}px")
        self.pinch_val.setStyleSheet(f"color: {TEALL}; font-size: 11px; font-weight: bold;")
        layout.addLayout(self._row("Pinch Sensitivity", self.pinch_val))
        self.pinch_slider = make_slider(25, 70, self.config.get("pinch_threshold", 42))
        self.pinch_slider.valueChanged.connect(lambda v: self.pinch_val.setText(f"{v}px"))
        layout.addWidget(self.pinch_slider)
        hint = QLabel("← More sensitive          Less sensitive →")
        hint.setStyleSheet(f"color: {MUTED}; font-size: 10px;")
        layout.addWidget(hint)

        # scroll speed
        self.scroll_val = QLabel(f"{self.config.get('scroll_speed', 5)}")
        self.scroll_val.setStyleSheet(f"color: {TEALL}; font-size: 11px; font-weight: bold;")
        layout.addLayout(self._row("Scroll Speed", self.scroll_val))
        self.scroll_slider = make_slider(1, 15, self.config.get("scroll_speed", 5))
        self.scroll_slider.valueChanged.connect(lambda v: self.scroll_val.setText(f"{v}"))
        layout.addWidget(self.scroll_slider)

        # double click hold
        self.dbl_val = QLabel(f"{self.config.get('double_click_hold', 0.8):.1f}s")
        self.dbl_val.setStyleSheet(f"color: {TEALL}; font-size: 11px; font-weight: bold;")
        layout.addLayout(self._row("Double Click Hold Time", self.dbl_val))
        self.dbl_slider = make_slider(3, 20, int(self.config.get("double_click_hold", 0.8) * 10))
        self.dbl_slider.valueChanged.connect(lambda v: self.dbl_val.setText(f"{v/10:.1f}s"))
        layout.addWidget(self.dbl_slider)

        # margin
        self.margin_val = QLabel(f"{self.config.get('margin', 80)}px")
        self.margin_val.setStyleSheet(f"color: {TEALL}; font-size: 11px; font-weight: bold;")
        layout.addLayout(self._row("Active Zone Margin", self.margin_val))
        self.margin_slider = make_slider(30, 160, self.config.get("margin", 80))
        self.margin_slider.valueChanged.connect(lambda v: self.margin_val.setText(f"{v}px"))
        layout.addWidget(self.margin_slider)

        layout.addWidget(separator())

        # DISPLAY
        layout.addWidget(section_label("DISPLAY"))
        self.cb_camera = self._checkbox(
            "Show camera preview", self.config.get("show_camera", True))
        layout.addWidget(self.cb_camera)

        layout.addWidget(separator())

        # ABOUT
        layout.addWidget(section_label("ABOUT"))
        about = QLabel(
            "Ramtech Gesture Control  v1.0.0\n"
            "Sangwani Phiri · Leilah · Regina\n"
            "UNIMA — Computing Society 2026"
        )
        about.setFont(QFont("Calibri", 11))
        about.setStyleSheet(f"color: {MUTED};")
        layout.addWidget(about)
        layout.addStretch()

        scroll.setWidget(inner)
        root.addWidget(scroll)
        root.addWidget(separator())

        # footer buttons
        footer = QWidget()
        footer.setStyleSheet(f"background: {CARD};")
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(28, 12, 28, 12)

        cancel_btn = QPushButton("Cancel")
        cancel_btn.setStyleSheet(f"QPushButton {{ background: {CARD}; color: {MUTED}; border: 1px solid {BORDER}; border-radius: 8px; padding: 9px 20px; font-size: 13px; }} QPushButton:hover {{ color: {WHITE}; }}")
        cancel_btn.clicked.connect(self.reject)

        recal_btn = QPushButton("Re-calibrate")
        recal_btn.setStyleSheet(f"QPushButton {{ background: transparent; color: {TEALL}; border: 1px solid {TEAL}; border-radius: 8px; padding: 9px 16px; font-size: 13px; }} QPushButton:hover {{ background: {TEAL}; color: {WHITE}; }}")
        recal_btn.clicked.connect(self._recalibrate)

        save_btn = QPushButton("Save Settings")
        save_btn.setStyleSheet(f"QPushButton {{ background: {BLUE}; color: {WHITE}; border: none; border-radius: 8px; padding: 9px 22px; font-size: 13px; font-weight: bold; }} QPushButton:hover {{ background: {LBLU}; }}")
        save_btn.clicked.connect(self._save)

        fl.addWidget(cancel_btn)
        fl.addWidget(recal_btn)
        fl.addStretch()
        fl.addWidget(save_btn)
        root.addWidget(footer)

    def _row(self, name, val_lbl):
        row = QHBoxLayout()
        n = QLabel(name)
        n.setFont(QFont("Calibri", 12))
        n.setStyleSheet(f"color: {WHITE};")
        row.addWidget(n)
        row.addStretch()
        row.addWidget(val_lbl)
        return row

    def _checkbox(self, text, checked):
        cb = QCheckBox(text)
        cb.setChecked(checked)
        cb.setFont(QFont("Calibri", 11))
        cb.setStyleSheet(f"""
            QCheckBox {{ color: {MUTED}; spacing: 10px; }}
            QCheckBox::indicator {{ width:18px; height:18px; border-radius:4px; border: 1px solid {BORDER}; background: {CARD2}; }}
            QCheckBox::indicator:checked {{ background: {TEAL}; border-color: {TEAL}; }}
            QCheckBox:hover {{ color: {WHITE}; }}
        """)
        return cb

    def _save(self):
        self.config["cursor_speed"]      = self.cursor_slider.value() / 10
        self.config["pinch_threshold"]   = self.pinch_slider.value()
        self.config["scroll_speed"]      = self.scroll_slider.value()
        self.config["double_click_hold"] = self.dbl_slider.value() / 10
        self.config["margin"]            = self.margin_slider.value()
        self.config["show_camera"]       = self.cb_camera.isChecked()
        self.settings_saved.emit(self.config)
        self.accept()

    def _recalibrate(self):
        self.config["calibrated"] = False
        self.settings_saved.emit(self.config)
        self.accept()
