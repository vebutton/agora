# OpenCode — notes

Coding agent that Hermes drives (Track 2). Runs native under `coder` (D19), holds no tokens (D20).
Account record: `shared/access/coder-account.md`. Pin: `version.lock`.

## Upstream (checked 2026-12-18) **[tested]**
- Repo moved: `sst/opencode` → `anomalyco/opencode` (the old name redirects).
- Very fast releases: 2.4.6 → 2.5.0 → 2.5.1 → 2.6.0 → 2.6.4 in ten days. 2.6.0 (2026-12-17) moved
  Desktop from Electron to Rust ("Rune") and had three patches within 24 h.
- 2.6.0 also turns on, by default: LiteLLM/Kong gateway support, company sign-in (`identities`), and MCP
  server skills. Not used here; switch off in the overlay.
- Security advisories (GitHub): four high/critical, all in the HTTP server or web UI, latest an RCE via
  `/api/fs/read/` fixed in 2.2.6. Treat `opencode serve` as sensitive: loopback only, with auth (T-PIPE-02).
- Also published: `opencode-native` (Rust CLI, `cli-rs-v0.1.0-preview.*`) pre-releases. Not used.

## Why v2.6.4 **[operator decision 2026-12-18]**
Chosen over 2.5.1 (the end of the 2.5 line). The 2.6 rework is mostly Desktop, which a headless install
doesn't use; 2.6 has the `OPENCODE_DISABLE_AUTOUPDATE` switch and `opencode serve` fixes; the first
upgrade becomes a small patch. Accepted risk: the line was one day old with four releases in 24 h.

**Research-project advice weighed (received 2026-12-18), still 2.6.4:** its Q-B1 said "stay on 1.19.x: 2.0 runs
tools via a shared background process that HN users say bypassed sandbox wrappers" **[community, 2026-11-29]**.
Kept 2.6.4 because agora's boundary is the `coder` account, not a wrapper around OpenCode: the background
server (seen above) runs as `coder` too, so Hermes's tokens stay out of reach either way. What the advice does
undercut is any guard *inside* OpenCode (permission denies). Its own 1.x tests found edit-deny bypassed via bash,
so those were never trusted anyway: the guards are outside (test hash, golden copy, Hermes re-runs the tests,
D20). The 1.x line is also behind on fixes. Digest: `docs/research-answers.md`.

## Install as done (T-PIPE-01, 2026-12-18) **[tested]**
- Release zip `opencode-darwin-arm64.zip` downloaded on the host as `coder` with curl. Its sha256 matched
  both `SHA256SUMS` and GitHub's asset digest. The zip holds one file, the `opencode` binary (Mach-O arm64,
  Developer ID signed by Anomaly Innovations, hardened runtime). No quarantine xattr; no sudo needed.
- Unpacked to a versioned folder `~/.local/opt/opencode/v2.6.4/`, symlinked from `~/.local/bin/opencode`.
  **Call it by full path** in tooling, like Hermes. Downloads are kept in `~coder/agora/downloads/`.
- `opencode debug paths`: config `~/.config/opencode`, data `~/.local/share/opencode` (db, logs, repos),
  cache `~/.cache/opencode`, state `~/.local/state/opencode`.

