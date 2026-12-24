/*
 * level_crossing_nano.ino — approach-sensor node for the
 * Intelligent Unmanned Level-Crossing Risk Monitor (ISET_IP - 028)
 *
 * Board: Arduino Nano (ATmega328P, 5 V logic)
 * Link : USB serial, 115200 baud, line-delimited JSON (matches hardware/serial_link.py)
 *
 * Telemetry (≈8 Hz, one JSON object per line):
 *   {"approach":true,"distance_cm":142.5,"barrier":"open","ir1":0,"ir2":1,"voltage_ok":true}
 *   The app reads "approach", "distance_cm" and "barrier"; the extra fields are for
 *   bench debugging and are ignored by the app.
 *
 * Commands accepted (one JSON object per line from the app):
 *   {"cmd":"alert","level":"SAFE"}       → green LED, buzzer off
 *   {"cmd":"alert","level":"CAUTION"}    → amber LED, slow beep
 *   {"cmd":"alert","level":"HIGH RISK"}  → red LED blinking, urgent horn pattern
 *   {"cmd":"ping"}                       → replies {"type":"pong"}
 *
 * Wiring, resistor values and the bench test plan: see hardware/WIRING.md.
 * Protocol reference (authoritative): hardware/PROTOCOL.md.
 */

#include <Arduino.h>

// ----------------------------------------------------------------- pin map
const uint8_t PIN_TRIG      = 7;    // HC-SR04 TRIG
const uint8_t PIN_ECHO      = 8;    // HC-SR04 ECHO (5 V logic — Nano accepts it directly)
const uint8_t PIN_IR1       = 2;    // IR obstacle module, APPROACH side (D2, interrupt-capable)
const uint8_t PIN_IR2       = 3;    // IR obstacle module, EXIT side        (D3, interrupt-capable)
const uint8_t PIN_BARRIER   = 4;    // reed/microswitch on the barrier arm (to GND)
const uint8_t PIN_BUZZER    = 5;    // active buzzer via NPN transistor (2N2222, 1 kΩ base)
const uint8_t PIN_LED_SAFE  = 9;    // green LED + 220 Ω
const uint8_t PIN_LED_WARN  = 10;   // amber LED + 220 Ω
const uint8_t PIN_LED_HIGH  = 11;   // red LED + 220 Ω

// ----------------------------------------------------------------- tuning
const uint32_t TELEMETRY_INTERVAL_MS = 125;   // ≈8 Hz, comfortably above the 2 s staleness limit
const uint16_t ECHO_TIMEOUT_US       = 25000; // ≈4.3 m maximum range
const float    APPROACH_DISTANCE_CM  = 180.0; // closer than this counts as an approach
const uint32_t APPROACH_HOLD_MS      = 45000; // approach latched this long without IR2 exit
const uint32_t DEBOUNCE_MS           = 40;    // IR / switch debounce
const uint8_t  DISTANCE_SAMPLES      = 3;     // median filter over N pings

// ------------------------------------------------------------ alert states
enum AlertLevel : uint8_t { ALERT_SAFE, ALERT_CAUTION, ALERT_HIGH };
AlertLevel alertLevel = ALERT_SAFE;

// ----------------------------------------------------------------- runtime
float    distanceBuffer[DISTANCE_SAMPLES] = {0, 0, 0};
uint8_t  distanceIndex = 0;
bool     approachLatched = false;
uint32_t approachLatchedAt = 0;
uint32_t lastTelemetry = 0;
uint32_t lastBeepToggle = 0;
bool     beepState = false;
bool     ir1State = HIGH, ir2State = HIGH, barrierState = HIGH;
uint32_t ir1LastChange = 0, ir2LastChange = 0, barrierLastChange = 0;
char     lineBuffer[160];
uint8_t  lineLength = 0;

float readDistanceCm() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(4);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);
  unsigned long duration = pulseIn(PIN_ECHO, HIGH, ECHO_TIMEOUT_US);
  if (duration == 0) return -1.0;                    // timeout: nothing in range
  float cm = duration * 0.01715f;                    // 343 m/s, out-and-back
  return (cm > 0.5f && cm < 450.0f) ? cm : -1.0f;    // reject physics-defying echoes
}

