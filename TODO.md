# agora — ToDo

> The single durable task register. Committed, so every line stays generic: people's
> names, hosts, internal product names, credentials and customer-tied dates live in
> `CLAUDE.local.md` and are referenced, never copied here. Build and resolution dates
> are fine.

## Rules
- **ID:** `T-<SLUG>-<nn>`. Permanent, never reused, never renumbered. Numbered per track.
- **Slugs** come from CLAUDE.md → Tracks, plus `PROJ` for project/repo plumbing that
  belongs to no track. A new track is added to CLAUDE.md first, by agreement, never
  invented here.
- **An item is work that finishes.** Anything that recurs, or would never close, is a
  Standing operation (section 4): no ID, no checkbox.
- **Track and deliverable are fixed at creation.** If the deliverable changes, close the
  item with a pointer and open a new one that references the old ID. Don't retitle.
- **New items** append at the end of their track. Propose each one with a proposed ID
  and wait for agreement.
- **Closed items** stay in place, ticked: `(resolved YYYY-MM-DD: outcome)`. Move them to
  Archive only when the resolution no longer informs current work.
- **Item detail is current state only:** what's left, what it waits on, priority,
  dependencies, pointers. What happened and when goes in `docs/session-state.md`.
- **Open questions live only here** (section 3). Requirements and design docs point to
  this section instead of keeping their own lists.
- **This is the only durable task list.** The in-session todo tool is scratch. At end of
  session, reconcile it into this file, and give every open or next-step line written to
  `docs/session-state.md` an ID or an Unscheduled line, or drop it deliberately.
- **Refer to items by ID everywhere** (CLAUDE.md, docs, commit messages), never by
  position ("pickup item 3"). A commit that does an item's work names its ID.

## 1. Items

### PROJ — Project and repo plumbing
- [x] T-PROJ-01 Create the remote GitHub repo and push the first commit (resolved 2026-11-30: public at vebutton/agora)

