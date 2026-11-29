# Skill Foundry (`VAMFI/skill-foundry`)

**Research-first, self-evolving skill engine and opt-in community registry for Antigravity.**

Complex 30-step jobs often stall or produce mediocre results when an agent lacks domain-specific know-how for a specialized step. **Skill Foundry** turns that workflow into a closed-loop system:

1. **Lookup Before Wing-It:** Before improvising a specialized domain workflow, the agent checks installed local skills and the community `registry/index.json` catalog.
2. **Selective On-Demand Pull:** If the community already distilled and vetted that skill, `foundry.py install <name>` pulls *only that skill* (zero context-budget bloat from loading hundreds of unrelated skills).
3. **Isolated Research & Distillation:** If no skill exists yet, an isolated `skill-architect` subagent runs time-boxed primary-source web research, distills a concise `SKILL.md` (`<= 150` lines) with cited `references/sources.md`, validates safety and schema, and git-commits it into your local `learned-skills` plugin.
4. **Friction-Driven Self-Evolution:** Passive `PostToolUse` telemetry records skill loads and subsequent tool failures. When a `learned-skills` workflow misfires or turns stale, `evolve-skill` surgically patches and prunes it locally with full git history.
5. **Opt-In Community Compounding:** Sharing is **strictly opt-in**. When enabled, `contribute-skill` runs strict PII/secret/prompt-injection checks and opens a clean Pull Request to `VAMFI/skill-foundry`, where GitHub Actions CI gates every submission before updating `registry/index.json`.

## Architecture

```text
  Multi-Step Task
         │
         ▼
  ┌──────────────────────────┐    hit     ┌─────────────────────────────┐
  │ Reuse -> Registry Search ├───────────>│ Selective Pull (1 skill)    │
  └────────────┬─────────────┘            └──────────────┬──────────────┘
               │ miss                                    │
               ▼                                         ▼
  ┌──────────────────────────┐            ┌─────────────────────────────┐
  │ skill-architect Subagent │───────────>│ ~/.gemini/config/plugins/   │
  │ (Web Research + Distill) │            │ learned-skills/ (git repo)  │
  └──────────────────────────┘            └──────────────┬──────────────┘
                                                         │
        PreToolUse validator + PostToolUse telemetry ────┤
                                                         ▼
                                          ┌─────────────────────────────┐
                                          │ evolve-skill (local fix)    │
                                          └──────────────┬──────────────┘
                                                         │ opt-in PR + CI
                                                         ▼
                                          ┌─────────────────────────────┐
                                          │ VAMFI/skill-foundry/        │
                                          │ registry/skills + index.json│
                                          └─────────────────────────────┘
```

## Quick Start

```bash
git clone https://github.com/VAMFI/skill-foundry.git
cd skill-foundry
./install.sh
```

This installs two companion Antigravity plugins:
- `~/.gemini/config/plugins/skill-foundry` — the engine (lean rule, 4 meta-skills, `skill-architect` subagent, `PreToolUse` validator, `PostToolUse` telemetry, and `foundry.py` CLI).
- `~/.gemini/config/plugins/learned-skills` — your personal, git-backed library of acquired and evolved skills (one-click toggle in Antigravity Customizations, instant `git revert` on any edit).

### Opt-In to Community Sharing (Optional)

Community sharing and auto-sync are **off by default**. Enable either anytime:

```bash
python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py config --opt-in-contribute true
python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py config --opt-in-auto-sync true
```

## CLI Quick Reference

```bash
FOUNDRY="python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py"

$FOUNDRY search "app icon"                  # Search local skills + community registry
$FOUNDRY install brand-app-icon-design      # Pull one vetted skill into learned-skills
$FOUNDRY validate path/to/skill --strict-community
$FOUNDRY commit my-skill --kind fix --summary "Fix iOS RGB export gate"
$FOUNDRY telemetry-report --days 30         # Review load counts & post-load error friction
$FOUNDRY sync [--apply]                     # Check/apply upstream updates for subscribed skills
$FOUNDRY contribute my-skill --dry-run      # Preview sanitized PR before opening on GitHub
```

## Security & Context-Budget Guardrails

- **Zero silent upstream pushes:** Contributions require explicit opt-in (`opt_in_contribute: true` or `--confirm`) and always go through Pull Requests + GitHub Actions CI (`skill-ci.yml`).
- **Pre-write validation hook:** Every write or edit targeting `learned-skills/skills/` or `registry/skills/` is screened for valid YAML frontmatter, `<= 150`-line progressive disclosure cap, zero hardcoded personal paths, zero secrets, zero hidden Unicode, and zero prompt-injection or `curl | sh` patterns.
- **Zero-dependency Python 3 stdlib:** All engine scripts and hooks use only the Python standard library.

See [SECURITY.md](./SECURITY.md) and [CONTRIBUTING.md](./CONTRIBUTING.md) for full details.

## License

MIT — Copyright (c) 2026 VAMFI. See [LICENSE](./LICENSE).
