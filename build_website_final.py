"""
build_website_final.py - turns demo_final.py into a website (one file: index.html).

Your Python code draws the bouquet as colored text frames: first the flowers
growing and blooming (played once), then one full turn of the finished bouquet
(played in a loop). The page just plays those frames, so it needs no server.

Run:  python build_website_final.py     (keep it in the same folder as demo_final.py)
Then put the new index.html in your GitHub repository.
"""
import html
import importlib.util
import json
import math
import os
import random
import re

# settings to play with
COLS, ROWS = 96, 50        # size of the picture in characters (bigger = sharper, but a bigger file)
INTRO_SECONDS = 5.5        # the growing and blooming part (plays once)
LOOP_FRAMES = 54           # frames in one full turn of the finished bouquet
FPS = 12                   # playback speed in the browser
# The name ("for ..."), the signature line and the messages all come from demo_final.py,
# so change them there (TO_NAME, SIGNATURE, MESSAGES) and run this script again.

# load demo_final.py with its blooming intro (name, signature and messages stay as written in that file)
os.environ["BOUQUET_INTRO"] = "1"
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bouquet", os.path.join(here, "demo_final.py"))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)

TITLE = ("A bouquet for " + d.TO_NAME) if d.TO_NAME else "A bouquet, written in code"


def typographic(text):
    """Curly apostrophes and quotes for the text shown on the page."""
    text = re.sub(r"(?<=\w)'(?=\w)", "\u2019", text)
    return re.sub(r"'(.*?)'", "\u2018\\1\u2019", text)


MESSAGES = [typographic(m) for m in d.MESSAGES if m]

random.seed(3)
view_rows, scale = d.layout(COLS, ROWS, 1)
scene = d.build_scene(round(max(0.6, min(1.6, scale / 24.0)) * 4) / 4)
hearts, petals = [], []
for _ in range(80):
    d.update_particles(hearts, petals, 0.1)

TOKEN = re.compile(r"\x1b\[38;5;(\d+)m|\x1b\[0m|([^\x1b]+)")


def ansi_to_html(frame, used):
    lines = []
    for line in frame.replace("\x1b[H", "").split("\n"):
        runs, pending = [], None
        for m in TOKEN.finditer(line):
            if m.group(1):
                pending = int(m.group(1))
            elif m.group(2):
                text = m.group(2)
                if not text.strip() and runs:
                    runs[-1][1] += text
                elif runs and runs[-1][0] == pending:
                    runs[-1][1] += text
                else:
                    runs.append([pending, text])
        out = []
        for color, text in runs:
            if color is None:
                out.append(html.escape(text))
            else:
                used.add(color)
                out.append('<i class="c%d">%s</i>' % (color, html.escape(text)))
        lines.append("".join(out).rstrip())
    return "\n".join(lines)


