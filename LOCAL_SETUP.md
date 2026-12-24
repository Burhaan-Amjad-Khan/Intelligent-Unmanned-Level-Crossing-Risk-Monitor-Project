# Running the project on localhost — complete guide

Everything you need to run the **Intelligent Unmanned Level-Crossing Risk Monitor**
(ISET_IP-028) on your own machine, end to end. No cloud account required.

---

## Try it in 30 seconds

1. Double-click **`run.bat`** (Windows) or run `./run.sh` (macOS/Linux).
2. The browser opens at <http://localhost:8501>.
3. Keep the default **Demo scene** and press **Start** — or pick **Video file → Use built-in
   sample clip** to analyse the real level-crossing footage bundled with the project.

If YOLO cannot start on your machine (e.g. Windows Smart App Control blocks PyTorch DLLs with
WinError 4551), the app now **keeps working**: it switches to OpenCV motion-fallback analysis and
labels it clearly in the provenance panel. To enable full YOLO detection, turn Smart App Control
off (Windows Security → App & browser control → Smart App Control settings → Off) and restart.

---

## 1. Prerequisites

| Tool | Version | Check with | Get it from |
| --- | --- | --- | --- |
| Python | 3.11 or 3.12 (64-bit) | `python --version` | <https://www.python.org/downloads/> |
| Git (optional, for cloning) | any recent | `git --version` | <https://git-scm.com/downloads> |
| A webcam *(only for the live-camera mode)* | any UVC webcam | — | built-in laptop camera works |

> **Windows note:** during Python installation tick **“Add python.exe to PATH”**.
> On macOS, `python3` is preinstalled; on most Linux distributions use the
> distribution package (`sudo apt install python3.12 python3.12-venv` on Ubuntu).

Hardware specs: any modern laptop is enough — 4 GB free RAM and ~2 GB disk for
PyTorch + the YOLO weights. No GPU needed; the nano model runs on CPU.

---

## 2. Get the project

```bash
# option A — clone from GitHub
git clone https://github.com/Burhaan-Amjad-Khan/Intelligent-Unmanned-Level-Crossing-Risk-Monitor-Project.git
cd Intelligent-Unmanned-Level-Crossing-Risk-Monitor-Project

# option B — if you already have the folder, just open it
cd path/to/Intelligent-Unmanned-Level-Crossing-Risk-Monitor-Project
```

---

## 3. Create a virtual environment (one time)

A virtual environment keeps this project's packages separate from your system Python.

**Windows (PowerShell or CMD):**
```bat
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

You know it worked when your prompt starts with `(.venv)`.

> **PowerShell may refuse activation** with “running scripts is disabled”. Run once:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`, then retry.

---

## 4. Install dependencies (one time, ~5 minutes)

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

This installs Streamlit, OpenCV, PyTorch (CPU wheels), Ultralytics YOLO, Plotly,
pandas and the test tooling. On first **Start** the app also downloads the
`yolo11n.pt` weights (~5 MB) automatically — that needs internet the first time only.

---

## 5. Run the app

```bash
streamlit run app.py
```

Your browser opens at **<http://localhost:8501>** automatically. If it doesn't,
open that address manually. Stop the app with **Ctrl + C** in the terminal.

Or use the shortcut scripts:

| OS | Command |
| --- | --- |
| Windows | double-click `run.bat` (or type `run.bat` in a terminal) |
| macOS / Linux | `bash run.sh` |

Both scripts create/activate the venv, install anything missing, and launch the app.

**Useful variations**

```bash
streamlit run app.py --server.port 8502        # different port (8501 taken?)
python -m streamlit run app.py                 # if `streamlit` is not on PATH
```

---

## 6. What to try first (2-minute tour)

1. **Mission monitor** page → press **Start** with *Demo scene (simulated)*.
   A synthetic crossing plays with genuine YOLO detections, the risk gauge
   moves SAFE → CAUTION → HIGH RISK, events stream into SQLite, and the
   **3D zone digital twin** below shows every tracked road user as a marker
   inside the danger-zone polygon. Drag the 3D scene to rotate it.
2. **Events & analytics** page → filter by risk level / source, inspect the
   hourly activity chart, dwell histogram and approach donut, then download
   the **CSV** or the **PDF report**.
3. **Project dossier** page → the full technical story: pipeline diagram,
   risk weights, specification, hardware option. This is the page to show
   reviewers.

### Your own video file (uploaded clip)

Sidebar → **Video file** → *Browse files* → pick an **MP4 / AVI / MOV / MKV /
WEBM** → **Start**. The clip loops and is processed with real YOLO detections.
Best results: 720p–1080p H.264 MP4, 15–30 s. If a file fails to open, re-encode
it once, e.g. with [HandBrake](https://handbrake.fr/) (preset “Fast 1080p30”).

### Your own webcam

Sidebar → **Webcam** → pick the camera index (usually `0`) → **Start**.
Privacy: frames stay in memory on your machine; only event metadata is stored.

### Optional Arduino + HC-SR04 approach sensor

See `hardware/WIRING.md` for the full wiring table (resistor values, pin map, bench
test plan) and `hardware/PROTOCOL.md` for the serial protocol; the firmware sketch is
`hardware/firmware/level_crossing_nano.ino`. Then plug the board in, sidebar →
**Hardware sensor** → pick the serial port → **Start**.
This is a bench demonstration node, never real railway equipment.

---

## 7. Where your data lives

| Path | Contents |
| --- | --- |
| `data/crossing_events.db` | SQLite event log (all pages read from here) |
| `data/exports/` | CSV / PDF reports you download |
| `data/logs/` | application logs |
| `~/.cache` or `%USERPROFILE%` | YOLO weights (`yolo11n.pt`) |

Delete `data/crossing_events.db` to start with an empty history
(or use *Clear all events* on the Events page — it asks for confirmation).

---

## 8. Running the tests (optional, for reviewers)

```bash
pytest            # 117 tests, ~10 s
ruff check .      # lint gate used by CI
```

---

## 9. Troubleshooting

| Symptom | Fix |
| --- | --- |
| `'streamlit' is not recognised` | venv not active, or use `python -m streamlit run app.py` |
| `pip install` fails on `torch` | use Python **3.11/3.12 64-bit**; check the disk space; retry — the CPU wheels are large |
| `WinError 4551` / "Application Control policy has blocked this file" (torch DLLs) | **Windows Smart App Control** is blocking PyTorch. Fix: Windows Security → App & browser control → Smart App Control settings → **Off**, then restart the app — no reinstall needed. On a managed/office PC ask IT to allow-list the project folder. The demo scene still works either way. |
| `torch can only be initialized once per process` | a follow-on message after the DLL block in the previous row; **v2.1.1+ reports the real cause instead** — `git pull` to update, then fix Smart App Control as above |
| Port 8501 already in use | `streamlit run app.py --server.port 8502` |
| First Start is slow | the YOLO weights download once; subsequent runs start instantly |
| Uploaded video won't open | re-encode to H.264 MP4 (HandBrake preset “Fast 1080p30”) |
| Video looks slow on a very old laptop | that is the CPU budget — close other apps; the demo scene always runs smoothly |
| Webcam black window | another app holds the camera; close Zoom/Teams, restart the app |
| `serial` errors with hardware | wrong port or Arduino IDE Serial Monitor left open — close it (one app at a time) |
| Charts page empty | run the demo for a minute so events exist, then revisit |

More background (architecture, provenance rules, deployment) lives in `README.md`.
