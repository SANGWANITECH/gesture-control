import cv2
import mediapipe as mp
import math
import time
import pyautogui
import numpy as np
from collections import deque

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0


class GestureEngine:

    def __init__(self, config):
        self.config = config

        self.SCREEN_W, self.SCREEN_H = pyautogui.size()

        self.CAM_W = 640
        self.CAM_H = 480

        margin = config.get("margin", 80)
        self.ACTIVE_X1 = margin
        self.ACTIVE_Y1 = margin
        self.ACTIVE_X2 = self.CAM_W - margin
        self.ACTIVE_Y2 = self.CAM_H - margin

        buf = config.get("smooth_buffer", 8)
        self.smooth_x        = deque(maxlen=buf)
        self.smooth_y        = deque(maxlen=buf)
        self.gesture_history = deque(maxlen=7)

        self.last_click_time       = 0
        self.last_right_click_time = 0
        self.CLICK_COOLDOWN        = 0.5
        self.HOLD_DOUBLE_CLICK     = config.get("double_click_hold", 0.8)
        self.PINCH_THRESH          = config.get("pinch_threshold", 42)
        self.pinch_start_time      = None
        self.pinch_fired           = False

        self.scroll_ref_y     = None
        self.last_scroll_time = 0
        self.SCROLL_COOLDOWN  = 0.06
        self.prev_scroll_y    = None
        self.scroll_speed     = config.get("scroll_speed", 5)

        self.mode = "STOP"

        self.mp_hands = mp.solutions.hands
        self.hands    = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.75,
            min_tracking_confidence=0.75,
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.cap = None

    def open_camera(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(3, self.CAM_W)
        self.cap.set(4, self.CAM_H)
        return self.cap.isOpened()

    def release_camera(self):
        if self.cap:
            self.cap.release()
            self.cap = None

    def read_frame(self):
        if not self.cap:
            return False, None
        return self.cap.read()

    def dist(self, x1, y1, x2, y2):
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

    def fingers_up(self, lm):
        up = []
        up.append(1 if lm[4].x < lm[3].x else 0)
        for tip, joint in zip([8, 12, 16, 20], [6, 10, 14, 18]):
            up.append(1 if lm[tip].y < lm[joint].y else 0)
        return up

    def get_gesture(self, lm, w, h):
        thumb  = (int(lm[4].x * w),  int(lm[4].y * h))
        index  = (int(lm[8].x * w),  int(lm[8].y * h))
        middle = (int(lm[12].x * w), int(lm[12].y * h))
        ring   = (int(lm[16].x * w), int(lm[16].y * h))
        pinky  = (int(lm[20].x * w), int(lm[20].y * h))

        up = self.fingers_up(lm)
        P  = self.PINCH_THRESH

        d_i = self.dist(thumb[0], thumb[1], index[0],  index[1])
        d_m = self.dist(thumb[0], thumb[1], middle[0], middle[1])
        d_r = self.dist(thumb[0], thumb[1], ring[0],   ring[1])
        d_p = self.dist(thumb[0], thumb[1], pinky[0],  pinky[1])

        if d_i < P and d_m < P and d_r < P and d_p < P:
            return "BUNCH", index
        if d_i < P:
            return "PINCH", index
        if up[1] == 1 and up[2] == 1 and up[3] == 0 and up[4] == 0:
            return "SCROLL", index
        if up[1] == 1 and up[2] == 0:
            return "MOVE", index
        if sum(up) >= 4:
            return "MOVE", index
        if sum(up) == 0:
            return "FIST", index
        return "UNKNOWN", index

    def map_to_screen(self, cx, cy):
        cx = max(self.ACTIVE_X1, min(self.ACTIVE_X2, cx))
        cy = max(self.ACTIVE_Y1, min(self.ACTIVE_Y2, cy))
        sx = int(np.interp(cx, [self.ACTIVE_X1, self.ACTIVE_X2], [0, self.SCREEN_W]))
        sy = int(np.interp(cy, [self.ACTIVE_Y1, self.ACTIVE_Y2], [0, self.SCREEN_H]))
        return sx, sy

    def process_frame(self, img):
        h, w, _ = img.shape
        img_rgb  = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        results  = self.hands.process(img_rgb)
        gesture  = "NONE"

        cv2.rectangle(img,
                      (self.ACTIVE_X1, self.ACTIVE_Y1),
                      (self.ACTIVE_X2, self.ACTIVE_Y2),
                      (100, 100, 100), 1)

        if results.multi_hand_landmarks:
            for handLms in results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(img, handLms, self.mp_hands.HAND_CONNECTIONS)

                raw, index_tip = self.get_gesture(handLms.landmark, w, h)
                self.gesture_history.append(raw)
                gesture = max(set(self.gesture_history), key=self.gesture_history.count)

                cx, cy = index_tip
                sx, sy = self.map_to_screen(cx, cy)
                now    = time.time()

                if gesture == "MOVE":
                    self.mode = "MOVE"
                    self.smooth_x.append(sx)
                    self.smooth_y.append(sy)
                    weights = list(range(1, len(self.smooth_x) + 1))
                    fx = int(sum(x * wt for x, wt in zip(self.smooth_x, weights)) / sum(weights))
                    fy = int(sum(y * wt for y, wt in zip(self.smooth_y, weights)) / sum(weights))
                    pyautogui.moveTo(fx, fy)
                    cv2.circle(img, (cx, cy), 10, (0, 255, 0), -1)
                    self.pinch_start_time = None
                    self.pinch_fired      = False
                    self.scroll_ref_y     = None

                elif gesture == "PINCH":
                    cv2.circle(img, (cx, cy), 15, (0, 0, 255), -1)
                    self.scroll_ref_y = None
                    if self.pinch_start_time is None:
                        self.pinch_start_time = now
                        self.pinch_fired      = False
                    hold = now - self.pinch_start_time
                    bar  = min(int((hold / self.HOLD_DOUBLE_CLICK) * 100), 100)
                    cv2.rectangle(img, (50, 50), (50 + bar, 63), (0, 100, 255), -1)
                    cv2.rectangle(img, (50, 50), (150, 63), (255, 255, 255), 1)
                    if hold >= self.HOLD_DOUBLE_CLICK and not self.pinch_fired:
                        pyautogui.doubleClick()
                        self.mode        = "DOUBLE CLICK"
                        self.pinch_fired = True

                elif gesture == "BUNCH":
                    self.mode = "RIGHT CLICK"
                    cv2.circle(img, (cx, cy), 18, (255, 0, 200), -1)
                    if now - self.last_right_click_time > self.CLICK_COOLDOWN:
                        pyautogui.rightClick()
                        self.last_right_click_time = now
                    self.scroll_ref_y     = None
                    self.pinch_start_time = None
                    self.pinch_fired      = False

                elif gesture == "SCROLL":
                    self.mode = "SCROLL"
                    cv2.circle(img, (cx, cy), 10, (0, 255, 255), -1)
                    if self.scroll_ref_y is None:
                        self.scroll_ref_y  = cy
                        self.prev_scroll_y = cy
                    delta = self.scroll_ref_y - cy
                    if abs(delta) > 6 and now - self.last_scroll_time > self.SCROLL_COOLDOWN:
                        speed  = abs(cy - self.prev_scroll_y) if self.prev_scroll_y else 1
                        amount = max(1, min(int(speed / self.scroll_speed), 8))
                        pyautogui.scroll(amount if delta > 0 else -amount)
                        self.last_scroll_time = now
                        self.prev_scroll_y    = cy
                        self.scroll_ref_y     = cy
                    self.pinch_start_time = None
                    self.pinch_fired      = False

                elif gesture == "FIST":
                    self.mode             = "STOP"
                    self.scroll_ref_y     = None
                    self.pinch_start_time = None
                    self.pinch_fired      = False

                if gesture not in ("PINCH",) and \
                   self.pinch_start_time is not None and \
                   not self.pinch_fired:
                    if now - self.last_click_time > self.CLICK_COOLDOWN:
                        pyautogui.click()
                        self.last_click_time = now
                        self.mode = "CLICK"
                    self.pinch_start_time = None
                    self.pinch_fired      = False

                color_map = {
                    "MOVE":         (0, 255, 0),
                    "CLICK":        (0, 0, 255),
                    "DOUBLE CLICK": (0, 100, 255),
                    "RIGHT CLICK":  (255, 0, 200),
                    "SCROLL":       (0, 255, 255),
                    "STOP":         (120, 120, 120),
                }
                cv2.putText(img, f"Gesture: {gesture}", (50, 35),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(img, f"Mode: {self.mode}", (50, 155),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                            color_map.get(self.mode, (255, 255, 255)), 2)
        else:
            self.pinch_start_time = None
            self.pinch_fired      = False
            cv2.putText(img, "No hand detected", (50, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            gesture = "NO HAND"

        return img, gesture, self.mode

    def update_config(self, config):
        self.config            = config
        self.PINCH_THRESH      = config.get("pinch_threshold", 42)
        self.HOLD_DOUBLE_CLICK = config.get("double_click_hold", 0.8)
        self.scroll_speed      = config.get("scroll_speed", 5)
        margin = config.get("margin", 80)
        self.ACTIVE_X1 = margin
        self.ACTIVE_Y1 = margin
        self.ACTIVE_X2 = self.CAM_W - margin
        self.ACTIVE_Y2 = self.CAM_H - margin

    def close(self):
        self.release_camera()
        self.hands.close()
