"""Rebuild the V1.1 simulation and its exhibits without rerunning the V1 study."""
import argparse
import hashlib
from pathlib import Path

import pandas as pd

from src.experiment import ROOT
from src.planner import pair_bank, simulate
from src.planner_web import render


def main(raw_path=None):
    data = pd.read_csv(ROOT/"data/synthetic_zone_bins.csv")
    bank = pair_bank(data)
    table, raw = simulate(bank)
    out = ROOT/"results/planner"
    out.mkdir(parents=True,exist_ok=True)
    bank.to_csv(out/"pair_bank.csv",index=False,float_format="%.12g")
    table.to_csv(out/"scenarios.csv",index=False,float_format="%.12g")
    raw[raw.trial<=10].to_csv(out/"audit_draws.csv",index=False,float_format="%.12g")
    if raw_path:
        raw.to_csv(raw_path,index=False,float_format="%.12g",compression="infer")
    render(table)
    files = [out/"pair_bank.csv",out/"scenarios.csv",out/"audit_draws.csv",ROOT/"web/planner.html",ROOT/"assets/design-assurance.png"]
    (out/"SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}\n" for p in files),encoding="utf-8")
    print(f"{len(table)} scenarios; {len(raw)} reusable trial summaries; no V1 estimates replaced.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draws-file",type=Path,help="Optional full trial audit, e.g. /tmp/all-draws.csv.gz")
    main(parser.parse_args().draws_file)

