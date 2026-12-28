# Research-project answers (Q-A5 … Q-C2)

The research project answered the concept handoff's questions on 2026-11-29 and added an update on
2026-12-18. The answer only reached this repo on 2026-12-18; until then TODO.md §3 listed these as
unanswered. The source document is gitignored collateral. This is the digest.

**These are input, not decisions** (CLAUDE.md). Labels as the research project gave them:
**[tested]** = seen first-hand in its runs (often a 9B model on a 16 GB laptop, so not universal),
**[community]** = reported by others, unchecked, **[opinion]** = its recommendation, unmeasured.
Where agora has since decided or tested something, that is noted.

## Hermes
**Q-A5 Hermes + Qwen on oMLX.** Lands in: T-HERMES overlay (done), T-PIPE-03.
- Hermes injects a lot of context, so the same model does worse in it than in a coding harness. That's why
  it coordinates rather than codes; turn off unused tools and plugins. **[community]** (Done: T-HERMES-07 trim.)
- oMLX quirks **[tested or tracked upstream]**: a request rejected mid-stream returns HTTP 200 with an empty
  stream, so a loop detector must treat an empty reply as an **error, not "done"**. A prefill guard can refuse
  long agent turns. Without grammar support, `json_object` output depends on the previous request.
- Anti-spin **[community, from a working fleet]**: interrupt a child idle > 450 s (1,200 s inside a tool),
  120 s grace, then emit a "stalled" event so the parent hears an outcome. Durable work lives in Plane, never
  only in an agent's context. Per-task token cap and max-turns cap. LLM-free compaction worth a look if
  compaction stalls.

## OpenCode
**Q-B1 Lessons from OpenCode testing (laptop, 9B model, small tasks).** **[tested]** Lands in: T-PIPE-01 overlay, T-PIPE-03.
- Context is the binding constraint: 32K → 48K took a task from 4/6 with 3 compactions to 6/6 with none.
  **48K is the floor** for multi-part coding.
- Compaction loses the rules and the "why it failed". Re-inject standing rules (short AGENTS.md) and
  auto-continue after each compaction.
- Scope follows the spec, not the prompt: it writes whatever interface it can see.
- **Edit-deny was bypassed via bash within seconds.** Only read-only mounts held. Hash the tests before and after.
- Concurrent I/O wiring failed unaided (0/7); a skeleton written by Claude fixed it (7/7).
- **Thinking on** for coding; with it off, the model invented a test case.
- **A broken config fails open, silently, to a cloud model.** Checking which model answered is the real guard.
- First message of a session sends a background title request (thinking on, no `max_tokens`): set
  `small_model` with thinking off. **[hypothesis]**
- Ban early-stop test flags (`pytest -x` style); show failures with room (`--tb=short`).
- Version advice: "stay on 1.19.x; 2.0 runs tools via a shared background process that HN users say
  bypassed sandbox wrappers". **[community, 2026-11-29]** **Agora decision 2026-12-18: stay on 2.6.4** (see
  `agents/opencode/notes.md` → "Why v2.6.4").
- Update 2026-12-18: "tests pass" is about half the bar. In a published agent-eval study, fixes passed tests
  47% of the time but were merge-ready 23%; a reproduce → fix → verify block plus a **read-only reviewer
  agent** lifted merge-ready to 49%. **[community]** Supports Hermes as referee; add a reviewer step to the
  task's done-when.

**Q-B3 How Hermes starts OpenCode.** **[opinion]** Lands in: T-PIPE-02.
- (a) first: `opencode serve` as a LaunchDaemon under `coder`, loopback only; Hermes sends tasks over its
  HTTP API (or `opencode run --attach`) and polls. (b) fallback: Hermes SSHes to `coder@localhost` with a
  restricted key and runs `opencode run` per ticket.
- Don't trust the agent's report. Hermes takes the branch, copies in the golden tests, runs the done-when
  command itself, then pushes (already D20).

**Q-B4 Model, quant, context.** Lands in: T-PIPE-01 overlay; measure at T-PIPE-05/06.
- Revised 2026-12-18: **`agora-main` (Qwen3.8-Flash-Next-oQ4e-mtp) for both Hermes and the coder**, one
  resident model. +45% decode vs plain 4-bit on the LLM host **[tested]**, but MTP logs `batch=1`, so the gain
  may vanish when both run at once **[hypothesis; measure]**.
- Coder: context ≥ 48K, thinking on. Hermes: thinking low.
- Fallback if tickets fail on reasoning (not spec): Qwen3.5-122B-A10B. Qwen4 waits for oMLX 0.8.6, then A/B
  against `agora-main` on the first workload task.

**Q-B5 Guardrails that worked.** Lands in: T-PIPE-03.
- **[tested]** Read-only tests + hash + golden copy outside the workspace; git in the workspace as the undo;
  full suite after each unit; time cap (30 min on the laptop, **start at 45 on the LLM host**); never
  "allow always" a multi-line command; keep session exports out of the workspace.
