# Methodology

This page holds the method details, the grouping rules and the validation checks. The README gives the summary.

## Data source and search

The source is the ClinicalTrials.gov API (version 2), from the U.S. National Library of Medicine. The download was made on 1 October 2026.

The search used `query.cond` with these terms: depression OR anxiety OR PTSD OR "bipolar disorder" OR schizophrenia OR psychosis OR "substance use disorder" OR "obsessive-compulsive disorder" OR "eating disorder" OR "anorexia nervosa" OR "bulimia nervosa" OR "binge eating disorder". The study type was interventional. The start date range was 2010-01-01 to 2025-12-31.

The search returned 18,357 studies. The number of records downloaded matched the API's reported total.

The analysis set is 14,724 of the 18,357 trials (80%). These trials list at least one grouped condition. The other 3,633 trials list only ungrouped conditions, such as pain, insomnia, healthy volunteers, or generic labels such as "Mental Disorder".

The registry is updated daily. A new download gives slightly different numbers. All results in this project refer to the 1 October 2026 download.

The raw download (`trials_raw.json`) and the database (`trials.db`) are not stored in the repository because they are large. Run `notebooks/01_trials_pipeline.ipynb` to rebuild them.

## Scope

The analysis covers interventional trials that started between 2010 and 2025, for eight DSM-5-aligned condition groups: depression, anxiety, OCD, PTSD, bipolar disorder, schizophrenia and psychosis, substance use, and eating disorders.

OCD and PTSD are separate groups because DSM-5 moved them out of the anxiety disorders. Conditions that the search was not designed to capture, such as ADHD, autism or dementia, are out of scope. They stay out of scope even when they appear in a matched trial.

## Condition grouping

Each trial lists one or more conditions as free text. The rules in `src/pipeline/rules.py` assign each listed condition to a group with keyword patterns. The patterns are in the `GROUPS` dictionary at the top of that file.

The rules work in three steps:

1. Exclusions are checked first. Conditions that share a keyword but are not psychiatric are left ungrouped. These are respiratory or CNS depression, pre-, peri- or postoperative, dental or procedural anxiety, kinesiophobia, and traumatic brain injury.
2. The first matching group wins. A condition such as "Depression and Anxiety" counts under Depression. Bipolar disorder is checked before Depression, so "Bipolar Depression" counts as bipolar disorder.
3. A trial can belong to several groups if it lists several conditions. Trial counts by group add up to more than the total. Do not add the group counts together.

The condition rows per group are these. Depression has 7,713 rows. Anxiety has 4,661. Schizophrenia and psychosis have 3,021. PTSD has 1,826. Substance use has 1,383. Bipolar disorder has 965. Eating disorders have 927. OCD has 449. The ungrouped rows, labelled Other, number 19,691.

Fixes after checking the most common ungrouped conditions:

PTSD now matches "Post Traumatic" written with a space or a hyphen. Psychosis matches whole words only, so "Psychosocial" no longer matches. OCD no longer uses "compulsive", which matched unrelated conditions. Anxiety excludes pre-, peri- and postoperative anxiety (in either word order), dental and procedural anxiety, and kinesiophobia (fear of movement in pain rehabilitation). Substance use narrows "alcohol" to use-disorder terms, so "Alcohol Aftereffects" no longer matches. Eating disorders add "disordered eating", ARFID written out in full ("avoidant restrictive food intake disorder") and "feeding disorder of infancy". These were found during validation.

Fixes found by a text classifier (`notebooks/02_machine_learning.ipynb`, part F) changed the group of 286 condition rows. Bipolar disorder is now checked before Depression. Before this change, "Bipolar Depression" (118 trials) and similar names were counted as Depression. That left 139 trials outside the Bipolar group. The rule now also matches "Bi-Polar". PTSD matches MeSH-style word order ("Stress Disorders, Traumatic", "Stress Disorder, Acute") and "Post - Traumatic" with spaces. Substance use adds "Alcohol-Related Disorders", "Alcohol-abuse", "Alcohol Withdrawal", and drug, cannabis, amphetamine, benzodiazepine and inhalant use or abuse. Eating disorders add "Eating, Binge" and ARFID written with a slash.

