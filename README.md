# ServoPipe

## Servo Control with Computer Vision (ESP32 + MediaPipe)

This project implements a gesture control system for robotic hands or articulated mechanisms. It uses Python (MediaPipe) to detect hand gestures through a webcam and sends commands to an ESP32 microcontroller, which drives multiple servo motors.

The system supports two modes of operation:

* **Wired Mode:** Low-latency Serial (USB) communication.

* **Wireless Mode:** Communication over WiFi (UDP protocol).

## Required Hardware
* Microcontroller: ESP32 (DevKit V1/V4 recommended).

* Actuators: 3x Microservos SG90 (or MG90S).

### Power Supply:

* Battery holder for 4x AA batteries (6V total).

* 1x Electrolytic Capacitor (1000uF / 16V) for stability.

* 1x Switch.

## Circuit Diagram

Wiring schematic using an external power supply to protect the ESP32.

<p align="center">
  <img src="img/serv1.png" alt="Circuit diagram" width="550">
</p>

### Important

Never power the servos directly from the ESP32's 3.3V pin. Always use an external power source and tie the grounds (GND) of the ESP32 and the batteries together.

## Software Requirements

* Python: Version 3.8 to 3.11 (Recommended for MediaPipe compatibility).

* Arduino IDE: To upload the C++ code to the ESP32.

* Required libraries: ESP32Servo by Kevin Harrington.

* Webcam: Functional.

## Installation and Virtual Environment

To avoid conflicts with system libraries (especially on Arch Linux, Debian 12+, or macOS), using a virtual environment is recommended.

### 1. Clone the repository
```bash
git clone https://github.com/whoamijason/ServoPipe.git
cd ServoPipe
```
### 2. Create a virtual environment (venv)
```bash
python -m venv venv
```
### 3. Activate the environment

### On Linux / macOS:
```bash
source venv/bin/activate
```
### On Windows:
```bash
venv\Scripts\activate
```
### 4. Install dependencies
```bash
pip install opencv-python mediapipe pyserial
```
## Usage Modes

### Wired Mode (USB)

Ideal for desktop testing with zero latency.

### ESP32 Code (C++)

Upload this code (`servopipe-wired.cpp`) to the ESP32 using Arduino IDE.

* Make sure `Serial.begin` matches the baud rate in Python (`115200`).

```c++
#include <ESP32Servo.h>

Servo servo13; // Index
Servo servo12; // Index + Middle
Servo servo14; // Index + Middle + Ring

const int pinServo13 = 13;
const int pinServo12 = 12;
const int pinServo14 = 14;

int pos13 = 90;
int pos12 = 90;
int pos14 = 90;

char command = 'S';
unsigned long lastMovement = 0;

const int refreshPeriod = 8;

const int step = 2;

void setup() {
  Serial.begin(115200);

  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2);
  ESP32PWM::allocateTimer(3);

  servo13.setPeriodHertz(50);
  servo12.setPeriodHertz(50);
  servo14.setPeriodHertz(50);

  servo13.attach(pinServo13, 500, 2400);
  servo12.attach(pinServo12, 500, 2400);
  servo14.attach(pinServo14, 500, 2400);

  servo13.write(90);
  servo12.write(90);
  servo14.write(90);
}

void loop() {
  if (Serial.available() > 0) {
    command = Serial.read();
    while(Serial.available() > 0) Serial.read();
  }

  // Time-based movement logic
  if (millis() - lastMovement > refreshPeriod) {

    switch (command) {
      // --- SERVO 13 ---
      case 'A': pos13 += step; break;
      case 'B': pos13 -= step; break;

      // --- SERVO 12 ---
      case 'C': pos12 += step; break;
      case 'D': pos12 -= step; break;

      // --- SERVO 14 ---
      case 'E': pos14 += step; break;
      case 'F': pos14 -= step; break;

      // --- RESET (PINKY) ---
      case 'R':
        pos13 = 90;
        pos12 = 90;
        pos14 = 90;
        break;

      case 'S': break; // Stop
    }

    // Physical angle limits
    pos13 = constrain(pos13, 0, 180);
    pos12 = constrain(pos12, 0, 180);
    pos14 = constrain(pos14, 0, 180);

    // Write positions to servos
    servo13.write(pos13);
    servo12.write(pos12);
    servo14.write(pos14);

    lastMovement = millis();
  }
}
```

### Python Script

Run this script (`servopipe-wired.py`) on your PC.

* Edit the `SERIAL_PORT` variable (e.g., `/dev/ttyUSB0` on Linux or `COM3` on Windows).

```python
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
```

### Wireless Mode (WiFi)

Allows freedom of movement using the UDP protocol for fast data transmission.

### ESP32 Code (C++)

First, upload this code (`servopipe-wireless.cpp`) to the ESP32 and open the Serial Monitor to obtain the IP ADDRESS.

* Configuration: Edit the `ssid` and `password` variables with your WiFi credentials.

