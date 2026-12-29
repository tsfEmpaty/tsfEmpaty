"""Shared pieces: palette, fonts embedded as subset woff2, SVG frame and the
discrete-timeline helpers every animated card is built from.

Animation model: one card = one loop of period P seconds. Every moving thing is
a SMIL <animate> with dur=P and repeatCount=indefinite, so all of them stay in
lock-step forever. The value an element has at t=0 is also written as its
plain attribute, so a viewer without animation still sees a complete frame.
"""
from __future__ import annotations

import base64
import html
import io
import math
import re
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

FONT_DIR = Path(__file__).parent / "fonts"
FS = 15                 # base font size, px
CW = FS * 0.6           # JetBrains Mono advance is exactly 0.6 em

# DavoDev · Contour (Aura × Nord). Every card draws from here; only the Logseq
# window in aura.py keeps its own palette, because there the palette is the product.
INK = dict(
    bg="#17181f",        # graphite: main ground
    deep="#10131c",      # recesses, deepest shadow
    raised="#1e1f29",    # active editor plane
    edge="#2a2c3a",      # separators, inactive tracks
    slate="#5e81ac",     # contour midtones, structure
    white="#eceff4",     # wordmark, key face, the values that matter
    soft="#d8dee9",      # secondary headings, body copy
    gray="#aab4c8",      # metadata, comments
    dim="#69728c",       # line numbers, inactive tabs
    blue="#82aaff",      # action: cursor, selection, focus
    frost="#88c0d0",     # result: output, success
    lilac="#c792ea",     # second plane: syntax, reflected light
)
INSET = 44               # left text edge shared by every card
RADIUS = 10

REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"

def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


# ── fonts ────────────────────────────────────────────────────────────────────
MONO, SANS = "JBM", "INT"          # sans is used through <text class="s">
_FACES = {
    (MONO, 400, "normal"): "jetbrains-mono-latin-400-normal.woff2",
    (MONO, 700, "normal"): "jetbrains-mono-latin-700-normal.woff2",
    (MONO, 400, "italic"): "jetbrains-mono-latin-400-italic.woff2",
    (SANS, 600, "normal"): "inter-latin-600-normal.woff2",
}
_SANS_TEXT = re.compile(r'<text class="s".*?</text>', re.S)


def _face(face, text: str) -> str:
    """One @font-face, subset to exactly the characters used."""
    family, weight, style = face
    # recalcTimestamp=False: same text → byte-identical SVG, so CI commits only real changes
    f = TTFont(FONT_DIR / _FACES[face], recalcTimestamp=False)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern"] if family == SANS else []
    sub = subset.Subsetter(opts)
    sub.populate(text=text + " ")
    sub.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:{family};font-weight:{weight};font-style:{style};"
            f"src:url(data:font/woff2;base64,{b64}) format(\"woff2\")}}")


def body_fonts(body: str) -> str:
    """CSS with the faces the finished body really uses; warns about glyphs a font lacks."""
    sans = plain("".join(_SANS_TEXT.findall(body)))
    mono = plain(_SANS_TEXT.sub("", body))
    faces = []
    if mono.strip():
        faces.append((MONO, 400, "normal"))
        if 'font-weight="700"' in body:
            faces.append((MONO, 700, "normal"))
        if 'font-style="italic"' in body:
            faces.append((MONO, 400, "italic"))
    if sans.strip():
        faces.append((SANS, 600, "normal"))
    rules = []
    for face in faces:
        text = sans if face[0] == SANS else mono
        cmap = TTFont(FONT_DIR / _FACES[face]).getBestCmap()
        if miss := {c for c in text if ord(c) not in cmap and c not in "\n\t"}:
            print(f"  ! нет в шрифте {face[0]}: {''.join(sorted(miss))}")
        rules.append(_face(face, "".join(sorted(set(text)))))
    return "".join(rules) + (
        f"text{{font-family:{MONO},ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;"
        f"font-size:{FS}px;white-space:pre}}"
        f".s{{font-family:{SANS},system-ui,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;font-weight:600}}")

