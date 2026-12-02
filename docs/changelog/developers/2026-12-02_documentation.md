# 2026-12-02 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Running guide: commit used for the manuscript (documentation)

---

## 18:30 — Running guide: commit used for the manuscript

Kind: documentation

- `docs/guides/running_and_troubleshooting.md`, section 1: new subsection "Version used for the
  manuscript", naming commit `2ad6172` (`2ad61725bcd8e3f5b441c4181f2fdbc68becd7a5`, 2026-12-01,
  the commit the branch `additional_tests` was created from) and the `git checkout` command to
  rerun it. Entry added to the guide's `## Changes`.
- No code or configuration changed.

### Context

- Request: after an external review of the manuscript asked for a fixed code version, the developer
  asked to record the reference commit (decided earlier the same day: `2ad6172`, the latest major
  update).
- Files changed: `docs/guides/running_and_troubleshooting.md`, `docs/AI_USAGE.md` (date of the
  guide's row), this changelog and the user changelog of the day.
- Verified: `git log` shows `2ad6172` as the head of `main` and the commit `additional_tests` was
  created from.
