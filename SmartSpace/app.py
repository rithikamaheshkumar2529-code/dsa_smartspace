"""Smart Space web app (Flask). Run:  python app.py  then open http://127.0.0.1:5000
This file only exposes the hand-written data structures over JSON; all the
assessed logic lives in the smartspace/ package."""
import mimetypes
import os
from itertools import islice

from flask import Flask, jsonify, request, send_from_directory

from smartspace.bst import BinarySearchTree
from smartspace.linked_lists import DoublyLinkedList, SinglyLinkedList
from smartspace.models import id_to_key
from smartspace.service import PropertyService, SORT_KEYS
from smartspace.sorting import bubble_sort, insertion_sort

# Windows sometimes registers .js as text/plain, which stops the browser from
# running the liquid-glass module. Force the correct type.
mimetypes.add_type("text/javascript", ".js")

ROOT = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=os.path.join(ROOT, "static"))
svc = PropertyService(os.path.join(ROOT, "data"))


@app.errorhandler(ValueError)
@app.errorhandler(KeyError)
@app.errorhandler(TypeError)
def bad_request(e):
    return jsonify(error=str(e).strip("'\"")), 400


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/state")
def state():
    recent = [r.to_dict() for r in svc.history.to_list_backward()[:5]]
    return jsonify(stats=svc.stats(), recent=recent, synthetic=svc.meta.get("synthetic", True),
                   simulated=svc.meta.get("simulated_fields", []))


@app.get("/api/properties")
def properties():
    q = request.args.get("q", "").strip()
    items, search = svc.properties, None
    if q:
        method = request.args.get("method", "linear")
        r = svc.search_binary_id(q) if method == "binary" else svc.search_linear(request.args.get("field", "name"), q)
        items, search = r.matches, {"method": method, "comparisons": r.comparisons, "found": len(r.matches)}
    sort, key = None, request.args.get("sort")
    if key:
        algo = request.args.get("algo", "insertion")
        fn = bubble_sort if algo == "bubble" else insertion_sort
        r = fn(items, SORT_KEYS[key], request.args.get("reverse") == "1")
        items, sort = r.items, {"algo": algo, "comparisons": r.comparisons, "operations": r.operations}
    return jsonify(items=[p.to_dict() for p in items], search=search, sort=sort, total=len(svc.properties))


@app.post("/api/properties")
def add_property():
    return jsonify(svc.add_property(**request.get_json()).to_dict()), 201


@app.put("/api/properties/<pid>")
def update_property(pid):
    body = dict(request.get_json() or {})
    body.pop("property_id", None)                      # the ID itself can't change
    return jsonify(svc.update_property(pid, **body).to_dict())


@app.delete("/api/properties/<pid>")
def delete_property(pid):
    return jsonify(deleted=svc.delete_property(pid))


@app.post("/api/evaluate")
def evaluate():
    body = request.get_json()
    budget = body.get("budget")
    budget = float(budget) if budget not in (None, "") else None
    ranked = svc.evaluate(body["id"], budget)
    return jsonify(property=svc.get(body["id"]).to_dict(), results=ranked)


def history_view():
    h = svc.history
    pos, node = 0, h.head
    while node and node is not h.cursor:
        pos, node = pos + 1, node.next
    cur = h.current()
    return jsonify(record=cur.to_dict() if cur else None, position=pos + 1 if cur else 0, total=len(h),
                   forward=h.display_forward(lambda r: r.property_id),
                   backward=h.display_backward(lambda r: r.property_id))


@app.get("/api/history/<action>")
def history(action):
    if action == "prev":
        svc.history.move_prev()
    elif action == "next":
        svc.history.move_next()
    return history_view()


@app.get("/api/lists")
def lists():
    ids = [p.property_id for p in islice(svc.active, 10)]
    return jsonify(singly=" -> ".join(ids + ["...", "NULL"]), count=len(svc.active))


@app.get("/api/tree")
def tree():
    mode = request.args.get("rebuild")
    if mode:
        svc.rebuild_tree(balanced=(mode == "balanced"))
    path, found, pid = [], None, request.args.get("id", "").strip()
    if pid:
        data, path = svc.search_tree_id(pid)
        found = data.name if data else None
    return jsonify(nodes=[{"key": k, "depth": d, "parent": p} for k, d, p in svc.tree.layout()],
                   order=[k for k, _ in svc.tree.inorder()], path=path, found=found,
                   height=svc.tree.height(), size=len(svc.tree))


@app.get("/api/graph")
def graph():
    pid, algo = request.args.get("id", ""), request.args.get("algo", "bfs")
    prop = svc.get(pid)
    if prop is None:
        raise KeyError(f"{pid} not found")
    g, start = svc.build_graph(), f"P:{prop.property_id}"
    order = g.bfs(start) if algo == "bfs" else [(v, None) for v in g.dfs(start)]
    related = svc.related_by_use(pid)[:5]
    # A small neighbourhood to DRAW: the start, its neighbours, and 3 related properties.
    shown = [start] + g.neighbours(start) + [f"P:{r[0]}" for r in related[:3]]
    visit = {v: i + 1 for i, (v, _) in enumerate(order)}
    keep = set(shown)
    edges = [[a, b] for a in shown for b in g.neighbours(a) if b in keep and a < b]
    return jsonify(order=order, vertices=g.vertex_count(), edges=g.edge_count(), related=related,
                   sub={"nodes": [{"id": v, "visit": visit.get(v)} for v in shown], "edges": edges})


