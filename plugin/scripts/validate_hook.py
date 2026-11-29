#!/usr/bin/env python3
"""PreToolUse hook gating writes/edits into learned-skills or registry skills."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from validate_skill import validate_skill_content, validate_support_file_content  # noqa: E402

TARGET_RE = re.compile(r"(?:^|/)(learned-skills|registry)/skills/([^/]+)/(.+)$")
WRITE_TOOLS = ("write_file", "write_to_file")
EDIT_TOOLS = ("edit_file", "replace_file_content", "multi_replace_file_content")


def _allow() -> dict[str, Any]:
    return {"decision": "allow"}


def _deny(reason: str) -> dict[str, Any]:
    return {"decision": "deny", "reason": reason}


def _extract_target_path(args: dict[str, Any]) -> str:
    for key in ("Path", "TargetFile", "AbsolutePath", "path", "file_path"):
        val = str(args.get(key) or "").strip()
        if val:
            return val
    return ""


def _compute_candidate_content(tool_name: str, args: dict[str, Any], norm_path: str) -> tuple[str | None, str | None]:
    """Compute post-edit content in memory. Returns (content, err_msg)."""
    target_file = Path(norm_path)
    if tool_name in WRITE_TOOLS:
        key = "Content" if "Content" in args else "CodeContent"
        content = str(args.get(key) or "")
        if args.get("Append") and target_file.is_file():
            content = target_file.read_text(encoding="utf-8") + content
        return content, None

    if not target_file.is_file():
        return None, None

    existing = target_file.read_text(encoding="utf-8")
    if tool_name == "edit_file":
        target_str = str(args.get("Target") or "")
        replacement = str(args.get("Replacement") or "")
        if not target_str or target_str not in existing:
            return None, None
        return existing.replace(target_str, replacement), None

    if tool_name == "replace_file_content":
        target_str = str(args.get("TargetContent") or "")
        replacement = str(args.get("ReplacementContent") or "")
        if not target_str or target_str not in existing:
            return None, None
        if args.get("AllowMultiple"):
            return existing.replace(target_str, replacement), None
        return existing.replace(target_str, replacement, 1), None

    # multi_replace_file_content
    chunks = args.get("ReplacementChunks")
    if not isinstance(chunks, list) or not chunks:
        return None, None
    updated = existing
    for chunk in chunks:
        if not isinstance(chunk, dict):
            continue
        target_str = str(chunk.get("TargetContent") or "")
        replacement = str(chunk.get("ReplacementContent") or "")
        if not target_str or target_str not in updated:
            continue
        if chunk.get("AllowMultiple"):
            updated = updated.replace(target_str, replacement)
        else:
            updated = updated.replace(target_str, replacement, 1)
    return updated, None


def evaluate_pre_tool_use(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return _allow()

    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return _allow()

    tool_name = str(tool_call.get("name") or "").strip()
    if tool_name not in WRITE_TOOLS and tool_name not in EDIT_TOOLS:
        return _allow()

    args = tool_call.get("args")
    if not isinstance(args, dict):
        return _allow()

    raw_path = _extract_target_path(args)
    if not raw_path:
        return _allow()

    norm_path = Path(os.path.normpath(os.path.expanduser(raw_path))).as_posix()
    match = TARGET_RE.search(norm_path)
    if not match:
        return _allow()

    scope, skill_name, rel_path = match.groups()
    strict_community = scope == "registry"

    try:
        content, err = _compute_candidate_content(tool_name, args, norm_path)
    except OSError as exc:
        return _deny(f"Skill Foundry validation failed reading target file: {exc}")

    if err:
        return _deny(err)
    if content is None:
        return _allow()

    if rel_path == ".foundry-meta.json":
        try:
            json.loads(content)
            return _allow()
        except json.JSONDecodeError as exc:
            return _deny(f"Skill Foundry validation blocked invalid JSON in .foundry-meta.json: {exc}")

    if rel_path == "SKILL.md":
        res = validate_skill_content(
            content,
            expected_name=skill_name,
            strict_community=strict_community,
        )
        if not res.ok:
            bullets = "\n- ".join(res.errors)
            return _deny(f"Skill Foundry validation blocked write to {rel_path}:\n- {bullets}")
        return _allow()

    issues = validate_support_file_content(content, rel_path, strict_community=strict_community)
    if issues:
        bullets = "\n- ".join(issues)
        return _deny(f"Skill Foundry validation blocked write to {rel_path}:\n- {bullets}")
    return _allow()


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        print(json.dumps(_allow()))
        return 0

    result = evaluate_pre_tool_use(payload)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
