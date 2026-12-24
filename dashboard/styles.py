"""Application styling: "Obsidian Ops" — a cinematic command-deck interface.

Deep obsidian environment with a volumetric aurora canopy, an animated horizon grid,
layered glass panels with neon edge-lighting and monospace instrument labels. Every
visual effect is transform/opacity based so the interface stays smooth even while
video analysis runs in the background.
"""

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Orbitron:wght@500;600;700;800&display=swap');

:root{
  --bg:#03060c; --surface:#0a1018; --surface-2:#0d141e; --surface-3:#131c2a;
  --line:#1c2838; --line-soft:rgba(140,190,240,0.06);
  --text:#eaf2fc; --muted:#8fa3bd; --faint:#5a6d88;
  --accent:#ffb35c; --accent-soft:rgba(255,179,92,0.10);
  --cyan:#3fd6ff; --cyan-soft:rgba(63,214,255,0.09);
  --safe:#34e0a1; --caution:#ffb64d; --high:#ff4d6f; --info:#57a8ff;
  --sans:"Inter",-apple-system,"Segoe UI",Roboto,Helvetica,sans-serif;
  --mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
  --disp:"Orbitron","Inter",sans-serif;
  --radius:16px;
  --depth-1:0 1px 0 rgba(255,255,255,.04) inset, 0 2px 8px rgba(1,3,7,.55);
  --depth-2:0 1px 0 rgba(255,255,255,.05) inset, 0 14px 34px rgba(1,3,7,.6), 0 3px 10px rgba(1,3,7,.45);
  --depth-3:0 1px 0 rgba(255,255,255,.06) inset, 0 30px 64px rgba(1,3,7,.66), 0 8px 22px rgba(1,3,7,.55);
}

