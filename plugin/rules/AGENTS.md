# Skill Foundry Protocol

1. **Lookup Before Wing-It:** Before starting a multi-step specialized job, map high-leverage steps to installed skills. If a critical domain skill is missing, activate `acquire-skill` (check local skills -> community registry -> Marketplace -> delegate research to `skill-architect`).
2. **Strict Creation Bar:** Only forge a new skill when the capability is (a) specialized and non-trivial, (b) reusable across projects, and (c) absent from installed skills and the community registry.
3. **Evolve From Real Friction:** When an active skill in `learned-skills` gives stale commands, misses critical edge cases, or causes repeated failures, run `evolve-skill` to surgically patch, validate, and git-commit it. Never silently mutate curated plugins (`*-sops`, `chief-of-staff`); log proposals instead.
4. **Opt-In Community Sharing:** Never auto-push upstream silently. Share vetted new skills or improvements only when opted in (`contribute-skill`), always passing strict sanitization and PR CI gates.
