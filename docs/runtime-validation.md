# Runtime Validation — Google Antigravity (`agy`)

This document separates local structural/fixture validation from checks requiring an authenticated Antigravity model session.

## Supported validation layers

| Layer | Target | What it checks |
| --- | --- | --- |
| Python hook regression suite | Python 3.10+ on macOS, Linux, Windows | Antigravity camelCase hook I/O (`PreInvocation`, `PreToolUse`, `PostToolUse`, `Stop`), Git/native snapshots, `transcript.jsonl` + `transcript_full.jsonl` cursors, file locking, retest policy, Impact drift, bounded continuation |
| Isolated launcher fixture | `plugins/high-agency/scripts/diagnose_hooks.py` | Platform shell execution (`sh -c` / `cmd /c`) from the plugin root with `PLUGIN_ROOT` and `PLUGIN_DATA`, UTF-8 stdin, non-ASCII/spaced workspace paths |
| Native `agy` CLI validation | `scripts/validate_agy_plugin.py` (`agy plugin validate --strict` + `agy plugin install`) | Strict manifest/YAML/hook validation, CRLF Markdown resilience, isolated `HOME` installation, and `agy plugin list --json` registration of all 4 skills, 6 agents, and 3 hooks |
| Live Antigravity session | Authenticated `agy` CLI / Antigravity 2.0 / IDE | Actual hook delivery, `invoke_subagent` dispatch, served-model metadata where exposed, sandbox permissions |

## Run the automated checks

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
python plugins/high-agency/scripts/diagnose_hooks.py
python scripts/validate_agy_plugin.py
```

`scripts/validate_agy_plugin.py` accepts `--agy /absolute/path/to/agy` and `--output /path/to/report.json`. When `agy` is installed on the machine, it runs:

1. `agy plugin validate --strict --json plugins/high-agency` (verifying zero errors and zero warnings);
2. `agy plugin validate --strict --json` on a CRLF-converted copy of the plugin so Windows Git checkouts cannot break YAML frontmatter;
3. `agy plugin install` into an isolated temporary `HOME`, followed by `agy plugin list --json` to confirm all 4 skills, 6 agents, and 3 named hooks are registered cleanly without touching `~/.gemini`.

## Hook troubleshooting

Run the isolated diagnostic from the repository or installed plugin root:

```bash
python plugins/high-agency/scripts/diagnose_hooks.py
```

| Symptom | Cause or next check |
| --- | --- |
| `hooks.json` ignored on native plugin | Native Antigravity plugins require `hooks.json` directly at the plugin root (`plugins/high-agency/hooks.json`), not `hooks/hooks.json`. |
| `configured_interpreter` fails (`python` missing or `< 3.10`) | Antigravity runs hook commands via `sh -c` (Unix) or `cmd /c` (Windows). Ensure `python` on the inherited `PATH` points to Python 3.10+. |
| Long response hides `Impact:` or `<!-- high-agency:continue -->` | Antigravity compacts `transcript.jsonl` with `truncated_fields`; `state_store.canonical_transcript_path` automatically resolves paired `transcript_full.jsonl` files when present. |
| Stop hook does not block `Ctrl+C` or errors | Intentional: `stop_loop.py` checks `terminationReason` and immediately returns `{"decision": "stop"}` unless `terminationReason` is `NO_TOOL_CALL` (or omitted). |

## 0.18.0 goal-first guidance checks (2026-12-31)

This release rewrites the skills and role prompts as goal statements and records the current tier mapping in the routing reference. `hooks.json`, the hook scripts, role tier/effort metadata, the five-line preflight block, and the continuation marker are unchanged.

Local Linux checks with Python 3.13:

- Regression suite: 39 tests, all passed.
- Instruction contract: `tests/test_guidance_contract.py` feeds the skill's own preflight example to the Impact hook's parser and the skill's continuation marker to the Stop hook's parser, so the instructions cannot drift from what the hooks read. It also keeps the three guidance skills free of numbered procedures and checklists. `tests/test_routing_profiles.py` checks the role tier/effort pairs, tool boundaries, routes, unit tiers, and fallback chains.
- Hook launcher diagnostic: `plugins/high-agency/scripts/diagnose_hooks.py --agy-version 1.5.19` passed in its isolated temporary repository.

Not run: `scripts/validate_agy_plugin.py` and `agy plugin validate --strict`, because no `agy` CLI was available where this change was made. The tier mapping in the routing reference comes from public user reports against specific client versions, not from a run of this plugin. These checks do not show that goal-first guidance produces better results than the 0.17.0 playbooks; that needs the `evals/` scenarios run with matched models and budgets.
