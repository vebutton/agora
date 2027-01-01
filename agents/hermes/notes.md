# Hermes — operating notes

> Findings from T-HERMES-01 (2026-11-30). Labels: **[upstream]** = official docs, release
> notes or source code, read but not yet run on the LLM host. **[tested]** = verified on the
> LLM host. **[opinion]** = our judgement. Nothing here is [tested] yet.
> Upstream: github.com/NousResearch/hermes-agent · docs: hermes-agent.nousresearch.com/docs

## v1.0.0 re-pin (T-HERMES-11, 2026-12-10)
- **Pin: v1.0.0** (released 2026-12-08, CI tests partly waived), operator go-ahead 2026-12-10. Commit
  `2e0157dd930767521e3f9ed1a7f61a7b59a0576d`, tag object `c53eb4ed…`. Skipped v0.23.6 (2026-12-01,
  ~586-PR rollup). Advisories since 2026-11-25 are patched in ≤0.23.4, so v0.23.5 was never exposed. **[tested]**
- **Clean reinstall, not an upgrade:** nothing ran or was customised. `~/.hermes` was moved to
  `~hermes/.hermes.v0.23.5-bak` (delete once v1.0.0 is confirmed), then the tag's installer (sha256
  matches the website copy) was run with the flags in `version.lock`. **[tested]**
- **New flag `--no-gateway-service`:** declines the login service and saves the choice
  (`service_install_choice: decline`). Non-interactive installs skip it anyway; we pass it explicitly. **[tested]**
- Result: `v1.0.0 (2026.9.24) · stable · local 2e0157dd9307`, Python 3.14.9, clean detached checkout,
  not running, no LaunchAgent, `~/.hermes` 3.1 GB. `--version` says "Update available"; ignore it (D11). **[tested]**
- Installer **enabled 4 default plugins**: google, hermes-mobile-app-connector, qqbot, weixin.
  **Disable all 4 via the overlay** (`plugins.enabled: []`, all 4 in `plugins.disabled`), not uninstall:
  a reinstall or `hermes update` brings them back, so the overlay check catches them either way
  (operator decision 2026-12-10). The check must also flag any plugin in neither list, like skills. **[tested]**
  - `hermes-mobile-app-connector` (v2.0.3): pairs the Hermes phone app. Sends push notifications through
    a push relay (finished turns, approval waits, cron deliveries) and gives the agent 16 phone tools:
    calendar, reminders, Health, contacts, location, alarms and timers. Idle until a phone is paired and
    a relay URL and install key are set. Hooks into every turn (12 lifecycle hooks). A possible later
    alternative to Discord alerts, but it sends via an external relay. **[upstream: plugin README]**
- **Overlay deltas** (`config.v1.0.0.yaml`, `_config_version` 57, was 54). Many keys left the seeded file
  and are now code defaults in `hermes_cli/config_defaults.py`; all our keys still exist. **[upstream: source]**
  - `agent.max_turns` default is now **unlimited** (was 500). Our 60 still applies.
  - `delegation.max_iterations` default is now **unlimited** (was 250). **Add it to the overlay.**
  - `curator.enabled` still defaults true (installer says first pass ~7 days after install). Our false applies.
  - `tool_loop_guardrails.hard_stop_enabled` still needed: `subagent` and `api_server` are still
    "attended". New `non_interactive_hard_stop_enabled: true` covers gateway/cron. Loop caps fire regardless.
  - `telemetry.shared_metrics` still defaults off; `updates.check` still true; memory and nudge keys unchanged.
  - Dashboard and `hermes serve` chats now run in the gateway unless `dashboard.sessions: legacy`.
    Recheck the Q-A6 tunnel plan at T-HERMES-04. `webapp` is off, `127.0.0.1:9120`.
  - **Unattended remote-write guard** (upstream #60056; `approval/detection/remote_vcs.py`, read
    2026-12-16). Applies only to turns Hermes starts itself (cron, webhook/api_server, Kanban, process or
    delegation wakes, a `-q` one of those ran) with `approvals.<ctx>_mode: deny` (the default). Refused:
    push to `main`/`master`, `git push --all/--mirror/--branches`, `gh pr merge`, `gh api` writes
    (POST/PUT/PATCH/DELETE, GraphQL mutation), `gh release create/delete/edit`. **Allowed: feature-branch
    pushes and `gh pr create`** (upstream: "Kanban workers and cron jobs push their branches as normal
    work"). Attended turns are unaffected. To allow one refused command, add its description string to
    `command_allowlist`; never set `unattended_mode: approve` (approves every dangerous command).
    **[upstream: source]** See T-PIPE-04.
- **Blocking self-update (D2), 2026-12-10.** Every update path (`hermes update`, the dashboard's
  Update now, `/update` in chat, which runs the CLI) goes through `evaluate_update_admission`
  (`hermes_cli/update_contract.py`). Its first layer is a root-owned marker,
  `/etc/hermes/image-provenance.json` = `{"schema": 1, "deployment_kind": "image", "manager": "agora"}`:
  present means refuse. Only the two update modules read it, so no other side effects. Chosen over the
  install stamp (`install-stamp.json` `"source": "commit-build"`), which `hermes` could edit and the
  installer rewrites. Operator admin step; verify checks it exists, is root 644, and has that content.
  The refusal text says "hermes update" because `agora` is an unknown manager; cosmetic. **Consequence for
  T-HERMES-08: our upgrade routine can't use `hermes update`**; it checks out the new SHA and rebuilds
  the env itself. **[upstream: source]**
- `SOUL.md` is overlay-managed (`overlay/SOUL.md`, the shipped default, unchanged). **[tested]**

## Version to pin (Q-A4) — v0.23.5 findings, superseded by the v1.0.0 re-pin above
- **Pin: v0.23.5**, confirmed by the operator 2026-11-30. Commit
  `a428f5344f777ccafe389c79d5b09384abef1437`. The tag is annotated, and the tag object is
  `bdd68e22…`, which is **not** the commit. Released 2026-11-28. See `version.lock`. **[tested]**
- **Floor: ≥ v0.23.2.** GHSA-p22p-9ph6-gmrh (CVE-2026-130164, High) affects 0.21.6 to <0.23.2.
  CVE-2026-71963 (malicious-repo `core.fsmonitor` RCE) affects 0.18.2 to 0.21.0. **[upstream]**
- Open v0.23.5 regressions as of 2026-11-30 are Desktop, Gemini and Telegram issues, which
  don't apply to us. Watch #161848 (`/model` live switch between custom providers sends the
  wrong credential). We use one provider, so it shouldn't bite. **[upstream + opinion]**
