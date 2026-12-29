# agora — Requirements

> The spec agora is built against. Tasks and open questions live in
> [TODO.md](../TODO.md) §3, not here. Internal names and hosts are in `CLAUDE.local.md`.

## Shared — applies to every track

### Purpose
agora is the operations layer for local AI agents on the LLM host: install, pin, monitor,
upgrade and recover. Claude operates the agents. The agents don't maintain themselves.

### Scope
**In (v1):**
- Hermes on the LLM host, pinned (Track 1).
- OpenCode on the LLM host, pinned, native under its own `coder` account (Track 2).
- A per-agent overlay recording every customisation, reapplied after upgrades.
- A Claude-run upgrade routine (back up, upgrade, reapply overlay, smoke test; on failure, stop and repair by hand).
- Release and security watching, with alerts to the operator.
- Integration with Plane, OpenCode, GitHub and Discord.
- Health checks across the setup: each agent plus its link to the model endpoint.

**Out:**
- OpenClaw. It stays on the VPS, on Telegram.
- Agents upgrading or maintaining themselves.
- Serving and monitoring the model (oMLX/Qwen) already exists. agora only checks reachability.
- Anything that needs admin rights on the LLM host (oMLX, Podman, system settings,
  LaunchDaemon plist install). The operator does these by hand from commands agora provides.
- A generic multi-agent framework (see Multi-agent stance).

