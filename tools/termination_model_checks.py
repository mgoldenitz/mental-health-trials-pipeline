"""
Extra checks on the "stopped early" model (notebook 02, part G).

1. Time split: train on trials that started in 2018 or before, test on trials that started
   in 2019 or later. This asks "does a model built on the past work on newer trials?".
   The random 80/20 split from the notebook is run again next to it for comparison.
2. Precision-recall curve and calibration plot for both splits. Only about 8% of trials
   were terminated, so precision-recall shows more than ROC, and calibration shows whether
   the predicted probabilities can be read as real chances.

The features copy notebook 02 cell 13, and the model uses the best gradient boosting
settings found there. If you change the notebook, change this file too.

Run from the project folder:  python tools/termination_model_checks.py
Writes results/ml/G_time_split.csv and docs/images/ml/G_calibration_pr.png.
"""
import re
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from sklearn.calibration import CalibrationDisplay  # noqa: E402
from sklearn.compose import ColumnTransformer  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.metrics import PrecisionRecallDisplay, average_precision_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402
from sklearn.pipeline import Pipeline, make_pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder, StandardScaler  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
LAST_TRAIN_YEAR = 2018


def read(name):
    # keep_default_na=False so the phase value "NA" (not applicable) is not read as missing
    return pd.read_csv(ROOT / "data/clean" / f"{name}.csv", keep_default_na=False, na_values=[""])


def flags(df, col, prefix):
    out = df.assign(v=1).pivot_table(index="nct_id", columns=col, values="v", aggfunc="max")
    out.columns = [prefix + re.sub(r"[^a-z]+", "_", str(c).lower()).strip("_") for c in out.columns]
    return out


def build_features():
    """Same table as notebook 02 cell 13."""
    trials, conditions, interventions, sites = (read(n) for n in ["trials", "conditions", "interventions", "sites"])
    d = trials[(trials["in_scope"] == 1) & trials["overall_status"].isin(["COMPLETED", "TERMINATED"])].copy()
    d["terminated"] = (d["overall_status"] == "TERMINATED").astype(int)
    cond_flags = flags(conditions[conditions["condition_group"] != "Other"], "condition_group", "cond_")
    int_flags = flags(interventions, "intervention_type", "int_")
    cls = interventions.groupby("nct_id")["psychedelic_class"]
    country = sites.groupby("nct_id")["country"]
    counts = pd.DataFrame({
        "n_conditions": conditions.groupby("nct_id").size(),
        "n_interventions": interventions.groupby("nct_id").size(),
        "psychedelic": cls.apply(lambda x: (x == "Psychedelic / MDMA").any()).astype(int),
        "ketamine": cls.apply(lambda x: (x == "Ketamine / esketamine").any()).astype(int),
        "n_countries": country.nunique(),
        "us_site": country.apply(lambda x: (x == "United States").any()).astype(int),
        "canada_site": country.apply(lambda x: (x == "Canada").any()).astype(int),
    })
    d = d.set_index("nct_id").join(cond_flags).join(int_flags).join(counts)
    cat = ["phase", "sponsor_class"]
    num = ["start_year", "n_conditions", "n_interventions", "n_countries"]
    bins = list(cond_flags.columns) + list(int_flags.columns) + ["psychedelic", "ketamine", "us_site", "canada_site"]
    d[bins] = d[bins].fillna(0)
    d["phase"] = d["phase"].fillna("NA")
    return d, cat, num, bins


def model(cat, num, bins):
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30), cat),
        ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), num),
        ("bin", "passthrough", bins)])
    gb = HistGradientBoostingClassifier(class_weight="balanced", learning_rate=0.05, max_iter=200,
                                        random_state=SEED, max_depth=3, min_samples_leaf=100)
    return Pipeline([("prep", prep), ("model", gb)])


def main():
    d, cat, num, bins = build_features()
    X, y = d[cat + num + bins], d["terminated"]

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)
    early = d["start_year"] <= LAST_TRAIN_YEAR
    late = d["start_year"] > LAST_TRAIN_YEAR  # trials with no start year are left out of the time split
    splits = {
        "Random 80/20": (X_tr, X_te, y_tr, y_te),
        f"Time: train <= {LAST_TRAIN_YEAR}, test >= {LAST_TRAIN_YEAR + 1}": (X[early], X[late], y[early], y[late]),
    }
    # self-check: the time split must not share any year between train and test
    assert X[early]["start_year"].max() < X[late]["start_year"].min()

    rows, probs = [], {}
    for name, (a, b, ya, yb) in splits.items():
        p = model(cat, num, bins).fit(a, ya).predict_proba(b)[:, 1]
        probs[name] = (yb, p)
        rows.append({"split": name, "n_train": len(a), "n_test": len(b),
                     "test_terminated_pct": round(100 * yb.mean(), 1),
                     "test_roc_auc": round(roc_auc_score(yb, p), 3),
                     "test_average_precision": round(average_precision_score(yb, p), 3),
                     "mean_predicted_pct": round(100 * p.mean(), 1)})
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "results/ml/G_time_split.csv", index=False)
    print(out.to_string(index=False))

    fig, ax = plt.subplots(1, 2, figsize=(12, 5))
    for name, (yb, p) in probs.items():
        PrecisionRecallDisplay.from_predictions(yb, p, ax=ax[0], name=name)
        CalibrationDisplay.from_predictions(yb, p, n_bins=10, strategy="quantile", ax=ax[1], name=name)
    ax[0].set_title("Precision-recall (test set)")
    ax[1].set_title("Calibration (test set, 10 equal-size bins)")
    fig.tight_layout()
    fig.savefig(ROOT / "docs/images/ml/G_calibration_pr.png", dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    main()
