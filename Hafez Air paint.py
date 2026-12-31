import cv2
import mediapipe as mp
import numpy as np
import os
import time
import urllib.request
import keyboard

from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# ---------------- SETTINGS ----------------

MODEL_FILE = "hand_landmarker.task"

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/"
    "hand_landmarker.task"
)

WIDTH = 1280
HEIGHT = 720

BRUSH_SIZE = 8
ERASER_SIZE = 45

COLORS = {
    "1": ("BLUE", (255, 0, 0)),
    "2": ("GREEN", (0, 255, 0)),
    "3": ("RED", (0, 0, 255)),
    "4": ("YELLOW", (0, 255, 255)),
    "5": ("PURPLE", (255, 0, 255)),
    "6": ("WHITE", (255, 255, 255))
}

BLUE = (255, 120, 30)
WHITE = (255, 255, 255)
DARK = (25, 25, 25)

# ---------------- MODEL DOWNLOAD ----------------

if not os.path.exists(MODEL_FILE):
    print("Downloading hand tracking model...")

    try:
        urllib.request.urlretrieve(MODEL_URL, MODEL_FILE)
        print("Model downloaded successfully!")

    except Exception as error:
        raise RuntimeError(
            f"Could not download model: {error}"
        )

# ---------------- MEDIAPIPE ----------------

options = vision.HandLandmarkerOptions(
    base_options=python.BaseOptions(
        model_asset_path=MODEL_FILE
    ),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=2
)

detector = vision.HandLandmarker.create_from_options(options)

# ---------------- CAMERA ----------------

camera = cv2.VideoCapture(0)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

if not camera.isOpened():
    detector.close()
    raise RuntimeError("Camera could not be opened!")

# ---------------- VARIABLES ----------------

canvas = None
previous_point = None

selected_color = COLORS["1"][1]
selected_color_name = COLORS["1"][0]

brush_size = BRUSH_SIZE
eraser = False

last_timestamp = 0
fps = 0
last_fps_time = time.time()
frame_counter = 0

# ---------------- FUNCTIONS ----------------

def finger_up(hand, tip, pip):
    return hand[tip].y < hand[pip].y


def draw_text(frame, text, position, size=0.6, color=WHITE):
    cv2.putText(
        frame,
        text,
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        size,
        color,
        2,
        cv2.LINE_AA
    )


def draw_interface(frame):
    h, w = frame.shape[:2]

    # Header
    cv2.rectangle(
        frame,
        (0, 0),
        (w, 95),
        DARK,
        -1
    )

    draw_text(
        frame,
        "CHATGPT AIR PAINT PRO",
        (20, 35),
        0.85
    )

    draw_text(
        frame,
        "1-6 COLORS | E ERASER | C CLEAR | S SAVE | Q EXIT",
        (20, 70),
        0.45,
        (200, 200, 200)
    )

    # Color palette
    x = 520

    for key, (name, color) in COLORS.items():
        cv2.circle(
            frame,
            (x, 35),
            13,
            color,
            -1
        )

        if selected_color_name == name and not eraser:
            cv2.circle(
                frame,
                (x, 35),
                18,
                WHITE,
                2
            )

        draw_text(
            frame,
            key,
            (x - 5, 72),
            0.4
        )

        x += 65

    # Status
    status = "ERASER" if eraser else "DRAW"

    status_color = (
        (0, 200, 255) if eraser else (0, 255, 100)
    )

    draw_text(
        frame,
        status,
        (w - 150, 35),
        0.65,
        status_color
    )

    draw_text(
        frame,
        f"Brush: {brush_size}",
        (w - 150, 70),
        0.45
    )

    draw_text(
        frame,
        f"FPS: {fps}",
        (20, h - 20),
        0.5,
        (0, 255, 255)
    )


def save_image():
    if canvas is None:
        return

    filename = f"CHATGPT_PAINT_{int(time.time())}.png"

    if cv2.imwrite(filename, canvas):
        print("Saved:", filename)
    else:
        print("Could not save image!")


