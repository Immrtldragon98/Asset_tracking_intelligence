# ATI P1 completion
## Acceptance criteria
1. Plant > department > line > equipment > subequipment > component; optional BOM. Stable foreign keys, additive migrations, preserve unmapped legacy rows for review. No guessed assignments.
2. Admin-only single and bulk creation, per-line parent mapping, atomic duplicate rejection, preview generated tags.
3. Counts from shared registry; CWIR shows CW/PW/AW/TW per line including line 4, missing records explicit. Expected life press 6 months, tension 9, casting 12, auxiliary unknown.
4. Link reliability and lifecycle records by asset ID; retain legacy text and append-only DSIR history; unknown runtime stays unknown. Optional BOM quantity/unit/material code.
5. Line-wise PM backlog from fixed schedule, inspections, failure history and engineer judgment. Shared outage window, priorities, spares readiness, owner and completion evidence.
6. AI proposes equipment additions; admin previews, confirms and commits atomically. No direct model writes.
7. Structured append-only audit records with actor, action, target and timestamp; server-side authorization.
8. Test migrations on a copy, test API and UI including null runtime, permissions, duplicates, counts and rollback. P0 runtime and classification validation remain release dependencies. Merge only after checks; verify live deployment and rollback readiness.
## Current state
PR 5 merged into P0 integration branch; hierarchy API and bulk creation are partial foundations, not completed P1. No production migration or deployment yet.
