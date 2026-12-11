# Session State — Archaeology

> Backward-looking detail: thread-by-thread work, decisions and reasoning, ruled-out
> paths, commits, memories banked. The forward-looking brief lives in CLAUDE.md ->
> Session State. Consult this file on demand when depth is needed.

## 2026-11-30 — Session 1: research, account, install, overlay decisions

**Closed:** T-PROJ-01, T-HERMES-01, T-HERMES-02, T-HERMES-03. Q-A2, Q-A4 and Q-A6 resolved.
All work is on branch `chore/t-proj-01-resolved` (local, not pushed). The name predates its scope.

**T-HERMES-01 (research):** upstream docs, release notes, the installer and source were read.
Findings are in `agents/hermes/notes.md`. Pin v0.23.5, confirmed by the operator. Releases land
every 4–7 days, and each "patch" carries ~1k commits. Upstream has no macOS LaunchDaemon
mode. The dashboard is confirmed at 127.0.0.1:9119, and the monitoring plugin and `hermesd`
weren't found. The research-project cross-check wasn't done. Later research-project input:
never run `hermes doctor --fix` (recorded with related upstream issues).

**T-HERMES-02 (account):** this went through several iterations before landing on the pattern
in `shared/access/macos-service-accounts.md`.
- Ruled out: `sysadminctl -password -`, which prompts, and a pure-dscl creation, which was too
  complex for the operator.
- Wrong diagnosis: the first SSH failure was blamed on `Password '*'`. The cause was actually
  `pam_sacl`, because Remote Login on the LLM host is limited to listed users. Fix:
  `com.apple.access_ssh`, now a required step.
- Detail: sshd logs under `sshd-session` (OpenSSH 10).
- Operator's SSH alias: `agora-hermes-ts`. The key and hostname are in CLAUDE.local.md.

**T-HERMES-03 (install):** the installer from the v0.23.5 tag (sha256 checked) was run over SSH as
`hermes` with `--commit a428f534… --non-interactive --skip-browser --skip-computer-use`.
- No sudo was needed and no service was installed.
- Recorded in the repo: `version.lock` and `baseline/config.v0.23.5.yaml`.
- The pinned SHA was first recorded wrongly as the annotated tag object (`bdd68e22`), then corrected.

**Overlay decisions** (all recorded in notes.md → "Install as done", none applied yet; values are for T-HERMES-06):
- Call Hermes by full path only (`/Users/hermes/.local/bin/hermes`). Non-interactive ssh reads only `.zshenv`.
- `updates.check: false`. It's only a passive check that reports. The real self-update paths
  (`/update` in chat, the dashboard's Update now) still need blocking.
- `curator.enabled: false`.
- Skills: keep github, systematic-debugging, test-driven-development, requesting-code-review,
  codebase-inspection. The other 39 go in `skills.disabled`. `simplify-code` and `claude-code`
  trials are in Unscheduled.
- `skills.creation_nudge_interval: 0`. Memory: enabled, `nudge_interval: 0`, user profile off.
- Loop limits: hard_stop_enabled true (the `subagent` and `api_server` platforms otherwise get no hard
  stop), web searches 10, subagents 3, max_turns 60, run_budget_seconds 1800. All provisional.
- Telemetry is opt-in and off. Pin it false explicitly.

**T-HERMES-05 (started, blocked on the operator):** oMLX is on `:8000`, all interfaces, key required,
no alias. The current model is Qwen3.8-Flash-Next-4bit. Open: model choice (the research project
may propose another), key placement, context length, whether the bind is intentional.

**Proposed but not agreed:** order T-HERMES-06 → 05 → 04, so the first config change goes through the overlay.

## 2026-12-10 — Session 2: merge, v1.0.0 re-pin, T-HERMES-05 answers

**Closed:** T-HERMES-11 (new, agreed this session). PR #1 merged (`b669a3e`), branch deleted.
`reminders/` gitignored (first triage sheet). Work is on branch `chore/t-hermes-11-repin-v1`.

**T-HERMES-11 (re-pin):** Hermes v1.0.0 landed 2026-12-08 while v0.23.5 sat unused. The operator chose a
clean reinstall over waiting for v1.0.1 or staying put: nothing to preserve, so it's the cheapest point
to move, and the next 1.0.x can be the practice upgrade (T-HERMES-09).
- `~/.hermes` moved to `~/.hermes.v0.23.5-bak`; tag installer (sha256 = website copy) run with
  `--no-gateway-service` added. Exit clean, v1.0.0 @ 2e0157dd verified, no service.
- Ruled out: `hermes update` in place (runs the config migration we distrust; no state worth keeping).
- Findings and overlay deltas in `agents/hermes/notes.md` → "v1.0.0 re-pin". Headline: max_turns and
  delegation.max_iterations defaults are now unlimited; installer enables 4 default plugins.

**T-HERMES-05 answers (operator):** model `Qwen3.8-Flash-Next-4bit`; context is oMLX's default 32k,
raise to 128k; `:8000` all-interfaces bind was a leftover, now loopback (verified with lsof as `hermes`).
