"""
geo.py — geography definitions for The Nonprofit Data Gap.

Three geographies, never blurred (MASTER_PLAN_2.md methodology spine):
  1. Memphis CSA mid-South metro  [western TN + eastern AR + northern MS]
  2. Census South region
  3. National / peer-metro benchmark

The Memphis CSA is operationalized below by ZIP code, because the ProPublica search
API filters by state, not county. The ZIP set approximates the Census-defined
Memphis-Forrest City, TN-MS-AR Combined Statistical Area, focused on the high-
population core counties. This is a documented methodological choice — every figure
downstream still traces to a real pulled value; only the metro *boundary* is
approximated, and that approximation is disclosed on every dashboard.

CSA core counties (Census 2020 CSA definition):
  TN: Shelby, Fayette, Tipton
  MS: DeSoto, Marshall, Tate, Tunica, Benton
  AR: Crittenden, St. Francis
"""

MIDSOUTH_STATES = ["TN", "AR", "MS"]

# Census "South" region = 16 states + DC (used as the regional comparison set)
SOUTH_STATES = ["DE", "MD", "DC", "VA", "WV", "NC", "SC", "GA", "FL",
                "KY", "TN", "AL", "MS", "AR", "LA", "OK", "TX"]

# --- Memphis CSA ZIP operationalization -------------------------------------
# TN core (Shelby/Fayette/Tipton) is well captured by the 380/381 prefixes.
CSA_TN_PREFIXES = ("380", "381")

# Specific MS + AR ZIPs (using prefixes here would pull in non-CSA counties).
CSA_MS_ZIPS = {
    # DeSoto
    "38632", "38637", "38641", "38649", "38651", "38654", "38671", "38672",
    "38680", "38686",
    # Marshall
    "38611", "38635", "38659",
    # Tate
    "38618", "38638", "38668",
    # Tunica
    "38664", "38676",
    # Benton
    "38603", "38633",
}
CSA_AR_ZIPS = {
    # Crittenden
    "72301", "72303", "72325", "72327", "72331", "72339", "72364", "72376",
    "72384", "72386",
    # St. Francis
    "72326", "72335", "72392",
}


def _zip5(zipcode):
    if zipcode is None:
        return ""
    return str(zipcode).strip().split("-")[0].zfill(5)[:5]


def in_memphis_csa(state, zipcode):
    """True if an org's (state, zipcode) falls in the Memphis CSA core."""
    z = _zip5(zipcode)
    if not z:
        return False
    st = (state or "").upper()
    if st == "TN":
        return z.startswith(CSA_TN_PREFIXES)
    if st == "MS":
        return z in CSA_MS_ZIPS
    if st == "AR":
        return z in CSA_AR_ZIPS
    return False


# --- Population denominators (per-capita normalization) ----------------------
# Pulled from the Census ACS 5-year API by compute_findings.py and cached to
# data/raw/census_pop.json. FIPS codes for the CSA core counties:
CSA_COUNTY_FIPS = {
    # state_fips: [county_fips, ...]
    "47": ["157", "047", "167"],          # TN: Shelby, Fayette, Tipton
    "28": ["033", "093", "137", "143", "009"],  # MS: DeSoto, Marshall, Tate, Tunica, Benton
    "05": ["035", "123"],                 # AR: Crittenden, St. Francis
}
STATE_FIPS = {
    "AL": "01", "AK": "02", "AZ": "04", "AR": "05", "CA": "06", "CO": "08",
    "CT": "09", "DE": "10", "DC": "11", "FL": "12", "GA": "13", "HI": "15",
    "ID": "16", "IL": "17", "IN": "18", "IA": "19", "KS": "20", "KY": "21",
    "LA": "22", "ME": "23", "MD": "24", "MA": "25", "MI": "26", "MN": "27",
    "MS": "28", "MO": "29", "MT": "30", "NE": "31", "NV": "32", "NH": "33",
    "NJ": "34", "NM": "35", "NY": "36", "NC": "37", "ND": "38", "OH": "39",
    "OK": "40", "OR": "41", "PA": "42", "RI": "44", "SC": "45", "SD": "46",
    "TN": "47", "TX": "48", "UT": "49", "VT": "50", "VA": "51", "WA": "53",
    "WV": "54", "WI": "55", "WY": "56",
}
