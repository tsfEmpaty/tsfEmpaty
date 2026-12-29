"""Slob Boy: the studio window dithers one picture in three styles while Slobby watches.

The pictures are the app's own renders and Slobby is built from its outlines, both cut once by
engine/art/make_slob_boy.py. A divider sweeps over the picture: right of it the dots, left of it
the original. While it is off to the right edge the style changes, so the next sweep paints the
new one. t=0 is the before/after split in the first style.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

from ..kit import INK, INSET, RADIUS, Timeline, body_fonts, esc, intervals, svg, table, tok_text

ART = Path(__file__).resolve().parent.parent / "art" / "slob_boy"
PIC = (620, 370)                                 # picture size on the card: 248 × 148 dots, 2.5 px each
STYLES = [                                       # file, style, palette and its colours, as the app names them
    ("dusk", "Floyd-Steinberg", "Synth Dusk", ("#1a1033", "#3d1a5b", "#8c2f8c", "#e8467c", "#ff9e64", "#ffe29a")),
    ("handheld", "Bayer Matrix", "Game Handheld", ("#081820", "#346856", "#88c070", "#e0f8d0")),
    ("ink", "Atkinson", "Ink and Paper", ("#1a1a1a", "#f4efe1")),
]
TONES = {".": INK["white"], "B": INK["blue"], "#": INK["dim"]}


def schedule(n: int, split: float, width: float):
    """Divider position over time, the style on show and Slobby's face."""
    S = dict(x=[(0, split)], style=[(0, 0)], face=[(0, "smirk")])
    t = 0.0

    def hold(sec: float) -> None:
        nonlocal t
        t += sec
        S["x"].append((t, S["x"][-1][1]))

    def sweep(to: float, sec: float) -> None:
        nonlocal t
        t += sec
        S["x"].append((t, to))

    for k in list(range(1, n)) + [0]:
        S["face"] += [(t + 1.5, "blink"), (t + 1.64, "smirk")]
        hold(3.0)
        sweep(width, 1.0)
        S["style"].append((t, k))
        S["face"].append((t, "spell"))
        hold(0.4)
        sweep(0, 1.6)
        S["face"].append((t, "laugh"))
        hold(1.6)
        S["face"].append((t, "smirk"))
        sweep(split, 0.9)
    hold(0.4)                                    # runs on into the hold at t=0
    return S, round(t, 2)


def _data(name: str) -> str:
    return "data:image/webp;base64," + base64.b64encode((ART / f"{name}.webp").read_bytes()).decode()


def _slobby(tl: Timeline, S, x: float, y: float, w: float) -> tuple[str, float]:
    """The mascot, one layer per face. Returns the markup and his height."""
    art = json.loads((ART / "slobby.json").read_text(encoding="utf-8"))
    cw = w / len(art["smirk"]["chars"][0])
    fs, ch, out = cw / .6, cw * 1.75, []
    for name, iv in intervals(S["face"], tl.P).items():
        o, a = tl.vis(iv)
        rows = []
        for r, (chars, tones) in enumerate(zip(art[name]["chars"], art[name]["tones"])):
            runs: list[list[str]] = []
            for c, t in zip(chars, tones):
                if runs and (c == " " or runs[-1][1] == t):
                    runs[-1][0] += c
                else:
                    runs.append([c, t])
            if chars.strip():
                runs[-1][0] = runs[-1][0].rstrip()
                rows.append(tok_text(x, y + (r + .8) * ch, [(s, TONES[t]) for s, t in runs]))
        out.append(f'<g class="sb" opacity="{o}">{a}{"".join(rows)}</g>')
    return f"<style>.sb text{{font-size:{fs:.2f}px}}</style>" + "".join(out), len(art["smirk"]["chars"]) * ch


