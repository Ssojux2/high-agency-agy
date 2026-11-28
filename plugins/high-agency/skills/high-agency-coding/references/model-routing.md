# Adaptive Model and Effort Routing — Google Antigravity

Load this reference only when delegation is justified by the parent skill.

## Contents

- [Tier schema and model selection](#tier-schema-and-model-selection)
- [Runtime evidence](#runtime-evidence)
- [Available roles](#available-roles)
- [Stage guidance and unit tiers](#stage-guidance)
- [Explicit fallback chains](#explicit-fallback-chains)
- [Delegation budget and handoff packet](#delegation-budget)

## Principle

Keep the current main model as integrator. Use bundled plugin subagents via `invoke_subagent` only when a different capability/cost tier or isolated context materially helps.

Do not spawn subagents (or start `/swarm`) merely to imitate a team. Handoff and duplicate context are costs.

This plugin provides role subagents (`agents/high-agency-*.md`) with Antigravity model tiers (`flash_lite`, `flash`, `pro`) and desired effort levels in frontmatter. Those are compatibility defaults, not immutable model-version pins. If a requested tier is unavailable or restricted, follow the explicit fallback chain and continue.

## Tier schema and model selection

1. Before the first delegation in each task, inspect the live `invoke_subagent` tool schema in the current Antigravity session. Standard tier-only schemas expose `Model` as an enum of `inherit`, `flash_lite`, `flash`, and `pro`. Reuse that inspection within the task and refresh after an account/client change or a rejected dispatch.
2. When `invoke_subagent` exposes an alias/tier-only schema (`inherit`, `flash_lite`, `flash`, `pro`), select the appropriate supported tier (`flash_lite`, `flash`, or `pro`) rather than passing an arbitrary versioned model string that the enum rejects. Pass an **exact model ID only when the schema allows it**. Keep the role's tool restrictions and bounded task intact. Do not write discovered model strings back into the installed plugin or global settings.
3. Do not assume a versionless tier alias guarantees the globally newest model release: `inherit` reuses the parent conversation's model, and tier mappings depend on the active Antigravity surface, account, and quota. Without explicit host serving metadata, report latest availability unverified; never fabricate a full model ID from memory.
4. Respect user-selected session models (`Model Selection` in Antigravity) and workspace policies. Do not silently mutate `~/.gemini/antigravity-cli/settings.json` or `~/.gemini/config/config.json`.
5. Choose only effort levels supported by the host; bundled `low` / `medium` / `high` / `xhigh` values in agent frontmatter record desired policy.
6. Use at most one refresh and one supported fallback attempt after a dispatch rejection, then continue on `inherit` (the current main model).
7. No API key discovery, new SDK installation, paid model probe, nested `agy` session, or global config rewrite is part of this routing policy.

## Runtime evidence

Separate input-schema inspection, latest-release freshness, account entitlement/quota, and actual `invoke_subagent` dispatch. The bundled `hooks/routing_observer.py` observes `PostToolUse` for `invoke_subagent`, recording `requested` (`model`, `model_source`, `role`, `effort`, `workspace`), plus `resolvedModel` and `modelsUsed` only when explicitly exposed by the host.

Read a conversation explicitly with:

```sh
python "<plugin-root>/hooks/routing_observer.py" --report --conversation-id "<conversation-id>"
```

`--report` alone reports adapter capabilities and leaves current-conversation observations `unverified`. Missing host fields stay `unverified`; neither `resolvedModel` nor `modelsUsed` is reconstructed from subagent prose or the parent hook's `modelName`.

## Available roles

| Role | Model tier / desired effort | Tools | Use |
|---|---|---|---|
| `high-agency-scout` | `flash_lite` / low | `read_file` | broad read-only mapping, symbol/file inventory, dependency path discovery |
| `high-agency-verifier` | `flash_lite` / low | `read_file`, `run_command` | targeted test execution, command results, deterministic verification reporting |
| `high-agency-builder` | `flash` / medium (`pro` on T3) | `read_file`, `edit_file`, `write_file`, `run_command` | isolated implementation unit when delegation saves context or enables parallel work |
| `high-agency-planner` | `pro` / high | `read_file` | complex architecture, ambiguous cross-system decisions, difficult root-cause reasoning |
| `high-agency-advisor` | `pro` / medium | `[]` (tool-free) | ambitious codebase-wide strategy, long-horizon planning, T4 unit sketches |
| `high-agency-deep-critic` | `pro` / xhigh | `[]` (tool-free) | rare final escalation for security/high-impact/long-horizon hard reasoning |

## Unified-preflight routing principle

The parent skill emits one unified five-line preflight before the first mutation. For a non-DIRECT route, actually dispatch the matching bundled role named in `Model` via `invoke_subagent` (`TypeName: "high-agency-..."`); merely stating that `pro` or `flash_lite` would help does not count as executed routing. If execution stays on the main thread, record that execution stayed on the current model.

`high-agency-advisor` and `high-agency-deep-critic` are deliberately **tool-free one-shot reasoners**: the main thread or `high-agency-scout` (`flash_lite`) gathers a compact evidence packet first, and the tool-free `pro` advisor/critic reasons strictly over that packet without spending frontier tokens on file traversal.

## Stage guidance

### Planning

- Local/obvious: main thread; no planner.
- Normal multi-step: current main model with a short working plan.
- Large unfamiliar repo: `high-agency-scout` (`flash_lite`), then main thread.
- Everyday complex architecture or hard root cause: `high-agency-planner` (`pro` / high).
- Ambitious codebase-wide or long-horizon strategy: gather evidence with main/scout, then `high-agency-advisor` (`pro` / medium, tool-free) on a bounded packet.
- Capability-critical security/invariant review: `high-agency-deep-critic` (`pro` / xhigh, tool-free) on a bounded packet, rarely.

### Implementation

- Small/local: main thread directly.
- Isolated work package or parallel independent component: `high-agency-builder`, following `high-agency-unit` and returning its 5-line unit report. Use `Workspace: "share"` in `invoke_subagent` only when parallel writers need isolated working trees; otherwise keep `Workspace: "inherit"` with non-overlapping write boundaries.
- Keep integration, git branching/commits/PRs, and final acceptance in the main thread.

### Unit tiers

`high-agency-unit` grades each unit T1–T4 by its hardest fact. When a unit is delegated or escalated, the tier sets the `invoke_subagent` `Model`:

| Tier | Writer | Model / effort | Independent check |
|---|---|---|---|
| T1 mechanical | main thread; bulk → `high-agency-builder` | `flash` / low | `high-agency-verifier` (`flash_lite`) when a command proves it |
| T2 standard | main thread or `high-agency-builder` | `flash` / medium (frontmatter default) | main thread or verifier |
| T3 hard | `high-agency-builder` with `Model: "pro"` | `pro` / high | verifier runs the unit's check; main thread checks the diff against the checklist |
| T4 frontier | `high-agency-advisor` sketches; units then run as T2/T3 | `pro` / medium; `high-agency-deep-critic` (`pro` / xhigh) only for capability-critical final review | per the units' own tiers |

- The hardest fact decides: one T3 fact makes the whole unit T3. If a unit mixes a T3 core with T1 bulk, split it.
- Escalate one tier after one fix and one retest fail; two failed T3 fixes sharing a premise go to the T4 `high-agency-advisor` with a compact packet (reproduction, failed hypotheses, shared belief). Never run two tiers on the same question.
- The tool-free advisor never writes code: it returns types, signatures, invariants, and unit order, and `flash` or `pro` implements against that sketch.

## Explicit fallback chains

Do not block the task if a preferred subagent tier is unavailable or out of quota:

- **scout / verifier:** `flash_lite` (low) → `flash` (low/medium) → `inherit` (current main model)
- **builder (T1/T2):** `flash` (medium) → `inherit` (current main model)
- **planner / builder (T3):** `pro` (high) → `inherit` (current main model)
- **advisor / deep-critic (T4):** `pro` (medium/xhigh) → `inherit` (current main model)

Never start `/swarm` unprompted as a fallback mechanism; use ordinary bounded `invoke_subagent` calls or stay in the main thread.

## Delegation budget

Keep orchestration shallow:

- Default to **at most 2 concurrent delegated agents**.
- Use 3 only for 3 clearly independent workstreams with non-overlapping writes.
- Bundled High Agency agents intentionally do not receive `invoke_subagent`, preventing recursive subagent trees.

## Handoff packet

Give each delegated role the smallest self-contained packet that preserves correctness:

1. **Goal** — one bounded question or deliverable tied to the authorized outcome and observable acceptance conditions.
2. **Evidence** — exact file paths/excerpts, symbols, errors, or observations needed; separate facts from assumptions.
3. **Constraints** — Impact budget, write boundary, allowed verification scope, and (for `high-agency-builder`) the installed path to `high-agency-unit/SKILL.md`.
4. **Expected return** — concise findings, strategy sketch, or the 5-line `high-agency-unit` report (`Unit` / `Files` / `Check` / `Cut` / `Open`).
5. **Stop condition** — return instead of exploring beyond the delegated surface; surface unresolved material decisions under `Open`.
