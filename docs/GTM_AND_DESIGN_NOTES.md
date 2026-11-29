# GTM Positioning & Product Design Notes — Skill Foundry

## Part 1: Product Positioning (`gtm-positioning-brief`)

### April Dunford 5-Step Positioning Sequence

1. **Competitive Alternatives (Status Quo):**
   - Agents improvising multi-step domain tasks ("winging it") and hitting avoidable failures.
   - Installing bloated monolithic prompt packs (50–200 static skills loaded at once, degrading skill selection and wasting context budget).
   - Hand-authoring one-off markdown files inside a single repo that never propagate to future projects or other team harnesses.
2. **Unique Attributes (Verified Product Reality):**
   - **Lookup-before-research ladder:** Checks local skills → community `registry/index.json` → Marketplace → isolated `skill-architect` primary-source web research.
   - **Selective 1-skill pull (`foundry.py install`):** Pulls only the skill needed for the current job instead of flooding context with the full catalog.
   - **Friction-driven local evolution:** `PostToolUse` passive telemetry + `evolve-skill` refine skills inside a git-backed `learned-skills` plugin with instant `git revert`.
   - **Pre-write security & quality fence:** `PreToolUse` hook + `validate_skill.py --strict-community` blocks `>150`-line skills, hardcoded user paths, secrets, hidden Unicode, prompt injections, and `curl | sh`.
   - **Opt-in PR-gated community compounding:** Default-off sharing via sanitized PRs + GitHub Actions CI (`skill-ci.yml`), regenerating a deterministic `registry/index.json`.
   - **Cross-harness single-tag workflow (`/skill-foundry`):** Zero-dependency Python 3 stdlib CLI working across Antigravity, Claude Code, Codex CLI, Cursor, and Gemini CLI.
3. **Buyer & Developer Value ("So What?"):**
   - **Higher first-pass reliability on specialized 30-step jobs:** Agents follow primary-source verified procedures instead of guessing platform/API rules.
   - **Zero context-budget bloat:** Only active skills load (`<= 150` lines each), preserving reasoning quality.
   - **Zero lock-in & safe autonomy:** Every local skill edit is git-committed and reversible; upstream sharing is strictly opt-in and CI-gated.
4. **Best-Fit ICP vs. Non-ICP:**
   - **Best-Fit ICP:** Solo builders, AI engineers, and agent-harness power users running multi-step engineering, product, design, or ops workflows across Antigravity, Claude Code, Codex CLI, or Cursor who want compounding procedural memory without manual prompt maintenance.
   - **Not a Fit:** Users looking for a hosted SaaS agent runtime, teams expecting silent unreviewed auto-pushes to `main`, or one-line shell aliases that do not require reusable domain workflows.
5. **Market Category:**
   - **Open-source self-evolving skill engine and community registry for coding agents.**

---

## Part 2: Product Design Framing (`human-centered-product-design`)

1. **Users & Jobs to Be Done:**
   - *Returning / discovering developer:* Wants to understand in 5 seconds why Skill Foundry beats monolithic skill packs, install it for their exact harness (`Antigravity`, `Claude Code`, `Codex`, or via `INSTALL.md`), and invoke `/skill-foundry` immediately.
   - *Community browser / contributor:* Wants to search vetted skills in `registry/index.json`, copy a single-skill install command, and verify security/opt-in guarantees before enabling `opt_in_contribute`.
2. **Product Posture:** **Public / Transient OSS Landing + Interactive Registry Explorer.** Optimize for immediate clarity, high-contrast scannability, zero buzzwords, and fast copy-to-clipboard actions.
3. **Accessibility & Ergonomics (WCAG 2.2 AA):**
   - Dark-slate palette (`#0B101B` base, `#131B2E` surface, `#1B2640` elevated, `#F8FAFC` text, `#B6C2D9` secondary, `#94A3B8` muted, `#38BDF8` sky primary CTA with `#082F49` dark ink, `#F59E0B` amber accent) meeting `>= 4.5:1` text contrast and `>= 3:1` UI border contrast.
   - WAI-ARIA `tablist`/`tab`/`tabpanel` with arrow/Home/End keyboard navigation for harness instructions.
   - Labeled registry search input (`min-height: 44px`), tag filter pills (`aria-pressed`), `role="status"` live announcements for copy and filter counts, and a clean zero-results state with one-click `Clear filters`.
   - `320px` reflow (`overflow-x: clip`, `min-width: 0`, `overflow-wrap: anywhere`), `>= 2px` `:focus-visible`, `[hidden] { display: none !important; }`, and `@media (prefers-reduced-motion: reduce)`.
