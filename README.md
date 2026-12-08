# Mental Health Clinical Trials Pipeline

Live app: [mh-trials-tracker.streamlit.app](https://mh-trials-tracker.streamlit.app). Search and filter the trials interactively there.

A scheduled GitHub Actions workflow (`.github/workflows/keep-app-awake.yml`) opens the app every 6 hours. Streamlit Community Cloud would otherwise put it to sleep.

How has mental health treatment research changed? This project analyses interventional clinical trials registered on ClinicalTrials.gov, 2010 to 2025.

![Overview page of the Power BI dashboard](docs/images/overview.png)

## Key findings

The analysis covers 14,724 interventional trials. These trials started 2010 to 2025 and list at least one of eight DSM-5-aligned conditions.

Research on more prevalent disorders grew faster than research on less prevalent mental illness. Comparing 2010 to 2012 with 2023 to 2025, anxiety trials grew 5.7 times (267 to 1,535). Eating disorders grew 3.6 times (56 to 201), substance use 3.5 times (84 to 296) and depression 2.5 times (789 to 1,955). Schizophrenia and bipolar disorder grew only 1.2 times (399 to 464, and 148 to 178). The counts are sums of the yearly counts in `results/01_trials_per_year_by_condition.csv`.

All interventional trials on ClinicalTrials.gov grew 2.15 times over the same years. As a share of all trials, anxiety went from 0.63% to 1.67% (2.7 times) and depression from 1.85% to 2.13%. Schizophrenia went from 0.94% to 0.51% and bipolar disorder from 0.35% to 0.19%, so their share fell by almost half. See `results/11b_share_growth_by_period.csv` and `docs/images/share_of_all_trials.png`. The group counts come from the 1 October 2026 download. The totals come from the API on the day `tools/share_of_all_trials.py` runs.

Non-drug treatments now dominate. Drug trials stayed roughly level (277 in 2010, 251 in 2025). Behavioural trials grew 3.4 times (203 to 691) and device trials 10 times (27 to 272). The growth came from brain stimulation (TMS, tDCS) and virtual reality. Drugs fell from 44% to 15% of treatment types.

Universities and hospitals now sponsor nearly 9 in 10 trials. Industry trials halved from 2010 to 2015 (134 to 69), then recovered to 126 by 2025. Academic trials grew 3.5 times (366 to 1,269). Industry's share fell from 24% to 9%.

Industry and academia stop trials for different reasons. Industry trials stop early more often (15.9% against 12.3%). Business decisions cause 27% of their stated reasons, and lack of efficacy causes 17%. Academic trials stop because of recruitment (29%), funding (19%) and COVID-19 (14%). Safety was the stated reason in fewer than 1% of cases.

Psychedelic trials surged after 2020. 80% of the 165 psychedelic and MDMA trials started in 2021 or later. They have overtaken ketamine trials since 2023. Universities led the surge, but industry is overrepresented. It sponsors 23% of recent psychedelic trials, against about 9% of all trials.

Canada ranks second. 1,020 trials (6.9%) include a Canadian site. In this registry, only the United States has more (6,442 trials, 43.8%). Canada has roughly 25 trials per million people, against about 19 in the US. Toronto's CAMH is a top-5 sponsor in four condition groups.

Trial termination is hard to predict. Machine learning models predicted which trials would be terminated only modestly better than chance (best ROC AUC 0.67). Topic modelling of trial titles showed virtual reality rising from 0.5% to 5.2% of trials. See the Machine learning section of `docs/methodology.md`.

COVID-19 left a clear mark. In 2020, seven of eight condition groups started fewer trials. In 2021, all eight rose. Anxiety trials stepped up in 2021 and stayed higher. COVID-specific trials explain only a small part of that rise.

Overlap: a trial can belong to several condition groups. Group counts overlap and must not be added together.

Caveats: ClinicalTrials.gov is US-based, so many trials on other continents register elsewhere. Total registration grew over this period (2.15 times), so the share figures above are more reliable than raw growth. The condition groups come from keyword rules written for this project. See `docs/methodology.md` for the rules and their validation.

## Dashboard

The Power BI report has five pages, built on the cleaned tables. A condition filter on every page limits the whole report to one condition group. The Overview page shows trials started per year by condition, with headline figures. The Treatments page shows drug, behavioural and device trials per year, and psychedelic against ketamine trials. The Sponsors & outcomes page shows the sponsor mix over time, the top 10 lead sponsors, stop rates, and why trials stop. The Canada page shows the top 10 countries, Canada's share by condition, and Canadian trials per year. The Methods & caveats page shows the data source, grouping rules, validation and limitations.

Files in `dashboard/`:

`Goldenitz_Mental_Health_Trials_Dashboard.pbix` is the Power BI file. Open it with Power BI Desktop.

`Goldenitz_Mental_Health_Trials_Dashboard.pdf` is a static copy of all five pages.

`Goldenitz_Mental_Health_Trials_Live.pbix` shows the same pages, connected to the PostgreSQL database on AWS. See Weekly refresh on AWS below. Home, then Refresh in Power BI Desktop, loads the newest weekly snapshot. A report-level filter keeps trials that started 2010 to 2025. The Health Canada tables (`hc_trials`, `hc_conditions`, `hc_drugs`, `hc_snapshot_counts`) are in its model. Text boxes that quote numbers describe the 1 October 2026 download.

The four tables the dashboard reads are in `data/powerbi/`. The notebook writes them in step C5.

![Treatments page](docs/images/treatments.png)
![Sponsors and outcomes page](docs/images/sponsors-outcomes.png)
![Canada page](docs/images/canada.png)

## Questions

The analysis asks five questions. How has the number of mental health trials changed since 2010, by condition? Which treatment types are growing: drug, behavioural, device, or psychedelic-assisted? Who sponsors the research (industry, universities, government), and has that shifted? How often do trials finish, compared with stopping early, and does that differ by sponsor type? Where does Canada fit: how many trials include a Canadian site, and in which conditions?

## Data

The source is the ClinicalTrials.gov API (version 2) from the U.S. National Library of Medicine. The download was made on 1 October 2026. It returned 18,357 studies. The analysis set is 14,724 of those trials (80%), which list at least one grouped condition. The search terms, the scope and the data model are in `docs/methodology.md`.

The raw download (`trials_raw.json`) and the database (`trials.db`) are not stored here, because they are large. Run the notebook to rebuild them.

The registry is updated daily. A new download gives slightly different numbers. All results refer to the 1 October 2026 download.

## Quick start

Use Python 3.12 or later.

1. Install the pinned packages: `python -m pip install -r requirements.txt`
2. Run the app: `streamlit run app.py`

## How to reproduce

1. Install the pinned packages (see Quick start).
2. Open `notebooks/01_trials_pipeline.ipynb` in Jupyter or Google Colab. Run the cells in order. The notebook downloads the trials and writes `data/raw/`, `data/clean/`, `data/powerbi/`, `sql/` and `results/`.
3. Open `notebooks/02_machine_learning.ipynb` and run the cells in order.
4. From Git Bash on Windows, or any Bash shell, run `./run_all.sh` from the repository root. The script checks the download, rebuilds the tables from it, runs the results reporting and sensitivity scripts, then runs ruff and pytest.
5. Open `dashboard/Goldenitz_Mental_Health_Trials_Dashboard.pbix` in Power BI Desktop, or open the PDF for a static copy.

The tests need no network access and no raw download. They run in GitHub Actions (`.github/workflows/tests.yml`) on each push.

## Repository layout

`app.py` is the Streamlit entry point. `tracker.py` and `views/` hold the shared code and the app pages.

`src/pipeline/` holds the download, cleaning, grouping and flag code. It is used by the AWS Lambda functions and by `tools/check_against_published.py`.

`notebooks/` holds the two analysis notebooks. `sql/` holds the SQL queries, and `athena/` holds the Athena versions.

`tools/` holds the command-line scripts. `tests/` holds the pytest tests. `results/` holds the output tables. `data/` holds the cleaned and published tables. `dashboard/` holds the Power BI files. `docs/` holds the method notes, the AWS setup guide and the diagrams.

`template.yaml` is the AWS SAM template for the weekly refresh.

## Weekly refresh on AWS

A weekly job on AWS downloads the same search again. The app then shows how the registry has changed since the 1 October 2026 download. The job uses Lambda, S3, EventBridge Scheduler, Athena and PostgreSQL on RDS. Details are in `docs/methodology.md` and `docs/aws-setup.md`.

![Architecture of the weekly refresh: EventBridge Scheduler runs two Lambda functions every Monday that download ClinicalTrials.gov and Health Canada into S3, a third Lambda loads each refresh into PostgreSQL on RDS for Power BI, Athena queries Parquet copies in S3, and the Streamlit app reads the latest counts](docs/architecture.svg)

The diagram is [docs/architecture.svg](docs/architecture.svg). A PNG copy is in `docs/architecture.png`.

## Limitations

The download is one snapshot, taken on 1 October 2026. The registry changes daily.

The condition groups come from keyword rules. A text classifier agreed with the rules on 98.4% of 7,531 distinct condition names. The 19,691 ungrouped condition rows are not analysed.

Grouping by the registry's MeSH terms gives 84% to 95% agreement with the keyword rules for each group (`results/12a_mesh_vs_keyword.csv`). 644 trials have no MeSH term. The registry also adds terms the trial did not name, for example Anxiety Disorders on PTSD trials.

2,107 of the 14,724 analysed trials (14%) have Unknown status. Academic sponsors hold 1,889 of them, and industry holds 89 (`results/09_stop_rates_unknown_status.csv`). The published stop rates leave these trials out.

Unknown status is much more common outside the US. 4.6% of trials with a US site have Unknown status. For trials with sites outside the US only, the figure is 20.5%. For trials with no site listed, it is 32.9% (`results/13_unknown_status_by_us_site.csv`). A likely cause is that US law requires some trials to update their records.

Trials that started in 2025 may still be registered and updated, so their counts may be low. The window check that ends in 2024 keeps every conclusion (`sql/08_sensitivity_end_2024.sql`).

The results reporting figures are reporting rates, not compliance rates. US law covers only some trials (see `docs/methodology.md`).

Termination is only weakly predictable from registration details. The best model reached a test ROC AUC of 0.67.

## Future work

The live Streamlit app does not read the weekly AWS refresh yet. Its Latest refresh, Health Canada and new groups pages show "not connected yet" when no AWS secrets are set (`views/latest_refresh.py`, `views/health_canada.py`, `views/new_groups.py`).

## Project status

The download, cleaning and condition grouping are complete. The four tables are loaded into SQLite. The SQL analysis (13 queries in `sql/`, results in `results/`) is complete. The results were validated against ClinicalTrials.gov website searches.

The Power BI dashboard has five pages, and the PDF copy and `.pbix` files are in `dashboard/`. A live Power BI report reads the weekly PostgreSQL refresh (`dashboard/Goldenitz_Mental_Health_Trials_Live.pbix`).

The machine learning work covers rule checking, termination prediction and title topics (`notebooks/02_machine_learning.ipynb`).

The weekly refresh runs on AWS with Lambda, S3 and EventBridge Scheduler. The SQL runs on Parquet files in S3 through Athena. On 31 October 2026, all 11 Athena queries matched `results/`.

The v2 condition groups (ADHD, autism spectrum, personality disorders, gambling and gaming disorders, and a suicide or self-harm flag) were deployed on 2 November 2026.

The method checks (window ending 2024, and stop rates with Unknown-status trials) and the results reporting by sponsor type and US site are complete.

## Licence

The code is MIT (see `LICENSE`). Each data source keeps its own licence and terms: ClinicalTrials.gov (U.S. National Library of Medicine) and the Health Canada Clinical Trials Database.

Data: ClinicalTrials.gov, U.S. National Library of Medicine
