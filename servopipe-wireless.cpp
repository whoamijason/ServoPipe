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
