#!/usr/bin/env python3
# Prints candidates for the editor pass of references/RULES.md: stop words, bureaucratese,
# calques, straight quotes, Title Case headings and long sentences. Candidates only:
# the agent decides on each one by meaning. Standard library only, Python 3.9+.
import re
import sys

MAX_WORDS = 25
PROSE_FENCES = {"text", "txt", "markdown", "md"}

ADJ = r"\w+(?:ый|ий|ой|ая|яя|ое|ее|ые|ие|но|ко)"
# Rough genitive noun endings; three in a row is a candidate chain.
GENITIVE = r"\w{2,}(?:ния|ения|ания|ства|ости|ации|ции|ия|ня|ля|ов|ев|ей|ки)"

OWN_PATTERN = r"сво(?:й|я|ё|е|и|его|ей|ему|ем|ю|их|им|ими)"

PATTERNS = [
    ("канцелярит", r"являе?тс?я|являю?тся|являясь|являлс?[яи]|являлась|являлись|являться"),
    ("канцелярит", r"осуществ\w*"),
    ("канцелярит", r"реализова\w*|реализу\w*"),
    ("канцелярит", r"нес(?:ёт|ет|ут|ли) ответственность|в порядке,? установленн\w*"),
    ("канцелярит", r"произв(?:ести|одить|одит|ёл|ела|ели|едён\w*|еден\w*)"),
    ("канцелярит", r"оказ\w* (?:помощ|поддержк|содейств|влияни|услуг)\w*"),
    ("канцелярит", r"в соответствии с"),
    # Plural "данные/данных" is usually the noun "data", so only singular forms are flagged.
    ("канцелярит", r"данн(?:ый|ая|ое|ого|ой|ому|ом|ую)"),
    ("канцелярит", r"в рамках"),
    ("канцелярит", r"в обеспечении|(?:провод|провед|провел|провест)\w* (?:оптимизац|провер|анализ|работ|исследован|тестирован)\w*"),
    ("канцелярит", r"в целях"),
    ("канцелярит", r"по причине"),
    ("канцелярит", r"име(?:ет|ют) место"),
    ("канцелярит", r"на сегодняшний день"),
    ("канцелярит", r"в настоящее время"),
    ("канцелярит", r"в случае \w+"),
    ("стоп-слово", r"как известно"),
    ("стоп-слово", r"стоит отметить"),
    ("стоп-слово", r"(?:необходимо|хотел[аи]? бы|хочу) отметить"),
    ("стоп-слово", r"важно понимать"),
    ("стоп-слово", r"по сути"),
    ("стоп-слово", r"в принципе"),
    ("стоп-слово", r"очень"),
    ("стоп-слово", r"крайне"),
    ("стоп-слово", r"максимально"),
    ("стоп-слово", r"абсолютно"),
    ("стоп-слово", r"действительно"),
    ("стоп-слово", r"мы верим"),
    ("стоп-слово", r"уникальн\w*"),
    ("стоп-слово", r"эффективн\w*"),
    ("стоп-слово", r"качественн\w*"),
    ("стоп-слово", r"удобн\w*|отличн(?:ый|ая|ое|ые|ого|ой|ому|ым|ых|ую)"),
    ("стоп-слово", r"многие|многих|ряд \w+(?:ов|ей|ий)"),
    ("штамп", r"широк\w* ассортимент\w*|индивидуальн\w* подход\w*|динамично развивающ\w*"),
    ("стоп-слово", r"оптимальн\w*|лучш(?:ий|ая|ее|ие|его|ей|ему|им|их|ую)"),
    ("стоп-слово", r"различн\w*"),
    ("стоп-слово", r"определённ\w*|определенн\w*"),
    ("стоп-слово", r"некотор\w*"),
    ("стоп-слово", r"значительн\w*"),
    ("эвфемизм", r"наблюда\w* (?:\w+ )?(?:сложност|проблем|трудност)\w*"),
    ("эвфемизм", r"не вполне \w+"),
    ("калька", r"игра\w* (?:ключев|важн)\w* роль"),
    ("стоп-слово", r"ключев\w*"),
    ("калька", r"\w*дела\w* фокус"),
    ("калька", r"имеет смысл"),
    ("калька", r"в конце дня"),
    ("калька", r"это (?:не )?про"),
    ("калька", r"позволя\w*"),
    ("калька", r"адресова\w*"),
    ("калька", r"драйв(?:ить|ит|ишь|им|ите|ят|ил|ила|или|лю)"),
    ("калька", r"менедж(?:ить|у|ит|ишь|им|ите|ат|ил|ила|или)"),
    ("калька", r"шар(?:ить|ю|ит|ишь|им|ите|ят|ил|ила|или)"),
    ("калька", r"не просто"),
    ("калька", r"не только [^.!?\n]{1,60}?, а"),
    ("калька", OWN_PATTERN),
    ("калька", r"способ, которым"),
    ("калька", r"коллаборац\w*|имплементир\w*|функционал\w*|дедлайн\w*"),
    ("родительный", GENITIVE + r"(?: " + GENITIVE + r"){2,}"),
    ("тройка", ADJ + r",\s+" + ADJ + r",?\s+и\s+" + ADJ),
    ("пассив", r"(?:был[аои]?|будет|будут) \w+(?:н|т)[аоы]?"),
    ("пассив", r"рекомендуется|необходимо"),
    ("пассив", r"(?:принят|произведен|выполнен|осуществлен|проведен|сделан)[аоы]?"),
    ("пассив", r"\w+(?:ен|ён|ан|ят|ит)(?:а|о|ы)? \w+(?:ами|ями|ом|ем|ой|ей)"),
    ("пассив", r"(?!явля)\w+(?:ется|ются|ится|ятся) \w+(?:ом|ем|ой|ей|ами|ями)"),
]

