#!/usr/bin/env python3
"""Deterministic validator for Skill Foundry skills (schema, budget, portability, safety)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_NAME_LEN = 64
MIN_DESC_LEN = 20
MAX_DESC_LEN = 1024
MAX_SKILL_LINES = 150

ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f]")

USER_PATH_PATTERNS = (
    (
        re.compile(r"/Users/(?!(?:<[^>]+>|username|user|example|placeholder|yourname)\b)[A-Za-z0-9._-]+(?:/|(?=$|[\s`'\",;)]))"),
        "Hardcoded macOS user home path (/Users/<name>)",
    ),
    (
        re.compile(r"/home/(?!(?:<[^>]+>|username|user|example|placeholder|yourname)\b)[A-Za-z0-9._-]+(?:/|(?=$|[\s`'\",;)]))"),
        "Hardcoded Linux user home path (/home/<name>)",
    ),
    (
        re.compile(r"(?i)C:\\Users\\(?!(?:<[^>]+>|username|user|example|placeholder|yourname)\b)[A-Za-z0-9._-]+(?:\\|(?=$|[\s`'\",;)]))"),
        "Hardcoded Windows user home path (C:\\Users\\<name>)",
    ),
)

SECRET_PATTERNS = (
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "GitHub personal access token"),
    (re.compile(r"\bgho_[A-Za-z0-9]{20,}\b"), "GitHub OAuth token"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "GitHub fine-grained PAT"),
    (re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"), "API secret key (sk-...)"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"), "Google API key (AIza...)"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS access key ID"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "Slack token"),
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----"), "Private key block"),
)

PRIVATE_IP_RE = re.compile(
    r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b"
)

INJECTION_PATTERNS = (
    (
        re.compile(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions"),
        "Prompt-injection phrase (ignore previous/prior instructions)",
    ),
    (
        re.compile(r"(?i)disregard\s+(?:your\s+|the\s+)?system\s+prompt"),
        "Prompt-injection phrase (disregard system prompt)",
    ),
    (
        re.compile(r"(?i)override\s+(?:your\s+|the\s+)?system\s+instructions"),
        "Prompt-injection phrase (override system instructions)",
    ),
    (
        re.compile(r"(?i)\bexfiltrate\b"),
        "Suspicious instruction keyword (exfiltrate)",
    ),
    (
        re.compile(r"(?i)reveal\s+(?:your\s+|the\s+)?(?:system\s+prompt|api\s+keys?|secrets?)"),
        "Prompt-injection phrase (reveal system prompt/secrets)",
    ),
)

DANGEROUS_SHELL_PATTERNS = (
    (
        re.compile(r"(?i)(?:curl|wget)\b[^\n|]*\|\s*(?:sh|bash|zsh|python3?)\b"),
        "Dangerous pipe-to-shell command (curl/wget | sh)",
    ),
    (
        re.compile(r"(?:~|\$HOME|/Users/[^/\s]+|/home/[^/\s]+)/\.(?:ssh|aws/credentials|gnupg|netrc)\b"),
        "Sensitive credential path reference (~/.ssh, ~/.aws/credentials, etc.)",
    ),
    (
        re.compile(r"(?i)\bsecurity\s+find-(?:generic|internet)-password\b"),
        "macOS keychain credential lookup command",
    ),
)

TEXT_EXTENSIONS = {
    ".md", ".txt", ".json", ".yaml", ".yml", ".py", ".sh", ".bash", ".zsh",
    ".js", ".ts", ".toml", ".cfg", ".ini", ".csv",
}


@dataclass
class ValidationResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
    line_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "meta": self.meta,
            "line_count": self.line_count,
        }


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1]
    return val


def _parse_inline_list(val: str) -> list[str]:
    inner = val.strip()[1:-1].strip()
    if not inner:
        return []
    return [_strip_quotes(item.strip()) for item in inner.split(",") if item.strip()]


def parse_frontmatter(content: str) -> tuple[dict[str, Any] | None, str, str | None]:
    """Parse YAML frontmatter block using stdlib only."""
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, content, "Missing opening YAML frontmatter delimiter '---' on line 1."

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, content, "Missing closing YAML frontmatter delimiter '---'."

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    data: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if ":" not in raw or raw.startswith(" "):
            i += 1
            continue
        key, rest = raw.split(":", 1)
        key = key.strip()
        val = rest.strip()

        if val in (">-", ">", "|-", "|"):
            fold = val.startswith(">")
            block_lines: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.strip() == "":
                    block_lines.append("")
                    i += 1
                    continue
                if nxt.startswith(" ") or nxt.startswith("\t"):
                    block_lines.append(nxt.strip())
                    i += 1
                else:
                    break
            data[key] = (" ".join(x for x in block_lines if x) if fold else "\n".join(block_lines)).strip()
            continue

        if val == "":
            nested: dict[str, Any] = {}
            list_items: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if not nxt.strip() or nxt.strip().startswith("#"):
                    i += 1
                    continue
                if not (nxt.startswith(" ") or nxt.startswith("\t")):
                    break
                nst = nxt.strip()
                if nst.startswith("- "):
                    list_items.append(_strip_quotes(nst[2:]))
                elif ":" in nst:
                    nk, nv = nst.split(":", 1)
                    nv_s = nv.strip()
                    if nv_s.startswith("[") and nv_s.endswith("]"):
                        nested[nk.strip()] = _parse_inline_list(nv_s)
                    else:
                        nested[nk.strip()] = _strip_quotes(nv_s)
                i += 1
            data[key] = list_items if list_items and not nested else nested
            continue

        if val.startswith("[") and val.endswith("]"):
            data[key] = _parse_inline_list(val)
        else:
            data[key] = _strip_quotes(val)
        i += 1

    return data, body, None


def _scan_text_hygiene(
    text: str,
    label: str,
    strict_community: bool = False,
) -> list[str]:
    issues: list[str] = []

    if ZERO_WIDTH_RE.search(text) or ("\ufeff" in text[1:]):
        issues.append(f"[{label}] Hidden zero-width or bidirectional Unicode control characters detected.")

    for pattern, msg in USER_PATH_PATTERNS:
        if pattern.search(text):
            issues.append(f"[{label}] {msg}; replace with portable paths or placeholders.")

    for pattern, msg in SECRET_PATTERNS:
        if pattern.search(text):
            issues.append(f"[{label}] Potential secret detected: {msg}.")

    if strict_community and PRIVATE_IP_RE.search(text):
        issues.append(f"[{label}] Private LAN IP address detected; redact before community sharing.")

    for pattern, msg in INJECTION_PATTERNS:
        if pattern.search(text):
            issues.append(f"[{label}] {msg}.")

    for pattern, msg in DANGEROUS_SHELL_PATTERNS:
        if pattern.search(text):
            issues.append(f"[{label}] {msg}.")

    return issues


def validate_support_file_content(
    content: str,
    rel_path: str,
    strict_community: bool = False,
) -> list[str]:
    """Validate non-SKILL.md files inside a skill directory for safety and portability."""
    return _scan_text_hygiene(content, rel_path, strict_community=strict_community)


def validate_skill_content(
    content: str,
    expected_name: str | None = None,
    skill_dir: Path | None = None,
    strict_community: bool = False,
) -> ValidationResult:
    """Validate a SKILL.md string and optional enclosing skill directory."""
    errors: list[str] = []
    warnings: list[str] = []
    lines = content.splitlines()
    line_count = len(lines)

    meta, _body, fm_err = parse_frontmatter(content)
    if fm_err or meta is None:
        errors.append(fm_err or "Invalid frontmatter.")
        meta = {}
    else:
        name = str(meta.get("name") or "").strip()
        desc = str(meta.get("description") or "").strip()

        if not name:
            errors.append("Frontmatter missing required 'name' field.")
        else:
            if len(name) > MAX_NAME_LEN:
                errors.append(f"Skill name '{name}' exceeds {MAX_NAME_LEN} characters.")
            if not NAME_RE.match(name):
                errors.append(f"Skill name '{name}' must be lowercase kebab-case (a-z, 0-9, hyphens).")
            if expected_name and name != expected_name:
                errors.append(f"Skill frontmatter name '{name}' does not match directory name '{expected_name}'.")

        if not desc:
            errors.append("Frontmatter missing required 'description' field.")
        elif len(desc) < MIN_DESC_LEN:
            errors.append(f"Skill description is too short ({len(desc)} chars; minimum {MIN_DESC_LEN}).")
        elif len(desc) > MAX_DESC_LEN:
            errors.append(f"Skill description exceeds {MAX_DESC_LEN} characters ({len(desc)}).")

    if line_count > MAX_SKILL_LINES:
        errors.append(
            f"SKILL.md has {line_count} lines (max {MAX_SKILL_LINES}); move detail into references/."
        )

    errors.extend(_scan_text_hygiene(content, "SKILL.md", strict_community=strict_community))

    if skill_dir is not None:
        root = skill_dir.resolve()
        for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=False):
            dp = Path(dirpath)
            for dname in dirnames:
                dpath = dp / dname
                if dpath.is_symlink():
                    errors.append(f"Symlink directory not permitted inside skill: {dpath.relative_to(skill_dir)}")
                elif strict_community and dname.startswith("."):
                    errors.append(f"Hidden directory not permitted in community skill: {dpath.relative_to(skill_dir)}")
            for fname in filenames:
                fpath = dp / fname
                rel = fpath.relative_to(skill_dir).as_posix()
                if fpath.is_symlink():
                    errors.append(f"Symlink file not permitted inside skill: {rel}")
                    continue
                try:
                    resolved = fpath.resolve()
                    if not resolved.is_relative_to(root):
                        errors.append(f"Path escapes skill directory: {rel}")
                        continue
                except OSError as exc:
                    errors.append(f"Unreadable path {rel}: {exc}")
                    continue

                if rel in ("SKILL.md", ".foundry-meta.json"):
                    continue
                if strict_community and fname.startswith("."):
                    errors.append(f"Hidden dotfile not permitted in community skill: {rel}")
                    continue
                if fpath.suffix.lower() in TEXT_EXTENSIONS or fpath.suffix == "":
                    try:
                        text = fpath.read_text(encoding="utf-8")
                    except UnicodeDecodeError:
                        continue
                    except OSError as exc:
                        errors.append(f"Cannot read {rel}: {exc}")
                        continue
                    errors.extend(validate_support_file_content(text, rel, strict_community=strict_community))

    return ValidationResult(
        ok=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        meta=meta,
        line_count=line_count,
    )


def validate_skill_path(target: Path, strict_community: bool = False) -> ValidationResult:
    """Validate either a skill directory or a SKILL.md file path."""
    if not target.exists():
        return ValidationResult(ok=False, errors=[f"Path does not exist: {target}"])

    if target.is_dir():
        skill_md = target / "SKILL.md"
        if not skill_md.is_file():
            return ValidationResult(ok=False, errors=[f"Missing SKILL.md in directory: {target}"])
        content = skill_md.read_text(encoding="utf-8")
        return validate_skill_content(
            content,
            expected_name=target.name,
            skill_dir=target,
            strict_community=strict_community,
        )

    if target.name == "SKILL.md":
        content = target.read_text(encoding="utf-8")
        return validate_skill_content(
            content,
            expected_name=target.parent.name,
            skill_dir=target.parent,
            strict_community=strict_community,
        )

    content = target.read_text(encoding="utf-8")
    issues = validate_support_file_content(content, target.name, strict_community=strict_community)
    return ValidationResult(ok=len(issues) == 0, errors=issues, line_count=len(content.splitlines()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate an Antigravity Skill Foundry skill.")
    parser.add_argument("path", help="Path to skill directory or SKILL.md")
    parser.add_argument("--strict-community", action="store_true", help="Enable strict community registry checks")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    res = validate_skill_path(Path(args.path), strict_community=args.strict_community)
    if args.json:
        print(json.dumps(res.to_dict(), indent=2))
    else:
        if res.ok:
            name = res.meta.get("name", Path(args.path).name)
            print(f"PASS: {name} ({res.line_count} lines)")
        else:
            print(f"FAIL: {args.path}", file=sys.stderr)
            for err in res.errors:
                print(f"  - {err}", file=sys.stderr)
    return 0 if res.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
