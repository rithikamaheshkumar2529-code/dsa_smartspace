"""Automated tests. NOTE: Python's built-in sorted() is used HERE ONLY as an
independent reference to check our hand-written sorts; the app never uses it."""
import csv
import json
import os
import random
import tempfile
import unittest

from smartspace import dataset
from smartspace.bst import BinarySearchTree
from smartspace.graph import Graph
from smartspace.linked_lists import DoublyLinkedList, LinkedQueue, SinglyLinkedList
from smartspace.models import Property, id_to_key
from smartspace.recommendation import WEIGHTS, evaluate_use, recommend
from smartspace.searching import binary_search, linear_search
from smartspace.service import PropertyService
from smartspace.sorting import bubble_sort, insertion_sort


def make_prop(pid="SR101", location="Business Bay", area=1500, ask=7000, months=6, fac=True):
    facilities = {f: fac for f in ("parking", "electricity", "internet", "washroom", "lighting")}
    return Property(pid, "Test Unit", location, "Office", area, ask, months, facilities)


class TestLinkedLists(unittest.TestCase):
    def test_singly_insert_delete_display(self):
        lst = SinglyLinkedList()
        for x in ("SR101", "SR102", "SR103"):
            lst.insert_end(x)
        self.assertEqual(lst.display(), "SR101 -> SR102 -> SR103 -> NULL")
        self.assertTrue(lst.delete(lambda x: x == "SR102"))
        self.assertEqual(lst.display(), "SR101 -> SR103 -> NULL")
        self.assertFalse(lst.delete(lambda x: x == "nope"))

    def test_singly_tail_stays_correct(self):
        lst = SinglyLinkedList()
        lst.insert_end("a"); lst.insert_end("b")
        lst.delete(lambda x: x == "b")           # delete the tail
        lst.insert_end("c")
        self.assertEqual(lst.to_list(), ["a", "c"])
        lst.delete(lambda x: x == "a"); lst.delete(lambda x: x == "c")
        self.assertIsNone(lst.head); self.assertIsNone(lst.tail)
        lst.insert_front("z")
        self.assertEqual(lst.to_list(), ["z"])

    def test_doubly_forward_backward_and_cursor(self):
        d = DoublyLinkedList()
        for x in (1, 2, 3):
            d.insert_end(x)
        self.assertEqual(d.to_list_forward(), [1, 2, 3])
        self.assertEqual(d.to_list_backward(), [3, 2, 1])
        self.assertEqual(d.current(), 3)
        self.assertEqual(d.move_prev(), 2)
        self.assertEqual(d.move_prev(), 1)
        self.assertEqual(d.move_prev(), 1)       # stays at the start
        self.assertEqual(d.move_next(), 2)

    def test_doubly_delete_head_middle_tail(self):
        d = DoublyLinkedList()
        for x in (1, 2, 3, 4):
            d.insert_end(x)
        d.delete(lambda x: x == 1); d.delete(lambda x: x == 3); d.delete(lambda x: x == 4)
        self.assertEqual(d.to_list_forward(), [2])
        self.assertEqual(d.to_list_backward(), [2])

    def test_queue_is_fifo(self):
        q = LinkedQueue()
        for x in (1, 2, 3):
            q.enqueue(x)
        self.assertEqual([q.dequeue(), q.dequeue(), q.dequeue()], [1, 2, 3])
        self.assertTrue(q.is_empty())


