"""Step 2: did California's $20 fast-food minimum wage (in force 1 April 2024) change fast-food employment?

    ./venv/bin/python analysis.py

Outcome: log of average monthly private employment per quarter, by state (QCEW). California is the one treated
state; the comparison is the other 50 (incl. DC). For each quarter t, the event-study estimate is
    beta_t = [CA - comparison]_t - [CA - comparison]_(same quarter of the reference year)
with the reference year Q4 2022 - Q3 2023 (it ends just before the law was signed on 28 Sep 2023). Comparing
each quarter with the same quarter of the reference year removes seasonality that differs between states.

Estimators
  DiD          comparison = plain average of the other states' log employment
  Synthetic    comparison = weighted average of other states chosen to track California before the law
  Triple diff  fast-food DiD minus the same DiD for full-service restaurants (not covered by the law)
  First stage  the same DiD for average weekly wages: did pay actually go up?
Inference: one treated state means ordinary standard errors don't apply, so every estimate is re-run with each
other state pretending to be the treated one (placebo-in-space); the p-value is California's rank.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

HERE = Path(__file__).parent
CA = "06000"
REF = ["2022Q4", "2023Q1", "2023Q2", "2023Q3"]
ANTICIPATION = ["2023Q4", "2024Q1"]                        # signed, not yet in force
POST = ["2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1"]
PRE_FIT = [f"{y}Q{q}" for y in range(2019, 2024) for q in range(1, 5)][:-1]   # 2019Q1-2023Q3 for the synthetic fit


def load():
    d = pd.read_csv(HERE / "data" / "qcew_restaurants.csv", dtype={"area_fips": str, "industry_code": str})
    d["quarter"] = d["year"].astype(str) + "Q" + d["qtr"].astype(str)
    d["emp"] = d[["month1_emplvl", "month2_emplvl", "month3_emplvl"]].mean(axis=1)
    d["industry"] = d["industry_code"].map({"722513": "limited_service", "722511": "full_service"})
    return d


def wide(d, industry, col):
    """quarters x states matrix of log(col)."""
    return np.log(d[d["industry"] == industry].pivot(index="quarter", columns="area_fips", values=col).sort_index())


def deseason(y):
    """Subtract each state's same-quarter value in the reference year: removes level and seasonality."""
    qoy = y.index.str[-1]
    ref = y.loc[REF]
    ref.index = ref.index.str[-1]
    return y - ref.loc[qoy].values


def event(y, treated, weights):
    """beta_t for one treated state against a weighted comparison (weights over the other columns)."""
    z = deseason(y)
    comp = z[weights.index] @ weights.values
    return z[treated] - comp


def equal_weights(cols, treated, exclude=()):
    donors = [c for c in cols if c != treated and c not in exclude]
    return pd.Series(1 / len(donors), index=donors)


def synth_weights(y, treated, exclude=()):
    """Non-negative weights summing to 1 that make the comparison track the treated state over 2019Q1-2023Q3."""
    z = deseason(y)
    donors = [c for c in z.columns if c != treated and c not in exclude]
    X, t = z.loc[PRE_FIT, donors].values, z.loc[PRE_FIT, treated].values
    loss = lambda w: ((t - X @ w) ** 2).sum()
    n = len(donors)
    res = minimize(loss, np.full(n, 1 / n), method="SLSQP", bounds=[(0, 1)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}], options={"maxiter": 500, "ftol": 1e-12})
    return pd.Series(np.clip(res.x, 0, None) / np.clip(res.x, 0, None).sum(), index=donors)


def post_mean(b):
    return float(b.loc[POST].mean())


def rmspe(b, periods):
    return float(np.sqrt((b.loc[periods] ** 2).mean()))


def placebo(y, estimator):
    """Run the estimator with every state as the 'treated' one (California dropped from their comparisons)."""
    out = {}
    for s in y.columns:
        if s == CA:
            out[s] = estimator(y, s, ())
        else:
            out[s] = estimator(y, s, (CA,))
    return out


