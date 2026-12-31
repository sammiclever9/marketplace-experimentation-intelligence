"""Offline, accessible planner and an evidence-backed release chart."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .experiment import ROOT
from .planner import CONVERSION, HARM, SIZES, REPLICATES
from .publish import page


def figure(rows):
    z = rows[(rows.conversion_pp==1.5)&(rows.late_pp==.15)]
    fig, ax = plt.subplots(figsize=(8.5,4.7),layout="constrained")
    fig.patch.set_facecolor("#f7f7f1")
    ax.set_facecolor("#f7f7f1")
    for name,label,col,marker in [("reference","Reference variability","#006c61","o"),("stress","Stress case","#934200","s")]:
        a=z[z.setting==name].sort_values("pairs")
        ax.plot(a.pairs,100*a.p_both,color=col,marker=marker,linewidth=2.5,label=label)
        ax.fill_between(a.pairs,100*a.mc_lower,100*a.mc_upper,color=col,alpha=.17)
    ax.axhline(80,color="#536977",ls="--",lw=1.2,label="80% planning target")
    ax.set(title="How often does the same trial clear both gates?",xlabel="Independent randomized zone-day pairs",ylabel="Trials clearing both gates (%)",ylim=(0,101),xlim=(25,660))
    ax.set_xticks(SIZES,labels=[str(n) for n in SIZES],rotation=20)
    ax.grid(axis="y",alpha=.22);ax.spines[["right","top"]].set_visible(False)
    ax.legend(loc="lower right",frameon=False)
    fig.suptitle("Synthetic scenario: +1.50 pp conversion, +0.15 pp late orders per arrival",fontsize=11,color="#486170")
    fig.savefig(ROOT/"assets/design-assurance.png",dpi=145)
    plt.close(fig)


def options(nums,selected,pp=False):
    return "".join(f'<option value="{n}"'+(' selected' if n==selected else '')+f'>{("+" if pp and n>0 else "")+format(n,".2f")+" pp" if pp else n}</option>' for n in nums)


def render(rows):
    figure(rows)
    records = [[r.setting,r.pairs,r.conversion_pp,r.late_pp,r.benefit_pass,r.safety_pass,r.both_pass,
                round(r.mc_lower,9),round(r.mc_upper,9)] for r in rows.itertuples()]
    body=f'''<style>
    header nav{{flex-wrap:wrap}}.controls{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(175px,100%),1fr));gap:12px}}
    .planner-kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(190px,100%),1fr));gap:10px;margin:20px 0 12px}}
    .planner-kpis section{{padding:14px;border:1px solid #c5cfcf;border-radius:9px}}.planner-kpis section:first-child{{background:#e7f3ed;border-color:#69a397}}
    .planner-kpis strong{{display:block;font-size:1.85rem;letter-spacing:-.05em;font-variant-numeric:tabular-nums}}
    .chart{{width:100%;max-width:800px;height:auto}}.chart text{{font-family:system-ui,sans-serif;fill:#34505e}}.tableWrap{{max-width:100%;overflow:auto}}
    summary{{cursor:pointer;color:#13569b;text-decoration:underline}}.cols{{display:grid;grid-template-columns:1.6fr 1fr;gap:1.3rem}}
    @media(max-width:660px){{.cols{{display:block}}.planner-kpis{{grid-template-columns:1fr}}header nav{{font-size:.9rem}}}}
    </style>
    <section class="hero"><p class="tag">Design notebook / prospective simulation</p><h1>How big should the next test be?</h1>
    <p class="lead">A dispatch change needs to improve conversion without adding too many late orders. Choose a future scenario and see how often one trial demonstrates both.</p></section>
    <article><h2>Set the assumptions</h2><p>Effects are assumed differences per 100 eligible arrivals after a 30-minute washout, not estimates from a real marketplace.</p>
    <div class="controls"><label>Zone-day pairs<select id="pairs">{options(SIZES,160)}</select></label>
    <label>True conversion gain<select id="conversion">{options(CONVERSION,1.5,True)}</select></label>
    <label>True increase in late orders<select id="harm">{options(HARM,.15,True)}</select></label>
    <label>Pair variability<select id="setting"><option value="reference">Reference</option><option value="stress">Stress case</option></select></label></div>
    <div aria-live="polite"><div class="planner-kpis"><section><span>Both gates pass</span><strong id="joint"></strong></section><section><span>Conversion gate passes</span><strong id="benefit"></strong></section><section><span>Safety gate passes</span><strong id="safety"></strong></section></div>
    <p id="uncertainty"></p><p class="callout" id="interpretation"></p></div>
    <noscript>This page requires JavaScript to change assumptions. The default case clears both gates in 1,682 of 5,000 trials (33.64%). The source repository includes the full scenario table.</noscript></article>
    <article><p class="tag">Planning curve</p><h2>What do more independent pairs buy?</h2>
    <div class="cols"><div id="curve"></div><div><p class="tag">80% planning screen</p><p id="recommendation" aria-live="polite"></p>
    <p class="muted">The line connects tested sizes only. Bands show pointwise 95% Monte Carlo intervals. The screen uses the lower bound, not just the point estimate.</p></div></div>
    <details><summary>Read the chart as a table</summary><div class="tableWrap"><table><thead><tr><th>Pairs</th><th>Pass both</th><th>95% MC interval</th></tr></thead><tbody id="datatable"></tbody></table></div></details></article>
    <article><p class="tag">Reading the notebook</p><h2>Two gates, one decision</h2>
    <p>Use one equally weighted B minus A contrast per randomized zone-day. Conversion must have a lower 95% paired interval bound above zero. Late orders per arrival must have an upper bound below +0.35 pp. Both checks must pass in the same trial.</p>
    <p>Reference trials sample whole paired outcome vectors from a centered bank of 160 synthetic zone-days. The stress case adds spread, capacity differences and a mean-zero sequence effect. Neither case models lasting carryover bias, traffic feedback or correlation across days. The simulation interval measures finite simulation error, not uncertainty about these assumptions.</p>
    <p><a href="studio.html">Inspect the original trial</a>. It remains a hold. This planner asks a different, prospective question.</p></article>'''
    script="""<script>
    const cells=CELLS,R=REPS,q=x=>document.getElementById(x),pct=x=>(100*x).toFixed(2)+'%';
    const pctCount=x=>pct(x/R);
    function draw(){
      const s=q('setting').value,c=+q('conversion').value,h=+q('harm').value,n=+q('pairs').value;
      const group=cells.filter(a=>a[0]===s&&a[2]===c&&a[3]===h).sort((a,b)=>a[1]-b[1]);
      const a=group.find(x=>x[1]===n);
      q('joint').textContent=pctCount(a[6]);q('benefit').textContent=pctCount(a[4]);q('safety').textContent=pctCount(a[5]);
      q('uncertainty').textContent=a[6].toLocaleString()+' of '+R.toLocaleString()+' simulated trials passed both gates. 95% Monte Carlo interval: '+pct(a[7])+' to '+pct(a[8])+'.';
      const bad=c<=0||h>=.35;
      q('interpretation').textContent=bad?'False clearance: this policy fails at least one true requirement. The joint rate is the chance a simulated trial nevertheless clears both gates.':'Both true requirements hold in this scenario. The joint rate is the chance that the simulated evidence is strong enough to show both.';
      const m=group.find(x=>x[7]>=.8);
      q('recommendation').textContent=bad?'No rollout size recommended: the true scenario fails a gate.':m?m[1]+' pairs is the first tested size that clears the 80% planning screen under these assumptions.':'None of the tested sizes clears the 80% planning screen under these assumptions.';
      const X=v=>56+(v-40)*510/600,Y=v=>188-154*v,line=group.map(x=>X(x[1])+','+Y(x[6]/R)).join(' ');
      const band=group.map(x=>X(x[1])+','+Y(x[8])).concat(group.slice().reverse().map(x=>X(x[1])+','+Y(x[7]))).join(' ');
      let svg='<svg class="chart" viewBox="0 0 600 235" role="img" aria-label="Joint pass probability by number of pairs; complete values in the table below">';
      for(const v of [0,.2,.4,.6,.8,1])svg+='<line x1="56" x2="566" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="'+(v===.8?'#886027':'#d4dddf')+'"/><text x="49" y="'+(Y(v)+4)+'" text-anchor="end">'+Math.round(100*v)+'%</text>';
      svg+='<polygon points="'+band+'" fill="#b7dbd2"/><polyline points="'+line+'" fill="none" stroke="#006c61" stroke-width="3"/>';
      group.forEach(x=>{svg+='<circle cx="'+X(x[1])+'" cy="'+Y(x[6]/R)+'" r="'+(x[1]===n?6:3)+'" fill="#163149"/><text x="'+X(x[1])+'" y="207" text-anchor="middle" font-size="12">'+x[1]+'</text>'});
      q('curve').innerHTML=svg+'<text x="315" y="229" text-anchor="middle">Independent zone-day pairs</text></svg>';
      q('datatable').innerHTML=group.map(x=>'<tr><th scope="row">'+x[1]+'</th><td>'+pctCount(x[6])+'</td><td>'+pct(x[7])+' to '+pct(x[8])+'</td></tr>').join('');
    }
    ['pairs','conversion','harm','setting'].forEach(k=>q(k).addEventListener('change',draw));draw();
    </script>""".replace("CELLS",json.dumps(records,separators=(",",":"))).replace("REPS",str(REPLICATES))
    (ROOT/"web/planner.html").write_text(page("Experiment Design Planner","planner.html",body+script),encoding="utf-8")