The fixes grew the analysis set from 14,713 to 14,724 trials. The headline results barely moved. Bipolar growth changed from 1.17 to 1.20 times. Tobacco and nicotine use stay out of scope, because the search did not target them.

The following stay in Other. Generic labels such as "Mental Disorder" and "Mood Disorders" stay in Other. Co-occurring conditions such as pain, insomnia, stress and obesity stay in Other. Suicide or self-harm is a separate yes or no flag in the weekly refresh (see `docs/v2-condition-groups.md`). Conditions outside the search scope stay in Other.

`tools/mesh_comparison.py` groups each trial by its MeSH terms from the API (`conditionBrowseModule`, leaf terms only) and compares the result with the keyword rules. Agreement per group (both divided by either) is 84% to 95%. It is lowest for anxiety (84.0%) and substance use (83.8%). 644 analysed trials have no MeSH term. The registry also adds MeSH terms that the trial did not name, for example Anxiety Disorders on PTSD and major depression trials. Examples of each difference are in `results/12b_mesh_disagreements.csv`. The keyword rules stay as the published method.

## Treatment flag

Each intervention is checked for psychedelic and ketamine treatments.

Psychedelic and MDMA treatments are matched by substance names. These include psilocybin, MDMA, LSD, DMT, 5-MeO-DMT, ayahuasca, ibogaine and mescaline, among others. The flag also matches company drug codes, because industry trials often list only the code. Examples are COMP360, MM-120, CYB003, GH001, BPL-003, RE104 and BMND08.

Ketamine and esketamine are flagged separately. Both are already approved treatments, unlike psilocybin or MDMA.

Placebo arms named after a drug, such as "matched placebo", are excluded.

The flag found 318 ketamine or esketamine trials and 165 psychedelic or MDMA trials in scope. It removed 25 ketamine trials, mostly anaesthesia, sedation and pain studies. It also removed 7 psychedelic trials. These were healthy volunteer studies, and two cancer trials that list only the cancer as the condition, even though anxiety is the focus.

I checked the 40 most common flagged names by hand. All were genuine treatments.

## Data model

The API's nested JSON is flattened into four tables. The tables are saved as CSV and loaded into SQLite (`trials.db`).

- `trials`: one row per trial, 18,357 rows. Key columns are nct_id, title, start_date, start_year, overall_status, why_stopped, phase, enrollment, sponsor_name, sponsor_class and in_scope.
- `conditions`: one row per trial and condition, 40,636 rows. Key columns are nct_id, condition and condition_group.
- `interventions`: one row per trial and treatment, 32,628 rows. Key columns are nct_id, intervention_type, intervention_name and psychedelic_class.
- `sites`: one row per trial and country, 20,028 rows. Key columns are nct_id and country.

All queries count `DISTINCT nct_id`, because joins repeat trials that have several conditions, treatments or countries.

## Validation

The validation compares the pipeline counts with searches on the ClinicalTrials.gov website. The website searches used a condition, the Interventional filter and a start year. They ran on 1 October 2026.

For schizophrenia and psychosis in 2020, the pipeline counted 121 trials and the website counted 121. The result is an exact match.

For PTSD in 2022, the pipeline counted 143 trials and the website counted 149. This is 96%. The website expands "PTSD" to related terms, such as subclinical PTSD.

For eating disorders in 2024, the pipeline counted 70 trials and the website counted 154. The check is described below.

The eating disorder check downloaded the 154 trials from the website and compared the trial IDs. 67 of the 154 were matched. 67 were not in the download, because the search used exact phrases. Most of these are obesity, weight, diet and metabolic studies, which the website's synonym expansion links to "eating disorder". 20 were in the data but were correctly not grouped as eating disorders. The check also found three wordings that the rules missed: disordered eating, ARFID written out in full, and feeding disorder of infancy. After these were added, all 67 genuine eating disorder trials on the website were captured. The count of 70 includes 3 trials that the website search does not return.

## Method checks

Two checks on the published results were added in November 2026. Both use the 1 October 2026 download. The published numbers did not change.

