# `coder` account and SSH access (T-PIPE-01)

Purpose: OpenCode runs here, native, so it can build Mac apps with `xcodebuild` / `swift test` (D19).
Holds no GitHub, Plane or Discord tokens; it commits locally and Hermes pushes (D20).

Created: 2026-12-18 on `<llm-host>`, following `macos-service-accounts.md`. Standard user, key-only,
hidden, no sudo. Operator ran the admin steps; Claude ran no sudo.

- Key: `~/.ssh/agora_coder-ed25519` on the operator's machine (passphrase in Keychain). Alias: `agora-coder-ts`.
- In `com.apple.access_ssh`: yes (members now `hermes coder`).
- Verify: `bash ~/.claude/skills/macos-service-account/scripts/verify.sh agora-coder-ts coder` → 13/13 PASS
  on 2026-12-18 (key login, not admin, sudo refused, `Password: *`, hidden, zsh, home and `.ssh`
  ownership/permissions, password login refused).
- Toolchain from `coder`, no admin setup needed: macOS 27.2.1 arm64, Xcode 27.3 (27C47, licence
  already accepted), Swift 6.4.4, `/usr/bin/git` 2.54.0. Developer mode is disabled; that only matters
  for attaching a debugger, not for builds or `swift test`.
- Removal: `sudo sysadminctl -deleteUser coder` (operator), then remove the alias and key.

Next (still T-PIPE-01): OpenCode v2.6.4 is installed (see `agents/opencode/`); the overlay and smoke test remain.
