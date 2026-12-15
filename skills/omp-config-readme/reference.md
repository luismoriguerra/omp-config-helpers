# omp model setup — reference

Teaching material for Luis's omp (Oh My Pi) model setup. For **current values** (which model a role uses right now), run `scripts/overview.sh`. Do not quote models from this file as current; sections marked "as of" are history.

---

## 1. The big picture

```mermaid
flowchart LR
  A[built-in defaults] --> B[global<br/>~/.omp/agent/config.yml]
  B --> C[project<br/>&lt;repo&gt;/.omp/config.yml]
  C --> D[PI_CONFIG_FILES overlays]
  D --> E[--config overlays<br/>= presets]
  E --> F[CLI flags<br/>--model, --smol, --thinking]
```

Later layers win. A preset is just a `--config` overlay on top of the global config. Login, sessions and every key the preset does not set are shared with plain `omp`.

## 2. Files

| Path | What |
|---|---|
| `~/.omp/agent/config.yml` | Global config: roles, fallback chains, advisor, prewalk |
| `~/.omp/agent/config.yml.bak-*` | Backups taken before edits |
| `~/.omp/presets/fast.yml`, `smart.yml`, `balanced.yml`, `anthropic.yml`, `openai.yml`, `gemini.yml`, `go.yml`, `go-fast.yml`, `go-smart.yml` | Preset overlays |
| `~/.omp/presets/omp-presets.sh` | Shell functions `omp-fast`, `omp-smart`, `omp-balanced`, `omp-anthropic`, `omp-openai`, `omp-gemini`, `omp-go`, `omp-go-fast`, `omp-go-smart`, `ompp <name>` |
| `~/.zshrc` | Last lines `source` the functions file; optionally wrap interactive plain `omp` in a preset (on this machine `go`, see §3 "Interactive default") |
| `~/.omp/presets/catalog-snapshot.json` | Model-catalog baseline for `omp-model-refresh` |
| `~/.claude/skills/omp-config-audit/` | Audit skill and `scripts/audit.py` |
| `~/.claude/skills/omp-model-refresh/` | Refresh skill and `scripts/catalog_diff.py` |
| `~/.claude/skills/omp-config-readme/` | This skill |

## 3. Daily use

```sh
omp                      # global config, or a preset where the optional interactive default is wired (on this machine: go)
command omp              # always the global config: bypasses any shell wrapper
omp-fast                 # near-smart quality, faster default model than balanced's: Cursor Opus 5.5 fast tier, GPT-6.2-sol advisor
omp-smart                # hard problems: Opus xhigh default, Fable 5.2 for slow/plan, GPT advisor
omp-balanced             # general work: Sonnet medium + Opus planning + GPT advisor
omp-anthropic            # Claude-only coding: Sonnet medium throughout + Opus planning/review/advisor
omp-openai               # GPT-only coding: GPT-6.2-sol medium throughout + GPT-6.2-astra planning/review/advisor
omp-gemini               # Gemini-only coding: Gemini 4 Hydrogen high driver + Gemini 4 Carbon planning/review + Gemini 4 Neon advisor
omp-go                   # OpenCode Go-only ($10 plan): DeepSeek V4.1 Flash driver + Kimi K3.1 Pro planning/review + HY4 Flash advisor
omp-go-fast              # OpenCode Go-only, explicit :max variant: same as omp-go with DeepSeek V4.1 Flash :max
omp-go-smart             # OpenCode Go-only, smart variant: Kimi K3.1 Pro driver too; ~12x the allowance per task of omp-go
ompp <name>              # any ~/.omp/presets/<name>.yml
omp-smart -p "question"  # every omp flag passes through
omp-fast --resume        # sessions are shared across presets
```

- **Presets apply at launch.** You cannot switch presets inside a running session. Inside a session, `/model` (or `Alt+M`) → **Roles** shows the effective models, `Ctrl+P` cycles `smol → default → slow`, and `/switch` changes the model for that session only.
- **New terminal needed.** Open one, or run `source ~/.zshrc`, after editing the functions file.

### Interactive default (optional, per machine)

A `~/.zshrc` wrapper can make plain `omp` launch one preset overlay in interactive zsh. On this machine it launches `go` (`omp-go`, DeepSeek V4.1 Flash `:high`); before 2026-12-15 it launched `go-fast`. The README section "Optional: interactive `omp` default" has the exact snippet. It is not part of `omp-presets.sh`, so `omp-restore` never installs it.

- **Scope:** interactive zsh only. Scripts, `zsh -c`, cron and other users still run the binary with the global config.
- **Bypass:** `command omp …` (global config), or any named preset (`omp-fast`, `omp-go-fast`, `ompp <name>`): those call `command omp` directly, so overlays never stack.
- **Flags pass through:** `omp --model <selector>`, `--thinking`, `-p` and the rest work as usual; CLI flags are the last layer (§1).
- **Orca:** Orca's shell integration redefines `omp` at the first prompt. A one-shot preexec hook puts the wrapper back before the first command, and the wrapper routes `omp` and `omp launch` through Orca's `__orca_omp` with `launch` kept first.
- **Check:** `bash ~/.claude/skills/omp-config-readme/scripts/overview.sh` prints the wired preset under "wiring".
- **Change or remove:** edit the `local cfg=` line in the wrapper, or delete the block, then open a new terminal.

