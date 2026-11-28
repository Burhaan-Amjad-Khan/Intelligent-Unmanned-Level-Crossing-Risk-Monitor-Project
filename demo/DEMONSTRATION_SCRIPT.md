# 3–5 minute demonstration script

Record from the locally running app (`streamlit run app.py`) at 1280×720. Never claim simulated
frames are real footage, and never claim the tool controls railway equipment.

1. **0:00–0:20 — Title.** Show the sidebar project ID and the safety caption
   ("Educational prototype. No connection to railway signalling, gates or trains.").
2. **0:20–0:50 — Setup.** Point out the source selector, the danger-zone preset and polygon text
   (`0.30,0.40; 0.70,0.40; 0.90,0.94; 0.10,0.94`), the live zone preview, and the confidence slider.
3. **0:50–1:40 — Demo scene.** Choose *Passing traffic*, press Start. Show the annotated frame,
   boxes with IDs and confidence, the green/amber zone, and the risk card going SAFE → CAUTION as a
   car enters the zone. Mention that frames, detections and approach input are labelled simulated.
4. **1:40–2:30 — Hazard escalation.** Choose *Vehicle stalls on the crossing* and let it play. Show
   the dwell time rising and the score escalating from CAUTION towards HIGH RISK.
5. **2:30–3:10 — Approach + blockage.** Choose *Train approach + blocked crossing*. Show the
   "TRAIN APPROACH — SIMULATED FEED" strip, the blinking signal, the HIGH RISK card and its factors.
   State explicitly that the approach is simulated, not detected.
6. **3:10–3:50 — History & analytics.** Open the page, filter by HIGH RISK, show the event table,
   download the CSV, and show the charts. Explain that simulations are stored with the source label
   "Demo scene (simulated)".
7. **3:50–4:20 — Real input (if available).** Switch to Webcam or a video file and press Restart.
   Genuine YOLO detections appear; note that no train feed exists for live input.
8. **4:20–4:40 — Close.** State the limitations: single camera, general-purpose model, rule-based
   score (not a probability), no operational integration, no certification.

Export as `demo/demonstration.mp4` (H.264, CRF 28–30, under 15 MB). The repository intentionally does
not ship a fabricated recording.
