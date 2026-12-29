"""Tests T1 to T6 of log/frozen.txt. Usage: python3 test/test_all.py <made-up inputs folder> <output checks file>.
Each planted error is made in a temporary copy of code/ and must make its test fail."""
import copy
import importlib
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(os.path.dirname(HERE), "code")
LINES = []


def load(planted=None):
    """Import code/ (or a copy with one planted change: (file, old, new))."""
    d = tempfile.mkdtemp()
    for f in os.listdir(CODE):
        if f.endswith(".py"):
            shutil.copy(os.path.join(CODE, f), d)
    if planted:
        f, old, new = planted
        src = open(os.path.join(d, f)).read()
        assert src.count(old) == 1, "planting failed: %r" % old
        open(os.path.join(d, f), "w").write(src.replace(old, new))
    for m in ["settings", "build_panel", "estimate", "run_all"]:
        sys.modules.pop(m, None)
    sys.path.insert(0, d)
    mods = {m: importlib.import_module(m) for m in ["settings", "build_panel", "estimate", "run_all"]}
    sys.path.remove(d)
    return mods


def record(name, ok, detail):
    LINES.append("%s\t%s\t%s" % (name, "passed" if ok else "FAILED", detail))


def tiny_raw():
    """Hand panel: stock X, analysts A to E. Actual EPS 1.00, price 10. Errors in 2010Q1: A .2, B .4, C .6, D .8 (A most accurate);
    2010Q2 reversed (D most accurate). Last quarters: A 2010Q2, B and D 2010Q3, E 2010Q1, C 2017Q1 (after the sample)."""
    det = []
    plan = {"A": ["2010Q1", "2010Q2"], "B": ["2010Q1", "2010Q2", "2010Q3"], "C": ["2010Q1", "2010Q2", "2017Q1"],
            "D": ["2010Q1", "2010Q2", "2010Q3"], "E": ["2010Q1"]}
    fc = {"2010Q1": {"A": 1.2, "B": 1.4, "C": 1.6, "D": 1.8, "E": 3.0}, "2010Q2": {"A": 1.8, "B": 1.6, "C": 1.4, "D": 1.2}}
    for a, qs in plan.items():
        for q in qs:
            p = pd.Period(q, "Q")
            v = fc.get(q, {}).get(a, 1.0)
            act, actd = ("1.00", (p.end_time + pd.Timedelta(days=30)).date().isoformat()) if q in fc else ("", "")
            det.append(("X", "X0000001", a, "7", "6", v, p.end_time.date().isoformat(), (p.start_time + pd.Timedelta(days=10)).date().isoformat(), act, actd))
    ibes = pd.DataFrame(det, columns=["TICKER", "CUSIP", "ANALYS", "ESTIMATOR", "FPI", "VALUE", "FPEDATS", "ANNDATS", "ACTUAL", "ANNDATS_ACT"]).astype(str)
    months = pd.period_range("2009-10", "2017-06", freq="M")
    prices = pd.DataFrame({"cusip": "X0000001", "date": [m.end_time.date().isoformat() for m in months], "prc": "-10"})
    return {"ibes": ibes, "prices": prices, "sic": pd.DataFrame({"cusip": ["X0000001"], "sic": ["7372"]}),
            "tipranks": pd.DataFrame({"ticker": ["X"], "quarter": ["2010Q1"], "n_posts": ["5"]}),
            "headlines": pd.DataFrame({"ticker": ["X"], "date": ["2010-02-01"], "headline": ["short one"]}),
            "allstars": pd.DataFrame({"analys": ["B"], "year": ["2009"]})}


def t1(m):
    p = m["build_panel"].build(tiny_raw(), m["settings"].SETTINGS)
    got = set(zip(p.loc[p.quit == 1, "analys"], p.loc[p.quit == 1, "q"].astype(str)))
    want = {("A", "2010Q2"), ("B", "2010Q3"), ("D", "2010Q3"), ("E", "2010Q1")}
    return got == want, "quits %s, expected %s" % (sorted(got), sorted(want))


