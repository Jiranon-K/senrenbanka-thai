#!/usr/bin/env python3
from __future__ import annotations

import concurrent.futures
import csv
import dataclasses
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata

import corpus
import line_measure
import line_wrap
import paths
import scenario
import thai_marks
import thai_words
import tsv

csv.field_size_limit(10 ** 9)

BREAK = "\\n"
GAME_CODE = re.compile(r"(\\n|\\%|%[^;%\s]*;|\[[^\]]*\])")
SOURCES = ((corpus.ALL_AGES_CORPUS, "patch_extract"), (corpus.R18_CORPUS, "adult_extract"))
WORKERS = 8


def inserted_offsets(original: str, built: str) -> list[int] | None:
    found, at, position = [], 0, 0
    while position < len(built):
        if built.startswith(BREAK, position) and not original.startswith(BREAK, at):
            found.append(at)
            position += len(BREAK)
            continue
        if original[at:at + 1] != built[position]:
            return None
        position, at = position + 1, at + 1
    return found if at == len(original) else None


def word_boundaries(text: str) -> set[int]:
    found, position = set(), 0
    for number, part in enumerate(GAME_CODE.split(text)):
        for token in [part] if number % 2 else thai_words.split(part):
            found.add(position)
            position += len(token)
    return found


def faults(original: str, built: str) -> list[str]:
    offsets = inserted_offsets(original, built)
    if offsets is None:
        return ["ลบ \\n ที่เพิ่มแล้วไม่ตรงต้นฉบับ"]
    boundaries = word_boundaries(original)
    codes = [found.span() for found in GAME_CODE.finditer(original)]
    found = []
    for offset in offsets:
        if offset not in boundaries:
            found.append("ตัดกลางคำ ICU ที่ %d" % offset)
        if any(start < offset < end for start, end in codes):
            found.append("ตัดกลางรหัสเกมที่ %d" % offset)
        if unicodedata.category(original[offset]) == "Mn":
            found.append("แยกสระหรือวรรณยุกต์ที่ %d" % offset)
    return found


def translated_lines() -> list[tuple[str, str]]:
    found = []
    for folder in (paths.TH_DIR, paths.TH_R18_DIR):
        for path in sorted(glob.glob(os.path.join(folder, "*.tsv"))):
            if path.endswith(".src.tsv"):
                continue
            chapter = os.path.basename(path)[:-4]
            found += [("%s#%s" % (chapter, key), thai) for key, thai in tsv.read_th(path).items()]
    return found


def check_text() -> int:
    lines = translated_lines()
    broken, inserted, changed, too_long, overflow = [], 0, 0, 0, 0
    for name, thai in lines:
        wrapped = line_wrap.wrap(thai)
        broken += ["%s %s" % (name, fault) for fault in faults(thai, wrapped.text)]
        inserted += len(wrapped.inserted)
        changed += bool(wrapped.inserted)
        too_long += wrapped.too_long
        overflow += wrapped.lines > line_measure.MAX_LINES
    print("แถว %d   แถวที่เติม \\n %d   จุดที่เติม %d   ตัดไม่ได้ %d   เกิน %d บรรทัด %d" % (
        len(lines), changed, inserted, too_long, line_measure.MAX_LINES, overflow))
    print("ผิด %d" % len(broken))
    for fault in broken[:20]:
        print("  " + fault)
    return 1 if broken else 0


def expected_texts(source: corpus.Corpus) -> dict[str, dict[int, str]]:
    with open(source.csv, encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    blocks, _ = corpus.split_rows(rows)
    return {name: {index: row["th"].replace("～", "〜") for index, row in found.items()
                   if row["th"].strip()} for name, found in blocks.items()}


def built_faults(source: corpus.Corpus, expected: dict) -> tuple[list[str], int]:
    broken, inserted = [], 0
    for path in scenario.json_files(source.json_dir):
        name = os.path.basename(path)
        wanted = expected.get(name, {})
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        for index, block in enumerate(source.layout.blocks(data)):
            if index not in wanted:
                continue
            built = thai_marks.restore(block[scenario.CN][1])
            offsets = inserted_offsets(wanted[index], built)
            inserted += len(offsets or ())
            broken += ["%s#%d %s" % (tsv.prefix(name), index, fault)
                       for fault in faults(wanted[index], built)]
    return broken, inserted


def compiled_sizes(source: corpus.Corpus) -> dict[str, int]:
    def build_one(path: str) -> tuple[str, int]:
        built = freemote_builder.build(path, source.psb_dir)
        return os.path.basename(built), os.path.getsize(built)

    import freemote
    freemote_builder = freemote.default()
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        return dict(pool.map(build_one, scenario.json_files(source.json_dir)))


def staged(source: corpus.Corpus, folder: str, enabled: bool) -> tuple[corpus.Corpus, dict]:
    label = os.path.join(folder, source.name, "wrapped" if enabled else "plain")
    copy = dataclasses.replace(source, json_dir=os.path.join(label, "json"),
                               psb_dir=os.path.join(label, "psb"))
    shutil.copytree(source.json_dir, copy.json_dir)
    line_wrap.AUTO_WRAP = enabled
    corpus.apply(copy)
    return copy, compiled_sizes(copy)


def snapshot(source: corpus.Corpus, folder: str) -> corpus.Corpus:
    copy = os.path.join(folder, source.name + ".csv")
    shutil.copy(source.csv, copy)
    return dataclasses.replace(source, csv=copy)


def check_sizes(source: corpus.Corpus, extract: str, folder: str) -> int:
    source = snapshot(source, folder)
    capacity_folder = paths.game_file(extract)
    expected = expected_texts(source)
    _, before = staged(source, folder, enabled=False)
    wrapped, after = staged(source, folder, enabled=True)
    broken, inserted = built_faults(wrapped, expected)
    capacity = {name: os.path.getsize(os.path.join(capacity_folder, name)) for name in after
                if os.path.isfile(os.path.join(capacity_folder, name))}
    over_before = sorted(name for name in capacity if before[name] > capacity[name])
    over_after = sorted(name for name in capacity if after[name] > capacity[name])
    spare = min((capacity[name] - after[name], name) for name in capacity)
    print("%s: บท %d  เทียบช่องได้ %d  \\n ที่เพิ่ม %d  ข้อความผิด %d" % (
        source.name, len(after), len(capacity), inserted, len(broken)))
    print("  โตมากสุด %d ไบต์   ที่ว่างน้อยสุด %d ไบต์ (%s)" % (
        max(after[name] - before[name] for name in after), spare[0], tsv.prefix(spare[1])))
    print("  เกินช่องก่อนเติม: %s" % ([tsv.prefix(name) for name in over_before] or "ไม่มี"))
    print("  เกินช่องหลังเติม: %s" % ([tsv.prefix(name) for name in over_after] or "ไม่มี"))
    for fault in broken[:20]:
        print("  " + fault)
    return 1 if broken or over_after or len(capacity) != len(after) else 0


def check_build() -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        return max([check_sizes(source, extract, folder) for source, extract in SOURCES])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    mode = sys.argv[1] if len(sys.argv) > 1 else "text"
    sys.exit({"text": check_text, "build": check_build}[mode]())
