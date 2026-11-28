# high-agency (Google Antigravity Plugin)

Version: **0.17.0**

Native Google Antigravity (`agy`) plugin adapted from [`Ssojux2/high-agency-claude-code`](https://github.com/Ssojux2/high-agency-claude-code):

- **0.17.0**: Grades each unit T1–T4 by difficulty (`flash` for T1/T2, `pro` for T3, tool-free `pro` advisor sketch first for T4).
- **0.16.0**: Runs feature work on its own branch, commits each verified unit, and opens a pull request after Finish checks ([`branch-and-pr.md`](skills/high-agency-coding/references/branch-and-pr.md)).
- **0.15.0**: Splits direction (`high-agency-coding`) from unit implementation (`high-agency-unit` playbooks, over-implementation checklist, and 5-line unit report).
- **0.14.0**: Bounds repeated verification runs via Antigravity's `PreToolUse` `decision: "deny"` contract (one fix + one retest with distinct data).
- **0.13.0**: Explicit assumptions, proportional implementation, surgical edits, and observable acceptance criteria.

## Prerequisites

- **Google Antigravity (`agy`)**
- **Python 3.10+** available as `python` on `PATH`
- **Git** on `PATH`

## Bundled Components

- `plugin.json`: Native Antigravity plugin manifest (`https://antigravity.google/schemas/v1/plugin.json`)
- `hooks.json`: Root-level Antigravity lifecycle hooks (`PreInvocation`, `PreToolUse`, `PostToolUse`, `Stop`)
- `skills/`:
  - `high-agency-coding` — direction layer
  - `high-agency-unit` — unit implementation layer
  - `bounded-autonomy` — progress-gated bounded continuation (`<!-- high-agency:continue max=N -->`)
  - `high-agency-doctor` — read-only configuration, hook, and routing diagnostics
- `agents/`:
  - `high-agency-scout` (`flash_lite`), `high-agency-verifier` (`flash_lite`), `high-agency-builder` (`flash`), `high-agency-planner` (`pro`), `high-agency-advisor` (`pro`, tool-free), `high-agency-deep-critic` (`pro`, tool-free)
- `hooks/routing_observer.py`: Privacy-safe read-only reporting of `invoke_subagent` routing metadata (`--report --conversation-id "<conversation-id>"`)
- `scripts/diagnose_hooks.py`: Isolated synthetic hook launcher diagnostic

See the [repository README](../../README.md) and [runtime validation](../../docs/runtime-validation.md) for installation and validation details.
