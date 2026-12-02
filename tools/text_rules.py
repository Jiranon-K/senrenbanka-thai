from __future__ import annotations

import glob
import os
import re
import sys
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mt
import paths
import tsv
from review import lint

DIRECTORIES = (paths.TH_DIR, paths.TH_R18_DIR)
KNOWN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "text_rules_known.tsv")
WRONG_NAMES = {
    "อาซาทาเกะ": "โทโมทาเกะ", "อาซาตาเกะ": "โทโมทาเกะ", "โทโมตาเกะ": "โทโมทาเกะ",
    "อาซาเคะ": "โทโมทาเกะ", "อาซาเกะ": "โทโมทาเกะ", "อาซาโตะ": "โทโมทาเกะ", "โทมิตาเกะ": "โทโมทาเกะ",
    "เรนทาโร่": "เร็นทาโร่", "เรนทาโร": "เร็นทาโร่", "คุรามะ": "คุระมะ",
    "มะซาโอมิ": "มาซาโอมิ", "อิโนตานิ": "อิโนทานิ", "ทาเคะมิ": "ทาเคมิ", "ทาเกะมิ": "ทาเคมิ",
    "ทาเทมิ": "ทาเคมิ", "ทาเตมิ": "ทาเคมิ",
    "เลน่า": "เลนะ", "เลนา": "เลนะ", "เก็นจูโร่": "เก็นจูโร", "ชินัตสึโซ": "เรียวกังชินัตสึ",
}
PATTERNS = {
    "thai-digit": (re.compile("[๐-๙]+"), "Thai digits %s, use Arabic digits"),
    "double-tone": (re.compile("[่-๋]{2,}"), "tone marks doubled: %s"),
    "double-vowel": (re.compile("[ิ-ฺ]{2,}"), "vowel marks doubled: %s"),
    "double-e": (re.compile("เเ"), "two เ typed for แ: %s"),
    "pronoun": (re.compile("ดิฉัน"), "%s, use ฉัน"),
    "kana": (mt.KANA_HAN, "Japanese left in the Thai: %s"),
}
BRACKETS = ("「」", "『』", "（）", "()")


@dataclass(frozen=True)
class Problem:
    file: str
    key: str
    rule: str
    message: str

    @property
    def identity(self) -> tuple[str, str, str]:
        return self.file, self.key, self.rule


def wrong_names(thai: str) -> list[str]:
    found = []
    for wrong in sorted(WRONG_NAMES, key=len, reverse=True):
        if wrong in thai:
            found.append("%s, use %s" % (wrong, WRONG_NAMES[wrong]))
            thai = thai.replace(wrong, "")
    return found


def unpaired(thai: str) -> list[str]:
    return [pair for pair in BRACKETS if thai.count(pair[0]) != thai.count(pair[1])]


def problems_in(thai: str) -> list[tuple[str, str]]:
    found = [("name", "wrong name %s" % wrong) for wrong in wrong_names(thai)]
    found += [(rule, message % match.group(0)) for rule, (pattern, message) in PATTERNS.items()
              if (match := pattern.search(thai))]
    found += [("bracket", "brackets %s do not pair" % pair) for pair in unpaired(thai)]
    undrawable = lint.outside_game_font(thai)
    if undrawable:
        found.append(("font", "the game font cannot draw %s" % " ".join(undrawable)))
    return found


def translation_files() -> list[str]:
    return sorted(path for directory in DIRECTORIES
                  for path in glob.glob(os.path.join(directory, "*.tsv"))
                  if not path.endswith(".src.tsv"))


def short_name(path: str) -> str:
    return "%s/%s" % (os.path.basename(os.path.dirname(path)), os.path.basename(path))


def scan(files: list[str]) -> list[Problem]:
    return [Problem(short_name(path), key, rule, message) for path in files
            for key, thai in tsv.read_th(path).items()
            for rule, message in problems_in(thai)]


def read_known(path: str = KNOWN_FILE) -> set[tuple[str, str, str]]:
    with open(path, encoding="utf-8") as handle:
        return {tuple(line.rstrip("\r\n").split("\t")) for line in handle if line.strip()}


def report(problems: list[Problem], known: set[tuple[str, str, str]]) -> tuple[list[str], list[str]]:
    new = ["%s #%s  %s" % (problem.file, problem.key, problem.message)
           for problem in problems if problem.identity not in known]
    present = {problem.identity for problem in problems}
    fixed = ["%s #%s  %s" % identity for identity in sorted(known - present)]
    return new, fixed


def main() -> int:
    problems = scan(translation_files())
    if sys.argv[1:] == ["known"]:
        print("\n".join("\t".join(identity) for identity in
                        sorted({problem.identity for problem in problems})))
        return 0
    new, fixed = report(problems, read_known())
    for line in new:
        print("NEW  " + line)
    for line in fixed:
        print("FIXED, remove from %s  %s" % (os.path.basename(KNOWN_FILE), line))
    print("%d new, %d known, %d fixed" % (len(new), len(problems) - len(new), len(fixed)))
    return 1 if new or fixed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
