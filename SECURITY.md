# Security Policy & Threat Model

Agent skills (`SKILL.md`) act as operational instructions for agents with shell and file tools. Skill Foundry enforces defense-in-depth across local distillation, community sharing, and upstream consumption.

## Threat Model & Mitigations

| Risk | Mitigation |
| :--- | :--- |
| **Prompt injection from scraped web pages** | `skill-architect` synthesizes in its own words from primary sources; `validate_skill.py` and the `PreToolUse` hook block invisible/bidi Unicode (`\u200b`–`\u200f`, `\u202a`–`\u202e`), override phrases, and dangerous `curl \| sh` / credential-lookup commands. |
| **Accidental PII, path, or secret leakage** | `opt_in_contribute` defaults to `false`. `validate_skill.py --strict-community` rejects hardcoded OS user paths, API key/token prefixes (`ghp_`, `gho_`, `sk-`, `AIza`, `AKIA`, private key blocks), and private LAN IPs before any PR is created. |
| **Supply-chain compromise on `main`** | No client pushes directly to `main`. All community updates go through PRs validated by `.github/workflows/skill-ci.yml` and maintainer review. `foundry.py install` stages and re-validates every pulled skill before placing it into `learned-skills`. |
| **Symlink / path-traversal attacks** | `validate_skill.py` and `foundry.py` disallow symlinks and verify resolved paths stay strictly within the skill directory. |
| **Context-budget collapse** | Skills are selectively installed one at a time rather than syncing the entire community catalog into active context, and `SKILL.md` is capped at 150 lines. |

## Reporting a Vulnerability

Please report suspected security issues or poisoned registry submissions by opening a private security advisory on GitHub or contacting VAMFI maintainers directly rather than posting live exploit payloads publicly.
