"""Charcoal keycaps shared by the editor deck and the Submit button.

A key is a dark skirt, a slightly lighter top plane and a lit upper edge. Pressing
moves the cap into its own shadow; the caller owns the clock, so a key can go down
on the very frame the editor reacts.
"""
from __future__ import annotations

from ..kit import INK, Timeline, esc

DEPTH = 5
DOWN, HOLD, UP = 0.07, 0.17, 0.20                # seconds: attack, bottomed out, release


def press_events(times: list[float], P: float, hold: float = HOLD) -> tuple[list, list]:
    """Key travel (0…1) and lit state for presses at `times`."""
    travel, lit = [(0.0, 0.0)], [(0.0, 0)]
    for t in sorted(times):
        travel += [(t, 0.0), (t + DOWN, 1.0), (t + DOWN + hold, 1.0), (t + DOWN + hold + UP, 0.0)]
        lit += [(t + DOWN / 2, 1), (t + DOWN + hold + UP / 2, 0)]
    return travel + [(P, 0.0)], lit


def keycap(tl: Timeline, x: float, y: float, w: float, h: float, label: str, times: list[float], *,
           fs: float = 17, action: bool = False, hold: float = HOLD) -> str:
    """One key. Action keys light up blue; the others only brighten."""
    travel, lit = press_events(times, tl.P, hold)
    move = tl.glide_y(travel, DEPTH - 1)
    o, on = tl.vis([(a, b) for (a, v), (b, _) in zip(lit, lit[1:]) if v])
    face_on, text_on = (INK["blue"], INK["bg"]) if action else ("#383b4d", INK["white"])
    text_off = INK["soft"] if action else INK["gray"]
    tx, ty = x + w / 2, y + (h - 7) / 2 + fs * .36
    top = f'x="{x + 4:.1f}" y="{y + 2:.1f}" width="{w - 8:.1f}" height="{h - 9:.1f}" rx="6"'
    legend = lambda col: (f'<text x="{tx:.1f}" y="{ty:.1f}" fill="{col}" text-anchor="middle" '
                          f'style="font-size:{fs}px">{esc(label)}</text>')
    return (f'<rect x="{x:.1f}" y="{y + DEPTH:.1f}" width="{w:.1f}" height="{h}" rx="8" fill="{INK["deep"]}"/>'
            f'<g>{move}<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="8" fill="#20222d"/>'
            f'<rect {top} fill="{INK["edge"]}"/>'
            f'<rect x="{x + 9:.1f}" y="{y + 2:.1f}" width="{w - 18:.1f}" height="1" fill="{INK["slate"]}" opacity=".55"/>'
            f'{legend(text_off)}'
            f'<g opacity="{o}">{on}<rect {top} fill="{face_on}"/>{legend(text_on)}</g></g>')


def rows(labels: list[str], width: float, fs: float, gap: float, pad: float = 26) -> list[list[tuple[str, float]]]:
    """Labels → justified rows of (label, key width), split where the rows come out most even."""
    need = [len(s) * fs * .6 + pad for s in labels]
    if sum(need) + gap * (len(need) - 1) <= width:
        cuts = [labels]
        parts = [need]
    else:
        def cost(c):
            return max(sum(need[:c]) + gap * (c - 1), sum(need[c:]) + gap * (len(need) - c - 1))
        c = min(range(1, len(labels)), key=cost)
        if cost(c) > width:
            raise SystemExit(f"клавиши не помещаются в два ряда: {labels}")
        cuts, parts = [labels[:c], labels[c:]], [need[:c], need[c:]]
    out = []
    for ls, ws in zip(cuts, parts):
        spare = (width - sum(ws) - gap * (len(ws) - 1)) / len(ws)
        out.append([(s, w + spare) for s, w in zip(ls, ws)])
    return out