```c++
#include <ESP32Servo.h>
#include <WiFi.h>
#include <WiFiUdp.h>

// YOUR WI-FI CREDENTIALS
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// UDP Configuration
WiFiUDP udp;
unsigned int localPort = 4210; // Listening port
char packetBuffer[255]; // Buffer to store incoming data

// SERVOS
Servo servo13;
Servo servo12;
Servo servo14;

const int pinServo13 = 13;
const int pinServo12 = 12;
const int pinServo14 = 14;

// Positions
int pos13 = 90;
int pos12 = 90;
int pos14 = 90;

// Smoothing variables
char command = 'S';
unsigned long lastMovement = 0;
const int refreshPeriod = 8;
const int step = 2;

void setup() {
  Serial.begin(115200);

  // Wi-Fi connection
  Serial.print("Connecting to ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("");
  Serial.println("WiFi connected!");
  Serial.print("MY IP ADDRESS IS: ");
  Serial.println(WiFi.localIP()); // <--- WRITE DOWN THIS NUMBER!

  // Start UDP
  udp.begin(localPort);
  Serial.printf("Listening on UDP port %d\n", localPort);

  // Configure Servos
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  ESP32PWM::allocateTimer(2);
  ESP32PWM::allocateTimer(3);

  servo13.setPeriodHertz(50);
  servo12.setPeriodHertz(50);
  servo14.setPeriodHertz(50);

  servo13.attach(pinServo13, 500, 2400);
  servo12.attach(pinServo12, 500, 2400);
  servo14.attach(pinServo14, 500, 2400);

  servo13.write(90);
  servo12.write(90);
  servo14.write(90);
}

void loop() {
  // WIRELESS RECEPTION (UDP)
  int packetSize = udp.parsePacket();
  if (packetSize) {
    int len = udp.read(packetBuffer, 255);
    if (len > 0) {
      packetBuffer[len] = 0;
    }
    command = packetBuffer[0];
  }

  // MOVEMENT CONTROL
  if (millis() - lastMovement > refreshPeriod) {

    switch (command) {
      case 'A': pos13 += step; break;
      case 'B': pos13 -= step; break;
      case 'C': pos12 += step; break;
      case 'D': pos12 -= step; break;
      case 'E': pos14 += step; break;
      case 'F': pos14 -= step; break;

      case 'R':
        pos13 = 90; pos12 = 90; pos14 = 90;
        break;

      case 'S': break;
    }

    pos13 = constrain(pos13, 0, 180);
    pos12 = constrain(pos12, 0, 180);
    pos14 = constrain(pos14, 0, 180);

    servo13.write(pos13);
    servo12.write(pos12);
    servo14.write(pos14);

    lastMovement = millis();
  }
}
```

### Python Script

Run this script (`servopipe-wireless.py`) on your PC.

* Important: You must paste the IP address displayed by the ESP32 into the `ESP32_IP` variable.

```python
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
```

## Gesture Guide
```Plaintext
+-----------------------+----------------------------------+-----------------+
|        GESTURE        |              ACTION              |  SERVO / GPIO   |
+-----------------------+----------------------------------+-----------------+
| Index Only            | Move Servo 1                     | GPIO 13         |
+-----------------------+----------------------------------+-----------------+
| Index + Middle        | Move Servo 2                     | GPIO 12         |
+-----------------------+----------------------------------+-----------------+
| Index + Middle + Ring | Move Servo 3                     | GPIO 14         |
+-----------------------+----------------------------------+-----------------+
| Pinky Only            | RESET (All to center)            | All (90 deg)    |
+-----------------------+----------------------------------+-----------------+
| Closed Fist           | STOP (Pause movement)            | None            |
+-----------------------+----------------------------------+-----------------+
| Right Hand            | Clockwise rotation (CW)          | -               |
+-----------------------+----------------------------------+-----------------+
| Left Hand             | Counter-clockwise rotation (CCW) | -               |
+-----------------------+----------------------------------+-----------------+
```

## Application Example: Robotic Crane

This firmware is designed to control a 3-Axis Robotic Crane. The gesture control logic lets you operate the mechanism intuitively without touching any physical controller.

<p align="center">
  <img src="img/crane.jpeg" alt="Example robotic crane" width="650">
</p>

## Movement Mapping

Each servo performs a specific mechanical function within the crane structure:

```Plaintext
+----------------------+------------------+--------------------------+---------------------------+--------------------------+
| MECHANICAL COMPONENT |   SERVO (GPIO)   |    ACTIVATION GESTURE    |  RIGHT HAND ACTION (CW)   |  LEFT HAND ACTION (CCW)  |
+----------------------+------------------+--------------------------+---------------------------+--------------------------+
| Rotating Base        | Servo 1 (Pin 13) | 1 Finger (Index)         | Rotates base to the Right | Rotates base to the Left |
+----------------------+------------------+--------------------------+---------------------------+--------------------------+
| Arm / Elevation      | Servo 2 (Pin 12) | 2 Fingers (Index+Middle) | Moves arm Up              | Moves arm Down           |
+----------------------+------------------+--------------------------+---------------------------+--------------------------+
| Gripper              | Servo 3 (Pin 14) | 3 Fingers (+ Ring)       | Closes gripper (Grab)     | Opens gripper (Release)  |
+----------------------+------------------+--------------------------+---------------------------+--------------------------+
```

## Control Modes

* Pause (Closed Fist): Closing your fist stops the motors at their exact current position. This is ideal for holding an object suspended in mid-air while rotating the base.

* Reset (Pinky): Raising only your pinky automatically returns the crane to its center position (90°), aligning the base and safely releasing the load.

## License and Author

This project was created by **Jason Caballero (whoamijason)**.

Distributed under the **GNU General Public License v3.0**.  
See the `LICENSE` file for more details.
