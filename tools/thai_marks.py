from __future__ import annotations

import re
from dataclasses import dataclass

UPPER_VOWELS = "ัิีึื"
MAITAIKHU = "็"
TONES = "่้๊๋์"
THANTHAKHAT = "์"
SARA_AM = "ำ"
TALL_CONSONANTS = "ปฝฟ"
NOTHING = ""
FIRST_CODEPOINT = 0xE000

ABOVE_VOWEL = dict(zip(UPPER_VOWELS, ((30, -57), (0, -59), (0, 0), (-29, 0), (-65, 0))))
ABOVE_SARA_AM = (-29, 0)
ABOVE_VOWEL_OF_TALL = dict(zip(UPPER_VOWELS, ((-188, -40), (-138, -59), (-138, 0), (-138, 0),
                                              (-199, 0))))
THANTHAKHAT_OF_TALL = (58, 0)


@dataclass(frozen=True)
class Variant:
    tall: bool
    below: str
    mark: str
    glyph: str
    shift: tuple[int, int]


def _glyph(mark: str, form: str) -> str:
    return "uni%04X.%s" % (ord(mark), form)


def _variants() -> list[Variant]:
    raised = [(False, vowel, shift) for vowel, shift in ABOVE_VOWEL.items()]
    raised += [(False, SARA_AM, ABOVE_SARA_AM)]
    raised += [(True, vowel, shift) for vowel, shift in ABOVE_VOWEL_OF_TALL.items()]
    beside = [Variant(True, NOTHING, mark, _glyph(mark, "narrow"),
                      THANTHAKHAT_OF_TALL if mark == THANTHAKHAT else (0, 0))
              for mark in UPPER_VOWELS + MAITAIKHU + TONES]
    return beside + [Variant(tall, below, tone, _glyph(tone, "small"), shift)
                     for tall, below, shift in raised for tone in TONES]


VARIANTS = _variants()
CODEPOINTS = {variant: FIRST_CODEPOINT + position for position, variant in enumerate(VARIANTS)}
PLACED = {(variant.tall, variant.below, variant.mark): chr(code)
          for variant, code in CODEPOINTS.items()}
PLAIN = {code: variant.mark for variant, code in CODEPOINTS.items()}
CLUSTER = re.compile("([ก-ฮ])([ัิ-ฺ็-๎]+)(ำ?)")


def _place_cluster(match: re.Match) -> str:
    consonant, marks, sara_am = match.groups()
    tall = consonant in TALL_CONSONANTS
    below = sara_am or NOTHING
    placed = []
    for mark in marks:
        placed.append(PLACED.get((tall, below, mark), mark))
        if mark in UPPER_VOWELS:
            below = mark
    return consonant + "".join(placed) + sara_am


def place(text: str) -> str:
    return CLUSTER.sub(_place_cluster, text)


def restore(text: str) -> str:
    return text.translate(PLAIN)