def p_value(stats, ca_value):
    """Share of states (California included) whose estimate is at least as extreme as California's."""
    return float(np.mean([abs(v) >= abs(ca_value) - 1e-12 for v in stats.values()]))


def main():
    d = load()
    (HERE / "results").mkdir(exist_ok=True)
    ls, fs = wide(d, "limited_service", "emp"), wide(d, "full_service", "emp")
    wage_ls = wide(d, "limited_service", "avg_wkly_wage")

    did = lambda y, s, ex: event(y, s, equal_weights(y.columns, s, ex))
    syn_w = synth_weights(ls, CA)
    did_ls, did_fs, did_wage = did(ls, CA, ()), did(fs, CA, ()), did(wage_ls, CA, ())
    syn_ls = event(ls, CA, syn_w)

    # placebo-in-space distributions
    pl_paths = placebo(ls, did)
    pl_did = {s: post_mean(b) for s, b in pl_paths.items()}
    pd.DataFrame(pl_paths).to_csv(HERE / "results" / "placebo_paths.csv")
    pl_ddd = {s: post_mean(did(ls, s, () if s == CA else (CA,))) - post_mean(did(fs, s, () if s == CA else (CA,))) for s in ls.columns}
    pl_wage = {s: post_mean(b) for s, b in placebo(wage_ls, did).items()}

    def syn_ratio(y, s, ex):
        b = event(y, s, synth_weights(y, s, ex))
        return rmspe(b, POST) / rmspe(b, PRE_FIT), post_mean(b), rmspe(b, PRE_FIT)
    pl_syn = {s: syn_ratio(ls, s, () if s == CA else (CA,)) for s in ls.columns}
    ca_ratio = pl_syn[CA][0]

    pct = lambda x: 100 * (np.exp(x) - 1)
    ca_jobs_ref = float(d[(d["area_fips"] == CA) & (d["industry"] == "limited_service") & d["quarter"].isin(REF)]["emp"].mean())
    out = {
        "reference_year": REF, "post_quarters": POST,
        "california_fast_food_jobs_reference_year": ca_jobs_ref,
        "first_stage_wage_pct": pct(post_mean(did_wage)), "first_stage_p": p_value(pl_wage, post_mean(did_wage)),
        "did_pct": pct(post_mean(did_ls)), "did_p": p_value(pl_did, post_mean(did_ls)),
        "did_jobs": ca_jobs_ref * (np.exp(post_mean(did_ls)) - 1),
        "anticipation_did_pct": pct(float(did_ls.loc[ANTICIPATION].mean())),
        "full_service_did_pct": pct(post_mean(did_fs)),
        "ddd_pct": pct(post_mean(did_ls) - post_mean(did_fs)), "ddd_p": p_value(pl_ddd, pl_ddd[CA]),
        "synth_pct": pct(post_mean(syn_ls)), "synth_pre_rmspe": rmspe(syn_ls, PRE_FIT),
        "synth_ratio_p": float(np.mean([v[0] >= ca_ratio - 1e-12 for v in pl_syn.values()])),
        "synth_weights": {k: round(float(v), 4) for k, v in syn_w[syn_w > 0.005].sort_values(ascending=False).items()},
        "placebo_states": len(pl_did),
        "did_pre_2022_lead_mean_pct": pct(float(did_ls.loc[["2022Q1", "2022Q2", "2022Q3"]].mean())),
    }
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "estimates.json").write_text(json.dumps(out, indent=2) + "\n")
    pd.DataFrame({"did_limited": did_ls, "did_full": did_fs, "synth_limited": syn_ls, "did_wage": did_wage}).to_csv(HERE / "results" / "event_study.csv")
    pd.DataFrame({"did": pl_did, "ddd": pl_ddd, "wage": pl_wage, "synth_ratio": {k: v[0] for k, v in pl_syn.items()},
                  "synth_post": {k: v[1] for k, v in pl_syn.items()}}).to_csv(HERE / "results" / "placebos.csv")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
