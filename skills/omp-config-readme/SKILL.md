---
name: omp-config-readme
description: >-
  Teaches and explains Luis's omp (Oh My Pi) model setup on demand: model roles,
  presets (omp-claude, omp-claude-cheap, omp-claude-smart, omp-go, omp-go-fast,
  omp-go-smart, omp-go-cheap, ompp; deprecated: omp-fast, omp-balanced, omp-smart, omp-openai and earlier batch), config layers and merge
  rules, fallback chains, advisor, prewalk, provider boundary, and the
  omp-config-audit / omp-model-refresh skills. Use when the user asks how
  something in their omp config works, what a role or setting means, how to use
  a preset or skill, where a file lives, or "remind me how my omp setup works".
  Explain-only; route changes to omp-config-audit or omp-model-refresh.
---

# omp config readme

Answer questions about the omp model setup, and teach the concepts behind it.

## How to answer

1. **Find the topic** in `reference.md` (same directory) and read only the sections you need:
   1. big picture
   2. files
   3. daily use
   4. concepts (roles, selectors, merge rules, profiles vs overlays, fallback chains, advisor, prewalk, boundary)
   5. how-to recipes
   6. gotchas
   7. why the setup looks like this
   8. sources
2. **Get live values** whenever the answer involves what is configured *now* (which model a role or preset uses, settings, wiring, snapshot age):
   ```bash
   bash ~/.claude/skills/omp-config-readme/scripts/overview.sh
   ```
   Never state current models from memory or from section 7, which is a dated history.
3. **Answer short and concretely.** Use the user's actual commands and paths, plus one example. For "how does X work", give the rule, then what it means in this setup.
4. **Route actions.** This skill only explains.
   - Evaluate or fix the config: the `omp-config-audit` skill.
   - Find newer or better models: the `omp-model-refresh` skill.
   - When the user asks how to use those skills, use reference §5 and their own `SKILL.md`.

## Quick answers

- **"Which preset should I use?"** Active presets are the direct-Anthropic `claude*` suite (`omp-claude` for common work: Sonnet 5.6 `:medium` driver, Opus 5.6 plan/review, Fable 5.2 advisor; `omp-claude-smart`: Opus 5.6 `:high` driver, Fable 5.2 `:high` plan/slow, Sonnet advisor; `omp-claude-cheap`: Sonnet 5.6 `:low` driver/utilities, advisor off, cheapest list rates of the three) and the OpenCode Go suite (`omp-go` everyday Go: DeepSeek V4.1 Flash driver, Kimi K3.2 Flash plan/review, Ember advisor; `omp-go-fast` speed pick with DeepSeek Flash FAST `:high` driving — heavy on shared Go allowance; `omp-go-smart` Kimi K3.1 Pro `:high` driving; `omp-go-cheap` low-burn Go long-process option). All `claude*` presets use Sonnet, Opus and Fable only (no Haiku; `omp-claude-cheap` uses Sonnet and Opus). Plain interactive `omp` on this machine launches `omp-claude-cheap`. `fast`, `balanced`, `smart`, `openai`, `anthropic`, `gemini` and `hybrid-*` are all deprecated since 2026-12-29 (archived in `omp/deprecated-presets/` and `~/.omp/presets-deprecated/`, wrappers removed); §7 holds their historical races.
- **"What does plain `omp` launch?"** In interactive zsh on this machine, `claude-cheap` (`omp-claude-cheap`, direct `anthropic` provider Sonnet 5.6 `:low` driver, advisor off, no Haiku, since 2026-12-29; previously `claude` earlier that day and `hybrid-smart` until then). Without the wrapper, or with `command omp` or scripts, the global config runs — and the global config still routes chat roles to Cursor with `anthropic` disabled. `overview.sh` prints the wiring. See reference §3 "Interactive default".
- **"Cursor or Copilot?"** Only the global config (`command omp`, scripts) still routes chat to Cursor by default among the maintained entry points: all named Cursor-based presets (`fast`, `balanced`, `smart`, `openai`, `anthropic`, `gemini`, `hybrid-*`) were deprecated 2026-12-29. The Go presets use OpenCode Go and disable Cursor and Copilot; the `claude*` presets use direct `anthropic` and disable Cursor, Copilot, OpenCode Go and other non-Anthropic LLM providers. Interactive `omp commit` is routed through `PI_CONFIG_FILES` by the daily `_omp_daily` wrapper (so it also uses `claude-cheap`, not the global Cursor Haiku role).
- **"What model am I on?"** Inside a session, `/model` → Roles. From the shell, run `overview.sh`.
- **"Why didn't my change apply?"** Running sessions don't reload presets, a project `.omp/config.yml` may override, or `omp config get` was used with `--config`, which it ignores. See reference §6.
- **"Is my code staying within GitHub and Cursor?"** On plain interactive `omp` (wired to `claude-cheap.yml`), `omp-claude*` and the Go presets: **no** — `claude*` sends model traffic directly to the `anthropic` provider and the Go presets send it to `opencode-go` (`tiny` local and `web` DuckDuckGo in both). Only `command omp`, scripts and non-interactive shells use the global config, which still points to Cursor (with `anthropic` disabled). Also, `claude*` enforces only the `anthropic` provider, not a specific Anthropic account. See reference §4 (Provider boundary), and run the audit.
