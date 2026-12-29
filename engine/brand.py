"""The DavoDev identity as vector parts: wordmark, contour field, the D key.

Everything is computed, nothing is traced: the key is a small rounded box whose
planes are shaded into a pixel grid with ordered dithering (hero) or into a
character grid (terminal). One geometry, two finishes.
"""
from __future__ import annotations

import math

from .kit import INK

# ── wordmark ─────────────────────────────────────────────────────────────────
# Original outlines, 608 × 102. The period keeps its own colour.
_D = "M0 0H39C72 0 90 19 90 50S72 100 39 100H0ZM23 20V80H38C57 80 66 70 66 50S57 20 38 20Z"
_V = "M0 25H24L41 77L57 25H80L53 100H28Z"
_LETTERS = (
    (0, _D),
    (94, "M3 49C5 32 17 23 39 23C61 23 73 32 73 52V100H52V91C47 98 39 102 27 102C11 102 1 93 1 79C1 63 12 57 "
         "30 55L45 53C50 52 51 51 51 47C51 42 47 39 39 39C31 39 26 42 25 49ZM51 65C48 66 44 67 38 68C29 69 23 71 "
         "23 77C23 83 27 85 34 85C44 85 51 79 51 70Z"),
    (168, _V),
    (245, "M40 23C64 23 80 39 80 62.5S64 102 40 102S0 86 0 62.5S16 23 40 23ZM40 41C29 41 23 49 23 62.5S29 84 40 "
          "84S57 76 57 62.5S51 41 40 41Z"),
    (333, _D),
    (427, "M78 69H23C24 80 30 85 41 85C49 85 54 82 56 77H77C73 92 61 102 40 102C15 102 0 86 0 62C0 39 16 23 40 "
          "23C65 23 79 40 78 69ZM23 55H56C55 45 49 40 40 40C31 40 25 45 23 55Z"),
    (506, _V),
)
WORDMARK_W, WORDMARK_H = 608, 102


def wordmark(x: float, y: float, width: float) -> str:
    letters = "".join(f'<path transform="translate({dx})" d="{d}"/>' if dx else f'<path d="{d}"/>'
                      for dx, d in _LETTERS)
    return (f'<g transform="translate({x} {y}) scale({width / WORDMARK_W:.4f})">'
            f'<g fill="{INK["white"]}" fill-rule="evenodd">{letters}</g>'
            f'<circle cx="596" cy="89" r="12" fill="{INK["blue"]}"/></g>')


# ── contour field ────────────────────────────────────────────────────────────
def _bump(x: float, c: float, left: float, right: float) -> float:
    d = (x - c) / (left if x < c else right)
    return math.exp(-d * d)


def ridge(v: float, x: float, drift: float = 0.0) -> float:
    """Height of line v (0 = back, 1 = front) at x (0…1 across the scene), in scene heights.
    Neighbours share the profile; crest, amplitude and phase slide with v, which folds the sheet:
    the crest walks left as lines come forward, so the left flank bunches and the right one opens."""
    base = -0.16 + 2.05 * v
    crest = 0.835 - 0.115 * v + drift * _bump(x, 0.77, 0.2, 0.12)
    up = (0.10 + 1.42 * v ** 1.1) * _bump(x, crest, 0.080, 0.060 + 0.030 * v)
    shoulder = (0.10 + 0.86 * v) * _bump(x, 0.955 - 0.03 * v, 0.060, 0.10)
    echo = (0.10 + 0.95 * v) * _bump(x, -0.03 + 0.06 * v, 0.1, 0.12)
    swell = 0.045 * math.sin(6.5 * x + 4.6 * v)
    return base - up - shoulder - echo + swell


def smooth(pts: list[tuple[float, float]]) -> str:
    """Catmull-Rom through the points as relative smooth cubics (tangents mirror, so `s` is enough)."""
    P = [(round(x), round(y, 1)) for x, y in pts]
    n = len(P)

    def tan(i):
        a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        return (b[0] - a[0]) / 6, (b[1] - a[1]) / 6

    def num(v):
        s = f"{v:.1f}".rstrip("0").rstrip(".")
        s = "0" if s in ("-0", "") else s
        return s.replace("0.", ".", 1) if s.startswith(("0.", "-0.")) else s

    out = [f"M{P[0][0]} {num(P[0][1])}"]
    for i in range(1, n):
        (x0, y0), (x1, y1) = P[i - 1], P[i]
        t1, t0 = tan(i), tan(i - 1)
        head = f"c{num(t0[0])} {num(t0[1])} " if i == 1 else "s" if i == 2 else " "
        out.append(head + f"{x1 - x0 - t1[0]:.0f} {num(y1 - y0 - t1[1])} {x1 - x0} {num(y1 - y0)}")
    return "".join(out).replace(" -", "-")


