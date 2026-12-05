#!/usr/bin/env python3
"""PreToolUse hook (Bash): GitOps guard.

Argo CD owns the clusters and the Helm releases. Mutating kubectl commands and
helm install/upgrade/rollback/uninstall against a live cluster cause drift, so
they need the user's OK (dry-runs, get, template, lint, port-forward are fine).
In auto/bypass modes an "ask" is never shown to a human, so it becomes a deny.

Shell parsing is quote-aware and unwraps bash -c / su -c / eval / ssh host '…'
/ $(…) / backticks / sudo, xargs, timeout … so wrapped kubectl is still seen,
while text that only mentions kubectl (commit messages, echo) is not.
Self-contained on purpose: works without the user's global ~/.claude hooks.
This guards against accidents. Read-only kubeconfig/RBAC is the real boundary.
"""
import json
import os
import re
import shlex
import sys

MUTATING = {"apply", "create", "patch", "edit", "replace", "scale", "annotate",
            "label", "set", "rollout", "delete", "drain", "cordon", "uncordon", "taint"}
# kubectl global flags that take a separate value (before the subcommand)
KUBECTL_VALUE_FLAGS = {"-n", "--namespace", "--context", "--kubeconfig", "--cluster",
                       "--user", "-s", "--server", "--as", "--token"}
HELM_MUTATING = {"install", "upgrade", "rollback", "uninstall", "delete", "del", "un"}
HELM_VALUE_FLAGS = {"-n", "--namespace", "--kube-context", "--kubeconfig"}
NO_PROMPT_MODES = {"auto", "bypassPermissions", "dontAsk"}

WRAPPERS = {"sudo", "command", "env", "time", "nohup", "exec", "xargs", "doas",
            "nice", "ionice", "timeout", "caffeinate", "stdbuf", "watch"}
VALUE_FLAGS = {"-u", "-g", "-I", "-n", "-d", "-P", "-L", "-s", "-k", "-C", "-E"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "fish"}
SHELL_KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}"}
SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", ";;", "|&"}

data = json.load(sys.stdin)
mode = data.get("permission_mode")
tool = data.get("tool_name", "")
ti = data.get("tool_input") or {}


def decide(decision, reason):
    if decision == "ask" and mode in NO_PROMPT_MODES:
        decision = "deny"
        reason += (f" [Blocked: in '{mode}' mode the user can't confirm this. Stop and ask "
                   "the user to run it with `! <command>`, or change it in Git instead.]")
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason}}))
    sys.exit(0)


# ---- shell parsing (same approach as the global guard-bash.py) ----

def split_commands(cmd):
    """Quote-aware split into simple commands (lists of tokens)."""
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=";&|()")
    lex.whitespace_split = True
    lex.commenters = "#"
    try:
        toks = list(lex)
    except ValueError:  # unbalanced quotes: fall back to a crude split
        toks = re.split(r"\s+|(?=[;&|()])|(?<=[;&|()])", cmd)
    cur = []
    for t in toks:
        if not t:
            continue
        if t in SEPARATORS or set(t) <= set(";&|()"):
            if cur:
                yield cur
            cur = []
        else:
            cur.append(t)
    if cur:
        yield cur


def strip_wrappers(toks):
    """Drop VAR=val, shell keywords, wrapper commands and their flags."""
    while toks:
        head = os.path.basename(toks[0])
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[0]) or toks[0] in SHELL_KEYWORDS:
            toks = toks[1:]
        elif head in WRAPPERS:
            toks = toks[1:]
            while toks and toks[0].startswith("-"):
                toks = toks[2:] if toks[0] in VALUE_FLAGS else toks[1:]
            if head == "timeout" and toks and re.match(r"^\d", toks[0]):
                toks = toks[1:]
        else:
            return toks
    return toks


def inner_commands(toks):
    """Commands nested inside a runner: bash -c '…', eval …, su -c '…', ssh host '…'."""
    head = os.path.basename(toks[0])
    if head in SHELLS or head == "su":
        for i, t in enumerate(toks[1:-1], 1):
            if t == "-c" or (t.startswith("-") and not t.startswith("--") and t.endswith("c")):
                return [toks[i + 1]]
    if head == "eval":
        return [" ".join(toks[1:])]
    if head == "ssh":
        i = 1
        while i < len(toks) and toks[i].startswith("-"):
            i += 2 if toks[i] in {"-i", "-p", "-l", "-o", "-F", "-J", "-L", "-R", "-D"} else 1
        if i + 1 < len(toks):
            return [" ".join(toks[i + 1:])]
    return []


def segments(cmd, depth=0):
    """Yield the token list of every simple command, including nested ones."""
    if depth > 3:
        return
    for sub in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", cmd):
        yield from segments(sub[0] or sub[1], depth + 1)
    for toks in split_commands(re.sub(r"`[^`]*`", " ", cmd)):
        toks = strip_wrappers(toks)
        if not toks:
            continue
        yield toks
        for inner in inner_commands(toks):
            yield from segments(inner, depth + 1)


def subcommand(toks, tool, value_flags):
    if os.path.basename(toks[0]) != tool:
        return None
    i = 1
    while i < len(toks):
        t = toks[i]
        if t.startswith("-"):
            i += 2 if t in value_flags else 1
            continue
        return t
    return None


if tool == "Bash":
    cmd = ti.get("command") or ""
    for toks in segments(cmd):
        dry = any(t.startswith("--dry-run") and not t.endswith("=none") for t in toks)
        k = subcommand(toks, "kubectl", KUBECTL_VALUE_FLAGS)
        if k in MUTATING and not dry:
            decide("ask", f"GitOps: `{' '.join(toks)[:200]}` changes a live cluster outside "
                          "Argo CD (drift). Prefer changing it in Git. Run it anyway?")
        h = subcommand(toks, "helm", HELM_VALUE_FLAGS)
        if h in HELM_MUTATING and not dry:
            decide("ask", f"GitOps: `{' '.join(toks)[:200]}` changes a Helm release that "
                          "Argo CD manages (drift). Use `helm template`/`helm lint` locally and "
                          "let Argo CD sync from Git. Run it anyway?")
sys.exit(0)
