# 0009: A yearly pair needs a quiet merchant

Date: 2026-12-08. Status: accepted. Replaces one part of
[ADR 0002](0002-detection-rules-and-thresholds.md): the yearly series that two charges
are enough for. Everything else in ADR 0002 stays as written.

## Context

ADR 0002 accepts a yearly series from two charges, `358` to `372` days apart, with
amounts inside the close-amount tolerance. It chose two on purpose, because a statement
shorter than three years can only show two charges of a yearly subscription. The reason
string says "charged twice, a year apart" so the user can judge.

The error analysis on the first fixed run found this was the largest source of wrong
recurring flags: 109 of the 177. They were two ordinary shop charges, mostly groceries
and restaurants, that landed about a year apart at nearly the same amount. It is why
recurring [precision](../glossary.md#precision) sat at 0.861 against a bar of 0.90
([reports/error_analysis.md](../../reports/error_analysis.md)).

## Options

1. Require three charges for a yearly series. This loses every real yearly subscription
   in a statement of under three years, which is most statements. It gives up the
   reason ADR 0002 gave.
2. Ask more of the amount, such as an exact match. A grocery pair can match to the cent
   by chance, and a subscription that was converted from another currency cannot.
3. Keep the two-charge pair only when the merchant has few other charges. A subscription
   is usually the only thing billed under its name. A shop the person visits often has
   many charges, and a pair among them says little.

## Decision

Option 3. A yearly series of exactly two charges is flagged only when the merchant has
no more than `YEARLY_PAIR_MAX_OTHER_CHARGES = 0` other charges in the statement, counted
by merchant key and over every amount. Yearly series of three or more charges, and all
weekly and monthly series, are not affected. A pair that a price increase joins to a
third charge is not a pair, so it is not affected either.

The value was chosen on the tuning seeds (`0` to `99`) only. `evaluation/tuning.py`
reruns the choice and writes `reports/tuning.json`. It compared 8, 4, 2, 1 and 0 other
charges against no limit (the rule before this record). With no limit, recurring
precision on the tuning seeds was 0.8687. At 8 it was 0.9466. At 4, 2, 1 and 0 it was
0.9515, with the same [recall](../glossary.md#recall) (0.9394) in every row. So 0 to 4 cannot be told apart
there: no pair on those seeds had between one and four other charges. Zero is the
simplest to state, so zero was chosen.

## Consequences

- Most wrong recurring flags in the first fixed run are gone. See the dated entry in
  `docs/eval_plan.md` for the test-seed result.
- A real yearly subscription whose merchant name also appears on another charge in the
  same statement is missed when only two of its charges show. With three or more
  charges it is still found. The generator never plants a pair like that, so the
  synthetic recall cannot measure the loss. This is the cost of the fix.
- A shop with only a few visits can still produce a pair by chance. The rule narrows the
  problem and does not remove it.
- The choice came from a failed test result, and the same person wrote the generator,
  the rules and this fix. A good synthetic score after this change says little about real
  statements.
