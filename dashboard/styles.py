"""Application styling: ISRO-style mission-operations console for the crossing monitor.

Deep-space navy backdrop with a faint blueprint grid, saffron mission accents,
cyan telemetry, glass panels and monospace instrument labels.
"""

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Rajdhani:wght@500;600;700&display=swap');

:root{
  --bg:#060a11; --surface:#0c1320; --surface-2:#101927; --surface-3:#16202f;
  --line:#1d2a3c; --line-soft:rgba(148,190,240,0.07);
  --text:#e9f1fa; --muted:#93a5bc; --faint:#5f7290;
  --accent:#ff9e4a; --accent-soft:rgba(255,158,74,0.11);
  --cyan:#43d7ee; --cyan-soft:rgba(67,215,238,0.10);
  --safe:#3fdba0; --caution:#ffb64d; --high:#ff5470; --info:#55a9f5;
  --sans:"Inter",-apple-system,"Segoe UI",Roboto,Helvetica,sans-serif;
  --mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
  --disp:"Rajdhani","Inter",sans-serif;
  --radius:14px;
}

.stApp{
  background:
    radial-gradient(1100px 480px at 78% -140px, rgba(255,158,74,0.055) 0%, rgba(255,158,74,0) 62%),
    radial-gradient(900px 420px at 8% -120px, rgba(67,215,238,0.05) 0%, rgba(67,215,238,0) 60%),
    repeating-linear-gradient(0deg, rgba(120,170,220,0.028) 0 1px, transparent 1px 44px),
    repeating-linear-gradient(90deg, rgba(120,170,220,0.028) 0 1px, transparent 1px 44px),
    var(--bg) !important;
  color:var(--text);font-family:var(--sans);
}
[data-testid="stHeader"]{background:transparent;height:0;}
#MainMenu,footer,[data-testid="stDecoration"]{visibility:hidden;}
[data-testid="stMainBlockContainer"],.block-container{
  padding-top:1.35rem;padding-bottom:2.4rem;max-width:1520px;
}
h1,h2,h3,h4,h5{color:var(--text) !important;font-family:var(--disp);
  letter-spacing:.012em;font-weight:600;}
