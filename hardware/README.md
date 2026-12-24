# Hardware — bench approach-sensor node (Arduino Nano)

The software runs perfectly without hardware. This optional node adds a **physical approach
input** and a **physical warning output** (three status LEDs + buzzer) for a competition
demonstration — built from exactly the parts in the project kit.

> **Table-top model only.** This is a bench prototype built from hobby parts. It is **not**
> railway equipment, it is not fail-safe, and it must never be wired to real barriers, signals,
> track circuits or trains.

## What it does

```
 HC-SR04 ─┐
 IR beam 1 ├─► Arduino Nano ──USB serial JSON (115200)──► Streamlit app
 IR beam 2 │        ▲                                        │
 barrier SW┘        │                                        ▼
            status LEDs ◄── {"cmd":"alert","level":"HIGH RISK"} ─┘
            + buzzer
```

1. The HC-SR04 watches the approach; the two IR break-beam sensors sit on either side of the
   model crossing; the barrier switch reports the arm position.
2. Breaking IR beam 1 (arrive) — or a distance below 180 cm — latches `approach: true`; beam 2
   (exit) clears it. A 45 s safety timeout unlatches it regardless.
3. The app combines that with camera detections: a road user inside the danger zone **and** an
   approach becomes **HIGH RISK**.
4. The app sends the risk level back: **SAFE** lights the green LED, **CAUTION** slow-beeps the
   amber LED, **HIGH RISK** blinks the red LED with an urgent horn pattern.

The node is a proximity/beam switch, not a train detector: it does not measure speed, direction
or arrival time. Everything it contributes is labelled "hardware sensor" in the UI.

## Bill of materials (project kit)

| # | Part | Qty | Notes |
| --- | --- | --- | --- |
| 1 | Arduino Nano (ATmega328P) | 1 | Any 5 V Uno/Nano clone works |
| 2 | HC-SR04 ultrasonic sensor | 1 | Approach distance, 2–400 cm |
| 3 | IR obstacle module (LM393) | 2 | One per track side, open-collector output |
| 4 | Reed switch or micro switch ("SW") | 1 | Barrier-arm position |
| 5 | Active buzzer 5 V | 1 | Driven via 2N2222/BC547 transistor stage |
| 6 | LED 5 mm — green / amber / red | 1 each | SAFE / CAUTION / HIGH RISK indicators |
| 7 | Resistor 220 Ω (red-red-brown) | 3 | One per LED |
| 8 | Resistor 1 kΩ + 10 kΩ | 1 each | Buzzer transistor base + pull-down |
| 9 | Breadboard + jumper wires | — | Half-size is enough |
| 10 | USB cable (data, not charge-only) | 1 | Powers the node and carries the link |

Approximate cost without the model train: **₹600–1,000**.

## Pin map (summary)

| Nano pin | Connects to |
| --- | --- |
| D7 / D8 | HC-SR04 TRIG / ECHO |
| D2 / D3 | IR module 1 (arrive) / IR module 2 (exit) |
| D4 | Barrier switch → GND (internal pull-up used) |
| D5 | Buzzer transistor base via 1 kΩ (10 kΩ to GND) |
| D9 / D10 / D11 | Green / amber / red LED via 220 Ω |
| 5V / GND | All module VCC / GND rails |

**Full wiring detail — transistor stage, IR potentiometer adjustment, mounting positions,
power notes, assembly order and the bench test checklist: [WIRING.md](WIRING.md).**

## Firmware

1. Install the **Arduino IDE** and open `hardware/firmware/level_crossing_nano.ino`.
2. Select **Tools → Board → Arduino Nano** (clones: **Processor → ATmega328P**; if upload fails,
   try *Bootloader: Old bootloader*) and the correct port.
3. Upload, then open **Tools → Serial Monitor** at **115200 baud**. One JSON line ≈8×/second:
   ```json
   {"approach":false,"distance_cm":null,"barrier":"open","ir1":0,"ir2":0,"voltage_ok":true}
   ```
4. Wave a hand within 180 cm of the HC-SR04: `approach` flips to `true`. Break IR beam 1 with a
   piece of cardboard: it latches too; beam 2 clears it.
5. **Close the Serial Monitor** before connecting from the app — only one program can own the port.

Line-by-line protocol reference: [PROTOCOL.md](PROTOCOL.md).

## Connecting it to the app

1. Plug the Nano in and start the app: `streamlit run app.py` (or double-click `run.bat`).
2. Sidebar → **Approach sensor · hardware** → tick **Use sensor for approach input**.
3. Pick the port (`COM3`, `COM4`, … on Windows; `/dev/ttyUSB0` or `/dev/ttyACM0` on Linux/macOS).
4. Press **Connect sensor node**. The sidebar shows the live distance and the approach flag.
5. Choose **Webcam**, **Video file** or the **demo scene** as the source and press **Start**.
   The top bar shows `sensor connected`, and the risk card includes the factor
   *"Train-approach input is active (hardware sensor)"*.
6. The node's LEDs and buzzer mirror every risk-state change; they clear on **SAFE** or **Stop**.

## Demonstration script with hardware

1. Place the model track across the desk, camera looking along the road/approach area; mount the
   two IR beams on either side of the crossing and the HC-SR04 facing the approach line.
2. Put a toy car inside the painted danger zone: app → **CAUTION** (amber LED, slow beep).
3. Slide the model train towards the sensor: distance drops, `approach` latches, app →
   **HIGH RISK** — red LED blinks, horn sounds.
4. Remove the train and the car (or break beam 2): the node clears, the app returns to **SAFE**.
5. Open **History & analytics** and show the recorded sequence, now tagged
   `Live camera + sensor`.

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `Could not open COM3: Access is denied` | Arduino Serial Monitor or another program is holding the port. Close it and reconnect. |
| `Permission denied: '/dev/ttyUSB0'` | `sudo usermod -aG dialout $USER`, then log out and back in. |
| No ports listed | Charge-only USB cable, missing CH340/CP210x driver, or the board is not powered. |
| Distance always reads `null` | Check TRIG/ECHO wiring and 5 V supply; the HC-SR04 needs a clean 5 V. |
| Approach never triggers | IR potentiometer misadjusted — see WIRING.md §3.2; check the `ir1`/`ir2` debug fields. |
| Buzzer silent on HIGH RISK | Transistor stage not per WIRING.md §3.1, or buzzer polarity reversed. |
| `voltage_ok: false` in telemetry | 5 V rail sagging below 4.6 V — shorten wires, power externally. |
| Values jump around | Normal for ultrasonic sensors on soft targets; the sketch median-filters 3 pings. |
| `pyserial is not installed` | `pip install pyserial` (already in `requirements.txt`). |
| App shows "sensor idle" | Tick **Use sensor for approach input** and press **Connect sensor node**. |

## Design notes

- One canonical firmware ships with the project: `firmware/level_crossing_nano.ino`. An earlier
  servo-barrier variant was removed to keep a single, unambiguous wiring guide; a servo-driven
  model barrier remains a straightforward extension (drive an SG90 from the alert handler).
- The firmware is non-blocking (no `delay()` in the loop), debounces the IR/switch inputs,
  median-filters the distance and latches the approach with hysteresis and a 45 s timeout.

## Safety and honesty

- No connection to real railway infrastructure of any kind.
- The approach signal is a hobby proximity/beam measurement, not a certified train-detection
  system.
- The LEDs and buzzer are indicators only; the software must never be used to command a real
  barrier.
- For a real crossing product you would need approved sensors, redundancy, fail-safe logic,
  cybersecurity review and independent railway safety certification. This project is an
  educational prototype.
