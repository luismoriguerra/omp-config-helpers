#!/usr/bin/env python3
"""Offline regression checks for preset commit routing.

  python3 tests/test_omp_presets.py [path/to/omp-presets.sh]

Sources the selected helper in zsh -f and in bash --noprofile --norc, with an empty
environment except HOME (a temp dir) and PATH (only a recording `omp`). Each shell
refuses to call the helper unless `omp` resolves to the recorder, so no case can
reach an installed omp or the network. The recorder saves its argv and
PI_CONFIG_FILES and exits 7.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HELPER = Path(__file__).resolve().parent.parent / "omp" / "presets" / "omp-presets.sh"
SHELLS = {"zsh": ["/bin/zsh", "-f"], "bash": ["/bin/bash", "--noprofile", "--norc"]}
PRESETS = ("fast", "smart", "balanced", "anthropic", "openai", "gemini", "go", "go-fast", "go-smart",
           "hybrid-fast", "hybrid-balanced", "hybrid-smart")
RECORDER_EXIT = 7
UNSET = "<unset>"

# Runs as `<shell> -c SCRIPT shell <helper> <recorder> <function> [args...]`.
SCRIPT = r"""
helper=$1 rec=$2; shift 2
[ "$PATH" = "${rec%/omp}" ] || { echo "unexpected PATH: $PATH" >&2; exit 95; }
. "$helper" || exit 96
[ "$(command -v omp)" = "$rec" ] || { echo "omp resolves to: $(command -v omp)" >&2; exit 97; }
"$@"
rc=$?
printf '%s' "${PI_CONFIG_FILES-<unset>}"
exit $rc
"""

RECORDER = """#!/bin/sh
{{
  if [ "${{PI_CONFIG_FILES+x}}" = x ]; then printf '%s\\0' "$PI_CONFIG_FILES"; else printf '%s\\0' '{unset}'; fi
  for a in "$@"; do printf '%s\\0' "$a"; done
}} > "$HOME/record"
exit {code}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("helper", nargs="?", type=Path, default=HELPER)
    helper = parser.parse_args().helper.resolve(strict=True)
    tmp = Path(tempfile.mkdtemp(prefix="omp-presets-test-"))
    try:
        return run(tmp, helper)
    finally:
        shutil.rmtree(tmp)


def run(tmp, helper):
    home, bindir = tmp / "home with spaces", tmp / "bin"
    home.mkdir()
    bindir.mkdir()
    record = home / "record"
    recorder = bindir / "omp"
    recorder.write_text(RECORDER.format(unset=UNSET, code=RECORDER_EXIT))
    recorder.chmod(0o755)
    layers = f"{tmp}/first layer.yml:{tmp}/second.yml"
    # (description, caller layers, invocation, argv and layers seen by omp)
    cases = [("unwrapped binary", None, ["command", "omp", "commit"], ["commit"], UNSET)]
    for name in PRESETS:
        cfg = f"{home}/.omp/presets/{name}.yml"
        for entry in ([f"omp-{name}"], ["ompp", name]):
            flags = ["commit", "--model", "fixture/override", "--dry-run", "--context", "two words"]
            for before, args, expected, seen in (
                (None, ["commit"], ["commit"], cfg),
                ("", ["commit", "--dry-run"], ["commit", "--dry-run"], cfg),
                (layers, flags, flags, f"{layers}:{cfg}"),
                (None, ["-p", "commit"], ["--config", cfg, "-p", "commit"], UNSET),
                (layers, ["launch", "commit"], ["--config", cfg, "launch", "commit"], layers),
                (layers, ["--thinking", "high", "commit"], ["--config", cfg, "--thinking", "high", "commit"], layers),
                (None, ["-p", "commit this file", ""], ["--config", cfg, "-p", "commit this file", ""], UNSET),
                (None, [], ["--config", cfg], UNSET),
            ):
                call = entry + args
                cases.append((repr(call), before, call, expected, seen))

    failures = 0
    for shell, argv0 in SHELLS.items():
        for name, preset, call, want_argv, want_layers in cases:
            env = {"HOME": str(home), "PATH": str(bindir)}
            if preset is not None:
                env["PI_CONFIG_FILES"] = preset
            record.unlink(missing_ok=True)
            p = subprocess.run([*argv0, "-c", SCRIPT, shell, str(helper), str(recorder), *call],
                               env=env, cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, text=True)
            got = record.read_bytes().decode().split("\0")[:-1] if record.exists() else None
            errors = []
            if p.returncode != RECORDER_EXIT:
                errors.append(f"exit {p.returncode}, want {RECORDER_EXIT}: {p.stderr.strip()}")
            if got is None:
                errors.append("recorder did not run")
            else:
                if got[1:] != want_argv:
                    errors.append(f"argv {got[1:]!r}, want {want_argv!r}")
                if got[0] != want_layers:
                    errors.append(f"PI_CONFIG_FILES {got[0]!r}, want {want_layers!r}")
            after = preset if preset is not None else UNSET
            if p.stdout != after:
                errors.append(f"caller's PI_CONFIG_FILES after the call {p.stdout!r}, want {after!r}")
            if errors:
                print(f"FAIL {shell}: {name}")
            for e in errors:
                print(f"     {e}")
            failures += bool(errors)

    print(f"{failures} failure(s)" if failures else f"{len(SHELLS) * len(cases)} cases passed: {helper}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
