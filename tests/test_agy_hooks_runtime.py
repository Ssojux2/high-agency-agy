"""Test Antigravity verification_state.py, stop_loop.py, routing_observer.py, and diagnose_hooks.py."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/high-agency"
HOOKS = PLUGIN / "hooks"
sys.path.insert(0, str(HOOKS))

import state_store  # noqa: E402
from git_state import file_fingerprint, snapshot, snapshots_equal  # noqa: E402
from impact_scope import classify_drift, first_impact_from_transcript, parse_impact  # noqa: E402
from verification_commands import classify_command, result_status  # noqa: E402

VERIFY = HOOKS / "verification_state.py"
STOP = HOOKS / "stop_loop.py"
OBSERVER = HOOKS / "routing_observer.py"

SPEC = importlib.util.spec_from_file_location("diagnose_hooks", PLUGIN / "scripts/diagnose_hooks.py")
DIAGNOSTIC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DIAGNOSTIC)

CHECK = "python -m unittest discover -s tests"


class AgyHookRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.cwd = self.base / "work tree"
        self.cwd.mkdir()
        self.plugin_data = self.base / "plugin-data"
        self.plugin_data.mkdir()
        self.logs = self.base / "logs"
        self.logs.mkdir()
        self.transcript = self.logs / "transcript.jsonl"
        self.transcript.write_text("", encoding="utf-8")
        self.env = {
            **os.environ,
            "PLUGIN_ROOT": str(PLUGIN),
            "PLUGIN_DATA": str(self.plugin_data),
            "TMPDIR": str(self.base),
            "TEMP": str(self.base),
            "TMP": str(self.base),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        self.env.pop("HIGH_AGENCY_HOOK_DEBUG", None)
        self.conv_id = "conv-" + uuid.uuid4().hex
        self.common = {
            "conversationId": self.conv_id,
            "workspacePaths": [str(self.cwd)],
            "cwd": str(self.cwd),
            "transcriptPath": str(self.transcript),
            "modelName": "gemini-4-carbon-medium",
        }
        (self.cwd / "tests").mkdir()
        (self.cwd / "src/auth").mkdir(parents=True)
        (self.cwd / "src/payments").mkdir(parents=True)
        (self.cwd / "app.py").write_text("value = 1\n", encoding="utf-8")
        (self.cwd / "src/auth/a.py").write_text("x = 1\n", encoding="utf-8")
        (self.cwd / "src/payments/b.py").write_text("y = 1\n", encoding="utf-8")
        (self.cwd / ".gitignore").write_text("__pycache__/\nlocal_config.py\n", encoding="utf-8")
        (self.cwd / "tests/test_app.py").write_text(
            "import os, unittest\nimport app\n"
            "class AppTest(unittest.TestCase):\n"
            "    def test_positive(self):\n"
            "        self.assertGreater(app.value, 0)\n"
            "        self.assertNotEqual(os.environ.get('HIGH_AGENCY_TEST_FAIL'), '1')\n",
            encoding="utf-8",
        )
        for args in (("init", "-q"), ("config", "user.name", "AGY Test"),
                     ("config", "user.email", "test@example.invalid"), ("add", "."), ("commit", "-qm", "init")):
            subprocess.run(["git", *args], cwd=self.cwd, env=self.env, check=True, capture_output=True)

    def run_script(self, script: Path, payload: dict) -> dict:
        proc = subprocess.run(
            [sys.executable, str(script)],
            input=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            cwd=PLUGIN,
            env=self.env,
            capture_output=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        self.assertEqual(proc.stderr, b"")
        return json.loads(proc.stdout.decode("utf-8")) if proc.stdout.strip() else {}

    def append_agy_step(self, step_type: str, content: str, source: str = "MODEL", target: Path | None = None):
        path = target or self.transcript
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({
                "step_index": 1,
                "source": source,
                "type": step_type,
                "status": "DONE",
                "content": content,
            }, ensure_ascii=False) + "\n")

    def read_state(self) -> dict:
        directory = self.plugin_data / "verification"
        with patch.object(state_store, "data_root", return_value=directory):
            path = state_store.verification_path(self.common)
        return json.loads(path.read_text(encoding="utf-8"))

    def test_skill_read_file_activates_and_preserves_pre_invocation_baseline(self):
        out = self.run_script(VERIFY, {**self.common, "hookEventName": "PreInvocation", "invocationNum": 0, "lastUserInput": "Fix the bug"})
        self.assertEqual(out, {})
        before = self.read_state()
        self.assertFalse(before["active"])
        self.assertTrue(before["baseline_snapshot"]["available"])

        skill_path = str(PLUGIN / "skills/high-agency-coding/SKILL.md")
        pre = self.run_script(VERIFY, {
            **self.common,
            "hookEventName": "PreToolUse",
            "stepIdx": 1,
            "toolCall": {"id": "read-skill-1", "name": "read_file", "args": {"Path": skill_path}},
        })
        self.assertEqual(pre, {"decision": "allow"})
        after = self.read_state()
        self.assertTrue(after["active"])
        self.assertEqual(after["activation_reason"], "skill_invocation")
        self.assertEqual(before["baseline_snapshot"], after["baseline_snapshot"])

    def test_agy_run_command_retest_denial_and_error_invalidation(self):
        self.run_script(VERIFY, {**self.common, "hookEventName": "PreInvocation", "lastUserInput": "Use high-agency-coding"})
        (self.cwd / "app.py").write_text("value = 2\n", encoding="utf-8")

        call_1 = {"id": "cmd-1", "name": "run_command", "args": {"CommandLine": CHECK}}
        self.assertEqual(self.run_script(VERIFY, {**self.common, "hookEventName": "PreToolUse", "toolCall": call_1}), {"decision": "allow"})
        self.assertEqual(self.run_script(VERIFY, {**self.common, "hookEventName": "PostToolUse", "toolCall": call_1}), {})
        self.assertEqual(self.read_state()["verification_status"], "passed")

        # Identical rerun on unchanged snapshot is denied once via AGY's decision=deny contract.
        call_dup = {"id": "cmd-2", "name": "run_command", "args": {"CommandLine": CHECK}}
        denied = self.run_script(VERIFY, {**self.common, "hookEventName": "PreToolUse", "toolCall": call_dup})
        self.assertEqual(denied["decision"], "deny")
        self.assertIn("already passed", denied["reason"])

        # Immediate second identical request is allowed (explicit user-requested rerun).
        call_explicit = {"id": "cmd-3", "name": "run_command", "args": {"CommandLine": CHECK}}
        self.assertEqual(self.run_script(VERIFY, {**self.common, "hookEventName": "PreToolUse", "toolCall": call_explicit}), {"decision": "allow"})
        # Simulate failed run via AGY PostToolUse top-level `error` field.
        self.run_script(VERIFY, {**self.common, "hookEventName": "PostToolUse", "toolCall": call_explicit, "error": "exit status 1"})
        state = self.read_state()
        self.assertEqual(state["verification_status"], "failed")
        self.assertEqual(state["verification_failure"]["exit_code"], 1)

    def test_edit_file_native_tracking_and_stop_guards(self):
        ignored = self.cwd / "local_config.py"
        ignored.write_text("secret = 1\n", encoding="utf-8")
        self.run_script(VERIFY, {**self.common, "hookEventName": "PreInvocation", "lastUserInput": "Use high-agency-coding"})

        edit_call = {"id": "edit-1", "name": "edit_file", "args": {"Path": str(ignored), "Target": "1", "Replacement": "2"}}
        self.assertEqual(self.run_script(VERIFY, {**self.common, "hookEventName": "PreToolUse", "toolCall": edit_call}), {"decision": "allow"})
        ignored.write_text("secret = 2\n", encoding="utf-8")
        self.run_script(VERIFY, {**self.common, "hookEventName": "PostToolUse", "toolCall": edit_call})
        self.assertTrue(self.read_state()["native_dirty"])

        self.append_agy_step("PLANNER_RESPONSE", "All done.")
        stop_1 = self.run_script(STOP, {**self.common, "hookEventName": "Stop", "terminationReason": "NO_TOOL_CALL"})
        self.assertEqual(stop_1["decision"], "continue")
        self.assertIn("UNVERIFIED", stop_1["reason"])

        # User cancellation never blocks Stop.
        cancelled = self.run_script(STOP, {**self.common, "hookEventName": "Stop", "terminationReason": "USER_CANCELED"})
        self.assertEqual(cancelled, {"decision": "stop"})

        # Second normal Stop after warning completes truthfully.
        stop_2 = self.run_script(STOP, {**self.common, "hookEventName": "Stop", "terminationReason": "NO_TOOL_CALL"})
        self.assertEqual(stop_2, {"decision": "stop"})
        self.assertTrue(self.read_state()["task_completed"])

    def test_transcript_full_resolution_and_generic_step_filtering(self):
        full = self.logs / "transcript_full.jsonl"
        # Compact transcript truncates content; transcript_full.jsonl keeps full preflight + marker.
        self.append_agy_step("USER_INPUT", "Update both modules", source="USER_EXPLICIT", target=self.transcript)
        self.append_agy_step("USER_INPUT", "Update both modules", source="USER_EXPLICIT", target=full)
        # GENERIC tool output containing fake Impact must be ignored!
        self.append_agy_step("GENERIC", "Impact: high | files<=99 | modules<=99 | boundary=high-impact", target=full)
        self.run_script(VERIFY, {**self.common, "hookEventName": "PreInvocation", "lastUserInput": "Use high-agency-coding"})

        self.append_agy_step("PLANNER_RESPONSE", "<truncated>", target=self.transcript)
        self.append_agy_step(
            "PLANNER_RESPONSE",
            "Preflight: local edit\nComplexity: low\nRoute: DIRECT\nModel: current main model\nImpact: local | files<=1 | modules<=1 | boundary=private",
            target=full,
        )
        (self.cwd / "src/auth/a.py").write_text("x = 2\n", encoding="utf-8")
        (self.cwd / "src/payments/b.py").write_text("y = 2\n", encoding="utf-8")

        check_call = {"id": "check-ok", "name": "run_command", "args": {"CommandLine": CHECK}}
        self.run_script(VERIFY, {**self.common, "hookEventName": "PreToolUse", "toolCall": check_call})
        self.run_script(VERIFY, {**self.common, "hookEventName": "PostToolUse", "toolCall": check_call})

        stop_out = self.run_script(STOP, {**self.common, "hookEventName": "Stop", "terminationReason": "NO_TOOL_CALL"})
        self.assertEqual(stop_out["decision"], "continue")
        self.assertIn("major scope drift", stop_out["reason"].lower())
        self.assertEqual(self.read_state()["impact_estimate"]["files_max"], 1)

    def test_concurrent_bounded_autonomy_stops_share_one_counter(self):
        self.append_agy_step("PLANNER_RESPONSE", "Step complete.\n<!-- high-agency:continue max=3 -->")
        payload = {**self.common, "hookEventName": "Stop", "terminationReason": "NO_TOOL_CALL"}
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self.run_script(STOP, payload), range(8)))
        self.assertEqual(sum(r.get("decision") == "continue" for r in results), 3)
        self.assertEqual(sum(r.get("decision") == "stop" for r in results), 5)
        self.assertEqual(self.read_state()["completion_reason"], "budget_exhausted")

    def test_routing_observer_records_invoke_subagent_without_leaking_prompts(self):
        event = {
            **self.common,
            "hookEventName": "PostToolUse",
            "toolCall": {
                "id": "sub-1",
                "name": "invoke_subagent",
                "args": {
                    "TypeName": "high-agency-scout",
                    "Role": "PRIVATE_ROLE_TEXT_DO_NOT_STORE",
                    "Prompt": "PRIVATE_PROMPT_DO_NOT_STORE",
                    "Workspace": "inherit",
                },
            },
        }
        out = self.run_script(OBSERVER, event)
        self.assertEqual(out, {})

        proc = subprocess.run(
            [sys.executable, str(OBSERVER), "--report", "--conversation-id", self.conv_id],
            env=self.env, capture_output=True, text=True, timeout=10, check=True,
        )
        report = json.loads(proc.stdout)
        self.assertEqual(report["host"], "agy")
        self.assertEqual(report["observation_status"], "observed")
        rec = report["records"][0]
        self.assertEqual(rec["requested"]["model"], "flash_lite")
        self.assertEqual(rec["requested"]["model_source"], "bundled_role_frontmatter")
        self.assertEqual(rec["requested"]["effort"], "low")
        self.assertEqual(rec["requested"]["workspace"], "inherit")
        self.assertEqual(rec["dispatch_status"], "dispatched")

        saved = "\n".join(p.read_text(encoding="utf-8") for p in self.plugin_data.rglob("*.json"))
        for secret in ("PRIVATE_PROMPT_DO_NOT_STORE", "PRIVATE_ROLE_TEXT_DO_NOT_STORE", "gemini-4-carbon-medium"):
            self.assertNotIn(secret, saved)

    def test_diagnose_hooks_catches_missing_python_and_passes_real_fixture(self):
        with tempfile.TemporaryDirectory() as empty_path:
            failed = DIAGNOSTIC.diagnose(PLUGIN, agy_version="1.5.19", source_env={"PATH": empty_path})
        self.assertEqual(failed["status"], "failed")

        passed = DIAGNOSTIC.diagnose(PLUGIN, agy_version="1.5.19", source_env=self.env)
        self.assertEqual(passed["status"], "passed", passed)

    def test_command_parser_and_git_snapshot_fundamentals(self):
        self.assertIsNone(classify_command("pytest --collect-only", str(self.cwd)))
        self.assertIsNone(classify_command("pytest || true", str(self.cwd)))
        self.assertEqual(classify_command("python -m unittest -v", str(self.cwd))["kind"], "verification")
        self.assertEqual(classify_command("git diff HEAD", str(self.cwd))["diff_scope"], "head")
        self.assertEqual(result_status({"hookEventName": "PostToolUse", "toolCall": {"id": "1"}, "error": "exit status 2"}, "agy")["exit_code"], 2)

        snap1 = snapshot(self.cwd)
        (self.cwd / "app.py").write_text("value = 99\n", encoding="utf-8")
        snap2 = snapshot(self.cwd, base_ref=snap1["base_ref"])
        self.assertFalse(snapshots_equal(snap1, snap2))
        self.assertTrue(file_fingerprint(self.cwd, "app.py").startswith("file:"))
        est = parse_impact("Impact: local | files<=2 | modules<=1 | boundary=private")
        self.assertEqual(classify_drift(est, ["src/auth/a.py", "src/payments/b.py"])["severity"], "major")
        self.assertIsNone(first_impact_from_transcript(str(self.transcript), start_offset=-1))


if __name__ == "__main__":
    unittest.main()
