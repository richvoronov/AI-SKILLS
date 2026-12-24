# Language of the report

The report is read by a product owner who was not there for the review. Write so that they understand a
finding the first time. The basis is ASD-STE100 (Simplified Technical English): a little context first, then
plain technical language and the same terms throughout. If the user writes in another language, apply the same
rules in that language.

The rules cover the whole report except the greeting and the voice of the verdict. Sentence length applies to
the verdict too.

## Sentences

- One sentence, one thought. An instruction is up to 20 words, a description up to 25.
- Write an instruction in the imperative: "Delete the line", "Move the section". One action per sentence.
- Put the condition before the action: "If Codex is one of the clients, cut the root to 32 KiB".
- Active voice: "The script found", not "it was found by the script".
- Keep the connecting words: no telegraph style and no chains of ";" and "—". If a sentence hangs on three
  dashes, split it.
- No more than three nouns in a row: "provider order check" is fine; rebuild "configuration provider
  registration order check".
- First what, then why: "Delete the section: the `deploy/` folder has been gone since September".

## Paragraphs and lists

- One paragraph, one topic, up to six sentences.
- Put sequential steps and enumerations of three or more items in a list, not in a comma-separated sentence.
- A finding is up to four short sentences. If it is longer, split it into two items.

## Words

- One term has one meaning, and one meaning has one term. Take terms from the glossary below and do not swap in
  synonyms: "root" is always "root", not "main file" or "top AGENTS.md".
- No jargon, slang, idioms or metaphors.
- Write numbers as digits with a unit: "32 KiB", "1,175 lines".
- Be specific: "lines 1019–1026", not "in the deployment section"; "nine validators", not "several".

## Glossary

| Term | Meaning |
|---|---|
| instruction file | `AGENTS.md`, `CLAUDE.md` and other files a client loads for the agent by itself |
| root | the instruction file in the repository root |
| chain | all instruction files a client joins for one session |
| client | the agent program: Claude Code, Codex, Cursor and others |
| pointer | a line "Before X, read Y": a condition and the path to a file by topic |
| stop rule | a rule about a step that cannot be undone or that breaks things for others |
| finding | a breach of a rule, with its place `file:line` |
| fix | a file change for one finding: in the report, an action in words; when applied, the exact text and a diff |
| script fact | something the script checked itself; not disputed without evidence |
| script guess | something the script suspects; the agent confirms it or dismisses it with a reason |
| evidence | `file:line` in code that you opened, or where you searched if it is "not in the code" |
| score | an assessment by rule weights, from 0 to 10 |
| cap | the highest score possible with a serious finding, however the other rules did |
| reachable | the score after all fixes |
