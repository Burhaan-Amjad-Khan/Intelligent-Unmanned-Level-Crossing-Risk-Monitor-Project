"""Application styling: a compact, technical dashboard theme."""

import streamlit as st

CSS = """
<style>
:root{
  --bg:#0a0f15; --panel:#111a23; --panel-2:#16212c; --line:#233140;
  --text:#e6eef6; --muted:#8ba0b4; --accent:#f2b544;
  --safe:#3ddc97; --caution:#f5c451; --high:#ff6078;
}
.stApp{
  background:radial-gradient(1100px 520px at 15% -8%, #14212e 0%, #0a0f15 45%) !important;
  color:var(--text);
  font-family:"Inter","Segoe UI",system-ui,-apple-system,sans-serif;
}
[data-testid="stHeader"]{background:transparent;height:0;}
#MainMenu, footer, [data-testid="stDecoration"]{visibility:hidden;}
.block-container{padding-top:1.5rem;padding-bottom:2rem;max-width:1500px;}
[data-testid="stSidebar"]{background:#0c141c;border-right:1px solid var(--line);}
[data-testid="stSidebar"] .block-container{padding-top:1.2rem;}
h1,h2,h3,h4{color:var(--text) !important;letter-spacing:-.015em;}
a{color:var(--accent);}
[data-testid="stAlert"]{border-radius:12px;}
[data-testid="stAlert"] p{color:var(--text) !important;}
[data-testid="stAlert"] a{color:var(--accent) !important;}
.eyebrow{
  font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:10.5px;
  letter-spacing:.18em;text-transform:uppercase;color:var(--accent);
}
.page-head h1{font-size:1.75rem;margin:.35rem 0 .4rem;font-weight:650;}
.page-head p{color:var(--muted);margin:0;max-width:78ch;font-size:.94rem;line-height:1.55;}
.pill-row{display:flex;flex-wrap:wrap;gap:6px;margin:.9rem 0 .3rem;}
.pill{
  font-family:ui-monospace,Menlo,monospace;font-size:11px;border:1px solid var(--line);
  background:var(--panel);border-radius:999px;padding:4px 10px;color:var(--muted);
}
.pill.ok{color:var(--safe);border-color:rgba(61,220,151,.35);}
.pill.warn{color:var(--caution);border-color:rgba(245,196,81,.4);}
.pill.bad{color:var(--high);border-color:rgba(255,96,120,.42);}
.brand{
  border:1px solid var(--line);border-radius:14px;padding:14px;margin-bottom:14px;
  background:linear-gradient(180deg,#13202b,#0f1822);
}
.brand-title{font-weight:650;font-size:15px;margin-top:5px;line-height:1.25;}
.brand-sub{color:var(--muted);font-size:11.5px;margin-top:6px;line-height:1.45;}
.side-label{
  font-family:ui-monospace,Menlo,monospace;font-size:10.5px;letter-spacing:.16em;
  text-transform:uppercase;color:var(--muted);margin:.55rem 0 .3rem;
}
.risk-card{
  background:linear-gradient(180deg,#131d27,#101821);border:1px solid var(--line);
  border-radius:16px;padding:16px 16px 12px;
}
.risk-card .risk-top{display:flex;align-items:center;gap:9px;}
.risk-card .risk-dot{width:10px;height:10px;border-radius:50%;background:var(--muted);}
.risk-card .risk-label{font-weight:650;font-size:15px;letter-spacing:.02em;}
.risk-card .risk-score{margin-left:auto;font-family:ui-monospace,Menlo,monospace;font-size:22px;font-weight:600;}
.risk-card .risk-score small{font-size:11px;color:var(--muted);font-weight:400;}
.risk-card .risk-bar{height:6px;border-radius:99px;background:#1c2836;margin:11px 0 10px;overflow:hidden;}
.risk-card .risk-bar span{display:block;height:100%;border-radius:99px;background:var(--muted);transition:width .3s ease;}
.risk-card p.risk-reason{color:var(--muted);font-size:12.8px;margin:0 0 8px;line-height:1.55;}
.risk-card ul.risk-factors{margin:0;padding-left:16px;color:var(--muted);font-size:12.3px;line-height:1.6;}
.risk-card.safe .risk-dot,.risk-card.safe .risk-bar span{background:var(--safe);}
.risk-card.safe .risk-label,.risk-card.safe .risk-score{color:var(--safe);}
.risk-card.caution .risk-dot,.risk-card.caution .risk-bar span{background:var(--caution);}
.risk-card.caution .risk-label,.risk-card.caution .risk-score{color:var(--caution);}
.risk-card.high{border-color:rgba(255,96,120,.5);}
.risk-card.high .risk-dot,.risk-card.high .risk-bar span{background:var(--high);}
.risk-card.high .risk-label,.risk-card.high .risk-score{color:var(--high);animation:alertPulse 1.6s ease-in-out infinite;}
@keyframes alertPulse{0%,100%{opacity:1}50%{opacity:.55}}
.empty-stage{
  border:1px dashed #2a3a4a;border-radius:16px;padding:44px 22px;text-align:center;
  color:var(--muted);background:linear-gradient(180deg,#0e1620,#0b1219);font-size:13.5px;
  line-height:1.6;
}
.empty-stage strong{display:block;color:var(--text);font-size:15px;margin-bottom:7px;font-weight:600;}
.provenance{
  font-size:11.5px;color:var(--muted);border:1px solid var(--line);border-radius:10px;
  padding:8px 10px;background:var(--panel);line-height:1.7;margin-top:8px;
}
.provenance b{color:var(--accent);font-weight:600;}
[data-testid="stMetric"]{background:var(--panel);border:1px solid var(--line);border-radius:13px;padding:10px 12px;}
[data-testid="stMetricLabel"] p{font-size:11.5px;color:var(--muted);}
[data-testid="stMetricValue"]{font-size:22px;}
.stButton > button{border-radius:10px;border:1px solid var(--line);font-weight:600;}
.stButton > button[kind="primary"]{background:linear-gradient(180deg,#f5c451,#e2a733);color:#241a05;border:0;}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:12px;}
[data-testid="stFileUploader"]{background:var(--panel);border-radius:12px;padding:6px;}
code{font-size:.85em;}
hr{border-color:var(--line);}
.small-note{font-size:11.5px;color:var(--muted);line-height:1.6;}
@media (max-width:900px){.page-head h1{font-size:1.4rem;}}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