### Which preset when

Inferred from each preset's models, effort, advisor and prewalk settings, plus catalog list prices (2026-11-04; GPT-6.2 and Cursor Opus fast tier 2026-11-25; Go 2026-12-02; Cursor Opus 1M fast tier 2026-12-10). Speed was measured only for the fast, gemini, openai and go-smart picks (real-task races), the go, go-fast and go-smart defaults (a 2026-12-14 driver-only race and a 256-token bench), and `omp-balanced`'s smol/prewalk path (a 2026-12-10 A/B, 96/96 tests for both configs) (§7). The hidden-test races in §7 barely separated the models (one Sonnet run missed 2 of 35 tests; every config scored 62/62 in the 2026-11-25 race, every Go run passed in the 2026-12-03 race, the 2026-12-04 Go runs completed 11/12 with one 600 s timeout, every config scored 62/62 in the 2026-12-10 fast race, and every Go driver passed 250/250 checks in the 2026-12-14 race), so treat quality judgments as [INFERENCE].

| Command | Use it for | Avoid it for | Main cost per turn (list in/out per 1M) |
|---|---|---|---|
| `omp` | Default daily work in any repo: features, normal bugs, reviews. Fable 5.2 `:medium` default, Opus plans, Haiku utility work, cross-family GPT-6.2-sol advisor, GPT-6.2-astra review roles. | Security-sensitive work: Fable blocks high-risk cyber requests (see `omp-smart`); use `omp-openai`. | Fable 8/40 + GPT-6.2-sol advisor 2/10 |
| `omp-fast` | Real work where you want quality close to `omp-smart` with a default model measured faster than `omp-balanced`'s (default-model race, see §7): Cursor Opus 5.5 1M fast tier (`claude-opus-5-5-1m-fast`) at `:medium`, `:high` for plan/slow, Copilot Sonnet 5.5 1M `:low` utility roles, non-blocking GPT-6.2-sol advisor. | Cost-sensitive sessions: Opus fast tier is the priciest per run (2026-12-10 race: $0.39–$0.58 per run, dominated by Cursor's 12–20K wrapper tokens). Security-sensitive work, as with `omp-smart`: use `omp-openai`. | Cursor Opus 1M fast tier 8/40 (same as the non-1M fast tier, catalog 2026-12-10) + GPT-6.2-sol advisor 2/10 |
| `omp-smart` | Hard bugs, migrations, architecture, unfamiliar large codebases. Opus `:xhigh` for main work; Fable 5.2 `:xhigh` on slow and plan. **Not for security-sensitive work:** Fable blocks high-risk cyber requests and Opus 4.8 answers them upstream, outside the Opus 5.5 fallback chain (Copilot behavior unverified). Use `omp-openai` for security review. | Routine work: slowest preset, and the advisor can pause turns for up to 30 s. | Opus 4/20 default; Fable 8/40 on slow/plan; GPT-6.2-astra advisor 8/40 |
| `omp-balanced` | Planned multi-file changes whose execution is mechanical: call-site updates, tests, boilerplate. Sonnet plans; Ember 1.1 on Cursor implements after the first edit. | Iterative debugging, where each result changes the plan. Start such sessions with `omp-balanced --no-prewalk`, or use `omp` or `omp-smart`. | Sonnet 2/10, then Ember 1.1 `:low` (Cursor lists it free today; paid price unverified) after the handoff + GPT advisor 2/10 |
| `omp-anthropic` | Claude-only sessions: comparing vendors, Claude-tuned prompts or skills, or when Copilot GPT quota is exhausted. Sonnet `:medium` throughout. | Wanting a cross-family second opinion: the reviewer is Opus, the same family. | Sonnet 2/10 + Opus advisor 4/20 |
| `omp-openai` | GPT-only sessions: a second attempt when Claude gets stuck, comparing vendors, or when Copilot Claude quota is exhausted. | Long or cost-sensitive sessions: the GPT-6.2-astra advisor (8/40) reviews every turn. | GPT-6.2-sol 2/10 + GPT-6.2-astra advisor 8/40 |
| `omp-gemini` | Gemini-only sessions: a third-family second opinion, or when Copilot Claude and GPT quota are exhausted. Hydrogen `:high` codes, Carbon `:high` plans and reviews, non-blocking Neon advisor. Prices as of 2026-12-02. | Speed-sensitive work: in the default-model race (§7) Hydrogen `:high` averaged 224 s against 42 s for `omp-balanced`'s Sonnet `:medium`. Gemini code quality beyond that task is unverified. | Hydrogen 1.5/7.5 + Neon advisor 3/15; Carbon 4/20 on plan and review (since 2026-11-30) |
| `omp-go` | Everyday Go work and long, high-volume sessions on a $10 OpenCode Go plan (the interactive `omp` default on this machine): DeepSeek V4.1 Flash `:high` drives (1M context, about 45K requests/month at 100K context), Kimi K3.1 Pro `:high` plans and reviews, HY4 Flash `:low` runs `smol`, a HY4 Flash advisor reviews without blocking. Prewalk off. Prices and limits as of 2026-12-02. | Work that needs top Claude or GPT quality (Go has no Sonnet or Opus; Haiku 5.5 only). In the 2026-12-03 race (§7) its default passed every hidden test but took 1.8–3× as long as `omp-go-smart`'s; 2.26× as long in total in the 2026-12-14 driver-only race. | DeepSeek Flash 0.15/0.6 (cache read 0.003); Kimi 2/10 on plan and review; Haiku 0.1/0.5 on `fast`, `commit`, `memory`, `widget` |
| `omp-go-fast` | Explicitly trying `omp-go`'s DeepSeek driver at `:max`, which won only short 256-token bench medians (2026-12-04 and 2026-12-14, §7). Kimi K3.1 Pro `:high` still plans and reviews, HY4 Flash advises, prewalk off. | Speed: in the 2026-12-14 driver-only race `:max` took 1323.40 s in total against 980.73 s for `omp-go`'s `:high`, lost 3 of 4 coding comparisons and used about 42% more allowance. `omp-go-smart`/Kimi quality. Work that needs top Claude or GPT quality. | DeepSeek Flash 0.15/0.6 (cache read 0.003); Kimi 2/10 on plan and review; Haiku 0.1/0.5 on `fast`, `commit`, `memory`, `widget` |
| `omp-go-smart` | Harder or time-sensitive work on the Go plan: `omp-go` with Kimi K3.1 Pro `:high` as the driver too (fallback GLM-5.3). In the 2026-12-03 race (§7) it finished tasks 1.8–3× faster than `omp-go`'s default with the same hidden-test score. | Long or high-volume sessions: 0.34–0.74% of the monthly Go allowance per raced task, 12–14× `omp-go`, about 27–58 such tasks per 5-hour window. | Kimi 2/10 (cache read 0.2) on every main role; HY4 Flash advisor 0.07/0.281 |

