# agora

The operations layer for local AI agents running on local LLM hardware that serves a shared
local model (Qwen via oMLX). agora installs, pins, monitors, upgrades and rolls back the
agents. Each agent runs native under its own non-admin macOS account, and Claude Code does
the operations work over SSH. The agents don't maintain themselves. v1 covers Hermes, an
always-on coding orchestrator that watches Plane for tickets, and OpenCode, the coding
agent it drives to open GitHub pull requests.

It's for a single operator running a handful of agents on home hardware who wants
"stable and pinned" to be safe, and every upgrade to be repeatable and reversible.

## Pointers

- [docs/requirements.md](docs/requirements.md): scope, decisions, constraints and per-track requirements
- [TODO.md](TODO.md): task register, open questions and standing operations
- [CLAUDE.md](CLAUDE.md): project context for AI-assisted sessions (Claude Code)
