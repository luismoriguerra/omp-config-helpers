#!/usr/bin/env python3
"""Offline regression checks for the fast `commit` rule in omp/presets/omp-presets.sh.

  python3 tests/test_omp_presets.py

Sources the repo's helper in zsh -f and in bash --noprofile --norc, with an empty
environment except HOME (a temp dir) and PATH (only a recording `omp`). Each shell
refuses to call the helper unless `omp` resolves to the recorder, so no case can
reach an installed omp or the network. The recorder saves its argv and
PI_CONFIG_FILES and exits 7.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HELPER = Path(__file__).resolve().parent.parent / "omp" / "presets" / "omp-presets.sh"
SHELLS = {"zsh": ["/bin/zsh", "-f"], "bash": ["/bin/bash", "--noprofile", "--norc"]}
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
}} > '{record}'
exit {code}
"""


def main():
    tmp = Path(tempfile.mkdtemp(prefix="omp-presets-test-"))
    try:
        return run(tmp)
    finally:
        shutil.rmtree(tmp)


def run(tmp):
    home, bindir = tmp / "home", tmp / "bin"
    home.mkdir()
    bindir.mkdir()
    record = tmp / "record"
    recorder = bindir / "omp"
    recorder.write_text(RECORDER.format(unset=UNSET, record=record, code=RECORDER_EXIT))
    recorder.chmod(0o755)
    cfg = f"{home}/.omp/presets/fast.yml"
    base = f"{tmp}/base.yml"

    # (name, pre-set PI_CONFIG_FILES or None, call, expected argv, expected PI_CONFIG_FILES seen by omp)
    cases = [
        ("omp-fast commit: overlay via PI_CONFIG_FILES only",
         None, ["omp-fast", "commit", "--dry-run"], ["commit", "--dry-run"], cfg),
        ("ompp fast commit: overlay via PI_CONFIG_FILES only",
         None, ["ompp", "fast", "commit", "--dry-run"], ["commit", "--dry-run"], cfg),
        ("commit: caller's layers first, fast.yml last",
         base, ["omp-fast", "commit", "--dry-run", "--no-changelog"], ["commit", "--dry-run", "--no-changelog"],
         f"{base}:{cfg}"),
        ("ompp fast commit: caller's layers first, fast.yml last",
         base, ["ompp", "fast", "commit", "--dry-run"], ["commit", "--dry-run"], f"{base}:{cfg}"),
        ("-p 'commit' is a prompt: --config path",
         None, ["omp-fast", "-p", "commit"], ["--config", cfg, "-p", "commit"], UNSET),
        ("launch commit: --config path, launch kept first after it",
         None, ["omp-fast", "launch", "commit"], ["--config", cfg, "launch", "commit"], UNSET),
        ("prompt with spaces and an empty argument keep their boundaries",
         None, ["omp-fast", "-p", "commit this file", ""], ["--config", cfg, "-p", "commit this file", ""], UNSET),
        ("leading flag: no search for a later commit",
         None, ["omp-fast", "--thinking", "high", "commit", "--dry-run"],
         ["--config", cfg, "--thinking", "high", "commit", "--dry-run"], UNSET),
        ("ompp fast with a leading flag: no search for a later commit",
         base, ["ompp", "fast", "--thinking", "high", "commit"], ["--config", cfg, "--thinking", "high", "commit"],
         base),
        ("other presets keep --config for commit",
         None, ["omp-smart", "commit", "--dry-run"],
         ["--config", f"{home}/.omp/presets/smart.yml", "commit", "--dry-run"], UNSET),
    ]

    failures = 0
    for shell, argv0 in SHELLS.items():
        for name, preset, call, want_argv, want_layers in cases:
            env = {"HOME": str(home), "PATH": str(bindir)}
            if preset is not None:
                env["PI_CONFIG_FILES"] = preset
            record.unlink(missing_ok=True)
            p = subprocess.run([*argv0, "-c", SCRIPT, shell, str(HELPER), str(recorder), *call],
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
            print(f"{'ok  ' if not errors else 'FAIL'} {shell}: {name}")
            for e in errors:
                print(f"     {e}")
            failures += bool(errors)

    print(f"{failures} failure(s)" if failures else "all passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
