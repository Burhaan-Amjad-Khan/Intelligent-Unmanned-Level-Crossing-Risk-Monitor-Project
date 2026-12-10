"""Application styling: an operations-console look for the crossing monitor."""

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;650;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root{
  --bg:#0a0e13; --surface:#111821; --surface-2:#151e28; --surface-3:#1a2430;
  --line:#22303f; --line-soft:rgba(255,255,255,0.055);
  --text:#e8eef6; --muted:#93a6ba; --faint:#64788d;
  --accent:#e8b33f; --accent-soft:rgba(232,179,63,0.10);
  --safe:#3ecf8e; --caution:#f2b544; --high:#f2556d; --info:#5aa2f0;
  --sans:"Inter",-apple-system,"Segoe UI",Roboto,Helvetica,sans-serif;
  --mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
  --radius:12px;
}

.stApp{background:var(--bg) !important;color:var(--text);font-family:var(--sans);}
[data-testid="stHeader"]{background:transparent;height:0;}
#MainMenu,footer,[data-testid="stDecoration"]{visibility:hidden;}
[data-testid="stMainBlockContainer"],.block-container{
  padding-top:1.6rem;padding-bottom:2.4rem;max-width:1500px;
}
h1,h2,h3,h4{color:var(--text) !important;font-family:var(--sans);letter-spacing:-.015em;}
p,li{color:var(--text);}
a{color:var(--accent);}

/* ---------------------------------------------------------------- top bar */
.topbar{
  display:flex;align-items:center;justify-content:space-between;gap:18px;
  padding:12px 16px;border:1px solid var(--line);border-radius:var(--radius);
  background:linear-gradient(180deg,var(--surface-2),var(--surface));
  margin-bottom:20px;
}
.tb-left{display:flex;align-items:center;gap:12px;min-width:0;}
.tb-mark{
  width:36px;height:36px;border-radius:9px;display:grid;place-items:center;flex:0 0 36px;
  background:var(--accent);color:#20180a;font:700 12px var(--mono);letter-spacing:.04em;
}
.tb-name{font-size:13.5px;font-weight:600;letter-spacing:-.01em;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis;}
.tb-meta{font:10px var(--mono);color:var(--faint);letter-spacing:.1em;text-transform:uppercase;
  margin-top:3px;}
.tb-right{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end;}

.chip{
  display:inline-flex;align-items:center;gap:6px;font:500 10.5px var(--mono);
  letter-spacing:.03em;padding:4px 8px;border-radius:6px;border:1px solid var(--line);
  background:var(--surface-3);color:var(--muted);white-space:nowrap;
}
.chip i{width:5px;height:5px;border-radius:50%;background:var(--faint);flex:0 0 5px;}
.chip.ok{color:var(--safe);border-color:rgba(62,207,142,.28);}
.chip.ok i{background:var(--safe);}
.chip.warn{color:var(--caution);border-color:rgba(242,181,68,.3);}
.chip.warn i{background:var(--caution);}
.chip.bad{color:var(--high);border-color:rgba(242,85,109,.32);}
.chip.bad i{background:var(--high);}
.chip.info{color:var(--info);border-color:rgba(90,162,240,.3);}
.chip.info i{background:var(--info);}

/* --------------------------------------------------------------- headings */
.page-intro{margin:0 0 16px;}
.page-intro h1{font-size:1.55rem;font-weight:650;margin:0 0 5px;}
.page-intro p{color:var(--muted);font-size:.88rem;margin:0;max-width:82ch;line-height:1.55;}
.section-label{
  font:10px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--faint);
  margin:18px 0 8px;
}
.small-note{font-size:11.5px;color:var(--faint);line-height:1.6;}

/* --------------------------------------------------------------- telemetry */
.telemetry{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:0 0 16px;}
.telemetry .cell{
  background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:9px 11px;
  min-width:0;
}
.telemetry .k{font:9.5px var(--mono);letter-spacing:.13em;text-transform:uppercase;color:var(--faint);}
.telemetry .v{font-size:12.5px;margin-top:5px;font-weight:550;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis;}

/* ------------------------------------------------------------------- risk */
.risk-panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);
  padding:15px;position:relative;overflow:hidden;}
.risk-panel::before{content:"";position:absolute;left:0;top:0;bottom:0;width:2px;background:var(--tone);}
.risk-head{display:flex;align-items:center;gap:15px;}
.gauge{
  width:92px;height:92px;border-radius:50%;flex:0 0 92px;display:grid;place-items:center;
  background:conic-gradient(var(--tone) calc(var(--pct) * 1%), #1b2531 0);position:relative;
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.05);
}
.gauge::after{content:"";position:absolute;inset:8px;border-radius:50%;background:var(--surface);
  z-index:0;border:1px solid var(--line-soft);}
