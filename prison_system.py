"""
SMART PRISON SECURITY SYSTEM
Data Structures (DBTE 7544) - CA4 Project

CLO1  Choice of structures   : each security task uses the structure that fits
CLO2  Algorithm + complexity : escape-risk check, complexity table (menu 9)
CLO3  Searching + sorting    : find inmate (linear by name / binary by ID),
                               upcoming releases (bubble vs insertion sort)
CLO4  Linked lists           : singly   -> visitor queue
                               doubly   -> inmate transfer log (with undo)
                               circular -> guard patrol rotation
CLO5  Tree + graph           : BST of inmate records,
                               facility map graph  -> BFS incident response,
                               BFS escape-risk check under lockdown,
                               DFS reachable zones,
                               inmate association network -> BFS link chains

Fictional sample data. Run:  python prison_system.py
"""

from collections import deque


# ======================================================================
# INMATE RECORD
# ======================================================================

class Inmate:
    def __init__(self, iid, name, block, release_year, risk):
        self.iid = iid
        self.name = name
        self.block = block
        self.release_year = release_year
        self.risk = risk                         # Low / Medium / High
        self.transfers = TransferLog()           # each inmate owns a DLL
        self.transfers.push(block)
        self.left = None                         # BST pointers
        self.right = None

    def __str__(self):
        return (f"{self.iid}  {self.name:15} {self.block:13} "
                f"release {self.release_year}  risk {self.risk}")


# ======================================================================
# CLO3 - SEARCHING
# ======================================================================

def linear_search_name(inmates, text):
    """Partial name match over an unsorted array. O(n) time, O(1) space."""
    found, comparisons = [], 0
    for inmate in inmates:
        comparisons += 1
        if text.lower() in inmate.name.lower():
            found.append(inmate)
    return found, comparisons


def binary_search_id(sorted_inmates, iid):
    """Exact ID on an array sorted by ID. O(log n) time, O(1) space."""
    low, high, comparisons = 0, len(sorted_inmates) - 1, 0
    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        if sorted_inmates[mid].iid == iid:
            return sorted_inmates[mid], comparisons
        if sorted_inmates[mid].iid < iid:
            low = mid + 1
        else:
            high = mid - 1
    return None, comparisons


# ======================================================================
# CLO3 - SORTING by release year (upcoming releases first)
# ======================================================================

def bubble_sort(inmates):
    """O(n^2) worst, O(n) best (early exit), O(1) space."""
    arr = inmates[:]
    comparisons = swaps = 0
    for i in range(len(arr) - 1):
        swapped = False
        for j in range(len(arr) - 1 - i):
            comparisons += 1
            if arr[j].release_year > arr[j + 1].release_year:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swaps += 1
                swapped = True
        if not swapped:
            break
    return arr, comparisons, swaps


