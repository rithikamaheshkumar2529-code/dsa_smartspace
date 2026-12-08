"""Undirected graph as an adjacency list, with BFS and DFS (CLO5).

Vertex labels carry a prefix so different kinds never collide:
    P:SR101  property      F:internet  facility      U:Co-working hub  use
"""
from .linked_lists import LinkedQueue


class Graph:
    def __init__(self):
        self.adjacency = {}                 # vertex -> list of neighbours

    def add_vertex(self, vertex):
        if vertex not in self.adjacency:
            self.adjacency[vertex] = []

    def add_edge(self, v1, v2):
        """Undirected edge; ignores self-loops and duplicates."""
        if v1 == v2:
            return
        self.add_vertex(v1)
        self.add_vertex(v2)
        if v2 not in self.adjacency[v1]:
            self.adjacency[v1].append(v2)
            self.adjacency[v2].append(v1)

    def neighbours(self, vertex):
        return list(self.adjacency.get(vertex, []))

    def vertex_count(self):
        return len(self.adjacency)

    def edge_count(self):
        return sum(len(n) for n in self.adjacency.values()) // 2

    def bfs(self, start, max_depth=None):
        """Breadth-first: level by level. Returns [(vertex, depth), ...].
        O(V + E) because the queue's enqueue/dequeue are O(1)."""
        if start not in self.adjacency:
            raise KeyError(f"Unknown vertex {start}")
        depth = {start: 0}                  # doubles as the visited set
        queue = LinkedQueue()
        queue.enqueue(start)
        order = []
        while not queue.is_empty():
            vertex = queue.dequeue()
            order.append((vertex, depth[vertex]))
            if max_depth is not None and depth[vertex] >= max_depth:
                continue
            for n in self.adjacency[vertex]:
                if n not in depth:
                    depth[n] = depth[vertex] + 1
                    queue.enqueue(n)
        return order

    def dfs(self, start):
        """Depth-first: follow one path as far as it goes, then backtrack.
        Uses an explicit stack (same visiting order as the recursive version,
        but safe for large graphs). O(V + E)."""
        if start not in self.adjacency:
            raise KeyError(f"Unknown vertex {start}")
        visited, order, stack = set(), [], [start]
        while stack:
            vertex = stack.pop()
            if vertex in visited:
                continue
            visited.add(vertex)
            order.append(vertex)
            for n in reversed(self.adjacency[vertex]):
                if n not in visited:
                    stack.append(n)
        return order
