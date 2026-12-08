"""Hand-written linked lists (CLO1 / CLO4). No library list classes are used.

SinglyLinkedList : active property records (one pointer per node)
DoublyLinkedList : evaluation history (prev + next pointers, so we can go
                   backwards as well as forwards)
LinkedQueue      : FIFO queue built on the singly linked list (used by BFS)
"""


# ----------------------------------------------------------------- singly --
class Node:
    """One cell: a payload and ONE pointer to the next cell."""
    __slots__ = ("data", "next")

    def __init__(self, data):
        self.data = data
        self.next = None


class SinglyLinkedList:
    def __init__(self):
        self.head = None
        self.tail = None      # keeping a tail pointer makes insert_end O(1)
        self.size = 0

    def insert_front(self, data):                      # O(1)
        node = Node(data)
        node.next = self.head
        self.head = node
        if self.tail is None:
            self.tail = node
        self.size += 1

    def insert_end(self, data):                        # O(1) with tail pointer
        node = Node(data)
        if self.tail is None:
            self.head = self.tail = node
        else:
            self.tail.next = node
            self.tail = node
        self.size += 1

    def remove_front(self):                            # O(1)
        if self.head is None:
            raise IndexError("remove from empty list")
        node = self.head
        self.head = node.next
        if self.head is None:
            self.tail = None
        self.size -= 1
        return node.data

    def find(self, match):                             # O(n)
        """Return the first payload for which match(payload) is True."""
        current = self.head
        while current:
            if match(current.data):
                return current.data
            current = current.next
        return None

    def delete(self, match):                           # O(n)
        """Unlink the first node whose payload satisfies match. True if found."""
        previous, current = None, self.head
        while current:
            if match(current.data):
                if previous is None:
                    self.head = current.next           # deleting the head
                else:
                    previous.next = current.next       # bypass the node
                if current is self.tail:
                    self.tail = previous               # deleted the last node
                self.size -= 1
                return True
            previous, current = current, current.next
        return False

    def __iter__(self):                                # traversal, O(n)
        current = self.head
        while current:
            yield current.data
            current = current.next

    def __len__(self):
        return self.size

    def to_list(self):
        return list(self)

    def display(self, label=str):
        """'SR101 -> SR102 -> NULL' (returns text so the GUI can show it)."""
        return " -> ".join([label(d) for d in self] + ["NULL"])


# ----------------------------------------------------------------- doubly --
class DoublyNode:
    """One cell: a payload plus pointers to BOTH neighbours."""
    __slots__ = ("data", "prev", "next")

    def __init__(self, data):
        self.data = data
        self.prev = None
        self.next = None


class DoublyLinkedList:
    def __init__(self):
        self.head = None
        self.tail = None
        self.size = 0
        self.cursor = None    # the node currently being viewed (history browser)

    def insert_end(self, data):                        # O(1)
        node = DoublyNode(data)
        if self.tail is None:
            self.head = self.tail = node
        else:
            node.prev = self.tail
            self.tail.next = node
            self.tail = node
        self.size += 1
        self.cursor = node                             # newest record becomes current

    def insert_front(self, data):                      # O(1)
        node = DoublyNode(data)
        if self.head is None:
            self.head = self.tail = node
        else:
            node.next = self.head
            self.head.prev = node
            self.head = node
        self.size += 1
        if self.cursor is None:
            self.cursor = node

    def delete(self, match):                           # O(n) search, O(1) unlink
        current = self.head
        while current:
            if match(current.data):
                if current.prev:
                    current.prev.next = current.next
                else:
                    self.head = current.next
                if current.next:
                    current.next.prev = current.prev
                else:
                    self.tail = current.prev
                if self.cursor is current:
                    self.cursor = current.prev or current.next
                self.size -= 1
                return True
            current = current.next
        return False

    def to_list_forward(self):                         # head -> tail
        out, current = [], self.head
        while current:
            out.append(current.data)
            current = current.next
        return out

    def to_list_backward(self):                        # tail -> head (needs prev!)
        out, current = [], self.tail
        while current:
            out.append(current.data)
            current = current.prev
        return out

    def display_forward(self, label=str):
        return " <-> ".join(["NULL"] + [label(d) for d in self.to_list_forward()] + ["NULL"])

    def display_backward(self, label=str):
        return " <-> ".join(["NULL"] + [label(d) for d in self.to_list_backward()] + ["NULL"])

    # --- cursor navigation (Evaluation History screen) ---
    def current(self):
        return self.cursor.data if self.cursor else None

    def move_prev(self):
        if self.cursor and self.cursor.prev:
            self.cursor = self.cursor.prev
        return self.current()

    def move_next(self):
        if self.cursor and self.cursor.next:
            self.cursor = self.cursor.next
        return self.current()

    def __len__(self):
        return self.size


# ------------------------------------------------------------------ queue --
class LinkedQueue:
    """FIFO queue on a singly linked list: enqueue and dequeue are both O(1).
    (A Python list's pop(0) is O(n), which would make BFS slower than O(V+E).)"""

    def __init__(self):
        self._list = SinglyLinkedList()

    def enqueue(self, item):
        self._list.insert_end(item)

    def dequeue(self):
        return self._list.remove_front()

    def is_empty(self):
        return len(self._list) == 0

    def __len__(self):
        return len(self._list)
