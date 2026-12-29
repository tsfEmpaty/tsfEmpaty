"""Algorithms repo as a judge page: solved ring, difficulty bars and sources on the left,
the editor with Run / Submit and a verdict on the right.

Counts, sources and code are live repo data from stats; the submission is a demonstration.
Each showcase problem appears line by line, the Submit key goes down, Pending → Judging →
Accepted with the complexity note from that very solution. The loop starts and ends on the
first problem already accepted, so t=0 is a full frame.
"""
from __future__ import annotations

import math
import re

from ..kit import INK, INSET, RADIUS, Timeline, body_fonts, esc, intervals, star, svg, tok_text
from ..stats import CODE_LINES
from .keyboard import keycap

CFS, LH = 14, 21                                 # code font size and line height
CW = CFS * .6
SMALL = f' style="font-size:{CFS}px"'
PAD = 28                                         # panel edge to text
DIFF = dict(easy=("Easy", INK["frost"]), medium=("Medium", INK["blue"]), hard=("Hard", INK["lilac"]))
LINE = 0.16                                      # seconds between code lines

KW = {"def", "class", "return", "lambda", "yield", "import", "from", "as", "pass", "global", "nonlocal",
      "if", "elif", "else", "for", "while", "in", "not", "and", "or", "is", "break", "continue",
      "try", "except", "finally", "with", "None", "True", "False"}
BUILTIN = {"len", "range", "abs", "max", "min", "sum", "sorted", "enumerate", "zip", "list", "dict",
           "set", "int", "str", "float", "print"}
TOKEN = re.compile(r"(#.*)|('[^']*'|\"[^\"]*\")|(\b\d+\b)|([A-Za-z_]\w*)|(\s+)|(.)")


def highlight(line: str) -> list[tuple]:
    """A tiny Python highlighter in the profile editor's colours."""
    out: list[tuple] = []
    for m in TOKEN.finditer(line):
        cmt, s, num, word, ws, _ = m.groups()
        if word:
            called = line[m.end():m.end() + 1] == "("
            col = INK["lilac"] if word in KW else INK["blue"] if word in BUILTIN or called else INK["white"]
        else:
            col = INK["dim"] if cmt else INK["frost"] if s or num else INK["white"] if ws else "#8791ab"
        if out and out[-1][1] == col:
            out[-1] = (out[-1][0] + m.group(), col)
        else:
            out.append((m.group(), col))
    return out


def excerpt(code: list[str], n: int) -> list[str]:
    """At most n lines; a longer solution ends in a note instead of stopping mid-air."""
    if len(code) <= n and len(code) < CODE_LINES:
        return code
    kept = code[:n - 1]
    while kept and not kept[-1].strip():
        kept.pop()
    return kept + ["    # … the rest is in the repo"]


def schedule(code_lens: list[int]):
    """Problems are shown in order 0 (accepted at t=0), 1, …, n-1, 0 again — seamless loop."""
    n = len(code_lens)
    S = dict(prob=[(0, 0)], res=[(0, "accepted")], press=[], bar=[(0, 0)], start={}, line=[(0, code_lens[0] - 1)])
    t = 4.0
    for k in list(range(1, n)) + [0]:
        S["prob"].append((t, k))
        S["res"].append((t, "idle"))
        S["line"].append((t, 0))
        t += 0.4
        S["start"][k] = t
        S["line"] += [(t + i * LINE, i) for i in range(code_lens[k])]
        t += code_lens[k] * LINE + 0.8
        S["press"].append(t)
        t += 0.25
        S["res"].append((t, "pending"))
        t += 0.6
        S["res"].append((t, "judging"))
        S["bar"] += [(t + step * 0.12, step / 10) for step in range(1, 11)]
        t += 1.35
        S["res"].append((t, "accepted"))
        S["bar"].append((t, 0))
        t += 4.6 if k else 1.0                   # the last hold is short: it continues into t=0's hold
    return S, round(t, 2)


def _overlap(a, b):
    return [(max(x0, y0), min(x1, y1)) for x0, x1 in a for y0, y1 in b if max(x0, y0) < min(x1, y1)]


def _counts(st: dict, spec: dict) -> tuple[list[tuple[str, str, int]], list[tuple[str, int]]]:
    """(difficulty rows, source rows). Problems outside a difficulty folder are counted as unrated."""
    diffs = [(name, col, st["by_diff"][d]) for d, (name, col) in DIFF.items()]
    if (rest := st["total"] - sum(st["by_diff"].values())) > 0:
        diffs.append(("Unrated", INK["slate"], rest))
    return diffs, [(label, st["by_source"].get(src, 0)) for src, label in spec["sources"].items()]


