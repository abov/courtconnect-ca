#!/usr/bin/env python3
"""Claude Code hook: enforce the token- and secret-saving rules from CLAUDE.md without spending tokens on prose.

PreToolUse (Read/Edit/Write/Grep, shell tools incl. PowerShell, browser tools):
  - deny  : reading or editing `.env` (credentials; `.env.example` is fine)
  - deny  : whole-file reads of bulky generated files (app/data/venues.json, *.duckdb, transform/target, transform/logs)
            and of app/index.html (178 KB) without a line range (`limit`)
  - ask   : reading images (screenshots stay in context and are re-read every turn) and taking browser screenshots
UserPromptSubmit and PostToolUse (so it also fires mid-turn):
  - warns once when the session transcript gets large (repeats every CC_GUARD_REPEAT_KB): cloud sessions start a successor
    session themselves; local ones write .claude/handoff.md and offer a one-click new session (desktop app) or /clear
SessionStart:
  - loads a fresh .claude/handoff.md (under 24 h old) into the new session once, then renames it to handoff.used.md

Fails open: any error prints nothing and exits 0, so a bug here can never block work.
Docs: docs/token_efficiency.md. Tune the warning with CC_GUARD_WARN_KB (default 800) and CC_GUARD_REPEAT_KB (default 400).
"""
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

ENV_FILE_SUFFIX_OK = (".example", ".sample", ".template")
BULKY = re.compile(r"(^|/)(app/data/venues\.json|[^/]*\.duckdb(\.wal)?|transform/(target|logs)/.*)$")
BIG_NEEDS_RANGE = re.compile(r"(^|/)app/index\.html$")
IMAGE = re.compile(r"\.(png|jpe?g|gif|webp|bmp)$")
# `.env` as a whole shell word, optionally with a directory prefix (not `.venv`, `.env.example`, or a regex like `\.env`).
BASH_ENV = re.compile(r"""(?:^|[\s=:;,|&<>'"({`])(?:[\w.~:-]+[/\\])*\.env(?=$|[\s;,|&<>'")}`])""", re.I)
BASH_BULKY = re.compile(
    r"\b(cat|type|more|less|bat|Get-Content|gc)\b[^|;&\n]*(venues\.json|\.duckdb|transform/(target|logs)/)", re.I
)
SHELL_TOOLS = {"Bash", "PowerShell", "Monitor", "mcp__terminal__run_in_terminal"}   # keep in step with the settings.json matcher
BROWSER_COMPUTER = {"mcp__Claude_Browser__computer", "mcp__claude-in-chrome__computer"}
BROWSER_BATCH = {"mcp__Claude_Browser__browser_batch", "mcp__claude-in-chrome__browser_batch"}


def norm(p):
    return str(p or "").replace("\\", "/")


def is_env_file(path):
    name = norm(path).rsplit("/", 1)[-1]
    return name == ".env" or (name.startswith(".env.") and not name.endswith(ENV_FILE_SUFFIX_OK))


def respond(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))
    sys.exit(0)


def pre_tool_use(data):
    tool = data.get("tool_name", "")
    inp = data.get("tool_input") or {}

    if tool in ("Read", "Edit", "Write", "NotebookEdit", "Grep"):
        path = norm(inp.get("file_path") or inp.get("notebook_path") or inp.get("path"))
        if is_env_file(path):
            respond("deny", ".env holds credentials: never read, print or edit it (CLAUDE.md). .env.example lists the keys.")
        if tool in ("Read", "Grep") and BULKY.search(path) and not inp.get("limit") and not inp.get("head_limit"):
            respond("deny", "Bulky generated file: use Grep with a pattern and head_limit, or Read with offset/limit (CLAUDE.md).")
        if tool == "Read":
            if BIG_NEEDS_RANGE.search(path) and not inp.get("limit"):
                respond("deny", "app/index.html is 178 KB: Grep first, then Read a line range with offset and limit (CLAUDE.md).")
            if IMAGE.search(path.lower()):
                respond("ask", "Images stay in context and are re-read every turn. Read this one only if the owner asked.")

    elif tool in SHELL_TOOLS:
        cmd = inp.get("command", "")
        if BASH_ENV.search(cmd):
            respond("deny", "Command touches .env (credentials). Scripts load it themselves; never read or print it (CLAUDE.md).")
        if BASH_BULKY.search(cmd):
            respond("deny", "Don't dump bulky generated files (venues.json, *.duckdb, transform/target, transform/logs). Use grep/head/jq.")

    elif tool in BROWSER_COMPUTER:
        if inp.get("action") == "screenshot":
            respond("ask", "Screenshots cost many tokens. CLAUDE.md: read pages as text (get_page_text/read_page) unless the owner asked.")

    elif tool in BROWSER_BATCH:
        for step in inp.get("actions") or []:
            if (step.get("name") == "computer") and (step.get("input") or {}).get("action") == "screenshot":
                respond("ask", "This batch takes a screenshot. CLAUDE.md: read pages as text unless the owner asked.")


