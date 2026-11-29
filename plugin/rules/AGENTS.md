# Skill Foundry Protocol

1. **Single-Tag & On-The-Fly Activation:** Tag `/skill-foundry` or activate `acquire-skill` before multi-step specialized jobs so agents map steps to installed skills first instead of improvising.
2. **Lookup Ladder:** Always check local skills -> community `registry/index.json` (`foundry.py search` / `install`) -> Marketplace -> delegate missing reusable skills to `skill-architect` for primary-source research and `<= 150`-line distillation.
3. **Strict Creation Bar:** Only forge when specialized, reusable across projects, and absent from installed skills and the community registry.
4. **Friction-Driven Local Evolution:** When a `learned-skills` skill fails, turns stale, or misses a critical edge case, run `evolve-skill` to patch, prune, validate, and git-commit locally. Never silently mutate curated plugins (`*-sops`, `chief-of-staff`); log proposals instead.
5. **Opt-In Community Sharing:** Never auto-push upstream silently. Share vetted new skills or fixes only when opted in (`contribute-skill`), always passing strict sanitization and PR CI gates.
