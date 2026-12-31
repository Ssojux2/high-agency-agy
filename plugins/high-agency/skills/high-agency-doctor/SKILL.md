---
name: high-agency-doctor
description: >-
  Diagnose High Agency installation, hook activation, native Antigravity subagent routing,
  model/effort overrides, and missing runtime evidence in Google Antigravity without changing
  project files or settings.
---

# High Agency Doctor — Google Antigravity

Goal: tell the user, without changing anything, whether this installation's guard and routing actually work, and which claims remain UNVERIFIED. The checks below are the evidence to gather; order and depth are your call. Do not run model probes unless the user explicitly asks for them (`--probe-models`).

## Prerequisites and safe settings

1. Run `agy --version`, `python --version`, and `git --version`. The native hook launcher in `hooks.json` requires **Python 3.10+ available as `python`** on Windows, Linux, and macOS (an activated virtual environment inherited by Antigravity is sufficient). Report a missing or older interpreter; do not install Python, add aliases, or rewrite global configuration automatically.
2. Run `agy plugin list --json` (when `agy` is on PATH) and verify that `high-agency` is installed, `"enabled": true`, and exposes the expected 4 skills, 6 agents, and 3 named hooks (`high-agency-verification`, `high-agency-routing-observer`, `high-agency-stop`).
3. Inspect only safe plugin/model fields in `~/.gemini/config/config.json` (specifically `plugins.high-agency.enabled`) and `~/.gemini/antigravity-cli/settings.json` using JSON parsing when accessible. Do **not** print full settings files, credentials, or unrelated environment values.
4. Treat static configuration and live hook delivery separately. A valid `hooks.json` or `agy plugin list` entry does not prove that hooks executed in the current session; treat missing recorded events as **UNVERIFIED**.

## Hook execution diagnostic

Resolve `<plugin-root>` from this skill's directory (`../..`) and run:

```sh
python "<plugin-root>/scripts/diagnose_hooks.py"
```

If `python` is missing or older than 3.10, use an already installed Python 3 (`python3` or `py -3`) to start the diagnostic; it still tests the configured `python` launcher from `hooks.json` separately and reports the launcher mismatch. Pass `--agy` with a known `agy` executable path if not on PATH, or `--agy-version` if running inside a desktop/IDE surface where `agy` CLI is unavailable.

The diagnostic executes the configured hook commands via the platform shell (`sh -c` on Unix, `cmd /c` on Windows) from the plugin directory with synthetic Antigravity camelCase payloads (`PreInvocation`, `PreToolUse`, `PostToolUse`, `Stop`) in an isolated temporary Git repository. It makes no model calls and touches no user or project files. Report launcher fixture results separately from current-conversation hook delivery.

## Inventory and input capabilities

Read `../high-agency-coding/references/model-routing.md`. Inspect the live `invoke_subagent` tool schema before selecting a `Model` override:

- Tier-only schemas accept `inherit`, `flash_lite`, `flash`, and `pro`. Do not pass arbitrary versioned model IDs into a tier-only enum schema.
- Pass an exact catalog ID only when the exposed input schema explicitly permits it.
- Separate tier selection, freshness, account entitlement, and actual subagent dispatch. Without explicit host serving metadata, latest-version freshness and served identity remain **UNVERIFIED**.

## Recorded routing evidence

Read the current conversation's observer report using the current `<conversation-id>` supplied by Antigravity's `<user_information>` context:

```sh
python "<plugin-root>/hooks/routing_observer.py" --report --conversation-id "<conversation-id>"
```

If no conversation ID is available, run `--report` alone and report current-conversation observations as **UNVERIFIED**. Never scan for or auto-select another conversation's state file.

Interpret fields separately:

| Evidence | Meaning |
|---|---|
| `requested` and its source | Explicit `toolCall.args.Model` or desired bundled role default (`flash_lite`, `flash`, `pro`); effort is requested policy |
| `resolvedModel` | Explicit host resolution metadata, when exposed |
| `modelsUsed` | Explicit host-reported serving history; never inferred from answer prose or parent `modelName` |
| `dispatch_status` | `dispatched`, `launched`, `completed`, `failed`, or `response_observed` |
| `fallback_status` | Observed model difference/swap or `unverified` |
| `effort_status` | `unverified` unless explicit host metadata exposes served effort |
| `capabilities` | Documented adapter support, not proof of the active client's behavior |

The observer stores bounded model/identity metadata only and never copies prompts, answers, errors, or credentials.

## Optional model probe

Only if the user explicitly asks to probe models or supplies `--probe-models`, dispatch one minimal bounded `invoke_subagent` call (preferring tool-free `high-agency-advisor` or read-only `high-agency-scout`) using supported input fields. Report dispatch status and observed metadata honestly without rewriting global settings or starting nested CLI sessions.

## Output

Return `Check | Status | Detail` for `agy` CLI & plugin state, Python/Git & hook launcher fixture, `invoke_subagent` input schema capabilities, `requested`/`resolvedModel`/`modelsUsed`, `effort_status`, and `fallback_status`. Then list actionable warnings only, referencing the fallback chains in `model-routing.md`.
