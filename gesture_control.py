import cv2
import mediapipe as mp
import math
import time
import pyautogui
import numpy as np
from collections import deque

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

SCREEN_W, SCREEN_H = pyautogui.size()
CAM_W, CAM_H = 640, 480

MARGIN = 80
ACTIVE_X1, ACTIVE_Y1 = MARGIN, MARGIN
ACTIVE_X2, ACTIVE_Y2 = CAM_W - MARGIN, CAM_H - MARGIN

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.75,
    min_tracking_confidence=0.75
)
mp_draw = mp.solutions.drawing_utils

cap = cv2.VideoCapture(0)
cap.set(3, CAM_W)
cap.set(4, CAM_H)

smooth_x = deque(maxlen=8)
smooth_y = deque(maxlen=8)
gesture_history = deque(maxlen=7)

last_click_time = 0
last_right_click_time = 0
CLICK_COOLDOWN = 0.5
HOLD_DOUBLE_CLICK = 0.8

pinch_start_time = None
pinch_fired = False

scroll_ref_y = None
last_scroll_time = 0
SCROLL_COOLDOWN = 0.06
prev_scroll_y = None

mode = "STOP"


def dist(x1, y1, x2, y2):
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def fingers_up(lm):
    up = []
    up.append(1 if lm[4].x < lm[3].x else 0)
    for tip, joint in zip([8, 12, 16, 20], [6, 10, 14, 18]):
        up.append(1 if lm[tip].y < lm[joint].y else 0)
    return up


def get_gesture(lm, w, h):
    thumb  = (int(lm[4].x * w),  int(lm[4].y * h))
    index  = (int(lm[8].x * w),  int(lm[8].y * h))
    middle = (int(lm[12].x * w), int(lm[12].y * h))
    ring   = (int(lm[16].x * w), int(lm[16].y * h))
    pinky  = (int(lm[20].x * w), int(lm[20].y * h))

    up = fingers_up(lm)

    d_index  = dist(thumb[0], thumb[1], index[0],  index[1])
    d_middle = dist(thumb[0], thumb[1], middle[0], middle[1])
    d_ring   = dist(thumb[0], thumb[1], ring[0],   ring[1])
    d_pinky  = dist(thumb[0], thumb[1], pinky[0],  pinky[1])

    PINCH = 42

    # RIGHT CLICK — all 4 fingers bunched to thumb
    if d_index < PINCH and d_middle < PINCH and d_ring < PINCH and d_pinky < PINCH:
        return "BUNCH", index

    # LEFT CLICK / DOUBLE CLICK — only thumb + index pinch
    if d_index < PINCH:
        return "PINCH", index

    # SCROLL — index + middle up, ring + pinky down
    if up[1] == 1 and up[2] == 1 and up[3] == 0 and up[4] == 0:
        return "SCROLL", index

    # MOVE — index only OR open hand
    if up[1] == 1 and up[2] == 0:
        return "MOVE", index
    if sum(up) >= 4:
        return "MOVE", index

    # STOP — fist
    if sum(up) == 0:
        return "FIST", index

    return "UNKNOWN", index


def map_to_screen(cx, cy):
    cx = max(ACTIVE_X1, min(ACTIVE_X2, cx))
    cy = max(ACTIVE_Y1, min(ACTIVE_Y2, cy))
    sx = int(np.interp(cx, [ACTIVE_X1, ACTIVE_X2], [0, SCREEN_W]))
    sy = int(np.interp(cy, [ACTIVE_Y1, ACTIVE_Y2], [0, SCREEN_H]))
    return sx, sy