.gauge b{position:relative;z-index:1;font:600 23px var(--mono);color:var(--tone);letter-spacing:-.02em;}
.gauge b small{font-size:9.5px;color:var(--faint);font-weight:400;margin-left:1px;}
.risk-state{font-size:14.5px;font-weight:650;color:var(--tone);letter-spacing:.01em;}
.risk-time{font:10px var(--mono);color:var(--faint);margin-top:5px;letter-spacing:.04em;}
.risk-factors{list-style:none;margin:14px 0 0;padding:0;display:grid;gap:6px;}
.risk-factors li{font-size:12px;color:var(--muted);line-height:1.5;padding-left:15px;position:relative;}
.risk-factors li::before{content:"";position:absolute;left:0;top:6px;width:5px;height:5px;
  border-radius:50%;background:var(--tone);}
.risk-panel.high{border-color:rgba(242,85,109,.42);}
.risk-panel.high .risk-state{animation:alertPulse 1.9s ease-in-out infinite;}
@keyframes alertPulse{0%,100%{opacity:1}50%{opacity:.6}}

/* -------------------------------------------------------------------- kpi */
.kpis{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:10px;}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:10px 11px;}
.kpi span{display:block;font:9.5px var(--mono);letter-spacing:.12em;text-transform:uppercase;
  color:var(--faint);}
.kpi strong{display:block;font-size:21px;font-weight:650;margin-top:4px;letter-spacing:-.02em;}
.kpi em{display:block;font:10.5px var(--sans);color:var(--faint);font-style:normal;margin-top:2px;}

