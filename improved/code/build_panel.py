"""From the records the paper describes (IBES detail file, prices, SIC codes, TipRanks posts, USA Today headlines, All-star
nominations) to the analyst-quarter panel of Table II. Written from the August 2020 text only; never run on the authors' data."""
import os
import sys

import numpy as np
import pandas as pd

FILES = {
    "ibes": "ibes_det_epsus.csv",
    "prices": "crsp_prices.csv",
    "sic": "sic_codes.csv",
    "tipranks": "tipranks_posts.csv",
    "headlines": "usatoday_headlines.csv",
    "allstars": "allstars.csv",
}


def load_inputs(folder):
    missing = [f for f in FILES.values() if not os.path.exists(os.path.join(folder, f))]
    if missing:
        sys.exit("STOP: input file(s) missing in %s: %s (see IMPROVEMENT-REPORT.md, section 7)" % (folder, ", ".join(missing)))
    raw = {k: pd.read_csv(os.path.join(folder, f), dtype=str) for k, f in FILES.items()}
    return raw


def qtr(dates):
    return pd.to_datetime(dates).dt.to_period("Q")


def prep_ibes(ibes, s):
    d = ibes.copy()
    d.columns = [c.lower() for c in d.columns]
    d["fpi"] = d["fpi"].str.strip()
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    d["actual"] = pd.to_numeric(d["actual"], errors="coerce")
    d["anndats"] = pd.to_datetime(d["anndats"])
    d["anndats_act"] = pd.to_datetime(d["anndats_act"], errors="coerce")
    d["fpedats"] = pd.to_datetime(d["fpedats"])
    d["q"] = d["anndats"].dt.to_period("Q")
    d["cusip8"] = d["cusip"].str[:8]
    return d


def coverage(d, s):
    """[S2] analyst-stock-quarter coverage from forecasts of the chosen FPIs."""
    c = d[d["fpi"].isin(s["coverage_fpi"])]
    return c


def stock_ai(cov, tip, s):
    """[S4][S5] high AI intensity per stock-quarter."""
    tc = s["tipranks_cols"]
    t = tip.rename(columns={tc["ticker"]: "ticker", tc["quarter"]: "quarter", tc["n_posts"]: "n_posts"})
    t["q"] = pd.PeriodIndex(t["quarter"], freq="Q")
    t["n_posts"] = pd.to_numeric(t["n_posts"], errors="coerce")
    t = t.groupby(["ticker", "q"], as_index=False)["n_posts"].sum()
    stocks = cov[["ticker", "q"]].drop_duplicates()
    m = stocks.merge(t, on=["ticker", "q"], how="left")
    if s["missing_posts"] == "zero":
        m["n_posts"] = m["n_posts"].fillna(0)
    pop = m if s["ai_quartile_population"] == "covered_stocks" else t
    cut = pop.dropna(subset=["n_posts"]).groupby("q")["n_posts"].quantile(1 - s["ai_top_share"]).rename("cut")
    m = m.merge(cut, left_on="q", right_index=True, how="left")
    m["high_ai"] = np.where(m["n_posts"].isna(), np.nan, (m["n_posts"] >= m["cut"]).astype(float))
    return m[["ticker", "q", "n_posts", "high_ai"]]


def stock_short(cov, hl, s):
    """[S6][S7][S8] short-headline indicator per stock-quarter."""
    hc = s["headline_cols"]
    h = hl.rename(columns={hc["ticker"]: "ticker", hc["date"]: "date", hc["headline"]: "headline"}).dropna(subset=["headline"])
    h["q"] = qtr(h["date"])
    h["len"] = h["headline"].str.len() if s["headline_unit"] == "chars" else h["headline"].str.split().str.len()
    agg = h.groupby(["ticker", "q"], as_index=False)["len"].agg(s["headline_agg"])
    if s["headline_median_scope"] == "quarter":
        agg["med"] = agg.groupby("q")["len"].transform("median")
    else:
        agg["med"] = agg["len"].median()
    agg["short"] = (agg["len"] < agg["med"]).astype(float)
    stocks = cov[["ticker", "q"]].drop_duplicates()
    m = stocks.merge(agg[["ticker", "q", "short"]], on=["ticker", "q"], how="left")
    if s["no_headline"] == "zero":
        m["short"] = m["short"].fillna(0.0)
    return m


