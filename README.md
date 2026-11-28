# High Agency for Google Antigravity (`agy`)

High Agency is a lightweight coding scaffold for **Google Antigravity** (`agy` CLI, Antigravity 2.0, and Antigravity IDE), adapted from [`Ssojux2/high-agency-claude-code`](https://github.com/Ssojux2/high-agency-claude-code). It uses the primary model's own capability first, then spends extra process, stronger subagent models (`flash_lite`, `flash`, `pro`), or deeper effort only where they materially improve correctness.

Current version: **0.17.0**

## Prerequisites

- **Google Antigravity (`agy`)** with native plugin and lifecycle hook support.
- **Python 3.10+** available as `python` on the `PATH` inherited by Antigravity on macOS, Linux, and Windows (an activated virtual environment inherited by Antigravity is sufficient).
- **Git** on `PATH` for Git-baseline verification tracking, Impact drift calibration, and feature-branch workflows.

The plugin never installs Python, creates global aliases, or rewrites global `PATH` or user configuration automatically.

## Install

### Option 1: Install globally from GitHub via `agy` CLI

```bash
agy plugin install https://github.com/Ssojux2/high-agency-agy
```

Or install from a local clone:

```bash
agy plugin install ./high-agency-agy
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

## Core behavior

`high-agency-coding` defaults to **single-agent execution with the current model**.

It does not require plan artifacts, mandatory TDD, worktrees, subagent fan-out, `/swarm`, full test suites, or review stages for routine tasks.

## Unit difficulty tiers in 0.17.0

Each `high-agency-unit` unit is graded by its hardest fact, and the grade picks the `invoke_subagent` `Model` tier when the unit is delegated or escalated:

| Tier | Example | Antigravity execution |
|---|---|---|
| T1 mechanical | rename, caller migration, config edit | main thread; bulk → `high-agency-builder` on `flash` / low |
| T2 standard | one module, data shape named, check known | main thread or `high-agency-builder` on `flash` / medium |
| T3 hard | cross-module interface, concurrency, subtle algorithm, auth/data/migration boundary, unlocated root cause | `high-agency-builder` escalated with `Model: "pro"` / high |
| T4 frontier | invariants across many subsystems, or two failed T3 fixes sharing a premise | tool-free `high-agency-advisor` (`pro`) sketches types, signatures, invariants, and unit order; units run at T2/T3 against the sketch |

Small units stay on the main thread regardless of tier; single-agent-first is unchanged. A unit moves up one tier after one fix and one retest fail, never down, and never runs on two tiers for the same question. Details: [`model-routing.md`](plugins/high-agency/skills/high-agency-coding/references/model-routing.md).

## Feature branch and PR in 0.16.0

Feature work runs on its own branch and ends in an open pull request unless the user or repository instructions (`GEMINI.md`, `AGENTS.md`, `CONTRIBUTING.md`) say otherwise:

| Step | When | What happens |
|---|---|---|
| Branch | after read-only inspection, before verification activation | switch to `feat/<slug>` (or `fix/`, `refactor/`) off the default branch |
| Commit | after each unit's check passes | stage only that unit's files; Conventional Commits message |
| PR | after the Finish checks | `git push -u` and `gh pr create` against the default branch; `--draft` while anything is unverified |

The main thread owns every git step; delegated builders never branch, commit, or push. Pre-existing uncommitted changes are never stashed, discarded, or staged. Details: [`branch-and-pr.md`](plugins/high-agency/skills/high-agency-coding/references/branch-and-pr.md).

## Direction vs unit layers in 0.15.0

Two progressive-disclosure skills split direction from implementation:

| Layer | Skill | Owns |
|---|---|---|
| Direction | `high-agency-coding` | Outcome and acceptance criteria, material assumptions, five-line unified preflight, route, Impact budget and drift, verification budget, finish. |
| Unit | `high-agency-unit` | How one unit of code is written: feature / bug-fix / refactor / perf / prototype playbooks, data shape first, guards at boundaries only, behavior-level tests, and an over-implementation checklist run on the diff. |

Handoff contract: direction passes down the acceptance criteria the unit owns, the preflight `Impact:` line with the write boundary, and the allowed verification scope. The unit returns a five-line report (`Unit` / `Files` / `Check` / `Cut` / `Open`).

## Retest policy in 0.14.0

Verification runs are bounded by evidence, not by guard reminders or continuation passes:

| Situation | Behavior |
|---|---|
| Check passed and nothing changed since | Reuse the pass; no repeat run. |
| Check failed | One focused fix, then one retest with at least one new data case. A second failure ends the retry loop: report or escalate. |
| More confidence needed | Add distinct test data (representative, boundary, invalid/edge, regression) in a single run instead of repeating the same run. |

The `PreToolUse` verification hook enforces the first two rows via Antigravity's `{"decision": "deny", "reason": "..."}` contract: an identical verification command on an unchanged snapshot — after a pass, or after a failure with no fix — is denied once with guidance. Issuing the exact same command a second time runs it, so explicit user-requested repeats and external environment fixes are never permanently blocked.

## Coding principles in 0.13.0

| Principle | Behavior |
|---|---|
| Think before coding | Inspect contracts, state material assumptions, and resolve consequential ambiguity; proceed on reasonable reversible defaults. |
| Simplicity first | Build the smallest complete solution and avoid speculative features, dependencies, configuration, or abstractions. |
| Surgical changes | Keep edits tied to the requested outcome, preserve surrounding style, and clean up only code made unused by this change. |
| Goal-driven execution | Choose observable acceptance criteria and checks that can expose a wrong result; finish with sufficient fresh evidence. |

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

Before the first code/config mutation, High Agency emits one unified preflight from the same read-only inspection:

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
