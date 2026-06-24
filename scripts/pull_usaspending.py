"""
pull_usaspending.py — cache federal financial assistance by state from USASpending.gov.
https://api.usaspending.gov

Pulls grant/assistance obligations by recipient-location state for a fiscal year via
the spending_by_geography endpoint. Attempts to restrict to nonprofit recipients; if
that filter is rejected by the API, falls back to all-assistance and records that the
nonprofit restriction was NOT applied (so compute_findings.py can flag Day 4 honestly).

Caches to data/raw/usaspending/. Every value stored is a real pulled figure.

Usage:
    python pull_usaspending.py --fy 2024
"""
import argparse
import json
import time
from pathlib import Path

import requests

API = "https://api.usaspending.gov/api/v2/search/spending_by_geography/"
RAW = Path(__file__).parent.parent / "data" / "raw" / "usaspending"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "nonprofit-data-gap/1.0 (research; public spending data)"

GRANT_TYPES = ["02", "03", "04", "05"]  # block / formula / project grant / cooperative agreement


def _post(payload, tries=4):
    for i in range(tries):
        try:
            r = SESSION.post(API, json=payload, timeout=45)
            if r.status_code == 200:
                return r.json(), None
            if r.status_code in (400, 422):
                return None, f"{r.status_code}: {r.text[:300]}"
            time.sleep(1.5 * (i + 1))
        except requests.RequestException as e:
            time.sleep(1.5 * (i + 1))
            last = str(e)
    return None, locals().get("last", "request failed")


def fetch_by_state(fy, nonprofit_only):
    start, end = f"{fy-1}-10-01", f"{fy}-09-30"
    filters = {
        "time_period": [{"start_date": start, "end_date": end}],
        "award_type_codes": GRANT_TYPES,
    }
    if nonprofit_only:
        filters["recipient_type_names"] = ["nonprofit"]
    payload = {"scope": "recipient_location", "geo_layer": "state", "filters": filters}
    data, err = _post(payload)
    return data, err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fy", type=int, default=2024)
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)

    nonprofit_applied = True
    data, err = fetch_by_state(a.fy, nonprofit_only=True)
    if err or not data:
        print(f"nonprofit filter rejected ({err}); retrying without it.")
        nonprofit_applied = False
        data, err = fetch_by_state(a.fy, nonprofit_only=False)
    if err or not data:
        print(f"USASpending pull failed: {err}")
        return

    results = data.get("results", [])
    by_state = {r["shape_code"]: r["aggregated_amount"] for r in results
                if r.get("shape_code")}
    out = {
        "fy": a.fy,
        "nonprofit_only": nonprofit_applied,
        "award_type_codes": GRANT_TYPES,
        "source": "USASpending.gov spending_by_geography (recipient_location, state)",
        "source_url": "https://api.usaspending.gov/api/v2/search/spending_by_geography/",
        "pulled_at": time.strftime("%Y-%m-%d"),
        "by_state": by_state,
        "n_states": len(by_state),
    }
    dest = RAW / f"assistance_by_state_FY{a.fy}.json"
    dest.write_text(json.dumps(out, indent=2))
    flag = "nonprofit-only" if nonprofit_applied else "ALL assistance (nonprofit filter NOT applied)"
    print(f"wrote {dest} — {len(by_state)} states, {flag}")


if __name__ == "__main__":
    main()
