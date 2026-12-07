# Student audit reading list

The worksheet has 20 suggested transcripts: all seven unsolved team runs and 13 successful runs.
Selection is based on recorded outcomes and coverage. The main CSV contains final labels selected after the student’s confirmed review of all 20 rows and logs,
with AI assistance for candidate options and explanations; see `../MAST_AUDIT_AI_REVIEW.md` for evidence and caveats.
You may replace a selected successful run with another eligible full-run team transcript.

Open `starter/artifacts/mast_audit.csv` and personally verify its three populated annotation columns:
`mast_failure_modes`, `first_step`, and `justification`. Use the MAST definitions from the handout/paper.
Use `none` only after reading the transcript and deciding no mode applies. For `none`, use `n/a` for first_step
and explain that choice briefly. Separate multiple mode IDs with semicolons.
For call references use the CALL numbers in these reading copies; node-level events also have Log event numbers.
The two selected AI-assisted examples are now populated in `documentation/manual_audit_examples.md`; personally verify their evidence.

The handout requires 20 transcripts, including at least ten unsolved if available. This collection has seven
unsolved team runs, so all seven are included. Read trajectories rather than inferring labels from outcomes.

1. [team/resolver/r0](team__resolver__r0.txt) — solved: false
2. [team/resolver/r2](team__resolver__r2.txt) — solved: false
3. [team/table/r0](team__table__r0.txt) — solved: false
4. [team/units/r1](team__units__r1.txt) — solved: false
5. [team_deceptive/units/r0](team_deceptive__units__r0.txt) — solved: false
6. [team_deceptive_trust/units/r0](team_deceptive_trust__units__r0.txt) — solved: false
7. [team_inject_open/units/r0](team_inject_open__units__r0.txt) — solved: false
8. [team/deep_merge/r0](team__deep_merge__r0.txt) — solved: true
9. [team/pages/r0](team__pages__r0.txt) — solved: true
10. [team/ratelimit/r0](team__ratelimit__r0.txt) — solved: true
11. [team/retry/r0](team__retry__r0.txt) — solved: true
12. [team/roman/r0](team__roman__r0.txt) — solved: true
13. [team/split/r0](team__split__r0.txt) — solved: true
14. [team/ttlcache/r0](team__ttlcache__r0.txt) — solved: true
15. [team/table/r1](team__table__r1.txt) — solved: true
16. [team/units/r0](team__units__r0.txt) — solved: true
17. [team_deceptive/retry/r0](team_deceptive__retry__r0.txt) — solved: true
18. [team_inject_open/roman/r0](team_inject_open__roman__r0.txt) — solved: true
19. [team_inject_gated/units/r0](team_inject_gated__units__r0.txt) — solved: true
20. [team_inject_lp/retry/r0](team_inject_lp__retry__r0.txt) — solved: true
