#!/usr/bin/env python3
"""Skill Foundry CLI engine: config, search, install, validate, commit, sync, contribute, index, telemetry."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from validate_skill import NAME_RE, parse_frontmatter, validate_skill_path  # noqa: E402


def _validate_skill_name(skill_name: str) -> None:
    if not skill_name or not NAME_RE.match(skill_name) or len(skill_name) > 64:
        raise ValueError(f"Invalid skill name '{skill_name}': must be lowercase kebab-case (1-64 chars).")

DEFAULT_CONFIG: dict[str, Any] = {
    "opt_in_contribute": False,
    "opt_in_auto_sync": False,
    "upstream_repo": "VAMFI/skill-foundry",
    "upstream_branch": "main",
    "learned_skills_dir": "~/.gemini/config/plugins/learned-skills",
}


def get_data_dir() -> Path:
    raw = os.environ.get("PLUGIN_DATA", "").strip()
    if raw:
        return Path(os.path.expanduser(raw))
    return Path.home() / ".gemini" / "antigravity" / "plugin_data" / "skill-foundry"


def get_config_path() -> Path:
    return get_data_dir() / "config.json"


def load_config() -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    p = get_config_path()
    if p.is_file():
        try:
            loaded = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except (OSError, json.JSONDecodeError):
            pass
    return cfg


def save_config(cfg: dict[str, Any]) -> Path:
    p = get_config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return p


def get_learned_dir(cfg: dict[str, Any]) -> Path:
    raw = str(cfg.get("learned_skills_dir") or DEFAULT_CONFIG["learned_skills_dir"])
    return Path(os.path.expanduser(raw))


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _today_date() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _parse_bool(val: str) -> bool:
    low = val.strip().lower()
    if low in ("true", "1", "yes", "on"):
        return True
    if low in ("false", "0", "no", "off"):
        return False
    raise argparse.ArgumentTypeError(f"Expected true/false, got {val!r}")


def compute_skill_sha256(skill_dir: Path) -> str:
    """Deterministic SHA-256 over all non-hidden skill files excluding .foundry-meta.json."""
    h = hashlib.sha256()
    files: list[Path] = []
    for p in skill_dir.rglob("*"):
        if not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(skill_dir).as_posix()
        if rel == ".foundry-meta.json" or any(part.startswith(".") or part == "__pycache__" for part in p.relative_to(skill_dir).parts):
            continue
        files.append(p)
    for p in sorted(files, key=lambda x: x.relative_to(skill_dir).as_posix()):
        rel = p.relative_to(skill_dir).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(p.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()


def build_registry_index(registry_dir: Path) -> dict[str, Any]:
    """Deterministically construct registry/index.json payload from registry/skills/*."""
    skills_root = registry_dir / "skills"
    entries: list[dict[str, Any]] = []
    if skills_root.is_dir():
        for skill_dir in sorted((d for d in skills_root.iterdir() if d.is_dir()), key=lambda d: d.name):
            skill_md = skill_dir / "SKILL.md"
            if not skill_md.is_file():
                continue
            text = skill_md.read_text(encoding="utf-8")
            meta, _body, err = parse_frontmatter(text)
            if err or not meta:
                continue
            nested_meta = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}
            tags_raw = meta.get("tags") or nested_meta.get("tags") or []
            tags = [str(t) for t in tags_raw] if isinstance(tags_raw, list) else []
            version = str(meta.get("version") or nested_meta.get("version") or "1.0.0")
            entries.append(
                {
                    "name": str(meta.get("name") or skill_dir.name),
                    "description": str(meta.get("description") or "").strip(),
                    "version": version,
                    "tags": tags,
                    "path": f"skills/{skill_dir.name}",
                    "lines": len(text.splitlines()),
                    "has_references": (skill_dir / "references").is_dir(),
                    "has_scripts": (skill_dir / "scripts").is_dir(),
                    "sha256": compute_skill_sha256(skill_dir),
                }
            )
    return {"schemaVersion": 1, "skills": entries}


def cmd_build_index(args: argparse.Namespace) -> int:
    reg_dir = Path(args.registry_dir)
    index_path = reg_dir / "index.json"
    expected = json.dumps(build_registry_index(reg_dir), indent=2) + "\n"
    if args.check:
        if not index_path.is_file():
            print(f"MISSING: {index_path}", file=sys.stderr)
            return 1
        actual = index_path.read_text(encoding="utf-8")
        if actual != expected:
            print(f"STALE: {index_path} does not match registry/skills/. Run foundry.py build-index.", file=sys.stderr)
            return 1
        print(f"OK: {index_path} is up to date.")
        return 0
    reg_dir.mkdir(parents=True, exist_ok=True)
    index_path.write_text(expected, encoding="utf-8")
    print(f"Wrote {index_path} ({len(json.loads(expected)['skills'])} skills)")
    return 0


def cmd_config(args: argparse.Namespace) -> int:
    cfg = load_config()
    changed = False
    if args.opt_in_contribute is not None:
        cfg["opt_in_contribute"] = args.opt_in_contribute
        changed = True
    if args.opt_in_auto_sync is not None:
        cfg["opt_in_auto_sync"] = args.opt_in_auto_sync
        changed = True
    if args.upstream_repo:
        cfg["upstream_repo"] = args.upstream_repo.strip()
        changed = True
    if args.upstream_branch:
        cfg["upstream_branch"] = args.upstream_branch.strip()
        changed = True
    if args.learned_dir:
        cfg["learned_skills_dir"] = args.learned_dir.strip()
        changed = True

    if changed:
        save_config(cfg)
    elif not get_config_path().is_file() and args.show:
        pass

    print(json.dumps({"configPath": str(get_config_path()), "config": cfg}, indent=2))
    return 0


def _fetch_upstream_index(cfg: dict[str, Any], offline: bool = False, registry_file: Path | None = None) -> tuple[dict[str, Any] | None, str]:
    if registry_file is not None:
        if registry_file.is_file():
            return json.loads(registry_file.read_text(encoding="utf-8")), f"file:{registry_file}"
        return None, f"missing:{registry_file}"

    cache_path = get_data_dir() / "registry-cache" / "index.json"
    if not offline:
        repo = str(cfg.get("upstream_repo") or "VAMFI/skill-foundry")
        branch = str(cfg.get("upstream_branch") or "main")
        url = f"https://raw.githubusercontent.com/{repo}/{branch}/registry/index.json"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "skill-foundry/1.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw = resp.read().decode("utf-8")
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and isinstance(parsed.get("skills"), list):
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(json.dumps(parsed, indent=2) + "\n", encoding="utf-8")
                return parsed, f"remote:{url}"
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            pass

    if cache_path.is_file():
        try:
            return json.loads(cache_path.read_text(encoding="utf-8")), f"cache:{cache_path}"
        except (OSError, json.JSONDecodeError):
            pass

    bundled = SCRIPT_DIR.parent.parent / "registry" / "index.json"
    if bundled.is_file():
        try:
            return json.loads(bundled.read_text(encoding="utf-8")), f"bundled:{bundled}"
        except (OSError, json.JSONDecodeError):
            pass

    return None, "unavailable"


def _scan_local_skills(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen_paths: set[Path] = set()
    learned_dir = get_learned_dir(cfg).resolve()

    candidates: list[tuple[str, Path]] = [
        ("learned", learned_dir / "skills"),
        ("workspace", Path.cwd() / ".agents" / "skills"),
        ("global", Path.home() / ".gemini" / "config" / "skills"),
    ]
    plugins_dir = Path.home() / ".gemini" / "config" / "plugins"
    if plugins_dir.is_dir():
        for pdir in sorted(plugins_dir.iterdir(), key=lambda d: d.name):
            if not pdir.is_dir() or pdir.resolve() == learned_dir:
                continue
            candidates.append((f"plugin:{pdir.name}", pdir / "skills"))

    for source, root in candidates:
        if not root.is_dir():
            continue
        for sdir in sorted((d for d in root.iterdir() if d.is_dir()), key=lambda d: d.name):
            sfile = sdir / "SKILL.md"
            if not sfile.is_file():
                continue
            rfile = sfile.resolve()
            if rfile in seen_paths:
                continue
            seen_paths.add(rfile)
            text = sfile.read_text(encoding="utf-8")
            meta, _body, _err = parse_frontmatter(text)
            meta = meta or {}
            nested = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}
            tags_raw = meta.get("tags") or nested.get("tags") or []
            tags = [str(t) for t in tags_raw] if isinstance(tags_raw, list) else []
            results.append(
                {
                    "name": str(meta.get("name") or sdir.name),
                    "description": str(meta.get("description") or "").strip(),
                    "tags": tags,
                    "source": source,
                    "path": str(sdir),
                }
            )
    return results


def _score_entry(tokens: list[str], entry: dict[str, Any]) -> int:
    name = str(entry.get("name") or "").lower()
    desc = str(entry.get("description") or "").lower()
    tags = " ".join(str(t).lower() for t in (entry.get("tags") or []))
    score = 0
    for tok in tokens:
        if tok in name:
            score += 5
        if tok in tags:
            score += 3
        if tok in desc:
            score += 2
    return score


def cmd_search(args: argparse.Namespace) -> int:
    cfg = load_config()
    tokens = [t for t in re.split(r"\W+", args.query.lower()) if t]
    local_skills = _scan_local_skills(cfg)

    reg_file = Path(args.registry_file) if args.registry_file else None
    reg_data, reg_origin = _fetch_upstream_index(cfg, offline=args.offline, registry_file=reg_file)
    reg_skills: list[dict[str, Any]] = []
    if reg_data and isinstance(reg_data.get("skills"), list):
        for item in reg_data["skills"]:
            if isinstance(item, dict):
                reg_skills.append(
                    {
                        "name": item.get("name", ""),
                        "description": item.get("description", ""),
                        "tags": item.get("tags", []),
                        "source": "community-registry",
                        "path": item.get("path", ""),
                        "version": item.get("version", "1.0.0"),
                    }
                )

    matches: list[dict[str, Any]] = []
    for item in local_skills + reg_skills:
        sc = _score_entry(tokens, item) if tokens else 1
        if sc > 0:
            item_copy = dict(item)
            item_copy["score"] = sc
            matches.append(item_copy)

    matches.sort(key=lambda x: (-int(x["score"]), str(x["name"])))

    if args.json:
        print(json.dumps({"query": args.query, "registryOrigin": reg_origin, "matches": matches}, indent=2))
        return 0

    if not matches:
        print(f"No matching local or community skills found for {args.query!r} (registry: {reg_origin}).")
        return 0

    for m in matches:
        print(f"[{m['source']}] {m['name']} (score={m['score']}) -> {m['path']}")
        print(f"  {m['description']}")
    return 0


def _run_git(cwd: Path, git_args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *git_args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=check,
    )


def _commit_learned_repo(learned_dir: Path, rel_paths: list[str], message: str) -> bool:
    if not (learned_dir / ".git").exists():
        return False
    _run_git(learned_dir, ["add", *rel_paths])
    status = _run_git(learned_dir, ["status", "--porcelain", *rel_paths])
    if not status.stdout.strip():
        return False
    _run_git(learned_dir, ["commit", "-m", message])
    return True


def _copy_skill_tree(src: Path, dst: Path, exclude_meta: bool = False) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(src, followlinks=False):
        rpath = Path(root)
        dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]
        rel_root = rpath.relative_to(src)
        (dst / rel_root).mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname == ".DS_Store" or (exclude_meta and fname == ".foundry-meta.json"):
                continue
            fpath = rpath / fname
            if fpath.is_symlink():
                raise ValueError(f"Refusing to copy symlink: {fpath}")
            shutil.copy2(fpath, dst / rel_root / fname)


def _fetch_remote_skill(cfg: dict[str, Any], skill_name: str, tmp_dir: Path) -> Path:
    repo = str(cfg.get("upstream_repo") or "VAMFI/skill-foundry")
    branch = str(cfg.get("upstream_branch") or "main")
    remote_url = repo if ("://" in repo or repo.startswith("/")) else f"https://github.com/{repo}.git"
    clone_dir = tmp_dir / "upstream"
    subprocess.run(
        ["git", "clone", "--depth", "1", "--branch", branch, "--filter=blob:none", "--sparse", remote_url, str(clone_dir)],
        text=True,
        capture_output=True,
        check=True,
    )
    _run_git(clone_dir, ["sparse-checkout", "set", f"registry/skills/{skill_name}"])
    skill_src = clone_dir / "registry" / "skills" / skill_name
    if not (skill_src / "SKILL.md").is_file():
        raise FileNotFoundError(f"Skill '{skill_name}' not found in upstream registry ({remote_url}).")
    return skill_src


def install_skill(
    skill_name: str,
    cfg: dict[str, Any],
    registry_dir: Path | None = None,
    force: bool = False,
) -> Path:
    _validate_skill_name(skill_name)
    learned_dir = get_learned_dir(cfg)
    dest_dir = learned_dir / "skills" / skill_name
    if dest_dir.exists() and not force:
        raise FileExistsError(f"Skill '{skill_name}' already exists at {dest_dir}. Pass --force to overwrite.")

    with tempfile.TemporaryDirectory(prefix="foundry-install-") as td:
        tmp = Path(td)
        if registry_dir is not None:
            src_dir = registry_dir / "skills" / skill_name
            if not (src_dir / "SKILL.md").is_file():
                raise FileNotFoundError(f"Skill '{skill_name}' not found in {registry_dir / 'skills'}.")
        else:
            src_dir = _fetch_remote_skill(cfg, skill_name, tmp)

        staged = tmp / "staged" / skill_name
        _copy_skill_tree(src_dir, staged, exclude_meta=True)
        res = validate_skill_path(staged, strict_community=True)
        if not res.ok:
            raise ValueError("Community skill failed strict validation:\n- " + "\n- ".join(res.errors))

        sha = compute_skill_sha256(staged)
        nested = res.meta.get("metadata") if isinstance(res.meta.get("metadata"), dict) else {}
        version = str(res.meta.get("version") or nested.get("version") or "1.0.0")

        (learned_dir / "skills").mkdir(parents=True, exist_ok=True)
        _copy_skill_tree(staged, dest_dir, exclude_meta=True)
        meta_payload = {
            "name": skill_name,
            "source": "community-registry",
            "upstream_repo": str(cfg.get("upstream_repo") or "VAMFI/skill-foundry"),
            "upstream_branch": str(cfg.get("upstream_branch") or "main"),
            "version": version,
            "sha256": sha,
            "installed_at": _utc_now(),
        }
        (dest_dir / ".foundry-meta.json").write_text(json.dumps(meta_payload, indent=2) + "\n", encoding="utf-8")

    _commit_learned_repo(
        learned_dir,
        [f"skills/{skill_name}"],
        f"feat(skill): install {skill_name} from community registry",
    )
    return dest_dir


def cmd_install(args: argparse.Namespace) -> int:
    cfg = load_config()
    reg_dir = Path(args.registry_dir) if args.registry_dir else None
    try:
        dest = install_skill(args.skill_name, cfg, registry_dir=reg_dir, force=args.force)
    except (FileExistsError, FileNotFoundError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Installed '{args.skill_name}' -> {dest}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    res = validate_skill_path(Path(args.path), strict_community=args.strict_community)
    if args.json:
        print(json.dumps(res.to_dict(), indent=2))
    elif res.ok:
        print(f"PASS: {res.meta.get('name', Path(args.path).name)} ({res.line_count} lines)")
    else:
        print(f"FAIL: {args.path}", file=sys.stderr)
        for err in res.errors:
            print(f"  - {err}", file=sys.stderr)
    return 0 if res.ok else 1


def cmd_commit(args: argparse.Namespace) -> int:
    try:
        _validate_skill_name(args.skill_name)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    cfg = load_config()
    learned_dir = get_learned_dir(cfg)
    skill_dir = learned_dir / "skills" / args.skill_name
    res = validate_skill_path(skill_dir, strict_community=False)
    if not res.ok:
        print("Validation failed; refusing to commit:", file=sys.stderr)
        for err in res.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    refs_dir = skill_dir / "references"
    refs_dir.mkdir(parents=True, exist_ok=True)
    changelog = refs_dir / "CHANGELOG.md"
    if not changelog.is_file():
        changelog.write_text(f"# Changelog — {args.skill_name}\n\n", encoding="utf-8")
    ev = f" (evidence: {args.evidence.strip()})" if args.evidence else ""
    entry = f"- {_today_date()} [{args.kind}]: {args.summary.strip()}{ev}\n"
    with changelog.open("a", encoding="utf-8") as fh:
        fh.write(entry)

    committed = _commit_learned_repo(
        learned_dir,
        [f"skills/{args.skill_name}"],
        f"{args.kind}({args.skill_name}): {args.summary.strip()}",
    )
    print(f"Validated '{args.skill_name}' ({'committed to git' if committed else 'no git changes'}).")
    if cfg.get("opt_in_contribute"):
        print(f"Opt-in contribute enabled: run `foundry.py contribute {args.skill_name}` to share upstream.")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    cfg = load_config()
    learned_dir = get_learned_dir(cfg)
    skills_dir = learned_dir / "skills"
    if not skills_dir.is_dir():
        print("No learned skills directory found.")
        return 0

    reg_dir = Path(args.registry_dir) if args.registry_dir else None
    reg_file = (reg_dir / "index.json") if reg_dir else None
    reg_data, origin = _fetch_upstream_index(cfg, offline=False, registry_file=reg_file)
    if not reg_data:
        print(f"Unable to fetch upstream registry index ({origin}).", file=sys.stderr)
        return 1

    index_map = {item["name"]: item for item in reg_data.get("skills", []) if isinstance(item, dict) and "name" in item}
    updates: list[dict[str, Any]] = []
    for sdir in sorted((d for d in skills_dir.iterdir() if d.is_dir()), key=lambda d: d.name):
        meta_file = sdir / ".foundry-meta.json"
        if not meta_file.is_file():
            continue
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        upstream = index_map.get(sdir.name)
        if not upstream:
            continue
        if upstream.get("sha256") and upstream["sha256"] != meta.get("sha256"):
            updates.append({"name": sdir.name, "localSha": meta.get("sha256"), "upstreamSha": upstream["sha256"]})

    if not updates:
        print(f"All subscribed skills are up to date (source: {origin}).")
        return 0

    for up in updates:
        name = up["name"]
        if not args.apply:
            print(f"UPDATE AVAILABLE: {name} ({str(up['localSha'])[:8]} -> {str(up['upstreamSha'])[:8]})")
            continue
        if (learned_dir / ".git").exists():
            dirty = _run_git(learned_dir, ["status", "--porcelain", f"skills/{name}"]).stdout.strip()
            if dirty:
                print(f"SKIP {name}: uncommitted local modifications exist.", file=sys.stderr)
                continue
        install_skill(name, cfg, registry_dir=reg_dir, force=True)
        print(f"UPDATED: {name}")
    return 0


def cmd_contribute(args: argparse.Namespace) -> int:
    try:
        _validate_skill_name(args.skill_name)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    cfg = load_config()
    if not (cfg.get("opt_in_contribute") or args.confirm):
        print(
            "Opt-in required: community sharing is off by default. "
            "Enable with `foundry.py config --opt-in-contribute true` or pass `--confirm`.",
            file=sys.stderr,
        )
        return 1

    learned_dir = get_learned_dir(cfg)
    skill_dir = learned_dir / "skills" / args.skill_name
    if not skill_dir.is_dir():
        print(f"Skill not found in learned-skills: {skill_dir}", file=sys.stderr)
        return 1

    res = validate_skill_path(skill_dir, strict_community=True)
    if not res.ok:
        print("Strict community validation failed:", file=sys.stderr)
        for err in res.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    repo = str(cfg.get("upstream_repo") or "VAMFI/skill-foundry")
    branch_base = str(cfg.get("upstream_branch") or "main")
    remote_url = args.remote or (repo if ("://" in repo or repo.startswith("/")) else f"https://github.com/{repo}.git")

    with tempfile.TemporaryDirectory(prefix="foundry-contrib-") as td:
        clone_dir = Path(td) / "repo"
        try:
            subprocess.run(
                ["git", "clone", "--depth", "1", "--branch", branch_base, remote_url, str(clone_dir)],
                text=True,
                capture_output=True,
                check=True,
            )
        except subprocess.CalledProcessError as exc:
            print(f"Failed cloning upstream {remote_url}: {exc.stderr.strip()}", file=sys.stderr)
            return 1

        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        pr_branch = f"skill/{args.skill_name}-{ts}"
        _run_git(clone_dir, ["checkout", "-b", pr_branch])

        target_skill = clone_dir / "registry" / "skills" / args.skill_name
        is_update = target_skill.exists()
        _copy_skill_tree(skill_dir, target_skill, exclude_meta=True)

        reg_dir = clone_dir / "registry"
        index_payload = build_registry_index(reg_dir)
        (reg_dir / "index.json").write_text(json.dumps(index_payload, indent=2) + "\n", encoding="utf-8")

        _run_git(clone_dir, ["add", f"registry/skills/{args.skill_name}", "registry/index.json"])
        status = _run_git(clone_dir, ["status", "--short"]).stdout.strip()
        if not status:
            print(f"No upstream changes for '{args.skill_name}'; registry already matches local version.")
            return 0

        diff_stat = _run_git(clone_dir, ["diff", "--cached", "--stat"]).stdout.strip()
        action = "Update" if is_update else "Add"
        pr_title = f"skill({args.skill_name}): {action.lower()} {args.skill_name}"
        pr_body = (
            f"## {action} Community Skill: `{args.skill_name}`\n\n"
            f"- **Validation:** `validate_skill.py --strict-community` passed ({res.line_count} lines)\n"
            f"- **Description:** {res.meta.get('description', '')}\n\n"
            "### Changed Files\n```text\n"
            f"{diff_stat}\n"
            "```\n"
        )

        if args.dry_run:
            print(f"DRY RUN — Ready to open PR on {remote_url} (branch {pr_branch})")
            print(f"Title: {pr_title}\n")
            print(pr_body)
            return 0

        _run_git(clone_dir, ["commit", "-m", pr_title])
        head_ref = pr_branch
        try:
            _run_git(clone_dir, ["push", "-u", "origin", pr_branch])
        except subprocess.CalledProcessError as push_exc:
            if args.remote:
                print(f"Failed pushing to {remote_url}: {push_exc.stderr.strip()}", file=sys.stderr)
                return 1
            try:
                user_res = subprocess.run(
                    ["gh", "api", "user", "--jq", ".login"],
                    text=True,
                    capture_output=True,
                    check=True,
                )
                gh_user = user_res.stdout.strip()
                subprocess.run(
                    ["gh", "repo", "fork", repo, "--remote", "--remote-name", "fork"],
                    cwd=str(clone_dir),
                    text=True,
                    capture_output=True,
                    check=True,
                )
                _run_git(clone_dir, ["push", "-u", "fork", pr_branch])
                head_ref = f"{gh_user}:{pr_branch}" if gh_user else pr_branch
            except subprocess.CalledProcessError as fork_exc:
                err_detail = (fork_exc.stderr or push_exc.stderr or "").strip()
                print(f"Failed pushing branch ({pr_branch}) to origin or fork: {err_detail}", file=sys.stderr)
                return 1

        try:
            pr = subprocess.run(
                ["gh", "pr", "create", "--repo", repo, "--base", branch_base, "--head", head_ref, "--title", pr_title, "--body", pr_body],
                cwd=str(clone_dir),
                text=True,
                capture_output=True,
                check=True,
            )
            print(pr.stdout.strip())
        except subprocess.CalledProcessError as exc:
            print(f"Branch pushed ({head_ref}), but `gh pr create` failed: {exc.stderr.strip()}", file=sys.stderr)
            return 1
    return 0


def cmd_telemetry_report(args: argparse.Namespace) -> int:
    telemetry_path = get_data_dir() / "telemetry.jsonl"
    if not telemetry_path.is_file():
        report = {"days": args.days, "totalEvents": 0, "skills": []}
        print(json.dumps(report, indent=2) if args.json else "No telemetry recorded yet.")
        return 0

    cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)
    stats: dict[str, dict[str, Any]] = {}
    total_events = 0

    for line in telemetry_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        ts_raw = str(ev.get("ts") or "")
        try:
            ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
            if ts < cutoff:
                continue
        except ValueError:
            pass

        total_events += 1
        etype = ev.get("event")
        if etype == "skill_loaded":
            sk = str(ev.get("skill") or "")
            rec = stats.setdefault(sk, {"skill": sk, "loads": 0, "edits": 0, "postErrors": 0, "sources": set()})
            rec["loads"] += 1
            if ev.get("source"):
                rec["sources"].add(str(ev["source"]))
        elif etype == "skill_edited":
            sk = str(ev.get("skill") or "")
            rec = stats.setdefault(sk, {"skill": sk, "loads": 0, "edits": 0, "postErrors": 0, "sources": set()})
            rec["edits"] += 1
        elif etype == "tool_error_after_skill":
            for sk in ev.get("activeSkills") or []:
                rec = stats.setdefault(str(sk), {"skill": str(sk), "loads": 0, "edits": 0, "postErrors": 0, "sources": set()})
                rec["postErrors"] += 1

    rows = []
    for rec in stats.values():
        loads = rec["loads"]
        errs = rec["postErrors"]
        err_rate = round(errs / loads, 2) if loads else 0.0
        rows.append(
            {
                "skill": rec["skill"],
                "loads": loads,
                "edits": rec["edits"],
                "postErrors": errs,
                "errorRate": err_rate,
                "sources": sorted(rec["sources"]),
                "highFriction": errs >= 2 or err_rate >= 0.5,
            }
        )
    rows.sort(key=lambda r: (-r["postErrors"], -r["loads"], r["skill"]))

    if args.json:
        print(json.dumps({"days": args.days, "totalEvents": total_events, "skills": rows}, indent=2))
        return 0

    print(f"Telemetry summary (last {args.days} days, {total_events} events):")
    for r in rows:
        flag = " [HIGH FRICTION]" if r["highFriction"] else ""
        print(f"  - {r['skill']}: loads={r['loads']}, postErrors={r['postErrors']}, edits={r['edits']}{flag}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="foundry.py", description="Skill Foundry CLI engine")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("config", help="View or update Skill Foundry configuration")
    c.add_argument("--show", action="store_true")
    c.add_argument("--opt-in-contribute", type=_parse_bool, default=None)
    c.add_argument("--opt-in-auto-sync", type=_parse_bool, default=None)
    c.add_argument("--upstream-repo")
    c.add_argument("--upstream-branch")
    c.add_argument("--learned-dir")
    c.set_defaults(func=cmd_config)

    s = sub.add_parser("search", help="Search local and community registry skills")
    s.add_argument("query")
    s.add_argument("--json", action="store_true")
    s.add_argument("--offline", action="store_true")
    s.add_argument("--registry-file")
    s.set_defaults(func=cmd_search)

    i = sub.add_parser("install", help="Selectively install a skill from the community registry")
    i.add_argument("skill_name")
    i.add_argument("--registry-dir")
    i.add_argument("--force", action="store_true")
    i.set_defaults(func=cmd_install)

    v = sub.add_parser("validate", help="Validate a skill directory or SKILL.md")
    v.add_argument("path")
    v.add_argument("--strict-community", action="store_true")
    v.add_argument("--json", action="store_true")
    v.set_defaults(func=cmd_validate)

    cm = sub.add_parser("commit", help="Validate, log CHANGELOG, and git-commit a learned skill")
    cm.add_argument("skill_name")
    cm.add_argument("--kind", choices=["feat", "fix", "chore"], required=True)
    cm.add_argument("--summary", required=True)
    cm.add_argument("--evidence")
    cm.set_defaults(func=cmd_commit)

    sy = sub.add_parser("sync", help="Check or apply updates for subscribed community skills")
    sy.add_argument("--registry-dir")
    sy.add_argument("--apply", action="store_true")
    sy.set_defaults(func=cmd_sync)

    co = sub.add_parser("contribute", help="Opt-in sanitized PR submission to upstream registry")
    co.add_argument("skill_name")
    co.add_argument("--dry-run", action="store_true")
    co.add_argument("--confirm", action="store_true")
    co.add_argument("--remote")
    co.set_defaults(func=cmd_contribute)

    bi = sub.add_parser("build-index", help="Build or verify registry/index.json")
    bi.add_argument("registry_dir")
    bi.add_argument("--check", action="store_true")
    bi.set_defaults(func=cmd_build_index)

    tr = sub.add_parser("telemetry-report", help="Summarize skill usage and friction telemetry")
    tr.add_argument("--days", type=int, default=30)
    tr.add_argument("--json", action="store_true")
    tr.set_defaults(func=cmd_telemetry_report)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
