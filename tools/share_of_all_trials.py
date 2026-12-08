"""
Each condition group as a share of all interventional trials registered on ClinicalTrials.gov,
by start year.

Total registration grew from 2010 to 2025, so raw growth in a group can come from the registry
growing. This script asks the API how many interventional trials (any condition) started in each
year, and divides the group counts in results/01_trials_per_year_by_condition.csv by that total.

The group counts come from the download of 1 October 2026. The yearly totals come from the API
on the day the script runs, so the newest years can move a little between runs.

Run from the project folder:  python tools/share_of_all_trials.py
Writes results/11a_share_of_all_trials_by_year.csv, results/11b_share_growth_by_period.csv
and docs/images/share_of_all_trials.png.
"""

import sys
import time
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pipeline.fetch import get_json, search_params  # noqa: E402

EARLY, LATE = range(2010, 2013), range(2023, 2026)   # same periods as the README findings


def all_interventional(year):
    """Number of interventional trials, any condition, that started in this year."""
    params = search_params(f"{year}-01-01", f"{year}-12-31")
    del params["query.cond"]
    params["pageSize"] = 1
    return get_json(params)["totalCount"]


def main():
    groups = pd.read_csv(ROOT / "results" / "01_trials_per_year_by_condition.csv")
    totals = []
    for year in sorted(groups["start_year"].unique()):
        totals.append({"start_year": year, "all_interventional": all_interventional(int(year))})
        time.sleep(0.3)   # be polite to the server
    totals = pd.DataFrame(totals)
    assert (totals["all_interventional"] > 0).all(), "the API returned an empty year"

    yearly = groups.merge(totals, on="start_year")
    yearly["share_pct"] = (100 * yearly["trials"] / yearly["all_interventional"]).round(3)
    yearly.to_csv(ROOT / "results" / "11a_share_of_all_trials_by_year.csv", index=False)

    rows = []
    for group, g in yearly.groupby("condition_group"):
        early, late = g[g["start_year"].isin(EARLY)], g[g["start_year"].isin(LATE)]
        share_early = 100 * early["trials"].sum() / early["all_interventional"].sum()
        share_late = 100 * late["trials"].sum() / late["all_interventional"].sum()
        rows.append({"condition_group": group,
                     "trials_2010_12": early["trials"].sum(), "trials_2023_25": late["trials"].sum(),
                     "count_growth": round(late["trials"].sum() / early["trials"].sum(), 2),
                     "share_2010_12_pct": round(share_early, 2), "share_2023_25_pct": round(share_late, 2),
                     "share_growth": round(share_late / share_early, 2)})
    periods = pd.DataFrame(rows).sort_values("share_growth", ascending=False)
    periods.to_csv(ROOT / "results" / "11b_share_growth_by_period.csv", index=False)
    registry_growth = (totals[totals["start_year"].isin(LATE)]["all_interventional"].sum()
                       / totals[totals["start_year"].isin(EARLY)]["all_interventional"].sum())
    print(f"All interventional trials grew {registry_growth:.2f} times from 2010-12 to 2023-25.")
    print(periods.to_string(index=False))

    fig, ax = plt.subplots(figsize=(9, 5))
    for group, g in yearly.groupby("condition_group"):
        ax.plot(g["start_year"], g["share_pct"], marker="o", markersize=3, label=group)
    ax.set(title="Mental health trials as a share of all interventional trials, by start year",
           xlabel="Start year", ylabel="% of all interventional trials that year")
    ax.legend(fontsize=8, ncol=2, frameon=False)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "images" / "share_of_all_trials.png", dpi=150)


if __name__ == "__main__":
    main()
