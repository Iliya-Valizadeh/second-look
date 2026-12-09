"""Compare candidate threshold values on the tuning seeds and write the table
(docs/eval_plan.md, "How many statements and which seeds").

`python -m evaluation.tuning` (via `make tuning`) reruns the recurring and price
increase detectors on the tuning seeds `0` to `99`, once for each candidate value of
each setting below, and writes `reports/tuning.json`. It never reads the test seeds.
The comparisons behind ADR 0006 and ADR 0007 were run by hand and not kept. These are
kept, so a reader can rerun them.

A setting is a constant in `second_look.recurring`. The sweep replaces it for one run
and puts the original back. Only engine counts are written: flags, hits, events and the
point values of precision and recall, counted the same way as in `evaluate.py`. There
are no intervals, because the tuning seeds are for choosing, not for reporting. Only the
two detectors that the settings touch are run, so a sweep takes seconds.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Any

from second_look import recurring as recurring_module
from second_look.importer import parse_transactions
from second_look.recurring import detect_recurring

from . import matching
from .generator import generate_statement

REPO_ROOT = Path(__file__).resolve().parent.parent
TUNING_PATH = REPO_ROOT / "reports" / "tuning.json"

TUNING_SEED_FIRST = 0
TUNING_SEED_LAST = 99

NO_LIMIT = 10_000
"""Stands in for "no limit" in a sweep: the rule as it was before the change."""

SWEEPS: dict[str, dict[str, Any]] = {
    "yearly_pair_max_other_charges": {
        "adr": "0009",
        "setting": "YEARLY_PAIR_MAX_OTHER_CHARGES",
        "values": [NO_LIMIT, 8, 4, 2, 1, 0],
        "note": f"{NO_LIMIT} is the rule before ADR 0009: any two charges a year apart count.",
    },
    "price_rise_lookahead_groups": {
        "adr": "0010",
        "setting": "PRICE_RISE_LOOKAHEAD_GROUPS",
        "values": [1, 2, 3, 4],
        "note": "1 is the rule before ADR 0010: only the very next amount group is tried.",
    },
}

COUNT_KEYS = ("flags", "hits", "events", "hits_recall")


@contextmanager
def _setting(name: str, value: int) -> Iterator[None]:
    original = getattr(recurring_module, name)
    setattr(recurring_module, name, value)
    try:
        yield
    finally:
        setattr(recurring_module, name, original)


def statement_counts(seed: int) -> dict[str, dict[str, int]]:
    """Flags, hits, events and recall hits for one statement, as `evaluate.py` counts them."""
    csv_text, mapping, answer_key = generate_statement(seed)
    rows = list(csv.reader(io.StringIO(csv_text)))
    transactions = parse_transactions(rows, mapping).transactions
    statement_end = max((t.date for t in transactions), default=date(2023, 1, 1))
    recurring_flags, price_flags = detect_recurring(transactions, statement_end)

    events = answer_key["events"]
    rec_events = [e for e in events if e["type"] == "recurring"]
    rec_fixed_ids = {e["id"] for e in rec_events if e["kind"] == "fixed"}
    pri_events = [e for e in events if e["type"] == "price_increase"]

    rec_dicts = [{"lines": tuple(f.lines)} for f in recurring_flags]
    pri_dicts = [{"lines": tuple(f.lines), "new_amount": f.new_amount} for f in price_flags]
    rec_hits, _, _ = matching.match_recurring(rec_dicts, rec_events)
    pri_hits, _, _ = matching.match_price_increase(pri_dicts, pri_events)
    return {
        "recurring": {
            "flags": len(rec_dicts),
            "hits": len(rec_hits),
            "events": len(rec_fixed_ids),
            "hits_recall": sum(1 for _, eid in rec_hits if eid in rec_fixed_ids),
        },
        "price_increase": {
            "flags": len(pri_dicts),
            "hits": len(pri_hits),
            "events": len(pri_events),
            "hits_recall": len(pri_hits),
        },
    }


def _pooled(per_statement: list[dict[str, dict[str, int]]], flag_type: str) -> dict[str, Any]:
    totals = {key: sum(c[flag_type][key] for c in per_statement) for key in COUNT_KEYS}
    flags, events = totals["flags"], totals["events"]
    return {
        **totals,
        "precision": round(totals["hits"] / flags, 4) if flags else None,
        "recall": round(totals["hits_recall"] / events, 4) if events else None,
    }


def sweep(name: str, seeds: range) -> list[dict[str, Any]]:
    spec = SWEEPS[name]
    rows: list[dict[str, Any]] = []
    for value in spec["values"]:
        with _setting(spec["setting"], value):
            per_statement = [statement_counts(seed) for seed in seeds]
        rows.append(
            {
                "value": value,
                "recurring": _pooled(per_statement, "recurring"),
                "price_increase": _pooled(per_statement, "price_increase"),
            }
        )
    return rows


def run() -> dict[str, Any]:
    seeds = range(TUNING_SEED_FIRST, TUNING_SEED_LAST + 1)
    out: dict[str, Any] = {
        "seeds": {"first": TUNING_SEED_FIRST, "last": TUNING_SEED_LAST, "statements": len(seeds)},
        "sweeps": {},
    }
    for name, spec in SWEEPS.items():
        out["sweeps"][name] = {
            "adr": spec["adr"],
            "setting": spec["setting"],
            "note": spec["note"],
            "rows": sweep(name, seeds),
        }
    return out


def write(result: dict[str, Any]) -> None:
    TUNING_PATH.parent.mkdir(parents=True, exist_ok=True)
    TUNING_PATH.write_text(
        json.dumps(result, indent=2, sort_keys=True, ensure_ascii=True) + "\n", encoding="utf-8"
    )


def main() -> None:
    write(run())
    print(f"wrote {TUNING_PATH}")


if __name__ == "__main__":  # pragma: no cover
    main()
