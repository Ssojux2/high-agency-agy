"""Antigravity roles, model tiers, and routing reference stay consistent."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/high-agency"
AGENT_DIR = PLUGIN / "agents"
SKILL = PLUGIN / "skills/high-agency-coding/SKILL.md"
ROUTING = PLUGIN / "skills/high-agency-coding/references/model-routing.md"
REPORT_FIELDS = ("Unit:", "Files:", "Check:", "Cut:", "Open:")

EXPECTED = {
    "high-agency-scout.md": ("flash_lite", "low"),
    "high-agency-verifier.md": ("flash_lite", "low"),
    "high-agency-builder.md": ("flash", "medium"),
    "high-agency-planner.md": ("pro", "high"),
    "high-agency-advisor.md": ("pro", "medium"),
    "high-agency-deep-critic.md": ("pro", "xhigh"),
}
ROUTES = ("DIRECT", "CHEAP DELEGATE", "BUILDER", "STRONG REASONING", "FRONTIER ESCALATION")
TIERS = {"inherit", "flash_lite", "flash", "pro"}


def frontmatter(path: Path) -> tuple[dict[str, str], str]:
    match = re.match(r"---\n(.*?)\n---", path.read_text(encoding="utf-8"), re.S)
    if not match:
        raise AssertionError(f"missing frontmatter: {path}")
    raw = match.group(1)
    data = {}
    for line in raw.splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()
    return data, raw


class AgyRoleTests(unittest.TestCase):
    def test_expected_role_model_effort_pairs(self):
        self.assertEqual(sorted(path.name for path in AGENT_DIR.glob("*.md")), sorted(EXPECTED))
        for filename, expected in EXPECTED.items():
            data, _ = frontmatter(AGENT_DIR / filename)
            self.assertEqual((data.get("model"), data.get("effort")), expected)
            # Antigravity agent files accept a tier, never a model ID.
            self.assertIn(data.get("model"), TIERS)

    def test_only_builder_has_write_tools_and_none_has_invoke_subagent(self):
        for filename in EXPECTED:
            _, raw = frontmatter(AGENT_DIR / filename)
            self.assertNotIn("invoke_subagent", raw)
            for tool in ("edit_file", "write_file"):
                self.assertEqual(tool in raw, filename == "high-agency-builder.md", filename)

    def test_frontier_roles_are_tool_free(self):
        for filename in ("high-agency-advisor.md", "high-agency-deep-critic.md"):
            data, _ = frontmatter(AGENT_DIR / filename)
            self.assertEqual((data.get("model"), data.get("tools")), ("pro", "[]"))

    def test_builder_returns_the_unit_report_and_leaves_git_alone(self):
        text = (AGENT_DIR / "high-agency-builder.md").read_text(encoding="utf-8")
        self.assertIn("high-agency-unit", text)
        self.assertIn("[T1–T4]", text)
        for field in REPORT_FIELDS:
            self.assertIn(field, text)
        self.assertRegex(text, r"do not switch branches, commit, push")

    def test_role_prompts_state_goals_not_procedures(self):
        for filename in EXPECTED:
            body = (AGENT_DIR / filename).read_text(encoding="utf-8").split("\n---", 1)[1]
            self.assertLessEqual(len(body.splitlines()), 25, filename)
            self.assertNotRegex(body, r"(?m)^\s*\d+\. ", filename)


class AgyRoutingReferenceTests(unittest.TestCase):
    def setUp(self):
        self.text = ROUTING.read_text(encoding="utf-8")

    def test_every_role_and_route_is_described(self):
        for filename, (tier, effort) in EXPECTED.items():
            role = filename.removesuffix(".md")
            self.assertRegex(self.text, rf"`{role}` \| `{tier}` / {effort}")
        for route in ROUTES:
            self.assertIn(f"`{route}`", self.text)
        self.assertIn("references/model-routing.md", SKILL.read_text(encoding="utf-8"))

    def test_unit_tiers_map_to_flash_and_pro(self):
        section = self.text[self.text.index("## Unit tiers"):self.text.index("## A good handoff")]
        for needle in ("`flash` / low", "`flash` / medium", '`Model: "pro"`', "`pro` / high", "`pro` / medium"):
            self.assertIn(needle, section)
        self.assertIn("does not write the code", section)

    def test_current_mapping_is_a_dated_snapshot_not_a_pin(self):
        for release in ("Gemini 3.5 Flash-Lite", "Gemini 4 Hydrogen (High)", "Gemini 4 Hydrogen (XHigh)"):
            self.assertIn(release, self.text)
        self.assertIn("snapshot", self.text)
        self.assertIn("not a contract", self.text)
        for path in (SKILL, ROUTING):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"gemini-\d")

    def test_routing_is_not_claimed_without_evidence(self):
        self.assertIn("three different facts", self.text)
        self.assertIn("counts as executed only when the role was actually dispatched", self.text)
        self.assertIn("--report --conversation-id", self.text)
        self.assertIn("Never claim a model, role, check, or guard ran", SKILL.read_text(encoding="utf-8"))

    def test_delegation_stays_shallow(self):
        self.assertIn("Two concurrent delegates is the normal ceiling", self.text)
        self.assertIn("do not receive `invoke_subagent`", self.text)


if __name__ == "__main__":
    unittest.main()