p,li{color:var(--text);}
a{color:var(--cyan);}
::selection{background:rgba(255,158,74,.28);}
::-webkit-scrollbar{width:9px;height:9px;}
::-webkit-scrollbar-thumb{background:#1e2c3f;border-radius:8px;}
::-webkit-scrollbar-thumb:hover{background:#2a3c55;}
::-webkit-scrollbar-track{background:transparent;}

/* ------------------------------------------------------------ mission bar */
.missionbar{
  display:flex;align-items:center;justify-content:space-between;gap:18px;
  padding:11px 16px;border:1px solid var(--line);border-radius:var(--radius);
  background:linear-gradient(180deg,rgba(22,32,47,.92),rgba(12,19,31,.94));
  box-shadow:0 10px 30px rgba(3,6,12,.5), inset 0 1px 0 rgba(255,255,255,.04);
  margin-bottom:18px;position:relative;overflow:hidden;
}
.missionbar::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(255,158,74,.55),rgba(67,215,238,.4),transparent);}
.mb-left{display:flex;align-items:center;gap:13px;min-width:0;}
.mb-emblem{
  width:42px;height:42px;border-radius:11px;flex:0 0 42px;position:relative;
  background:linear-gradient(145deg,#ffb36b,#ff8a2a 55%,#e56f1d);
  display:grid;place-items:center;color:#241204;
  font:700 13px var(--mono);letter-spacing:.05em;
  box-shadow:0 0 0 1px rgba(255,158,74,.4),0 6px 18px rgba(255,138,42,.25);
}
.mb-emblem::before{content:"";position:absolute;inset:3px;border-radius:8px;
  border:1px solid rgba(36,18,4,.28);}
.mb-title{font:600 17px var(--disp);letter-spacing:.05em;text-transform:uppercase;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.mb-title em{font-style:normal;color:var(--accent);}
.mb-meta{font:9.5px var(--mono);color:var(--faint);letter-spacing:.16em;
  text-transform:uppercase;margin-top:2px;}
.mb-right{display:flex;align-items:center;gap:7px;flex-wrap:wrap;justify-content:flex-end;
  flex:0 1 auto;min-width:0;}

.clock{
  display:inline-flex;align-items:baseline;gap:10px;padding:6px 11px;border-radius:9px;
  border:1px solid rgba(67,215,238,.22);background:var(--cyan-soft);
  font-family:var(--mono);white-space:nowrap;
}
.clock .t{font-size:13px;font-weight:600;color:var(--cyan);letter-spacing:.03em;}
.clock .tz{font-size:8.5px;color:var(--faint);letter-spacing:.14em;}
.clock .sep{width:1px;height:14px;background:var(--line);align-self:center;}

.chip{
  display:inline-flex;align-items:center;gap:6px;font:500 10px var(--mono);
  letter-spacing:.05em;padding:4px 9px;border-radius:6px;border:1px solid var(--line);
  background:var(--surface-3);color:var(--muted);white-space:nowrap;text-transform:uppercase;
}
.chip i{width:5px;height:5px;border-radius:50%;background:var(--faint);flex:0 0 5px;}
.chip.ok{color:var(--safe);border-color:rgba(63,219,160,.3);background:rgba(63,219,160,.07);}
.chip.ok i{background:var(--safe);box-shadow:0 0 6px rgba(63,219,160,.8);}
.chip.warn{color:var(--caution);border-color:rgba(255,182,77,.32);background:rgba(255,182,77,.07);}
.chip.warn i{background:var(--caution);box-shadow:0 0 6px rgba(255,182,77,.8);}
.chip.bad{color:var(--high);border-color:rgba(255,84,112,.34);background:rgba(255,84,112,.08);}
.chip.bad i{background:var(--high);box-shadow:0 0 6px rgba(255,84,112,.8);}
.chip.info{color:var(--cyan);border-color:rgba(67,215,238,.3);background:rgba(67,215,238,.06);}
.chip.info i{background:var(--cyan);box-shadow:0 0 6px rgba(67,215,238,.8);}

/* ---------------------------------------------------------------- headings */
.page-intro{margin:0 0 15px;display:flex;align-items:flex-end;gap:16px;}
.page-intro .bar{width:4px;align-self:stretch;border-radius:3px;flex:0 0 4px;
  background:linear-gradient(180deg,var(--accent),rgba(255,158,74,0));}
.page-intro h1{font-size:1.6rem;font-weight:700;margin:0 0 4px;text-transform:uppercase;
  letter-spacing:.03em;}
.page-intro p{color:var(--muted);font-size:.88rem;margin:0;max-width:90ch;line-height:1.55;}
.section-label{
  display:flex;align-items:center;gap:9px;
  font:600 9.5px var(--mono);letter-spacing:.18em;text-transform:uppercase;color:var(--faint);
  margin:20px 0 9px;
}
.section-label::before{content:"";width:14px;height:1px;background:var(--accent);opacity:.7;}
.section-label::after{content:"";flex:1;height:1px;background:var(--line);}
.small-note{font-size:11.5px;color:var(--faint);line-height:1.6;}

/* --------------------------------------------------------------- telemetry */
.telemetry{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:9px;margin:0 0 14px;}
.telemetry .cell{
  background:linear-gradient(180deg,rgba(16,25,39,.85),rgba(12,19,31,.9));
  border:1px solid var(--line);border-radius:11px;padding:9px 12px;min-width:0;position:relative;
}
.telemetry .cell::before{content:"";position:absolute;top:0;left:10px;right:10px;height:1px;
  background:linear-gradient(90deg,transparent,rgba(67,215,238,.28),transparent);}
.telemetry .k{font:9px var(--mono);letter-spacing:.15em;text-transform:uppercase;color:var(--faint);}
.telemetry .v{font-size:12.5px;margin-top:5px;font-weight:550;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis;}

/* ------------------------------------------------------------------- risk */
.risk-panel{background:linear-gradient(180deg,rgba(16,25,39,.9),rgba(12,19,31,.94));
  border:1px solid var(--line);border-radius:var(--radius);
  padding:15px 16px;position:relative;overflow:hidden;}
.risk-panel::before{content:"";position:absolute;left:0;top:0;bottom:0;width:2px;background:var(--tone);}
.risk-panel.high{box-shadow:0 0 26px rgba(255,84,112,.14), inset 0 0 0 1px rgba(255,84,112,.2);}
.risk-head{display:flex;align-items:center;gap:15px;}
.gauge{
  width:94px;height:94px;border-radius:50%;flex:0 0 94px;display:grid;place-items:center;
  background:
    radial-gradient(circle at 50% 50%, transparent 58%, rgba(255,255,255,.05) 59% 61%, transparent 62%),
    conic-gradient(var(--tone) calc(var(--pct) * 1%), #16202e 0);
  position:relative;box-shadow:inset 0 0 0 1px rgba(255,255,255,.05), 0 6px 20px rgba(3,6,12,.45);
}
.gauge::after{content:"";position:absolute;inset:9px;border-radius:50%;background:var(--surface);
  z-index:0;border:1px solid var(--line-soft);}
.gauge b{position:relative;z-index:1;font:600 24px var(--mono);color:var(--tone);letter-spacing:-.02em;}
.gauge b small{font-size:9.5px;color:var(--faint);font-weight:400;margin-left:1px;}
.risk-state{font:700 16px var(--disp);color:var(--tone);letter-spacing:.09em;text-transform:uppercase;}
.risk-time{font:10px var(--mono);color:var(--faint);margin-top:5px;letter-spacing:.06em;}
.risk-panel.high .risk-state{animation:alertPulse 1.9s ease-in-out infinite;}
@keyframes alertPulse{0%,100%{opacity:1}50%{opacity:.55}}

.risk-scale{margin:13px 0 0;height:5px;border-radius:4px;position:relative;
  background:linear-gradient(90deg,var(--safe) 0%,var(--safe) 24%,var(--caution) 25%,
  var(--caution) 74%,var(--high) 75%,var(--high) 100%);opacity:.92;}
.risk-scale .marker{position:absolute;top:-4.5px;width:3px;height:14px;border-radius:2px;
  background:#fff;box-shadow:0 0 0 1px rgba(0,0,0,.4),0 0 8px var(--tone);
  left:calc(var(--pct) * 1%);transform:translateX(-50%);}
.risk-scale-labels{display:flex;justify-content:space-between;margin-top:5px;
  font:8.5px var(--mono);letter-spacing:.12em;color:var(--faint);text-transform:uppercase;}
.risk-factors{list-style:none;margin:13px 0 0;padding:0;display:grid;gap:6px;}
.risk-factors li{font-size:12px;color:var(--muted);line-height:1.5;padding-left:15px;position:relative;}
.risk-factors li::before{content:"";position:absolute;left:0;top:6px;width:5px;height:5px;
  border-radius:50%;background:var(--tone);box-shadow:0 0 5px var(--tone);}

/* -------------------------------------------------------------------- kpi */
.kpis{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:10px;}
.kpi{background:linear-gradient(180deg,rgba(16,25,39,.85),rgba(12,19,31,.9));
  border:1px solid var(--line);border-radius:11px;padding:10px 12px;position:relative;overflow:hidden;}
.kpi::after{content:"";position:absolute;right:-14px;top:-14px;width:34px;height:34px;
  border-radius:50%;background:radial-gradient(circle,rgba(67,215,238,.13),transparent 70%);}
.kpi span{display:block;font:9px var(--mono);letter-spacing:.14em;text-transform:uppercase;
  color:var(--faint);}
.kpi strong{display:block;font:600 21px var(--disp);font-weight:700;margin-top:3px;
  letter-spacing:.02em;}
.kpi em{display:block;font:10.5px var(--sans);color:var(--faint);font-style:normal;margin-top:1px;}

/* ---------------------------------------------------------------- objects */
.obj-list{margin-top:2px;}
.obj-row{
  display:grid;grid-template-columns:34px 1fr 44px 42px 44px 46px;gap:6px;align-items:center;
  padding:6px 0;border-bottom:1px solid var(--line-soft);font-size:11.5px;color:var(--muted);
}
.obj-row.head{
  font:9px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--faint);
  border-bottom-color:var(--line);padding-bottom:5px;
}
.obj-row.inside{color:var(--text);}
.obj-id{font-family:var(--mono);color:var(--faint);font-size:10.5px;}
.obj-row.inside .obj-id{color:var(--high);}
.obj-eta{font-family:var(--mono);font-size:10.5px;color:var(--accent);}
.tag{font:9px var(--mono);letter-spacing:.05em;padding:2px 0;border-radius:4px;text-align:center;
  text-transform:uppercase;border:1px solid transparent;}
.tag.in{background:rgba(255,84,112,.12);color:var(--high);border-color:rgba(255,84,112,.3);}
.tag.out{background:rgba(63,219,160,.08);color:var(--safe);border-color:rgba(63,219,160,.22);}
.tag.etatag{background:rgba(255,158,74,.1);color:var(--accent);border-color:rgba(255,158,74,.28);}
.empty-note{
  border:1px dashed var(--line);border-radius:11px;padding:16px 12px;text-align:center;
  color:var(--faint);font-size:11.5px;line-height:1.6;margin-top:8px;
}

/* -------------------------------------------------------------- provenance */
.provenance{
  margin-top:10px;border:1px solid var(--line);border-radius:11px;background:var(--surface-2);
  padding:9px 12px;font-size:11px;color:var(--muted);line-height:1.75;
}
.provenance b{display:block;font:9px var(--mono);letter-spacing:.15em;text-transform:uppercase;
  color:var(--faint);margin-bottom:4px;font-weight:500;}
.provenance span{color:var(--cyan);}

/* ----------------------------------------------------------------- stage */
.stage-wrap{position:relative;}
.stage-frame{display:block;width:100%;height:auto;border-radius:var(--radius);
  border:1px solid #223145;background:#070c13;box-shadow:0 14px 40px rgba(3,6,12,.5);}
.hud{position:absolute;font:10px var(--mono);letter-spacing:.07em;color:#cfe0f2;
  text-transform:uppercase;pointer-events:none;}
.hud.tl{top:10px;left:12px;display:flex;align-items:center;gap:7px;}
.hud.tr{top:10px;right:12px;display:flex;gap:6px;}
.hud.bl{bottom:10px;left:12px;}
.hud.br{bottom:10px;right:12px;}
.hud-pill{background:rgba(6,10,17,.72);border:1px solid rgba(148,190,240,.16);
  border-radius:6px;padding:3px 8px;backdrop-filter:blur(3px);}
.hud-pill.red{border-color:rgba(255,84,112,.4);color:#ffb3c0;}
.rec-dot{width:7px;height:7px;border-radius:50%;background:var(--high);
  box-shadow:0 0 0 3px rgba(255,84,112,.18);animation:recPulse 1.6s ease-in-out infinite;}
.rec-dot.idle{background:var(--faint);box-shadow:none;animation:none;}
@keyframes recPulse{0%,100%{opacity:1}50%{opacity:.35}}
.stage-note{font:10.5px var(--mono);color:var(--faint);margin-top:7px;letter-spacing:.03em;}
.empty-stage{
  border:1px dashed #27394f;border-radius:var(--radius);padding:56px 22px;text-align:center;
  background:radial-gradient(640px 210px at 50% 0%, #101a26 0%, #0a111b 72%);
}
.empty-stage strong{display:block;color:var(--text);font:600 15px var(--disp);
  text-transform:uppercase;letter-spacing:.05em;margin-bottom:8px;}
.empty-stage span{display:block;color:var(--faint);font-size:12px;line-height:1.65;max-width:48ch;
  margin:0 auto;}
.live-line{display:flex;align-items:center;gap:8px;font:10.5px var(--mono);color:var(--faint);
  letter-spacing:.05em;margin-top:8px;text-transform:uppercase;}
.live-dot{width:6px;height:6px;border-radius:50%;background:var(--high);box-shadow:0 0 0 3px rgba(255,84,112,.15);}
.live-dot.idle{background:var(--faint);box-shadow:none;}

/* ---------------------------------------------------------------- sidebar */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#080d16,#060a11);
  border-right:1px solid var(--line);}
[data-testid="stSidebarUserContent"]{padding-top:1.2rem;}
.side-brand{display:flex;align-items:center;gap:10px;margin:0 0 6px;padding:4px 2px 10px;
  border-bottom:1px solid var(--line);}
.side-brand .mark{width:32px;height:32px;border-radius:9px;flex:0 0 32px;
  background:linear-gradient(145deg,#ffb36b,#ff8a2a 55%,#e56f1d);color:#241204;
  display:grid;place-items:center;font:700 11px var(--mono);
  box-shadow:0 0 0 1px rgba(255,158,74,.4),0 4px 14px rgba(255,138,42,.22);}
.side-brand .name{font:600 13px var(--disp);letter-spacing:.06em;text-transform:uppercase;}
.side-brand .meta{font:8.5px var(--mono);color:var(--faint);letter-spacing:.14em;
  text-transform:uppercase;margin-top:2px;}
.side-label{display:flex;align-items:center;gap:8px;font:9px var(--mono);letter-spacing:.17em;
  text-transform:uppercase;color:var(--faint);margin:16px 0 6px;}
.side-label::before{content:"";width:10px;height:1px;background:var(--accent);opacity:.65;}

[data-testid="stSidebar"] [data-testid="stRadioGroup"]{gap:1px;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{
  padding:8px 10px;border-radius:9px;border:1px solid transparent;margin:0;
  transition:background .12s,border-color .12s;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child{display:none;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p{font-size:12.5px;color:var(--muted);
  letter-spacing:.02em;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:rgba(148,190,240,.05);}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]{
  background:var(--accent-soft);border-color:rgba(255,158,74,.26);}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p{
  color:var(--text);font-weight:600;}

/* ---------------------------------------------------------------- widgets */
.stButton > button{
  border-radius:9px;border:1px solid var(--line);background:var(--surface-2);color:var(--text);
  font-family:var(--sans);font-weight:600;font-size:12.5px;padding:.44rem .95rem;
  letter-spacing:.02em;
  transition:background .12s,border-color .12s,box-shadow .12s;
}
.stButton > button:hover{border-color:#31465f;background:var(--surface-3);color:var(--text);}
.stButton > button[kind="primary"]{
  background:linear-gradient(145deg,#ffb36b,#ff8a2a);color:#241204;border-color:transparent;
  box-shadow:0 4px 16px rgba(255,138,42,.25);}
.stButton > button[kind="primary"]:hover{background:linear-gradient(145deg,#ffc287,#ff9b44);
  color:#241204;}
.stButton > button:disabled{opacity:.42;}

[data-testid="stSelectbox"] div[data-baseweb="select"] > div{
  background:var(--surface-2);border-color:var(--line);border-radius:9px;min-height:34px;}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{
  background:var(--surface-2);color:var(--text);border-color:var(--line);border-radius:9px;
  font-family:var(--mono);font-size:11.5px;}
[data-testid="stFileUploader"]{background:var(--surface);border-radius:11px;padding:4px;}
[data-testid="stFileUploaderDropzone"]{background:transparent;border:1px dashed var(--line);}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:11px;overflow:hidden;}

[data-testid="stAlert"]{border-radius:11px;border:1px solid var(--line);}
[data-testid="stAlert"] p{color:var(--text) !important;}
[data-testid="stAlert"] a{color:var(--cyan) !important;}

[data-testid="stExpander"]{border:1px solid var(--line);border-radius:11px;background:var(--surface);}
[data-testid="stExpander"] summary{font-size:12px;color:var(--muted);}

[data-testid="stMetric"]{background:var(--surface);border:1px solid var(--line);border-radius:11px;
  padding:9px 12px;}
[data-testid="stMetricLabel"] p{font-size:10px;color:var(--faint);text-transform:uppercase;
  letter-spacing:.1em;}
[data-testid="stMetricValue"]{font-size:20px;}

.stSlider [data-baseweb="slider"] div[role="slider"]{background:var(--accent);}
.stCheckbox p,[data-testid="stToggle"] p{font-size:12px;}

hr{border-color:var(--line);margin:1rem 0;}
code{font-family:var(--mono);font-size:.85em;background:var(--surface-3);padding:1px 4px;
  border-radius:4px;}

/* ----------------------------------------------------------- dossier page */
.safety-strip{
  display:flex;gap:11px;align-items:flex-start;border:1px solid rgba(255,182,77,.34);
  background:rgba(255,182,77,.06);border-radius:11px;padding:11px 14px;margin:0 0 16px;
  font-size:12px;color:#ffd9a6;line-height:1.6;
}
.safety-strip::before{content:"⚠";font-size:14px;line-height:1.4;}
.dossier h4{font:600 13.5px var(--disp);text-transform:uppercase;letter-spacing:.08em;
  color:var(--accent);margin:18px 0 7px;}
.dossier p,.dossier li{color:var(--muted);font-size:12.8px;line-height:1.7;}
.dossier ol{padding-left:20px;}
.dossier table{width:100%;border-collapse:collapse;font-size:12px;margin:8px 0;}
.dossier th{font:9.5px var(--mono);letter-spacing:.13em;text-transform:uppercase;color:var(--faint);
  text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);font-weight:500;}
.dossier td{padding:7px 10px;border-bottom:1px solid var(--line-soft);color:var(--muted);}
.dossier tr:last-child td{border-bottom:0;}
.pipe{display:flex;flex-wrap:wrap;gap:8px;align-items:stretch;margin:10px 0 4px;}
.pipe .node{
  flex:1 1 130px;min-width:118px;border:1px solid var(--line);border-radius:10px;
  background:linear-gradient(180deg,rgba(16,25,39,.9),rgba(12,19,31,.92));
  padding:9px 10px;position:relative;
}
.pipe .node::after{
  content:"▸";position:absolute;right:-11px;top:50%;transform:translateY(-50%);
  color:var(--accent);font-size:11px;z-index:1;
}
.pipe .node:last-child::after{content:"";}
.pipe .node b{display:block;font:600 10.5px var(--mono);letter-spacing:.08em;color:var(--cyan);
  text-transform:uppercase;}
.pipe .node i{display:block;font:10.5px var(--sans);font-style:normal;color:var(--faint);
  margin-top:3px;line-height:1.45;}
.spec-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;margin:10px 0 4px;}
.spec{border:1px solid var(--line);border-radius:11px;background:var(--surface);
  padding:10px 12px;}
.spec b{display:block;font:9px var(--mono);letter-spacing:.15em;text-transform:uppercase;
  color:var(--faint);margin-bottom:4px;font-weight:500;}
.spec span{font-size:12.5px;color:var(--text);}

.css-table{width:100%;border-collapse:collapse;font-size:11.5px;}
.css-table th{font:9px var(--mono);letter-spacing:.13em;text-transform:uppercase;color:var(--faint);
  text-align:left;padding:0 8px 6px;border-bottom:1px solid var(--line);font-weight:400;}
.css-table td{padding:7px 8px;border-bottom:1px solid var(--line-soft);color:var(--muted);}
.css-table tr:last-child td{border-bottom:0;}

@media (max-width:1100px){
  .telemetry{grid-template-columns:repeat(3,1fr);}
  .spec-grid{grid-template-columns:1fr 1fr;}
}
/* ------------------------------------------------------- 3D twin legend */
.twin-legend{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;
  margin:2px 2px 10px;padding:8px 12px;border:1px solid var(--line);border-radius:11px;
  background:rgba(16,25,39,.72);}
.tl-item{display:inline-flex;align-items:center;gap:7px;font:10.5px var(--mono);
  letter-spacing:.04em;color:var(--muted);}
.tl-item i{width:9px;height:9px;border-radius:3px;display:inline-block;
  box-shadow:0 0 7px currentColor;}

@media (max-width:900px){
  .telemetry{grid-template-columns:1fr 1fr;}
  .page-intro h1{font-size:1.35rem;}
  .missionbar{flex-direction:column;align-items:flex-start;}
  .mb-right{justify-content:flex-start;}
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
