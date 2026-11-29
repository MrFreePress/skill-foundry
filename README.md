# Skill Foundry (`VAMFI/skill-foundry`)

**Stop letting coding agents wing 30-step jobs—or drown in 200 static skills.**

Skill Foundry is an open-source, self-evolving skill engine and opt-in community registry ([vamfi.org/skill-foundry](https://vamfi.org/skill-foundry/)) for **Antigravity**, **Claude Code**, **Codex CLI**, **Cursor**, and **Gemini CLI**.

Instead of loading bloated prompt packs on every turn, tagging `/skill-foundry` runs a tight closed loop:

1. **Search Before Researching:** Checks your local skills and the community `registry/index.json` catalog first.
2. **Pull Only What You Need:** `foundry.py install <skill>` fetches *just that one vetted skill* into your git-backed `learned-skills` library—zero context-budget bloat.
3. **Research & Distill Missing Know-How:** When no skill exists for a specialized step, an isolated `skill-architect` subagent (or inline workflow in non-Antigravity harnesses) researches primary docs, distills a `<= 150`-line `SKILL.md` with cited `references/sources.md`, validates safety, and commits it to git.
4. **Evolve From Real Friction:** Passive `PostToolUse` telemetry records skill loads and subsequent tool errors; `evolve-skill` patches stale commands and prunes bloat locally with instant `git revert`.
5. **Opt-In Community Compounding:** Sharing is **strictly off by default**. When opted in, `contribute-skill` strips local paths and secrets, validates with `--strict-community`, and opens a Pull Request to `VAMFI/skill-foundry` gated by GitHub Actions CI.

## Architecture

```text
  Multi-Step Task (/skill-foundry)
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

## Quick Start (30 Seconds)

```bash
git clone https://github.com/VAMFI/skill-foundry.git
cd skill-foundry
./install.sh --harness all
```

Or paste [`INSTALL.md`](./INSTALL.md) directly into any coding agent and tell it: *"Install Skill Foundry for my harness."*

### Works Across Agent Harnesses

| Harness | What `./install.sh` Installs | Always-On Activation File | Single-Tag Usage |
| :--- | :--- | :--- | :--- |
| **Antigravity** | Full engine plugin (`~/.gemini/config/plugins/skill-foundry`) + git-backed `learned-skills` | Built-in (`rules/AGENTS.md` + `PreToolUse`/`PostToolUse` hooks) | `/skill-foundry` or `/acquire-skill` |
| **Claude Code** | `~/.claude/skills/skill-foundry` + shared `learned-skills` | Drop in [`harness/CLAUDE.md`](./harness/CLAUDE.md) (or `--append-instructions`) | `/skill-foundry` |
| **Codex CLI** | `~/.codex/skills/skill-foundry` + shared `learned-skills` | Drop in [`harness/AGENTS.md`](./harness/AGENTS.md) (or `--append-instructions`) | `/skill-foundry` or `$skill-foundry` |
| **Cursor / Gemini CLI** | Point to [`INSTALL.md`](./INSTALL.md) | Copy [`harness/AGENTS.md`](./harness/AGENTS.md) into repo `AGENTS.md` | *"Use skill-foundry for this job"* |

### Opt-In to Community Growth (Optional)

Community PR sharing and registry auto-sync are **off by default**. Enable either anytime:

```bash
python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py config --opt-in-contribute true --opt-in-auto-sync true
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
- **Pre-write validation hook:** In Antigravity, every write or edit targeting `learned-skills/skills/` or `registry/skills/` across `write_file`, `edit_file`, `write_to_file`, `replace_file_content`, and `multi_replace_file_content` is checked for valid YAML frontmatter, `<= 150`-line budget, zero hardcoded home paths, zero secrets, zero hidden Unicode, and zero prompt-injection or `curl | sh` patterns.
- **Zero-dependency Python 3 stdlib:** All engine scripts and hooks use only the Python standard library.

## Project Links

- **Website & Live Registry Explorer:** https://vamfi.org/skill-foundry/
- **Contributing Guide:** [CONTRIBUTING.md](./CONTRIBUTING.md)
- **Security & Threat Model:** [SECURITY.md](./SECURITY.md)
- **Positioning & Design Notes:** [docs/GTM_AND_DESIGN_NOTES.md](./docs/GTM_AND_DESIGN_NOTES.md)

## License

MIT — Copyright (c) 2026 VAMFI. See [LICENSE](./LICENSE).