def t2(m):
    tip = pd.DataFrame({"ticker": ["S%d" % i for i in range(8)] * 2, "quarter": ["2011Q1"] * 8 + ["2011Q2"] * 8,
                        "n_posts": [str(v) for v in list(range(8)) + list(range(10, 18))]})
    cov = pd.DataFrame({"ticker": tip["ticker"], "q": pd.PeriodIndex(tip["quarter"], freq="Q")})
    a = m["build_panel"].stock_ai(cov, tip, m["settings"].SETTINGS)
    got = sorted(a.loc[a.high_ai == 1, "ticker"] + "/" + a.loc[a.high_ai == 1, "q"].astype(str))
    want = ["S6/2011Q1", "S6/2011Q2", "S7/2011Q1", "S7/2011Q2"]
    return got == want, "high-AI stock-quarters %s, expected %s (cut at the 75th percentile within each quarter)" % (got, want)


def t3(m):
    p = m["build_panel"].build(tiny_raw(), m["settings"].SETTINGS)
    r = p.set_index(["analys", p["q"].astype(str)])
    ok = r.loc[("A", "2010Q2"), "accurate_prev"] == 1 and r.loc[("A", "2010Q2"), "quit_accurate"] == 1 \
        and r.loc[("D", "2010Q3"), "quit_accurate"] == 1 and r.loc[("B", "2010Q3"), "quit_accurate"] == 0 \
        and r.loc[("E", "2010Q1"), "quit_accurate"] == 0 and r.loc[("B", "2010Q3"), "quit_allstar"] == 1
    return bool(ok), "A quits 2010Q2 accurate in 2010Q1 -> 1; D quits 2010Q3 accurate in 2010Q2 -> 1; B, E -> 0; B All-star quit -> 1"


def t4(m, seed=7):
    rng = np.random.default_rng(seed)
    n, G = 20000, 2000
    g = rng.integers(0, G, n)
    u = rng.normal(0, 1, n) + rng.normal(0, 1, G)[g]
    z = rng.random(n)
    x = 1.5 * z + 0.5 * u + rng.normal(0, 0.3, n)  # first stage far from 1 in SD units, so a reduced form cannot pass
    y = 0.4 * x - 0.8 * u + rng.normal(0, 1, n)
    d = pd.DataFrame({"y": y, "x": x, "z": z, "g": g, "c": rng.normal(0, 1, n), "fe": rng.integers(0, 5, n)})
    truth = 0.4 * x.std(ddof=1) / y.std(ddof=1)
    r = m["estimate"].run(d, "y", "x", "z", ["c"], ["fe"], "g", "both")
    ok = abs(r["b_iv"] - truth) < 3 * r["se_iv"] and abs(r["b_ols"] - truth) > 5 * r["se_ols"]
    return ok, "IV %.4f (se %.4f) against truth %.4f; OLS %.4f biased" % (r["b_iv"], r["se_iv"], truth, r["b_ols"])


def t5(m, inputs):
    import statsmodels.api as sm
    p, t = m["run_all"].table2(inputs)
    p = m["estimate"].winsorize(p, ["gen_experience", "times_nominated", "stocks_covered", "industries_covered"], 1, 99)
    S = m["settings"]
    d = p.dropna(subset=["quit", "pct_high_ai", "pct_short", "analys"] + S.CONTROLS + ["main_industry", "time", "employer"]).reset_index(drop=True)
    y = d["quit"].values / d["quit"].std(ddof=1)
    x = d["pct_high_ai"].values / d["pct_high_ai"].std(ddof=1)
    W = m["estimate"].design(d, S.CONTROLS, ["main_industry", "time", "employer"])
    X = np.column_stack([x, W])
    Z = np.column_stack([d["pct_short"].values, W])
    # full-matrix 2SLS and cluster sandwich, without partialling out
    Pz = Z @ np.linalg.pinv(Z.T @ Z) @ Z.T @ X
    b = np.linalg.pinv(Pz.T @ X) @ Pz.T @ y
    u = y - X @ b
    A = np.linalg.pinv(Pz.T @ Pz)
    meat = sum(np.outer(Pz[idx].T @ u[idx], Pz[idx].T @ u[idx]) for idx in d.groupby("analys").indices.values())
    n, k, G = len(y), np.linalg.matrix_rank(X), d["analys"].nunique()
    V = A @ meat @ A * G / (G - 1) * (n - 1) / (n - k)
    ols = sm.OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": d["analys"].astype("category").cat.codes.values})
    r = t.iloc[1]
    ok = abs(b[0] - r.b_iv) < 1e-8 and abs(np.sqrt(V[0, 0]) - r.se_iv) < 1e-8 and abs(ols.params[0] - r.b_ols) < 1e-8 \
        and abs(ols.bse[0] - r.se_ols) < 1e-6
    return ok, "column 2: IV %.6f/%.6f, se %.6f/%.6f; OLS %.6f/%.6f, se %.6f/%.6f (ours/independent)" % (
        r.b_iv, b[0], r.se_iv, np.sqrt(V[0, 0]), r.b_ols, ols.params[0], r.se_ols, ols.bse[0])


