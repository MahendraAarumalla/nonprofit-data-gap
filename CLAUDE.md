# CLAUDE.md — The Nonprofit Data Gap

Context for future Claude Code sessions. **[MASTER_PLAN_2.md](MASTER_PLAN_2.md) is the
source of truth**; this file is the operational summary.

## Purpose
A 10-day LinkedIn data-journalism series by Mahendra Aarumalla (Data Science Fellow,
Memphis TN). Each day = one AI-built dashboard on real public 990 + federal-grant data,
investigating whether mid-South nonprofits are systematically underfunded versus national
peers doing identical work. Thematic arc (the argument tightens daily), geography is the
constant. Goal: CEO-level attention; demonstrate real AI + public-data skill.

## Hard rules (non-negotiable)
- **Public data only. No fabricated numbers.** Every figure traces to a real pulled value
  with a source URL. No number, no post — scaffold + TODO + flag in `findings.json` instead.
- **No organization names anywhere.** Aggregate to region / NTEE category / zip / income
  band only. Highest-risk days: 5 (free-text) and 7 (concentration).
- **Economic-geography lens** (zip, income, funding formulas, policy) — never racial/demographic.
- Lead with the finding; never start a post with "I". Link in the **first comment**, not the body.
- Chart.js (bar/scatter) via CDN only, no D3. Two-line comparison + dropdown over animations.
- Visible source link on every chart.

## Stack + palette
- Static HTML on GitHub Pages (`.nojekyll`). Repo: `nonprofit-data-gap`.
  Live: `https://mahendraaarumalla.github.io/nonprofit-data-gap/`.
- Fonts: DM Serif Display (headers) + DM Sans (body). Color system: teal `#0F6E56`.
  Post images: 1200×628, dark forest green `#0D2B1F` bg + teal accent.
- Shared: `assets/styles.css` (design system) + `assets/charts.js` (Chart.js helpers:
  lazy init, destroy-before-redraw, source-link footer, dropdown) + `assets/day.js`
  (generic day renderer: reads `data/processed/dayX.json`, falls back to a TODO state
  from `findings.json` so every page works standalone).

## Methodology spine (locked)
Three geographies, never blurred: (1) Memphis CSA mid-South metro [W TN + E AR + N MS],
(2) Census South region, (3) national/peer benchmark. Normalize everything per capita
and/or per organization. Hold NTEE category + size band constant. See `scripts/geo.py`
for the CSA zip operationalization and `scripts/compute_findings.py` for denominators
(published 2020 Census — the Census *API* now requires a key, so figures are transcribed
from published tables with source URLs).

## 10-day schedule (START_DATE 2026-06-29, consecutive weekdays)
1 Same mission, half the budget (food K31) · 2 the pattern across NTEE groups ·
3 foundation $/capita · 4 federal grants/capita · 5 AI clusters same-work orgs ·
6 overhead/starvation · 7 top-10 revenue concentration · 8 staff + exec comp ·
9 multi-year growth · 10 synthesis + index.

**Status:** Day 1 verified (mid-South food orgs = 46% of national median budget).
Day 4 verified (TN/AR/MS federal grants = 65% of national/capita). Days 2,3,5,6,7,8,9,10
TODO-flagged in `findings.json` until their data verifies.

## Data lives in
- `data/raw/` cached API responses. `financials_<CAT>.json` (consolidated ProPublica),
  `usaspending/`, `census_pop.json` are committed; the bulky per-org/per-search caches
  are gitignored.
- `data/processed/dayX.json` — exactly what each dashboard reads.
- `findings.json` — verified number + source(s) per day (or the TODO note).

## Run the pipeline
```bash
python3 -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt
# ProPublica per category (keyword surfaces sparse sub-codes; CSA filter uses detail ZIP):
.venv/bin/python scripts/pull_propublica.py --category K31 --ntee-id 5 --code-prefix K3 --query "food,pantry,hunger,meal,nutrition"
.venv/bin/python scripts/pull_usaspending.py --fy 2024
.venv/bin/python scripts/compute_findings.py        # → findings.json + data/processed/
```
To add a verified day: pull its category, extend the day function in `compute_findings.py`,
re-run, then fill `posts/dayX.json` copy + generate its image.

## Scheduler
`scripts/post_to_linkedin.py` posts the `posts/dayX.json` whose `scheduled_date == today`
(America/Chicago) and `status == "pending"`: uploads `image_path`, publishes the body,
adds `first_comment` (isolated). Gates on 9am Central; manual `workflow_dispatch` skips the
gate. Missing creds → prints the post for manual posting and exits 0 (never crashes).
`--dry-run` and `NDG_TODAY=YYYY-MM-DD` for testing. Driven by
`.github/workflows/post-daily.yml`. Secrets: `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_PERSON_URN`,
`GMAIL_APP_PASSWORD`.

## Post images
1200×628, `#0D2B1F` background, teal accent, DM fonts, the day's bignum + headline +
"Day X of 10" + a source line. Stored at `posts/images/dayX.png`. A day isn't postable
until its image exists (the scheduler skips safely otherwise).