- **Release pace:** a stable release roughly every 4 to 7 days, plus nightly canaries.
  "Patch" releases are big: v0.23.4 → v0.23.5 is about 1,260 commits and 338 PRs, and the
  curated notes are deferred to v0.24.0. **Treat every release as a minor upgrade.** This
  supports D10 (stay pinned). **[upstream + opinion]**
- The public advisory page was dropped in v0.14.0. The GitHub advisories API still lists
  GHSAs (`gh api repos/NousResearch/hermes-agent/security-advisories`), so T-HERMES-10 can
  use that. **[upstream]**

## Install method (Q-A2)
- Official route: `curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash`. It
  makes a git checkout, uses a pinned `uv` (0.13.5, digest-checked) and builds a managed Python
  env. brew, pip, `uv tool install` and AUR installs are **unsupported**. Apple Silicon only. **[upstream]**
- Useful flags: `--commit SHA` (pin), `--channel stable|main`, `--hermes-home PATH`, `--dir PATH`,
  `--non-interactive`/`--skip-setup`, `--skip-browser`, `--skip-computer-use`, `--json`.
  **[upstream: install.sh]**
- The installer does **not** need sudo on macOS, but it needs git. If `/usr/bin/git` is only the
  Command Line Tools stub, it tries `brew install git` or Apple's CLT dialog. Neither works as a
  non-admin headless user, so **CLT must already be on the LLM host.** **[upstream + opinion]**
- The interactive install ends with `hermes gateway install` (a LaunchAgent). **Skip this.** We run
  the gateway from our own LaunchDaemon (D3), so use `--non-interactive`. **[opinion]**
- Our install (T-HERMES-03): `install.sh --commit <sha> --non-interactive --skip-browser
  --skip-computer-use`, run as `hermes` over SSH. **[opinion]**

## Install as done (T-HERMES-03, 2026-11-30) **[tested]**
- Installer taken from the tag (`scripts/install.sh@v0.23.5`; identical to the website copy that
  day), copied to `~hermes/agora/`, sha256 checked, run over SSH as `hermes` with the flags in
  `version.lock`. Exit 0, no warnings, took a few minutes. No sudo was needed.
- **Always call Hermes by full path: `/Users/hermes/.local/bin/hermes`** (operator decision 2026-11-30).
  A command run directly over ssh only reads `~/.zshenv`, and the installer's PATH line is in
  `.zshrc`/`.zprofile`. Tooling and the plist must not depend on shell startup files.
- Result: `~/.local/bin/hermes --version` → `v0.23.5 · stable · local a428f5344f77`, checkout detached and
  clean. `~/.local/bin` was added to PATH in `.zshrc`/`.zprofile`. `~/.hermes` is 2.9 GB.
- Nothing started and no LaunchAgent was created (`--non-interactive` skips `gateway install`).
- Leftover empty `~/.hermes/.hermes-update-in-progress.lock` with no process holding it. It's
  harmless, but **check it before any upgrade.**
