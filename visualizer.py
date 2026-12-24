"""Code Visualizer that runs the user's code INSIDE THEIR OWN BROWSER (Pyodide).
Nothing is run on the server, so every user can safely use it."""
import json
import streamlit as st
import streamlit.components.v1 as components

# Python that records every step (runs in the browser)
TRACER = r'''
import contextlib, io, json, reprlib, sys, types
steps, out = [], io.StringIO()
class Stop(BaseException): pass

def show(frame):
    names = []
    for k, v in frame.f_locals.items():
        if not k.startswith("__") and not isinstance(v, types.ModuleType):
            value = "function" if callable(v) else reprlib.repr(v)
            names.append([k, type(v).__name__, value, id(v)])
    return names

def trace(frame, event, arg):
    if frame.f_code.co_filename != "<student>":
        return None
    if event in ("line", "return"):
        frames, f = [], frame
        while f and f.f_code.co_filename == "<student>":
            name = "Global" if f.f_code.co_name == "<module>" else f.f_code.co_name + "()"
            frames.insert(0, [name, show(f)])
            f = f.f_back
        steps.append({"line": frame.f_lineno, "frames": frames, "out": out.getvalue()})
        if len(steps) >= 200:
            raise Stop
    return trace

error = ""
with contextlib.redirect_stdout(out):
    try:
        compiled = compile(CODE, "<student>", "exec")
        sys.settrace(trace)
        exec(compiled, {"__name__": "__main__"})
    except Stop:
        error = "Stopped after 200 steps (is there an endless loop?)"
    except BaseException as e:
        error = type(e).__name__ + ": " + str(e)
    finally:
        sys.settrace(None)
json.dumps({"steps": steps, "error": error})
'''

EXAMPLE = "a = [1, 2]\nb = a\nb.append(3)\n\ndef double(n):\n    result = n * 2\n    return result\n\nx = double(len(a))\nprint(a, x)"

PAGE = r'''
<style>
body{margin:0;font-family:system-ui,sans-serif;background:#fff;color:#171B2E;padding:14px;border-radius:14px}
textarea{width:100%;box-sizing:border-box;height:170px;font:14px monospace;padding:10px;border:1px solid #7C84A3;border-radius:10px}
button{background:#3B4CCA;color:#fff;border:0;border-radius:8px;padding:9px 16px;font-weight:600;margin:8px 4px 8px 0;cursor:pointer}
button:disabled{opacity:.5}
.row{display:flex;gap:12px;flex-wrap:wrap}.col{flex:1;min-width:260px}
.card{border:1px solid #DFE2EC;border-radius:10px;padding:10px;margin-bottom:10px;font:14px monospace;overflow:auto}
.line{white-space:pre}.now{background:#FFD43B}
.box{display:inline-block;border:2px solid #3B4CCA;border-radius:8px;padding:3px 10px;margin:4px}
#error{color:#B03A48;font-weight:600}
</style>
<textarea id="code"></textarea>
<button id="run" disabled>Loading Python...</button><button id="prev">Back</button><button id="next">Next</button><button id="play">Play</button>
<input id="slider" type="range" min="0" max="0" value="0" style="width:100%">
<div id="info"></div><div id="error"></div>
<div class="row"><div class="col"><div class="card" id="source"></div></div>
<div class="col"><div id="memory"></div><b>Output</b><div class="card line" id="output"></div></div></div>
<script src="https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js"></script>
<script>
const $ = id => document.getElementById(id);
const safe = t => String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;');
let py, steps = [], lines = [], at = 0, timer = null;
$('code').value = __EXAMPLE__;
function stop(){ clearInterval(timer); timer = null; $('play').textContent = 'Play'; }
function draw(i){
  if (!steps.length) return;
  at = Math.max(0, Math.min(i, steps.length - 1));
  const s = steps[at];
  $('slider').value = at;
  $('info').textContent = 'Step ' + (at + 1) + ' of ' + steps.length;
  $('source').innerHTML = lines.map((t, n) =>
    '<div class="line ' + (n + 1 === s.line ? 'now' : '') + '">' + (n + 1) + '  ' + safe(t) + '</div>').join('');
  $('memory').innerHTML = s.frames.map(([name, vars]) => {
    const ids = vars.map(v => v[3]);
    return '<div class="card"><b>' + safe(name) + '</b><br>' + (vars.map(([k, kind, value, id]) =>
      '<span class="box"><b>' + safe(k) + '</b> = ' + safe(value) + ' <small>(' + kind +
      (['list','dict','set'].includes(kind) && ids.filter(x => x === id).length > 1 ? ', shared object' : '') +
      ')</small></span>').join('') || 'empty') + '</div>';
  }).join('');
  $('output').textContent = s.out;
}
$('run').onclick = async () => {
  stop();
  const code = $('code').value, scope = py.toPy({CODE: code});
  const result = JSON.parse(await py.runPythonAsync(__TRACER__, {globals: scope}));
  scope.destroy();
  steps = result.steps; lines = code.split('\n');
  $('error').textContent = result.error;
  $('slider').max = Math.max(steps.length - 1, 0);
  for (const id of ['source','memory','output','info']) $(id).innerHTML = '';
  draw(0);
};
$('prev').onclick = () => { stop(); draw(at - 1); };
$('next').onclick = () => { stop(); draw(at + 1); };
$('slider').oninput = e => { stop(); draw(+e.target.value); };
$('play').onclick = () => {
  if (timer) return stop();
  if (at >= steps.length - 1) draw(0);
  $('play').textContent = 'Pause';
  timer = setInterval(() => at >= steps.length - 1 ? stop() : draw(at + 1), 800);
};
loadPyodide().then(p => { py = p; $('run').disabled = false; $('run').textContent = 'Visualize'; })
  .catch(() => { $('error').textContent = 'Could not load Python. Check your internet and refresh.'; });
</script>
'''

def page():
    st.header("Code Visualizer")
    st.caption("Your code runs in your own browser. The first load needs internet and takes a little time.")
    html = PAGE.replace("__EXAMPLE__", json.dumps(EXAMPLE)).replace("__TRACER__", json.dumps(TRACER))
    components.html(html, height=900, scrolling=True)