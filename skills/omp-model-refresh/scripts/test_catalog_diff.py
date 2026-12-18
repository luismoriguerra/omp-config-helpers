#!/usr/bin/env python3
"""Offline regression checks for catalog_diff.py's snapshot writes, with a fake omp catalog.

  python3 ~/.claude/skills/omp-model-refresh/scripts/test_catalog_diff.py

Each case points the script at a throwaway snapshot and replaces its `omp` call with a fixed catalog,
so nothing reaches the installed omp, the network or the real snapshot.
"""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("catalog_diff", HERE / "catalog_diff.py")
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)

COPILOT = {"provider": "github-copilot", "selector": "github-copilot/claude-sonnet-5.5", "contextWindow": 1}
CURSOR = {"provider": "cursor", "selector": "cursor/claude-sonnet-5-5", "contextWindow": 1}
ANTHROPIC = {"provider": "anthropic", "selector": "anthropic/claude-sonnet-5-5", "contextWindow": 1}
GO = {"provider": "opencode-go", "selector": "opencode-go/hy4-flash", "contextWindow": 1}
BOTH = {"github-copilot/claude-sonnet-5.5": {}, "cursor/claude-sonnet-5-5": {}}

CASES = [
    # (name, snapshot models or None, catalog, argv, expect snapshot written, expect refusal)
    ("missing snapshot, Cursor only available", None, [CURSOR], [], False, False),
    ("missing snapshot, Go-only read", None, [COPILOT, CURSOR, GO], ["--allowed", "opencode-go"], False, False),
    ("missing snapshot, both baseline providers", None, [COPILOT, CURSOR], [], True, False),
    ("save with Cursor only available", BOTH, [CURSOR], ["--save"], False, True),
    ("save of an Anthropic-only read", BOTH, [COPILOT, CURSOR, ANTHROPIC], ["--allowed", "anthropic", "--save"], False, True),
    ("diff without save, Cursor only available", BOTH, [CURSOR], [], False, False),
    ("save with both available", BOTH, [COPILOT, CURSOR], ["--save"], True, False),
]


def run(snapshot, catalog, argv):
    def fake_omp(*args):
        return "omp/test" if args == ("--version",) else json.dumps({"models": catalog})

    cd.omp, cd.SNAPSHOT, cd.CONFIG_FILES = fake_omp, snapshot, []
    sys.argv = ["catalog_diff.py", *argv]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            return cd.main(), out.getvalue()
        except SystemExit as e:
            return e.code, out.getvalue()


def main():
    failures = 0
    for name, old, catalog, argv, want_write, want_refuse in CASES:
        snapshot = Path(tempfile.mkdtemp(prefix="catalog-diff-test-")) / "catalog-snapshot.json"
        before = None
        if old is not None:
            before = json.dumps({"taken": "fixture", "models": old})
            snapshot.write_text(before)
        code, _ = run(snapshot, catalog, argv)
        after = snapshot.read_text() if snapshot.exists() else None
        written = after is not None and after != before
        refused = isinstance(code, str) and code.startswith("refusing --save")
        ok = written == want_write and refused == want_refuse
        if written:
            kept = cd.providers(json.loads(after)["models"])
            ok = ok and kept >= cd.BASELINE_PROVIDERS
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: written={written} (want {want_write}), refused={refused} (want {want_refuse})")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