- The default config was saved as `baseline/config.v0.23.5.yaml` (no secrets) so the overlay can be diffed against it.
- Defaults that matter, for the overlay (T-HERMES-06):
  - `model.default: anthropic/claude-opus-4.6` is a placeholder with no key set. It needs pointing at the alias (T-HERMES-05).
  - `updates.check: true` → set to false.
  - `telemetry.shared_metrics.enabled: false` is already off. Pin it explicitly anyway.
  - **Skill curator → `curator.enabled: false`** (operator decision 2026-11-30). How it works
    (`agent/curator.py`): it's on by default and runs when the gateway has been idle for 2h or
    more, at most every 7 days. The first pass is deferred one interval. A deterministic prune marks
    skills stale after 14 days unused and archives them (recoverable) after 30. Pinned, cron-referenced,
    locked and (by default) bundled skills are exempt. The LLM consolidation pass, which can rewrite
    agent-created skills, is a separate switch and off by default (`curator.consolidate`). It's disabled
    because the skill set would drift on a timer, outside the repo. Revisit once Hermes has its own skills.
  - **Loop limits** (operator decision 2026-11-30; values are provisional, to tune against Qwen
    in Q-A5 and finish in T-PIPE-03):
    `tool_loop_guardrails.hard_stop_enabled: true` (default false). The code treats `cli`, `tui`,
    `desktop`, `acp`, **`subagent`** and **`api_server`** as "attended", so without this they get no
    hard stop. Thresholds stay at their defaults: warn 2/3/2, stop 5/8/5. `loop_caps.max_web_searches: 10`
    (default 50), `loop_caps.max_subagents: 3` (50), `agent.max_turns: 60` (500),
    `agent.run_budget_seconds: 1800` (unset). The guardrails catch only repetition, not wandering,
    which is why the turn limit and time limit are the backstops (`agent/tool_guardrails.py`).
  - **Bundled skills → keep 5, disable the other 39** via `skills.disabled` (operator decision
    2026-11-30). Keep: `github`, `systematic-debugging`, `test-driven-development`,
    `requesting-code-review`, `codebase-inspection`. `claude-code` can be re-enabled later if we
    want to try it. `hermes update` re-seeds bundled skills and **new ones start enabled**, so
    the overlay check must flag any skill that's in neither the keep list nor the disabled list.
    Don't use `hermes skills config` (interactive) or `opt-out` (leaves existing skills in place).
  - **Skill self-creation → `skills.creation_nudge_interval: 0`** (operator decision 2026-11-30).
    It isn't a prompt hint. After every N tool iterations, a background review run on the main
    model (Qwen) creates or edits skills via `skill_manage` (`agent/review_signals.py`,
    `turn_finalizer.py`). It's off for v1 because of the extra GPU load and because behaviour would
    drift outside the repo. Later option: let it propose skills, review them, commit the good ones to the overlay.
  - **Memory → `memory.memory_enabled: true`, `memory.nudge_interval: 0`,
    `memory.user_profile_enabled: false`** (operator decision 2026-11-30). `MEMORY.md` (≤2200 chars)
    and `USER.md` (≤1375) are injected into every prompt. They're written by the `memory` tool during
    a turn, or by a background Qwen review every N user turns (now off). The agent keeps its own notes.
    Operator preferences live in overlay-managed files, not `USER.md`. The overlay check shows
    `MEMORY.md` in its status output but doesn't enforce it (agent-owned, backed up, not overlay).
  - `.env` holds only the default tool settings, no secrets yet.

## Never run
- **`hermes doctor --fix`.** The research project says it silently drops config fields it
  doesn't recognise (2026-11-30, the research project was told our pin is v0.23.5). **[research
  project, not confirmed upstream]** No upstream issue describes exactly this, but the area is buggy.
  Open issues as of 2026-11-30:
  - #123557: reports "Config migrated" for a config it refused to migrate.
  - #119658: `migrate_config` stamps `_config_version` even when a step failed.
  - #132178: on macOS, its tests replace the checkout's `venv/bin/python`.
  - #31780: doesn't fix the `custom_providers` structure.
  - #67106: leaves native-provider model IDs vendor-prefixed.
  Plain `hermes doctor` (read-only) is fine for diagnosis. **[opinion]**
- **Same risk on upgrade:** `hermes update` and the installer run a config migration
  ("Checking configuration for new options"). After any upgrade, the overlay verify step must
  diff `config.yaml` against what the overlay expects and fail on any missing key, not only check
  values (T-HERMES-06/08). **[opinion]**

## Layout under `HERMES_HOME` (`~hermes/.hermes`) — backup and overlay scope
| Path | What | Back up | Overlay |
|---|---|---|---|
| `hermes-agent/` | code checkout (git) | no, re-checkout by SHA | patches only, if ever |
| `installs/<key>`, `tools/` | managed Python envs, pinned uv | no, rebuilt | — |
| `config.yaml` | all settings | yes | **yes** (the main overlay target) |
| `.env`, `auth.json` | secrets, OAuth | yes (backup is local, never in repo) | no (record locations only) |
| `SOUL.md` | persona | yes | yes |
| `memories/` (`MEMORY.md`, `USER.md`) | agent memory | yes | no (agent-written) |
| `skills/`, `plugins/` | skills and plugins | yes | the list of what's installed and enabled |
| `cron/jobs.json` | scheduled jobs | yes | yes, for jobs we define |
| `sessions/`, `state.db` | session history and state | yes | no |
| `logs/` | agent, errors, gateway, update logs | no | — |
| `state-snapshots/` | pre-update snapshots | — | — |
**[upstream: docs]** The exact path of `state.db` isn't stated. Confirm on the host.
- Built-in backup: `hermes backup [--quick] [--keep N]` → zip, restore with `hermes import <zip>`.
  It excludes the code checkout, envs and caches. Our D13 backup = `hermes backup` + the checkout SHA. **[upstream]**

## Upgrade routine (T-HERMES-08, 2026-12-26) **[tested]**
`uv run python -m agora.hermes_upgrade plan|run|continue|status|deploy-launcher` (module docstring has the
sequence). Never `hermes update`: the marker refuses it and it can't target a pinned commit.
- **What upstream runs after the code moves** (read in v1.0.0/v1.1.1 source): both `hermes update` and the installer's
  `products` stage end in `hermes_cli/source_completion.py`: publish launchers, select Python/Node deps via PM, build
  products (TUI, Webapp), then maintenance (config migration with its own backup, skills sync, state.db guard, default
  plugins). We run it as the installer does: `<launcher's python> -I -B -X utf8 hermes_cli/source_completion.py
  --source <checkout> --finish-update`. Re-running the installer instead would not move a checkout with a recorded
  channel ("`hermes update` moves it"). `python -m hermes_cli.post_update` is the maintenance part only.
