---
name: agora-opencode
description: "Hand coding work to OpenCode on the coder-local machine: start, resume and report a run."
version: 0.7.1
author: agora
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [Coding-Agent, OpenCode, Delegation]
    related_skills: [github, requesting-code-review]
---

# OpenCode on coder-local

Coding work for a ticket goes to **OpenCode**, which runs as the `coder` account on the machine `coder-local`.
You plan, hand over, check and report. OpenCode writes the code. A referee re-runs the tests on the exact commit
afterwards and records who wrote each changed file, so a task you code yourself shows up as not done by OpenCode.

## Rules

1. Every command for a task runs with `device="coder-local"`. Never build, test or run the application's code
   without it: your own account holds tokens that model-written code must never reach. The one exception is step 8:
   git commands on your own bare copy of the repository, which has no checked-out files. Never check out, build or
   run anything from it.
2. One task at a time, one git worktree per task. Never share a worktree between tasks.
3. Always call OpenCode by its full path, `/Users/coder/.local/bin/opencode`. The PATH over SSH does not include it.
4. Always run it in the background (`background=true, notify_on_complete=true`) with the redirections below. A
   foreground call is cut off after 180 seconds; OpenCode runs take longer.
5. Never use the interactive TUI, `opencode serve`, `--server` or `--attach`. Only `opencode run --standalone`.
6. A run that exits non-zero, times out, or leaves no new commit is a failure. Report it as one; never as done.

## Layout

| What (on coder-local unless noted) | Where |
|---|---|
| Repository clones | `~/work/repos/<repo>` |
| Task worktree | `~/work/tasks/<task>` on branch `task/<task>` |
| Run files | `~/work/runs/<task>/<n>.prompt.md`, `<n>.jsonl` (output), `<n>.err`, `<n>.rc` (exit code) |
| Your bare copy (your account, not coder-local) | `~/work/repos/<repo>.git` |
| PR bodies (your account) | `~/work/prs/<task>.md` |

`<repo>` is the repository name, `<owner>/<repo>` its GitHub name (from the ticket). coder-local clones from GitHub
without credentials; it never pushes.

`<task>` is the ticket id (for example `VOL-12`). `<n>` counts runs for that task: 1, 2, 3...

## Procedure

**0. Check OpenCode is ready** (once per session):

```
terminal(device="coder-local", command="/Users/coder/.local/bin/opencode --version </dev/null")
```

**1. Create the worktree** (first run of a task only). Choose what to build on, `<start>`:

- No open task pull request in this repository, or only drafts: `origin/main`.
- Otherwise the branch of the newest open task pull request that isn't a draft, `task/<previous>`. Unmerged work is
  a normal starting point; don't wait for the operator to merge. `gh pr list --repo <owner>/<repo> --json
  number,headRefName,isDraft` shows them. Never start from a draft: its checks failed.


```
terminal(device="coder-local", command="cd ~/work/repos/<repo> && git fetch -q origin && git worktree add -b task/<task> ~/work/tasks/<task> <start> && mkdir -p ~/work/runs/<task>")
```

Record the base commit: `git -C ~/work/tasks/<task> rev-parse HEAD`.

**2. Write the prompt to a file** on coder-local:

```
write_file(device="coder-local", path="~/work/runs/<task>/<n>.prompt.md", content="...")
```

`device` is required here. Without it the write runs as your own account and fails with `Permission denied` under
`/Users/coder`: add `device` and repeat the call; don't copy the file over with `scp`. Include: the ticket's goal and acceptance criteria, which files or areas are in
scope, the ticket's test cases word for word (inputs and expected results), the test command that must pass, and
"commit your work on the current branch with a clear message; do not push". Writing it to a file avoids quoting problems in the shell command. If the repository has no code yet, say so and
ask for a Swift package as part of the task. If tests for the ticket don't exist, OpenCode writes them from the test
cases, in new test files.

**3. Start the run in the background:**

```
terminal(device="coder-local", background=true, notify_on_complete=true,
  command="cd ~/work/tasks/<task> && OPENCODE_DISABLE_AUTOUPDATE=1 timeout 900 /Users/coder/.local/bin/opencode run --standalone --auto --format json --title <task>-<n> -f ~/work/runs/<task>/<n>.prompt.md 'Do the task in the attached file.' </dev/null > ~/work/runs/<task>/<n>.jsonl 2> ~/work/runs/<task>/<n>.err; echo $? > ~/work/runs/<task>/<n>.rc")
