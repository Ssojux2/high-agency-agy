import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCTOR = ROOT / "plugins/high-agency/skills/high-agency-doctor/SKILL.md"
ROUTING = ROOT / "plugins/high-agency/skills/high-agency-coding/references/model-routing.md"
SKILL = ROOT / "plugins/high-agency/skills/high-agency-coding/SKILL.md"


class AgyDoctorAndFreshnessTests(unittest.TestCase):
    def test_doctor_is_read_only_and_safe(self):
        text = DOCTOR.read_text(encoding="utf-8")
        self.assertIn("Do not run model probes unless the user explicitly asks", text)
        self.assertIn("Do **not** print full settings files, credentials", text)
        self.assertIn("UNVERIFIED", text)

    def test_doctor_checks_agy_prerequisites_and_observer_fields(self):
        text = DOCTOR.read_text(encoding="utf-8")
        for field in ("requested", "resolvedModel", "modelsUsed", "dispatch_status", "effort_status", "fallback_status"):
            self.assertIn(field, text)
        self.assertIn("Python 3.10+ available as `python`", text)
        self.assertIn("Windows, Linux, and macOS", text)
        self.assertIn("--report --conversation-id", text)
        self.assertIn("agy plugin list --json", text)

    def test_fallbacks_end_on_inherit_without_swarm_auto_activation(self):
        text = ROUTING.read_text(encoding="utf-8")
        section = text[text.index("## When a tier is unavailable"):text.index("## Evidence")]
        chains = [line for line in section.splitlines() if line.startswith("- ")]
        self.assertEqual(len(chains), 4)
        for chain in chains:
            self.assertTrue(chain.endswith("`inherit`"), chain)
        self.assertIn("Fall back once", section)
        self.assertIn("Do not start `/swarm` unprompted", text)

    def test_tier_schema_discipline(self):
        skill = SKILL.read_text(encoding="utf-8")
        routing = ROUTING.read_text(encoding="utf-8")
        self.assertIn("need no model lookup", skill)
        self.assertIn("references/model-routing.md", skill)
        self.assertIn("Pass a tier, not a versioned model string", routing)
        self.assertIn("never write a discovered model string into the plugin", routing)
        self.assertIn("no API key, SDK install, paid model probe", routing)


if __name__ == "__main__":
    unittest.main()
