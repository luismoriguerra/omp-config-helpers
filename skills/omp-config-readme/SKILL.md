---
name: omp-config-readme
description: >-
  Teaches and explains Luis's omp (Oh My Pi) model setup on demand: model roles,
  presets (omp-claude, omp-claude-cheap, omp-claude-smart, omp-fast, omp-smart, omp-balanced, omp-openai, omp-go, omp-go-fast,
  omp-go-smart, omp-go-cheap, ompp), config layers and merge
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

- **"Which preset should I use?"** Answer from reference §3 "Which preset when". In short: the global config (`omp`; `command omp` where plain interactive `omp` is wired to a preset, which on this machine is `omp-claude` (direct Anthropic Enterprise Sonnet 5.6 since 2026-12-29, formerly `omp-hybrid-smart`), see reference §3 "Interactive default") by default, or `omp-claude` / `omp-claude-cheap` / `omp-claude-smart` for direct Anthropic runs (Sonnet/Opus/Fable only, no Haiku), `omp-fast` for near-`omp-smart` quality, measured faster than `omp-balanced` in the 2026-12-15 full-preset race (cost no object; GPT-6.3 Astra fast-tier driver with an Opus advisor, Opus on plan/slow, so plan-mode review is same-family), `omp-smart` for hard or risky work, `omp-balanced` for planned mechanical changes (Opus 5.6 `:low` until the first edit, then Ember 1.1, since 2026-12-22), and `omp-anthropic` / `omp-openai` / `omp-gemini` to switch model family (second opinion, quota or outage). `omp-gemini` runs Hydrogen `:high` with Carbon planning and review and a non-blocking Neon advisor; its default was about 5× slower than `omp-balanced`'s default at the time (Sonnet 5.5) in the §7 race. `omp-openai` runs GPT-6.2-sol `:medium` with GPT-6.2-astra planning, review and advisor, 1M context on its Cursor selectors; its default was about 2× slower than that Sonnet in the 2026-11-25 race. `omp-go` is for OpenCode Go ($10 plan): DeepSeek V4.1 Flash drives, Kimi K3.2 Flash plans and reviews (since 2026-12-28), and the shared Go allowance, not list price, sets the limit. `omp-go-fast` is the Go speed pick: `omp-go` with DeepSeek V4.1 Flash FAST `:high` driving (since 2026-12-21) and a HY4 Flash advisor. FAST took 209.64 s against 1084.01 s for its old Flash `:max` driver in a small driver-only race, at an estimated 0.181% of the shared monthly allowance per task against 0.027% (reference §7). `omp-go-smart` is `omp-go` with Kimi K3.1 Pro driving, planning and reviewing: in the 2026-12-03 race it finished 1.8–3× faster with the same hidden-test score, at 12–14× the allowance per task. `omp-hybrid-fast`, `omp-hybrid-balanced` and `omp-hybrid-smart` (opt-in, since 2026-12-21) keep the matching preset's Cursor driver, planner and advisor but move subagent and utility work to OpenCode Go, with no Copilot at all; not raced (reference §3 "Hybrid presets").
- **"What does plain `omp` launch?"** In interactive zsh, whatever preset the optional `~/.zshrc` wrapper names (on this machine `claude`, i.e. `omp-claude` with Anthropic Enterprise Sonnet 5.6 `:medium` Fable 5.2 advisor (Sonnet/Opus/Fable only) since 2026-12-29; formerly `hybrid-smart`); without it, the global config. `command omp`, scripts and named presets bypass the wrapper. `overview.sh` prints it under "wiring". See reference §3 "Interactive default".
- **"Cursor or Copilot?"** Since 2026-12-17 every chat role of the global config and of the fast, smart, balanced and openai presets runs on Cursor (anthropic and gemini were deprecated 2026-12-29) first, with the same model on Copilot as a fallback (reference §3 "Cursor first, Copilot fallback"); the Go presets disable both, including for `omp-go commit`; plain interactive `omp commit` is routed through `PI_CONFIG_FILES` by the daily `_omp_daily` wrapper (reference §6; before 2026-12-29 it bypassed the preset). Since 2026-12-18 `omp-fast`, `omp-balanced` and `omp-smart` run Cursor, then Claude on Anthropic as the first fallback, then Copilot last; the owner tested direct Anthropic responses separately, but end-to-end failover, which Anthropic credential serves it and Enterprise billing are unverified (check the Claude usage page; reference §3 "Anthropic first fallback"). Configured order, not an observed failover; cooldowns, usage-aware switching and long usage limits can skip entries at runtime. The hybrid presets use neither Copilot route: Cursor, then Anthropic, then Go for Cursor roles, and Go, then Cursor for Go roles.
- **"What model am I on?"** Inside a session, `/model` → Roles. From the shell, run `overview.sh`.
- **"Why didn't my change apply?"** Running sessions don't reload presets, a project `.omp/config.yml` may override, or `omp config get` was used with `--config`, which it ignores. See reference §6.
- **"Is my code staying within GitHub and Cursor?"** Only on `omp-fast`/`omp-balanced`/`omp-smart`/`omp-openai` and the global config: the global `disabledProviders` disables `anthropic`, `opencode-zen` and `google-antigravity`, but `openrouter`, `nace` and `opencode-go` stay selectable outside the Go presets, and the `web` chain reaches other vendors. Since 2026-12-18 the fast, balanced and smart Anthropic fallback re-enables `anthropic` in those three presets only. Plain interactive `omp` (wired to `claude.yml`) and `omp-claude*` send all model traffic directly to `anthropic` (`tiny` local, `web` DuckDuckGo), not GitHub or Cursor. See reference §4 (Provider boundary), and run the audit.
