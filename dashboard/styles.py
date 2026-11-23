import streamlit as st

CSS = """
<style>
@import url("https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap");

:root {
  --bg: #070b12;
  --bg-elev: #101826;
  --bg-soft: #162033;
  --line: rgba(148, 163, 184, 0.16);
  --text: #e8eef7;
  --muted: #8b9bb4;
  --teal: #5eead4;
  --safe: #34d399;
  --caution: #fbbf24;
  --high: #fb7185;
  --shadow: 0 18px 40px rgba(0, 0, 0, 0.28);
}

html, body, [data-testid="stAppViewContainer"], .stApp {
  background: radial-gradient(1200px 600px at 12% -10%, #12203a 0%, var(--bg) 42%) !important;
  color: var(--text);
  font-family: "IBM Plex Sans", "Segoe UI", sans-serif;
}

.block-container {
  padding-top: 1.15rem;
  padding-bottom: 2.4rem;
  max-width: 1440px;
}

[data-testid="stHeader"] { background: transparent; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }

[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0c1320 0%, #0a101a 100%);
  border-right: 1px solid var(--line);
}

[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
h1, h2, h3 { color: var(--text) !important; letter-spacing: -0.02em; }

.brand-mark {
  border: 1px solid var(--line);
  background: var(--bg-elev);
  border-radius: 16px;
  padding: 16px 16px 14px;
  margin-bottom: 8px;
  box-shadow: var(--shadow);
}
.brand-kicker {
  font-family: "IBM Plex Mono", monospace;
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--teal);
  margin-bottom: 6px;
}
.brand-title {
  font-size: 18px;
  font-weight: 700;
  line-height: 1.25;
  margin: 0;
}
.brand-sub {
  color: var(--muted);
  font-size: 12.5px;
  margin-top: 6px;
}

.hero {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-end;
  margin-bottom: 18px;
}
.hero h1 {
  font-size: 1.85rem;
  margin: 0 0 6px 0;
}
.hero p { color: var(--muted); margin: 0; max-width: 720px; }

.pill-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 4px; }
.pill {
  font-family: "IBM Plex Mono", monospace;
  font-size: 11px;
  letter-spacing: 0.04em;
  border: 1px solid var(--line);
  background: var(--bg-elev);
  color: var(--muted);
  border-radius: 999px;
  padding: 5px 10px;
}
.pill strong { color: var(--text); font-weight: 600; }
.pill.ok { border-color: rgba(52, 211, 153, 0.35); color: var(--safe); }
.pill.warn { border-color: rgba(251, 191, 36, 0.4); color: var(--caution); }
.pill.bad { border-color: rgba(251, 113, 133, 0.4); color: var(--high); }

.risk-banner {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  border: 1px solid var(--line);
  background: linear-gradient(180deg, var(--bg-elev), #0d1522);
  border-radius: 18px;
  padding: 18px 20px;
  box-shadow: var(--shadow);
  margin: 4px 0 16px;
}
.risk-led {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  margin-top: 8px;
  flex: 0 0 14px;
  box-shadow: 0 0 0 6px rgba(255,255,255,0.03);
}
.risk-kicker {
  font-family: "IBM Plex Mono", monospace;
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--muted);
}
.risk-state {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.15;
  margin: 4px 0 6px;
}
.risk-reason { color: var(--muted); font-size: 14.5px; }
.risk-SAFE .risk-led { background: var(--safe); }
.risk-SAFE .risk-state { color: var(--safe); }
.risk-CAUTION .risk-led { background: var(--caution); }
.risk-CAUTION .risk-state { color: var(--caution); }
.risk-HIGH {
  border-color: rgba(251, 113, 133, 0.45);
  animation: pulse 1.8s ease-in-out infinite;
}
.risk-HIGH .risk-led { background: var(--high); }
.risk-HIGH .risk-state { color: var(--high); }

@keyframes pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(251, 113, 133, 0.0); }
  50% { box-shadow: 0 0 0 8px rgba(251, 113, 133, 0.08); }
}

.metric-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 18px;
}
.metric-card {
  background: var(--bg-elev);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 14px 16px 12px;
}
.metric-label {
  font-family: "IBM Plex Mono", monospace;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}
.metric-value {
  font-size: 26px;
  font-weight: 700;
  margin-top: 6px;
}
.metric-value span { color: var(--muted); font-size: 14px; font-weight: 500; }

.panel {
  background: var(--bg-elev);
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 16px 18px;
  margin-bottom: 14px;
}
.panel h3 { margin: 0 0 8px 0; font-size: 16px; }

div[data-testid="stMetric"] {
  background: var(--bg-elev);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 10px 12px;
}

.stButton > button {
  border-radius: 12px;
  border: 1px solid var(--line);
  font-weight: 600;
}
.stButton > button[kind="primary"] {
  background: linear-gradient(180deg, #2dd4bf, #14b8a6);
  color: #06201c;
  border: 0;
}

[data-testid="stFileUploader"] { background: var(--bg-soft); border-radius: 12px; }

@media (max-width: 980px) {
  .metric-grid { grid-template-columns: 1fr 1fr; }
  .hero { display: block; }
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
