"""
How often trials have Unknown status, split by whether they list a US site.

  python tools/unknown_status_by_site.py

ClinicalTrials.gov marks a trial Unknown when its record has not been verified for
two years past its completion date. US law (FDAAA 801) makes sponsors of many US trials
keep their records up to date, so Unknown status should be rarer for trials with a US site.
Uses the 14,724 analysed trials (in_scope = 1) in data/clean/ and writes
results/13_unknown_status_by_us_site.csv.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return pd.read_csv(ROOT / f"data/clean/{name}.csv", keep_default_na=False, na_values=[""])


def main():
    trials = read("trials")
    trials = trials[trials["in_scope"] == 1]
    sites = read("sites")
    us = set(sites.loc[sites["country"] == "United States", "nct_id"])
    listed = set(sites["nct_id"])
    trials = trials.assign(site=trials["nct_id"].map(
        lambda n: "US site" if n in us else ("Sites outside the US only" if n in listed else "No site listed")))

    out = (trials.groupby("site")
           .agg(trials=("nct_id", "size"), unknown_status=("overall_status", lambda s: (s == "UNKNOWN").sum()))
           .reset_index())
    out["pct_unknown"] = (100 * out["unknown_status"] / out["trials"]).round(1)
    assert out["trials"].sum() == len(trials)
    out.to_csv(ROOT / "results/13_unknown_status_by_us_site.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
