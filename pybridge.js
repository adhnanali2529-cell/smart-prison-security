// Connects the pages to the Python code.
//  - Local (python app.py): calls the Flask server, which runs api_core.py.
//  - Static hosting (Vercel): there is no server, so this loads Pyodide
//    (Python compiled to WebAssembly) and runs prison_system.py and
//    api_core.py inside the browser. Same Python code either way.
(function () {
  const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';
  let engine = null;

  function overlay(text) {
    let el = document.getElementById('py-loading');
    if (!el) {
      el = document.createElement('div');
      el.id = 'py-loading';
      el.style.cssText = 'position:fixed;inset:0;z-index:99;display:grid;place-items:center;background:#ECEAE5;' +
        'color:#5E5A54;font:500 13px "IBM Plex Mono",Menlo,monospace;letter-spacing:.04em;transition:opacity .4s';
      document.documentElement.appendChild(el);
    }
    el.textContent = text;
    return el;
  }

  async function serverAvailable() {
    try {
      const r = await fetch('/api/complexity', {cache: 'no-store'});
      if (!r.ok) return false;
      return Array.isArray(await r.json());
    } catch (e) { return false; }
  }

  function loadScript(src) {
    return new Promise((ok, fail) => {
      const s = document.createElement('script');
      s.src = src; s.onload = ok; s.onerror = () => fail(new Error('Could not load ' + src));
      document.head.appendChild(s);
    });
  }

  async function start() {
    if (await serverAvailable()) return {kind: 'server'};
    const el = overlay('Starting the Python engine in your browser…');
    await loadScript(PYODIDE + 'pyodide.js');
    const py = await loadPyodide({indexURL: PYODIDE});
    el.textContent = 'Loading prison_system.py…';
    for (const f of ['prison_system.py', 'api_core.py']) {
      const r = await fetch('/' + f, {cache: 'no-store'});
      if (!r.ok) throw new Error('Missing ' + f);
      py.FS.writeFile(f, await r.text());
    }
    py.runPython('import sys\nsys.path.insert(0, ".")\nimport api_core');
    const dispatch = py.pyimport('api_core').dispatch;
    el.style.opacity = 0; setTimeout(() => el.remove(), 450);
    return {kind: 'browser', py, dispatch};
  }

  const ready = start().catch(err => {
    overlay('Could not start: ' + err.message);
    throw err;
  });

  // Same call shape the pages already use: callApi('/api/search?q=kar') or callApi('/api/door', {a, b})
  window.callApi = async function (url, body) {
    engine = engine || await ready;
    if (engine.kind === 'server') {
      return fetch(url, body ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {})
        .then(r => r.json());
    }
    const u = new URL(url, location.origin);
    const args = Object.fromEntries(u.searchParams.entries());
    const toPy = v => engine.py.toPy(v);
    const out = engine.dispatch(body ? 'POST' : 'GET', u.pathname, toPy(args), toPy(body || {}));
    return JSON.parse(out);
  };
})();
