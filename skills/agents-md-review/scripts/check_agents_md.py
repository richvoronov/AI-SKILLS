#!/usr/bin/env python3
"""Machine checks for AGENTS.md / CLAUDE.md instruction files.

Usage: check_agents_md.py [REPO_ROOT] [--clients "Claude Code,Codex"] [--today YYYY-MM-DD]

Stdlib only. Exit code 0: no ✗ (warnings ⚠ allowed); 1: at least one ✗; 2: a bad argument (an unknown or
ambiguous --clients name; nothing printed) or a crash: the output above is partial, has no closing "Total:" line,
and stderr names the sections left to walk by hand, with their rules.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import traceback

LINE_LIMIT = 200
TOP_LINES = 30  # R14: a stop rule stands in the first 30 non-empty lines
SAMPLE_SIZE = 30  # 0 wrong of 30 random lines: the wrong share is below ~10% at 95% (rule of three)
CLAUDE_CHAR_LIMIT = 40_000
CHARS_SHOWN = "40,000"
CODEX_CHAIN_LIMIT = 32 * 1024
CODEX_CHAIN_WARN = int(CODEX_CHAIN_LIMIT * 0.9)
IMPORT_HOPS = 4  # Claude Code follows @-imports up to four hops deep (S4)
# Measured on two Russian instruction files: the English translation is 29% fewer UTF-8 bytes (SOURCES.md, S15).
TRANSLATION_BYTES_SAVED = 0.29
CYRILLIC_LETTERS_SHARE = 0.5
STALE_DAYS = 90
# Claude Code reads AGENTS.md itself from this version, on gateways and without telemetry too (S5).
CLAUDE_AGENTS_MD_MIN = "2.1.281"
INSTRUCTION_NAMES = ("AGENTS.md", "AGENTS.override.md", "CLAUDE.md", "CLAUDE.local.md")
CLAUDE_MARKERS = ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md")
POINTER_TARGET_LIMIT = 40_000
TEXT_EXTENSIONS = (".md", ".mdx", ".txt", ".rst")
# Clients that never read CLAUDE.md: a lone CLAUDE.md hides its rules from them (S7, S13, S14, S26, S27).
NO_CLAUDE_MD = ("Codex", "Gemini CLI", "Qwen Code", "Junie", "Devin Local (Windsurf)")
SKIP_DIRS = {".git", "node_modules", "worktrees", "dist", "build", "bin", "obj", ".venv", "venv", "vendor"}

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors: list[str] = []
warnings: list[str] = []


GUESS = "guess"
guesses: list[str] = []

# Sections in print order and the rules they check: after a crash stderr names those left (SKILL.md, step 1).
SECTIONS = (("Freshness of the skill's rules", ""), ("Edit history", ""), ("Clients", "R16"), ("Instruction files", ""),
            ("Root file", "R16"), ("File sizes", "R10"), ("Codex chains", "R11"),
            ("Claude Code and AGENTS.md", "R13, R15, R16"), ("Links, paths and make commands", "R9, R12"),
            ("Author paths and secrets", "R9"), ("Review plan", "R7, R9"))
shown: list[str] = []


def heading(title: str, first: bool = False) -> None:
    shown.append(title)
    print(title if first else f"\n{title}")


def sections_left() -> list[str]:
    done = shown[:-1]  # the last section shown broke off
    return [f'"{name}"' + (f" ({rules})" if rules else "") for name, rules in SECTIONS
            if not any(title.startswith(name) for title in done)]


def fail(message: str, kind: str = "fact") -> None:
    errors.append(message)
    if kind == GUESS:
        guesses.append(message)
    print(f"  ✗ [{kind}] {message}")


def warn(message: str, kind: str = "fact") -> None:
    warnings.append(message)
    if kind == GUESS:
        guesses.append(message)
    print(f"  ⚠ [{kind}] {message}")


def ok(message: str) -> None:
    print(f"  ✓ {message}")


def info(message: str) -> None:
    print(f"  · {message}")


def read(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read().replace("\r\n", "\n")


def count_lines(text: str) -> int:
    return len(text.rstrip("\n").split("\n")) if text else 0


def kib(size: int) -> str:
    return f"{size / 1024:.1f} KiB"


# ---------- freshness of the skill itself ----------

def check_freshness(today: dt.date) -> None:
    heading("Freshness of the skill's rules", first=True)
    skill = os.path.join(SKILL_DIR, "SKILL.md")
    match = re.search(r"^---\n(.*?)\n---", read(skill), re.S) if os.path.exists(skill) else None
    reviewed = re.search(r"^\s+reviewed:\s*['\"]?(\d{4}-\d{2}-\d{2})", match.group(1), re.M) if match else None
    if not reviewed:
        warn("SKILL.md has no metadata.reviewed: the date of the last source check is unknown")
        return
    date = dt.date.fromisoformat(reviewed.group(1))
    sources = os.path.join(SKILL_DIR, "references", "SOURCES.md")
    if os.path.exists(sources):
        # The oldest "Checked" date counts: a partial recheck must not hide an old row.
        checked = re.findall(r"^\|\s*S\d+\s*\|[^|]*\|[^|]*\|\s*(\d{4}-\d{2}-\d{2})\s*\|", read(sources), re.M)
        date = min([date] + [dt.date.fromisoformat(d) for d in checked])
    age = (today - date).days
    if age >= STALE_DAYS:
        warnings.append("stale")
        print(f"  ⚠️ the skill's rules date from {date}: recheck the sources ({age} days, {sources})")
    else:
        ok(f"the skill's rules date from {date}, {age} days: fresh (threshold {STALE_DAYS})")


# ---------- discovery ----------

def posix(path: str) -> str:
    # Windows paths come back with backslashes; every comparison below expects forward slashes.
    return path.replace(os.sep, "/") if os.sep != "/" else path


def list_files(root: str) -> list[str]:
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root,
                             capture_output=True, check=True).stdout.decode("utf-8", "replace")
        return sorted({p for p in out.split("\0") if p})
    except (OSError, subprocess.CalledProcessError):
        found = []
        for current, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            found += [posix(os.path.relpath(os.path.join(current, f), root)) for f in files]
        return sorted(found)


def all_dirs(files: list[str]) -> set[str]:
    dirs = {"."}
    for path in files:
        current = os.path.dirname(path)
        while current:
            dirs.add(current)
            current = os.path.dirname(current)
    return dirs


def local_files(root: str, dirs: set[str]) -> list[str]:
    # CLAUDE.local.md is usually git-ignored, so git ls-files never lists it; look on disk.
    return sorted(posix(os.path.normpath(os.path.join(d, "CLAUDE.local.md"))) for d in dirs
                  if os.path.isfile(os.path.join(root, d, "CLAUDE.local.md")))


CLIENT_NAMES = ("Claude Code", "Codex", "Grok Build (Cursor)", "GitHub Copilot", "Gemini CLI", "Qwen Code",
                "Devin Local (Windsurf)", "Junie", "Zed", "OpenCode", "Pi", "Amp", "Aider")


def client_words(name: str) -> list[str]:
    return re.findall(r"\w+", name.lower())


def match_clients(word: str) -> list[str]:
    # A full name, any word of it ("cursor", "copilot", "windsurf") or its first word with more after it
    # ("claude code cli"), case ignored. score.py, canonical(), applies the same rule.
    words = client_words(word)
    return [n for n in CLIENT_NAMES
            if words and (set(words) <= set(client_words(n)) or client_words(n)[0] == words[0])]


def named_clients(value: str) -> dict[str, list[str]]:
    # --clients takes the team's answer, in the names the skill uses (SKILL.md, CLIENTS.md).
    # A bad answer raises ValueError: main() turns it into a usage error with code 2 before any section is printed.
    chosen: dict[str, list[str]] = {}
    if value.strip().lower() == "all":
        return {name: ["all clients"] for name in CLIENT_NAMES}
    known = f"known: {', '.join(CLIENT_NAMES)} or all"
    for word in (w.strip().lower() for w in value.split(",") if w.strip()):
        match = match_clients(word)
        if not match:
            raise ValueError(f"--clients: unknown client \"{word}\"; {known}")
        if len(match) > 1:
            raise ValueError(f"--clients: \"{word}\" fits several clients: {', '.join(match)}; name it in full")
        chosen[match[0]] = ["named by the team"]
    if not chosen:
        raise ValueError(f"--clients: the list is empty; {known}")
    return chosen


def detect_clients(root: str, files: list[str]) -> dict[str, list[str]]:
    exists = lambda rel: os.path.lexists(os.path.join(root, rel))  # noqa: E731
    names = {os.path.basename(f) for f in files}
    signals = {
        "Claude Code": [p for p in (".claude", ".mcp.json") if exists(p)]
        + [n for n in ("CLAUDE.md", "CLAUDE.local.md") if n in names],
        # AGENTS.md is Codex's own file but most clients read it too: a candidate, not proof — ask before the review.
        "Codex": [p for p in (".codex",) if exists(p)] + (["AGENTS.override.md"] if "AGENTS.override.md" in names else [])
        + (["AGENTS.md (a shared standard, so Codex is only a maybe)"] if "AGENTS.md" in names and not exists(".codex") else []),
        "Grok Build (Cursor)": [p for p in (".cursor", ".cursorrules", ".grok") if exists(p)],
        "GitHub Copilot": [p for p in (".github/copilot-instructions.md", ".github/instructions") if exists(p)],
        "Gemini CLI": [p for p in (".gemini", "GEMINI.md") if exists(p)],
        "Qwen Code": [p for p in (".qwen", "QWEN.md") if exists(p)],
        "Devin Local (Windsurf)": [p for p in (".windsurf", ".windsurfrules", ".devin", "AGENTS.local.md") if exists(p)],
        "Junie": [p for p in (".junie",) if exists(p)],
        "Zed": [p for p in (".zed", ".rules") if exists(p)],
        "OpenCode": [p for p in ("opencode.json", ".opencode") if exists(p)],
        "Pi": [p for p in (".pi",) if exists(p)],
        "Amp": [p for p in (".amp",) if exists(p)],
        "Aider": [p for p in (".aider.conf.yml",) if exists(p)],
    }
    return {client: evidence for client, evidence in signals.items() if evidence}


# ---------- markdown scanning ----------

FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`([^`\n]+)`")
MD_LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
AT_IMPORT = re.compile(r"(?:^|\s)@([~./\w][^\s`)\]]*)")


def split_fences(text: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    prose, code, inside = [], [], False
    for number, line in enumerate(text.split("\n"), 1):
        if FENCE.match(line):
            inside = not inside
            continue
        (code if inside else prose).append((number, line))
    return prose, code


def looks_like_path(token: str) -> bool:
    if any(ch in token for ch in "<>*{}$|:'\"") or " " in token or token.startswith(("-", "/", "~", "@", "http")):
        return False
    if re.search(r"YYYY|\.\.\.", token):
        return False
    return "/" in token.rstrip("/")


def resolve(token: str, bases: list[str]) -> bool:
    token = token.split("#")[0].split("?")[0].rstrip(".,;")
    if not token:
        return True
    return any(os.path.lexists(os.path.normpath(os.path.join(base, token))) for base in bases)


def path_bases(directory: str, root: str) -> list[str]:
    # A backticked path is written relative to its file, an ancestor or a src/ folder; the text does not say which.
    bases, current = [], directory
    while True:
        bases += [current, os.path.join(current, "src")]
        if current == root or os.path.dirname(current) == current:
            return bases
        current = os.path.dirname(current)


def existing_depth(base: str, segments: list[str]) -> int:
    # Case-sensitive on purpose: macOS would match `tools/list` against a `Tools/` folder.
    depth, current = 0, base
    for segment in segments:
        if not os.path.isdir(current) or segment not in os.listdir(current):
            break
        depth, current = depth + 1, os.path.join(current, segment)
    return depth


def is_stale_path(token: str, bases: list[str], root: str) -> bool:
    if resolve(token, bases):
        return False
    segments = [s for s in token.split("/") if s and s != "."]
    near = set(bases[:2])
    anchors = [b for b in bases if existing_depth(b, segments) >= (1 if b in near else 2)]
    if not anchors:
        return False  # not a path here: a lint rule, an API method, a path inside a sibling package
    candidate = os.path.relpath(os.path.join(anchors[0], token.rstrip("/")), root)
    try:
        ignored = subprocess.run(["git", "check-ignore", "-q", candidate], cwd=root, capture_output=True)
    except OSError:
        return True  # no git: report the path as a guess rather than drop it
    return ignored.returncode != 0


FILE_EXTENSION = re.compile(r"\.[a-z][a-z0-9]{0,7}$")
DOMAIN = re.compile(r"^[^.].*\.[a-z]{2,}$")
PLACEHOLDER = re.compile(r"<[^<>\s]*>")


def missing_top(token: str, bases: list[str]) -> str | None:
    # The first folder of the path exists under no base: is_stale_path has no anchor and stays silent.
    segments = [s for s in token.split("/") if s and s != "."]
    if not segments or segments[0] == ".." or len(segments) < 2 and not token.endswith("/") or DOMAIN.match(segments[0]):
        return None
    return None if any(existing_depth(b, segments) for b in bases) else segments[0]


def folder_ignored(folder: str, root: str) -> bool:
    try:
        return subprocess.run(["git", "check-ignore", "-q", folder + "/"], cwd=root, capture_output=True).returncode == 0
    except OSError:
        return False


def make_targets(root: str) -> set[str] | None:
    roots = [os.path.join(root, n) for n in ("GNUmakefile", "makefile", "Makefile") if os.path.isfile(os.path.join(root, n))]
    if not roots:
        return None
    targets, queue, seen = set(), list(roots), set()
    while queue:
        path = queue.pop()
        if path in seen or not os.path.isfile(path):
            continue
        seen.add(path)
        for line in read(path).split("\n"):
            include = re.match(r"^-?include\s+(.+)$", line)
            if include:
                for part in include.group(1).split():
                    queue += glob.glob(os.path.join(root, part))
                continue
            phony = re.match(r"^\.PHONY\s*:\s*(.+)$", line)
            if phony:
                targets.update(phony.group(1).split())
                continue
            rule = re.match(r"^([^\s:#=\t][^:=]*?)\s*::?(?!=)", line)
            if rule:
                targets.update(t for t in rule.group(1).split() if "$" not in t and "%" not in t)
    return targets


MAKE_OTHER_FILE = ("-C", "-f", "--directory", "--file", "--makefile")
MAKE_OPTION_ARG = ("-I", "-o", "-W", "--include-dir", "--old-file", "--assume-old", "--what-if", "--new-file",
                   "--assume-new", "-j", "--jobs", "-l", "--load-average")


def make_goal(command: str) -> str | None:
    """The first goal of `make …`; None when there is none or the command runs another makefile (-C dir, -f file)."""
    words = command.split()
    if not words or words[0] != "make":
        return None
    index = 1
    while index < len(words):
        word = words[index].rstrip(";,\\")
        if word.startswith(MAKE_OTHER_FILE):
            return None  # its targets live in another Makefile
        if word in MAKE_OPTION_ARG:
            # `-j 8`, `-I dir`: the option takes the next word; `-j` alone takes none.
            nxt = words[index + 1] if index + 1 < len(words) else ""
            index += 2 if word not in ("-j", "--jobs", "-l", "--load-average") or nxt.isdigit() else 1
            continue
        if word.startswith("-") or "=" in word:
            index += 1  # a flag or a variable: `make -s VERBOSE=1 test`
            continue
        return word if re.match(r"^[A-Za-z0-9][\w.-]*$", word) else None
    return None


def plausible_path(token: str, dir_names: set[str]) -> bool:
    # `import/order` or `tools/list` is not a path: a path ends in a file name or a slash, or starts at a known folder.
    segments = [s for s in token.split("/") if s and s != "."]
    return len(segments) >= 2 and (token.endswith("/") or bool(FILE_EXTENSION.search(segments[-1]))
                                   or segments[0] in dir_names)


# Russian words here and in JOB_WORD, COUNT_WORDS and COUNT_UNITS are deliberate: files in Russian get the same checks.
# A line that sends the agent to read a file, not one that only names it (a table of frozen files, a path to edit).
READ_CUE = re.compile(r"\b(read|see|refer to|details? (?:are )?in|described in|follow)\b|читай|прочти|смотри|\bсм\.|подробн|описан",
                      re.I)


def note_target(full: str, root: str, big_targets: dict[str, tuple[int, str]], where: str = "") -> None:
    """where: `file:line` of a mention without a reading cue; empty for a markdown link or a line that says to read it."""
    if not full.endswith(TEXT_EXTENSIONS) or not os.path.isfile(full):
        return
    if not os.path.realpath(full).startswith(os.path.realpath(root) + os.sep):
        return
    if os.path.basename(full) in INSTRUCTION_NAMES:
        return
    chars = len(read(full))
    if chars > POINTER_TARGET_LIMIT:
        rel = posix(os.path.relpath(full, root))
        known = big_targets.get(rel)
        # One link or reading cue makes the file a pointer target; otherwise the first mention is kept.
        big_targets[rel] = (chars, where if not known else ("" if not (known[1] and where) else known[1]))


def git_value(root: str, *args: str) -> str | None:
    try:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.decode("utf-8", "replace").strip() if done.returncode == 0 else None


def check_history(root: str) -> None:
    # The review takes one thing from history: the commit that deleted a path (deleted_by). Search by content
    # or by commit message changed no verdict in 45 runs; in a blob-less clone it stalls on fetches.
    heading("Edit history")
    if git_value(root, "rev-parse", "--is-inside-work-tree") != "true":
        info("not a git repository: the commit that deleted a path cannot be found, so a missing path stays a guess")
        return
    if git_value(root, "rev-parse", "--is-shallow-repository") == "true":
        info("shallow clone: the commit that deleted an old path may be missing; a path without a commit stays a guess")
        return
    ok("commits that deleted paths can be searched")


def deleted_by(root: str, token: str) -> str | None:
    # A path removed from the tree still has a commit that deleted it: that turns a guess into a fact.
    # Trees only: rename detection may read blobs, and a blob-less clone would fetch each one from the server.
    token = token.strip("/")
    try:
        out = subprocess.run(["git", "log", "-1", "--diff-filter=D", "--no-renames", "--format=%h %cs", "--",
                              f":(glob)**/{token}", f":(glob)**/{token}/**"],
                             cwd=root, capture_output=True, timeout=20,
                             env=dict(os.environ, GIT_NO_LAZY_FETCH="1")).stdout.decode("utf-8", "replace").strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return out or None


def nowhere(token: str, tree: set[str]) -> bool:
    # A relative fragment (`Validation/Orders`, `overrides/app.yaml`) may sit anywhere; check that some path ends with it.
    return token.strip("/") not in tree and elsewhere(token, tree) is None


def elsewhere(token: str, tree: set[str]) -> str | None:
    # The shortest path that ends with the fragment: `src/Product/Storage/Sql/Postgres` for `Sql/Postgres/`.
    tail = "/" + token.strip("/")
    return min((p for p in tree if p.endswith(tail)), key=len, default=None)


def stale(rel: str, number: int, token: str, root: str, why: str, tree: set[str]) -> None:
    # A commit that deleted one file under `Sql/Postgres/` does not make the folder gone: it may live deeper.
    other = elsewhere(token, tree)
    commit = None if other else deleted_by(root, token)
    if other:
        warn(f"{rel}:{number} path `{token}` not found from the file, but `{other}/` exists: write the path from the root?", GUESS)
    elif commit:
        warn(f"{rel}:{number} path `{token}` was deleted by commit {commit}")
    else:
        warn(f"{rel}:{number} path `{token}` not found: {why}", GUESS)


def check_references(path: str, root: str, targets: set[str] | None, dir_names: set[str],
                     tree: set[str], big_targets: dict[str, tuple[int, str]]) -> None:
    rel = os.path.relpath(path, root)
    base_dir = os.path.dirname(path)
    bases = path_bases(base_dir, root)
    text = read(path)
    prose, code = split_fences(text)
    missing: dict[str, list[tuple[int, str]]] = {}
    for number, line in prose:
        for target in MD_LINK.findall(INLINE_CODE.sub("", line)):
            if re.match(r"^([a-z][\w+.-]*:|#|//)", target, re.I) or "<" in target or "${" in target:
                continue
            if not resolve(target, [base_dir]):
                fail(f"{rel}:{number} broken link ({target})")
            else:
                note_target(os.path.normpath(os.path.join(base_dir, target.split("#")[0])), root, big_targets)
        for token in INLINE_CODE.findall(line):
            # `kustomization/<svc>/` still names its first folder; only that part is checked for a placeholder path.
            probe = PLACEHOLDER.sub("x", token)
            if not looks_like_path(probe) and not (probe.endswith("/") and looks_like_path(probe + "x")):
                continue
            if probe == token and is_stale_path(token, bases, root):
                stale(rel, number, token, root, "moved or deleted?", tree)
            elif not resolve(probe, bases):
                folder = missing_top(probe, bases)
                if folder and folder not in dir_names:
                    missing.setdefault(folder, []).append((number, probe))
                elif probe == token and nowhere(token, tree) and plausible_path(token, dir_names):
                    stale(rel, number, token, root, "no such path anywhere in the repository", tree)
            else:
                for base in bases:
                    full = os.path.normpath(os.path.join(base, token))
                    if os.path.isfile(full):
                        note_target(full, root, big_targets, "" if READ_CUE.search(line) else f"{rel}:{number}")
                        break
        if os.path.basename(path) in INSTRUCTION_NAMES:
            for token in AT_IMPORT.findall(INLINE_CODE.sub("", line)):
                # In AGENTS.md an @-word is often a package scope (`@org/pkg`); count only tokens with an extension.
                # The full stop of a sentence is not one: "on @tanstack/react-query." names a package.
                token = token.rstrip(".,;:!?")
                path_like = "." in os.path.basename(token) if os.path.basename(path).startswith("AGENTS") else ("/" in token or "." in token)
                if path_like and not resolve(token, [base_dir]):
                    warn(f"{rel}:{number} @-import {token} not found: Claude Code will skip it silently", GUESS)
    for folder, hits in missing.items():
        numbers = sorted({n for n, _ in hits})
        # A removed layout is described on several lines. One mention is history, a runtime path or another repo;
        # a folder found deeper in the tree is a relative fragment (`overrides/` under `deploy/`);
        # a lint rule or an API method (`import/order`, `tools/list`) has no file extension and no trailing slash.
        if len(numbers) < 2 or folder in dir_names or folder_ignored(folder, root):
            continue
        if not any(t.endswith("/") or FILE_EXTENSION.search(t.rstrip("/").split("/")[-1]) for _, t in hits):
            continue
        lines = ", ".join(str(n) for n in numbers[:8])
        commit = deleted_by(root, folder)
        if commit:
            warn(f"{rel}:{hits[0][0]} folder `{folder}/` is gone, deleted by commit {commit}; references to it: {len(hits)}, "
                 f"lines {lines}")
        else:
            warn(f"{rel}:{hits[0][0]} folder `{folder}/` does not exist, references to it: {len(hits)}, lines {lines}: "
                 f"moved, deleted or a path in another repository?", GUESS)
    if targets is None:
        return
    commands = [(n, t) for n, l in prose for t in INLINE_CODE.findall(l)] + [(n, l.strip()) for n, l in code]
    for number, command in commands:
        goal = make_goal(command)
        if goal and goal not in targets:
            warn(f"{rel}:{number} `make {goal}`: the Makefile has no such target", GUESS)


CI_KEYWORDS = {"stages", "variables", "include", "default", "workflow", "image", "services", "before_script",
               "after_script", "cache", "spec", "on", "name", "env", "permissions", "concurrency", "defaults", "jobs"}
JOB_WORD = re.compile(r"джоб|\bjob", re.I)
JOB_TOKEN = re.compile(r"^[A-Za-z0-9][\w.:-]{1,}[\w-]$")


def ci_jobs(root: str) -> tuple[set[str], bool] | None:
    files = [os.path.join(root, ".gitlab-ci.yml")] + glob.glob(os.path.join(root, ".gitlab", "**", "*.yml"), recursive=True) \
        + glob.glob(os.path.join(root, ".github", "workflows", "*.y*ml"))
    files = [f for f in files if os.path.isfile(f)]
    if not files:
        return None
    jobs, external = set(), False
    for path in files:
        github = os.sep + "workflows" + os.sep in path
        in_jobs = False
        for line in read(path).split("\n"):
            if re.match(r"^\s*-?\s*(component|project|remote|template)\s*:", line):
                external = True
            if github:
                if re.match(r"^jobs\s*:", line):
                    in_jobs = True
                elif re.match(r"^\S", line):
                    in_jobs = False
                found = re.match(r"^  ([\w.-]+)\s*:", line) if in_jobs else None
            else:
                found = re.match(r"^\.?([\w.:/-]+)\s*:", line)
            if found and found.group(1) not in CI_KEYWORDS:
                jobs.add(found.group(1))
    return jobs, external


def check_ci_jobs(root: str, instruction: list[str]) -> None:
    known = ci_jobs(root)
    if known is None:
        return
    jobs, external = known
    for rel in instruction:
        path = os.path.join(root, rel)
        if os.path.islink(path) or not os.path.isfile(path):
            continue
        prose, _ = split_fences(read(path))
        for number, line in prose:
            if not JOB_WORD.search(line):
                continue
            words = [m.start() for m in JOB_WORD.finditer(line)]
            for found in INLINE_CODE.finditer(line):
                token = found.group(1)
                # Only a name right next to "job" is a job name; CI variables (ALL_CAPS) are not.
                near = any(abs(w - found.start()) <= 30 or abs(w - found.end()) <= 30 for w in words)
                # A one-word token next to "job" is usually a tool (`curl`, `bash`); job names carry - _ or :.
                if near and JOB_TOKEN.match(token) and re.search(r"[-_:]", token) \
                        and not re.match(r"^[A-Z0-9_]+$", token) \
                        and token not in jobs and "." not in token:
                    tail = " or defined in an included template" if external else ""
                    warn(f"{rel}:{number} CI has no job `{token}`: renamed, deleted{tail}?", GUESS)


IDENTIFIER = re.compile(r"^[A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+$")
# For the plan only: any one-word name — CamelCase, camelCase, kebab-case, snake_case. Absent from the repo,
# it is renamed, deleted or external, and wants a search of the tree (SKILL.md 2a.3.5).
PLAN_NAME = re.compile(r"^(?:[A-Z][a-z0-9]+(?:[A-Z][A-Za-z0-9]*)+|[a-z][a-z0-9]*(?:[A-Z][a-z0-9]*)+"
                       r"|[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+|_?[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+)$")


MR_REF = re.compile(r"(?<![\w!])(![0-9]{3,})\b")


def check_identifiers(root: str, instruction: list[str], files: list[str]) -> dict[str, list[tuple[str, int]]]:
    # A CamelCase name in backticks (class, test, enum, file) should occur in code, config or a file name.
    # Returns, for the plan, every one-word name absent from the repo, by file.
    places: dict[str, tuple[str, int]] = {}
    for rel in instruction:
        path = os.path.join(root, rel)
        if os.path.islink(path) or not os.path.isfile(path):
            continue
        prose, _ = split_fences(read(path))
        for number, line in prose:
            for found in INLINE_CODE.finditer(line):
                token = found.group(1).strip()
                if IDENTIFIER.match(token) or (len(token) >= 4 and PLAN_NAME.match(token)):
                    places.setdefault(token, (rel, number))
    absent: dict[str, list[tuple[str, int]]] = {}
    # "until !12345 is rolled out": a merge request of another repo is an external fact, the code does not have it.
    for rel in instruction:
        path = os.path.join(root, rel)
        if os.path.isfile(path) and not os.path.islink(path):
            for number, line in split_fences(read(path))[0]:
                for token in MR_REF.findall(line):
                    absent.setdefault(rel, []).append((token, number))
    if not places:
        return absent
    # Plans and docs repeat names long after the code dropped them: only code and config count.
    excluded = [":(exclude,glob)**/*.md", ":(exclude,glob)**/*.mdx", ":(exclude,glob)**/*.txt"]
    try:
        done = subprocess.run(["git", "grep", "-I", "-h", "-o", "-w", "-F", "--no-color",
                               *[arg for token in places for arg in ("-e", token)], "--", ".", *excluded],
                              cwd=root, capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        info("class names in backticks were not checked: git grep did not run")
        return absent
    if done.returncode not in (0, 1):
        info("class names in backticks were not checked: git grep did not run")
        return absent
    seen = set(done.stdout.decode("utf-8", "replace").split())
    # A name may be a file with no declaration of that name inside (`OrderClone.cs` may hold `OrderOperations.Clone`).
    seen |= {os.path.splitext(os.path.basename(f))[0] for f in files if not f.endswith(TEXT_EXTENSIONS)}
    seen |= {os.path.basename(d) for d in all_dirs(files)}  # `permissions-help-article` is a skill folder
    for token, (rel, number) in places.items():
        if token in seen:
            continue
        absent.setdefault(rel, []).append((token, number))
        if IDENTIFIER.match(token):
            warn(f"{rel}:{number} name `{token}` is not in code, configs or file names: renamed, deleted or external?", GUESS)
    return {rel: sorted(names, key=lambda item: item[1]) for rel, names in absent.items()}


COUNT_WORDS = ("три|четыре|пять|шесть|семь|восемь|девять|десять|одиннадцать|двенадцать"
               "|three|four|five|six|seven|eight|nine|ten|eleven|twelve")
COUNT_UNITS = (r"(?:[kmg]i?b|b|ms|s|sec|min|h|d|%|[кмг]б|байт\w*|мс|сек\w*|мин\w*|час\w*|дн\w*|д|ч|lines?|строк\w*"
               r"|minutes?|seconds?|hours?|days?|weeks?|недел\w*|bytes?|times?|раз\w*|percent|процент\w*|px|pt)\b")
# "eight validators", "Three build images", "10 variants": a count the agent recounts in code (2a.3.1).
# Two is left out: "two fixes", "in two releases" are prose far more often than a count.
COUNT = re.compile(rf"(?i)(?<![\w.,-])(?:{COUNT_WORDS}|[3-9]|[1-9]\d{{1,2}})\s+(?!{COUNT_UNITS})[^\W\d_]{{3,}}")
NUMBER_LIST = re.compile(r"\d[\d\s,]*(?:,|\bи|\band|\bor|\bили)\s*$")  # "rules 12 and 13 start"


def counts_claimed(line: str) -> bool:
    prose = INLINE_CODE.sub("", line)
    return any(not NUMBER_LIST.search(prose[:found.start()]) for found in COUNT.finditer(prose))


def key_lines(rel: str, text: str, names: list[tuple[str, int]]) -> tuple[list[tuple[str, list[int]]], list[int], int]:
    """SKILL.md 2a.3.4: a file over LINE_LIMIT lines is checked on these lines, the same in every run.
    Returns the groups of key lines (a line goes to its first group), the sample and the count of the rest."""
    lines = text.split("\n")
    checkable = checkable_numbers(text)
    found = sorted({int(m.group(1)) for message in errors + warnings
                    for m in [re.match(rf"{re.escape(rel)}:(\d+)\b", message)] if m})
    counts = [n for n in checkable if counts_claimed(lines[n - 1])]
    top = [n for n in checkable if n in set([i for i, line in enumerate(lines, 1) if line.strip()][:TOP_LINES])]
    # A finding about a name is the name's line of the plan; a count is its own claim even on a finding's line
    # (`AGENTS.md:255`: the path is dead and "eight" is nine). The top of the file adds only lines not named yet.
    taken = {n for _token, n in names}
    groups = []
    for title, numbers in (("script findings", [n for n in found if n not in taken]), ("counts", counts),
                           ("top of the file", [n for n in top if n not in taken | set(found) | set(counts)])):
        taken |= set(numbers)
        if numbers:
            groups.append((title, numbers))
    rest = [n for n in checkable if n not in taken]
    # By the line's own text: the same lines while the file is unchanged, and edits elsewhere keep them.
    sample = sorted(sorted(rest, key=lambda n: (hashlib.sha1(lines[n - 1].strip().encode("utf-8")).hexdigest(), n))[:SAMPLE_SIZE])
    return groups, sample, len(rest) - len(sample)


def print_plan(root: str, plan_files: list[str], absent: dict[str, list[tuple[str, int]]]) -> None:
    # SKILL.md 2a.3.4: the plan names what to check, so every run checks the same; the agent fills each "?" in its journal.
    heading('Review plan: replace each "?" with ✓, ✗ or "external" as you go; add external names that have no backticks')
    for rel in plan_files:
        text = read(os.path.join(root, rel))
        names = absent.get(rel, [])
        total = checkable_lines(text)
        if count_lines(text) <= LINE_LIMIT:
            print(f"  [ ] {rel}: R1 … R17 · checkable lines {total}" + (", check every one" if total else ""))
        else:
            groups, sample, rest = key_lines(rel, text, names)
            keys = len({number for _token, number in names} | {n for _title, numbers in groups for n in numbers})
            print(f"  [ ] {rel}: R1 … R17 · checkable lines {total}: check {keys} key lines and a sample of {len(sample)}, "
                  f"leave the other {rest}; before the report, record the lines numbered below in the journal")
        for token, number in names:
            print(f"      `{token}` (line {number}), not in the repo: ?")
        if count_lines(text) > LINE_LIMIT:
            for title, numbers in groups + [("sample", sample)]:
                print(f"      {title}: " + " · ".join(f"{n} ?" for n in numbers))


AUTHOR_PATH = re.compile(r"(/Users/[^/\s`'\"<>)]+|/home/[^/\s`'\"<>)]+|[A-Za-z]:\\+Users\\+[^\\\s`'\"<>)]+)")
SECRET_PATTERNS = [
    re.compile(r"\b(ghp|gho|ghs|ghu)_[A-Za-z0-9]{30,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}"),
    re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bsk-(ant-)?[A-Za-z0-9_-]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]
SECRET_ASSIGNMENT = re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\s*[:=]\s*['\"]?([^\s'\"`$<{]{8,})")


def mask(value: str) -> str:
    return value[:4] + "…"


def check_portability(path: str, root: str) -> None:
    rel = os.path.relpath(path, root)
    for number, line in enumerate(read(path).split("\n"), 1):
        for found in AUTHOR_PATH.findall(line):
            warn(f"{rel}:{number} absolute path of the author `{found}…`: teammates and CI do not have it, write it from the repo root", GUESS)
        strong = [found for pattern in SECRET_PATTERNS for found in pattern.finditer(line)]
        for found in strong:
            fail(f"{rel}:{number} looks like a secret ({mask(found.group(0))}): remove it from the file and revoke it")
        for found in [] if strong else SECRET_ASSIGNMENT.finditer(line):
            warn(f"{rel}:{number} {found.group(1)} with a value ({mask(found.group(2))}): a secret or an example?", GUESS)


# ---------- checks ----------

# A line to check against the repo (SKILL.md 2a.3.4): a code span, a digit, a path or a CamelCase name.
CHECKABLE = re.compile(r"`[^`\n]+`|\d|[\w.-]+/[\w.-]+|\b[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*")
NUMBERING = re.compile(r"^\s*(?:#+\s*|[-*+>]\s+)*(?:\d+[.)]\s+)?")


def checkable_numbers(text: str) -> list[int]:
    # "Checkable lines" and the key lines come from here, so every run counts the same lines.
    return [number for number, line in enumerate(text.split("\n"), 1)
            if line.strip() and not FENCE.match(line) and CHECKABLE.search(NUMBERING.sub("", line, count=1))]


def checkable_lines(text: str) -> int:
    return len(checkable_numbers(text))


def describe(root: str, rel: str) -> str:
    path = os.path.join(root, rel)
    if os.path.islink(path):
        target = os.readlink(path)
        return f"symlink → {target}" + ("" if os.path.exists(path) else " (broken)")
    text = read(path)
    return f"lines: {count_lines(text)}, {kib(len(text.encode('utf-8')))}, checkable lines: {checkable_lines(text)}"


def check_root(root: str) -> str | None:
    heading("Root file")
    for name in ("AGENTS.md", "CLAUDE.md", ".claude/AGENTS.md", ".claude/CLAUDE.md"):
        path = os.path.join(root, name)
        if os.path.isfile(path) and not os.path.islink(path):
            ok(f"original: {name}")
            agents = os.path.join(root, "AGENTS.md")
            if name.endswith("CLAUDE.md") and os.path.islink(agents) and os.path.realpath(agents) == os.path.realpath(path):
                info(f"AGENTS.md is a symlink to {name}: the other clients read the same text")
            elif name.endswith("CLAUDE.md"):
                info(f"the root has only {name}: Codex, Gemini CLI and Copilot in IDEs do not read it; consider moving it to AGENTS.md")
            elif name.startswith(".claude/"):
                info(f"only Claude Code reads {name}: other clients need an AGENTS.md in the root")
            return path
    for name in ("GEMINI.md", "QWEN.md", ".cursorrules", ".github/copilot-instructions.md"):
        path = os.path.join(root, name)
        if os.path.isfile(path):
            warn(f"original: {name}, read by one client: move the shared rules to AGENTS.md and keep only that client's lines here")
            return path
    fail("the root has no instruction file: no AGENTS.md, CLAUDE.md, GEMINI.md or QWEN.md")
    return None


def has_paths(path: str) -> bool:
    match = re.match(r"^---\n(.*?)\n---", read(path), re.S)
    return bool(match and re.search(r"^paths\s*:", match.group(1), re.M))


def imports_of(path: str, root: str) -> list[str]:
    prose, _ = split_fences(read(path))
    found = []
    for _, line in prose:
        for token in AT_IMPORT.findall(INLINE_CODE.sub("", line)):
            target = os.path.normpath(os.path.join(os.path.dirname(path), os.path.expanduser(token)))
            if os.path.isfile(target) and os.path.realpath(target).startswith(os.path.realpath(root) + os.sep):
                found.append(posix(os.path.relpath(target, root)))
    return found


def imports_agents(path: str, agents: str, root: str) -> bool:
    return any(os.path.realpath(os.path.join(root, t)) == os.path.realpath(agents) for t in imports_of(path, root))


HEADING = re.compile(r"^\s{0,3}#{1,6}(\s|$)")


def own_lines(text: str) -> list[str]:
    # A pointer CLAUDE.md: a heading and the line that names AGENTS.md are not text of its own.
    return [line for line in text.split("\n") if line.strip() and "AGENTS.md" not in line and not HEADING.match(line)]


def startup_files(root: str) -> list[str]:
    # A session from the root gets the CLAUDE.md files there, or AGENTS.md without them, plus every @-import, recursively.
    starts = [n for n in ("CLAUDE.md", ".claude/CLAUDE.md") if os.path.isfile(os.path.join(root, n))]
    if not starts and os.path.isfile(os.path.join(root, "AGENTS.md")):
        starts = ["AGENTS.md"]
    loaded, seen, queue = [], set(), [(rel, 0) for rel in starts]
    while queue:
        rel, hops = queue.pop(0)
        real = os.path.realpath(os.path.join(root, rel))
        if real in seen:
            continue
        seen.add(real)
        loaded.append(rel)
        if hops < IMPORT_HOPS:
            queue += [(target, hops + 1) for target in imports_of(os.path.join(root, rel), root)]
    return loaded


def check_sizes(root: str, shared: list[str], personal: list[str], rules: list[str]) -> None:
    heading(f"File sizes (R10: ≤{LINE_LIMIT} lines per file; Claude Code: ≤{CHARS_SHOWN} characters per file with a 200K window)")
    within_lines, within_rules = 0, 0
    # A rule in .claude/rules/ is an instruction file too: R10 holds it to the same 200 lines.
    for rel in shared + personal + rules:
        path = os.path.join(root, rel)
        if os.path.islink(path) or not os.path.isfile(path) \
                or os.path.basename(rel) not in INSTRUCTION_NAMES and rel not in rules:
            continue
        lines = count_lines(read(path))
        if lines > LINE_LIMIT:
            fail(f"{rel}: lines {lines}, limit {LINE_LIMIT}: move branches out to files behind pointers")
        elif rel in rules:
            within_rules += 1
        elif os.path.dirname(rel) == "":
            ok(f"{rel}: lines {lines}")
        else:
            within_lines += 1
    if within_lines:
        ok(f"nested files within the limit: {within_lines}")
    if within_rules:
        ok(f".claude/rules/ files within the limit: {within_rules}")
    loaded = startup_files(root)
    if len([rel for rel in loaded if own_lines(read(os.path.join(root, rel)))]) > 1:
        total = sum(count_lines(read(os.path.join(root, rel))) for rel in loaded)
        (warn if total > LINE_LIMIT else ok)(f"{' + '.join(loaded)}: Claude Code loads them together at start, lines {total}")
    # Claude Code truncates on-demand files over the limit and warns about start-up files over it.
    entries: list[tuple[str, bool]] = []
    for rel in shared + personal:
        if os.path.basename(rel).startswith("CLAUDE"):
            entries.append((rel, os.path.dirname(rel) not in ("", ".claude")))
    for rel in rules:
        entries.append((rel, not rel.startswith(".claude/rules/") or has_paths(os.path.join(root, rel))))
    # Claude Code expands @-imports in AGENTS.md too; the imported file loads with the importing one.
    sources = entries + [(rel, os.path.dirname(rel) not in ("", ".claude")) for rel in shared if rel.endswith("AGENTS.md")]
    for rel, on_demand in sources:
        if rel.endswith(("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")) and os.path.isfile(os.path.join(root, rel)):
            entries += [(target, on_demand) for target in imports_of(os.path.join(root, rel), root)]
    covered, seen, before = set(), set(), len(errors) + len(warnings)
    for rel, on_demand in entries:
        path = os.path.join(root, rel)
        key = (os.path.realpath(path), on_demand)
        if key in seen or not os.path.isfile(path):
            continue
        seen.add(key)
        covered.add(os.path.realpath(path))
        chars = len(read(path))
        if chars <= CLAUDE_CHAR_LIMIT:
            continue
        if on_demand:
            fail(f"{rel}: characters {chars}: Claude Code gets only the beginning of the file, the end is lost")
        else:
            warn(f"{rel}: characters {chars}: Claude Code warns at start, the file eats the context")
    for rel in shared:
        path = os.path.join(root, rel)
        if rel.endswith("AGENTS.md") and os.path.realpath(path) not in covered and len(read(path)) > CLAUDE_CHAR_LIMIT:
            fail(f"{rel}: characters {len(read(path))}, the skill's limit is {CHARS_SHOWN} per file (R10); "
                 f"the documentation does not say what Claude Code does with such an AGENTS.md")
    if len(errors) + len(warnings) == before:
        ok(f"no Claude Code file is over {CHARS_SHOWN} characters")


TOML_KEY = re.compile(r"^\s*project_doc_max_bytes\s*=\s*(\d[\d_]*)\s*(#.*)?$")


def codex_limit(root: str, directory: str) -> tuple[int, str]:
    # Codex loads every .codex/config.toml from the project root to the working folder; the closest wins,
    # and only in a trusted project. A key inside a [table] is not the top-level setting.
    limit, source, parts, current = CODEX_CHAIN_LIMIT, "by default", [], directory
    while True:
        parts.insert(0, current)
        if current == ".":
            break
        current = os.path.dirname(current) or "."
    for part in parts:
        path = os.path.join(root, part, ".codex", "config.toml")
        if not os.path.isfile(path):
            continue
        for line in read(path).split("\n"):
            if line.lstrip().startswith("["):
                break
            found = TOML_KEY.match(line)
            if found:
                limit = int(found.group(1).replace("_", ""))
                source = posix(os.path.normpath(os.path.join(part, ".codex", "config.toml")))
    return limit, source


def chain_of(root: str, directory: str) -> list[tuple[str, str]]:
    parts, chain, current = [], [], directory
    while True:
        parts.insert(0, current)
        if current == ".":
            break
        current = os.path.dirname(current) or "."
    for part in parts:
        for name in ("AGENTS.override.md", "AGENTS.md"):
            if os.path.isfile(os.path.join(root, part, name)):
                chain.append((posix(os.path.normpath(os.path.join(part, name))), read(os.path.join(root, part, name))))
                break
    return chain


def budget_bytes(chain: list[tuple[str, str]]) -> int:
    # Codex spends project_doc_max_bytes on file contents only: the "\n\n" it puts between files is free,
    # a whitespace-only file is skipped and costs nothing (S7, agents_md.rs). cut_point counts the same way.
    return sum(len(text.encode("utf-8")) for _, text in chain if text.strip())


def cut_point(chain: list[tuple[str, str]], limit: int) -> str:
    # Codex truncates by bytes: the file on the boundary keeps its head, later files are dropped (S7).
    remaining = limit
    for rel, text in chain:
        if not text.strip():
            continue
        data = text.encode("utf-8")
        if len(data) <= remaining:
            remaining -= len(data)
            continue
        if remaining == 0:
            return f"Codex does not see {rel}"
        seen = count_lines(data[:remaining].decode("utf-8", "ignore"))
        return f"Codex sees lines 1–{seen} of {count_lines(text)} in {rel}"
    return ""


def check_codex_chains(root: str, agents_dirs: list[str], uses_codex: bool) -> None:
    heading("Codex chains (root → folder; the global ~/.codex/AGENTS.md is not counted)")
    if not agents_dirs:
        info("no AGENTS.md: Codex reads only the global instructions")
        return
    if not uses_codex:
        info("the team does not use Codex: R11 does not apply, the lines below are for information only")
    report = fail if uses_codex else info
    rows = []
    for directory in agents_dirs:
        chain = chain_of(root, directory)
        text = "\n\n".join(t for _, t in chain)
        limit, source = codex_limit(root, directory)
        rows.append((budget_bytes(chain), directory, chain, text, limit, source))
    tight = []
    for size, directory, chain, text, limit, source in sorted(rows, key=lambda r: r[0], reverse=True):
        label = f"{directory}/: {kib(size)} ({size} B, files in the chain: {len(chain)}, limit {kib(limit)} {source})"
        if size > limit:
            report(f"{label}: Codex will cut the tail of the chain: {cut_point(chain, limit)}; no files after that. "
                   f"Shorten it or raise project_doc_max_bytes in .codex/config.toml (trusted projects only)")
        elif size > limit * 0.9:
            (warn if uses_codex else info)(f"{label}: over 90% of the limit")
        else:
            ok(label)
        letters = [c for c in text if c.isalpha()]
        after = int(size * (1 - TRANSLATION_BYTES_SAVED))
        if uses_codex and size > limit * 0.9 and after <= limit and letters \
                and cyrillic_share(letters) >= CYRILLIC_LETTERS_SHARE:
            tight.append((size, directory, cyrillic_share(letters), after))
    if tight:
        size, directory, share, after = tight[0]
        info(f"Cyrillic is {share:.0%} of the letters in a chain near the limit: a Cyrillic letter takes 2 bytes in UTF-8, "
             f"and the English text is about {TRANSLATION_BYTES_SAVED:.0%} shorter in bytes ({directory}/ ≈ {kib(after)}, "
             f"within the limit): suggest a translation to the team; it saves no characters or lines, and domain terms and UI strings stay as they are")


def cyrillic_share(letters: list[str]) -> float:
    return sum(1 for c in letters if "\u0400" <= c <= "\u04ff") / len(letters)


def within(child: str, parent: str) -> bool:
    return parent == "." or child == parent or child.startswith(parent + "/")


def markers_above_root(root: str) -> list[str]:
    home, found, current = os.path.expanduser("~"), [], os.path.dirname(root)
    while os.path.dirname(current) != current:  # Claude Code skips the filesystem root
        for name in CLAUDE_MARKERS:
            # ~/.claude/CLAUDE.md is the user file: it loads alongside AGENTS.md and does not count.
            if not (name.startswith(".claude/") and current == home) and os.path.lexists(os.path.join(current, name)):
                found.append(os.path.join(current, name))
        current = os.path.dirname(current)
    return found


def in_claude_dir(directory: str) -> bool:
    return ".claude" in directory.split("/")


def owner_dir(rel: str) -> str:
    # The folder a file speaks for: `pkg/.claude/CLAUDE.md` pairs with `pkg/AGENTS.md`, not with `pkg/.claude/`.
    folder = os.path.dirname(rel)
    if os.path.basename(folder) == ".claude":
        folder = os.path.dirname(folder)
    return folder or "."


def repo_markers(root: str, dirs: set[str]) -> dict[str, list[str]]:
    markers = {}
    for directory in sorted(d for d in dirs if not in_claude_dir(d)):
        present = [posix(os.path.normpath(os.path.join(directory, n))) for n in CLAUDE_MARKERS
                   if os.path.lexists(os.path.join(root, directory, n))]
        if present:
            markers[directory] = present
    return markers


def pair_of(root: str, directory: str) -> str | None:
    for name in ("CLAUDE.md", ".claude/CLAUDE.md"):
        if os.path.lexists(os.path.join(root, directory, name)):
            return os.path.join(root, directory, name)
    return None


def check_pair(root: str, directory: str, path: str, serves_claude: bool = True) -> None:
    # Without Claude Code among the clients R15 does not apply: every finding below is for information only.
    bad = fail if serves_claude else info
    doubt = (lambda message: warn(message, GUESS)) if serves_claude else info
    agents = os.path.join(root, directory, "AGENTS.md")
    shown = posix(os.path.relpath(path, root))
    nested_dir = os.path.basename(os.path.dirname(path)) == ".claude"
    if directory != "." and nested_dir:
        doubt(f"{shown}: the documentation does not say whether Claude Code loads a nested .claude/CLAUDE.md; "
              f"a CLAUDE.md next to AGENTS.md is safer")
    if os.path.islink(path):
        if os.path.realpath(path) == os.path.realpath(agents):
            ok(f"{shown} → AGENTS.md")
        else:
            bad(f"{shown}: the symlink does not lead to the AGENTS.md next to it ({os.readlink(path)})")
        return
    if os.path.islink(agents) and os.path.realpath(agents) == os.path.realpath(path):
        # The pair the other way round: one text, so nothing drifts; only the original sits under the Claude name.
        ok(f"{posix(os.path.relpath(agents, root))} → {shown}: one text; under strategy B the original is AGENTS.md, "
           f"and {shown} is a symlink to it or {('@../AGENTS.md' if nested_dir else '@AGENTS.md')}")
        return
    text = read(path).strip()
    importing = "@../AGENTS.md" if nested_dir else "@AGENTS.md"
    own = own_lines(text)
    if text == "AGENTS.md":
        bad(f"{shown}: the symlink was unpacked into text (git on Windows without core.symlinks): replace it with {importing}")
    elif imports_agents(path, agents, root):
        if own:
            doubt(f"{shown}: imports AGENTS.md and has text of its own: check that it is only about Claude and does not repeat AGENTS.md")
        else:
            ok(f"{shown}: imports AGENTS.md")
    elif "AGENTS.md" in text:
        bad(f"{shown}: no {importing} import, AGENTS.md is only mentioned in words: Claude opens it only if it decides to")
    else:
        bad(f"{shown}: a separate copy without {importing}: two sources of rules will drift apart")


def check_claude_loading(root: str, agents_dirs: list[str], claude_files: list[tuple[str, str]],
                         markers: dict[str, list[str]],
                         outside: list[str], serves_claude: bool, clients: dict[str, list[str]]) -> None:
    heading("Claude Code and AGENTS.md (R15: CLAUDE.md is nowhere, or next to every AGENTS.md)")
    report = fail if serves_claude else info
    if not serves_claude:
        info("no signs of Claude Code: the lines below are for information only")
    if outside:
        info(f"above the repository: {', '.join(outside)}, which also turns off reading AGENTS.md")
    paired = [d for d in agents_dirs if pair_of(root, d)]
    if agents_dirs and not paired and not markers and not outside:
        info(f"strategy A: no CLAUDE.md, so Claude Code ≥ {CLAUDE_AGENTS_MD_MIN} reads AGENTS.md itself, nested ones too; "
             "strategy B (pairs) is needed if anyone on the team has an older Claude Code")
    elif agents_dirs and len(paired) == len(agents_dirs):
        info("strategy B: CLAUDE.md next to every AGENTS.md")
    for directory in agents_dirs:
        label = posix(os.path.normpath(os.path.join(directory, "AGENTS.md")))
        pair = pair_of(root, directory)
        if pair:
            check_pair(root, directory, pair, serves_claude)
            continue
        blockers = outside + markers.get(directory, []) + ([] if directory == "." else markers.get(".", []))
        if blockers:
            personal = any(b.endswith("CLAUDE.local.md") for b in blockers)
            fix = ("a personal file: keep your own lines in ~/.claude/CLAUDE.md, or use the claude-md-and-agents-md setting" if personal
                   else "put a CLAUDE.md next to it: ln -s AGENTS.md CLAUDE.md, or on Windows a file with the line @AGENTS.md")
            report(f"{label}: Claude Code will not read it: {', '.join(blockers)} turns off reading AGENTS.md; {fix}")
            continue
        partial = [d for d in markers if d not in (".", directory) and (within(directory, d) or within(d, directory))]
        if partial:
            places = ", ".join(f"{d}/" for d in partial)
            found = ", ".join(m for d in partial for m in markers[d])
            report(f"{label}: Claude Code will not read it in sessions from {places} and deeper, because of {found}; "
                   f"mixed strategies: CLAUDE.md is either nowhere or next to every AGENTS.md")
        else:
            ok(f"{label}: Claude Code ≥ {CLAUDE_AGENTS_MD_MIN} reads it itself")
    blind = [c for c in NO_CLAUDE_MD if c in clients]
    for directory, rel in claude_files:
        if directory in agents_dirs:
            continue
        if blind and own_lines(read(os.path.join(root, rel))):
            importing = "@../AGENTS.md" if os.path.basename(os.path.dirname(rel)) == ".claude" else "@AGENTS.md"
            warn(f"{rel}: no AGENTS.md next to it, so {', '.join(blind)} cannot see its rules (R16); move them to AGENTS.md "
                 f"and leave {importing} here")
        else:
            info(f"{rel}: no AGENTS.md next to it; found no team clients that do not read CLAUDE.md")


def check_claude_traps(root: str, instruction: list[str], agents_dirs: list[str]) -> None:
    for rel in instruction:
        if os.path.basename(rel) == "AGENTS.override.md":
            info(f"{rel}: Claude Code does not read it and will not see its rules")
        elif rel == ".claude/AGENTS.md":
            info(f"{rel}: only Claude Code reads it; keep rules for all agents in the root AGENTS.md")
    if os.path.isfile(os.path.join(root, "AGENTS.local.md")):
        info("AGENTS.local.md: Devin Local reads it, Claude Code and Codex do not; keep your own lines for them "
             "in ~/.claude/CLAUDE.md and ~/.codex/AGENTS.md")
    reported = set()
    for rel in instruction:
        path = os.path.join(root, rel)
        if os.path.islink(path) or not os.path.isfile(path):
            continue
        for target in imports_of(path, root):
            folder = os.path.dirname(target)
            if (os.path.basename(target) in ("CLAUDE.md", "AGENTS.md") and (folder or ".") not in (".", owner_dir(rel))
                    and not in_claude_dir(folder) and target not in reported):
                reported.add(target)
                warn(f"{target}: imported by {rel}, and for work in {folder}/ Claude Code also loads it as "
                     f"a nested file, which can give two copies; name the file by its topic and point to it with a condition", GUESS)
    if not agents_dirs:
        return
    for name in ("settings.json", "settings.local.json"):
        path = os.path.join(root, ".claude", name)
        try:
            hooks = (json.loads(read(path)).get("hooks") or {}).get("SessionStart") or []
        except (OSError, ValueError, AttributeError):
            continue
        commands = [h.get("command", "") for group in hooks if isinstance(group, dict)
                    for h in group.get("hooks") or [] if isinstance(h, dict)]
        if any("AGENTS.md" in str(command) for command in commands):
            warn(f".claude/{name}: a SessionStart hook prints AGENTS.md, and Claude Code already reads it itself or through "
                 f"CLAUDE.md, so the context has two copies; remove the hook", GUESS)


def context_names(root: str, client_dir: str) -> list[str] | None:
    try:
        value = ((json.loads(read(os.path.join(root, client_dir, "settings.json"))).get("context") or {}).get("fileName"))
    except (OSError, ValueError, AttributeError):
        return None
    if value is None:
        return None
    return [value] if isinstance(value, str) else [str(v) for v in value] if isinstance(value, list) else None


def check_client_file(root: str, client: str, rel: str, reads_agents: bool, fix: str,
                      skips_loaded_import: bool = False) -> None:
    agents, path = os.path.join(root, "AGENTS.md"), os.path.join(root, rel)
    present = os.path.isfile(path) and os.path.realpath(path) != os.path.realpath(agents)
    imported = present and imports_agents(path, agents, root)
    own = present and any(line.strip() and "AGENTS.md" not in line for line in read(path).split("\n"))
    if reads_agents and imported and skips_loaded_import:
        info(f"{rel} imports AGENTS.md: {client} skips the import of a file it already loaded; the import is redundant, there is one copy")
    elif reads_agents and imported:
        warn(f"{rel} imports AGENTS.md, and {client} reads it anyway: two copies in the context; remove the import", GUESS)
    elif not reads_agents and not imported:
        warn(f"{client} does not read AGENTS.md: {fix}")
        if own:
            warn(f"{rel}: a second source of rules for {client}: move the shared rules to AGENTS.md")
    elif own:
        info(f"{rel}: {client} reads it together with AGENTS.md; keep only lines for {client} there")
    else:
        ok(f"{client} reads AGENTS.md")


def check_other_clients(root: str, clients: dict[str, list[str]]) -> None:
    if not os.path.isfile(os.path.join(root, "AGENTS.md")):
        return
    if "Gemini CLI" in clients:
        # Gemini adds context.fileName to GEMINI.md; Qwen replaces its default QWEN.md + AGENTS.md list
        # and skips an @-import of a file it already loaded as a context file (S13, S14).
        names = context_names(root, ".gemini") or []
        check_client_file(root, "Gemini CLI", "GEMINI.md", "AGENTS.md" in names,
                          'add "context": {"fileName": ["AGENTS.md"]} to .gemini/settings.json')
    if "Qwen Code" in clients:
        names = context_names(root, ".qwen")
        check_client_file(root, "Qwen Code", "QWEN.md", names is None or "AGENTS.md" in names,
                          f".qwen/settings.json: context.fileName {names} replaces the list; add AGENTS.md to it",
                          skips_loaded_import=True)
    if "Aider" in clients:
        # Aider loads only the files its `read` option names (S28).
        if "AGENTS.md" in aider_reads(root):
            ok("Aider reads AGENTS.md")
        else:
            warn("Aider does not read AGENTS.md: add `read: AGENTS.md` to .aider.conf.yml")


def aider_reads(root: str) -> list[str]:
    # `read: AGENTS.md`, `read: [AGENTS.md, X]` or a block list under `read:`, indented or not (both are YAML);
    # stdlib has no YAML parser. Paths come back relative to the root: `docs/AGENTS.md` is not the root file.
    try:
        lines = read(os.path.join(root, ".aider.conf.yml")).split("\n")
    except OSError:
        return []
    names: list[str] = []
    for index, line in enumerate(lines):
        found = re.match(r"^read\s*:\s*(.*?)\s*(?:#.*)?$", line)
        if not found:
            continue
        names += [v.strip().strip("'\"") for v in found.group(1).strip("[]").split(",") if v.strip()]
        for item in lines[index + 1:]:
            if not item.strip() or item.lstrip().startswith("#"):
                continue
            listed = re.match(r"^\s*-\s+(.+?)\s*(?:#.*)?$", item)
            if not listed:
                break
            names.append(listed.group(1).strip("'\""))
    return [posix(os.path.relpath(os.path.join(root, os.path.expanduser(n)), root)) for n in names]


def check_parallel_sources(root: str) -> None:
    agents = os.path.join(root, "AGENTS.md")
    for rel in (".cursorrules", ".github/copilot-instructions.md", ".windsurfrules"):
        path = os.path.join(root, rel)
        if not os.path.isfile(path) or os.path.realpath(path) == os.path.realpath(agents):
            continue
        # Reduced to an import of or a link to AGENTS.md — what the warning below asks for — it is no second source.
        own = [line for line in read(path).split("\n") if line.strip() and "AGENTS.md" not in line]
        if not own:
            continue
        if rel.startswith(".github/"):
            warn(f"{rel}: a second source of rules. Copilot Chat on github.com and in JetBrains, "
                 f"Visual Studio, Xcode and Eclipse, and Copilot review in IDEs read it and not AGENTS.md: if you use them, keep it in sync with AGENTS.md; if not, reduce it to AGENTS.md")
        else:
            warn(f"{rel}: a second source of rules: reduce it to AGENTS.md or to a link to it")
    # Zed reads only the first file of its list (S25): anything above AGENTS.md hides it.
    if os.path.isfile(agents):
        hiding = [rel for rel in (".rules", ".cursorrules", ".windsurfrules", ".clinerules",
                                  ".github/copilot-instructions.md", "AGENT.md") if os.path.isfile(os.path.join(root, rel))]
        if hiding:
            info(f"Zed reads only the first file on its list, here {hiding[0]}, and will not see AGENTS.md")
    if os.path.isfile(os.path.join(root, "CODEX.md")):
        warn("CODEX.md: Codex does not read it unless project_doc_fallback_filenames names it; "
             "move what you need to AGENTS.md", GUESS)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Machine checks for AGENTS.md / CLAUDE.md")
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--clients", help="the team's clients, comma-separated, or all; replaces the ones found by traces")
    parser.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
    args = parser.parse_args()
    root = os.path.abspath(args.root)
    try:
        chosen = named_clients(args.clients) if args.clients else None
    except ValueError as error:
        parser.error(str(error))  # code 2, nothing printed yet

    check_freshness(args.today)
    check_history(root)
    files = list_files(root)
    dirs = all_dirs(files)
    instruction = [f for f in files if os.path.basename(f) in INSTRUCTION_NAMES or f == ".claude/CLAUDE.md"]
    personal = [f for f in local_files(root, dirs) if f not in instruction]
    clients = chosen if chosen is not None else detect_clients(root, files + personal)

    heading("Clients " + ("of the team (--clients)" if args.clients else "of the repository, by traces; ask before the review which ones to adapt for"))
    for client, evidence in clients.items():
        info(f"{client}: {', '.join(evidence)}")
    if not clients:
        info("no signs of clients")
    check_parallel_sources(root)
    check_other_clients(root, clients)

    heading("Instruction files")
    for rel in instruction:
        info(f"{rel} — {describe(root, rel)}")
    for rel in personal:
        info(f"{rel} — {describe(root, rel)}, personal, outside git")
    rules = [f for f in files if f.endswith(".md") and (f.startswith(".claude/rules/") or "/.claude/rules/" in f)]
    if rules:
        info(f".claude/rules/: rule files {len(rules)}")

    check_root(root)
    check_sizes(root, instruction, personal, rules)
    agents_dirs = sorted({os.path.dirname(f) or "." for f in instruction if os.path.basename(f) == "AGENTS.md"
                          and not in_claude_dir(os.path.dirname(f))})
    claude_files = sorted((owner_dir(f), f) for f in instruction
                          if os.path.basename(f) == "CLAUDE.md" and not in_claude_dir(owner_dir(f)))
    check_codex_chains(root, agents_dirs, "Codex" in clients)
    check_claude_loading(root, agents_dirs, claude_files, repo_markers(root, dirs), markers_above_root(root),
                         "Claude Code" in clients, clients)
    check_claude_traps(root, instruction, agents_dirs)

    heading("Links, paths and make commands")
    targets = make_targets(root)
    dir_names = {os.path.basename(d) for d in dirs}
    tree = set(files) | dirs
    big_targets: dict[str, tuple[int, str]] = {}
    seen: dict[str, str] = {}  # realpath → the first instruction path that names it, relative to root
    before = len(errors) + len(warnings)
    for rel in instruction:
        path = os.path.join(root, rel)
        real = os.path.realpath(path)
        if real in seen or not os.path.isfile(path):
            continue
        seen[real] = rel
        check_references(path, root, targets, dir_names, tree, big_targets)
    for rel, (chars, where) in sorted(big_targets.items()):
        if not where:
            warn(f"{rel}: a pointer target, characters {chars}: the agent reads all of it into the context; split it by topic (R12)")
        else:
            warn(f"{where} names `{rel}` without saying to read it, characters {chars}: if the line sends the agent to read it, "
                 f"the agent reads all of it: split it by topic (R12)", GUESS)
    check_ci_jobs(root, instruction)
    absent = check_identifiers(root, instruction, files)
    if len(errors) + len(warnings) == before:
        ok("no broken links, paths, make targets or CI jobs")

    heading("Author paths and secrets")
    before = len(errors) + len(warnings)
    # Rules in .claude/rules/ go into the session like CLAUDE.md: an author path or a secret there is the same leak.
    for rel in sorted(set(seen.values()) | {r for r in rules if os.path.realpath(os.path.join(root, r)) not in seen}):
        check_portability(os.path.join(root, rel), root)
    if len(errors) + len(warnings) == before:
        ok("no absolute author paths and nothing that looks like a secret")

    print_plan(root, list(seen.values()) + [r for r in rules if r not in seen.values()], absent)

    print(f"\nTotal: errors {len(errors)}, warnings {len(warnings)}, of them guesses {len(guesses)}")
    print("[fact]: counted exactly, goes into the report as is; [guess]: open the file at the line and decide yourself")
    return 1 if errors else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001 — any crash must end with code 2, not 1 ("✗ found")
        sys.stdout.flush()
        traceback.print_exc()
        print('\nThe script crashed: the output above is partial and has no "Total:" line; walk these sections by hand: '
              + ", ".join(sections_left()), file=sys.stderr)
        sys.exit(2)
