import cv2
import time
import math
import numpy as np

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
from PyQt5.QtGui import QFont, QImage, QPixmap

BG     = "#0B1120"
CARD   = "#111827"
BORDER = "#1E293B"
WHITE  = "#F8FAFC"
MUTED  = "#64748B"
TEAL   = "#0D9488"
TEALL  = "#2DD4BF"
GOLD   = "#F59E0B"
GREEN  = "#10B981"


class CalibrationThread(QThread):
    frame_ready    = pyqtSignal(QImage)
    hand_size_done = pyqtSignal(float)
    finished       = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.running = True
        self.samples = []

    def run(self):
        import mediapipe as mp
        mp_hands = mp.solutions.hands
        hands    = mp_hands.Hands(max_num_hands=1,
                                  min_detection_confidence=0.75,
                                  min_tracking_confidence=0.75)
        mp_draw  = mp.solutions.drawing_utils

        cap = cv2.VideoCapture(0)
        cap.set(3, 640)
        cap.set(4, 480)

        start         = time.time()
        collect_after = 1.5
        duration      = 3.0

        while self.running:
            ok, img = cap.read()
            if not ok:
                break

            img     = cv2.flip(img, 1)
            h, w, _ = img.shape
            rgb     = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)
            elapsed = time.time() - start

            cx, cy, box = w // 2, h // 2, 180
            cv2.rectangle(img, (cx-box, cy-box), (cx+box, cy+box), (0,200,150), 2)
            cv2.putText(img, "Hold open hand in the box",
                        (60, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0,255,150), 2)

            if results.multi_hand_landmarks:
                for lm in results.multi_hand_landmarks:
                    mp_draw.draw_landmarks(img, lm, mp_hands.HAND_CONNECTIONS)
                    if collect_after < elapsed < collect_after + duration:
                        p0 = lm.landmark[0]
                        p9 = lm.landmark[9]
                        pw = math.dist(
                            (p0.x * w, p0.y * h),
                            (p9.x * w, p9.y * h)
                        )
                        self.samples.append(pw)
                    prog  = max(0, min(1, (elapsed - collect_after) / duration))
                    bar_w = int(prog * (box * 2))
                    cv2.rectangle(img, (cx-box, cy+box+8),
                                  (cx-box+bar_w, cy+box+20), (0,200,150), -1)
                    cv2.rectangle(img, (cx-box, cy+box+8),
                                  (cx+box, cy+box+20), (255,255,255), 1)

            qimg = QImage(rgb.data, w, h, rgb.strides[0], QImage.Format_RGB888)
            self.frame_ready.emit(qimg.copy())

            if elapsed > collect_after + duration + 0.5:
                break

        cap.release()
        hands.close()

        if self.samples:
            self.hand_size_done.emit(float(np.mean(self.samples)))

        self.finished.emit()

    def stop(self):
        self.running = False


class CalibrationWizard(QDialog):
    calibration_done = pyqtSignal(dict)

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config.copy()
        self.thread = None
        self.setWindowTitle("Ramtech — Calibration")
        self.setFixedSize(640, 480)
        self.setStyleSheet(f"background: {BG}; color: {WHITE};")
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(12)

        title = QLabel("Hand Calibration")
        title.setFont(QFont("Calibri", 18, QFont.Bold))
        title.setStyleSheet(f"color: {WHITE};")
        root.addWidget(title)

        sub = QLabel("Calibrates pinch threshold to your specific hand size. Takes 5 seconds.")
        sub.setFont(QFont("Calibri", 11))
        sub.setStyleSheet(f"color: {MUTED};")
        sub.setWordWrap(True)
        root.addWidget(sub)

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background: {BORDER};")
        root.addWidget(sep)

        self.instruction = QLabel("Click Start, then hold your open hand in the green box.")
        self.instruction.setFont(QFont("Calibri", 11))
        self.instruction.setStyleSheet(f"color: {MUTED};")
        self.instruction.setWordWrap(True)
        root.addWidget(self.instruction)

        self.cam_view = QLabel("Camera preview will appear here")
        self.cam_view.setFixedSize(460, 280)
        self.cam_view.setAlignment(Qt.AlignCenter)
        self.cam_view.setStyleSheet(
            f"background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px; color: {MUTED};")
        root.addWidget(self.cam_view, alignment=Qt.AlignCenter)

        self.status_lbl = QLabel("Ready to calibrate.")
        self.status_lbl.setFont(QFont("Calibri", 11))
        self.status_lbl.setStyleSheet(f"color: {MUTED};")
        root.addWidget(self.status_lbl)

        btn_row = QHBoxLayout()

        self.skip_btn = QPushButton("Skip")
        self.skip_btn.setStyleSheet(f"QPushButton {{ background: {CARD}; color: {MUTED}; border: 1px solid {BORDER}; border-radius: 8px; padding: 9px 22px; font-size: 13px; }} QPushButton:hover {{ color: {WHITE}; }}")
        self.skip_btn.clicked.connect(self._skip)

        self.start_btn = QPushButton("▶  Start Calibration")
        self.start_btn.setStyleSheet(f"QPushButton {{ background: {TEAL}; color: {WHITE}; border: none; border-radius: 8px; padding: 9px 24px; font-size: 13px; font-weight: bold; }} QPushButton:hover {{ background: {TEALL}; color: #0B1120; }}")
        self.start_btn.clicked.connect(self._start)

        btn_row.addWidget(self.skip_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.start_btn)
        root.addLayout(btn_row)

    def _start(self):
        self.start_btn.setEnabled(False)
        self.start_btn.setText("Calibrating...")
        self.status_lbl.setText("Hold your open hand in the green box...")
        self.status_lbl.setStyleSheet(f"color: {GOLD};")

        self.thread = CalibrationThread()
        self.thread.frame_ready.connect(self._show_frame)
        self.thread.hand_size_done.connect(self._got_size)
        self.thread.finished.connect(self._done)
        self.thread.start()

    def _show_frame(self, qimg):
        pix = QPixmap.fromImage(qimg).scaled(460, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.cam_view.setPixmap(pix)

    def _got_size(self, palm_px):
        pinch = max(30, min(65, int(palm_px * 0.35)))
        self.config["pinch_threshold"] = pinch
        self.status_lbl.setText(f"Done! Hand size: {palm_px:.0f}px — pinch threshold set to {pinch}px")
        self.status_lbl.setStyleSheet(f"color: {GREEN};")

    def _done(self):
        self.config["calibrated"] = True
        self.start_btn.setText("✓  Finish")
        self.start_btn.setStyleSheet(f"QPushButton {{ background: {GREEN}; color: {WHITE}; border: none; border-radius: 8px; padding: 9px 24px; font-size: 13px; font-weight: bold; }}")
        self.start_btn.setEnabled(True)
        self.start_btn.clicked.disconnect()
        self.start_btn.clicked.connect(self._finish)

    def _finish(self):
        self.calibration_done.emit(self.config)
        self.accept()

    def _skip(self):
        self.calibration_done.emit(self.config)
        self.reject()

    def closeEvent(self, event):
        if self.thread:
            self.thread.stop()
            self.thread.wait(1000)
        event.accept()
