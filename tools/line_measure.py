from __future__ import annotations

import os
import re
from dataclasses import dataclass, replace
from functools import lru_cache

import paths
import thai_marks

FONT_FILE = os.path.join(paths.FONT_VARIANTS, "SourceHanSansSC-Regular.ttf")
FONT_SIZE = 39
UNITS_PER_EM = 1000
GAME_WIDTH = 1113
GAME_WIDTH_RANGE = (1112, 1114)
MAX_LINES = 3
LINE_BREAK = "\\n"
CODE = re.compile(r"(\\n|\\%|%[^;%\s]*;|\[[^\]]*\])")
SIZE_CODE = re.compile(r"%(\d*);")
CLUSTER = re.compile(r"[A-Za-z0-9]+|.[ัิ-ฺ็-๎]*", re.DOTALL)
INDENTING = ("「", "『", "（")
GAME_CANNOT_START = frozenset("%),:;]}。、，．：；゛゜ゝゞ々’”）〕］｝〉》」』】°℃％!.?・？！ー")
GAME_CANNOT_END = frozenset("$([{‘“（〔［｛〈《「『【￥＄")


@dataclass(frozen=True)
class Unit:
    start: int
    end: int
    visible: str
    width: int
    scale: int = 100
    forced: bool = False


@lru_cache(maxsize=1)
def _advances() -> dict[int, int]:
    from fontTools.ttLib import TTFont
    font = TTFont(FONT_FILE, lazy=True)
    metrics = font["hmtx"]
    return {code: metrics[name][0] for code, name in font.getBestCmap().items()}


def character_width(character: str, scale: int = 100) -> int:
    advance = _advances().get(ord(character), UNITS_PER_EM)
    return round(advance * FONT_SIZE * scale / 100 / UNITS_PER_EM)


def width(visible: str, scale: int = 100) -> int:
    return sum(character_width(character, scale) for character in thai_marks.place(visible))


def clusters(text: str) -> list[str]:
    return CLUSTER.findall(text)


def units(text: str, split=clusters) -> list[Unit]:
    found: list[Unit] = []
    scale, prefix_start, position = 100, None, 0
    for number, part in enumerate(CODE.split(text)):
        start, position = position, position + len(part)
        is_code = number % 2 == 1
        size = SIZE_CODE.fullmatch(part) if is_code else None
        if part == LINE_BREAK and is_code:
            found.append(Unit(start, position, "", 0, scale, forced=True))
        elif size and size.group(1):
            scale, prefix_start = int(size.group(1)), start if prefix_start is None else prefix_start
        elif size or (is_code and part.startswith("[")):
            scale = 100 if size else scale
            if found and not found[-1].forced:
                found[-1] = replace(found[-1], end=position)
        else:
            visibles = ["%"] if part == "\\%" else [""] if is_code else split(part)
            at = start
            for visible in visibles:
                end = at + (len(part) if is_code else len(visible))
                begin = at if prefix_start is None else prefix_start
                found.append(Unit(begin, end, visible, width(visible, scale), scale))
                at, prefix_start = end, None
    return found


def segments(found: list[Unit]) -> list[list[Unit]]:
    grouped: list[list[Unit]] = [[]]
    for unit in found:
        if unit.forced:
            grouped.append([])
            continue
        grouped[-1].append(unit)
    return grouped


def line_width(line: list[Unit]) -> int:
    end = len(line)
    while end and line[end - 1].visible.isspace():
        end -= 1
    return sum(unit.width for unit in line[:end])


def indent(text: str) -> int:
    first = next((unit for unit in units(text) if unit.visible), None)
    if first is None or first.visible[0] not in INDENTING:
        return 0
    return character_width(first.visible[0], first.scale)


def _kinsoku_cut(line: list[Unit], following: Unit) -> int:
    cut = len(line)
    while cut > 1:
        start_of_next = following if cut == len(line) else line[cut]
        if (start_of_next.visible[:1] not in GAME_CANNOT_START
                and line[cut - 1].visible[-1:] not in GAME_CANNOT_END):
            return cut
        cut -= 1
    return len(line)


def game_lines(text: str, limit: int = GAME_WIDTH) -> list[tuple[int, int]]:
    hanging = indent(text)
    lines: list[list[Unit]] = []
    for segment in segments(units(text)):
        current: list[Unit] = []
        for unit in segment:
            available = limit - (hanging if lines else 0)
            if current and not unit.visible.isspace() and line_width(current + [unit]) > available:
                cut = _kinsoku_cut(current, unit)
                lines.append(current[:cut])
                current = current[cut:]
            current.append(unit)
        lines.append(current)
    return [(line[0].start, line[-1].end) if line else (0, 0) for line in lines]
