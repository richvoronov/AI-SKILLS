# Applying fixes

The user chose fixes in the menu. Rules and checklist are in `SKILL.md`. Write in the language of the report
up to the last line.

**What to apply.** "Apply all fixes" — "General" and the blocks of all clients in the report; skip an item
marked "not needed after the general fixes". "Choose items" — only the numbers the user named; if the answer
has no numbers, ask for them in one line. If a chosen item is marked "together with item {number}" and that
one is not chosen, apply it without the reference and say so. If the user named a client instead of numbers,
apply "General" and that client's block.

1. **"Before".** Copy the files you are going to change, with their paths, into `before/` in a temporary
   folder: git does not have uncommitted text.
2. **Fixes.** Change instruction files, the topic files they point to and the settings a client uses to load
   them (`.gemini/settings.json`, `.aider.conf.yml`). Put off until item 5:
   - items marked "outside instruction files" — README, CI, scripts, tests, code — together with references
     to the checks they will create;
   - items that delete, merge or rename an instruction file, as a whole.

   "Apply all fixes" or the number of such an item is not consent to what was put off: the user answers that
   separately.

   Write the exact text of each fix now. When you rewrite a rule, keep when it applies, what it covers and
   what it requires. Narrow, weaken or remove a rule only if the report item says so. A prohibition turned
   into a goal applies in the same cases as before. Check a new path or list with a repository search: it
   covers every place the old text covered.
3. **Comparison.** A subagent with a clean context does it: you wrote the text and see in it what you meant.
   Give it the path to this file with a request to carry out "The comparison task", the `before/` folder, the
   repository root and the list of changed files. Do not give it the reasons for the fixes or the report. No
   subagent — do the task yourself and tell the user so.
4. **Follow-up.** Check each finding yourself: open the lines it names; not confirmed — dismiss it. For
   "loss" and "harm", correct the text and send it for comparison again, two rounds at most. If you disagree,
   leave it and tell the user the finding and your reason. "Ask" is a question for the team: it goes into the
   answer, not into the file.
5. **Answer.** Run the script with `--clients` from the review (if the user named a client, with that one)
   and write:
   - what you changed, by file and in words; the diff is the `git diff` command;
   - what the comparison found, what you corrected and the questions for the team;
   - that the comparison does not catch everything: a person reads the diff before the commit, and a review in
     a new session gives the new score. Do not score it yourself: the author of the fixes overrates their own
     text;
   - last, a question about what was put off: each item in one phrase, with the files it will touch.

## The comparison task

You are the subagent from item 3: do the comparison yourself and start no one else. The instruction files were
rewritten. Find what an agent will do worse with the new text than with the old one. Read only. Do not discuss
style, completeness or the score.

1. **Old rules.** List every line in `before/` that requires, forbids, limits or warns. Skip descriptions of
   the code. For each, name when it applies (all verbs and cases), what it covers (files, objects, clients)
   and what to do.
2. **Losses.** Find each rule's place in the new text and compare the three parts one by one. If the condition
   is narrower, the scope smaller, the action weaker or the rule missing, describe an ordinary task in which an
   agent would act correctly with the old text and wrongly with the new one. Check the scope against the code:
   open what the rule points to and see what is really there. No such task — not a loss.
3. **Harm.** Split the new text into instructions. An instruction is each "do" and "do not", not each line: one
   list item can hold three, and "if X happens, do Y" at the end of an item is one too. Carry out each new or
   rewritten one literally, three times:
   - the agent has just made a mistake: does the instruction help to notice it or to hide it?
   - the code disagrees with this instruction or a neighboring one: which will the agent follow, and is that
     right?
   - a needed file, tool or permission is missing: what will the agent do?
4. **Ask.** A correct line was deleted, the code does not show why it was there, and no test holds the
   behavior: that is a question for the team, not a loss. If a test holds it, name the test and do not ask. A
   rule deleted together with the section it governed is neither a loss nor a question.

The answer is three tables:

- **Old rules** — all of item 1 in order: `file:line` · when · scope · action · place in the new text; each of
  the three parts is "same", "narrower" or "none". Rules moved word for word go in one row with their numbers.
  "Narrower" and "none" are a finding, or name why there is no such task.
- **Instructions** — all of item 3 in order, none skipped: `file:line` · instruction · the agent's mistake
  surfaces or hides · disagreement with the code · something is missing. Two to four words per cell.
- **Findings** — kind (loss, harm, ask) · before · after · the task in which the agent goes wrong · how to fix
  it, in one phrase. Each has `file:line` evidence. "Hides" in the "Instructions" table is always a finding. If
  you found nothing, say so: an invented finding is worse than an empty table.
