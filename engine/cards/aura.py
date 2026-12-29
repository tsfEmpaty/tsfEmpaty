"""Logseq Aura Dark theme: the product is the picture, a Logseq window in the theme's real colours.

Around it sits the DavoDev frame: title, three lines, a few numbers, and the theme's seven
colours as a specimen strip. Alive inside the window: the last block is typed and erased in
a loop (Logseq markup: [[ref]], #tag, `code`, **bold**) and a TODO flips to DONE.
t=0 shows the first phrase written and the TODO done.
"""
from __future__ import annotations

import random
import re

from ..kit import CW, FS, INK, INSET, RADIUS, Timeline, body_fonts, esc, intervals, svg, table, tok_text

# the theme itself — not brand colours, do not "harmonise" them
AU = dict(
    editor="#1e1f29", sidebar="#1a1b24", chrome="#17181f", hover="#23242f", active="#2a2c37",
    border="#12131a", soft="#2a2c3a", text="#e0e0e0", content="#c8cbd8", secondary="#a6accd",
    muted="#6b7a99", faint="#565c7c", icon="#555870", purple="#c792ea", purple_l="#d4aaff",
    peri="#82aaff", green="#c3e88d", gold="#ffcb6b", amber="#ffd580", teal="#7fdbca",
    cyan="#89ddff", peach="#f78c6c", rose="#f07178", punct="#697098",
)
PALETTE = [("Purple", "purple"), ("Periwinkle", "peri"), ("Mint Teal", "teal"), ("Sage Green", "green"),
           ("Warm Gold", "gold"), ("Amber", "amber"), ("Slate", "muted")]
SIDEBAR = 164
MARKUP = re.compile(r"(\[\[)(.+?)(\]\])|(#[\w-]+)|`([^`]+)`|\*\*(.+?)\*\*|([^\[#`*]+|.)")


def rich(s: str, base: str = AU["content"]) -> list[tuple]:
    """Logseq markup → tokens. Brackets stay visible (faint), backticks and ** do not."""
    out = []
    for m in MARKUP.finditer(s):
        lb, ref, rb, tag, code, bold, txt = m.groups()
        if ref:
            out += [(lb, AU["punct"]), (ref, AU["purple"]), (rb, AU["punct"])]
        elif tag:
            out.append((tag, AU["teal"]))
        elif code:
            out.append((code, AU["green"]))
        elif bold:
            out.append((bold, AU["gold"], "b"))
        else:
            out.append((txt, base))
    return out


def width(tokens) -> int:
    return sum(len(t[0]) for t in tokens)


def schedule(lens: list[int]):
    rnd = random.Random(3)
    m = len(lens)
    S = dict(w={k: [(0, lens[0] if k == 0 else 0)] for k in range(m)}, caret=[(0, lens[0])], todo=[(0, "DONE")])
    t = 3.4
    for i in range(m):
        cur, nxt = i, (i + 1) % m
        for c in range(lens[cur] - 1, -1, -1):          # backspace, held down
            t += 0.022
            S["w"][cur].append((t, c))
            S["caret"].append((t, c))
        t += 0.35
        for c in range(1, lens[nxt] + 1):
            t += 0.058 * rnd.uniform(0.6, 1.5)
            S["w"][nxt].append((t, c))
            S["caret"].append((t, c))
        t += 3.2 if nxt else 0.8
        if i == 0:
            S["todo"].append((t - 1.6, "TODO"))
        if i == m - 2 or m == 1:
            S["todo"].append((t - 1.2, "DONE"))
    return S, round(t, 2)


