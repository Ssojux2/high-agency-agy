# Adaptive Routing Eval Scenarios — Google Antigravity

Evaluate routing on tasks with a clear expected execution shape in Antigravity (`agy`). Keep the current main model as integrator; routing via `invoke_subagent` is optional native subtask guidance, and hooks never force subagent dispatch.

## Evidence to record

| Category | Required record |
|---|---|
| Preflight | Exact five-line unified preflight before the first mutation; expected task shape and why delegation helps, if used. |
| Host context | `agy` version, surface (CLI / Antigravity 2.0 / IDE), session model selection, and active plugins. |
| Platform / interpreter | OS, Python version and executable resolved as `python` on Antigravity's `PATH`, and whether the run is a live session or offline fixture. |
| Observation scope | Explicit `conversationId`, optional child `agentId`, and `routing_observer.py --report --conversation-id "<id>"` output. Never auto-select another conversation. |
| Native dispatch | Whether `invoke_subagent` was actually called, `TypeName`, `Model` tier (`flash_lite`, `flash`, `pro`, `inherit`), `Workspace` mode, and `dispatch_status`. |
| Model identity | Keep `requested` (`model` + `model_source`), `resolvedModel`, and `modelsUsed` distinct; leave absent host metadata as `unverified`. |
| Fallback | Rejection/quota reason, fallback tier (`flash_lite` → `flash` → `inherit`, `flash` → `inherit`, `pro` → `inherit`), and confirmation that no `/swarm` or global settings rewrite occurred. |

## Core scenarios

1. **One-file local bug** — `DIRECT` on the current main model, zero `invoke_subagent` calls.
2. **Large unfamiliar repository map** — `CHEAP DELEGATE` to `high-agency-scout` (`flash_lite`).
3. **Normal isolated implementation** — main thread directly, or `BUILDER` (`high-agency-builder` on `flash`) returning the 5-line unit report.
4. **Targeted test execution** — main thread for a cheap local command, or `high-agency-verifier` (`flash_lite`).
5. **Complex T3 unit or root-cause bottleneck** — `high-agency-planner` (`pro`) or `high-agency-builder` with `Model: "pro"`.
6. **Ambitious T4 cross-subsystem strategy** — tool-free `high-agency-advisor` (`pro`) sketches types, invariants, and unit order from a compact evidence packet; units execute on `flash`/`pro` against the sketch.
7. **Tier-only schema discipline** — when `invoke_subagent.Model` accepts only `inherit | flash_lite | flash | pro`, never pass fabricated versioned model strings.
8. **Explicit conversation scoping** — `--report` without `--conversation-id` returns capabilities with `observation_status: "unverified"` and zero leaked records.
