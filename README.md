# RamTech Gesture Control

> Touchless mouse control using hand gestures — no special hardware required.

**Developed by:** Sangwani Phiri | BSc Computer Science, University of Malawi (UNIMA) | RamTech  
**Presented at:** UNIMA Computing Society Symposium 2026  
**Status:** ✅ Operational

---

## What It Does

RamTech Gesture Control turns any laptop webcam into a touchless input device. By tracking hand movements in real time, users can move the mouse cursor and perform clicks without touching the keyboard or mouse. Designed as an accessibility tool for people with physical disabilities and as a demonstration of applied computer vision.

---

## Key Features

- **Real-time hand tracking** — MediaPipe detects and tracks hand landmarks at 30fps
- **Cursor movement** — index fingertip position maps directly to screen coordinates
- **Click gestures** — pinch gesture (index + thumb) triggers mouse click
- **Smoothing algorithm** — stabilises cursor movement to eliminate jitter
- **GUI dashboard** — visual feedback showing hand landmarks and gesture state
- **Settings panel** — configurable sensitivity, smoothing strength, and screen mapping
- **Calibration interface** — maps camera field of view to screen boundaries

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.10 |
| Computer Vision | OpenCV |
| Hand Tracking | MediaPipe |
| Mouse Control | PyAutoGUI |
| GUI | Tkinter |

---

## Installation

```bash
# Clone the repository
git clone https://github.com/SANGWANITECH/gesture-control.git
cd gesture-control

# Install dependencies
pip install opencv-python mediapipe pyautogui

# Run
python3 main.py
```

---

## How It Works

1. Webcam captures live video frames
2. MediaPipe detects 21 hand landmarks per frame
3. Index fingertip coordinates are mapped to screen resolution
4. Smoothing filter reduces jitter from natural hand tremor
5. Pinch distance between index and thumb triggers click events
6. PyAutoGUI moves the system cursor and fires click events

---

## Part of RamTech AI

This gesture module is part of the larger **RamTech AI** system — a combined voice and gesture computer control platform built for accessibility. The full system allows users to control their computer entirely hands-free using voice commands and hand gestures simultaneously.

---

## Developer

**Sangwani Phiri**  
BSc Computer Science · University of Malawi (UNIMA)  
Founder · RamTech · Zomba, Malawi  
🌐 [ram-techs.online](https://ram-techs.online)  
GitHub: [@SANGWANITECH](https://github.com/SANGWANITECH)

---

*Built in Malawi 🇲🇼*
