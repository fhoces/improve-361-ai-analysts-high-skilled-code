"""OLS and 2SLS with fixed effects as dummies and standard errors clustered by analyst (Stata-style small-sample factor)."""
import numpy as np
import pandas as pd


def winsorize(p, cols, lo, hi):
    p = p.copy()
    for c in cols:
        a, b = np.nanpercentile(p[c].astype(float), [lo, hi])
        p[c] = p[c].clip(a, b)
    return p


def design(p, controls, fes):
    W = [np.ones(len(p))] + [p[c].astype(float).values for c in controls]
    for fe in fes:
        dm = pd.get_dummies(p[fe].astype(str), drop_first=True, dtype=float)
        W += [dm[c].values for c in dm.columns]
    return np.column_stack(W)


def resid(W, v):
    b, *_ = np.linalg.lstsq(W, v, rcond=None)
    return v - W @ b


def cluster_se(zt, u, denom, groups, n, k):
    """se of a scalar coefficient: (sum_g (sum_i zt_i u_i)^2)^(1/2) / |denom| times the small-sample factor."""
    s = pd.Series(zt * u).groupby(groups).sum().values
    G = len(s)
    c = G / (G - 1) * (n - 1) / (n - k)
    return np.sqrt(c * np.sum(s ** 2)) / abs(denom), G


def run(p, y, x, z, controls, fes, cluster, standardize):
    cols = [y, x, z, cluster] + controls + fes
    d = p.dropna(subset=cols).reset_index(drop=True)
    yv, xv, zv = d[y].astype(float).values, d[x].astype(float).values, d[z].astype(float).values
    if standardize == "both":
        yv = yv / yv.std(ddof=1)
        xv = xv / xv.std(ddof=1)
    W = design(d, controls, fes)
    k = np.linalg.matrix_rank(W) + 1
    n = len(d)
    yt, xt, zt = resid(W, yv), resid(W, xv), resid(W, zv)
    out = {"n": n, "analysts": d[cluster].nunique()}
    # OLS
    b_ols = xt @ yt / (xt @ xt)
    se_ols, G = cluster_se(xt, yt - b_ols * xt, xt @ xt, d[cluster].values, n, k)
    # first stage
    pi = zt @ xt / (zt @ zt)
    se_pi, _ = cluster_se(zt, xt - pi * zt, zt @ zt, d[cluster].values, n, k)
    # 2SLS (one endogenous, one instrument)
    b_iv = zt @ yt / (zt @ xt)
    se_iv, _ = cluster_se(zt, yt - b_iv * xt, zt @ xt, d[cluster].values, n, k)
    out.update(b_ols=b_ols, se_ols=se_ols, b_iv=b_iv, se_iv=se_iv, fs_t=pi / se_pi, fs_F=(pi / se_pi) ** 2, k=k)
    return out