def analyst_accuracy(d, prices, s):
    """[S9][S10][S11] mean scaled absolute error per analyst-quarter and the top-25% flag."""
    f = d[(d["fpi"] == "6") & d["actual"].notna() & d["anndats_act"].notna() & (d["anndats"] <= d["anndats_act"])]
    f = f.sort_values("anndats").groupby(["analys", "ticker", "fpedats"], as_index=False).last()
    cons = f.groupby(["ticker", "fpedats"])["value"].mean().rename("consensus")
    f = f.merge(cons, left_on=["ticker", "fpedats"], right_index=True)
    if s["small_eps_filter"] == "accuracy_only":
        f = f[(f["consensus"] - f["actual"]).abs() >= s["small_eps_cut"]]
    base = f["value"] if s["accuracy_error"] == "own_forecast" else f["consensus"]
    f["aq"] = f["anndats"].dt.to_period("Q") if s["accuracy_quarter"] == "forecast" else f["anndats_act"].dt.to_period("Q")
    p = prices.copy()
    p.columns = [c.lower() for c in p.columns]
    p["cusip8"] = p["cusip"].str[:8]
    p["prc"] = pd.to_numeric(p["prc"], errors="coerce").abs()
    p["pq"] = pd.to_datetime(p["date"]).dt.to_period("Q")
    p = p.sort_values("date").groupby(["cusip8", "pq"], as_index=False)["prc"].last()
    f["pq"] = f["aq"] - 1
    f = f.merge(p, on=["cusip8", "pq"], how="left")
    f["err"] = (base - f["actual"]).abs() / f["prc"]
    f = f[np.isfinite(f["err"])]
    a = f.groupby(["analys", "aq"], as_index=False)["err"].mean()
    a["cut"] = a.groupby("aq")["err"].transform(lambda x: np.percentile(x, s["accurate_top_pct"]))
    a["accurate"] = (a["err"] <= a["cut"]).astype(int)
    return a.rename(columns={"aq": "q"})[["analys", "q", "err", "accurate"]]


def mode_low(x):
    v = x.value_counts()
    return min(v[v == v.max()].index)


