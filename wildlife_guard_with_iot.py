import cv2
import os
import ssl
import smtplib
import time
import threading
import winsound
import pyttsx3
from pathlib import Path
from email.message import EmailMessage
from ultralytics import YOLO

try:
    import serial  # pyserial: communication with the ESP32/Arduino
except ImportError:
    serial = None

try:
    from pygame import mixer as pygame_mixer
    pygame_mixer.init()
except Exception:
    pygame_mixer = None

from dotenv import load_dotenv

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = (
    r"D:\major project\human wild life conflict detection"
    r"\best_hard_negs.pt"
)

CONFIDENCE_THRESHOLD = 0.60
ALARM_COOLDOWN = 3.0
CAMERA_INDEX = 0
IMAGE_SIZE = 640
EVENT_REARM_SECONDS = 3.0
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465

# YOLOv3 files for human detection
YOLO_WEIGHTS = "yolo.weights"
YOLO_CFG = "yolo.cfg"
NAMES_PATH = "coco.names"

HUMAN_CONFIDENCE_THRESHOLD = 0.50
HUMAN_NMS_THRESHOLD = 0.40

# Warn when a human is detected within 30 minutes
# after a high-confidence animal detection.
HUMAN_WARNING_WINDOW = 30 * 60
HUMAN_VOICE_COOLDOWN = 60

# IoT serial settings
SERIAL_PORT = "COM3"
SERIAL_BAUD_RATE = 9600
IOT_LIGHT_ON_COMMAND = "1"   # ESP32 must interpret 1 as LIGHT ON
IOT_LIGHT_OFF_COMMAND = "0"  # ESP32 must interpret 0 as LIGHT OFF
LIGHT_ON_DURATION_SECONDS = 6.0

# Wildlife classes
CLASS_NAMES = {
    0: "Elephant",
    1: "Jaguar",
    2: "Leopard",
    3: "Lion",
    4: "Tiger",
}

# Wildlife display colors (BGR)
CLASS_COLORS = {
    "Elephant": (80, 200, 255),
    "Jaguar":   (255, 180, 70),
    "Leopard":  (90, 220, 120),
    "Lion":     (80, 150, 255),
    "Tiger":    (210, 100, 255),
}

# Blue in OpenCV BGR format
HUMAN_COLOR = (255, 0, 0)

load_dotenv(BASE_DIR / ".env")

# ==========================================
#EMAIL
# ==========================================
 
def encode_snapshot(frame):
    ok, encoded = cv2.imencode(".jpg", frame)
    return encoded.tobytes() if ok else None
 
 
def send_email_async(animal_names, snapshots):
    sender = os.getenv("WILDLIFE_EMAIL_FROM")
    recipient = os.getenv("WILDLIFE_EMAIL_TO")
    password = os.getenv("WILDLIFE_EMAIL_PASSWORD")
    if not all((sender, recipient, password)):
        print("[EMAIL] Skipped: credentials are not configured in .env.")
        return
 
    def worker():
        try:
            names_text = ", ".join(sorted(animal_names)) or "Wild animal"
            message = EmailMessage()
            message["Subject"] = f"WILDLIFE CAMERA ALERT: {names_text}"
            message["From"] = sender
            message["To"] = recipient
            message.set_content(
                "WILDLIFE ALERT\n\n"
                f"Detected animal(s): {names_text}\n"
                f"Detection time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"{len(snapshots)} snapshot(s) are attached."
            )
            for i, image_bytes in enumerate(snapshots, start=1):
                message.add_attachment(
                    image_bytes, maintype="image", subtype="jpeg",
                    filename=f"wildlife_camera_snapshot_{i}.jpg"
                )
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=30) as server:
                server.login(sender, password)
                server.send_message(message)
            print(f"[EMAIL] Alert sent to {recipient}.")
        except Exception as exc:
            print(f"[EMAIL] Failed: {type(exc).__name__}: {exc}")
 
    threading.Thread(target=worker, daemon=False).start()

# ==========================================
# IoT CONTROLLER
# ==========================================

