# Why rules R1–R17

The reason and source of each rule in the `SKILL.md` checklist. Read it before a disputed verdict and when you
write "**Agent:**" in a report item. Sources `S*` are in [SOURCES.md](SOURCES.md), facts about clients in
[CLIENTS.md](CLIENTS.md).

- **R1.** The agent reads the repository itself [S8], and Gemini CLI even puts the folder tree into the request
  [S13]. Generated files do not raise task success and cost 20–23% more [S1]. A file pays off in speed: with one,
  Codex spends 29% less time [S2]. The agents.md specification recommends a project overview [S6], but the
  measurements do not support it. A list of consumers, controllers or tasks is complete and fresh in the code and
  falls behind in the file.
- **R2.** Generated files do 7% worse than files written by people and no better than none [S1].
- **R3.** A vague rule can be neither followed nor checked. Anthropic recommends writing the check commands
  themselves [S8].
- **R4.** Text is context, not enforcement. A line the agent skips even when emphasized moves to a hook [S8, S9].
  Compliance drops toward the end of a long session [S17].
- **R5.** With a reason, the model follows a rule more precisely and handles neighboring cases [S16, S11].
  Comments with reasons hold back file growth [S20]. Claude Code strips block `<!-- -->` before the model [S4];
  other clients may not.
- **R6.** Anthropic recommends saying what to do rather than what not to do [S16]. A prohibition brings the
  forbidden thing into the context [S11].
- **R7.** Of two contradicting rules, the model may follow either. A duplicate inflates the weight [S4, S9, S11].
  Rules about commit signatures and format, pushes and PRs clash with Claude Code's built-in instructions; what
  turns those off is in [CLIENTS.md](CLIENTS.md#claude-code-s4-s5).
- **R8.** Current models follow a calm line, and pressure makes them apply a rule beyond measure [S8, S16]. Every
  line takes attention from the others [S11].
- **R9.** A stale file overrides the code in 90% of decisions. A code-first rule raised the share of decisions that
  follow the code from 4% to 91%; in the study it was in the user's personal file [S18]. An author's path does not
  exist for teammates [S9]; a secret goes into every session and into git.
- **R10.** Anthropic recommends it: every line is paid for in every session [S4, S1]. Accuracy falls as the number
  of instructions grows, to 68% at 500 [S3]. For a single instruction, a size of 25–500 lines had no noticeable
  effect [S17]. From an on-demand file over 40,000 characters, Claude Code gets only the beginning [S4].
- **R11.** Over the limit, Codex cuts the tail, and the tail holds the file closest to the folder, the most specific
  one [S7]. For text in a non-Latin script, a translation into English takes fewer bytes (29% for Russian), but not
  fewer characters or lines, so it does not cure R10 [S15].
- **R12.** A pointer without a condition does not fire in time [S11]. In one measurement a skill was not invoked in
  56% of tasks, while a list right in `AGENTS.md` gave 100% against 53% [S19]. An `@`-import is not a pointer: it
  loads at once.
- **R13.** Otherwise a rule is silently lost or paid for twice [S4, S7].
- **R14.** Models follow early instructions more readily [S3]. In files up to 500 lines a study found no effect of
  position [S17], so the heading also serves the person who edits the file.
- **R15.** A file without its pair is lost: what turns off reading `AGENTS.md` in Claude Code is in
  [CLIENTS.md](CLIENTS.md#claude-code-s4-s5) [S4, S5].
- **R16.** A client without the setting loses the rules silently, and copies drift apart [S13, S21, S25, S28].
- **R17.** Clients without Claude's tools read the same file [S6, S7, S21–S27].
