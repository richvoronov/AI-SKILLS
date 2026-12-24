# Mustachioed Gennady's report template

Write the report to the chat in the user's language: the greeting and the template below. The reader is a product
owner, not the author of the file. The report has only what they need for a decision: findings, what to do about
them and real gaps in the review. The record of the work — the plan, working verdicts, what you checked and what
matched, which script guesses you dismissed and which script facts you disputed — stays in the journal (`SKILL.md`),
not in the chat. Explain each finding by what will happen to the agent; put the rule ID next to the explanation, not
instead of it. For the language, follow [STYLE.md](STYLE.md): short sentences, the condition before the action, terms
from the glossary.

- [Template](#template)
- [Rules for the sections](#rules-for-the-sections)
  - [What to fix](#what-to-fix)
  - [Do](#do)
  - [Client blocks](#client-blocks)
  - [After the fixes](#after-the-fixes)
  - [What was not checked and why](#what-was-not-checked-and-why)
  - [Layout by client](#layout-by-client)
  - [Rules](#rules)
  - [Voice and verdict](#voice-and-verdict)
  - [Outcome](#outcome)
- [Score](#score)
  - [Circle](#circle)
  - [Cap](#cap)
  - [Reachable](#reachable)
- [Writing mode](#writing-mode)

## Template

Take headings and field labels (`**Scope:**`, `**Clients:**`, `**Score:**`, `**Agent:**`, `**Do:**` …) from the template
word for word: they make reports of different runs comparable. In a report in another language, translate all of them, with
the same words throughout; rule IDs, ✗ and ✓ stay. `score.py` reads and prints English: give it the "Rules" line in English
and translate its output. The menu finds fixes by number. Free text is in `{…}`.

```markdown
{Gennady's greeting from `SKILL.md`; in another language, translate it}

{only when the script printed it: ⚠️ the skill's rules date from {date}: recheck the sources; how — in `SOURCES.md`}

# Review of agent instructions — {repository}, {date}

**Scope:** {files under review, paths from the root}
**Clients:** {the user's choice: "all ({list})" or a list | no one to ask — found by traces} · traces: {client — trace | none}
{only when there is a check: **CI constraints:** {script, job or hook} requires {what exactly}; the fixes respect it}

## What is good
- {up to three items: what was done and why it helps the agent}

## What to fix
### General
1. `AGENTS.md:72–75` · R4 — {what is wrong}. **Agent:** {what will happen to it}. **Do:** {action}.
2. `AGENTS.md` — {what is missing: a test command}. **Agent:** {…}. **Do:** {add the test command from its file | it is not in the files — ask the team: …}.

### {Client}
3. `CLAUDE.md:3` · R15 — {what is wrong}. **Agent:** {…}. **Do:** {…}.

## After the fixes
- **Deleted:** {what the fixes delete and about how many lines}
- **Moved:** {which topics and into which files behind pointers}
- **Left in the root:** {how many lines and what they hold}
- **Next review:** {what it will check in full and what stays outside the review}

## What was not checked and why
- {what} — {why} — {what the risk is}
- `{a file over 200 lines}` — checked {k} of {K} key lines and {j} of {s} in the sample, wrong in the sample {f}; the other {R} lines were not checked — {f = 0: "fewer than 10% of them are likely wrong"; f > 0: "about {f × R / s} of them are likely wrong"} — {what the risk is}. A repeat run takes the same lines; the file will be checked in full once the fixes cut it to 200 lines, see "After the fixes"

## Layout by client
{one or two sentences, only when there is a choice}

## Mustachioed Gennady's verdict
> {3–5 sentences in Gennady's voice: the main trouble, the first action and what the agent will be like after it}

**Score:** general {circle} {G}/10 · with clients {list}: {circle} {X}/10{, cap {N}: {reason}; {every other cap that applies}} · reachable {circle} {Y}/10{ — held back by: R-ID and the reason}
**Rules:** general ✗ {R-ID} · ✓ {R-ID} · n/a {R-ID}; {client} ✗ {R-ID} · ✓ {R-ID}; …
**Outcome:** Ready | Almost — {number} fixes | Rewrite
```

## Rules for the sections

Do not write a section without content: no gaps in the review — no "What was not checked and why"; a client without ✗ —
no block for it. The script's warning about the age of the skill's rules is a line with the date above the heading.

### What to fix

One item, one finding: the place, the ID, what is wrong, what will happen to the agent, what to do; up to four short
sentences. Something the file does not have at all — a test command, a code-first first line — is an item too, and its
place is the file to add it to; it has an ID only if the rule is ✗ for it (the first line is R9), otherwise it goes
without an ID at the end of the block. A rule broken in the same way in ten places is one item with a list of places;
breaches of different kinds (dead paths and stale facts under R9) get one item per kind. If a place breaks two rules, the
item goes under the rule with the worse consequence and the second ID goes into "what is wrong"; both are ✗ in the
"Rules" line. Order inside a block follows the rule weights in "Score", heaviest first; numbering is continuous.

### Do

"Do" is an action in words, one or two sentences: "delete the section", "move lines 56–68 to `docs/agents/deploy.md`",
"remove the bold in lines 72 and 78", "add a stop rule at the top: a column is dropped in two releases", "add a pointer to
`docs/agents/billing.md` for changes to invoice tables". Leave out everything a person will see in the diff: no new text
of lines, no quotes, no "before → after", no code blocks, no job YAML, no full commands. You write the exact text when
applying from the menu, and show the diff then. List what to add — every stop rule and pointer by its meaning, in one
phrase; "and so on" is not a fix.

- An R9 finding and the removal of a line as wrong name the evidence: `file:line` in the code, and for "not in the code",
  where you searched.
- If an item refers to a check that another item creates (a job, a test, a hook), write "together with item {number}":
  without it the file would point to a check that does not exist. Both go into the same block.
- If a fix needs the team's knowledge and there is no one to ask, write `{ask the team: what exactly}`; it earns no points.
  Do not copy a command, name where it comes from: "the command from the `run-tests` job". Its source is CI, a script,
  `Makefile`, `Dockerfile`, a package manifest or the user's answer, or you ran it (`SKILL.md`, step 2a, item 3.5).
- Edit a block inserted by a plugin (`<!-- …:begin -->` … `<!-- …:end -->`) like ordinary text and keep the markers. Say
  that a plugin will overwrite its block only if you read that in its source.
- A fix outside instruction files — README, CI, scripts, tests, code — is a separate item at the end of "General", marked
  "outside instruction files". The menu does not apply it: it gets its own question.

### Client blocks

"General" and a block for each selected client with ✗. The menu applies all blocks or items by number. A finding that
hurts two clients equally goes into the block of the first, and "Agent" names the second. A fix that closes a client rule
(R11, R15–R17) goes into that client's block even if it changes the same lines as a general one: the block shows who needs
it. A client block is self-sufficient: "{client} only" closes that client's rules without the general fixes. If the general
fixes also close a client rule (moving sections out by R12 closes R11 too), the client block has its own smallest fix (for
R11, stop rules and pointers within the Codex chain limit) marked "not needed after the general fixes"; "the same as in
General" is not a fix. One client rule, one fix: "Apply all fixes" applies the whole block. A fix for a client extends the
files: it does not delete or rewrite what another client relies on (section "Clients" in `SKILL.md`).

### After the fixes

Only when the fixes delete lines or move them behind pointers (R1, R2, R9, R12). The section answers "what will the file
become": the result is visible without reading every item. No rule IDs and no text of the fixes; item numbers are fine.

- **Deleted** — dead text, lists, duplicates; the number of lines comes from the line numbers in the items, "about" if by
  eye.
- **Moved** — topics and the files the R12 fixes move them to; the content of a topic does not change in the move.
- **Left in the root** — the line count of the draft of the new root (`SKILL.md`, "The report and after", item 1) if there
  is one, otherwise an estimate with "about"; what it holds: the code-first rule, commands, stop rules, pointers.
- **Next review** — a root under 200 lines will be checked in full. The review does not check the files the topics moved to:
  it does not read pointer targets in full (`SKILL.md`, step 2a, item 2). Say so.

### What was not checked and why

Only real gaps: a file that was not read, a script that did not finish, a fact about another repository or service, a
sample check of a file over 200 lines, a question only the team can answer. A fact about an external system is a gap only
after a search in the repository's files, and the item names the system and where you searched: "Argo CD: not mentioned in
code, CI or documentation". What you did not check is not ✓. Each item names only the gap: what was not checked and why.
What you did check is not a gap: "recounted, it matches", "dismissed a script guess", "disputed a script fact: the path
exists", "the lines match `README.md`" stay in the journal, even as an addition to an item about a gap.

### Layout by client

Only when there is a choice: the R15 strategy for Claude Code — A or B and why, a symlink or `@AGENTS.md`, another way to
close a client rule. No choice — no section.

### Rules

Every general rule exactly once, every client rule once per client, with the worst verdict across all files; every ✗ has an
item in "What to fix".

### Voice and verdict

Gennady's voice is only in the verdict and the greeting. He is a country doctor: calm, attentive, has seen it all, trusts
test results over complaints. The test results are the script output and the comparison with the code, the case history is
git history, the patient is the file, not its author. The verdict is a doctor's report: the diagnosis is the main trouble;
the symptom that gave it away is a fact with a number, a file or a client; the prescription is the first action and what the
agent will be like after it. No more than one metaphor per sentence, next to a fact and not instead of it. The tone is
encouraging: the illness is curable, and the prescription cures it. No rule IDs or checklist section names. Examples:

- few troubles: *"One hundred and thirteen lines, and almost every one tells the agent something it would not find itself. A
  healthy file; I am rarely shown one like it. One symptom bothers me: `CLAUDE.md` mentions `AGENTS.md` in words instead of
  importing it, so Claude Code does not load your rules. I prescribe a single line, `@AGENTS.md`, and the patient can go
  home."*
- many troubles: *"Nine hundred lines, and the diagnosis is clear: the file has outgrown itself. Codex reads as far as line
  one hundred and fifty and acts by guesswork after that. The case history confirms it: the file still describes a build
  system that was removed long ago. I prescribe sorting the sections by topic and leaving only stop rules and pointers in the
  root. Then the file will be read to the end."*

### Outcome

"Outcome" is the amount of work, "Score" is the state now. **Ready** — no ✗. **Rewrite** — more than half of the non-empty
lines outside code blocks must be deleted, rewritten or moved behind a pointer (R1, R2, R9, R12), or no client of the team
loads the file. Otherwise **Almost**, with the number of fixes.

## Score

A rubric gives the score out of 10, not an impression, and `scripts/score.py` does the arithmetic (step "Score" in
`SKILL.md`). A rule's weight depends on what the agent loses:

| Weight | Rules | Agent |
|---|---|---|
| 3 | R4, R7, R9, R11, R14, R15, R16 | will not see a rule or will misread it |
| 2 | R1, R2, R8, R10, R12, R13 | wastes context |
| 1 | R3, R5, R6, R17 | follows rules less well |

**Score** = 10 × (sum of weights of rules with ✓) / (sum of weights of applicable rules), rounded down to 0.5. **General** —
general rules only. **With clients** — general rules plus the client rules of the selected clients: a client rule is ✓ only if
it is ✓ for every selected client. The clients are the ones chosen before the review. Verdicts come from the "Rules" line;
"n/a" drops out of both sums. In the "Rules" line every selected client is named, with all of its rules; clients with the same
verdicts go in one segment, separated by commas, and "the rest" is not allowed: `score.py --clients` returns code 2. Unchecked
and disputed count as ✗: only what is confirmed earns points.

### Circle

A circle before every score in the "Score" line: 🔴 — 0–3.5, bad; 🟠 — 4–6.5, tolerable; 🟢 — 7–10, good.

### Cap

The "with clients" score (and the general one for a secret) is no higher than this, whatever the other rules earned:

- a secret in the file (R9) — 2;
- a selected client does not get the root rules (R15, R16) — 4; this includes a `CLAUDE.md` that refers to `AGENTS.md` in
  words instead of `@AGENTS.md` or a symlink;
- Codex is selected and cuts the chain (R11) — 6.

Name every cap that applies in the "Score" line, not only the lowest.

### Reachable

The score after all the fixes in "What to fix". A fix with `{ask the team: …}` earns nothing until the team answers. A cap the
fixes do not lift — it needs the team's answer or an action outside the repository — holds "reachable" too: pass it to
`score.py` in `--after-cap` as well. A question holds a rule back only if no fix without an answer gives ✓; a deletion counts
only when the checklist deletes the line anyway: dead text, a no-op, something the agent finds itself. Do not delete a needed
line for the sake of the score. A CI check with an exception for an existing breach is a fix without an answer: the team decides
what to do with the breach, and it does not hold the score. R11 in "Reachable" is ✓ only if the size of the draft of the new
root (`SKILL.md`, "The report and after", item 1) was counted and is within the limit; "about" and an estimate by eye are not a
count. If reachable is below 10, each missing rule has one of these reasons: it needs the team's answer; it needs an action
outside the repository, such as a client's personal config; the team's clients require different things.

## Writing mode

The report is the same, but two blocks replace "What to fix":

```markdown
## New text
{diff: files and lines you add or change}

## Sources of the lines
| Line | Source |
|---|---|
| `AGENTS.md:12` | {the user's words / the CI job `test` / `Dockerfile:22`} |
```

Sources are only for the chat; do not write them into the instruction file. The "Score" is for the files after the loop in step
2b.4; add the number of rounds to the verdict.
