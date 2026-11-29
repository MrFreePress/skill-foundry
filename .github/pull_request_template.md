## Skill Submission / Update

- **Skill name:** `<kebab-case-name>`
- **Type:** [ ] New skill  [ ] Improvement to existing skill
- **Observed evidence / motivation:** (Describe the multi-step job or failure that motivated this skill/fix)

## Primary Sources Consulted

- [ ] Official documentation / spec URL(s) cited in `references/sources.md`:

## Automated Safety & Quality Checklist

- [ ] `python3 plugin/scripts/validate_skill.py registry/skills/<name> --strict-community` passes (`<= 150` lines)
- [ ] `python3 plugin/scripts/foundry.py build-index registry` updated `registry/index.json`
- [ ] Zero hardcoded user paths, secrets, private IPs, or proprietary/client details
- [ ] Zero prompt-injection patterns or untrusted raw copy-pasted instructions
