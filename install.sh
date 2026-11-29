#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGINS_ROOT="${HOME}/.gemini/config/plugins"
ENGINE_DIR="${PLUGINS_ROOT}/skill-foundry"
LEARNED_DIR="${PLUGINS_ROOT}/learned-skills"

HARNESS="antigravity"
OPT_IN_CONTRIBUTE=""
OPT_IN_AUTO_SYNC=""
APPEND_INSTRUCTIONS="false"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --harness)
      if [[ $# -lt 2 ]]; then
        echo "--harness requires one of: antigravity, claude, codex, all" >&2
        exit 1
      fi
      HARNESS="$2"
      shift 2
      ;;
    --opt-in-contribute)
      OPT_IN_CONTRIBUTE="true"
      shift
      ;;
    --opt-in-auto-sync)
      OPT_IN_AUTO_SYNC="true"
      shift
      ;;
    --append-instructions)
      APPEND_INSTRUCTIONS="true"
      shift
      ;;
    -h|--help)
      cat <<'EOF'
Usage: ./install.sh [--harness antigravity|claude|codex|all] [--opt-in-contribute] [--opt-in-auto-sync] [--append-instructions]

Installs Skill Foundry and scaffolds a shared git-backed learned-skills library.

Options:
  --harness <target>     Target harness: antigravity (default), claude, codex, or all
  --opt-in-contribute    Enable opt-in community PR submissions (default: false)
  --opt-in-auto-sync     Enable opt-in updates for subscribed skills (default: false)
  --append-instructions  Idempotently append Skill Foundry block to ~/.claude/CLAUDE.md or ~/.codex/AGENTS.md
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

case "${HARNESS}" in
  antigravity|claude|codex|all) ;;
  *)
    echo "Invalid --harness '${HARNESS}'. Expected: antigravity, claude, codex, or all." >&2
    exit 1
    ;;
esac

ensure_learned_skills() {
  mkdir -p "${LEARNED_DIR}/skills" "${LEARNED_DIR}/assets"
  if [[ ! -f "${LEARNED_DIR}/plugin.json" ]]; then
    cat > "${LEARNED_DIR}/plugin.json" <<'EOF'
{
  "name": "learned-skills",
  "displayName": "Learned Skills",
  "version": "1.0.0",
  "description": "Git-backed personal library of skills acquired and evolved by Skill Foundry.",
  "logo": "assets/logo.svg",
  "suggestedPrompts": [
    "Audit my learned skills telemetry and flag high-friction workflows",
    "Sync subscribed skills with the VAMFI/skill-foundry community registry",
    "Prepare a vetted learned skill for upstream community contribution"
  ]
}
EOF
  fi
  if [[ ! -f "${LEARNED_DIR}/assets/logo.svg" ]]; then
    cp "${SCRIPT_DIR}/plugin/assets/logo.svg" "${LEARNED_DIR}/assets/logo.svg"
  fi
  if [[ ! -f "${LEARNED_DIR}/.gitignore" ]]; then
    cat > "${LEARNED_DIR}/.gitignore" <<'EOF'
__pycache__/
*.pyc
.DS_Store
EOF
  fi
  touch "${LEARNED_DIR}/skills/.gitkeep"
  if [[ ! -d "${LEARNED_DIR}/.git" ]]; then
    git -C "${LEARNED_DIR}" init -b main >/dev/null 2>&1 || git -C "${LEARNED_DIR}" init >/dev/null 2>&1
    git -C "${LEARNED_DIR}" add plugin.json assets/logo.svg .gitignore skills/.gitkeep
    if ! git -C "${LEARNED_DIR}" config user.name >/dev/null 2>&1; then
      git -C "${LEARNED_DIR}" config user.name "Skill Foundry"
      git -C "${LEARNED_DIR}" config user.email "skill-foundry@local"
    fi
    git -C "${LEARNED_DIR}" commit -m "chore: initialize learned-skills library" >/dev/null 2>&1 || true
  fi
}

append_marked_block() {
  local target_file="$1"
  local source_file="$2"
  mkdir -p "$(dirname "${target_file}")"
  touch "${target_file}"
  if grep -q "<!-- skill-foundry:start -->" "${target_file}" 2>/dev/null; then
    echo "Skill Foundry block already present in ${target_file}"
    return 0
  fi
  printf "\n" >> "${target_file}"
  cat "${source_file}" >> "${target_file}"
  echo "Appended Skill Foundry instructions -> ${target_file}"
}

