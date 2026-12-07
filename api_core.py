"""
Shared API logic for the Smart Prison Security System.

Every endpoint the dashboard and 3D model call lives here, as plain Python
with no web framework. It is used two ways:
  - app.py (Flask) calls dispatch() when you run the project locally
  - the browser runs this same file with Pyodide (Python compiled to
    WebAssembly) when the site is hosted as static files, e.g. on Vercel
All real work is done by the data structures in prison_system.py.
"""

import json

from prison_system import (
    load_data, linear_search_name, binary_search_id, bubble_sort,
    insertion_sort, escape_risk_check, Inmate, COMPLEXITY, CELL_BLOCKS, EXIT,
)

ROUTES = {}
ARGS, BODY = {}, {}          # query string and JSON body of the current call


def route(method, path):
    def register(fn):
        ROUTES[(method, path)] = fn
        return fn
    return register


def dispatch(method, path, args=None, body=None):
    """Run one API call and return its JSON text."""
    global ARGS, BODY
    ARGS, BODY = dict(args or {}), dict(body or {})
    fn = ROUTES.get((method.upper(), path))
    if fn is None:
        return json.dumps({"error": f"no route {method} {path}"})
    return json.dumps(fn())


# One shared state for the session (in memory)
bst, facility, network, visitors, patrol = load_data()


# ---------------------------------------------------------------- helpers
def inmate_json(p):
    return {"id": p.iid, "name": p.name, "block": p.block,
            "release": p.release_year, "risk": p.risk}


def all_inmates():
    return bst.inorder(bst.root, [])            # array sorted by ID


def tree_json(node):
    if node is None:
        return None
    return {"id": node.iid, "name": node.name,
            "left": tree_json(node.left), "right": tree_json(node.right)}


def linked_list(head, label):
    out, cur = [], head
    while cur:
        out.append(label(cur))
        cur = cur.next
    return out


def patrol_json():
    if patrol.current is None:
        return []
    out, cur = [], patrol.current
    while True:
        out.append(cur.name)
        cur = cur.next
        if cur is patrol.current:
            return out


def facility_json():
    edges, seen = [], set()
    for a, doors in facility.adj.items():
        for b in doors:
            key = frozenset((a, b))
            if key in seen:
                continue
            seen.add(key)
            edges.append({"a": a, "b": b, "locked": not facility.is_open(a, b)})
    risky = escape_risk_check(facility)
    counts = {}
    for p in all_inmates():
        counts[p.block] = counts.get(p.block, 0) + 1
    return {"zones": list(facility.adj.keys()), "edges": edges,
            "risk": [{"block": b, "path": path} for b, path in risky],
            "blocks": CELL_BLOCKS, "exit": EXIT, "population": counts}


# ---------------------------------------------------------------- pages
# ---------------------------------------------------------------- facility graph
@route("GET", "/api/facility")
def api_facility():
    return (facility_json())


@route("POST", "/api/door")
def api_door():
    a, b = BODY["a"], BODY["b"]
    key = frozenset((a, b))
    if key in facility.locked:
        facility.locked.discard(key)
    else:
        facility.lock(a, b)
    return (facility_json())


@route("POST", "/api/lockdown")
def api_lockdown():
    mode = BODY.get("mode")
    if mode == "full":
        facility.lock("Visitor Room", "Main Gate")
        facility.lock("Yard", "Main Gate")
    else:
        facility.unlock_all()
    return (facility_json())


@route("GET", "/api/route")
def api_route():
    to = facility.zone(ARGS.get("to", ""))
    path = facility.bfs_path("Guard Station", to) if to else None
    return ({"path": path})


@route("GET", "/api/dfs")
def api_dfs():
    start = facility.zone(ARGS.get("from", ""))
    return ({"order": facility.dfs_reachable(start) if start else []})


# ---------------------------------------------------------------- searching / sorting
@route("GET", "/api/search")
def api_search():
    q = ARGS.get("q", "").strip()
    everyone = all_inmates()
    if q.isdigit():
        found, comps = binary_search_id(everyone, int(q))
        return ({"method": "Binary search by ID", "complexity": "O(log n)",
                        "comparisons": comps, "n": len(everyone),
                        "results": [inmate_json(found)] if found else []})
    found, comps = linear_search_name(everyone, q)
    return ({"method": "Linear search by name", "complexity": "O(n)",
                    "comparisons": comps, "n": len(everyone),
                    "results": [inmate_json(p) for p in found]})


