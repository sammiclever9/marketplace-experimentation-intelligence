"""Synthetic paired switchbacks. No external data, network, or credentials."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import t, norm

ROOT = Path(__file__).resolve().parents[1]
DATA_SEED, ASSIGN_SEED, RI_SEED, CAL_SEED = 27183, 4487, 8291, 13731
ZONES, DAYS, BINS, RI_DRAWS, CAL_DRAWS = 8, 20, 4, 19999, 5000
SHAPE = (ZONES * DAYS, 2, BINS)
METRICS = ("orders", "late_orders")

def build_world():
    """Generate potential counts using common random numbers, before assignment."""
    rng = np.random.default_rng(DATA_SEED)
    world = {}
    for z in range(ZONES):
        tight = z % 2 == 1
        for day in range(DAYS):
            daily = rng.normal(0, .026)
            for shift in (0, 1):
                rush = rng.normal(0, .040)
                for b in range(BINS):
                    traffic = rng.poisson(165 + 40*tight + 11*z + 14*b + shift*18)
                    base = np.clip(.42 + .014*(z-3) - .035*tight + daily + rush + .013*b, .12, .83)
                    late = np.clip(.095 + .035*tight + .15*max(rush,0), .03, .25)
                    u, v = rng.random((2, traffic))
                    outcomes = {}
                    for arm in (0, 1):
                        for prev in (0, 1):
                            # Queued work persists only into first half-hour.
                            intensity = .30*arm + .70*prev if b == 0 else arm
                            orders = u < base + intensity*(.009 + .016*tight)
                            late_flags = v < late + intensity*(.002 + .010*tight)
                            outcomes[(arm,prev)] = (int(orders.sum()),int((orders & late_flags).sum()))
                    world[(z,day,shift,b)] = (traffic,outcomes)
    return world

def draw_schedule():
    return np.random.default_rng(ASSIGN_SEED).integers(0,2,ZONES*DAYS)

def materialize(world, schedule):
    records = []
    for (z,day,shift,b),(traffic,outcomes) in world.items():
        pair = z*DAYS+day
        first = int(schedule[pair])
        arm = first if shift == 0 else 1-first
        prev = 0 if shift == 0 else first
        orders,late = outcomes[arm,prev]
        records.append((f"Z{z+1:02d}", "Tight" if z%2 else "Balanced", day+1,
                        pair+1, shift+1, b+1, (11*60)+shift*120+b*30,
                        arm,prev,traffic,orders,late))
    return pd.DataFrame(records,columns=[
        "zone","zone_type","day","pair_id","shift","bin","minute_of_day",
        "treatment","previous_shift_treatment","arrivals","orders","late_orders"])

def per_pair(data, metric="orders", wash=30):
    if wash not in (0,30,60):
        raise ValueError("wash must be 0, 30 or 60 minutes")
    groups = data[data.bin > wash//30].groupby(
        ["pair_id","zone_type","treatment"],sort=True)[[metric,"arrivals"]].sum()
    rate = (100*groups[metric]/groups.arrivals).unstack()
    out=(rate[1]-rate[0]).rename("delta_pp").reset_index()
    return out

def interval(x):
    a=np.array(x, dtype=float); n=len(a)
    se=a.std(ddof=1)/np.sqrt(n); est=a.mean(); q=t.ppf(.975,n-1)
    return dict(estimate=float(est),lo=float(est-q*se),hi=float(est+q*se),se=float(se),pairs=n)

def sign_p(x, draws=RI_DRAWS, seed=RI_SEED):
    a=np.asarray(x); rng=np.random.default_rng(seed); extreme=0
    threshold=abs(a.sum())-1e-10
    for start in range(0,draws,256):
        signs=2*rng.integers(0,2,size=(min(256,draws-start),len(a)))-1
        extreme+=int((abs((signs*a).sum(axis=1))>=threshold).sum())
    return (1+extreme)/(1+draws)

def naive(data):
    g=data[data.bin>1].groupby("treatment")[["orders","arrivals"]].sum()
    p=g.orders/g.arrivals; est=100*(p[1]-p[0])
    se=100*np.sqrt((p*(1-p)/g.arrivals).sum())
    return dict(estimate=float(est),lo=float(est-1.96*se),hi=float(est+1.96*se),se=float(se))

def calibration(world):
    """Repeated random assignment with fixed outcomes; no observed data used as truth."""
    counts=np.zeros((ZONES*DAYS,2,2))
    n=np.zeros((ZONES*DAYS,2))
    for (z,day,h,b),(traffic,po) in world.items():
        if b==0: continue
        i=z*DAYS+day
        n[i,h]+=traffic
        for arm in (0,1):
            counts[i,h,arm]+=po[arm,0][0]
    rng=np.random.default_rng(CAL_SEED)
    first=rng.integers(0,2,size=(CAL_DRAWS,len(n))).astype(bool)
    results=[]
    for scenario in ("sharp_null","simulated_alternative"):
        c=counts.copy()
        if scenario=="sharp_null": c[:,:,1]=c[:,:,0]
        rates=100*c/n[:,:,None]
        target=float((rates[:,:,1]-rates[:,:,0]).mean())
        d=np.where(first, rates[:,0,1]-rates[:,1,0], rates[:,1,1]-rates[:,0,0])
        est=d.mean(axis=1); se=d.std(axis=1,ddof=1)/np.sqrt(d.shape[1])
        nt=np.where(first,n[:,0],n[:,1]).sum(axis=1); nc=n.sum()-nt
        pt=np.where(first,c[:,0,1],c[:,1,1]).sum(axis=1)/nt
        pc=np.where(first,c[:,1,0],c[:,0,0]).sum(axis=1)/nc
        ne=100*(pt-pc); ns=100*np.sqrt(pt*(1-pt)/nt + pc*(1-pc)/nc)
        for label,e,s,q in (("paired",est,se,t.ppf(.975,d.shape[1]-1)),("pooled_Wald",ne,ns,norm.ppf(.975))):
            # Only use the equal-shift truth for paired inference. Under the
            # sharp null both weighted and unweighted effects are exactly zero.
            comparable=(label=="paired" or scenario=="sharp_null")
            cov=float((abs(e-target)<=q*s).mean()) if comparable else None
            rej=float((abs(e)>q*s).mean())
            results.append(dict(scenario=scenario,method=label,rerandomizations=CAL_DRAWS,
                                equal_shift_truth_pp=target if comparable else None,
                                mean_estimate_pp=float(e.mean()),coverage=cov,
                                rejection_at_zero=rej,
                                rejection_mcse=float(np.sqrt(rej*(1-rej)/CAL_DRAWS)),
                                coverage_mcse=float(np.sqrt(cov*(1-cov)/CAL_DRAWS)) if comparable else None))
    return results

def analyze(data,world):
    rows=[]; primary=None; guardrail=None
    for metric in METRICS:
        for wash in (0,30,60):
            d=per_pair(data,metric,wash)
            for group in ("All","Balanced","Tight"):
                x=d.delta_pp if group=="All" else d.loc[d.zone_type==group,"delta_pp"]
                rows.append(dict(metric=metric,wash=wash,group=group,**interval(x)))
                if wash==30 and group=="All":
                    if metric=="orders": primary=rows[-1].copy(); primary["sharp_null_p"]=sign_p(x)
                    else: guardrail=rows[-1]
    d=per_pair(data)
    a=interval(d.loc[d.zone_type=="Tight","delta_pp"]); b=interval(d.loc[d.zone_type=="Balanced","delta_pp"])
    va,vb=a["se"]**2,b["se"]**2
    se=(va+vb)**.5; df=(va+vb)**2/(va*va/(a["pairs"]-1)+vb*vb/(b["pairs"]-1))
    diff=a["estimate"]-b["estimate"]; q=t.ppf(.975,df)
    return dict(synthetic=True,study="Dispatch switchback | synthetic marketplace",
                bins=len(data),arrivals=int(data.arrivals.sum()),retained_arrivals=int(data[data.bin>1].arrivals.sum()),
                primary=primary,guardrail=guardrail,naive=naive(data),explorer=rows,
                interaction=dict(estimate=diff,lo=diff-q*se,hi=diff+q*se),
                calibration=calibration(world),gate="Expand test" if primary["lo"]>0 and guardrail["hi"]<.35 else "Hold expansion")

def save_outputs(data,report):
    data.to_csv(ROOT/"data/synthetic_zone_bins.csv",index=False)
    per_pair(data).to_csv(ROOT/"results/conversion_pair_effects.csv",index=False)
    pd.DataFrame(report["explorer"]).to_csv(ROOT/"results/model_estimates.csv",index=False)
    pd.DataFrame(report["calibration"]).to_csv(ROOT/"results/calibration.csv",index=False)
    (ROOT/"results/summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")

