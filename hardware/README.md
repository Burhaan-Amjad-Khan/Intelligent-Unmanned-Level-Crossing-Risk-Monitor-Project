# Hardware — bench approach-sensor node

The software runs perfectly without hardware. This optional node adds a **physical approach input**
and a **physical warning** (buzzer, LED, model barrier) for a competition demonstration.

> **Table-top model only.** This is a bench prototype built from hobby parts. It is **not** railway
> equipment, it is not fail-safe, and it must never be wired to real barriers, signals, track
> circuits or trains. The barrier it moves is a 3D-printed or cardboard model arm on your desk.

## What it does

```
HC-SR04 ──► Arduino ──USB serial JSON──► Streamlit app
   ▲                                        │
   │                                        ▼
buzzer / LED / model barrier ◄── {"cmd":"alert","level":"HIGH RISK"}
```

1. The ultrasonic sensor watches the model track.
2. When a model train (or your hand) comes within the threshold, the node reports `approach: true`.
3. The app combines that with camera detections: a road user inside the danger zone **and** an
   approach becomes **HIGH RISK**.
4. The app sends the risk level back; the node sounds the buzzer, lights the LED and lowers the
   model barrier until the crossing is clear.

The sensor is a proximity switch, not a train detector: it does not measure speed, direction,
arrival time or a real train. Everything it contributes is labelled "hardware sensor" in the UI.

## Bill of materials

| # | Part | Notes | Approx. price (INR) |
| --- | --- | --- | --- |
| 1 | Arduino Uno R3 (or Nano) | Any 5 V board with USB serial works | 350–600 |
| 2 | HC-SR04 ultrasonic sensor | 2–400 cm range, 5 V | 80–120 |
| 3 | SG90 micro servo | Model barrier arm only | 120–180 |
| 4 | Piezo buzzer (active or passive) | Passive works with `tone()` | 30–60 |
| 5 | Red LED + 220 Ω resistor | Warning lamp | 10 |
| 6 | Breadboard + jumper wires | Half-size is enough | 150 |
| 7 | USB cable (data, not charge-only) | Arduino to laptop | 100 |
| 8 | Cardboard / 3D-printed barrier arm | 12–15 cm, mount on the servo horn | — |
| 9 | Model train + oval track (optional) | Any toy train for the demo | 500+ |

Total without the toy train: roughly **₹900–1,300**.

## Wiring

| Component | Component pin | Arduino pin |
| --- | --- | --- |
| HC-SR04 | VCC | 5V |
| HC-SR04 | GND | GND |
| HC-SR04 | TRIG | D9 |
| HC-SR04 | ECHO | D10 |
| Buzzer | + | D8 |
| Buzzer | − | GND |
| LED | anode (long leg) | D7 → 220 Ω → LED |
| LED | cathode | GND |
| SG90 servo | signal (orange) | D6 |
| SG90 servo | VCC (red) | 5V (external 5 V supply recommended) |
| SG90 servo | GND (brown) | GND |

If the servo twitches or the board resets, power the servo from a separate 5 V supply and connect
the grounds together. USB alone can struggle with a stalled servo.

## Firmware

1. Install the **Arduino IDE** and open
   `hardware/arduino/level_crossing_node/level_crossing_node.ino`.
2. Select **Tools → Board → Arduino Uno** and the correct port.
3. Upload, then open **Tools → Serial Monitor** at **115200 baud**. You should see one JSON line
   roughly every 100 ms:
   ```json
   {"type":"state","distance_cm":148.3,"approach":false,"barrier":"open"}
   ```
4. Move your hand towards the sensor: `approach` flips to `true` below 120 cm.
5. **Close the Serial Monitor** before connecting from the app — only one program can own the port.

Configuration lives at the top of the sketch: `THRESHOLD_CM` (default 120), `SAMPLE_MS` (100),
`USE_MODEL_BARRIER` (set `false` when no servo is fitted).

## Connecting it to the app

1. Plug the Arduino in and start the app: `streamlit run app.py`.
2. Sidebar → **Approach sensor · hardware** → tick **Use sensor for approach input**.
3. Pick the port (`COM3`, `COM4`, … on Windows; `/dev/ttyUSB0` or `/dev/ttyACM0` on Linux/macOS).
4. Press **Connect sensor node**. The sidebar shows the live distance and the approach flag.
5. Choose **Webcam** or **Video file** as the video source and press **Start**.
   The top bar and telemetry strip show `sensor connected`, and the risk card now includes the
   factor *"Train-approach input is active (hardware sensor)"*.
6. The node buzzes, lights the LED and lowers the model barrier on HIGH RISK; it clears when the
   crossing is safe or when you press **Stop**.

You can also run the **demo scene** with the node connected: camera detections stay simulated, but
the physical buzzer and barrier still demonstrate the alert path.

### Serial protocol

| Direction | Message |
| --- | --- |
| node → app | `{"type":"state","distance_cm":148.3,"approach":false,"barrier":"open"}` |
| app → node | `{"cmd":"alert","level":"HIGH RISK"}` |
| app → node | `{"cmd":"alert","level":"CAUTION"}` |
| app → node | `{"cmd":"alert","level":"SAFE"}` |

The parser ignores unknown, partial or non-JSON lines (boot messages, debug prints), and marks the
sensor as unavailable if no reading arrives for 2 seconds.

## Demonstration script with hardware

1. Place the model track across the desk, camera looking along the road/approach area.
2. Put a toy car (or a person figure) inside the painted danger zone: app → **CAUTION**.
3. Slide the model train towards the sensor: distance drops, `approach` becomes true, app → **HIGH
   RISK**, buzzer + LED + barrier respond.
4. Remove the train and the car: the node clears, the app returns to **SAFE**, the barrier rises.
5. Open **History & analytics** and show the recorded sequence, now tagged
   `Live camera + sensor`.

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `Could not open COM3: Access is denied` | Arduino Serial Monitor or another program is holding the port. Close it and reconnect. |
| `Permission denied: '/dev/ttyUSB0'` | `sudo usermod -aG dialout $USER`, then log out and back in. |
| No ports listed | Charge-only USB cable, missing CH340/CP210x driver, or the board is not powered. |
| Distance always reads `null` | Check TRIG/ECHO wiring and 5 V supply; the HC-SR04 needs a clean 5 V. |
| Values jump around | Normal for ultrasonic sensors on soft targets. Keep the sensor perpendicular to the model train and add a 20 ms gap between readings. |
| Servo jitters and the board resets | Power the servo from a separate 5 V supply, common ground, and keep the arm light. |
| `pyserial is not installed` | `pip install pyserial` (already in `requirements.txt`). |
| App shows "sensor idle" | Tick **Use sensor for approach input** and press **Connect sensor node**. |

## Safety and honesty

- No connection to real railway infrastructure of any kind.
- The approach signal is a hobby proximity measurement, not a certified train-detection system.
- The model barrier is a servo arm; the software must never be used to command a real barrier.
- For a real crossing product you would need approved sensors, redundancy, fail-safe logic,
  cybersecurity review and independent railway safety certification. This project is an
  educational prototype.
