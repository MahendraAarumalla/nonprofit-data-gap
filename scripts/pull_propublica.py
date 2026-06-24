"""
pull_propublica.py — cache 990 financials from the ProPublica Nonprofit Explorer API.
https://projects.propublica.org/nonprofits/api

For a given NTEE category, pulls organizations in two scopes:
  • mid-South : states TN/AR/MS, then filtered to the Memphis CSA core (geo.py)
  • national  : nationwide sample, for the benchmark median

Two important API facts this script handles:
  1. Search filters only by NTEE *major group* (ntee[id] 1-10), not sub-code — so we
     over-pull and filter by raw_ntee_code prefix (e.g. K31). An optional keyword
     --query (e.g. "food") surfaces a sparse sub-category far more efficiently.
  2. The search result does NOT include ZIP — only the org-detail endpoint does. So
     the Memphis-CSA test is applied to the *detail* ZIP, after fetching it.

Caches raw search pages + org detail to data/raw/propublica/, and writes a tidy
per-category file the compute step reads:  data/raw/propublica/financials_<CATEGORY>.json
Every value stored is a real pulled 990 figure. Nothing is synthesized.

Usage:
    python pull_propublica.py --category K31 --ntee-id 5 --code-prefix K31 --query food
    python pull_propublica.py --category B    --ntee-id 2 --code-prefix B   --max-orgs 250
"""
import argparse
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from geo import MIDSOUTH_STATES, in_memphis_csa  # noqa: E402

API = "https://projects.propublica.org/nonprofits/api/v2"
RAW = Path(__file__).parent.parent / "data" / "raw" / "propublica"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "nonprofit-data-gap/1.0 (research; public 990 data)"

TREND_FIELDS = ["tax_prd_yr", "totrevenue", "totfuncexpns", "totassetsend"]


def _get(url, params=None, tries=4):
    for i in range(tries):
        try:
            r = SESSION.get(url, params=params, timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 404:
                return None
            time.sleep(1.5 * (i + 1))
        except requests.RequestException:
            time.sleep(1.5 * (i + 1))
    return None


def _slug(*parts):
    return "_".join(str(p) for p in parts if p not in (None, ""))


def search_page(ntee_id, state, page, query):
    scope = _slug(query or "all", state or "US", f"ntee{ntee_id}" if ntee_id else "n", f"p{page}")
    cache = RAW / "search" / f"{scope}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    params = {"page": page}
    if ntee_id:
        params["ntee[id]"] = ntee_id
    if state:
        params["state[id]"] = state
    if query:
        params["q"] = query
    data = _get(f"{API}/search.json", params)
    if data is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(data))
        time.sleep(0.3)
    return data


def org_detail(ein):
    cache = RAW / "org" / f"{ein}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    data = _get(f"{API}/organizations/{ein}.json")
    if data is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(data))
        time.sleep(0.25)
    return data


def latest_filing(detail):
    filings = [f for f in (detail.get("filings_with_data") or [])
               if f.get("totfuncexpns") or f.get("totrevenue")]
    return max(filings, key=lambda f: f.get("tax_prd_yr") or 0) if filings else None


def trend(detail):
    return [{k: f.get(k) for k in TREND_FIELDS}
            for f in (detail.get("filings_with_data") or [])
            if f.get("totrevenue") is not None]


def _matches(org, code_prefix):
    code = (org.get("raw_ntee_code") or org.get("ntee_code") or "").upper()
    return code.startswith(code_prefix.upper())


def candidates(ntee_id, code_prefix, state, query, max_pages):
    """Search candidates (no ZIP yet) matching the NTEE code prefix."""
    out, seen = [], set()
    for page in range(max_pages):
        d = search_page(ntee_id, state, page, query)
        if not d or not d.get("organizations"):
            break
        for o in d["organizations"]:
            ein = o.get("ein")
            if ein and ein not in seen and _matches(o, code_prefix):
                seen.add(ein)
                out.append(o)
        if (page + 1) * 25 >= (d.get("total_results") or 0):
            break
    return out


def build_records(cands, scope, csa_only, max_orgs):
    """Fetch detail (→ ZIP + financials), apply CSA filter on the detail ZIP."""
    out = []
    for o in cands:
        if len(out) >= max_orgs:
            break
        detail = org_detail(o["ein"])
        if not detail:
            continue
        org = detail.get("organization", {})
        state = org.get("state") or o.get("state")
        zipc = org.get("zipcode") or o.get("zip")
        if csa_only and not in_memphis_csa(state, zipc):
            continue
        lf = latest_filing(detail)
        if not lf:
            continue
        out.append({
            "ein": o["ein"], "state": state, "zip": zipc,
            "code": (o.get("raw_ntee_code") or o.get("ntee_code") or "").upper(),
            "scope": scope, "latest": lf, "filings": trend(detail),
        })
        if len(out) % 25 == 0:
            print(f"  [{scope}] {len(out)} orgs with financials...", flush=True)
    return out


def _dedup(orgs):
    seen, out = set(), []
    for o in orgs:
        e = o.get("ein")
        if e and e not in seen:
            seen.add(e)
            out.append(o)
    return out


def pull_category(category, ntee_id, code_prefix, query, national_pages,
                  midsouth_pages, max_orgs):
    queries = [q.strip() for q in query.split(",")] if query else [None]
    print(f"== ProPublica pull: {category} (ntee_id={ntee_id}, prefix={code_prefix}, q={queries}) ==")

    mid_cands = []
    for q in queries:
        for stt in MIDSOUTH_STATES:
            mid_cands += candidates(ntee_id, code_prefix, stt, q, midsouth_pages)
    mid_cands = _dedup(mid_cands)
    mid = build_records(mid_cands, "mid_south", csa_only=True, max_orgs=max_orgs)
    print(f"mid-South CSA orgs: {len(mid)} (from {len(mid_cands)} TN/AR/MS candidates)")

    nat_cands = []
    for q in queries:
        nat_cands += candidates(ntee_id, code_prefix, None, q, national_pages)
    nat_cands = _dedup(nat_cands)
    nat = build_records(nat_cands, "national", csa_only=False, max_orgs=max_orgs)
    print(f"national sample orgs: {len(nat)} (from {len(nat_cands)} candidates)")

    out = {
        "category": category, "ntee_id": ntee_id, "code_prefix": code_prefix, "query": query,
        "source": "ProPublica Nonprofit Explorer API (990 Part I/IX/VII)",
        "source_url": f"https://projects.propublica.org/nonprofits/api/v2/search.json?ntee[id]={ntee_id}",
        "pulled_at": time.strftime("%Y-%m-%d"),
        "mid_south": mid, "national": nat, "n_mid_south": len(mid), "n_national": len(nat),
    }
    dest = RAW / f"financials_{category}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2))
    print(f"wrote {dest} (mid={len(mid)}, national={len(nat)})")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--category", required=True)
    ap.add_argument("--ntee-id", type=int, default=None)
    ap.add_argument("--code-prefix", required=True)
    ap.add_argument("--query", default=None, help="keyword to surface a sparse sub-category")
    ap.add_argument("--national-pages", type=int, default=60)
    ap.add_argument("--midsouth-pages", type=int, default=40)
    ap.add_argument("--max-orgs", type=int, default=400)
    a = ap.parse_args()
    pull_category(a.category, a.ntee_id, a.code_prefix, a.query,
                  a.national_pages, a.midsouth_pages, a.max_orgs)


if __name__ == "__main__":
    main()