install_skill_pack() {
  local dest_skill_dir="$1"
  rm -rf "${dest_skill_dir}"
  mkdir -p "${dest_skill_dir}/scripts"
  cp "${SCRIPT_DIR}/plugin/skills/skill-foundry/SKILL.md" "${dest_skill_dir}/SKILL.md"
  cp -R "${SCRIPT_DIR}/plugin/scripts/." "${dest_skill_dir}/scripts/"
  rm -rf "${dest_skill_dir}/scripts/__pycache__"
  chmod +x "${dest_skill_dir}/scripts/"*.py
}

ensure_learned_skills
FOUNDRY_CLI=""

if [[ "${HARNESS}" == "antigravity" || "${HARNESS}" == "all" ]]; then
  mkdir -p "${PLUGINS_ROOT}"
  rm -rf "${ENGINE_DIR}"
  mkdir -p "${ENGINE_DIR}"
  cp -R "${SCRIPT_DIR}/plugin/." "${ENGINE_DIR}/"
  rm -rf "${ENGINE_DIR}/scripts/__pycache__"
  chmod +x "${ENGINE_DIR}/scripts/"*.py
  FOUNDRY_CLI="${ENGINE_DIR}/scripts/foundry.py"
  echo "Installed Antigravity engine plugin -> ${ENGINE_DIR}"
fi

if [[ "${HARNESS}" == "claude" ]] || [[ "${HARNESS}" == "all" && -d "${HOME}/.claude" ]]; then
  CLAUDE_SKILL_DIR="${HOME}/.claude/skills/skill-foundry"
  install_skill_pack "${CLAUDE_SKILL_DIR}"
  FOUNDRY_CLI="${FOUNDRY_CLI:-${CLAUDE_SKILL_DIR}/scripts/foundry.py}"
  echo "Installed Claude Code skill -> ${CLAUDE_SKILL_DIR}"
  if [[ "${APPEND_INSTRUCTIONS}" == "true" ]]; then
    append_marked_block "${HOME}/.claude/CLAUDE.md" "${SCRIPT_DIR}/harness/CLAUDE.md"
  else
    echo "Tip: add harness/CLAUDE.md to ~/.claude/CLAUDE.md (or re-run with --append-instructions)."
  fi
fi

if [[ "${HARNESS}" == "codex" ]] || [[ "${HARNESS}" == "all" && -d "${HOME}/.codex" ]]; then
  CODEX_SKILL_DIR="${HOME}/.codex/skills/skill-foundry"
  install_skill_pack "${CODEX_SKILL_DIR}"
  FOUNDRY_CLI="${FOUNDRY_CLI:-${CODEX_SKILL_DIR}/scripts/foundry.py}"
  echo "Installed Codex CLI skill -> ${CODEX_SKILL_DIR}"
  if [[ "${APPEND_INSTRUCTIONS}" == "true" ]]; then
    append_marked_block "${HOME}/.codex/AGENTS.md" "${SCRIPT_DIR}/harness/AGENTS.md"
  else
    echo "Tip: add harness/AGENTS.md to ~/.codex/AGENTS.md (or re-run with --append-instructions)."
  fi
fi

CONFIG_ARGS=("--show")
if [[ -n "${OPT_IN_CONTRIBUTE}" ]]; then
  CONFIG_ARGS+=("--opt-in-contribute" "true")
fi
if [[ -n "${OPT_IN_AUTO_SYNC}" ]]; then
  CONFIG_ARGS+=("--opt-in-auto-sync" "true")
fi
python3 "${FOUNDRY_CLI}" config "${CONFIG_ARGS[@]}" >/dev/null

DATA_DIR="${HOME}/.gemini/antigravity/plugin_data/skill-foundry"
if [[ -f "${SCRIPT_DIR}/registry/index.json" ]]; then
  mkdir -p "${DATA_DIR}/registry-cache"
  cp "${SCRIPT_DIR}/registry/index.json" "${DATA_DIR}/registry-cache/index.json"
fi

echo "Initialized Learned Skills library -> ${LEARNED_DIR}"
echo ""
echo "Next steps:"
echo "  1. Tag /skill-foundry in any thread before a specialized multi-step job."
echo "  2. Optional opt-in community PR sharing:"
echo "     python3 ${FOUNDRY_CLI} config --opt-in-contribute true --opt-in-auto-sync true"
