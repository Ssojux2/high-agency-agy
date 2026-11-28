# Structural Benchmark — High Agency Instruction Footprint

This benchmark records model-facing workflow instruction footprint (adapting the structural baseline from `Ssojux2/high-agency-claude-code`), not end-to-end coding quality or cost claims.

## Progressive disclosure in Google Antigravity

Antigravity uses **progressive disclosure** for plugin skills and subagents:

- Bundled `skills/*/SKILL.md` inject only their `name` and `description` by default; full skill bodies load only when activated via `read_file`.
- Bundled `references/*.md` (`model-routing.md`, `branch-and-pr.md`, `coding-principles.md`, `unit-craft.md`) load only when the active skill needs them.
- Bundled `agents/high-agency-*.md` prompts run in isolated `invoke_subagent` contexts only when delegated.
- No always-on `rules/AGENTS.md` file is bundled, keeping zero always-on rule overhead on non-coding turns.

## Control-flow invariants

- One immutable `Impact:` estimate before the first code/config mutation;
- Actual Git + native-file spread checked against the estimate at `Stop`;
- `match` keeps targeted verification; `minor` drift extends to newly affected surfaces; `major` drift triggers focused diff review and risk-scoped verification;
- Identical no-new-evidence verification reruns are denied once at `PreToolUse`;
- Default at most 2 concurrent delegated subagents (`invoke_subagent`), with zero subagents on small local tasks.
