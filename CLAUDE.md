# agora — Project Context for Claude Code

> **File roles:** CLAUDE.md (this file) = project context. `TODO.md` = task register.
> `docs/requirements.md` = the spec. `CLAUDE.local.md` = internal details (gitignored).

## User
The operator: a technical practitioner who runs several local AI agents and self-hosted
services across home local LLM hardware, a VPS and laptops, linked by Tailscale. Committed files
never name the user or their employer. Both live in `CLAUDE.local.md`, so this file reads
correctly in any teammate's session.

## This Project
agora is the operations layer for local AI agents on the LLM host, the operator's local LLM hardware
that serves a local Qwen model via oMLX. It installs, pins, monitors, upgrades and recovers
the agents. **Claude does the operations work. The agents never upgrade themselves.** v1
covers two agents. **Hermes** is an always-on coding orchestrator that watches a self-hosted
Plane for tickets. **OpenCode** is the coding agent Hermes drives, and it produces GitHub
PRs. The design supports several agents, but only these two get built.

Why: experience with an earlier agent (OpenClaw) showed that the risk isn't falling behind
on releases. The risk is that upgrades wipe local fixes. agora makes "stable and pinned"
safe and makes every upgrade repeatable and reversible.

- **Full requirements:** [docs/requirements.md](docs/requirements.md) (decisions D1–D24 are there)
- **Task register:** [TODO.md](TODO.md) is the only durable task list. Read it before
  planning any work.
- **Internal details:** `CLAUDE.local.md` is gitignored. Read it every session. It holds
  the user's name, host details, internal project names and credential workflows.

## Input / Output
- **Input:** upstream release notes and security advisories (Hermes, OpenCode), the agents'
  live state on the LLM host (read over SSH), and the operator's go-ahead for any upgrade.
- **Output:** pinned installs on the LLM host, per-agent overlays and version locks in this
  repo, smoke-test results, and alerts and status sent to the operator (via Discord).

## Interface
Claude Code (CLI) on the operator's machine. It runs this repo's Python tooling locally and
reaches the LLM host over SSH via Tailscale, as the agent's own non-admin account.

## Key Integrations
- **LLM host:** SSH over Tailscale into `hermes` (and later `coder`). No sudo.
- **oMLX:** OpenAI-compatible endpoint serving Qwen. agora only checks that it's reachable
  through the stable model alias. It never manages it.
- **Plane** (self-hosted on the VPS): ticket source for Hermes.
- **GitHub:** PR target. `main` is protected and requires a PR.
- **Discord:** Hermes's channel. One thread per ticket, plus an alerts channel.

## Tech / Tooling
- **Python 3.14** via **pyenv** (interpreter) + **uv** (env/deps). Commit `pyproject.toml`,
  `.python-version` and `uv.lock`. Do NOT use venv directly, Poetry, Conda or Pipenv.