Rules of thumb:
- **Start with the global config** (`omp`, or `command omp` where plain `omp` is wired to a preset, §3). Escalate to `omp-smart` when a task resists two attempts or touches security, data or migrations. Use `omp-fast` when you want near-`omp-smart` quality with shorter turns and cost doesn't matter.
- **Use `omp-balanced` when the plan is the hard part,** not the edits. For a task you already know is debugging, launch with `omp-balanced --no-prewalk`. If a running session has already handed off to Ember 1.1 and turns into debugging, `--no-prewalk` can't help, because it's a launch flag. Switch back yourself with `/switch` (this session only) or `/model`, and pick Sonnet or Opus.
- **Use the vendor presets to switch model family:** for a second opinion on a stuck task, or around a quota or outage on one family. Every preset falls back to Cursor for its own roles; `omp-smart` ends its `default`, `slow` and `plan` chains with a Copilot GPT model, so an Anthropic refusal or a Cursor outage still has a fallback.
- **Treat `omp-gemini` as a slower second opinion, not a speed pick.** Hydrogen `:high` drives, Carbon `:high` plans and reviews, and a Neon advisor reviews every turn without pausing Hydrogen. Its default averaged 224 s on the §7 race task against 42 s for `omp-balanced`'s Sonnet.
- **`omp-go`, `omp-go-fast` and `omp-go-smart` are limited by the Go allowance, not by list price.** All Go models share one allowance (5-hour limit 20%, weekly 50% of the month). A model's monthly limit is not a separate budget: it sets how fast that model uses the shared allowance (a request costing $X on a model with a $C limit uses X/C of the month). So `omp-go` keeps the high-volume roles on DeepSeek V4.1 Flash and HY4 Flash ($100 limits) and uses Kimi K3.1 Pro ($60) only to plan and review; `omp-go-smart` spends about 12–14× more per task to drive with Kimi. Start with `omp-go`, and switch to `omp-go-smart` when a task resists or you want shorter turns. `omp-go-fast` stays an explicit `:max` option, not a speed pick: in the 2026-12-14 driver-only race it took 1323.40 s in total against 980.73 s for `:high` and lost 3 of 4 coding comparisons, after mixed wall-clock in the 2026-12-04 runs. When the allowance is spent every Go model fails: turn on Extra Usage on the Go console page or switch preset. DeepSeek needs Region = Global in the Go privacy settings.
- **Use `omp-openai` for security review or a GPT-only second attempt, not for speed.** GPT-6.2-sol `:medium` drives; GPT-6.2-astra plans, reviews and advises on every turn. Its main models top out at 1.05M context on Copilot (`gpt-6.2-sol` and `gpt-6.2-astra`), slightly above the 1M Claude `-1m` defaults. Its default averaged 80.7 s on the 2026-11-25 race task (§7) against 36.5 s for `omp-balanced`'s Sonnet.
- **List prices may not match subscription billing.** Copilot and Cursor plans can charge differently.

## 4. Concepts

### Model roles
A role names the kind of work. omp picks the model assigned to that role.

| Role | Work |
|---|---|
| `default` | main session |
| `smol` | fast, cheap utility work; prewalk handoff target |
| `slow` | thorough reasoning |
| `plan` | plan mode |
| `vision` | image inspection |
| `commit` | commit messages |
| `tiny` | titles, small classifications, memory support |
| `task` | subagents with no model of their own |
| `advisor` | second model that reviews the main agent |
| `designer` | designer subagent |
| `web`, `image`, `speech`, `dictation`, `judge` | **model-kind** roles: search runners, image generation and similar |

