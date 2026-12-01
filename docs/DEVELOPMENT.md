# สำหรับนักพัฒนา

อ่าน **[CONTEXT.md](../CONTEXT.md)** ก่อนแก้โค้ด คำว่า "CN" ในชื่อไฟล์ไม่ได้แปลว่าภาษาจีน
และ "repo" กับ "โฟลเดอร์เกม" เป็นคนละโฟลเดอร์กัน

```
tools/
  paths.py       ที่อยู่ของทุกอย่าง (REPO กับโฟลเดอร์เกม) ประกาศไว้ที่เดียว
  xp3.py         อ่าน/เขียน archive .xp3 ด้วย keystream (ไม่ต้องรู้คีย์)
  scenario.py    เดินบทพูดในสคริปต์ มีสอง layout: ALL_AGES / R18
  targets.py     ตารางไฟล์ที่แพตช์แตะ -> manifest.json + ชิ้นส่วนของ .bat
  pipeline_cn.py สายแปล all-ages : decompile/export/import/recompile/pack
  port_r18.py    สายแปล R18 (align ด้วยข้อความ JP ไม่ใช่ index)
  tsv.py         งานประจำวันกับ thai_work/th/*.tsv : dump / merge / align
  mt.py          แปลด้วย Claude API (Message Batches) ผูกกับ idx + ตรวจบรรทัดเลื่อน
  hfilter.py     คัดบรรทัดฉาก H ออกจาก R18 ก่อนส่ง mt.py
  thai_marks.py  จัดตำแหน่งวรรณยุกต์ไม่ให้จมกับสระบน
  ui_assets.py   ข้อความเมนู/ระบบใน data.xp3 : pack-text (ดู docs/ui-translation.md)
  ui_render.py   วาดไทยทับเมนูภาพ ตามตาราง ui_labels.tsv -> thai_work/ui/th/ (pip: uharfbuzz freetype-py)
  qc.py          ตรวจก่อน pack: ไม่แปล / ไม่มี glyph / tag หาย / ล้นกล่อง
  track.py       สแกนความคืบหน้า -> scenarios.json + PROGRESS.md
  build_release.py  ทำชุดติดตั้ง (diff -> ตรวจย้อนกลับ -> .bat -> zip)
  gui/           ตัวติดตั้งแบบหน้าต่าง (tkinter, native Win32)

thai_work/       คำแปลไทยทั้งหมด + progress tracker + glossary
```

## ทำชุดติดตั้งเอง

```powershell
python tools/build_release.py --version 1.4.1 --gui
```

## เทส

```powershell
python tools/test_pipeline.py           # xp3 / scenario / targets ไม่ต้องมีเกม
python tools/gui/test_core.py           # ตรรกะตัวติดตั้ง
python tools/gui/test_app.py --no-input # หน้าจอตัวติดตั้ง
bash   tools/test_installer.sh <ชุดติดตั้ง>
```

## คู่มือละเอียด

[THAI_TRANSLATION_GUIDE.md](../tools/THAI_TRANSLATION_GUIDE.md) ·
[R18_COMPAT.md](../tools/R18_COMPAT.md) · [tools/gui/README.md](../tools/gui/README.md)

## ภาพในตัวติดตั้ง

โลโก้กับแผงภาพในตัวติดตั้งตัดมาจากภาพในเกม และไม่ได้อยู่ใน repo
ถ้า `git clone` มาจะได้ตัวติดตั้งแบบไม่มีภาพ สร้างภาพเองได้ด้วย
`tools/gui/build/make_logo.py` และ `make_bg.py`
