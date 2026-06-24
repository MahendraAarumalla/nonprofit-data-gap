# 10-Day LinkedIn AI Challenge #2 — Master Plan
## The Nonprofit Data Gap: Using AI to Read What Nobody Reads

## Who I am
Mahendra — Data Science Fellow in Memphis, TN. M.S. Data Science (University of
Memphis), Microsoft Generative AI certified. Currently at Peer Power Foundation.
Proficient in Python, SQL, PostgreSQL, FastAPI. Claude Pro ($20/mo) + Claude Code
extension in VS Code.

## The challenge
10 consecutive days posting on LinkedIn. Each day: build one AI-powered dashboard
that reads public 990 filings and grant data to investigate a single question —
are Southern / mid-South nonprofits systematically underfunded compared to
national peers doing identical work? Goal: attract CEO-level attention,
demonstrate real AI + data skills on public data nobody else is reading.

Arc: THEMATIC, not geographic. Challenge 1 was the geographic zoom-out
(Memphis → TN → South → US). This one is an argument that tightens day by day.
Geography is the constant — every chart compares mid-South vs. national — while
the QUESTION progresses. The spine: the gap exists → it's everywhere → private
money skips the region → public money doesn't fix it → the work is provably
identical → here's the trap that keeps them small → and it's getting worse → verdict.

## Core rules
- Public data ONLY
- No organization names anywhere — aggregate to region / category / zip / income level only
- Lens is ECONOMIC GEOGRAPHY (zip codes, income, funding formulas, policy decisions)
  — NEVER racial or demographic framing
- Lead with the FINDING, not the tool — never start a post with "I"
- One verified number per day before the post ships — no number, no post
- Every build gets a live deployed URL (not just a screenshot)
- Live link goes in the FIRST COMMENT, not the post body (LinkedIn suppresses outbound-link reach)
- No AI-generated quotes — only real, verbatim, sourced text
- Chart.js (bar / scatter) only — no D3 maps (they failed in-browser)
- Two-line comparison charts with dropdowns over bar-race animations
- One new chat per day inside this project for each build

## Deployment stack (all free)
- GitHub repo: mahendraaarumalla.github.io/nonprofit-data-gap/   [confirm repo name]
- GitHub Pages hosts all static HTML dashboards
- URL structure: /day1, /day2 ... /day10 + index page on day 10
- Daily git loop: add → commit → push (continuous deployment)

### Dashboard build conventions (inherited from Challenge 1)
- One self-contained index.html per day
- Chart.js via CDN — no npm / build tools
- Fonts: DM Serif Display (headers) + DM Sans (body), Google Fonts
- Color system: teal #0F6E56
- Scroll-reveal animations, lazy chart initialization, destroy-before-redraw pattern
- Visible source link on every chart (credibility > polish)

## Public data sources
- ProPublica Nonprofit Explorer — 990 financials, NTEE codes, full-text filings (the workhorse)
- USASpending.gov — federal grants & contracts to nonprofits by state / agency / program
- NCCS (Urban Institute) — sector-level aggregates by state / region / subsector (the denominators)
- Candid / GuideStar — foundation grants, foundation assets, nonprofit financials
- IRS Tax Exempt Search — registration & determination data, org counts

## Methodology spine (LOCK BEFORE DAY 1)
- Three geographies, never blurred:
  1. mid-South metro — Memphis CSA (western TN, eastern AR, northern MS)
  2. Census South region
  3. national / peer-metro benchmark
  Every chart is one of these against the others.
- Normalize everything — per capita and/or per organization. Raw totals are
  dominated by population and by a handful of giant hospitals; normalization is
  what makes the comparison honest and kills the obvious rebuttal.
- Hold NTEE category AND size band constant when comparing. Same work, same scale,
  different geography.
- Naming: aggregate to region / category / zip / income band only. Two highest-risk
  days for this rule: Day 5 (free-text) and Day 7 (concentration).

## Published research (thesis support — for citing & triangulation)
These confirm the direction before any filing is pulled. Cite the geographic /
economic findings; ignore demographic framing.
- NCRP & Grantmakers for Southern Progress, "As the South Grows: On Fertile Soil" —
  documents a per-capita grantmaking gap between the Deep South and the rest of the US.
  nonprofitquarterly.org/philanthropy-deep-south/
- NCRP, "The Trouble with Rural" — philanthropic giving to rural areas is
  disproportionately low relative to population. ncrp.org
