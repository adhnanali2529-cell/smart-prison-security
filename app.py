"""
SMART PRISON SECURITY SYSTEM - local web server
All endpoints live in api_core.py; all logic in prison_system.py.

Run:
    pip install flask
    python app.py
Then open http://127.0.0.1:5000
"""

import os
from flask import Flask, Response, request, send_file, send_from_directory

import api_core

app = Flask(__name__, static_folder=None)
HERE = os.path.dirname(os.path.abspath(__file__))


@app.get("/")
def index():
    return send_file(os.path.join(HERE, "index.html"))


@app.get("/map3d")
def map3d():
    return send_file(os.path.join(HERE, "map3d.html"))


@app.route("/api/<path:rest>", methods=["GET", "POST"])
def api(rest):
    out = api_core.dispatch(request.method, "/api/" + rest, request.args,
                            request.get_json(silent=True))
    return Response(out, mimetype="application/json")


@app.get("/<path:name>")
def files(name):
    # serves static/, the .py files (for the in-browser Python) and pybridge.js
    return send_from_directory(HERE, name)


if __name__ == "__main__":
    print("\n  SMART PRISON SECURITY SYSTEM running at http://127.0.0.1:5000\n")
    app.run(debug=False)