def size_warning(data, event):
    transcript = data.get("transcript_path")
    if not transcript or not os.path.exists(transcript):
        return
    kb = os.path.getsize(transcript) // 1024
    warn = int(os.environ.get("CC_GUARD_WARN_KB", "800"))
    repeat = int(os.environ.get("CC_GUARD_REPEAT_KB", "400"))
    state = Path(tempfile.gettempdir()) / f"cc_guard_{re.sub(r'[^A-Za-z0-9_-]', '', str(data.get('session_id', 'x')))}.txt"
    last = int(state.read_text()) if state.exists() else 0
    if kb < warn or (last and kb - last < repeat):
        return
    state.write_text(str(kb))
    size = f"Session transcript is about {kb} KB (roughly {kb * 1024 // 4 // 1000}k tokens of history). Every turn re-reads it. "
    if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        # Cloud session: hand off to a successor session automatically (docs/token_efficiency.md).
        msg = size + ("Auto hand-off: finish the current step, commit and push the branch, and put the hand-off "
                      "(what changed, what is next) in the PR description. Then call mcp__claude-code-remote__create_session "
                      "with source_url https://github.com/abov/courtconnect-ca, source_revision = this branch, "
                      "title '<task> (cont.)' and a prompt that stands alone: the task, the branch, the PR link, the next steps "
                      "and any owner rulings from this chat. Then tell the owner the new session's title in one line and stop. "
                      "If create_session is unavailable or refused, tell the owner to start a fresh session instead.")
    else:
        # Local session: nothing can open a chat unasked, so leave a hand-off that the next session loads itself.
        msg = size + ("Auto hand-off (local): finish the current step, commit and push if there is a branch, and put the hand-off "
                      "in the PR description. Write the same stand-alone hand-off (task, branch, PR link, next steps, owner rulings "
                      "from this chat) to .claude/handoff.md; the SessionStart hook loads it into the next session. If the tool "
                      "mcp__ccd_session__start_session exists (desktop app), also call it with title '<task> (cont.)', that prompt "
                      "and initiation 'own_initiative', so the owner gets a one-click card. Then tell the owner in one line: "
                      "click the card, or type /clear (or start claude again) in this folder, and stop.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": msg}}))


def load_handoff(data):
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".")
    f = root / ".claude" / "handoff.md"
    if not f.is_file():
        return
    if time.time() - f.stat().st_mtime > 24 * 3600:  # stale: ignore, keep it for the owner to read
        return
    text = f.read_text(encoding="utf-8", errors="replace")[:20000]
    f.replace(f.with_name("handoff.used.md"))
    msg = ("Hand-off from the previous session (.claude/handoff.md, loaded once by the guard hook). "
           "Continue this work; check git log and the PR before redoing anything.\n\n" + text)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg}}))


def main():
    data = json.load(sys.stdin)
    event = data.get("hook_event_name")
    if event == "PreToolUse":
        pre_tool_use(data)
    elif event in ("UserPromptSubmit", "PostToolUse"):
        size_warning(data, event)
    elif event == "SessionStart":
        load_handoff(data)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        pass
    sys.exit(0)
