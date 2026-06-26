import os
import sys
import json
import cv2

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QImage, QPixmap

BG     = "#0B1120"
CARD   = "#111827"
BORDER = "#1E293B"
WHITE  = "#F8FAFC"
MUTED  = "#64748B"
TEAL   = "#0D9488"
TEALL  = "#2DD4BF"
GREEN  = "#10B981"
RED    = "#EF4444"
BLUE   = "#1D4ED8"
LBLU   = "#3B82F6"


class GestureThread(QThread):
    frame_ready  = pyqtSignal(QImage)
    mode_changed = pyqtSignal(str, str)
    error        = pyqtSignal(str)

    def __init__(self, engine):
        super().__init__()
        self.engine  = engine
        self.running = False

    def run(self):
        self.running = True
        if not self.engine.open_camera():
            self.error.emit("Camera not found")
            return
        while self.running:
            ok, frame = self.engine.read_frame()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            annotated, gesture, mode = self.engine.process_frame(frame)
            rgb  = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb.shape
            qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
            self.frame_ready.emit(qimg.copy())
            self.mode_changed.emit(gesture, mode)
        self.engine.release_camera()

    def stop(self):
        self.running = False
        self.wait(2000)


class Dashboard(QMainWindow):
    def __init__(self, config, config_path):
        super().__init__()
        self.config      = config
        self.config_path = config_path
        self.thread      = None

        from gesture_engine import GestureEngine
        self.engine = GestureEngine(config)

        self.setWindowTitle("Ramtech Gesture Control")
        self.setMinimumSize(780, 560)
        self.setStyleSheet(f"background: {BG};")
        self._build_ui()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(0)

        # HEADER
        header = QHBoxLayout()
        left = QVBoxLayout()
        left.setSpacing(2)
        brand = QLabel("RAMTECH GESTURE")
        brand.setFont(QFont("Calibri", 22, QFont.Bold))
        brand.setStyleSheet(f"color: {WHITE}; letter-spacing: 2px;")
        tagline = QLabel("Touchless Mouse Control — powered by AI")
        tagline.setFont(QFont("Calibri", 11))
        tagline.setStyleSheet(f"color: {MUTED};")
        left.addWidget(brand)
        left.addWidget(tagline)
        badge = QLabel("v1.0.0")
        badge.setFont(QFont("Calibri", 9, QFont.Bold))
        badge.setStyleSheet(f"color: {TEALL}; background: rgba(13,148,136,0.15); border: 1px solid rgba(13,148,136,0.4); border-radius: 10px; padding: 4px 14px;")
        badge.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        header.addLayout(left)
        header.addStretch()
        header.addWidget(badge)
        root.addLayout(header)
        self._sep(root)

        # CONTENT
        content = QHBoxLayout()
        content.setSpacing(20)

        # LEFT — camera
        left_col = QVBoxLayout()
        left_col.setSpacing(12)
        cam_card = QFrame()
        cam_card.setStyleSheet(f"QFrame {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px; }}")
        cam_layout = QVBoxLayout(cam_card)
        cam_layout.setContentsMargins(12, 12, 12, 12)
        cam_title = QLabel("CAMERA PREVIEW")
        cam_title.setFont(QFont("Calibri", 9, QFont.Bold))
        cam_title.setStyleSheet(f"color: {MUTED}; letter-spacing: 2px;")
        cam_layout.addWidget(cam_title)
        self.cam_label = QLabel()
        self.cam_label.setFixedSize(380, 270)
        self.cam_label.setAlignment(Qt.AlignCenter)
        self.cam_label.setStyleSheet(f"background: {BG}; border: 1px solid {BORDER}; border-radius: 8px; color: {MUTED}; font-size: 13px;")
        self.cam_label.setText("Camera off\nPress Start to begin")
        cam_layout.addWidget(self.cam_label)
        left_col.addWidget(cam_card)

        status_row = QHBoxLayout()
        self.gesture_badge = self._make_badge("Gesture: —", MUTED)
        self.mode_badge    = self._make_badge("Mode: STOP", MUTED)
        status_row.addWidget(self.gesture_badge)
        status_row.addWidget(self.mode_badge)
        status_row.addStretch()
        left_col.addLayout(status_row)

        # RIGHT — controls
        right_col = QVBoxLayout()
        right_col.setSpacing(14)

        self.main_btn = QPushButton("▶   Start Gesture Control")
        self.main_btn.setFixedHeight(52)
        self.main_btn.setCursor(Qt.PointingHandCursor)
        self._style_btn(self.main_btn, TEAL, "#0F766E")
        self.main_btn.clicked.connect(self.toggle)
        right_col.addWidget(self.main_btn)

        # gesture guide
        guide_card = QFrame()
        guide_card.setStyleSheet(f"QFrame {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px; }}")
        guide_layout = QVBoxLayout(guide_card)
        guide_layout.setContentsMargins(18, 14, 18, 14)
        guide_layout.setSpacing(8)
        guide_title = QLabel("GESTURE GUIDE")
        guide_title.setFont(QFont("Calibri", 9, QFont.Bold))
        guide_title.setStyleSheet(f"color: {TEALL}; letter-spacing: 2px;")
        guide_layout.addWidget(guide_title)

        for icon, action, desc in [
            ("→", "Move Cursor",  "Point one finger"),
            ("○", "Left Click",   "Pinch and release"),
            ("◎", "Double Click", "Hold pinch 0.8s"),
            ("✦", "Right Click",  "Bunch all fingers"),
            ("↕", "Scroll",       "Two fingers up/down"),
            ("■", "Freeze",        "Make a fist"),
        ]:
            row = QHBoxLayout()
            row.setSpacing(10)
            il = QLabel(icon)
            il.setFont(QFont("Segoe UI Emoji", 14))
            il.setFixedWidth(28)
            al = QLabel(action)
            al.setFont(QFont("Calibri", 11, QFont.Bold))
            al.setStyleSheet(f"color: {WHITE};")
            al.setFixedWidth(105)
            dl = QLabel(desc)
            dl.setFont(QFont("Calibri", 10))
            dl.setStyleSheet(f"color: {MUTED};")
            row.addWidget(il)
            row.addWidget(al)
            row.addWidget(dl)
            row.addStretch()
            guide_layout.addLayout(row)

        right_col.addWidget(guide_card)
        right_col.addStretch()

        btn_row = QHBoxLayout()
        cal_btn = QPushButton("⚙  Calibrate")
        cal_btn.setFixedHeight(40)
        cal_btn.setCursor(Qt.PointingHandCursor)
        self._style_btn_outline(cal_btn, TEALL)
        cal_btn.clicked.connect(self.open_calibration)
        set_btn = QPushButton("🔧  Settings")
        set_btn.setFixedHeight(40)
        set_btn.setCursor(Qt.PointingHandCursor)
        self._style_btn_outline(set_btn, LBLU)
        set_btn.clicked.connect(self.open_settings)
        btn_row.addWidget(cal_btn)
        btn_row.addWidget(set_btn)
        right_col.addLayout(btn_row)

        content.addLayout(left_col, 3)
        content.addLayout(right_col, 2)
        root.addLayout(content)

        self._sep(root)
        footer = QHBoxLayout()
        self.status_lbl = QLabel("● Ready — press Start to activate")
        self.status_lbl.setFont(QFont("Calibri", 11))
        self.status_lbl.setStyleSheet(f"color: {GREEN};")
        credit = QLabel("Sangwani Phiri  —  UNIMA 2026")
        credit.setFont(QFont("Calibri", 10))
        credit.setStyleSheet(f"color: {MUTED};")
        credit.setAlignment(Qt.AlignRight)
        footer.addWidget(self.status_lbl)
        footer.addStretch()
        footer.addWidget(credit)
        root.addLayout(footer)

    def _sep(self, layout):
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background: {BORDER}; margin: 14px 0;")
        layout.addWidget(sep)

    def _make_badge(self, text, color):
        lbl = QLabel(text)
        lbl.setFont(QFont("Calibri", 11, QFont.Bold))
        lbl.setStyleSheet(f"color: {color}; background: rgba(255,255,255,0.04); border: 1px solid {BORDER}; border-radius: 8px; padding: 4px 12px;")
        return lbl

    def _badge_style(self, color):
        return f"color: {color}; background: rgba(255,255,255,0.04); border: 1px solid {BORDER}; border-radius: 8px; padding: 4px 12px; font-size: 11px; font-weight: bold;"

    def _style_btn(self, btn, bg, hover):
        btn.setStyleSheet(f"QPushButton {{ background: {bg}; color: {WHITE}; border: none; border-radius: 10px; font-size: 15px; font-weight: bold; }} QPushButton:hover {{ background: {hover}; }}")

    def _style_btn_outline(self, btn, color):
        btn.setStyleSheet(f"QPushButton {{ background: transparent; color: {color}; border: 1px solid {color}; border-radius: 8px; font-size: 13px; font-weight: bold; padding: 0 16px; }} QPushButton:hover {{ background: {color}; color: #0B1120; }}")

    def toggle(self):
        if self.thread and self.thread.isRunning():
            self._stop()
        else:
            self._start()

    def _start(self):
        self.engine.update_config(self.config)
        self.thread = GestureThread(self.engine)
        self.thread.frame_ready.connect(self._update_frame)
        self.thread.mode_changed.connect(self._update_mode)
        self.thread.error.connect(self._on_error)
        self.thread.start()
        self.main_btn.setText("⏹   Stop Gesture Control")
        self._style_btn(self.main_btn, RED, "#DC2626")
        self.status_lbl.setText("● Active — gesture control running")
        self.status_lbl.setStyleSheet(f"color: {TEALL};")

    def _stop(self):
        if self.thread:
            self.thread.stop()
            self.thread = None
        self.cam_label.clear()
        self.cam_label.setText("Camera off\nPress Start to begin")
        self.main_btn.setText("▶   Start Gesture Control")
        self._style_btn(self.main_btn, TEAL, "#0F766E")
        self.gesture_badge.setText("Gesture: —")
        self.gesture_badge.setStyleSheet(self._badge_style(MUTED))
        self.mode_badge.setText("Mode: STOP")
        self.mode_badge.setStyleSheet(self._badge_style(MUTED))
        self.status_lbl.setText("● Stopped")
        self.status_lbl.setStyleSheet(f"color: {MUTED};")

    def _update_frame(self, qimg):
        pix = QPixmap.fromImage(qimg).scaled(380, 270, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.cam_label.setPixmap(pix)

    def _update_mode(self, gesture, mode):
        c = {"MOVE": GREEN, "CLICK": BLUE, "DOUBLE CLICK": "#8B5CF6",
             "RIGHT CLICK": "#EC4899", "SCROLL": "#06B6D4",
             "STOP": MUTED, "NO HAND": RED}.get(mode, TEALL)
        self.gesture_badge.setText(f"Gesture: {gesture}")
        self.gesture_badge.setStyleSheet(self._badge_style(c))
        self.mode_badge.setText(f"Mode: {mode}")
        self.mode_badge.setStyleSheet(self._badge_style(c))

    def _on_error(self, msg):
        self.status_lbl.setText(f"● Error: {msg}")
        self.status_lbl.setStyleSheet(f"color: {RED};")

    def open_calibration(self):
        was_running = self.thread and self.thread.isRunning()
        if was_running:
            self._stop()
        from gui.calibration import CalibrationWizard
        wizard = CalibrationWizard(self.config, self)
        wizard.calibration_done.connect(self._apply_config)
        wizard.exec_()
        if was_running:
            self._start()

    def open_settings(self):
        from gui.settings_panel import SettingsPanel
        panel = SettingsPanel(self.config, self)
        panel.settings_saved.connect(self._apply_config)
        panel.exec_()

    def _apply_config(self, new_config):
        self.config = new_config
        self.engine.update_config(new_config)
        self._save_config()
        if not new_config.get("calibrated", True):
            self.open_calibration()

    def _save_config(self):
        try:
            with open(self.config_path, "w") as f:
                json.dump(self.config, f, indent=4)
        except Exception as e:
            print("Could not save config:", e)

    def closeEvent(self, event):
        self._stop()
        event.accept()