@route("GET", "/api/releases")
def api_releases():
    everyone = all_inmates()
    ranked, bc, bs = bubble_sort(everyone)
    _, ic, is_ = insertion_sort(everyone)
    return ({"ranked": [inmate_json(p) for p in ranked],
                    "bubble": {"comparisons": bc, "swaps": bs},
                    "insertion": {"comparisons": ic, "shifts": is_}})


# ---------------------------------------------------------------- BST
@route("GET", "/api/bst")
def api_bst():
    path, found = [], None
    if ARGS.get("id", "").isdigit():
        found, path = bst.search(int(ARGS["id"]))
    return ({"tree": tree_json(bst.root), "path": path,
                    "found": inmate_json(found) if found else None})


@route("POST", "/api/inmate")
def api_add_inmate():
    d = BODY
    ok = bst.insert(Inmate(int(d["id"]), d["name"], d["block"],
                           int(d["release"]), d.get("risk", "Low")))
    return ({"ok": ok, "tree": tree_json(bst.root)})


@route("POST", "/api/inmate/update")
def api_update_inmate():
    d = BODY
    p = bst.update(int(d["id"]), d.get("name") or None, d.get("block") or None,
                   int(d["release"]) if str(d.get("release", "")).isdigit() else None,
                   d.get("risk") or None)
    return ({"ok": p is not None, "inmate": inmate_json(p) if p else None,
                    "tree": tree_json(bst.root)})


@route("POST", "/api/inmate/delete")
def api_delete_inmate():
    iid = int(BODY["id"])
    removed = bst.delete(iid)
    if removed:
        network.remove(iid)
    return ({"ok": removed is not None, "tree": tree_json(bst.root)})


# ---------------------------------------------------------------- linked lists
@route("GET", "/api/transfers")
def api_transfers():
    p, _ = bst.search(int(ARGS["id"]))
    if not p:
        return ({"error": "not found"})
    return ({"inmate": inmate_json(p), "forward": p.transfers.forward(),
                    "backward": p.transfers.backward()})


@route("POST", "/api/transfers")
def api_transfer_action():
    d = BODY
    p, _ = bst.search(int(d["id"]))
    if not p:
        return ({"error": "not found"})
    if d["action"] == "move":
        p.transfers.push(d["to"])
        p.block = d["to"]
    elif d["action"] == "undo":
        back = p.transfers.undo()
        if back:
            p.block = back
    return ({"inmate": inmate_json(p), "forward": p.transfers.forward(),
                    "backward": p.transfers.backward()})


def ops_json(message=""):
    return {"visitors": linked_list(visitors.head,
                                    lambda n: {"visitor": n.visitor, "inmate": n.inmate_id}),
            "patrol": patrol_json(), "message": message}


@route("GET", "/api/ops")
def api_ops():
    return (ops_json())


@route("POST", "/api/visitors")
def api_visitors():
    d, msg = BODY, ""
    if d["action"] == "add":
        if bst.search(int(d["inmate"]))[0]:
            visitors.enqueue(d["name"], int(d["inmate"]))
            msg = f"{d['name']} checked in"
        else:
            msg = "No inmate with that ID"
    elif d["action"] == "next":
        n = visitors.dequeue()
        msg = f"Now visiting: {n.visitor} -> {n.inmate_id}" if n else "Queue empty"
    elif d["action"] == "cancel":
        msg = "Cancelled" if visitors.cancel(d["name"]) else "Not in queue"
    return (ops_json(msg))


@route("POST", "/api/patrol")
def api_patrol():
    d, msg = BODY, ""
    if d["action"] == "next":
        msg = f"Guard checked {patrol.advance()}"
    elif d["action"] == "add":
        patrol.add(d["name"])
        msg = f"Added {d['name']}"
    elif d["action"] == "remove":
        msg = "Removed" if patrol.remove(d["name"]) else "Not on route"
    return (ops_json(msg))


# ---------------------------------------------------------------- association network
@route("GET", "/api/network")
def api_network():
    names = {p.iid: p.name for p in all_inmates()}
    edges, seen = [], set()
    for a, nbrs in network.adj.items():
        for b in nbrs:
            k = frozenset((a, b))
            if k not in seen:
                seen.add(k)
                edges.append([a, b])
    chain = None
    a, b = ARGS.get("a", ""), ARGS.get("b", "")
    if a.isdigit() and b.isdigit():
        chain = network.chain(int(a), int(b))
    return ({"nodes": [{"id": i, "name": names.get(i, "?")} for i in network.adj],
                    "edges": edges, "groups": network.groups(), "chain": chain})


@route("GET", "/api/complexity")
def api_complexity():
    return ([list(r) for r in COMPLEXITY])
