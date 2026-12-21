# Skills

Скиллы для агентов: Claude Code, Codex и других клиентов с поддержкой Agent Skills.

| Скилл | Что делает |
| --- | --- |
| [russian-style](skills/russian-style/SKILL.md) | Пишет и переписывает русский текст читабельно: без канцелярита, стоп-слов и калек с английского |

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

В плагине нет номера версии, поэтому любой коммит в `main` обновляет плагин. Скилл называется `/skills:russian-style`.

### Другие клиенты

```bash
npx skills add richvoronov/skills --skill russian-style
```

Или скопируйте папку `skills/russian-style` в `.claude/skills/` (Claude Code) или `.agents/skills/` (Codex).

Скилл вызывается только вручную: `/russian-style` в Claude Code, `$russian-style` в Codex.

## Проверка

```bash
python3 -m unittest discover -s tests
```
