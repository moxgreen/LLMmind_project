# 2026-12-14 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- One-off Shapes checks recorded in the statistics reference (documentation)

---

## 10:40 — One-off Shapes checks recorded in the statistics reference

Kind: documentation

`docs/reference/statistics.md`, section 8, "Dependencies between the Narratives tasks", gains a
closing block "What sets the Shapes tasks apart: one-off checks outside the workflow". It records
the four supervisor's checks of 2026-12-10 that no rule computes: ISC on the story window of
`code/event_meta.json` versus the whole scan; the Shapes participants (overlap with other tasks,
prior viewing of the animation from the `condition` column of `participants.tsv`); acquisition
(per-task scanner and software from the BOLD sidecars, with the 18-task table); and the per-parcel
ISC z-profile of Shapes against the 16 other tasks by Yeo network. The three checks the workflow
already computes (Shapes similarity ranks, nearest-neighbour test and duration controls without
Shapes) are referenced, not repeated. The block states that its numbers are not reproducible from
the repository and may not enter the manuscript until an additional test computes them. The
earlier sentence "What makes them stand apart in the brain has not been tested" now points to the
block. No code or result changed.

### Context

- Request: save the Shapes checks, which until now existed only in the manuscript revision draft
  `.claude/llmmind_project/revision_draft.md` (outside the project, about to be deleted), in the
  project documentation; the developer noted that they should have been implemented in the workflow
  or the additional tests.
- Files changed: `docs/reference/statistics.md`, `docs/AI_USAGE.md` (date of its row), and the
  changelogs of the day.
- Verified: the numbers were copied from the draft's "Supervisor's checks on the Shapes units"
  section and compared with it; the three checks now in the workflow were compared with the
  existing text of section 8 to avoid duplicates.