### HERMES — Track 1: Hermes install and operations
- [x] T-HERMES-01 Research the current Hermes release: install method, file layout (config/memory/state), version to pin, known bad releases, dashboard pieces (resolved 2026-11-30: pin v0.23.5 confirmed by the operator; findings in agents/hermes/notes.md; the research-project cross-check was not done)
- [x] T-HERMES-02 Operator creates the non-admin `hermes` account and installs the SSH key. Claude verifies SSH over Tailscale (resolved 2026-11-30: key-only `hermes` account, SSH verified)
- [x] T-HERMES-03 Install Hermes per-user under `hermes`, pinned, and record `agents/hermes/version.lock` (resolved 2026-11-30: v0.23.5 @ a428f534, clean checkout, no service installed)
- [x] T-HERMES-04 Generate the LaunchDaemon plist (`UserName=hermes`). Operator installs it. Verify Hermes survives reboot with nobody logged in (resolved 2026-12-11: reboot with no console login; gateway back under launchd, verify + endpoint check + chat pass)
- [x] T-HERMES-05 Point Hermes at the stable model alias and build the endpoint check (`shared/endpoint-check/`) (resolved 2026-12-11: Hermes on `agora-main` via the overlay; `shared/endpoint-check/check.sh` passes on the host, failure paths tested)
- [x] T-HERMES-06 Create `agents/hermes/overlay/` and the tooling that applies and verifies it, including token and loop limits (resolved 2026-12-10: overlay + plan/apply/verify applied and passing; self-update blocked by root-owned marker, `hermes update --check` exits 2)
- [x] T-HERMES-07 Hermes smoke test: chat, tool call, cron job, Qwen via alias (resolved 2026-12-16: all pass; toolsets and 40 bundled plugins trimmed via the overlay; v0.23.5 backup home deleted)
- [x] T-HERMES-08 Upgrade routine (D13) with backup, implemented for Hermes (resolved 2026-12-26: `agora.hermes_upgrade`; launch wrapper + Node link plist installed; v1.0.0 → v1.1.1 done with it, smoke passed; full-copy backup, no automatic rollback (fix forward, operator); notes.md → "Upgrade routine")
- [x] T-HERMES-09 Practice upgrade end to end, with the overlay reapplied (resolved 2026-12-26: v1.0.0 → v1.1.1 for real. Rollback rehearsal dropped by the operator: fix forward, repair by hand from the full copy)
- [ ] T-HERMES-10 Release and advisory watcher that alerts only on security fixes or wanted features (D10)
- [x] T-HERMES-11 Re-pin Hermes to v1.0.0 by clean reinstall, re-baseline the config, recheck the overlay decisions (resolved 2026-12-10: v1.0.0 @ 2e0157dd, `baseline/config.v1.0.0.yaml`, decisions stand with deltas in agents/hermes/notes.md → "v1.0.0 re-pin")
- [x] T-HERMES-12 Browser UI for Hermes from the operator's Macs over Tailscale (resolved 2026-12-16: gateway Webapp always on via `tailscale serve` :8443 with password sign-in; deprecated dashboard on demand via `scripts/hermes-dashboard.sh`)
- [ ] T-HERMES-13 Revisit `hermes backup` / `hermes import` as the native backup and restore for the upgrade routine (today: agora's rsync copy of `~/.hermes`, operator 2026-12-26)

### PIPE — Track 2: Coding pipeline
- [x] T-PIPE-01 Operator creates the non-admin `coder` account. Install OpenCode native, pinned, with `agents/opencode/overlay/` (resolved 2026-12-18: `coder` account verified 13/13; OpenCode v2.6.4 pinned by binary sha256, self-update locked; overlay: oMLX the only provider via user + root-owned system policies; smoke test 10/10; `agents/opencode/verify.sh` 17/17)
- [x] T-PIPE-02 Decide and implement how Hermes starts OpenCode (`opencode serve` first, SSH fallback) (resolved 2026-12-27: SSH machine `coder-local` + own `agora-opencode` skill, git handoff via bare clone; e2e and reboot tests pass)
- [ ] T-PIPE-03 Per-task guardrails: branch per task, time and token caps, stuck/loop detection
- [ ] T-PIPE-04 Wire Plane (ticket intake + status), Discord (thread per ticket + alerts) and GitHub (Hermes pushes, `main` protected)
- [ ] T-PIPE-05 Pipeline smoke test with a dummy Plane ticket
- [ ] T-PIPE-06 First real workload ticket → PR → Discord update (closes v1 together with T-HERMES-09)

## 2. Item detail

### HERMES
- **T-HERMES-04:** plist `agents/hermes/launchd/com.agora.hermes-gateway.plist` (modelled on upstream's
  LaunchAgent; `--external-supervisor`, KeepAlive SuccessfulExit=false, no osascript wrapper) installed by
  the operator 2026-12-11 in the system domain. Gateway runs as `hermes` under launchd; a chat through it
  works; verify checks the installed plist and the launchd parent. Reboot test passed 2026-12-11. After a
  restart the host waits for a FileVault unlock (operator: UPS, KVM, Tailscale; not a major constraint); first reply after boot ~22 s (model load). Re-check Local Network Privacy for the tailnet in
  Track 2. Since 2026-12-26 the plist runs agora's launch wrapper and takes Node from `~hermes/agora/node` (T-HERMES-08).
- **T-HERMES-05 (closed):** run the check with `ssh agora-hermes-ts sh -s < shared/endpoint-check/check.sh`
  (settings via `ENDPOINT_*` env vars, e.g. for `coder` later). It checks: reachable, no-key refused, alias
  listed, a completion returns text (512 tokens of room: the model reasons first; at 20 it returns none).
  oMLX allows the model's native 262,144; Hermes compacts at 131,072.
- **T-HERMES-06 (closed):** how-to lives in `src/agora/hermes_overlay.py` and notes.md. Cosmetic open point:
  keys new to a section land after that section's trailing comments.
- **T-HERMES-07:** **Smoke test passed 2026-12-16** (verify + endpoint check before and after). Overlay:
  `agent.disabled_toolsets` [browser, computer_use, image_gen, tts, vision] (operator; code_execution and web
  kept) and `display.show_reasoning: false`; the running gateway picked both up without a restart (config is
  read per turn), and `tool_search` finds none of the disabled tools. (1) chat via gateway: 8 s, no reasoning
  text. (2) tool calls: terminal `sw_vers` + file write + read-back, matched by an independent SSH check.
  (3) cron: Hermes created a 1-minute job; the gateway ran it unattended twice (`ok`), then removed. Each
  run was a full LLM turn of ~40-55 s and the next run is timed from completion (input for Q-B7).
  Browser UI moved to T-HERMES-12 (dashboard, not webapp). Display skin: not pinned; only if the colour
  issue recurs. **Closed 2026-12-16:** old home `~hermes/.hermes.v0.23.5-bak` (2.9 GB) deleted (operator OK).
  Bundled plugins: 40 disabled in the overlay (list and reasons in `overlay/config.yaml`), `snapshot-bundled`
  re-recorded, verify passes, regression chat (terminal + web search) passes. Findings: model providers
  (incl. `custom` → oMLX) are not toggleable plugins; `openai`/`xai`/`openrouter`/`deepinfra` in the list are
  image backends. `ddgs` isn't installed, so `web` uses the keyless ring (exa, parallel, firecrawl, keenable:
  anonymous public tiers, queries leave the tailnet; operator accepted 2026-12-16). Plugin changes reach the
  running gateway's platform adapters only at its next restart (all disabled ones are unconfigured anyway).
  **Resolved 2026-12-27 (operator):** `security-guidance` enabled in warn mode (never block). It only scans Hermes's
  own `write_file`/`patch`/`skill_manage`, not OpenCode's edits; the referee scans task diffs instead (T-PIPE-05).
  `ntfy-platform` kept but inert: it is two-way (topic messages become Hermes turns), so on public ntfy.sh it
  needs a private topic + read token, or a self-hosted server, before it is configured.
