# Repository Agent Instructions (`VAMFI/skill-foundry`)

When working inside this repository:
- Keep all engine scripts (`plugin/scripts/*.py`) strictly Python 3 standard library only — zero third-party pip dependencies.
- Keep every `SKILL.md` in `plugin/skills/` and `registry/skills/` `<= 150` lines with valid YAML frontmatter, zero hardcoded user home paths, zero secrets, and zero prompt-injection patterns.
- Before committing changes, always run:
  ```bash
  python3 -m unittest discover -s tests -v
  for s in plugin/skills/* registry/skills/*; do [ -d "$s" ] && python3 plugin/scripts/validate_skill.py "$s" --strict-community; done
  python3 plugin/scripts/foundry.py build-index registry --check
  ```
- If you add or modify a skill under `registry/skills/`, regenerate `registry/index.json` via `python3 plugin/scripts/foundry.py build-index registry`.
