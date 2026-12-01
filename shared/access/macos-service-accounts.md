# macOS service accounts on the LLM host

How agora creates a per-agent account (`hermes`, later `coder`) and why each step is there.
These are operator steps that need admin (D4). Reuse them for every agent account and
review existing accounts against them.

## The pattern
Replace `<agent>` and `<Full Name>`:
```sh
sudo sysadminctl -addUser <agent> -fullName "<Full Name>" -shell /bin/zsh -home /Users/<agent>
ls -ld /Users/<agent> || sudo createhomedir -c -u <agent>
sudo dscl . -create /Users/<agent> Password '*'
sudo dscl . -create /Users/<agent> IsHidden 1
dsmemberutil checkmembership -U <agent> -G admin      # expect: "... is not a member of admin"
```
Then install an SSH key for it (see the per-agent file, e.g. `hermes-account.md`).

## Why each step
| Step | Why |
|---|---|
| `sysadminctl -addUser` without `-admin` | Creates a **standard** user. No sudo (D4). No `-password` flag, because the account never needs one. |
| `ls -ld … \|\| createhomedir` | Makes sure the home folder exists now. It isn't certain the folder appears before a first GUI login, and these accounts never log in at the GUI. |
| `Password '*'` | Without a password flag the account has a **blank** password. `*` means "no password matches", so the login window, screen sharing, `su` and SSH-password login are all closed. **An SSH key is the only way in.** |
| `IsHidden 1` | Keeps the account off the login window. Cosmetic, plus one less thing to click by mistake. |
| `checkmembership … admin` | Proves the account isn't an admin. |

## Effects to know about
- **No keychain unlock.** With no password and no GUI login, the login keychain never unlocks.
  Agents keep their secrets in files in their home (e.g. Hermes's `~/.hermes/.env`), not the keychain.
- **No FileVault unlock.** The account gets no SecureToken, so it can't unlock the disk at boot.
  That's intended. Service accounts shouldn't.
- **Runs without a login only via a LaunchDaemon** with `UserName=<agent>` (D3). A LaunchAgent
  in the account's home never starts.

## Reviewing an existing account
```sh
dscl . -read /Users/<name> Password IsHidden UserShell NFSHomeDirectory
dsmemberutil checkmembership -U <name> -G admin
```
Key-only means `Password: *`. On macOS, a blank or hashed password shows as `Password: ********`.
You can't tell those apart here, so if you see that and want key-only, set `Password '*'`.
