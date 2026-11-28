#!/usr/bin/env python3
"""Observe Antigravity native subagent delegation metadata; never dispatch agents or query a provider.

Only allowlisted identity/model fields are persisted. Prompts, answers, errors,
credentials, transcript bodies, and the parent hook's modelName are ignored.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from state_store import HOST_KIND, data_root, identity_key, load_json, locked_json

MAX_RECORDS = 64
SAFE_VALUE = re.compile(r"^[A-Za-z0-9_.:/+\-]{1,160}$")
ROLE_NAMES = {"high-agency-" + name for name in
              ("scout", "verifier", "builder", "planner", "advisor", "deep-critic")}
EFFORTS = {"none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra"}
WORKSPACES = {"inherit", "branch", "share"}
DELEGATION_TOOLS = {"invoke_subagent", "Agent", "Task"}


def safe_value(value):
    return value if isinstance(value, str) and SAFE_VALUE.fullmatch(value) else None


def capabilities() -> dict:
    return {
        "request_observation": "supported",
        "dispatch_observation": "supported",
        "resolved_model_metadata": "conditional",
        "models_used_metadata": "conditional",
        "served_effort_metadata": "unsupported",
        "source": "documented Antigravity PostToolUse hook/invoke_subagent contract; host not probed",
    }


def role_defaults(role: str | None) -> dict:
    """Read only our own scalar role defaults, never user settings or a path from input."""
    name = role.rsplit(":", 1)[-1] if role else ""
    if name not in ROLE_NAMES:
        return {}
    try:
        text = (Path(__file__).resolve().parents[1] / "agents" / (name + ".md")).read_text(encoding="utf-8")
    except OSError:
        return {}
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
    if not match:
        return {}
    return {key: value for key, value in re.findall(r"^(model|effort):\s*([A-Za-z0-9_.:/+\-]+)\s*$",
                                                   match[1], re.M)}


def build_record(payload: dict) -> dict | None:
    if not isinstance(payload, dict):
        return None
    event = payload.get("hookEventName") or payload.get("hook_event_name")
    tool_call = payload.get("toolCall") if isinstance(payload.get("toolCall"), dict) else {}
    tool = tool_call.get("name") or payload.get("tool_name")
    if not isinstance(event, str) or not isinstance(tool, str):
        return None
    if event not in {"PostToolUse", "PostToolUseFailure"} or tool not in DELEGATION_TOOLS:
        return None

    args = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else payload.get("tool_input")
    args = args if isinstance(args, dict) else {}
    response = payload.get("toolResponse") if isinstance(payload.get("toolResponse"), dict) else payload.get("tool_response")
    response = response if isinstance(response, dict) else {}

    failed = event == "PostToolUseFailure" or bool(isinstance(payload.get("error"), str) and payload.get("error").strip())
    role = safe_value(args.get("TypeName") or args.get("subagent_type") or args.get("agent_type"))
    defaults = role_defaults(role)

    explicit_model = safe_value(args.get("Model") or args.get("model"))
    if explicit_model and explicit_model != "inherit":
        requested = explicit_model
        requested_source = "toolCall.args.Model" if "Model" in args else "tool_input.model"
    elif safe_value(defaults.get("model")):
        requested = defaults["model"]
        requested_source = "bundled_role_frontmatter"
    elif explicit_model == "inherit":
        requested = "inherit"
        requested_source = "toolCall.args.Model"
    else:
        requested = None
        requested_source = "unverified"

    effort = defaults.get("effort")
    effort = effort if isinstance(effort, str) and effort in EFFORTS else None
    effort_source = "bundled_role_frontmatter" if effort else "unverified"

    workspace = args.get("Workspace")
    workspace = workspace if isinstance(workspace, str) and workspace in WORKSPACES else None

    child_id = safe_value(response.get("conversationId") or response.get("agentId") or response.get("agent_id"))
    resolved, used = None, []
    status = "failed" if failed else "dispatched" if isinstance(payload.get("toolCall"), dict) else "response_observed"

    if not failed and response:
        raw_status = response.get("status")
        if isinstance(raw_status, str) and raw_status in {"completed", "async_launched", "launched"} and child_id:
            status = raw_status
        elif child_id:
            status = "launched"
        if status in {"completed", "async_launched", "launched"}:
            resolved = safe_value(response.get("resolvedModel"))
            raw_used = response.get("modelsUsed")
            if isinstance(raw_used, list):
                used = list(dict.fromkeys(value for value in raw_used[:32] if safe_value(value)))

    fallback = "unverified"
    if len(used) > 1:
        fallback = "multiple_models_observed"
    elif requested and resolved and requested != "inherit":
        tier_tokens = {"flash_lite": "flash-lite", "flash": "flash", "pro": "pro"}
        token = tier_tokens.get(requested, requested)
        same = bool(re.search(r"(?:^|[-.:/_])" + re.escape(token) + r"(?:[-.:/_]|$)", resolved.lower())) or requested == resolved
        fallback = "none_observed" if same else "model_difference_observed"

    tool_use_id = safe_value(tool_call.get("id") or payload.get("tool_use_id"))
    return {
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "source": "native_hook.toolCall/PostToolUse",
        "tool": tool,
        "tool_use_id": tool_use_id,
        "child_id": child_id,
        "requested": {
            "model": requested,
            "model_source": requested_source,
            "role": role,
            "effort": effort,
            "effort_source": effort_source,
            "workspace": workspace,
        },
        "resolvedModel": resolved,
        "modelsUsed": used,
        "resolution_status": "host_reported" if resolved else "unverified",
        "served_model_status": "host_reported" if used else "unverified",
        "effort_status": "unverified",
        "dispatch_status": status,
        "fallback_status": fallback,
        "fallback_reason": None,
        "query_status": "not_observed",
        "freshness_status": "unverified",
        "entitlement_status": "observed_for_completed_dispatch" if status == "completed" and used else "unverified",
    }


def observation_path(payload: dict, directory: Path | None = None) -> Path:
    if directory is None:
        directory = data_root() / "routing"
    digest = hashlib.sha256(identity_key(payload).encode("utf-8", "surrogatepass")).hexdigest()[:32]
    return directory / (digest + ".json")


def observe(payload: dict) -> None:
    record = build_record(payload)
    if record is None:
        return
    path = observation_path(payload)
    with locked_json(path) as state:
        records = state.get("records")
        records = records if isinstance(records, list) else []
        state.clear()
        state.update({"schema_version": 1, "host": HOST_KIND, "records": (records + [record])[-MAX_RECORDS:]})


def report(conversation_id: str | None = None, agent_id: str | None = None,
           directory: Path | None = None) -> dict:
    result = {
        "schema_version": 1,
        "host": HOST_KIND,
        "capabilities": capabilities(),
        "scope": "conversation" if conversation_id else "unspecified",
        "observation_status": "unverified",
        "records": [],
    }
    if not conversation_id:
        result["warning"] = "Pass the current Antigravity conversation ID to inspect its observations; no other conversation is selected automatically."
        return result
    try:
        state = load_json(observation_path({"conversationId": conversation_id, "agentId": agent_id}, directory))
    except ValueError:
        result["warning"] = "Plugin state location unavailable; pass its known routing directory with --state-dir."
        return result
    if state.get("host") == HOST_KIND and isinstance(state.get("records"), list):
        result["records"] = state["records"][-MAX_RECORDS:]
        if result["records"]:
            result["observation_status"] = "observed"
    if not result["records"]:
        result["warning"] = "No recorded native delegation for this conversation; hook delivery or missing events remain unverified."
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true", help="read only; report capabilities and an explicitly identified conversation")
    parser.add_argument("--conversation-id", "--session-id", dest="conversation_id")
    parser.add_argument("--agent-id", help="parent subagent scope, if inspecting delegation from a child")
    parser.add_argument("--state-dir", type=Path, help="known routing-state directory for read-only reporting")
    args = parser.parse_args()
    if args.report:
        print(json.dumps(report(args.conversation_id, args.agent_id, args.state_dir), indent=2))
        return 0
    try:
        observe(json.load(getattr(sys.stdin, "buffer", sys.stdin)))
    except Exception:
        pass
    # Antigravity PostToolUse contract expects a JSON object on stdout.
    sys.stdout.write("{}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
