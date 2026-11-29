<!-- skill-foundry:start -->
# Skill Foundry — On-The-Fly Skill Loop

Before executing any complex multi-step specialized workflow (or whenever the user invokes `/skill-foundry`):
1. Search installed skills and the community registry first:
   `python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py search "<topic>"` (or check `~/.codex/skills/skill-foundry/scripts/foundry.py` / `~/.claude/skills/skill-foundry/scripts/foundry.py`).
2. Pull matching community skills on demand (`foundry.py install <name>`) instead of loading unused skills.
3. If no reusable skill covers a specialized domain step, research primary sources, distill a concise `<= 150`-line `SKILL.md` into `~/.gemini/config/plugins/learned-skills/skills/<name>/`, run `foundry.py validate --strict-community`, and commit via `foundry.py commit`.
4. When a learned skill causes tool errors or misses an edge case, patch and prune it locally (`foundry.py commit --kind fix`).
5. Never push upstream silently: share via `foundry.py contribute <name> --dry-run` -> `foundry.py contribute <name>` only when `opt_in_contribute` is `true` or the user explicitly confirms.
<!-- skill-foundry:end -->
