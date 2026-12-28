#!/bin/sh
# Open the (deprecated) Hermes dashboard on demand: Logs, Analytics, System, Config... (T-HERMES-12).
#
#   scripts/hermes-dashboard.sh [local-port]     run it in a real terminal (not `!` or a pipe)
#
# Starts `hermes dashboard` on the LLM host's loopback (127.0.0.1:9119) and forwards it here over
# SSH. Nothing stays running: Ctrl-C ends the SSH session, which stops the dashboard.
#
# Sign-in (since v1.1): the bare URL only shows "Open with hermes dashboard". Hermes prints a
# one-use launch link instead, valid 60 seconds, and only when its output is a terminal (hence
# `ssh -t`). Open that link; if it expires, Ctrl-C and run this again. The link is rewritten
# here to the local port. Day to day, use the Webapp (always on, behind tailscale serve and a
# sign-in). Upstream will remove the dashboard in a later release; when it goes, delete this script.
set -eu
port=${1:-9119}
echo "Hermes dashboard: open the one-use link printed below within 60 s (Ctrl-C to stop)"
ssh -t -o ExitOnForwardFailure=yes -L "$port:127.0.0.1:9119" agora-hermes-ts \
  '/Users/hermes/.local/bin/hermes dashboard --no-open' \
  | sed -u "s#http://127\.0\.0\.1:9119/#http://localhost:$port/#"
