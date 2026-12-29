---
name: omp-config-audit
description: >-
  Audits the local omp (Oh My Pi) model routing — global ~/.omp/agent/config.yml
  plus every preset overlay in ~/.omp/presets — against the live model catalog
  and the allowed-provider policy, then proposes YAML fixes. Use when the user
  asks to evaluate, review, check, or fix their omp config, model roles,
  presets, fallback chains, advisor, or provider boundary. Report-only unless
  the user explicitly asks to apply changes.
---

# omp config audit

Evaluate omp model routing and recommend changes. Measure the live config; never reason from memory of what the file "should" contain.

## Context

- **Policy:** allowed providers are `github-copilot` and `cursor`. Override with `--allowed a,b` or env `OMP_ALLOWED_PROVIDERS`. `anthropic` is **fallback-only**: never a role primary, and valid only as the first fallback, between the Cursor primary and the Copilot entries. Override with `--fallback-only a,b` or env `OMP_FALLBACK_ONLY_PROVIDERS` (empty disallows it). Only the fast, balanced and smart presets use it, as the first fallback of every chat chain, enabled by each preset's own `disabledProviders` (configured since 2026-12-18, at first after Copilot; the owner moved it ahead of Copilot later that day; the owner tested direct Anthropic responses separately); the global list keeps `anthropic` disabled. The audit accepts it only once, as the first entry of a chat chain in those presets (override with `--fallback-only-scopes` or env `OMP_FALLBACK_ONLY_SCOPES`) whose primary is Cursor, followed by one or more Copilot entries only; a role without its own chain is checked against the `default` chain it inherits. Those presets pin every chat role, including `vision`, `task` and `designer`, so none can auto-resolve to the re-enabled provider. End-to-end failover into it, which Anthropic credential serves a request (see rule 1) and Enterprise billing are unverified; the owner checks the Claude usage page.
- **Hybrid policy (deprecated 2026-12-29; applies only if auditing the moved hybrid files in `omp/deprecated-presets/` or `~/.omp/presets-deprecated/` via `--presets-dir` / `--hybrid-scopes`; originally opt-in presets hybrid-fast, hybrid-balanced and hybrid-smart, since 2026-12-21):** those scopes are audited against their own boundary instead of the one above: allowed `cursor` and `opencode-go` (override with `--hybrid-allowed` or env `OMP_HYBRID_ALLOWED_PROVIDERS`), `anthropic` still fallback-only, and `github-copilot` outside policy. A Cursor-primary chat chain may put `anthropic` once, first, followed by `opencode-go` entries only; every role whose primary is `opencode-go` needs its own chain of `cursor` entries only (a depleted Go allowance fails every Go model), never an inherited `default` chain or `[]`. An out-of-boundary entry (for example Copilot) is flagged even while the preset disables its provider, and any selectable provider outside `anthropic`, `cursor`, `opencode-go`, `web` and `local` is a boundary WARN. Scope names: `--hybrid-scopes` or env `OMP_HYBRID_SCOPES`. Every other scope keeps the policy above unchanged.
- **Global config:** `~/.omp/agent/config.yml`.
- **Presets:** every `~/.omp/presets/*.yml` (today: go, go-fast, go-smart, go-cheap, claude, claude-cheap, claude-smart; `fast`, `balanced`, `smart` and `openai` were deprecated 2026-12-29 and moved to `~/.omp/presets-deprecated/` and `omp/deprecated-presets/`, where they are audited only if you point `--presets-dir` there — note the script's hardcoded `--fallback-only-scopes fast,balanced,smart` and `--hybrid-scopes hybrid-*` defaults only apply when scopes with those names are present). These are read-only `--config` overlays, run via the `omp-<name>` and `ompp <name>` shell functions in `~/.omp/presets/omp-presets.sh`. All nine of those archived files — anthropic, gemini, hybrid-fast, hybrid-balanced, hybrid-smart and also fast, balanced, smart, openai — moved out of `~/.omp/presets/` on 2026-12-29 to `~/.omp/presets-deprecated/` (`omp/deprecated-presets/` in the repo). `claude`, `claude-cheap` and `claude-smart` are direct Anthropic-only presets on the owner's Enterprise login; audit them with `OMP_ALLOWED_PROVIDERS=anthropic` (and empty `OMP_FALLBACK_ONLY_PROVIDERS`) to check their own boundary, since the default audit policy only allows Cursor and Copilot.
- **Merge rules:** overlays sit on top of global config. Mappings (`modelRoles`, `retry.fallbackChains`) deep-merge, so a preset inherits every role and chain it does not set. Scalars and arrays replace.

## Run

```bash
python3 ~/.claude/skills/omp-config-audit/scripts/audit.py          # full: effective config + findings
python3 ~/.claude/skills/omp-config-audit/scripts/audit.py --quiet  # findings only
python3 ~/.claude/skills/omp-config-audit/scripts/audit.py --project /path/to/repo  # include that repo's .omp/config.yml
python3 ~/.claude/skills/omp-config-audit/scripts/audit.py --presets-dir <checkout>/omp/presets  # audit proposed presets before restoring them
```

The script is read-only. It exits 1 when any ERROR exists. Presets show only the findings they add on top of global. Each scope is checked against its own catalog (`omp models` with that overlay), so a preset that enables or disables a provider is audited as it really resolves.

After changing `audit.py`, run its regression checks (they use the live catalog and throwaway overlays, send no model request, and enable `anthropic` only in their throwaway overlays; without a stored `anthropic` credential they add simulated Anthropic catalog entries and print a NOTE, so the ordering rules are still exercised; those cases cover the approved Anthropic-first shape, wrong order, missing Copilot, duplicates, mixed tails, primaries, model-kind chains, other scopes, multiple Copilot hops, inherited `default` chains and the hybrid policy: Anthropic-then-Go shape, Copilot entries while disabled, Go-role reverse chains, a selectable Copilot, and the hybrid shape staying invalid in fast and go; they need Copilot logged in for the boundary case):
```bash
python3 ~/.claude/skills/omp-config-audit/scripts/test_audit.py                                    # installed presets
python3 ~/.claude/skills/omp-config-audit/scripts/test_audit.py --presets-dir <checkout>/omp/presets  # proposed presets
```
It also checks through `PI_CONFIG_FILES` that `claude`, `claude-cheap` and `claude-smart` in `--presets-dir` keep `tiny` on the on-device `local/falcon-h1-90m` with `retry.fallbackChains.tiny: []` (plus any `hybrid-*` files still in `--presets-dir`, and any in an explicitly passed `--deprecated-presets-dir`; it never falls back to live home files when checking a checkout).

## What the script checks (mechanical)

| Check | Severity |
|---|---|
| Selector not in the catalog of an available provider (renamed or removed) | ERROR |
| Provider not available (not logged in or disabled), so the entry is skipped | WARN |
| Selector sends data to a provider outside policy | WARN |
| Fallback-only provider (`anthropic`) anywhere except once, as the first entry of a fast, balanced or smart chat chain whose primary is Cursor and whose later entries are one or more Copilot entries only (role primary, after a Copilot or Cursor entry, the only entry, twice, a non-Copilot entry after it, a model-kind chain, any other scope, or a `default` chain inherited by a role whose primary is not Cursor) | WARN |
| Fallback-only provider selectable in a scope: lists the unset roles that can auto-resolve to it, or notes that every chat role is pinned | WARN |
| Hybrid scope: a role with an `opencode-go` primary has no chain of its own, an empty one, or a non-Cursor entry | WARN |
| Hybrid scope: an entry outside `cursor`/`opencode-go`/fallback-only, even while its provider is disabled there | WARN |
| Hybrid scope: a provider outside `anthropic`, `cursor`, `opencode-go`, `web` and `local` is selectable | WARN |
| Thinking suffix not supported by the model (omp clamps it) | WARN |
| `smol` same model **and** thinking level as `default` (a suffix-less role uses `defaultThinkingLevel`) | WARN |
| `advisor` same model as `default`, or unset while the advisor is enabled | WARN |
| Advisor enabled and its first entry on some provider is the same model (any effort) as the first entry on that provider in the `default`, `plan` or `slow` chain (an advisor or role without its own chain inherits `default`'s) | WARN |
| `fast` role at `xhigh` or `max` | WARN |
| `retry.fallbackChains.default` silently catching roles without their own chain | WARN |
| `tiny`, `memory`, `widget` or `commit` unset (auto-resolve) | INFO |
| `advisor.syncBacklog` not `off` (pauses of up to 30 s) | INFO |
| `prewalk.enabled` with `smol` different from `default`: the session continues on `smol` after the first edit | INFO |
| `disabledProviders` empty, so there is no enforced boundary | INFO |
| `web/*` search runners in chains | INFO (one line) |

## Judgment rules (apply on top of the script)

These come from omp docs (omp.sh/docs/roles, /docs/settings, /docs/advisor, docs/providers.md) and verified local runs.

1. **Roles are preferences, not boundaries.** Unset roles auto-resolve from *any* authenticated provider. Only `disabledProviders` enforces a boundary, and it is a denylist. Every non-allowed provider must be listed. `enabledProviders` is for discovery sources (rules and skills), not models. The global list keeps `anthropic` disabled. A preset that re-enables it must repeat every other global entry, and while an Anthropic credential is stored its unset roles can auto-resolve to Anthropic. No setting picks *which* Anthropic credential serves a request: precedence is `--api-key`, a `models.yml` key, stored OAuth accounts (ranked and rotated; an Enterprise seat and a personal plan count as two accounts), a login API key, then `ANTHROPIC_OAUTH_TOKEN`/`ANTHROPIC_API_KEY`, and `retry.usageAwareFallback` can switch between same-provider coding-plan accounts (omp docs: providers, non-compaction retry policy). So config cannot enforce Enterprise-only billing; verifying the stored login alone does not establish Enterprise-only billing, because runtime keys, `models.yml` keys, environment variables and `.env` files can still supply a credential, and `OMP_AUTH_BROKER_ACCOUNT_POOL_FILE` filters only broker credentials and proves nothing about billing. Report any scope that enables `anthropic` as unenforced, and point to the Claude usage page to confirm where its requests bill. Never inspect credential files to check.
2. **Arrays replace across layers.** A project or preset `disabledProviders` array discards the global one entirely. Repeat the global IDs if you mean to add to it.
3. **Pin roles whose behavior must stay stable.** Do not rely on auto-follow (for example, "unset `tiny` follows `smol`"). The hub shows `auto → …` for unpinned roles.
4. **Fallback chains:** the `default` chain is reused by every chat role without its own chain. Give each role a same-class chain (small to small, Opus to Opus). An explicit `[]` means no fallback. Model-kind roles (`web`, `image`, `speech`, `dictation`, `judge`) never use `default`. Since 2026-12-17 the setup runs chat roles on Cursor first with the same model on Copilot as a fallback (the first fallback everywhere except the three presets below); flag a Copilot primary outside the Go presets, and a chain that starts with its own primary. **Three-provider exception (configured since 2026-12-18; failover, credential and billing unverified, see rule 1):** in fast, balanced and smart only, each chat chain runs Cursor primary, then Claude on Anthropic (`anthropic/claude-{opus,sonnet}-5-6`, `claude-haiku-5-5` or `claude-opus-5`, copied from `omp models anthropic`) at the primary's effort as the first fallback, exactly once, then the existing Copilot entries in their own order (smart's Opus chains keep Copilot Opus before Copilot GPT). Flag Anthropic after or between Copilot entries, an `anthropic` entry in the global config or any other preset, Claude in a GPT-only or Gemini-only chain, and an Anthropic first fallback that puts the advisor on the same model as a driver's (`default`, `plan`, `slow`) first fallback. The configured order is not a guaranteed runtime order: omp skips a selector that is cooling down after a failure, a candidate that would not change the model, and the failing provider on a long usage-limit fallback, which also wraps around the chain; `retry.usageAwareFallback` can switch before a request to the first chain entry whose usage is not depleted or in reserve; and an error fallback returns to its Cursor primary when the cooldown expires (default `retry.fallbackRevertPolicy`), while usage-aware and refusal fallbacks stay pinned (omp 19.8.2 source). The Go presets stay the explicit Go-only exception, with `anthropic` in their own `disabledProviders`. **Hybrid exception (opt-in, since 2026-12-21):** hybrid-fast, hybrid-balanced and hybrid-smart run Cursor primaries with Claude on Anthropic first (the corresponding fast, balanced or smart Anthropic choice) and then an `opencode-go` entry, and `opencode-go` primaries with their own Cursor-only reverse chain; no Copilot entry anywhere, and Copilot, OpenRouter, nace, openai-codex, xai and xai-oauth in their own `disabledProviders`. Flag a hybrid advisor fallback that lands on a driver's fallback model on any provider, as everywhere.
5. **The advisor is a data-egress path.** It receives prompts, agent output, reasoning and tool results. Keep it inside policy, and prefer a different model family from `default` for an independent review. Check `~/.omp/agent/WATCHDOG.yml` and any project `WATCHDOG.yml` rosters, which can name their own models.
6. **Speed presets:** `advisor.enabled: false` or `syncBacklog: "off"`, `prewalk` off, low default thinking.
7. **`web` and `image` roles** often resolve to `google-antigravity` or other vendors. Flag them under the policy, but do not "fix" them by pointing at a chat model without testing a real search or image call.
8. **Selector formats differ by provider.** Copilot uses dots (`claude-haiku-5.5`) and Cursor uses dashes (`claude-haiku-5-5`). Always copy selectors from `omp models <provider>` or `omp models find <text>`.
9. **Single-family presets (anthropic, openai, gemini) must override every chat role and chain.** Merged-in global values can carry another family; for example, the global small-role chains point to Claude Haiku. Check with `PI_CONFIG_FILES=<preset> omp config get modelRoles` and `… retry.fallbackChains`, and confirm that every non-`web` entry belongs to the family.

## Report format

1. One-line verdict.
2. A table of findings worth acting on, with columns Scope | Key | Issue | Proposed value | Why. Skip INFO noise unless the user cares about the boundary.
3. A ready-to-paste YAML block per scope, containing only the keys that change.
4. Anything you could not verify, labeled as such.

## Applying changes (only when the user asks)

1. Back up the file: `cp ~/.omp/agent/config.yml ~/.omp/agent/config.yml.bak-$(date +%Y%m%d-%H%M%S)`. Do the same for preset files.
2. Edit only the keys in the proposal. Keep comments and unrelated keys.
3. Verify effective values. Note that `omp config get` **ignores `--config`**, so check presets with `PI_CONFIG_FILES=~/.omp/presets/<name>.yml omp config get modelRoles`.
4. Smoke-test each changed scope with one tiny real request, and confirm the provider and model that answered:
   ```bash
   f=$(mktemp); omp [--config ~/.omp/presets/<name>.yml] -p --no-session --mode json "reply with the single word ok" > "$f"; \
     grep -o -E '"(provider|model)":"[^"]+"' "$f" | sort | uniq -c; rm -f "$f"
   ```
   Run it from a scratch directory (`cd /tmp`) so no project `.omp/config.yml` interferes.
5. Re-run the audit script. Report the before and after totals.
