"""PropertyService: the single place that keeps every structure consistent.

One Property object lives in THREE structures at once:
  * Python list        - indexed storage / iteration (the 'array')
  * SinglyLinkedList   - active vacant records
  * BST                - fast lookup by unique ID
Because they share the same object, an update is seen everywhere. Add and
delete change all three plus the JSON file.  History (a DoublyLinkedList of
snapshots) is deliberately NOT touched when a property is deleted: it is an
audit trail.
"""
import json
import os

from .bst import BinarySearchTree
from .graph import Graph
from .linked_lists import DoublyLinkedList, SinglyLinkedList
from .models import EvaluationRecord, FACILITIES, Property, id_to_key
from .recommendation import COMPAT_THRESHOLD, USE_PROFILES, recommend
from .searching import binary_search, linear_search
from .sorting import bubble_sort, insertion_sort
from . import dataset

SEARCH_FIELDS = {
    "id": lambda p: p.property_id,
    "name": lambda p: p.name,
    "location": lambda p: p.location,
    "type": lambda p: p.property_type,
}
SORT_KEYS = {
    "id": lambda p: p.key,
    "ask": lambda p: p.owner_ask,
    "area": lambda p: p.area_sqft,
    "name": lambda p: p.name.lower(),
    "location": lambda p: p.location.lower(),
    "availability": lambda p: p.availability_months,
}


