# 0008: Warn when the sign choice looks backwards

Date: 2026-12-08. Status: accepted. Adds one safeguard that
[ADR 0003](0003-importing-statements.md) planned and the first release did not build.
Nothing else in ADR 0003 changes.

## Context

The user tells the tool which sign means a charge. If the choice is wrong, every charge
is read as money coming in. The detectors then skip all of them, find nothing, and the
command line prints "Nothing worth a second look in this statement." The summary line
gives no hint, because the rows still count as used. The review pass before release
found this, and [docs/whats_weak.md](../whats_weak.md) ranked it fifth.

ADR 0003 planned to show the first rows as parsed, to never pre-fill the sign, and to
suggest date formats. None of that was built. The web page still starts with "Charges
are negative" chosen. Some banks show purchases as positive numbers, so the default is
wrong for them, and a user who skips the how-to guide gets an empty result.

## Options

1. Show the first rows as parsed, such as `charge $12.00`, on the mapping screen. This
   is the original plan. It needs new screen code in the web page and a new option in
   the command line, and a user can still skip over it.
2. Stop pre-filling the sign on the web page. This adds a required click for everyone,
   including the users the default is right for.
3. Count the rows after parsing. When more rows read as money coming in than as charges,
   print a warning above the result and show it in the JSON. This needs no new input
   from the user and works in both doors, since the check lives in the importer.

## Decision

Option 3. `parse_transactions` adds a plain sentence to `ImportSummary.warnings` when
the file has at least `SIGN_CHECK_MIN_ROWS = 5` usable rows and more of them read as
money coming in than as charges. The command line prints it as a `Warning:` line above
the flags, and the web page shows it at the top of the results screen. The sentence
tells the user to check the sign choice (or the debit and credit columns) against a
purchase they remember.

The rule is deliberately simple. Most statements hold more charges than deposits. A
checking account has one paycheck against many purchases, and a credit card has a few
payments against all its purchases. A backwards sign reverses that count, so it is the
one thing the check catches well.

Why five rows: with fewer, one deposit would swing the count, and a tiny file says too
little about which way most of its rows go.

## Consequences

- The wrong sign choice no longer fails silently. The how-to guide still tells the user
  to check a known purchase, and now the tool says it too.
- The check is only a count. A statement that really has more deposits than charges, such
  as a savings account, gets the warning even though the sign is right. The tool is not
  built for those statements, so this is acceptable, and the warning says "may be".
- It does not help with a wrong date format. If every day in the file is `12` or lower,
  month-first and day-first both read every row, and a wrong choice gives wrong dates
  with no message. That part of the weakness stays open.
- It does not stop the web page from pre-filling the sign. That also stays open.
- On the 200 synthetic test statements the warning never fired with the right sign and
  fired on every statement with its signs flipped
  (`reports/metrics.json#secondary.sign_check`). Almost every row the generator writes
  is a charge, so this is an easy case. Real files will be messier, and no real
  statement has been tried.
