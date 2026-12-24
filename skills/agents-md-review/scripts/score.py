#!/usr/bin/env python3
"""Mustachioed Gennady's score from the "Rules" line: the arithmetic of references/REPORT.md, section "Score".

Usage:
  score.py "general ✗ R1, R4 · ✓ R2, … · n/a R13; Claude Code ✓ R15; Codex ✗ R11 · ✓ R16, R17"
           --clients "Claude Code,Codex" | --clients all
           [--cap "4: Gemini CLI and Aider do not get the root rules"] [--secret]
           [--after "<the Rules line after all fixes>"] [--after-cap "4: …"] [--who "all (13)"]

Stdlib only. Prints the "Score" line without its "held back by" tail: the agent writes that. Exit code 2:
the "Rules" line or an argument is wrong: a general rule has no verdict, a rule is named twice or stands
in the wrong segment (a general one under a client, a client one under "general" or another client), a segment
is not named after a client ("the rest"), a selected client has no verdict for its rule, a bad --cap.
"""
from __future__ import annotations

import argparse
import math
import re
import sys

WEIGHTS = {"R1": 2, "R2": 2, "R3": 1, "R4": 3, "R5": 1, "R6": 1, "R7": 3, "R8": 2, "R9": 3,
           "R10": 2, "R11": 3, "R12": 2, "R13": 2, "R14": 3, "R15": 3, "R16": 3, "R17": 1}
GENERAL = ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10", "R12", "R13", "R14"]
SECRET_CAP = 2
# The same names as in check_agents_md.py; the line may drop the brackets: "Grok Build".
CLIENT_NAMES = ("Claude Code", "Codex", "Grok Build (Cursor)", "GitHub Copilot", "Gemini CLI", "Qwen Code",
                "Devin Local (Windsurf)", "Junie", "Zed", "OpenCode", "Pi", "Amp", "Aider")


