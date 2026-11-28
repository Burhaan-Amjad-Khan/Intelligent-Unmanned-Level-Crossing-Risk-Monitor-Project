/*
  Intelligent Unmanned Level-Crossing Risk Monitor
  Bench approach-sensor node — ISET_IP - 028

  TABLE-TOP MODEL ONLY.
  This firmware drives a model barrier, a piezo buzzer and an LED on a breadboard.
  It must never be wired to real railway signalling, barriers, trains or track circuits.

  Hardware
    Arduino Uno / Nano
    HC-SR04 ultrasonic sensor  (TRIG = D9, ECHO = D10)
    Red LED + 220 ohm          (D7)
    Piezo buzzer               (D8)
    SG90 servo, optional       (D6) model barrier
    Optional: 5 V buzzer module instead of the piezo

  Serial protocol @115200 baud, one JSON object per line
    node -> app : {"type":"state","distance_cm":148.0,"approach":true,"barrier":"closed"}
    app -> node : {"cmd":"alert","level":"HIGH RISK"}   (barrier closed, alarm)
                  {"cmd":"alert","level":"SAFE"}        (barrier open, silent)

  Distance below THRESHOLD_CM counts as an approach. The threshold and the
  reading rate can be changed below; they are documented in hardware/README.md.
*/

#include <Servo.h>

const uint8_t TRIG_PIN = 9;
const uint8_t ECHO_PIN = 10;
const uint8_t LED_PIN = 7;
const uint8_t BUZZER_PIN = 8;
const uint8_t SERVO_PIN = 6;

const unsigned long BAUD_RATE = 115200;
const float THRESHOLD_CM = 120.0;      // model train closer than this = approach
const unsigned long SAMPLE_MS = 100;   // 10 readings per second
const int BARRIER_OPEN = 0;            // servo angle, model barrier
const int BARRIER_CLOSED = 90;
const bool USE_MODEL_BARRIER = true;   // set false if no servo is fitted

Servo barrier;
bool alarmActive = false;
bool approach = false;
float distanceCm = -1.0;
unsigned long lastSample = 0;
unsigned long lastBeep = 0;

void setup() {
  Serial.begin(BAUD_RATE);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  noTone(BUZZER_PIN);
  if (USE_MODEL_BARRIER) {
    barrier.attach(SERVO_PIN);
    barrier.write(BARRIER_OPEN);
  }
  Serial.println(F("{\"type\":\"boot\",\"node\":\"crossing-01\"}"));
}

float readDistanceCm() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(3);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  unsigned long duration = pulseIn(ECHO_PIN, HIGH, 30000UL);
  if (duration == 0) {
    return -1.0;                       // no echo: out of range or bad wiring
  }
  return duration * 0.0343 / 2.0;
}

void setAlarm(bool active) {
  alarmActive = active;
  digitalWrite(LED_PIN, active ? HIGH : LOW);
  if (USE_MODEL_BARRIER) {
    barrier.write(active ? BARRIER_CLOSED : BARRIER_OPEN);
  }
  if (!active) {
    noTone(BUZZER_PIN);
  }
}

void handleCommand(String line) {
  if (line.indexOf("\"ping\"") >= 0) {
    Serial.println(F("{\"type\":\"pong\"}"));
    return;
  }
  if (line.indexOf("\"HIGH RISK\"") >= 0 || line.indexOf("\"CAUTION\"") >= 0) {
    setAlarm(line.indexOf("\"HIGH RISK\"") >= 0);
    return;
  }
  if (line.indexOf("\"SAFE\"") >= 0) {
    setAlarm(false);
  }
}

void loop() {
  while (Serial.available() > 0) {
    handleCommand(Serial.readStringUntil('\n'));
  }

  unsigned long now = millis();
  if (now - lastSample >= SAMPLE_MS) {
    lastSample = now;
    float reading = readDistanceCm();
    if (reading > 0) {
      distanceCm = reading;
      approach = reading < THRESHOLD_CM;
    } else {
      approach = false;                // unknown distance is not an approach
    }

    Serial.print(F("{\"type\":\"state\",\"distance_cm\":"));
    if (distanceCm > 0) {
      Serial.print(distanceCm, 1);
    } else {
      Serial.print(F("null"));
    }
    Serial.print(F(",\"approach\":"));
    Serial.print(approach || alarmActive ? "true" : "false");
    Serial.print(F(",\"barrier\":\""));
    Serial.print(alarmActive ? F("closed") : F("open"));
    Serial.println(F("\"}"));
  }

  // Intermittent warning tone while the crossing is blocked.
  if (alarmActive && now - lastBeep > 900) {
    lastBeep = now;
    tone(BUZZER_PIN, 1200, 220);
  }
}