def t7(m):
    """[S6][S7][S8] short-headline flag, worked by hand. 2011Q1 means in characters: S0 12, S1 (14+50)/2=32, S2 30, S3 40, median 31:
    S0 and S2 short. 2011Q2: S0 50, S1 60, S2 70, median 60: S0 short (strictly below). S4 in 2011Q1 and S3 in 2011Q2 have no headline: 0."""
    rows = [("S0", "2011-01-05", 12), ("S1", "2011-02-05", 14), ("S1", "2011-03-05", 50), ("S2", "2011-01-20", 30), ("S3", "2011-02-20", 40),
            ("S0", "2011-04-05", 50), ("S1", "2011-05-05", 60), ("S2", "2011-06-05", 70)]
    hl = pd.DataFrame({"ticker": [r[0] for r in rows], "date": [r[1] for r in rows], "headline": ["x" * r[2] for r in rows]})
    cov = pd.DataFrame({"ticker": ["S0", "S1", "S2", "S3", "S4", "S0", "S1", "S2", "S3"],
                        "q": pd.PeriodIndex(["2011Q1"] * 5 + ["2011Q2"] * 4, freq="Q")})
    a = m["build_panel"].stock_short(cov, hl, m["settings"].SETTINGS)
    got = {(t, str(q)): v for t, q, v in zip(a.ticker, a.q, a.short)}
    want = {("S0", "2011Q1"): 1.0, ("S1", "2011Q1"): 0.0, ("S2", "2011Q1"): 1.0, ("S3", "2011Q1"): 0.0, ("S4", "2011Q1"): 0.0,
            ("S0", "2011Q2"): 1.0, ("S1", "2011Q2"): 0.0, ("S2", "2011Q2"): 0.0, ("S3", "2011Q2"): 0.0}
    return got == want, "short flags %s" % sorted((k, v) for k, v in got.items())


def t8(m):
    """[S3][S14] appearance over the whole IBES file, every FPI: analyst F forecasts FPI 6 in 2010Q1 and only FPI 2 in 2011Q1, so F does
    not quit in 2010Q1; analyst H first appears (FPI 2) in 2005Q1, so H has more than 5 years of experience in 2010Q1."""
    raw = tiny_raw()
    extra = [("X", "X0000001", "F", "7", "6", "1.0", "2010-03-31", "2010-01-11", "", ""),
             ("X", "X0000001", "F", "7", "2", "1.0", "2012-12-31", "2011-01-11", "", ""),
             ("X", "X0000001", "H", "7", "2", "1.0", "2006-12-31", "2005-01-11", "", ""),
             ("X", "X0000001", "H", "7", "6", "1.0", "2010-03-31", "2010-01-11", "", ""),
             ("X", "X0000001", "H", "7", "6", "1.0", "2011-03-31", "2011-01-11", "", "")]
    raw["ibes"] = pd.concat([raw["ibes"], pd.DataFrame(extra, columns=raw["ibes"].columns)], ignore_index=True)
    p = m["build_panel"].build(raw, m["settings"].SETTINGS).set_index(["analys", "q"])
    f_quit = p.loc[("F", pd.Period("2010Q1", "Q")), "quit"]
    h_exp = p.loc[("H", pd.Period("2010Q1", "Q")), "gen_experience"]
    return f_quit == 0 and h_exp > 5, "F quit in 2010Q1: %d (want 0); H experience in 2010Q1: %.2f (want above 5)" % (f_quit, h_exp)