def connect_iot_device():
    """Open one persistent serial connection to the ESP32/Arduino."""
    if serial is None:
        print("[IOT] pyserial is not installed. Install it with: pip install pyserial")
        return None

    try:
        device = serial.Serial(
            port=SERIAL_PORT,
            baudrate=SERIAL_BAUD_RATE,
            timeout=0.1,
            write_timeout=1,
        )
        # Opening USB serial can reset an ESP32. Allow it to boot fully.
        time.sleep(2.5)
        device.reset_input_buffer()
        print(f"[IOT] ESP32 connected on {SERIAL_PORT} at {SERIAL_BAUD_RATE} baud.")
        print("[IOT] Serial communication ready.")
        return device
    except Exception as exc:
        print(f"[IOT] Could not connect to {SERIAL_PORT}: {type(exc).__name__}: {exc}")
        print("[IOT] Camera detection will continue without the IoT controller.")
        return None


def send_iot_command(device, command):
    """Send a command to the ESP32/Arduino without stopping camera detection."""
    if device is None:
        return
    try:
        device.write(command.encode("utf-8"))
        device.flush()
        print(f"[IOT] Sent command: {command!r}")
    except Exception as exc:
        print(f"[IOT] Command failed: {type(exc).__name__}: {exc}")


# ==========================================
# ALARM STATE
# ==========================================

last_alarm_time = 0
alarm_lock = threading.Lock()
alarm_active = False

last_animal_detection_time = None
last_human_voice_time = 0

voice_lock = threading.Lock()
voice_active = False


def play_alarm(animal_names=None):
    """Play beep tones + optional pygame buzzer + pyttsx3 voice alert."""
    global alarm_active
 
    with alarm_lock:
        if alarm_active:
            return
        alarm_active = True
 
    def sound():
        global alarm_active
        try:
            for _ in range(3):
                winsound.Beep(1200, 250)
                time.sleep(0.12)
        except RuntimeError:
            pass
 
        # pygame buzzer (alarm.wav, cross-platform)
        if pygame_mixer is not None:
            try:
                alarm_path = BASE_DIR / "alarm.wav"
                sound_obj = pygame_mixer.Sound(str(alarm_path))
                sound_obj.play()
            except Exception as exc:
                print(f"[ALARM][buzzer] {exc}")
 
        with alarm_lock:
            alarm_active = False
 
    threading.Thread(target=sound, daemon=True).start()
 
    # pyttsx3 voice alert with animal name(s)
    if animal_names:
        names_text = ", ".join(sorted(animal_names))
        def speak():
            try:
                engine = pyttsx3.init()
                engine.say(f"Warning! {names_text} detected.")
                engine.runAndWait()
                engine.stop()
            except Exception as error:
                print(f"[ALARM][voice] {error}")
        threading.Thread(target=speak, daemon=True).start()


def speak_warning(message):
    """Speak a warning on a background thread."""
    global voice_active

    with voice_lock:
        if voice_active:
            return
        voice_active = True

    def speak():
        global voice_active

        try:
            engine = pyttsx3.init()
            engine.say(message)
            engine.runAndWait()
            engine.stop()
        except Exception as error:
            print(f"Voice warning error: {error}")
        finally:
            with voice_lock:
                voice_active = False

    threading.Thread(target=speak, daemon=True).start()


# ==========================================
# DRAWING HELPERS
# ==========================================

def draw_label(frame, text, x1, y1, color):
    """Draw a solid label without a confidence percentage."""
    font = cv2.FONT_HERSHEY_DUPLEX
    scale = 0.65
    thickness = 1

    (text_w, text_h), _ = cv2.getTextSize(
        text, font, scale, thickness
    )

    y1 = max(y1, text_h + 12)

    cv2.rectangle(
        frame,
        (x1, y1 - text_h - 12),
        (x1 + text_w + 16, y1),
        color,
        -1
    )

    cv2.putText(
        frame,
        text,
        (x1 + 8, y1 - 6),
        font,
        scale,
        (20, 20, 20),
        thickness,
        cv2.LINE_AA
    )


