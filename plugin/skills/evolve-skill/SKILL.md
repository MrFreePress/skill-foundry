---
name: evolve-skill
description: >-
  Improve an existing skill in learned-skills when observed execution reveals
  stale commands, missing edge cases, or repeated tool errors. Enforces root
  cause classification, pruning over bloat, validation, and git commit.
license: MIT
metadata:
  author: VAMFI
  version: "1.0.0"
  tags: [meta, skill-foundry, self-improvement, ablation]
---

# Evolve Skill

Refine skills strictly from observed execution friction — never from guesswork.

## Preconditions

- A skill produced concrete friction in this session (failed command, missed edge case, wrong assumption, or repeated retries).

## Workflow

1. **Classify Scope Before Editing:**
   - **Repo-specific quirk** (project path, custom script, local env) -> record in the current repository's `.agents/` or docs; do **not** pollute a global skill.
   - **Curated plugin skill** (`*-sops`, `chief-of-staff`, built-in plugins) -> do **not** overwrite directly; write a concrete improvement proposal for the user.
   - **Universal flaw in `learned-skills`** -> proceed to step 2.
2. **Surgical Edit & Ablation Mindset:**
   - Read `~/.gemini/config/plugins/learned-skills/skills/<skill-name>/SKILL.md`.
   - Fix the exact root gap or stale instruction.
   - Prune redundant, vague, or unhelpful lines so `SKILL.md` stays crisp (`<= 150` lines). Move bulky reference tables into `references/`.
3. **Validate & Commit With Evidence:**
   ```bash
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py validate ~/.gemini/config/plugins/learned-skills/skills/<skill-name> --strict-community
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py commit <skill-name> --kind fix --summary "<concise fix>" --evidence "<observed failure and verification>"
   ```
4. **Opt-In Upstream Share (Optional):**
   - If the user opted in (`opt_in_contribute: true` in `foundry.py config --show`), activate `contribute-skill` to share the vetted improvement via PR.

## Verification Gate

- [ ] Root cause classified as universal (not repo-specific).
- [ ] Updated `SKILL.md` passes `--strict-community` validation and stays `<= 150` lines.
- [ ] Change is logged in `references/CHANGELOG.md` and committed in `learned-skills`.
