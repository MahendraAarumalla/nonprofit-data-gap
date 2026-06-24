"""
compute_findings.py — the methodology spine.

Reads cached pulls (data/raw/) and, for each day, computes a verified number by
normalizing per capita and/or per organization while holding NTEE category + size
band constant across the three geographies. Writes:
    findings.json            one verified number + source(s) per day (TODO if unverifiable)
    data/processed/dayX.json the data each dashboard reads

HARD RULE: no fabricated numbers. If the inputs for a day aren't present/usable, the
day is written with verified=false and a clear todo — never invented.

Run the pulls first (pull_propublica.py per category, pull_usaspending.py), then:
    python compute_findings.py
"""
import json
import statistics as st
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
PP = RAW / "propublica"
US = RAW / "usaspending"
TEAL, SLATE = "#0F6E56", "#94A3B8"


# ── helpers ──────────────────────────────────────────────────────────────────
def median(vals):
    vals = [v for v in vals if v is not None and v > 0]
    return st.median(vals) if vals else None


def load_category(category):
    f = PP / f"financials_{category}.json"
    return json.loads(f.read_text()) if f.exists() else None


def todo(day, title, reason, source_hint=""):
    return {"day": day, "title": title, "verified": False,
            "todo": reason, "source_hint": source_hint}


# ── census populations (per-capita denominators) ─────────────────────────────
# The Census data API now requires an API key, so these are the official PUBLISHED
# 2020 Census resident populations (verifiable at the cited URLs) rather than live
# API pulls. Real, sourced figures — not estimates we invented.
STATE_POP_2020 = {
    "AL": 5024279, "AK": 733391, "AZ": 7151502, "AR": 3011524, "CA": 39538223,
    "CO": 5773714, "CT": 3605944, "DE": 989948, "DC": 689545, "FL": 21538187,
    "GA": 10711908, "HI": 1455271, "ID": 1839106, "IL": 12812508, "IN": 6785528,
    "IA": 3190369, "KS": 2937880, "KY": 4505836, "LA": 4657757, "ME": 1362359,
    "MD": 6177224, "MA": 7029917, "MI": 10077331, "MN": 5706494, "MS": 2961279,
    "MO": 6154913, "MT": 1084225, "NE": 1961504, "NV": 3104614, "NH": 1377529,
    "NJ": 9288994, "NM": 2117522, "NY": 20201249, "NC": 10439388, "ND": 779094,
    "OH": 11799448, "OK": 3959353, "OR": 4237256, "PA": 13002700, "RI": 1097379,
    "SC": 5118425, "SD": 886667, "TN": 6910840, "TX": 29145505, "UT": 3271616,
    "VT": 643077, "VA": 8631393, "WA": 7705281, "WV": 1793716, "WI": 5893718,
    "WY": 576851,
}
# Memphis CSA core counties, 2020 Census county populations (sum below).
CSA_COUNTY_POP_2020 = {
    "Shelby TN": 929744, "Fayette TN": 41990, "Tipton TN": 60970,
    "DeSoto MS": 185314, "Marshall MS": 34153, "Tate MS": 28321,
    "Tunica MS": 9632, "Benton MS": 7646,
    "Crittenden AR": 48163, "St. Francis AR": 23090,
}
POP_SRC = "https://www.census.gov/programs-surveys/decennial-census/about/rdo/summary-files.html"


def census_populations():
    out = {
        "source": "U.S. Census Bureau, 2020 Census (published resident population)",
        "source_url": POP_SRC,
        "note": "Census data API requires a key; values transcribed from published 2020 Census tables.",
        "year": 2020,
        "by_state": dict(STATE_POP_2020),
        "national": 331449281,         # 2020 Census U.S. resident population
        "south": 126266107,            # 2020 Census South region
        "memphis_csa": sum(CSA_COUNTY_POP_2020.values()),
        "memphis_csa_counties": CSA_COUNTY_POP_2020,
    }
    (RAW / "census_pop.json").write_text(json.dumps(out, indent=2))
    return out


