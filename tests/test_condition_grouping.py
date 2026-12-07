"""Regression tests for the condition grouping and treatment flag rules in src/pipeline/rules.py.

Each case below is a wording that was wrong before a fix, or a near miss that must stay out.
The README (Condition grouping) and docs/methodology.md describe the same rules.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from pipeline.rules import GROUPS, drug_class, group_of  # noqa: E402


@pytest.mark.parametrize("condition, group", [
    ("Bipolar Depression", "Bipolar disorder"),      # was counted as Depression
    ("Bi-Polar", "Bipolar disorder"),
    ("Depression and Anxiety", "Depression"),         # first matching group wins
    ("Generalized Anxiety Disorder", "Anxiety"),
    ("Post Traumatic Stress Disorder", "PTSD"),     # space and hyphen forms
    ("Post-Traumatic Stress", "PTSD"),
    ("Stress Disorders, Traumatic", "PTSD"),        # MeSH word order
    ("Psychosis", "Schizophrenia & Psychosis"),
    ("Anorexia Nervosa", "Eating disorders"),
    ("Disordered Eating", "Eating disorders"),
    ("Alcohol Use Disorder", "Substance use"),
    ("OCD", "OCD"),
])
def test_condition_is_grouped(condition, group):
    assert group_of(condition) == group


@pytest.mark.parametrize("condition", [
    "dental anxiety",                # must not count as Anxiety
    "Postoperative anxiety",
    "Anxiety, preoperative",
    "Kinesiophobia",
    "Psychosocial",                  # must not be grabbed by the psychosis rule
    "Psychosocial stress",
    "Alcohol Aftereffects",          # "alcohol" alone is not a substance use term
    "Compulsive Buying",             # "compulsive" alone is not OCD
    "Respiratory depression",        # not a mood disorder
    "Mental Disorder",               # generic label stays ungrouped
])
def test_near_miss_stays_ungrouped(condition):
    assert group_of(condition) == "Other"


def test_bipolar_is_checked_before_depression():
    names = list(GROUPS)
    assert names.index("Bipolar disorder") < names.index("Depression")


def test_missing_condition_is_ungrouped():
    assert group_of(None) == "Other"
    assert group_of("") == "Other"


@pytest.mark.parametrize("intervention, flag", [
    ("Psilocybin", "Psychedelic / MDMA"),
    ("COMP360", "Psychedelic / MDMA"),
    ("Esketamine", "Ketamine / esketamine"),
    ("Ketamine", "Ketamine / esketamine"),
    ("Matched placebo", None),       # placebo arms named after a drug are excluded
    ("Sertraline", None),
])
def test_treatment_flag(intervention, flag):
    assert drug_class(intervention) == flag