def _panel(x: float, y: float, w: float, h: float) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{INK["raised"]}"/>'


def _header(spec, meta, x: float, right: float, y: float, fs: float, facts: list[str]) -> str:
    """Repo mark and name on the left, stars and facts on the right. y is the baseline."""
    owner, name = spec["repo"].split("/")
    text = " · ".join([str(meta["stars"])] + facts)
    return (f'<rect x="{x}" y="{y - 20}" width="26" height="26" rx="6" fill="{INK["blue"]}"/>'
            f'<path d="M{x + 10} {y - 12}l-5 5 5 5M{x + 16} {y - 12}l5 5-5 5" fill="none" stroke="{INK["bg"]}" '
            f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<text class="s" x="{x + 38}" y="{y}" style="font-size:{fs}px"><tspan fill="{INK["gray"]}">{esc(owner)}</tspan>'
            f'<tspan fill="{INK["dim"]}"> / </tspan><tspan fill="{INK["white"]}">{esc(name)}</tspan></text>'
            f'<text x="{right}" y="{y}" fill="{INK["gray"]}" text-anchor="end"{SMALL}>{esc(text)}</text>'
            + star(right - len(text) * CW - 13, y - 5, 6.5, INK["lilac"]))


def _ring(cx: float, cy: float, r: float, total: int, diffs, fs: float) -> str:
    circ, acc = 2 * math.pi * r, 0.0
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{INK["edge"]}" stroke-width="6"/>']
    for _, col, cnt in diffs:
        seg = circ * cnt / max(total, 1)
        if cnt:
            out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="6" '
                       f'stroke-dasharray="{max(seg - 4, 1):.1f} {circ:.1f}" stroke-dashoffset="{-acc:.1f}" '
                       f'transform="rotate(-90 {cx} {cy})"/>')
        acc += seg
    out.append(f'<text class="s" x="{cx}" y="{cy + fs * .22:.1f}" fill="{INK["white"]}" text-anchor="middle" '
               f'style="font-size:{fs}px">{total}</text>'
               f'<text x="{cx}" y="{cy + fs * .22 + 19:.1f}" fill="{INK["gray"]}" text-anchor="middle"{SMALL}>solved</text>')
    return "".join(out)


def _solved(x: float, y: float, w: float, total: int, diffs, sources, r: float, step: float) -> tuple[str, float]:
    """Ring, difficulty bars and source chips inside x…x+w. Returns the markup and its bottom edge."""
    out = [f'<text x="{x}" y="{y + 34}" fill="{INK["gray"]}">Solved problems</text>']
    A = out.append
    top, bx = y + 72, x + 2 * r + 34
    bw, most = x + w - bx, max(c for _, _, c in diffs) or 1
    A(_ring(x + r + 3, top + (len(diffs) - 1) * step / 2, r, total, diffs, 38))
    for i, (name, col, cnt) in enumerate(diffs):
        yy = top + i * step
        A(f'<text x="{bx}" y="{yy}" fill="{col}">{name}</text>'
          f'<text x="{bx + bw}" y="{yy}" fill="{INK["white"]}" font-weight="700" text-anchor="end">{cnt}</text>'
          f'<rect x="{bx}" y="{yy + 9}" width="{bw}" height="4" rx="2" fill="{INK["edge"]}"/>')
        if cnt:
            A(f'<rect x="{bx}" y="{yy + 9}" width="{bw * cnt / most:.1f}" height="4" rx="2" fill="{col}"/>')
    sy = top + (len(diffs) - 1) * step + 36
    A(f'<rect x="{x}" y="{sy}" width="{w}" height="1" fill="{INK["edge"]}"/>'
      f'<text x="{x}" y="{sy + 29}" fill="{INK["gray"]}">Sources</text>')
    cx, cy = x, sy + 43
    for label, cnt in sources:
        val = str(cnt) if cnt else "soon"
        cw = (len(label) + 1 + len(val)) * CW + 20
        if cx > x and cx + cw > x + w:
            cx, cy = x, cy + 34
        A(f'<rect x="{cx:.1f}" y="{cy}" width="{cw:.1f}" height="26" rx="6" fill="{INK["edge"]}"/>'
          + tok_text(cx + 10, cy + 18, [(label + " ", INK["white"] if cnt else INK["gray"]),
                                        (val, INK["blue"] if cnt else INK["dim"], "b" if cnt else "")], SMALL))
        cx += cw + 8
    return "".join(out), cy + 26


