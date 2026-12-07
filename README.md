# Smart Prison Security System

Data Structures (DBTE 7544) CA4 project, SIU Dubai. Adhnan Mohamed Ali.

A prison security system where every feature runs on a data structure written from scratch in Python. The main idea is that the facility is modelled as a graph: locking a door removes an edge, and BFS checks straight away whether any cell block can still reach the Main Gate.

## Data structures

| Feature | Data structure / algorithm |
| --- | --- |
| Find inmate by name / ID | Array: linear search / binary search |
| Upcoming releases | Bubble sort vs insertion sort |
| Inmate records (insert, search, update, delete) | Binary search tree |
| Visitor queue | Singly linked list |
| Transfer log with undo | Doubly linked list |
| Guard patrol | Circular linked list |
| Facility map, escape-risk check, guard routes | Graph + BFS / DFS |
| Inmate associations | Graph + BFS |

All of them are in `prison_system.py`.

## Run

```bash
pip install flask
python app.py
```

- Dashboard: http://127.0.0.1:5000
- 3D facility model: http://127.0.0.1:5000/map3d

Terminal version (no install needed):

```bash
python prison_system.py
```

## Hosted version

The site also runs as plain static files (for example on Vercel), with no server. In that case
`pybridge.js` loads [Pyodide](https://pyodide.org) (Python compiled to WebAssembly) and runs
`prison_system.py` and `api_core.py` inside the browser, so it is the same Python code either way.
The first load takes a few seconds while Python starts. Each page keeps its own state when hosted
this way; locally, the dashboard and 3D model share state through the Flask server.

## Files

- `prison_system.py`: all data structures and algorithms, plus a terminal menu
- `api_core.py`: every endpoint the pages call, in plain Python
- `app.py`: local Flask server that runs `api_core.py`
- `pybridge.js`: uses the Flask server when there is one, otherwise runs the Python in the browser
- `index.html`: control dashboard
- `map3d.html`: interactive 3D model (Three.js, included in `static/`)

All sample data is fictional.
