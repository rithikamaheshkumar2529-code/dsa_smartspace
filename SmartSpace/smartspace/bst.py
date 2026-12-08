"""Binary Search Tree keyed by the numeric property ID (CLO5).

Rule: smaller keys go LEFT, larger keys go RIGHT. Duplicate IDs are rejected.
All operations are iterative, so a degenerate (list-shaped) tree cannot hit
Python's recursion limit.
"""
from .linked_lists import LinkedQueue


class TreeNode:
    __slots__ = ("key", "data", "left", "right")

    def __init__(self, key, data):
        self.key = key
        self.data = data
        self.left = None
        self.right = None


class BinarySearchTree:
    def __init__(self):
        self.root = None
        self.size = 0

    def insert(self, key, data):
        """Insert; return False (and change nothing) if the key already exists.
        Average O(log n), worst case O(n) when the tree is unbalanced."""
        if self.root is None:
            self.root = TreeNode(key, data)
            self.size = 1
            return True
        node = self.root
        while True:
            if key == node.key:
                return False                            # duplicate ID
            side = "left" if key < node.key else "right"
            child = getattr(node, side)
            if child is None:
                setattr(node, side, TreeNode(key, data))
                self.size += 1
                return True
            node = child

    def search(self, key):
        """Return (data or None, path) where path = keys visited on the way.
        The path length is the comparison count (and is drawn in the GUI)."""
        path, node = [], self.root
        while node:
            path.append(node.key)
            if key == node.key:
                return node.data, path
            node = node.left if key < node.key else node.right
        return None, path

    def delete(self, key):
        """Remove a key (leaf, one child, or two children). True if it existed."""
        parent, node = None, self.root
        while node and node.key != key:
            parent = node
            node = node.left if key < node.key else node.right
        if node is None:
            return False
        if node.left and node.right:
            # Two children: copy up the in-order successor (smallest key in the
            # right subtree), then delete that successor node instead.
            succ_parent, succ = node, node.right
            while succ.left:
                succ_parent, succ = succ, succ.left
            node.key, node.data = succ.key, succ.data
            parent, node = succ_parent, succ
        child = node.left if node.left else node.right   # at most one child now
        if parent is None:
            self.root = child
        elif parent.left is node:
            parent.left = child
        else:
            parent.right = child
        self.size -= 1
        return True

    def inorder(self):
        """[(key, data), ...] in ascending key order. O(n)."""
        result, stack, node = [], [], self.root
        while stack or node:
            while node:
                stack.append(node)
                node = node.left
            node = stack.pop()
            result.append((node.key, node.data))
            node = node.right
        return result

    def layout(self):
        """Level-order [(key, depth, parent_key)] used to DRAW the tree."""
        out = []
        if self.root is None:
            return out
        queue = LinkedQueue()
        queue.enqueue((self.root, 0, None))
        while not queue.is_empty():
            node, depth, parent_key = queue.dequeue()
            out.append((node.key, depth, parent_key))
            if node.left:
                queue.enqueue((node.left, depth + 1, node.key))
            if node.right:
                queue.enqueue((node.right, depth + 1, node.key))
        return out

    def height(self):
        """Number of levels (0 for an empty tree)."""
        return max((d for _, d, _ in self.layout()), default=-1) + 1

    def insert_balanced(self, sorted_pairs):
        """Insert already-sorted (key, data) pairs MEDIAN FIRST so the tree
        stays shallow. Inserting sorted data one-by-one would build a
        list-shaped tree with O(n) search."""
        stack = [(0, len(sorted_pairs) - 1)]
        while stack:
            low, high = stack.pop()
            if low > high:
                continue
            mid = (low + high) // 2
            self.insert(*sorted_pairs[mid])
            stack.append((low, mid - 1))
            stack.append((mid + 1, high))

    def __len__(self):
        return self.size
