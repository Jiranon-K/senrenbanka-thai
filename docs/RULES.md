# Rules

Invariants the code depends on. Breaking most of them corrupts data **without
an error**. Each one names the check that enforces it; if a rule has no
check, add one before relying on it. Run every check with:

```bash
python tools/test_pipeline.py
```

The code itself carries no comments. The rule lives here, the check lives
in tests, and the vocabulary lives in [CONTEXT.md](../CONTEXT.md).
The longer background notes that used to sit at the top of each module are in
[internals.md](internals.md).

| # | Rule | Why | Enforced by |
|---|---|---|---|
| R1 | The all-ages track uses `scenario.ALL_AGES`, the R18 track uses `scenario.R18`. Never swap them or merge them into one layout. | The two layouts count blocks differently in 70 of 86 scenarios (46,303 vs 45,208 blocks). `strings_cn.csv` and `thai_work/th/*.tsv` are numbered by `ALL_AGES`. Swapping them shifts 45,182 translated lines onto the wrong speakers, with no error. | `test_layouts_differ`, `test_corpus_layouts` |
| R2 | `Layout.blocks` / `Layout.choices` yield parent before children, left to right. Do not change the walk order. | The yield order *is* the `idx` stored in every CSV and TSV. | `test_walk_order` |
| R3 | Thai goes into slot 2 (`CN`). Names containing `cn` (`pipeline_cn.py`, `strings_cn.csv`, `json_cn`) describe that mechanism and must not be renamed to `th`. | The player selects "Chinese (Simplified)" to see Thai. The engine is not modified. | `test_layouts_differ` (`CN == 2`) |
| R4 | Archive writes use the keystream: `newEnc = newPlain (padded to the original size) XOR (origEnc XOR origPlain)`. Never touch `adlr`. A replacement must not be larger than the original entry. | The game regenerates the keystream from the untouched `adlr`. A larger file has no keystream to cover it. | `test_xp3_roundtrip`, `test_xp3_guards` |
| R5 | Copy `entry.stored` bytes, not `entry.size`. | Compressed entries store fewer bytes than their size (318 of 1,278 in `data.xp3`). Copying `size` drags in the neighbouring entry. | `test_xp3_compressed` |
| R6 | Entries that point at the same byte range share one payload when the archive is rebuilt. | `data.xp3` has 13 shared ranges (26 MB). Copying each one separately grows the file for no reason. | `test_xp3_shared_payload` |
| R7 | Keep the Yuzusoft `sen:` blob that sits before the index. | Without it the game will not load the archive. | `test_xp3_roundtrip` |
| R8 | FreeMote failures raise `FreeMoteError`. Never discard its exit code or output. | A failed build used to drop a scenario from the pack silently. | `test_freemote` |
| R9 | `install.bat` and the GUI installer act on the same target table (`tools/targets.py`). | The `.bat` runs on machines without Python; the two must stay byte-for-byte equivalent in effect. | `test_targets_table`, `test_generated_bat_matches_shipped`, `gui/test_core.py`, `test_installer.sh` |
| R10 | Never patch halfway: if `adult.xp3` exists but cannot be patched, fail the whole install. | Half-patched installs show Chinese silently, which is the hardest failure to diagnose. | `gui/test_core.py` |
| R11 | Back up by rename, not copy; check SHA256 before touching any file. | `adult.xp3` is 855 MB. The hash tells "already patched", "Steam updated" and "different R18 build" apart. | `gui/test_core.py` |
| R12 | Never commit game files or Yuzusoft artwork (`tools/gui/ui/bg.png`, `logo@*.png`, `icon.ico`). **Exception:** in-game screenshots under `docs/screenshots/` (at most 1600 px wide), shown in the README with a copyright line. | Not ours to distribute. Screenshots that show the translation are allowed by the owner's decision (2026-10-31); extracted assets, crops and full-resolution art are not. | `.gitignore` (deny-all, then allow); `test_screenshots_rule` |
| R13 | `tools/gui/` must not import `paths.py` or anything under `tools/gui/build/`. | The installer ships as an `.exe` to machines with no repo. | `build_gui.py` asserts |
| R15 | Build every patched archive from the pristine file named in `targets.Target.orig`. `data.xp3` has one builder (`ui_assets.build_data`): `data.xp3.bak` → 3 fonts → UI text → one save. Every other entry must stay identical to `data.xp3.bak`. | `data.xp3.orig` was copied after the font swap. Building from it carried a blanked `main/imagedressmap.txt` into v1.2 that no tool produced. | `test_corpus_layouts` (pristine names); entry diff against v1.2 recorded in commit `8cdeaf5` |
| R14 | The R18 scripts must be packed into both `adult.xp3` and `patch_extra.xp3`. | The game has been observed reading `patch_extra.xp3`. | none yet — manual check in `tools/R18_COMPAT.md` |
| R16 | A translated UI text file that another target archive also carries must be packed into that archive too (`ui_assets.SHADOWED`). | `patch.xp3` holds its own `help_sys_cn.txt`, which the game loads instead of the Thai one in `data.xp3`, so the settings-screen help stayed Chinese. | `test_ui_text_shadowing` |
| R17 | A scenario whose full Thai does not fit its archive entry (R4) is listed in `corpus.SHARES_THAI_WITH_LATER_SLOTS`: its Thai is written into the CN slot and every slot after it (TW, and KO on the R18 track). Never drop or summarize content to make a scenario fit; when sharing alone is not enough, only wording of equal meaning may be tightened. Never list a scenario that fits without it. | The scenario file stores identical strings once, so sharing frees the bytes the other slots used. Chapter 114 was summarized to fit and lost most of its content. A player who selects Traditional Chinese or Korean sees Thai in a listed chapter. | `test_thai_shared_with_later_slots`; `pack` prints `SKIP` for any scenario that still does not fit |
| R18 | `corpus.apply` writes on-screen Thai through `thai_marks.place`, and `build_thai_font.add_placed_marks` gives the fonts a glyph for every codepoint it uses. Ship the scripts and `data.xp3` together. TSV and CSV files keep plain Thai. | The game draws one character at a time with GDI and never runs the font's GPOS and GSUB tables, which raise a tone above an upper vowel and move marks off ป ฝ ฟ. A script with placed marks shows boxes under an older font. | `test_thai_marks_do_not_collide` |
| R19 | Automatic line breaks come only from `line_wrap.wrap`, exist only in built scripts, and are added after a space, never in place of one. TSV and CSV files never receive them. `line_wrap.AUTO_WRAP` applies them to every chapter; it was turned on after `measure_line_width.py` predicted the game's own break on at least 10 rows with no miss, and a new window width needs the same proof. Rows with a `%N;` size code get none until a wrapped one has been measured. Chapters in `NO_ROOM_FOR_BREAKS` never get one, because the added bytes no longer fit their archive entry (R4). | The game's dual-language window can delete every `\n`; a replaced space would join two words. The window width is not read from the game, so it has to be measured. | `python tools/check_line_wrap.py text` and `build` |