- **Stop/start without admin:** the plist runs `~hermes/agora/bin/gateway-launch` (repo: `launchd/gateway-launch.sh`),
  which waits while `~hermes/agora/gateway.hold` exists, then `exec`s the gateway (same PID, parent launchd). SIGUSR1 =
  drain and exit 75 (`gateway/restart.py`); launchd relaunches the wrapper, which waits. Stop ~4 s, start ~6 s.
- **Node on PATH** via `~hermes/agora/node` → `~/.hermes/tools/node-<v>-darwin-arm64`, retargeted by the routine
  (v1.1.1 moved Node 26.12.1 → 26.15.1). Plist installed by the operator 2026-12-26; no admin step per upgrade now.
- **Backup:** with the gateway held, a **full copy** of `~/.hermes` (checkout, `installs/`, `tools/` included; minus
  logs and caches, ~3 GB) to `~hermes/agora/upgrades/<stamp>/home`, plus the Node link target; the last 2 are kept.
  Why full: completion updates the one Python env in place (`installs/<key>`, 424 → 864 MB at v1.1.1), so a partial
  copy would mean downgrading packages in place to go back. The v1.1.1 run used the earlier partial copy (15 MB).
- **No automatic rollback** (operator 2026-12-26: fix forward; rollback is rare). Any failure after the hold stops the
  routine with the gateway held and prints the restore command (`rsync -a -c --delete` of the copy, Node link, remove
  the hold). `-c`: without it a same-size file changed in the same second is skipped; excluded folders survive
  `--delete` (tested on macOS openrsync).
- **Review stop:** new/gone bundled skills or plugins keep the gateway held and wait for `continue`.
- **Smoke:** version string, endpoint check, Webapp 302, `hermes chat -Q -q` arithmetic (the answer must not be in the
  prompt: the first version passed on an error that echoed it), full verify incl. gateway under launchd.
- **v1.0.0 → v1.1.1, 2026-12-26** (operator go-ahead; fixes GHSA-jhq9): 1 min 41 s end to end, no review items.
  Config schema 57 → 61, "no new settings to configure"; overlay unchanged by the migration; bundled
  `google-workspace` skill removed upstream. Terminal tool no longer sees `.env` secrets (checked: `OMLX_API_KEY` is
  empty inside Hermes's terminal).
- Updates run only when asked; overlay keeps `updates.check: false` and `plugins.auto_apply: false` (v1.1 default is
  true). Plugin update *checks* stay on (`auto_update_check_hours: 24`, operator 2026-12-26). Never click the Webapp's
  "Update available".

## SSH machine `coder-local` (T-PIPE-02, 2026-12-27) **[upstream: source + tested]**
- Registry: `~/.hermes/gateway-connections.json` (600), entry `coder-local` (`kind: ssh`, `user: coder`, `host: localhost`,
  `keyPath`, `agentExec: true`). CLI: `hermes machines list|test|allow|deny|rm`. Webapp: Settings → Gateways → "Saved
  connections". Not in the dashboard. Hard off switch: the `hermes@coder-local` line in `~coder/.ssh/authorized_keys`.
- `device="<id>"` (`tools/user_device/dispatch.py`) needs no session route, and the `device` parameter is added whenever an
  enabled machine exists (`tools/user_device/schema.py`), whatever the session type. Tested from chat and a gateway cron job.
  Machine SSH: `BatchMode=yes`, `StrictHostKeyChecking=accept-new`, no file sync, no env forwarding (so the key has no
  passphrase, and `OPENCODE_DISABLE_AUTOUPDATE=1` goes in the command).
- Over non-interactive SSH, `coder`'s PATH is `/usr/bin:/bin:/usr/sbin:/sbin`: call OpenCode by full path.
- **Checked by verify** (2026-12-27): expected values in `overlay/machines.yaml`. Hermes's `verify` covers the registry
  entry, the key, the pinned host key and a live hop that runs OpenCode's symlink; OpenCode's `verify.sh` covers the
  `authorized_keys` line. Verify reports drift, it never repairs it.
- **Skill `agora-opencode`** (ours, overlay-managed) replaces upstream's optional `opencode` skill (v1.2.0), which targets
  OpenCode 1.x on the same account. Kept from upstream: `-f` to attach the prompt file, optional `--agent plan` first pass,
  a `--version` readiness check, read the log before killing, one workdir per task, report concrete outcomes. Dropped: TUI
  driving in a pty (`process submit`, Ctrl-C), `--attach`/`--variant`, cloud provider/auth steps, parallel runs (v1 queues
  one at a time, Q-B7), `opencode pr` review (a review step is Unscheduled). Hermes limits that shaped it: `terminal`
  foreground timeout 180 s (`TERMINAL_TIMEOUT`, max 600 `TERMINAL_MAX_FOREGROUND_TIMEOUT`), `process wait` clamped to it.
- **Git handoff: Hermes's bare clone** (proposed, mechanism tested 2026-12-27 on the scratch repo; final shape at T-PIPE-04).
  *Why:* `coder` holds no tokens (D19/D20; OpenCode runs `--auto`, allow-all until T-PIPE-03), so the push to GitHub happens
  from `hermes`, which holds the token, and `hermes` needs its own copy of the commits. Hermes never runs application code as
  `hermes`, so that copy is **bare** (history only, no checked-out files): there is nothing in `~hermes` to build, test or
  run by accident, and nothing for Hermes to edit, so code changes go through OpenCode on `coder` (keeps provenance
  honest). `git log`/`show`/`diff` still work, and hooks never come from fetched content. Hermes pushes the
  referee-tested SHA by name, so a later commit on `coder` never reaches GitHub. Rejected: `coder` pushing (a token
  where `--auto` OpenCode can reach it), a full clone in `~hermes` (runnable source in the account holding every token),
  bundles or file copies between accounts (custom glue; a fetch over the existing key is plain git).
  *Flow:* OpenCode commits on `task/<task>` on `coder` → referee tests there and records the SHA → Hermes `git fetch coder`
  over the `coder-local` key → tip must equal the tested SHA, else stop and report → `git push <github> "${sha}:refs/heads/task/<task>"`
  → PR. *As tested:* `~hermes/.ssh/config` alias `coder-local` (HostName localhost, User coder, the machine key,
  IdentitiesOnly, BatchMode, StrictHostKeyChecking yes); `~hermes/work/repos/scratch.git` = `git clone --bare
  coder-local:work/repos/scratch`, origin renamed `coder`, fetch refspec `+refs/heads/*:refs/remotes/coder/*`. The key's
  `authorized_keys` restrictions let git's fetch through. A late commit on `coder` made the SHA check fail as it should,
  and pushing the tested SHA to a local stand-in carried only that commit. **zsh pitfall:** `hermes`'s login shell is zsh,
  where `"$sha:refs/..."` applies the `:r` modifier; write `"${sha}:refs/..."`.
  *Managed and in the skill (2026-12-27):* `~hermes/.ssh/config` is an overlay-managed whole file (`overlay/ssh/config`);
  verify also logs in through the alias (`ssh_alias` in `machines.yaml`, expects `coder`). `agora-opencode` v0.2.0 step 7
  does the handoff (bare clone on first use, fetch, SHA check, stop; GitHub push not wired yet). Tested through Hermes
  (one-shot chats): first-time clone + match, and a late commit on `coder` → mismatch reported, nothing pushed.
- **Long run from cron** (tested 2026-12-27): `HERMES_CRON_TIMEOUT` (600 s) is an *inactivity* watchdog
  (`cron/scheduler_liveness.py`), not a wall-clock limit; the skill's `process wait` steps (≤180 s) count as activity.
  One-shot cron job, skill steps 0–6, a fixture task of six ~100 s shell steps: the cron turn ran 660 s and completed,
  no inactivity stop. **Finding:** OpenCode run 1 exited 0 after 2 of 6 steps (the model wrote "Running N=3." and
  ended its turn with no tool call). The skill's no-commit rule caught it; Hermes started run 2 with `--session` (same
  OpenCode session id) and a continuation prompt, which finished and committed. Skill v0.2.1 lists it as a pitfall.
