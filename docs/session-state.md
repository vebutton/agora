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

**Closed:** T-HERMES-11 (new, agreed this session), T-HERMES-06. PR #1 merged (`b669a3e`); the session's
work merged as PR #2 (`f9a04e7`). `reminders/` gitignored (first triage sheet). Order 06 → 05 → 04 agreed.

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

**Secrets standard (operator decision):** ansible-vault `.env.local` is the single store; Keychain only
for the SSH key passphrase. Reasons: it travels to the Linux VPS and other machines, gives one reviewable
list, and Keychain can't serve a LaunchDaemon account anyway (locked login keychain). `scripts/push-env.sh`
delivers one value via SSH stdin into an agent's `.env` (tested with dummy values first). Rule: never source
the vault into Claude's shell. The script moved from `shared/secrets/` because `.gitignore` ignores every
`secrets/` dir (kept as a safety net). Key renamed `OMLX_STUDIO_API_KEY` → `OMLX_API_KEY`.

**oMLX:** alias `agora-main` (per-model `model_alias` in oMLX; Sage proposed `hermes-main`/`coder-main`,
but one alias per model means two agents sharing a model can't each have one). Context test: a 196,057-token
prompt was accepted at a "128k" setting; the operator then left oMLX at flash-next's native 262,144. Hermes
compacts at 131,072 (confirmed).

**T-HERMES-06 (overlay):** ruamel.yaml round-trip (comment-preserving; tested identical on the baseline).
Findings while building: `hermes-agent` skill can't be disabled (38 disabled, not 39); a skill body quoting
`name: security-reviewer` caused a false positive, fixed by reading frontmatter only; 52 bundled plugins
live in the checkout, now tracked via `hermes plugins list --json`. Self-update: every path goes through
`evaluate_update_admission`. Chose the root-owned `/etc/hermes/image-provenance.json` over the install
stamp (`source: commit-build`), which `hermes` could edit and the installer rewrites.
- Mistake caught by the permission classifier: a test of the refusal gate included a real
  `hermes update --yes`, which would have upgraded without go-ahead if the gate failed (D11). It didn't run.
  The confirmation used only `--check` (exit 2) and `--plan` ("NOT updatable in place").
- Open questions answered: why Hermes has no native "non-default config" management (the live file is its
  only truth; migrations rewrite it; no drift check). Idea parked in Unscheduled: overlay-only config.

## 2026-12-11 — Session 2, continued: D21, endpoint check, LaunchDaemon

**Closed:** T-HERMES-05 (PR #4). **Decided:** D21, Python is allowed on the LLM host via a separate uv-managed
Python per agent account, never the agent's own environment. It replaced a kickoff working assumption ("plain
shell on the host") that had no recorded reasoning. **Release check:** v1.0.1 and v1.0.2 are out with no
security fixes, so no action.

**T-HERMES-04 (in progress):** upstream's LaunchAgent template (`hermes_cli/gateway_launchd.py`) was the
model. We dropped its osascript wrapper, which exists only so LAN connects get past Local Network Privacy in
a per-user session; we kept `--external-supervisor`, KeepAlive SuccessfulExit=false, throttle 30, ExitTimeOut 60,
and `HERMES_SUPERVISED_CHILD=1`. A 40 s foreground trial showed the gateway idles with no platforms, listens on
loopback only and stops cleanly on SIGTERM. The operator installed the daemon; checks pass.
- Found: in 1.0, `hermes chat` fails with `service_manager_unavailable` unless a gateway runs.
- First Hermes→Qwen chat passed (17×23=391). The model misnamed itself ("qwen3-coder-plus"): models don't
  reliably know their own name.
- The operator's first interactive session: overlay visible (6 skills, 18 tools); Hermes is eager to act; one
  terminal's colours were unreadable. `temp/` gitignored (operator scratchpad).
- **Reboot test passed (T-HERMES-04 closed):** the operator rebooted and unlocked FileVault over SSH without a
  console login. The gateway was back under launchd about 3 minutes after boot; verify, the endpoint check and a
  chat all passed. The first completion took 22.5 s (cold model load).

## 2026-12-16 — Session 3: push guard, smoke test, plugin trim, Webapp

**Closed:** T-HERMES-07 (PR #7), T-HERMES-12 (PR #8). New and closed in-session: T-HERMES-12.

**Push guard (T-PIPE-04 input):** earlier notes overstated it. Read in the v1.0.0 source
(`approval/detection/remote_vcs.py`): turns Hermes starts itself refuse pushes to `main`/`master`,
`--all/--mirror`, `gh pr merge`, `gh api` writes and releases. Feature-branch pushes and `gh pr create`
are allowed. Notes and TODO corrected.

**T-HERMES-07:** overlay `agent.disabled_toolsets` [browser, computer_use, image_gen, tts, vision]
(operator picks; code_execution and web kept) and `display.show_reasoning: false`. Config is read per turn,
so no gateway restart was needed. Chat, tool calls (independently checked over SSH) and a Hermes-created
cron job (ran twice unattended, then removed) all passed. Old v0.23.5 home deleted (2.9 GB, operator OK).
Plugin trim: 40 disabled. Finding: model providers aren't toggleable plugins, and `openai`/`xai`/etc. in
the list are image backends, so oMLX was never at risk. `ddgs` isn't installed, so search uses the keyless
public ring (exa, parallel, firecrawl, keenable); the operator accepted it. Email was ruled out (needs a
mailbox; rarely checked). ntfy was kept but inert (it is two-way, so it needs a private topic or self-hosting).
security-guidance was left off (it only scans Hermes's own writes, not OpenCode's).

**Python decisions:** code_execution kept (operator: context savings, and Qwen works around Python blocks).
`execute_code` is blocked in `-q`, cron and unattended turns, and no allowlist exists for it. Test on a 1.5 MB log:
the terminal-awk path used ~52k input / 10 calls vs file tools ~71k / 19 calls, both exact. Decision recorded under
T-PIPE-04: set `unattended_mode` and `cron_mode` to `approve` once the outside-Hermes controls exist. Reason: the
guards match shell text, and any Python bypasses them already.

**T-HERMES-12:** the plan was a dashboard daemon, but `hermes dashboard` is deprecated in v1.0.0 (the Webapp
replaces it), so the operator chose Webapp always on + dashboard on demand.
- Found: tailscale serve already had 443 → oMLX, so the Webapp uses 8443. A loopback bind has no sign-in
  unless `webapp.public_url` is set. tcp:8443 was blocked by the tailnet ACL (Studio-local curl worked;
  the operator fixed the ACL).
- Built: gitignored `overlay/config.local.yaml` support (the repo is public), `scripts/webapp-auth-values.py`
  (operator generates the hash in their own terminal; values → vault → push-env), and
  `scripts/hermes-dashboard.sh` (SSH tunnel; stops on Ctrl-C).
- Fixed: `apply` replaced unchanged lists and dropped trailing comments. The existing idempotency test had
  been failing on `main` since PR #7.
- Username `op-athens`. Webapp "Update available" is its own git-fetch check, unaffected by `updates.check`.

**Ruled out / changed:** a dashboard LaunchDaemon (deprecated upstream); binding the Webapp to the tailnet IP
(boot-order and firewall risk); `0.0.0.0` (LAN exposure); a narrow `execute_code` allowlist (doesn't exist).

## 2026-12-18 — Session 4: coder account, OpenCode install, overlay, smoke test, verify

**Closed:** T-PIPE-01 (PR #9). Q-C2 resolved (mlxtop). Research answers for Q-A5 … Q-B7 received and recorded as input.

**Atlas overview:** a v2 refresh was written and then reverted by the operator ("dire"). Don't touch
`.atlas/overview.md` until the atlas-overview skill is corrected.

**Account skill:** built global skill `~/.claude/skills/macos-service-account/` (generic: works on any Mac, inputs for
host/key/alias). Audit mode tested on `hermes` (13/13 after fixing `IsHidden` parsing: dscl prints it as
`dsAttrTypeNative:IsHidden`). Safety rule: only add to `com.apple.access_ssh` if the group exists, since adding creates
it and locks out other SSH users. The operator plans to copy it to another Mac for a separate project.

**`coder`:** first key made with `!` had no passphrase (the in-session prompt isn't interactive); the operator remade it
in a terminal. Admin block run by the operator; verify 13/13; Xcode 27.3 / Swift 6.4.4 work as `coder`.

**OpenCode version:** repo moved to `anomalyco/opencode`. 2.6.0 (Desktop rework) landed the day before with 3 patches in
24 h. Recommended 2.5.1; the operator chose 2.6.4 after a pros/cons. Advisories: four high/critical, all server/web UI.

**Install:** release zip, sha256 cross-checked, signed; versioned dir + symlink. Updater source read: default policy
`notify`; skipped by env or `"update": "disable"`; can only install via recognised methods, which our path isn't.
Surprise: `service status` and `models` start a background server (stopped each time).

**Research answers:** the full 2026-11-29 response plus a 2026-12-18 update arrived via another assistant. Digest in
`docs/research-answers.md`. Weighed its "stay on 1.19.x" (community report about sandbox wrappers); kept 2.6.4 because
the account is the boundary. Recorded Q-B4: `agora-main` for both agents, ≥48K, thinking on.

**Overlay:** 2.x schema differs from the 1.x the research assumed (`providers`, `settings.apiKey`, `policies`,
`agents.title.model`). Key via push-env to `~/.config/agora/omlx.env` + `.zshenv` export (`{file:}` would read the
`KEY=` line). Tested: reasoning in `reasoning_content`; `chat_template_kwargs.enable_thinking=false` disables it.
Policies deny all providers but `omlx`, integrations, web search, pairing. Operator installed the root-owned system copy.
`opencode run` hung 300 s until stdin was closed.

**Smoke + verify:** Swift Roman-numeral fixture; 10/10, 14 s. Verify 17/17; its first run caught a stale `config=` path
in `version.lock` (fixed).

**Ruled out / deferred:** OpenCode 1.19.x; 2.5.1; root-owned install dir (costs a sudo step per upgrade); separate oMLX
key now (TODO Unscheduled); copying `shared/access` docs to the other project (copy the skill instead).

## 2026-12-23 — Session 4 close-out

**Atlas overview:** the corrected skill (v3.0) ran twice: intent block copied verbatim, framing reconciled with the
operator's intent (Hermes as coding orchestrator, software factory), then tenses fixed for the new "built vs planned"
rule. The earlier "don't touch `.atlas/overview.md`" note above no longer applies.

**Decisions (operator):** T-PIPE-02 is the next task, ahead of T-HERMES-08. UPS/KVM is out of scope (another
assistant handles it; O9 closed); agora only needs its services to restart on their own after a reboot, now part of
T-PIPE-02's done-when.

## 2026-12-26/27 — Session 5: Hermes v1.1.1, T-PIPE-02 closed, D22 attribution built

**Closed:** T-HERMES-08, T-HERMES-09 (upgrade routine; Hermes v1.0.0 → v1.1.1), T-PIPE-02. T-PIPE-04's token-free
pieces done. Branch `feat/t-hermes-08-upgrade`.

**Upgrade routine:** fix-forward with a full copy, no rehearsal, no automatic rollback (operator: rollback has more cons
than pros). Non-admin gateway restart = `kill -USR1 <pid>` (drains, exits 75, launchd relaunches via the wrapper).
Settings walk-through: `cron.proactive` and `display.prompt_suggestion` on; never trim to save local-model calls.

**T-PIPE-02:** the operator rejected a custom `opencode serve` mechanism in favour of Hermes's native one (Sage brief,
option C): SSH machine `coder-local` (restricted key in `~coder/.ssh/authorized_keys`), own `agora-opencode` skill
(symlinked path, 900 s cap, background runs, run files on `coder`). No `approvals.tools` rules; provenance becomes a
referee metric (T-PIPE-05). Git handoff: Hermes keeps a bare clone, fetches over `coder-local`, checks the tip equals
the referee-tested SHA, pushes by SHA (why: `agents/hermes/notes.md` → "Git handoff"; operator wants this in the
shareable how-it-works doc). Found: OpenCode can exit 0 mid-task (check the work, resume with `--session`);
`HERMES_CRON_TIMEOUT` is inactivity-based; zsh `"$sha:r…"` mangles refspecs. Tests: cron long run (660 s), e2e
(SMOKE-1), reboot with nobody logged in (SMOKE-2). Webapp redial quirk: upstream issue drafted, not filed.
`security-guidance` plugin on in warn mode; the referee will scan task diffs (T-PIPE-05).

**D22 (attribution):** from the research project's findings. Operator as author, `Assisted-by: OpenCode <ver>:<served
model>` trailer, operator's own fine-grained PAT, operator merges (approvals 0), no Signed-off-by, forks via the
operator's fork only. Built: `coder` git identity (gitignored `agents/opencode/overlay/config.local.yaml`,
`useConfigOnly`), `agora-attribute` (rewrite + `--check`; served model = oMLX `model_settings.json` alias mapping,
confirmed in `server.log`), skill v0.4.0, verify 22/22, e2e SMOKE-3 passed (`bb6e122`).

**Memories banked:** record-the-why (design reasoning goes in notes for the how-it-works doc).

## 2026-12-28 — Session 5 (cont.): GitHub round trip

**T-PIPE-04 GitHub side:** operator's fine-grained PAT (agora-sandbox only, expires 2027-12-28) in
`~hermes/.hermes/.env`, probed with requests that create nothing. Hermes strips `GITHUB_TOKEN` from every command
(Tier-1), so the native route is `gh` (v2.108.0 pinned for `hermes`, lock `agents/hermes/tools/gh.lock`) logged in from
the file into gh's file store plus `gh auth setup-git`; Hermes verify checks it. `enforce_admins` on for agora-sandbox
`main`. Skill v0.5.0: push the tested SHA by name, PR via `gh pr create`, never merge/push `main`/force-push.
`agora-attribute` now incremental. SBX-1 round trip opened PR #2; my protection test then merged it (pushing a PR's
head to `main` is a command-line merge); a commit in no PR is refused (GH006).

**Rules banked:** native-first (CLAUDE.md, from Sage): check what Hermes/OpenCode ship before building plumbing.
Never pass a token in argv, `git -c credential.helper=…` included (operator rejected it).

**Next agreed:** operator creates the first workload's repo (public) and adds it to the PAT → Claude sets
`enforce_admins` → first workload task the SBX-1 way → Plane → Discord. Private-repo access only if needed.

## 2026-12-28 — Session 6: first workload ticket, D23, Plane groundwork

PR #10 (`feat/t-hermes-08-upgrade`) was already merged; new branch `feat/t-pipe-04-first-workload` from `main`.

**Process:** `collateral/` is input to Claude only; Claude's replies and briefs go in `output/` (operator). Four files moved.

**Workload project's questions answered** after live tests on `coder`: SwiftPM tests and menu bar app builds work, app-hosted tests
don't (`testmanagerd` loads only in Aqua/LoginWindow sessions). Operator completed Xcode's first-launch setup.

**OpenCode reads a repo's `CLAUDE.md`** when there's no `AGENTS.md`; the workload's says "no code here". Marker-word test confirmed it;
`OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` stops it. **`agora-referee`** replaced the stand-in, which could never pass a repo with no
code: 13/13 good/bad commits, then a real OpenCode run on a throwaway clone (45 s, `TESTED`).

**VOL-6 (A1):** cron job `agora-vol-6`, skill v0.6.0, about 4 min to PR, one run, first green test at 67 s. Checked on GitHub. Gap: Plane
never showed In Progress, because Hermes has no Plane access. Claude knew that beforehand and should have raised it before
starting. Operator: no workarounds, so VOL-6 wasn't fixed up by hand.

**D23, try and report:** Claude's first design (Todo only, merged dependencies, stop when stuck) was too cautious; the operator wants
Hermes to progress the project and report. `Backlog` implies ready enough to implement. Ruled out: assignment as a trigger
(one more operator step), sharing the operator's Plane token (history couldn't show who changed what), a webhook from the
VPS (polling needs nothing inbound). A3 in the workload project says "Not ready to build" but sat in `Backlog`; they were told.

**Tailnet:** the lookup failure looked like DNS but was a missing policy rule between the two hosts' tags (`no matching peer`). The
tailnet's maintainer added a one-way rule for 443; tested from `hermes`.

## 2026-12-29 — Session 6 (cont.): Hermes connected to Plane, first ticket Done

**Result:** the first workload ticket (VOL-6 / A1) is finished: coded by OpenCode, checked by the referee, merged by the
operator, and set to Done in Plane by Hermes. The build (2026-12-28) and the Plane update (2026-12-29) were two runs; one
run that does both is next (A2, VOL-7).

- **D24, who owns what:** three projects had begun sending each other process instructions, and agora had added to it by
  accepting the Plane-host project's process table. One shared page now settles it (`output/`, gitignored).
- **Connection:** `PLANE_API_KEY` via vault and push-env; `mcp_servers.plane` in the overlay with an `include` list; ids and
  address in gitignored files. Details and gotchas: `agents/hermes/notes.md` → "Plane connection".
- **Skill `agora-plane` v0.2.1:** states matched by name, a check for an existing pull request before any item is started,
  `Blocked:` comments, merge counts as acceptance, no self-editing of deployed skills (Hermes had done that).
- **Not adopted** from the Plane-host project: "an open PR doesn't count as a met dependency" (D23 says build on it).
- **Open point:** new items in the workload project still default to `Backlog`, which means ready. That's the app project's call.

## 2026-12-31 — Session 7: first build through Plane

**Result:** A2 (VOL-7) went from Plane pickup to PR #4 in one unattended run, and the operator merged it. Plane still says In
Progress: Hermes moves it to Done on its next run. Health checks passed beforehand.

- **Wrong lesson in Hermes's memory:** it left `device` out of `write_file`, blamed the tool and saved a workaround. Fixed in the
  skill (v0.7.1) and in its memory. Details: `agents/hermes/notes.md` → "First build through Plane".
- **Overlap check done:** a slot that came due during the run didn't start a second one.
- "Delete head branches on merge" is on for the workload repo.
- Next: the 5-minute cron job, with the operator's go-ahead (T-PIPE-04).