def t6(m):
    d = tempfile.mkdtemp()
    try:
        m["build_panel"].load_inputs(d)
        return False, "no stop"
    except SystemExit as e:
        return "missing" in str(e), str(e)[:80]


PLANTED = [
    ("T1", t1, ("build_panel.py", 'p["quit"] = (p["q"] == p["last_q"]).astype(int)', 'p["quit"] = (p["q"] == p["last_q"] - 1).astype(int)'), "quit flagged one quarter early"),
    ("T2", t2, ("build_panel.py", 'cut = pop.dropna(subset=["n_posts"]).groupby("q")["n_posts"].quantile(1 - s["ai_top_share"]).rename("cut")',
                'cut = pop.dropna(subset=["n_posts"]).assign(k=1).groupby("k")["n_posts"].quantile(1 - s["ai_top_share"]).rename("cut"); m["k"] = 1; m = m.merge(cut, left_on="k", right_index=True).drop(columns="k"); cut = cut.iloc[:0]'),
     "quartile pooled over quarters"),
    ("T3", t3, ("build_panel.py", 'acc["q"] = acc["q"] + 1', 'acc["q"] = acc["q"] + 0'), "accuracy of quarter t, not t-1"),
    ("T3", t3, ("build_panel.py", 'a["accurate"] = (a["err"] <= a["cut"]).astype(int)', 'a["accurate"] = (a["err"] >= a["cut"]).astype(int)'), "largest errors called accurate"),
    ("T4", t4, ("estimate.py", "b_iv = zt @ yt / (zt @ xt)", "b_iv = zt @ yt / (zt @ zt)"), "reduced form taken for the IV estimate"),
    ("T5", None, ("estimate.py", "c = G / (G - 1) * (n - 1) / (n - k)", "c = 1.0"), "no small-sample factor"),
    ("T7", t7, ("build_panel.py", "        m[\"short\"] = m[\"short\"].fillna(0.0)", "        m[\"short\"] = m[\"short\"]"), "stocks without a headline left out in silence"),
    ("T7", t7, ("build_panel.py", "agg[\"med\"] = agg.groupby(\"q\")[\"len\"].transform(\"median\")", "agg[\"med\"] = agg[\"len\"].median()"), "median pooled over quarters"),
    ("T8", t8, ("build_panel.py", "last_q = d.groupby(\"analys\")[\"q\"].max()", "last_q = cov.groupby(\"analys\")[\"q\"].max()"), "last appearance from FPI 6 and 1 only"),
    ("T8", t8, ("build_panel.py", "first_day = d.groupby(\"analys\")[\"anndats\"].min()", "first_day = cov.groupby(\"analys\")[\"anndats\"].min()"), "first appearance from FPI 6 and 1 only"),
]

if __name__ == "__main__":
    inputs, outf = sys.argv[1], sys.argv[2]
    m = load()
    for name, f in [("T1", t1), ("T2", t2), ("T3", t3), ("T4", t4), ("T6", t6), ("T7", t7), ("T8", t8)]:
        ok, det = f(m)
        record(name, ok, det)
    ok, det = t5(m, inputs)
    record("T5", ok, det)
    for name, f, plant, what in PLANTED:
        pm = load(plant)
        try:
            ok, det = (f(pm) if f else t5(pm, inputs))
        except Exception as e:
            ok, det = False, "error %s" % type(e).__name__
        record("%s planted: %s" % (name, what), not ok, "test caught it" if not ok else "NOT CAUGHT")
    open(outf, "w").write("check\tresult\tdetail\n" + "\n".join(LINES) + "\n")
    print("\n".join(LINES))
    sys.exit(0 if all("\tpassed\t" in l for l in LINES) else 1)