WORD = r"(?<![\w-]){}(?![\w-])"
COMPILED = [(kind, re.compile(WORD.format(p), re.IGNORECASE)) for kind, p in PATTERNS]
OWN = next(rx for kind, rx in COMPILED if rx.pattern == WORD.format(OWN_PATTERN))
STRAIGHT_QUOTE = re.compile(r'"[^"\n]+"')
HEADING = re.compile(r"^#{1,6}\s+(.+)$")
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
INLINE_CODE = re.compile(r"`[^`\n]*`")
GUILLEMETS = re.compile(r"«[^«»\n]*»")
SENTENCE = re.compile(r"[^.!?…]+(?:[.!?…]+|$)")


def mask(rx, line):
    return rx.sub(lambda m: " " * len(m.group(0)), line)


def is_title_case(text):
    words = re.findall(r"[А-Яа-яЁё]+", text)
    if len(words) < 3:
        return False
    capitalized = [w for w in words[1:] if len(w) > 3 and w[0].isupper()]
    return len(capitalized) >= 2


OWN_KEPT_BEFORE = re.compile(r"кажд\w*[^,.;:!?]*$", re.IGNORECASE)
OWN_KEPT_AFTER = re.compile(r"^(?:\s+\w+)?,?\s+а не чуж", re.IGNORECASE)
OWN_IDIOM = re.compile(r"^\s+(?:словами|руками|глазами|ушами|силами)\b", re.IGNORECASE)


def own_is_needed(line, m):
    # "каждый видит свои задачи", "свои, а не чужие" and idioms like "своими словами" need it.
    after = line[m.end():]
    return bool(OWN_KEPT_BEFORE.search(line[: m.start()]) or OWN_KEPT_AFTER.match(after) or OWN_IDIOM.match(after))


def word_findings(number, line):
    found = []
    for kind, rx in COMPILED:
        for m in rx.finditer(line):
            if rx is OWN and own_is_needed(line, m):
                continue
            span = (m.start(), m.end())
            if any(s <= span[0] and span[1] <= e for s, e, _, _ in found):
                continue
            found = [f for f in found if not (span[0] <= f[0] and f[1] <= span[1])]
            found.append((span[0], span[1], kind, m.group(0)))
    return [(number, s + 1, kind, text) for s, _, kind, text in found]


def lint(lines):
    findings = []
    fence = None
    prose = []
    for number, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if stripped.startswith("```"):
            fence = None if fence is not None else stripped[3:].strip().lower()
            prose.append((number, ""))
            continue
        if fence is not None and fence not in PROSE_FENCES:
            continue
        line = mask(INLINE_CODE, raw.rstrip("\n"))
        for m in STRAIGHT_QUOTE.finditer(line):
            findings.append((number, m.start() + 1, "кавычки", m.group(0)))
        line = mask(GUILLEMETS, line)
        findings.extend(word_findings(number, line))
        heading = HEADING.match(line)
        if heading:
            if is_title_case(heading.group(1)):
                findings.append((number, 1, "заголовок", heading.group(1)))
            prose.append((number, ""))
        elif line.lstrip().startswith("|"):
            prose.append((number, ""))
        elif LIST_ITEM.match(line):
            prose.append((number, ""))
            prose.append((number, LIST_ITEM.sub("", line)))
            prose.append((number, ""))
        else:
            prose.append((number, line))
    paragraph = []
    for number, line in prose + [(0, "")]:
        if not line.strip():
            long_sentences(paragraph, findings)
            paragraph = []
        else:
            paragraph.append((number, line.strip()))
    return sorted(findings)


def long_sentences(paragraph, findings):
    text, starts = "", []
    for number, line in paragraph:
        starts.append((len(text), number))
        text += line + " "
    for m in SENTENCE.finditer(text):
        words = re.findall(r"[\w-]+", m.group(0))
        if len(words) > MAX_WORDS:
            sentence = m.group(0).strip()
            begin = m.start() + len(m.group(0)) - len(m.group(0).lstrip())
            number = max(n for offset, n in starts if offset <= begin)
            findings.append((number, 1, "длинное", f"{len(words)} слов: {sentence[:60]}…"))


def language_warning(lines):
    text = "".join(lines)
    cyrillic = len(re.findall(r"[А-Яа-яЁё]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if latin > 50 and cyrillic < latin / 4:
        return "lint.py: текст не на русском — правила скилла к нему не применимы"
    return None


def main():
    if len(sys.argv) > 2:
        print("usage: lint.py [file]  (no file: read stdin)", file=sys.stderr)
        return 2
    try:
        if len(sys.argv) == 2:
            with open(sys.argv[1], encoding="utf-8") as f:
                lines = f.readlines()
        else:
            lines = sys.stdin.readlines()
    except OSError as e:
        print(f"lint.py: {e}", file=sys.stderr)
        return 2
    warning = language_warning(lines)
    if warning:
        print(warning, file=sys.stderr)
    findings = lint(lines)
    for number, col, kind, fragment in findings:
        print(f"{number}:{col}\t{kind}\t{fragment}")
    print(f"кандидатов: {len(findings)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