class TestSortingSearching(unittest.TestCase):
    def test_sorts_match_reference(self):
        rng = random.Random(1)
        for _ in range(30):
            data = [rng.randint(0, 50) for _ in range(rng.randint(0, 40))]
            self.assertEqual(bubble_sort(data).items, sorted(data))
            self.assertEqual(insertion_sort(data).items, sorted(data))
            self.assertEqual(bubble_sort(data, reverse=True).items, sorted(data, reverse=True))
            self.assertEqual(insertion_sort(data, reverse=True).items, sorted(data, reverse=True))

    def test_sorts_are_stable_and_do_not_mutate_input(self):
        pairs = [(2, "a"), (1, "b"), (2, "c"), (1, "d")]
        original = list(pairs)
        for fn in (bubble_sort, insertion_sort):
            self.assertEqual(fn(pairs, key_fn=lambda p: p[0]).items,
                             [(1, "b"), (1, "d"), (2, "a"), (2, "c")])
        self.assertEqual(pairs, original)

    def test_best_case_counts(self):
        data = list(range(10))
        self.assertEqual(insertion_sort(data).comparisons, 9)   # O(n)
        self.assertEqual(bubble_sort(data).comparisons, 9)      # early exit
        worst = list(range(10, 0, -1))
        self.assertEqual(bubble_sort(worst).comparisons, 45)    # n(n-1)/2

    def test_linear_search(self):
        items = ["Business Bay", "Al Quoz", "Business Bay"]
        res = linear_search(items, lambda x: x, "business bay")
        self.assertEqual(len(res.matches), 2)
        self.assertEqual(res.comparisons, 3)
        self.assertEqual(linear_search(items, lambda x: x, "quoz", mode="contains").matches, ["Al Quoz"])
        self.assertEqual(linear_search(items, lambda x: x, "x").matches, [])
        first = linear_search(items, lambda x: x, "Business Bay", find_all=False)
        self.assertEqual(first.comparisons, 1)

    def test_binary_search_uses_numeric_ids(self):
        # As STRINGS "SR99" > "SR101"; the numeric key keeps the order right.
        props = [make_prop(f"SR{n}") for n in (5, 50, 99, 101, 250)]
        res = binary_search(props, lambda p: p.key, id_to_key("SR99"))
        self.assertEqual(res.matches[0].property_id, "SR99")
        self.assertEqual(binary_search(props, lambda p: p.key, 7).matches, [])
        big = list(range(1024))
        self.assertLessEqual(binary_search(big, lambda x: x, 777).comparisons, 11)


class TestBST(unittest.TestCase):
    def build(self, keys):
        t = BinarySearchTree()
        for k in keys:
            t.insert(k, f"d{k}")
        return t

    def test_insert_search_inorder_duplicates(self):
        t = self.build([105, 101, 109, 102, 107])
        self.assertFalse(t.insert(105, "dup"))
        self.assertEqual([k for k, _ in t.inorder()], [101, 102, 105, 107, 109])
        data, path = t.search(107)
        self.assertEqual(data, "d107"); self.assertEqual(path, [105, 109, 107])
        self.assertIsNone(t.search(999)[0])

    def test_delete_all_cases(self):
        t = self.build([50, 30, 70, 20, 40, 60, 80])
        self.assertTrue(t.delete(20))                       # leaf
        self.assertTrue(t.delete(30))                       # one child
        self.assertTrue(t.delete(50))                       # two children (root)
        self.assertFalse(t.delete(999))
        self.assertEqual([k for k, _ in t.inorder()], [40, 60, 70, 80])
        self.assertEqual(len(t), 4)

    def test_degenerate_vs_balanced_height(self):
        plain = self.build(range(1, 32))
        self.assertEqual(plain.height(), 31)                # list-shaped, O(n)
        bal = BinarySearchTree()
        bal.insert_balanced([(k, k) for k in range(1, 32)])
        self.assertEqual(bal.height(), 5)                   # O(log n)
        self.assertEqual(len(bal), 31)


