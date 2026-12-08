"""Property record and evaluation snapshot (the data the whole system stores)."""
import re
from datetime import datetime

# Facilities a property can offer. Recommendation rules refer to these names.
FACILITIES = ("parking", "electricity", "internet", "washroom", "lighting")

_ID_PATTERN = re.compile(r"^SR(\d+)$")


def id_to_key(property_id):
    """'SR105' -> 105.

    The BST and binary search compare this NUMBER, not the string:
    as strings "SR99" > "SR101" (character by character), which would
    break any ordered structure.
    """
    match = _ID_PATTERN.match(str(property_id).strip().upper())
    if not match:
        raise ValueError(
            f"Invalid property ID '{property_id}'. Use the format SR<number>, e.g. SR105."
        )
    return int(match.group(1))


class Property:
    """One vacant commercial space."""

    def __init__(self, property_id, name, location, property_type, area_sqft,
                 owner_ask, availability_months, facilities=None,
                 nearest_metro="", nearest_mall="", status="Vacant"):
        self.property_id = str(property_id).strip().upper()
        self.key = id_to_key(self.property_id)          # numeric key (see above)
        self.name = str(name).strip()
        self.location = str(location).strip()
        self.property_type = str(property_type).strip()
        self.area_sqft = float(area_sqft)
        self.owner_ask = float(owner_ask)               # owner's monthly rent, AED
        self.availability_months = int(availability_months)
        facilities = facilities or {}
        self.facilities = {f: bool(facilities.get(f, False)) for f in FACILITIES}
        self.nearest_metro = nearest_metro or ""
        self.nearest_mall = nearest_mall or ""
        self.status = status
        if not self.name or not self.location:
            raise ValueError("Name and location are required.")
        if self.area_sqft <= 0 or self.owner_ask <= 0 or self.availability_months <= 0:
            raise ValueError("Area, owner ask and availability must be positive numbers.")

    def to_dict(self):
        return {
            "property_id": self.property_id, "name": self.name,
            "location": self.location, "property_type": self.property_type,
            "area_sqft": self.area_sqft, "owner_ask": self.owner_ask,
            "availability_months": self.availability_months,
            "facilities": dict(self.facilities),
            "nearest_metro": self.nearest_metro, "nearest_mall": self.nearest_mall,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            d["property_id"], d["name"], d["location"], d["property_type"],
            d["area_sqft"], d["owner_ask"], d["availability_months"],
            d.get("facilities"), d.get("nearest_metro", ""),
            d.get("nearest_mall", ""), d.get("status", "Vacant"),
        )

    def __repr__(self):
        return f"Property({self.property_id}, {self.name!r}, {self.location!r})"


class EvaluationRecord:
    """A SNAPSHOT of one evaluation. It stores plain values (not the Property
    object) so the audit trail survives even if the property is deleted."""

    def __init__(self, property_id, property_name, best_use, score,
                 tenant_budget=None, timestamp=None):
        self.property_id = property_id
        self.property_name = property_name
        self.best_use = best_use
        self.score = score
        self.tenant_budget = tenant_budget
        self.timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self):
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, d):
        return cls(d["property_id"], d["property_name"], d["best_use"], d["score"],
                   d.get("tenant_budget"), d.get("timestamp"))

    def __str__(self):
        return (f"{self.timestamp} | {self.property_id} {self.property_name} -> "
                f"{self.best_use} ({self.score}%)")
