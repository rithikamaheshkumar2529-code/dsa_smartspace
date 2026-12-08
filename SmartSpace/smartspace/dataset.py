"""Build data/properties.json.

Two sources:
  build_from_dld_csv()  real Dubai Land Department transactions
                        (Hugging Face: viewit-ai/full-dubai-pulse)
  build_sample()        built-in SYNTHETIC sample, so the app runs offline

The DLD data is transaction data (sales), NOT a list of vacant spaces, so
several fields are SIMULATED and listed in meta["simulated_fields"].
"""
import csv
import json
import random

GROSS_YIELD = 0.07      # assumption: annual rent ~ 7% of sale price

# Facility probabilities for simulated fields (prototype assumptions).
_FACILITY_ODDS = {"electricity": 0.97, "washroom": 0.90, "internet": 0.75, "lighting": 0.85}
_MONTH_CHOICES = [1, 2, 3, 4, 6, 9, 12]
_MONTH_WEIGHTS = [10, 15, 25, 15, 20, 10, 5]


def _clean(value):
    value = (value or "").strip()
    return None if value.lower() in ("", "null", "none", "nan") else value


def _num(value):
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return 0.0


def _monthly_ask(selling_price):
    return max(500, round(selling_price * GROSS_YIELD / 12 / 50) * 50)


def _simulate(rng, parking):
    facilities = {name: rng.random() < p for name, p in _FACILITY_ODDS.items()}
    facilities["parking"] = parking
    months = rng.choices(_MONTH_CHOICES, weights=_MONTH_WEIGHTS)[0]
    return facilities, months


def _write(path, props, meta):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "properties": props}, f, indent=2)


def build_from_dld_csv(csv_path, out_path, count=150, seed=42):
    """Filter commercial units that were sold, sample `count`, add simulated fields."""
    rng = random.Random(seed)
    seen, candidates = set(), []
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("property_usage") != "Commercial" or row.get("property_type") != "Unit":
                continue
            if not (row.get("procedure_name") or "").startswith("Sell"):
                continue
            area = _num(row.get("built_up_area_(sqft)"))
            price = _num(row.get("selling_price"))
            location = _clean(row.get("area_name"))
            if not location or not (150 <= area <= 20000) or price <= 0:
                continue
            key = (_clean(row.get("building_name")), location, round(area))
            if key in seen:
                continue
            seen.add(key)
            candidates.append(row)
    chosen = rng.sample(candidates, min(count, len(candidates)))
    props = []
    for i, row in enumerate(chosen):
        location = _clean(row["area_name"])
        building = _clean(row.get("building_name"))
        facilities, months = _simulate(rng, parking=(row.get("parkings") or "").strip() == "1")
        props.append({
            "property_id": f"SR{101 + i}",
            "name": building.title() if building else f"{location} Commercial Unit",
            "location": location,
            "property_type": _clean(row.get("property_sub_type")) or "Commercial Unit",
            "area_sqft": round(_num(row.get("built_up_area_(sqft)")), 1),
            "owner_ask": _monthly_ask(_num(row.get("selling_price"))),
            "availability_months": months,
            "facilities": facilities,
            "nearest_metro": _clean(row.get("nearest_metro")) or "",
            "nearest_mall": _clean(row.get("nearest_mall")) or "",
            "status": "Vacant",
        })
    meta = {"source": "Dubai Land Department transactions via Hugging Face viewit-ai/full-dubai-pulse",
            "synthetic": False,
            "simulated_fields": ["owner_ask (7% gross-yield estimate)", "availability_months",
                                 "facilities except parking", "status"]}
    _write(out_path, props, meta)
    return len(props)


# (location, sale price per sq ft low-high, nearest metro, nearest mall)
_SAMPLE_AREAS = [
    ("Business Bay", (900, 1400), "Business Bay Metro Station", "Dubai Mall"),
    ("Burj Khalifa", (1500, 2500), "Burj Khalifa Dubai Mall Metro Station", "Dubai Mall"),
    ("Zaabeel Second", (1200, 1800), "Financial Centre", "Dubai Mall"),
    ("Marsa Dubai", (1400, 2200), "Jumeirah Beach Residency", "Marina Mall"),
    ("Al Wasl", (1500, 2300), "", ""),
    ("Al Thanyah Fifth", (900, 1500), "Jumeirah Lakes Towers", "Marina Mall"),
    ("Al Barsha South Fourth", (700, 1100), "Dubai Internet City", "Mall of the Emirates"),
    ("Al Hebiah Fourth", (600, 1000), "Nakheel Metro Station", "Marina Mall"),
    ("Nadd Hessa", (500, 800), "", ""),
    ("Al Quoz Industrial First", (600, 1000), "", "Mall of the Emirates"),
    ("Ras Al Khor Industrial First", (450, 800), "", ""),
    ("Jabal Ali First", (400, 700), "Ibn Battuta Metro Station", "Ibn-e-Battuta Mall"),
    ("Warsan First", (350, 600), "Rashidiya Metro Station", "City Centre Mirdif"),
]


def build_sample(out_path, count=60, seed=7):
    rng = random.Random(seed)
    props = []
    for i in range(count):
        location, (lo, hi), metro, mall = _SAMPLE_AREAS[i % len(_SAMPLE_AREAS)]
        kind = rng.choice(["Office", "Shop", "Office", "Showroom"])
        area = round(rng.choice([350, 500, 650, 800, 1000, 1200, 1500, 1800, 2400, 3200]) * rng.uniform(0.9, 1.1), 1)
        price = area * rng.uniform(lo, hi)
        facilities, months = _simulate(rng, parking=rng.random() < 0.7)
        props.append({
            "property_id": f"SR{101 + i}",
            "name": f"{location} {kind} Unit",
            "location": location, "property_type": kind,
            "area_sqft": area, "owner_ask": _monthly_ask(price),
            "availability_months": months, "facilities": facilities,
            "nearest_metro": metro, "nearest_mall": mall, "status": "Vacant",
        })
    meta = {"source": "Built-in synthetic sample (fictional units, Dubai-style locations)",
            "synthetic": True,
            "simulated_fields": ["every field"]}
    _write(out_path, props, meta)
    return len(props)


if __name__ == "__main__":
    import argparse, os
    ap = argparse.ArgumentParser(description="Build data/properties.json")
    ap.add_argument("--csv", help="path to the full-dubai-pulse CSV (real data)")
    ap.add_argument("--count", type=int, default=150)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "data", "properties.json"))
    args = ap.parse_args()
    n = build_from_dld_csv(args.csv, args.out, args.count) if args.csv else build_sample(args.out)
    print(f"Wrote {n} properties to {args.out}")
