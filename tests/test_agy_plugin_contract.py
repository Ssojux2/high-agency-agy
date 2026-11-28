import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/high-agency"


class AgyPluginContractTests(unittest.TestCase):
    def test_plugin_manifest_follows_antigravity_schema(self):
        manifest = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["$schema"], "https://antigravity.google/schemas/v1/plugin.json")
        self.assertEqual(manifest["name"], "high-agency")
        self.assertEqual(manifest["version"], "0.17.0")
        self.assertTrue((PLUGIN / manifest["logo"]).is_file())
        self.assertNotIn("commands", manifest)
        self.assertNotIn("agents", manifest)

    def test_hooks_json_lives_at_plugin_root_and_uses_agy_events(self):
        self.assertTrue((PLUGIN / "hooks.json").is_file())
        self.assertFalse((PLUGIN / "hooks/hooks.json").exists())
        hooks = json.loads((PLUGIN / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(hooks.keys()),
            ["high-agency-routing-observer", "high-agency-stop", "high-agency-verification"],
        )
        ver = hooks["high-agency-verification"]
        self.assertIn("PreInvocation", ver)
        self.assertIn("PreToolUse", ver)
        self.assertIn("PostToolUse", ver)
        self.assertIn("run_command", ver["PreToolUse"][0]["matcher"])
        self.assertIn("edit_file", ver["PreToolUse"][0]["matcher"])
        self.assertIn("read_file", ver["PreToolUse"][0]["matcher"])
        obs = hooks["high-agency-routing-observer"]
        self.assertEqual(obs["PostToolUse"][0]["matcher"], "invoke_subagent")
        stop = hooks["high-agency-stop"]
        self.assertIn("Stop", stop)


if __name__ == "__main__":
    unittest.main()
