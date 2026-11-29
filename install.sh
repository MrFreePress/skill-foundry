#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGINS_ROOT="${HOME}/.gemini/config/plugins"
ENGINE_DIR="${PLUGINS_ROOT}/skill-foundry"
LEARNED_DIR="${PLUGINS_ROOT}/learned-skills"

OPT_IN_CONTRIBUTE=""
OPT_IN_AUTO_SYNC=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --opt-in-contribute)
      OPT_IN_CONTRIBUTE="true"
      shift
      ;;
    --opt-in-auto-sync)
      OPT_IN_AUTO_SYNC="true"
      shift
      ;;
    -h|--help)
      cat <<'EOF'
Usage: ./install.sh [--opt-in-contribute] [--opt-in-auto-sync]

Installs the Skill Foundry engine plugin into ~/.gemini/config/plugins/skill-foundry
and scaffolds a git-backed ~/.gemini/config/plugins/learned-skills plugin library.

Options:
  --opt-in-contribute   Enable opt-in PR contribution prompts/flows (default: false)
  --opt-in-auto-sync    Enable opt-in community skill update sync (default: false)
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

mkdir -p "${PLUGINS_ROOT}"

# Install or update skill-foundry engine plugin
rm -rf "${ENGINE_DIR}"
mkdir -p "${ENGINE_DIR}"
cp -R "${SCRIPT_DIR}/plugin/." "${ENGINE_DIR}/"
chmod +x "${ENGINE_DIR}/scripts/"*.py

# Scaffold git-backed learned-skills companion plugin (never clobbers existing learned skills)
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
  cp "${ENGINE_DIR}/assets/logo.svg" "${LEARNED_DIR}/assets/logo.svg"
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

CONFIG_ARGS=("--show")
if [[ -n "${OPT_IN_CONTRIBUTE}" ]]; then
  CONFIG_ARGS+=("--opt-in-contribute" "true")
fi
if [[ -n "${OPT_IN_AUTO_SYNC}" ]]; then
  CONFIG_ARGS+=("--opt-in-auto-sync" "true")
fi
python3 "${ENGINE_DIR}/scripts/foundry.py" config "${CONFIG_ARGS[@]}" >/dev/null

# Seed local registry cache so offline search works immediately
DATA_DIR="${HOME}/.gemini/antigravity/plugin_data/skill-foundry"
if [[ -f "${SCRIPT_DIR}/registry/index.json" ]]; then
  mkdir -p "${DATA_DIR}/registry-cache"
  cp "${SCRIPT_DIR}/registry/index.json" "${DATA_DIR}/registry-cache/index.json"
fi

echo "Installed Skill Foundry engine -> ${ENGINE_DIR}"
echo "Initialized Learned Skills library -> ${LEARNED_DIR}"
echo ""
echo "Next steps:"
echo "  1. Open Customizations in Antigravity to verify skill-foundry and learned-skills are enabled."
echo "  2. Optional: Opt in to community sharing anytime with:"
echo "     python3 ~/.gemini/config/plugins/skill-foundry/scripts/foundry.py config --opt-in-contribute true"