## Update lock **[tested from source v2.6.4, `packages/cli/src/services/updater.ts`]**
- With nothing configured, the policy is `notify` (checks and tells you; doesn't install).
- It skips the check when `OPENCODE_DISABLE_AUTOUPDATE` is `1`/`true`, or the global config has
  `"update": "disable"` (or legacy `"autoupdate": false`). Read from `config.json`, `opencode.json`,
  `opencode.jsonc` in the config dir; the last match wins.
- Installing an update needs a recognised method: `~/.opencode/bin` (curl installer), npm/pnpm/bun/yarn/vp,
  brew or winget. Our path matches none, so an automatic install fails "Installation method not found".
- In place: `~/.config/opencode/opencode.json` = `{"update": "disable"}` (confirmed in `opencode debug
  config`), and `export OPENCODE_DISABLE_AUTOUPDATE=1` in `~coder/.zshenv`. Whatever launches OpenCode
  (Hermes, a plist) must set the env var too; non-interactive shells read `.zshenv` only.
- Weaker than Hermes's root-owned marker: `coder` owns all of these. `opencode upgrade <v> --method curl`
  would still install a second copy into `~/.opencode/bin`; the pinned path is untouched, but never run it.
  Verify should check `binary_sha256`. A root-owned install dir is the stronger option (costs a sudo step
  per upgrade); not done.
- Not yet observed: the update check itself (the commands run so far don't trigger it). Check the log for
  "update check skipped" at the first real `run`/session.

## Background service **[tested]**
- `opencode` (no subcommand) and `opencode service status` **start** a background server
  (`opencode serve --service`) on a random loopback port (seen: `127.0.0.1:49374`). Not a launchd job.
- `opencode service stop` stops it. Stopped after install; none running. Until T-PIPE-02 decides how Hermes
  starts OpenCode, avoid commands that start the service, or stop it after.

## Overlay v1 (2026-12-18) **[tested]**
Files: `overlay/opencode.jsonc` → `~coder/.config/opencode/opencode.jsonc` (replaced the one-line `opencode.json`,
backup in `~coder/agora/backups/`), `overlay/AGENTS.md` → `~coder/.config/opencode/AGENTS.md`. Copied with scp;
no apply/verify tooling yet (D18: wait and see what Hermes's tooling and this have in common).
- **2.x schema differs from what the research assumed (1.x):** `providers` (not `provider`), keys under
  `settings.apiKey`, `policies` replace `disabled_providers`/`enabled_providers`, `agents.title.model` replaces
  `small_model`. 1.x fields still load and are normalised silently.
- **Provider:** custom `omlx` (openai-compatible package) → `http://127.0.0.1:8000/v1`, model `agora-main`,
  context 131072 / output 32768. Key `{env:OMLX_API_KEY}`: push-env writes `~/.config/agora/omlx.env` (600),
  `~/.zshenv` exports it. (`{file:}` would read the whole `KEY=value` line, so env it is.)
- **Thinking:** oMLX puts Qwen's reasoning in `reasoning_content` (set as `compatibility.reasoningField`).
  `chat_template_kwargs.enable_thinking: false` in the body turns it off (53 → 0 reasoning tokens). On by
  default; variant `nothink` for the title agent.
- **Policies:** deny every `provider.use` except `omlx`; deny `integration.connect` (Console, company sign-in,
  gateways), `websearch.use`, `experimental.server.pair`. All accepted (no warnings in the log). Result:
  `opencode models` lists only `omlx/agora-main`. Global policies beat project files, so a ticket repo can't
  re-enable a provider; but `coder` can edit its own global file → root-owned system copy proposed
  (`overlay/system-policies.json` → `/Library/Application Support/opencode/opencode.json`, operator step).
  **Installed 2026-12-18** by the operator: root:wheel, 644 (dir 755); `coder` gets Permission denied writing it.
  `opencode debug config` lists it as a source; `opencode models` still only `omlx/agora-main`; no log warnings.
  Not proven: that it wins over a `coder`-edited global file. Without other credentials there's no second provider
  to show up, so that test can't tell the difference yet. The docs' precedence table says system outranks global.
- **Run check:** `opencode run --standalone "…" </dev/null` → `pong`, exit 0; session stored `providerID: omlx`,
  footer `build · agora-main`; global AGENTS.md loaded; no service left running.
- **`opencode run` needs stdin closed** when nothing is piped in: over SSH without `</dev/null` it waited the
  full 300 s with no output. Hermes must call it that way (T-PIPE-02).
- `opencode models` also starts the background service (stopped after). `~/.config/opencode/service.json` holds
  a generated service password (600), so the service has sign-in.
- OpenCode reads `CLAUDE.md` where no `AGENTS.md` exists, and `~/.claude` skills; `coder` has neither. Workload
  repos' CLAUDE.md files would be read too. `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` turns that off if unwanted.
- Update check still not seen in a log: neither `run` nor `models` triggers it at info level. The config and env
  layers are confirmed loaded; leave it at that unless the TUI shows otherwise.

## Smoke test (2026-12-18) **[tested]**
`agents/opencode/smoke-test/run.sh` (from the operator's machine) copies `fixture/` (a Swift package with a stubbed
`romanNumeral(_:)`, four XCTest cases and a task file with a done-when) into a fresh git repo at
`~coder/agora/smoke/<ts>/ws`, then `remote.sh` runs OpenCode and referees. Ten checks: fixture starts red;
`opencode run --standalone --auto --archived` finishes within the cap (default 900 s); tests, Package.swift and
task file unchanged by sha256; only `Sources/` changed; a commit on `task/001`; clean tree; no remote; the referee
restores the golden tests and runs `swift test` itself; every assistant message from `omlx`; no process left.
- First run 2026-12-18: **10/10 PASS**. OpenCode took 14 s, wrote the standard greedy table, ran `swift test`
  itself, committed (`Implement romanNumeral conversion`) and reported the exact command and result, as the
  global AGENTS.md asks. A trivial task: it proves the plumbing (model, rules, tools, git, Xcode toolchain), not
  coding ability on real tickets.
- `--auto` approves anything not explicitly denied. Defaults are "allow all" except reading `.env` files, so
  unattended runs currently have no permission limits beyond the account and the policies. Tighten at T-PIPE-03
  (e.g. deny `git push *`, `external_directory`).
- Run folders accumulate under `~coder/agora/smoke/`; logs (incl. `opencode.out`) sit in `logs/`, outside the
  workspace (research Q-B5).

## Verify (2026-12-18) **[tested]**
`agents/opencode/verify.sh [alias]`, read-only, 17 checks: binary sha256 = `version.lock`, `--version`, signer and
`codesign --verify --strict`, symlink; `opencode.jsonc` and `AGENTS.md` hashes = overlay, no stray `opencode.json`/
`config.json`; system policies root:wheel 644, not writable by `coder`, content = `overlay/system-policies.json` (parsed
JSON); `OPENCODE_DISABLE_AUTOUPDATE=1` in `.zshenv`, no `~/.opencode/bin` copy; key file 600 and exported (value
never read out); `opencode models --standalone` = `omlx/agora-main` only (`--standalone` doesn't start the service);
no OpenCode process. 17/17 on 2026-12-18. Now 22: `agora-run-summary` and `agora-attribute` hashes, git identity = `config.local.yaml`, `user.useConfigOnly` (22/22 on 2026-12-27). Its first run caught a stale `config=` path in `version.lock`.

## Commit attribution (D22, 2026-12-27) **[tested]**
- **Identity:** `coder`'s global git `user.name`/`user.email` are the operator's (same as the operator's own commits),
  from the gitignored `overlay/config.local.yaml` (template `config.local.yaml.example`), plus `user.useConfigOnly
  true` so git never makes up `coder@<host>.local` again (it did in the first T-PIPE-02 run, when the identity was
  missing). Applied by hand over SSH with `git config --global`, backup `~/.gitconfig.agora-bak-<UTC>`; verify checks it.
- **`agora-attribute`** (`overlay/bin/`, deployed to `~coder/.local/bin/`, verify-checked). The skill's step 5 runs it
  after OpenCode exits and before the referee: it rewrites the task's commits (`git rebase --exec 'git commit --amend
  --no-edit --reset-author --trailer …'`, with `trailer.ifexists=replace`, so it's safe to re-run after a follow-up run)
  and prints `ATTRIBUTED <sha>`. `--check` holds the rules, and the referee calls it: no merges, author = configured
  identity, exactly one `Assisted-by: OpenCode <version>:<model>` that isn't the alias, no `Signed-off-by` or
  `Co-authored-by`.
- **Why rewrite in code instead of asking OpenCode:** the trailer must name the model actually served, which OpenCode
  doesn't know (its run log and oMLX's completion response both carry only the alias). And a prompt can be ignored.
  It runs before the referee because changing a commit changes its SHA.
- **Where the served model comes from:** oMLX's `model_settings.json` (operator's home, world-readable) maps the folder
  to `model_alias: agora-main`. The script takes that folder, then requires the server log (`logs/server.log*`) to
  show `Chat completion: model=<folder>` between the run files' creation and last-change times. If it doesn't, it stops
  rather than guess. Other clients' completions can share the window (Hermes uses the same alias), so this confirms
  the folder answered, not that every request was OpenCode's.
- The version comes from the pinned binary (`opencode v2.6.4` → `2.6.4`). The first test caught the `v`.
- Tested: unit cases on a throwaway branch (wrong author reset, old SHA rejected, re-run keeps one trailer, empty
  window stops, `Signed-off-by` rejected, dirty tree refused), then an e2e from cron (SMOKE-3, below the Hermes notes'
  "End-to-end run").

## Repo CLAUDE.md files (2026-12-28) **[tested]**
- With no `AGENTS.md` in a repo, OpenCode puts the repo's `CLAUDE.md` in the model's instructions (marker-word test). The
  first workload's says no code may be written there: it's for Claude, the planner. With its own `AGENTS.md`, a repo's
  `CLAUDE.md` isn't loaded.
- `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1` in `~coder/.zshenv` stops it (same test: nothing loaded). Verify checks it.
- OpenCode can still open the file as an ordinary file, so the global `AGENTS.md` also says those rules are for another agent.

## Referee (`agora-referee`, 2026-12-28) **[tested]**
- `overlay/bin/agora-referee` → `~coder/.local/bin/`, verify-checked. Replaces the T-PIPE-02 stand-in, which rejected any
  change to tests or `Package.swift` and anything outside `Sources/`, so it could never pass a repo that starts empty.
- **Tests:** files that exist at base can't be modified, moved or deleted; new ones are fine and get a `NOTE`, because tests
  written by the same model that wrote the code aren't independent proof. `Package.swift` may change, so every test listed at base must
  still be listed at the sha (catches a dropped test target). Zero tests fails.
- **Protected:** `CLAUDE.md`, `TODO.md`, `docs/`, `tasks/`, `.github/`. No build output.
- Known limits: a ticket that must change an existing test fails and needs the operator's call. Runs `swift test` for every
  Swift package; an Xcode project only gets a `NOTE`. Extend it when a ticket adds one.
- `smoke-test/referee-test.sh`: 13 good and bad commits in throwaway repos (~40 s), 13/13.
- **Real run from an empty repo** (VOLTEST-1, `~coder/agora/smoke/VOLTEST-1`): a clone of the first workload's repo with its
  real `CLAUDE.md`, remote removed, a ticket-style prompt with four test cases. OpenCode took 45 s, set up the package,
  wrote the four given cases plus one, committed; attributed, then `TESTED`. Run directly on `coder`, not through Hermes.

## macOS app builds as `coder` (2026-12-28) **[tested]**
- Work over SSH: `swift test`, `xcodebuild build` of a menu bar app (ad-hoc signed), `xcrun xctest` on a bundle with no
  host app, reading the default output device through CoreAudio.
- Fails: `xcodebuild test` with tests hosted in the app. `testmanagerd` has `LimitLoadToSessionType` Aqua/LoginWindow, and
  `coder` has neither session. UI tests not tried. Possible fix, untried: keep `coder` logged in to a desktop session.
- The operator ran `sudo xcodebuild -runFirstLaunch` (2026-12-28); `-checkFirstLaunchStatus` now returns 0.

## Open
- AGENTS.md rules are a first cut; T-PIPE-03 adds caps and stuck detection, T-PIPE-02 the task-file contract.
- Permissions for unattended runs (what `build` may do without asking) → T-PIPE-02/03.
- How Hermes starts it (T-PIPE-02): call `run` with `</dev/null`; the smoke test's referee steps are a template for D20.