def build(raw, s):
    d = prep_ibes(raw["ibes"], s)
    cov = coverage(d, s)
    sic = raw["sic"].copy()
    sic["cusip8"] = sic["cusip"].str[:8]
    sic["sic2"] = sic["sic"].str.zfill(4).str[:2]
    cov = cov.merge(sic[["cusip8", "sic2"]].drop_duplicates("cusip8"), on="cusip8", how="left")
    ast = cov[["analys", "ticker", "q", "sic2"]].drop_duplicates(["analys", "ticker", "q"])

    # [S3][S14] quit timing and experience over the whole IBES file, every FPI and beyond the sample end (Appendix A: "stops
    # appearing in the IBES dataset altogether"; "years since the analyst first appeared in the IBES database")
    first_day = d.groupby("analys")["anndats"].min().rename("first_day")
    last_q = d.groupby("analys")["q"].max().rename("last_q")
    if s["quit_timing"] == "first_absent":
        lastrows = ast.merge(last_q, left_on="analys", right_index=True)
        lastrows = lastrows[lastrows["q"] == lastrows["last_q"]].copy()
        lastrows["q"] = lastrows["q"] + 1
        ast = pd.concat([ast, lastrows[ast.columns]], ignore_index=True)

    # stock-level measures come from the stock's own quarter; a "first_absent" row carries the stocks of the last quarter seen
    ast["sq"] = ast["q"]
    if s["quit_timing"] == "first_absent":
        lq = ast["analys"].map(last_q)
        ast.loc[ast["q"] > lq, "sq"] = ast.loc[ast["q"] > lq, "q"] - 1
    stocks = ast.assign(q=ast["sq"])
    ai = stock_ai(stocks, raw["tipranks"], s).rename(columns={"q": "sq"})
    sh = stock_short(stocks, raw["headlines"], s).rename(columns={"q": "sq"})
    ast = ast.merge(ai[["ticker", "sq", "high_ai"]], on=["ticker", "sq"], how="left")
    ast = ast.merge(sh[["ticker", "sq", "short"]], on=["ticker", "sq"], how="left")

    g = ast.groupby(["analys", "q"])
    p = pd.DataFrame({
        "pct_high_ai": g["high_ai"].mean(),
        "pct_short": g["short"].mean(),
        "stocks_covered": g["ticker"].nunique(),
        "industries_covered": g["sic2"].nunique(),
        "main_industry": g["sic2"].agg(lambda x: mode_low(x.dropna()) if x.notna().any() else np.nan),
    }).reset_index()
    if s["stocks_covered_window"] == "year":
        ast["y"] = ast["q"].dt.year
        gy = ast.groupby(["analys", "y"])
        yy = pd.DataFrame({"sc_y": gy["ticker"].nunique(), "ic_y": gy["sic2"].nunique()}).reset_index()
        p["y"] = p["q"].dt.year
        p = p.merge(yy, on=["analys", "y"], how="left")
        p["stocks_covered"], p["industries_covered"] = p["sc_y"], p["ic_y"]
        p = p.drop(columns=["y", "sc_y", "ic_y"])

    emp = cov.groupby(["analys", "q"])["estimator"].agg(mode_low).rename("employer").reset_index()
    p = p.merge(emp, on=["analys", "q"], how="left")
    if s["quit_timing"] == "first_absent":
        p = p.sort_values(["analys", "q"])
        p["employer"] = p.groupby("analys")["employer"].ffill()

    p = p.merge(first_day, left_on="analys", right_index=True).merge(last_q, left_on="analys", right_index=True)
    qend = p["q"].dt.end_time
    p["gen_experience"] = (qend - p["first_day"]).dt.days / 365.25
    p["early_career"] = (p["gen_experience"] < s["early_career_years"]).astype(int)
    if s["quit_timing"] == "last_seen":
        p["quit"] = (p["q"] == p["last_q"]).astype(int)
    else:
        p["quit"] = (p["q"] == p["last_q"] + 1).astype(int)

    al = raw["allstars"].copy()
    al["year"] = al["year"].astype(int)
    p["year"] = p["q"].dt.year
    yrs = al.groupby("analys")["year"].apply(list).to_dict()
    p["times_nominated"] = [sum(1 for y in yrs.get(a, []) if y <= yr) for a, yr in zip(p["analys"], p["year"])]
    p["quit_allstar"] = p["quit"] * (p["times_nominated"] > 0).astype(int)

    acc = analyst_accuracy(d, raw["prices"], s)
    acc["q"] = acc["q"] + 1  # accuracy in t-1 attached to quarter t
    p = p.merge(acc[["analys", "q", "accurate"]], on=["analys", "q"], how="left")
    p["accurate_prev"] = p["accurate"].fillna(0).astype(int)
    p["quit_accurate"] = p["quit"] * p["accurate_prev"]

    lo, hi = pd.Period(s["sample_start"], "Q"), pd.Period(s["sample_end"], "Q")
    p = p[(p["q"] >= lo) & (p["q"] <= hi)].copy()
    p["time"] = p["year"].astype(str) if s["time_fe"] == "year" else p["q"].astype(str)
    return p.drop(columns=["first_day", "last_q", "accurate"]).reset_index(drop=True)
