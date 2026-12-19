import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("lint", ROOT / "skills/russian-style/scripts/lint.py")
lint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint)


def kinds(text):
    return [(kind, fragment) for _, _, kind, fragment in lint.lint(text.splitlines(True))]


class Finds(unittest.TestCase):
    def assertFinds(self, text, kind, fragment):
        self.assertIn((kind, fragment), kinds(text))

    def test_bureaucratese(self):
        self.assertFinds("Являясь основой, модуль работает.", "канцелярит", "Являясь")
        self.assertFinds("Данный модуль готов.", "канцелярит", "Данный")

    def test_euphemism(self):
        self.assertFinds("Наблюдаются сложности с CI.", "эвфемизм", "Наблюдаются сложности")
        self.assertFinds("Ранее наблюдались определённые сложности.", "эвфемизм", "наблюдались определённые сложности")

    def test_passive_future(self):
        self.assertFinds("Письмо будет отправлено утром.", "пассив", "будет отправлено")

    def test_calques(self):
        self.assertFinds("Это про надёжность.", "калька", "Это про")
        self.assertFinds("Он поднял свою руку.", "калька", "свою")
        self.assertFinds("Менеджер шарит экран.", "калька", "шарит")
        self.assertFinds("Это изменит способ, которым мы работаем.", "калька", "способ, которым")

    def test_focus_and_anglicisms(self):
        self.assertFinds("Надо сделать фокус на этом.", "калька", "сделать фокус")
        self.assertFinds("Платформа для коллаборации.", "калька", "коллаборации")

    def test_services(self):
        self.assertFinds("Исполнитель оказывает услуги.", "канцелярит", "оказывает услуги")

    def test_genitive_chain(self):
        self.assertFinds("Для повышения уровня качества обслуживания клиентов.", "родительный", "повышения уровня качества обслуживания клиентов")

    def test_instrumental_passive(self):
        self.assertFinds("Данные переносятся миграцией.", "пассив", "переносятся миграцией")

    def test_intensifier_and_belief(self):
        self.assertFinds("Мы верим, что это действительно важно.", "стоп-слово", "действительно")
        self.assertFinds("Мы верим, что это важно.", "стоп-слово", "Мы верим")

    def test_only_but(self):
        self.assertFinds("Это не только трекер, а платформа.", "калька", "не только трекер, а")
        self.assertEqual(kinds("Это не только трекер, но и платформа."), [])

    def test_more_bureaucratese(self):
        self.assertFinds("Проводится оптимизация базы.", "канцелярит", "Проводится оптимизация")
        self.assertFinds("Это оптимальный вариант.", "стоп-слово", "оптимальный")

    def test_verb_forms(self):
        self.assertFinds("Мы осуществили доставку.", "канцелярит", "осуществили")
        self.assertFinds("Команда провела проверку.", "канцелярит", "провела проверку")
        self.assertFinds("Мы реализовали фичу.", "канцелярит", "реализовали")

    def test_stop_words_from_rules(self):
        self.assertFinds("Удобный сервис.", "стоп-слово", "Удобный")
        self.assertFinds("Многие думают так.", "стоп-слово", "Многие")
        self.assertFinds("У нас индивидуальный подход.", "штамп", "индивидуальный подход")

    def test_short_participle_with_agent(self):
        self.assertFinds("Формулировки выверены юристами.", "пассив", "выверены юристами")

    def test_short_participle_without_aux(self):
        self.assertFinds("Решение принято вчера.", "пассив", "принято")

    def test_triple(self):
        self.assertFinds("Изменение быстрое, удобное и надёжное.", "тройка", "быстрое, удобное и надёжное")

    def test_long_sentence_reports_its_own_line(self):
        text = "Короткое.\n" + "Слово " * 30 + "конец.\n"
        found = [(n, k) for n, _, k, _ in lint.lint(text.splitlines(True))]
        self.assertIn((2, "длинное"), found)

    def test_prose_fence_is_checked(self):
        self.assertFinds("```text\nДанный бот отвечает.\n```\n", "канцелярит", "Данный")


class Skips(unittest.TestCase):
    def assertClean(self, text):
        self.assertEqual(kinds(text), [])

    def test_data_noun(self):
        self.assertClean("Миграция переносит данные пользователей и схему данных.")

    def test_lookalike_words(self):
        self.assertClean("Менеджер купил шарик и драйвер.")

    def test_guillemet_quote(self):
        self.assertClean("Он написал «данный модуль является ключевым».")

    def test_code(self):
        self.assertClean("Вызови `является()`.\n```python\nданный = 1\n```\n")

    def test_needed_possessive(self):
        self.assertClean("Каждый видит свои задачи.")
        self.assertClean("У каждого из нас свой срок.")
        self.assertClean("Каждый участник команды видит в одном месте свои задачи.")
        self.assertClean("Он чинит свои, а не чужие баги.")
        self.assertClean("Перескажи пункт своими словами.")

    def test_one_finding_per_overlap(self):
        self.assertEqual(kinds("Он играет ключевую роль."), [("калька", "играет ключевую роль")])


class Language(unittest.TestCase):
    def test_english_warns(self):
        self.assertIsNotNone(lint.language_warning(["Our new tool empowers teams to manage their projects more effectively.\n"]))

    def test_russian_with_terms_is_fine(self):
        self.assertIsNone(lint.language_warning(["Сервис NotificationWorker перезапускают после деплоя на staging.\n"]))


if __name__ == "__main__":
    unittest.main()
