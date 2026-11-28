import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT_DIR = ROOT / "plugins/high-agency/agents"
SKILL = ROOT / "plugins/high-agency/skills/high-agency-coding/SKILL.md"
ROUTING = ROOT / "plugins/high-agency/skills/high-agency-coding/references/model-routing.md"

EXPECTED = {
    "high-agency-scout.md": ("flash_lite", "low"),
    "high-agency-verifier.md": ("flash_lite", "low"),
    "high-agency-builder.md": ("flash", "medium"),
    "high-agency-planner.md": ("pro", "high"),
    "high-agency-advisor.md": ("pro", "medium"),
    "high-agency-deep-critic.md": ("pro", "xhigh"),
}


def frontmatter(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---", text, re.S)
    if not match:
        raise AssertionError(f"missing frontmatter: {path}")
    raw = match.group(1)
    data = {}
    for line in raw.splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()
    return data, raw


class AgyRoutingProfileTests(unittest.TestCase):
    def test_unified_preflight_drives_route_and_model(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("## Unified preflight", text)
        self.assertIn("before the first code/config mutation", text)
        self.assertIn("write exactly one compact five-line preflight block", text)
        for field in ("Preflight:", "Complexity:", "Route:", "Model:", "Impact:"):
            self.assertIn(field, text)
        self.assertIn("Derive all five lines from the **same inspection**", text)
        for route in ("DIRECT", "CHEAP DELEGATE", "BUILDER", "STRONG REASONING", "FRONTIER ESCALATION"):
            self.assertIn(route, text)
        for role in ("high-agency-scout", "high-agency-verifier", "high-agency-builder",
                     "high-agency-planner", "high-agency-advisor", "high-agency-deep-critic"):
            self.assertIn(role, text)

    def test_original_impact_line_remains_immutable(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("The first `Impact:` line is immutable", text)
        self.assertIn("do not emit a replacement preflight", text)

    def test_routing_requires_actual_dispatch(self):
        text = ROUTING.read_text(encoding="utf-8")
        self.assertIn("actually dispatch", text)
        self.assertIn("execution stayed on the current model", text)

    def test_expected_role_model_effort_pairs(self):
        for filename, expected in EXPECTED.items():
            data, _ = frontmatter(AGENT_DIR / filename)
            self.assertEqual((data.get("model"), data.get("effort")), expected)

    def test_only_builder_has_write_tools_and_none_has_invoke_subagent(self):
        for filename in EXPECTED:
            _, raw = frontmatter(AGENT_DIR / filename)
            self.assertNotIn("invoke_subagent", raw)
            if filename == "high-agency-builder.md":
                self.assertIn("edit_file", raw)
                self.assertIn("write_file", raw)
            else:
                self.assertNotIn("edit_file", raw)
                self.assertNotIn("write_file", raw)

    def test_frontier_roles_are_tool_free(self):
        for filename in ("high-agency-advisor.md", "high-agency-deep-critic.md"):
            data, _ = frontmatter(AGENT_DIR / filename)
            self.assertEqual(data.get("model"), "pro")
            self.assertEqual(data.get("tools"), "[]")

    def test_delegation_is_shallow_and_bounded(self):
        text = ROUTING.read_text(encoding="utf-8")
        self.assertIn("at most 2 concurrent delegated agents", text)
        self.assertIn("intentionally do not receive `invoke_subagent`", text)

    def test_handoff_packet_is_compact(self):
        text = ROUTING.read_text(encoding="utf-8")
        for field in ("Goal", "Evidence", "Constraints", "Expected return", "Stop condition"):
            self.assertIn(field, text)


if __name__ == "__main__":
    unittest.main()