- **End-to-end run** (tested 2026-12-27, cron job `agora-e2e-smoke`, ~70 s): the smoke fixture (Roman numerals, Swift)
  in repo `smoke` on `coder` (bare origin `~/work/smoke-origin.git`, repo-local identity "agora smoke"). Hermes ran skill
  steps 0–6, then the stand-in referee (`agents/opencode/smoke-test/referee.sh`, deployed as `~coder/work/bin/
  agora-referee-smoke`): 7/7 PASS, `TESTED c83da2c`. Then step 7 (first-time bare copy `~hermes/work/repos/smoke.git`,
  tip = tested SHA). Hermes's report included the full `agora-run-summary` tool-call list and the referee output.
  Checked independently: one commit touching only `Sources/SmokeKit/RomanNumeral.swift`, referee worktree removed.
  `swift test` works as `coder` over the machine SSH session.
- **Attribution in the e2e run** (tested 2026-12-27, cron `agora-e2e-attribution`, ~80 s, skill v0.4.0, SMOKE-3):
  OpenCode committed `9158a16`. `agora-attribute` saw 10 completions by the served folder in the run window and
  rewrote it to `24daf06` (author and committer the operator, `Assisted-by: OpenCode 2.6.4:Qwen3.8-Flash-Next-oQ4e-mtp`).
  The referee passed 8/8, including the attribution check, then `TESTED 24daf06`, and step 7's fetched tip equalled it.
  Checked in Hermes's bare copy: the pre-rewrite commit never reached it.
- **Reviewing sessions:** the dashboard's Sessions page lists every source (chat, cron, one-shot CLI) with full
  transcripts. The Webapp's Chats list shows only Webapp-started chats (others only via search) and condenses tool
  activity. Neither shows OpenCode's own session; the skill's step 5 summary puts OpenCode's tool calls into Hermes's
  report for that reason.
- **`security-guidance` plugin** (enabled 2026-12-27, warn mode): appends a warning to Hermes's own `write_file`/`patch`/
  `skill_manage` results when content matches one of 25 patterns; `.md/.txt/.json/.yaml` are skipped, so prompt files
  never trip it, and OpenCode's edits never pass through it. Tested: `eval(` in a `.py` write came back with the
  `eval_injection` warning. Never set `SECURITY_GUIDANCE_BLOCK`.
