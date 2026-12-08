"""Console demo of all five CLOs. Run:  python demo.py"""
import tempfile

from smartspace.service import PropertyService
from smartspace.linked_lists import SinglyLinkedList, DoublyLinkedList
from smartspace.sorting import bubble_sort, insertion_sort
from smartspace.recommendation import recommend

svc = PropertyService(tempfile.mkdtemp())       # temp folder: demo never touches saved data


def title(t):
    print("\n" + "=" * 70 + f"\n{t}\n" + "=" * 70)


title("CLO1 - three structures hold the same records")
print(f"Python list: {len(svc.properties)} | linked list: {len(svc.active)} | BST: {len(svc.tree)}")
print("Data source:", svc.meta["source"])

title("CLO2 - recommendation for SR101 (tenant budget AED 9,000)")
p = svc.get("SR101")
print(p.name, "|", p.location, "|", p.area_sqft, "sq ft | owner ask AED", p.owner_ask)
for r in svc.evaluate("SR101", 9000)[:3]:
    print(f"  {r['score']:6.2f}%  {r['use']}")
    for name, f in r["factors"].items():
        print(f"           {name:<13}{f['score']:6.1f}  {f['note']}")

title("CLO3 - search and sort (with real comparison counts)")
lin = svc.search_linear("id", "SR160", "exact")
bin_ = svc.search_binary_id("SR160")
print(f"Linear search SR160: {lin.comparisons} comparisons | Binary search: {bin_.comparisons}")
b = svc.sort("ask", "bubble"); i = svc.sort("ask", "insertion")
print(f"Bubble sort by ask:    {b.comparisons} comparisons, {b.operations} swaps")
print(f"Insertion sort by ask: {i.comparisons} comparisons, {i.operations} shifts")

title("CLO4 - linked lists")
sll = SinglyLinkedList()
for x in ("SR101", "SR102", "SR103"):
    sll.insert_end(x)
print("Singly :", sll.display())
sll.delete(lambda x: x == "SR102")
print("After deleting SR102:", sll.display())
print("Doubly forward :", svc.history.display_forward(lambda r: r.property_id))
svc.evaluate("SR102"); svc.evaluate("SR103")
print("Doubly forward :", svc.history.display_forward(lambda r: r.property_id))
print("Doubly backward:", svc.history.display_backward(lambda r: r.property_id))

title("CLO5 - BST and graph")
data, path = svc.search_tree_id("SR160")
print("BST search SR160 path:", path, "->", data.name)
print("Tree height (balanced):", svc.tree.height(), "| degenerate worst case:", svc.rebuild_tree(balanced=False))
svc.rebuild_tree(balanced=True)
g = svc.build_graph()
print(f"Graph: {g.vertex_count()} vertices, {g.edge_count()} edges")
print("BFS from P:SR101 (first 8):", g.bfs("P:SR101")[:8])
print("DFS from P:SR101 (first 8):", g.dfs("P:SR101")[:8])
print("Related by shared uses:", svc.related_by_use("SR101")[:3])
