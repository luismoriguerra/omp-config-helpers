# Source from ~/.zshrc:  source "$HOME/.omp/presets/omp-presets.sh"
# Each preset is a read-only overlay (omp --config) on top of ~/.omp/agent/config.yml,
# so login, sessions and everything not listed in the overlay are shared with plain `omp`.
# Deprecated 2026-12-29 (owner direction: deprecate Cursor): batch 1 — omp-hybrid-fast, omp-hybrid-balanced,
# omp-hybrid-smart, omp-gemini and omp-anthropic; batch 2 — omp-fast, omp-balanced, omp-smart and omp-openai.
# Their files live in omp/deprecated-presets/ in the repo and ~/.omp/presets-deprecated/ on this machine;
# load one explicitly with omp --config <path> if ever needed.
_omp_preset() {
  local name="$1"; shift
  local cfg="$HOME/.omp/presets/$name.yml"
  # omp drops --config before commit. Append the preset after caller layers for this process only.
  if [ "${1-}" = commit ]; then
    PI_CONFIG_FILES="${PI_CONFIG_FILES:+$PI_CONFIG_FILES:}$cfg" command omp "$@"
  else
    command omp --config "$cfg" "$@"
  fi
}
omp-go()       { _omp_preset go "$@"; }
omp-go-fast()  { _omp_preset go-fast "$@"; }
omp-go-smart() { _omp_preset go-smart "$@"; }
omp-go-cheap() { _omp_preset go-cheap "$@"; }
omp-claude()   { _omp_preset claude "$@"; }
omp-claude-cheap() { _omp_preset claude-cheap "$@"; }
omp-claude-smart() { _omp_preset claude-smart "$@"; }
# generic form: ompp <go|go-fast|go-smart|go-cheap|claude|claude-cheap|claude-smart> [omp args...]
ompp()         { _omp_preset "$@"; }
