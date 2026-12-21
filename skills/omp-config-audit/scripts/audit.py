#!/usr/bin/env python3
"""Read-only audit of omp model routing: global config plus every preset overlay.

Checks each role and fallback-chain selector against the live catalog, the
provider policy, and the routing rules in SKILL.md. Prints findings; never edits.
Exit code 1 when any ERROR is found.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

LEVELS = {"off", "minimal", "low", "medium", "high", "xhigh", "max", "auto", "inherit"}
MODEL_KIND_ROLES = {"web", "image", "speech", "dictation", "judge"}
SMALL_WORK_ROLES = ("tiny", "memory", "widget", "commit")
DRIVER_ROLES = ("default", "plan", "slow")  # main-agent roles the advisor reviews
FALLBACK_PRIMARY, FALLBACK_AFTER = "cursor", "github-copilot"  # required primary and tail around a fallback-only provider
HYBRID_AFTER = "opencode-go"  # hybrid scopes: the tail after a fallback-only provider; its roles fall back to Cursor
CHAT_ROLES = ("default", "smol", "slow", "plan", "vision", "commit", "tiny", "task", "advisor", "designer",
              "memory", "widget", "fast", "code-review", "pr-fixes")
SEVERITIES = ["ERROR", "WARN", "INFO"]
PRESETS_DIR = Path.home() / ".omp" / "presets"


def omp(args, cwd, overlay=None):
    env = dict(os.environ)
    env.pop("PI_CONFIG_FILES", None)
    if overlay:
        # `omp config get` ignores --config; PI_CONFIG_FILES applies the same overlay layer.
        env["PI_CONFIG_FILES"] = str(overlay)
    res = subprocess.run(["omp", *args], capture_output=True, text=True, env=env, cwd=cwd)
    if res.returncode != 0:
        raise RuntimeError(f"omp {' '.join(args)} failed: {res.stderr.strip() or res.stdout.strip()}")
    return res.stdout.strip()


def config_get(key, cwd, overlay=None):
    raw = omp(["config", "get", key], cwd, overlay)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def split_selector(value):
    """Return (selector, thinking) for one role entry."""
    head, sep, tail = value.rpartition(":")
    if sep and str(tail) in LEVELS:
        return head, tail
    return value, None


def first_per_provider(chain):
    """Bare selector of each provider's first entry in a fallback chain: where the chain lands once earlier providers fail."""
    first = {}
    for entry in chain or []:
        sel = split_selector(entry)[0]
        first.setdefault(sel.split("/", 1)[0], sel)
    return first


def load_catalog(cwd, overlay=None):
    """Selectable models of one scope: an overlay's disabledProviders replaces the global list."""
    return {m["selector"]: m for m in json.loads(omp(["models", "--kind", "all", "--json"], cwd, overlay))["models"]}


def primary_provider(roles, role):
    """Provider of a role's first model, following `@role` aliases; None when the role is unset."""
    value, seen = roles.get(role), set()
    while isinstance(value, str) and value.startswith("@") and value not in seen:
        seen.add(value)
        value = roles.get(value[1:])
    if not isinstance(value, str) or "/" not in value:
        return None
    return value.split(",", 1)[0].strip().split("/", 1)[0]


