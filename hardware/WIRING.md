# Hardware wiring guide — approach-sensor node (Arduino Nano)

Wiring for the bench hardware of the **Intelligent Unmanned Level-Crossing Risk Monitor**
(ISET_IP - 028). The node gives the app a genuine train-approach input and shows the risk
level on physical indicators. Everything here is optional: without the node the app runs
camera-only and says so clearly.

Firmware: [`hardware/firmware/level_crossing_nano.ino`](firmware/level_crossing_nano.ino)
Protocol: [`hardware/PROTOCOL.md`](PROTOCOL.md)
App side: `hardware/serial_link.py` (sidebar → *Hardware sensor* → pick the COM port → Connect).

## 1. Bill of materials

| # | Component | Quantity | Notes |
|---|-----------|----------|-------|
| 1 | Arduino Nano (ATmega328P) | 1 | 5 V logic, Mini-USB or USB-C clone both work |
| 2 | HC-SR04 ultrasonic sensor | 1 | Approach distance measurement, ≈2–400 cm |
| 3 | IR obstacle module (LM393) | 2 | One per track side; open-collector output |
| 4 | Reed switch or microswitch | 1 | Barrier-arm position ("SW") |
| 5 | Active buzzer 5 V | 1 | With NPN transistor (2N2222/BC547) driver stage |
| 6 | LED 5 mm — green | 1 | SAFE indicator |
| 7 | LED 5 mm — amber | 1 | CAUTION indicator |
| 8 | LED 5 mm — red | 1 | HIGH RISK indicator (blinks) |
| 9 | Resistor 220 Ω (red-red-brown) | 3 | One per LED |
| 10 | Resistor 1 kΩ (brown-black-red) | 1 | Buzzer transistor base |
| 11 | Resistor 10 kΩ (brown-black-orange) | 1 | Buzzer transistor base pull-down |
| 12 | Breadboard + jumper wires | — | Male-male and male-female |
| 13 | USB cable for the Nano | 1 | Powers the node and carries the serial link |

## 2. Pin map

| Nano pin | Connects to | Detail |
|----------|-------------|--------|
| 5V | HC-SR04 VCC, IR1 VCC, IR2 VCC | All sensors share the Nano 5 V rail |
| GND | All module GNDs, buzzer emitter path, LED cathodes | Common ground |
| D7 | HC-SR04 TRIG | Digital out |
| D8 | HC-SR04 ECHO | Digital in — **direct connection is fine on a 5 V Nano** |
| D2 | IR module 1 OUT | Approach-side sensor (train arriving) |
| D3 | IR module 2 OUT | Exit-side sensor (train gone) |
| D4 | Reed/microswitch one leg | Other leg to GND — internal pull-up is used |
| D5 | Buzzer transistor base via **1 kΩ** | See the driver stage below |
| D9 | Green LED anode via **220 Ω** | Cathode to GND |
| D10 | Amber LED anode via **220 Ω** | Cathode to GND |
| D11 | Red LED anode via **220 Ω** | Cathode to GND |

## 3. Sub-circuits

### 3.1 Buzzer driver (required)

The Nano pin cannot drive a 5 V buzzer directly at full volume — use one NPN transistor:

```
D5 ──[ 1 kΩ ]──► base 2N2222
                  emitter ──► GND
                  collector ──► buzzer (−)
5 V rail ─────────────────► buzzer (+)
10 kΩ between base and GND (keeps the buzzer silent while the Nano boots)
```

### 3.2 IR obstacle modules

Set the module potentiometer so the LED on the module turns off with no object at
≈10–20 cm and turns on when you wave a hand at that distance. OUT is LOW when something
is detected — the firmware already accounts for this (`INPUT_PULLUP` + active-low logic).

Mount **IR1 on the track on the approach side** of the crossing and **IR2 on the exit
side**, aimed across the rail at train-body height. A train breaking the IR1 beam latches
`approach = true`; the IR2 beam clears it.