def bad_input(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(2)


def client_words(name: str) -> list[str]:
    return re.findall(r"\w+", name.lower())


def canonical(name: str) -> str | None:
    # The same rule as check_agents_md.py, match_clients(): a full name, any word of it ("cursor", "copilot",
    # "windsurf") or its first word with more after it; a word that fits two clients ("code") names none.
    words = client_words(name)
    match = [full for full in CLIENT_NAMES
             if words and (set(words) <= set(client_words(full)) or client_words(full)[0] == words[0])]
    return match[0] if len(match) == 1 else None


def is_claude(name: str) -> bool:
    return name.lower().startswith("claude code")


# Client rules and their owners (SKILL.md, "Checklist"): a verdict under another client is an error in the line.
OWNERS = {"R11": lambda n: n.lower().startswith("codex"), "R15": is_claude,
          "R16": lambda n: not is_claude(n), "R17": lambda n: not is_claude(n)}


def ids(text: str) -> list[str]:
    return re.findall(r"R\d+", text)


def client_names(segment_name: str) -> list[str]:
    return [n.strip() for n in re.split(r",(?![^()]*\))", segment_name) if n.strip()]


def split_segment(seg: str) -> tuple[str, set[str], set[str], set[str]]:
    """"Name ✗ … · ✓ … · n/a …" → (name, ✗, ✓, n/a)."""
    m = re.search(r"✗|✓|\bn/a\b", seg)
    name = seg[:m.start()].strip() if m else seg.strip()
    rest = seg[m.start():] if m else ""
    na = set(ids(rest.split("n/a", 1)[1])) if "n/a" in rest else set()
    rest = rest.split("n/a", 1)[0]
    ok = set(ids(rest.split("✓", 1)[1])) if "✓" in rest else set()
    bad = set(ids(rest.split("✓", 1)[0]))
    return name, bad, ok, na


def parse(line: str, selected: list[str] | None = None
          ) -> tuple[tuple[set[str], set[str], set[str]], list[tuple[str, set[str], set[str], set[str]]]]:
    line = re.sub(r"^\s*\*\*Rules:\*\*", "", line).strip()
    segs = [s for s in line.split(";") if s.strip()]
    name, bad, ok, na = split_segment(segs[0])
    if name.lower() != "general":
        bad_input('the first segment of the "Rules" line is "general …"')
    problems = []
    missing = set(GENERAL) - bad - ok - na
    if missing:
        problems.append(f"general rules without a verdict: {', '.join(sorted(missing, key=lambda r: int(r[1:])))}")
    twice = (bad & ok) | (bad & na) | (ok & na)
    if twice:
        problems.append(f"named twice: {', '.join(sorted(twice))}")
    stray = sorted((bad | ok) & set(OWNERS), key=lambda r: int(r[1:]))
    if stray:
        problems.append(f"client rules under \"general\": {', '.join(stray)}")
    clients = [split_segment(s) for s in segs[1:]]
    verdicts: dict[str, list[str]] = {}
    for cname, cbad, cok, cna in clients:
        names = client_names(cname)
        for n in names:
            full = canonical(n)
            if full is None:
                problems.append(f"\"{n}\" is not a client name: name every client, do not write \"the rest\"")
            elif selected is not None and full not in selected:
                problems.append(f"\"{n}\" is not among the selected clients (--clients)")
            else:
                verdicts.setdefault(full, []).extend(cbad | cok | cna)
        for rule in sorted(cbad | cok, key=lambda r: int(r[1:])):
            owner = OWNERS.get(rule)
            if owner is None:
                problems.append(f"\"{cname}\": {rule} is a general rule, its place is under \"general\"")
            elif not all(owner(canonical(n) or n) for n in names):
                problems.append(f"\"{cname}\": {rule} does not apply to {', '.join(n for n in names if not owner(canonical(n) or n))} "
                                "(R11: Codex; R15: Claude Code; R16 and R17: every client except Claude Code)")
    for full, rules in verdicts.items():
        again = sorted({r for r in rules if rules.count(r) > 1}, key=lambda r: int(r[1:]))
        if again:
            problems.append(f"{full}: named twice {', '.join(again)}")
    for full in selected or []:
        need = [r for r, owner in OWNERS.items() if owner(full)]
        missing = [r for r in need if r not in verdicts.get(full, [])]
        if missing:
            problems.append(f"{full} without a verdict: {', '.join(missing)}")
    if problems:
        bad_input("; ".join(problems))
    return (bad, ok, na), clients


def score(ok: list[str], applicable: list[str]) -> float:
    total = sum(WEIGHTS[r] for r in applicable)
    return math.floor(20 * sum(WEIGHTS[r] for r in ok) / total) / 2 if total else 10.0


def scores(line: str, selected: list[str] | None = None) -> tuple[float, float, list[str]]:
    (bad, _ok, na), clients = parse(line, selected)
    applicable = [r for r in GENERAL if r not in na]
    passed = [r for r in applicable if r not in bad]
    client_bad: set[str] = set()
    client_rules: set[str] = set()
    names: list[str] = []
    for name, cbad, cok, _cna in clients:
        names += client_names(name)
        client_bad |= cbad
        client_rules |= cbad | cok
    rules = sorted(client_rules, key=lambda r: int(r[1:]))
    general = score(passed, applicable)
    with_clients = score(passed + [r for r in rules if r not in client_bad], applicable + rules)
    return general, with_clients, names


def parse_cap(cap: str, flag: str) -> tuple[int, str]:
    m = re.match(r"\s*(\d+)\s*:\s*(.+)", cap)
    if not m:
        bad_input(f"{flag} \"{cap}\": expected \"N: reason\"")
    return int(m.group(1)), m.group(2).strip()


def fmt(x: float) -> str:
    circle = "🔴" if x < 4 else ("🟠" if x < 7 else "🟢")
    return f"{circle} {'%g' % x}/10"


def main() -> int:
    p = argparse.ArgumentParser(description='Score from the "Rules" line (REPORT.md, "Score")')
    p.add_argument("rules", help='the "Rules" line of the report')
    p.add_argument("--clients", help='selected clients, as in check_agents_md.py: "Claude Code,Codex" or all')
    p.add_argument("--cap", action="append", default=[], help='a cap "N: reason", one for each that applies')
    p.add_argument("--after-cap", action="append", default=[],
                   help='a cap that the fixes in "What to fix" do not lift: it holds "reachable" too')
    p.add_argument("--secret", action="store_true", help="a secret in the file: cap 2, for the general score too")
    p.add_argument("--after", help='the "Rules" line after all fixes, for "reachable"')
    p.add_argument("--who", help='what to call the clients, such as "all (13)"; otherwise the names from the line')
    a = p.parse_args()

    selected = None
    if a.clients:
        selected = []
        everyone = a.clients.strip().lower() == "all"
        for n in ([*CLIENT_NAMES] if everyone else [c for c in a.clients.split(",") if c.strip()]):
            full = canonical(n.strip())
            if full is None:
                bad_input(f"--clients: \"{n.strip()}\" is not a client name; clients: {', '.join(CLIENT_NAMES)}")
            selected.append(full)
    general, with_clients, names = scores(a.rules, selected)
    caps = [parse_cap(c, "--cap") for c in a.cap]
    after_caps = [parse_cap(c, "--after-cap") for c in a.after_cap]
    if a.secret:
        caps.append((SECRET_CAP, "a secret in the file"))
        general = min(general, SECRET_CAP)
    capped = min([with_clients] + [n for n, _ in caps])
    who = a.who or (", ".join(names) if names else "none")
    line = f"**Score:** general {fmt(general)} · with clients {who}: {fmt(capped)}"
    if caps:
        line += ", " + "; ".join(f"cap {n}: {why}" for n, why in sorted(caps))
    if a.after:
        _g, reach, _n = scores(a.after, selected)
        line += f" · reachable {fmt(min([reach] + [n for n, _ in after_caps]))}"
    elif after_caps:
        bad_input("--after-cap without --after")
    print(line)
    print(f"before caps: with clients {'%g' % with_clients}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
