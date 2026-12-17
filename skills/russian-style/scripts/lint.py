#!/usr/bin/env python3
# Prints candidates for the editor pass of references/RULES.md: stop words, bureaucratese,
# calques, straight quotes, Title Case headings and long sentences. Candidates only:
# the agent decides on each one by meaning. Standard library only, Python 3.9+.
import re
import sys

MAX_WORDS = 25

PATTERNS = [
    ("канцелярит", r"являе?тс?я|являю?тся"),
    ("канцелярит", r"осуществл\w*"),
    ("канцелярит", r"произв(?:ести|одить|одит|ёл|ела|ели|едён\w*)"),
    ("канцелярит", r"оказ\w* помощ\w*"),
    ("канцелярит", r"данн(?:ый|ая|ое|ые|ого|ой|ому|ом|ых|ым|ыми|ую)"),
    ("канцелярит", r"в рамках"),
    ("канцелярит", r"в целях"),
    ("канцелярит", r"по причине"),
    ("канцелярит", r"име(?:ет|ют) место"),
    ("канцелярит", r"на сегодняшний день"),
    ("канцелярит", r"в настоящее время"),
    ("канцелярит", r"в случае \w+"),
    ("стоп-слово", r"как известно"),
    ("стоп-слово", r"стоит отметить"),
    ("стоп-слово", r"необходимо отметить"),
    ("стоп-слово", r"важно понимать"),
    ("стоп-слово", r"по сути"),
    ("стоп-слово", r"в принципе"),
    ("стоп-слово", r"очень"),
    ("стоп-слово", r"крайне"),
    ("стоп-слово", r"максимально"),
    ("стоп-слово", r"абсолютно"),
    ("стоп-слово", r"уникальн\w*"),
    ("стоп-слово", r"эффективн\w*"),
    ("стоп-слово", r"качественн\w*"),
    ("стоп-слово", r"различн\w*"),
    ("стоп-слово", r"определённ\w*|определенн\w*"),
    ("стоп-слово", r"некотор\w*"),
    ("стоп-слово", r"значительно"),
    ("калька", r"игра\w* ключев\w* роль"),
    ("стоп-слово", r"ключев\w*"),
    ("калька", r"дела\w* фокус"),
    ("калька", r"имеет смысл"),
    ("калька", r"в конце дня"),
    ("калька", r"это не про"),
    ("калька", r"позволя\w*"),
    ("калька", r"адресова\w*"),
    ("калька", r"драйв\w*|менедж\w*|шари\w*"),
    ("калька", r"не просто"),
    ("пассив", r"был[аои]? \w+(?:н|т)[аоы]?\b"),
    ("пассив", r"рекомендуется|необходимо"),
]

WORD = r"(?<![\w-]){}(?![\w-])"
COMPILED = [(kind, re.compile(WORD.format(p), re.IGNORECASE)) for kind, p in PATTERNS]
STRAIGHT_QUOTE = re.compile(r'"[^"\n]+"')
HEADING = re.compile(r"^#{1,6}\s+(.+)$")
INLINE_CODE = re.compile(r"`[^`\n]*`")


def mask_code(line):
    return INLINE_CODE.sub(lambda m: " " * len(m.group(0)), line)


def is_title_case(text):
    words = [w for w in re.findall(r"[А-Яа-яЁё]+", text)]
    if len(words) < 3:
        return False
    capitalized = [w for w in words[1:] if len(w) > 3 and w[0].isupper()]
    return len(capitalized) >= 2


def lint(lines):
    findings = []
    in_fence = False
    prose = []
    for number, raw in enumerate(lines, 1):
        if raw.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        line = mask_code(raw.rstrip("\n"))
        for kind, rx in COMPILED:
            for m in rx.finditer(line):
                findings.append((number, m.start() + 1, kind, m.group(0)))
        for m in STRAIGHT_QUOTE.finditer(line):
            findings.append((number, m.start() + 1, "кавычки", m.group(0)))
        heading = HEADING.match(line)
        if heading and is_title_case(heading.group(1)):
            findings.append((number, 1, "заголовок", heading.group(1)))
        is_block = not line.strip() or heading or line.lstrip().startswith(("|", "- ", "* "))
        prose.append((number, "" if is_block else line))
    buffer, start = [], None
    for number, line in prose + [(0, "")]:
        if not line.strip():
            flush_sentences(buffer, start, findings)
            buffer, start = [], None
            continue
        if start is None:
            start = number
        buffer.append(line.strip())
    return sorted(findings)


def flush_sentences(buffer, start, findings):
    if not buffer:
        return
    paragraph = " ".join(buffer)
    for sentence in re.split(r"(?<=[.!?…])\s+", paragraph):
        words = re.findall(r"[\w-]+", sentence)
        if len(words) > MAX_WORDS:
            findings.append((start, 1, "длинное", f"{len(words)} слов: {sentence[:60]}…"))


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
    findings = lint(lines)
    for number, col, kind, fragment in findings:
        print(f"{number}:{col}\t{kind}\t{fragment}")
    print(f"кандидатов: {len(findings)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