def contours(w: float, h: float, n: int, xs: list[float], *, drift: float = 0.0, period: float = 0.0,
             weight: float = 1.0, opacity: float = 1.0) -> str:
    """n open paths sampled at xs (scene fractions; the first and last map to the card's edges).
    With a period the crest drifts there and back; the ends stay put."""
    x0, x1 = xs[0], xs[-1]

    def path(v, dr):
        return smooth([((x - x0) / (x1 - x0) * w, ridge(v, x, dr) * h) for x in xs])

    out = []
    for i in range(n):
        v = i / (n - 1)
        depth = math.sin(math.pi * (0.10 + 0.80 * v)) ** 1.5     # back and front lines recede
        heavy = i % 7 == 3
        a = opacity * (0.16 + 0.42 * depth) * (1.5 if heavy else 1)
        sw = weight * (1.35 if heavy else 0.9)
        d = path(v, 0.0)
        anim = ""
        if period:
            anim = (f'<animate attributeName="d" values="{d};{path(v, drift)};{d}" dur="{period}s" '
                    f'calcMode="spline" keyTimes="0;.5;1" keySplines=".45 0 .55 1;.45 0 .55 1" repeatCount="indefinite"/>')
        out.append(f'<path d="{d}" stroke-width="{sw:.2f}" opacity="{min(a, 1):.2f}">{anim}</path>')
    return f'<g fill="none" stroke="url(#ridge)">{"".join(out)}</g>'

def ridge_gradient(w: float, stops=((0, "lilac"), (.14, "lilac"), (.60, "lilac"), (.70, "blue"), (.79, "frost"),
                                    (.88, "blue"), (1, "lilac"))) -> str:
    """Colour travels along the linework: lilac → blue → frost and back."""
    return (f'<linearGradient id="ridge" gradientUnits="userSpaceOnUse" x1="0" x2="{w}" y1="0" y2="0">'
            + "".join(f'<stop offset="{o}" stop-color="{INK[c]}"/>' for o, c in stops) + "</linearGradient>")


# ── the D key: geometry ──────────────────────────────────────────────────────
# Key space is a 1000-unit drawing; (p, q) are its axes turned by TILT, so the top
# edge rises to the right. FACE is the top plane, SKIRT the wider bottom outline.
TILT = 11.6
_COS, _SIN = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
FACE, FACE_R = (170, 290, 816, 921), 78
SKIRT, SKIRT_R = (65, 392, 888, 1168), 84
KEY_BOX = (140, 118, 1112, 1262)                 # screen box of cap + raised seat
LEGEND = "M0 0H39C72 0 90 19 90 50S72 100 39 100H0ZM26 22V78H38C55 78 63 69 63 50S55 22 38 22Z"
_LEGEND_AT = "translate(287 389) scale(4.62 4.5)"
SEAT_DROP = 92                                   # how far the seat sits below the raised cap
TRAVEL = 66                                      # how far the cap moves when pressed


def _local(x: float, y: float) -> tuple[float, float]:
    return x * _COS - y * _SIN, x * _SIN + y * _COS


def _rr(p, q, box, r) -> float:
    """Signed distance to a rounded rectangle (negative inside)."""
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    dx = abs(p - cx) - (box[2] - box[0]) / 2 + r
    dy = abs(q - cy) - (box[3] - box[1]) / 2 + r
    return math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - r


_SLICES = [(s / 30, tuple(a + (b - a) * s / 30 for a, b in zip(FACE, SKIRT)), FACE_R + (SKIRT_R - FACE_R) * s / 30)
           for s in range(1, 31)]


def surface(x: float, y: float):
    """What a ray through (x, y) hits: None, or (plane, s, u, edge).
    s runs 0 → 1 from the face down the wall, u along the wall, edge = distance to the face rim."""
    p, q = _local(x, y)
    d = _rr(p, q, FACE, FACE_R)
    if d <= 0:
        near = min(((p - FACE[0], "left"), (FACE[2] - p, "right"), (q - FACE[1], "top"), (FACE[3] - q, "low")))
        return "face", 0.0, 0.0, -d, near[1]
    for s, box, r in _SLICES:
        if _rr(p, q, box, r) <= 0:
            side = min((p - box[0], "left"), (box[2] - p, "right"), (box[3] - q, "low"), (q - box[1], "top"))[1]
            u = ((q - box[1]) / (box[3] - box[1]) if side in ("left", "right")
                 else (p - box[0]) / (box[2] - box[0]))
            return side, s, min(max(u, 0), 1), d, side
    return None