def draw_box(frame, x1, y1, x2, y2, color):
    """Draw a bounding box with corner accents."""
    thickness = 2

    corner = min(
        22,
        max(8, (x2 - x1) // 5),
        max(8, (y2 - y1) // 5)
    )

    cv2.rectangle(
        frame,
        (x1, y1),
        (x2, y2),
        color,
        thickness
    )

    for x, y, dx, dy in [
        (x1, y1, 1, 1),
        (x2, y1, -1, 1),
        (x1, y2, 1, -1),
        (x2, y2, -1, -1),
    ]:
        cv2.line(
            frame,
            (x, y),
            (x + dx * corner, y),
            color,
            4
        )
        cv2.line(
            frame,
            (x, y),
            (x, y + dy * corner),
            color,
            4
        )


# ==========================================
# LOAD WILDLIFE MODEL
# ==========================================

print("Loading wildlife detection model...")

animal_model = YOLO(MODEL_PATH)


# ==========================================
# LOAD HUMAN DETECTION MODEL
# ==========================================

print("Loading YOLOv3 human detection model...")

with open(NAMES_PATH, "r", encoding="utf-8") as file:
    COCO_CLASSES = [line.strip() for line in file]

human_net = cv2.dnn.readNet(
    YOLO_WEIGHTS,
    YOLO_CFG
)

human_layer_names = human_net.getLayerNames()

human_output_layers = [
    human_layer_names[int(i) - 1]
    for i in human_net.getUnconnectedOutLayers().flatten()
]

# Find the person class by name in coco.names.
PERSON_CLASS_IDS = {
    index
    for index, name in enumerate(COCO_CLASSES)
    if name.strip().lower() in {"person", "human"}
}

if not PERSON_CLASS_IDS:
    raise ValueError(
        f"No person class found in {NAMES_PATH}. "
        "Check that coco.names matches the YOLOv3 model."
    )


# ==========================================
# HUMAN DETECTION FUNCTION
# ==========================================

def detect_humans(frame):
    """
    Human detection using YOLOv3 and OpenCV DNN.
    Uses a 416x416 input, confidence threshold 0.50,
    and NMS threshold 0.40.
    Returns True if at least one person is detected.
    """

    frame_height, frame_width = frame.shape[:2]

    blob = cv2.dnn.blobFromImage(
        frame,
        1 / 255.0,
        (416, 416),
        swapRB=True,
        crop=False
    )

    human_net.setInput(blob)
    outputs = human_net.forward(human_output_layers)

    boxes = []
    confidences = []
    class_ids = []

    # Collect candidate detections.
    for output in outputs:
        for detection in output:
            scores = detection[5:]
            class_id = int(scores.argmax())
            confidence = float(scores[class_id])

            if confidence > HUMAN_CONFIDENCE_THRESHOLD:
                center_x = int(detection[0] * frame_width)
                center_y = int(detection[1] * frame_height)
                box_width = int(detection[2] * frame_width)
                box_height = int(detection[3] * frame_height)

                x = int(center_x - box_width / 2)
                y = int(center_y - box_height / 2)

                boxes.append([
                    x, y, box_width, box_height
                ])
                confidences.append(confidence)
                class_ids.append(class_id)

    # Remove overlapping duplicate detections.
    indexes = cv2.dnn.NMSBoxes(
        boxes,
        confidences,
        HUMAN_CONFIDENCE_THRESHOLD,
        HUMAN_NMS_THRESHOLD
    )

    human_detected = False

    if len(indexes) > 0:
        for index in indexes.flatten():
            # Only draw the person class.
            if class_ids[index] not in PERSON_CLASS_IDS:
                continue

            x, y, box_width, box_height = boxes[index]

            # Keep box coordinates inside the frame.
            x1 = max(0, x)
            y1 = max(0, y)
            x2 = min(frame_width - 1, x + box_width)
            y2 = min(frame_height - 1, y + box_height)

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                HUMAN_COLOR,
                2
            )

            draw_label(
                frame,
                "Human",
                x1,
                y1,
                HUMAN_COLOR
            )

            human_detected = True

    return human_detected


# ==========================================
# LOAD CAMERA
# ==========================================

# camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
# if not camera.isOpened():
#     raise RuntimeError(
#         "Camera could not be opened. Check CAMERA_INDEX."
#     )

# camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
# camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# ==========================================
# LOAD EXTERNAL USB WEBCAM
# ==========================================

# Open only the external USB webcam.
camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
if not camera.isOpened():
    camera.release()
    raise RuntimeError("External USB webcam could not be opened.")

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Create a resizable camera window
WINDOW_NAME = "Wildlife Detection System"

cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)

# Set initial window size
cv2.resizeWindow(WINDOW_NAME, 1280, 720)

