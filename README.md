# Skills

Скиллы для агентов: Claude Code, Codex и других клиентов с поддержкой Agent Skills.

| Скилл | Что делает |
| --- | --- |
| [russian-style](skills/russian-style/SKILL.md) | Пишет и переписывает русский текст читабельно: без канцелярита, стоп-слов и калек с английского |
| [russian-style-ux](skills/russian-style-ux/SKILL.md) | Пишет и правит русские тексты интерфейса — кнопки, ошибки, пустые экраны, подтверждения, тосты, письма и пуши: самая короткая строка, после которой человек верно решит, что делать |
| [agents-md-review](skills/agents-md-review/SKILL.md) | Проверяет и пишет инструкции агентам — `AGENTS.md`, `CLAUDE.md` и другие: находит мёртвые пути и лишнее, ставит оценку из 10 и применяет правки с вашего согласия. Скилл на английском, отчёт — на языке пользователя |

## Установка

### Маркетплейс Claude Code

Репозиторий — маркетплейс плагинов. Добавьте его и поставьте плагин:

```bash
claude plugin marketplace add richvoronov/skills
claude plugin install skills@richvoronov-skills
```

Новые коммиты подтягиваются при старте Claude Code, если включить автообновление: `/plugin` → Marketplaces → `richvoronov-skills` → Enable auto-update. Без него обновляйте вручную:

```bash
claude plugin marketplace update richvoronov-skills
```

В плагине нет номера версии, поэтому любой коммит в `main` обновляет плагин. Скиллы называются `/skills:russian-style`, `/skills:russian-style-ux` и `/skills:agents-md-review`.

### Другие клиенты

```bash
npx skills add richvoronov/skills --skill russian-style
npx skills add richvoronov/skills --skill russian-style-ux
npx skills add richvoronov/skills --skill agents-md-review
```

Или скопируйте папку скилла из `skills/` в `.claude/skills/` (Claude Code) или `.agents/skills/` (Codex).

`russian-style` вызывается только вручную: `/russian-style` в Claude Code, `$russian-style` в Codex. `russian-style-ux` агент запускает и сам, когда пишет или правит русскую строку интерфейса. `agents-md-review` — тоже сам, когда просят проверить или написать `AGENTS.md`; ему нужен Python 3.8+.

## Проверка

```bash
python3 -m unittest discover -s tests
```

## Лицензия

[MIT](LICENSE) — на весь репозиторий.
