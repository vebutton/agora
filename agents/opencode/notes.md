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

## Open
- Overlay (`opencode.json`, AGENTS.md rules, limits): oMLX as the only provider via `agora-main`,
  `disabled_providers: ["opencode"]`, key from a 600 file (vault → push-env), `small_model` thinking off,
  `limit.context` ≥ 48K, thinking on; turn off the 2.6 defaults above. Then a run that confirms the local model
  answered (a broken config fails open to a cloud model). Per `docs/research-answers.md` Q-B1/Q-B4.
- Smoke test, `version.lock`-based verify, and how Hermes starts it (T-PIPE-02).
