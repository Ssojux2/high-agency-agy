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

    def test_explicit_fallbacks_exist_without_swarm_auto_activation(self):
        text = ROUTING.read_text(encoding="utf-8")
        self.assertIn("Explicit fallback chains", text)
        for tier in ("flash_lite", "flash", "pro", "inherit"):
            self.assertIn(tier, text)
        self.assertIn("Never start `/swarm` unprompted", text)

    def test_tier_schema_discipline_and_bounded_retries(self):
        skill = SKILL.read_text(encoding="utf-8")
        routing = ROUTING.read_text(encoding="utf-8")
        self.assertIn("Before a non-DIRECT preflight", skill)
        self.assertIn("DIRECT tasks do not need a model lookup", skill)
        self.assertIn("exact model ID only when the schema allows it", routing)
        self.assertIn("latest availability unverified", routing)
        self.assertIn("at most one refresh and one supported fallback attempt", routing)
        self.assertIn("never fabricate a full model ID", routing)


if __name__ == "__main__":
    unittest.main()