class TestGraph(unittest.TestCase):
    def setUp(self):
        self.g = Graph()
        for a, b in [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"), ("D", "E")]:
            self.g.add_edge(a, b)

    def test_no_duplicate_edges(self):
        self.g.add_edge("A", "B"); self.g.add_edge("B", "A"); self.g.add_edge("A", "A")
        self.assertEqual(self.g.edge_count(), 5)

    def test_bfs_levels(self):
        self.assertEqual(self.g.bfs("A"), [("A", 0), ("B", 1), ("C", 1), ("D", 2), ("E", 3)])
        self.assertEqual([v for v, _ in self.g.bfs("A", max_depth=1)], ["A", "B", "C"])

    def test_dfs_goes_deep_first(self):
        self.assertEqual(self.g.dfs("A"), ["A", "B", "D", "C", "E"])

    def test_unknown_vertex(self):
        with self.assertRaises(KeyError):
            self.g.bfs("Z")


class TestRecommendation(unittest.TestCase):
    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(WEIGHTS.values()), 1.0)

    def test_perfect_match_scores_100(self):
        self.assertEqual(evaluate_use(make_prop(), "Co-working hub")["score"], 100.0)

    def test_worked_example(self):
        # 500 sq ft for Co-working (min 1000): area 50; business zone 100;
        # ask 3000/500 = 6 AED/sqft in band 100; all facilities 100;
        # 2 months vs 3 needed = 66.67  ->  15 + 25 + 20 + 15 + 6.667 = 81.67
        p = make_prop(area=500, ask=3000, months=2)
        self.assertEqual(evaluate_use(p, "Co-working hub")["score"], 81.67)

    def test_large_space_is_penalised(self):
        big = evaluate_use(make_prop(area=20000, ask=20000), "Pop-up retail store")
        self.assertLess(big["factors"]["area"]["score"], 100)

    def test_ranking_is_descending(self):
        scores = [r["score"] for r in recommend(make_prop(location="Al Quoz Industrial First"))]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_tenant_budget_must_cover_owner_ask(self):
        p = make_prop(ask=7000)
        low = evaluate_use(p, "Co-working hub", tenant_budget=5000)
        ok = evaluate_use(p, "Co-working hub", tenant_budget=7000)
        self.assertFalse(low["affordable"]); self.assertEqual(low["factors"]["budget"]["score"], 0)
        self.assertTrue(ok["affordable"]); self.assertEqual(ok["score"], 100.0)

    def test_missing_facility_lowers_score(self):
        p = make_prop()
        p.facilities["internet"] = False
        r = evaluate_use(p, "Co-working hub")
        self.assertLess(r["factors"]["facilities"]["score"], 100)


