---
name: high-agency-coding
description: >-
  Use when implementing, debugging, refactoring, reviewing, or planning code in Antigravity
  where autonomous execution and evidence-based verification are useful; defaults to single-agent
  execution and escalates subagent models, effort, verification, or review only when they
  materially improve correctness or efficiency.
---

# High Agency Coding

Use the model's own judgment aggressively. Add process only when it changes the probability of a correct result.

This skill is the **direction layer**: outcome, scope, route, verification budget, finish. Writing the code is the **unit layer**: [`high-agency-unit`](../high-agency-unit/SKILL.md).

## Invariants

Keep only these invariants:

- **Outcome** — know the observable goal, proof of completion, and boundaries.
- **Progress** — make independently verifiable progress rather than narrating process.
- **Evidence** — verify the changed behavior after the last relevant edit.
- **Scope** — avoid unrelated changes.
- **Escalation** — spend stronger models, deeper effort, broader tests, and review only where they have leverage.

## Default execution

Start single-agent with the current model.

Do not create a plan artifact, subagent, worktree, TDD cycle, broad test run, or review stage by default.

A local reversible change is one unit: inspect enough context to act, run it through `high-agency-unit`, and finish when its evidence is sufficient.

For uncertain or multi-step work, keep a short working plan in context. Ask the user only when materially different interpretations affect outcomes, side effects, or irreversible choices.

## Direction and unit handoff

Set direction here; do not design the implementation here.

- **Acceptance criteria** — before editing, translate the request into observable criteria and, for each, the smallest check that could disprove it. Keep them in task context, not in extra preflight fields; the five-line preflight below stays unchanged.
- **Assumptions** — inspect relevant code, callers, and contracts first. For a reversible, low-risk choice, state the assumption and proceed. If unresolved interpretations would materially change the outcome, side effects, or authorization, ask one focused question and continue independent work. Do not silently choose a consequential interpretation or re-ask for authority already granted.
- **Units** — split the work into the fewest units that each end in a check. Most tasks are one unit. Pair each unit with its criterion; keep the list in context, not in a document.

Every unit of code work follows `high-agency-unit`, whether the main thread or a delegate writes it. Handoff contract:

| Direction passes down | Unit returns |
|---|---|
| Outcome: the acceptance criteria this unit owns and their checks | `Unit` / `Files`: what changed and where |
| Budget: the preflight `Impact:` line and the write boundary | `Check`: the command or surface exercised and the observed result |
| Scope of proof: the route and the verification scope allowed | `Cut` / `Open`: what the over-implementation checklist removed; unverified criteria, budget pressure, risk |

For a **BUILDER** route, put these three inputs and the installed path of `high-agency-unit/SKILL.md` in the handoff packet; the builder returns the unit report. A unit never widens outcome, budget, or verification scope on its own; it reports the pressure and direction applies the drift policy below. Reuse a unit's reported evidence while it is valid after the last relevant edit; do not rerun its check to confirm.

Stop once the acceptance criteria have sufficient fresh evidence. If blocked or unable to verify, report the gap rather than expanding scope, weakening checks, or looping indefinitely.

Read [direction examples](references/coding-principles.md) when ambiguity or the choice of a meaningful check needs a concrete case.

## Feature branch and PR

Feature work (new or changed behavior in a git repository) runs on its own branch and ends in a pull request, unless the user or the repository's instructions say otherwise. The main thread owns all git steps; delegates never branch, commit, push, or open PRs.

1. **Branch** — after read-only inspection and before activating verification, switch to `<type>/<slug>` (`feat/…`, `fix/…`, `refactor/…`) off the default branch. Never stash, discard, or commit pre-existing uncommitted changes.
2. **Commit per unit** — after each unit's check passes, commit only that unit's files with a Conventional Commits message.
3. **PR after Finish** — push the branch and open a PR against the default branch (`--draft` while anything is unverified). Do not merge.

Read [branch-and-pr](references/branch-and-pr.md) before the first branch step; it holds the exact commands, skip conditions, PR body format, and what to do when push or `gh` is unavailable.

## Activate verification

Reading this `SKILL.md` through `read_file` activates verification automatically when the plugin's `PreToolUse` hook is enabled. Before the first project mutation, if automatic read activation was not used, run `python "<installed-plugin-root>/hooks/verification_state.py" --activate` via `run_command` (resolving `<installed-plugin-root>` from this skill's directory). Require Python 3.10+ exposed as `python`. Do not install an interpreter or change global settings automatically.

The `PreToolUse` hook binds activation to the live `conversationId` payload and captures the Git baseline; an already active task is preserved. If hooks are disabled, continue with manual verification and report the guard as UNVERIFIED.

## Unified preflight

After enough read-only inspection to understand the likely task shape, but **before the first code/config mutation**, write exactly one compact five-line preflight block:

```text
Preflight: <one short task-shape summary>
Complexity: low | medium | high | frontier
Route: DIRECT | CHEAP DELEGATE | BUILDER | STRONG REASONING | FRONTIER ESCALATION
Model: <current main model or bundled role + native Model tier + desired effort>
Impact: local | files<=2 | modules<=1 | boundary=private
```

Derive all five lines from the **same inspection**. Do not summarize first and then independently reconsider routing.

Before a non-DIRECT preflight, read `references/model-routing.md` and inspect the live `invoke_subagent` input schema (`Model: inherit | flash_lite | flash | pro`). Refresh once per task before the first delegation, and again after a client/account change or a model rejection. DIRECT tasks do not need a model lookup.

Use this mapping:

