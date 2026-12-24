# Step 2b — writing

The writing mode of `SKILL.md`: there is no instruction file, or the user asks to rewrite it. First do step 1,
items 1–2 of `SKILL.md`; the rules, the checklist and the "Clients" section are there too. Write the report by
[REPORT.md](REPORT.md), section "Writing mode". Sources `S*` are in [SOURCES.md](SOURCES.md).

1. Collect what the agent will not find on its own. Code first: read CI, `Makefile`, `Dockerfile`, package
   manifests and hooks; find the command for a single test and the places where the code misleads [S8]. Do not
   collect a repository overview. Then ask the user, in one message, what the files do not have: where agents go
   wrong, what had to be corrected twice, which decisions were made outside the repository, which clients to
   write for (options as in step 1, item 4). Wait for the answer. If there is no one to answer, write only lines
   that have a source in the repository's files and note in the report that the user was not asked.
2. Write the root by the checklist, only lines with a source from item 1: the user's words or a repository file
   (R2). Every line passes the test "would the agent find this by looking? — delete it". Rules for one area and
   rare branches go into a file by topic behind a pointer with a condition (R12); a nested `AGENTS.md` only by
   R13.
3. Lay the files out by client (section "Clients" in `SKILL.md`). If you are rewriting an existing file, do
   items 1 and 3–4 of [APPLY.md](APPLY.md): the comparison finds lost and harmful rules.
4. **Scoring loop.** A round is the script with the same `--clients`, then a reviewer: a subagent with a clean
   context and no history of the writing. Give it:
   - the paths to the skill's `SKILL.md`, to [REPORT.md](REPORT.md) and [CLIENTS.md](CLIENTS.md), and a request
     to go through step 2a by them;
   - the repository root, the instruction files and the selected clients (`--clients`);
   - the script output of this round: the "Review plan" and the findings are the input of step 2a;
   - "read only, ask the user no questions";
   - the answer format: the "Rules" line, its "Score" from `score.py` (`SKILL.md`, "The report and after",
     item 2), and a list of ✗ with `file:line`.

   No subagent — do step 2a again yourself, as if the file were someone else's, and note it in the report. Each
   ✗ is a fix to the file and a new round, until it is 10 out of 10 or three rounds have passed. Only the file
   changes: the rubric and the reviewer's verdicts stay as they are; an ✗ you disagree with stays ✗, with the
   reason in "What was not checked and why". If it is not 10, every missing rule has a reason from "Reachable".
   Show the user the report by the template in [REPORT.md](REPORT.md), section "Writing mode": the diff in "New
   text", the "line → source" table in "Sources of the lines"; do not write sources into the file. Compute the
   report's "Score" with `score.py` from the "Rules" line of the last round. There is no fix menu here: the user
   approves or strikes out lines; after their edits, do one more round.
