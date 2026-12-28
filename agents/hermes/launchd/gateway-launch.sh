#!/bin/sh
# agora: launch wrapper for the Hermes gateway LaunchDaemon (T-HERMES-08).
# Deployed to /Users/hermes/agora/bin/gateway-launch (owned by hermes) by agora.hermes_upgrade;
# the plist runs it with /bin/sh. Verify checks the deployed copy matches this file.
#
# Why: the daemon is in the system domain, so `hermes` can't stop and start it (that needs root),
# and a clean gateway exit (0) leaves it stopped. With this wrapper the upgrade routine can:
#   touch the hold file -> SIGUSR1 the gateway -> it drains and exits 75 -> launchd relaunches
#   this wrapper, which waits here -> upgrade or roll back with nothing running -> remove the hold.
# exec keeps the PID launchd supervises, so the gateway still runs with launchd as its parent.
hold=/Users/hermes/agora/gateway.hold
while [ -e "$hold" ]; do sleep 2; done
exec /Users/hermes/.local/bin/hermes gateway run --external-supervisor
