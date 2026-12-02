#!/usr/bin/env python3
# Hooks WorktreeCreate / WorktreeRemove : les worktrees de Claude Code (`claude -w`, EnterWorktree,
# subagents isolés, sessions en arrière-plan) passent par `git wt-add`, qui gère git-crypt. Le hook
# remplace entièrement le comportement natif, d'où la reprise de ses conventions : dossier
# .claude/worktrees/<name>, branche worktree-<name>, partie de la branche par défaut du remote.
import json
import os
import subprocess
import sys

MARKER = os.path.join(".claude", "worktrees")


def git(*args, cwd, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, text=True,
                          stdout=subprocess.PIPE, stderr=sys.stderr).stdout.strip()


def registered(root):
    lines = git("worktree", "list", "--porcelain", cwd=root).splitlines()
    return [line.removeprefix("worktree ") for line in lines if line.startswith("worktree ")]


def create(hook):
    root = registered(hook["cwd"])[0]
    if os.sep + ".git" + os.sep in root + os.sep:
        sys.exit(f"worktree hook: {hook['cwd']} is in a submodule, start the session from the superproject")
    name = hook["name"]
    path = os.path.join(root, MARKER, name.replace("/", "+"))
    if path not in registered(root):
        branch = f"worktree-{name}"
        if git("branch", "--list", branch, cwd=root):
            git("wt-add", path, branch, cwd=root)
        else:
            base = "HEAD"
            default = git("symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD", cwd=root, check=False)
            if default:
                try:
                    subprocess.run(["git", "fetch", "--quiet", "origin", default.removeprefix("origin/")],
                                   cwd=root, timeout=5, stdout=sys.stderr, stderr=sys.stderr)
                except subprocess.TimeoutExpired:
                    pass
                base = default
            git("wt-add", path, "--no-track", "-b", branch, base, cwd=root)
    print(path)


def remove(hook):
    path = hook["worktree_path"]
    root = path.rpartition(os.sep + MARKER + os.sep)[0]
    lines = git("worktree", "list", "--porcelain", cwd=root).splitlines()
    branch = ""
    for i, line in enumerate(lines):
        if line == f"worktree {path}":
            branch = next((x.removeprefix("branch refs/heads/") for x in lines[i:] if x.startswith("branch ")), "")
            break
    if os.path.isdir(path):
        # Claude Code asks before removing a worktree that holds work.
        git("worktree", "remove", "--force", path, cwd=root)
    else:
        git("worktree", "prune", cwd=root)
    if branch.startswith("worktree-"):
        # -d, not -D: a branch with unmerged commits survives its worktree.
        git("branch", "-d", branch, cwd=root, check=False)


hook = json.load(sys.stdin)
{"WorktreeCreate": create, "WorktreeRemove": remove}[hook["hook_event_name"]](hook)
