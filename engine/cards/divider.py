"""Section divider: a tracked index, a fine tick rule, and the ridge briefly rising out of it.

The ridge peaks at the same x as the one in the masthead. The background is transparent,
so every colour here is a midtone that holds on GitHub's light and dark pages alike.
"""
from __future__ import annotations

import math

from ..brand import ridge_gradient, smooth
from ..kit import INK, INSET, body_fonts, esc, svg

LFS, TRACK = 14, 3                               # label size, letter-spacing
DRIFT = 18


def _bump(x, c, l, r):
    return math.exp(-((x - c) / (l if x < c else r)) ** 2)


def _draw(num: int, title: str, W: int, H: int, inset: int, peak: float) -> str:
    base = H - 20
    label = f"{num:02d} · {title.upper()}"
    x0 = inset + len(label) * (LFS * .6 + TRACK) + 18
    x1 = W - inset
    ticks = "".join(f'<path d="M{x:.0f} {base}v{-9 if i % 10 == 0 else -4}"/>'
                    for i, x in enumerate(x0 + 9 * k for k in range(int((x1 - x0) / 9) + 1)))
    xs = [x0 + (x1 - x0) * k / 38 for k in range(39)]

    def path(i, shift):
        c, k = peak * W - 7 * i + shift, 1 - i / 6
        return smooth([(x, base - (base - 8) * k * (_bump(x, c, 52 + 4 * i, 40 + 7 * i)
                                                    + .42 * _bump(x, c + 118 - 5 * i, 44, 60))) for x in xs])

    lines = "".join(
        f'<path d="{path(i, 0)}" opacity="{.9 - .11 * i:.2f}"><animate attributeName="d" '
        f'values="{path(i, 0)};{path(i, 8)};{path(i, 0)}" keyTimes="0;.5;1" dur="{DRIFT}s" calcMode="spline" '
        f'keySplines=".45 0 .55 1;.45 0 .55 1" repeatCount="indefinite"/></path>' for i in range(6))
    p = peak
    grad = ridge_gradient(W, ((0, "slate"), (p - .16, "slate"), (p - .08, "lilac"), (p - .03, "blue"), (p + .01, "frost"),
                              (p + .08, "blue"), (p + .17, "slate"), (1, "slate")))
    body = (f'<g stroke="{INK["slate"]}" stroke-width="1" opacity=".5">{ticks}</g>'
            f'<g fill="none" stroke="url(#ridge)" stroke-width="1.2">{lines}</g>'
            f'<text x="{inset}" y="{base}" fill="{INK["slate"]}" font-weight="700" '
            f'style="font-size:{LFS}px;letter-spacing:{TRACK}px">{esc(label)}</text>')
    return svg(W, H, label, body_fonts(body), grad, body)


def render(cfg, num: int, title: str) -> str:
    return _draw(num, title, 1000, 84, INSET, .765)


def render_mobile(cfg, num: int, title: str) -> str:
    return _draw(num, title, 440, 72, 24, .70)
