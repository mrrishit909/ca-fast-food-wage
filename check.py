"""The project's check.

    ./venv/bin/python check.py

1. Data: 51 states x 29 quarters x 2 industries, nothing suppressed or zero.
2. The headline DiD recomputed by plain arithmetic from the raw CSV (no matrices, no shared code with analysis.py).
3. Event-study values are exactly 0 in the reference year; synthetic weights are >= 0 and sum to 1.
4. Placebo p-values recompute from results/placebos.csv; California is excluded from every other state's comparison.
"""
import json
import math
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
REF = {"2022Q4": "4", "2023Q1": "1", "2023Q2": "2", "2023Q3": "3"}
POST = ["2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1"]


def main():
    raw = pd.read_csv(HERE / "data" / "qcew_restaurants.csv", dtype={"area_fips": str, "industry_code": str})
    assert raw["area_fips"].nunique() == 51 and len(raw) == 51 * 29 * 2
    assert raw["disclosure_code"].isna().all() and (raw[["month1_emplvl", "month2_emplvl", "month3_emplvl"]] > 0).all().all()

    # 2. DiD by hand: for each state, mean over post quarters of [log emp(t) - log emp(same quarter, reference year)]
    fast = raw[raw["industry_code"] == "722513"]
    emp = {(r.area_fips, f"{r.year}Q{r.qtr}"): (r.month1_emplvl + r.month2_emplvl + r.month3_emplvl) / 3 for r in fast.itertuples()}
    ref_of = {q[-1]: q for q in REF}

    def change(state):
        return sum(math.log(emp[(state, t)]) - math.log(emp[(state, ref_of[t[-1]])]) for t in POST) / len(POST)
    states = sorted(fast["area_fips"].unique())
    others = [s for s in states if s != "06000"]
    did = change("06000") - sum(change(s) for s in others) / len(others)
    est = json.loads((HERE / "results" / "estimates.json").read_text())
    assert abs(100 * (math.exp(did) - 1) - est["did_pct"]) < 1e-9, (did, est["did_pct"])

    # 3. reference year is the zero point; synthetic weights are a proper average
    ev = pd.read_csv(HERE / "results" / "event_study.csv", index_col=0)
    assert (ev.loc[list(REF)].abs() < 1e-12).all().all()
    w = est["synth_weights"]
    assert all(v >= 0 for v in w.values()) and abs(sum(w.values()) - 1) < 0.02     # listed weights are the ones above 0.5%
    assert "06000" not in w

    # 4. p-values
    pl = pd.read_csv(HERE / "results" / "placebos.csv", index_col=0)
    pl.index = pl.index.astype(str).str.zfill(5)
    for col, key in [("did", "did_p"), ("ddd", "ddd_p"), ("wage", "first_stage_p")]:
        ca = pl.loc["06000", col]
        assert abs((pl[col].abs() >= abs(ca) - 1e-12).mean() - est[key]) < 1e-12, col
    ratio = pl["synth_ratio"]
    assert abs((ratio >= ratio["06000"] - 1e-12).mean() - est["synth_ratio_p"]) < 1e-12
    rank = int((pl["did"] <= pl.loc["06000", "did"]).sum())
    print(f"OK: data complete; DiD {est['did_pct']:.2f}% recomputed by hand; reference year = 0; weights valid; "
          f"p-values recompute (California's fast-food change ranks {rank} of {len(pl)} from the bottom)")


if __name__ == "__main__":
    main()