- "Mapping Philanthropic Support of Science" (arXiv 2206.10661) — philanthropy is
  intensely local: ~35% of grants go to the donor's home state vs. ~5% expected at
  random (~7x). The structural engine of the gap.
- Charity Navigator, "Are We Failing the South?" — lower per-capita income in the
  South means less local disposable income for giving. charitynavigator.org
- Fidelity Charitable, "2025 Geography of Giving" — giving patterns vary by region
  and sector.

## 10-Day Build Schedule

**Day 1 — "Same mission. Half the budget."**
The hook. One relatable, high-need category (food security, NTEE K31). Median
operating scale for mid-South orgs vs. national median, same NTEE code.
Source: ProPublica (990 Part I / IX) filtered by NTEE + state.

**Day 2 — "It isn't one cause. It's the pattern."**
Run Day 1's comparison across 8–10 NTEE major groups. The mid-South discount holds
across N of M categories — systemic, not cherry-picked.
Dashboard: two-line comparison chart + category dropdown.
Source: ProPublica + NCCS aggregates.

**Day 3 — "The money pools where the wealth already is."**
Foundation dollars per capita by region + the locality mechanism (foundations give
~local). Thin local capital AND little out-of-region backfill.
Dashboard: bar (grant $/capita) or scatter (foundation assets/capita).
Source: Candid / Foundation Directory + NCCS.

**Day 4 — "Public money doesn't close the gap."**
Federal assistance to nonprofits per capita (or per org) by state. Federal flows
track population & formula, not need. Optional: federal dependency ratio (federal $
as share of revenue) — timely given 2025–26 federal grant cuts.
Source: USASpending.gov nonprofit recipients + IRS org counts (denominator).

**Day 5 — "The work is identical. AI read 10,000 mission statements to prove it."**
Method showpiece. Parse 990 free-text fields (mission, program accomplishments,
Schedule O), cluster orgs doing the same work, show the funding gap WITHIN matched
clusters.
Dashboard: matched-pairs scatter colored by region.
Source: IRS e-file XML / ProPublica full-text.
GUARDRAIL: clusters only, no org names; any surfaced text is real & sourced.

**Day 6 — "Underfunded, then blamed for low overhead."**
The starvation cycle. Program-expense & overhead ratios, mid-South vs. national,
same category & size. Leaner-funded orgs can't invest in fundraising/infrastructure
— self-reinforcing trap.
Source: 990 Part IX functional expenses. (Frame via Bridgespan "Pay What It Takes" literature.)

**Day 7 — "Even the money that's here is captured at the top."**
Concentration: the ten largest orgs in the state/region hold X% of total sector
revenue — most are hospitals/universities. The long tail is more starved than the
aggregate shows.
Dashboard: cumulative-share (Lorenz) curve or top-10 share by state.
Source: ProPublica revenue, ranked.
GUARDRAIL (highest-risk day): "the ten largest organizations," by TYPE, never named.

**Day 8 — "The capacity gap is a people gap."**
Same-category, same-size orgs: staff counts & median executive comp by region.
Fewer people, lower pay → harder to attract/retain talent → capacity gap compounds
funding gap.
Source: 990 Part VII + reported employee counts. Aggregate medians only.

**Day 9 — "And it's widening."**
Multi-year revenue growth, mid-South vs. national, by category — the longitudinal
payoff. Behind AND falling further behind (or flat — either is a finding).
Dashboard: two-line trend + category dropdown.
Source: ProPublica multi-year 990. (Alt if noisy: months of operating reserves by region.)

**Day 10 — "The Nonprofit Data Gap: what 10 days of reading found."**
Synthesis brief + index page linking all nine dashboards. Framed in economic-
geography & policy terms — the locality engine, funding formulas, geographic equity.

## LinkedIn post formula
1. 3-line punchy hook (lead with the FINDING, not the tool; never start with "I")
2. Dramatic pause line
3. Story with specific numbers — one verified number minimum
4. Divider
5. Bullet points with arrows
6. Challenge context
7. Hashtags: #TheNonprofitDataGap #DayXof10
- Live link in FIRST COMMENT, not post body
- Striking screenshot / GIF in the post

## Status log
- Day 0 (planning): Complete — arc set (thematic build-the-case), methodology spine
  defined, data sources & published anchors identified, brief approved
- Day 1: Next up — food-security opener (median operating scale, mid-South vs. national)
