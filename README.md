# High Agency for Google Antigravity (`agy`)

High Agency is a lightweight coding scaffold for **Google Antigravity** (`agy` CLI, Antigravity 2.0, and Antigravity IDE), adapted from [`Ssojux2/high-agency-claude-code`](https://github.com/Ssojux2/high-agency-claude-code). It trusts the model: it states what a finished task looks like and leaves the method to the LLM, then spends extra process, stronger subagent models (`flash_lite`, `flash`, `pro`), or deeper effort only where they materially improve correctness.

Current version: **0.18.0**

> **High Agency now lives in [Ssojux2/high-agency](https://github.com/Ssojux2/high-agency).** That repository packages the same skills for every harness and is where changes land first; install from there. This repository is a mirror of its `hosts/antigravity/` directory and carries the identical Google Antigravity plugin.

## Prerequisites

- **Google Antigravity (`agy`)** with native plugin and lifecycle hook support.
- **Python 3.10+** available as `python` on the `PATH` inherited by Antigravity on macOS, Linux, and Windows (an activated virtual environment inherited by Antigravity is sufficient).
- **Git** on `PATH` for Git-baseline verification tracking, Impact drift calibration, and feature-branch workflows.

The plugin never installs Python, creates global aliases, or rewrites global `PATH` or user configuration automatically.

## Install

### Option 1: Install globally via `agy` CLI

From a clone of the unified repository:

```bash
git clone https://github.com/Ssojux2/high-agency
agy plugin install ./high-agency/hosts/antigravity
```

`hosts/antigravity/` there has the same layout as this repository. That path has not been run against an `agy` client yet; if your client rejects it, install this mirror by URL, which ships the identical plugin:

```bash
agy plugin install https://github.com/Ssojux2/high-agency-agy
```

Verify installation and enabled components:

```bash
agy plugin list
agy plugin validate --strict ./plugins/high-agency
```

Start a new Antigravity conversation after installation so bundled skills, custom agents, and lifecycle hooks are active.

### Option 2: Team sharing via workspace `.agents/plugins.json`

To share the plugin inside a repository via version control, reference the `plugins` directory in `.agents/plugins.json`:

```json
{
  "entries": [
    { "path": "plugins" }
  ]
}
```

## Goal-first guidance in 0.18.0

Earlier releases told the model how to work: step-by-step playbooks, a ten-item diff checklist, a fixed retry recipe, and exact git command sequences. 0.18.0 is written for models that do that work well without being walked through it: every skill and role prompt now states the outcome and leaves the method to the model.

| Skill | Before | Now |
|---|---|---|
| `high-agency-coding` | Invariants, handoff rules, retry policy, and review procedure | What done looks like, the judgment calls that belong to the model, and the three commitments the guard reads |
| `high-agency-unit` | Five playbooks copied into context step by step, plus an over-implementation checklist | What a finished unit is, what each kind of unit has to show, and the unit report |
| `bounded-autonomy` | A per-pass procedure | The goal of a pass and when to stop |
| `branch-and-pr` | Exact command sequences | The outcome a reviewer should find, and the limits that never move |
| Role agents | Rule lists | The result each role owes the main thread |

What did not change:

- **Hooks.** `hooks.json` and every hook script are byte-for-byte the same. The skills still give them what they read: activation on reading `SKILL.md` (or `--activate`), the five-line preflight with its `Impact:` line, and the `<!-- high-agency:continue max=N -->` marker.
- **Routing structure.** The six roles, the five routes, and the T1–T4 unit tiers are the same. The routing reference now records what the tiers map to today.
- **The lines that do not move.** Never weaken a check to get a pass, never touch changes that were in the tree before the task, never claim a model or check ran without evidence.

This is an instruction change. It does not claim a measured quality or cost gain; that needs matched end-to-end runs with the scenarios in `evals/`.

## Core behavior

`high-agency-coding` defaults to **single-agent execution with the current model**, and treats plan artifacts, TDD, worktrees, subagent fan-out, `/swarm`, full suites, and review stages as tools the model reaches for when they pay, not as stages.

A task is done when:

- the requested behavior exists and the model has watched it work, on evidence produced after the last edit that could affect it;
- the change is the size of the request;
- the report says what changed, what proved it, and what is still open.

Larger work is split into units that each end in a check. A unit returns a five-line report (`Unit` / `Files` / `Check` / `Cut` / `Open`) and is graded T1–T4 by its hardest fact; the grade sets the `invoke_subagent` `Model` tier only when the unit is delegated:

| Tier | Example | Antigravity execution |
|---|---|---|
| T1 mechanical | rename, caller migration, config edit | main thread; bulk → `high-agency-builder` on `flash` / low |
| T2 standard | one module, data shape and check known | main thread or `high-agency-builder` on `flash` / medium |
| T3 hard | cross-module interface, concurrency, subtle algorithm, auth/data/migration boundary, unlocated root cause | `high-agency-builder` with `Model: "pro"` / high |
| T4 frontier | invariants across many subsystems, or two failed T3 attempts sharing a premise | tool-free `high-agency-advisor` (`pro`) sketches; units run at T2/T3 against the sketch |

Feature work lands on its own branch (`feat/…`, `fix/…`, `refactor/…`), with one Conventional Commits commit per verified unit, and finishes as an open pull request (a draft while anything is unverified), unless the user or repository instructions (`GEMINI.md`, `AGENTS.md`, `CONTRIBUTING.md`) say otherwise. The main thread owns git; delegates never branch, commit, or push. Details: [`branch-and-pr.md`](plugins/high-agency/skills/high-agency-coding/references/branch-and-pr.md).

## Release history

| Version | Change |
|---|---|
| 0.18.0 | Skills and role prompts rewritten as goal statements; routing reference records the current tier mapping. Hooks unchanged. |
| 0.17.0 | Initial Antigravity release, with unit difficulty tiers T1–T4. |

Inherited from the Claude Code plugin: feature branch and pull request (0.16.0), direction and unit layers (0.15.0), denial of one identical verification rerun that cannot add evidence (0.14.0, still enforced by the hook), and explicit assumptions with proportional change (0.13.0).

## Adaptive Antigravity subagent routing

When delegation has real leverage, the plugin bundles six custom subagents (`plugins/high-agency/agents/*.md`) mapped to Antigravity's native `invoke_subagent` `Model` tiers (`flash_lite`, `flash`, `pro`, `inherit`):

| Role | Model tier / desired effort | Tools | Purpose |
|---|---|---|---|
| `high-agency-scout` | `flash_lite` / low | `read_file` | broad read-only mapping |
| `high-agency-verifier` | `flash_lite` / low | `read_file`, `run_command` | targeted command/test reporting |
| `high-agency-builder` | `flash` / medium (`pro` on T3) | `read_file`, `edit_file`, `write_file`, `run_command` | isolated unit implementation |
| `high-agency-planner` | `pro` / high | `read_file` | high-leverage architecture and root-cause reasoning |
| `high-agency-advisor` | `pro` / medium | `[]` (tool-free) | ambitious codebase-wide strategy and T4 unit sketches |
| `high-agency-deep-critic` | `pro` / xhigh | `[]` (tool-free) | rare security/high-impact/long-horizon reasoning escalation |

As observed on agy 1.5.13 and later (reviewed 2026-12-31), `flash_lite` maps to Gemini 3.5 Flash-Lite, `flash` to Gemini 4 Hydrogen (High), and `pro` to Gemini 4 Hydrogen (XHigh). Agent files and `invoke_subagent` accept tiers only, so the roles follow later mappings without a plugin update; when the main conversation already runs a stronger model, `inherit` is the stronger choice.

Before the first code/config mutation, the model states scope and route once:

```text
Preflight: <short task-shape summary>
Complexity: low | medium | high | frontier
Route: DIRECT | CHEAP DELEGATE | BUILDER | STRONG REASONING | FRONTIER ESCALATION
Model: <current main model or exact bundled role with Model tier/effort>
Impact: local | files<=N | modules<=N | boundary=private|shared-api|high-impact
```

Explicit fallbacks when a tier is unavailable or out of quota:
- **scout / verifier:** `flash_lite` → `flash` → `inherit` (current main model)
- **builder (T1/T2):** `flash` → `inherit`
- **planner / builder (T3):** `pro` → `inherit`
- **advisor / deep-critic (T4):** `pro` → `inherit`

## Doctor & Read-Only Routing Observations

Ask Antigravity to run **`high-agency-doctor`** (or select the starter prompt chip in the plugin panel).

Doctor is strictly read-only:
- Checks `agy --version`, `python --version`, `git --version`, and `agy plugin list --json`.
- Runs `python plugins/high-agency/scripts/diagnose_hooks.py` in an isolated temporary Git fixture without touching project or user state.
- Reads bounded routing observations for the explicit current conversation:

```bash
python plugins/high-agency/hooks/routing_observer.py --report --conversation-id "<conversation-id>"
```

`--report` alone shows adapter capabilities with observations `unverified`; it never scans or selects another conversation automatically. Prompts, answers, errors, and credentials are never stored.

## Antigravity Lifecycle Hooks (`hooks.json`)

Native Antigravity plugins load `hooks.json` directly from the plugin root (`plugins/high-agency/hooks.json`):

- **`PreInvocation`** (`verification_state.py`): Captures the pre-mutation Git baseline and transcript byte cursor (`transcript_full.jsonl` when paired next to `transcript.jsonl`), preserving unfinished task state across multi-step tool loops and `Stop` continuations while starting a fresh epoch on new tasks after completion.
- **`PreToolUse`** (`verification_state.py`): Automatically activates tracking when `read_file` loads `high-agency-coding/SKILL.md` or `bounded-autonomy/SKILL.md` (or via `--activate`), fingerprints native file edits (`edit_file`, `write_file`), records pending verification commands (`run_command`), and enforces the single-denial retest policy (`{"decision": "deny", "reason": "..."}` / `{"decision": "allow"}`).
- **`PostToolUse`** (`verification_state.py` & `routing_observer.py`): Verifies snapshot stability across `run_command` executions, detects tool errors via Antigravity's top-level `error` field, tracks `manage_task` cancellations, and records privacy-safe `invoke_subagent` dispatch metadata.
- **`Stop`** (`stop_loop.py`): Evaluates verification evidence, immutable `Impact:` scope drift (`minor` / `major`), conditional focused diff review, and `<!-- high-agency:continue max=N -->` bounded autonomy (`max=1` local, `max=3` normal, hard cap `12`), returning `{"decision": "continue", "reason": "..."}` or `{"decision": "stop"}` while respecting abnormal `terminationReason` values (`USER_CANCELED`, `ERROR`, `MAX_INVOCATIONS`, etc.).

## Validation & Tests

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
python scripts/validate_agy_plugin.py
agy plugin validate --strict ./plugins/high-agency
```

## Attribution & License

Adapted for Google Antigravity (`agy`) from [`Ssojux2/high-agency-claude-code`](https://github.com/Ssojux2/high-agency-claude-code) (MIT). See [`coding-principles.md`](plugins/high-agency/skills/high-agency-coding/references/coding-principles.md) and [`unit-craft.md`](plugins/high-agency/skills/high-agency-unit/references/unit-craft.md) for upstream attributions.

MIT License.
