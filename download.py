"""Step 1: state-level employment and wages for limited-service restaurants (fast food, NAICS 722513) and, as a
comparison industry the law didn't cover, full-service restaurants (NAICS 722511). 2019 Q1 - 2026 Q1.

    ./venv/bin/python download.py

Source: BLS Quarterly Census of Employment and Wages (QCEW) open data API, which counts nearly every job covered
by unemployment insurance. Keeps private-sector, state-level rows only -> data/qcew_restaurants.csv.
"""
import csv
import io
import ssl
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
INDUSTRIES = {"722513": "limited_service", "722511": "full_service"}
QUARTERS = [(y, q) for y in range(2019, 2027) for q in range(1, 5) if (y, q) <= (2026, 1)]
KEEP = ["area_fips", "industry_code", "year", "qtr", "disclosure_code", "qtrly_estabs", "month1_emplvl",
        "month2_emplvl", "month3_emplvl", "avg_wkly_wage"]


def fetch(year, qtr, industry):
    url = f"https://data.bls.gov/cew/data/api/{year}/{qtr}/industry/{industry}.csv"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (student research script)"})
            return urllib.request.urlopen(req, context=CTX, timeout=60).read().decode()
        except Exception:
            time.sleep(2 ** attempt)
    raise RuntimeError(url)


def main():
    rows = []
    for industry in INDUSTRIES:
        for y, q in QUARTERS:
            for r in csv.DictReader(io.StringIO(fetch(y, q, industry))):
                # own_code 5 = private sector; agglvl 58 = state x 6-digit NAICS; 72000 = Puerto Rico, 78000 = Virgin Islands
                if r["own_code"] == "5" and r["agglvl_code"] == "58" and r["area_fips"][:2] < "57":
                    rows.append({k: r[k] for k in KEEP})
            time.sleep(0.3)
    (HERE / "data").mkdir(exist_ok=True)
    with (HERE / "data" / "qcew_restaurants.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=KEEP)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows):,} state-quarter rows ({len(QUARTERS)} quarters x {len(INDUSTRIES)} industries)")


if __name__ == "__main__":
    main()
