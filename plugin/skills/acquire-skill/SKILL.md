---
name: acquire-skill
description: >-
  Acquire a missing domain skill during a complex multi-step job using a strict
  lookup ladder: local skills, community registry search, Marketplace check,
  and isolated primary-source research distilled into learned-skills.
license: MIT
metadata:
  author: VAMFI
  version: "1.0.0"
  tags: [meta, skill-foundry, research, skills]
---

# Acquire Skill

Follow **Reuse -> Registry -> Marketplace -> Forge** before improvising a specialized multi-step domain workflow.

## Creation Gate (All 3 Must Hold Before Forging)

1. The step requires **specialized domain know-how** (platform rules, multi-phase SOPs, verification gates), not generic coding basics.
2. The workflow is **reusable** across future projects or threads.
3. No installed local skill, community registry skill, or Marketplace plugin already covers it cleanly.

## Workflow

1. **Search Local & Community Registry:**
   ```bash
   python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py search "<topic>"
   ```
   - If a local skill matches, read and apply it immediately.
   - If a community registry skill matches, pull just that skill:
     ```bash
     python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py install <skill-name>
     ```
     Then read `~/.gemini/config/plugins/learned-skills/skills/<skill-name>/SKILL.md` and use it.
2. **Check Marketplace:**
   - Call `search_marketplace` when the gap involves an external SaaS/tool integration.
3. **Forge via Isolated Subagent (`skill-architect`):**
   - Delegate web research and distillation to `invoke_subagent` with `TypeName: "skill-architect"` and a clear scope (job step, constraints, target verification bar) so the main conversation context stays clean.
   - When `skill-architect` finishes, read the generated `SKILL.md` and execute the task using it.

## Verification Gate

- [ ] Checked local skills and `foundry.py search` before running web research.
- [ ] Generated skill passed `foundry.py validate --strict-community` (`<= 150` lines, zero PII/secrets) and was git-committed via `foundry.py commit`.