# ── timeline ─────────────────────────────────────────────────────────────────
class Timeline:
    """Collects discrete animations; renders them once the period is known."""

    def __init__(self, period: float):
        self.P = period

    def disc(self, attr: str, events: list[tuple[float, object]]) -> str:
        """events: (time, value). The first event must be at t=0."""
        ev: dict[float, object] = {}
        for t, v in sorted(events, key=lambda e: e[0]):
            ev[round(max(0.0, min(t, self.P - 0.001)), 3)] = v
        items = sorted(ev.items())
        assert items and items[0][0] == 0, f"{attr}: needs a value at t=0"
        # drop events that do not change anything
        clean = [items[0]]
        for t, v in items[1:]:
            if v != clean[-1][1]:
                clean.append((t, v))
        if len(clean) == 1:
            return ""
        kt, last = [], -1.0
        for t, _ in clean:
            k = max(t / self.P, last + 0.00002)
            kt.append(k)
            last = k
        vals = ";".join(_fmt(v) for _, v in clean)
        keys = ";".join(f"{k:.5f}" for k in kt)
        return (f'<animate attributeName="{attr}" values="{vals}" keyTimes="{keys}" '
                f'dur="{self.P:.3f}s" calcMode="discrete" repeatCount="indefinite"/>')

    def glide_y(self, points: list[tuple[float, float]], depth: float) -> str:
        """Smooth vertical travel through (time, 0…1) points — a key going down and coming back."""
        pts = [p for i, p in enumerate(points) if i == 0 or p[0] > points[i - 1][0]]
        vals = ";".join(f"0 {_fmt(v * depth)}" for _, v in pts)
        keys = ";".join(f"{min(t / self.P, 1):.5f}".rstrip("0").rstrip(".") for t, _ in pts)
        return (f'<animateTransform attributeName="transform" type="translate" values="{vals}" keyTimes="{keys}" '
                f'dur="{self.P:.3f}s" repeatCount="indefinite"/>')

    def slide_x(self, points: list[tuple[float, float]]) -> str:
        """Eased horizontal travel through (time, px) points. The caller writes the t=0 transform itself."""
        vals = ";".join(f"{_fmt(float(v))} 0" for _, v in points)
        keys = ";".join(f"{min(t / self.P, 1):.5f}" for t, _ in points)
        ease = ";".join([".45 0 .2 1"] * (len(points) - 1))
        return (f'<animateTransform attributeName="transform" type="translate" values="{vals}" keyTimes="{keys}" '
                f'calcMode="spline" keySplines="{ease}" dur="{self.P:.3f}s" repeatCount="indefinite"/>')

    def vis(self, intervals: list[tuple[float, float]]) -> tuple[str, str]:
        """Visible during the given [a, b) intervals → (initial opacity, <animate>)."""
        ev: list[tuple[float, object]] = [(0.0, 0)]
        for a, b in intervals:
            ev += [(a, 1), (b, 0)]
        ev.sort(key=lambda e: e[0])
        # when an interval starts at 0 the (0,1) must win over the seed (0,0)
        init = 1 if any(a <= 0 < b for a, b in intervals) else 0
        ev = [(0.0, init)] + [e for e in ev if e[0] > 0]
        return str(init), self.disc("opacity", ev)


def _fmt(v) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def intervals(changes: list[tuple[float, object]], P: float) -> dict:
    """[(t, value)] state changes → {value: [(start, end), ...]}."""
    ch = sorted(changes, key=lambda c: c[0])
    out: dict = {}
    for k, (t, v) in enumerate(ch):
        end = ch[k + 1][0] if k + 1 < len(ch) else P + 1
        if end > t:
            out.setdefault(v, []).append((t, end))
    return out


# ── text ─────────────────────────────────────────────────────────────────────
def tok_text(x, y, tokens, extra=""):
    """One <text> of coloured tokens: (text, colour[, 'b'|'i'|'bi'])."""
    spans = []
    for tok in tokens:
        text, col = tok[0], tok[1]
        style = tok[2] if len(tok) > 2 else ""
        a = ' font-weight="700"' if "b" in style else ""
        a += ' font-style="italic"' if "i" in style else ""
        spans.append(f'<tspan fill="{col}"{a}>{esc(text)}</tspan>')
    return f'<text x="{x:.1f}" y="{y:.1f}"{extra}>{"".join(spans)}</text>'


def plain(markup: str) -> str:
    """Characters that actually end up as text (rough: strip tags)."""
    return html.unescape(re.sub(r"<[^>]+>", "", markup))


def star(cx: float, cy: float, r: float, col: str) -> str:
    """Five-point star (the font subset has no ★)."""
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + rr * math.cos(ang):.1f},{cy + rr * math.sin(ang):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{col}"/>'


def table(x: float, y: float, w: float, rows, step: float = 24) -> str:
    """Name on the left, count on the right, digits in one column. rows: (name, count, dot colour | None)."""
    out = []
    for i, (name, cnt, dot) in enumerate(rows):
        yy, tx = y + i * step, x
        if dot:
            out.append(f'<rect x="{x}" y="{yy - 9}" width="8" height="8" rx="2" fill="{dot}"/>')
            tx += 17
        out.append(f'<text x="{tx}" y="{yy}" fill="{INK["gray"] if cnt else INK["dim"]}">{esc(name)}</text>'
                   f'<text x="{x + w}" y="{yy}" fill="{INK["white"] if cnt else INK["dim"]}" text-anchor="end">{cnt}</text>')
    return "".join(out)


def svg(w: float, h: float, label: str, css: str, defs: str, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
            f'viewBox="0 0 {w:.0f} {h:.0f}" role="img" aria-label="{esc(label)}">'
            f"<title>{esc(label)}</title><style>{css}{REDUCED}</style><defs>{defs}</defs>{body}</svg>")


def still(svg_text: str) -> str:
    """The t=0 frame without any motion, for visitors who prefer reduced motion.
    CSS cannot stop SMIL, so the <animate> elements are removed."""
    out = re.sub(r"<(animate|animateTransform)\b[^>]*/>", "", svg_text)
    return out.replace("</style>", "*{animation:none!important}</style>", 1)
