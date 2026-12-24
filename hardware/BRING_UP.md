# Hardware bring-up checklist — from bench to dashboard

Use this in order. Each step ends with an observable result, so you always know exactly
which stage failed. Firmware: `hardware/firmware/level_crossing_nano.ino` (Arduino IDE →
Board: *Arduino Nano* → Bootloader: *ATmega328P (Old Bootloader)* for most clones).

## Stage 0 — Bare Nano (no wiring)
1. Flash the firmware. Upload must finish without errors.
2. Open Serial Monitor at **115200 baud**. You should see a heartbeat JSON line every
   second: `{"type":"state","distance_cm":...,"approach":false,"barrier":"open",...}`.

## Stage 1 — Indicators (LEDs + buzzer)
3. Wire the three LEDs (D9/D10/D11 via 220 Ω) and the buzzer driver stage (D5 → 1 kΩ →
   2N2222 base; 10 kΩ base pull-down; buzzer + to 5 V) per `WIRING.md` §3.1.
4. Reset the Nano. **Green** LED lights (SAFE state) and the buzzer stays silent.
5. Cover **IR1** (D2) with your finger: the **amber** LED lights and the buzzer beeps
   twice (CAUTION).
6. Cover **both** IR1 and IR2 (or block the HC-SR04 close up): the **red** LED blinks
   and the buzzer sounds continuously (HIGH RISK).

## Stage 2 — Sensors
7. Wave a hand ≈15 cm in front of each IR module: the onboard module LED toggles.
   Adjust each potentiometer until the trip point matches the rail-side mounting height.
8. Check the serial output: `approach` must flip `true` when IR1 is covered and back to
   `false` when IR2 is covered.
9. Bring a hand within ≈100 cm of the HC-SR04: `distance_cm` must drop below 180 and
   latch `approach = true` (per `WIRING.md` §3.4).
10. Click the barrier switch: `barrier` flips between `"closed"` and `"open"`.

## Stage 3 — Dashboard integration
11. Run the app: `streamlit run app.py` (or `run.bat` / `run.sh`).
12. Sidebar → **Hardware sensor** → tick *Use hardware node* → select the COM port →
    **Connect sensor node**. The chip must show `approach`/`clear` live.
13. Start the demo scene with the node connected. When IR1 is covered, the dashboard
    flips to **CAUTION/HIGH RISK**, the 3D twin drops the boom barriers, the signal head
    changes lamps, and the schematic train runs — all driven by your physical sensors.

## Stage 4 — End-to-end demo
14. Place the HC-SR04 across the room, walk toward it: dashboard risk climbs
    SAFE → CAUTION → HIGH RISK as you close in; buzzer + red LED follow the dashboard.
15. Record this for your presentation — physical sensors driving a 3D digital twin is
    the differentiator.

## Common failures

| Symptom | Cause | Fix |
|---|---|---|
| Upload fails `stk500_getsync()` | Clone Nano with old bootloader | Tools → Processor → ATmega328P (Old Bootloader) |
| No serial output | Baud mismatch | Serial Monitor must be 115200 |
| Garbled JSON lines | Power dip from buzzer | Keep buzzer on the transistor stage; add 100 µF across 5 V/GND |
| HC-SR04 always 0 cm | ECHO not connected or 3.3 V sensor clone | Check D8 wiring; 3.3 V-only clones need a level shifter |
| IR never triggers | Reflective rail/strong sunlight | Reduce trip distance, angle the sensor down at the ballast |
| App shows "NO TRAIN FEED" | Node not connected or port busy | Close Serial Monitor (it locks the port), reconnect |
| Barrier state stuck | Reed switch polarity | Either leg works — check the magnet alignment instead |

## Electrical safety
- Total draw (3 LEDs + buzzer + sensors) stays under the USB 500 mA budget.
- Never connect the buzzer directly to a pin; always through the transistor stage.
- Common ground for everything; do not power the Nano from 12 V while on USB.