- **Webapp quirk (upstream):** machines and remote gateways share one registry, so every open Webapp tab dials `coder-local`
  as a secondary gateway every 3–4 s (`apps/desktop/src/store/gateway.ts`), logging "Gateway relay socket to coder-local
  refused before dialing: Hermes is not installed on the remote host". That error doesn't park the retry. Each attempt is a
  no-op SSH login as `coder`. Stops when no Webapp tab is open (tested 2026-12-27). Harmless to `device=`; the Gateways
  page shows it as connecting/offline. Don't use that page's Connect or Remote updates on it.

## GitHub access (T-PIPE-04, 2026-12-28) **[upstream: source + tested]**
- **Token:** the operator's fine-grained PAT (D22), `GITHUB_TOKEN` in the vault, delivered to `~/.hermes/.env` with
  push-env. Expires 2027-12-28. Scope: selected repos (now `agora-sandbox` only), Contents and Pull requests read/write,
  nothing else. Probed with requests that create nothing (invalid ref / PR → 422 where allowed, 403 elsewhere).
- **Why Contents write:** pushing a branch is a Contents write; the Pull requests permission only covers the PR
  record, and a PR needs its head branch on GitHub first. Branch protection on `main` still applies to the token.
- **Hermes strips `GITHUB_TOKEN` from every command it runs** (Tier-1, `terminal_backends/local_env_policy.py`
  `_ALWAYS_STRIP_KEYS`). Neither a skill's `required_environment_variables` nor `terminal.env_passthrough` can override
  it (`_filter_secret_env`: "never an env_passthrough registration"). Tested from cron: `GITHUB_TOKEN-unset`. So the
  `.env` copy serves only Hermes's internal GitHub calls (skills hub), and it can never ride to `coder-local`.
- **Native route: `gh`** (the bundled `github` skill expects `gh auth status` to pass, then uses `gh` for everything;
  its curl fallback puts the token in argv, which any local account can read with `ps`). Pinned v2.108.0 under
  `~/.local/opt/gh/` + symlink `~/.local/bin/gh` (`agents/hermes/tools/gh.lock`; checked: release checksum, build
  attestation, Developer ID signature, notarized). No brew, no sudo; `gh` never self-updates.
