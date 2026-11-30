from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import line_measure
import paths
import thai_words
from line_measure import LINE_BREAK, Unit
from review.tables import load_glossary

AUTO_WRAP = True
NO_ROOM_FOR_BREAKS = frozenset({"114"})
SAFE_WIDTH = line_measure.GAME_WIDTH_RANGE[0]
SPACE_NEAR = 0.75
CLOSING = frozenset("」』）】］〕｝〉》”’)]}、。，．,.:;：；？！?!%％°ๆฯๅ♡ーゝゞ々ぁぃぅぇぉっゃゅょゎ・")
FOLLOWING = frozenset("ะัาำิีึืฺุู็่้๊๋์ํ๎")
TRAILING = frozenset("…‥―—〜～♪")
OPENING = frozenset("「『（【［〔｛〈《“‘([{$￥＄")
LEADING_VOWELS = frozenset("เแโใไ")
HONORIFICS = ("ซามะ", "จัง", "คุง", "ซัง")
KEEP_TOGETHER = ("โทโมทาเกะ", "อาริจิ", "มานิวะ", "คุรามะ", "ชินัตสึ", "วาราบิ",
                 "เหรอ", "ไออุ่น", "นิดหน่อย")
QUOTE = '"'


@dataclass(frozen=True)
class Wrapped:
    text: str
    inserted: tuple[int, ...]
    lines: int
    too_long: bool


@lru_cache(maxsize=1)
def glossary_words() -> tuple[str, ...]:
    return tuple(entry.th for entry in load_glossary(paths.GLOSSARY) if len(entry.th) > 1)


def names() -> tuple[str, ...]:
    return glossary_words() + KEEP_TOGETHER


def inside_names(text: str, protected: tuple[str, ...]) -> set[int]:
    found: set[int] = set()
    for name in protected:
        start = text.find(name)
        while start >= 0:
            end = start + len(name)
            end += next((len(suffix) for suffix in HONORIFICS if text.startswith(suffix, end)), 0)
            found.update(range(start + 1, end))
            start = text.find(name, start + 1)
    return found


def _may_break(before: str, after: str) -> bool:
    if not before or not after or after.isspace():
        return False
    first, last = after[0], before[-1]
    if first in CLOSING or first in FOLLOWING or last in OPENING or last in LEADING_VOWELS:
        return False
    if first in TRAILING or first == QUOTE:
        return last.isspace()
    if last == QUOTE:
        return False
    return not (last.isascii() and last.isalnum() and first.isascii() and first.isalnum())


def allowed(found: list[Unit], position: int, forbidden: set[int]) -> bool:
    previous, following = found[position - 1], found[position]
    return following.start not in forbidden and _may_break(previous.visible, following.visible)


def word_units(text: str) -> list[Unit]:
    return line_measure.units(text, thai_words.split)


def word_offsets(text: str, protected: tuple[str, ...] | None = None) -> set[int]:
    forbidden = inside_names(text, names() if protected is None else protected)
    return {segment[position].start
            for segment in line_measure.segments(word_units(text))
            for position in range(1, len(segment)) if allowed(segment, position, forbidden)}


def _chosen(found: list[Unit], start: int, fitting: list[int], available: int,
            prefer_space: bool) -> int:
    near = [position for position in fitting
            if found[position - 1].visible.isspace()
            and line_measure.line_width(found[start:position]) >= available * SPACE_NEAR]
    return max(near) if prefer_space and near else max(fitting)


def _break_positions(found: list[Unit], first: int, rest: int, forbidden: set[int],
                     prefer_space: bool) -> list[int] | None:
    start, available, breaks = 0, first, []
    while line_measure.line_width(found[start:]) > available:
        fitting = [position for position in range(start + 1, len(found))
                   if allowed(found, position, forbidden)
                   and line_measure.line_width(found[start:position]) <= available]
        if not fitting:
            return None
        start = _chosen(found, start, fitting, available, prefer_space)
        breaks.append(found[start].start)
        available = rest
    return breaks


def _wrap_segment(found: list[Unit], first: int, rest: int,
                  forbidden: set[int]) -> list[int] | None:
    plain = _break_positions(found, first, rest, forbidden, prefer_space=False)
    spaced = _break_positions(found, first, rest, forbidden, prefer_space=True)
    if spaced is not None and plain is not None and len(spaced) <= len(plain):
        return spaced
    return plain


def _inserted(text: str, offsets: list[int]) -> str:
    pieces, previous = [], 0
    for offset in offsets:
        pieces.append(text[previous:offset])
        previous = offset
    return LINE_BREAK.join(pieces + [text[previous:]])


def wrap(text: str, limit: int = SAFE_WIDTH, protected: tuple[str, ...] | None = None) -> Wrapped:
    forbidden = inside_names(text, names() if protected is None else protected)
    hanging = line_measure.indent(text)
    offsets: list[int] = []
    too_long = False
    for number, segment in enumerate(line_measure.segments(word_units(text))):
        first = limit - (hanging if number else 0)
        found = _wrap_segment(segment, first, limit - hanging, forbidden)
        if found is None:
            too_long = True
            continue
        offsets += found
    result = _inserted(text, offsets)
    return Wrapped(result, tuple(offsets), len(line_measure.game_lines(result, limit)), too_long)


def has_size_code(text: str) -> bool:
    return any(line_measure.SIZE_CODE.fullmatch(part) for part in line_measure.CODE.split(text))


def for_game(chapter: str, thai: str) -> str:
    if not AUTO_WRAP or chapter in NO_ROOM_FOR_BREAKS or has_size_code(thai):
        return thai
    return wrap(thai).text