/* ---------------------------------------------------------------- environment */
.stApp{
  background:
    radial-gradient(1200px 520px at 80% -160px, rgba(255,179,92,0.055) 0%, rgba(255,179,92,0) 62%),
    radial-gradient(1000px 460px at 6% -140px, rgba(63,214,255,0.05) 0%, rgba(63,214,255,0) 60%),
    radial-gradient(1600px 900px at 50% 118%, rgba(28,48,74,0.35) 0%, rgba(28,48,74,0) 60%),
    var(--bg) !important;
  color:var(--text);font-family:var(--sans);
}
/* Layer 1: volumetric aurora canopy — two slow counter-drifting glows. */
.stApp::before{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
  background:
    radial-gradient(720px 320px at 20% 106%, rgba(63,214,255,0.08) 0%, rgba(63,214,255,0) 70%),
    radial-gradient(820px 360px at 84% 110%, rgba(255,179,92,0.065) 0%, rgba(255,179,92,0) 70%),
    linear-gradient(180deg, rgba(3,6,12,0) 60%, rgba(8,14,24,.55) 100%);
  animation:auroraDrift 30s ease-in-out infinite alternate;
}
/* Layer 2: animated horizon grid — a perspective floor that slowly recedes. */
.stApp::after{
  content:"";position:fixed;left:-35%;right:-35%;bottom:-2vh;height:48vh;z-index:0;
  pointer-events:none;opacity:.55;transform:perspective(640px) rotateX(63deg);
  transform-origin:50% 100%;
  background:
    repeating-linear-gradient(0deg, rgba(90,150,210,0.09) 0 1px, transparent 1px 54px),
    repeating-linear-gradient(90deg, rgba(90,150,210,0.09) 0 1px, transparent 1px 54px);
  -webkit-mask-image:linear-gradient(180deg, transparent 0%, #000 80%);
  mask-image:linear-gradient(180deg, transparent 0%, #000 80%);
  animation:gridRecede 14s linear infinite;
}
@keyframes auroraDrift{
  0%{opacity:.8;transform:translate3d(0,0,0) scale(1);}
  100%{opacity:1;transform:translate3d(0,-12px,0) scale(1.05);}
}
@keyframes gridRecede{
  0%{background-position:0 0,0 0;}
  100%{background-position:0 54px,0 54px;}
}
@media (prefers-reduced-motion:reduce){
  .stApp::before,.stApp::after,.rec-dot,.risk-panel.high .risk-state{animation:none !important;}
}
#MainMenu,footer,[data-testid="stDecoration"]{visibility:hidden;}
[data-testid="stHeader"]{background:transparent;height:0;}
[data-testid="stMainBlockContainer"],.block-container{
  padding-top:1.35rem;padding-bottom:2.4rem;max-width:1520px;position:relative;z-index:1;
}
h1,h2,h3,h4,h5{color:var(--text) !important;font-family:var(--disp);
  letter-spacing:.03em;font-weight:600;}
p,li{color:var(--text);}
a{color:var(--cyan);}
::selection{background:rgba(255,179,92,.30);}
::-webkit-scrollbar{width:9px;height:9px;}
::-webkit-scrollbar-thumb{background:#1c2a3c;border-radius:8px;}
::-webkit-scrollbar-thumb:hover{background:#2a4058;}
::-webkit-scrollbar-track{background:transparent;}

/* ------------------------------------------------------------ mission bar */
.missionbar{
  display:flex;align-items:center;justify-content:space-between;gap:12px 18px;flex-wrap:wrap;
  padding:13px 18px;border:1px solid var(--line);border-radius:var(--radius);
  background:linear-gradient(180deg,rgba(20,30,46,.92),rgba(9,14,22,.96));
  box-shadow:var(--depth-2), 0 0 60px rgba(63,214,255,.05);
  margin-bottom:18px;position:relative;overflow:hidden;
  transform:translateZ(0);
  backdrop-filter:blur(10px);
}
.missionbar::before{content:"";position:absolute;left:0;right:0;top:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.16),transparent);}
.missionbar::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(255,179,92,.6),rgba(63,214,255,.45),transparent);}
.mb-left{display:flex;align-items:center;gap:13px;min-width:0;}
.mb-emblem{
  width:44px;height:44px;border-radius:12px;flex:0 0 44px;position:relative;
  background:conic-gradient(from 210deg,#1a2534,#0d141e 40%,#1c2c40 70%,#101a28);
  display:grid;place-items:center;color:var(--accent);
  font:700 13px var(--mono);letter-spacing:.05em;
  box-shadow:0 0 0 1px rgba(255,179,92,.35), 0 0 22px rgba(255,179,92,.18),
             0 8px 20px rgba(1,3,7,.6), inset 0 1px 0 rgba(255,255,255,.08);
}
.mb-emblem::before{content:"";position:absolute;inset:-3px;border-radius:14px;
  border:1px solid rgba(255,179,92,.18);}
.mb-title{font:600 16px var(--disp);letter-spacing:.09em;text-transform:uppercase;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
  text-shadow:0 0 24px rgba(63,214,255,.18);}
.mb-title em{font-style:normal;color:var(--accent);
  text-shadow:0 0 18px rgba(255,179,92,.4);}
.mb-meta{font:9px var(--mono);color:var(--faint);letter-spacing:.2em;
  text-transform:uppercase;margin-top:3px;}
.mb-right{display:flex;align-items:center;gap:7px;flex-wrap:wrap;justify-content:flex-end;
  flex:0 1 auto;min-width:0;margin-left:auto;}

.clock{
  display:inline-flex;align-items:baseline;gap:10px;padding:6px 12px;border-radius:10px;
  border:1px solid rgba(63,214,255,.25);
  background:linear-gradient(180deg,rgba(16,28,40,.9),rgba(9,16,26,.92));
  font-family:var(--mono);white-space:nowrap;box-shadow:var(--depth-1),
    0 0 18px rgba(63,214,255,.08) inset;
}
.clock .t{font-size:13.5px;font-weight:600;color:var(--cyan);letter-spacing:.04em;
  text-shadow:0 0 14px rgba(63,214,255,.5);}
.clock .tz{font-size:8.5px;color:var(--faint);letter-spacing:.16em;}
.clock .sep{width:1px;height:14px;background:var(--line);align-self:center;}

.chip{
  display:inline-flex;align-items:center;gap:6px;font:500 10px var(--mono);
  letter-spacing:.06em;padding:4px 10px;border-radius:999px;border:1px solid var(--line);
  background:linear-gradient(180deg,rgba(22,32,48,.85),rgba(12,19,30,.9));color:var(--muted);
  white-space:nowrap;text-transform:uppercase;box-shadow:0 2px 6px rgba(1,3,7,.45);
}
.chip i{width:5px;height:5px;border-radius:50%;background:var(--faint);flex:0 0 5px;}
.chip.ok{color:var(--safe);border-color:rgba(52,224,161,.32);background:rgba(52,224,161,.07);}
.chip.ok i{background:var(--safe);box-shadow:0 0 7px rgba(52,224,161,.9);}
.chip.warn{color:var(--caution);border-color:rgba(255,182,77,.34);background:rgba(255,182,77,.07);}
.chip.warn i{background:var(--caution);box-shadow:0 0 7px rgba(255,182,77,.9);}
.chip.bad{color:var(--high);border-color:rgba(255,77,111,.36);background:rgba(255,77,111,.08);}
.chip.bad i{background:var(--high);box-shadow:0 0 7px rgba(255,77,111,.9);}
.chip.info{color:var(--cyan);border-color:rgba(63,214,255,.32);background:rgba(63,214,255,.06);}
.chip.info i{background:var(--cyan);box-shadow:0 0 7px rgba(63,214,255,.9);}

/* ---------------------------------------------------------------- headings */
.page-intro{margin:0 0 16px;display:flex;align-items:flex-end;gap:16px;}
.page-intro .bar{width:4px;align-self:stretch;border-radius:3px;flex:0 0 4px;
  background:linear-gradient(180deg,#ffd9a8,var(--accent) 40%,rgba(255,179,92,0));
  box-shadow:0 0 16px rgba(255,179,92,.45), 0 2px 6px rgba(1,3,7,.55);}
.page-intro h1{font-size:1.55rem;font-weight:700;margin:0 0 4px;text-transform:uppercase;
  letter-spacing:.05em;
  text-shadow:0 0 30px rgba(63,214,255,.12), 0 10px 26px rgba(1,3,7,.6);}
.page-intro p{color:var(--muted);font-size:.88rem;margin:0;max-width:90ch;line-height:1.55;}
.section-label{
  display:flex;align-items:center;gap:9px;
  font:600 9.5px var(--mono);letter-spacing:.2em;text-transform:uppercase;color:var(--faint);
  margin:20px 0 9px;
}
.section-label::before{content:"";width:14px;height:1px;
  background:linear-gradient(90deg,var(--cyan),transparent);box-shadow:0 0 8px rgba(63,214,255,.5);}
.section-label::after{content:"";flex:1;height:1px;
  background:linear-gradient(90deg,var(--line),transparent);}
.small-note{font-size:11.5px;color:var(--faint);line-height:1.6;}

/* --------------------------------------------------------------- telemetry */
.telemetry{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:9px;margin:0 0 14px;}
.telemetry .cell{
  background:linear-gradient(180deg,rgba(17,26,40,.88),rgba(10,16,24,.92));
  border:1px solid var(--line);border-radius:12px;padding:10px 12px;min-width:0;position:relative;
  box-shadow:var(--depth-1);backdrop-filter:blur(8px);
  transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease;
}
.telemetry .cell::before{content:"";position:absolute;top:0;left:10px;right:10px;height:1px;
  background:linear-gradient(90deg,transparent,rgba(63,214,255,.35),transparent);}
.telemetry .cell:hover{transform:translateY(-2px);border-color:#2b4258;
  box-shadow:var(--depth-2);}
.telemetry .k{font:9px var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--faint);}
.telemetry .v{font-size:12.5px;margin-top:5px;font-weight:550;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis;}

/* ------------------------------------------------------------------- risk */
.risk-panel{background:linear-gradient(180deg,rgba(17,26,40,.92),rgba(10,16,24,.96));
  border:1px solid var(--line);border-radius:var(--radius);
  padding:15px 16px;position:relative;overflow:hidden;box-shadow:var(--depth-2);
  backdrop-filter:blur(10px);}
.risk-panel::before{content:"";position:absolute;left:0;top:0;bottom:0;width:2px;background:var(--tone);
  box-shadow:0 0 14px var(--tone);}
.risk-panel.high{box-shadow:0 0 34px rgba(255,77,111,.16), var(--depth-2),
  inset 0 0 0 1px rgba(255,77,111,.22);}
.risk-head{display:flex;align-items:center;gap:15px;}
.gauge{
  width:94px;height:94px;border-radius:50%;flex:0 0 94px;display:grid;place-items:center;
  background:
    radial-gradient(circle at 50% 50%, transparent 58%, rgba(255,255,255,.05) 59% 61%, transparent 62%),
    conic-gradient(var(--tone) calc(var(--pct) * 1%), #131c2a 0);
  position:relative;box-shadow:inset 0 0 0 1px rgba(255,255,255,.05), 0 10px 24px rgba(1,3,7,.55),
             0 0 30px color-mix(in srgb, var(--tone) 26%, transparent);
}
.gauge::after{content:"";position:absolute;inset:9px;border-radius:50%;background:var(--surface);
  z-index:0;border:1px solid var(--line-soft);
  box-shadow:inset 0 3px 10px rgba(1,3,7,.65);}
.gauge b{position:relative;z-index:1;font:600 24px var(--mono);color:var(--tone);letter-spacing:-.02em;
  text-shadow:0 0 16px color-mix(in srgb, var(--tone) 55%, transparent);}
.gauge b small{font-size:9.5px;color:var(--faint);font-weight:400;margin-left:1px;}
.risk-state{font:700 16px var(--disp);color:var(--tone);letter-spacing:.12em;text-transform:uppercase;
  text-shadow:0 0 18px color-mix(in srgb, var(--tone) 40%, transparent);}
.risk-time{font:10px var(--mono);color:var(--faint);margin-top:5px;letter-spacing:.06em;}
.risk-panel.high .risk-state{animation:alertPulse 1.9s ease-in-out infinite;}
@keyframes alertPulse{0%,100%{opacity:1}50%{opacity:.55}}

.risk-scale{margin:13px 0 0;height:5px;border-radius:4px;position:relative;
  background:linear-gradient(90deg,var(--safe) 0%,var(--safe) 24%,var(--caution) 25%,
  var(--caution) 74%,var(--high) 75%,var(--high) 100%);opacity:.92;
  box-shadow:inset 0 1px 2px rgba(1,3,7,.6), 0 0 14px rgba(63,214,255,.06);}
.risk-scale .marker{position:absolute;top:-4.5px;width:3px;height:14px;border-radius:2px;
  background:#fff;box-shadow:0 0 0 1px rgba(0,0,0,.4),0 0 10px var(--tone);
  left:calc(var(--pct) * 1%);transform:translateX(-50%);}
.risk-scale-labels{display:flex;justify-content:space-between;margin-top:5px;
  font:8.5px var(--mono);letter-spacing:.14em;color:var(--faint);text-transform:uppercase;}
.risk-factors{list-style:none;margin:13px 0 0;padding:0;display:grid;gap:6px;}
.risk-factors li{font-size:12px;color:var(--muted);line-height:1.5;padding-left:15px;position:relative;}
.risk-factors li::before{content:"";position:absolute;left:0;top:6px;width:5px;height:5px;
  border-radius:50%;background:var(--tone);box-shadow:0 0 6px var(--tone);}

/* -------------------------------------------------------------------- kpi */
.kpis{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin-top:10px;}
.kpi{background:linear-gradient(180deg,rgba(17,26,40,.88),rgba(10,16,24,.92));
  border:1px solid var(--line);border-radius:12px;padding:10px 12px;position:relative;
  overflow:hidden;box-shadow:var(--depth-1);backdrop-filter:blur(8px);
  transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease;}
.kpi:hover{transform:translateY(-2px);border-color:#2b4258;box-shadow:var(--depth-2);}
.kpi::after{content:"";position:absolute;right:-14px;top:-14px;width:36px;height:36px;
  border-radius:50%;background:radial-gradient(circle,rgba(63,214,255,.14),transparent 70%);}
.kpi span{display:block;font:9px var(--mono);letter-spacing:.16em;text-transform:uppercase;
  color:var(--faint);}
.kpi strong{display:block;font:600 21px var(--disp);font-weight:700;margin-top:3px;
  letter-spacing:.03em;text-shadow:0 0 18px rgba(63,214,255,.14), 0 2px 8px rgba(1,3,7,.65);}
.kpi em{display:block;font:10.5px var(--sans);color:var(--faint);font-style:normal;margin-top:1px;}

/* ---------------------------------------------------------------- objects */
.obj-list{margin-top:2px;}
.obj-row{
  display:grid;grid-template-columns:34px 1fr 44px 42px 44px 46px;gap:6px;align-items:center;
  padding:6px 0;border-bottom:1px solid var(--line-soft);font-size:11.5px;color:var(--muted);
}
.obj-row.head{
  font:9px var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--faint);
  border-bottom-color:var(--line);padding-bottom:5px;
}
.obj-row.inside{color:var(--text);}
.obj-id{font-family:var(--mono);color:var(--faint);font-size:10.5px;}
.obj-row.inside .obj-id{color:var(--high);}
.obj-eta{font-family:var(--mono);font-size:10.5px;color:var(--accent);}
.tag{font:9px var(--mono);letter-spacing:.05em;padding:2px 0;border-radius:4px;text-align:center;
  text-transform:uppercase;border:1px solid transparent;}
.tag.in{background:rgba(255,77,111,.13);color:var(--high);border-color:rgba(255,77,111,.32);}
.tag.out{background:rgba(52,224,161,.08);color:var(--safe);border-color:rgba(52,224,161,.24);}
.tag.etatag{background:rgba(255,179,92,.1);color:var(--accent);border-color:rgba(255,179,92,.3);}
.empty-note{
  border:1px dashed var(--line);border-radius:12px;padding:16px 12px;text-align:center;
  color:var(--faint);font-size:11.5px;line-height:1.6;margin-top:8px;
}

/* -------------------------------------------------------------- provenance */
.provenance{
  margin-top:10px;border:1px solid var(--line);border-radius:12px;
  background:linear-gradient(180deg,rgba(15,24,38,.85),rgba(10,16,24,.9));
  padding:9px 12px;font-size:11px;color:var(--muted);line-height:1.75;box-shadow:var(--depth-1);
}
.provenance b{display:block;font:9px var(--mono);letter-spacing:.16em;text-transform:uppercase;
  color:var(--faint);margin-bottom:4px;font-weight:500;}
.provenance span{color:var(--cyan);}

/* ----------------------------------------------------------------- stage */
/* Control-room display bezel: the video sits inside a layered monitor frame. */
.stage-wrap{position:relative;border-radius:calc(var(--radius) + 3px);
  transform:translateZ(0);}
.stage-wrap::before{content:"";position:absolute;inset:-1px;border-radius:inherit;z-index:0;
  background:linear-gradient(160deg,rgba(63,214,255,.28),rgba(28,40,56,.5) 30%,
             rgba(255,179,92,.18) 70%,rgba(28,40,56,.5));
  filter:blur(0.5px);}
.stage-frame{position:relative;z-index:1;display:block;width:100%;height:auto;
  border-radius:var(--radius);border:1px solid #1e3145;background:#05090f;
  box-shadow:0 1px 0 rgba(255,255,255,.06) inset, 0 34px 80px rgba(1,3,7,.75),
             0 12px 30px rgba(1,3,7,.6), 0 0 70px rgba(63,214,255,.08);}
.hud{position:absolute;z-index:2;font:10px var(--mono);letter-spacing:.07em;color:#cfe2f4;
  text-transform:uppercase;pointer-events:none;}
.hud.tl{top:10px;left:12px;display:flex;align-items:center;gap:7px;}
.hud.tr{top:10px;right:12px;display:flex;gap:6px;}
.hud.bl{bottom:10px;left:12px;}
.hud.br{bottom:10px;right:12px;}
.hud-pill{background:rgba(4,8,14,.74);border:1px solid rgba(140,190,240,.16);
  border-radius:7px;padding:3px 8px;backdrop-filter:blur(4px);
  box-shadow:0 3px 12px rgba(1,3,7,.55);}
.hud-pill.red{border-color:rgba(255,77,111,.42);color:#ffb9c6;}
.rec-dot{width:7px;height:7px;border-radius:50%;background:var(--high);
  box-shadow:0 0 0 3px rgba(255,77,111,.18), 0 0 10px rgba(255,77,111,.7);
  animation:recPulse 1.6s ease-in-out infinite;}
.rec-dot.idle{background:var(--faint);box-shadow:none;animation:none;}
@keyframes recPulse{0%,100%{opacity:1}50%{opacity:.35}}
.stage-note{font:10.5px var(--mono);color:var(--faint);margin-top:7px;letter-spacing:.03em;}
.empty-stage{
  border:1px dashed #253a50;border-radius:var(--radius);padding:56px 22px;text-align:center;
  background:radial-gradient(680px 220px at 50% 0%, #0e1926 0%, #080f18 72%);
  box-shadow:var(--depth-1);
}
.empty-stage strong{display:block;color:var(--text);font:600 15px var(--disp);
  text-transform:uppercase;letter-spacing:.06em;margin-bottom:8px;
  text-shadow:0 0 22px rgba(63,214,255,.12);}
.empty-stage span{display:block;color:var(--faint);font-size:12px;line-height:1.65;max-width:48ch;
  margin:0 auto;}
.live-line{display:flex;align-items:center;gap:8px;font:10.5px var(--mono);color:var(--faint);
  letter-spacing:.05em;margin-top:8px;text-transform:uppercase;}
.live-dot{width:6px;height:6px;border-radius:50%;background:var(--high);
  box-shadow:0 0 0 3px rgba(255,77,111,.15), 0 0 12px rgba(255,77,111,.7);}
.live-dot.idle{background:var(--faint);box-shadow:none;}

/* ---------------------------------------------------------------- sidebar */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#060b13,#03060c);
  border-right:1px solid var(--line);}
[data-testid="stSidebarUserContent"]{padding-top:1.2rem;}
.side-brand{display:flex;align-items:center;gap:10px;margin:0 0 6px;padding:4px 2px 10px;
  border-bottom:1px solid var(--line);}
.side-brand .mark{width:34px;height:34px;border-radius:10px;flex:0 0 34px;
  background:conic-gradient(from 210deg,#1a2534,#0d141e 40%,#1c2c40 70%,#101a28);
  color:var(--accent);display:grid;place-items:center;font:700 11px var(--mono);
  box-shadow:0 0 0 1px rgba(255,179,92,.35), 0 0 18px rgba(255,179,92,.15),
             inset 0 1px 0 rgba(255,255,255,.08);}
.side-brand .name{font:600 13px var(--disp);letter-spacing:.07em;text-transform:uppercase;}
.side-brand .meta{font:8.5px var(--mono);color:var(--faint);letter-spacing:.16em;
  text-transform:uppercase;margin-top:2px;}
.side-label{display:flex;align-items:center;gap:8px;font:9px var(--mono);letter-spacing:.19em;
  text-transform:uppercase;color:var(--faint);margin:16px 0 6px;}
.side-label::before{content:"";width:10px;height:1px;background:var(--accent);opacity:.7;
  box-shadow:0 0 8px rgba(255,179,92,.5);}

[data-testid="stSidebar"] [data-testid="stRadioGroup"]{gap:1px;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]{
  padding:8px 10px;border-radius:10px;border:1px solid transparent;margin:0;
  transition:background .12s,border-color .12s,box-shadow .12s;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child{display:none;}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p{font-size:12.5px;color:var(--muted);
  letter-spacing:.02em;}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:rgba(140,190,240,.05);}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]{
  background:var(--accent-soft);border-color:rgba(255,179,92,.28);
  box-shadow:0 3px 12px rgba(1,3,7,.45);}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p{
  color:var(--text);font-weight:600;}

/* ---------------------------------------------------------------- widgets */
.stButton > button{
  border-radius:10px;border:1px solid var(--line);
  background:linear-gradient(180deg,rgba(20,30,46,.95),rgba(12,19,30,.95));color:var(--text);
  font-family:var(--sans);font-weight:600;font-size:12.5px;padding:.44rem .95rem;
  letter-spacing:.02em;box-shadow:var(--depth-1);
  transition:transform .12s ease,box-shadow .12s ease,border-color .12s,background .12s;
}
.stButton > button:hover{border-color:#33495f;color:var(--text);
  transform:translateY(-1px);box-shadow:var(--depth-2);}
.stButton > button:active{transform:translateY(1px);box-shadow:var(--depth-1);}
.stButton > button[kind="primary"]{
  background:linear-gradient(150deg,#ffd9a8,#ffab55 55%,#f58a24);color:#201002;
  border-color:transparent;
  box-shadow:0 5px 20px rgba(255,153,51,.32), 0 2px 5px rgba(150,70,0,.5),
             inset 0 1px 0 rgba(255,255,255,.42);}
.stButton > button[kind="primary"]:hover{background:linear-gradient(150deg,#ffe3bd,#ffb56d 55%,#ff9c3f);
  color:#201002;transform:translateY(-1px);
  box-shadow:0 8px 26px rgba(255,153,51,.4), 0 3px 7px rgba(150,70,0,.5),
             inset 0 1px 0 rgba(255,255,255,.46);}
.stButton > button[kind="primary"]:active{transform:translateY(1px);}
.stButton > button:disabled{opacity:.42;}

[data-testid="stSelectbox"] div[data-baseweb="select"] > div{
  background:var(--surface-2);border-color:var(--line);border-radius:10px;min-height:34px;}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea{
  background:var(--surface-2);color:var(--text);border-color:var(--line);border-radius:10px;
  font-family:var(--mono);font-size:11.5px;}
[data-testid="stFileUploader"]{background:var(--surface);border-radius:12px;padding:4px;}
[data-testid="stFileUploaderDropzone"]{background:transparent;border:1px dashed var(--line);}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:12px;overflow:hidden;}

[data-testid="stAlert"]{border-radius:12px;border:1px solid var(--line);
  background:linear-gradient(180deg,rgba(20,30,46,.9),rgba(12,19,30,.92));
  box-shadow:var(--depth-1);}
[data-testid="stAlert"] p{color:var(--text) !important;}
[data-testid="stAlert"] a{color:var(--cyan) !important;}

[data-testid="stExpander"]{border:1px solid var(--line);border-radius:12px;
  background:linear-gradient(180deg,rgba(15,24,38,.85),rgba(10,16,24,.9));
  box-shadow:var(--depth-1);}
[data-testid="stExpander"] summary{font-size:12px;color:var(--muted);}

[data-testid="stMetric"]{background:linear-gradient(180deg,rgba(17,26,40,.88),rgba(10,16,24,.92));
  border:1px solid var(--line);border-radius:12px;padding:9px 12px;box-shadow:var(--depth-1);}
[data-testid="stMetricLabel"] p{font-size:10px;color:var(--faint);text-transform:uppercase;
  letter-spacing:.11em;}
[data-testid="stMetricValue"]{font-size:20px;}

.stSlider [data-baseweb="slider"] div[role="slider"]{background:var(--accent);
  box-shadow:0 0 12px rgba(255,179,92,.55);}
.stCheckbox p,[data-testid="stToggle"] p{font-size:12px;}

hr{border-color:var(--line);margin:1rem 0;}
code{font-family:var(--mono);font-size:.85em;background:var(--surface-3);padding:1px 4px;
  border-radius:4px;}

/* ----------------------------------------------------------- dossier page */
.safety-strip{
  display:flex;gap:11px;align-items:flex-start;border:1px solid rgba(255,182,77,.36);
  background:rgba(255,182,77,.06);border-radius:12px;padding:11px 14px;margin:0 0 16px;
  font-size:12px;color:#ffdcae;line-height:1.6;box-shadow:var(--depth-1);
}
.safety-strip::before{content:"⚠";font-size:14px;line-height:1.4;}
.dossier h4{font:600 13.5px var(--disp);text-transform:uppercase;letter-spacing:.1em;
  color:var(--accent);margin:18px 0 7px;}
.dossier p,.dossier li{color:var(--muted);font-size:12.8px;line-height:1.7;}
.dossier ol{padding-left:20px;}
.dossier table{width:100%;border-collapse:collapse;font-size:12px;margin:8px 0;}
.dossier th{font:9.5px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--faint);
  text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);font-weight:500;}
.dossier td{padding:7px 10px;border-bottom:1px solid var(--line-soft);color:var(--muted);}
.dossier tr:last-child td{border-bottom:0;}
.pipe{display:flex;flex-wrap:wrap;gap:8px;align-items:stretch;margin:10px 0 4px;}
.pipe .node{
  flex:1 1 130px;min-width:118px;border:1px solid var(--line);border-radius:11px;
  background:linear-gradient(180deg,rgba(17,26,40,.9),rgba(10,16,24,.93));
  padding:9px 10px;position:relative;box-shadow:var(--depth-1);
  transition:transform .16s ease,box-shadow .16s ease,border-color .16s;
}
.pipe .node:hover{transform:translateY(-2px);border-color:#2b4258;box-shadow:var(--depth-2);}
.pipe .node::after{
  content:"▸";position:absolute;right:-11px;top:50%;transform:translateY(-50%);
  color:var(--accent);font-size:11px;z-index:1;
}
.pipe .node:last-child::after{content:"";}
.pipe .node b{display:block;font:600 10.5px var(--mono);letter-spacing:.09em;color:var(--cyan);
  text-transform:uppercase;}
.pipe .node i{display:block;font:10.5px var(--sans);font-style:normal;color:var(--faint);
  margin-top:3px;line-height:1.45;}
.spec-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;margin:10px 0 4px;}
.spec{border:1px solid var(--line);border-radius:12px;
  background:linear-gradient(180deg,rgba(17,26,40,.88),rgba(10,16,24,.92));
  padding:10px 12px;box-shadow:var(--depth-1);
  transition:transform .16s ease,box-shadow .16s ease,border-color .16s;}
.spec:hover{transform:translateY(-2px);border-color:#2b4258;box-shadow:var(--depth-2);}
.spec b{display:block;font:9px var(--mono);letter-spacing:.16em;text-transform:uppercase;
  color:var(--faint);margin-bottom:4px;font-weight:500;}
.spec span{font-size:12.5px;color:var(--text);}

.css-table{width:100%;border-collapse:collapse;font-size:11.5px;}
.css-table th{font:9px var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--faint);
  text-align:left;padding:0 8px 6px;border-bottom:1px solid var(--line);font-weight:400;}
.css-table td{padding:7px 8px;border-bottom:1px solid var(--line-soft);color:var(--muted);}
.css-table tr:last-child td{border-bottom:0;}

/* ------------------------------------------------------- 3D twin legend */
.twin-legend{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;
  margin:2px 2px 10px;padding:8px 12px;border:1px solid var(--line);border-radius:12px;
  background:linear-gradient(180deg,rgba(17,26,40,.8),rgba(10,16,24,.86));
  box-shadow:var(--depth-1);}
.tl-item{display:inline-flex;align-items:center;gap:7px;font:10.5px var(--mono);
  letter-spacing:.04em;color:var(--muted);}
.tl-item i{width:9px;height:9px;border-radius:3px;display:inline-block;
  box-shadow:0 0 8px currentColor;}

@media (max-width:1100px){
  .telemetry{grid-template-columns:repeat(3,1fr);}
  .spec-grid{grid-template-columns:1fr 1fr;}
}
@media (max-width:900px){
  .telemetry{grid-template-columns:1fr 1fr;}
  .page-intro h1{font-size:1.3rem;}
  .missionbar{flex-direction:column;align-items:flex-start;}
  .mb-right{justify-content:flex-start;}
  .stApp::after{opacity:.3;}
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)