_BAYER = [[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38],
          [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
          [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]


def _mix(a: str, b: str, t: float) -> str:
    pa, pb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


_PLUM, _NAVY, _TEAL = "#33235c", "#22327a", "#28577a"     # wall pigments, sampled from the Dither artwork
_RAMP = {                                        # wall ground: five flat tones, dithered into each other
    "low": [_mix(_PLUM, _NAVY, t) for t in (0, .5, 1)] + [_mix(_NAVY, _TEAL, t) for t in (.5, 1)],
    "left": [_mix(_TEAL, _NAVY, t) for t in (0, .5, 1)] + [_mix(_NAVY, _PLUM, t) for t in (.5, 1)],
    "right": [_mix(_NAVY, INK["blue"], t) for t in (.30, .22, .14, .07, 0)],
}
_RAMP["top"] = _RAMP["left"][:1] * 5
_PALE = {c: _mix(INK[c], INK["white"], .28) for c in ("blue", "frost", "lilac")}


def _paint(col: str, px: list[list[str | None]]) -> str:
    """All pixels of one colour as a single path, in whichever of two notations is shorter:
    filled boxes (equal runs merged downwards) or one-pixel strokes (scattered marks)."""
    boxes, dashes, open_ = [], [], {}
    sx = sy = 0
    for j, row in enumerate(px):
        i, now = 0, {}
        while i < len(row):
            if row[i] != col:
                i += 1
                continue
            e = i + 1
            while e < len(row) and row[e] == col:
                e += 1
            dashes.append(f"m{i - sx} {j - sy}h{e - i}")
            sx, sy = e, j
            box = open_.get((i, e))
            if box:
                box[3] += 1
            else:
                box = [i, j, e - i, 1]
                boxes.append(box)
            now[(i, e)] = box
            i = e
        open_ = now
    d, sx, sy = [], 0, 0
    for x, y, w, h in boxes:
        d.append(f"m{x - sx} {y - sy}h{w}v{h}h-{w}z")
        sx, sy = x, y
    filled, stroked = ("".join(p).replace(" -", "-") for p in (d, dashes))
    if len(filled) <= len(stroked) + 40:
        return f'<path fill="{col}" d="{filled}"/>'
    return f'<path stroke="{col}" transform="translate(0 .5)" d="{stroked}"/>'


def dither_cap(size: float, cell: float) -> str:
    """The raised cap, lit from the upper left, as pixels of `cell` units. Origin = KEY_BOX corner."""
    k = size / (KEY_BOX[3] - KEY_BOX[1])         # key space → scene
    c = cell / k                                 # one pixel in key space
    nx, ny = int((KEY_BOX[2] - KEY_BOX[0]) / c) + 1, int((KEY_BOX[3] - KEY_BOX[1]) / c) + 1
    hit = [[surface(KEY_BOX[0] + (i + .5) * c, KEY_BOX[1] + (j + .5) * c) for i in range(nx)] for j in range(ny)]
    px: list[list[str | None]] = [[None] * nx for _ in range(ny)]

    for j in range(ny):
        for i in range(nx):
            h = hit[j][i]
            if not h:
                continue
            plane, s, u, edge, side = h
            b = (_BAYER[j % 8][i % 8] + .5) / 64
            if plane == "face":
                px[j][i] = INK["white"]
                reach = 74 if side == "right" else 52
                if b < .42 * max(0, 1 - edge / reach) ** 1.5:
                    px[j][i] = INK["lilac"] if side == "right" else INK["blue"]
            else:
                ramp = _RAMP[plane]
                px[j][i] = ramp[min(4, int(u * 4 + b))]
                spill = {"left": 26, "low": 20, "right": 52, "top": 16}[plane]
                if b < .7 * max(0, 1 - edge / spill):
                    px[j][i] = INK["lilac"] if plane == "right" else _PALE["frost"]

    # marks: a lattice that follows each plane, stamped as plus signs or single squares
    pitch = 4 * c
    seen = set()
    for a in range(int(1300 / pitch)):
        for bq in range(int(1300 / pitch)):
            p, q = bq * pitch + (a % 2) * pitch / 2, 300 + a * pitch * .92
            if q > 900:                          # lower wall: rows bend into the contour lines
                w = (p - 65) / 823
                q += 34 * math.sin(6.6 * w + .9) * (.35 + .65 * w)
            x, y = p * _COS + q * _SIN, -p * _SIN + q * _COS
            i, j = int((x - KEY_BOX[0]) / c), int((y - KEY_BOX[1]) / c)
            if not (0 < i < nx - 1 and 0 < j < ny - 1) or not hit[j][i] or hit[j][i][0] == "face" or (i, j) in seen:
                continue
            seen.add((i, j))
            plane, s, u, edge, _ = hit[j][i]
            if plane == "low":
                row = a % 3
                col = _PALE["lilac"] if u < .16 else _PALE["blue"] if u < .7 else _PALE["frost"]
                plus = row == 0 or u < .14
                if row == 2 and u > .2:
                    col = _mix(col, _NAVY, .45)
            elif plane == "left":
                col = _PALE["lilac"] if u > .86 else INK["frost"] if u > .5 else _PALE["frost"]
                plus = s < .55 or u > .8
            else:
                col = _PALE["lilac"] if s < .5 else INK["blue"]
                plus = s < .5
            for di, dj in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)) if plus else ((0, 0),):
                n = hit[j + dj][i + di]
                if n and n[0] != "face":
                    px[j + dj][i + di] = col

    pixels = "".join(_paint(col, px) for col in dict.fromkeys(c for row in px for c in row if c))
    return (f'<g transform="scale({cell})" shape-rendering="crispEdges">{pixels}</g>'
            f'<g transform="{_place(k)}"><path transform="{_LEGEND_AT}" '
            f'fill="{INK["bg"]}" fill-rule="evenodd" d="{LEGEND}"/></g>')


