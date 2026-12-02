import base64
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
README = REPO / "README.md"
SITE_ASSETS = REPO / "site" / "assets"
OUT = REPO / "docs" / "readme"

GROUND = "#afe1af"
INK = "#270f29"
ROWS = [
    ("เนื้อเรื่องหลัก", "เนื้อเรื่องหลัก เล่นได้จนจบทุกเส้นทาง"),
    ("ฉากเพิ่มจากแพตช์ R18", "ฉากเพิ่มจากแพตช์ R18"),
    ("Human verify", "ผู้แปลอ่านตรวจแล้ว"),
]
LAYOUTS = {
    "progress.svg": {
        "width": 800, "row": 126, "top": 40, "number": (44, 72, 60), "sword": (290, 24, 466), "label": (290, 108, 25),
    },
    "progress-m.svg": {
        "width": 390, "row": 168, "top": 28, "number": (24, 58, 54), "sword": (24, 76, 342), "label": (24, 146, 22),
    },
}
FONTS = [
    ("Fahkwang", 700, "fahkwang-700-latin"),
    ("Bai Jamjuree", 400, "bai-jamjuree-400-thai"),
    ("Bai Jamjuree", 400, "bai-jamjuree-400-latin"),
]
SWORD_RATIO = 106 / 900


def data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def font_face(family: str, weight: int, name: str) -> str:
    uri = data_uri(SITE_ASSETS / "fonts" / f"{name}.woff2", "font/woff2")
    thai = "unicode-range:U+0E01-0E5B;" if name.endswith("thai") else ""
    return f'@font-face{{font-family:"{family}";font-weight:{weight};{thai}src:url({uri}) format("woff2")}}'


def read_values(readme: str) -> list[str]:
    values = []
    for row, _ in ROWS:
        found = re.search(rf"^\| {re.escape(row)}[^|]*\| \*\*([\d./]+%?)", readme, re.M)
        if found is None:
            raise ValueError(f"README.md has no progress row for {row}")
        values.append(found.group(1))
    return values


def percent(value: str) -> float:
    if value.endswith("%"):
        return float(value[:-1])
    done, total = value.split("/")
    return 100 * int(done) / int(total)


def render_row(layout: dict, index: int, value: str, label: str) -> str:
    top = layout["top"] + index * layout["row"]
    number_x, number_y, number_size = layout["number"]
    sword_x, sword_y, sword_width = layout["sword"]
    label_x, label_y, label_size = layout["label"]
    height = sword_width * SWORD_RATIO
    image = f'x="{sword_x}" y="{top + sword_y}" width="{sword_width}" height="{height:.1f}" href="#sword"'
    drawn = sword_width * percent(value) / 100
    return (
        f'<text class="n" x="{number_x}" y="{top + number_y}" font-size="{number_size}">{value}</text>'
        f'<use {image} opacity=".24"/>'
        f'<clipPath id="c{index}"><rect x="{sword_x}" y="{top + sword_y - 20}" width="{drawn:.1f}" height="{height + 40:.1f}"/></clipPath>'
        f'<g clip-path="url(#c{index})"><use {image}/></g>'
        f'<text class="l" x="{label_x}" y="{top + label_y}" font-size="{label_size}">{label}</text>'
    )


def render(layout: dict, values: list[str]) -> str:
    width = layout["width"]
    height = layout["top"] * 2 + layout["row"] * len(ROWS)
    fonts = "".join(font_face(*font) for font in FONTS)
    sword = data_uri(SITE_ASSETS / "art" / "sword-m.webp", "image/webp")
    summary = ", ".join(f"{label} {value}" for value, (_, label) in zip(values, ROWS))
    rows = "".join(render_row(layout, i, values[i], label) for i, (_, label) in enumerate(ROWS))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">'
        f"<title>{summary}</title>"
        f'<style>{fonts}.n{{font-family:"Fahkwang",serif;font-weight:700;fill:{INK}}}'
        f'.l{{font-family:"Bai Jamjuree",sans-serif;fill:{INK}}}</style>'
        f'<defs><symbol id="sword" viewBox="0 0 900 106"><image width="900" height="106" href="{sword}"/></symbol></defs>'
        f'<rect width="{width}" height="{height}" fill="{GROUND}"/>{rows}</svg>\n'
    )


def stale_files() -> list[str]:
    values = read_values(README.read_text(encoding="utf-8"))
    stale = []
    for name, layout in LAYOUTS.items():
        path = OUT / name
        if not path.is_file() or path.read_text(encoding="utf-8") != render(layout, values):
            stale.append(name)
    return stale


def main() -> int:
    values = read_values(README.read_text(encoding="utf-8"))
    for name, layout in LAYOUTS.items():
        (OUT / name).write_text(render(layout, values), encoding="utf-8", newline="\n")
    print(f"wrote {len(LAYOUTS)} files: {', '.join(values)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