Extensions add custom roles. In this setup those are `code-review`, `pr-fixes`, `fast`, `memory` and `widget`.

**An unset role auto-resolves** from any available, authenticated model. Auto choices change when credentials or the catalog change, so pin any role whose behavior must stay stable.

### Selectors and thinking levels
- The format is `provider/model-id:level`, where level is one of `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max` or `auto`. omp clamps a level the model doesn't support.
- IDs differ by provider. Copilot uses dots (`github-copilot/claude-haiku-5.5`) and Cursor uses dashes (`cursor/claude-haiku-5-5`). Copy IDs from `omp models <provider>` or `omp models find <text>`.
- Since omp v18.14.0, a provider-qualified selector must match exactly. Near misses fail rather than picking a sibling model.
- `-1m` variants have a 1M-token context. Cursor `-fast` variants are fast-mode tiers and are premium-priced.
- Role aliases: `"@default"`, `"@slow"` and so on reuse another role.

### Merge rules
- **Mappings deep-merge:** `modelRoles` and `retry.fallbackChains`. A preset inherits every role and chain it does not set.
- **Scalars and arrays replace.** A preset or project `disabledProviders: [x]` throws away the global list.

### Profiles vs overlays (why the presets are overlays)
- `--profile <name>` replaces the global scope and isolates auth, sessions and caches, so each profile needs its own login. Exported API-key environment variables still leak in.
- `--config <file>` adds a read-only layer on top of your normal setup, with the same logins and sessions. This is what the presets use.

### Fallback chains (`retry.fallbackChains`)
- When a model fails (quota, outage), omp walks the chain for that role, in order.
- The `default` chain is **also used by every chat role without its own chain**. Give each role a same-class chain (Haiku to Haiku, Opus to Opus) so a failure doesn't silently upgrade or downgrade the model.
- An explicit `[]` means no fallback for that role.
- Model-kind roles (`web` and the others) never use `default`.
- Recovery is not a boundary: entries still pass through `disabledProviders`.

### Advisor
- A second model reviews prompts, agent output, reasoning and tool results, so it is a **data-egress path** to its provider.
- Prefer a different model family from `default` for an independent review.
- `advisor.syncBacklog`: `"off"` never waits. `"1"`, `"3"` or `"5"` pause the main agent for up to 30 s when review falls that many turns behind.
- `WATCHDOG.yml` rosters can add advisors with their own models. In a session, `/advisor status` shows the models actually in use.

### Prewalk
`prewalk.enabled: true` arms a one-time handoff. Once the model has made a todo list and finished its first file edit, omp switches the session to `@smol` **for the rest of the session**, including later debugging and tests. It saves cost only when `smol` is smaller than `default`, and it trades away quality. The docs recommend keeping the capable model for debugging, security-sensitive work, and changes with hidden invariants.
- Per session, at launch: `--no-prewalk` skips the handoff, and `--prewalk` or `--prewalk-into <model>` arms it. Inside a running session, `/prewalk` arms it. Nothing undoes a handoff that already happened: pick the model again with `/switch` or `/model`.
- On omp 18.13.3 the target is always `@smol`. A `prewalk.into` setting arrived in v18.14.0.
- In this setup: off in global, fast and smart; on in balanced (Sonnet → Ember 1.1 `:low`).

### Provider boundary
- Roles are **preferences**, not an allowlist.
- `disabledProviders` is the only boundary. It is checked before credentials and is a denylist you have to keep complete.
- `enabledProviders` controls discovery sources (rules and skills), not models.
- `omp models --kind all` lists everything selectable, including `web` search runners and `local` on-device models.
- An allowed provider ID doesn't say which server receives requests, because `models.yml` `baseUrl` overrides can redirect it.

## 5. How to…

| Goal | Do |
|---|---|
| See what's configured now | `bash ~/.claude/skills/omp-config-readme/scripts/overview.sh` |
| See one preset's merged roles | `PI_CONFIG_FILES=~/.omp/presets/smart.yml omp config get modelRoles` (note: `omp config get` **ignores** `--config`) |
| Check which model really answers | `cd /tmp; omp-fast -p --no-session --mode json "reply with the single word ok" \| grep -o -E '"(provider\|model)":"[^"]+"' \| sort \| uniq -c` |
| Add a preset | Create `~/.omp/presets/<name>.yml` with only the keys to change, then run `ompp <name>`. The audit picks it up. |
| Change a role | Ask for **omp-config-audit**, or edit the YAML, then run the audit script |
| Find better or new models | Ask for **omp-model-refresh** |
| Compare model speed | `omp bench a b --runs 3 --max-tokens 256 --par 1 --prompt "…"`. Compare within one provider only. |
| Enforce GitHub + Cursor only | Add `disabledProviders` listing every other provider from `omp models --kind all`, and give `web` and `image` an in-policy model or disable them |
| Roll back the global config | `cp ~/.omp/agent/config.yml.bak-20261104 ~/.omp/agent/config.yml` |
| Change the provider policy for the skills | `export OMP_ALLOWED_PROVIDERS=github-copilot,cursor` (or `--allowed`) |

