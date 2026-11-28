#!/usr/bin/env python3
"""Validate the Antigravity High Agency plugin manifest, CRLF resilience, and isolated install."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

EXPECTED_SKILLS = sorted(["bounded-autonomy", "high-agency-coding", "high-agency-doctor", "high-agency-unit"])
EXPECTED_AGENTS = sorted([
    "high-agency-advisor",
    "high-agency-builder",
    "high-agency-deep-critic",
    "high-agency-planner",
    "high-agency-scout",
    "high-agency-verifier",
])
EXPECTED_HOOKS = sorted([
    "high-agency-routing-observer",
    "high-agency-stop",
    "high-agency-verification",
])


def validate(executable: str, root: Path) -> dict:
    cli = shutil.which(executable)
    plugin = root / "plugins" / "high-agency"
    report = {"passed": False, "inference_run": False, "checks": []}
    if not cli:
        report["error"] = "Antigravity CLI (`agy`) not found; pass --agy with an executable path"
        return report
    cli = str(Path(cli).resolve())

    with tempfile.TemporaryDirectory(prefix="high-agency-agy-cli-") as temporary:
        home = Path(temporary)
        (home / "xdg").mkdir()
        (home / "tmp").mkdir()
        env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(home / "xdg"),
            "TMPDIR": str(home / "tmp"),
            "LANG": "C.UTF-8",
            "TERM": "dumb",
            "CI": "true",
            "NO_COLOR": "1",
        }
        if os.name == "nt":
            for name in ("SystemRoot", "WINDIR", "COMSPEC", "PATHEXT", "ProgramFiles", "ProgramFiles(x86)"):
                if name in os.environ:
                    env[name] = os.environ[name]
            env.update({
                "USERPROFILE": str(home),
                "APPDATA": str(home / "appdata"),
                "LOCALAPPDATA": str(home / "localappdata"),
                "TEMP": str(home / "tmp"),
                "TMP": str(home / "tmp"),
            })

        def run(name: str, arguments: list[str]) -> tuple[bool, str]:
            try:
                process = subprocess.run(
                    [cli, *arguments],
                    cwd=home,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=60,
                    check=False,
                )
                item = {
                    "name": name,
                    "exit_code": process.returncode,
                    "stdout": process.stdout[-4000:],
                    "stderr": process.stderr[-4000:],
                }
                ok = process.returncode == 0
                stdout = process.stdout
            except (OSError, subprocess.TimeoutExpired) as error:
                item = {"name": name, "exit_code": None, "error": type(error).__name__}
                ok, stdout = False, ""
            report["checks"].append(item)
            return ok, stdout

        ok, ver_out = run("version", ["--version"])
        if not ok:
            return report
        report["cli_version"] = ver_out.strip()

        ok, val_out = run("validate_strict", ["plugin", "validate", "--strict", "--json", str(plugin)])
        if not ok:
            return report
        val_json = json.loads(val_out)
        if val_json.get("findings"):
            report["error"] = "Strict validation reported findings"
            return report

        # Verify CRLF line endings do not break YAML frontmatter parsing on Windows checkouts.
        crlf_plugin = home / "crlf-plugin"
        shutil.copytree(plugin, crlf_plugin, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for markdown in crlf_plugin.rglob("*.md"):
            content = markdown.read_bytes().replace(b"\r\n", b"\n")
            markdown.write_bytes(content.replace(b"\n", b"\r\n"))
        ok, _ = run("validate_crlf_strict", ["plugin", "validate", "--strict", "--json", str(crlf_plugin)])
        if not ok:
            return report

        # Verify bulk-repo discovery install (`agy plugin install <repo-root>`) in an isolated HOME.
        ok, _ = run("install_isolated", ["plugin", "install", str(root)])
        if not ok:
            return report

        ok, list_out = run("list_installed", ["plugin", "list", "--json"])
        if not ok:
            return report
        installed = json.loads(list_out)
        entry = next((item for item in installed if item.get("name") == "high-agency"), None)
        if not isinstance(entry, dict):
            report["error"] = "Installed plugin `high-agency` missing from `agy plugin list --json`"
            return report

        loaded = {
            "enabled": entry.get("enabled"),
            "version": entry.get("version"),
            "skills": sorted(entry.get("skills") or []),
            "agents": sorted(entry.get("agents") or []),
            "hooks": sorted(entry.get("hooks") or []),
        }
        expected = {
            "enabled": True,
            "version": json.loads((plugin / "plugin.json").read_text(encoding="utf-8"))["version"],
            "skills": EXPECTED_SKILLS,
            "agents": EXPECTED_AGENTS,
            "hooks": EXPECTED_HOOKS,
        }
        report["components"] = {"expected": expected, "loaded": loaded}
        report["passed"] = loaded == expected
        report["scope"] = "strict manifest validation, CRLF check, and isolated component registration"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agy", default="agy", help="Antigravity CLI executable or absolute path")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    arguments = parser.parse_args()
    report = validate(arguments.agy, Path(__file__).resolve().parents[1])
    output = json.dumps(report, indent=2) + "\n"
    if arguments.output:
        arguments.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
