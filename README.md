# The Nonprofit Data Gap

> Using AI to read what nobody reads — 10 days of public-data journalism on whether
> mid-South nonprofits are systematically underfunded versus national peers doing
> identical work.

A 10-day LinkedIn data-journalism series by **Mahendra Aarumalla** (Data Science
Fellow, Memphis TN). Each day is one self-contained, AI-built dashboard on real
public 990 + federal-grant data, deployed to GitHub Pages.

Part of [linkedin-challenge](https://github.com/MahendraAarumalla/linkedin-challenge).
The full brief lives in [MASTER_PLAN_2.md](MASTER_PLAN_2.md) — the source of truth.

## The argument (thematic arc)

The gap exists → it's everywhere → private money skips the region → public money
doesn't fix it → the work is provably identical → here's the trap that keeps them
small → and it's getting worse → verdict.

| Day | Finding |
|-----|---------|
| 1 | Same mission, half the budget — food security (NTEE K31) |
| 2 | It isn't one cause, it's the pattern — across 8–10 NTEE groups |
| 3 | Money pools where wealth already is — foundation $/capita |
| 4 | Public money doesn't close the gap — federal assistance per capita |
| 5 | The work is identical — AI clusters same-work orgs from 990 free-text |
| 6 | Underfunded, then blamed for low overhead |
| 7 | Even the money here is captured at the top — top-10 revenue share |
| 8 | The capacity gap is a people gap — staff + median exec comp |
| 9 | And it's widening — multi-year revenue growth |
| 10 | Synthesis brief + landing index |

## Hard rules (non-negotiable)

- **Public data only. No fabricated numbers.** Every figure traces to a real pulled
  value with a source URL. No number, no post.
- **No organization names anywhere.** Aggregate to region / NTEE category / zip /
  income band only.
- **Economic-geography lens** (zip, income, funding formulas, policy) — never racial
  or demographic framing.
- Lead with the finding, never start a post with "I".
- Live link goes in the **first comment**, never the post body.
- Chart.js (bar/scatter) via CDN only. Visible source link on every chart.

## Structure

```
assets/styles.css       shared design system (DM fonts, teal #0F6E56, scroll-reveal)
assets/charts.js        shared Chart.js helpers (lazy init, destroy-before-redraw,
                        source-link footer, dropdown handler)
day1/ … day10/          thin index.html per day → loads shared assets + data/processed/dayX.json
data/raw/               cached API responses
data/processed/         per-day computed JSON the dashboards read
scripts/                pull_propublica.py, pull_usaspending.py, compute_findings.py,
                        post_to_linkedin.py
posts/dayX.json         post text, first comment, verified number, source URLs
posts/images/           1200×628 post images (dark forest green #0D2B1F + teal)
findings.json           verified number + source(s) per day (TODO-flagged if unverifiable)
```

## Run the pipeline

```bash
pip install -r scripts/requirements.txt
python scripts/pull_propublica.py      # cache 990 financials by NTEE + state
python scripts/pull_usaspending.py     # cache federal assistance by state
python scripts/compute_findings.py     # normalize, hold NTEE+size constant → findings.json + data/processed/
```

Three geographies, never blurred, every comparison normalized per capita and/or per
organization: **(1)** Memphis CSA mid-South metro [W TN + E AR + N MS], **(2)** Census
South region, **(3)** national/peer-metro benchmark.

## Deploy

Static site on GitHub Pages (`.nojekyll`). Push to `main` → live at
`https://mahendraaarumalla.github.io/nonprofit-data-gap/`.

## Scheduler

`scripts/post_to_linkedin.py` posts the `posts/dayX.json` whose `scheduled_date == today`
(once it's `pending`), uploads the image, then adds the first comment. Driven by
`.github/workflows/post-daily.yml`. First post: **START_DATE = 2026-06-29** (10
consecutive weekdays). Requires repo secrets `LINKEDIN_ACCESS_TOKEN`,
`LINKEDIN_PERSON_URN`, and `GMAIL_APP_PASSWORD` (email notifications). Missing
credentials → prints the post for manual posting and exits 0 (never crashes).