def _window(tl: Timeline, S, phrases, x: float, y: float, w: float, sidebar: bool) -> tuple[str, str, float]:
    """(defs, markup, height) of the Logseq window."""
    body, defs = [], []
    A = body.append
    side = SIDEBAR if sidebar else 0
    mx = x + side + (24 if sidebar else 16)      # bullets
    tx, right = mx + 18, x + w - 16              # block text
    if max(map(width, phrases)) > (right - tx) / CW:
        raise SystemExit(f"aura.typing: фраза длиннее {int((right - tx) / CW)} символов")
    y1, y2, y3 = y + 166, y + 194, y + 222
    code = y3 + 16
    typed = code + 92 + 30
    h = typed + 22 - y

    A(f'<g clip-path="url(#win)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{AU["editor"]}"/>'
      f'<rect x="{x}" y="{y}" width="{w}" height="32" fill="{AU["chrome"]}"/>'
      f'<rect x="{x}" y="{y + 31}" width="{w}" height="1" fill="{AU["border"]}"/>')
    for j, c in enumerate(("rose", "gold", "green")):
        A(f'<circle cx="{x + 18 + j * 16}" cy="{y + 16}" r="5" fill="{AU[c]}"/>')
    A(f'<text x="{x + w - 16}" y="{y + 21}" fill="{AU["muted"]}" text-anchor="end">aura-dark-theme</text>')

    if sidebar:
        A(f'<rect x="{x}" y="{y + 32}" width="{side}" height="{h - 32}" fill="{AU["sidebar"]}"/>'
          f'<rect x="{x + side - 1}" y="{y + 32}" width="1" height="{h - 32}" fill="{AU["border"]}"/>')
        for i, item in enumerate(["Journals", "Flashcards", "Graph view", "All pages"]):
            yy = y + 66 + i * 30
            A(_icon(i, x + 16, yy - 12) + f'<text x="{x + 42}" y="{yy}" fill="{AU["secondary"]}">{item}</text>')
        fy = y + 206
        A(f'<text x="{x + 16}" y="{fy}" fill="{AU["faint"]}">Favorites</text>')
        for i, item in enumerate(["Aura Dark", "custom.css", "Color system"]):
            yy = fy + 30 + i * 30
            if i == 0:
                A(f'<rect x="{x + 7}" y="{yy - 19}" width="{side - 15}" height="27" rx="5" fill="{AU["active"]}"/>')
            A(f'<text x="{x + 16}" y="{yy}" fill="{AU["faint"]}">#</text>'
              f'<text x="{x + 32}" y="{yy}" fill="{AU["purple"] if i == 0 else AU["secondary"]}">{esc(item)}</text>')

    A(f'<text class="s" x="{mx - 3}" y="{y + 70}" fill="{AU["text"]}" style="font-size:24px">Aura Dark</text>'
      f'<rect x="{mx - 6}" y="{y + 84}" width="{right - mx + 6}" height="54" rx="6" fill="{AU["hover"]}"/>')
    for i, (k, v) in enumerate((("type", "[[theme]]"), ("port-of", "[[Aura Dark]] by Vinay"))):
        A(tok_text(mx + 5, y + 106 + i * 22, [(k, AU["teal"]), (":: ", AU["punct"])] + rich(v)))

    def bullet(yy):
        return (f'<circle cx="{mx + 3}" cy="{yy - 5}" r="6" fill="{AU["active"]}"/>'
                f'<circle cx="{mx + 3}" cy="{yy - 5}" r="3" fill="{AU["secondary"]}"/>')

    A(bullet(y1) + tok_text(tx, y1, rich("Deep purple UI for #logseq")) + bullet(y2))
    rest = rich(" Nerd Font glyphs bundled")
    for state, iv in intervals(S["todo"], tl.P).items():
        o, a = tl.vis(iv)
        done = state == "DONE"
        box = (f'<rect x="{tx}" y="{y2 - 12}" width="14" height="14" rx="3" fill="{AU["purple"]}"/>'
               f'<path d="M{tx + 3.5} {y2 - 5}l2.6 2.6 4.6-5.4" fill="none" stroke="{AU["editor"]}" stroke-width="2" '
               f'stroke-linecap="round" stroke-linejoin="round"/>' if done else
               f'<rect x="{tx + .75}" y="{y2 - 11.25}" width="12.5" height="12.5" rx="3" fill="none" '
               f'stroke="{AU["muted"]}" stroke-width="1.5"/>')
        word = [("DONE" if done else "TODO", AU["muted"] if done else AU["gold"], "b")]
        line = [(t[0], AU["muted"]) for t in rest] if done else rest
        strike = (f'<rect x="{tx + 23 + 5 * CW:.0f}" y="{y2 - 5}" width="{(width(rest) - 1) * CW:.0f}" height="1.4" '
                  f'fill="{AU["muted"]}"/>' if done else "")
        A(f'<g opacity="{o}">{a}{box}{tok_text(tx + 23, y2, word + line)}{strike}</g>')
    A(bullet(y3) + tok_text(tx, y3, rich("Code as **window cards**:")))
    cw = right - tx
    A(f'<rect x="{tx}" y="{code}" width="{cw}" height="92" rx="7" fill="{AU["chrome"]}" stroke="{AU["soft"]}"/>'
      f'<rect x="{tx}" y="{code + 24}" width="{cw}" height="1" fill="{AU["soft"]}"/>')
    for j, c in enumerate(("rose", "gold", "green")):
        A(f'<circle cx="{tx + 14 + j * 13}" cy="{code + 12}" r="4" fill="{AU[c]}"/>')
    A(f'<text x="{right - 12}" y="{code + 17}" fill="{AU["muted"]}" text-anchor="end">css</text>')
    for j, ln in enumerate((
            [(".dark-theme", AU["gold"]), (" {", AU["punct"])],
            [("  --ls-link-text-color", AU["peri"]), (": ", AU["punct"]), ("#c792ea", AU["peach"]), (";", AU["punct"])],
            [("}", AU["punct"])])):
        A(tok_text(tx + 12, code + 43 + j * 20, ln))

    A(bullet(typed))
    for k, toks in enumerate(phrases):
        ev = [(t, f"{c * CW:.0f}") for t, c in S["w"][k]]
        defs.append(f'<clipPath id="ty{k}"><rect x="{tx}" y="{typed - 16}" height="22" width="{ev[0][1]}">'
                    f'{tl.disc("width", ev)}</rect></clipPath>')
        A(f'<g clip-path="url(#ty{k})">{tok_text(tx, typed, toks)}</g>')
    cx = [(t, f"{tx + c * CW + 1:.0f}") for t, c in S["caret"]]
    A(f'<rect class="blink" x="{cx[0][1]}" y="{typed - 14}" width="2" height="18" fill="{AU["purple_l"]}">'
      f'{tl.disc("x", cx)}</rect></g>')
    A(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="8" fill="none" '
      f'stroke="{AU["purple"]}" stroke-opacity=".38"/>')
    defs.append(f'<clipPath id="win"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/></clipPath>')
    return "".join(defs), "".join(body), h