def insertion_sort(inmates):
    """O(n^2) worst, O(n) best on nearly sorted data, O(1) space."""
    arr = inmates[:]
    comparisons = shifts = 0
    for i in range(1, len(arr)):
        current = arr[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if arr[j].release_year > current.release_year:
                arr[j + 1] = arr[j]
                shifts += 1
                j -= 1
            else:
                break
        arr[j + 1] = current
    return arr, comparisons, shifts


# ======================================================================
# CLO4 - SINGLY LINKED LIST: visitor queue (FIFO)
# ======================================================================

class VisitorNode:
    def __init__(self, visitor, inmate_id):
        self.visitor = visitor
        self.inmate_id = inmate_id
        self.next = None


class VisitorQueue:
    def __init__(self):
        self.head = self.tail = None

    def enqueue(self, visitor, inmate_id):       # add at tail: O(1)
        node = VisitorNode(visitor, inmate_id)
        if self.tail is None:
            self.head = self.tail = node
        else:
            self.tail.next = node
            self.tail = node

    def dequeue(self):                           # remove head: O(1)
        if self.head is None:
            return None
        node = self.head
        self.head = node.next
        if self.head is None:
            self.tail = None
        return node

    def cancel(self, visitor):                   # search + unlink: O(n)
        prev, cur = None, self.head
        while cur:
            if cur.visitor.lower() == visitor.lower():
                if prev:
                    prev.next = cur.next
                else:
                    self.head = cur.next
                if cur is self.tail:
                    self.tail = prev
                return True
            prev, cur = cur, cur.next
        return False

    def display(self):
        cur, parts = self.head, []
        while cur:
            parts.append(f"[{cur.visitor} -> {cur.inmate_id}]")
            cur = cur.next
        print("  " + (" -> ".join(parts) + " -> None" if parts else "Queue empty"))


# ======================================================================
# CLO4 - DOUBLY LINKED LIST: inmate transfer log
# ======================================================================

class TransferNode:
    def __init__(self, block):
        self.block = block
        self.prev = None
        self.next = None


class TransferLog:
    def __init__(self):
        self.head = self.tail = None

    def push(self, block):                       # append at tail: O(1)
        node = TransferNode(block)
        if self.tail is None:
            self.head = self.tail = node
        else:
            node.prev = self.tail
            self.tail.next = node
            self.tail = node

    def undo(self):                              # remove tail: O(1)
        if self.tail is None or self.tail.prev is None:
            return None
        self.tail = self.tail.prev
        self.tail.next = None
        return self.tail.block

    def forward(self):
        cur, out = self.head, []
        while cur:
            out.append(cur.block)
            cur = cur.next
        return out

    def backward(self):
        cur, out = self.tail, []
        while cur:
            out.append(cur.block)
            cur = cur.prev
        return out


# ======================================================================
# CLO4 - CIRCULAR LINKED LIST: guard patrol rotation
# ======================================================================

class Checkpoint:
    def __init__(self, name):
        self.name = name
        self.next = None


class PatrolRoute:
    def __init__(self):
        self.current = None

    def add(self, name):                         # O(n) to reach the last node
        node = Checkpoint(name)
        if self.current is None:
            node.next = node
            self.current = node
            return
        last = self.current
        while last.next is not self.current:
            last = last.next
        last.next = node
        node.next = self.current

    def remove(self, name):                      # O(n)
        if self.current is None:
            return False
        prev, cur = None, self.current
        while True:
            if cur.name.lower() == name.lower():
                if cur.next is cur:
                    self.current = None
                    return True
                if prev is None:
                    prev = cur
                    while prev.next is not cur:
                        prev = prev.next
                prev.next = cur.next
                if cur is self.current:
                    self.current = cur.next
                return True
            prev, cur = cur, cur.next
            if cur is self.current:
                return False

    def advance(self):                           # O(1)
        if self.current is None:
            return None
        here = self.current.name
        self.current = self.current.next
        return here

    def display(self):
        if self.current is None:
            print("  No checkpoints")
            return
        parts, cur = [], self.current
        while True:
            parts.append(cur.name)
            cur = cur.next
            if cur is self.current:
                break
        print("  " + " -> ".join(parts) + f" -> back to {self.current.name}")


# ======================================================================
# CLO5 - BINARY SEARCH TREE of inmates (key = inmate ID)
# ======================================================================

class InmateBST:
    def __init__(self):
        self.root = None

    def insert(self, inmate):                    # O(log n) avg, O(n) worst
        if self.root is None:
            self.root = inmate
            return True
        cur = self.root
        while True:
            if inmate.iid == cur.iid:
                return False
            if inmate.iid < cur.iid:
                if cur.left is None:
                    cur.left = inmate
                    return True
                cur = cur.left
            else:
                if cur.right is None:
                    cur.right = inmate
                    return True
                cur = cur.right

    def search(self, iid):                       # O(log n) avg, O(n) worst
        cur, path = self.root, []
        while cur:
            path.append(cur.iid)
            if iid == cur.iid:
                return cur, path
            cur = cur.left if iid < cur.iid else cur.right
        return None, path

    def delete(self, iid):
        """
        Remove an inmate by ID. O(log n) avg, O(n) worst. Three cases:
          1. leaf            -> just unlink it
          2. one child       -> the child takes its place
          3. two children    -> the in-order successor (smallest ID in the
                                right subtree) takes its place
        Returns the removed record, or None if the ID is not in the tree.
        """
        self.root, removed = self._delete(self.root, iid)
        return removed

    def _delete(self, node, iid):
        if node is None:
            return None, None
        if iid < node.iid:
            node.left, removed = self._delete(node.left, iid)
            return node, removed
        if iid > node.iid:
            node.right, removed = self._delete(node.right, iid)
            return node, removed
        # found it
        if node.left is None:                    # case 1 or 2
            return node.right, node
        if node.right is None:                   # case 2
            return node.left, node
        parent, succ = node, node.right          # case 3: find successor
        while succ.left:
            parent, succ = succ, succ.left
        if parent is not node:                   # detach successor
            parent.left = succ.right
            succ.right = node.right
        succ.left = node.left
        node.left = node.right = None
        return succ, node

    def update(self, iid, name=None, block=None, release_year=None, risk=None):
        """Search O(log n), then change fields in place. ID (the key) never changes."""
        inmate, _ = self.search(iid)
        if inmate is None:
            return None
        if name:
            inmate.name = name
        if block and block != inmate.block:
            inmate.transfers.push(block)         # a move is logged in the DLL
            inmate.block = block
        if release_year:
            inmate.release_year = release_year
        if risk:
            inmate.risk = risk
        return inmate

    def inorder(self, node, out):                # O(n), sorted by ID
        if node:
            self.inorder(node.left, out)
            out.append(node)
            self.inorder(node.right, out)
        return out

    def show(self, node=None, depth=0, tag="Root: ", first=True):
        if first:
            node = self.root
        if node:
            print("    " * depth + tag + f"{node.iid} ({node.name})")
            if node.left:
                self.show(node.left, depth + 1, "L--- ", False)
            if node.right:
                self.show(node.right, depth + 1, "R--- ", False)


# ======================================================================
# CLO5 - GRAPH 1: facility map with lockable doors
# ======================================================================

class FacilityMap:
    def __init__(self):
        self.adj = {}
        self.locked = set()                      # set of frozenset({a, b})

    def connect(self, a, b):
        self.adj.setdefault(a, []).append(b)
        self.adj.setdefault(b, []).append(a)

    def zone(self, text):
        for z in self.adj:
            if z.lower() == text.lower():
                return z
        return None

    def is_open(self, a, b):
        return frozenset((a, b)) not in self.locked

    def lock(self, a, b):
        self.locked.add(frozenset((a, b)))

    def unlock_all(self):
        self.locked.clear()

    def bfs_path(self, start, goal):
        """Shortest open route. O(V + E) time, O(V) space."""
        parent = {start: None}
        queue = deque([start])
        while queue:
            z = queue.popleft()
            if z == goal:
                break
            for nxt in self.adj[z]:
                if nxt not in parent and self.is_open(z, nxt):
                    parent[nxt] = z
                    queue.append(nxt)
        if goal not in parent:
            return None
        path, cur = [], goal
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        return path[::-1]

    def dfs_reachable(self, start):
        """Every zone reachable through open doors. O(V + E)."""
        seen, order, stack = set(), [], [start]
        while stack:
            z = stack.pop()
            if z in seen:
                continue
            seen.add(z)
            order.append(z)
            for nxt in reversed(self.adj[z]):
                if nxt not in seen and self.is_open(z, nxt):
                    stack.append(nxt)
        return order

    def show(self):
        for z, doors in self.adj.items():
            marks = [d + (" [LOCKED]" if not self.is_open(z, d) else "") for d in doors]
            print(f"  {z:14} -> {', '.join(marks)}")


CELL_BLOCKS = ["Block A", "Block B", "Block C"]
EXIT = "Main Gate"


def escape_risk_check(facility):
    """
    THE CORE ALGORITHM (CLO2):
    For each cell block, run BFS to the Main Gate through open doors.
    A path found = escape risk.
    Time: O(B * (V + E)) for B blocks. Space: O(V).
    """
    risky = []
    for block in CELL_BLOCKS:
        path = facility.bfs_path(block, EXIT)
        if path:
            risky.append((block, path))
    return risky


def build_facility():
    f = FacilityMap()
    for a, b in [("Block A", "Corridor 1"), ("Block B", "Corridor 1"),
                 ("Block C", "Corridor 2"), ("Corridor 1", "Cafeteria"),
                 ("Corridor 2", "Cafeteria"), ("Corridor 1", "Yard"),
                 ("Corridor 2", "Infirmary"), ("Cafeteria", "Guard Station"),
                 ("Yard", "Guard Station"), ("Infirmary", "Guard Station"),
                 ("Guard Station", "Visitor Room"), ("Visitor Room", "Main Gate"),
                 ("Yard", "Main Gate")]:
        f.connect(a, b)
    return f


# ======================================================================
# CLO5 - GRAPH 2: inmate association network
# ======================================================================

class AssociationNetwork:
    def __init__(self):
        self.adj = {}

    def link(self, a, b):
        self.adj.setdefault(a, []).append(b)
        self.adj.setdefault(b, []).append(a)

    def chain(self, start, goal):
        """BFS: shortest chain of known contacts between two inmates."""
        if start not in self.adj or goal not in self.adj:
            return None
        parent = {start: None}
        queue = deque([start])
        while queue:
            x = queue.popleft()
            if x == goal:
                break
            for nxt in self.adj[x]:
                if nxt not in parent:
                    parent[nxt] = x
                    queue.append(nxt)
        if goal not in parent:
            return None
        path, cur = [], goal
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        return path[::-1]

    def remove(self, iid):
        """Remove an inmate and every link to them. O(V + E)."""
        for other in self.adj.pop(iid, []):
            self.adj[other] = [x for x in self.adj[other] if x != iid]
            if not self.adj[other]:
                del self.adj[other]

    def groups(self):
        """Connected components with BFS. O(V + E)."""
        seen, groups = set(), []
        for start in self.adj:
            if start in seen:
                continue
            group, queue = [], deque([start])
            seen.add(start)
            while queue:
                x = queue.popleft()
                group.append(x)
                for nxt in self.adj[x]:
                    if nxt not in seen:
                        seen.add(nxt)
                        queue.append(nxt)
            groups.append(group)
        return groups


# ======================================================================
# SAMPLE DATA (fictional)
# ======================================================================

def load_data():
    bst = InmateBST()
    records = [(5010, "Karim Haddad", "Block A", 2029, "Medium"),
               (2530, "Leo Grant", "Block B", 2027, "Low"),
               (7720, "Viktor Petrov", "Block C", 2034, "High"),
               (1205, "Sam Okafor", "Block A", 2026, "Low"),
               (3340, "Ray Moreno", "Block B", 2031, "High"),
               (6615, "Tomas Silva", "Block C", 2028, "Medium"),
               (9050, "Dev Malhotra", "Block A", 2030, "Medium"),
               (4480, "Ali Rahman", "Block B", 2027, "Low")]
    for r in records:
        bst.insert(Inmate(*r))

    # transfer history for one inmate
    viktor, _ = bst.search(7720)
    viktor.transfers.head.block = "Block A"
    viktor.transfers.tail = viktor.transfers.head
    for b in ["Infirmary", "Block B", "Block C"]:
        viktor.transfers.push(b)

    network = AssociationNetwork()
    for a, b in [(7720, 3340), (3340, 9050), (9050, 5010),
                 (2530, 4480), (1205, 6615)]:
        network.link(a, b)

    visitors = VisitorQueue()
    visitors.enqueue("Mrs Haddad", 5010)
    visitors.enqueue("Lawyer Chen", 7720)
    visitors.enqueue("J. Grant", 2530)

    patrol = PatrolRoute()
    for c in ["Block A", "Block B", "Block C", "Yard", "Main Gate"]:
        patrol.add(c)

    return bst, build_facility(), network, visitors, patrol


# ======================================================================
# MENU
# ======================================================================

COMPLEXITY = [
    ("Find inmate by name", "Array, linear search", "O(n)", "O(1)"),
    ("Find inmate by ID", "Sorted array, binary", "O(log n)", "O(1)"),
    ("Upcoming releases", "Bubble / insertion", "O(n^2), best O(n)", "O(1)"),
    ("Visitor check-in/out", "Singly linked list", "O(1)", "O(1)"),
    ("Log / undo transfer", "Doubly linked list", "O(1)", "O(1)"),
    ("Next patrol checkpoint", "Circular linked list", "O(1)", "O(1)"),
    ("Inmate record lookup", "BST", "O(log n) avg, O(n) worst", "O(1)"),
    ("Update / delete record", "BST", "O(log n) avg, O(n) worst", "O(h)"),
    ("Incident response route", "Graph + BFS", "O(V + E)", "O(V)"),
    ("Escape-risk check", "Graph + BFS per block", "O(B(V + E))", "O(V)"),
    ("Association groups", "Graph + BFS", "O(V + E)", "O(V)"),
]


def ask_int(prompt):
    try:
        return int(input(prompt).strip())
    except ValueError:
        print("  Enter a number.")
        return None


def main():
    bst, facility, network, visitors, patrol = load_data()
    menu = """
============ SMART PRISON SECURITY SYSTEM ============
 1. Find inmate (linear by name / binary by ID)
 2. Upcoming releases (bubble vs insertion sort)
 3. Inmate records (BST search / add / view tree)
 4. Transfer log (doubly linked list)
 5. Visitor queue (singly linked list)
 6. Guard patrol (circular linked list)
 7. Lockdown simulator + escape-risk check (graph BFS/DFS)
 8. Association network (graph BFS)
 9. Complexity table
 0. Exit
======================================================"""
    while True:
        print(menu)
        choice = input("Choose: ").strip()
        everyone = bst.inorder(bst.root, [])     # array sorted by ID

        if choice == "1":
            text = input("  Name or ID: ").strip()
            if text.isdigit():
                found, comps = binary_search_id(everyone, int(text))
                print(f"  Binary search: {found if found else 'not found'}  [{comps} comparisons]")
            else:
                found, comps = linear_search_name(everyone, text)
                for f in found:
                    print("  ", f)
                print(f"  Linear search: {len(found)} match(es)  [{comps} comparisons]")

        elif choice == "2":
            ranked, b_c, b_s = bubble_sort(everyone)
            _, i_c, i_s = insertion_sort(everyone)
            print("\n  Releases, soonest first:")
            for p in ranked:
                print("  ", p)
            print(f"\n  Bubble sort    : {b_c} comparisons, {b_s} swaps")
            print(f"  Insertion sort : {i_c} comparisons, {i_s} shifts")

        elif choice == "3":
            bst.show()
            sub = input("  (s) search  (a) add  (u) update  (d) delete  (Enter) back: ").strip().lower()
            if sub == "s":
                iid = ask_int("  Inmate ID: ")
                found, path = bst.search(iid)
                print("  Path: " + " -> ".join(map(str, path)))
                print("  ", found if found else "Not found", f"({len(path)} steps)")
            elif sub == "a":
                iid = ask_int("  New ID: ")
                name = input("  Name: ").strip()
                block = input("  Block (Block A/B/C): ").strip() or "Block A"
                year = ask_int("  Release year: ") or 2030
                if iid is not None:
                    ok = bst.insert(Inmate(iid, name, block, year, "Low"))
                    print("  Added" if ok else "  ID already exists")
                    bst.show()
            elif sub == "u":
                iid = ask_int("  Inmate ID to update: ")
                found, _ = bst.search(iid) if iid is not None else (None, [])
                if not found:
                    print("  Not found")
                else:
                    print("  Press Enter to keep a field unchanged.")
                    name = input(f"  Name [{found.name}]: ").strip()
                    block = input(f"  Location [{found.block}]: ").strip()
                    year = input(f"  Release year [{found.release_year}]: ").strip()
                    risk = input(f"  Risk [{found.risk}]: ").strip()
                    bst.update(iid, name or None, block or None,
                               int(year) if year.isdigit() else None, risk or None)
                    print("  Updated:", found)
            elif sub == "d":
                iid = ask_int("  Inmate ID to delete: ")
                removed = bst.delete(iid) if iid is not None else None
                if removed:
                    network.remove(iid)
                    print(f"  Deleted {removed.iid} {removed.name}")
                    bst.show()
                else:
                    print("  Not found")

        elif choice == "4":
            iid = ask_int("  Inmate ID (try 7720): ")
            found, _ = bst.search(iid) if iid is not None else (None, [])
            if not found:
                print("  Not found")
                continue
            print("  Forward : " + " -> ".join(found.transfers.forward()))
            print("  Backward: " + " -> ".join(found.transfers.backward()))
            sub = input("  (t) transfer  (u) undo last  (Enter) back: ").strip().lower()
            if sub == "t":
                block = input("  New location: ").strip()
                found.transfers.push(block)
                found.block = block
            elif sub == "u":
                back = found.transfers.undo()
                if back:
                    found.block = back
                    print(f"  Undone. Back in {back}")
                else:
                    print("  Nothing to undo")
            print("  Forward : " + " -> ".join(found.transfers.forward()))

        elif choice == "5":
            visitors.display()
            sub = input("  (a) add  (n) next visitor  (c) cancel  (Enter) back: ").strip().lower()
            if sub == "a":
                name = input("  Visitor name: ").strip()
                iid = ask_int("  Visiting inmate ID: ")
                if bst.search(iid)[0]:
                    visitors.enqueue(name, iid)
                else:
                    print("  No such inmate")
            elif sub == "n":
                v = visitors.dequeue()
                print(f"  Now visiting: {v.visitor} -> {v.inmate_id}" if v else "  Queue empty")
            elif sub == "c":
                print("  Cancelled" if visitors.cancel(input("  Visitor name: ").strip()) else "  Not found")
            visitors.display()

        elif choice == "6":
            patrol.display()
            sub = input("  (n) next checkpoint  (a) add  (r) remove  (Enter) back: ").strip().lower()
            if sub == "n":
                print("  Guard checks:", patrol.advance())
            elif sub == "a":
                patrol.add(input("  Checkpoint: ").strip())
            elif sub == "r":
                print("  Removed" if patrol.remove(input("  Checkpoint: ").strip()) else "  Not found")
            patrol.display()

        elif choice == "7":
            while True:
                print("\n  Facility map:")
                facility.show()
                risky = escape_risk_check(facility)
                if risky:
                    print("\n  ESCAPE RISK - open path to the Main Gate from:")
                    for block, path in risky:
                        print(f"    {block}: " + " -> ".join(path))
                else:
                    print("\n  SECURE - no cell block can reach the Main Gate")
                sub = input("\n  (l) lock door  (r) incident route  (d) DFS reach  "
                            "(u) unlock all  (Enter) back: ").strip().lower()
                if sub == "l":
                    a = facility.zone(input("    From zone: ").strip())
                    b = facility.zone(input("    To zone: ").strip())
                    if a and b and b in facility.adj[a]:
                        facility.lock(a, b)
                        print(f"    Locked {a} <-> {b}")
                    else:
                        print("    No door there")
                elif sub == "r":
                    z = facility.zone(input("    Incident at: ").strip())
                    if z:
                        path = facility.bfs_path("Guard Station", z)
                        print("    Fastest guard route: " +
                              (" -> ".join(path) if path else "BLOCKED by locked doors"))
                elif sub == "d":
                    z = facility.zone(input("    Start zone: ").strip())
                    if z:
                        print("    Reachable: " + " -> ".join(facility.dfs_reachable(z)))
                elif sub == "u":
                    facility.unlock_all()
                else:
                    break

        elif choice == "8":
            names = {p.iid: p.name for p in everyone}
            print("\n  Known association groups (BFS components):")
            for g in network.groups():
                print("   ", ", ".join(f"{i} {names.get(i, '?')}" for i in g))
            a = ask_int("  Chain from inmate ID: ")
            b = ask_int("  to inmate ID: ")
            path = network.chain(a, b)
            print("  Contact chain: " + (" -> ".join(f"{i} {names.get(i, '?')}" for i in path)
                                         if path else "no known link"))
            if path:
                blocks = {bst.search(i)[0].block for i in path if bst.search(i)[0]}
                print(f"  Spread across: {', '.join(sorted(blocks))}")

        elif choice == "9":
            print(f"\n  {'Operation':24} {'Structure':22} {'Time':26} Space")
            print("  " + "-" * 82)
            for r in COMPLEXITY:
                print(f"  {r[0]:24} {r[1]:22} {r[2]:26} {r[3]}")

        elif choice == "0":
            print("System locked. Goodbye.")
            break


if __name__ == "__main__":
    main()
