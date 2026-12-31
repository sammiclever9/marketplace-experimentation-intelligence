"""Render self-contained offline pages and a real chart of this simulation's output."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .experiment import ROOT

CSS = '''
:root{--ink:#163149;--muted:#486170;--blue:#13569b;--green:#006c61;--paper:#f7f7f1;--card:white;--line:#c5cfcf;--amber:#784b00;font-family:system-ui,sans-serif;color:var(--ink);background:var(--paper)}
*{box-sizing:border-box}body{margin:0;line-height:1.5}.wrap{width:min(1050px,calc(100% - 40px));margin:auto}
header{border-bottom:1px solid var(--line);padding:16px 0;background:var(--card)}header .wrap{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}nav{display:flex;gap:16px;flex-wrap:wrap}a{color:var(--blue);text-underline-offset:3px}nav a[aria-current]{font-weight:700;color:var(--ink)}
.tag{font-size:.73rem;font-weight:750;letter-spacing:.14em;text-transform:uppercase;color:var(--green);margin:0 0 8px}
.hero{padding:42px 0 24px}h1{max-width:810px;font-size:clamp(2.2rem,6vw,4.05rem);line-height:1.03;letter-spacing:-.05em;margin:8px 0 16px}
p{margin:.6em 0}.lead{font-size:1.13rem;max-width:800px;color:var(--muted)}.grid{display:grid;gap:16px;grid-template-columns:repeat(2,minmax(0,1fr))}.card,article{background:var(--card);padding:22px;border:1px solid var(--line);border-radius:14px}.metric{font-size:2.2rem;letter-spacing:-.06em;font-weight:720;line-height:1.2}
small,.muted{color:var(--muted)}.pill{display:inline-block;border:1px solid #caaa72;background:#fff0c9;color:var(--amber);border-radius:20px;padding:4px 12px;font-weight:700}
article{margin:18px 0}h2{margin:0 0 10px;letter-spacing:-.025em}h3{margin:10px 0}footer{margin-top:30px;padding:20px 0;border-top:1px solid var(--line);color:var(--muted)}
.filters{display:flex;gap:14px;flex-wrap:wrap}label{display:flex;flex-direction:column;gap:4px;color:var(--muted);font-size:.87rem}select{padding:9px;font:inherit;color:var(--ink);background:white;border:1px solid #8aa0aa;border-radius:7px}svg{display:block;width:100%;height:auto;max-width:860px} .button{display:inline-block;background:var(--ink);color:white;border-radius:8px;padding:10px 15px;margin:12px 0 0;text-decoration:none;font-weight:650}a:focus-visible,select:focus-visible{outline:3px solid #bb6200;outline-offset:3px}
table{border-collapse:collapse;width:100%;margin:14px 0}th,td{text-align:left;padding:9px 5px;border-bottom:1px solid var(--line)}.num{font-variant-numeric:tabular-nums}.callout{border-left:4px solid #c68735;padding-left:14px}
@media(max-width:620px){.grid{grid-template-columns:1fr}.wrap{width:calc(100% - 28px)}.hero{padding:24px 0 15px}header .wrap{align-items:flex-start}article,.card{padding:16px}.filters>label{flex:1 1 125px}.metric{font-size:1.9rem}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
'''
def page(title, current, body):
    def link(path, text):
        active=' aria-current="page"' if current==path else ""
        return f'<a href="{path}"{active}>{text}</a>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Synthetic marketplace switchback experiment and decision studio."><title>{title} | Switchback Lab</title><style>{CSS}</style></head><body><header><div class="wrap"><strong>Switchback Lab</strong><nav aria-label="Project">{link('index.html','Intelligence Hub')}{link('studio.html','Launch Studio')}{link('planner.html','Design Planner')}</nav></div></header><main class="wrap">{body}</main><footer><div class="wrap">Independent simulation · No employer or customer data · All effects are in percentage points (pp).</div></footer></body></html>'''

def chart_png(r):
    colors=["#00796e","#ad5a2c"]; fig,ax=plt.subplots(1,2,figsize=(10.6,4.4))
    fig.subplots_adjust(left=.09,right=.97,bottom=.20,top=.74,wspace=.38)
    fig.patch.set_facecolor("#f7f7f1")
    fig.suptitle("A conversion lift is not a rollout decision",x=.055,y=.98,ha="left",fontsize=19,fontweight="bold",color="#163149")
    fig.text(.055,.845,"SYNTHETIC MARKETPLACE   /   160 randomized zone-day pairs   /   matched 95% intervals",fontsize=9,color="#486170")
    for a,out,name,col in zip(ax,[r["primary"],r["guardrail"]],["Conversion","Late deliveries per arrival"],colors):
        a.set_title(name,fontsize=13,loc="left",color="#163149"); a.set_facecolor("#f7f7f1")
        a.axvline(0,color="#6b7d84",linewidth=1); a.set_ylim(-.5,.6)
        a.errorbar(out["estimate"],.05,xerr=[[out["estimate"]-out["lo"]],[out["hi"]-out["estimate"]]],fmt="o",capsize=7,elinewidth=3,markersize=9,color=col)
        a.text(out["estimate"],.25,f'{out["estimate"]:+.2f} pp',ha="center",fontweight="bold",color=col)
        a.set_xlim((-.25,3.55) if name=="Conversion" else (-.08,.73))
        a.set_yticks([]);a.set_xlabel("B minus A (percentage points)")
        for k in ["top","left","right"]:a.spines[k].set_visible(False)
        a.spines["bottom"].set_color("#82939b")
        if name!="Conversion":
            a.axvline(.35,color="#9b6616",linestyle="--",linewidth=1.3)
            a.text(.35,-.32,"+0.35 pp limit",ha="center",fontsize=9,color="#765012",bbox={"facecolor":"#f7f7f1","edgecolor":"none","pad":1})
    fig.savefig(ROOT/"assets/findings.png",dpi=145,facecolor=fig.get_facecolor());plt.close(fig)

def build(r):
    p,g=r["primary"],r["guardrail"]; cal=r["calibration"]; j=json.dumps(r,separators=(",",":"))
    hero=f'''<section class="hero"><p class="tag">Field notes 01 · Synthetic marketplace</p><h1>A lift in orders. A reason to wait.</h1><p class="lead">A new dispatch rule produced more orders in this simulated lunch rush. Would late deliveries make the trade-off too costly?</p></section>'''
    def card(label,val,subtitle):
        return f'<section class="card"><p class="tag">{label}</p><div class="metric">{val}</div><p>{subtitle}</p></section>'
    summary='<div class="grid">'+card("Primary outcome",f'{p["estimate"]:+.2f} pp',f'Conversion: 95% interval {p["lo"]:+.2f} to {p["hi"]:+.2f} pp.')+card("Service guardrail",f'{g["estimate"]:+.2f} pp',f'Late orders per arrival: 95% interval {g["lo"]:+.2f} to {g["hi"]:+.2f} pp.')+'</div>'
    narrative=f'''<article><span class="pill">{r["gate"]}</span><h2 style="margin-top:12px">A wider test has two gates.</h2><p>The conversion interval clears zero. But the upper service-risk bound, {g["hi"]:+.2f} pp, exceeds the illustrative +0.35 pp limit. This does not establish that the true cost exceeds the limit; the study cannot rule it out.</p><a class="button" href="studio.html">Explore the evidence →</a></article>
    <div class="grid"><section class="card"><p class="tag">Study design</p><h2>Flip a zone, not a person.</h2><p>Eight fictional zones each alternate two dispatch policies across 20 lunch periods. A coin determines the order within each zone-day. We drop the first 30 minutes of each shift to let queued work clear.</p></section><section class="card"><p class="tag">Teaching note</p><h2>More rows ≠ more coins.</h2><p>Of {r["arrivals"]:,} arrivals, {r["retained_arrivals"]:,} remain after washout, but there are only 160 random assignments. In 5,000 simulated null assignments the pooled test signaled a difference {100*cal[1]["rejection_at_zero"]:.1f}% of the time. The paired test did so {100*cal[0]["rejection_at_zero"]:.1f}% of the time.</p></section></div>'''
    planning = '<article><p class="tag">New in V1.1 / Plan a follow-up</p><h2>One promising result is not a design.</h2><p>Try a future conversion gain and a late-order cost. See how often the same simulated study proves both benefit and safety as the number of independent zone-days changes.</p><a class="button" href="planner.html">Open the design planner</a></article>'
    (ROOT/"web/index.html").write_text(page("Intelligence Hub","index.html",hero+summary+narrative+planning),encoding="utf-8")
    interactive='''<section class="hero"><p class="tag">Launch Studio · Synthetic data</p><h1>Put the decision under pressure.</h1><p class="lead">Change which zone-shifts count and inspect their uncertainty. The rollout gate uses only the prespecified all-zone, 30-minute analysis.</p></section>
    <article><h2>Effect explorer</h2><div class="filters"><label>Metric<select id="metric"><option value="orders">Order conversion</option><option value="late_orders">Late orders per arrival</option></select></label><label>Washout<select id="wash"><option value="0">0 minutes</option><option selected value="30">30 minutes</option><option value="60">60 minutes</option></select></label><label>Zone type<select id="group"><option>All</option><option>Balanced</option><option>Tight</option></select></label></div><section id="live" aria-live="polite"><h3 id="effect"></h3><div id="plot"></div><p id="note" class="callout"></p></section><noscript>Enable JavaScript to filter estimates, or open results/model_estimates.csv from the repository.</noscript></article>
    <article><p class="tag">Precision audit</p><h2>Same observed traffic. Different uncertainty.</h2><p>Primary conversion, 30-minute washout:</p><table><thead><tr><th scope="col">Method</th><th scope="col">B − A</th><th scope="col">95% interval</th></tr></thead><tbody id="audit"></tbody></table><p>The pooled benchmark weights by traffic and assumes independent arrivals. Neither its target nor its uncertainty matches the paired design.</p></article>'''
    script='''<script>
const report=REPORT;const q=id=>document.getElementById(id);const fmt=x=>(x<0?'−':'+')+Math.abs(x).toFixed(2);
function refresh(){const m=q('metric').value,w=+q('wash').value,g=q('group').value;const a=report.explorer.find(x=>x.metric===m&&x.wash===w&&x.group===g);const n=m==='orders'?'Conversion':'Late orders per arrival';q('effect').textContent=n+': '+fmt(a.estimate)+' pp (95% interval '+fmt(a.lo)+' to '+fmt(a.hi)+')';
const min=m==='orders'?-1:-.4,max=m==='orders'?5:1.2,X=v=>48+514*(v-min)/(max-min);
let ticks=m==='orders'?[-1,0,1,2,3,4,5]:[-.4,0,.4,.8,1.2];
let lines=ticks.map(v=>'<line x1="'+X(v)+'" x2="'+X(v)+'" y1="30" y2="88" stroke="'+(v===0?'#738390':'#d4dedb')+'"/><text x="'+X(v)+'" y="111" text-anchor="middle">'+v+'</text>').join('');
q('plot').innerHTML='<svg role="img" aria-label="Paired estimate and 95 percent interval, also stated above" viewBox="0 0 610 138"><g font-family="system-ui" fill="#344b56" font-size="15">'+lines+'<line x1="'+X(a.lo)+'" x2="'+X(a.hi)+'" y1="57" y2="57" stroke="#006c61" stroke-width="6"/><circle cx="'+X(a.estimate)+'" cy="57" r="8" fill="#163149"/><text x="306" y="135" text-anchor="middle">B minus A (percentage points)</text></g></svg>';
q('note').textContent=a.pairs+' randomized pairs. '+(w===0?'Transition bins included: effects mix current and previous policies.':w===60?'Longer washout; fewer eligible observations and a narrower time population.':'Planned 30-minute washout.')+(g==='All'?'':' Subgroup interval is exploratory and not multiplicity-adjusted.');}
['metric','wash','group'].forEach(id=>q(id).addEventListener('change',refresh));refresh();
[['Paired zone-day',report.primary],['Pooled arrivals (naive)',report.naive]].forEach(([name,a])=>{let tr=document.createElement('tr');[name,fmt(a.estimate)+' pp',fmt(a.lo)+' to '+fmt(a.hi)].forEach((x,i)=>{let d=document.createElement(i?'td':'th');if(!i)d.scope='row';d.textContent=x;tr.appendChild(d)});q('audit').appendChild(tr)});
</script>'''.replace("REPORT",j)
    (ROOT/"web/studio.html").write_text(page("Launch Studio","studio.html",interactive+planning+script),encoding="utf-8")
    chart_png(r)

