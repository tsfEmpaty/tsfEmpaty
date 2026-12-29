"""Masthead: the name, one physical D key, and the ridge that folds behind it.

The name never moves. The key taps every LOOP seconds: fast down, short hold,
springy release; the seat stays put and its edge lights up while the cap is home.
"""
from __future__ import annotations

from ..brand import KEY_BOX, TRAVEL, contours, dither_cap, key_axis, ridge_gradient, seat, wordmark
from ..kit import INK, INSET, RADIUS, body_fonts, esc, svg

LOOP, DRIFT = 10.0, 18                           # seconds: key loop, ridge loop
# where the lines are sampled: sparse behind the lettering, dense on the ridge
WIDE = [0, .035, .07, .11, .18, .3, .42, .52] + [round(.56 + .034 * i, 3) for i in range(13)] + [1.0]
NARROW = [round(.56 + .034 * i, 3) for i in range(13)] + [1.0]
# (time, share of the travel, easing towards this point): one press, then a lighter tap
PRESS = [(0, 0, ""), (3.40, 0, "0 0 1 1"), (3.54, 1, ".5 0 .9 .6"), (3.70, 1, "0 0 1 1"),
         (3.84, -.10, ".2 .5 .4 1"), (3.95, 0, ".4 0 .5 1"),
         (4.55, 0, "0 0 1 1"), (4.67, .55, ".5 0 .9 .6"), (4.72, .55, "0 0 1 1"), (4.90, 0, ".2 .5 .3 1"),
         (LOOP, 0, "0 0 1 1")]


def _spline(attr: str, vals: list, tag: str = "animate", extra: str = "") -> str:
    keys = ";".join(f"{t / LOOP:.4f}" for t, _, _ in PRESS)
    eases = ";".join(e for _, _, e in PRESS[1:])
    return (f'<{tag} attributeName="{attr}" {extra}values="{";".join(vals)}" keyTimes="{keys}" keySplines="{eases}" '
            f'calcMode="spline" dur="{LOOP}s" repeatCount="indefinite"/>')


def key(x: float, y: float, size: float, cell: float) -> tuple[str, str]:
    """(defs, body) of the pressable key; (x, y) is the centre of its box."""
    k = size / (KEY_BOX[3] - KEY_BOX[1])
    w = (KEY_BOX[2] - KEY_BOX[0]) * k
    dx, dy = key_axis(size, TRAVEL)
    move = _spline("transform", [f"{dx * a:.2f} {dy * a:.2f}" for _, a, _ in PRESS], "animateTransform",
                   'type="translate" ')
    glow = _spline("opacity", [f"{.55 + .45 * max(a, 0):.2f}" for _, a, _ in PRESS])
    dark = _spline("opacity", [f"{.75 + .25 * max(a, 0):.2f}" for _, a, _ in PRESS])
    tight = _spline("rx", [f"{w * (.56 - .05 * max(a, 0)):.1f}" for _, a, _ in PRESS])
    defs = (f'<radialGradient id="shade"><stop offset=".45" stop-color="{INK["deep"]}"/>'
            f'<stop offset="1" stop-color="{INK["deep"]}" stop-opacity="0"/></radialGradient>')
    body = (f'<g transform="translate({x - w / 2:.1f} {y - size / 2:.1f})">'
            f'<ellipse cx="{w * .56:.1f}" cy="{size * .90:.1f}" rx="{w * .56:.1f}" ry="{size * .17:.1f}" '
            f'transform="rotate(-11.6 {w * .56:.1f} {size * .9:.1f})" fill="url(#shade)" opacity=".75">{tight}{dark}</ellipse>'
            f'{seat(size, glow)}<g>{move}{dither_cap(size, cell)}</g></g>')
    return defs, body


def _frame(w: int, h: int, label: str, defs: str, field: str, front: str) -> str:
    body = (f'<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="{INK["bg"]}"/>{field}{front}</g>')
    defs = f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{RADIUS}"/></clipPath>{defs}'
    return svg(w, h, label, body_fonts(body), defs, body)


def _quiet(w: int, h: int, stops, axis: str = "") -> str:
    """Mask that keeps the lines away from the lettering."""
    s = "".join(f'<stop offset="{o}" stop-color="#fff" stop-opacity="{a}"/>' for o, a in stops)
    return (f'<linearGradient id="q"{axis}>{s}</linearGradient><mask id="quiet" maskUnits="userSpaceOnUse" x="0" y="0" '
            f'width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#q)"/></mask>')


def render(cfg) -> str:
    w, h = 1000, 280
    defs, k = key(765, h / 2 + 2, 212, 1.5)
    field = (f'<g mask="url(#quiet)">{contours(w, h, 36, WIDE, drift=.009, period=DRIFT)}</g>')
    front = (wordmark(INSET, 86, 440)
             + f'<text class="s" x="{INSET + 1}" y="{86 + 74 + 46}" fill="{INK["soft"]}" style="font-size:24.8px">'
               f'{esc(cfg["headline"])}</text>')
    mask = _quiet(w, h, ((0, .5), (.035, .12), (.09, 0), (.58, 0), (.66, .5), (.73, 1)))
    return _frame(w, h, f'DavoDev. {cfg["headline"]}', ridge_gradient(w) + mask + defs, field, k + front)


def render_mobile(cfg) -> str:
    w, h = 440, 312
    defs, k = key(320, 212, 172, 1.5)
    field = f'<g mask="url(#quiet)">{contours(w, h, 26, NARROW, drift=.012, period=DRIFT, weight=1.1)}</g>'
    stops = ((0, "lilac"), (.3, "blue"), (.6, "frost"), (.8, "blue"), (1, "lilac"))
    front = (wordmark(24, 34, 300)
             + f'<text class="s" x="25" y="114" fill="{INK["soft"]}" style="font-size:17px">{esc(cfg["headline"])}</text>')
    mask = _quiet(w, h, ((0, 0), (.42, 0), (.66, .9), (1, 1)), ' x1="0" y1="0" x2=".16" y2="1"')
    return _frame(w, h, f'DavoDev. {cfg["headline"]}', ridge_gradient(w, stops) + mask + defs, field, k + front)
