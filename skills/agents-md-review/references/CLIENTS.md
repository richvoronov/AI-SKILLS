# Clients: which instruction files they read

The reference for R11, R15–R17, step 2b.3 and the diagnosis mode; the only place for facts about clients. Sources
`S*` are in [references/SOURCES.md](SOURCES.md). Models such as DeepSeek and GLM do not read files: the client
that runs the model loads them. If a client is not in this file (Cline, Kiro), tell the user that the skill has no
facts about it, and do not pass it to `--clients`: the script does not know it.

- [Claude Code](#claude-code-s4-s5)
- [Codex](#codex-s7)
- [Gemini CLI](#gemini-cli-s13)
- [Qwen Code](#qwen-code-s14)
- [GitHub Copilot](#github-copilot-s21)
- [Grok Build](#grok-build-formerly-cursor-s10-s22)
- [Strategy for Claude Code](#strategy-for-claude-code)
- [The rest: Amp, OpenCode, Zed, Junie, Devin Local, Pi, Aider](#the-rest)
- [The agent does not see a rule](#the-agent-does-not-see-a-rule)

## Claude Code [S4, S5]

- Reads `AGENTS.md` and `.claude/AGENTS.md` in the working folder and above by itself since 2.1.277; on Bedrock,
  Vertex, Foundry, gateways and without telemetry since 2.1.281. DeepSeek or GLM in Claude Code with its own API
  address is a gateway and needs 2.1.281.
- `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` in the working folder or above turns off reading
  `AGENTS.md`. The setting is `/config`, "Project instructions"; in the settings file it is
  `pluginConfigs."cc-plugin-agents-md@builtin".options.instructionFiles` (before 2.1.285 the plugin was called
  `agents-md@builtin`), and the value `claude-md-and-agents-md` reads both.
- Does not read: `AGENTS.local.md`, `AGENTS.override.md`, anything in the `.agents/` folder.
- Has its own git instructions: commit signature and format, no push or PR unless asked. `includeGitInstructions`
  turns them off, `attribution` changes the signature; a rule in the file clashes with them (R7).
- `@path` inserts a file, up to four hops deep. Block comments `<!-- -->` are stripped before the model; inside code
  blocks they stay.
- Size: with a 200K window `/status` warns about a file from 40,000 characters (no threshold is given for a 1M
  window); another warning comes when the files loaded at start exceed a total limit (the documentation gives no
  number). From an on-demand file over the limit the model gets only the beginning (since 2.1.309): the limit is
  40,000 characters with a 200K window, and with a 1M window 200,000 on Opus 4.6 and Sonnet 4.6 and 150,000 on newer
  models. A file over 4 MiB is skipped.

Loading traps; the script catches the first four:

- Under strategy A, `CLAUDE.local.md` turns off `AGENTS.md` for its owner. Keep your own lines in
  `~/.claude/CLAUDE.md`, or use the personal setting `claude-md-and-agents-md`; it does not affect the team.
- A `CLAUDE.md` that asks in words to read `AGENTS.md`: Claude opens it only if it decides to. It needs the import
  `@AGENTS.md`.
- A `SessionStart` hook that prints `AGENTS.md` puts a second copy into the context.
- Claude Code does not read `AGENTS.override.md`: Codex and other clients see its rules, Claude Code does not.
- `/import` appends a one-time copy of `AGENTS.md` to `CLAUDE.md`: the copy drifts from the original, and the new
  `CLAUDE.md` turns off reading `AGENTS.md`. Replace the copy with the line `@AGENTS.md`.
- `AGENTS.md` does not load from `--add-dir` folders; `CLAUDE.md` does only with the variable
  `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD`.
- The first session after an update from 2.1.276 or older may not read `AGENTS.md`; the second one does.

## Codex [S7]

A global file from `~/.codex`, then one file per folder from the root to the start folder: `AGENTS.override.md`,
`AGENTS.md`, names from `project_doc_fallback_filenames`. The chain limit is `project_doc_max_bytes`, 32 KiB: the
file on the boundary is cut with the warning "Loaded only N of M bytes", and no files are added after it. In an
untrusted project `AGENTS.md` does not load at all. Raise the limit in the repository's `.codex/config.toml`: Codex
reads such files from the root to the working folder, the closest wins, and only in a trusted project;
`project_doc_max_bytes` is not on the list of keys that a project config ignores.

Fix R11 by shortening (R12) or with the `project_doc_max_bytes` key in `.codex/config.toml`; the key does not lift
R10. For Russian text, a translation into English takes 29% fewer bytes [S15]: suggest it only if the script showed
that the chain fits after the translation. The team decides; domain terms and UI strings stay as they are.

## Gemini CLI [S13]

Reads only `GEMINI.md` and does not see `AGENTS.md`. Add `"context": {"fileName": ["AGENTS.md"]}` to
`.gemini/settings.json`: the name is added to `GEMINI.md`. Or put `@AGENTS.md` in `GEMINI.md` — one of the two:
together they give two copies. Gemini CLI puts the folder tree into the request itself
(`context.includeDirectoryTree`, on by default): a tree in the file is a duplicate.

## Qwen Code [S14]

Reads `QWEN.md` and `AGENTS.md` by itself. `@AGENTS.md` in `QWEN.md` is redundant but gives no second copy: Qwen Code
skips the import of a file already loaded as a context file (since 0.29). `context.fileName` in
`.qwen/settings.json` replaces the list: if it is set, keep `AGENTS.md` in it.

## GitHub Copilot [S21]

- These read `AGENTS.md`: the Copilot cloud agent, Copilot review on github.com, Copilot CLI (these also read
  `CLAUDE.md` and `GEMINI.md` in the root) and Copilot Chat in VS Code. The `AGENTS.md` nearest to the file applies.
- Without `AGENTS.md`, only `.github/copilot-instructions.md`: Copilot Chat on github.com and in Eclipse. That file
  and `.github/instructions/`: Copilot Chat in JetBrains, Visual Studio and Xcode. Copilot review in IDEs: VS Code and
  Visual Studio read only `copilot-instructions.md`, JetBrains and Xcode also `.github/instructions/`, Eclipse has no
  instructions.
- If the team uses anything from the second list, `copilot-instructions.md` stays and is kept in sync with
  `AGENTS.md`. If not, reduce it to `AGENTS.md`.

## Grok Build, formerly Cursor [S10, S22]

- The terminal reads, in every folder from the root to the start folder, `AGENTS.md`, `AGENT.md`, `CLAUDE.md` and
  `CLAUDE.local.md` (it skips files in `.gitignore`, and `CLAUDE.local.md` is usually there), plus `*.md` directly in
  `.grok/rules/`, `.claude/rules/` and `.cursor/rules/`. Those rules load in every session: `globs`, `alwaysApply` and
  `paths:` are dropped. It does not read `.mdc`.
- The agents window reads `AGENTS.md` and `.mdc` rules in `.cursor/rules`.
- Strategy B with a symlink gives it one text twice, as `AGENTS.md` and `CLAUDE.md`; the documentation does not say
  whether it removes the repeat. If the team uses Grok Build, make `CLAUDE.md` the line `@AGENTS.md`.

## Strategy for Claude Code

Needed when the clients are Claude Code and someone else. The original is `AGENTS.md`, with one strategy for the whole
tree (R15). An existing `CLAUDE.md` with text is merged into `AGENTS.md`, with the user's consent.

- **A** — no `CLAUDE.md` anywhere. Only if the whole team is on Claude Code ≥ 2.1.281: ask; if they do not know or
  there is no one to ask, choose B.
- **B** — a `CLAUDE.md` next to every `AGENTS.md`: a symlink `ln -s AGENTS.md CLAUDE.md` or the line `@AGENTS.md`. Use
  a symlink only if no one clones the repository on Windows or works in Grok Build: ask, because the local
  `core.symlinks` does not show it. If someone does, or there is no one to ask, use `@AGENTS.md`.
- Lines for Claude Code alone are rare: other clients read `CLAUDE.md` and `.claude/rules/` too. Claude tool names
  belong in skills and hooks (R17).
- If Claude Code is the only client, `CLAUDE.md` is enough; add `AGENTS.md` when a second client comes.

Codex, Gemini CLI, Qwen Code, Junie and Devin Local do not read `CLAUDE.md`: a `CLAUDE.md` with rules and no
`AGENTS.md` next to it hides the rules from them (R16).

## The rest

- **Amp** [S23] — `AGENTS.md` from the start folder up to the home folder; nested ones when the agent reads a file in
  their folder. Without `AGENTS.md` — `AGENT.md` or `CLAUDE.md`. Also `.claude/rules/` in the root. Its trace in a
  repository is `.amp/settings.json`.
- **OpenCode** [S24] — `AGENTS.md`; in a folder without it, `CLAUDE.md`. Without a global
  `~/.config/opencode/AGENTS.md` it takes `~/.claude/CLAUDE.md`.
- **Zed** [S25] — only the first file found from the list: `.rules`, `.cursorrules`, `.windsurfrules`, `.clinerules`,
  `.github/copilot-instructions.md`, `AGENT.md`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`. Any file higher on the list
  hides `AGENTS.md` from it.
- **Junie** [S26] — first `.junie/AGENTS.md`, otherwise the root `AGENTS.md` together with `.junie/rules/*.md`,
  otherwise `.junie/guidelines.md`. `.junie/AGENTS.md` hides the root one.
- **Devin Local, formerly Windsurf** [S27] — `AGENTS.md`, `AGENTS.local.md` and `AGENT.md` from the root to the folder
  the agent works in, always on. No one else on this list reads `AGENTS.local.md`.
- **Pi** [S29] — `AGENTS.md` or `CLAUDE.md` (and `AGENTS.override.md`, which replaces them) from `~/.pi/agent`, the
  start folder and the folders above; needs no project trust. Its trace is the `.pi/` folder.
- **Aider** [S28] — does not read `AGENTS.md` by itself: add `read: AGENTS.md` to `.aider.conf.yml`.

## The agent does not see a rule

The diagnosis mode of `SKILL.md`.

1. Read the section of the client the user complains about and the list of checks below.
2. Do step 1 of `SKILL.md`, items 1–2: the script with `--clients "<that client>"`. Diagnosis skips the question about
   clients, the R1…R17 plan and step 2a; it reads only the file chain of the folder where the agent works.
3. Answer in the chat in three parts with exactly these headings: **Loaded** — which files the client gets in this
   folder, by the script and this file; **Cause** — why the rule is missing: the file does not load, is cut, is turned
   off by a neighboring file, or the rule is buried or contradicts another one, with `file:line`; **Fix** — what to
   change and how a person can check the loading with a command from the list below.
4. **Done** when the cause is named with evidence, or when you have listed what you checked and what was not
   confirmed. Apply a fix only with the user's consent.

Loading checks:

First check that the file is loaded, then rewrite the text. The Claude Code commands are advice for a person; the
agent cannot run them [S4, S5]:

- `/context all`, the Memory files list, or `/memory`; `AGENTS.md` is there since 2.1.280. `/status` warns about a file
  loaded at start that is too large.
- A nested `CLAUDE.md` loads when the agent reads, writes or edits a file in its folder: create it from a shell, ask
  the agent to read a file in that folder and wait for the line `Loaded`. A nested `AGENTS.md` loads only when the
  agent opens a file in its folder with the read tool.
- The `InstructionsLoaded` hook records what was loaded and why; for `AGENTS.md` since 2.1.346.
- `/doctor prompt-audit` (≥ 2.1.283) complements the script: rules for older models, dead paths, contradictions between
  files.

Other clients, also advice for a person:

- **Codex** [S7] — there is no command that lists loaded files: ask Codex to retell its instructions or turn on the log
  with `codex -c log_dir=./.codex-log`; `codex status` shows the project root. The warning "Loaded only N of M bytes"
  means the chain hit the limit; an untrusted project does not load `AGENTS.md`.
- **Gemini CLI** [S13] — `/memory show` prints the whole loaded context, `/memory reload` rereads the files; the number
  of context files is in the bottom line.
- **Qwen Code** [S14] — `/memory` opens a dialog with the loaded files; Refresh in it rereads them. The code has no
  `/memory refresh` subcommand, although the documentation mentions it.
