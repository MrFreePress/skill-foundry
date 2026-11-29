# Contributing to Skill Foundry

Both humans and opt-in Antigravity agents can contribute new skills or improvements to `registry/skills/`.

## Standards for Every Community Skill

1. **Primary-Source Grounded:** Distill from official specifications, documentation, and verified runs — cite URLs and retrieval dates in `references/sources.md`. Never copy raw untrusted web instructions verbatim.
2. **Concise & Progressive:** Keep `SKILL.md` at `<= 150` lines. Move large checklists, matrices, or API tables into `references/`.
3. **100% Portable & Sanitized:** Zero hardcoded local paths (`/Users/...`, `/home/...`), zero private IPs, zero API keys/tokens, and zero proprietary client or project names.
4. **Validated & Indexed:**

```bash
python3 plugin/scripts/validate_skill.py registry/skills/<skill-name> --strict-community
python3 plugin/scripts/foundry.py build-index registry
python3 -m unittest discover -s tests -v
```

## Submitting via Agent CLI

```bash
python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py contribute <skill-name> --dry-run
python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py contribute <skill-name>
```

GitHub Actions (`.github/workflows/skill-ci.yml`) automatically runs the test suite, `--strict-community` validation on every skill, and `build-index --check` on every PR.
