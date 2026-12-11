#!/bin/sh
# Endpoint check: is the local model server usable by this agent account?
# Runs ON the LLM host as the agent's account (plain POSIX sh + curl). From the
# operator's machine:
#   ssh agora-hermes-ts sh -s < shared/endpoint-check/check.sh
# Settings (environment variables, defaults suit Hermes):
#   ENDPOINT_BASE      http://127.0.0.1:8000/v1
#   ENDPOINT_MODEL     agora-main      the job-named alias; never a model folder name
#   ENDPOINT_ENV_FILE  $HOME/.hermes/.env
#   ENDPOINT_KEY_VAR   OMLX_API_KEY
#   ENDPOINT_MAX_TOKENS 512            room for the model's reasoning before it answers
# Prints one PASS/FAIL line per check; exits 1 if any check fails.
# The key goes to curl on stdin (curl -K -): never in argv, a file or the output.
set -u

base=${ENDPOINT_BASE:-http://127.0.0.1:8000/v1}
model=${ENDPOINT_MODEL:-agora-main}
env_file=${ENDPOINT_ENV_FILE:-$HOME/.hermes/.env}
key_var=${ENDPOINT_KEY_VAR:-OMLX_API_KEY}
max_tokens=${ENDPOINT_MAX_TOKENS:-512}
fails=0

pass() { echo "PASS  $*"; }
fail() { echo "FAIL  $*"; fails=$((fails + 1)); }

key=$(sed -n "s/^$key_var=//p" "$env_file" 2>/dev/null | tail -1)
key=${key#\"}; key=${key%\"}

# curl with the key header supplied via a config on stdin. Args pass through.
authed() { printf 'header = "Authorization: Bearer %s"\n' "$key" | curl -K - "$@"; }

# 1. Reachable at all (any HTTP answer counts).
code=$(curl -s -o /dev/null -m 5 -w '%{http_code}' "$base/models")
if [ "$code" = "000" ]; then
    fail "reachable: no answer from $base (server down or wrong address)"
    echo "1 or more checks failed"; exit 1
fi
pass "reachable: $base answers"

# 2. The key is enforced: no key must be refused.
case $code in
    401|403) pass "auth enforced: request without a key refused ($code)" ;;
    *)       fail "auth enforced: request without a key got $code, expected 401" ;;
esac

# 3. Our key works and the alias is listed.
if [ -z "$key" ]; then
    fail "key: $key_var not found in $env_file"
else
    models=$(authed -s -m 10 -w '\n%{http_code}' "$base/models")
    mcode=$(printf '%s\n' "$models" | tail -1)
    if [ "$mcode" != "200" ]; then
        fail "key accepted: /models with the key got $mcode"
    elif printf '%s' "$models" | grep -q "\"id\": *\"$model\""; then
        pass "alias listed: $model"
    else
        fail "alias listed: $model not in /models"
    fi

    # 4. A tiny completion through the alias returns text.
    body=$(printf '{"model":"%s","messages":[{"role":"user","content":"Reply with the single word: ready"}],"max_tokens":%s}' "$model" "$max_tokens")
    out=$(authed -s -m 180 -H 'Content-Type: application/json' -d "$body" \
          -w '\n%{http_code} %{time_total}' "$base/chat/completions")
    last=$(printf '%s\n' "$out" | tail -1)
    ccode=${last%% *}; secs=${last#* }
    if [ "$ccode" != "200" ]; then
        fail "completion: HTTP $ccode via $model"
    elif printf '%s' "$out" | grep -q '"content": *"[^"]'; then
        pass "completion: $model answered in ${secs}s"
    else
        fail "completion: $model returned no text in ${secs}s (reasoning used up $max_tokens tokens?)"
    fi
fi

if [ "$fails" -gt 0 ]; then echo "$fails check(s) failed"; exit 1; fi
echo "all checks passed"