float medianDistance() {
  float sorted[DISTANCE_SAMPLES];
  for (uint8_t i = 0; i < DISTANCE_SAMPLES; i++) sorted[i] = distanceBuffer[i];
  for (uint8_t i = 1; i < DISTANCE_SAMPLES; i++) {   // tiny insertion sort, n=3
    float key = sorted[i];
    int8_t j = i - 1;
    while (j >= 0 && sorted[j] > key) { sorted[j + 1] = sorted[j]; j--; }
    sorted[j + 1] = key;
  }
  return sorted[DISTANCE_SAMPLES / 2];
}

void applyLeds() {
  digitalWrite(PIN_LED_SAFE, alertLevel == ALERT_SAFE ? HIGH : LOW);
  digitalWrite(PIN_LED_WARN, alertLevel == ALERT_CAUTION ? HIGH : LOW);
  digitalWrite(PIN_LED_HIGH, alertLevel == ALERT_HIGH && beepState ? HIGH : LOW);
}

void setAlert(AlertLevel level) {
  alertLevel = level;
  beepState = false;
  lastBeepToggle = millis();
  applyLeds();
}

void updateBuzzer() {
  uint32_t now = millis();
  uint16_t interval;
  bool buzzing;
  switch (alertLevel) {
    case ALERT_SAFE:    buzzing = false; interval = 0;    break;
    case ALERT_CAUTION: buzzing = true;  interval = 900;  break;  // slow beep
    case ALERT_HIGH:    buzzing = true;  interval = 240;  break;  // urgent horn
    default:            buzzing = false; interval = 0;    break;
  }
  if (buzzing && now - lastBeepToggle >= interval) {
    beepState = !beepState;
    lastBeepToggle = now;
  }
  digitalWrite(PIN_BUZZER, buzzing && beepState ? HIGH : LOW);
  // The red LED shares the blink clock on HIGH RISK for a coherent panel.
  if (alertLevel == ALERT_HIGH) applyLeds();
}

bool readDebounced(uint8_t pin, bool &cached, uint32_t &lastChange) {
  bool raw = digitalRead(pin);            // modules pull LOW when they detect
  uint32_t now = millis();
  if (raw != cached && now - lastChange >= DEBOUNCE_MS) {
    cached = raw;
    lastChange = now;
  }
  return cached == LOW;                   // true == "thing detected / barrier closed"
}

void updateApproach(bool ir1Triggered, bool ir2Triggered, float distance) {
  uint32_t now = millis();
  if (ir1Triggered) {
    if (!approachLatched) approachLatchedAt = now;
    approachLatched = true;
  }
  if (ir2Triggered && approachLatched) approachLatched = false;  // train exited
  if (!approachLatched && distance > 0 && distance < APPROACH_DISTANCE_CM) {
    approachLatched = true;
    approachLatchedAt = now;
  }
  if (approachLatched && now - approachLatchedAt > APPROACH_HOLD_MS) {
    approachLatched = false;               // safety timeout: never latch forever
  }
}

const char* barrierText() {
  return barrierState == LOW ? "closed" : "open";
}

void sendTelemetry(bool ir1Triggered, bool ir2Triggered, float distance) {
  Serial.print(F("{\"approach\":"));
  Serial.print(approachLatched ? F("true") : F("false"));
  Serial.print(F(",\"distance_cm\":"));
  if (distance > 0) Serial.print(distance, 1);
  else              Serial.print(F("null"));
  Serial.print(F(",\"barrier\":\""));
  Serial.print(barrierText());
  Serial.print(F("\",\"ir1\":"));
  Serial.print(ir1Triggered ? 1 : 0);
  Serial.print(F(",\"ir2\":"));
  Serial.print(ir2Triggered ? 1 : 0);
  Serial.print(F(",\"voltage_ok\":"));
  // Nano 5 V rail sanity: below ~4.6 V the HC-SR04 readings drift.
  long rail = readVccMillivolts();
  Serial.print(rail >= 4600L ? F("true") : F("false"));
  Serial.print(F("}\n"));
}

