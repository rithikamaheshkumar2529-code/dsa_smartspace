"""Weighted compatibility scoring: which alternative use suits a property? (CLO2)

    S = 0.30*Area + 0.25*Location + 0.20*Budget + 0.15*Facilities + 0.10*Availability

Each factor is scored 0-100.  Every profile value below is a PROTOTYPE
ASSUMPTION for this coursework, not an official regulation or market standard.
"""
from .sorting import insertion_sort

WEIGHTS = {"area": 0.30, "location": 0.25, "budget": 0.20,
           "facilities": 0.15, "availability": 0.10}

COMPAT_THRESHOLD = 70   # score needed for a property<->use edge in the graph

# Requirements for each alternative use.
USE_PROFILES = {
    "Co-working hub": dict(min_area=1000, max_area=6000, min_months=3,
                           facilities=("internet", "washroom", "electricity"),
                           zones=("business", "tech"), rent_band=(5, 14)),
    "Pop-up retail store": dict(min_area=400, max_area=3000, min_months=1,
                                facilities=("electricity", "lighting"),
                                zones=("retail", "business"), rent_band=(6, 20)),
    "Creative studio": dict(min_area=600, max_area=4000, min_months=2,
                            facilities=("electricity", "lighting"),
                            zones=("creative", "tech"), rent_band=(3, 9)),
    "Training centre": dict(min_area=900, max_area=5000, min_months=3,
                            facilities=("internet", "washroom", "electricity"),
                            zones=("business", "tech", "general"), rent_band=(4, 10)),
    "Exhibition gallery": dict(min_area=700, max_area=6000, min_months=1,
                               facilities=("electricity", "lighting"),
                               zones=("creative", "retail"), rent_band=(4, 12)),
    "Startup incubation hub": dict(min_area=1200, max_area=8000, min_months=6,
                                   facilities=("internet", "washroom", "electricity", "parking"),
                                   zones=("tech", "business"), rent_band=(3, 9)),
}

# Location text -> zone type (checked in order; first match wins).
ZONE_RULES = [
    ("creative", ("al quoz",)),
    ("industrial", ("industrial", "jabal ali", "saih")),
    ("business", ("business bay", "burj khalifa", "zaabeel", "trade centre")),
    ("retail", ("al wasl", "jumeirah", "marsa dubai", "um suqaim", "umm suqeim",
                "al safa", "palm")),
    ("tech", ("silicon oasis", "nadd hessa", "al barsha south", "internet city",
              "studio city", "al hebiah")),
]


def classify_zone(location):
    text = location.lower()
    for zone, keywords in ZONE_RULES:
        if any(k in text for k in keywords):
            return zone
    return "general"


# ---------------------------------------------------------- factor scores --
# Each returns (score 0-100, short human-readable reason).

def area_score(area, min_area, max_area):
    if area < min_area:
        return 100.0 * area / min_area, f"{area:,.0f} sq ft is below the {min_area:,} sq ft minimum"
    if area <= max_area:
        return 100.0, f"{area:,.0f} sq ft is within the ideal {min_area:,}-{max_area:,} sq ft range"
    return max(40.0, 100.0 * max_area / area), f"{area:,.0f} sq ft is larger than the {max_area:,} sq ft ideal maximum"


def location_score(zone, preferred_zones):
    if zone in preferred_zones:
        return 100.0, f"'{zone}' zone suits this use"
    if zone == "general":
        return 60.0, "general commercial zone (neutral fit)"
    return 30.0, f"'{zone}' zone is not a typical fit"


def budget_score(owner_ask, area, rent_band, tenant_budget=None):
    """Returns (score, reason, affordable).  If a tenant budget is given it
    must cover the owner's ask, otherwise the factor is 0."""
    if tenant_budget is not None and tenant_budget < owner_ask:
        return 0.0, (f"tenant budget AED {tenant_budget:,.0f} is below the owner's "
                     f"ask of AED {owner_ask:,.0f}"), False
    rate = owner_ask / area
    low, high = rent_band
    if rate <= high:
        return 100.0, f"AED {rate:.1f}/sq ft/month fits the typical band (up to {high})", True
    return 100.0 * high / rate, f"AED {rate:.1f}/sq ft/month is above the typical band (up to {high})", True


def facility_score(available, required):
    if not required:
        return 100.0, "no special facilities needed"
    have = [f for f in required if available.get(f, False)]
    missing = [f for f in required if not available.get(f, False)]
    note = "all required facilities available" if not missing else "missing: " + ", ".join(missing)
    return 100.0 * len(have) / len(required), note


def availability_score(months, min_months):
    if months >= min_months:
        return 100.0, f"available {months} months (needs {min_months})"
    return 100.0 * months / min_months, f"available only {months} months (needs {min_months})"


# ------------------------------------------------------------- main entry --
def evaluate_use(prop, use_name, tenant_budget=None):
    """Score one property for one use. Returns a dict with factor breakdown."""
    p = USE_PROFILES[use_name]
    zone = classify_zone(prop.location)
    a = area_score(prop.area_sqft, p["min_area"], p["max_area"])
    l = location_score(zone, p["zones"])
    b = budget_score(prop.owner_ask, prop.area_sqft, p["rent_band"], tenant_budget)
    f = facility_score(prop.facilities, p["facilities"])
    d = availability_score(prop.availability_months, p["min_months"])
    factors = {
        "area": {"score": round(a[0], 1), "note": a[1]},
        "location": {"score": round(l[0], 1), "note": l[1]},
        "budget": {"score": round(b[0], 1), "note": b[1]},
        "facilities": {"score": round(f[0], 1), "note": f[1]},
        "availability": {"score": round(d[0], 1), "note": d[1]},
    }
    for name, weight in WEIGHTS.items():
        factors[name]["weight"] = weight
    total = (WEIGHTS["area"] * a[0] + WEIGHTS["location"] * l[0] + WEIGHTS["budget"] * b[0]
             + WEIGHTS["facilities"] * f[0] + WEIGHTS["availability"] * d[0])
    return {"use": use_name, "score": round(total, 2), "factors": factors,
            "affordable": b[2], "compatible": total >= COMPAT_THRESHOLD}


def recommend(prop, tenant_budget=None):
    """Score every use, then rank best-first with our own insertion sort.
    Time O(U + U^2) = O(U^2) for U uses (fixed factors per use); space O(U)."""
    results = [evaluate_use(prop, name, tenant_budget) for name in USE_PROFILES]
    return insertion_sort(results, key_fn=lambda r: r["score"], reverse=True).items