The first check ends the window in 2024 (`sql/08_sensitivity_end_2024.sql`). Trials that started in 2025 are still being registered and updated, so 2025 counts may be low. Measuring growth from 2010 to 2012 against 2022 to 2024, instead of 2023 to 2025, keeps every conclusion. Anxiety grows 5.3 times (5.7 times to 2025). Eating disorders grow 3.4 times, substance use 3.4 times, depression 2.3 times, schizophrenia 1.2 times and bipolar disorder 1.3 times. OCD and PTSD (2.1 and 2.0 times) swap places, and no other group changes rank. Single-year comparisons also hold with 2024 as the end year. Drug trials go from 277 to 240, behavioural trials from 203 to 695, and device trials from 27 to 252. The drug share goes from 44% to 15%, and the industry share from 24% to 8%. 2025 has as many trials as 2024 (1,453 each), so the late-registration effect is small so far.

The second check covers trials with Unknown status (`sql/09_stop_rates_unknown_status.sql`). 2,107 analysed trials (14%) have Unknown status. ClinicalTrials.gov assigns this status when a record has not been verified for two years past its completion date. The published stop rates leave these trials out. They use only completed, terminated, withdrawn and suspended trials. That is 12.8% of 9,975 trials. If every Unknown trial counts as completed, the stop rate is a lower bound of 10.5%. If every one counts as stopped, the stop rate is an upper bound of 28.0%.

Academic sponsors hold 1,889 of the 2,107 Unknown trials. Industry holds 89. The industry and academic comparison therefore depends on this choice. Under the published rule, industry stops more often (15.9% against 12.3%). The lower bound gives the same order (14.9% against 10.0%). The upper bound does not (21.2% against 29.0%). The headline rates use the published rule. The industry and academic gap is a finding about reported outcomes. Academic trials leave far more records unverified.

Unknown status depends on where a trial runs (`tools/unknown_status_by_site.py`). 294 of 6,442 trials with a US site (4.6%) have Unknown status. 1,514 of 7,372 trials with sites outside the US only (20.5%) have it, and 299 of 910 trials with no site listed (32.9%). US law (FDAAA 801) requires some trials to keep their records current, and this is a likely cause. This analysis does not test that cause.

## Results reporting

`tools/results_reporting.py` reads three fields from the 1 October 2026 download. The tables do not keep these fields: `hasResults`, the primary completion date, and the date that results were first submitted. The script writes `results/10_results_reporting.csv`. It counts the 8,230 completed trials in the analysis set with a primary completion date on or before 30 September 2025. Each of these trials had at least one year to report.

27% of these trials posted results. The rate is 75% for US federal trials, 52% for company trials, 22% for university and hospital trials, and 2% for trials sponsored by other governments.

A US site makes the biggest difference. 49% of trials with a US site posted results, against 7% of trials without one. With a US site, companies posted for 61% of trials and universities and hospitals for 43%.

Results usually arrive after the one-year mark. Among trials that posted, the median time from primary completion to submission was 13.0 months. Only 11% of all completed trials submitted within 12 months.

