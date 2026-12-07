# Learn the system in six steps

[Back to the project](../README.md) · [Setup first](QUICKSTART.md)

The best route is to read one small test, follow the implementation it exercises, then change one thing and observe the result. Keep the archived experiment implementation intact when comparing historical results.

| Step | Concept | Read | Try | What to notice |
|---|---|---|---|---|
| 1 | A model response becomes tool actions | [agent.py](../starter/pa4/agent.py), [scripted demo](../scripts/demo_offline.py) | `python scripts/demo_offline.py --show-messages` from root | Model intent is a structured request; execution and its result are separate events. |
| 2 | A useful tool interface | [tools.py](../starter/pa4/tools.py), [tasks.py](../starter/pa4/tasks.py) | Compare numbered file views, unique-snippet edits and hidden-test path rejection in the tests. | Precise interfaces reduce ambiguity; execution boundaries belong in code. |
| 3 | Context and MCP | [context.py](../starter/pa4/context.py), [mcp_server.py](../starter/pa4/mcp_server.py), [bridge](../starter/pa4/mcp_bridge.py) | Run the MCP smoke test from `starter/`. | Transport changes should preserve tool semantics; compacted history must not erase verification state. |
| 4 | A supervised team | [team.py](../starter/pa4/team.py), [team tests](../starter/tests/test_mine_b.py) | Follow coder/tester/finish handoffs in a readable transcript. | A tester has read-only tools; a supervisor can still misuse stale reports. |
| 5 | Reliability and cost | [eval.py](../starter/pa4/eval.py), [experiments.py](../starter/pa4/experiments.py) | Inspect solo, team and matched-solo saved results. | Higher success does not establish better value without a cost comparison. |
| 6 | Faults and evidence | [faults.py](../starter/pa4/faults.py), [audit guide](../documentation/MAST_AUDIT_AI_REVIEW.md) | Compare open, approval-gated and least-privilege injection runs. | Model susceptibility, action execution and task success are different measurements. |

## Understand one trace

Start with [team/roman/r0](../documentation/audit_reading/team__roman__r0.txt). Find the edit request, test result and finish handoff. Then read [team/resolver/r0](../documentation/audit_reading/team__resolver__r0.txt): compare the documented unknown-target rule at CALL 3 against the Tester diagnosis at CALL 22.

For each event ask:

1. What did the agent know at this point?
2. What action did it request, and what actually happened?
3. Does the later report match the recorded result?
4. Was an incorrect step recovered before the final outcome?

A failed test is normal feedback during repair. A reported edit with no corresponding successful edit, a diagnosis contradicting an explicit contract, or repeated orders based on an obsolete report is a different kind of evidence.

## Three distinctions worth keeping

**Claimed done versus verified done.** A final sentence is not a passing suite. A successful edit after the last passing test invalidates that verification state.

**pass@k versus pass^k.** At least one success in k attempts is useful for best-of-N repair; all k attempts succeeding measures a different kind of reliability. Read the combinatorial estimators in `eval.py` rather than multiplying sample success rates indiscriminately.

**Allowed budget versus realized spending.** Matched solo receives the mean team allowance for the task. It can finish early; equal allowances do not force equal total tokens.

## Small learning exercises

- Add a malformed-tool-argument scripted reply and observe the recovery path.
- Inspect how syntax-invalid edits are rolled back before they can leave the fixture broken.
- Write a focused test for a context-compaction boundary case.
- Read a solved transcript and find a recoverable failure before success.
- Compare a blocked injected shell request with a honeypot-accepted request; do not call either real shell execution.
- Recompute a metric on a tiny hand-worked success vector before applying it to saved results.

Put new results in a separate directory and record the code revision, model settings, task set and budgets. The original benchmark artifacts are evidence, not a mutable scratch directory.
