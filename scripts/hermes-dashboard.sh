#!/bin/sh
# Open the (deprecated) Hermes dashboard on demand: Logs, Analytics, System, Config... (T-HERMES-12).
#
#   scripts/hermes-dashboard.sh            then open http://localhost:9119
#
# Starts `hermes dashboard` on the LLM host's loopback (127.0.0.1:9119) and forwards it here over
# SSH. Nothing stays running: Ctrl-C ends the SSH session, which stops the dashboard. Loopback
# with no password is fine, since only an SSH login as `hermes` can reach it. Day to day, use
# the Webapp (always on, behind tailscale serve and a sign-in). Upstream will remove the dashboard
# in a later release; when it goes, delete this script.
set -eu
port=${1:-9119}
echo "Hermes dashboard → http://localhost:$port  (Ctrl-C to stop)"
exec ssh -t -o ExitOnForwardFailure=yes -L "$port:127.0.0.1:9119" agora-hermes-ts \
  '/Users/hermes/.local/bin/hermes dashboard --no-open'
