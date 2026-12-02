from __future__ import annotations

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import text_rules


def rules_in(thai: str) -> list[str]:
    return [rule for rule, _ in text_rules.problems_in(thai)]


class ProblemsInOneLine(unittest.TestCase):
    def test_clean_lines_pass(self):
        for thai in ("「คุณโทโมทาเกะ ขอบคุณค่ะ！」", "ดาบที่มีอายุ 500 ปี～", "%69;「เอ๊ะ……」",
                     "「น้ำ……」\\n「ขอโทษครับ……」", "เร็นทาโร่กับคุระมะ เก็นจูโร", "เลนะน่ารัก"):
            self.assertEqual(rules_in(thai), [], thai)

    def test_each_rule_catches_its_fault(self):
        for thai, rule in (("คุณอาซาทาเกะ", "name"), ("๕๐๐ ปี", "thai-digit"),
                           ("นี้่", "double-tone"), ("สมบููรณ์", "double-vowel"), ("เเละ", "double-e"),
                           ("จาーง", "kana"), ("ดิฉันค่ะ", "pronoun"), ("ศาลเจ้าทาเทมิ", "name"), ("บ้านตระกูลอาซาโตะ", "name"), ("「เอ๊ะ", "bracket"), ("โอเค☆", "font")):
            self.assertEqual(rules_in(thai), [rule], thai)

    def test_one_wrong_name_is_reported_once(self):
        self.assertEqual(text_rules.wrong_names("เรนทาโร่"), ["เรนทาโร่, use เร็นทาโร่"])

    def test_no_right_name_contains_a_wrong_one(self):
        for right in text_rules.WRONG_NAMES.values():
            self.assertEqual(text_rules.wrong_names(right), [], right)


class WholeFiles(unittest.TestCase):
    def scan(self, content: str) -> list[text_rules.Problem]:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "900.tsv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(content)
            return text_rules.scan([path])

    def test_new_known_and_fixed_are_told_apart(self):
        problems = self.scan("1\tคุณอาซาทาเกะ\n2\t๕ คน\n3\tปกติ\n")
        new_one, known_one = problems
        gone = (known_one.file, "3", "name")
        new, fixed = text_rules.report(problems, {known_one.identity, gone})
        self.assertEqual(len(new), 1)
        self.assertIn("#%s" % new_one.key, new[0])
        self.assertEqual(len(fixed), 1)
        self.assertIn("#3", fixed[0])

    def test_known_file_has_three_fields_per_line(self):
        self.assertEqual({len(identity) for identity in text_rules.read_known()}, {3})


if __name__ == "__main__":
    unittest.main()