/* ---------------------------------------------------------------- objects */
.obj-list{margin-top:2px;}
.obj-row{
  display:grid;grid-template-columns:34px 1fr 44px 42px 44px 46px;gap:6px;align-items:center;
  padding:6px 0;border-bottom:1px solid var(--line-soft);font-size:11.5px;color:var(--muted);
}
.obj-row.head{
  font:9px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--faint);
  border-bottom-color:var(--line);padding-bottom:5px;
}
.obj-row.inside{color:var(--text);}
.obj-id{font-family:var(--mono);color:var(--faint);font-size:10.5px;}
.obj-row.inside .obj-id{color:var(--high);}
.obj-eta{font-family:var(--mono);font-size:10.5px;color:#e8a13f;}
.tag{font:9px var(--mono);letter-spacing:.05em;padding:2px 0;border-radius:4px;text-align:center;
  text-transform:uppercase;border:1px solid transparent;}
.tag.in{background:rgba(242,85,109,.12);color:var(--high);border-color:rgba(242,85,109,.28);}
.tag.out{background:rgba(62,207,142,.08);color:var(--safe);border-color:rgba(62,207,142,.22);}
.empty-note{
  border:1px dashed var(--line);border-radius:10px;padding:16px 12px;text-align:center;
  color:var(--faint);font-size:11.5px;line-height:1.6;margin-top:8px;
}

/* -------------------------------------------------------------- provenance */
.provenance{
  margin-top:10px;border:1px solid var(--line);border-radius:10px;background:var(--surface-2);
  padding:9px 11px;font-size:11px;color:var(--muted);line-height:1.75;
}
.provenance b{display:block;font:9.5px var(--mono);letter-spacing:.13em;text-transform:uppercase;
  color:var(--faint);margin-bottom:4px;font-weight:500;}
.provenance span{color:var(--accent);}

/* ----------------------------------------------------------------- stage */
.stage-frame{display:block;width:100%;height:auto;border-radius:var(--radius);
  border:1px solid #24313d;background:#0a1017;}
.stage-note{font:10.5px var(--mono);color:var(--faint);margin-top:6px;letter-spacing:.02em;}
.empty-stage{
  border:1px dashed #2a3a4a;border-radius:var(--radius);padding:52px 22px;text-align:center;
  background:radial-gradient(600px 200px at 50% 0%, #131d27 0%, #0d141c 70%);
}
.empty-stage strong{display:block;color:var(--text);font-size:14px;font-weight:600;margin-bottom:7px;}
.empty-stage span{display:block;color:var(--faint);font-size:12px;line-height:1.65;max-width:46ch;
  margin:0 auto;}
.live-line{display:flex;align-items:center;gap:8px;font:10.5px var(--mono);color:var(--faint);
  letter-spacing:.04em;margin-top:8px;}
.live-dot{width:6px;height:6px;border-radius:50%;background:var(--high);box-shadow:0 0 0 3px rgba(242,85,109,.15);}
.live-dot.idle{background:var(--faint);box-shadow:none;}

/* ---------------------------------------------------------------- sidebar */
[data-testid="stSidebar"]{background:#0b1017;border-right:1px solid var(--line);}
[data-testid="stSidebarUserContent"]{padding-top:1.4rem;}
.side-brand{display:flex;align-items:center;gap:9px;margin:0 0 4px;}
.side-brand .mark{width:26px;height:26px;border-radius:7px;background:var(--accent);
  color:#20180a;display:grid;place-items:center;font:700 10px var(--mono);}
.side-brand .name{font-size:12.5px;font-weight:600;letter-spacing:-.01em;}
.side-brand .meta{font:9px var(--mono);color:var(--faint);letter-spacing:.1em;text-transform:uppercase;}
.side-label{font:9.5px var(--mono);letter-spacing:.15em;text-transform:uppercase;color:var(--faint);
  margin:14px 0 5px;}

[data-testid="stSidebar"] [data-testid="stRadioGroup"]{gap:1px;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{
  padding:7px 9px;border-radius:8px;border:1px solid transparent;margin:0;transition:background .12s;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child{display:none;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p{font-size:12.5px;color:var(--muted);}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:rgba(255,255,255,.03);}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]{
  background:var(--accent-soft);border-color:rgba(232,179,63,.22);
}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p{
  color:var(--text);font-weight:550;
}

/* ---------------------------------------------------------------- widgets */
.stButton > button{
  border-radius:8px;border:1px solid var(--line);background:var(--surface-2);color:var(--text);
  font-family:var(--sans);font-weight:550;font-size:12.5px;padding:.42rem .9rem;
  transition:background .12s,border-color .12s;
}
.stButton > button:hover{border-color:#33465a;background:var(--surface-3);color:var(--text);}
.stButton > button[kind="primary"]{background:var(--accent);color:#20180a;border-color:transparent;}
.stButton > button[kind="primary"]:hover{background:#f0c05b;color:#20180a;}
.stButton > button:disabled{opacity:.42;}

[data-testid="stSelectbox"] div[data-baseweb="select"] > div{
  background:var(--surface-2);border-color:var(--line);border-radius:8px;min-height:34px;
}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{
  background:var(--surface-2);color:var(--text);border-color:var(--line);border-radius:8px;
  font-family:var(--mono);font-size:11.5px;
}
[data-testid="stFileUploader"]{background:var(--surface);border-radius:10px;padding:4px;}
[data-testid="stFileUploaderDropzone"]{background:transparent;border:1px dashed var(--line);}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:10px;overflow:hidden;}

[data-testid="stAlert"]{border-radius:10px;border:1px solid var(--line);}
[data-testid="stAlert"] p{color:var(--text) !important;}
[data-testid="stAlert"] a{color:var(--accent) !important;}

[data-testid="stExpander"]{border:1px solid var(--line);border-radius:10px;background:var(--surface);}
[data-testid="stExpander"] summary{font-size:12px;color:var(--muted);}

[data-testid="stMetric"]{background:var(--surface);border:1px solid var(--line);border-radius:10px;
  padding:9px 11px;}
[data-testid="stMetricLabel"] p{font-size:10px;color:var(--faint);text-transform:uppercase;
  letter-spacing:.09em;}
[data-testid="stMetricValue"]{font-size:20px;}

.stSlider [data-baseweb="slider"] div[role="slider"]{background:var(--accent);}
.stCheckbox p,[data-testid="stToggle"] p{font-size:12px;}

hr{border-color:var(--line);margin:1rem 0;}
code{font-family:var(--mono);font-size:.85em;background:var(--surface-3);padding:1px 4px;
  border-radius:4px;}

.css-table{width:100%;border-collapse:collapse;font-size:11.5px;}
.css-table th{font:9px var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--faint);
  text-align:left;padding:0 8px 6px;border-bottom:1px solid var(--line);font-weight:400;}
.css-table td{padding:7px 8px;border-bottom:1px solid var(--line-soft);color:var(--muted);}
.css-table tr:last-child td{border-bottom:0;}

@media (max-width:900px){
  .telemetry{grid-template-columns:1fr 1fr;}
  .page-intro h1{font-size:1.35rem;}
  .topbar{flex-direction:column;align-items:flex-start;}
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
