# `hermes` account and SSH access (T-HERMES-02)

Operator steps. They need admin, so Claude doesn't run them (D4). No secrets here.
`<llm-host>` = the LLM host's Tailscale MagicDNS name.

## 1. On the operator's machine: a dedicated key for Claude → hermes
```sh
ssh-keygen -t ed25519 -f ~/.ssh/agora_hermes-ed25519 -C "agora→hermes"   # passphrase → Keychain
cat ~/.ssh/agora_hermes-ed25519.pub          # copy this line for step 2
```
Add to `~/.ssh/config`:
```
Host agora-hermes-ts
    HostName <llm-host>
    User hermes
    IdentityFile ~/.ssh/agora_hermes-ed25519
    IdentitiesOnly yes
    UseKeychain yes
    AddKeysToAgent yes
```

## 2. On the LLM host, as an admin user
```sh
# Service-account pattern; the reasons for each line are in macos-service-accounts.md
sudo sysadminctl -addUser hermes -fullName "Hermes Agent" -shell /bin/zsh -home /Users/hermes
ls -ld /Users/hermes || sudo createhomedir -c -u hermes
sudo dscl . -create /Users/hermes Password '*'
sudo dscl . -create /Users/hermes IsHidden 1

# Confirm it is NOT an admin (expect "user is not a member of the group")
dsmemberutil checkmembership -U hermes -G admin

# Remote Login must be on, and it is limited to listed users on the LLM host, so add hermes (required):
sudo systemsetup -getremotelogin
sudo dseditgroup -o edit -a hermes -t user com.apple.access_ssh

# Install the key (paste the .pub line from step 1 between the quotes)
sudo mkdir -p /Users/hermes/.ssh
echo 'ssh-ed25519 AAAA... agora→hermes' | sudo tee /Users/hermes/.ssh/authorized_keys >/dev/null
sudo chown -R hermes:staff /Users/hermes/.ssh
sudo chmod 700 /Users/hermes/.ssh && sudo chmod 600 /Users/hermes/.ssh/authorized_keys

# The Hermes installer needs real git, so check the Command Line Tools are installed
xcode-select -p && /usr/bin/git --version
```

## 3. Claude verifies (from the operator's machine)
```sh
ssh agora-hermes-ts 'id; sw_vers -productVersion; uname -m; xcode-select -p; git --version; \
  sudo -n true 2>&1 | head -1; echo HOME=$HOME'
```
Expect: no `admin` in `id` groups, arm64, CLT path present, `sudo` refused.

## Status
Done 2026-11-30. `ssh agora-hermes-ts` works: uid 502, not admin, in `com.apple.access_ssh`,
sudo refused, arm64, macOS 27.2.1, Xcode (full, not only CLT) and git 2.54.0 present.