def xterm_hex(n):
    if n < 16:
        base = ["000000", "cd3131", "0dbc79", "e5e510", "2472c8", "bc3fbc", "11a8cd", "e5e5e5",
                "666666", "f14c4c", "23d18b", "f5f543", "3b8eea", "d670d6", "29b8db", "ffffff"]
        return "#" + base[n]
    if n < 232:
        n -= 16
        lv = [0, 95, 135, 175, 215, 255]
        return "#%02x%02x%02x" % (lv[n // 36], lv[(n // 6) % 6], lv[n % 6])
    v = 8 + (n - 232) * 10
    return "#%02x%02x%02x" % (v, v, v)


used, frames = set(), []
n_intro = int(INTRO_SECONDS * FPS)
for i in range(n_intro):                           # growing and blooming
    t = i / FPS
    d.update_particles(hearts, petals, 1.0 / FPS)
    raw = d.render(scene, t, t * d.SPIN_SPEED, COLS, ROWS, view_rows, scale, hearts, petals, ([""], 0, 0), 0)
    frames.append(ansi_to_html(raw, used))
ang0 = INTRO_SECONDS * d.SPIN_SPEED
for i in range(LOOP_FRAMES):                       # the finished bouquet, one full turn
    t = INTRO_SECONDS + i / FPS
    d.update_particles(hearts, petals, 1.0 / FPS)
    raw = d.render(scene, t, ang0 + i * 2 * math.pi / LOOP_FRAMES, COLS, ROWS, view_rows, scale,
                   hearts, petals, ([""], 0, 0), 0)
    frames.append(ansi_to_html(raw, used))

css_colors = "\n".join("  .c%d{color:%s}" % (c, xterm_hex(c)) for c in sorted(used))

page = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>__TITLE__</title>
<style>
  :root {
    --bg: #140d1a; --ink: #f3d9e6; --accent: #f472b6; --btn-ink: #1b1220;
    color-scheme: dark; box-sizing: border-box;
    padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px);
  }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg: #140d1a; } }
  :root[data-theme="dark"] { --bg: #140d1a; }
  html { height: 100%; }
  body {
    margin: 0; min-height: 100%; background: var(--bg); color: var(--ink);
    font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: .9rem; padding: 1rem; box-sizing: border-box; text-align: center;
  }
  h1 { margin: 0; font-size: clamp(1.1rem, 4vw, 1.7rem); font-weight: 600; }
  p { margin: 0; opacity: .75; font-size: .9rem; }
  #msg { min-height: 1.4em; color: var(--accent); opacity: 1; font-size: 1rem; }
  #art {
    margin: 0; font-family: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
    font-size: clamp(5px, 1.65vw, 14px); line-height: 1.15; text-align: left; white-space: pre;
  }
  #art i { font-style: normal; }
  .row { display: flex; gap: .6rem; flex-wrap: wrap; justify-content: center; }
  button { border: 0; border-radius: 999px; padding: .5rem 1.2rem; font-size: 1rem;
           background: var(--accent); color: var(--btn-ink); cursor: pointer; }
  button:focus-visible { outline: 3px solid var(--ink); outline-offset: 2px; }
__COLORS__
</style>
</head>
<body>
  <pre id="art" aria-label="An animated ASCII art bouquet with two large pink stargazer lilies, lilies, white and pink tulips, pink carnations, sea lavender and baby’s breath"></pre>
  <p id="msg" aria-live="off"></p>
  <div class="row">
    <button id="pp" type="button">Pause</button>
    <button id="rev" type="button">Reverse</button>
    <button id="again" type="button">Bloom again</button>
  </div>
<script>
(function () {
  var FRAMES = __FRAMES__, INTRO = __INTRO__, MSGS = __MSGS__;
  var art = document.getElementById("art"), msg = document.getElementById("msg");
  var i = 0, dir = 1, playing = true;
  function show() { art.innerHTML = FRAMES[i]; }
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    playing = false; i = INTRO;                      // calm mode: show the finished bouquet, no motion
  }
  show();
  setInterval(function () {
    if (!playing) return;
    i += dir;
    if (i >= FRAMES.length) i = INTRO;
    if (i < INTRO && dir < 0) i = FRAMES.length - 1;
    show();
  }, __DELAY__);
  var pp = document.getElementById("pp");
  pp.addEventListener("click", function () { playing = !playing; pp.textContent = playing ? "Pause" : "Play"; });
  document.getElementById("rev").addEventListener("click", function () { dir = -dir; });
  document.getElementById("again").addEventListener("click", function () { i = 0; dir = 1; playing = true; pp.textContent = "Pause"; show(); });

  // typed messages under the picture
  var m = 0, n = 0, phase = "type", wait = 0;
  msg.textContent = "";
  setInterval(function () {
    if (wait > 0) { wait--; return; }
    var text = MSGS[m];
    if (phase === "type") {
      n++; msg.textContent = text.slice(0, n);
      if (n >= text.length) { phase = "erase"; wait = 50; }
    } else {
      n -= 2; if (n < 0) n = 0; msg.textContent = text.slice(0, n);
      if (n === 0) { phase = "type"; m = (m + 1) % MSGS.length; wait = 8; }
    }
  }, 45);
})();
</script>
</body>
</html>
"""

page = (page.replace("__TITLE__", TITLE).replace("__COLORS__", css_colors)
            .replace("__DELAY__", str(round(1000 / FPS))).replace("__INTRO__", str(n_intro))
            .replace("__MSGS__", json.dumps(MESSAGES, ensure_ascii=False))
            .replace("__FRAMES__", json.dumps(frames, ensure_ascii=False)))

out_path = os.path.join(here, "index.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(page)
print("wrote %s  (%d frames: %d bloom + %d loop, %.0f KB)" % (out_path, len(frames), n_intro, LOOP_FRAMES, len(page) / 1024))