- **T-HERMES-08 (closed 2026-12-26):** checkout + Hermes's own completion tail (`source_completion.py
  --finish-update`, which also rebuilds the Webapp), gateway held by the launch wrapper. Details: notes.md →
  "Upgrade routine".
- **T-HERMES-12 (closed 2026-12-16):** `hermes dashboard` turned out deprecated in v1.0.0 (replaced by the
  gateway Webapp), so: **Webapp always on** (part of the gateway, no extra daemon): overlay `webapp.enabled`,
  loopback 127.0.0.1:9120; `webapp.public_url` (the tailnet URL, in the gitignored `overlay/config.local.yaml`,
  repo is public) is what turns the sign-in on for a loopback bind behind a proxy. Operator ran
  `sudo tailscale serve --bg --https=8443 http://127.0.0.1:9120` (443 already serves oMLX) and opened tcp:8443
  to the Studio in the tailnet ACL. Sign-in: `dashboard.basic_auth` via `HERMES_DASHBOARD_BASIC_AUTH_{USERNAME,
  PASSWORD_HASH,SECRET}` (vault → push-env; made by `scripts/webapp-auth-values.py`). Tested: unauthenticated
  `/` → 302 `/login`, `/api/*` → 401 (tailnet and loopback); operator signed in from a Mac. **Dashboard on
  demand:** `scripts/hermes-dashboard.sh` (SSH `-L` to loopback 9119, stops on Ctrl-C; up in ~10 s). The
  Webapp's "Update available" banner is its own git-fetch check, separate from `updates.check`; the update
  button is refused by the marker, never use it. Bundle rebuild on upgrade → T-HERMES-08.

### PIPE — Track 2: Coding pipeline
- [x] T-PIPE-01 Operator creates the non-admin `coder` account. Install OpenCode native, pinned, with `agents/opencode/overlay/` (resolved 2026-12-18: `coder` account verified 13/13; OpenCode v2.6.4 pinned by binary sha256, self-update locked; overlay: oMLX the only provider via user + root-owned system policies; smoke test 10/10; `agents/opencode/verify.sh` 17/17)
  - 2026-12-18: `coder` created by the operator with the service-account pattern; key `agora_coder-ed25519`, alias
    `agora-coder-ts`, in `com.apple.access_ssh`. Verify 13/13 PASS; Xcode 27.3 + Swift 6.4.4 usable with no admin setup.
    Record: `shared/access/coder-account.md`.
  - 2026-12-18: OpenCode v2.6.4 installed from the release zip (sha256 checked, Developer ID signed) to
    `~coder/.local/opt/opencode/v2.6.4/`; self-update off via config + env, and the install path defeats its updater.
    `agents/opencode/version.lock` + `notes.md`.
  - 2026-12-18: overlay v1 (`agents/opencode/overlay/`): oMLX the only provider via policies, thinking on (title agent off),
    131k context, global AGENTS.md. `opencode run` answered from `omlx/agora-main`. Root-owned system policies installed
    by the operator and loaded.
  - 2026-12-18: smoke test `agents/opencode/smoke-test/run.sh`: 10/10 PASS (OpenCode 14 s, tests untouched by hash,
    referee re-ran `swift test` on golden tests, all messages from `omlx`). Details in `agents/opencode/notes.md`.
  - 2026-12-18: `agents/opencode/verify.sh`: 17 checks (pin, signer, symlink, overlay hashes, system policies owner/content,
    update lock, key presence, only model `omlx/agora-main`, no service running). 17/17 PASS. Closed.