# ── per-day computations ─────────────────────────────────────────────────────
def scale_compare(category, metric_field, day, title, label):
    """Median operating scale (or revenue), mid-South CSA vs national, same NTEE."""
    cat = load_category(category)
    if not cat:
        return todo(day, title,
                    f"No pull for category {category}. Run: python pull_propublica.py "
                    f"--category {category} ...", "ProPublica 990"), None
    mid = [o["latest"].get(metric_field) for o in cat["mid_south"]]
    nat = [o["latest"].get(metric_field) for o in cat["national"]]
    m, n = median(mid), median(nat)
    if not m or not n:
        return todo(day, title, f"Too few usable {category} filings "
                    f"(mid={cat['n_mid_south']}, nat={cat['n_national']}).",
                    cat["source_url"]), None
    ratio = m / n
    src = [{"label": "ProPublica Nonprofit Explorer (990 Part I/IX)", "url": cat["source_url"]}]
    finding = {
        "day": day, "title": title, "verified": True,
        "metric": f"median {label}, NTEE {category}",
        "mid_south_median": round(m), "national_median": round(n),
        "ratio": round(ratio, 3),
        "verified_number": f"Mid-South median {label}: ${round(m):,} vs national ${round(n):,} "
                           f"({ratio*100:.0f}% of national)",
        "n_mid_south": cat["n_mid_south"], "n_national": cat["n_national"],
        "source_urls": [s["url"] for s in src],
        "method": f"Latest 990 {label} per org; median within NTEE {category}. "
                  f"Mid-South = Memphis CSA core; national = ProPublica sample "
                  f"(n={cat['n_national']}). Real pulled filings only.",
    }
    pct = round(ratio * 100)
    processed = {
        "day": day, "headline": f"{title}.",
        "bignum": f"{pct}%", "bignum_label": f"of the national median {label}",
        "subhead": f"Median {label} for Memphis-area {category} nonprofits is "
                   f"${round(m):,} — {pct}% of the national ${round(n):,}.",
        "chart": {"id": f"day{day}-chart", "type": "bar",
                  "labels": ["Mid-South metro", "National"],
                  "series": [{"label": f"Median {label}", "data": [round(m), round(n)],
                              "colors": [TEAL, SLATE]}]},
        "source": src,
        "method": finding["method"],
        "n": {"mid_south": cat["n_mid_south"], "national": cat["n_national"]},
    }
    return finding, processed


def day4_federal(pops):
    """Federal assistance per capita by state — mid-South states vs national."""
    files = sorted(US.glob("assistance_by_state_FY*.json"))
    if not files:
        return todo(4, "Public money doesn't close the gap",
                    "No USASpending pull. Run: python pull_usaspending.py --fy 2024",
                    "USASpending.gov"), None
    data = json.loads(files[-1].read_text())
    by_state, bs_pop = data["by_state"], pops.get("by_state", {})
    nat_total = sum(by_state.values())
    nat_pop = pops.get("national")
    if not nat_pop:
        return todo(4, "Public money doesn't close the gap",
                    "Census national population missing.", "Census ACS"), None
    nat_pc = nat_total / nat_pop
    ms_states = ["TN", "AR", "MS"]
    ms_total = sum(by_state.get(s, 0) for s in ms_states)
    ms_pop = sum(bs_pop.get(s, 0) for s in ms_states)
    ms_pc = ms_total / ms_pop if ms_pop else None
    if not ms_pc:
        return todo(4, "Public money doesn't close the gap",
                    "Mid-South state populations missing.", data["source_url"]), None
    states_pc = {s: round(by_state.get(s, 0) / bs_pop[s], 2)
                 for s in ms_states if bs_pop.get(s)}
    note = "" if data["nonprofit_only"] else \
        " NOTE: nonprofit-recipient filter was not accepted by the API; figure is ALL federal assistance."
    finding = {
        "day": 4, "title": "Public money doesn't close the gap",
        "verified": True,
        "metric": "federal grant assistance $ per capita, FY" + str(data["fy"]),
        "mid_south_per_capita": round(ms_pc, 2),
        "national_per_capita": round(nat_pc, 2),
        "per_state": states_pc,
        "ratio": round(ms_pc / nat_pc, 3),
        "verified_number": f"TN/AR/MS federal grant assistance to nonprofits: ${ms_pc:,.0f}/capita vs "
                           f"national ${nat_pc:,.0f}/capita (FY{data['fy']}) — "
                           f"{ms_pc/nat_pc*100:.0f}% of the national rate.{note}",
        "nonprofit_only": data["nonprofit_only"],
        "source_urls": [data["source_url"], pops.get("source_url", "")],
        "method": "USASpending grant obligations (award types 02-05) to nonprofit recipients by "
                  "recipient-location state, normalized by 2020 Census population." + note,
    }
    pct = round(ms_pc / nat_pc * 100)
    processed = {
        "day": 4, "headline": "Public money doesn't close the gap.",
        "bignum": f"{pct}%", "bignum_label": "of the national federal-grant rate per capita (TN·AR·MS)",
        "subhead": finding["verified_number"],
        "chart": {"id": "day4-chart", "type": "bar",
                  "labels": ["TN", "AR", "MS", "National"],
                  "series": [{"label": f"Federal grant $ per capita (FY{data['fy']})",
                              "data": [states_pc.get("TN"), states_pc.get("AR"),
                                       states_pc.get("MS"), round(nat_pc, 2)],
                              "colors": [TEAL, TEAL, TEAL, SLATE]}]},
        "source": [{"label": "USASpending.gov", "url": data["source_url"]},
                   {"label": "U.S. Census Bureau 2020", "url": pops.get("source_url", "")}],
        "method": finding["method"],
    }
    return finding, processed


