"""
Compare the keyword condition groups with groups built from MeSH terms.

  python tools/mesh_comparison.py [RAW_JSON]

RAW_JSON is the 1 October 2026 download (default data/raw/trials_raw.json).
ClinicalTrials.gov maps each trial's free-text condition names to MeSH descriptors
and stores them in derivedSection.conditionBrowseModule.meshes. This script puts a
trial in a group when one of those descriptors is on the group's list below, then
compares the result, trial by trial, with the keyword groups in data/clean/conditions.csv.
Only the 14,724 analysed trials (in_scope = 1) are counted.

Writes results/12a_mesh_vs_keyword.csv (one row per group) and
results/12b_mesh_disagreements.csv (up to 15 example trials per group and direction).
"""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# MeSH descriptor names, as ClinicalTrials.gov gives them, for each keyword group.
# shortcut: matches the listed descriptors only, not every descendant in the MeSH tree;
# add a descriptor here if a new one shows up in 12b with the wrong group.
MESH_GROUPS = {
    "Bipolar disorder": {"Bipolar Disorder", "Bipolar and Related Disorders", "Cyclothymic Disorder",
                         "Mania"},
    "Depression": {"Depression", "Depressive Disorder", "Depressive Disorder, Major",
                   "Depression, Postpartum", "Depressive Disorder, Treatment-Resistant",
                   "Dysthymic Disorder", "Anhedonia", "Seasonal Affective Disorder"},
    "Anxiety": {"Anxiety", "Anxiety Disorders", "Generalized Anxiety Disorder", "Phobia, Social",
                "Panic Disorder", "Agoraphobia", "Phobic Disorders", "Phobia, Specific",
                "Anxiety, Separation", "Claustrophobia"},
    "OCD": {"Obsessive-Compulsive Disorder"},
    "PTSD": {"Stress Disorders, Post-Traumatic", "Combat Disorders", "Stress Disorders, Traumatic",
             "Stress Disorders, Traumatic, Acute"},
    "Schizophrenia & Psychosis": {"Schizophrenia", "Psychotic Disorders",
                                  "Schizophrenia Spectrum and Other Psychotic Disorders",
                                  "Schizophrenia, Treatment-Resistant", "Schizophrenia, Paranoid",
                                  "Schizophrenia, Childhood", "Schizophrenia, Catatonic",
                                  "Schizophrenia, Disorganized", "Schizotypal Personality Disorder",
                                  "Affective Disorders, Psychotic", "Paranoid Disorders"},
    "Substance use": {"Substance-Related Disorders", "Alcoholism", "Alcohol-Related Disorders",
                      "Opioid-Related Disorders", "Tobacco Use Disorder", "Marijuana Abuse",
                      "Cocaine-Related Disorders", "Amphetamine-Related Disorders",
                      "Substance Withdrawal Syndrome", "Behavior, Addictive"},
    "Eating disorders": {"Feeding and Eating Disorders", "Anorexia Nervosa", "Bulimia Nervosa",
                         "Bulimia", "Binge-Eating Disorder",
                         "Avoidant Restrictive Food Intake Disorder",
                         "Feeding and Eating Disorders of Childhood"},
}


def mesh_groups(terms):
    """Every group whose list holds one of the trial's MeSH descriptor names."""
    return {g for g, names in MESH_GROUPS.items() if names & set(terms)}


def main():
    raw = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/raw/trials_raw.json"
    trials = pd.read_csv(ROOT / "data/clean/trials.csv", keep_default_na=False, na_values=[""])
    ids = set(trials.loc[trials["in_scope"] == 1, "nct_id"])
    cond = pd.read_csv(ROOT / "data/clean/conditions.csv", keep_default_na=False, na_values=[""])
    cond = cond[cond["nct_id"].isin(ids)]
    keyword = cond.groupby("nct_id")["condition_group"].apply(set).to_dict()
    names = cond.groupby("nct_id")["condition"].apply(lambda s: "; ".join(s)).to_dict()

    mesh, mesh_terms = {}, {}
    for study in json.loads(raw.read_text(encoding="utf-8")):
        nct = study["protocolSection"]["identificationModule"]["nctId"]
        if nct in ids:
            terms = [m["term"] for m in study.get("derivedSection", {})
                     .get("conditionBrowseModule", {}).get("meshes", [])]
            mesh[nct], mesh_terms[nct] = mesh_groups(terms), "; ".join(terms)
    assert set(mesh) == ids, "every analysed trial must be in the download"
    no_mesh = sum(1 for n in ids if not mesh_terms[n])

    rows, examples = [], []
    for g in MESH_GROUPS:
        kw = {n for n in ids if g in keyword.get(n, set())}
        me = {n for n in ids if g in mesh[n]}
        both = kw & me
        rows.append({"condition_group": g, "keyword_trials": len(kw), "mesh_trials": len(me),
                     "both": len(both), "keyword_only": len(kw - me), "mesh_only": len(me - kw),
                     "agreement_pct": round(100 * len(both) / len(kw | me), 1) if kw | me else None})
        for side, only in (("keyword_only", kw - me), ("mesh_only", me - kw)):
            for n in sorted(only)[:15]:
                examples.append({"condition_group": g, "side": side, "nct_id": n,
                                 "condition_names": names.get(n, ""), "mesh_terms": mesh_terms[n]})

    out = pd.DataFrame(rows)
    assert (out["both"] + out["keyword_only"] == out["keyword_trials"]).all()
    out.to_csv(ROOT / "results/12a_mesh_vs_keyword.csv", index=False)
    pd.DataFrame(examples).to_csv(ROOT / "results/12b_mesh_disagreements.csv", index=False)
    print(f"{len(ids)} trials, {no_mesh} with no MeSH term")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