# Start in normal window mode (not full screen)
cv2.setWindowProperty(
    WINDOW_NAME,
    cv2.WND_PROP_FULLSCREEN,
    cv2.WINDOW_NORMAL
)
if not camera.isOpened():
    camera.release()
    raise RuntimeError(
        f"External webcam could not be opened at camera index {CAMERA_INDEX}. "
        "Connect the USB webcam, close other apps using it, and try "
        "CAMERA_INDEX = 2 (or another index assigned by Windows)."
    )

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Check whether the webcam can provide a video frame.
webcam_ok, webcam_test_frame = camera.read()

if not webcam_ok or webcam_test_frame is None:
    camera.release()
    raise RuntimeError(
        f"Webcam opened at index {CAMERA_INDEX}, but no video frame was received. "
        "Check the USB connection and Windows camera permissions."
    )

print(
    f"[CAMERA] External USB webcam opened successfully "
    f"(index {CAMERA_INDEX})."
)

# IoT controller connection is optional; detection still works
# if the ESP32/Arduino is disconnected or the COM port is unavailable.
iot_device = connect_iot_device()

# IoT light state tracking
iot_light_is_on = False
iot_light_off_deadline = None

print("Wildlife and human detection started.")
print("Press Q or ESC to exit.")

# Email event tracking
last_email_detection_time = None
email_event_active = False

# ==========================================
# MAIN DETECTION LOOP
# ==========================================

try:
    while True:
        success, frame = camera.read()
        
        if not success:
            print("Could not read camera frame.")
            break

        # ======================================
        # WILDLIFE DETECTION
        # ======================================

        results = animal_model.predict(
            source=frame,
            imgsz=IMAGE_SIZE,
            conf=0.05,
            verbose=False
        )

        high_confidence_animal = False
        detected_names = set()
        confirmed_animal_names = set()

        for result in results:
            if result.boxes is None:
                continue

            for detection in result.boxes:
                confidence = float(detection.conf[0])
                class_id = int(detection.cls[0])

                # Ignore unknown classes.
                if class_id not in CLASS_NAMES:
                    continue

                animal_name = CLASS_NAMES[class_id]
                detected_names.add(animal_name)

                # Display only high-confidence animal detections.
                if confidence < CONFIDENCE_THRESHOLD:
                    continue

                high_confidence_animal = True
                confirmed_animal_names.add(animal_name)

                color = CLASS_COLORS.get(
                    animal_name,
                    (0, 220, 120)
                )

                x1, y1, x2, y2 = map(
                    int,
                    detection.xyxy[0].tolist()
                )

                draw_box(
                    frame, x1, y1, x2, y2, color
                )

                draw_label(
                    frame, animal_name, x1, y1, color
                )

        current_time = time.monotonic()
