#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import line_measure
import paths
import tsv

USAGE = """python tools/measure_line_width.py thai_work/line_widths.tsv
python tools/measure_line_width.py candidates 001
แต่ละบรรทัดในไฟล์: <เลขแถว เช่น 001#12 หรือข้อความเต็ม> TAB <ต้นบรรทัดที่ 2> [TAB <ต้นบรรทัดที่ 3>]
ถ้าเกมแสดงบรรทัดเดียว ใส่ - ในช่องที่สอง"""
ONE_LINE = "-"
NEEDED = 10
EACH_KIND = 5
SHOWN = 10


@dataclass(frozen=True)
class Observation:
    name: str
    lowest: int
    highest: int
    breaks: int
    predicted: bool


def text_of(name: str) -> str:
    chapter, separator, index = name.partition("#")
    if not separator or not chapter.isdigit():
        return name.replace("～", "〜")
    path = os.path.join(paths.TH_DIR, chapter + ".tsv")
    return tsv.read_th(path)[index].replace("～", "〜")


def line_offsets(name: str, text: str, starts: list[str]) -> list[int]:
    offsets = [0]
    for start in starts:
        offsets.append(text.find(start, offsets[-1] + 1))
        if offsets[-1] < 0:
            raise ValueError("%s: หา “%s” ในข้อความไม่เจอ" % (name[:24], start))
    return offsets


def _break_bounds(units: list, begin: int, end: int, hanging: int) -> tuple[int, int]:
    line = [unit for unit in units if begin <= unit.start < end]
    following = next(unit for unit in units if unit.start >= end and not unit.visible.isspace())
    reach = sum(unit.width for unit in units if begin <= unit.start < following.start)
    return line_measure.line_width(line) + hanging, reach + following.width + hanging


def observe(name: str, starts: list[str]) -> Observation:
    text = text_of(name)
    offsets = line_offsets(name, text, starts)
    units = [unit for unit in line_measure.units(text) if not unit.forced]
    hanging = line_measure.indent(text)
    bounds = [_break_bounds(units, begin, end, hanging if number else 0)
              for number, (begin, end) in enumerate(zip(offsets, offsets[1:]))]
    last = line_measure.line_width([unit for unit in units if unit.start >= offsets[-1]])
    lowest = max([low for low, _ in bounds] + [last + (hanging if starts else 0)])
    highest = min((high for _, high in bounds), default=sys.maxsize)
    predicted = [start for start, _ in line_measure.game_lines(text)] == offsets
    return Observation(name, lowest, highest, len(starts), predicted)


def read_observations(path: str) -> list[Observation]:
    with open(path, encoding="utf-8-sig") as handle:
        rows = [line.rstrip("\r\n").split("\t") for line in handle
                if line.strip() and not line.startswith("#")]
    return [observe(name, [] if starts == [ONE_LINE] else starts) for name, *starts in rows]


def _shown_limit(highest: int) -> str:
    return "ไม่จำกัด" if highest == sys.maxsize else str(highest)


def report(path: str) -> int:
    found = read_observations(path)
    for item in found:
        print("%s  %d บรรทัด  ความกว้างอยู่ใน [%d, %s)  ที่ %d px ทำนาย%s" % (
            item.name[:24], item.breaks + 1, item.lowest, _shown_limit(item.highest),
            line_measure.GAME_WIDTH, "ถูก" if item.predicted else "ผิด"))
    lowest = max(item.lowest for item in found)
    highest = min(item.highest for item in found)
    wrapped = sum(item.breaks > 0 for item in found)
    correct = sum(item.predicted for item in found)
    print("ทำนายถูก %d/%d แถว (แถวที่เกมตัดบรรทัด %d)" % (correct, len(found), wrapped))
    if lowest < highest:
        print("ความกว้างที่เข้ากับทุกแถว [%d, %s)" % (lowest, _shown_limit(highest)))
    else:
        print("ไม่มีความกว้างเดียวที่เข้ากับทุกแถว แบบจำลองการตัดของเกมยังไม่ตรง")
    ready = wrapped >= NEEDED and correct == len(found)
    print("ผ่านเกณฑ์เปิดตัดอัตโนมัติ" if ready else "ยังไม่ผ่านเกณฑ์ (ต้องถูกครบ และมีแถวที่ตัดอย่างน้อย %d)" % NEEDED)
    return 0 if ready else 1


def _kind(text: str) -> str:
    if "%" in text:
        return "ตัวใหญ่หรือเล็ก"
    return "คำพูด" if line_measure.indent(text) else "บรรยาย"


def candidates(chapter: str) -> int:
    chosen: dict[str, list[str]] = {}
    for index, thai in tsv.read_th(os.path.join(paths.TH_DIR, chapter + ".tsv")).items():
        text = thai.replace("～", "〜")
        lines = line_measure.game_lines(text)
        if len(lines) != 2 or line_measure.LINE_BREAK in text:
            continue
        found = chosen.setdefault(_kind(text), [])
        if len(found) < EACH_KIND:
            start = lines[1][0]
            found.append("%s#%s  คาดว่าบรรทัด 2 ขึ้นด้วย “%s”" % (chapter, index,
                                                             text[start:start + SHOWN]))
    for kind, found in chosen.items():
        print(kind)
        print("\n".join("  " + line for line in found))
    return 0


def main(arguments: list[str]) -> int:
    if len(arguments) == 2 and arguments[0] == "candidates":
        return candidates(arguments[1])
    if len(arguments) == 1:
        return report(arguments[0])
    print(USAGE)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