### Decisions
| # | Decision | Notes |
|---|---|---|
| D1 | Separate project from the research project | The research project suggests what to try. agora decides what goes on the LLM host and verifies it. |
| D2 | Claude operates the agents | Install, upgrade, recovery. No self-upgrading. |
| D3 | One dedicated macOS user per agent, native (not containerised) | File and permission isolation, plus direct Metal and memory access. Kept alive by a **LaunchDaemon with `UserName=<agent>`**, because a per-user LaunchAgent won't start when nobody is logged in. *Confirmed by the research project (Q-A1, Q-A3).* |
| D4 | Agent accounts have no sudo | Per-user install, so Claude can upgrade and repair inside the account. Admin steps stay manual. |
| D5 | Claude gets in over SSH via Tailscale | Key for the agent account only. Nothing exposed to the public internet. |
| D6 | One shared model for all agents | The best current local Qwen, served once via oMLX. |
| D7 | Agents use a stable model alias, not oMLX directly | E.g. `local-best`, so a Qwen swap doesn't reconfigure agents. For now the alias is the oMLX model name or alias. A gateway is a **deliberate future step**, built only on real need (several engines, per-agent keys or budgets). **Not LiteLLM:** the research project dropped it after a backdoored release (1.107.0, 2026-11). |
| D8 | Built-in monitoring first | Use `hermes dashboard` and add-ons. Build only what covers the whole setup: upgrade tooling, an endpoint check, one health view across agents. Verify version and port at install time. |
| D9 | Existing model monitoring stays as is | macmon plus mlxtop (Q-C2, resolved 2026-12-18). |
| D10 | Watching ≠ upgrading | About weekly release and advisory check. Alert the operator only on **a security fix** or **a feature they care about**. Otherwise stay pinned. |
| D11 | Nothing upgrades without the operator's go-ahead | No drift. |
| D12 | Customisations live in the repo as an overlay | Config tweaks, patches, token and loop limits. Reapplied and checked after every upgrade. |
| D13 | Upgrade routine | 1) Read the changelog for breaking changes. 2) Back up the agent home and config. 3) Upgrade. 4) Reapply the overlay. 5) Smoke test. 6) On any failure, stop with the agent held down and a full pre-upgrade copy kept; fix forward, or restore that copy by hand. No automatic rollback (operator 2026-12-26: rollback is rare and in-place downgrades are fragile). |
| D14 | Hermes autonomous within hard limits | Picks up tickets and runs OpenCode without asking. Each task gets its own branch and sandbox and a time and token cap. If stuck, it reports and moves to the next item (D23). |
| D15 | Merging stays with the operator | Hermes opens the PR. Never push to `main`. |
| D16 | Code on GitHub, to start | Self-hosted Git is open (Unscheduled). |
| D17 | Discord for Hermes | A thread per ticket plus an alerts channel. Telegram stays with OpenClaw. |
| D18 | Designed for several agents, built for Hermes and OpenCode | OpenCode is the second agent that triggers extracting shared pieces. |
| D19 | OpenCode runs native under a non-admin `coder` account, not a container | First workloads are native Mac apps that must build with `xcodebuild` / `swift test`, and a Linux container can't do that. A separate account keeps Plane, Discord and GitHub tokens out of reach of model-written code. *Research project Q-B2.* |
| D20 | Hermes is the referee and holds the credentials | `coder` commits locally and has no GitHub token. Hermes re-runs the done-when tests on the coder's branch, then pushes and opens the PR. A GitHub rule on `main` (PR required) enforces D15. *Research project Q-B3, Q-B6.* |
| D21 | Python is allowed on the LLM host, via an agora-managed uv Python per agent account, never the agent's own environment | Host-side scripts (upgrade routine, watcher) may use Python. Each account gets its own uv-installed, pinned Python for agora's scripts, independent of the agent: Hermes's venv is replaced on every upgrade, so tooling built on it would break exactly when an upgrade or repair needs it. Install it when a script first needs it; simple checks can stay shell. Supersedes the kickoff working assumption "plain shell on the host". Operator decision 2026-12-11. |
| D22 | Pipeline commits are authored as the operator, with an `Assisted-by: <tool> <version>:<served model>` trailer | Same pattern as the operator's other AI-assisted commits; no machine account "until GitHub pushes back" (a terms change, or a rejected push). The trailer names the model oMLX actually served, never the alias, and carries no email (co-author emails credit strangers). It's added in code on `coder` before the referee runs, because changing a commit afterwards changes its SHA. The referee rejects commits without it. Hermes pushes and opens PRs with the operator's own fine-grained PAT; the operator merges, with required approvals at 0, since a PR's author can't approve it. No agent ever adds `Signed-off-by`. Forks: Hermes pushes only to the operator's fork, and the operator opens any upstream PR, following that project's AI policy. Branch commits stay unsigned; don't require signed commits on `main`. Operator decision 2026-12-27, from the research project's findings. |
| D23 | Try and report beats stop and wait | Operator 2026-12-28. Hermes keeps the project moving without waiting for approval or merges: it takes `Todo` items first, then `Backlog` (`Backlog` means ready enough to build; less ready items live elsewhere), builds on unmerged branches, makes sensible choices where an item is unclear and records them, and shows work that can't pass as a draft PR. Why: a wrong attempt costs local compute and a closed PR; waiting costs days. Still fixed: only the operator merges (D15), requirements aren't rewritten, operator-owned items and hard stops hold, and each item has a cap on runs and time. |
| D24 | Who owns what in the ticket system | Operator 2026-12-29; expected to evolve as trust in Hermes grows. The Plane-host project runs Plane as a service (hosting, accounts, access) and changes work items only when the operator asks. Each app project owns its backlog: content, order, readiness, what "done" means. agora owns how Hermes works items, written once for every project. Whoever does the work moves the item. The operator sets priorities, reviews and merges. Why: three projects had started giving each other process instructions. |

### Hard constraints
- No upgrade without explicit operator go-ahead (D11).
- No sudo for agent accounts. Never ask for it, never work around it (D4).
- No secrets in the repo. Record where a credential lives, never its value.
- No push to `main`, by agents or by agora (D15).
- Every customisation made on the LLM host is recorded in that agent's overlay **in the same
  session** it's made. An unrecorded fix is a future upgrade breakage (D12).
- No LiteLLM (D7).

### Multi-agent stance
- **Generic where it costs nothing:** a folder per agent, an account per agent, the overlay
  pattern, the upgrade routine as a per-agent template, the shared model alias.
- **Specific everywhere else:** each agent's install, smoke tests and Discord setup.
- No generic framework until a second agent is running. Then extract what's common.

Each agent gets its own macOS account, a pinned version, an overlay, a smoke test and a
Discord channel. Shared pieces sit above them: the upgrade routine, the model endpoint, SSH access.

