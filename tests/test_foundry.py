#!/usr/bin/env python3
"""Integration tests for plugin/scripts/foundry.py."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "plugin" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import foundry  # noqa: E402


SKILL_A = """---
name: api-contract-check
description: >-
  Verify OpenAPI schemas and backward compatibility across client and server
  endpoints before deploying breaking changes.
license: MIT
metadata:
  version: "1.0.0"
  tags: [api, openapi, testing]
---

# API Contract Check

1. Compare OpenAPI diff against base branch.
2. Reject breaking field removals without a version bump.
"""


def _init_git_repo(path: Path) -> None:
    subprocess.run(["git", "init", "-b", "main"], cwd=str(path), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test Bot"], cwd=str(path), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(path), check=True, capture_output=True)


class TestFoundryCLI(unittest.TestCase):
    def setUp(self) -> None:
        self._old_plugin_data = os.environ.get("PLUGIN_DATA")
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.data_dir = self.root / "plugin_data"
        self.learned_dir = self.root / "learned-skills"
        self.registry_dir = self.root / "registry"
        os.environ["PLUGIN_DATA"] = str(self.data_dir)

        (self.learned_dir / "skills").mkdir(parents=True)
        _init_git_repo(self.learned_dir)
        (self.learned_dir / "skills" / ".gitkeep").write_text("", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=str(self.learned_dir), check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=str(self.learned_dir), check=True, capture_output=True)

        foundry.main(["config", "--learned-dir", str(self.learned_dir)])

    def tearDown(self) -> None:
        if self._old_plugin_data is None:
            os.environ.pop("PLUGIN_DATA", None)
        else:
            os.environ["PLUGIN_DATA"] = self._old_plugin_data
        self._td.cleanup()

    def _create_registry_skill(self, name: str, content: str) -> Path:
        sdir = self.registry_dir / "skills" / name
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / "SKILL.md").write_text(content, encoding="utf-8")
        refs = sdir / "references"
        refs.mkdir(exist_ok=True)
        (refs / "sources.md").write_text("- https://swagger.io/specification/\n", encoding="utf-8")
        return sdir

    def test_config_defaults_and_opt_in_toggle(self) -> None:
        cfg = foundry.load_config()
        self.assertFalse(cfg["opt_in_contribute"])
        self.assertFalse(cfg["opt_in_auto_sync"])

        foundry.main(["config", "--opt-in-contribute", "true", "--opt-in-auto-sync", "true"])
        updated = foundry.load_config()
        self.assertTrue(updated["opt_in_contribute"])
        self.assertTrue(updated["opt_in_auto_sync"])

    def test_build_index_and_check_freshness(self) -> None:
        self._create_registry_skill("api-contract-check", SKILL_A)
        self.assertEqual(foundry.main(["build-index", str(self.registry_dir)]), 0)
        self.assertEqual(foundry.main(["build-index", str(self.registry_dir), "--check"]), 0)

        # Mutate skill -> check must detect stale index
        sfile = self.registry_dir / "skills" / "api-contract-check" / "SKILL.md"
        sfile.write_text(SKILL_A + "\n3. Validate mock responses.\n", encoding="utf-8")
        self.assertEqual(foundry.main(["build-index", str(self.registry_dir), "--check"]), 1)

    def test_search_install_sync_and_commit(self) -> None:
        self._create_registry_skill("api-contract-check", SKILL_A)
        foundry.main(["build-index", str(self.registry_dir)])

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = foundry.main(["search", "openapi", "--json", "--offline", "--registry-file", str(self.registry_dir / "index.json")])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["matches"][0]["name"], "api-contract-check")

        # Install selectively
        rc_inst = foundry.main(["install", "api-contract-check", "--registry-dir", str(self.registry_dir)])
        self.assertEqual(rc_inst, 0)
        installed_dir = self.learned_dir / "skills" / "api-contract-check"
        self.assertTrue((installed_dir / "SKILL.md").is_file())
        self.assertTrue((installed_dir / ".foundry-meta.json").is_file())

        # Modify upstream & rebuild index -> sync detects update and applies cleanly
        (self.registry_dir / "skills" / "api-contract-check" / "SKILL.md").write_text(
            SKILL_A + "\n3. Check response status codes.\n", encoding="utf-8"
        )
        foundry.main(["build-index", str(self.registry_dir)])

        sync_buf = io.StringIO()
        with redirect_stdout(sync_buf):
            self.assertEqual(foundry.main(["sync", "--registry-dir", str(self.registry_dir)]), 0)
        self.assertIn("UPDATE AVAILABLE: api-contract-check", sync_buf.getvalue())

        self.assertEqual(foundry.main(["sync", "--registry-dir", str(self.registry_dir), "--apply"]), 0)
        self.assertIn("Check response status codes", (installed_dir / "SKILL.md").read_text(encoding="utf-8"))

        # Evolve & commit locally
        (installed_dir / "SKILL.md").write_text(
            SKILL_A + "\n3. Check response status codes and headers.\n", encoding="utf-8"
        )
        self.assertEqual(
            foundry.main(["commit", "api-contract-check", "--kind", "fix", "--summary", "Add header check"]),
            0,
        )
        self.assertIn("Add header check", (installed_dir / "references" / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_contribute_dry_run_enforces_opt_in_and_produces_diff(self) -> None:
        # Prepare a bare upstream git repo with registry/
        upstream_work = self.root / "upstream_work"
        upstream_work.mkdir()
        _init_git_repo(upstream_work)
        (upstream_work / "registry" / "skills").mkdir(parents=True)
        foundry.main(["build-index", str(upstream_work / "registry")])
        subprocess.run(["git", "add", "."], cwd=str(upstream_work), check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "init registry"], cwd=str(upstream_work), check=True, capture_output=True)

        bare_remote = self.root / "upstream.git"
        subprocess.run(["git", "clone", "--bare", str(upstream_work), str(bare_remote)], check=True, capture_output=True)

        # Create local skill in learned-skills
        local_skill = self.learned_dir / "skills" / "api-contract-check"
        local_skill.mkdir(parents=True)
        (local_skill / "SKILL.md").write_text(SKILL_A, encoding="utf-8")
        (local_skill / ".foundry-meta.json").write_text('{"source":"local"}\n', encoding="utf-8")

        # Must fail when opt-in is false and --confirm not passed
        self.assertEqual(
            foundry.main(["contribute", "api-contract-check", "--dry-run", "--remote", str(bare_remote)]),
            1,
        )

        # Must pass with opt-in enabled and exclude .foundry-meta.json
        foundry.main(["config", "--opt-in-contribute", "true"])
        out_buf = io.StringIO()
        with redirect_stdout(out_buf):
            rc = foundry.main(["contribute", "api-contract-check", "--dry-run", "--remote", str(bare_remote)])
        self.assertEqual(rc, 0)
        text = out_buf.getvalue()
        self.assertIn("DRY RUN", text)
        self.assertIn("registry/skills/api-contract-check/SKILL.md", text)
        self.assertNotIn(".foundry-meta.json", text)

    def test_telemetry_report_aggregates_friction(self) -> None:
        tfile = self.data_dir / "telemetry.jsonl"
        tfile.parent.mkdir(parents=True, exist_ok=True)
        events = [
            {"event": "skill_loaded", "ts": "2026-11-29T10:00:00Z", "skill": "api-contract-check", "source": "learned"},
            {"event": "tool_error_after_skill", "ts": "2026-11-29T10:01:00Z", "activeSkills": ["api-contract-check"], "tool": "run_command", "error": "boom"},
            {"event": "tool_error_after_skill", "ts": "2026-11-29T10:02:00Z", "activeSkills": ["api-contract-check"], "tool": "run_command", "error": "boom2"},
        ]
        tfile.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = foundry.main(["telemetry-report", "--json"])
        self.assertEqual(rc, 0)
        rep = json.loads(buf.getvalue())
        self.assertEqual(rep["totalEvents"], 3)
        self.assertTrue(rep["skills"][0]["highFriction"])

    def test_invalid_skill_name_rejected_before_path_join(self) -> None:
        self.assertEqual(foundry.main(["install", "../escape", "--registry-dir", str(self.registry_dir)]), 1)
        self.assertEqual(foundry.main(["commit", "../escape", "--kind", "fix", "--summary", "x"]), 1)
        self.assertEqual(foundry.main(["contribute", "../escape", "--dry-run", "--confirm"]), 1)

    def test_installer_syntax_and_help(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        install_sh = repo_root / "install.sh"
        subprocess.run(["bash", "-n", str(install_sh)], check=True, capture_output=True)
        res = subprocess.run([str(install_sh), "--help"], check=True, text=True, capture_output=True)
        self.assertIn("--harness", res.stdout)
        self.assertIn("--append-instructions", res.stdout)


if __name__ == "__main__":
    unittest.main()
