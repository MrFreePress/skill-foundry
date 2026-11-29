---
name: audit-skills
description: >-
  Audit learned skills using usage and error telemetry, sync subscribed
  community updates, prune unused or redundant skills, and identify proven
  skills ready for upstream contribution.
license: MIT
metadata:
  author: VAMFI
  version: "1.0.0"
  tags: [meta, skill-foundry, telemetry, audit]
---

# Audit Skills

Keep the local skill library sharp, lean, and aligned with the community registry.

## Workflow

1. **Inspect Telemetry & Friction:**
   ```bash
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py telemetry-report --days 30
   ```
   - Flag **high-friction skills** (high `postErrors` relative to `loads`) for targeted refinement with `evolve-skill`.
   - Flag **overlapping or unused skills** to merge, tighten descriptions, or archive via `git rm`.
2. **Check Community Registry Updates:**
   ```bash
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py sync
   ```
   - Review available updates and apply cleanly with `--apply` when local working state is clean.
3. **Validate Library Hygiene:**
   - Run `foundry.py validate` on every directory in `~/.gemini/config/plugins/learned-skills/skills/`.
4. **Identify Promotion Candidates:**
   - Surface proven, low-friction learned skills that passed multiple runs and ask or run `contribute-skill` (if opted in) to share them with the community registry.

## Verification Gate

- [ ] Telemetry report reviewed and high-friction skills triaged.
- [ ] Community sync status checked without clobbering uncommitted local edits.
- [ ] All remaining skills in `learned-skills` pass validation.