class Auditor:
    def __init__(self, allowed, fallback_only=frozenset(), fallback_scopes=frozenset(),
                 hybrid_scopes=frozenset(), hybrid_allowed=frozenset()):
        self.allowed = allowed
        self.fallback_only = fallback_only - allowed - hybrid_allowed
        self.fallback_scopes = fallback_scopes
        self.hybrid_scopes = hybrid_scopes
        self.hybrid_allowed = hybrid_allowed
        self.catalog = {}
        self.providers = set()
        self.select_policy("global")

    def select_policy(self, name):
        """Hybrid scopes replace the allowed providers and the fallback-only tail for their own scope only."""
        self.hybrid = name in self.hybrid_scopes
        self.scope_allowed = self.hybrid_allowed if self.hybrid else self.allowed
        self.after = HYBRID_AFTER if self.hybrid else FALLBACK_AFTER

    def check(self, where, value, findings, fallback=False):
        """Validate one selector; return the bare selector when it is a concrete model.

        `fallback` is True for a chain entry in an approved fallback-only position (see `scope`).
        """
        sel, level = split_selector(value)
        if sel.startswith("@") or sel == "*":
            return None
        if "/" not in sel:
            findings.append(("WARN", where, f"`{value}` is not provider-qualified; fuzzy matches can drift"))
            return None
        provider = sel.split("/", 1)[0]
        model = self.catalog.get(sel)
        if provider not in self.providers:
            findings.append(("WARN", where, f"`{sel}`: provider `{provider}` is not available (not logged in or disabled); entry is skipped"))
        elif model is None and not sel.endswith("/*"):
            findings.append(("ERROR", where, f"`{sel}` is not in the `{provider}` catalog (removed or renamed); run `omp models find`"))
        if provider in self.fallback_only and provider in self.providers and not fallback:
            findings.append(("WARN", where, f"`{sel}`: {self.fallback_rule()}"))
        elif (provider not in self.scope_allowed | self.fallback_only and (provider in self.providers or self.hybrid)
              and provider not in {"web", "local"}):
            # a hybrid scope flags an out-of-boundary entry even while its provider is disabled there
            findings.append(("WARN", where, f"`{sel}` sends data to `{provider}`, outside allowed {sorted(self.scope_allowed)}"))
        if model and level and level not in {"off", "auto", "inherit"}:
            supported = model.get("thinking") or []
            if level not in supported:
                findings.append(("WARN", where, f"`{value}`: level `{level}` not in supported {supported}; omp clamps it"))
        return sel

    def fallback_rule(self):
        scopes = sorted(self.hybrid_scopes if self.hybrid else self.fallback_scopes)
        return (f"fallback-only providers {sorted(self.fallback_only)} are allowed only once, as the first fallback of a "
                f"{scopes} chat chain whose primary is `{FALLBACK_PRIMARY}`, followed by one or "
                f"more `{self.after}` entries only")

    def fallback_approved(self, name, role, roles, entries):
        """True when a chain's fallback-only entry sits where the policy allows it: `entries[0]`, in an approved scope,
        on a chat role whose primary is Cursor, followed only by the scope's tail entries (Copilot, or Go in a hybrid
        scope), so it appears exactly once."""
        providers = [e.split("/", 1)[0] for e in entries]
        return ((self.hybrid or name in self.fallback_scopes) and role not in MODEL_KIND_ROLES
                and primary_provider(roles, role) == FALLBACK_PRIMARY
                and len(providers) > 1 and providers[0] in self.fallback_only
                and all(p == self.after for p in providers[1:]))

    def scope(self, cwd, overlay, name="global"):
        findings = []
        self.select_policy(name)
        self.catalog = load_catalog(cwd, overlay)
        self.providers = {m["provider"] for m in self.catalog.values()}
        roles = config_get("modelRoles", cwd, overlay) or {}
        chains = config_get("retry.fallbackChains", cwd, overlay) or {}
        disabled = config_get("disabledProviders", cwd, overlay) or []
        adv_enabled = config_get("advisor.enabled", cwd, overlay)
        adv_backlog = config_get("advisor.syncBacklog", cwd, overlay)
        thinking = config_get("defaultThinkingLevel", cwd, overlay)

        resolved = {}   # role -> bare selector of its first entry
        effective = {}  # role -> (selector, thinking); omp treats a handoff as a no-op only if both match
        for role, value in roles.items():
            for i, part in enumerate(str(value).split(",")):
                sel = self.check(f"modelRoles.{role}", part.strip(), findings)
                if i == 0 and sel:
                    resolved[role] = sel
                    effective[role] = (sel, split_selector(part.strip())[1] or thinking)
        for key, entries in chains.items():
            # order is judged on the raw chain: a web runner after the fallback-only entry breaks the Copilot-only tail
            approved = self.fallback_approved(name, key, roles, entries or [])
            runners = [e for e in entries or [] if e.startswith("web/") and e in self.catalog]
            entries = [e for e in entries or [] if e not in runners]
            for i, entry in enumerate(entries):
                self.check(f"retry.fallbackChains.{key}", entry, findings, fallback=approved and i == 0)
            if runners:
                findings.append(("INFO", f"retry.fallbackChains.{key}",
                                 f"{len(runners)} third-party search runners (`web/*`) receive search queries"))
        # chat roles without their own chain walk the default chain from their own primary (omp expands it per role)
        default_chain = chains.get("default") or []
        reached = sorted({e.split("/", 1)[0] for e in default_chain} & self.fallback_only & self.providers)
        if reached:
            for role in sorted(r for r in roles if r not in chains and r != "default" and r not in MODEL_KIND_ROLES):
                if not self.fallback_approved(name, role, roles, default_chain):
                    findings.append(("WARN", "retry.fallbackChains.default",
                                     f"inherited by `{role}` (primary `{roles[role]}`): {self.fallback_rule()}"))

        if self.hybrid:
            # a depleted Go allowance fails every Go model, so each Go role needs its own Cursor-only chain
            for role in sorted(r for r in roles if r not in MODEL_KIND_ROLES and primary_provider(roles, r) == HYBRID_AFTER):
                chain = chains.get(role)
                if not chain or any(e.split("/", 1)[0] != FALLBACK_PRIMARY for e in chain):
                    findings.append(("WARN", f"retry.fallbackChains.{role}",
                                     f"`{roles[role]}` is a `{HYBRID_AFTER}` primary: give it its own chain of "
                                     f"`{FALLBACK_PRIMARY}` entries only (now {chain if chain is not None else 'inherited'})"))
            leak = sorted(self.providers - self.scope_allowed - self.fallback_only - {"web", "local"})
            if leak:
                findings.append(("WARN", "disabledProviders",
                                 f"hybrid boundary: {leak} selectable in this scope; unset roles and fallbacks can reach "
                                 f"them, so add them to disabledProviders"))

        default = resolved.get("default")
        if default and effective.get("smol") == effective.get("default"):
            findings.append(("WARN", "modelRoles.smol", "same model and thinking as default: utility work and the prewalk handoff gain nothing"))
        prewalk = config_get("prewalk.enabled", cwd, overlay)
        if prewalk is True and default and "smol" in effective and effective["smol"] != effective["default"]:
            findings.append(("INFO", "prewalk.enabled",
                             f"on: after the todo list and first edit, the rest of the session runs on smol "
                             f"`{roles['smol']}` instead of `{roles['default']}`; launch debugging sessions with --no-prewalk, "
                             f"or after a handoff switch back with /switch"))
        if adv_enabled is True and default and resolved.get("advisor") == default:
            findings.append(("WARN", "modelRoles.advisor", "same model as default: the reviewer shares the main agent's blind spots"))
        if adv_enabled is True:
            # roles without their own chain inherit the default chain; effort suffixes do not make two entries independent
            adv = first_per_provider(chains.get("advisor", chains.get("default")))
            for role in DRIVER_ROLES:
                drv = first_per_provider(chains.get(role, chains.get("default")))
                shared = sorted(sel for provider, sel in adv.items() if drv.get(provider) == sel)
                if shared:
                    findings.append(("WARN", "retry.fallbackChains.advisor",
                                     f"`{', '.join(shared)}` is also {role}'s fallback on that provider: when the providers "
                                     f"before it fail, the reviewer is the {role} model's own model"))
        if adv_enabled is True and "advisor" not in roles:
            findings.append(("WARN", "modelRoles.advisor", "unset: omp auto-picks a separate strong model from any authenticated provider"))
        if adv_enabled is True and str(adv_backlog) not in ("off", "None"):
            findings.append(("INFO", "advisor.syncBacklog", f"`{adv_backlog}`: main agent can pause up to 30 s for review catch-up"))
        for role in SMALL_WORK_ROLES:
            if role not in roles:
                findings.append(("INFO", f"modelRoles.{role}", "unset: auto-resolves (often to a large model); pin it for predictable cost"))
        fast = roles.get("fast")
        if fast and split_selector(fast)[1] in {"xhigh", "max"}:
            findings.append(("WARN", "modelRoles.fast", f"`{fast}`: a fast role at high effort defeats its purpose"))
        if chains.get("default"):
            inheriting = sorted(r for r in roles if r not in chains and r != "default" and r not in MODEL_KIND_ROLES)
            if inheriting:
                findings.append(("WARN", "retry.fallbackChains.default",
                                 f"also catches roles without their own chain: {inheriting}; give each a same-class chain or `[]`"))
        if not disabled:
            findings.append(("INFO", "disabledProviders", "empty: roles are preferences only; no provider boundary is enforced"))
        for provider in sorted(self.providers & self.fallback_only):
            unset = [r for r in CHAT_ROLES if r not in roles]
            reach = (f"unset roles {unset} can auto-resolve to it" if unset
                     else "every chat role is pinned, but chains and image-question fallbacks can still reach it")
            findings.append(("WARN", "disabledProviders",
                             f"fallback-only `{provider}` is selectable in this scope: {reach}, and omp picks whichever "
                             f"stored `{provider}` credential ranks first"))

        summary = {
            "modelRoles": roles,
            "retry.fallbackChains": {k: (v if len(v) <= 4 else f"<{len(v)} entries>") for k, v in chains.items()},
            "disabledProviders": disabled,
            "advisor.enabled": adv_enabled,
            "advisor.syncBacklog": adv_backlog,
            "prewalk.enabled": prewalk,
            "defaultThinkingLevel": thinking,
        }
        return summary, findings


