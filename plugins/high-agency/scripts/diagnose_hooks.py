#!/usr/bin/env python3
"""Diagnose configured Antigravity hook launchers in an isolated fixture, without inference.

Run with any available Python 3 interpreter. The configured hook interpreter in
`hooks.json` is resolved separately, so running this script with `python3` does
not accidentally make a missing `python` launcher pass. Writes its fixture and
hook state only to a temporary directory; never edits project or user files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


MINIMUM_AGY = (1, 0, 0)
PYTHON_STARTUP_VARS = (
    "PYTHONHOME", "PYTHONPATH", "PYTHONUTF8", "PYTHONIOENCODING",
    "PYTHONSAFEPATH", "PYTHONNOUSERSITE",
)
SCOPE = (
    "Configured hooks.json commands executed via the platform shell in an isolated "
    "temporary Git fixture with synthetic Antigravity camelCase payloads. No real "
    "Antigravity session, model call, or user state is exercised."
)


def _version(value):
    match = re.search(r"(?<![\d.])(\d+)\.(\d+)\.(\d+)(?![\d.])", value or "")
    return tuple(int(part) for part in match.groups()) if match else None


def _brief(value):
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    return (value or "").strip()[-1200:]


def _run(argv, env, cwd, payload=None, timeout=15):
    try:
        process = subprocess.run(
            argv, cwd=cwd, env=env, input=payload, capture_output=True,
            shell=False, timeout=timeout, check=False,
        )
        return {"exit_code": process.returncode, "stdout": _brief(process.stdout),
                "stderr": _brief(process.stderr)}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"exit_code": None, "error": type(error).__name__ + ": " + _brief(str(error))}


def _environment(home, source):
    names = (
        "PATH", "SystemRoot", "WINDIR", "COMSPEC", "PATHEXT", "ProgramFiles",
        "ProgramFiles(x86)", "LANG", "LC_ALL",
    ) + PYTHON_STARTUP_VARS
    env = {name: source[name] for name in names if name in source}
    env.setdefault("PATH", os.defpath)
    env.update({
        "HOME": str(home), "USERPROFILE": str(home),
        "APPDATA": str(home / "appdata"), "LOCALAPPDATA": str(home / "localappdata"),
        "XDG_CONFIG_HOME": str(home / "config"),
        "TMPDIR": str(home / "tmp"), "TEMP": str(home / "tmp"), "TMP": str(home / "tmp"),
        "GIT_CONFIG_GLOBAL": str(home / "empty.gitconfig"), "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0", "PYTHONDONTWRITEBYTECODE": "1",
        "HIGH_AGENCY_HOOK_DEBUG": "1", "CI": "true", "TERM": "dumb", "NO_COLOR": "1",
    })
    return env


def _agy_check(executable, supplied_version, env, home):
    result = {"name": "agy_version", "minimum": ".".join(map(str, MINIMUM_AGY))}
    if supplied_version:
        raw = supplied_version
        result["source"] = "user_supplied; current host identity not verified"
    else:
        found = shutil.which(executable, path=env["PATH"])
        if not found:
            return {**result, "status": "unverified", "detail": "agy executable unavailable on PATH",
                    "next_step": "Pass --agy with the native agy executable path, or --agy-version if running inside an IDE/desktop surface without the CLI on PATH."}
        result["executable"] = str(Path(found).absolute())
        outcome = _run([result["executable"], "--version"], env, home)
        if outcome["exit_code"] != 0:
            return {**result, **outcome, "status": "unverified",
                    "next_step": "Check `agy --version` in your terminal environment or pass --agy-version."}
        raw = outcome["stdout"] or outcome["stderr"]
        result["source"] = "native agy --version"
    version = _version(raw)
    if version is None:
        return {**result, "status": "unverified", "detail": "Could not parse a three-part agy version",
                "next_step": "Pass --agy-version with the exact X.Y.Z version reported by Antigravity."}
    result["version"] = ".".join(map(str, version))
    if version < MINIMUM_AGY:
        return {**result, "status": "failed",
                "next_step": "Update Antigravity (`agy`) to 1.0.0+ and start a new conversation."}
    return {**result, "status": "passed"}


def _iter_handlers(config: dict):
    """Yield (hook_name, event_name, matcher_or_none, handler_dict) for AGY hooks.json."""
    for hook_name, spec in config.items():
        if not isinstance(spec, dict) or spec.get("enabled") is False:
            continue
        for event_name, entries in spec.items():
            if event_name == "enabled" or not isinstance(entries, list):
                continue
            if event_name in {"PreToolUse", "PostToolUse"}:
                for group in entries:
                    if not isinstance(group, dict):
                        continue
                    matcher = group.get("matcher", "")
                    for handler in group.get("hooks", []):
                        if isinstance(handler, dict):
                            yield hook_name, event_name, matcher, handler
            else:
                for handler in entries:
                    if isinstance(handler, dict):
                        yield hook_name, event_name, None, handler


def _extract_executable(command_str: str) -> str:
    tokens = shlex.split(command_str, posix=(os.name != "nt"))
    if not tokens:
        raise ValueError("Empty command in hooks.json")
    return tokens[0].strip('"')


def _launch_shell(command_str: str, plugin_dir: Path, env: dict, payload: dict, timeout_sec: int = 12):
    """Execute hook command the same way Antigravity runs command hooks (cwd = plugin_dir)."""
    if os.name == "nt":
        comspec = env.get("COMSPEC") or shutil.which("cmd.exe") or "cmd.exe"
        argv = [comspec, "/c", command_str]
    else:
        argv = ["sh", "-c", command_str]
    return _run(
        argv,
        env,
        plugin_dir,
        json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        min(max(float(timeout_sec), 1), 30) + 2,
    )


def _fixture(config, plugin: Path, env: dict, home: Path):
    git = shutil.which("git", path=env["PATH"])
    if not git:
        raise ValueError("Git is missing from PATH; the isolated repository fixture cannot run")
    repo, template = home / "작업 tree with spaces", home / "empty-template"
    plugin_data = home / "plugin-data"
    repo.mkdir()
    template.mkdir()
    plugin_data.mkdir()
    commands = [
        ["init", "-q", "--template=" + str(template)],
        ["add", "fixture.txt"],
        ["-c", "user.name=High Agency Hook Diagnostic", "-c", "user.email=diagnostic@example.invalid",
         "-c", "commit.gpgSign=false", "-c", "core.hooksPath=" + str(template),
         "commit", "-qm", "Isolated hook diagnostic fixture"],
    ]
    (repo / "fixture.txt").write_text("diagnostic fixture\n", encoding="utf-8")
    for arguments in commands:
        outcome = _run([git, *arguments], env, repo)
        if outcome["exit_code"] != 0:
            raise ValueError("Git fixture failed: " + (outcome.get("error") or outcome.get("stderr") or str(outcome["exit_code"])))

    env = {**env, "PLUGIN_ROOT": str(plugin), "PLUGIN_DATA": str(plugin_data)}
    transcript = home / "transcript.jsonl"
    transcript.write_text("", encoding="utf-8")
    identity = "high-agency-agy-diagnostic"
    base = {
        "conversationId": identity,
        "workspacePaths": [str(repo)],
        "cwd": str(repo),
        "transcriptPath": str(transcript),
        "modelName": "auto",
    }
    digest = hashlib.sha256(json.dumps([identity, ""], separators=(",", ":")).encode()).hexdigest()[:32]
    state_root = plugin_data / "verification"
    state_path = state_root / (digest + ".json")

    def run_event(event, payload, tool=None):
        matched = []
        for _, ev, matcher, handler in _iter_handlers(config):
            if ev != event:
                continue
            if tool and matcher and matcher != "*" and not re.search(matcher, tool):
                continue
            matched.append(handler)
        if not matched:
            raise ValueError("No configured command hook for " + event)
        response = {}
        for handler in matched:
            outcome = _launch_shell(
                handler["command"],
                plugin,
                env,
                {**base, "hookEventName": event, **payload},
                handler.get("timeout", 12),
            )
            if outcome["exit_code"] != 0 or outcome.get("stderr"):
                raise ValueError(event + " launcher failed: " + (outcome.get("error") or outcome.get("stderr") or str(outcome["exit_code"])))
            if outcome["stdout"]:
                response = json.loads(outcome["stdout"])
                if not isinstance(response, dict):
                    raise ValueError(event + " returned a non-object hook response")
        return response

    run_event("PreInvocation", {"invocationNum": 0, "initialNumSteps": 1, "lastUserInput": "Use bounded-autonomy for this diagnostic fixture"})
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state.get("schema_version") != 2 or not state.get("active") or not state.get("baseline_snapshot", {}).get("available"):
        raise ValueError("PreInvocation did not create active state with an available Git baseline")

    pre_out = run_event(
        "PreToolUse",
        {"stepIdx": 1, "toolCall": {"id": "diag-cmd-1", "name": "run_command", "args": {"CommandLine": "python -m unittest"}}},
        tool="run_command",
    )
    if pre_out.get("decision") != "allow":
        raise ValueError("PreToolUse did not return decision=allow")

    run_event(
        "PostToolUse",
        {"stepIdx": 1, "toolCall": {"id": "diag-cmd-1", "name": "run_command", "args": {"CommandLine": "python -m unittest"}}},
        tool="run_command",
    )

    run_event(
        "PostToolUse",
        {"stepIdx": 2, "toolCall": {"id": "diag-sub-1", "name": "invoke_subagent", "args": {"TypeName": "high-agency-scout", "Role": "Scout", "Model": "flash_lite", "Prompt": "Map files"}}},
        tool="invoke_subagent",
    )
    observed = json.loads((state_root / "routing" / (digest + ".json")).read_text(encoding="utf-8"))
    if len(observed.get("records", [])) != 1:
        raise ValueError("Routing observer did not record the isolated invoke_subagent fixture event")

    transcript.write_text(
        json.dumps({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE", "content": "Use bounded-autonomy"}) + "\n"
        + json.dumps({"step_index": 3, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE", "content": "Progress made.\n<!-- high-agency:continue max=1 -->"}) + "\n",
        encoding="utf-8",
    )
    response = run_event("Stop", {"executionNum": 0, "terminationReason": "NO_TOOL_CALL", "fullyIdle": True, "continuationActive": False})
    if response.get("decision") != "continue" or "1/1" not in response.get("reason", ""):
        raise ValueError("Stop did not return bounded decision=continue feedback")

    response = run_event("Stop", {"executionNum": 1, "terminationReason": "NO_TOOL_CALL", "fullyIdle": True, "continuationActive": True})
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if response.get("decision") != "stop" or state.get("completion_reason") != "budget_exhausted":
        raise ValueError("Stop did not finish with decision=stop after the configured continuation budget")

    return {
        "name": "configured_hook_fixture",
        "status": "passed",
        "entrypoints": ["verification_state.py", "routing_observer.py", "stop_loop.py"],
        "checks": [
            "UTF-8 stdin",
            "PreInvocation active state and Git baseline",
            "PreToolUse allow contract",
            "invoke_subagent routing record",
            "Stop decision=continue feedback",
            "continuation budget exhausted",
        ],
    }


def diagnose(plugin=None, agy="agy", agy_version=None, source_env=None):
    plugin = Path(plugin or Path(__file__).resolve().parents[1]).resolve()
    source_env = os.environ if source_env is None else source_env
    report = {
        "schema_version": 1,
        "scope": SCOPE,
        "platform": sys.platform,
        "environment": {
            "path": "inherited; value not printed",
            "home_config_temp_git": "isolated temporary directories",
            "python_startup_vars_inherited": [name for name in PYTHON_STARTUP_VARS if name in source_env],
            "note": "Selected Python startup settings are preserved to expose startup failures; interpreter customization is not isolated.",
        },
        "checks": [],
        "next_steps": [],
    }
    with tempfile.TemporaryDirectory(prefix="high-agency-agy-diagnostic-") as temporary:
        home = Path(temporary)
        (home / "config").mkdir()
        (home / "tmp").mkdir()
        (home / "empty.gitconfig").write_text("", encoding="utf-8")
        env = _environment(home, source_env)
        report["checks"].append(_agy_check(agy, agy_version, env, home))
        try:
            config = json.loads((plugin / "hooks.json").read_text(encoding="utf-8"))
            handlers = [h for _, _, _, h in _iter_handlers(config)]
            if not handlers or any(h.get("type", "command") != "command" for h in handlers):
                raise ValueError("Expected command hooks in plugin root hooks.json")
            commands = sorted({_extract_executable(h["command"]) for h in handlers})
            for command in commands:
                found = shutil.which(command, path=env["PATH"])
                item = {"name": "configured_interpreter", "command": command, "executable": found}
                if not found:
                    item.update({
                        "status": "failed",
                        "detail": "Configured executable is absent from PATH",
                        "next_step": "Expose Python 3.10+ as 'python' on the PATH inherited by Antigravity. A python3-only install or shell alias does not satisfy `python ./hooks/...`. Restart Antigravity after updating PATH.",
                    })
                elif os.name == "nt" and Path(found).suffix.lower() in {".cmd", ".bat"}:
                    item.update({
                        "status": "failed",
                        "detail": "Configured interpreter is a batch shim, not a native executable",
                        "next_step": "Use a Python installation that exposes python.exe on Antigravity's PATH.",
                    })
                else:
                    outcome = _run(
                        [command, "-c", "import json,sys; print(json.dumps({'version':list(sys.version_info[:3]),'executable':sys.executable}))"],
                        env,
                        home,
                    )
                    try:
                        details = json.loads(outcome["stdout"]) if outcome["exit_code"] == 0 else {}
                        if not isinstance(details, dict):
                            raise ValueError("Interpreter probe did not return an object")
                        version = tuple(details.get("version", []))
                        supported = len(version) == 3 and version >= (3, 10, 0)
                    except (ValueError, TypeError):
                        details, supported = {}, False
                    item.update({"status": "passed" if supported else "failed", "runtime": details})
                    if not supported:
                        item.update({
                            "process": outcome,
                            "next_step": "The configured `python` must start successfully and be Python 3.10+. Check for an older Python or Windows Store alias on Antigravity's PATH.",
                        })
                report["checks"].append(item)
            if all(item["status"] == "passed" for item in report["checks"] if item["name"] == "configured_interpreter"):
                report["checks"].append(_fixture(config, plugin, env, home))
            else:
                report["checks"].append({
                    "name": "configured_hook_fixture",
                    "status": "skipped",
                    "detail": "Configured interpreter could not run",
                })
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
            report["checks"].append({
                "name": "configured_hook_fixture",
                "status": "failed",
                "detail": type(error).__name__ + ": " + _brief(str(error)),
                "next_step": "Inspect hooks.json and hook script permissions, update the plugin, and start a new Antigravity conversation.",
            })
    report["next_steps"] = list(dict.fromkeys(item["next_step"] for item in report["checks"] if item.get("next_step")))
    statuses = {item["status"] for item in report["checks"]}
    report["status"] = "failed" if "failed" in statuses else "unverified" if "unverified" in statuses else "passed"
    report["passed"] = report["status"] == "passed"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agy", default="agy", help="Antigravity CLI executable or absolute path")
    parser.add_argument("--agy-version", help="Version reported by the Antigravity client if agy CLI is unavailable")
    args = parser.parse_args()
    report = diagnose(agy=args.agy, agy_version=args.agy_version)
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return {"passed": 0, "failed": 1, "unverified": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