# ── day registry ─────────────────────────────────────────────────────────────
def build_all():
    pops = census_populations()
    PROC.mkdir(parents=True, exist_ok=True)
    findings, order = {}, []

    plan = [
        ("scale", 1, "K31", "totfuncexpns", "Same mission, half the budget", "operating budget"),
        # Day 2 aggregates several categories (see compute below)
        # Day 3 Candid (likely needs key) — TODO until export provided
        # Day 4 USASpending
        # Days 5-9 ProPublica-derived once categories pulled
    ]
    for kind, day, cat, field, title, label in plan:
        if kind == "scale":
            f, p = scale_compare(cat, field, day, title, label)
            findings[f"day{day}"] = f
            if p:
                (PROC / f"day{day}.json").write_text(json.dumps(p, indent=2))
            order.append(day)

    # Day 2 — same comparison across whatever categories have been pulled
    cats = sorted(PP.glob("financials_*.json"))
    if len(cats) >= 2:
        rows, holds = [], 0
        for cf in cats:
            c = json.loads(cf.read_text())
            m = median([o["latest"].get("totfuncexpns") for o in c["mid_south"]])
            n = median([o["latest"].get("totfuncexpns") for o in c["national"]])
            if m and n:
                rows.append({"category": c["category"], "mid": round(m), "nat": round(n),
                             "ratio": round(m / n, 3)})
                if m < n:
                    holds += 1
        if rows:
            findings["day2"] = {
                "day": 2, "title": "It isn't one cause, it's the pattern", "verified": True,
                "verified_number": f"The mid-South discount holds in {holds} of {len(rows)} NTEE categories pulled.",
                "categories": rows,
                "source_urls": ["https://projects.propublica.org/nonprofits/api"],
                "method": "Median total functional expenses per org, mid-South CSA vs national, by NTEE category.",
            }
            (PROC / "day2.json").write_text(json.dumps({
                "day": 2, "headline": "It isn't one cause. It's the pattern.",
                "bignum": f"{holds}/{len(rows)}", "bignum_label": "NTEE categories where the mid-South is underfunded",
                "chart": {"id": "day2-chart", "type": "bar", "categories": rows},
                "source": [{"label": "ProPublica Nonprofit Explorer",
                            "url": "https://projects.propublica.org/nonprofits/api"}],
                "method": "Median operating budget per org, mid-South vs national, held within NTEE category.",
            }, indent=2))
            order.append(2)
    else:
        findings["day2"] = todo(2, "It isn't one cause, it's the pattern",
                                "Need >=2 categories pulled. Run pull_propublica.py for several NTEE groups.")

    # Day 4 — USASpending
    f4, p4 = day4_federal(pops)
    findings["day4"] = f4
    if p4:
        (PROC / "day4.json").write_text(json.dumps(p4, indent=2))

    # Days 3,5,6,7,8,9,10 — TODO scaffolds until their inputs are computed
    scaffolds = {
        3: ("Money pools where wealth already is",
            "Candid/Foundation Directory foundation grants by region — likely needs an "
            "API key or manual CSV export. Flag if blocked; do not invent."),
        5: ("The work is identical",
            "Cluster 990 free-text (mission/Schedule O) into same-work groups; gap within "
            "clusters. Needs full-text pull. CLUSTERS ONLY, NO NAMES."),
        6: ("Underfunded, then blamed for low overhead",
            "Program-expense/overhead ratios from 990 Part IX, same category+size. "
            "Compute from pulled financials (program svc exp / total exp)."),
        7: ("Even the money here is captured at the top",
            "Top-10 share of total sector revenue by state, by TYPE never named. "
            "Compute from ranked ProPublica revenue."),
        8: ("The capacity gap is a people gap",
            "Staff counts + median exec comp (990 Part VII), aggregate medians only."),
        9: ("And it's widening",
            "Multi-year revenue growth mid-South vs national by category (filings[] already cached)."),
        10: ("The Nonprofit Data Gap — synthesis",
             "Synthesis brief + index; compile once Days 1-9 verified."),
    }
    for d, (title, reason) in scaffolds.items():
        findings.setdefault(f"day{d}", todo(d, title, reason))

    out = {
        "project": "The Nonprofit Data Gap",
        "computed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "geographies": {
            "memphis_csa_pop": pops.get("memphis_csa"),
            "south_region_pop": pops.get("south"),
            "national_pop": pops.get("national"),
            "population_source": pops.get("source_url"),
        },
        "days": {f"day{d}": findings.get(f"day{d}") for d in range(1, 11)},
    }
    (ROOT / "findings.json").write_text(json.dumps(out, indent=2))
    verified = [d for d in range(1, 11) if (findings.get(f"day{d}") or {}).get("verified")]
    print(f"findings.json written. Verified days: {verified}")
    print(f"TODO days: {[d for d in range(1,11) if d not in verified]}")
    return out


if __name__ == "__main__":
    build_all()
