#!/usr/bin/env python3
"""Regression checks for audit.py's smol/prewalk, advisor-fallback, fallback-only provider and hybrid-scope logic, run
against the live omp catalog.

  python3 ~/.claude/skills/omp-config-audit/scripts/test_audit.py [--presets-dir <checkout>/omp/presets]

Each case writes a throwaway overlay, audits it as a scope, and asserts on the findings.
omp treats a prewalk handoff as a no-op only when model AND thinking level match.
Without a stored anthropic credential the catalog has no anthropic models; scopes that enable anthropic then get
simulated anthropic entries (printed as a NOTE), so the fallback-only cases still exercise the ordering rules.
"""
import argparse
import importlib.util
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("audit", HERE / "audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)

SONNET = "github-copilot/claude-sonnet-5.5-1m"
HAIKU = "github-copilot/claude-haiku-5.5"
C_SONNET = "cursor/claude-sonnet-5-5-1m"
C_OPUS = "cursor/claude-opus-5-5-1m"
A_SONNET = "anthropic/claude-sonnet-5-5"
C_EMBER = "cursor/muse-ember-1.1-1m"
G_FLASH = "opencode-go/deepseek-v4.1-flash"
G_HY4 = "opencode-go/hy4-flash"

CASES = [
    # (name, default, smol, prewalk, expect smol WARN, expect prewalk INFO)
    ("same model, different thinking", f"{SONNET}:high", f"{SONNET}:low", True, False, True),
    ("same model and thinking", f"{SONNET}:high", f"{SONNET}:high", True, True, False),
    ("no suffix on either: both use defaultThinkingLevel", SONNET, SONNET, True, True, False),
    ("different model", f"{SONNET}:medium", f"{HAIKU}:low", True, False, True),
    ("different model, prewalk off", f"{SONNET}:medium", f"{HAIKU}:low", False, False, False),
]

ADVISOR_CASES = [
    # (name, advisor enabled, default chain, advisor chain, expect WARN on retry.fallbackChains.advisor)
    ("same first fallback", True, f"[{C_SONNET}:medium]", f"[{C_SONNET}:medium]", True),
    ("same model, different effort", True, f"[{C_SONNET}:medium]", f"[{C_SONNET}:high]", True),
    ("distinct reviewer fallback", True, f"[{C_SONNET}:medium]", f"[{C_OPUS}:medium]", False),
    ("advisor disabled", False, f"[{C_SONNET}:medium]", f"[{C_SONNET}:medium]", False),
    ("advisor has no fallback", True, f"[{C_SONNET}:medium]", "[]", False),
]

PLAN_CASES = [
    # (name, plan chain, advisor chain, expect WARN on retry.fallbackChains.advisor); default and slow keep the global chains
    ("plan shares the advisor's Copilot step, other effort", f"[{C_SONNET}:high, {SONNET}:high]", f"[{C_OPUS}:low, {SONNET}:low]", True),
    ("same model behind a different first Copilot entry", f"[{HAIKU}:low, {SONNET}:low]", f"[{SONNET}:low]", False),
]

# The global list disables anthropic; these overlays re-enable it for their scope only, as the presets do.
ENABLE = "disabledProviders: [opencode-zen, google-antigravity]\n"


def fo_case(chain, primary=f"{C_SONNET}:medium", enable=True, role="default", extra=""):
    return (f"{ENABLE if enable else ''}modelRoles:\n  {role}: {primary}\n{extra}"
            f"retry:\n  fallbackChains:\n    {role}: [{', '.join(chain)}]\n")


A_C = [f"{A_SONNET}:medium", f"{SONNET}:medium"]  # approved shape: Anthropic first, then Copilot

FALLBACK_ONLY_CASES = [
    # (name, scope, overlay YAML, expect a fallback-only WARN, expect the scope "selectable" WARN)
    ("fast: Cursor primary, Anthropic first, then Copilot", "fast", fo_case(A_C), False, True),
    ("balanced: Cursor primary, Anthropic first, then Copilot", "balanced", fo_case(A_C), False, True),
    ("smart: Anthropic first, then two Copilot hops", "smart",
     fo_case([f"{A_SONNET}:medium", f"{SONNET}:medium", f"{HAIKU}:medium"]), False, True),
    ("fast: wrong order, Copilot then Anthropic", "fast", fo_case([f"{SONNET}:medium", f"{A_SONNET}:medium"]), True, True),
    ("fast: Anthropic between Copilot hops", "fast",
     fo_case([f"{SONNET}:medium", f"{A_SONNET}:medium", f"{HAIKU}:medium"]), True, True),
    ("fast: missing Copilot, only entry", "fast", fo_case([f"{A_SONNET}:medium"]), True, True),
    ("fast: duplicate Anthropic after Copilot", "fast",
     fo_case([f"{A_SONNET}:medium", f"{SONNET}:medium", f"{A_SONNET}:low"]), True, True),
    ("fast: duplicate Anthropic first", "fast",
     fo_case([f"{A_SONNET}:medium", f"{A_SONNET}:low", f"{SONNET}:medium"]), True, True),
    ("fast: mixed tail, Cursor after Copilot", "fast", fo_case(A_C + [f"{C_OPUS}:medium"]), True, True),
    ("fast: mixed tail, Cursor before Copilot", "fast",
     fo_case([f"{A_SONNET}:medium", f"{C_OPUS}:medium", f"{SONNET}:medium"]), True, True),
    ("fast: Cursor fallback before Anthropic", "fast", fo_case([f"{C_OPUS}:medium"] + A_C), True, True),
    ("fast: role primary", "fast", fo_case([f"{SONNET}:medium"], primary=f"{A_SONNET}:medium"), True, True),
    ("fast: Copilot primary", "fast", fo_case(A_C, primary=f"{HAIKU}:medium"), True, True),
    ("fast: non-chat chain", "fast", fo_case(A_C, role="image"), True, True),
    ("openai: unaffected scope", "openai", fo_case(A_C), True, True),
    ("global: unaffected scope", "global", fo_case(A_C), True, True),
    ("fast: inherited by a Cursor role", "fast", fo_case(A_C, extra=f"  vision: {C_OPUS}:high\n"), False, True),
    ("fast: inherited by a Copilot role", "fast", fo_case(A_C, extra=f"  vision: {HAIKU}:low\n"), True, True),
    ("fast: explicit empty chain stops inheritance", "fast",
     fo_case(A_C, extra=f"  vision: {HAIKU}:low\n").replace("fallbackChains:\n", "fallbackChains:\n    vision: []\n"),
     False, True),
    ("fast: disabled by the inherited global list", "fast", fo_case(A_C, enable=False), False, False),
]

# The hybrid presets' boundary: everything but anthropic, cursor and opencode-go (plus web and local) is disabled.
HYBRID = ("disabledProviders: [opencode-zen, google-antigravity, github-copilot, openrouter, nace, openai-codex, xai, "
          "xai-oauth]\n")


def hy_case(chain, primary=f"{C_SONNET}:medium", role="default", extra="", enable=HYBRID):
    # web is overridden as in the hybrid presets: the global web role and chain name LLM providers outside the boundary
    return (f"{enable}modelRoles:\n  {role}: {primary}\n  web: web/duckduckgo\n{extra}"
            f"retry:\n  fallbackChains:\n    web: [web/duckduckgo]\n    {role}: [{', '.join(chain)}]\n")


HYBRID_PRESETS = ("hybrid-fast", "hybrid-balanced", "hybrid-smart")
TINY = "local/falcon-h1-90m"  # the global on-device tiny model, kept by every hybrid preset
A_G = [f"{A_SONNET}:medium", f"{G_FLASH}:high"]  # approved hybrid shape: Anthropic first, then Go
GO_TASK = f"  task: {G_FLASH}:high\n"  # task has no chain in the global config, so it can inherit default's

HYBRID_CASES = [
    # (name, scope, role under test, overlay YAML, expected warning kinds; see MARKERS)
    ("hybrid-fast: Cursor primary, Anthropic first, then Go", "hybrid-fast", "default", hy_case(A_G), set()),
    ("hybrid-smart: Cursor primary, Go only", "hybrid-smart", "default", hy_case([f"{G_FLASH}:high"]), set()),
    ("hybrid-balanced: Anthropic, then Copilot (disabled)", "hybrid-balanced", "default",
     hy_case([f"{A_SONNET}:medium", f"{SONNET}:medium"]), {"order", "outside"}),
    ("hybrid-smart: Go before Anthropic", "hybrid-smart", "default",
     hy_case([f"{G_FLASH}:high", f"{A_SONNET}:medium"]), {"order"}),
    ("hybrid-fast: Anthropic only", "hybrid-fast", "default", hy_case([f"{A_SONNET}:medium"]), {"order"}),
    ("hybrid-fast: Cursor after Go", "hybrid-fast", "default", hy_case(A_G + [f"{C_OPUS}:medium"]), {"order"}),
    ("hybrid-fast: Copilot after Go (disabled)", "hybrid-fast", "default",
     hy_case(A_G + [f"{SONNET}:medium"]), {"order", "outside"}),
    ("hybrid-balanced: Go role, Cursor reverse fallback", "hybrid-balanced", "task",
     hy_case([f"{C_EMBER}:low"], primary=f"{G_FLASH}:high", role="task"), set()),
    # the inherited default chain would also walk the Go role into Anthropic
    ("hybrid-balanced: Go role inherits the default chain", "hybrid-balanced", "task", hy_case(A_G, extra=GO_TASK),
     {"go-chain", "order"}),
    ("hybrid-balanced: Go role, explicit empty chain", "hybrid-balanced", "task",
     hy_case(A_G, extra=GO_TASK).replace("fallbackChains:\n", "fallbackChains:\n    task: []\n"), {"go-chain"}),
    ("hybrid-balanced: Go role, Go-only chain", "hybrid-balanced", "task",
     hy_case([f"{G_HY4}:low"], primary=f"{G_FLASH}:high", role="task"), {"go-chain"}),
    ("hybrid-balanced: Go role, Anthropic before Cursor", "hybrid-balanced", "task",
     hy_case([f"{A_SONNET}:low", f"{C_EMBER}:low"], primary=f"{G_FLASH}:high", role="task"), {"order", "go-chain"}),
    ("hybrid-fast: Copilot and others selectable", "hybrid-fast", "default", hy_case(A_G, enable=ENABLE), {"boundary"}),
    ("fast: hybrid shape stays outside the fast policy", "fast", "default", hy_case(A_G), {"order", "outside"}),
    ("go: Go role with a Go chain is not a hybrid scope", "go", "task",
     hy_case([f"{G_HY4}:low"], primary=f"{G_FLASH}:high", role="task"), {"outside"}),
]

# The overlays inherit the live global roles and chains, so "outside" counts only at the role under test.
MARKERS = {
    "order": lambda role, sev, where, msg: sev == "WARN" and "are allowed only once, as the first fallback" in msg,
    "outside": lambda role, sev, where, msg: (sev == "WARN" and "outside allowed" in msg
                                              and where in (f"modelRoles.{role}", f"retry.fallbackChains.{role}")),
    "go-chain": lambda role, sev, where, msg: sev == "WARN" and "primary: give it its own chain" in msg,
    "boundary": lambda role, sev, where, msg: sev == "WARN" and "hybrid boundary" in msg,
}

WEB = "web/brave"  # a catalog-known search runner: the audit strips these for its INFO, not for the order check

WEB_TAIL_CASES = [
    # (name, overlay YAML, warning location that must flag the order); each must also keep the web-runner INFO
    ("web runner after Copilot", fo_case(A_C + [WEB]), "retry.fallbackChains.default"),
    ("web runner in a default chain inherited by a Cursor role",
     fo_case(A_C + [WEB], extra=f"  vision: {C_OPUS}:high\n"), "inherited by `vision`"),
]


LIVE_LOAD_CATALOG = audit.load_catalog
SIMULATED = []


def load_catalog(cwd, overlay=None):
    """The live catalog, plus simulated anthropic models when the scope enables anthropic but none is listed."""
    catalog = LIVE_LOAD_CATALOG(cwd, overlay)
    if (not any(m["provider"] == "anthropic" for m in catalog.values())
            and "anthropic" not in (audit.config_get("disabledProviders", cwd, overlay) or [])):
        SIMULATED.append(overlay)
        for sel in (A_SONNET, "anthropic/claude-opus-5-5", "anthropic/claude-opus-5", "anthropic/claude-haiku-5-5"):
            catalog[sel] = {"selector": sel, "provider": "anthropic", "kind": "chat",
                            "thinking": ["low", "medium", "high", "xhigh", "max"]}
    return catalog


audit.load_catalog = load_catalog


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--presets-dir", type=Path, default=audit.PRESETS_DIR,
                    help="preset overlays for the tiny checks (default ~/.omp/presets; for example a repo checkout)")
    ap.add_argument("--deprecated-presets-dir", type=Path,
                    help="optional directory of deprecated hybrid-*.yml files to check for tiny as well (never falls back to the live home folder)")
    args = ap.parse_args()
    presets_dir = args.presets_dir.expanduser().resolve()
    cwd = tempfile.mkdtemp(prefix="omp-audit-test-")
    enabled = Path(cwd) / "enable.yml"
    enabled.write_text(ENABLE)
    # fixtures are looked up with the presets' own list, which keeps Copilot enabled even where the global list disables it
    catalog = audit.load_catalog(cwd, enabled)
    for sel in (SONNET, HAIKU, C_SONNET, C_OPUS):
        assert sel in catalog, f"fixture model {sel} missing from catalog; update the test fixtures"
    auditor = audit.Auditor({"github-copilot", "cursor"})

    failures = 0
    for name, default, smol, prewalk, want_warn, want_info in CASES:
        overlay = Path(cwd) / "case.yml"
        overlay.write_text(
            f"modelRoles:\n  default: {default}\n  smol: {smol}\n"
            f"defaultThinkingLevel: high\nprewalk:\n  enabled: {str(prewalk).lower()}\n"
        )
        _, findings = auditor.scope(cwd, overlay)
        got_warn = any(sev == "WARN" and where == "modelRoles.smol" for sev, where, _ in findings)
        got_info = any(where == "prewalk.enabled" for _, where, _ in findings)
        ok = got_warn == want_warn and got_info == want_info
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: smol WARN={got_warn} (want {want_warn}), prewalk INFO={got_info} (want {want_info})")

    for name, enabled, d_chain, a_chain, want in ADVISOR_CASES:
        overlay = Path(cwd) / "case.yml"
        overlay.write_text(
            f"modelRoles:\n  default: {SONNET}:medium\n  advisor: {HAIKU}:low\n"
            f"advisor:\n  enabled: {str(enabled).lower()}\n"
            f"retry:\n  fallbackChains:\n    default: {d_chain}\n    advisor: {a_chain}\n"
        )
        _, findings = auditor.scope(cwd, overlay)
        got = any(sev == "WARN" and where == "retry.fallbackChains.advisor" for sev, where, _ in findings)
        ok = got == want
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  advisor fallback, {name}: WARN={got} (want {want})")

    for name, p_chain, a_chain, want in PLAN_CASES:
        overlay = Path(cwd) / "case.yml"
        overlay.write_text(
            f"modelRoles:\n  default: {SONNET}:medium\n  advisor: {HAIKU}:low\n"
            f"advisor:\n  enabled: true\n"
            f"retry:\n  fallbackChains:\n    plan: {p_chain}\n    advisor: {a_chain}\n"
        )
        _, findings = auditor.scope(cwd, overlay)
        got = any(sev == "WARN" and where == "retry.fallbackChains.advisor" for sev, where, _ in findings)
        ok = got == want
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  advisor vs plan fallback, {name}: WARN={got} (want {want})")

    if A_SONNET not in catalog:
        print(f"FAIL  fallback-only: {A_SONNET} missing from the catalog with anthropic enabled")
        return 1
    if SIMULATED:
        print("NOTE  no anthropic models in the live catalog (no stored credential): anthropic entries are simulated")
    extra = audit.Auditor({"github-copilot", "cursor"}, frozenset({"anthropic"}), frozenset({"fast", "balanced", "smart"}),
                          frozenset(HYBRID_PRESETS),
                          frozenset({"cursor", "opencode-go"}))
    for name, scope, yaml, want, want_sel in FALLBACK_ONLY_CASES:
        overlay = Path(cwd) / "case.yml"
        overlay.write_text(yaml)
        _, findings = extra.scope(cwd, overlay, scope)
        got = any(sev == "WARN" and "are allowed only once, as the first fallback" in msg for sev, _, msg in findings)
        sel = any(sev == "WARN" and where == "disabledProviders" and "anthropic" in msg for sev, where, msg in findings)
        outside = any("outside allowed" in msg and "anthropic" in msg for _, _, msg in findings)
        ok = got == want and sel == want_sel and not outside
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  fallback-only, {name}: order WARN={got} (want {want}), "
              f"selectable WARN={sel} (want {want_sel}), outside-policy WARN={outside} (want False)")

    if WEB not in catalog:
        print(f"FAIL  fallback-only: {WEB} missing from the catalog; update the web runner fixture")
        return 1
    for name, yaml, location in WEB_TAIL_CASES:
        overlay = Path(cwd) / "case.yml"
        overlay.write_text(yaml)
        _, findings = extra.scope(cwd, overlay, "fast")
        got = any(sev == "WARN" and "are allowed only once, as the first fallback" in msg and location in f"{where} {msg}"
                  for sev, where, msg in findings)
        info = any(sev == "INFO" and "search runners" in msg for sev, _, msg in findings)
        ok = got and info
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  fallback-only, fast: {name}: order WARN at {location}={got} (want True), "
              f"web-runner INFO={info} (want True)")

    hybrid = Path(cwd) / "hybrid.yml"
    hybrid.write_text(HYBRID)
    hybrid_providers = {m["provider"] for m in audit.load_catalog(cwd, hybrid).values()}
    for sel in (C_EMBER, G_FLASH, G_HY4):
        if sel not in catalog:
            print(f"FAIL  hybrid: fixture model {sel} missing from the catalog; update the test fixtures")
            return 1
    if "github-copilot" not in {m["provider"] for m in catalog.values()}:
        print("FAIL  hybrid: github-copilot not selectable with only the base list disabled; the boundary case needs it")
        return 1
    if not hybrid_providers <= {"anthropic", "cursor", "opencode-go", "web", "local"}:
        print(f"FAIL  hybrid: the hybrid boundary leaves {sorted(hybrid_providers)} selectable")
        return 1
    for name, scope, role, yaml, want in HYBRID_CASES:
        overlay = Path(cwd) / "case.yml"
        overlay.write_text(yaml)
        _, findings = extra.scope(cwd, overlay, scope)
        got = {kind for kind, match in MARKERS.items() if any(match(role, *f) for f in findings)}
        ok = got == want
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  hybrid, {name}: warnings {sorted(got)} (want {sorted(want)})")

    # titles and step captions stay on-device in the active Claude presets, with no remote fallback
    tiny_targets = [(name, presets_dir / f"{name}.yml") for name in ("claude", "claude-cheap", "claude-smart")]
    # older checkouts may still keep the deprecated hybrid presets in presets_dir
    tiny_targets += [(name, presets_dir / f"{name}.yml") for name in HYBRID_PRESETS
                     if (presets_dir / f"{name}.yml").exists()]
    if args.deprecated_presets_dir:
        tiny_targets += [(name, args.deprecated_presets_dir.expanduser().resolve() / f"{name}.yml") for name in HYBRID_PRESETS]
    for name, overlay in tiny_targets:
        if not overlay.exists():
            print(f"FAIL  tiny, {name}: {overlay} missing")
            failures += 1
            continue
        tiny = (audit.config_get("modelRoles", cwd, overlay) or {}).get("tiny")
        chain = (audit.config_get("retry.fallbackChains", cwd, overlay) or {}).get("tiny")
        ok = tiny == TINY and chain == []
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  tiny, {name}: tiny={tiny!r} chain={chain!r} (want {TINY!r}, [])")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