- [x] T-PIPE-02 Decide and implement how Hermes starts OpenCode (`opencode serve` first, SSH fallback) (resolved 2026-12-27: SSH machine `coder-local` + own `agora-opencode` skill, git handoff via bare clone; e2e and reboot tests pass)
  - 2026-12-26: research answer received (digest `docs/research-answers.md` → "T-PIPE-02 follow-up"): **option C**,
    Hermes v1.1's own SSH machines (`hermes machines add coder-local coder@localhost`), OpenCode run as `coder` per call,
    referee as `coder`, Hermes fetches the branch over git+SSH and pushes the tested SHA. Needs Hermes ≥ v1.1 (done).
  - 2026-12-27: **wiring done, main risk retired.** Hermes key `~hermes/.ssh/coder-local-ed25519` (no passphrase: machine SSH
    runs `BatchMode`), restricted line in `coder`'s `authorized_keys` (`from=127.0.0.1,::1`, no forwarding, `no-user-rc`),
    localhost host key pinned (matches the tailnet fingerprint), `hermes machines add coder-local … --key …` `[agent:on]`.
    Tested: chat and a gateway cron job run `device="coder-local"` as `coder` and plain calls as `hermes`; `opencode run
    --standalone --auto --archived --format json` over Hermes's key exits 0 with a `sessionID`. Details: notes.md →
    "SSH machine coder-local". **Held by operator for later:** local 2.x `opencode` skill, `approvals.tools` narrow deny
    rules, verify checks for the machine/key/authorized_keys. Then: git remote to `coder`'s repo, end-to-end with the
    smoke fixture driven by Hermes, reboot test.
  - 2026-12-27 decisions (operator): **(1) skill:** our own `agora-opencode` skill shipped by the overlay (deployed by
    apply, hash-checked by verify, listed in inventory), not upstream's `opencode` (stale 1.x flags, same-account, drives
    the TUI). Scope: start, resume and report OpenCode only (referee and git fetch/push separate). OpenCode via a stable
    symlink `~coder/.local/bin/opencode` → pinned version. Per-run cap 900 s until O2 (T-PIPE-03). One `opencode run
    --session <id>` per step, not the TUI. **(2) no `approvals.tools` rules.** File-tool rules can't tell coding from
    other writes and would hobble Hermes; the application's code only lives on `coder`, and only the referee-tested SHA
    is pushed. Hermes-written code is monitored, not blocked: provenance (who wrote each changed file) is a metric
    (T-PIPE-05). Revisit `coder-local` deny rules only if Hermes coding on `coder` shows up in practice.
    **(3) verify (done 2026-12-27):** expected values in `agents/hermes/overlay/machines.yaml` (public only).
    `agora.hermes_overlay verify`: registry entry fields, key mode 600 + fingerprint, localhost ED25519 host key in
    `known_hosts`, live hop (`id -un` = coder, `~coder/.local/bin/opencode --version` = OpenCode pin, StrictHostKeyChecking=yes).
    `agents/opencode/verify.sh`: exactly one `authorized_keys` line for Hermes's key, with the recorded options (18 checks).
  - 2026-12-27: **`agora-opencode` skill written and deployed** (`overlay/skills/agora-opencode/SKILL.md`, a managed file;
    listed in inventory). Background run with output, stderr and exit code in files on `coder` (`~/work/runs/<task>/<n>.*`),
    because `terminal` cuts foreground calls at 180 s (max 600) and a gateway restart would lose the process handle;
    `process wait` in 180 s steps. Tested: a one-shot Hermes chat followed it end to end on a scratch repo (`~/work/repos/
    scratch`, bare origin `~/work/scratch-origin.git`, kept for the git step): worktree, prompt file, background run, exit 0,
    session id, commit by OpenCode's own `write` + git (29 s). **Gaps found:** (a) `coder` has no git identity, so commits
    read `coder <coder@Studio.local>` (would publish the hostname on GitHub): set a pipeline identity, T-PIPE-04;
    (b) provenance can come from the run's `.jsonl` (OpenCode's tool calls), T-PIPE-05; (c) cron turns have their own
    `HERMES_CRON_TIMEOUT` (600 s default, seems inactivity-based): test a long run from cron before relying on it.
  - 2026-12-27: **git handoff mechanism tested** (proposed design, why and details: `agents/hermes/notes.md` → "Git
    handoff"). Hermes keeps a bare clone, `git fetch`es the task branch from `coder` over the `coder-local` key (new
    `~hermes/.ssh/config` alias), checks the tip equals the tested SHA, pushes that SHA by name. Fetch, SHA mismatch
    and push-by-SHA (to a local stand-in) all worked. Then: the alias is overlay-managed (`overlay/ssh/config`) and
    verify logs in through it; skill v0.2.0 step 7 does the handoff, tested through Hermes (match, and a late commit →
    mismatch, nothing pushed). Left for T-PIPE-04: the GitHub push side, clone location (now `~hermes/work/repos/
    <repo>.git`), coder's git identity.
  - 2026-12-27: **long run from cron passed** (gap (c) closed). The cron limit is inactivity-based; a 660 s cron turn
    with two OpenCode runs completed. OpenCode can exit 0 mid-task (Qwen ended a turn without the tool call): caught by
    the no-commit rule and recovered with `--session`; pitfall added to the skill (v0.2.1). Feeds T-PIPE-03 (stuck
    and loop detection) and the referee (T-PIPE-05): never trust the exit code alone.
  - 2026-12-27: **end-to-end run passed** (smoke fixture, cron, ~70 s): skill steps 0–6 → stand-in referee 7/7 →
    step 7 handoff, tip = tested SHA. Skill v0.3.0 adds an OpenCode activity summary to the report (`agora-run-summary`
    on `coder`, in the OpenCode overlay, verify-checked) so dashboard sessions show what OpenCode did.
    **Left for T-PIPE-02:** reboot test (operator: reboot + FileVault unlock), then the `security-guidance` decision.
  - 2026-12-27: **reboot test passed.** Operator rebooted and unlocked FileVault, nobody logged in. At 42 s uptime: Hermes
    verify OK (daemon running, live hop to `coder`), endpoint check OK (first completion 21 s, cold model), OpenCode verify
    19/19. A cron job created after the reboot ran the full end-to-end again (SMOKE-2, ~80 s): referee 7/7, tip = tested
    SHA `709399b`. Then `security-guidance` enabled in warn mode (tested: a write containing `eval(` got the
    warning back). **T-PIPE-02 closed.**
  - 2026-12-26 (earlier): **waiting on research.** Operator: use Hermes's own mechanism for driving coding agents rather than a
    custom one (an SSH dispatcher was proposed and rejected); LaunchDaemon effort is not a factor. Hermes ships an optional
    `opencode` skill (terminal/process tools, `--attach`) that assumes same-account execution. Brief for Sage
    (gitignored, `output/20261226-t-pipe-02-brief-for-sage.md`): native cross-account mechanism?
    `--attach` execution side? serve auth handoff? branch transfer and referee location?