# ------------------------------------------------------------ playgrounds --
# Small, separate structures for the live demo. They never touch the saved data.
LIST_SEED = ("SR101", "SR102", "SR103")
TREE_SEED = (150, 125, 175, 110, 140, 160, 190, 105, 130, 170)
MAX_DEMO_NODES = 24
lab = {}


def reset_lab(part):
    if part in ("lists", "all"):
        lab["singly"], lab["doubly"] = SinglyLinkedList(), DoublyLinkedList()
        for v in LIST_SEED:
            lab["singly"].insert_end(v)
            lab["doubly"].insert_end(v)
    if part in ("tree", "all"):
        lab["tree"] = BinarySearchTree()
        for k in TREE_SEED:
            lab["tree"].insert(k, None)


reset_lab("all")


def list_state(msg, changed=None):
    return jsonify(singly=lab["singly"].to_list(), doubly=lab["doubly"].to_list_forward(),
                   doubly_back=lab["doubly"].to_list_backward(), message=msg, changed=changed)


@app.get("/api/lab/list")
def lab_list_view():
    return list_state("Pick an operation to see how the nodes change.")


@app.post("/api/lab/list")
def lab_list():
    body = request.get_json() or {}
    kind, op = body.get("list", "singly"), body.get("op", "")
    value = str(body.get("value", "")).strip().upper()[:10]
    if op == "reset":
        reset_lab("lists")
        return list_state("Lists reset to SR101, SR102, SR103.")
    if kind not in ("singly", "doubly"):
        raise ValueError("list must be 'singly' or 'doubly'")
    target = lab[kind]
    if not value:
        raise ValueError("Type a value first, e.g. SR500.")
    if op in ("front", "end"):
        if len(target) >= MAX_DEMO_NODES:
            raise ValueError("The demo list is full. Reset it first.")
        (target.insert_front if op == "front" else target.insert_end)(value)
        where = "front (new node points to the old head, head moves)" if op == "front" else \
                "end (old tail points to the new node, tail moves)"
        return list_state(f"Inserted {value} at the {where}. Time O(1).", changed=value)
    if op == "delete":
        if not target.delete(lambda d: d == value):
            raise ValueError(f"{value} is not in the {kind} list.")
        how = ("walked from the head to find it, then bypassed it: previous.next = node.next. Time O(n)"
               if kind == "singly" else
               "found it, then unlinked it using its own prev and next pointers. Search O(n), unlink O(1)")
        return list_state(f"Deleted {value}: {how}.")
    raise ValueError("op must be front, end, delete or reset")


def tree_state(msg, path=None, changed=None):
    t = lab["tree"]
    return jsonify(nodes=[{"key": k, "depth": d, "parent": p} for k, d, p in t.layout()],
                   order=[k for k, _ in t.inorder()], path=path or [], changed=changed,
                   height=t.height(), size=len(t), message=msg)


@app.get("/api/lab/tree")
def lab_tree_view():
    return tree_state("Insert, search or delete an ID. Smaller IDs go left, larger go right.")


@app.post("/api/lab/tree")
def lab_tree():
    body = request.get_json() or {}
    op = body.get("op", "")
    if op == "reset":
        reset_lab("tree")
        return tree_state("Tree reset to its 10 starting IDs.")
    raw = str(body.get("id", "")).strip().upper()
    key = id_to_key(raw if raw.startswith("SR") else f"SR{raw}")
    t = lab["tree"]
    _, path = t.search(key)
    if op == "insert":
        if len(t) >= MAX_DEMO_NODES:
            raise ValueError("The demo tree is full. Reset it first.")
        if not t.insert(key, None):
            raise ValueError(f"SR{key} is already in the tree (duplicate IDs are rejected).")
        return tree_state(f"Inserted SR{key} after {len(path)} comparisons. Average O(log n), worst O(n).",
                          path=path + [key], changed=key)
    if op == "search":
        found = path and path[-1] == key
        return tree_state(f"{'Found' if found else 'Not found:'} SR{key} after {len(path)} comparisons.", path=path)
    if op == "delete":
        if not t.delete(key):
            raise ValueError(f"SR{key} is not in the tree.")
        return tree_state(f"Deleted SR{key}. A node with two children is replaced by its in-order successor.")
    raise ValueError("op must be insert, search, delete or reset")


@app.get("/api/complexity")
def complexity():
    """Measured on the live data, without changing the live tree."""
    n = len(svc.properties)
    last_id = svc.sorted_by_id()[-1].property_id if n else "SR101"
    lin = svc.search_linear("id", last_id, "exact")
    binr = svc.search_binary_id(last_id)
    _, path = svc.search_tree_id(last_id)
    bub, ins = svc.sort("ask", "bubble"), svc.sort("ask", "insertion")
    worst = BinarySearchTree()
    for p in svc.sorted_by_id():
        worst.insert(p.key, None)
    g = svc.build_graph()
    return jsonify(n=n, target=last_id, linear=lin.comparisons, binary=binr.comparisons, bst=len(path),
                   bubble=[bub.comparisons, bub.operations], insertion=[ins.comparisons, ins.operations],
                   height_balanced=svc.tree.height(), height_worst=worst.height(),
                   vertices=g.vertex_count(), edges=g.edge_count())


if __name__ == "__main__":
    app.run(port=5000, debug=False)
