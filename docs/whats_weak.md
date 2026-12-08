# What's weak

The full list of known limits. The README shows the top few. They are ranked by how
much each one would change the tool's usefulness on real statements if it were left
alone, with the largest first. Each one says what was done about it, even when the
answer is "nothing yet".

The numbers come from `reports/metrics.json` and `reports/error_analysis.json`. The
causes are explained in [reports/error_analysis.md](../reports/error_analysis.md).

Three limits from the first release were fixed or narrowed on 2026-12-08, and each fix
has its own cost, listed below: recurring-charge [precision](glossary.md#precision) (now above its bar), the
missed price increases, and the silent wrong sign choice.

## Ranked list

| Rank | Weakness | What was done |
|---|---|---|
| 1 | Tested on synthetic statements only | Said next to every result. The local feedback export is the only path to real evidence |
| 2 | Unusual-charge [precision](glossary.md#precision) is below its own bar | One fix (ADR 0006). The main remaining cause is found but not fixed |
| 3 | Some real recurring patterns are missed by design | Written in ADR 0002. Nothing changed |
| 4 | A wrong sign choice is now warned about, but a wrong date format is not | Warning built (ADR 0008). The other safeguards are not built |
| 5 | A real yearly subscription is missed when its merchant has other charges | Accepted in ADR 0009 as the cost of the fix |
| 6 | Recurring flags still include chance monthly runs and parts of varying bills | Counted in the error analysis. Nothing changed |
| 7 | Unusual charges without a category column | Nothing. Depends on the bank's export |
| 8 | Real double charges at a price paid often are skipped | Accepted in ADR 0007 as the cost of the fix |
| 9 | A price increase is still hidden by two or more one-off charges in a row | One one-off charge is handled (ADR 0010). Nothing for more |
| 10 | The fixes were chosen after seeing the failed test run | Choices made on the tuning seeds only. The last two are committed and rerunnable |
| 11 | Web page limits: one browser, one tested run, the first screen audited, no user tests | Written down. Nothing else yet |
| 12 | No confirmed bank presets | Each bank's own help pages checked. None found <!-- not-a-claim --> |

## 1. Tested on synthetic statements only

Every number in this repo comes from statements that our own script made, with
events that the same script planted. The test shows whether the rules find what was
planted. It cannot show how well the tool works on real bank statements. Real
statements have merchant names, posting delays, price changes and spending habits that
the generator does not copy. [docs/eval_plan.md](eval_plan.md) says this before any
number.

The same person wrote the rules, the generator and both fixes. The generator's
choices were made by someone who knew what the rules look for. So even a good
synthetic score may partly reflect a generator that fits the rules.

The stress set gives a hint of how much this matters. With a little more posting
delay, currency noise and changing descriptions, recurring [recall](glossary.md#recall)
falls from 0.9588 to 0.5959.

What was done: the caveat is in the eval plan and in the same paragraph as the
headline in the README. The web page has a local feedback export
([ADR 0005](decisions/0005-privacy-and-wording.md)). It is the only way to learn about
real statements, and it depends on users choosing to share a file, so it will be
rare. No real-world result exists yet.

## 2. Unusual-charge precision is below its own bar

The bar set before any result was 0.50. Unusual precision is 0.4596, so more than
half of the unusual flags are wrong on synthetic data. This is after a real fix:
[ADR 0006](decisions/0006-typical-charge-for-simple-unusual-rules.md) raised it from
0.0136. It is the only check of the four that still fails.

Of the 508 wrong unusual flags, 444 involve the per-merchant score. That score
compares a charge with only five to a few dozen past charges at the same shop. Its
estimate of the usual spread is then unsteady, and ordinary charges two to five times
the usual amount get flagged. The same test also misses planted charges three to five
times the usual amount: it found 44 of them and missed 48.

On real statements this is likely worse, not better. ADR 0006 notes that its fix
works best when frequent small charges repeat one price, as the generator's transit
fares and coffee menu do. Real small charges vary more.

What was done: ADR 0006 fixed the two simple rules. The per-merchant score was not
changed. The error analysis suggests a better spread estimate for short histories,
not a different cut-off. Any change must be tuned on the tuning seeds.

## 3. Some real recurring patterns are missed by design

[ADR 0002](decisions/0002-detection-rules-and-thresholds.md) looks only for weekly,
monthly and yearly series with amounts within three percent. It misses:

- bills whose amount changes each month, such as electricity: the engine found 3 of
  the 200 planted varying bills (recall 0.015)
- subscriptions whose description changes each time with a new code: 0 of 47 found
- series every two weeks, every three months or every six months: the generator does
  not plant them, so the test cannot count the loss

These misses are silent. A user sees a clean list and may think nothing else repeats.

What was done: ADR 0002 and the eval plan state these limits. Nothing changed.

## 4. A wrong sign choice is now warned about, but a wrong date format is not

The user tells the tool which sign means a charge. Before 2026-12-08, a wrong choice
read every charge as money coming in. The tool then found nothing and said "Nothing
worth a second look in this statement.", with no hint. Now the importer counts the rows,
and when more of them read as money coming in than as charges, both doors print a
warning ([ADR 0008](decisions/0008-sign-check-warning.md)). On the 200 synthetic test
statements it fired on every statement with its signs flipped and on none with the
right sign.

Three safeguards that [ADR 0003](decisions/0003-importing-statements.md) planned are
still not built:

- The web page was to show the first rows as parsed, such as `charge $12.00`. It shows
  the raw rows from the file instead.
- The web page was never to pre-fill the sign. It starts with "Charges are negative"
  already chosen. The new warning is the safety net for this.
- The importer was to suggest the date formats that read every row. The user picks the
  format, and the default is `YYYY-MM-DD`. A wrong format usually shows, because each
  row it cannot read is skipped and listed with its reason. But if every day in the
  file is `12` or lower, month-first and day-first both read every row. A wrong choice
  then gives wrong dates with no message. The sign warning does not catch this.

The sign check is only a count. A statement that really holds more deposits than
charges, such as a savings account, gets the warning even when the sign is right. No
real bank export has been tried.

What was done: the warning, with tests. The how-to guide and the mapping screen also
tell the user to check a known purchase. The other safeguards are not built.

## 5. A real yearly subscription is missed when its merchant has other charges

[ADR 0009](decisions/0009-yearly-pair-needs-a-quiet-merchant.md) fixed most wrong
recurring flags by keeping a yearly series of two charges only when the merchant has no
other charge in the statement. The cost is real. A yearly subscription that shows two
charges, at a merchant name that also appears on another charge, is now missed. With
three or more charges it is still found.

The generator never plants that case, so the synthetic recall cannot measure the loss.
On the tuning seeds the values from `0` to `4` other charges gave the same results, so
the data cannot say whether a looser limit would be safer on real statements.

What was done: accepted in ADR 0009 as the price of the fix.

## 6. Recurring flags still include chance monthly runs and parts of varying bills

Recurring precision is 0.9589, above its bar of 0.90. It still raised 47 wrong flags on
the test statements. Of these, 23 are three or more ordinary charges at one shop, about
a month apart, with amounts within three percent. Groceries give most of them. The other
24 are parts of the varying monthly bill that the engine is not expected to catch (item
3). Each of those points at a real recurring bill, but the matching rule counts it as
wrong.

What was done: the counts are in the error analysis. The rules did not change.

## 7. Unusual charges without a category column

The per-category test runs only when the export has a category column and the user maps
it. Many bank exports may not have one. On synthetic chequing statements, which have
no category column, the engine found 0.7052 of the planted spikes. On credit card
statements, which have one, it found 0.8038.

What was done: nothing. The engine does not guess categories from merchant names, on
purpose (ADR 0002).

## 8. Real double charges at a price paid often are skipped

[ADR 0007](decisions/0007-habit-test-for-duplicates.md) fixed most wrong duplicate
flags with a habit test. A close pair is skipped when the same shop and exact amount
appear on three or more dates. The cost is real. A true double charge at a place where
the person often pays the same price is now missed. Examples are a usual coffee order
or a fixed parking fee.

The generator never plants that kind of duplicate. So the synthetic duplicate recall
overstates recall at fixed-price shops, and this run cannot measure the loss. Such
charges are often small, which limits the harm.

What was done: accepted in ADR 0007 as the price of the fix.

## 9. A price increase is still hidden by two or more one-off charges in a row

All 14 price increases missed before 2026-12-08 had one cause: a one-off extra charge at
the same subscription came before the new price, and the engine only tried the next
amount group. [ADR 0010](decisions/0010-look-past-a-one-off-charge-for-a-price-increase.md)
makes it try the next two. On the test statements every planted increase is now found.

Two limits remain. Two or more one-off charges in a row still hide an increase, and a
test pins that. The generator adds at most one such charge to a series, so the test run
cannot show how often real statements have more. And the wider search can join the wrong
groups: one wrong price increase flag appeared, on a varying electricity bill.

What was done: the fix for one one-off charge. Nothing for more.

## 10. The fixes were chosen after seeing the failed test run

The eval plan allows tuning only on the tuning seeds (`0` to `99`), never on the test
seeds (`1000` to `1199`). All four fixes followed that rule for the choices they made:

- ADR 0006 compared its options on the tuning seeds only.
- ADR 0007 compared counts of three to six dates on the tuning seeds only, and picked
  `DUPLICATE_HABIT_DATES = 3` there.
- ADR 0009 compared other-charge limits from 8 down to 0 on the tuning seeds only.
- ADR 0010 compared look-ahead values from one to four groups on the tuning seeds only.

This is a strength. No threshold or option was picked by comparing test-seed scores.

Two limits remain. All four fixes began because a test run failed a check or the error
analysis of the test seeds named a cause, so the test seeds decided which problems got
fixed. ADR 0006 also looked inside the engine's flags on the test seeds, as well as the
tuning seeds, to find the cause. And the comparisons behind ADR 0006 and ADR 0007 were
run by hand and are not committed. The fix commits hold only the engine change and its
tests, so a reader must take those two ADRs' word for the comparisons. The comparisons
for ADR 0009 and ADR 0010 are in `reports/tuning.json`, and `make tuning` reruns them.

The tuning seeds and the test seeds come from the same generator. A value that works on
both says the choice is not luck on one set of seeds. It does not say the choice fits
real statements.

What was done: every change is recorded as a dated deviation in the eval plan, and the
first run stays in `reports/metrics.json` unchanged.

## 11. Web page limits

From [ADR 0004](decisions/0004-web-door-pyodide-and-csp.md):

- The browser test in CI runs in Chromium only. Firefox and Safari are not tested.
- The page sets its [Content-Security-Policy](glossary.md#content-security-policy-csp)
  in a `<meta>` tag, which cannot stop another site from showing the page in a frame.
- The policy allows requests to the site's own address. The browser test and the short
  code cover this, not the policy.
- Browser extensions the user installed run outside the policy.

The browser test that checks for stray requests covers one run: the demo statement,
with the suggested mapping, up to the results screen. It does not press "Save my
feedback", mark any flag, try a file that fails, or try a second file. It also does not
check that the feedback file leaves out merchant names by default.

Also, CI runs the Python tests on Python `3.11` only. The core must also run on the
Python `3.14` inside [Pyodide](glossary.md#pyodide). Only the browser test, on the
demo statement, checks that.

Lighthouse, run once by hand with its mobile setting, scored 100 for performance and
100 for accessibility. That run loaded the page and did nothing else, so it checked
only the first screen. The mapping and results screens were hidden, and Lighthouse
skipped their checks, such as whether each drop-down has a name. Lighthouse also lists
checks it cannot do on its own, such as tab order and focus. No one has done those by
hand or tried the page with a screen reader. The report also comes from before the
review pass added a few sentences to the page, and it was not run again.

No test with real users has been run, so there is no evidence yet on whether an
ordinary user can map a statement and read the flags without help.

What was done: the limits are written down. Nothing else yet.

## 12. No confirmed bank presets <!-- not-a-claim -->

There is no preset for RBC, TD, CIBC, BMO or Scotiabank. So every user maps the
columns by hand, even for a common bank.
[ADR 0003](decisions/0003-importing-statements.md) allows a preset only from the
bank's own help page or a real header row from my own export. A search of each bank's own
help and support pages on 2026-09-26 found none that lists the exact CSV header names.

This costs one setup step. It changes no detection rule and no result, which is why it
ranks last.

What was done: each bank's own site was checked, not third-party pages. The "Bank CSV
presets" section in [docs/reference.md](reference.md) lists what was and was not found.
A preset for any of the five would help.