def _editor(tl: Timeline, S, probs, x: float, y: float, w: float, h: float, n: int, wide: bool) -> str:
    """Code tab with Run / Submit, the numbered problem, its code and the result strip."""
    P, out = tl.P, []
    A = out.append
    right = x + w - (PAD if wide else 16)
    code_x = x + (40 if wide else 36)
    tx, gutter = code_x if wide else x + 16, code_x - 12
    head, code_y, ry = 56, y + 104, y + h - 60
    A(_panel(x, y, w, h))
    A(f'<path d="M{x} {y + head}v{8 - head}a8 8 0 0 1 8-8h{w - 16}a8 8 0 0 1 8 8v{head - 8}z" '
      f'fill="{INK["edge"]}" opacity=".5"/><rect x="{x}" y="{y + head}" width="{w}" height="1" fill="{INK["edge"]}"/>')
    A(tok_text(tx, y + 34, [("</>", INK["frost"], "b"), (" Code", INK["white"], "b"), ("  Python3", INK["dim"])]))
    sub, run = (96, 72) if wide else (84, 58)
    A(keycap(tl, right - sub, y + 7, sub, 40, "Submit", S["press"], fs=15, action=True, hold=.22))
    A(keycap(tl, right - sub - 8 - run, y + 7, run, 40, "Run", [], fs=15))

    shown = intervals(S["prob"], P)
    line_y = [(t, f"{code_y + i * LH}") for t, i in S["line"]]
    A(f'<rect x="{x}" y="{line_y[0][1]}" width="{w}" height="{LH}" fill="{INK["edge"]}" opacity=".6">'
      f'{tl.disc("y", line_y)}</rect>')
    for i in range(n):
        A(f'<text x="{gutter}" y="{code_y + i * LH + 15}" fill="{INK["dim"]}" text-anchor="end"{SMALL}>{i + 1}</text>')
    for k, p in enumerate(probs):
        name, col = DIFF[p["difficulty"]]
        title = f'{k + 1}. {p["name"]}'
        px = tx + len(title) * 9.6 + 14
        o, a = tl.vis(shown[k])
        A(f'<g opacity="{o}">{a}<text x="{tx}" y="{y + 88}" fill="{INK["white"]}" font-weight="700" '
          f'style="font-size:16px">{esc(title)}</text>'
          f'<rect x="{px:.1f}" y="{y + 71}" width="{len(name) * CW + 18:.1f}" height="24" rx="6" fill="{col}" fill-opacity=".16"/>'
          f'<text x="{px + 9:.1f}" y="{y + 88}" fill="{col}"{SMALL}>{name}</text></g>')
        for i, line in enumerate(p["lines"]):
            if line.strip():
                ivs = [(a_ if a_ == 0 else S["start"][k] + i * LINE, b_) for a_, b_ in shown[k]]
                o, a = tl.vis(ivs)
                A(f'<g opacity="{o}">{a}{tok_text(code_x, code_y + i * LH + 15, highlight(line), SMALL)}</g>')

    res, ty = intervals(S["res"], P), ry + 36
    A(f'<rect x="{x}" y="{ry}" width="{w}" height="1" fill="{INK["edge"]}"/>')
    for state, word, col in (("idle", "Writing solution…", INK["dim"]), ("pending", "Pending…", INK["gray"])):
        o, a = tl.vis(res[state])
        A(f'<text x="{tx}" y="{ty}" fill="{col}" opacity="{o}" style="font-size:17px">{word}{a}</text>')
    o, a = tl.vis(res["judging"])
    bw = 200 if wide else 160
    bar = tl.disc("width", [(t, f"{bw * v:.0f}") for t, v in S["bar"]])
    A(f'<g opacity="{o}">{a}<text x="{tx}" y="{ty}" fill="{INK["blue"]}" style="font-size:17px">Judging</text>'
      f'<rect x="{tx + 92}" y="{ty - 8}" width="{bw}" height="5" rx="2.5" fill="{INK["edge"]}"/>'
      f'<rect x="{tx + 92}" y="{ty - 8}" width="0" height="5" rx="2.5" fill="{INK["blue"]}">{bar}</rect></g>')
    o, a = tl.vis(res["accepted"])
    A(f'<text x="{tx}" y="{ty}" fill="{INK["frost"]}" font-weight="700" opacity="{o}" '
      f'style="font-size:{20 if wide else 17}px">Accepted{a}</text>')
    gap = 10
    bx = tx + (124 if wide else 98)
    cell = (right - bx - gap) / 2
    for k, p in enumerate(probs):                # each note belongs to its own problem
        o, a = tl.vis(_overlap(res["accepted"], shown[k]))
        notes = [s.strip().rsplit(" ", 1)[0] for s in p["complexity"].split("|")] if "|" in p["complexity"] else []
        cells = "".join(
            f'<rect x="{cx:.1f}" y="{ry + 13}" width="{cell:.1f}" height="34" rx="6" fill="{INK["edge"]}"/>'
            f'<text x="{cx + 12:.1f}" y="{ty - 1}" fill="{INK["gray"]}"{SMALL}>{lab}</text>'
            f'<text x="{cx + cell - 12:.1f}" y="{ty - 1}" fill="{INK["white"]}" font-weight="700" text-anchor="end">{esc(val)}</text>'
            for j, (lab, val) in enumerate(zip(("Time", "Space"), notes)) for cx in [bx + j * (cell + gap)])
        A(f'<g opacity="{o}">{a}{cells}</g>')
    return "".join(out)


