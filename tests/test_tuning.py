"""Tests for the tuning-seed sweeps (docs/eval_plan.md) and the sign-check counts.

The sweeps run on one statement here, only to check their shape. Their real output is
`reports/tuning.json`.
"""

from __future__ import annotations

from evaluation import evaluate, tuning
from second_look import recurring as recurring_module
from second_look import thresholds


def test_the_tuning_seeds_do_not_overlap_the_test_seeds() -> None:
    assert tuning.TUNING_SEED_LAST < evaluate.TEST_SEED_FIRST
    assert tuning.TUNING_SEED_FIRST >= 0


def test_every_sweep_names_a_real_setting_and_ends_at_the_chosen_value() -> None:
    for spec in tuning.SWEEPS.values():
        assert hasattr(recurring_module, spec["setting"])
        assert getattr(thresholds, spec["setting"]) in spec["values"]


def test_a_sweep_gives_one_row_per_value_and_restores_the_setting() -> None:
    name = "price_rise_lookahead_groups"
    setting = tuning.SWEEPS[name]["setting"]
    before = getattr(recurring_module, setting)
    rows = tuning.sweep(name, range(0, 1))
    assert [row["value"] for row in rows] == tuning.SWEEPS[name]["values"]
    for row in rows:
        assert set(row) == {"value", "recurring", "price_increase"}
        assert row["recurring"]["flags"] >= row["recurring"]["hits"]
    assert getattr(recurring_module, setting) == before


def test_the_sign_check_is_quiet_on_a_synthetic_statement_and_loud_when_flipped() -> None:
    record = evaluate.evaluate_statement(1000)
    assert record["sign_check"] == {
        "warned_with_right_sign": False,
        "warned_with_flipped_sign": True,
    }
