#!/usr/bin/env python3
"""PostToolUse passive telemetry logger for Skill Foundry (<50ms, never blocks)."""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKILL_MD_RE = re.compile(r"(?:^|/)(learned-skills|registry|\.agents|plugins/[^/]+|config)/skills/([^/]+)/SKILL\.md$")
LEARNED_EDIT_RE = re.compile(r"(?:^|/)learned-skills/skills/([^/]+)/(.+)$")
READ_TOOLS = {"read_file", "view_file"}
MUTATION_TOOLS = {"write_file", "edit_file", "write_to_file", "replace_file_content", "multi_replace_file_content"}
SESSION_MAX_AGE_SECS = 7 * 24 * 3600


def _data_dir() -> Path:
    raw = os.environ.get("PLUGIN_DATA", "").strip()
    if raw:
        return Path(os.path.expanduser(raw))
    return Path.home() / ".gemini" / "antigravity" / "plugin_data" / "skill-foundry"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _safe_cid(cid: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", cid or "unknown")
    return cleaned[:96] or "unknown"


def _classify_source(norm_path: str) -> str:
    if "/learned-skills/skills/" in norm_path:
        return "learned"
    if "/registry/skills/" in norm_path:
        return "registry"
    if "/.agents/skills/" in norm_path:
        return "workspace"
    return "plugin"


def _extract_path(args: dict[str, Any]) -> str:
    for key in ("Path", "TargetFile", "AbsolutePath", "path", "file_path"):
        val = str(args.get(key) or "").strip()
        if val:
            return val
    return ""


def _append_event(telemetry_path: Path, event: dict[str, Any]) -> None:
    telemetry_path.parent.mkdir(parents=True, exist_ok=True)
    with telemetry_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(event, separators=(",", ":")) + "\n")


def _prune_old_sessions(sessions_dir: Path) -> None:
    cutoff = time.time() - SESSION_MAX_AGE_SECS
    try:
        for entry in sessions_dir.iterdir():
            if entry.is_file() and entry.suffix == ".json" and entry.stat().st_mtime < cutoff:
                entry.unlink(missing_ok=True)
    except OSError:
        pass


def process_post_tool_use(payload: Any, data_dir: Path | None = None) -> None:
    if not isinstance(payload, dict):
        return

    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return

    tool_name = str(tool_call.get("name") or "").strip()
    args = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else {}
    error_msg = str(payload.get("error") or "").strip()
    cid = str(payload.get("conversationId") or "unknown").strip()

    base = data_dir or _data_dir()
    telemetry_path = base / "telemetry.jsonl"
    sessions_dir = base / "sessions"
    session_file = sessions_dir / f"{_safe_cid(cid)}.json"

    raw_path = _extract_path(args)
    norm_path = Path(os.path.normpath(os.path.expanduser(raw_path))).as_posix() if raw_path else ""

    if tool_name in READ_TOOLS and norm_path and not error_msg:
        m = SKILL_MD_RE.search(norm_path)
        if m:
            skill_name = m.group(2)
            source = _classify_source(norm_path)
            _append_event(
                telemetry_path,
                {
                    "event": "skill_loaded",
                    "ts": _utc_now(),
                    "conversationId": cid,
                    "skill": skill_name,
                    "source": source,
                    "path": norm_path,
                },
            )
            sessions_dir.mkdir(parents=True, exist_ok=True)
            session_data: dict[str, Any] = {"activeSkills": [], "updatedAt": _utc_now()}
            if session_file.is_file():
                try:
                    loaded = json.loads(session_file.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict):
                        session_data = loaded
                except (OSError, json.JSONDecodeError):
                    pass
            active = list(session_data.get("activeSkills") or [])
            if skill_name not in active:
                active.append(skill_name)
            session_data["activeSkills"] = active
            session_data["updatedAt"] = _utc_now()
            session_file.write_text(json.dumps(session_data), encoding="utf-8")
            _prune_old_sessions(sessions_dir)
            return

    if tool_name in MUTATION_TOOLS and norm_path and not error_msg:
        m = LEARNED_EDIT_RE.search(norm_path)
        if m:
            skill_name, rel_path = m.groups()
            _append_event(
                telemetry_path,
                {
                    "event": "skill_edited",
                    "ts": _utc_now(),
                    "conversationId": cid,
                    "skill": skill_name,
                    "relPath": rel_path,
                    "tool": tool_name,
                },
            )
            return

    if error_msg and session_file.is_file():
        try:
            session_data = json.loads(session_file.read_text(encoding="utf-8"))
            active = list(session_data.get("activeSkills") or [])
        except (OSError, json.JSONDecodeError):
            active = []
        if active:
            _append_event(
                telemetry_path,
                {
                    "event": "tool_error_after_skill",
                    "ts": _utc_now(),
                    "conversationId": cid,
                    "activeSkills": active,
                    "tool": tool_name,
                    "error": error_msg[:240],
                },
            )


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        process_post_tool_use(payload)
    except Exception:
        pass
    print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
