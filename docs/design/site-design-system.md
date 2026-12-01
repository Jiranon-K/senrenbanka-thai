# Site design system

The landing page (`site/`) is plain HTML, CSS and JS. The only build step is `site/build.py`.
It copies the assets and inlines `styles.css` and `app.js` into `index.html`. As separate files
they dropped the Lighthouse mobile score to between 87 and 92. Inlined, it is 99 (median of 3, 2026-12-02).
This file lists names and rules. The live reference is `site/design-system.html` (published at
`/design-system.html`, `noindex`), which reads token values from `styles.css`.

## Direction

The page shows one change, Japanese becoming Thai, with the game's own sword Murasamemaru. The
visitor drags it across a scene. One side speaks Japanese in grey, the other speaks Thai in
colour. The colours are plum lacquer and celadon, both taken from Murasame.

## Tokens

| Group | Names | Use |
|---|---|---|
| Grounds | `--color-lacquer`, `--color-deep`, `--color-ground`, `--color-plum` | Section backgrounds. `--color-ground` is celadon, the only light one. |
| Text | `--color-ink` on celadon; `--color-pale` and `--color-mute` on dark grounds | |
| Accent | `--color-plum`, `--color-plum-2` | Download button on celadon, menu word on hover. |
| Rules | `--color-rule`, `--color-rule-d` | 2px lines, light and dark grounds. |
| Type | `--font-display` (Fahkwang), `--font-body` (Bai Jamjuree, then Zen Kaku for Japanese) | Display is for the site name and large numbers. |
| Size | `--text-body`, `--text-h2`, `--text-num` | Body is 18px. |
| Space | `--space-xs` to `--space-2xl`, `--gutter`, `--side`, `--slant` | `--side` centres a 1440px measure. |
| Motion | `--ease` | |

## Components

| Class | What it is |
|---|---|
| `.hero`, `.pull`, `.blade` | Range input over the scene. `--w` is the sword position in percent. |
| `.grip`, `.hint` | The chibi Murasame from the game eyecatch that marks the drag point. She turns toward the drag. |
| `.button`, `.text-link` | Primary and secondary action. |
| `.cut`, `.cut.r` | Section with a slanted edge. |
| `.words` | Menu words. They join from two halves on scroll. Hover changes colour only. |
| `.slabs`, `.lang` | Four heroines with a Thai and Japanese switch made of radio inputs and `:has()`. |
| `.steel` | Progress as the drawn part of a blade, set by `--v`. |
| `.steps` | Four install steps with uncropped windows. |
| `.wall` | Uncropped screenshots. Each is a link to its file and opens `.lightbox` with JS. |
| `.faq details` | Native disclosure. A link such as `/#faq-smartscreen` opens that answer. |
| `.end` | Closing scene. The shrine yard goes from night to evening on scroll. |
| `.dock` | Download bar on phones while the hero and the ending are off screen. |

## Rules

- Thai dialogue on the page comes from `thai_work/th/` and the Japanese from the game. The
  hero, the four heroines and the closing line are 001#599, 001#749, 301#295, 001#633, 301#278
  and 001#594. All come from chapters the translator has checked.
- Numbers come from the README progress table.
- Without JS the page shows everything; screenshots open as files.
- `prefers-reduced-motion: reduce` removes every animation and transition.
- Scroll motion uses `animation-timeline: view()` inside `@supports`.
- New colours go in as tokens on `:root`.
- The tab icons under `site/assets/icon/` are the head of the chibi Murasame on `--color-plum-2`.
- The README pictures under `docs/readme/` use the same tokens, fonts and art as the page.
- Game art under `site/assets/` and `docs/readme/` follows R12 in [RULES.md](../RULES.md).
- Fonts under `site/assets/fonts/` are subsets from Google Fonts, all under the OFL. After a
  change to Japanese text, rebuild `zen-kaku-700-ja.woff2` with the new characters.

## Hallmark record

The no-comments check does not accept the Hallmark stamp in `styles.css`, so it is kept here.

```
Hallmark · v2.0.0 · genre: atmospheric · theme: custom · idea: "Murasamemaru cuts Japanese into Thai" · vibe: "shrine at night, black lacquer, clear choices" · hero: the game's own sword is the handle between two lightings of one hall · nav: wordmark and four words on the edge · footer: three plain lines and links · signature: a sword the visitor drags through the scene · posture: plum lacquer and celadon, both taken from Murasame · axes: mid/high-contrast-sans/chromatic-green · mode: redesign · redesign: full · built: page
Hallmark · pre-emit critique: P4 H5 E4 S5 R4 V5 · weakest: R, the slanted edge repeats; only section joints and slabs use it
Hallmark · waive 83 · the owner asked for the game's own art to carry the page · every picture is a scene, a heroine or a real screenshot
Hallmark · waive 39b · the tall controls are the seven screenshots that open the lightbox · a picture is the control
Hallmark · waive 59 · sections meet on one slanted cut, so the gap is inside each band · 94px or more of padding on each side
```

## Checking changes

```bash
python site/build.py
python -m http.server 8765 --directory _site
```

`build.py` runs in CI and fails on a missing asset or an undefined `var(--x)`. Check at 360px
and 1280px, with the keyboard only, with JS off, and with reduced motion on.