### 3.3 Barrier switch

Mount the reed switch on the fixed post and a small magnet on the barrier arm:
arm down → magnet near switch → pin LOW → the app reports `barrier: "closed"`.

### 3.4 HC-SR04 placement

Aim the sensor across the track parallel to the rails, ≈1.5–2 m above ground, so a
passing train enters the beam. Distance below **180 cm** also latches an approach
(useful when a train passes between the IR beams or the sun blinds the IR sensors).

## 4. Power notes

- The Nano's USB 5 V rail powers everything: total draw ≈ **80–120 mA** (HC-SR04 ≈15 mA
  pulse, IR modules ≈10 mA each, LEDs ≈10 mA each, buzzer ≈30 mA) — comfortably inside
  the 500 mA USB budget.
- For a field enclosure, power the Nano from a 7–12 V DC adapter on VIN, or a 5 V power
  bank on the USB port. Do **not** power motors/servos from the same 5 V rail.
- The firmware reports `voltage_ok: false` when the 5 V rail sags below 4.6 V (readings
  from the HC-SR04 drift when undervolted) — treat that line as a wiring/power warning.

## 5. Assembly order (bench build)

1. Place the Nano on the breadboard; wire one GND bus and one 5 V bus.
2. LEDs + 220 Ω resistors on D9/D10/D11, cathodes to the GND bus.
3. Buzzer driver stage (transistor, 1 kΩ, 10 kΩ, buzzer) on D5.
4. HC-SR04 on 5V/GND/D7/D8 at the edge of the board, facing the intended track line.
5. IR modules on 5V/GND/OUT → D2/D3; adjust the two potentiometers as in §3.2.
6. Barrier switch between D4 and GND.
7. Upload the firmware from the Arduino IDE (**Tools → Board → Arduino Nano**,
   **Processor → ATmega328P** for clones; use *Bootloader: Old bootloader* if upload
   fails) and open **Serial Monitor at 115200** — JSON lines should appear ≈8 per second.
8. Close the Arduino Serial Monitor (**it owns the port — the app cannot connect while
   it is open**), then connect from the app sidebar.

## 6. Bench test checklist

| Step | Action | Expected result |
|------|--------|-----------------|
| 1 | Open the app sidebar → Hardware sensor → select port → Connect | "connected" chip turns green |
| 2 | Wave a hand < 180 cm from the HC-SR04 | Sensor distance in the sidebar updates; approach triggers |
| 3 | Break the IR1 beam with a piece of cardboard | `approach` latches true; app telemetry shows HARDWARE SENSOR |
| 4 | Break the IR2 beam | `approach` clears |
| 5 | Move the barrier magnet away | `barrier` flips open/closed in the app |
| 6 | Start a demo scenario with the node connected | Green LED on SAFE; amber + slow beep on CAUTION; red blinking + fast horn on HIGH RISK |

## 7. Troubleshooting

| Symptom | Cause → fix |
|---------|-------------|
| No ports in the sidebar | Install pyserial (`pip install pyserial`) and reconnect the node |
| Connect fails / "Permission denied" (Linux) | `sudo usermod -a -G dialout $USER`, then log out and back in |
| Connect fails on Windows | Close the Arduino Serial Monitor; try another COM port in Device Manager |
| JSON visible in Serial Monitor but no "connected" chip | Another program holds the port, or baud ≠ 115200 |
| Approach never triggers | IR module potentiometer misadjusted (§3.2); check `ir1`/`ir2` debug fields |
| Distance always null | HC-SR04 wiring swapped (TRIG/ECHO) or object out of the 4 m range |
| Buzzer silent on HIGH RISK | Transistor stage not per §3.1, or buzzer polarity reversed |
| Readings drift wildly | 5 V rail sagging — check `voltage_ok`, shorten wires, power externally |

## 8. Safety

This node is an educational demo peripheral. It must never be connected to real railway
infrastructure, real barrier actuators or signalling circuits. Keep the entire assembly
on the bench.
