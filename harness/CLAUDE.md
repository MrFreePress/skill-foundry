<!-- skill-foundry:start -->
# Skill Foundry — On-The-Fly Skill Loop (Claude Code)

Before executing any complex multi-step specialized workflow (or whenever `/skill-foundry` is tagged):
1. Search local skills and the `VAMFI/skill-foundry` community registry:
   `python3 ~/.claude/skills/skill-foundry/scripts/foundry.py search "<topic>"`
2. Pull matching community skills on demand (`foundry.py install <name>`) into the shared git-backed library (`~/.gemini/config/plugins/learned-skills`).
3. If no skill exists for a specialized reusable step, research primary docs, distill a concise `<= 150`-line `SKILL.md` + `references/sources.md`, run `foundry.py validate --strict-community`, and commit with `foundry.py commit`.
4. When an active learned skill misfires, fix and prune it locally (`foundry.py commit --kind fix`).
5. Upstream sharing is strictly opt-in: preview with `foundry.py contribute <name> --dry-run` and open a PR only if `opt_in_contribute` is `true` or explicitly confirmed.
<!-- skill-foundry:end -->
