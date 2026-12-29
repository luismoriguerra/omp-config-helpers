# omp-config-helpers

My [omp](https://omp.sh) setup: global config, model presets, and my custom omp skills, plus the scripts that keep them in sync with this repo.

The live files stay where omp reads them. This repo is a **snapshot**: `omp-sync` copies the live files in, scans them for secrets, commits, and pushes. `omp-restore` copies the repo back out (new machine, rollback, or an edit made on GitHub). Nothing is symlinked, so omp can rewrite `config.yml` however it likes without breaking anything.

This repo is **public**: every `omp-sync` push is published immediately. When unsure, run `omp-sync --no-push`, inspect the commit with `git show`, then run `omp-sync` again to push it.

```
live files  --omp-sync-->  this repo  --git push-->  GitHub (public)
live files  <-omp-restore--  this repo  <--git pull--  GitHub
```

## Background

This setup is based on my post [omp Model Roles Are Preferences, Not Boundaries: Locking Your Coding Agent to One Provider](https://luismori.dev/article/omp-model-roles-are-preferences-not-provider-boundaries/) (Nov 3, 2026). The ideas from it that shape this repo:

- **`modelRoles` is a preference, not an allowlist.** Unset roles auto-resolve from any authenticated provider, so the config and presets pin every role they care about.
- **`disabledProviders` is the boundary.** It is a denylist you maintain, and arrays replace across layers, so a preset or project file that sets it drops the global list.
- **Layers merge.** Presets are `--config` overlays: `modelRoles` and `retry.fallbackChains` deep-merge with the global config, scalars and arrays replace.
- **The advisor is a data-egress decision.** It receives prompts, output, and tool results. In the active direct-Anthropic `claude*` presets and the Go presets it stays on Anthropic or OpenCode Go respectively; the global config still uses Cursor. (Historical: the deprecated fast, balanced and smart presets added Anthropic as a fallback before Copilot.)
- **Verify instead of trusting the YAML.** `omp-config-audit` and the smoke test in its skill implement the post's checks: effective config, catalog, and which provider actually answered.

## What is tracked

Defined in [`manifest.txt`](manifest.txt):

| Live path | Repo path |
|---|---|
| `~/.omp/agent/config.yml` | `omp/config.yml` |
| `~/.omp/presets/` (`go`, `go-fast`, `go-smart`, `go-cheap`, `claude`, `claude-cheap`, `claude-smart`, `omp-presets.sh`) | `omp/presets/` |
| deprecated presets (not mirrored by `manifest.txt`; removed from `omp/presets/` and `~/.omp/presets/` on 2026-12-29) | `omp/deprecated-presets/` (`anthropic`, `gemini`, `hybrid-fast`, `hybrid-balanced`, `hybrid-smart`, `fast`, `balanced`, `smart`, `openai`) |
| `~/.claude/skills/omp-config-audit/` | `skills/omp-config-audit/` |
| `~/.claude/skills/omp-config-readme/` | `skills/omp-config-readme/` |
| `~/.claude/skills/omp-model-refresh/` | `skills/omp-model-refresh/` |

Never copied (see [`rsync-exclude.txt`](rsync-exclude.txt)): `*.bak-*` backups, `*.lock`, `__pycache__/`, `*.pyc`, `.DS_Store`, and `catalog-snapshot.json`.

Deliberately **not** tracked:

- omp state: `~/.omp/agent/*.db` (auth tokens, history, model cache), `sessions/`, `blobs/`, `logs/`, `run/`, `cache/`.
- Vendor skill packs in `~/.claude/skills` (`cloudflare*`, `wrangler`, `agents-sdk`, …): reinstall them from their source.
- Skills that are symlinks into other git repos: they are already versioned there.
- `~/.omp/presets/catalog-snapshot.json`: `omp-model-refresh`'s baseline of the Copilot and Cursor model catalogs (vendor data). On a new machine the skill's first run saves a fresh baseline.
- `~/.omp/agent/extensions/orca-*.ts` (installed by Orca) and `~/.omp/agent/tools/yt-dlp` (binary).

## Requirements

- macOS or Linux with `bash`, `git`, `rsync`
- [`gitleaks`](https://github.com/gitleaks/gitleaks) for the secret scan: `brew install gitleaks`
- [`gh`](https://cli.github.com) logged in, to clone the private repo

## Install

### On this machine (already set up)

Add the scripts to your `PATH` in `~/.zshrc`:

```bash
export PATH="$HOME/github/luismoriguerra/omp-config-helpers/bin:$PATH"
```

Optional reminder when the repo falls behind the live files, also in `~/.zshrc`:

```bash
omp-status >/dev/null 2>&1 || echo "omp-config-helpers: unsynced omp changes (run omp-status / omp-sync)"
```

### On a new machine

```bash
brew install gitleaks
gh repo clone luismoriguerra/omp-config-helpers ~/github/luismoriguerra/omp-config-helpers
echo 'export PATH="$HOME/github/luismoriguerra/omp-config-helpers/bin:$PATH"' >> ~/.zshrc
exec zsh

omp-restore            # preview, confirm, copy repo -> live paths
```

Then wire the preset shell functions (they are restored to `~/.omp/presets/omp-presets.sh`):

```bash
echo 'source "$HOME/.omp/presets/omp-presets.sh"' >> ~/.zshrc
```

Log in to your providers in omp again: credentials live in omp's databases and are never in this repo. The now-deprecated `fast`, `balanced` and `smart` presets (moved to `omp/deprecated-presets/` on 2026-12-29; historical description) fall back from their Cursor primaries to Claude on Anthropic first, then to Copilot, and enable `anthropic` in their own `disabledProviders`. That Anthropic fallback is configured since 2026-12-18 in those three presets only (the global config keeps `anthropic` disabled), and their `vision`, `task` and `designer` roles are pinned to their Cursor default model (under the Opus defaults, all three stay on Cursor Sonnet in `balanced`, and `task` does in `smart`) so the re-enabled provider cannot change them. The owner tested direct Anthropic responses separately. End-to-end failover from Cursor into Anthropic and on to Copilot, which Anthropic credential serves a request and billing to the Claude Enterprise seat are unverified: omp cannot pin the credential or billing route, and besides the stored `omp login anthropic` login a runtime `--api-key`, a `models.yml` key, `ANTHROPIC_*` environment variables or `.env` files can supply one. Check the Claude usage page to see where these requests bill.

**Deprecated on 2026-12-29** (owner direction: start deprecating Cursor): batch 1 `anthropic`, `gemini`, `hybrid-fast`, `hybrid-balanced` and `hybrid-smart`, and batch 2 `fast`, `balanced`, `smart` and `openai` moved to `omp/deprecated-presets/` in the repo and `~/.omp/presets-deprecated/` on this machine, and their named functions (`omp-fast`, `omp-balanced`, `omp-smart`, `omp-openai`, `omp-anthropic`, `omp-gemini`, `omp-hybrid-*`) were removed from `omp-presets.sh` (`ompp` is now documented for the active presets, though it can still open any overlay path present in `~/.omp/presets/`). They are no longer part of `manifest.txt` mirroring. The global `~/.omp/agent/config.yml` still contains Cursor roles, so `command omp` and non-interactive scripts still use Cursor until it is migrated too. Historical notes: the hybrid presets (added 2026-12-21) paired Cursor drivers/advisors with OpenCode Go subagents and utilities; `anthropic.yml` ran Claude models through Cursor (not the direct Anthropic account), whereas the direct Anthropic Enterprise presets are now `claude.yml` (`omp-claude`), `claude-cheap.yml` (`omp-claude-cheap`) and `claude-smart.yml` (`omp-claude-smart`). Those three use `anthropic/*` for every model role and chat fallback (`tier.anthropic: none` and `retry.usageAwareFallback: false` included; `tiny` local and `web` keyless DuckDuckGo). They enforce the `anthropic` **provider**, **not** Enterprise-account-only exclusivity: OMP cannot pin which Anthropic credential serves a request, so a second stored Anthropic OAuth login (for example a personal account), `--api-key`, `models.yml` or `ANTHROPIC_*` env keys could serve requests from the first call onward. Do not add a personal Anthropic login expecting these presets to stay on Enterprise; verify in the organization's Claude usage records whether usage bills to included seat quota or Claude Extra Usage.

For reference, all three `claude*` presets use **Sonnet, Opus and Fable only** (no Haiku in roles or fallback chains; `tiny` local, `web` keyless DuckDuckGo): `claude.yml` drives common work on Sonnet 5.6 `:medium` with Opus 5.6 `:high` planning/review and a Fable 5.2 `:medium` advisor; `claude-smart.yml` drives on Opus 5.6 `:high` with Fable 5.2 `:high` planning/slow and a Sonnet 5.6 `:high` advisor; `claude-cheap.yml` drives on Sonnet 5.6 `:low` with Sonnet 5.6 utilities and `:high` planning/review and advisor off (Fable is kept out of `cheap` for cost). Fable 5.2 lists $8/$40 per 1M on Anthropic (2× Opus 5.6, 4× Sonnet 5.6). Dropping Haiku raises per-token cost of small roles, and `cheap` quality/cost per completed long task at `:low` driver effort is unmeasured.

Machine-specific roles (for example `tiny: local/falcon-h1-90m`, which needs the local model) may need editing after a restore.

Use `omp-go commit [flags]` or `ompp go commit [flags]` for Go diffs; substitute `go-fast`, `go-smart`, `go-cheap` or another preset as needed. Put `commit` first and any flags after it. The optional zsh wrapper below passes `commit` through `PI_CONFIG_FILES` for this machine's `claude-cheap.yml` (because omp drops `--config` before `commit`), so interactive `omp commit` stays on the daily preset too. To activate updated named functions in an existing shell, run `source "$HOME/.omp/presets/omp-presets.sh"` (the shell removes deleted function definitions if you `unset -f omp-fast omp-balanced omp-smart omp-openai` or open a fresh shell).

### Optional: interactive `omp` default

By default, plain `omp` runs the global config, and only the named functions (`omp-go`, `ompp go`, …) add a preset. To make plain `omp` launch one preset in **interactive zsh only**, append this block to `~/.zshrc` after the `source` line above. It is a personal, per-machine choice: it is not in `omp-presets.sh`, so `omp-restore` never installs it and other machines keep the global default. This machine uses `claude-cheap` (`omp-claude-cheap`, direct Anthropic Sonnet 5.6 `:low` driver, advisor off, since 2026-12-29; `claude` earlier that day, `hybrid-smart` from 2026-12-21 until 2026-12-29, `go` from 2026-12-15, `hybrid-fast` earlier on 2026-12-21); put another preset name on the `local cfg=` line to change it.

```zsh
# Interactive `omp` launches one preset overlay. Named presets call `command omp` (no double overlay).
# Orca's shell integration redefines `omp` at the first prompt (after this file runs), so a one-shot
# preexec hook re-applies ours before the first command. Inside Orca, `omp` and `omp launch` go
# through Orca's __orca_omp (status extension) with the subcommand kept first, as Orca dispatches
# on $1. For commit, passes the preset through PI_CONFIG_FILES because omp drops --config before commit.
_omp_daily() {
  local cfg="$HOME/.omp/presets/claude-cheap.yml"
  if [[ ${1:-} == commit ]]; then
    # omp drops --config before commit; pass the overlay through PI_CONFIG_FILES instead
    PI_CONFIG_FILES="${PI_CONFIG_FILES:+$PI_CONFIG_FILES:}$cfg" command omp "$@"
  elif (( ! $+functions[__orca_omp] )); then
    command omp --config "$cfg" "$@"
  elif [[ ${1:-} == launch ]]; then
    __orca_omp launch --config "$cfg" "${@:2}"
  elif __orca_omp_should_skip_extension "${1:-}"; then
    command omp --config "$cfg" "$@"
  else
    __orca_omp --config "$cfg" "$@"
  fi
}
omp() { _omp_daily "$@"; }
_omp_daily_reclaim() {
  omp() { _omp_daily "$@"; }
  add-zsh-hook -d preexec _omp_daily_reclaim
}
autoload -Uz add-zsh-hook
add-zsh-hook preexec _omp_daily_reclaim
```

- **Bypass:** `command omp …` runs the global config (which still routes to Cursor until migrated); `omp-claude`, `omp-claude-cheap`, `omp-go-fast`, `ompp <name>` and the other named presets call `command omp` directly, so their overlay replaces the default instead of stacking on it.
- **Flags pass through:** `omp --model <selector>`, `--thinking <level>`, `-p` and the rest still apply on top of the preset.
- **Not affected:** scripts, `zsh -c`, cron and other users never read `~/.zshrc` interactively, so they keep the global config.
- **Check or remove:** open a new terminal; `bash ~/.claude/skills/omp-config-readme/scripts/overview.sh` prints the wired preset under "wiring". Delete the block to go back to the global default.

## Usage

### Save local changes (the normal direction)

Edit config, presets, or skills in place (or let omp change them), then:

```bash
omp-status                    # optional: what changed since the last sync (read-only)
omp-sync                      # copy in, secret-scan, commit "sync <date>", push
omp-sync "fast: composer-2.5" # same, with your own commit message
omp-sync --no-push            # commit locally only
```

`omp-sync` prints `no changes` and exits when the repo already matches.

### Bring repo changes back to the live files

Use this after editing in GitHub, on another machine, or to roll back:

```bash
omp-restore            # git pull --ff-only, preview, ask, apply
omp-restore --no-pull  # apply the current checkout (for example after `git checkout <commit> -- omp/`)
omp-restore -y         # skip the confirmation
```

Before changing anything, `omp-restore` copies each live path it is about to change into `~/.omp-config-helpers-backups/<timestamp>/` (outside `~/.claude/skills`, so backups are never loaded as duplicate skills).

Rolling back one file to an older version:

```bash
cd ~/github/luismoriguerra/omp-config-helpers
git log --oneline -- omp/presets/fast.yml
git checkout <commit> -- omp/presets/fast.yml
omp-restore --no-pull
omp-sync "revert fast preset"   # record the rollback
```

### Track another file or skill

Add a line to [`manifest.txt`](manifest.txt) (`<live path> <repo path>`), then run `omp-sync`. Directories need a trailing `/` on both sides; a single file must keep the same file name on both sides.

To stop tracking something, remove its line and delete its repo copy (`git rm -r <repo path>`), then commit. The live files are not touched.

## Example prompts

The skills run from `~/.claude/skills/`; this repo is their backup. Ask the agent in plain language; naming the skill makes the match certain.

### `omp-config-readme`: explain the setup (never changes anything)

- "Remind me how my omp setup works."
- "What's the difference between `omp-claude` and `omp-claude-cheap`?"
- "What does the `smol` role do, and when does omp use it?"
- "How do presets merge with my global `config.yml`?"
- "What does `prewalk` do in my balanced preset?"
- "Where do my fallback chains live, and what happens when Copilot is down?"
- "How do I create my own preset and run it with `ompp`?"

### `omp-config-audit`: check config and presets (report-only unless you say apply)

- "Audit my omp config."
- "Run omp-config-audit on the fast preset only and tell me what to change."
- "Is any of my config sending data outside Copilot and Cursor?"
- "Check whether my gemini preset is really Gemini-only."
- "Audit my config and propose the YAML to remove the Anthropic web fallback. Don't apply."
- "Apply the audit's proposed fix for the `web` chain, then run omp-sync."

### `omp-model-refresh`: new or changed models (report-only unless you say apply)

- "Refresh my omp models. What changed in the Copilot and Cursor catalogs?"
- "Gemini 4 Hydrogen just came out. Should any of my presets use it?"
- "Are there better models now for my fast preset? Benchmark the candidates."
- "Compare composer-2.5 and composer-2.5-fast for my `default` role."
- "Do a monthly model check and recommend role changes per preset."
- "Apply the recommended `fast.yml` changes, save the catalog snapshot, then omp-sync."

### This repo: `omp-sync`, `omp-status`, `omp-restore`

- "Run omp-status and tell me what changed since my last sync."
- "omp-sync with message 'smart: bump advisor to gpt-6.1-sol'."
- "Show the git history of my fast preset in omp-config-helpers."
- "Roll my fast preset back to its previous version using omp-config-helpers, then omp-sync the rollback."
- "Add my `disk-space-audit` skill to omp-config-helpers and sync it."
- "Set up omp-config-helpers on this new machine." (clone, `omp-restore`, `PATH`, re-login)

### Chained

- "Check for new models, audit my config against them, and give me one report. Don't change anything."
- "Apply the recommendations I approved: back up, edit, smoke-test, re-run the audit, then omp-sync."

### Notes

- Audit and refresh never change anything until you say "apply" with the exact change.
- After editing a skill, its `SKILL.md`, or a preset by hand, run `omp-sync`. The repo only updates when sync runs.
- To change a skill, edit it in `~/.claude/skills/<name>/`, not the repo copy: `omp-sync` copies from the live folder and overwrites the repo copy.

## Secret scanning

`omp-sync` runs `gitleaks git --pre-commit --staged` on every sync, using the default gitleaks rules ([`.gitleaks.toml`](.gitleaks.toml)). The rules look for real credential shapes (API key formats, high-entropy values), not words, so settings such as `maxTokens` or `--max-tokens` do not trigger it.

If it blocks a sync, nothing is committed and the staged changes are unstaged:

- **Real secret:** remove it from the live file, then rerun `omp-sync`.
- **False positive:** copy the `Fingerprint:` line from the report into [`.gitleaksignore`](.gitleaksignore), then rerun `omp-sync`. Fingerprints pin one finding at one location, so the allowlist never hides a different secret.

## Layout

```
bin/omp-sync         live -> repo, scan, commit, push
bin/omp-status       read-only drift check (exit 1 when live differs from repo)
bin/omp-restore      repo -> live, with preview, confirmation and backups in ~/.omp-config-helpers-backups/
bin/lib.sh           shared manifest parsing and the rsync wrapper
manifest.txt         what is tracked
rsync-exclude.txt    never copied in either direction
.gitleaks.toml       secret scan rules (gitleaks defaults)
.gitleaksignore      reviewed false positives, by fingerprint
omp/                 snapshot of ~/.omp config and presets
skills/              snapshot of custom omp skills
tests/               offline checks of the preset helper: python3 tests/test_omp_presets.py
```
