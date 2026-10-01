# Did California's $20 fast-food wage cost jobs? A causal analysis

California's AB 1228 raised the minimum wage for workers at large fast-food chains to $20 an hour on 1 April 2024.
Did fast-food employment in California fall compared with what would have happened without it? This uses BLS's
Quarterly Census of Employment and Wages (QCEW), which counts nearly every job, and the standard tools for one
treated state: an event-study difference-in-differences, a synthetic control, a triple difference against
restaurants the law didn't cover, and placebo tests in which every other state takes California's place.

Build log: https://mrrishit909.github.io/projects/ca-fast-food-wage/

## Steps

| Step | File | What it does |
|---|---|---|
| 1 | `download.py` → `data/` | QCEW private-sector employment and weekly wages by state, 2019 Q1 – 2026 Q1, for limited-service (fast food, NAICS 722513) and full-service restaurants (722511) |
| 2 | `analysis.py` → `results/` | event-study DiD, synthetic control, triple difference, wage first stage; each re-run with all 50 other states as placebo "treated" units |
| 3 | `charts.py` → `charts/` | event study with the other states' spread, placebo distributions, wages |
| 4 | `check.py` | data complete; DiD recomputed by hand; reference year = 0; weights valid; p-values recompute |

## Run it

```
python3 -m venv venv && ./venv/bin/pip install pandas numpy scipy matplotlib
./venv/bin/python download.py && ./venv/bin/python analysis.py && ./venv/bin/python charts.py && ./venv/bin/python check.py
```

## Design

- **Outcome:** log of average monthly employment per quarter, by state.
- **Reference year: Q4 2022 – Q3 2023.** It ends just before the law was signed (28 Sep 2023). Each quarter is
  compared with the same quarter of the reference year, which removes seasonal patterns that differ between states.
- **After:** 2024 Q2 – 2026 Q1 (8 quarters). **Anticipation:** 2023 Q4 – 2024 Q1 (signed, not yet in force) is
  shown but not counted.
- **Inference:** with one treated state, ordinary standard errors aren't valid. Each estimate is repeated with
  every other state as the "treated" one (California removed from their comparisons). The p-value is the share of
  the 51 states with an estimate at least as large in size as California's.

## Results

| Estimate (Apr 2024 – Mar 2026 vs reference year) | California | p (51-state placebo) |
|---|---:|---:|
| Fast-food weekly wage vs other states (first stage) | **+6.3%** | 0.04 |
| Fast-food employment vs other states (DiD) | **−2.9%** (≈ −16,600 jobs) | 0.14 two-sided · 4th lowest of 51 |
| Fast-food employment vs synthetic California | −3.3% | 0.12 (post/pre fit ratio) |
| Full-service restaurants vs other states (not covered) | −2.6% | – |
| Fast food minus full-service (triple difference) | **−0.3%** | 0.84 |

- **Pay went up.** California fast-food weekly pay rose about 6% relative to other states, starting the quarter the
  law took effect. The law clearly bit.
- **Fast-food jobs fell about 3% relative to other states, but that alone isn't conclusive.** Six other states, with no
  fast-food law, show a change at least that large in either direction, and California is 4th-lowest of 51.
- **Full-service restaurants, which the law didn't cover, fell almost as much (−2.6%).** Comparing the two inside
  California leaves a −0.3% difference, indistinguishable from zero. The drop looks like a broader California
  restaurant slowdown more than something specific to fast food.
- **No pre-trend:** in 2022, before the reference year, California fast food tracked other states (leads average −0.04%).
  It dipped slightly (−0.9%) in the two quarters between signing and the start date.

**Bottom line:** the data rules out a large, fast-food-specific job loss, but it can't rule out a small one. A
loss of a few percent would look just like normal state-to-state variation, or like the full-service slowdown.

## Limits

- QCEW counts **jobs, not hours**. Cut hours would show up in weekly pay (which still rose), not in job counts.
- NAICS 722513 includes independent restaurants the law doesn't cover (it applies to chains with 60+ locations
  nationally), so any effect on covered chains is diluted.
- Full-service restaurants may have raised pay to compete for workers. If so, they're partly affected too, and the
  triple difference understates the effect.
- The synthetic California is mostly small states (Wyoming 26%, Hawaii 23%, Utah 14%, DC 14%, South Dakota,
  Texas, New Jersey). It fits the pre-period closely (0.4% error) but isn't an intuitive twin.
- Other things changed in California at the same time; this design can only compare against other states.

## Data

US Bureau of Labor Statistics, Quarterly Census of Employment and Wages, open data API
(https://data.bls.gov/cew/data/api/), private ownership, state level, NAICS 722513 and 722511, 2019 Q1 – 2026 Q1.