def _window(tl: Timeline, S, x: float, y: float, w: float, pic_h: float, shift: tuple[float, float],
            wide: bool) -> tuple[str, str, float]:
    """(defs, markup, height) of the studio: menu bar, picture with the divider, style and palette."""
    top, h = y + 32, 32 + pic_h + 48
    px, py = x + shift[0], top + shift[1]
    image = lambda name: (f'<image x="{px}" y="{py}" width="{PIC[0]}" height="{PIC[1]}" '
                          f'preserveAspectRatio="none" href="{_data(name)}"/>')
    slide, start = tl.slide_x(S["x"]), f'transform="translate({S["x"][0][1]:g} 0)"'
    defs = (f'<clipPath id="win"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/></clipPath>'
            f'<clipPath id="pic"><rect x="{x}" y="{top}" width="{w}" height="{pic_h}"/></clipPath>'
            f'<clipPath id="dots"><rect x="{x}" y="{top}" width="{w}" height="{pic_h}" {start}>{slide}</rect></clipPath>')
    out = [f'<g clip-path="url(#win)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{INK["deep"]}"/>'
           f'<text x="{x + 16}" y="{y + 21}" fill="{INK["gray"]}">File  Edit  View  Help</text>'
           f'<text x="{x + w - 16}" y="{y + 21}" fill="{INK["dim"]}" text-anchor="end">orbit.png</text>'
           f'<g clip-path="url(#pic)">{image("source")}<g clip-path="url(#dots)">']
    shown = intervals(S["style"], tl.P)
    ty, labels = top + pic_h + 30, []
    for k, (name, style, palette, colours) in enumerate(STYLES):
        o, a = tl.vis(shown[k])
        out.append(f'<g opacity="{o}">{a}{image(name)}</g>')
        sx = x + w - 16 - len(colours) * 18
        chips = "".join(f'<rect x="{sx + i * 18}" y="{ty - 14}" width="18" height="18" fill="{c}"/>'
                        for i, c in enumerate(colours))
        labels.append(f'<g opacity="{o}">{a}<text x="{x + 16}" y="{ty}" fill="{INK["white"]}" font-weight="700">{style}</text>'
                      + (f'<text x="{sx - 12}" y="{ty}" fill="{INK["gray"]}" text-anchor="end">{palette}</text>' if wide else "")
                      + f'{chips}<rect x="{sx - .5}" y="{ty - 14.5}" width="{len(colours) * 18 + 1}" height="19" '
                        f'fill="none" stroke="{INK["edge"]}"/></g>')
    mid = top + pic_h / 2
    out.append(f'</g><g {start}>{slide}<rect x="{x - 1}" y="{top}" width="2" height="{pic_h}" fill="{INK["white"]}"/>'
               f'<circle cx="{x}" cy="{mid}" r="14" fill="{INK["white"]}"/>'
               f'<path d="M{x - 4} {mid - 5}l-5 5 5 5M{x + 4} {mid - 5}l5 5-5 5" fill="none" stroke="{INK["bg"]}" '
               f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g></g>')
    out.append("".join(labels) + "</g>"
               f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="8" fill="none" stroke="{INK["edge"]}"/>')
    return defs, "".join(out), h


def _title(spec, x: float, y: float, fs: float) -> str:
    return (f'<text class="s" x="{x - 1}" y="{y}" fill="{INK["white"]}" style="font-size:{fs}px">{esc(spec["title"])}</text>'
            f'<text class="s" x="{x - 1}" y="{y + fs * 1.18:.0f}" fill="{INK["blue"]}" style="font-size:{fs}px">'
            f'{esc(spec["subtitle"])}</text>')


def _facts(cfg) -> list[tuple]:
    spec = cfg["slob_boy"]
    live = cfg["stats"]["repos"][spec["repo"]]
    return [(name, v.replace("{version}", live["version"]).replace("{stars}", str(live["stars"])), None)
            for name, v in spec["facts"]]


def _card(W: float, H: float, spec, defs: str, body: str) -> str:
    body = f'<rect width="{W}" height="{H}" rx="{RADIUS}" fill="{INK["bg"]}"/>{body}'
    label = (f'{spec["title"]}: a divider turns a picture of a ringed planet into dots, in '
             + ", ".join(style for _, style, _, _ in STYLES) + ". Slobby, the ASCII mascot, watches.")
    return svg(W, H, label, body_fonts(body), defs, body)


def render(cfg) -> str:
    W, wx, wy, spec = 1000, 336, 36, cfg["slob_boy"]
    S, P = schedule(len(STYLES), round(PIC[0] * .4), PIC[0])
    tl, facts = Timeline(P), _facts(cfg)
    defs, win, wh = _window(tl, S, wx, wy, PIC[0], PIC[1], (0, 0), True)
    lw = wx - INSET - 36
    slobby, _ = _slobby(tl, S, INSET, 132, lw)
    return _card(W, wy + wh + 36, spec, defs, _title(spec, INSET, 70, 32) + slobby
                 + table(INSET, wy + wh - 6 - (len(facts) - 1) * 24, lw, facts) + win)


def render_mobile(cfg) -> str:
    W, x, wx, spec = 440, 24, 16, cfg["slob_boy"]
    w = W - 2 * wx
    S, P = schedule(len(STYLES), round(w * .45), w)
    tl, facts = Timeline(P), _facts(cfg)
    defs, win, wh = _window(tl, S, wx, 112, w, 300, (-164, -20), False)
    y = 112 + wh + 18
    slobby, sh = _slobby(tl, S, x, y, 186)
    fx = x + 186 + 24
    return _card(W, y + sh + 18, spec, defs, _title(spec, x, 50, 28) + win + slobby
                 + table(fx, y + sh / 2 - (len(facts) - 1) * 14 + 5, W - x - fx, facts, 28))