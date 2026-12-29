"""Cuts the Slob Boy card's artwork out of a checkout of the project. Run by hand, only when the art changes:

    uv run --with pillow python engine/art/make_slob_boy.py <path to slob-boy>

Pictures: the app's own renders from demo/orbit-kit.zip, reduced to one pixel per dot (lossless),
cropped, then enlarged so browsers do not blur them. Mascot: Slobby's outlines from
src/mascot_data.rs, filled with characters the way src/mascot.rs does it.
"""
import io
import json
import re
import sys
import zipfile
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT, OUT = Path(sys.argv[1]), Path(__file__).parent / "slob_boy"
DOT, UP = 3, 4                                   # source pixels per dot, output pixels per dot
CROP = (30, 20, 278, 168)                        # in dots
STYLES = ("dusk", "handheld", "ink")

# ── pictures ──
with zipfile.ZipFile(ROOT / "demo" / "orbit-kit.zip") as z:
    for name in STYLES:
        im = Image.open(io.BytesIO(z.read(f"looks/{name}.webp"))).convert("RGB")
        dots = im.resize((im.width // DOT, im.height // DOT), Image.NEAREST)
        assert dots.resize(im.size, Image.NEAREST).tobytes() == im.tobytes(), f"{name}: not a {DOT}px grid"
        cut = dots.crop(CROP)
        cut.resize((cut.width * UP, cut.height * UP), Image.NEAREST).save(
            OUT / f"{name}.webp", lossless=True, quality=100, method=6)
src = Image.open(ROOT / "demo" / "orbit.png").convert("RGB").crop([v * DOT for v in CROP])
src.save(OUT / "source.webp", quality=62, method=6)

# ── mascot ──
rs = (ROOT / "src" / "mascot_data.rs").read_text(encoding="utf-8")
CELL = 43.3
WIDE, HIGH = CELL / 2, CELL / 2 * 1.75
COLS, ROWS, X0, Y0 = 58, 33, 511 - 24 * WIDE, 40.0
SX, SY, SS = 3, 5, 8                             # samples per character, oversampling
RAMP, NAME = "@@@88%%&#S*", "SLOBBOY"
ints = lambda text: [int(v) / 10 for v in re.findall(r"-?\d+", text)]
pairs = lambda v: list(zip(v[::2], v[1::2]))
outline = lambda name: pairs(ints(re.search(rf"const {name}: \[i16; \d+\] = \[(.*?)\];", rs, re.S).group(1)))
PATTERN = re.findall(r'"([.B#]{14})"', rs)


def face(name):
    block = re.search(rf"const {name}: Face = Face \{{(.*?)\n\}};", rs, re.S).group(1)
    parts, rest = re.search(r"parts: \[(.*?)\n    \],(.*)", block, re.S).groups()
    glints, teeth = re.search(r"glints: \[(.*?)\],\n\s*teeth: &\[(.*?)\],\s*$", rest, re.S).groups()
    rows = lambda text: [ints(m) for m in re.findall(r"\[([^\[\]]+)\]", text)]
    return [pairs(p) for p in rows(parts)], rows(glints + "]"), [pairs(t) for t in rows(teeth + "]")]


def cover(polys):
    """Share of every sample that the polygons fill."""
    im = Image.new("L", (COLS * SX * SS, ROWS * SY * SS))
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon([((x - X0) / WIDE * SX * SS, (y - Y0) / HIGH * SY * SS) for x, y in p], fill=255)
    im = im.reduce(SS)
    px = im.load()
    return lambda c, r: [px[c * SX + i, r * SY + j] / 255 for j in range(SY) for i in range(SX)]


def glyph_shapes():
    buf = io.BytesIO()
    f = TTFont(Path(__file__).parents[1] / "fonts" / "jetbrains-mono-latin-700-normal.woff2")
    f.flavor = None
    f.save(buf)
    buf.seek(0)
    font, out = ImageFont.truetype(buf, 100), {}
    for ch in map(chr, range(33, 127)):
        if ch in "<>&\"":
            continue
        im = Image.new("L", (60, 105))
        ImageDraw.Draw(im).text((0, 84), ch, font=font, fill=255, anchor="ls")
        im = im.resize((SX, SY), Image.BOX)
        v = [p / 255 for p in im.tobytes()]
        out[ch] = [min(1, a / .55) for a in v]
    return out


GLYPHS = glyph_shapes()
body, drop = cover([outline("BODY")]), cover([outline("DROPLET")])


def frame(name, open_=1.0, spell=False):
    parts, glints, teeth = face(name)
    def near(k, p):
        xs, ys = [q[0] for q in parts[k]], [q[1] for q in parts[k]]
        mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        return mx + (p[0] - mx) * 1.08, my + (p[1] - my) * 1.08 * (open_ if k < 2 else 1)
    ink = cover([[near(k, p) for p in part] for k, part in enumerate(parts)])
    light = cover([[near(2, p) for p in t] for t in teeth])
    grid = [[(" ", ".")] * COLS for _ in range(ROWS)]
    for r in range(ROWS):
        for c in range(COLS):
            x, y = X0 + (c + .5) * WIDE, Y0 + (r + .5) * HIGH
            own = [max(a, b) for a, b in zip(body(c, r), drop(c, r))]
            cov = [o * (1 - i) + min(l, i) for o, i, l in zip(own, ink(c, r), light(c, r))]
            mean = sum(cov) / len(cov)
            if mean < .12:
                continue
            i, j = int((x - 511) // CELL), int((y - 686) // CELL)
            tone = PATTERN[j][i] if 0 <= j < len(PATTERN) and 0 <= i < 14 else "."
            if min(cov) < .9:
                ch = min(GLYPHS, key=lambda g: sum((a - b) ** 2 for a, b in zip(GLYPHS[g], cov)))
            elif spell:
                ch = NAME[(c + r * 3) % len(NAME)]
            else:
                dark = min(((x - 400) ** 2 + (y - 520) ** 2) ** .5 / 1000, 1) * 1.25
                ch = RAMP[min(int(dark * len(RAMP)), len(RAMP) - 1)]
            grid[r][c] = (ch, tone)
    at = lambda x, y: (int((y - Y0) // HIGH), int((x - X0) // WIDE))
    for k, (gx, gy, side, _) in enumerate(glints):
        if side and open_ == 1:
            r, c = at(*near(k, (gx, gy)))
            grid[r][c] = ("@", ".")
    for x, y in ((1129.5, 881.5), (1117.0, 1008.5)):
        r, c = at(x, y)
        grid[r][c] = ("#", "B")
    return grid


frames = dict(smirk=frame("SMIRK"), blink=frame("SMIRK", open_=.1), laugh=frame("LAUGH"), spell=frame("LAUGH", spell=True))
used = [(r, c) for g in frames.values() for r in range(ROWS) for c in range(COLS) if g[r][c][0] != " "]
r0, r1 = min(r for r, _ in used), max(r for r, _ in used)
c0, c1 = min(c for _, c in used), max(c for _, c in used)
art = {k: dict(chars=["".join(x[0] for x in row[c0:c1 + 1]) for row in g[r0:r1 + 1]],
               tones=["".join(x[1] for x in row[c0:c1 + 1]) for row in g[r0:r1 + 1]]) for k, g in frames.items()}
(OUT / "slobby.json").write_text(json.dumps(art, indent=1) + "\n", encoding="utf-8")
print("slobby", c1 - c0 + 1, "x", r1 - r0 + 1)
for f in sorted(OUT.iterdir()):
    print(f.name, f.stat().st_size, "bytes")
