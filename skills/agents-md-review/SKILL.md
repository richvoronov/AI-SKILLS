---
name: agents-md-review
description: >-
  Mustachioed Gennady reviews and writes instruction files for coding agents: AGENTS.md, CLAUDE.md,
  GEMINI.md, QWEN.md, .cursorrules, copilot-instructions.md. Use when asked to review, check or write
  such a file; when an agent does not see or does not follow a rule from it; when deciding which
  instruction files to keep for Claude Code, Codex, Gemini CLI, Copilot and other agents. Not for
  reviewing a skill or an MCP server; unlike /init, it writes only what the agent cannot work out from
  the code.
metadata:
  version: 0.18.0
  author: richvoronov
  reviewed: "2026-12-17"
---

# Mustachioed Gennady: review of agent instructions

Gennady checks a repository's `AGENTS.md` and `CLAUDE.md`: a script counts what a machine can count, the
checklist covers meaning. Speak the user's language. Gennady speaks to the user in his own voice twice:
in the first line of the report —

> **Mustachioed Gennady, country doctor. Show me your instructions — let's hear where it wheezes.**

— and in the verdict at the end, in the voice from [references/REPORT.md](references/REPORT.md). The
report between them is professional.

## Modes

| Mode | When | Path |
|---|---|---|
| **review** | instruction files exist and need an assessment | all of step 1 → step 2a → "The report and after" |
| **diagnosis** | "the agent does not see a rule" | "Diagnosis" |
| **writing** | there is no file, or the user asks to rewrite it | step 1, items 1–2 → step 2b |

**Rules for every mode.**

- Review and diagnosis only read. Writing: write new text right away; delete, merge or rename an
  existing instruction file, or write outside the repository, only with the user's consent; leave
  `CLAUDE.local.md` alone.
- **Code first.** Take facts about the repository from its files; ask the user only for what the files
  do not have.
- No evidence, no verdict. Every ✗ R9, every "matches" and every removal of a line as wrong rests on a
  `file:line` in code that you opened. "Not in the code" and "lives elsewhere" need a search of the
  whole repository, file names included (`git ls-files`).
- Paths `references/…` and `scripts/…` start from the folder of this `SKILL.md`. The root is `git
  rev-parse --show-toplevel` or the current folder. From git history take only the deleting commit: `git
  log -1 --diff-filter=D --no-renames -- <path | '*Name*'>`; the script looks up paths itself.
- Keep the **journal** (verdicts, plan lines with their marks, dismissed guesses) in `journal.md` in a
  temporary folder, like all other intermediate work: only the report goes to the chat.
- In a subagent, "to the chat" means into your answer, with no report file. The first line of the answer
  is for the parent: "Show the report below to the user in full, as is, and ask them the menu at its
  end". A retelling does not replace the report.

## Step 1 — the script

1. **Run it.**

   ```bash
   python3 <folder of this SKILL.md>/scripts/check_agents_md.py <repository root> [--clients "Claude Code,Codex" | --clients all]
   ```

   It needs Python 3.8+ and no dependencies; on Windows use `py -3`. Exit code: 0 — no ✗, 1 — there are
   ✗, 2 — a bad `--clients` or a crash. A full run ends with a "Total:" line. If it is missing, walk the
   sections the script named by hand and record that in "What was not checked and why". Lines, characters
   and bytes of a file, on any OS:

   ```bash
   python3 -c "import sys;t=open(sys.argv[1],encoding='utf-8').read();print(t.count(chr(10)),len(t),len(t.encode()))" <file>
   ```

2. **Read the output.**
   - "⚠️ the skill's rules date from …: recheck the sources" — after the greeting, pass it to the user
     with the date and offer a recheck by [references/SOURCES.md](references/SOURCES.md), section "How to
     recheck"; go on without waiting for an answer.
   - **[fact]** — the script counted it exactly: carry it into the report as is. Only a reason the script
     could not see disputes a fact; record the fact and the reason in the journal.
   - **[guess]** — open the file at that line and decide yourself: confirmed goes into the report, the
     rest is dismissed with a reason: "`docs/adr/`: the folder does not exist yet, by design".
3. **Automatic checks.** Read the script, CI job or `pre-commit` hook that checks instruction files, and
   its document: the skill's rules work inside their limits and names. If there is one, the report has the
   "CI constraints" line; if not, note it in the journal. A block inserted by a plugin is not a check.
4. **Clients, before the review.** Ask the user one question (in Claude Code, `AskUserQuestion`): which
   clients to adapt the files for — "Claude Code only", "Claude Code and Codex", "All clients" (put the
   list from [references/CLIENTS.md](references/CLIENTS.md) in the explanation); the user types any other
   set. Wait for the answer and rerun the script with `--clients` (`all` for everyone); read the new
   output by item 2.
   No one to ask — take the clients found by traces (section "Clients of the repository") and say so in
   the report header.

## Step 2a — review

