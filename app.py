"""
SMART PRISON SECURITY SYSTEM - web control room
Backend: Flask. All logic comes from prison_system.py (the data structures).
This file only turns those structures into JSON for the browser.

Run:
    pip install flask
    python app.py
Then open http://127.0.0.1:5000
"""

import os
from flask import Flask, jsonify, request, send_file

from prison_system import (
    load_data, linear_search_name, binary_search_id, bubble_sort,
    insertion_sort, escape_risk_check, Inmate, COMPLEXITY, CELL_BLOCKS, EXIT,
)

app = Flask(__name__)
HERE = os.path.dirname(os.path.abspath(__file__))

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
@app.get("/")
def index():
    return send_file(os.path.join(HERE, "index.html"))


@app.get("/map3d")
def map3d():
    return send_file(os.path.join(HERE, "map3d.html"))


# ---------------------------------------------------------------- facility graph
@app.get("/api/facility")
def api_facility():
    return jsonify(facility_json())


@app.post("/api/door")
def api_door():
    a, b = request.json["a"], request.json["b"]
    key = frozenset((a, b))
    if key in facility.locked:
        facility.locked.discard(key)
    else:
        facility.lock(a, b)
    return jsonify(facility_json())


@app.post("/api/lockdown")
def api_lockdown():
    mode = request.json.get("mode")
    if mode == "full":
        facility.lock("Visitor Room", "Main Gate")
        facility.lock("Yard", "Main Gate")
    else:
        facility.unlock_all()
    return jsonify(facility_json())


@app.get("/api/route")
def api_route():
    to = facility.zone(request.args.get("to", ""))
    path = facility.bfs_path("Guard Station", to) if to else None
    return jsonify({"path": path})


@app.get("/api/dfs")
def api_dfs():
    start = facility.zone(request.args.get("from", ""))
    return jsonify({"order": facility.dfs_reachable(start) if start else []})


# ---------------------------------------------------------------- searching / sorting
@app.get("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    everyone = all_inmates()
    if q.isdigit():
        found, comps = binary_search_id(everyone, int(q))
        return jsonify({"method": "Binary search by ID", "complexity": "O(log n)",
                        "comparisons": comps, "n": len(everyone),
                        "results": [inmate_json(found)] if found else []})
    found, comps = linear_search_name(everyone, q)
    return jsonify({"method": "Linear search by name", "complexity": "O(n)",
                    "comparisons": comps, "n": len(everyone),
                    "results": [inmate_json(p) for p in found]})


@app.get("/api/releases")
def api_releases():
    everyone = all_inmates()
    ranked, bc, bs = bubble_sort(everyone)
    _, ic, is_ = insertion_sort(everyone)
    return jsonify({"ranked": [inmate_json(p) for p in ranked],
                    "bubble": {"comparisons": bc, "swaps": bs},
                    "insertion": {"comparisons": ic, "shifts": is_}})


# ---------------------------------------------------------------- BST
@app.get("/api/bst")
def api_bst():
    path, found = [], None
    if request.args.get("id", "").isdigit():
        found, path = bst.search(int(request.args["id"]))
    return jsonify({"tree": tree_json(bst.root), "path": path,
                    "found": inmate_json(found) if found else None})


@app.post("/api/inmate")
def api_add_inmate():
    d = request.json
    ok = bst.insert(Inmate(int(d["id"]), d["name"], d["block"],
                           int(d["release"]), d.get("risk", "Low")))
    return jsonify({"ok": ok, "tree": tree_json(bst.root)})


@app.post("/api/inmate/update")
def api_update_inmate():
    d = request.json
    p = bst.update(int(d["id"]), d.get("name") or None, d.get("block") or None,
                   int(d["release"]) if str(d.get("release", "")).isdigit() else None,
                   d.get("risk") or None)
    return jsonify({"ok": p is not None, "inmate": inmate_json(p) if p else None,
                    "tree": tree_json(bst.root)})


@app.post("/api/inmate/delete")
def api_delete_inmate():
    iid = int(request.json["id"])
    removed = bst.delete(iid)
    if removed:
        network.remove(iid)
    return jsonify({"ok": removed is not None, "tree": tree_json(bst.root)})


# ---------------------------------------------------------------- linked lists
@app.get("/api/transfers")
def api_transfers():
    p, _ = bst.search(int(request.args["id"]))
    if not p:
        return jsonify({"error": "not found"})
    return jsonify({"inmate": inmate_json(p), "forward": p.transfers.forward(),
                    "backward": p.transfers.backward()})


@app.post("/api/transfers")
def api_transfer_action():
    d = request.json
    p, _ = bst.search(int(d["id"]))
    if not p:
        return jsonify({"error": "not found"})
    if d["action"] == "move":
        p.transfers.push(d["to"])
        p.block = d["to"]
    elif d["action"] == "undo":
        back = p.transfers.undo()
        if back:
            p.block = back
    return jsonify({"inmate": inmate_json(p), "forward": p.transfers.forward(),
                    "backward": p.transfers.backward()})


def ops_json(message=""):
    return {"visitors": linked_list(visitors.head,
                                    lambda n: {"visitor": n.visitor, "inmate": n.inmate_id}),
            "patrol": patrol_json(), "message": message}


@app.get("/api/ops")
def api_ops():
    return jsonify(ops_json())


@app.post("/api/visitors")
def api_visitors():
    d, msg = request.json, ""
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
    return jsonify(ops_json(msg))


@app.post("/api/patrol")
def api_patrol():
    d, msg = request.json, ""
    if d["action"] == "next":
        msg = f"Guard checked {patrol.advance()}"
    elif d["action"] == "add":
        patrol.add(d["name"])
        msg = f"Added {d['name']}"
    elif d["action"] == "remove":
        msg = "Removed" if patrol.remove(d["name"]) else "Not on route"
    return jsonify(ops_json(msg))


# ---------------------------------------------------------------- association network
@app.get("/api/network")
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
    a, b = request.args.get("a", ""), request.args.get("b", "")
    if a.isdigit() and b.isdigit():
        chain = network.chain(int(a), int(b))
    return jsonify({"nodes": [{"id": i, "name": names.get(i, "?")} for i in network.adj],
                    "edges": edges, "groups": network.groups(), "chain": chain})


@app.get("/api/complexity")
def api_complexity():
    return jsonify([list(r) for r in COMPLEXITY])


if __name__ == "__main__":
    print("\n  SMART PRISON SECURITY SYSTEM running at http://127.0.0.1:5000\n")
    app.run(debug=False)
