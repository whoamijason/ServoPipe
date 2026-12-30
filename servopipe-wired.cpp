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