def blend_canvas(frame, canvas):
    gray = cv2.cvtColor(
        canvas,
        cv2.COLOR_BGR2GRAY
    )

    _, mask = cv2.threshold(
        gray,
        1,
        255,
        cv2.THRESH_BINARY
    )

    inverse = cv2.bitwise_not(mask)

    background = cv2.bitwise_and(
        frame,
        frame,
        mask=inverse
    )

    foreground = cv2.bitwise_and(
        canvas,
        canvas,
        mask=mask
    )

    return cv2.add(
        background,
        foreground
    )


# ---------------- MAIN LOOP ----------------

try:
    while True:

        success, frame = camera.read()

        if not success:
            print("Camera frame could not be read!")
            break

        frame = cv2.flip(frame, 1)

        h, w = frame.shape[:2]

        if canvas is None:
            canvas = np.zeros(
                (h, w, 3),
                dtype=np.uint8
            )

        # FPS calculation
        frame_counter += 1

        current_time = time.time()

        if current_time - last_fps_time >= 1:
            fps = frame_counter
            frame_counter = 0
            last_fps_time = current_time

        # MediaPipe image
        rgb = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        timestamp = max(
            last_timestamp + 1,
            time.monotonic_ns() // 1_000_000
        )

        last_timestamp = timestamp

        result = detector.detect_for_video(
            mp_image,
            timestamp
        )

        current_point = None
        drawing = False

        # ---------------- HAND TRACKING ----------------

        if result.hand_landmarks:

            for hand in result.hand_landmarks:

                index_up = finger_up(
                    hand, 8, 6
                )

                middle_up = finger_up(
                    hand, 12, 10
                )

                index_x = int(hand[8].x * w)
                index_y = int(hand[8].y * h)

                middle_x = int(hand[12].x * w)
                middle_y = int(hand[12].y * h)

                # Index finger marker
                cv2.circle(
                    frame,
                    (index_x, index_y),
                    10,
                    (0, 255, 255),
                    -1
                )

                # Middle finger marker
                if middle_up:
                    cv2.circle(
                        frame,
                        (middle_x, middle_y),
                        7,
                        (255, 100, 0),
                        -1
                    )

                # Index only = draw
                if index_up and not middle_up:

                    drawing = True
                    current_point = (
                        index_x,
                        index_y
                    )

                # Index + middle = pause
                elif index_up and middle_up:

                    previous_point = None

        # ---------------- DRAWING ----------------

        if drawing and current_point is not None:

            if previous_point is not None:

                color = (
                    (0, 0, 0)
                    if eraser
                    else selected_color
                )

                size = (
                    ERASER_SIZE
                    if eraser
                    else brush_size
                )

                cv2.line(
                    canvas,
                    previous_point,
                    current_point,
                    color,
                    size,
                    cv2.LINE_AA
                )

            previous_point = current_point

        else:
            previous_point = None

        # ---------------- OUTPUT ----------------

        output = blend_canvas(
            frame,
            canvas
        )

        draw_interface(output)

        cv2.imshow(
            "CHATGPT AIR PAINT PRO",
            output
        )

        # ---------------- KEYBOARD ----------------

        key = cv2.waitKey(1) & 0xFF

        if keyboard.is_pressed("q"):
            break

        elif keyboard.is_pressed("c"):
            canvas[:] = 0
            previous_point = None
            time.sleep(0.2)

        elif keyboard.is_pressed("s"):
            save_image()
            time.sleep(0.2)

        elif keyboard.is_pressed("e"):
            eraser = not eraser
            previous_point = None
            time.sleep(0.2)

        elif keyboard.is_pressed("+") or keyboard.is_pressed("="):
            brush_size = min(brush_size + 2, 40)
            time.sleep(0.2)

        elif keyboard.is_pressed("-"):
            brush_size = max(brush_size - 2, 2)
            time.sleep(0.2)
finally:
    camera.release()
    detector.close()
    cv2.destroyAllWindows()