def print_findings(findings):
    for sev, where, msg in sorted(findings, key=lambda f: SEVERITIES.index(f[0])):
        print(f"- [{sev}] {where}: {msg}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--allowed", default=os.environ.get("OMP_ALLOWED_PROVIDERS", "github-copilot,cursor"),
                    help="comma-separated provider IDs allowed by policy (env OMP_ALLOWED_PROVIDERS)")
    ap.add_argument("--fallback-only", default=os.environ.get("OMP_FALLBACK_ONLY_PROVIDERS", "anthropic"),
                    help="comma-separated provider IDs allowed only once, as the first fallback of a chat chain in the "
                         "--fallback-only-scopes presets, followed by Copilot entries only, when the role's primary is "
                         "Cursor (env OMP_FALLBACK_ONLY_PROVIDERS; empty to disallow)")
    ap.add_argument("--fallback-only-scopes", default=os.environ.get("OMP_FALLBACK_ONLY_SCOPES", "fast,balanced,smart"),
                    help="comma-separated preset names where fallback-only providers may appear "
                         "(env OMP_FALLBACK_ONLY_SCOPES; `global` is the global config)")
    ap.add_argument("--hybrid-scopes",
                    default=os.environ.get("OMP_HYBRID_SCOPES", "hybrid-fast,hybrid-balanced,hybrid-smart"),
                    help="comma-separated preset names audited against --hybrid-allowed instead of --allowed, with "
                         f"fallback-only providers followed by `{HYBRID_AFTER}` entries only and every "
                         f"`{HYBRID_AFTER}` role on its own `{FALLBACK_PRIMARY}`-only chain (env OMP_HYBRID_SCOPES)")
    ap.add_argument("--hybrid-allowed", default=os.environ.get("OMP_HYBRID_ALLOWED_PROVIDERS", "cursor,opencode-go"),
                    help="comma-separated provider IDs allowed in --hybrid-scopes (env OMP_HYBRID_ALLOWED_PROVIDERS)")
    ap.add_argument("--project", help="also apply this directory's .omp/config.yml layer")
    ap.add_argument("--presets-dir", default=str(PRESETS_DIR),
                    help="directory of preset overlays to audit (default ~/.omp/presets; for example a repo checkout)")
    ap.add_argument("--quiet", action="store_true", help="findings only, no effective-config dumps")
    args = ap.parse_args()
    allowed = {p.strip() for p in args.allowed.split(",") if p.strip()}
    fallback_only = frozenset(p.strip() for p in args.fallback_only.split(",") if p.strip()) - allowed
    fallback_scopes = frozenset(s.strip() for s in args.fallback_only_scopes.split(",") if s.strip())
    hybrid_scopes = frozenset(s.strip() for s in args.hybrid_scopes.split(",") if s.strip())
    hybrid_allowed = frozenset(p.strip() for p in args.hybrid_allowed.split(",") if p.strip())
    fallback_only -= hybrid_allowed

    cwd = args.project or tempfile.mkdtemp(prefix="omp-audit-")
    project_layer = (Path(cwd) / ".omp" / "config.yml").exists()
    print(f"omp: {omp(['--version'], cwd)}")
    print(f"allowed providers: {sorted(allowed)}"
          + (f"; fallback-only: {sorted(fallback_only)} in {sorted(fallback_scopes)}" if fallback_only else ""))
    if hybrid_scopes:
        print(f"hybrid scopes {sorted(hybrid_scopes)}: allowed {sorted(hybrid_allowed)}"
              + (f", fallback-only {sorted(fallback_only)} before `{HYBRID_AFTER}`" if fallback_only else ""))
    print("layers: global ~/.omp/agent/config.yml" + (f" + project {cwd}/.omp/config.yml" if project_layer else ""))

    catalog = load_catalog(cwd)
    groups = {}
    for m in catalog.values():
        groups[m["provider"]] = groups.get(m["provider"], 0) + 1
    print(f"selectable providers: {dict(sorted(groups.items()))}")
    outside = sorted(set(groups) - allowed - fallback_only - {"web", "local"})
    if outside:
        print(f"selectable but outside policy: {outside}")
    watchdog = sorted((Path.home() / ".omp" / "agent").glob("WATCHDOG.y*ml"))
    if watchdog:
        print(f"advisor roster files (may name other models): {[str(p) for p in watchdog]}")

    auditor = Auditor(allowed, fallback_only, fallback_scopes, hybrid_scopes, hybrid_allowed)
    total = dict.fromkeys(SEVERITIES, 0)
    base = None
    presets = sorted(Path(args.presets_dir).expanduser().glob("*.yml"))
    for name, overlay in [("global", None)] + [(f"preset:{p.stem}", p) for p in presets]:
        summary, findings = auditor.scope(cwd, overlay, overlay.stem if overlay else "global")
        print(f"\n## {name}" + (f"  ({overlay})" if overlay else ""))
        if not args.quiet:
            print(json.dumps(summary, indent=2))
        if base is None:
            base = set(findings)
            shown = findings
        else:
            shown = [f for f in findings if f not in base]
            inherited = len(findings) - len(shown)
            if inherited:
                print(f"- ({inherited} findings inherited from global, not repeated)")
        for sev, *_ in shown:
            total[sev] += 1
        print_findings(shown) if shown else print("- no findings of its own")
    print(f"\ntotals: {total}")
    return 1 if total["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
