# Source from ~/.zshrc:  source "$HOME/.omp/presets/omp-presets.sh"
# Each preset is a read-only overlay (omp --config) on top of ~/.omp/agent/config.yml,
# so login, sessions and everything not listed in the overlay are shared with plain `omp`.
_omp_preset() {
  local name="$1"; shift
  local cfg="$HOME/.omp/presets/$name.yml"
  # omp drops launch flags such as --config in front of a non-launch subcommand (19.7.0: `omp --config fast.yml commit`
  # resolves the global commit role), so fast's `commit` gets its overlay through PI_CONFIG_FILES instead, for this
  # one process, appended after any layers the caller already set (the order --config would have had).
  if [ "$name" = fast ] && [ "${1-}" = commit ]; then
    PI_CONFIG_FILES="${PI_CONFIG_FILES:+$PI_CONFIG_FILES:}$cfg" command omp "$@"
  else
    command omp --config "$cfg" "$@"
  fi
}
omp-fast()     { _omp_preset fast "$@"; }
omp-smart()    { _omp_preset smart "$@"; }
omp-balanced() { _omp_preset balanced "$@"; }
omp-anthropic() { _omp_preset anthropic "$@"; }
omp-openai()   { _omp_preset openai "$@"; }
omp-gemini()   { _omp_preset gemini "$@"; }
omp-go()       { _omp_preset go "$@"; }
omp-go-fast()  { _omp_preset go-fast "$@"; }
omp-go-smart() { _omp_preset go-smart "$@"; }
# generic form: ompp <fast|smart|balanced|anthropic|openai|gemini|go|go-fast|go-smart|your-own> [omp args...]
ompp()         { _omp_preset "$@"; }
