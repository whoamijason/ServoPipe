import cv2
import mediapipe as mp
import serial
import time

# SERIAL PORT
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200

print("Starting ServoPipe...")

try:
    esp32 = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.05) # Very low timeout for speed
    time.sleep(2)
    print(f"ESP32 connected on {SERIAL_PORT}")
except Exception as e:
    print(f"SIMULATION MODE (Serial Error: {e})")
    esp32 = None

mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

def count_fingers(hand_landmarks):
    fingers = []
    tips = [8, 12, 16, 20]

    # Thumb
    if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
        fingers.append(1)
    else:
        fingers.append(0)

    # Remaining fingers
    for tip in tips:
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip - 2].y:
            fingers.append(1)
        else:
            fingers.append(0)
    return fingers

# CAMERA INITIALIZATION (OPTIMIZED FOR LINUX)
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)

cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 30)

if not cap.isOpened():
    print("Error: Camera not detected. Try installing 'v4l-utils'")
    exit()

with mp_hands.Hands(model_complexity=0, max_num_hands=1, min_detection_confidence=0.7) as hands:
    while cap.isOpened():
        success, image = cap.read()
        if not success:
            print("Skipping empty frame...")
            continue

        # Mirror and Color
        image = cv2.flip(image, 1)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # Processing
        results = hands.process(image_rgb)

        command = 'S'
        screen_text = "STOP"
        text_color = (0, 0, 255)

        if results.multi_hand_landmarks:
            for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                mp_drawing.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                label = results.multi_handedness[idx].classification[0].label
                fingers = count_fingers(hand_landmarks)

                # GESTURE LOGIC

                # RESET (PINKY ONLY) -> [0, 0, 0, 0, 1]
                if fingers[1] == 0 and fingers[2] == 0 and fingers[3] == 0 and fingers[4] == 1:
                    command = 'R'
                    screen_text = "RESET (PINKY)"
                    text_color = (0, 0, 255)

                # THREE FINGERS
                elif fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 1:
                    if label == 'Right':
                        command = 'E'
                        screen_text = "RIGHT: 3 Fingers"
                    else:
                        command = 'F'
                        screen_text = "LEFT: 3 Fingers"
                    text_color = (255, 255, 0)

                # TWO FINGERS
                elif fingers[1] == 1 and fingers[2] == 1:
                    if label == 'Right':
                        command = 'C'
                        screen_text = "RIGHT: 2 Fingers"
                    else:
                        command = 'D'
                        screen_text = "LEFT: 2 Fingers"
                    text_color = (0, 255, 0)

                # ONE FINGER
                elif fingers[1] == 1:
                    if label == 'Right':
                        command = 'A'
                        screen_text = "RIGHT: 1 Finger"
                    else:
                        command = 'B'
                        screen_text = "LEFT: 1 Finger"
                    text_color = (0, 255, 0)

        # Send command
        if esp32:
            try:
                esp32.write(command.encode())
            except: pass

        cv2.putText(image, screen_text, (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, text_color, 2)
        cv2.imshow('ServoPipe Wired Control', image)

        # Exit with ESC
        if cv2.waitKey(1) & 0xFF == 27:
            break

cap.release()
cv2.destroyAllWindows()
if esp32: esp32.close()