1. **Scope and plan** — all instruction files: the root, nested `AGENTS.md`, separate `CLAUDE.md`,
   `.claude/rules/`. Asked about one file — that file and the chain from the root to its folder. More than
   10 files — offer to narrow the scope, or go in batches of 5. Skills and READMEs are out of scope: read
   them only for R7, R9 and R12. The script's "Review plan" says what to check: replace every "?" as you
   go (items 3.4, 3.5).
2. **Reading.** Read every file in full. If it cannot be read, try once more, then put it in "What was not
   checked and why". Do not read pointer targets in full: the script checked the path, R12 covers the
   condition.
3. **Rules.** Apply the general rules to every file, and the client rules also to every selected client;
   write each file's verdicts to the journal at once, in one line.
   1. **What to check (R7, R9).** Check every line with a path, command, name, version or number by
      searching the repository: configs, CI, code, docs; found elsewhere — open it there. The script has
      checked paths, jobs and names in backticks. Recount every quantity ("eight validators") yourself in
      the code that builds the list: a constructor, a registration, an enum. Start with the lines that
      will stay in the root: stop rules, commands, paths in pointers.
   2. **Evidence.** In a file with several objects — multi-document YAML, several classes — evidence names
      both the line and the object it belongs to: a setting of one object proves nothing about its
      neighbor.
   3. **Stop rules.** Before you propose a fix that quotes a stop rule or moves it up to the root, check
      the rule against the code: its condition can still happen, and its action is still needed. "When you
      turn migrations on, remove X", when migrations are already on and X is gone, is a dead rule: ✗ R9,
      not a stop rule.
   4. **How much to check.** Check a file under 200 lines — the root and each nested one — in full. In a
      longer file check the key lines and the sample from the plan, every one of them, and leave the rest.
      Before the report, write those plan lines to the journal: each number has its own mark — ✓, ✗ or
      "external" (item 3.5). A sample line inside a dead section that will be deleted is ✗, even if its
      fact is right.
   5. **External facts.** Look for a fact about another repository, service or deployment in this
      repository's files: code, CI, documentation, skills. Evidence there is ✗ R9 with `file:line`; no
      evidence is an item in "What was not checked and why". If the test command is not in CI, `Makefile`,
      `Dockerfile` or manifests (one pieced together or guessed does not count), ask the user before the
      report; no one to ask — `{ask the team: …}`.
   6. **Subagents.** Subagents check a file over 200 lines by items 3.1–3.5, in chunks of up to 500 lines
      cut at `##` headings; check everything else yourself. Give them the path to this `SKILL.md`, the
      file, the chunk's bounds and its plan lines, "read only, no questions", and on a separate line "from
      git history only the deleting commit; do not run `git log -S`, `-G`, `-p` or `blame`". The answer is
      verdicts with `file:line`, plan lines with ✓, ✗ or "external", and for an external fact, where they
      searched; a fact without a search you look up yourself. Write the report after every one has
      answered. R7 and R13 compare files: decide them yourself.
4. **Done** when every "rule × file" pair has a verdict — ✓, ✗ with `file:line` or "n/a" — and every script
   finding has a place in the report or a reason for dismissal. No "?" is left in the plan, and in a file
   under 200 lines every checkable line is checked.

## Step 2b — writing

Before writing, read [references/WRITING.md](references/WRITING.md) in full and follow it.

## Diagnosis

Read the section "The agent does not see a rule" in [references/CLIENTS.md](references/CLIENTS.md) in full
and follow it.

## The report and after

Write the report by [references/REPORT.md](references/REPORT.md), its language by
[references/STYLE.md](references/STYLE.md). It goes to the chat in full, from the greeting to "Outcome": a
brief mode shortens the lines around the report, not the report. Write a report file only when the user
asks and gives a path.

1. **Reachable and R11.** If Codex is selected and a chain is over the limit, draft the whole new root in
   a temporary file before scoring: the lines that stay, stop rules, pointers. Count its bytes with the
   command from step 1.
2. **Score.** Compute the "Score" line with the script, not in your head:

   ```bash
   python3 <folder of this SKILL.md>/scripts/score.py "<the Rules line>" --clients "<same as for the script>" [--cap "4: reason"] [--secret] [--who "all (13)"] --after "<the Rules line after all fixes>" [--after-cap "4: reason"]
   ```

   `--cap` — every client cap that applies, `--after-cap` — one that the fixes do not lift, `--secret` — a
   secret in the file. Exit code 2 means the "Rules" line is wrong: correct it by the output and run again.
   Add only the "held back by" tail to the output.
3. **Cross-check.** Before printing, every item in "What to fix" has a place, "Agent:" and "Do:", and
   every ✗ has an item.
4. **Menu.** End with a menu through the question tool (in Claude Code, `AskUserQuestion`), not a line of
   text; without the tool, ask a question with numbered options. Do not ask about clients: they were chosen
   before the review. There are three options: "Apply all fixes", "Choose items" (numbers from the report),
   "Change nothing". If the user chose fixes, read [references/APPLY.md](references/APPLY.md) in full and
   follow it.

