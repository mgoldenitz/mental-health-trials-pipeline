#!/usr/bin/env bash
# Rebuilds the analysis from the scripts in this repository, in order.
# Run from Git Bash on Windows, or any Bash shell, from the repository root.
#
# Step 1 is manual. The notebooks download the registry and build data/clean/,
# data/powerbi/, sql/ and results/. Run notebooks/01_trials_pipeline.ipynb first
# (it needs the internet and saves data/raw/trials_raw.json), then
# notebooks/02_machine_learning.ipynb. Open them in Jupyter or Google Colab.
#
# This script then runs the scripts that do not need the notebooks to be re-run.
set -euo pipefail

PYTHON="${PYTHON:-python}"
cd "$(dirname "$0")"

echo "1. Install the pinned packages"
"$PYTHON" -m pip install -r requirements.txt

echo "2. Check that the notebook download exists"
if [ ! -f data/raw/trials_raw.json ]; then
  echo "data/raw/trials_raw.json is missing. Run notebooks/01_trials_pipeline.ipynb first." >&2
  exit 1
fi

echo "3. Rebuild the four tables from the raw download and compare them with data/powerbi/"
(cd src && "$PYTHON" -m pipeline --raw ../data/raw/trials_raw.json --out ../out/rebuild)
"$PYTHON" tools/check_against_published.py out/rebuild

echo "4. Results on the results reporting fields (writes results/10_results_reporting.csv)"
"$PYTHON" tools/results_reporting.py data/raw/trials_raw.json

echo "5. Sensitivity checks for the intervention-name topics (writes results/ml/)"
"$PYTHON" tools/intervention_topic_sensitivity.py

echo "6. Each condition group as a share of all registered trials (needs internet; writes results/11a and 11b)"
"$PYTHON" tools/share_of_all_trials.py

echo "7. Time split, precision-recall and calibration for the stopped-early model (writes results/ml/G_time_split.csv)"
"$PYTHON" tools/termination_model_checks.py

echo "8. Condition groups from MeSH terms compared with the keyword rules (writes results/12a and 12b)"
"$PYTHON" tools/mesh_comparison.py

echo "9. Unknown status by US site (writes results/13_unknown_status_by_us_site.csv)"
"$PYTHON" tools/unknown_status_by_site.py

echo "10. Lint and tests"
"$PYTHON" -m ruff check .
"$PYTHON" -m pytest -q

echo "Done. Open the dashboard with: streamlit run app.py, or open dashboard/*.pbix in Power BI Desktop."
