# 0010: Look past a one-off charge for a price increase

Date: 2026-12-08. Status: accepted. Replaces one part of
[ADR 0002](0002-detection-rules-and-thresholds.md): joining a series only with the next
amount group at its merchant. Everything else in ADR 0002 stays as written.

## Context

The engine groups one merchant's charges by close amount, in the order each amount first
appears. A price increase joins a series with the next amount group, when the new
charges start right after the old ones end, at the same spacing.

The error analysis found that all 14 missed price increases in the first fixed run had one
cause. A one-off extra charge at the same subscription came before the new price. It made
an amount group of its own between the old price and the new one. The two prices were
never compared. They were listed as two separate recurring charges, so the increase was
not reported, and the new-price part counted as a wrong recurring flag.

## Options

1. Try every later amount group at the merchant. This finds an increase however many
   one-off charges came first, but each extra group tried is another chance to join two
   things that are not one subscription, such as the months of a varying bill.
2. Try a small, fixed number of later groups. One one-off charge is covered. Several in a
   row are not.
3. Drop one-off charges (groups of one) from the order before comparing. A price
   increase on a yearly series can have a new price of one charge, so groups of one
   are not always one-offs.

## Decision

Option 2. `PRICE_RISE_LOOKAHEAD_GROUPS = 2` tries the next two unused amount groups at
the merchant, in order, and joins the first one that passes the existing price increase
test. One means only the very next group, which is the rule before this record.

The value was chosen on the tuning seeds only, with `evaluation/tuning.py` and
`reports/tuning.json`. Price increase [recall](../glossary.md#recall) on those seeds was 0.9646 (109 of 113) with
one group, 1.0 (113 of 113) with two, and the same with three or four. Two groups gave
one wrong price increase flag. Three and four gave two. So two is the smallest value that
finds every planted increase, and larger values only add wrong flags.

## Consequences

- A single one-off charge between the old and the new price no longer hides an increase,
  and the series is reported once, at the new price.
- Two or more one-off charges in a row still hide it. The test in `tests/test_recurring.py`
  pins that limit.
- A varying bill can now be joined across a skipped group. One wrong price increase flag
  in the test run came from this, on an electricity bill whose amounts move by more than
  three percent from month to month.
- The same person wrote the generator, which plants one-off charges as a decoy, and this
  fix. The generator adds at most one such charge to a weekly or monthly series, so two
  groups is exactly enough for it. A real statement may differ.
