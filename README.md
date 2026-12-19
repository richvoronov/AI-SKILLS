# Skills

Скиллы для агентов: Claude Code, Codex и других клиентов с поддержкой Agent Skills.

| Скилл | Что делает |
| --- | --- |
| [russian-style](skills/russian-style/SKILL.md) | Пишет и переписывает русский текст читабельно: без канцелярита, стоп-слов и калек с английского |

## Установка

```bash
npx skills add richvoronov/skills --skill russian-style
```

Или скопируйте папку `skills/russian-style` в `.claude/skills/` (Claude Code) или `.agents/skills/` (Codex).

Скилл вызывается только вручную: `/russian-style` в Claude Code, `$russian-style` в Codex.

## Проверка

```bash
python3 -m unittest discover -s tests
```