long readVccMillivolts() {
#if defined(__AVR_ATmega328P__)
  // Read 1.1 V bandgap against Vcc (ADMUX-based, standard trick).
  ADMUX = _BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
  delayMicroseconds(200);
  ADCSRA |= _BV(ADSC);
  while (bit_is_set(ADCSRA, ADSC)) {}
  long result = (ADCL | (ADCH << 8));
  return result ? (1125300L / result) : 5000L;
#else
  return 5000L;
#endif
}

void handleLine(const char *line) {
  // Tiny tolerant parser: find "cmd" and the following quoted value, ignore the rest.
  const char *cmd = strstr(line, "\"cmd\"");
  if (!cmd) return;
  const char *colon = strchr(cmd, ':');
  if (!colon) return;
  if (strstr(colon, "\"alert\"")) {
    if      (strstr(colon, "HIGH"))  setAlert(ALERT_HIGH);
    else if (strstr(colon, "CAUTION")) setAlert(ALERT_CAUTION);
    else if (strstr(colon, "SAFE"))  setAlert(ALERT_SAFE);
  } else if (strstr(colon, "\"ping\"")) {
    Serial.print(F("{\"type\":\"pong\"}\n"));
  }
}

void setup() {
  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);
  pinMode(PIN_IR1, INPUT_PULLUP);       // modules are open-collector: pull-ups required
  pinMode(PIN_IR2, INPUT_PULLUP);
  pinMode(PIN_BARRIER, INPUT_PULLUP);   // switch wired between pin and GND
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_LED_SAFE, OUTPUT);
  pinMode(PIN_LED_WARN, OUTPUT);
  pinMode(PIN_LED_HIGH, OUTPUT);

  digitalWrite(PIN_TRIG, LOW);
  ir1State = digitalRead(PIN_IR1);
  ir2State = digitalRead(PIN_IR2);
  barrierState = digitalRead(PIN_BARRIER);

  Serial.begin(115200);
  setAlert(ALERT_SAFE);
  // Boot signature line: helps confirm the right firmware on the bench.
  Serial.print(F("{\"approach\":false,\"distance_cm\":null,\"barrier\":\"open\","
                 "\"ir1\":0,\"ir2\":0,\"voltage_ok\":true}\n"));
}

void loop() {
  // --- 1) ingest commands from the app (non-blocking) -------------------------
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n') {
      if (lineLength > 0) { lineBuffer[lineLength] = '\0'; handleLine(lineBuffer); }
      lineLength = 0;
    } else if (c != '\r' && lineLength < sizeof(lineBuffer) - 1) {
      lineBuffer[lineLength++] = c;
    } else if (lineLength >= sizeof(lineBuffer) - 1) {
      lineLength = 0;                    // overlong garbage line: drop it
    }
  }

  // --- 2) sensors -------------------------------------------------------------
  bool ir1 = readDebounced(PIN_IR1, ir1State, ir1LastChange);
  bool ir2 = readDebounced(PIN_IR2, ir2State, ir2LastChange);
  readDebounced(PIN_BARRIER, barrierState, barrierLastChange);

  float distance = readDistanceCm();
  if (distance > 0) {                    // only good pings enter the median filter
    distanceBuffer[distanceIndex] = distance;
    distanceIndex = (distanceIndex + 1) % DISTANCE_SAMPLES;
  }
  updateApproach(ir1, ir2, distance);

  // --- 3) outputs -------------------------------------------------------------
  updateBuzzer();

  // --- 4) telemetry at a fixed, non-blocking cadence ---------------------------
  uint32_t now = millis();
  if (now - lastTelemetry >= TELEMETRY_INTERVAL_MS) {
    lastTelemetry = now;
    sendTelemetry(ir1, ir2, medianDistance());
  }
}