def _card(W: float, H: float, label: str, body: str) -> str:
    body = f'<rect width="{W}" height="{H}" rx="{RADIUS}" fill="{INK["bg"]}"/>{body}'
    return svg(W, H, label, body_fonts(body), "", body)


def _setup(cfg, n_vis: int, cols: int):
    st, spec = cfg["stats"]["algorithms"], cfg["algorithms"]
    order = {path: i for i, path in enumerate(spec["showcase"])}      # config order wins over the cache
    probs = [dict(p, lines=excerpt(p["code"], n_vis))
             for p in sorted(st["showcase"], key=lambda p: order.get(p["path"], len(order)))]
    probs = [p for p in probs if max(map(len, p["lines"])) <= cols]
    if not probs:
        raise SystemExit(f"algorithms.showcase: нет решений, которые помещаются в {cols} колонок")
    S, P = schedule([len(p["lines"]) for p in probs])
    diffs, sources = _counts(st, spec)
    label = (f'{spec["repo"]}: {st["total"]} problems solved ('
             + ", ".join(f"{c} {n.lower()}" for n, _, c in diffs) + "). Animated walkthrough of "
             + ", ".join(p["name"] for p in probs) + ".")
    return st, spec, cfg["stats"]["repos"][spec["repo"]], probs, S, Timeline(P), diffs, sources, label


def render(cfg) -> str:
    W, x, py, n = 1000, INSET - PAD, 70, 10      # x: panel edge, so that panel text lands on INSET
    rx, right = 358, W - (INSET - PAD)
    st, spec, meta, probs, S, tl, diffs, sources, label = _setup(cfg, n, int((right - rx - 40 - 8) // CW))
    h = 104 + n * LH + 14 + 60
    solved, bottom = _solved(INSET, py, rx - 12 - PAD - INSET, st["total"], diffs, sources, 46, 40)
    h = max(h, bottom + 24 - py)
    facts = [v for v in (meta["language"], meta["license"]) if v and v != "NOASSERTION"]
    head = (_header(spec, meta, INSET, W - INSET, 44, 21, facts)
            + f'<text x="{rx + 40}" y="44" fill="{INK["dim"]}"{SMALL}>{esc(spec["tagline"])}</text>')
    return _card(W, py + h + x, label, head + _panel(x, py, rx - 12 - x, h) + solved
                 + _editor(tl, S, probs, rx, py, right - rx, h, n, True))


def render_mobile(cfg) -> str:
    W, x, py, n = 440, 8, 88, 7
    inset, w = x + 16, W - 2 * x
    st, spec, meta, probs, S, tl, diffs, sources, label = _setup(cfg, n, int((w - 36 - 8) // CW))
    solved, bottom = _solved(inset, py, w - 32, st["total"], diffs, sources, 48, 36)
    ey, h = bottom + 18 + 10, 104 + n * LH + 12 + 60
    head = (_header(spec, meta, inset, W - inset, 40, 21, [])
            + f'<text x="{inset}" y="70" fill="{INK["dim"]}"{SMALL}>{esc(spec["tagline"])}</text>')
    return _card(W, ey + h + x, label, head + _panel(x, py, w, bottom + 18 - py) + solved
                 + _editor(tl, S, probs, x, ey, w, h, n, False))
