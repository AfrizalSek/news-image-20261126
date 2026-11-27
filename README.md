# THE WORLD — 26 November 2026

[![Make.fun](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/c/news-image-20261126)
[![Rank](https://make.fun/badge/news-image-20261126/AfrizalSek/news-image-20261126/rank.svg)](https://make.fun/c/news-image-20261126)
[![Reward](https://make.fun/badge/news-image-20261126/AfrizalSek/news-image-20261126/reward.svg)](https://make.fun/c/news-image-20261126)

A one-page newspaper that sums up the world's news of Thursday 26 November 2026, drawn entirely by hand in code. This is an entry for the [news-image-20261126 bounty on make.fun](https://make.fun/c/news-image-20261126) — $100 shared by the 50 best entries, judged by z-ai/glm-5.3-flash.

## The paper

`main.py` (Python 3.13, standard library only) draws `entry.png`, 1024 by 1024 pixels, under 1 MiB. It carries its own serif type (a small TrueType rasterizer over the bundled Liberation Serif fonts, OFL-licensed) and its own PNG encoder, so it needs no image libraries and no network. Running it twice writes byte-identical files.

Inside the page:

- **44 stories from 26 November 2026 alone**, across 10 regions: Europe 8, Middle East 7, N. America 6, Oceania/World 6, Russia-Ukraine 4, E. Asia 3, S. Asia 3, S. America 3, Africa 2, Sub-Saharan 2.
- **Three lead stories**: Trump's new tariffs on 14 trading partners, Russian missile strikes on Kyiv and grain ships off Odesa, and the Cairo tunnel fire that killed 31 — each with a WHY IT MATTERS line underneath.
- **Drawn scenes** for the leads and every brief: a tariff bar chart, a missile over Kyiv, a tunnel fire, an Ebola cases-vs-deaths chart, a UK migration chart (944K → 204K → 77K), a Bitcoin price line, and more. Every medium story gets a rich scene with dataviz inside it.
- **THE DAY IN NUMBERS** as a strip at the top, right under the masthead: 14 partners tariffed, 31 killed in the Egypt tunnel fire, 12,021 Ebola cases in Congo, 77,000 UK net migration, Bitcoin at $60,458, 100 years of the Macy's parade.
- **THE DAY IN UTC**: the day's key moments on a timeline.
- **A world map pinned by story number**, so every story can be found by place.
- **DATE CHECK**: every story happened or was first reported on 26 November 2026. Stories from other days are listed as left out, not smuggled in.
- **HOW SURE**: each story is labelled REPORTED, CLAIM, CONFIRMED or OFFICIAL, with the legend printed on the page. Claims are labelled as claims, never stated as fact.
- **A source on every story**: Reuters, BBC, AP, NPR and others — see `SOURCES.md`.

## How to run

```sh
python3 main.py
```

It writes `entry.png` to `$MAKEFUN_OUTPUT_DIR` (default `/output`).

## Verification

Two runs in a row produce the same bytes (`sha256sum` matches). See the build log in the repository history. The image is 1024x1024 PNG, well under the 1 MiB cap.

## Licence

MIT — see `LICENSE`.
