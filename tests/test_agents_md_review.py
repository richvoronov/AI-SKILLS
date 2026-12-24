import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = pathlib.Path(__file__).resolve().parent.parent / "skills/agents-md-review"
GENERAL = "general ✗ R1, R4 · ✓ R2, R3, R5, R6, R7, R8, R9, R10, R12, R14 · n/a R13"


def run(script, *args):
    return subprocess.run([sys.executable, "-I", str(SKILL / "scripts" / script), *args],
                          capture_output=True, text=True, encoding="utf-8")


class Check(unittest.TestCase):
    def check(self, files, *args):
        with tempfile.TemporaryDirectory() as root:
            for name, text in files.items():
                path = pathlib.Path(root, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            subprocess.run(["git", "init", "-q", root], check=True)
            return run("check_agents_md.py", root, "--today", "2026-12-24", *args)

    def test_clean_file_passes(self):
        done = self.check({"AGENTS.md": "Trust the code.\n", "CLAUDE.md": "@AGENTS.md\n"},
                          "--clients", "Claude Code,Codex")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("Total: errors 0, warnings 0, of them guesses 0", done.stdout)

    def test_broken_link_is_a_fact(self):
        done = self.check({"AGENTS.md": "See [setup](docs/setup.md).\n"}, "--clients", "Codex")
        self.assertEqual(done.returncode, 1)
        self.assertIn("✗ [fact] AGENTS.md:1 broken link (docs/setup.md)", done.stdout)

    def test_missing_make_target_is_a_guess(self):
        done = self.check({"AGENTS.md": "Run `make tset`.\n", "Makefile": "test:\n\ttrue\n"}, "--clients", "Codex")
        self.assertIn("⚠ [guess] AGENTS.md:1 `make tset`: the Makefile has no such target", done.stdout)

    def test_mention_in_words_is_not_an_import(self):
        done = self.check({"AGENTS.md": "Rule.\n", "CLAUDE.md": "Read AGENTS.md first.\n"}, "--clients", "Claude Code")
        self.assertIn("CLAUDE.md: no @AGENTS.md import", done.stdout)

    def test_oversized_codex_chain(self):
        done = self.check({"AGENTS.md": ("x" * 999 + "\n") * 40}, "--clients", "Codex")
        self.assertIn("Codex sees lines 1–33 of 40 in AGENTS.md", done.stdout)

    def test_long_file_gets_a_sample(self):
        done = self.check({"AGENTS.md": "".join(f"Use `tool{n}` here.\n" for n in range(1, 251))}, "--clients", "Codex")
        self.assertIn("AGENTS.md: lines 250, limit 200", done.stdout)
        self.assertRegex(done.stdout, r"a sample of 30")

    def test_unknown_client(self):
        done = self.check({"AGENTS.md": "Rule.\n"}, "--clients", "Nobody")
        self.assertEqual((done.returncode, done.stdout), (2, ""))


class Score(unittest.TestCase):
    def test_score_and_cap(self):
        done = run("score.py", GENERAL + "; Claude Code ✗ R15", "--clients", "Claude Code", "--cap", "4: no root rules",
                   "--after", GENERAL.replace("✗ R1, R4 · ✓", "✓ R1, R4,") + "; Claude Code ✓ R15")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), "**Score:** general 🟢 8/10 · with clients Claude Code: 🟠 4/10, "
                                              "cap 4: no root rules · reachable 🟢 10/10")

    def test_missing_verdict(self):
        done = run("score.py", GENERAL.replace(", R14", ""))
        self.assertEqual(done.returncode, 2)
        self.assertIn("general rules without a verdict: R14", done.stderr)

    def test_the_rest_is_not_a_client(self):
        self.assertEqual(run("score.py", GENERAL + "; the rest ✓ R16").returncode, 2)


class Consistency(unittest.TestCase):
    def test_relative_links_exist(self):
        for path in SKILL.rglob("*.md"):
            for link in re.findall(r"\]\((?!https?:)([^)#\s]+)", path.read_text(encoding="utf-8")):
                self.assertTrue((path.parent / link).exists(), f"{path.name}: {link}")

    def test_every_cited_source_is_listed(self):
        listed = set(re.findall(r"^\| (S\d+) \|", (SKILL / "references/SOURCES.md").read_text(encoding="utf-8"), re.M))
        for path in SKILL.rglob("*.md"):
            for group in re.findall(r"\[(S\d+(?:[,–] ?S\d+)*)\]", path.read_text(encoding="utf-8")):
                self.assertLessEqual(set(re.findall(r"S\d+", group)), listed, path.name)


if __name__ == "__main__":
    unittest.main()