- **[opinion]** Network: the coder needs only loopback oMLX; block the rest (app firewall or a pf rule for
  that user) if feasible.

**Q-B6 GitHub credential.** **[opinion]** Lands in: T-PIPE-04.
- Coder has none (D20). Hermes: **fine-grained PAT scoped to the project repos only**, Contents r/w and Pull
  requests r/w, nothing else. GitHub App later (short-lived tokens, own PR identity).
- "Never to main" is enforced by GitHub (ruleset/branch protection requiring a PR). Protection on *private*
  repos needs a paid plan on personal accounts. PRs show as the operator with their PAT; fine for v1.

**Q-B7 Concurrency.** Lands in: T-PIPE-03.
- **Queue coding tasks one at a time** for v1. **[community]**: oMLX ran two batched requests slower than one.
  Hermes chat alongside one coding task is probably fine. Measure before allowing two.

## Model serving
**Q-C1 Gateway.** Later, and not LiteLLM (already D7). oMLX serves OpenAI and Anthropic APIs; add a gateway
only for a real need. (The stable-alias part was settled: oMLX `model_alias`, `agora-main`.)

**Q-C2 MLX monitoring tool.** **mlxtop** (terminal, works over SSH, `mlxtop --once` with no pty). Not installed
on the LLM host yet; check how it authenticates to oMLX with auth on. Hardware side stays macmon.

## OpenCode config the research project specifies (install plan step 2)
oMLX as the **only** provider, its key from a `600` file, `disabled_providers: ["opencode"]`, `small_model`
with thinking off, `limit.context` at the floor (≥ 48K). Then one manual run confirming the model shown is
the local one, and a smoke test: a trivial Swift package with a failing test that OpenCode makes pass and
Hermes re-runs. (Its "OpenCode 1.19.x" is superseded by the 2.6.4 decision.)

## T-PIPE-02 follow-up (asked and answered 2026-12-26)
Asked: how Hermes should start OpenCode across the two accounts, using Hermes's own mechanism. Tags as the research
project gave them. Input, not decisions; to be checked on the host at T-PIPE-02.
- **Pick: "option C", Hermes v1.1's SSH machines.** **[opinion]** `hermes machines add coder-local coder@localhost`;
  Hermes's `terminal` and file tools choose the machine per call, so OpenCode, its tools and the referee run as
  `coder` while Plane, git push and the PR stay local as `hermes`. No `serve` port, no shared password, no
  agora-built dispatcher. Machines never sync state or forward env; agent access is on unless `--no-agent`.
  **[source, v1.1.0]** Not in v1.0.0 (Hermes now on v1.1.1).
- v1.0.0 fallback: the `terminal` tool's SSH backend, whole-profile, syncs `~/.hermes` files and forwards env by
  default (`ssh_sync_files: false`, `ssh_passthrough_env: false` if ever used). Hermes's ACP client makes an ACP agent
  a model provider, not a delegation target; not recommended yet. **[source]**
- **OpenCode 2.x:** `--attach` is gone (global `--server <url>` replaced it), so Hermes's bundled `opencode` skill
  (v1.2.0) is stale and also assumes same-account execution: keep a local, corrected copy. `OPENCODE_PASSWORD` sets a
  `serve` password (Basic auth, user `opencode`). A client without `--server` starts its own detached
  `serve --service`; always pass `--standalone`. **[source]**
- **Command shape:** `cd <worktree> && OPENCODE_DISABLE_AUTOUPDATE=1 opencode run --standalone --auto --format json
  [--session <id>] "<prompt>" </dev/null`, inside a timeout. Traps: hangs on an open stdin pipe; waits forever on a
  background job the model left running; takes its directory from `$PWD`. **[source, upstream issues]**
- **Branch and referee:** per-task worktree in `coder`'s home; referee as `coder` on a fresh worktree at the task
  commit with golden tests restored by hash, reporting the SHA it tested; Hermes fetches over git+SSH as `hermes`
  (objects only, no hooks or config), checks the head equals the tested SHA, pushes that SHA. Hermes never runs
  anything from its clone. **[opinion]**
- **Key:** Hermes's own key in `coder`'s `authorized_keys` with `from="127.0.0.1,::1",no-port-forwarding,
  no-agent-forwarding,no-X11-forwarding`, normal shell (Hermes's terminal sends arbitrary commands; `coder` holds
  nothing). **[opinion]**
- **Prior art:** nobody publicly runs OpenCode under its own macOS user. Worst real failure: the Hermes wrapper does
  the coding itself and the card goes green without the CLI running. Guards: log OpenCode's session ID and exit code
  per task, referee re-runs, deny Hermes's local terminal/file-write tools on the coding route via `approvals.tools`
  (v1.1). **[report]**
- **Open, check on the host:** `device=` from cron and gateway sessions, not just chat (main risk; fallback: a second
  profile on the SSH backend). Already known here: `coder` is in `com.apple.access_ssh`; OpenCode is called by full
  path and its key comes from an env file, not the keychain.