- [ ] T-PIPE-03 Per-task guardrails: branch per task, time and token caps, stuck/loop detection
- [ ] T-PIPE-04 Wire Plane (ticket intake + status), Discord (thread per ticket + alerts) and GitHub (Hermes pushes, `main` protected)
  - 2026-12-27: **D22 token-free pieces done.** `coder`'s git identity = the operator's (gitignored `agents/opencode/
    overlay/config.local.yaml`, `user.useConfigOnly`); `agora-attribute` on `coder` rewrites task commits with the
    `Assisted-by: OpenCode <ver>:<served model folder>` trailer (model from oMLX's alias mapping, confirmed in its server
    log), and `--check` is the referee's rule (stand-in referee calls it). Skill v0.4.0 step 5; verify 22/22; e2e from
    cron passes (SMOKE-3; `agents/hermes/notes.md`). Left: PAT (vault → push-env), `main` ruleset check, push + PR body,
    Plane and Discord.
  - 2026-12-28: **PAT delivered.** Operator's fine-grained PAT, expires 2027-12-28, repo `agora-sandbox` only (the test
    repo), as `GITHUB_TOKEN` in `~hermes/.hermes/.env` (template `.env.local.example`). Probed with requests that create
    nothing: sandbox Contents and Pull requests write accepted (422 on invalid input), Administration refused; every other
    repo refused (403). The first probe caught Contents left read-only (operator fixed). Never pass the token in argv
    (`git -c credential.helper=…` included): the push step needs a helper that reads it from the file.
    `agora-sandbox` `main` (classic protection): PR required, 0 approvals, no force-push or deletion, signatures off; gap:
    admins can bypass (`enforce_admins` off) — proposed to turn on. Hermes has no `gh` CLI (use the API or install it).
  - 2026-12-28: **`gh` v2.108.0 pinned for `hermes`** (native route for the bundled `github` skill; Hermes strips
    `GITHUB_TOKEN` from commands by design, so env passthrough can't work). Logged in from the `.env` token into gh's
    file store, `gh auth setup-git`; verify checks it (`GH` lines). Tested from cron. Next: push by SHA from the bare
    copy + PR via the `github` skill on agora-sandbox (and a refused push to `main`); our skill: never merge.
  - 2026-12-28: **admin bypass off on `agora-sandbox` `main`** (`enforce_admins` on, operator go-ahead). Rules now also
    bind the operator (and Claude via the operator's login): no direct push, force-push or delete; PR merges unchanged
    (0 approvals, no checks). It does not stop the token merging a PR: "Hermes never merges" is a skill rule, not
    GitHub-enforceable (a required approval would block the operator too, as PR author). Apply the same to each
    project repo when it's added to the PAT.
  - 2026-12-28: **first GitHub round trip passed** (SBX-1 on agora-sandbox, PR #2; `agents/hermes/notes.md` → "GitHub
    access"). Skill v0.5.0: step 7 pushes the tested SHA by name, step 8 opens the PR with `gh`, never merge/push `main`.
    `agora-attribute` now rewrites only unattributed commits (follow-up pushes stay fast-forward). `coder` clones
    public repos from GitHub without credentials. Protection: a commit in no PR is refused; pushing a PR's head to
    `main` merges it (my test merged PR #2 that way). Open: private repos (`coder` can't clone without a token);
    sandbox reset (the fixture task is now done on `main`); Plane and Discord.
  - 2026-12-28: **next order agreed** (operator): the operator creates the first workload's repo (**public**) and adds it
    to the PAT; Claude sets `enforce_admins` on its `main` and reads its protection; first workload task the SBX-1 way;
    then Plane intake/status, then Discord. Private-repo access only if a workload goes private. `coder` has Xcode 27.3
    (`xcodebuild` works) for the menu bar app.
  - 2026-12-28 (later): **ready for the first workload task on the `coder` side.** Its repo checked (public, protection as the
    sandbox, PAT accepted). `agora-referee` and `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT` deployed, verify 24/24, real OpenCode
    run from an empty repo passes. Skill v0.6.0 applied on `hermes`, verify OK. Plane intake: take only `Todo`
    items (`Backlog` = draft); a dependency counts as met when its PR is merged; `In Progress` at pickup, `Done` = merged.
  - 2026-12-28 (evening): **first real workload ticket built** (first workload, VOL-6, PR #2 open, operator merges). Ticket text
    handed over by hand, word for word; one OpenCode run, referee `TESTED`, ~4 min from pickup to PR (`agents/hermes/notes.md` →
    "First workload ticket"). Next: Plane intake + status, then Discord.
  - 2026-12-28 (night): **D23, try and report.** Skills `agora-plane` v0.1.0 (new) and `agora-opencode` v0.7.0 (unmerged base branches,
    draft PRs) applied on `hermes`; neither change has been run yet. Left for Plane: (1) ~~LLM host can't see the
    VPS~~ fixed 2026-12-28: a tailnet policy rule was missing; now 443 only, tested from `hermes`; (2) Plane user + token for Hermes and the MCP server details (asked the
    Plane-host project); (3) token via the vault, `mcp_servers.plane` in the overlay with a tools `include` list; (4) one supervised
    run, then the 5-minute cron job (check that a fire is skipped while the last one still runs). Stacked PRs: each workload repo
    needs "delete head branches on merge" on, and merge commits, not squash (on for the workload repo, checked 2026-12-31).
  - 2026-12-29: **Hermes is connected to Plane** (own user and token, native MCP client, 5 tools). D24 agreed: who owns what in
    Plane. Skill `agora-plane` v0.2.1. First supervised run brought VOL-6's record up to date (now Done; its PR is merged).
    `Draft` = not ready, matched by name.
  - 2026-12-31: **first build through Plane passed** (A2, VOL-7, PR #4, merged by the operator): pickup to PR in under 3 min, and a
    job doesn't overlap itself. Skill `agora-opencode` v0.7.1 applied (`agents/hermes/notes.md` → "First build through Plane").
    Left: the 5-minute cron job (operator's go-ahead; its first run should set VOL-7 to Done and may start B1), then Discord.
- [ ] T-PIPE-05 Pipeline smoke test with a dummy Plane ticket
  - Referee gates on the tests at the exact SHA, run as `coder`. Add a **provenance metric** (decision 2026-12-27): for each
    task, compare the files changed in its commits with the edits in OpenCode's session record and record who wrote them
    (OpenCode / Hermes / mixed). Report it, don't fail on it.
  - **Security-pattern scan of the task diff** (decision 2026-12-27): run the `security-guidance` plugin's rule set
    (25 rules, Apache-2.0, `plugins/security-guidance/patterns.py` in the Hermes checkout) over the lines each task adds,
    as `coder`, and put matches in the PR body. Report, don't fail (the rules have a real false-positive rate). Vendor
    the patterns with their licence/NOTICE, or read them from the pinned checkout; decide when building.
  - Stand-in referee from T-PIPE-02's e2e run: replaced 2026-12-28 by `agora-referee` (`agents/opencode/notes.md` → "Referee"). It was: (diff scope vs base, golden
    tests restored, `swift test` in its own worktree at the exact SHA, prints `TESTED <sha>`). Generalise from it.
- [ ] T-PIPE-06 First real workload ticket → PR → Discord update (closes v1 together with T-HERMES-09)
  - With v1: a shareable **"how it works"** write-up of the whole pipeline (operator 2026-12-27: memory of how the pieces fit
    fades). Must include the git handoff and *why* it's a bare clone (`agents/hermes/notes.md` → "Git handoff"), plus the
    reasoning behind the other T-PIPE-02 decisions, not only the steps.

## 2. Item detail

### HERMES
- **T-HERMES-04:** plist install needs admin, so it's an operator step (D4). Watch for
  keychain and GUI-permission gotchas with a non-logged-in account. Upstream has no macOS
  LaunchDaemon mode. The plan is our plist running `hermes gateway run`. Check Local Network
  Privacy (upstream wraps launchd in osascript for it).
- **T-HERMES-05:** oMLX requires an API key and listens on `127.0.0.1:8000` only (verified 2026-12-10).
  **2026-12-11: the alias now points at `Qwen3.8-Flash-Next-oQ4e-mtp`** (same family, oMLX-native quant with
  multi-token prediction; Jundot/…-oQ4e-mtp rev b1fed839, ~108 GB), swapped by the operator. The endpoint check
  passed unchanged, and the server log shows the alias served by the MTP model. Research project measured
  162 vs 112 tok/s (+45%), warm, single request, ~550-token answers. MTP activates at batch=1 only, so the
  gain may vanish under concurrent requests (→ Q-B7). Originally:
  model `Qwen3.8-Flash-Next-4bit` (vlm, ~104 GB) behind the alias **`agora-main`**, named for the job so
  both agents can share it; add `coder-main` on a second model only if Q-B4 says they should differ.
  Operator set the alias and 128k context in oMLX (2026-12-10). Verified from `hermes`: `/v1/models`
  lists `agora-main` (replacing the folder name), and a completion via the alias returns 200. The key is
  delivered (401 without, 200 with) via `scripts/push-env.sh OMLX_API_KEY agora-hermes-ts .hermes/.env`.
  The API reports `max_model_len: 262144` (the model's ceiling), not the configured 128k, so the overlay
  must set `model.context_length: 131072` itself. **The 128k cap is not enforced:** a 196,057-token
  prompt was accepted (HTTP 200, 37 s prefill, ~5.4k tok/s) on 2026-12-10. Either the setting isn't
  applied or it doesn't cap requests; operator to check `~/.omlx/model_settings.json`. Rely on Hermes's
  own `context_length` until a re-test shows a rejection. **Reasoning model:** thinking comes back in
  `reasoning_content` and counts against `max_tokens` (a 20-token test returned no content), which feeds Q-A5.
  Left: build `shared/endpoint-check/` (calls only the alias), and point Hermes at it via the overlay
  (`providers.omlx`: `base_url`, `key_env: OMLX_API_KEY`, model `agora-main`).
- **T-HERMES-06:** built and applied 2026-12-10. Overlay: `agents/hermes/overlay/config.yaml` +
  `inventory.yaml`. Tooling: `uv run python -m agora.hermes_overlay plan|apply|verify` (atomic write,
  sha check against the plan, 5 backups on the host; verify checks pin, every overlay key, unlisted
  skills/plugins). Hermes reads it back as intended (`hermes config get`). Bundled plugins (52,
  most enabled) are left as shipped (operator decision 2026-12-10) and snapshotted in `inventory.yaml`;
  verify fails on any new, gone or changed one (`snapshot-bundled` re-records after review). Revisit
  what to disable after T-HERMES-07 (keep `discord-platform`). `context_length` 131072 and
  `delegation.max_iterations` 30 confirmed 2026-12-10. SOUL.md is overlay-managed (default content). Self-update is blocked by a root-owned marker
  (notes.md → "Blocking self-update"). Marker created by the operator 2026-12-10; `--plan` reports "NOT updatable in place".
  Cosmetic: keys new to a section land after that section's trailing comments.


### PIPE
- **T-PIPE-02:** **next task** (operator 2026-12-23, ahead of T-HERMES-08). Resolves O1. Also settle how Hermes reads the
  coder's branch to re-run tests (D20). Done-when includes: whatever starts OpenCode comes back by itself after a
  restart/reboot with nobody logged in (same bar as the Hermes gateway, T-HERMES-04), and Hermes's own scheduled
  work resumes. Revisit the `security-guidance` plugin decision here.
- **T-PIPE-04:** **commit attribution decided (D22, 2026-12-27).** Build: `coder`'s git `user.name`/`user.email` from
  gitignored local config. Add an `Assisted-by: OpenCode <ver>:<model id as served by oMLX>` trailer in code on
  `coder` after OpenCode exits and before the referee (never by prompting; never the alias). The referee rejects
  task commits without it. The PR body carries the ticket, "unattended run", the model, the session id, the tested
  SHA and the referee result. Research digest: `collateral/20261227-ice-age-response-t-pipe-04.md` (gitignored).
  Depends on Q-B6 (GitHub credential type). Push guard checked in the v1.0.0 source
  2026-12-16 (notes.md → "Unattended remote-write guard"): a Plane-triggered turn can push a feature
  branch and run `gh pr create`. Use those; avoid `gh api` writes. Still to check: whether the bundled
  `github` skill opens PRs via `gh pr create` or the API (or catch it in T-PIPE-05).
  **Decision 2026-12-16 (operator): allow Python in unattended turns.** Here, set `approvals.unattended_mode`
  and `approvals.cron_mode` to `approve` (overlay), only after these preconditions hold:
  (1) branch protection on `main` in every repo the pipeline touches (agora's has it; check each workload
  repo); (2) the GitHub credential (Q-B6) is fine-grained, limited to the pipeline repos, contents + PRs
  only; (3) only trusted authors can create the Plane tickets Hermes acts on. Why: Python already runs
  unattended via `terminal`, and Hermes's guards match shell text, so any Python script (`subprocess`,
  reading `~/.hermes/.env`) bypasses the push-to-main, Hermes-store and dangerous-command patterns. Blocking
  `execute_code` costs context and invites workarounds (the operator saw Qwen route around a Python block in
  OpenCode) without closing that gap. There is no narrower switch: the `execute_code` guard denies before
  `command_allowlist` is consulted, and a mode set to `approve` also auto-approves every dangerous terminal
  command in that context. The real controls are outside Hermes: GitHub-enforced branch protection, token
  scope, non-admin `hermes` with no sudo, `verify` and pre-upgrade backups. Record the preconditions as met
  in notes.md when flipping. Interactive chats need nothing: `execute_code` runs there now (Discord asks per script).

## 3. Open questions
Unanswered research questions (from the concept handoff):
- **Q-A2** Hermes install method and layout: what to back up, what the overlay covers. → T-HERMES-01 (resolved 2026-11-30: see agents/hermes/notes.md → Layout)
- **Q-A4** Which Hermes version to pin first, and known bad releases. → T-HERMES-01 (resolved 2026-11-30: v0.23.5, floor ≥ v0.23.2)
- **Q-A5** Hermes + Qwen via oMLX: tool-call reliability, context length, streaming, API quirks, and settings that stop token spinning and loops. → T-HERMES-06, T-PIPE-03 (answered by the research project 2026-11-29, received 2026-12-18: docs/research-answers.md; input, not settled)
- **Q-A6** Which built-in monitoring and dashboard pieces are worth turning on. → T-HERMES-01 (resolved 2026-11-30: dashboard on loopback via SSH tunnel; the monitoring plugin and hermesd weren't found upstream)
- **Q-B1** Lessons from OpenCode testing on the work Mac. → T-PIPE-01 (answered by the research project 2026-11-29, received 2026-12-18: docs/research-answers.md; input, not settled). Its "stay on 1.19.x" was weighed and declined: 2.6.4 kept (operator, 2026-12-18)
- **Q-B3** (detail) How results and exit status return from OpenCode to Hermes. → T-PIPE-02 (answered by the research project 2026-11-29, received 2026-12-18: docs/research-answers.md; input, not settled)
- **Q-B4** Qwen model, quant and context settings for OpenCode, and whether one model serves both agents well. → T-PIPE-01 (answered by the research project 2026-11-29, received 2026-12-18: docs/research-answers.md; input, not settled): `agora-main` for both, coder ≥48K context, thinking on
- **Q-B5** Guardrails that worked in practice: caps, loop detection, filesystem and network limits for `coder`. → T-PIPE-03 (answered by the research project 2026-11-29, received 2026-12-18: docs/research-answers.md; input, not settled)
- **Q-B6** GitHub credential for Hermes: fine-grained PAT, deploy key or GitHub App. → T-PIPE-04 (answered by the research project 2026-11-29, received 2026-12-18: docs/research-answers.md; input, not settled): fine-grained PAT, project repos only
- **Q-B7** Can oMLX handle Hermes plus concurrent OpenCode tasks, or should tasks queue one at a time? → T-PIPE-03 (answered by the research project 2026-11-29, received 2026-12-18: docs/research-answers.md; input, not settled): queue one at a time for v1
  (2026-12-11: the MTP build only speeds up batch=1, a point for queueing. Measure under real Hermes + `coder`
  load: tok/s and the `MTP path activated … batch=N` / `accept=x/y` lines in the oMLX server log, which `hermes` can read.)
- **Q-C1** Gateway now or later, and which one (not LiteLLM, D7). → accepted as "later" until a real need appears
- **Q-C2** Name of the MLX monitoring tool alongside macmon. → record in CLAUDE.local.md when known (resolved 2026-12-18: mlxtop; not installed on the LLM host yet)

Project questions:
- **O1** How Hermes starts OpenCode: `opencode serve` under `coder` vs SSH to `coder@localhost`. → T-PIPE-02
- **O2** Exact time and token caps per task, and what counts as "stuck". → T-PIPE-03
- **O3** How far behind latest is acceptable before a catch-up upgrade. Low priority given D10/D12. → accepted risk for now
- **O5** Exact watch schedule and alert wording. → T-HERMES-10
- **O6** Backup target and retention for agent homes beyond the pre-upgrade snapshot. → T-HERMES-08
- [x] **O9** Are the UPS and KVM (for the post-reboot FileVault unlock) in place? (resolved 2026-12-23: out of agora's scope, handled by another assistant; agora's bar is only that its services come back after a restart/reboot, see T-PIPE-02)

## 4. Standing operations
Recurring work: no IDs, no checkboxes, tracked by last-run date.

| Operation | Cadence / trigger | Last run | Notes |
|---|---|---|---|
| Release and advisory check (Hermes, OpenCode) | ~weekly | 2026-12-26 | Alert only on security fix or wanted feature (D10). Never upgrade without go-ahead. Automated by T-HERMES-10. 2026-12-11: v1.0.1, v1.0.2 out, no security fixes. **2026-12-26: ALERT.** Hermes latest v1.1.1 (v1.0.3–v1.1.1 since). GHSA-jhq9-2fj9-wjvq (high, published 2026-12-16) affects our v1.0.0 pin: in password-gated mode (our Webapp) a cross-site GET to `/api/git/review/*` can truncate or overwrite any file `hermes` can write (`.env`, `config.yaml`, `auth.json`). The advisory says patched 1.0.1, the v1.1.0 notes list the fix. v1.1.0 also ships broader security hardening. Operator 2026-12-26: first accept the risk; later that day, go-ahead to upgrade to v1.1.1 (done, T-HERMES-08). OpenCode latest v2.6.7 (2.6.5–2.6.7 since): no security fixes; 2.6.7 removes the opt-in `env_secrets`/`idle_compaction`/`wait` experiments (unused here). Stay on 2.6.4. |

## 5. Unscheduled
Ideas that came up but aren't committed work. No ID until promoted into a track.
- **Post the upstream issue** (operator 2026-12-27): Webapp redials an agent-only SSH machine as a secondary gateway
  forever. Draft (gitignored): `output/20261227-upstream-issue-webapp-machine-redial.md`; fill in the browser line,
  operator reviews the final text, then file (operator or `gh issue create`). Related upstream: #134197.
- **Find a Hermes bug-triage bot** (operator 2026-12-27, later): OpenClaw had a Discord AI you could ask about a bug
  and it would triage it. Check whether Hermes/Nous has an equivalent (Discord or elsewhere) before filing upstream issues.
- Self-hosted Git (Forgejo/Gitea) (O4). Leaning VPS beside Plane (always reachable, easier backup) over the LLM host (fast and private, but down with the LLM host).
- A review step (e.g. Claude reviewing PRs) in front of the operator's merge (O7).
- Second agent: Pi or another (O8). Triggers extracting shared pieces (D18).
- Model gateway in front of oMLX (several engines, per-agent keys or budgets) (D7, Q-C1).
- Separate oMLX API key per agent account (`coder` reuses Hermes's `OMLX_API_KEY` for now, operator 2026-12-18), so a key leaked by model-written code under `coder` can be revoked alone. Needs a key created in oMLX by the operator, a vault entry, and push-env to `coder`.
- Qwen4 behind `agora-main`: on hold until oMLX 0.8.6 stable (the LLM host runs 0.8.3; Qwen4 needs ≥ 0.8.5).
  oMLX upgrades are an operator step. Re-run the endpoint check and smoke test after any alias move.
- Single health view across all agents (D8), once there's more than one agent to view.
- Try Hermes's bundled `simplify-code` skill (parallel 4-agent cleanup) on a real change. The operator used something similar in an earlier Claude-based coding agent. Also: re-enabling the `claude-code` skill as an alternative coder.

- Overlay-only config: start Hermes from a config holding only the overlay instead of the seeded
  ~2,500 lines, letting code defaults fill the rest. Test whether the config migration re-seeds it. Try
  during the practice upgrade (T-HERMES-09).
- Self-hosted SearXNG (VPS) as Hermes's search backend, so queries stay private (today: keyless public ring).
- ntfy as a 2nd alert channel (plugin kept, inert). Self-host ntfy or use a private topic + token first: inbound
  topic messages become Hermes turns. Email was ruled out (needs a mailbox + IMAP/SMTP password; rarely checked).
- Hermes phone app (`hermes-mobile-app-connector`, disabled) as an alert channel beside Discord.
  It sends through an external push relay.

## 6. Archive
Closed items whose resolution no longer informs current work.
