# 3–5 minute demonstration script

Record from the locally running app (`streamlit run app.py`) at 1280×720. Never claim simulated
frames are real footage, and never claim the tool controls railway equipment.

0. **Before you start recording.** Plug in the Arduino sensor node, start the app, connect the node
   in the sidebar, and place the model track, toy car and model train on the desk. Have one real
   video clip ready for the live section.
1. **0:00–0:20 — Title.** Show the console header (`LC · Intelligent Unmanned Level-Crossing Risk
   Monitor`, `ISET_IP - 028`) and the safety caption at the foot of the sidebar. State the one-line
   problem: unmanned crossings depend on road users noticing a train, and nobody is watching.
2. **0:20–0:50 — Setup.** Point out the source selector, the danger-zone preset, the polygon text
   (`0.30,0.40; 0.70,0.40; 0.90,0.94; 0.10,0.94`), the live zone preview, the *Pick points by
   clicking* editor, the confidence slider and the hardware panel.
3. **0:50–1:40 — Demo scene.** Choose *Passing traffic*, press Start. Show the annotated frame, boxes
   with IDs and confidence, the zone polygon, the telemetry strip and the risk card going SAFE →
   CAUTION as a car enters. Point at the *Approaching* KPI and the amber ETA arrow while the second
   car is still driving towards the zone — the monitor flags it before it crosses. Say that frames,
   detections and approach input are labelled simulated.
4. **1:40–2:30 — Hazard escalation.** Choose *Vehicle stalls on the crossing*. Show dwell time
   rising and the score escalating CAUTION → HIGH RISK with the factor list on the card.
5. **2:30–3:00 — Approach + blockage (hardware).** Choose *Train approach + blocked crossing*. Slide
   the model train towards the ultrasonic sensor: the sidebar distance drops, `approach` turns true,
   the node's buzzer and LED fire, the model barrier lowers, and the risk card shows *Train-approach
   input is active (hardware sensor)*. State explicitly that this is a bench proximity switch, not a
   train detector, and that the barrier is a servo arm on the desk.
6. **3:00–3:30 — Real video with real detections.** Switch the source to *Video file*, upload a clip
   of a road/pavement scene, press Start. Genuine YOLO boxes appear (person, car, bus…), and the
   caption shows the clip name, confidence and measured frame rate. Mention that the clip is paced to
   its own FPS and loops, and press *Save frame (JPG)* to capture one annotated still.
7. **3:30–4:20 — History & analytics.** Open the page, filter by HIGH RISK and by *With approach*,
   show the event table, download the CSV and the PDF report, and show the charts — risk
   distribution, score timeline, events by hour, the dwell-time histogram and the approach split.
   Point out that simulated runs are stored with the source label "Demo scene (simulated)" and
   hardware runs with "Live camera + sensor".
8. **4:20–4:40 — Close.** State the limitations: single camera, general-purpose model, linear motion
   projection in image space, rule-based score (not a probability), bench-only hardware, no
   operational integration, no certification.

Export as `demo/demonstration.mp4` (H.264, CRF 28–30, under 15 MB). The repository intentionally does
not ship a fabricated recording.
