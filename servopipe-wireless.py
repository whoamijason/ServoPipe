import cv2
import mediapipe as mp
import socket  # <--- Networking library
import time

# --- WIRELESS CONFIGURATION ---
# Enter the IP shown in the Arduino Serial Monitor here
ESP32_IP = "192.168.1.XX"  # <--- EDIT THIS!
ESP32_PORT = 4210

print(f"Targeting ESP32 at {ESP32_IP}:{ESP32_PORT}")

# Create the UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

def count_fingers(hand_landmarks):
    fingers = []
    tips = [8, 12, 16, 20]
    if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
        fingers.append(1)
    else:
        fingers.append(0)
    for tip in tips:
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip - 2].y:
            fingers.append(1)
        else:
            fingers.append(0)
    return fingers

# Camera Configuration (V4L2 for Linux)
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

with mp_hands.Hands(model_complexity=0, max_num_hands=1) as hands:
    while cap.isOpened():
        success, image = cap.read()
        if not success: continue

        image = cv2.flip(image, 1)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = hands.process(image_rgb)

        command = 'S'
        screen_text = "STOP"
        text_color = (0, 0, 255)

        if results.multi_hand_landmarks:
            for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                mp_drawing.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                label = results.multi_handedness[idx].classification[0].label
                fingers = count_fingers(hand_landmarks)

                # --- GESTURE LOGIC (Same logic) ---
                if fingers[1] == 0 and fingers[2] == 0 and fingers[3] == 0 and fingers[4] == 1:
                    command = 'R'
                    screen_text = "RESET (PINKY)"
                    text_color = (0, 0, 255)
                elif fingers[1] == 1 and fingers[2] == 1 and fingers[3] == 1:
                    command = 'E' if label == 'Right' else 'F'
                    screen_text = "3 Fingers"
                    text_color = (255, 255, 0)
                elif fingers[1] == 1 and fingers[2] == 1:
                    command = 'C' if label == 'Right' else 'D'
                    screen_text = "2 Fingers"
                    text_color = (0, 255, 0)
                elif fingers[1] == 1:
                    command = 'A' if label == 'Right' else 'B'
                    screen_text = "1 Finger"
                    text_color = (0, 255, 0)

        # --- SEND OVER WI-FI ---
        # Send the command character to the ESP32 over UDP
        try:
            sock.sendto(command.encode(), (ESP32_IP, ESP32_PORT))
        except Exception as e:
            print(f"Network error: {e}")

        cv2.putText(image, f"WiFi: {screen_text}", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, text_color, 2)
        cv2.imshow('ServoPipe Wireless Control', image)

        if cv2.waitKey(1) & 0xFF == 27:
            break

cap.release()
cv2.destroyAllWindows()