US law requires results within one year of primary completion only for "applicable clinical trials". These are certain trials of drugs, biologics and devices, generally with a US site. The deadline can be extended by up to two years ([NIH summary of the 2016 final rule, 42 CFR Part 11](https://www.nih.gov/node/31996)). Behavioural trials and most trials run outside the US are not covered. These figures are therefore reporting rates, not compliance rates. Finding which trials are applicable would need fields that this project does not use.

## Machine learning

`notebooks/02_machine_learning.ipynb` applies scikit-learn to the clean tables. All three parts are exploratory. The notebook sets `SEED = 42` for every model, split, cross-validation and permutation step that uses randomness.

Part F checks the grouping rules. A text classifier used TF-IDF word and character n-grams with logistic regression, and 5-fold cross-validation. It learned the rule-based groups from condition names alone. On the first run it agreed with the rules on 98.5% of 7,531 distinct names. Its 116 disagreements were deliberate exclusions (for example, dental anxiety), model errors (for example, "MDD" and "healthy eating"), and genuine rule gaps. The gaps were fixed in the pipeline (see Condition grouping above). With the current rules it agrees on 98.4%, with 117 disagreements. The most important gap, a rule-order problem that affected 139 bipolar trials, came from one low-frequency disagreement.

Part G predicts which trials were terminated. Logistic regression, gradient boosting and a neural network (MLP) were trained on registration details. These were phase, sponsor type, start year, condition groups, treatment types and countries. Preprocessing ran inside a pipeline (`ColumnTransformer`, `OneHotEncoder`, `SimpleImputer`). The split was 80/20 and stratified. The tuning used 5-fold cross-validation. Logistic regression and gradient boosting used balanced class weights. The neural network did not. Only 8% of the 9,473 completed or terminated trials were terminated.

On the test set, the baseline model had a ROC AUC of 0.50 and an average precision of 0.08. Logistic regression had a ROC AUC of 0.65 and an average precision of 0.14. Gradient boosting had a ROC AUC of 0.66 and an average precision of 0.14. The neural network had a ROC AUC of 0.67 and an average precision of 0.15.

Termination is only weakly predictable from registration details, and all three models tied. Drug treatments, later-phase designs and a US site went with more terminations. Behavioural treatments went with fewer. Part of the US effect is probably under-reporting elsewhere.

Leakage check: adding enrollment raised the ROC AUC to 0.81. For ended trials, enrollment is the actual number enrolled. The median was 17 for terminated trials and 71 for completed trials. It reveals the outcome rather than predicting it, so it is excluded.

Extra checks (`tools/termination_model_checks.py`, same features and best gradient boosting settings). A time split trained on trials that started in 2018 or earlier and tested on trials that started in 2019 or later (4,458 trials, 6.8% terminated). It gave a ROC AUC of 0.69 and an average precision of 0.13, against a baseline of 0.07. The model therefore holds on newer trials. Trials that started recently and have already ended are mostly short trials, so this test set is not a fair sample of all later trials. The calibration plot shows that the predicted probabilities are much too high: the mean prediction is 42% and the real rate is about 8%. This comes from the balanced class weights. Use the scores to rank trials, not as probabilities. Results are in `results/ml/G_time_split.csv`.

![Precision-recall and calibration](images/ml/G_calibration_pr.png)

![Stopped-early models](images/ml/stopped_early.png)

Part H finds topics in trial titles. The method is non-negative matrix factorisation (NMF) on title text, with condition names removed. It found 16 treatment topics. Virtual reality grew fastest, from 0.5% of trials in 2010 to 2012 to 5.2% in 2023 to 2025. Pain and procedure-related studies grew from 2.3% to 4.9%. Guided self-help, online and mobile approaches grew from 3.0% to 5.0%. Drug-development wording (tolerability, pharmacokinetics, adjunctive) fell from 9.6% to 4.1%. Psychedelic trials are too few to form their own topic, so the keyword flag remains the better way to track them.

![Title topics](images/ml/title_topics.png)

Part H4 applies the same method to intervention names. Virtual reality rose from 0.2% to 4.4% of trials. A sensitivity check (`tools/intervention_topic_sensitivity.py`, written up in [docs/intervention-topic-checks.md](intervention-topic-checks.md)) refit the model with other topic counts, seeds, thresholds and preprocessing. It compared the results with keyword counts. The rise in virtual reality, music and sham-controlled stimulation trials held in every run. The app, internet CBT and mindfulness topics did not hold, so their sizes are not reported.

The results tables are in `results/ml/`.

## Weekly refresh on AWS

![AWS architecture](architecture.svg)

Every number in the README comes from the 1 October 2026 download and stays fixed. A separate weekly job on AWS downloads the same search again. The app can then show how the registry has changed since then.

The download, cleaning, condition grouping and drug flags from the notebook (parts B and C) are in `src/pipeline/`. This code is plain Python with no third-party packages, except pyarrow for the Parquet files. pyarrow comes from the AWS SDK for pandas Lambda layer. Rebuilt from the 1 October 2026 download, the code reproduces all four tables in `data/powerbi/` value for value (`tools/check_against_published.py`). A GitHub Actions workflow (`.github/workflows/check-published.yml`) runs the same check on a 200-study extract of the download (`tests/fixtures/`) for every pull request.

`template.yaml` is an AWS SAM template. EventBridge Scheduler runs the Lambda function every Monday at 06:00 Toronto time. Each run saves the raw API pages, the four tables and a counts file to its own dated folder in S3. The run checks that every study the API reported was downloaded. It refuses a snapshot that lost more than 10% of trials since the last one. A failed run sends an email through CloudWatch and SNS. A CloudWatch dashboard charts each run's trial counts, run time and errors.

The `athena/` folder holds 11 of the queries in `sql/`, rewritten for Amazon Athena. Each run also writes the four tables as Parquet to S3 (1.8 MB in all). Glue Data Catalog tables point Athena at them. A second Glue database holds the published tables, so the same queries run on either. On the published tables, all 11 match `results/` (`tools/run_athena.py --compare`). An Athena workgroup caps each query at 100 MB scanned.

After each refresh, a second Lambda function (`src/pipeline/load_rds.py`) replaces the `trials`, `conditions`, `interventions` and `sites` tables in PostgreSQL. It also adds a `snapshot_counts` history, in one transaction. It runs inside the database's VPC, reads S3 through a gateway endpoint and signs in with an IAM token. Power BI connects as a read-only user from one home IP address.

A third Lambda function runs every Monday at 06:30 Toronto time. It downloads Health Canada's Clinical Trials Database API and keeps the mental health trials. On the 31 October 2026 download, 257 of 9,757 trials remained after the HC_EXCLUDE step. It uses the same condition rules. The tables go to S3, Athena and PostgreSQL, and the app's Health Canada page shows them. Details are in `docs/health-canada.md`.

`tools/classify_why_stopped.py` runs from a PC, not from the weekly job. It sends the free-text reasons that trials stopped to Amazon Nova Micro on Amazon Bedrock. The model sorts them into 11 categories, next to the keyword groups from `sql/05b_why_stopped_grouped.sql`. Details are in `docs/why-stopped-bedrock.md`.

`data/baseline/counts_2026-10-01.csv` holds the published counts in the same format. Each refresh can be compared with it. The app's Latest refresh page, in the Weekly updates menu, shows the newest counts beside the published ones. It covers trials that started 2010 to 2025. It lists trials that start after 2025 separately, because many of those start dates are still estimates.

The v2 condition groups (November 2026) add a second search. It covers ADHD, autism spectrum, personality disorders and gambling and gaming disorders. Every trial also gets a suicide or self-harm flag. The first search and the published counts did not change. Each trial carries a `scope` of `core` (the published analysis) or `extended`. Details are in `docs/v2-condition-groups.md`.

Setup steps for a personal AWS account are in `docs/aws-setup.md`.

## Diagrams

The diagrams were made with [Archify](https://github.com/tt-a1i/archify). Click an image to open the interactive version. Each box links to the source lines that it describes.

One pipeline run shows the data flow from the download to the PostgreSQL load, with the Health Canada branch. Interactive version: https://mgoldenitz.github.io/mental-health-trials-pipeline/pipeline-run-dataflow.html

![One pipeline run](images/diagrams/pipeline-run-dataflow.svg)

Database tables shows the PostgreSQL tables, their columns and keys. Interactive version: https://mgoldenitz.github.io/mental-health-trials-pipeline/database-erd.html

![Database tables](images/diagrams/database-erd.svg)

Condition grouping rules shows the rules in `src/pipeline/rules.py`, in the order they apply. Interactive version: https://mgoldenitz.github.io/mental-health-trials-pipeline/condition-rules-tree.html

<a href="https://mgoldenitz.github.io/mental-health-trials-pipeline/condition-rules-tree.html"><img src="images/diagrams/condition-rules-tree.svg" alt="Condition grouping rules" width="420"></a>

Trial status lifecycle shows the registry statuses and the outcome group each one gets. Interactive version: https://mgoldenitz.github.io/mental-health-trials-pipeline/trial-status-lifecycle.html

![Trial status lifecycle](images/diagrams/trial-status-lifecycle.svg)
