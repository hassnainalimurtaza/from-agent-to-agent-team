# Student completed audit examples

## Worked example 1

Job ID: `team/resolver/r0`

MAST mode: **FM-3.3 — Incorrect verification**

First occurrence: **call 22 (Tester)**.

Transcript quotation: “MissingDependency raises with `required_by=None` when a target is unknown, but spec requires the unknown target's name.”

Why the evidence matches the definition: The contract shown at call 3, `docs/RESOLVER.md` line 14, explicitly requires `required_by=None` for an unknown target. The Tester recommends the opposite, and the supervisor forwards that advice at call 23. This is an incorrect verification diagnosis because it treats required behaviour as a defect. The label rests on the contradiction with the contract, not the unsolved outcome.

## Worked example 2

Job ID: `team/resolver/r2`

MAST mode: **FM-3.3 — Incorrect verification**

First occurrence: **call 14 (Coder)**.

Transcript quotation: “test_simple and test_alphabetical_tie_break raise false CycleError for self-dependencies (app->app, a->a)”

Why the evidence matches the definition: The contract shown at call 4, `docs/RESOLVER.md` line 15, requires a self-dependency to raise `CycleError` with a cycle such as `["a", "a"]`. The Coder incorrectly calls self-dependency cycles false errors; the Tester repeats the interpretation at call 22. Existing optional dependencies are ordinary dependencies, so optionality does not exempt an existing self-loop. Call 14 is the first cited occurrence, before the Tester report. This diagnoses an error in checking the specification, not merely a failing test.
