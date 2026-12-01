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
# Create a standard (non-admin), key-only service user with dscl. No password, no prompts and
# no SecureToken (sysadminctl prompts for admin credentials to grant one, which this account
# shouldn't have). Password '*' = no valid password: no GUI, su or SSH-password login.
id hermes 2>/dev/null && echo "hermes already exists: skip to the Password/IsHidden lines"
NEW_UID=$(( $(dscl . -list /Users UniqueID | awk '$2>=501 && $2<1000 {print $2}' | sort -n | tail -1) + 1 ))
sudo dscl . -create /Users/hermes
sudo dscl . -create /Users/hermes UniqueID "$NEW_UID"
sudo dscl . -create /Users/hermes PrimaryGroupID 20          # staff
sudo dscl . -create /Users/hermes UserShell /bin/zsh
sudo dscl . -create /Users/hermes RealName "Hermes Agent"
sudo dscl . -create /Users/hermes NFSHomeDirectory /Users/hermes
sudo dscl . -create /Users/hermes Password '*'
sudo dscl . -create /Users/hermes IsHidden 1                 # hide from the login window
sudo createhomedir -c -u hermes

# Confirm it is NOT an admin (expect "hermes is not a member of admin")
dsmemberutil checkmembership -U hermes -G admin

# Remote Login must be on. If "Allow access for" is limited to some users, add hermes:
sudo systemsetup -getremotelogin
sudo dseditgroup -o edit -a hermes -t user com.apple.access_ssh   # only if access is restricted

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