def _swatches(x: float, y: float, w: float, named: bool) -> str:
    """The seven theme colours as one printed strip, like a paint card."""
    step = w / len(PALETTE)
    out = []
    for i, (name, key) in enumerate(PALETTE):
        out.append(f'<rect x="{x + i * step:.1f}" y="{y}" width="{step - 2:.1f}" height="14" fill="{AU[key]}"/>')
        if named:
            out.append(f'<text x="{x + i * step:.1f}" y="{y + 36}" fill="{INK["gray"]}">{name}</text>')
    return "".join(out)


def _setup(cfg):
    spec = cfg["aura"]
    fill = lambda s: s.replace("{stars}", str(cfg["stats"]["repos"][spec["repo"]]["stars"]))
    phrases = [rich(fill(p)) for p in spec["typing"]]
    S, P = schedule([width(p) for p in phrases])
    return spec, phrases, S, Timeline(P), [(name, fill(v), None) for name, v in spec["facts"]]


def _title(spec, x: float, y: float, fs: float) -> str:
    return (f'<text class="s" x="{x - 1}" y="{y}" fill="{INK["white"]}" style="font-size:{fs}px">{esc(spec["title"])}</text>'
            f'<text class="s" x="{x - 1}" y="{y + fs * 1.18:.0f}" fill="{INK["lilac"]}" style="font-size:{fs}px">'
            f'{esc(spec["subtitle"])}</text>')


def _card(W: float, H: float, spec, defs: str, body: str) -> str:
    body = f'<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="{INK["bg"]}"/>{body}</g>'
    css = body_fonts(body) + ".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
    return svg(W, H, f'{spec["title"]} {spec["subtitle"]}: a Logseq page in the theme, with purple links, '
                     f'a task being checked off and a block being typed.', css,
               f'<clipPath id="card"><rect width="{W}" height="{H}" rx="{RADIUS}"/></clipPath>{defs}', body)


def render(cfg) -> str:
    W, wx, wy = 1000, 336, 36
    spec, phrases, S, tl, facts = _setup(cfg)
    defs, win, wh = _window(tl, S, phrases, wx, wy, W - INSET - wx, True)
    about = "".join(f'<text class="s" x="{INSET}" y="{154 + i * 25}" fill="{INK["gray"]}" style="font-size:17px">'
                    f'{esc(s)}</text>' for i, s in enumerate(spec["about"]))
    strip = wy + wh + 28
    left = _title(spec, INSET, 70, 32) + about + table(INSET, wy + wh - 6 - (len(facts) - 1) * 24, wx - INSET - 36, facts)
    return _card(W, strip + 36 + 26, spec, defs, left + win + _swatches(INSET, strip, W - 2 * INSET + 2, True))


def render_mobile(cfg) -> str:
    W, x = 440, 24
    spec, phrases, S, tl, _ = _setup(cfg)
    defs, win, wh = _window(tl, S, phrases, x - 8, 112, W - 2 * x + 16, False)
    strip = 112 + wh + 20
    return _card(W, strip + 14 + 22, spec, defs, _title(spec, x, 50, 28) + win + _swatches(x - 8, strip, W - 2 * x + 18, False))


def _icon(i: int, x: float, y: float) -> str:
    """Tiny line icons for the sidebar: journals, flashcards, graph, pages."""
    s = f'fill="none" stroke="{AU["icon"]}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"'
    shapes = [
        f'<rect x="{x}" y="{y + 1}" width="14" height="13" rx="2"/><path d="M{x} {y + 5}h14M{x + 4} {y - 1}v3M{x + 10} {y - 1}v3"/>',
        f'<rect x="{x + 3}" y="{y}" width="11" height="13" rx="2"/><path d="M{x} {y + 3}v9a2 2 0 0 0 2 2h7"/>',
        f'<circle cx="{x + 3}" cy="{y + 11}" r="2.2"/><circle cx="{x + 12}" cy="{y + 3}" r="2.2"/>'
        f'<circle cx="{x + 12}" cy="{y + 12}" r="2.2"/><path d="M{x + 5} {y + 10}l5-5M{x + 5} {y + 11}h5"/>',
        f'<path d="M{x} {y + 2}h14M{x} {y + 7}h14M{x} {y + 12}h9"/>',
    ]
    return f'<g {s}>{shapes[i]}</g>'
