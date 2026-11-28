import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins/high-agency/skills"
UNIT = SKILLS / "high-agency-unit/SKILL.md"
DIRECTION = SKILLS / "high-agency-coding/SKILL.md"
AUTONOMY = SKILLS / "bounded-autonomy/SKILL.md"
ROUTING = SKILLS / "high-agency-coding/references/model-routing.md"
DELEGATE = ROOT / "plugins/high-agency/agents/high-agency-builder.md"
FLOW = DIRECTION.parent / "references/branch-and-pr.md"
REPORT_FIELDS = ("Unit:", "Files:", "Check:", "Cut:", "Open:")


def frontmatter(path: Path) -> dict[str, str]:
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    if not match:
        raise AssertionError(f"missing frontmatter: {path}")
    data = {}
    for line in match.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()
    return data


class UnitTierAndBranchTests(unittest.TestCase):
    def test_every_skill_has_matching_name_and_description(self):
        for path in SKILLS.glob("*/SKILL.md"):
            data = frontmatter(path)
            self.assertEqual(data.get("name"), path.parent.name)
            self.assertIn("description", data)

    def test_unit_skill_stays_compact_and_complete(self):
        text = UNIT.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.splitlines()), 150)
        for heading in ("## Difficulty tier", "### Feature", "### Bug fix", "### Refactor",
                        "## Boundaries", "## Over-implementation checklist", "## Unit report"):
            self.assertIn(heading, text)
        for tier in ("T1 mechanical", "T2 standard", "T3 hard", "T4 frontier"):
            self.assertIn(tier, text)
        self.assertLess(text.index("## Difficulty tier"), text.index("## Playbooks"))
        for field in REPORT_FIELDS:
            self.assertIn(field, text)

    def test_direction_links_to_unit_and_stays_compact(self):
        text = DIRECTION.read_text(encoding="utf-8")
        self.assertIn("(../high-agency-unit/SKILL.md)", text)
        self.assertIn("## Direction and unit handoff", text)
        self.assertIn("### Run once, retest once, vary the data", text)
        self.assertLess(len(text.splitlines()), 195)

    def test_markdown_links_between_layers_resolve(self):
        for path in (UNIT, DIRECTION, UNIT.parent / "references/unit-craft.md",
                     DIRECTION.parent / "references/coding-principles.md"):
            for target in re.findall(r"\]\((?!https?:|#)([^)#]+)", path.read_text(encoding="utf-8")):
                self.assertTrue((path.parent / target).exists(), f"{path}: {target}")

    def test_routing_maps_tiers_to_flash_and_pro(self):
        section = ROUTING.read_text(encoding="utf-8").split("### Unit tiers", 1)[1]
        for needle in ("`flash` / low", "`flash` / medium", '`Model: "pro"`', "`pro` / high", "advisor never writes code"):
            self.assertIn(needle, section)
        self.assertIn("Never run two tiers on the same question", section)

    def test_branch_and_pr_keeps_git_actions_safe(self):
        text = FLOW.read_text(encoding="utf-8")
        for required in (
            "before `verification_state.py --activate`",
            "Never `git add -A`",
            "Never push to the default branch",
            "--no-verify",
            "--draft",
            "Do not merge",
            "## Why",
            "## Verification",
        ):
            self.assertIn(required, text)
        self.assertIn("never switches branches, commits, pushes, or opens a PR", UNIT.read_text(encoding="utf-8"))
        self.assertRegex(DELEGATE.read_text(encoding="utf-8"), r"Do not switch branches, commit, push")
        self.assertIn("commit the verified unit", AUTONOMY.read_text(encoding="utf-8"))
        self.assertIn("open the PR only once", AUTONOMY.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
