# The Saturday Dispatch — 28 November 2026

[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![rank](https://make.fun/badge/news-image-20261128/kitworks-lab/mf-news-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)
[![reward](https://make.fun/badge/news-image-20261128/kitworks-lab/mf-news-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261128)

Entry for the make.fun competition **news-image-20261128**: *Sum up 28 November's world news in one image.*

![entry](entry.png)

## Concept

An asymmetric, illustrated weekend front page, styled after the *FT Weekend*, *The Economist* and *Le Monde*, dated
**SATURDAY, 28 NOVEMBER 2026**. It carries 14 dispatches from 6 continents, each with a numbered pin on a world map:

- **Lead** (1–6): ITLOS rejects Argentina's Falklands oil bid · Taiwan local elections · Myanmar airstrikes ·
  OpenAI counter-sues Apple · Gaza clinic strike & Israeli PM rotation offer · Ukraine–Russia grid strikes & the sub *Perm*.
- **Briefs** (7–8): Afghan school blast & UK DWP cyber incident · All Blacks–England, Davis Cup, EPL.
- **Wire** (9–14): Europe, Americas, Africa, diplomacy & trade, space & science, rights & media.

Every illustration is drawn in code. There are no stock photos and no generative imagery.

## Architecture

| File | Role |
| --- | --- |
| `scripts/news_data.py` | Stories, sources, map coordinates, palette, fonts, layout grid |
| `scripts/world_map.py` | Multi-polygon equirectangular world map, collision-relaxed numbered pins, legend |
| `scripts/illustrations.py` | Bespoke vector illustrations (stories 1–6) and mini emblems (7–8), 4x supersampled |
| `scripts/render_dispatch.py` | Page layout at 2048², LANCZOS to 1024², `textbbox` fit/overlap/contrast asserts, PNG audit |
| `main.ts` | Node stdlib-only validator and byte-exact copier for `entry.png` |

Rendering uses only Pillow and numpy, plus Windows fonts (Georgia, Segoe UI, Bahnschrift, Consolas). Override the font directory with `DISPATCH_FONT_DIR`.

## Verify

```sh
python scripts/render_dispatch.py          # renders entry.png + qa/preview_300.png, runs audit
MAKEFUN_OUTPUT_DIR=out/run1 node main.ts   # validates PNG (signature, IHDR, CRC32, IEND, <= 1 MiB) and copies
MAKEFUN_OUTPUT_DIR=out/run2 node main.ts   # SHA-256 must match run1
```

The render fails loudly if any text overflows its container, any two text boxes overlap, or text contrast drops below 4.5:1. It also fails if
pins collide, a region is blank, or the PNG breaks size or format limits.