# ======================================
# EMAIL ALERT
# ======================================

        if high_confidence_animal:

         # Send only once per detection event.
            if (
                not email_event_active
                or (
                    last_email_detection_time is not None
                    and current_time - last_email_detection_time
                    >= EVENT_REARM_SECONDS
                )
            ):
                snapshot = encode_snapshot(frame)

                if snapshot is not None:
                    print("[EMAIL] Wildlife detected. Preparing email...")

                    send_email_async(
                        confirmed_animal_names,
                        [snapshot]
                    )

                email_event_active = True

            last_email_detection_time = current_time

        else:
            if (
                email_event_active
                and last_email_detection_time is not None
                and current_time - last_email_detection_time
                >= EVENT_REARM_SECONDS
            ):
                email_event_active = False

        # Remember the most recent high-confidence animal detection.
        if high_confidence_animal:
            last_animal_detection_time = current_time

            # Turn the light ON on detection and keep it ON for
            # LIGHT_ON_DURATION_SECONDS after the most recent
            # wildlife-detection frame.
            if iot_device is not None:
                if not iot_light_is_on:
                    send_iot_command(iot_device, IOT_LIGHT_ON_COMMAND)
                    iot_light_is_on = True
                # If wildlife is detected again, restart the 10-second timer.
                iot_light_off_deadline = current_time + LIGHT_ON_DURATION_SECONDS

        # Turn the light OFF after LIGHT_ON_DURATION_SECONDS without
        # another wildlife detection.
        if (iot_light_is_on and iot_light_off_deadline is not None
                and current_time >= iot_light_off_deadline):
            send_iot_command(iot_device, IOT_LIGHT_OFF_COMMAND)
            iot_light_is_on = False
            iot_light_off_deadline = None

        # ======================================
        # HUMAN DETECTION
        # ======================================

        human_detected = detect_humans(frame)

        # Warn if a human is detected within 30 minutes
        # after an animal detection.
        if (
            human_detected
            and last_animal_detection_time is not None
        ):
            elapsed = (
                current_time - last_animal_detection_time
            )

            if (
                elapsed <= HUMAN_WARNING_WINDOW
                and current_time - last_human_voice_time
                >= HUMAN_VOICE_COOLDOWN
            ):
                speak_warning(
                    "Warning! Wild animal detected recently. "
                    "Please stay cautious."
                )

                last_human_voice_time = current_time

        # ======================================
        # WILDLIFE ALARM WITH COOLDOWN
        # ======================================

        if (
            high_confidence_animal
            and current_time - last_alarm_time >= ALARM_COOLDOWN
        ):
            play_alarm()
            last_alarm_time = current_time

        # ======================================
        # PROFESSIONAL STATUS HEADER
        # ======================================

        height, width = frame.shape[:2]

        overlay = frame.copy()

        cv2.rectangle(
            overlay,
            (0, 0),
            (width, 65),
            (18, 24, 32),
            -1
        )

        cv2.addWeighted(
            overlay,
            0.82,
            frame,
            0.18,
            0,
            frame
        )

        cv2.putText(
            frame,
            "WILDLIFE DETECTION",
            (22, 29),
            cv2.FONT_HERSHEY_DUPLEX,
            0.75,
            (255, 255, 255),
            1,
            cv2.LINE_AA
        )

        if high_confidence_animal:
            status = "WILDLIFE DETECTED  |  ALERT"
            status_color = (70, 80, 255)

        elif human_detected:
            status = "HUMAN DETECTED"
            status_color = HUMAN_COLOR

        else:
            status = "MONITORING  |  SYSTEM ACTIVE"
            status_color = (100, 220, 140)

        text_size = cv2.getTextSize(
            status,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            2
        )[0]

        cv2.putText(
            frame,
            status,
            (width - text_size[0] - 22, 38),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            status_color,
            2,
            cv2.LINE_AA
        )

        # Footer.
        cv2.putText(
            frame,
            "Q / ESC  -  EXIT",
            (20, height - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (225, 225, 225),
            1,
            cv2.LINE_AA
        )

        # Show video.
        cv2.imshow(WINDOW_NAME, frame)

        # Check whether the user clicked the X button
        if cv2.getWindowProperty(
            WINDOW_NAME,
            cv2.WND_PROP_VISIBLE
        ) < 1:
            print("[SYSTEM] Camera window closed by user.")
            break

        key = cv2.waitKey(1) & 0xFF

        if key == ord("f") or key == ord("F"):

            current_mode = cv2.getWindowProperty(
                    WINDOW_NAME,
                    cv2.WND_PROP_FULLSCREEN
            )

            if current_mode == cv2.WINDOW_FULLSCREEN:
                cv2.setWindowProperty(
                    WINDOW_NAME,
                    cv2.WND_PROP_FULLSCREEN,
                    cv2.WINDOW_NORMAL
                )
                cv2.resizeWindow(WINDOW_NAME, 1280, 720)

            else:
                cv2.setWindowProperty(
                    WINDOW_NAME,
                    cv2.WND_PROP_FULLSCREEN,
                    cv2.WINDOW_FULLSCREEN
                )

        # Press Q or ESC to exit
        if key == ord("q") or key == 27:
            break

finally:
    camera.release()
    cv2.destroyAllWindows()
    if iot_device is not None:
        try:
            # Preserve the full 10-second ON period even if the user
            # stops the camera before the deadline expires.
            if iot_light_is_on:
                remaining = max(0.0, (iot_light_off_deadline or time.monotonic())
                                - time.monotonic())
                if remaining > 0:
                    print(f"[IOT] Light will turn OFF in {remaining:.1f} seconds.")
                    time.sleep(remaining)
                send_iot_command(iot_device, IOT_LIGHT_OFF_COMMAND)
                iot_light_is_on = False
                iot_light_off_deadline = None
            iot_device.close()
            print("[IOT] Serial connection closed.")
        except Exception as exc:
            print(f"[IOT] Error closing serial connection: {exc}")

print("Wildlife detection stopped.")
