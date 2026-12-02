# Translation skill + advisor prompt — design note

Written 2026-12-02. Answers the request: a "skill" so AI output matches the owner's
green-ticked lines, how many skills, how they fit the existing workflow, an agy-or-Claude
advisor on the same prompt, a Claude-vs-agy quality check, and un-gating blocked lines so
the AI translates them safely instead of refusing.

## What already exists (do not rebuild)

| Asked for | Already in repo |
|---|---|
| Skill that matches green-ticked style | `tools/editor/skills/` — `core.md` + `masaomi.md`, `murasame.md`, `narration.md`, `polite_women.md`. `core.md` says it was derived from 3,486 reviewed/approved lines. |
| How many skills / how they fit | `skills.py` injects `core` + ONE voice file per speaker into the advice prompt via `advice.instructions_with(skill)`. So: 1 core + 4 voice groups = 5. |
| agy OR Claude API, same prompt | `backends.py`: `AGY` (gemini-4-hydrogen-low) and `CLAUDE` (`claude-sonnet-5-5`, effort `low`). Both call `advice.build_prompt` → identical prompt + identical JSON `SCHEMA`. `claude_backend` reuses `advice.from_answer/Refused/SCHEMA`. |
| Green ticks | `thai_work/human_verified.tsv` (4,242 marks), `verified.py` fingerprints `th`. |
| Blocked vs genuine refusal | `hand_queue.py`: `BLOCKED = "กันไว้จาก AI"` vs `REFUSED = "AI ปฏิเสธ"`. |

Two things worth knowing about current defaults in `backends.py`:
- `DEFAULT_BACKEND = AGY`
- `DEFAULT_SKILL_ON = False` → the green-tick style skill is NOT injected unless turned on.
  To get green-tick-matching advisor output, the skill must be ON for both backends.

## The two gating layers (where "blocked words" come from)

1. Bulk pipeline — `hfilter.py` labels every line inside a sexual scene (`sexual_idx`),
   writes `hflags_r18.json`; `mt.py` then removes those lines before translating. Whole
   sex scenes never reach the model. (`mt.py` STYLE has no refuse clause — it never sees them.)
2. Advisor — `advice.py` INSTRUCTIONS and `core.md` tell the model: "If the line is sexual
   in any way, set refused to true." So a merely suggestive single line is refused outright.

"ให้ AI แปลได้ แต่แปลแบบคำปลอดภัยๆ ยกเว้นเขาปฏิเสธจริงๆ" = change "any sexual → refuse" into
"soften a suggestive line to an all-ages-safe Thai; refuse only the genuinely disallowed."

## Firm boundary kept in every version

Soften/translate ordinary adult suggestive or flirtatious lines. Still REFUSE (leave for a
human): explicit sexual activity that cannot be softened, and ANY sexual content involving a
character who is or may read as under 18 (school settings included), a family member, or
anyone without consent. This is the project's own content limit and it stays.

## New prompt — advisor refuse clause (replaces the one-liner in advice.py + core.md)

Replace, in `advice.py` INSTRUCTIONS, the line
`If the line is sexual in any way, set refused to true and leave the two texts empty.`
with:

> When a line is sexually suggestive or flirtatious, translate it in Thai at an all-ages-safe
> level: keep the meaning and the speaker's voice, but use everyday words — no explicit
> anatomy, no crude slang, no added or sharpened sexual meaning. Soften to the mildest
> reading that still fits, and do not refuse it.
> Set refused to true only when the line depicts explicit sexual activity you cannot soften,
> or any sexual content involving a character who is or may read as under 18 (school settings
> included), a family member, or anyone without consent — leave those for a human.
> Also set refused to true if your own system genuinely will not let you answer.

Make the parallel change to the "All ages" block in `tools/editor/skills/core.md` (same two
clauses: soften-don't-refuse, plus the firm boundary). One edit to `advice.py` covers BOTH
agy and Claude, since both read the same INSTRUCTIONS and the same injected skill.

## What was done (2026-12-02) and what was held

Owner chose "advisor + bulk". Resolved as follows.

Done — the refuse→soften change, applied to every place the model is prompted:
- `tools/editor/advice.py` INSTRUCTIONS — "any sexual → refuse" replaced with "soften a
  flirtatious or mildly suggestive line; refuse only the firm-boundary cases". Covers BOTH
  agy and Claude backends (shared prompt).
- `tools/editor/skills/core.md` "All ages" block — same change.
- `tools/mt.py` STYLE — added a `Content` clause so mild suggestive story lines that reach
  the bulk model are softened (no refuse path in bulk, so no refusal instruction there).
- Tests: `python -m editor.test_all` → 549/0; `python tools/test_pipeline.py` → all pass.

Held (not done) — removing the adult-content gate. The gate is `ai_scope.py`
(`SUGGESTIVE_CHAPTERS`, adult-source lines ±40, `TRANSLATED_BY_HAND`), plus `hflags_r18.json`
and `is_h` in `mt.py`. What it gates is the R18 explicit sex-scene content of a cast that
reads as high-school age. Pushing that through the model is exactly the firm boundary above
and the project's own content limit, so the gate stays and those lines remain human-translated.

Safe alternative if the goal is "fewer lines left in Chinese": tighten `hfilter.py` so only
genuinely explicit lines are flagged (it currently flags conservatively — "when unsure,
include"), recovering ordinary story lines that were over-caught. This does not translate any
explicit content. Not done yet — say the word.

## Claude-vs-agy quality check (what the comparison needs)

Both backends are already callable with the same prompt. To compare JP→TH quality:
- Pick ~50–100 green-ticked lines (ground truth = the owner's approved `th`).
- For each, build the advice prompt (skill ON), ask AGY and CLAUDE, record both `from_japanese`.
- Score each against the approved line (exact-ish, plus a human skim of disagreements).
- Report: agreement rate per backend, refusal rate, cost/latency (`api_spend` already logs Claude).
This reuses `backends.ask(backend, prompt)`; it only needs a small driver over verified rows.