while True:
    success, img = cap.read()
    if not success:
        break

    img = cv2.flip(img, 1)
    h, w, _ = img.shape
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    gesture = "NONE"
    cv2.rectangle(img, (ACTIVE_X1, ACTIVE_Y1), (ACTIVE_X2, ACTIVE_Y2), (180, 180, 180), 1)

    if results.multi_hand_landmarks:
        for handLms in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)

            raw_gesture, index_tip = get_gesture(handLms.landmark, w, h)
            gesture_history.append(raw_gesture)
            gesture = max(set(gesture_history), key=gesture_history.count)

            cx, cy = index_tip
            sx, sy = map_to_screen(cx, cy)
            now = time.time()

            # ── MOVE ──────────────────────────────────────────────
            if gesture == "MOVE":
                mode = "MOVE"
                smooth_x.append(sx)
                smooth_y.append(sy)
                weights = list(range(1, len(smooth_x) + 1))
                final_x = int(sum(x * wt for x, wt in zip(smooth_x, weights)) / sum(weights))
                final_y = int(sum(y * wt for y, wt in zip(smooth_y, weights)) / sum(weights))
                pyautogui.moveTo(final_x, final_y)
                cv2.circle(img, (cx, cy), 10, (0, 255, 0), -1)
                pinch_start_time = None
                pinch_fired = False
                scroll_ref_y = None

            # ── PINCH — left click or hold for double click ────────
            elif gesture == "PINCH":
                cv2.circle(img, (cx, cy), 15, (0, 0, 255), -1)
                scroll_ref_y = None

                if pinch_start_time is None:
                    pinch_start_time = now
                    pinch_fired = False

                hold_duration = now - pinch_start_time

                # Progress bar so user sees hold charging
                bar_fill = int((hold_duration / HOLD_DOUBLE_CLICK) * 100)
                bar_fill = min(bar_fill, 100)
                cv2.rectangle(img, (50, 50), (50 + bar_fill, 63), (0, 100, 255), -1)
                cv2.rectangle(img, (50, 50), (150, 63), (255, 255, 255), 1)

                if hold_duration >= HOLD_DOUBLE_CLICK and not pinch_fired:
                    pyautogui.doubleClick()
                    mode = "DOUBLE CLICK"
                    pinch_fired = True
                    print("DOUBLE CLICK")

            # ── RIGHT CLICK — all fingers bunched ─────────────────
            elif gesture == "BUNCH":
                mode = "RIGHT CLICK"
                cv2.circle(img, (cx, cy), 18, (255, 0, 200), -1)
                if now - last_right_click_time > CLICK_COOLDOWN:
                    pyautogui.rightClick()
                    last_right_click_time = now
                    print("RIGHT CLICK")
                scroll_ref_y = None
                pinch_start_time = None
                pinch_fired = False

            # ── SCROLL ─────────────────────────────────────────────
            elif gesture == "SCROLL":
                mode = "SCROLL"
                cv2.circle(img, (cx, cy), 10, (0, 255, 255), -1)
                if scroll_ref_y is None:
                    scroll_ref_y = cy
                    prev_scroll_y = cy
                delta = scroll_ref_y - cy
                if abs(delta) > 6 and now - last_scroll_time > SCROLL_COOLDOWN:
                    speed = abs(cy - prev_scroll_y) if prev_scroll_y else 1
                    amount = max(1, min(int(speed / 5), 8))
                    direction = 1 if delta > 0 else -1
                    pyautogui.scroll(direction * amount)
                    last_scroll_time = now
                    prev_scroll_y = cy
                    scroll_ref_y = cy
                pinch_start_time = None
                pinch_fired = False

            # ── FIST / STOP ────────────────────────────────────────
            elif gesture == "FIST":
                mode = "STOP"
                scroll_ref_y = None
                pinch_start_time = None
                pinch_fired = False

            # ── PINCH RELEASED → fire single click ─────────────────
            if gesture not in ("PINCH",) and pinch_start_time is not None and not pinch_fired:
                if now - last_click_time > CLICK_COOLDOWN:
                    pyautogui.click()
                    last_click_time = now
                    mode = "CLICK"
                    print("LEFT CLICK")
                pinch_start_time = None
                pinch_fired = False

            # ── UI ─────────────────────────────────────────────────
            color_map = {
                "MOVE":         (0, 255, 0),
                "CLICK":        (0, 0, 255),
                "DOUBLE CLICK": (0, 100, 255),
                "RIGHT CLICK":  (255, 0, 200),
                "SCROLL":       (0, 255, 255),
                "STOP":         (120, 120, 120),
            }
            cv2.putText(img, f"Gesture: {gesture}", (50, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.putText(img, f"Mode: {mode}", (50, 155),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color_map.get(mode, (255,255,255)), 2)

    else:
        pinch_start_time = None
        pinch_fired = False
        cv2.putText(img, "No hand detected", (50, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

    cv2.imshow("Ramtech Gesture Control", img)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()