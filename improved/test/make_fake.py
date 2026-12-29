"""Made-up input files in the shape the paper describes (IBES detail file, CRSP prices, SIC, TipRanks posts, USA Today headlines,
All-star years). No real data. Usage: python3 test/make_fake.py <out folder> [seed]. A true effect of the share of high-AI stocks on
quitting is built in, so that the pipeline must find a positive IV estimate."""
import os
import sys

import numpy as np
import pandas as pd

WORDS = "apple unveils new results earnings guidance talk china available financial shares slump rally ceo says chips deal probe".split()


def make(out, seed=1, n_stocks=300, n_analysts=500):
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)
    qs = pd.period_range("2008Q1", "2018Q4", freq="Q")
    tick = ["T%04d" % i for i in range(n_stocks)]
    cus = ["%06dAB" % (100000 + i) for i in range(n_stocks)]
    pop = rng.normal(0, 1, n_stocks)
    sic = rng.choice([1311, 2834, 3571, 3674, 4813, 6021, 6311, 7372, 5812, 2911, 4911, 3711], n_stocks)
    pd.DataFrame({"cusip": cus, "sic": sic.astype(str)}).to_csv(os.path.join(out, "sic_codes.csv"), index=False)

    # headlines and posts per stock-quarter
    hl, tip = [], []
    short = {}
    for q in qs:
        for i in range(n_stocks):
            if rng.random() < 0.55:
                nh = rng.integers(1, 4)
                lens = []
                for _ in range(nh):
                    h = " ".join(rng.choice(WORDS, rng.integers(3, 14)))
                    day = q.start_time + pd.Timedelta(days=int(rng.integers(0, 89)))
                    hl.append((tick[i], day.date().isoformat(), h))
                    lens.append(len(h))
                short[(i, q)] = np.mean(lens)
        med = np.median([v for (i, qq), v in short.items() if qq == q])
        for i in range(n_stocks):
            s = 1.0 if (i, q) in short and short[(i, q)] < med else 0.0
            short[(i, q)] = s
            lam = np.exp(2.0 + 0.8 * pop[i] + 1.5 * s + rng.normal(0, 0.3))
            if rng.random() > 0.05:
                tip.append((tick[i], str(q), int(rng.poisson(lam))))
    pd.DataFrame(hl, columns=["ticker", "date", "headline"]).to_csv(os.path.join(out, "usatoday_headlines.csv"), index=False)
    tp = pd.DataFrame(tip, columns=["ticker", "quarter", "n_posts"])
    tp.to_csv(os.path.join(out, "tipranks_posts.csv"), index=False)
    cut = tp.groupby("quarter")["n_posts"].quantile(0.75)
    high = {(r.ticker, r.quarter): float(r.n_posts >= cut[r.quarter]) for r in tp.itertuples()}

    # prices, monthly, some negative (bid-ask midpoint)
    rows = []
    months = pd.period_range("2007-10", "2019-03", freq="M")
    for i in range(n_stocks):
        lvl = np.exp(rng.normal(3.3, 0.6))
        for m in months:
            lvl *= np.exp(rng.normal(0.005, 0.07))
            prc = round(lvl, 2) * (-1 if rng.random() < 0.08 else 1)
            rows.append((cus[i], m.end_time.date().isoformat(), prc))
    pd.DataFrame(rows, columns=["cusip", "date", "prc"]).to_csv(os.path.join(out, "crsp_prices.csv"), index=False)

    # analysts: cover stocks, forecast, quit with a hazard that rises with the share of high-AI stocks
    eps = rng.normal(0.8, 0.6, (n_stocks, len(qs)))
    det, allst = [], []
    for j in range(n_analysts):
        a = "%06d" % (10000 + j)
        emp = "%d" % rng.integers(1, 26)
        start = rng.integers(0, len(qs) - 8)
        skill = np.exp(rng.normal(0, 0.5))
        conf = rng.normal(0, 1)  # unobserved: also tilts the portfolio towards popular stocks
        prob = np.exp(0.6 * conf * pop)
        port = list(rng.choice(n_stocks, rng.integers(2, 15), replace=False, p=prob / prob.sum()))
        if rng.random() < 0.06:
            allst += [(a, y) for y in range(2008, 2019) if rng.random() < 0.5]
        for t in range(start, len(qs)):
            q = qs[t]
            if rng.random() < 0.15 and len(port) > 2:
                port.pop(rng.integers(len(port)))
            if rng.random() < 0.2:
                c = int(rng.choice(n_stocks, p=prob / prob.sum()))
                if c not in port:
                    port.append(c)
            for i in port:
                day = q.start_time + pd.Timedelta(days=int(rng.integers(0, 80)))
                fped = q.end_time.date().isoformat()
                act = round(eps[i, t], 2)
                actd = (q.end_time + pd.Timedelta(days=int(rng.integers(20, 45)))).date().isoformat()
                if rng.random() < 0.03:
                    act, actd = "", ""
                val = round(eps[i, t] + rng.normal(0, 0.15 * skill), 2)
                det.append((tick[i], cus[i], a, emp, "6", val, fped, day.date().isoformat(), act, actd))
                if rng.random() < 0.3:
                    det.append((tick[i], cus[i], a, emp, "1", round(4 * eps[i, t], 2), "%d-12-31" % q.year,
                                day.date().isoformat(), "", ""))
            share = np.mean([high.get((tick[i], str(q)), 0.0) for i in port])
            h = 1 / (1 + np.exp(-(-3.6 + 1.8 * share - 0.4 * conf)))
            if t < len(qs) - 1 and rng.random() < h:
                break
    cols = ["TICKER", "CUSIP", "ANALYS", "ESTIMATOR", "FPI", "VALUE", "FPEDATS", "ANNDATS", "ACTUAL", "ANNDATS_ACT"]
    pd.DataFrame(det, columns=cols).to_csv(os.path.join(out, "ibes_det_epsus.csv"), index=False)
    pd.DataFrame(allst, columns=["analys", "year"]).to_csv(os.path.join(out, "allstars.csv"), index=False)


if __name__ == "__main__":
    make(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