class PropertyService:
    def __init__(self, data_dir):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self.props_path = os.path.join(data_dir, "properties.json")
        self.history_path = os.path.join(data_dir, "history.json")
        self.meta = {}
        self.properties = []                 # Python list (dynamic array)
        self.active = SinglyLinkedList()
        self.tree = BinarySearchTree()
        self.history = DoublyLinkedList()
        self._sorted_by_id = None            # cache for binary search
        self._graph = None                   # cache of the relationship graph
        self._load()

    # ------------------------------------------------------- persistence --
    def _load(self):
        if not os.path.exists(self.props_path):
            dataset.build_sample(self.props_path)          # first run: sample data
        with open(self.props_path, encoding="utf-8") as f:
            payload = json.load(f)
        self.meta = payload.get("meta", {})
        self.properties = [Property.from_dict(d) for d in payload["properties"]]
        self._rebuild_structures()
        if os.path.exists(self.history_path):
            with open(self.history_path, encoding="utf-8") as f:
                for d in json.load(f):
                    self.history.insert_end(EvaluationRecord.from_dict(d))

    def _save_properties(self):
        with open(self.props_path, "w", encoding="utf-8") as f:
            json.dump({"meta": self.meta, "properties": [p.to_dict() for p in self.properties]}, f, indent=2)

    def _save_history(self):
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump([r.to_dict() for r in self.history.to_list_forward()], f, indent=2)

    def _rebuild_structures(self, balanced=True):
        """Rebuild the linked list and BST from the list (used on load/reset)."""
        self.active = SinglyLinkedList()
        self.tree = BinarySearchTree()
        for p in self.properties:
            self.active.insert_end(p)
        ordered = self.sorted_by_id(force=True)
        pairs = [(p.key, p) for p in ordered]
        if balanced:
            self.tree.insert_balanced(pairs)
        else:
            for key, p in pairs:                 # ascending order -> list-shaped tree
                self.tree.insert(key, p)
        self._graph = None

    def rebuild_tree(self, balanced=True):
        """Demo helper: compare a balanced tree with the degenerate worst case."""
        self.tree = BinarySearchTree()
        pairs = [(p.key, p) for p in self.sorted_by_id()]
        if balanced:
            self.tree.insert_balanced(pairs)
        else:
            for key, p in pairs:
                self.tree.insert(key, p)
        return self.tree.height()

    def _changed(self):
        self._sorted_by_id = None
        self._graph = None

    # ------------------------------------------------------------- CRUD --
    def add_property(self, **fields):
        prop = Property(**fields)                          # validates the input
        if self.tree.search(prop.key)[0] is not None:      # O(log n) duplicate check
            raise ValueError(f"Property ID {prop.property_id} already exists.")
        self.properties.append(prop)
        self.active.insert_end(prop)
        self.tree.insert(prop.key, prop)
        self._changed()
        self._save_properties()
        return prop

    def get(self, property_id):
        return self.tree.search(id_to_key(property_id))[0]

    def update_property(self, property_id, **changes):
        prop = self.get(property_id)
        if prop is None:
            raise KeyError(f"{property_id} not found")
        merged = prop.to_dict()
        merged.update(changes)
        merged["property_id"] = prop.property_id           # ID can't change
        checked = Property.from_dict(merged)               # validate first
        for name in ("name", "location", "property_type", "area_sqft", "owner_ask",
                     "availability_months", "facilities", "nearest_metro",
                     "nearest_mall", "status"):
            setattr(prop, name, getattr(checked, name))    # shared object: updates all 3 structures
        self._changed()
        self._save_properties()
        return prop

    def delete_property(self, property_id):
        key = id_to_key(property_id)
        prop = self.tree.search(key)[0]
        if prop is None:
            return False
        self.properties.remove(prop)
        self.active.delete(lambda p: p.key == key)
        self.tree.delete(key)
        self._changed()
        self._save_properties()
        return True                                        # history intentionally kept

    # -------------------------------------------------------- searching --
    def search_linear(self, field, query, mode="contains"):
        return linear_search(self.properties, SEARCH_FIELDS[field], query, mode)

    def sorted_by_id(self, force=False):
        if self._sorted_by_id is None or force:
            self._sorted_by_id = insertion_sort(self.properties, key_fn=lambda p: p.key).items
        return self._sorted_by_id

    def search_binary_id(self, property_id):
        return binary_search(self.sorted_by_id(), lambda p: p.key, id_to_key(property_id))

    def search_tree_id(self, property_id):
        data, path = self.tree.search(id_to_key(property_id))
        return data, path

    # ---------------------------------------------------------- sorting --
    def sort(self, key, algorithm="insertion", reverse=False):
        fn = bubble_sort if algorithm == "bubble" else insertion_sort
        return fn(self.properties, SORT_KEYS[key], reverse)

    # --------------------------------------------------- recommendations --
    def evaluate(self, property_id, tenant_budget=None, log=True):
        prop = self.get(property_id)
        if prop is None:
            raise KeyError(f"{property_id} not found")
        ranked = recommend(prop, tenant_budget)
        if log:
            best = ranked[0]
            self.history.insert_end(EvaluationRecord(
                prop.property_id, prop.name, best["use"], best["score"], tenant_budget))
            self._save_history()
        return ranked

    def affordable_for(self, tenant_budget):
        """Properties whose owner ask the tenant's budget covers, cheapest first."""
        ok = [p for p in self.properties if p.owner_ask <= tenant_budget]
        return bubble_sort(ok, SORT_KEYS["ask"]).items

    # ------------------------------------------------------------ graph --
    def build_graph(self):
        if self._graph is None:
            g = Graph()
            for p in self.properties:
                pv = f"P:{p.property_id}"
                g.add_vertex(pv)
                for facility in FACILITIES:
                    if p.facilities[facility]:
                        g.add_edge(pv, f"F:{facility}")
                for rec in recommend(p):
                    if rec["score"] >= COMPAT_THRESHOLD:
                        g.add_edge(pv, f"U:{rec['use']}")
            self._graph = g
        return self._graph

    def related_by_use(self, property_id):
        """Other properties sharing compatible uses with this one, most shared first."""
        g = self.build_graph()
        start = f"P:{self.get(property_id).property_id}"
        counts = {}
        for vertex in g.neighbours(start):
            if vertex.startswith("U:"):
                for other in g.neighbours(vertex):
                    if other != start:
                        counts[other] = counts.get(other, 0) + 1
        rows = [(v[2:], c) for v, c in counts.items()]
        return insertion_sort(rows, key_fn=lambda r: r[1], reverse=True).items

    # -------------------------------------------------------- dashboard --
    def stats(self):
        tally = {}
        evaluated = set()
        for rec in self.history.to_list_forward():
            evaluated.add(rec.property_id)
            tally[rec.best_use] = tally.get(rec.best_use, 0) + 1
        top = max(tally, key=tally.get) if tally else None
        return {
            "total": len(self.properties),
            "vacant": sum(1 for p in self.properties if p.status == "Vacant"),
            "evaluations": len(self.history),
            "properties_evaluated": len(evaluated),
            "top_use": top,
            "tree_height": self.tree.height(),
            "data_source": self.meta.get("source", "unknown"),
        }