- **DIRECT** — local, obvious, bounded work. `Model: current main model`.
- **CHEAP DELEGATE** — broad read-only mapping, deterministic search, or targeted command/test reporting. Use `high-agency-scout` or `high-agency-verifier` with `flash_lite` and low effort.
- **BUILDER** — an isolated implementation package where delegation saves main-context cost or enables genuinely independent work. Use `high-agency-builder` with `flash` and medium effort (`Workspace: "share"` only for non-overlapping parallel writes). Each unit's difficulty tier picks its model: `flash` for T1/T2, `pro` for T3, and a tool-free `high-agency-advisor` (`pro`) sketch first for T4 (see `references/model-routing.md` → "Unit tiers").
- **STRONG REASONING** — ambiguous architecture, security/high-impact boundaries, difficult cross-system reasoning, or a root cause whose answer materially changes implementation. Use `high-agency-planner` with `pro` and high effort before implementation.
- **FRONTIER ESCALATION** — long-horizon/codebase-wide strategy or a hard reasoning bottleneck that warrants frontier reasoning. Use tool-free `high-agency-advisor` with `pro` and medium effort; reserve `high-agency-deep-critic` with `pro` and xhigh effort for rare capability-critical cases.

If `Route` is anything other than **DIRECT**, read `references/model-routing.md` and dispatch the selected bundled role via `invoke_subagent` before performing the delegated cognitive work. Check the live `Model` enum schema (`inherit`, `flash_lite`, `flash`, `pro`): tier-only enum schemas accept supported tiers, not arbitrary versioned IDs. Pass an exact model ID only when the exposed schema permits it. Do not first attempt the whole problem on the current model merely to earn permission to route it.

Bundled `flash_lite`, `flash`, and `pro` tiers are compatibility defaults, not proof of the newest served release. Keep requested tier/effort, `resolvedModel`, and `modelsUsed` distinct; missing host fields remain UNVERIFIED. Respect explicit user/admin pins and report conflicts instead of rewriting settings.

The preflight selects the **primary cognitive bottleneck**. Add a second delegated role later only when new evidence creates a distinct need. The main thread remains the integrator and does not silently replace the primary conversation model.

### Preflight immutability and drift

The first `Impact:` line is immutable because the hooks use it as the scope baseline. If the task grows, record scope drift rather than rewriting the original preflight; do not emit a replacement preflight.

Before finishing, compare the actual diff against the original Impact estimate (`local | propagating | high`, `files<=N`, `modules<=N`, `boundary=private | shared-api | high-impact`):
- **match** → keep the normal targeted-verification path;
- **minor drift** → extend verification only to the newly affected surface;
- **major drift or boundary expansion** → inspect the focused final diff, broaden verification only for the expanded risk, and escalate model/effort only if the new scope creates a real cognitive bottleneck.

## Adaptive orchestration

Delegation is an optimization, not a ritual. Stay single-agent unless at least one is true:

- two or more independent workstreams can proceed without conflicting writes;
- a large unfamiliar codebase needs broad read-only mapping;
- architecture, security, or a cross-system decision has high leverage;
- the same underlying failure survives two evidence-based attempts;
- a bounded mechanical/repetitive subtask can be offloaded much more cheaply;
- the user explicitly asks for multi-agent work.

Give subagents narrow goals and ask for concise evidence, not long prose. Do not delegate a task that the current model can finish faster with context it already holds.

## Verification budget

Use the smallest scope that can falsify the change:

1. **Touched** — nearest relevant test, module, package, typecheck, lint, or runtime probe.
2. **Affected** — dependents or related tests if the change can propagate.
3. **Broad** — full package/workspace only when shared APIs, schemas, migrations, dependencies, build/deploy config, release-critical risk, or unclear impact justify it.

Prefer repository-native selective mechanisms already present. Reuse still-valid evidence; a later edit invalidates only evidence that edit can affect.

### Run once, retest once, vary the data

- **Pass → stop.** A check that passed on the current snapshot is final evidence. Do not rerun it to "confirm", after a guard reminder, or at a continuation pass unless an edit since then can affect what it covers.
- **Fail → one fix, one retest.** Diagnose the failure, make one focused fix, then rerun that check once. Do not rerun a failing check with no change in between. If the retest fails again, stop retrying: report the evidence or escalate per Failure handling.
- **Vary the data, not the repetitions.** Get confidence from distinct test data in a single run (representative, boundary, invalid/edge, regression), not from repeating the same run. The retest after a fix must include at least one case that differs from the failing run.

With hooks active, an identical rerun on an unchanged snapshot is denied once at `PreToolUse`. Issue it again only when the user explicitly asked for a repeat run or an external environment cause was fixed.

## Conditional review and failure handling

Perform a focused final diff review only when risk warrants it: multi-file/cross-module changes, high-impact shared paths, large diffs, or explicit user request.

- Do not repeat an unchanged failed approach or rerun an unchanged failing check.
- A failing check gets one focused fix and one retest with new test data; a second failure ends the retry loop.
- Never weaken tests, checks, assertions, or graders merely to obtain green output.
- If a problem remains primarily cognitive after two good attempts, escalate model/effort before increasing loop count.

## Finish

Before claiming completion, confirm:

- the actual requested behavior is supported by fresh evidence valid after the last relevant edit;
- every unit report's `Open:` item is resolved or stated;
- conditional diff review, if triggered, found no scope drift;
- unresolved risk is stated plainly.

Then, for feature work, push and open the PR per [branch-and-pr](references/branch-and-pr.md). Report what changed, the verification that matters, any remaining blocker, and the branch and PR URL when one was opened.
