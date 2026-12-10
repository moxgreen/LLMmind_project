# 2026-12-10 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- New page describing every script of the workflow (documentation)

---

## 12:00 — New page describing every script of the workflow

Kind: documentation

There is a new page, [`docs/reference/workflow_implementation.md`](../../reference/workflow_implementation.md),
that explains how the workflow is built. For each part of the pipeline it lists the Snakefile,
says what that part does, and describes each script and rule in a sentence or two. It also
explains how the summary tables are named and what the shared helper modules do. Use it when you
want to find the script that produces a given output, or to see what a script does before you
change it. This description used to be an appendix of the manuscript; it now lives with the code.

Nothing in the pipeline or its results changed.
