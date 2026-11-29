---
name: contribute-skill
description: >-
  Opt-in workflow to sanitize, strictly validate, preview, and submit a new or
  improved skill from learned-skills as a Pull Request to the master community
  repository (VAMFI/skill-foundry).
license: MIT
metadata:
  author: VAMFI
  version: "1.0.0"
  tags: [meta, skill-foundry, community, oss, pull-request]
---

# Contribute Skill (Opt-In)

Share vetted skills and improvements safely with the community via automated PR + CI gates. Never push silently without opt-in.

## Workflow

1. **Verify Opt-In Preference:**
   ```bash
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py config --show
   ```
   - If `opt_in_contribute` is `false` and the user wants autonomous sharing enabled:
     `python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py config --opt-in-contribute true`
2. **Strict Portability, PII & Safety Gate:**
   ```bash
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py validate ~/.gemini/config/plugins/learned-skills/skills/<skill-name> --strict-community
   ```
   - Strip any private repo names, client identifiers, local paths, or internal URLs before sharing.
3. **Preview PR Diff (Dry Run First):**
   ```bash
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py contribute <skill-name> --dry-run
   ```
   - Inspect changed files and PR summary for cleanliness.
4. **Submit Upstream PR:**
   ```bash
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py contribute <skill-name>
   ```
   - Share the resulting PR URL with the user. Upstream GitHub Actions CI validates schema, line budget, security, and `registry/index.json` consistency before merge.

## Failure Modes to Avoid

- Contributing skills with hardcoded user paths, secrets, private IPs, or proprietary project details.
- Bypassing `--dry-run` inspection on first-time submissions.