```

For a follow-up on the same task (fixes after a failed check, review comments), add `--session <session id>` so
OpenCode continues the same conversation. Get the id from step 5 of the earlier run.

Optional first pass for a large or unclear ticket: the same command with `--agent plan` asks OpenCode for a plan
without editing files. Read it, adjust the prompt, then run without `--agent plan`.

**4. Wait for it to finish.** Use `process_manage(action="wait", session_id="<from step 3>", timeout=180)` repeatedly
until it exits. In a cron job this is the only way: notifications don't arrive there, and `execute_code` is blocked. Between waits
you may report progress from the tail of the `.jsonl` file. If your process handle is lost (for example after a
restart), the run files on coder-local still hold the result: the `.rc` file appears when the run ends.

If a run looks stuck, read the last lines of `<n>.jsonl` and `<n>.err` before killing anything. Exit code 124 means
the 900-second limit was reached.

**5. Collect the result:**

```
terminal(device="coder-local", command="cd ~/work/runs/<task> && cat <n>.rc && grep -o '\"sessionID\":\"[^\"]*\"' <n>.jsonl | head -1 && tail -c 2000 <n>.err; cd ~/work/tasks/<task> && git log --oneline <base>..HEAD && git status --porcelain")
```

Then summarise what OpenCode actually did:

```
terminal(device="coder-local", command="/Users/coder/.local/bin/agora-run-summary ~/work/runs/<task>/<n>.jsonl")
```

It lists each OpenCode tool call (tool, exit code, command or file), the step count and output tokens, how the last
step ended, and OpenCode's last words. A last text that announces a next step ("Running N=3.") with no tool call after
it means OpenCode stopped part-way.

If the run left new commits, set their attribution (every time, before the referee):

```
terminal(device="coder-local", command="/Users/coder/.local/bin/agora-attribute ~/work/tasks/<task> <base> ~/work/runs/<task>")
```

It rewrites the task's commits so the author is the operator and each ends with
`Assisted-by: OpenCode <version>:<model oMLX served>`, then checks them. It must end with `ATTRIBUTED <sha>`: that
SHA is now the task's commit, and the earlier SHAs no longer exist. If it ends with a `FAIL` line, the task is not
attributed and the referee will reject it: report the failure lines; never edit commit messages or authors yourself, and never add the trailer by hand.

**6. Run the referee** on the attributed commit:

```
terminal(device="coder-local", timeout=180, command="/Users/coder/.local/bin/agora-referee ~/work/tasks/<task> <base> <sha from ATTRIBUTED>")
```

If it may take longer than 180 seconds, run it in the background like step 3. Only a last line `TESTED <sha>` is a pass.
On `REFEREE FAILED`, give OpenCode the `FAIL` lines in a follow-up run (step 3 with `--session`),
then attribute and referee again. Never fix the code, or argue with a check, yourself. Copy the `NOTE` lines into the
PR body too: they are for the human reviewer. You can't clear them by reading the tests yourself.

**After three runs without `TESTED`, stop trying and show the work:** hand over the last attributed commit as a **draft**
pull request (steps 8 and 9 with `--draft`), with the `FAIL` lines and what was tried at the top of the body. If
the attribution or build-output check is among the failures, or there is no commit, push nothing and report only.

**7. Record and report.** On the ticket (and its Discord thread), record: run number, OpenCode session id, exit code,
the attributed commit SHA (from `ATTRIBUTED`), the commit list, and the summary's tool-call list
(include it in full in your report, so a reviewer can see what OpenCode did without opening its log). Report concrete outcomes: files
changed, whether OpenCode says the tests passed, anything left undone. The referee's result decides whether the task
is done, not OpenCode's own claim.

**8. Hand the tested commit to GitHub** (after the referee has recorded the SHA it tested). These commands run on
your own account, without `device`, in your bare copy `~/work/repos/<repo>.git`. It fetches from coder-local over SSH
(the host alias `coder-local` in your `~/.ssh/config`) and pushes to GitHub with your `gh` login (git gets its
credentials through `gh`; nothing to set up).

First time for a repository only:

```
terminal(command="git clone -q --bare coder-local:work/repos/<repo> ~/work/repos/<repo>.git && cd ~/work/repos/<repo>.git && git remote rename origin coder && git config remote.coder.fetch '+refs/heads/*:refs/remotes/coder/*' && git remote add github https://github.com/<owner>/<repo>.git")
```

Each handoff:

```
terminal(command="cd ~/work/repos/<repo>.git && git fetch -q coder && git rev-parse refs/remotes/coder/task/<task>")
```

The printed SHA must equal the SHA the referee tested (for a draft: the SHA it failed). If it differs, something was committed after the test: stop,
push nothing, and report both SHAs. Inspect the change with `git log` or `git show <sha>` if needed; that works
without checking anything out. If it matches, push that SHA by name, never a branch name:

```
terminal(command="cd ~/work/repos/<repo>.git && sha=<tested SHA> && git push -q github \"${sha}:refs/heads/task/<task>\" && git ls-remote github refs/heads/task/<task>")
```

The `ls-remote` line must show the tested SHA. A push that is refused as non-fast-forward means the branch on GitHub
has commits this task doesn't: stop and report; never force-push.

**9. Open the pull request** (first handoff of a task only; later pushes update the same PR). Write the body with
`write_file` to `~/work/prs/<task>.md` (your account, no `device`). It must contain:

- the ticket id and name (no Plane link: its address is internal), and a one-line summary of the change;
- `Unattended run`: coded by OpenCode on coder-local, tested and pushed by you;
- the model (the `Assisted-by` value from step 5), the OpenCode session id(s), and the run count;
- the tested SHA and the referee's full output;
- the OpenCode tool-call list from step 5.

Then:

```
terminal(command="gh pr create --repo <owner>/<repo> --base <main, or task/<previous> if you started there> --head task/<task> --title '<task>: <summary>' --body-file ~/work/prs/<task>.md")
```

With a base other than `main`, the first line of the body says: `Built on #<n>, which is not merged yet. Merge that one
first.` The repositories are public: no hostnames, internal addresses or home folder paths in a body.

Record the PR URL it prints on the ticket. For anything else on GitHub (reading checks, review comments), use the
`github` skill, but skip its auth setup: `gh` is already logged in. **Never merge, approve or close a pull request,
never push to `main`, and never force-push.** The operator merges.

## Pitfalls

- `opencode run` hangs on an open stdin; keep `</dev/null`.
- It takes its project from the current directory; keep the `cd` into the worktree.
- It can wait forever on a background job it started; `timeout 900` ends the run.
- It can stop part-way with exit code 0: the model writes "now doing the next step" and ends its turn without doing
  it. Check the work itself (the commit, and the evidence the task asked for), never the exit code alone. To finish,
  start a follow-up run with `--session <id>` and a prompt that says what is done and what is left.
- Without `--standalone` it starts a shared background server; never leave one running.
- Nothing from your environment reaches coder-local; put anything OpenCode needs in the prompt file.
- After a follow-up run adds commits, run `agora-attribute` again: it covers every commit since the base, using all
  the task's run files. Never amend, rebase or commit in the worktree yourself; the referee rejects commits without
  the operator as author or without the trailer.
- Shell variables before a colon need braces: write `"${sha}:refs/..."`. In zsh, `"$sha:r..."` applies the `:r`
  modifier and mangles the refspec.
