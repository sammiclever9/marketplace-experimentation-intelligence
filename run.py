"""Regenerate all data, estimates, chart, and the two offline HTML pages."""
import hashlib
from pathlib import Path
from src.experiment import ROOT, analyze, build_world, draw_schedule, materialize, save_outputs
from src.publish import build

def main():
    for name in ("data","results","assets","web"):
        (ROOT/name).mkdir(exist_ok=True)
    world=build_world()
    data=materialize(world,draw_schedule())
    report=analyze(data,world)
    save_outputs(data,report)
    build(report)
    items=sorted(p for d in ("data","results","assets","web") for p in (ROOT/d).iterdir()
                 if p.is_file() and p.name not in {"planner.html","design-assurance.png"} and p.suffix in {".csv",".png",".html",".json"})
    (ROOT/"results/SHA256SUMS.txt").write_text("".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}\n" for p in items))
    print(f"{report['bins']} synthetic bins, {report['primary']['pairs']} pairs: {report['gate']}.")

if __name__=="__main__":
    main()