## 6. Gotchas

- **`omp config get` ignores `--config`.** Use `PI_CONFIG_FILES` to inspect a preset.
- **Overlays are strict.** Bad YAML or a missing preset file stops omp at startup. The global config is different: broken YAML is moved to a `.broken-*` backup.
- **Running sessions don't pick up edits** to presets. Start a new session.
- **Project layer.** A repo's `.omp/config.yml` sits between global and the preset. Run checks from `/tmp` to exclude it.
- **Cursor benchmarks.** Cursor requests carry about 12–20K wrapper tokens and ignored `--max-tokens` in testing, so TTFT and cost per run aren't comparable with Copilot.
- **Bench measures speed and cost, not code quality.**
- **Same model in two roles.** `smol` or `advisor` equal to `default` gains nothing.
- **Unused providers.** An entry for a provider you aren't logged into is skipped silently. The audit reports it.

## 7. Why the setup looks like this (as of 2026-11-04)

- **Global (roles refreshed 2026-11-25):** Fable 5.2 `:medium` `default`, Opus 5.5 1m `slow` (`:high`) and `plan` (`:max`), Haiku 5.5 for `smol`, `memory`, `widget`, `commit` and `fast`, `tiny` on local `falcon-h1-90m`, a GPT-6.2-sol `:high` advisor (different family) and GPT-6.2-astra `:max` review roles. On 2026-11-25 the advisor moved from GPT-6.1-sol (same list price, 2/10) and the review roles from GPT-6-astra (8/40 vs 10/50); GPT-6.2-astra was 400K context then, against 1.05M for GPT-6-astra; Copilot raised both GPT-6.2 models to 1.05M in its 2026-12-04 catalog, above Fable's 1M. Fallbacks go to Cursor: Sonnet 5.5 1m `:high` for `default` (Cursor has no Fable, so a failure steps down a class), Opus for `slow`, `plan` and the advisor, Haiku for the small roles; the review roles and `tiny` have `[]`. `syncBacklog` is `"off"`. Prewalk is **off**: with `smol` on Haiku it would hand everyday sessions to Haiku after the first edit. Use `omp --prewalk` when you want that.
- **fast (reworked 2026-11-18):** the goal changed from cheapest-and-fastest to quality close to smart with a faster default model than balanced's, cost not a constraint. A real-task race of **default models only** (each run with `--model` on top of the global config, not the full presets; 2 runs each; spec-only task graded by 15 hidden tests, which every config passed) measured Cursor `claude-opus-5-5-fast:medium` at 28.1 s mean against 33.6 s for balanced's default Sonnet 5.5 1m `:medium`, 67.4 s for smart's default Opus 5.5 1m `:xhigh`, and 35.9 s for the old Composer 2.5 `:low` default. Full-preset behavior was not raced: balanced's prewalk handoff to Haiku after the first edit, and each preset's advisor settings, were not exercised. `gpt-6.2-astra` was slower than balanced's default in the agent loop (easy task 29.9 s `:medium` vs 20.2 s), despite ranking well on third-party indexes. `claude-opus-5-5-1m-fast` `:high` takes plan and slow, Copilot `claude-sonnet-5.5-1m:low` the utility roles, and a `gpt-6.2-sol:medium` advisor runs with `syncBacklog: "off"`. Prewalk stays off. Fallbacks go to Copilot Opus 5.5 1M, keeping the model family and context through a Cursor outage; its speed in this preset is not measured. That fast-tier Opus matches standard Opus quality is [INFERENCE]. **2026-12-10:** the default, plan and slow roles moved to the 1M fast selector and smol/fast to the 1M Sonnet selector. Evidence is a 3-run short single-turn bench plus the same spec-only real-task race as the 2026-11-25 races (62 hidden tests, default models only over the global config, 3 interleaved runs each): incumbent `claude-opus-5-5-fast:medium` scored 62/62 three times in 51.7 s mean (48.8/44.9/61.4) and candidate `claude-opus-5-5-1m-fast:medium` scored 62/62 three times in 53.8 s mean (51.6/49.4/60.4), no material slowdown; references `sonnet-5.5-1m:medium` scored 62/62 in 45.4 s mean and `opus-5.5-1m:xhigh` 62/62 in 231.2 s mean. Bench: incumbent 13.43 s / 170 tok/s against 11.53 s / 195 tok/s for the 1M variant, and 11.46 s / 168 tok/s against 11.10 s / 172 tok/s for the Sonnets. **No cost win:** actual output was 2,123–2,339 tokens despite the 256 request cap, one $0.315 incumbent run drove its mean (others $0.115/$0.121), median cost was ~$0.121 vs ~$0.119, and race cost medians ($0.577 vs $0.405) move with Cursor wrapper-token counts at the same list price. No long-context behavior was measured, and advisor spend was not captured.
- **smart:** Opus 5.5 1m on Copilot, which has 128K max output against 64K on Cursor. Cursor now lists GPT-6.x selectors too, including `cursor/gpt-6.2-sol-1m` and `cursor/gpt-6.2-astra-1m`, but they are 0/0 (unpriced) and live access and billing are unverified, so the GPT stages here stay on Copilot. The advisor is GPT-6.2-astra (since 2026-11-18; trial) with `syncBacklog: "1"`. The review roles (`code-review`, `pr-fixes`) run GPT-6.2-sol `:max` since 2026-11-25, replacing GPT-6.1-sol at the same list price; GitHub reports that 6.2 Sol catches about twice as many real review issues, unverified here ([INFERENCE]). The preset overrides the inherited fallbacks with same-class Cursor models: Opus `xhigh`/`max` for `default`, `slow` and `plan`; Sonnet for `smol` and `fast`; `gpt-5.6-sol-1m` for the advisor and review roles, so the fallback reviewer stays a different family from Opus. The three Opus chains add a Copilot GPT stage last, after Cursor: GPT-6.2-sol `:high` for `default`, GPT-6.2-astra `:high` for `slow` and `plan`. That stage covers an Anthropic policy refusal (which can follow Claude across providers) or a Cursor outage; it changes family and, for `slow` and `plan`, drops from Opus class to Astra. Trade-offs while a fallback is active: Opus output drops to 64K; for the review roles the GPT fallback lists at 4/20 per 1M tokens against 2/10 for Copilot GPT-6.2-sol (2×), and for the advisor at half the price of Copilot GPT-6.2-astra (8/40), a tier down. Cursor Sonnet has no listed price.
- **balanced:** Sonnet medium, Opus planning, Ember 1.1 `cursor/muse-ember-1.1-1m:low` utility work, a GPT-6.2-sol advisor (since 2026-11-18), and prewalk **on**, so implementation after the first edit runs on Ember 1.1. Use `omp-balanced --no-prewalk` to keep Sonnet throughout. Ember replaced Haiku 5.5 `:low` on 2026-12-10 on the strength of a controlled interleaved A/B of the smol/prewalk path (3 runs per config, same 32-test suite, Sonnet default with prewalk on): both configs passed 96/96, Ember's wall mean was 51.3 s against Haiku's 50.7 s, so there is no speed claim either way, and driver cost was $0.0137 per run against $0.0198. `fast`, `memory`, `widget` and `commit` moved to the same model, but only the smol path was raced. Cursor lists Ember 1.1 as free today; paid pricing is unverified, and Ember's retention on Cursor is unverified. Haiku retention is provider-specific: GitHub Copilot lists Haiku 5.5 under its ZDR terms, with feature exceptions (beta or preview Anthropic features, and Fable models by default), while OpenCode Go's Haiku keeps requests for 30 days. Fallbacks are same-class Cursor models: Sonnet `:medium` for `default` and `pr-fixes`, Opus for `code-review`, and `gpt-5.6-sol-1m` for the advisor (2× list price vs Copilot GPT-6.2-sol); the five utility roles fall back to Sonnet 5.5 1m `:low`, the 1M variant because it keeps 1M context at the same listed rates.
- **anthropic:** Claude models only, through Copilot with same-class Cursor Claude fallbacks. Sonnet 5.5 1m `:medium` codes the whole session (prewalk off). Opus 5.5 1m `:high` plans, handles `slow` and does `code-review`; Opus `:medium` is the advisor, a different model from Sonnet but the same family, so the review is less independent than a GPT reviewer. Haiku handles utility work. `vision`, `task` and `designer` are pinned to Sonnet, and image generation is off because no Claude model generates images. Web search stays on the inherited Google model by choice: tested on 2026-11-04, Copilot Claude failed (`IDE token is malformed`), Cursor has no web-search model, and direct `anthropic/claude-haiku-4-5` worked but is outside the GitHub-and-Cursor policy.
- **openai (refreshed 2026-11-25):** GPT models only, through Copilot with GPT fallbacks on Cursor. Copilot GPT-6.x tiers by list price (in/out per 1M, 2026-11-25): `gpt-6-luna` 0.1/0.5 < `gpt-6.1-terra` 1/5 < `gpt-6.2-sol` 2/10 < `gpt-6.2-astra` 8/40. `gpt-6.2-sol:medium` codes the whole session (prewalk off) and runs `task` and `designer`, plus `vision` at `:low`. `gpt-6.2-astra:high` plans, handles `slow` and does `code-review`; `gpt-6.2-astra:medium` is the advisor, the main cost driver because it lists at 4× `sol` and reviews every turn. `gpt-6-luna:low` handles all small-work roles. **2026-11-25 refresh:** GPT-6.2 replaced `gpt-6.1-sol` and `gpt-6-astra`. A real-task race of **default models only** (`--model` over the global config, whose non-blocking advisor stayed on; 2 runs each; spec-only cron task graded by 62 hidden tests, validated against a reference solution and 6 mutants; every run answered only by the requested model) gave `gpt-6.2-sol:medium` 62/62 twice at 80.7 s mean and about $0.08 per run, `gpt-6.1-sol:medium` 62/62 twice at 90.8 s and $0.08, `omp-balanced`'s Sonnet 5.5 1m `:medium` 62/62 twice at 36.5 s and $0.09, and `omp-smart`'s Opus 5.5 1m `:xhigh` 62/62 twice at 232.2 s and $0.56 (omp's list-price estimates for the default model; advisor calls excluded). The tests did not separate the models, so quality differences are [INFERENCE]. `omp bench` (Copilot, 3 runs, 256 tokens): `gpt-6.2-sol:medium` 1.1 s TTFT and 60 tok/s against 5.1 s and 39 tok/s for `gpt-6.1-sol`; `gpt-6.2-astra:high` 8.6 s and 30 tok/s against 10.7 s and 21 tok/s for `gpt-6-astra`. GPT-6.2-astra now lists 1.05M context, the same as the `sol` default (Copilot raised GPT-6.2 from 400K in its 2026-12-04 catalog; GPT-6-astra was already 1.05M). Every chat chain is overridden, because the global small-role chains point to Claude Haiku. Cursor now lists GPT-6.x selectors, but its catalog prices them 0/0 and live access and billing were not verified, so fallbacks stay on `gpt-5.6-sol-1m` (4/20) and `gpt-5.6-luna-1m` (0.2/1.2); astra roles therefore drop a tier on failure. The advisor's fallback is `gpt-5.5-1m:high` (5/30), a different model from `default`'s fallback, so a Copilot outage doesn't leave the reviewer reviewing its own model's output. Image generation is off (no OpenAI image model in either catalog). Web search stays on the inherited Google model: Copilot GPT returned `OpenAI API web search is unavailable`, and Cursor has none.
- **gemini (added 2026-11-10, refreshed 2026-11-13 and 2026-11-24):** Gemini models only, through Copilot with Gemini fallbacks on Cursor. `gemini-4-hydrogen:high` codes the session (prewalk off, since `smol` is also Hydrogen). `gemini-4-carbon:high` plans, handles `slow` and does `code-review`. `gemini-4-neon-1m:medium` is the advisor with `syncBacklog: "off"`: a third model next to Hydrogen and Carbon, but the same family, so less independent than a GPT or Claude reviewer. Hydrogen `:medium` runs subagents (`task`), and Hydrogen `:low` handles `vision` and every small-work role. Hydrogen and Neon replaced Gemini 3.8 Flash and Gemini 4 Argon, which Copilot retires on 2026-12-14. Copilot list prices (in/out per 1M, 2026-12-02): Hydrogen 1.5/7.5, Carbon 4/20 (Google's introductory 2/10 ended 2026-11-30), Neon 3/15. `omp bench` (Copilot, 2026-11-24, 3 runs, 256-token prompt): Hydrogen `:low` 1.7 s TTFT and 153 tok/s against 3.8 Flash 1m `:low` 2.2 s and 80 tok/s; Neon `:medium` 2.4 s and 110 tok/s against Argon 1m `:medium` 3.0 s and 37 tok/s and Carbon `:medium` 3.1 s and 42 tok/s. **Default stays Hydrogen:** a real-task race of **default models only** (one model in every agent role, advisor and prewalk off, no fallbacks; 2 runs each on a spec-only spreadsheet-engine task graded by 35 hidden tests, validated against a reference solution and 4 mutations; all Copilot) gave Hydrogen `:high` 35/35 twice at 224 s mean and about $0.31 per run, Neon 1m `:high` 35/35 twice at 435 s and about $0.89, `omp-balanced`'s Sonnet 5.5 1m `:medium` 35 and 33 at 42 s and about $0.14, and `omp-smart`'s Opus 5.5 1m `:xhigh` 35/35 twice at 565 s and about $1.69 (costs are omp's list-price estimates). The hidden tests did not separate Hydrogen and Neon, so any quality difference between them is [INFERENCE]. Every chat chain is overridden, because the global small-role chains point to Claude Haiku. Cursor's base `gemini-4-*` selectors have 300K context (observed 2026-11-24), so the Hydrogen and Neon chains use the `-1m` selectors (same price) to match their 1M Copilot primaries; the Carbon chains keep the base selector, whose 300K covers Copilot Carbon's 264K. Image generation is off. Web search stays on the inherited global `web` chain, untested in this preset. Copilot Hydrogen answered a smoke test through `omp-gemini` on 2026-11-24.
- **go (added 2026-12-02):** OpenCode Go models only (`opencode-go`, key in `OPENCODE_API_KEY` or via `omp login opencode-go`). Chosen from the Go docs and `https://opencode.ai/inference/go/v1/models` (`go.monthly_usage` limits and prices), plus `omp bench` on Go: DeepSeek V4.1 Flash 1.1 s TTFT / 71 tok/s, HY4 Flash 1.4 s / 77, Kimi K3.1 Pro 1.8 s / 61, GLM-5.3 4.2 s / 27, Haiku 5.5 `:low` 0.5 s / 272. At 100K context (5K fresh, 95K cached input, 2K output), a month of the allowance spent on one model alone buys about 84K requests of HY4 Flash, 45K of DeepSeek V4.1 Flash, 13K of GLM-5.3-Flash, 6K of Haiku or 1.2K of Kimi K3.1 Pro. Prewalk is off because Haiku's $15 limit makes it use the allowance faster than the DeepSeek Flash default ($100). The preset itself has not been raced; its default model was in the 2026-12-03 race (see go-smart). No Go model serves the `search` kind, so the preset limits the `web` role and chain to `web/*` search backends and drops the `openai-codex`, `xai`, `xai-oauth` and `google-antigravity` entries; `opencode-go` is also removed from the global `disabledProviders`. `go.yml` also sets `disabledProviders` (the global list plus `openrouter`, `cursor`, `github-copilot` and `nace`; `opencode-go` stays enabled) as a Go-only boundary: omp has no allow-list, and with no Go model available it otherwise fell back to `cursor/claude-haiku-4-5` or `openrouter/openai/gpt-5.5` in a 2026-12-02 test. With the boundary, zero available Go models ends in a clean error (exit 1, no request to another provider). A provider you log in to later is not blocked until you add it to that list. Observed on the Go console (2026-12-02, 1,241 requests): the first advisor, GLM-5.3-Flash, made 603 requests against 551 for the driver and was 77% of spend ($3.86 of $5.03), so the advisor moved to HY4 Flash `:high` (fallback DeepSeek V4.1 Flash). Replaying the same tokens at HY4 rates gives about $0.69; that is a same-token scenario, not a forecast, and review quality versus GLM is unmeasured.
- **go-smart (added 2026-12-03):** `go.yml` with Kimi K3.1 Pro `:high` as `default` (so `pr-fixes` too) and GLM-5.3 `:high` as their fallback (a different lab; it uses the allowance about 4× slower per request than Kimi). A real-task race of **default models only** (`go.yml` with only `default` overlaid, so advisor, `smol`, fallbacks and prewalk were identical; 2 runs each; two spec-only Python tasks graded by 74 and 51 hidden tests validated against a reference solution and an empty stub; runs from wave 2 on under `sandbox-exec` so agents could not read session logs, the grader or other runs; allowance = omp's per-request cost / the model's Go limit, advisor calls excluded): task A (date recurrence) Kimi 74/74 twice in 202 and 260 s at 0.60 and 0.74%, DeepSeek V4.1 Flash 74/74 twice in 828 and 551 s at 0.064 and 0.052%, GLM-5.3 74/74 twice in 536 and 787 s at 0.42 and 0.62%, HY4 74/74 in 1422 s at 1.02% (run 2 stopped unfinished); task B (bill splitting, no library oracle) Kimi 51/51 twice in 111 and 172 s at 0.34 and 0.46%, Flash 51/51 twice in 258 and 265 s at 0.029%. The hidden tests did not separate the models, so quality differences are [INFERENCE]; Kimi used fewer requests (12–20 vs 22–34). Task A's answers came from python-dateutil, which was installed and which Flash used to check itself in one run. MiniMax M4 and GLM-5.4 (added to Go 2026-12-03) were benched but not raced: both have $15 limits, so they use the allowance faster per request than Kimi.
- **go-fast (added 2026-12-07):** `go.yml` with DeepSeek V4.1 Flash `:max` as `default` (so `pr-fixes` too); every other role, fallback and setting is unchanged. Goal: the same DeepSeek quality tier as `omp-go` with a faster default candidate; not a claim of `go-smart`/Kimi quality. Evidence from 2026-12-04, two hidden-test tasks with 3 runs per config (default models only): Flash `:max` completed 6/6 runs; Flash `:high` completed 5/6, with one 600 s timeout. Completed runs tied on quality; wall-clock was mixed, so no proven real-task speed win. The completed 256-token bench measured `:max` at 0.91 s TTFT / 100.4 tok/s against 1.24 s / 88.2 for `:high`. Go has one shared allowance and DeepSeek's monthly cap is $100; do not read AA dollars or caps as measured Go burn. **2026-12-14 driver-only race** (`go.yml` base with only `default` varied, advisor, retries, fallback and prewalk off, off-peak; the Dec 3 date-recurrence and bill-splitting tasks, 2 runs each, sandboxed, hidden checks run separately): Flash `:high`, Flash `:max` and Kimi K3.1 Pro `:high` each passed 250/250 checks with no timeouts or fallbacks. Totals: Flash `:high` 980.73 s at about 0.08408% of the monthly Go allowance, Flash `:max` 1323.40 s at 0.11980%, Kimi 434.23 s at 1.02011% (estimated from tokens × list rates / monthly cap, not billed amounts). `:max` won the short 256-token bench median (3.229 s vs 3.435 s end to end) but lost 3 of 4 coding comparisons. Ceiling scores, so no quality ranking and no full-preset speed claim. The stable `deepseek-v4.1-flash` selector maps to `deepseek/deepseek-v4.1-flash-1214` in the Go catalog as of that day (earlier revision 1017); no dated suffix is pinned. Result: on 2026-12-15 the interactive `omp` default on this machine moved from `go-fast` to `go`; `go-fast` keeps `:max` and every preset role, chain and boundary is unchanged.
- **Open item:** the `web` role (`google-antigravity`) and its fallback chain still reach providers outside GitHub and Cursor.

## 8. Sources

- omp docs: https://omp.sh/docs/roles, https://omp.sh/docs/settings, https://omp.sh/docs/advisor, https://omp.sh/docs/cli
- Providers and settings reference: https://raw.githubusercontent.com/can1357/oh-my-pi/main/docs/providers.md, https://raw.githubusercontent.com/can1357/oh-my-pi/main/docs/settings.md
- omp releases: https://github.com/can1357/oh-my-pi/releases
- Article: https://luismori.dev/article/omp-model-roles-are-preferences-not-provider-boundaries/
