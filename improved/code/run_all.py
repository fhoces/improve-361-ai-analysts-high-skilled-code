"""One command: python3 code/run_all.py <inputs folder> [<output folder>]. Builds the analyst-quarter panel and Table II."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd

from build_panel import build, load_inputs
from estimate import run, winsorize
from settings import CONTROLS, SETTINGS, TABLE2_COLUMNS


def table2(inputs, s=SETTINGS):
    p = build(load_inputs(inputs), s)
    cont = [c for c in CONTROLS if c not in ("early_career",)]
    p = winsorize(p, cont, *s["winsor_pct"])
    rows = []
    for i, (y, emp) in enumerate(TABLE2_COLUMNS, 1):
        fes = ["main_industry", "time"] + (["employer"] if emp else [])
        r = run(p, y, "pct_high_ai", "pct_short", CONTROLS, fes, s["cluster"], s["standardize"])
        r.update(column=i, outcome=y, employer_fe=emp)
        rows.append(r)
    return p, pd.DataFrame(rows)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python3 code/run_all.py <inputs folder> [<output folder>]")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out")
    os.makedirs(out, exist_ok=True)
    p, t = table2(sys.argv[1])
    p.to_csv(os.path.join(out, "panel.csv"), index=False)
    cols = ["column", "outcome", "employer_fe", "b_ols", "se_ols", "b_iv", "se_iv", "fs_F", "fs_t", "n", "analysts"]
    t[cols].to_csv(os.path.join(out, "table2.csv"), index=False, float_format="%.6f")
    print(t[cols].round(4).to_string(index=False))