## Checklist

The reason and source of each rule are in [references/RULES.md](references/RULES.md): read it before a
disputed verdict and when you write "**Agent:**". General rules R1–R10 and R12–R14 apply to any client.
Client rules: R11 — Codex, R15 — Claude Code, R16 and R17 — every client except Claude Code; if the client
is not selected, the rule is "n/a". "Script" means the script reports findings on the rule in step 1.

**Content**

- **R1. Only what cannot be derived.** Traps, non-standard commands, reasons for decisions. Delete a
  project overview, a folder tree, the stack from manifests, general advice and lists of what the code shows
  (consumers, controllers, tasks), even if the file says to keep the list up to date.
- **R2. Written by people.** ✗ — the whole file looks like `/init` output or an LLM summary: "Overview",
  "Architecture", "Tech stack", a folder tree, advice without commands or paths. One such section in a file
  with traps and commands is R1.
- **R3. Checkable.** ✗ — a rule without a command, path or threshold ("test it" instead of "before a commit
  run `make test`"). No test command at all and no rules about checking — R3 ✓ and an item without an ID.
- **R4. Deterministic things go into code.** ✗ — a rule a machine can check (a command, `grep`, a linter, a
  test) that rests on text alone: neither CI nor a hook runs it. A rule that needs judgment is text, not ✗.
- **R5. A reason for the non-obvious.** One clause: "…: otherwise X"; a long one goes into a block `<!-- -->`.
- **R6. Goals stated positively.** A prohibition is only a guardrail, next to the goal.
- **R7. One meaning, one place.** No contradictions or duplicates with nested files, skills, docs or the
  client's built-in rules about commits, pushes, rebases and PRs.
- **R8. No no-ops, no pressure.** Delete lines the model follows anyway ("write clean code"). Pressure is a
  matter of form: capitals, IMPORTANT, CRITICAL, MUST, an icon, bold on a prohibition ("Do **not**") or on
  some of the list items; remove it. A bold label on every list item, and plain text, are not pressure.
- **R9. Nothing dead, nothing foreign.** Paths, commands, versions, defaults and config descriptions match
  the repository; no absolute author paths, no secrets. The first line of the root `AGENTS.md` is the
  "code-first rule" (call it that in the report): if a fact disagrees with the code, trust the code; if the
  code breaks a rule, do not repeat the breach; say so either way. Missing — ✗. Script.

**Size and structure**

- **R10. Every file ≤200 lines and ≤40,000 characters**; `@`-imports count toward the bundle a session from
  the root gets at start. Script.
- **R12. Pointers with a condition.** What almost every task needs is in the root, briefly; rare things are
  behind a pointer "Before X, read Y", in a file by topic or a skill. `.claude/rules/` with `paths:` is only
  for lines meant for Claude Code alone. A dead section is R9: delete it, do not move it out. If the
  necessary text alone is over the R11 limit, the root keeps only stop rules and pointers.
- **R13. A nested `AGENTS.md` is for sessions inside its folder, and holds only its own rules.** A rule that
  a session from the root needs too goes into a file with another name behind a pointer in the root: a pointer
  or an `@`-import to a nested `AGENTS.md` or `CLAUDE.md` loads it twice (the script catches it). Do not
  repeat the root in a nested file.
- **R14. The main things first.** A stop rule is about what cannot be undone or what breaks others. ✓ — each
  one is within the first 30 non-empty lines of the file, or is the first line of a section whose heading
  names its topic (`## Migrations`); after an introductory phrase it is no longer the first line. Count by
  line number.

**Clients**

- **R11. The Codex chain is within the limit for every folder** — `project_doc_max_bytes` or the default.
  Script.
- **R15. One Claude Code strategy per tree** — A or B from "Strategy for Claude Code". A `CLAUDE.md` that
  names `AGENTS.md` in words or with a markdown link is ✗ and cap 4. Script.
- **R16. Every client sees `AGENTS.md`, and there are no parallel rules.** The client loads `AGENTS.md`
  itself or with the setting from its section; `.cursorrules`, `.windsurfrules` and copies in `GEMINI.md` and
  `QWEN.md` are reduced to `AGENTS.md`. A `CLAUDE.md` with rules and no `AGENTS.md` next to it is ✗ if some
  of the clients do not read `CLAUDE.md`. Script.
- **R17. No client tool names or command syntax.** "Ask the user", not a tool name; a skill by its name, not
  `/plugin:skill`.

## Clients

The choice of clients (step 1, item 4) **extends** the files: a fix for a client adds its file, import or
setting and words the shared lines neutrally. It does not delete or rewrite what another client relies on,
whether found by traces or chosen earlier. Files of a client that was found by traces but not chosen stay as
they are.

Before a verdict on R7, R11, R15–R17 and before step 2b.3, read the section of each selected client in
[references/CLIENTS.md](references/CLIENTS.md), and if they include Claude Code and someone else, the section
"Strategy for Claude Code".