- Python is fine on the LLM host too (D21): a separate, pinned uv-managed Python per agent
  account for agora's scripts, installed when a script first needs it. **Never use an agent's
  own environment** (e.g. Hermes's venv): upgrades replace it. Simple checks can stay shell.
- Repo layout follows a folder per agent (`agents/<name>/` with `version.lock`, `overlay/`,
  `smoke-test/`, `notes.md`), plus `shared/` for the upgrade routine, endpoint check and access
  notes. Create these as Track 1 work needs them. Don't pre-build them.
- **No generic multi-agent framework** until a second agent is actually running. Then pull
  out what turned out to be common (D18).

## How to Work With This User
- Be direct and concise. Say briefly why before doing anything non-trivial.
- **Nothing upgrades on the LLM host without the operator's explicit go-ahead** (D11).
  Watching releases is fine. Acting on them is not.
- **Secrets:** the only store is `.env.local` (ansible-vault, gitignored; template `.env.local.example`).
  Deliver to an agent with `scripts/push-env.sh`. Never source the vault into Claude's shell,
  and never put a secret in argv, output or a committed file. Keychain holds only the SSH key passphrase.
- Anything needing admin rights on the LLM host (LaunchDaemon plist install, oMLX, Podman,
  system settings) is a manual step for the operator. Write the exact commands and hand them over.
- **Native first.** Before designing any mechanism, check what Hermes and OpenCode already ship (`hermes skills
  list`, the optional skills, the CLI docs and source). If the native route needs a missing tool (for example `gh` for
  the GitHub skill), propose installing it; don't route around it. Propose something custom only with a stated reason
  the native mechanism can't work. Why: custom plumbing is code the operator has to maintain beside the vendor's, and
  it has happened repeatedly (session state; `gh` → raw API and a hand-rolled git credential helper).
- Ask rather than assume when something is ambiguous. Keep operator steps to one or two at a time.
- **`collateral/` is input to Claude only.** Never write there, or in `temp/` (operator scratchpad). What Claude writes for the
  operator or others goes in `output/` (gitignored: drafts, replies, briefs) or `docs/` (committed, generic).
- Treat research-project answers as input. Note which are tested findings and which are
  opinion, and verify version and port details live at install time.

---

## Tracks

> Each track's slug prefixes its item IDs in `TODO.md`: `T-<SLUG>-<nn>`.

### Track 1 — Hermes install and operations (HERMES)
- **Objective:** Hermes installed under its own `hermes` account, pinned to one version,
  and kept alive by a LaunchDaemon. It reaches Qwen through the model alias, its
  customisations are captured as an overlay, and Claude can upgrade it on demand with a smoke
  test (fix forward; a failed upgrade stops with a full copy to restore by hand).
- **Status:** In progress. v1.1.1 pinned (upgraded 2026-12-26 with the new routine, T-HERMES-08/09 done), overlay applied, gateway runs as a LaunchDaemon via agora's launch wrapper, Webapp up. Next: release watcher (T-HERMES-10).
- **Depends on:** Nothing. This is the first track.

### Track 2 — Coding pipeline (PIPE)
- **Objective:** OpenCode installed native under a `coder` account and pinned. A real
  Plane ticket flows Plane → Hermes → OpenCode → PR on GitHub, with status posted to Plane
  and Discord. Together with Track 1's practice upgrade, this completes the v1
  definition of done.
- **Status:** In progress. T-PIPE-01 done (2026-12-18): `coder` account, OpenCode v2.6.4 pinned and update-locked,
  oMLX-only overlay, smoke test and verify pass. T-PIPE-02 done (2026-12-27): Hermes drives OpenCode over the SSH
  machine `coder-local` with the `agora-opencode` skill; git handoff via a bare clone; e2e and reboot tests pass.
  T-PIPE-04's D22 pieces done (2026-12-27): operator identity on `coder`, `agora-attribute` trailer step, referee check.
  2026-12-28: PAT + `gh` for Hermes, GitHub round trip, first workload ticket built. 2026-12-29: Hermes connected to Plane, that ticket
  merged and Done. Next: A2 through Plane, then the schedule, then Discord.
- **Depends on:** Track 1. It may build on the Hermes install, but Track 1 must not be built
  to depend on anything here.

**Further tracks:** None yet. (Candidates live in TODO.md → Unscheduled: self-hosted Git,
a PR review step, a second agent.)

---

## Environment
First started: CLI
Date: 2026-11-30

---

## Session State

> Forward-looking operating context only. Archaeology lives in `docs/session-state.md`.
> Task state lives in `TODO.md`.

**Last (2026-12-29):** **the first workload ticket is finished end to end: coded, tested, merged, and set to Done in Plane by
Hermes** (VOL-6 / A1; the build and the Plane update were two runs). Hermes has its own Plane user and token and the native MCP
client (5 tools). `agora-plane` v0.2.1 ran once, for that record only; `agora-opencode` v0.7.0 is **not run yet**. D24 agreed:
who owns what in Plane. No cron job exists; Hermes doesn't pick up work by itself yet. Detail: `docs/session-state.md`.

**Next session — pick up here:**
1. Cold start: re-read CLAUDE.md, CLAUDE.local.md, TODO.md, both agents' notes. Check that `feat/t-pipe-04-first-workload` is
   merged, then branch from `main`. Run Hermes `verify`, the endpoint check and `agents/opencode/verify.sh` (24 checks).
   Weekly release check is overdue.
2. **A2 (VOL-7), supervised:** first build through Plane from pickup to PR (operator: "let's do A2 tomorrow"). One-shot cron job
   with skills `agora-plane` and `agora-opencode`, limited to one item; it should pick VOL-7 itself. Watch the state moves in
   Plane's history. Run overlay `plan` afterwards: Hermes edited its own skill last time (rule 7 now forbids it).
3. If A2 goes well: the 5-minute cron job (check a fire is skipped while one runs), with the operator's go-ahead.
4. **Ask once, not urgent:** turn on "delete head branches on merge" for the workload repo (stacked PRs need it to move to `main`;
   also merge commits, not squash).
5. Later: Discord; T-PIPE-05 provenance metric and diff scan; `agora-referee` for Xcode projects (needed by C1); T-PIPE-03.
6. Pending small items: file the drafted Webapp upstream issue (operator approves); TODO.md duplicate PIPE sections;
   scratch/smoke artefacts on `coder`/`hermes`; T-HERMES-10 release watcher.

**Continuity reminders:**
- The research project's answers to Q-A5 … Q-C2 (dated 2026-11-29) only arrived on 2026-12-18: digest in
  `docs/research-answers.md`. They're input, not decisions. Q-C2 resolved (mlxtop). OpenCode stays on 2.6.4 despite
  its "stay on 1.19.x" advice (operator, 2026-12-18).
- LiteLLM is ruled out as a gateway (D7). Don't propose it.
- Never run `hermes doctor --fix` (drops config fields), and never `hermes update` (the marker refuses it;
  T-HERMES-08 does its own checkout). Always call Hermes by full path.
- Agent accounts follow `shared/access/macos-service-accounts.md` (incl. `com.apple.access_ssh`).
- `agora-main` moved to the MTP build (2026-12-11). Its +45% holds for single requests only. Logs:
  `agents/hermes/notes.md` → "oMLX observations". Qwen4 waits for oMLX 0.8.6 (TODO.md Unscheduled).
- After a reboot the LLM host waits for a FileVault unlock. UPS/KVM is another assistant's job, not agora's
  (operator 2026-12-23). agora's bar: every service it runs restarts on its own after a restart/reboot.
- The repo is **public**: host-specific overlay values go in gitignored `overlay/config.local.yaml`.
- Never click the Webapp's "Update available" (its own git-fetch check; the marker refuses it anyway).
- `code_execution` stays enabled (operator decision; notes.md → "Scripting to keep context small").
- `security-guidance` plugin: on, warn mode only (2026-12-27). The referee scans task diffs (T-PIPE-05).
- OpenCode: never run `opencode upgrade`; call it by full path (`~coder/.local/opt/opencode/v2.6.4/opencode`).
  `coder` reuses Hermes's oMLX key for now (separate keys: TODO Unscheduled). Unattended runs (`--auto`) have
  default allow-all permissions until T-PIPE-03.
- D22: task commits get the operator identity and `Assisted-by` trailer only via `agora-attribute` on `coder` (never by
  prompting, never the alias). `coder` holds no tokens; Hermes pushes the referee-tested SHA by name.
- GitHub: Hermes uses `gh` (file store `~hermes/.config/gh/hosts.yml`); never pass a token in argv (incl. `git -c
  credential.helper=…`). Rotation: vault → push-env → re-run gh login → gateway SIGUSR1. Hermes never merges, approves
  or closes PRs, never pushes `main` (skill rule; the operator merges). Pushing a PR's head SHA to `main` merges it.
- D23: Hermes doesn't wait for approval or merges. `Todo` = do first, `Backlog` = ready enough to build; less ready items live
  elsewhere (`Draft`, same Plane group as `Backlog`: match states by name). Tickets reach OpenCode word for word, never reworded.
- D24: the Plane-host project runs the service; app projects own their backlogs; agora owns how Hermes works items. Whoever does
  the work moves the item. Don't send process instructions to other projects.
- `coder` can't run app-hosted or UI tests (`testmanagerd` needs a desktop session); `swift test` and builds work.
- New accounts: use the global `macos-service-account` skill (Claude writes admin commands, never runs sudo).

**Session continuity:** Next session is a cold start. Re-read CLAUDE.md before doing
anything. Sessions are never re-entered. End-of-session updates cover three layers: this
brief, `docs/session-state.md` and `TODO.md`.
**No PR just for session close** (operator, 2026-12-11): commit and push state to the current branch, and
add to its open PR if one exists. Next session: if that branch is merged, branch from `main`. If not, keep
working on it so the state ships with the next real PR.