- **Login:** `sed -n 's/^GITHUB_TOKEN=//p' ~/.hermes/.env | gh auth login --hostname github.com --git-protocol https
  --insecure-storage --with-token`, then `gh auth setup-git`. File store (`~/.config/gh/hosts.yml`, 600), not the
  Keychain: after a reboot with nobody logged in, `hermes`'s Keychain can be locked and unattended pushes would fail.
  Same exposure as `.env` (same account, 600). Stripping guards against accidental leaks to children; the account
  boundary (`coder` can't read either file) is the real one (D19).
- **Rotation:** regenerate on GitHub → `ansible-vault edit .env.local` → `scripts/push-env.sh GITHUB_TOKEN
  agora-hermes-ts .hermes/.env` → re-run the login line on the host → gateway SIGUSR1. Verify flags a mismatch.
- **Verify** (`agora.hermes_overlay verify`, `GH` lines): binary sha256 = lock, symlink, logged in, `hosts.yml` 600,
  gh token = `.env` token (hashes compared on the host), git's github.com credential helper = gh.
- Tested from cron (inside the gateway): `gh auth status` logged in, git helper set.
- **First GitHub round trip** (2026-12-28, cron `agora-sandbox-run`, ~2 min, skill v0.5.0, task SBX-1 on
  `agora-sandbox`): OpenCode → `agora-attribute` (`a765d36` → `f7d3aa1`) → referee 8/8 `TESTED f7d3aa1` → fetch, tip =
  tested SHA → `git push github "${sha}:refs/heads/task/SBX-1"` (git authenticated through gh) → `gh pr create`: PR #2,
  author the operator, head = tested SHA, body with ticket note, "Unattended run", model, session, tested SHA, referee
  and attribution output, tool calls. Checked independently on GitHub.
- **Protection test, and what it taught:** pushing the PR's head SHA to `main` (as `hermes`) **succeeded and marked
  PR #2 merged**. That is GitHub's command-line merge: a push of a PR's commits to the base branch is allowed once the
  PR meets the branch's rules (0 approvals, no checks), with admins bound or not. A commit in no PR was refused
  (`GH006 … Changes must be made through a pull request`). So `main` is safe from stray commits, but merging (API, or
  pushing the head to `main`) is open to the token and only the skill rule stops it. A required approval would close
  it but also blocks the operator (the PR author can't approve). Possible later fix: a ruleset or status check that
  only the operator can satisfy; not needed while the skill rule holds.
- `~/.gitconfig` did not exist before `setup-git` (no backup needed); it now holds only the two gh helper entries.

## First workload ticket (VOL-6, 2026-12-28) **[tested]**
- Cron job `agora-vol-6`, skill v0.6.0, repo with no code. Hermes cloned it on `coder-local`, ran OpenCode once, attributed,
  ran `agora-referee` (`TESTED 03aa287`), pushed that SHA and opened PR #2. Checked on GitHub: head = tested SHA, three files.
- **Ticket passed word for word** (the workload project asked): the prompt file was a short pipeline note plus the item's
  text, converted from Plane's HTML by script, and Hermes was told to use it as it is (sha256 unchanged after the run).
  *Why:* if Hermes rewords a ticket, a bad result can't be traced to the ticket. Build Plane intake the same way.
- OpenCode chained two commits; the first took every staged file, so the second failed and the title describes only half
  the work. Harmless here; watch for it.
- Hermes's report said the referee's builder-written-tests `NOTE` was "discharged" by its own reading. It isn't: that note is
  for the human reviewer. Say so in the skill next time it changes.

## First build through Plane (VOL-7, 2026-12-31) **[tested]**
- One-time cron job with skills `agora-plane` v0.2.1 and `agora-opencode` v0.7.0; the prompt didn't name the item. Hermes
  chose VOL-7, set itself as assignee and In Progress before any code, ran OpenCode once, and opened PR #4 in under 3 minutes.
  Checked on GitHub and in Plane: head = tested SHA (`e2a5ae8`, 22 tests), two files, no other item touched, no overlay drift.
- **A job doesn't overlap itself:** `hermes cron create 1m` means *every* minute (`--repeat 1` limits it to one run). The next
  slot came due during the run and no second execution started. The job removed itself afterwards.
- **`write_file` needs `device="coder-local"`.** Hermes left it out twice, got `Permission denied`, used `scp` instead, and saved
  "write_file (device) fails" to its memory. The tool is fine: every earlier call with `device` worked. Skill v0.7.1 shows the
  exact call, and the memory entry was corrected by hand (`~hermes/.hermes/memories/MEMORY.md`).
  *Why it matters:* Hermes's memory loads in every session and isn't in the overlay, so verify doesn't see it. Read it after runs.
- Also in v0.7.1: the wait tool is `process_manage`, not `process`; no Plane link in PR bodies (internal address, public repo).
- Not exercised yet: building on an unmerged PR, and the draft PR after three failures.

## Service on macOS (affects T-HERMES-04)
- `hermes gateway install` makes a per-user **LaunchAgent** (`ai.hermes.gateway`), so it
  doesn't start without a login. Upstream documents **no LaunchDaemon or system mode on macOS**
  (`--system` is Linux only). **[upstream]**
- Plan: our LaunchDaemon (`UserName=hermes`) runs `/Users/hermes/.local/bin/hermes gateway run` in the foreground with
  `HERMES_HOME` set. **[opinion]**
- Upstream runs its launchd gateway via `/usr/bin/osascript` to satisfy macOS **Local
  Network Privacy**. Under a LaunchDaemon, check that loopback to oMLX and the Tailscale route to
  the VPS work. This is a risk for T-HERMES-04, and the keychain is undocumented too. **[upstream + open]**

## Dashboard and monitoring (Q-A6)
- `hermes dashboard`: default `127.0.0.1:9119`, `--no-open`. Confirmed **[upstream]**. Loopback has
  no auth. Any non-loopback bind requires auth (fail-closed). Pages: status, chat, config,
  keys, sessions, logs, analytics, cron, profiles, skills, MCP, webhooks, channels, system.
- Hermes never installs a service for the dashboard. Which version introduced it isn't stated,
  so the "v0.16+" claim is unverified but moot at v0.23.5.
- **Not found upstream:** the monitoring plugin (tokens/s, GPU, thermal) and `hermesd`. Treat
  both as unverified third-party. Upstream has `/api/status` and `/api/system/stats`, plus Langfuse.
- Recommendation: keep the dashboard on loopback and reach it over an SSH tunnel
  (`ssh -L 9119:127.0.0.1:9119`). Its **Update now** button is a D2 risk. Use `/api/status`
  for the endpoint/health check. Don't serve it on the tailnet in v1. **[opinion]**
- **v1.0.0 (2026-12-16, T-HERMES-12):** `hermes dashboard` is **deprecated**; the gateway's **Webapp**
  (Hermes Desktop in a browser, `apps/desktop`, built to `apps/desktop/dist-webapp`) replaces it.
  Webapp sections: Chats, Agents (live subagents), Connections, Hermes Market, Library, Routines, Cron,
  Inbox, Settings, Capabilities, Messaging, Webhooks, Profiles. No Logs/Analytics/System pages found; those
  stay in the dashboard, which we run on demand (`scripts/hermes-dashboard.sh`). **[upstream: source + tested]**
- Sign-in rules **[upstream: source + tested]**: a loopback bind has no sign-in unless `webapp.public_url`
  is set. Behind `tailscale serve` (requests arrive from 127.0.0.1) that key is mandatory. The `basic`
  plugin reads `HERMES_DASHBOARD_BASIC_AUTH_*` env over config; hash format `scrypt$16384$8$1$salt$dk`; a
  mangled hash makes the provider decline at load (logged). Hermes's `.env` loader doesn't interpolate `$`.
- **v1.1 (2026-12-26): the loopback dashboard signs in only through a one-use launch link**
  (`/webapp/launch#ticket=…`, valid 60 s, single use). The bare URL shows "Open with hermes dashboard". The link
  is printed only when stdout is a terminal (`web_server_lifecycle._announce_launch_link`), so the script needs
  `ssh -t` from a real terminal: not `!` in a Claude session, not a pipe on the remote side. The script rewrites
  the link to the local port. The session token is per server start (`HERMES_DASHBOARD_SESSION_TOKEN` unset).
  **[upstream: source + tested]**
- The Webapp shows "Update available" from its own git-fetch check (`apps/desktop/src/store/updates.ts`),
  independent of `updates.check: false`. Its update action goes through `evaluate_update_admission`, which
  the marker refuses. **[upstream: source]**

## Telemetry
- The FAQ says no telemetry. The source has opt-in "shared metrics": on only if
  `telemetry.shared_metrics.enabled: true`. The installer writes a local receipt, which is
  discarded while metrics are off. **Overlay pins it false explicitly.** **[upstream: source]**
- Other outbound calls: a passive GitHub update check every 24h (`updates.check`). **[upstream]**

## Model and limits (feeds T-HERMES-05/06, partial Q-A5)
- Custom endpoint: `model.provider: custom`, `model.default: <alias>`, `model.base_url`,
  `model.context_length`. Or a named `providers.<name>` entry. Upstream has a Mac guide
  covering **oMLX** (default `http://127.0.0.1:8000`). **[upstream]**
- Hermes needs **≥ 64k context** for agent use. **[upstream]**
- Limits to put in the overlay: `agent.max_turns` (docs disagree with `HERMES_MAX_ITERATIONS`=500),
  `agent.run_budget_seconds` (off by default), `agent.api_max_retries`, `agent.auto_recovery_cycles`,
  `providers.<id>.request_timeout_seconds`, and the `compression.*` settings. The built-in repetition
  guard only cuts in after ~130k characters, which is too loose for us. **[upstream + opinion]**

## oMLX observations (from the agent side)
- `agora-main` serves `Qwen3.8-Flash-Next-oQ4e-mtp` since 2026-12-11 (MTP build; was the plain 4-bit).
  Hermes is unaffected because it only calls the alias.
- **Logs:** the oMLX server log is `~/.omlx/logs/server.log` in the operator's home, world-readable, so `hermes`
  can tail it. The LaunchDaemon's `/opt/homebrew/var/log/omlx.log` stays empty. Each request logs
  `Chat completion: model=<folder>, N tokens in Xs (tok/s)`. MTP logs `MTP path activated … batch=1` and
  per-request `accept=x/y`.
- MTP speeds up single requests only (+45% measured by the research project). Under concurrent load, check
  the log before trusting the number (Q-B7).

## Scripting to keep context small (`code_execution`) — decision 2026-12-16
**Decision (operator): keep the `code_execution` toolset enabled.** Do not cut it in a later trim. Reason:
processing data in a script and returning only the result keeps Hermes's context short, which matters for
non-coding work too.
- What it is: `execute_code` = programmatic tool calling (`tools/code_execution_tool.py`). Hermes writes Python
  that can call `web_search`, `web_extract`, `read_file`, `write_file`, `search_files`, `patch`, `terminal`
  over RPC; only the script's stdout returns to the model. Per-session persistent kernel. Env is scrubbed of
  `*_API_KEY`/`*_TOKEN`/`*_SECRET`; its tool calls still pass the approval gate (incl. the remote-write guard).
  `code_execution.mode: project` (default). **[upstream: source]**
- **Blocked wherever nobody can approve it** (`approval/gate.py`): `-q` one-shots, cron and unattended turns
  (`single_query_mode`/`cron_mode`/`unattended_mode: deny`). Runs in an interactive CLI chat (used 2026-12-11)
  and asks for one approval per script over Discord. So a Plane-triggered turn can't use it. Don't set any of
  those modes to `approve` (opens all dangerous commands); find a narrower opening if the pipeline needs it.
  **[tested 2026-12-16 + source]**
- Without it Hermes scripts through `terminal` (awk/grep/python), which works unattended and is also
  context-cheap, but can't call Hermes tools from the script. **[tested]**
- Test 2026-12-16, 1.5 MB / 8,347-line `agent.log` (~400k tokens, 3× the context), level counts + top
  WARNING loggers. Both runs exact. `execute_code` asked for but blocked (`-q`) → terminal `awk`: 10 tool
  calls, 10 s, ~51.7k input tokens (50.2k cached), 1.1k output. File tools only (`read_file`/`search_files`):
  19 calls, 18 s, ~71.4k input (65.8k cached), 2.2k output. Neither read the whole file: Qwen used grep-style
  search, so the gap is modest here; it grows on tasks with no grep shortcut. An interactive `execute_code`
  run is still untested. **[tested]**

## Still open
- Cross-check with the research project (Q-A2/A4/A6 + Q-A5 practice).
- What `hermes update` does after `git pull` (env rebuild step), for a pinned upgrade.
- Exact `state.db` path; LNP and keychain behaviour under a LaunchDaemon.

## Plane connection (T-PIPE-04, 2026-12-29)

- Hermes's own Plane user and token (`PLANE_API_KEY`, vault → push-env). Native MCP client, `mcp_servers.plane` in the
  overlay: bare `uvx` resolves to Hermes's managed uv, so nothing was installed. Address, workspace and project ids are in
  gitignored files (`config.local.yaml`, `skills/agora-plane/references/projects.md`; both have an `.example`).
- `hermes mcp test plane` lists every tool the server has. The `include` list only applies at load: check the log line
  `registered 5 tool(s)` in `~/.hermes/logs/agent.log`. Tool names have two underscores: `mcp__plane__workitem`.
- A new server needs a gateway restart (SIGUSR1). The overlay merge never removes a key, so a key dropped from the overlay
  must also be taken off the host by hand (done once, for the deprecated `connect_timeout`).
- **First supervised run:** the record of the first workload ticket, built before Hermes had access. About two minutes.
  Assignee, In Progress, link, comment and Done, all as the `hermes` user, checked in Plane's history. No other item touched.
- **Hermes edited its own skill** during that run (lessons learned), which shows up as overlay drift. Useful parts were moved
  into the repo; rule 7 now says to report suggestions instead. Run `plan` before `apply`, or such an edit is overwritten unseen.
- It mistyped the GitHub owner name once and recovered; the skill now has it check the name first.
