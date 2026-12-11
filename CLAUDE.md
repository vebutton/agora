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

- **Full requirements:** [docs/requirements.md](docs/requirements.md) (decisions D1–D20 are there)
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
- Ask rather than assume when something is ambiguous. Batch questions.
- Treat research-project answers as input. Note which are tested findings and which are
  opinion, and verify version and port details live at install time.

---

## Tracks

> Each track's slug prefixes its item IDs in `TODO.md`: `T-<SLUG>-<nn>`.

### Track 1 — Hermes install and operations (HERMES)
- **Objective:** Hermes installed under its own `hermes` account, pinned to one version,
  and kept alive by a LaunchDaemon. It reaches Qwen through the model alias, its
  customisations are captured as an overlay, and Claude can upgrade it and roll it back on
  demand with a smoke test.
- **Status:** In progress. v1.0.0 pinned, overlay applied, endpoint check passing. LaunchDaemon next.
- **Depends on:** Nothing. This is the first track.

### Track 2 — Coding pipeline (PIPE)
- **Objective:** OpenCode installed native under a `coder` account and pinned. A real
  Plane ticket flows Plane → Hermes → OpenCode → PR on GitHub, with status posted to Plane
  and Discord. Together with Track 1's practice upgrade and rollback, this completes the v1
  definition of done.
- **Status:** Not started.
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

**Last (2026-12-11):** Merged since last brief: PR #3 (session close), PR #4 (D21 host Python, T-HERMES-05
endpoint check, closed). **T-HERMES-04 in progress** on branch `chore/t-hermes-04-launchdaemon` (pushed, no PR
yet): the operator installed `/Library/LaunchDaemons/com.agora.hermes-gateway.plist`; the gateway runs as
`hermes` under launchd; chats work through it (1.0 CLI chats *need* a running gateway); verify now checks
the daemon. The operator has chatted interactively. **Pending: the reboot test.**

**Next session — pick up here:**
1. Cold start: re-read CLAUDE.md, CLAUDE.local.md, TODO.md and `agents/hermes/notes.md`. If this brief is
   not on `main`, it lives on branch `chore/t-hermes-04-launchdaemon`: check it out.
2. Reboot test (T-HERMES-04): the operator restarts the Studio and does not log in. Then run
   `uv run python -m agora.hermes_overlay verify`, `ssh agora-hermes-ts sh -s < shared/endpoint-check/check.sh`
   and a one-shot chat (`/Users/hermes/.local/bin/hermes chat --oneshot -q "..."`). All pass → close 04, open the PR.
3. Then T-HERMES-07 (smoke test): trim toolsets, decide bundled plugins, hide reasoning text, enable the webapp
   on loopback (proposal in TODO.md), delete `~hermes/.hermes.v0.23.5-bak`.

**Continuity reminders:**
- Q-A2, Q-A4 and Q-A6 are resolved (2026-11-30). The rest of Q-A5 … Q-C2 were never answered by the research project.
  They're open in TODO.md §3. Don't treat any of them as settled.
- LiteLLM is ruled out as a gateway (D7). Don't propose it.
- Never run `hermes doctor --fix` (drops config fields), and never `hermes update` (the marker refuses it;
  T-HERMES-08 does its own checkout). Always call Hermes by full path.
- Agent accounts follow `shared/access/macos-service-accounts.md` (incl. `com.apple.access_ssh`).

**Session continuity:** Next session is a cold start. Re-read CLAUDE.md before doing
anything. Sessions are never re-entered. End-of-session updates cover three layers: this
brief, `docs/session-state.md` and `TODO.md`.
