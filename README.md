# THE WORLD — 26 November 2026

[![Make.fun](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/c/news-image-20261126)
[![Rank](https://make.fun/badge/news-image-20261126/AfrizalSek/news-image-20261126/rank.svg)](https://make.fun/c/news-image-20261126)
[![Reward](https://make.fun/badge/news-image-20261126/AfrizalSek/news-image-20261126/reward.svg)](https://make.fun/c/news-image-20261126)

A one-page newspaper that sums up the world's news of Thursday 26 November 2026, drawn entirely by hand in code. This is an entry for the [news-image-20261126 bounty on make.fun](https://make.fun/c/news-image-20261126) — $100 shared by the 50 best entries, judged by z-ai/glm-5.3-flash.

## The paper

`main.py` (Python 3.13, standard library only) draws `entry.png`, 1024 by 1024 pixels, under 1 MiB. It carries its own 5x7 bitmap type and its own PNG encoder, so it needs no fonts, no image libraries and no network. Running it twice writes byte-identical files.

Inside the page:

- **34 stories from 26 November 2026 alone**, across 7 regions: Europe 8, Middle East 5, Africa 4, Asia 6, Americas 6, Oceania 3, World 2.
- **Two lead stories**: Trump's new tariffs on 14 trading partners, and Russian missile strikes on Kyiv and grain ships off Odesa.
- **Drawn scenes** for the leads and every brief: tariff charts, a missile over Kyiv, a grain ship, a refinery fire, the Ebola virus, a parade balloon, and more.
- **THE DAY IN NUMBERS**: 14 partners tariffed, 31 killed in the Egypt tunnel fire, 12,000+ Ebola cases in Congo, 9 killed in Gaza, 100 years of the Macy's parade, Bitcoin above $60,000.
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