class TestService(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.svc = PropertyService(self.tmp)

    def fields(self, pid):
        return dict(property_id=pid, name="New Unit", location="Business Bay",
                    property_type="Office", area_sqft=1200, owner_ask=6000,
                    availability_months=4, facilities={"internet": True})

    def test_first_run_loads_sample(self):
        self.assertEqual(len(self.svc.properties), 60)
        self.assertEqual(len(self.svc.active), 60)
        self.assertEqual(len(self.svc.tree), 60)

    def test_add_keeps_all_structures_and_json_consistent(self):
        self.svc.add_property(**self.fields("SR999"))
        self.assertIn("SR999", [p.property_id for p in self.svc.properties])
        self.assertIsNotNone(self.svc.active.find(lambda p: p.property_id == "SR999"))
        self.assertIsNotNone(self.svc.tree.search(999)[0])
        with open(os.path.join(self.tmp, "properties.json")) as f:
            self.assertIn("SR999", [d["property_id"] for d in json.load(f)["properties"]])

    def test_duplicate_and_invalid_ids_rejected(self):
        with self.assertRaises(ValueError):
            self.svc.add_property(**self.fields("SR101"))
        with self.assertRaises(ValueError):
            self.svc.add_property(**self.fields("ABC"))

    def test_delete_removes_everywhere_but_history_survives(self):
        self.svc.evaluate("SR101")
        self.assertTrue(self.svc.delete_property("SR101"))
        self.assertIsNone(self.svc.tree.search(101)[0])
        self.assertIsNone(self.svc.active.find(lambda p: p.property_id == "SR101"))
        self.assertNotIn("SR101", [p.property_id for p in self.svc.properties])
        with open(os.path.join(self.tmp, "properties.json")) as f:
            self.assertNotIn("SR101", [d["property_id"] for d in json.load(f)["properties"]])
        self.assertEqual(self.svc.history.current().property_id, "SR101")   # audit trail kept
        self.assertFalse(self.svc.delete_property("SR101"))

    def test_update_is_seen_by_every_structure(self):
        self.svc.update_property("SR102", owner_ask=12345)
        self.assertEqual(self.svc.tree.search(102)[0].owner_ask, 12345)
        self.assertEqual(self.svc.active.find(lambda p: p.property_id == "SR102").owner_ask, 12345)
        with self.assertRaises(ValueError):
            self.svc.update_property("SR102", owner_ask=-5)

    def test_binary_search_after_out_of_order_add(self):
        self.svc.add_property(**self.fields("SR99"))
        res = self.svc.search_binary_id("SR99")
        self.assertEqual(res.matches[0].property_id, "SR99")
        self.assertLessEqual(res.comparisons, 7)
        self.assertEqual(len(self.svc.search_linear("id", "SR99", "exact").matches), 1)

    def test_sort_by_ask_both_algorithms(self):
        for algo in ("bubble", "insertion"):
            asks = [p.owner_ask for p in self.svc.sort("ask", algo).items]
            self.assertEqual(asks, sorted(asks))

    def test_restart_reloads_data_and_history(self):
        self.svc.add_property(**self.fields("SR500"))
        self.svc.evaluate("SR500", tenant_budget=9000)
        again = PropertyService(self.tmp)
        self.assertIsNotNone(again.get("SR500"))
        self.assertEqual(len(again.history), 1)
        self.assertEqual(again.stats()["properties_evaluated"], 1)

    def test_graph_and_related(self):
        g = self.svc.build_graph()
        self.assertIn("P:SR101", g.adjacency)
        order = g.bfs("P:SR101")
        self.assertEqual(order[0], ("P:SR101", 0))
        related = self.svc.related_by_use("SR101")
        counts = [c for _, c in related]
        self.assertEqual(counts, sorted(counts, reverse=True))

    def test_affordable_for(self):
        res = self.svc.affordable_for(8000)
        self.assertTrue(all(p.owner_ask <= 8000 for p in res))
        asks = [p.owner_ask for p in res]
        self.assertEqual(asks, sorted(asks))


class TestRealDatasetLoader(unittest.TestCase):
    """Uses a tiny CSV in the real full-dubai-pulse column format."""

    def test_loader_filters_and_converts(self):
        cols = ["procedure_name", "date", "property_type", "property_sub_type", "property_usage",
                "area_name", "building_name", "master_project", "nearest_landmark", "nearest_metro",
                "nearest_mall", "bedrooms", "parkings", "built_up_area_(sqft)", "selling_price",
                "sale_price_per_foot", "rent_value", "rent_price_per_foot"]
        good = ["Sell", "22-08-2024", "Unit", "Office", "Commercial", "Business Bay", "ONTARIO TOWER",
                "Business Bay", "Downtown Dubai", "Business Bay Metro Station", "Dubai Mall",
                "Office", "1", "1,013.96", "1,166,100", "1150.05", "", ""]
        rows = [good,
                ["Mortgage Registration"] + good[1:],                      # not a sale
                ["Sell", "d", "Unit", "Flat", "Residential"] + good[5:],   # residential
                good[:13] + ["50", "1,166,100", "1", "", ""],              # too small
                good]                                                       # duplicate
        tmp = tempfile.mkdtemp()
        csv_path = os.path.join(tmp, "dld.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(cols); w.writerows(rows)
        out = os.path.join(tmp, "properties.json")
        self.assertEqual(dataset.build_from_dld_csv(csv_path, out, count=10), 1)
        with open(out) as f:
            payload = json.load(f)
        p = payload["properties"][0]
        self.assertEqual(p["name"], "Ontario Tower")
        self.assertEqual(p["location"], "Business Bay")
        self.assertEqual(p["facilities"]["parking"], True)
        self.assertEqual(p["owner_ask"], round(1166100 * 0.07 / 12 / 50) * 50)
        self.assertFalse(payload["meta"]["synthetic"])
        Property.from_dict(p)                                   # loads cleanly


class TestWebApi(unittest.TestCase):
    """The Flask routes, run against a temporary copy of the data (never the real file)."""

    @classmethod
    def setUpClass(cls):
        import app as webapp
        cls.webapp = webapp

    def setUp(self):
        self.webapp.svc = PropertyService(tempfile.mkdtemp())
        self.webapp.reset_lab("all")
        self.client = self.webapp.app.test_client()

    def test_edit_property_updates_every_structure(self):
        r = self.client.put("/api/properties/SR101", json={"owner_ask": 4321, "property_id": "SR999"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["property_id"], "SR101")          # ID can't change
        svc = self.webapp.svc
        self.assertEqual(svc.tree.search(101)[0].owner_ask, 4321)
        self.assertEqual(svc.active.find(lambda p: p.key == 101).owner_ask, 4321)
        self.assertEqual(self.client.put("/api/properties/SR101", json={"owner_ask": -5}).status_code, 400)
        self.assertEqual(self.client.put("/api/properties/SR5000", json={"owner_ask": 5}).status_code, 400)

    def test_list_playground_insert_and_delete(self):
        post = lambda b: self.client.post("/api/lab/list", json=b)
        d = post({"list": "singly", "op": "front", "value": "sr500"}).get_json()
        self.assertEqual(d["singly"], ["SR500", "SR101", "SR102", "SR103"])
        d = post({"list": "doubly", "op": "end", "value": "SR600"}).get_json()
        self.assertEqual(d["doubly"][-1], "SR600")
        self.assertEqual(d["doubly_back"][0], "SR600")
        d = post({"list": "singly", "op": "delete", "value": "SR102"}).get_json()
        self.assertEqual(d["singly"], ["SR500", "SR101", "SR103"])
        self.assertEqual(post({"list": "singly", "op": "delete", "value": "SR777"}).status_code, 400)
        self.assertEqual(post({"list": "singly", "op": "front", "value": ""}).status_code, 400)
        d = post({"op": "reset"}).get_json()
        self.assertEqual(d["singly"], ["SR101", "SR102", "SR103"])

    def test_tree_playground_insert_search_delete(self):
        post = lambda b: self.client.post("/api/lab/tree", json=b)
        d = post({"op": "insert", "id": "SR135"}).get_json()
        self.assertEqual(d["path"], [150, 125, 140, 130, 135])
        self.assertEqual(d["order"], sorted(d["order"]))               # in-order stays sorted
        self.assertEqual(post({"op": "insert", "id": "135"}).status_code, 400)   # duplicate
        self.assertEqual(post({"op": "search", "id": "SR170"}).get_json()["path"], [150, 175, 160, 170])
        d = post({"op": "delete", "id": "SR125"}).get_json()          # two children
        self.assertNotIn(125, d["order"])
        self.assertEqual(post({"op": "insert", "id": "abc"}).status_code, 400)

    def test_graph_returns_drawable_neighbourhood(self):
        d = self.client.get("/api/graph?id=SR101&algo=bfs").get_json()
        ids = {n["id"] for n in d["sub"]["nodes"]}
        self.assertIn("P:SR101", ids)
        self.assertTrue(all(a in ids and b in ids for a, b in d["sub"]["edges"]))

    def test_complexity_report_does_not_change_live_tree(self):
        before = self.webapp.svc.tree.height()
        d = self.client.get("/api/complexity").get_json()
        self.assertEqual(d["linear"], d["n"])
        self.assertLess(d["binary"], d["linear"])
        self.assertEqual(d["height_worst"], d["n"])
        self.assertEqual(self.webapp.svc.tree.height(), before)


if __name__ == "__main__":
    unittest.main()
