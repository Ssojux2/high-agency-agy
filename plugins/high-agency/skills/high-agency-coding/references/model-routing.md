# Model routing — Google Antigravity

Read this when a task may be better served by another model or agent than the current main thread. It lists what this harness offers. Whether to use any of it is your judgment.

## Goal

Spend each subtask on the cheapest model that can do it reliably, and put the strongest reasoning where one decision changes everything after it. The main thread stays the integrator and owns the result. Delegation has a cost (handoff, duplicated context, a second thing to verify), so it has to buy something: lower cost, a stronger view of the bottleneck, or real parallelism.

Delegate through `invoke_subagent` with a bundled role. Do not start `/swarm` unprompted.

## Models this harness offers

Antigravity subagents are routed by tier, not by model ID: `invoke_subagent` and agent files accept `inherit`, `flash_lite`, `flash`, and `pro`. Roles are bound to tiers, so they follow new releases without edits to the plugin.

| Tier | Observed mapping (agy 1.5.13+, reviewed 2026-12-31) | Good at |
|---|---|---|
| `flash_lite` | Gemini 3.5 Flash-Lite | fast, cheap, deterministic read-heavy work |
| `flash` | Gemini 4 Hydrogen (High) | everyday implementation |
| `pro` | Gemini 4 Hydrogen (XHigh) | hard reasoning |
| `inherit` | the parent conversation's model | staying on the model the user chose |

The mapping is a snapshot reported by users of the CLI, not a contract. It depends on the Antigravity surface, client version, account, and quota, and earlier clients mapped `flash` and `pro` to the same older model. Trust what the running session reports over this table and over anything remembered from training. When the main conversation already runs a stronger model than a tier maps to, `inherit` is the stronger choice.

## Roles

| Role | Tier / desired effort | Tools | Use it for |
|---|---|---|---|
| `high-agency-scout` | `flash_lite` / low | `read_file` | mapping an unfamiliar surface without filling the main context |
| `high-agency-verifier` | `flash_lite` / low | `read_file`, `run_command` | running named checks and reporting exactly what happened |
| `high-agency-builder` | `flash` / medium | read + write + `run_command` | an isolated work package, written as `high-agency-unit` units |
| `high-agency-planner` | `pro` / high | `read_file` | one hard architecture or root-cause decision |
| `high-agency-advisor` | `pro` / medium | none | strategy across a large codebase or a long horizon, from a packet you prepare |
| `high-agency-deep-critic` | `pro` / xhigh | none | a rare last look at a security-critical or high-impact surface |

The advisor and deep-critic carry no tools on purpose: gather the evidence first and hand over a compact packet, so the strongest reasoning goes to the bottleneck rather than to file traversal. Bundled roles do not receive `invoke_subagent`, so they cannot spawn agents of their own. The `effort` values record desired policy; the host decides what it serves.

## Routes

The preflight's `Route` names the task's main bottleneck. `Model` names the role and tier that answer it.

| Route | Bottleneck | Role |
|---|---|---|
| `DIRECT` | none; the main thread is the right worker | current main model |
| `CHEAP DELEGATE` | broad read-only mapping, deterministic search, command and test reporting | scout or verifier |
| `BUILDER` | an isolated package where delegation saves context or runs in parallel | builder |
| `STRONG REASONING` | ambiguous architecture, a high-impact boundary, a root cause that decides the implementation | planner |
| `FRONTIER ESCALATION` | codebase-wide or long-horizon strategy, or reasoning that stronger attempts did not resolve | advisor; deep-critic for the rare capability-critical case |

A non-DIRECT route is a decision to dispatch (`TypeName: "high-agency-..."`), so dispatch before doing that thinking yourself. If later evidence changes what is needed, say so and act on it; the first preflight stays as written.

## Unit tiers

`high-agency-unit` grades a unit T1–T4. When a unit is delegated or escalated, the tier sets the `invoke_subagent` `Model`.

| Tier | Writer | Tier / effort |
|---|---|---|
| T1 mechanical | main thread; bulk edits → `high-agency-builder` | `flash` / low |
| T2 standard | main thread or `high-agency-builder` | `flash` / medium (the role default) |
| T3 hard | `high-agency-builder` with `Model: "pro"` | `pro` / high |
| T4 frontier | `high-agency-advisor` sketches types, signatures, invariants, and unit order; the units are then written at T2/T3 | `pro` / medium |

One T3 fact makes the whole unit T3; split a unit that mixes a hard core with mechanical bulk. A unit that fails at its tier moves up one, and one question goes to one tier at a time. The advisor advises and does not write the code.

## A good handoff

A delegate starts cold. Give it the smallest packet that still lets it be right: the goal and the criteria it owns, the evidence it needs (facts kept apart from assumptions), its write boundary and limits, what to send back, and when to stop and return instead of exploring. For the builder, include the Impact line and the installed path of `high-agency-unit/SKILL.md`; it returns the unit report.

Keep fan-out shallow. Two concurrent delegates is the normal ceiling, three only for three independent workstreams with non-overlapping writes. Use `Workspace: "share"` only when parallel writers need isolated working trees.

## What the runtime decides

- `Model` is an enum. Pass a tier, not a versioned model string, unless the live `invoke_subagent` schema says otherwise; inspect it instead of assuming.
- The session model the user selected and workspace policies are intentional. Never rewrite `~/.gemini/antigravity-cli/settings.json` or `~/.gemini/config/config.json`, and never write a discovered model string into the plugin.
- Routing needs no API key, SDK install, paid model probe, or nested `agy` session.

## When a tier is unavailable

Do not block the task on a preferred tier or on quota. Fall back once along the chain, then continue on `inherit` and say so.

- scout / verifier: `flash_lite` → `flash` → `inherit`
- builder (T1/T2): `flash` → `inherit`
- planner / builder (T3): `pro` → `inherit`
- advisor / deep-critic: `pro` → `inherit`

## Evidence

The tier you requested, the model the host resolved, and the model that actually served the work are three different facts. `hooks/routing_observer.py` records what the host exposes for `invoke_subagent` (`requested`, plus `resolvedModel` and `modelsUsed` when present); read it with:

```sh
python "<plugin-root>/hooks/routing_observer.py" --report --conversation-id "<conversation-id>"
```

Fields the host does not expose stay UNVERIFIED, and a route counts as executed only when the role was actually dispatched. `high-agency-doctor` reports the same evidence read-only.

## Sources

Tier mapping reviewed 2026-12-31 from public reports against the Antigravity CLI issue tracker (`google-antigravity/antigravity-cli` #1496, #1551) and the Google AI developer forum. They describe observed behavior on specific client versions, not a documented guarantee.