### Repo shape (illustrative, created as needed)
```
agents/
  hermes/    version.lock  overlay/  smoke-test/  notes.md
  opencode/  version.lock  overlay/ (opencode.json, AGENTS.md rules, limits)  smoke-test/  notes.md
shared/
  upgrade-routine/   # per-agent template
  endpoint-check/
  access/            # ssh/tailscale notes, no secrets
src/agora/           # Python tooling run from the operator's machine
```

### Definition of done (v1, spans Tracks 1 and 2)
1. Hermes and OpenCode installed under their own accounts, each pinned to one version.
2. A **real** Plane ticket produces a GitHub PR via OpenCode, and the operator gets a Discord update.
3. Claude has done one **practice upgrade** end to end, with the overlay reapplied. (A rollback rehearsal was dropped: fix forward, operator 2026-12-26.)

## Track 1 — Hermes install and operations (HERMES)

### Requirements
- `hermes` macOS account, non-admin, created by the operator.
- Hermes installed per-user, pinned. The version is recorded in `agents/hermes/version.lock`.
- Always on via a LaunchDaemon (`UserName=hermes`). agora generates the plist and the
  operator installs it.
- Hermes's model config points at the stable alias (D7), not a raw oMLX model path.
- Overlay in `agents/hermes/overlay/` covers every config change, patch and limit (token and
  loop caps that prevent spinning). It is applied by tooling, never by hand-only edits.
- Backup covers the Hermes home, config, memory and state. The exact paths depend on Q-A2.
- **Endpoint check:** the alias is reachable, and a minimal completion plus a tool call
  succeed through it.
- **Smoke test (Hermes-only):** basic chat, a tool call, a cron job, and Qwen reachable via
  the alias. The full pipeline smoke test is Track 2.
- **Upgrade routine** (D13) implemented for Hermes: full pre-upgrade copy, smoke test, stop and hold on failure.
- **Release watch** (D10): detects new releases and advisories and produces an alert only on
  the two triggers. The schedule and wording are open.
- Built-in dashboard enabled where useful (D8). Which parts are worth it is open (Q-A6).

### Track 1 done when
Hermes runs pinned and always on, passes its smoke test, and Claude has upgraded it once with
the overlay reapplied.

## Track 2 — Coding pipeline (PIPE)

### Requirements
- `coder` macOS account, non-admin, no GitHub or Plane or Discord tokens (D19).
- OpenCode installed native under `coder`, pinned in `agents/opencode/version.lock`, with an
  overlay (opencode.json, AGENTS.md rules, limits).
- Hermes starts OpenCode per ticket. Mechanism is open: `opencode serve` under `coder`
  (try first) or SSH to `coder@localhost`.
- Per-task guardrails: own branch, time cap, token cap, and a stuck/loop definition. Values open.
- Hermes re-runs the ticket's done-when tests on the coder branch, then pushes and opens the PR (D20).
- GitHub branch protection on `main` requires a PR.
- Discord: a thread per ticket, plus an alerts channel. Status also posted to the Plane ticket.
- **Pipeline smoke test (v1 acceptance):** dummy Plane ticket → Hermes picks it up → OpenCode
  makes a trivial change on a branch → PR opens → status posted to Plane and Discord.
- First real workload: a small native menu bar app with no security-sensitive code, so
  failures point at the pipeline. Second workload: a password-manager rebuild.

### Track 2 done when
A real Plane ticket yields a PR, and the operator gets the Discord update.

## External reference notes
- **Update (T-HERMES-01):** the port is confirmed upstream as `127.0.0.1:9119`. The introducing
  version isn't documented. The monitoring plugin and `hermesd` weren't found upstream.
  Details in `agents/hermes/notes.md`. Original note:
- Hermes dashboard: `hermes dashboard`, reported as shipping in v0.16+ on port 9119. It covers
  status, chat, sessions, channels, skills, the MCP catalog, API keys, memory and webhooks.
  Also reported: a monitoring plugin (tokens/s, CPU/GPU, thermal, power) and `hermesd`, a
  third-party TUI tailing the agent, gateway, error, cron and crash logs. **Unverified.**
  These came from a quick lookup during the concept conversation and get checked in T-HERMES-01.
