from __future__ import annotations

import copy
import json
import os
import tempfile

import corpus
import line_wrap
import paths
import scenario
import thai_marks

UNTOUCHED = ("ก่อน", "ไม่", "คุณ", "ผู้", "เหมือน", "「abc……？」", "")
STACKED = ("ยิ้ม", "ที่นี่", "เมื่อ", "ขึ้น", "นั้น", "น้ำ", "ค่ำ", "สิทธิ์", "ดี๋", "อึ๊")
BESIDE_TALL_CONSONANT = ("เป็น", "ปี", "ป่า", "ฟ้า", "ปุ่ม", "ฝั่ง", "ฟื้น")


def check_text(check) -> None:
    check("คำที่วรรณยุกต์ไม่ชนอะไร ไม่เปลี่ยน", [thai_marks.place(word) for word in UNTOUCHED],
          list(UNTOUCHED))
    for word in (*STACKED, *BESIDE_TALL_CONSONANT):
        placed = thai_marks.place(word)
        check("%s ใช้อักษรที่จัดตำแหน่งแล้ว และแปลงกลับได้ครบ" % word,
              (placed != word, len(placed) == len(word), thai_marks.restore(placed)),
              (True, True, word))
    check("จัดตำแหน่งซ้ำแล้วได้ผลเดิม", thai_marks.place(thai_marks.place("ยิ้มที่ป่า")),
          thai_marks.place("ยิ้มที่ป่า"))
    check("ไม่มีอักษรสองความหมายใช้รหัสเดียวกัน",
          len(set(thai_marks.CODEPOINTS.values())), len(thai_marks.VARIANTS))


def _write_csv(path: str) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        handle.write("file,idx,speaker_en,jp,en,th,src\n"
                     "900.ks.json,0,,jp,en,ยิ้ม～,0\n"
                     "900.ks.json,ch0,,jp,en,ที่นี่,ch0\n")


def check_game_script(check) -> None:
    block = [[None, text] for text in ("jp", "en", "cn", "tw")]
    texts = {"searchtext": "cn", "speechtext": "cn", "text": "cn"}
    choice = {"language": [copy.copy(texts) for _ in range(4)]}
    with tempfile.TemporaryDirectory() as directory:
        csv_path = os.path.join(directory, "strings.csv")
        _write_csv(csv_path)
        with open(os.path.join(directory, "900.ks.json"), "w", encoding="utf-8") as handle:
            json.dump({"texts": [block], "selects": [choice]}, handle)
        wrapping, line_wrap.AUTO_WRAP = line_wrap.AUTO_WRAP, False
        try:
            corpus.apply(corpus.Corpus("test", directory, directory, csv_path, scenario.R18))
        finally:
            line_wrap.AUTO_WRAP = wrapping
        with open(os.path.join(directory, "900.ks.json"), encoding="utf-8") as handle:
            built = json.load(handle)
    check("บทพูดที่ส่งเข้าเกมใช้อักษรที่จัดตำแหน่งแล้ว",
          built["texts"][0][scenario.CN][1], thai_marks.place("ยิ้ม〜"))
    check("ตัวเลือกที่แสดงบนจอจัดตำแหน่ง แต่ข้อความค้นหาและอ่านออกเสียงเป็นไทยปกติ",
          built["selects"][0]["language"][scenario.CN],
          {"searchtext": "ที่นี่", "speechtext": "ที่นี่", "text": thai_marks.place("ที่นี่")})


def _vertical_span(font, character: str) -> tuple[int, int]:
    glyph = font["glyf"][font.getBestCmap()[ord(character)]]
    return glyph.yMin, glyph.yMax


def _right_edge(font, character: str) -> int:
    return font["glyf"][font.getBestCmap()[ord(character)]].xMax


def check_font(check, skip) -> None:
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return skip("thai marks font", "ไม่มี fontTools")
    path = os.path.join(paths.FONT_VARIANTS, "SourceHanSansSC-Regular.ttf")
    if not os.path.isfile(path):
        return skip("thai marks font", "ไม่มีฟอนต์ใน thai_work/fonts/variants")
    import build_thai_font
    font = TTFont(path)
    build_thai_font.add_placed_marks(font)
    for word in ("ยิ้", "ที่", "มื่", "ขึ้", "นั้"):
        vowel, tone = thai_marks.place(word)[1:]
        check("%s วรรณยุกต์อยู่เหนือสระโดยไม่ทับกัน" % word,
              _vertical_span(font, tone)[0] >= _vertical_span(font, vowel)[1], True)
    for word in ("ป่", "ป้", "ป็", "ปี"):
        check("%s เครื่องหมายไม่ทับหางพยัญชนะ" % word,
              _right_edge(font, thai_marks.place(word)[1]) < _right_edge(font, word[1]), True)
    glyphs = [font.getBestCmap()[code] for code in thai_marks.CODEPOINTS.values()]
    check("ทุกอักษรใหม่กว้าง 0", {font["hmtx"][glyph][0] for glyph in glyphs}, {0})
    count = len(font.getGlyphOrder())
    build_thai_font.add_placed_marks(font)
    check("เพิ่มซ้ำแล้วฟอนต์ไม่งอก", len(font.getGlyphOrder()), count)


def run(check, skip) -> None:
    check_text(check)
    check_game_script(check)
    check_font(check, skip)