def _place(k: float) -> str:
    """Transform for shapes given in (p, q): turn, move the box corner to 0, scale."""
    return f"scale({k:.4f}) translate({-KEY_BOX[0]} {-KEY_BOX[1]}) rotate({-TILT})"


def key_axis(size: float, amount: float) -> tuple[float, float]:
    """A move of `amount` key units along the key's own axis, in scene units."""
    k = size / (KEY_BOX[3] - KEY_BOX[1])
    return amount * _SIN * k, amount * _COS * k


def seat(size: float, rim: str = "") -> str:
    """The fixed plate under the cap. `rim` is markup placed inside its lit edge (an <animate>)."""
    k = size / (KEY_BOX[3] - KEY_BOX[1])
    x0, y0, x1, y1 = SKIRT[0] + 22, SKIRT[1] + SEAT_DROP, SKIRT[2] - 4, SKIRT[3] + SEAT_DROP
    body = f'x="{x0}" width="{x1 - x0}" height="{y1 - y0}" rx="{SKIRT_R}"'
    return (f'<g transform="{_place(k)}">'
            f'<rect {body} y="{y0}" fill="{INK["slate"]}" opacity=".75">{rim}</rect>'
            f'<rect {body} y="{y0 - 11}" fill="{_mix(INK["deep"], INK["blue"], .20)}"/></g>')


# ── the D key: ASCII finish ──────────────────────────────────────────────────
SHADES = " .:+*#%@"
ASCII_BOX = (140, 118, 1100, 1180)               # the cap alone, without its seat


def ascii_key(cols: int, rows: int) -> list[list[tuple[str, str]]]:
    """The same key as rows of (characters, colour) runs; the glyph is the shade."""
    x0, y0, x1, y1 = ASCII_BOX
    out = []
    for j in range(rows):
        line: list[tuple[str, str]] = []
        for i in range(cols):
            x, y = x0 + (i + .5) * (x1 - x0) / cols, y0 + (j + .5) * (y1 - y0) / rows
            ch, col = " ", INK["bg"]
            if h := surface(x, y):
                plane, s, u, edge, _ = h
                if plane == "face":
                    ch, col = "@" if edge < 30 else "#", INK["white"]
                elif plane == "left":
                    ch, col = SHADES[6 - int(s * 3)], INK["frost"]
                elif plane == "low":
                    ch, col = SHADES[5 - int(s * 3.4)], INK["blue"]
                else:
                    ch, col = SHADES[6 - int(s * 3)], INK["lilac"]
            if line and line[-1][1] == col:
                line[-1] = (line[-1][0] + ch, col)
            else:
                line.append((ch, col))
        out.append(line)
    return out


def ascii_planes(x: float, y: float, w: float, h: float) -> tuple[str, str]:
    """(flat planes to print under the glyphs, solid D to print over them) for the same box."""
    x0, y0, x1, y1 = ASCII_BOX
    place = f"translate({x} {y}) scale({w / (x1 - x0):.4f} {h / (y1 - y0):.4f}) translate({-x0} {-y0}) rotate({-TILT})"
    rect = lambda b, r, fill, a: (f'<rect x="{b[0]}" y="{b[1]}" width="{b[2] - b[0]}" height="{b[3] - b[1]}" rx="{r}" '
                                  f'fill="{fill}" opacity="{a}"/>')
    planes = rect(SKIRT, SKIRT_R, INK["deep"], 1) + rect(FACE, FACE_R, INK["slate"], .8)
    return (f'<g transform="{place}">{planes}</g>',
            f'<g transform="{place}"><path transform="{_LEGEND_AT}" fill="{INK["bg"]}" fill-rule="evenodd" '
            f'd="{LEGEND}"/></g>')
