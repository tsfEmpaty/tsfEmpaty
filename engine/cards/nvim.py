"""The working scene: Neovim edits profile.py, the terminal reruns it, the keys below go down in time.

Loop (one segment per `now` phrase):
  the cursor travels to the `now` line (j-presses, /search or NG — alternating),
  ci" wipes the old phrase, INSERT types the next one, Esc, :w, :!python %,
  and the terminal reprints the profile with the new `now` row marked.
After the last phrase the file is back in its first state, so the loop is seamless.
Keys and editor share one timeline inside one SVG; two images could drift apart.
"""
from __future__ import annotations

import random

from ..brand import ascii_key, ascii_planes
from ..kit import CW, FS, INK, INSET, RADIUS, Timeline, body_fonts, esc, intervals, svg, tok_text
from .keyboard import keycap, rows as key_rows

LH = 22
LABEL_COLS = 9
PRINT = 0.045                                    # seconds per printed terminal row
COMMAND_KEYS = [('ci"', "change"), ("esc", "esc"), (":w", "write"), ("run", "run")]

KW, STR, ID, TYPE, PUN, FUN, CMT = (
    INK["lilac"], INK["frost"], INK["white"], INK["gray"], "#8791ab", INK["blue"], INK["gray"])
MODE = {"NORMAL": INK["blue"], "INSERT": INK["frost"], "COMMAND": INK["lilac"]}


# ── the python file ─────────────────────────────────────────────────────────
def _quoted(v: str) -> list[tuple]:
    return [(f'"{v}"', STR)]


def build_code(cfg, cols: int) -> tuple[list[list[tuple]], int, int]:
    """Lines of (text, colour[, 'i']) tokens, index of the `now` line, column of its phrase."""
    L: list[list[tuple]] = [
        [("# profile.py · this file edits itself", CMT, "i")],
        [("from", KW), (" dataclasses ", ID), ("import", KW), (" dataclass", ID)],
        [], [],
        [("@dataclass", KW), ("(", PUN), ("frozen", ID), ("=", PUN), ("True", KW), (")", PUN)],
        [("class", KW), (" Engineer", ID), (":", PUN)],
    ]

    def field(name, typ, value):
        return [("    ", ID), (name, ID), (": ", PUN), (typ, TYPE), (" = ", PUN)] + value

    for name, key in (("name", "name"), ("grade", "grade"), ("exp", "experience"), ("role", "role")):
        L.append(field(name, "str", _quoted(cfg[key])))
    L.append(field("stack", "tuple", [("(", PUN)]))
    line, width = [("        ", ID)], 8
    for it in (i for g in cfg["stack"] for i in g["items"]):
        piece = len(it) + 4                      # "it", + space
        if width + piece > cols and width > 8:
            L.append(line)
            line, width = [("        ", ID)], 8
        line += [(f'"{it}"', STR), (", ", PUN)]
        width += piece
    L += [line, [("    ", ID), (")", PUN)], field("focus", "str", _quoted(cfg["focus"]))]
    now_idx = len(L)
    L.append(field("now", "str", [('"', STR)]))  # phrase + closing quote are animated
    L += [[], [],
          [("if", KW), (" __name__ ", ID), ("==", PUN), (' "__main__"', STR), (":", PUN)],
          [("    Engineer", ID), ("().", PUN), ("neofetch", FUN), ("()", PUN)]]
    return L, now_idx, len('    now: str = "')


def wrap(words: list[str], width: int, sep: str = " · ") -> list[str]:
    lines, cur = [], ""
    for w in words:
        cand = w if not cur else cur + sep + w
        if len(cand) > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    return lines + [cur] if cur else lines


# ── schedule ────────────────────────────────────────────────────────────────
def schedule(quotes: list[str], now_idx: int, qcol: int, n_rows: int, now_row: int):
    """Walk the loop once and record every state change as (time, value) lists."""
    rnd = random.Random(7)
    N = len(quotes)
    S = dict(mode=[(0, "NORMAL")], cmd=[(0, "")], showcmd=[(0, "")], mod=[(0, False)],
             cur=[(0, (0, 0, "block"))], quote={q: [] for q in quotes}, close=[(0, qcol + len(quotes[0]))],
             runs=[], qwin={q: [] for q in quotes}, fresh=[], quiet=[],
             keys={k: [] for _, k in COMMAND_KEYS})
    S["quote"][quotes[0]].append((0, len(quotes[0])))
    shown_q, shown_from = quotes[0], 0.0
    t = 0.0
    navs = ["j", "search", "G"]
    for i in range(N):
        old, new = quotes[i], quotes[(i + 1) % N]
        t += 0.4
        S["quiet"].append(t)                     # a moment when an information key may go down
        t += 0.6
        nav = navs[i % 3]
        if nav == "j":
            for ln in range(1, now_idx + 1):
                t += 0.07
                S["cur"].append((t, (ln, 0, "block")))
        elif nav == "search":
            S["mode"].append((t, "COMMAND"))
            for k, s in enumerate(["/", "/n", "/no", "/now"]):
                S["cmd"].append((t + k * 0.13, s))
            t += 4 * 0.13 + 0.2
            S["mode"].append((t, "NORMAL"))
            S["cur"].append((t, (now_idx, max(qcol - 12, 0), "block")))
        else:
            num = str(now_idx + 1)
            keys = [num[:k] for k in range(1, len(num) + 1)]
            for k, s in enumerate(keys):
                S["showcmd"].append((t + k * 0.13, s))
            t += len(keys) * 0.13 + 0.1
            S["showcmd"].append((t, ""))
            S["cur"].append((t, (now_idx, max(qcol - 12, 0), "block")))
        t += 0.45
        for k, s in enumerate(["c", "ci", 'ci"']):
            S["showcmd"].append((t + k * 0.12, s))
        t += 0.4
        S["keys"]["change"].append(t - 0.06)
        S["showcmd"].append((t, ""))
        S["quote"][old].append((t, 0))
        S["close"].append((t, qcol))
        S["mode"].append((t, "INSERT"))
        S["cmd"].append((t, "-- INSERT --"))
        S["cur"].append((t, (now_idx, qcol, "bar")))
        S["mod"].append((t, True))
        t += 0.4
        for k in range(1, len(new) + 1):
            t += (0.11 if new[k - 1] == " " else 0.055) * rnd.uniform(0.6, 1.5)
            S["quote"][new].append((t, k))
            S["close"].append((t, qcol + k))
            S["cur"].append((t, (now_idx, qcol + k, "bar")))
        t += 0.45
        S["keys"]["esc"].append(t - 0.06)
        S["mode"].append((t, "NORMAL"))
        S["cmd"].append((t, ""))
        S["cur"].append((t, (now_idx, qcol + len(new) - 1, "block")))
        t += 0.6
        S["mode"].append((t, "COMMAND"))
        S["cmd"] += [(t, ":"), (t + 0.15, ":w")]
        t += 0.45
        S["keys"]["write"].append(t - 0.06)
        S["mode"].append((t, "NORMAL"))
        S["cmd"].append((t, '"profile.py" written'))
        S["mod"].append((t, False))
        t += 0.7
        S["mode"].append((t, "COMMAND"))
        cmdline = ":!python %"
        for k in range(1, len(cmdline) + 1):
            S["cmd"].append((t, cmdline[:k]))
            t += 0.06
        t += 0.25
        S["keys"]["run"].append(t - 0.06)
        S["mode"].append((t, "NORMAL"))
        S["runs"].append(t)
        # the `now` rows of the terminal swap at the moment their slot is reprinted
        S["qwin"][shown_q].append((shown_from, t))
        shown_q, shown_from = new, t + 0.3 + now_row * PRINT
        S["fresh"].append((shown_from, shown_from + 1.9))
        t += 0.3 + n_rows * PRINT + 3.0
        S["quiet"].append(t - 1.0)
        S["showcmd"] += [(t, "g"), (t + 0.12, "gg")]
        t += 0.24
        S["showcmd"].append((t, ""))
        S["cmd"].append((t, ""))
        S["cur"].append((t, (0, 0, "block")))
        t += 0.3
    P = round(t, 2)
    S["qwin"][shown_q].append((shown_from, P + 1))
    return S, P


# ── drawing ─────────────────────────────────────────────────────────────────
class Scene:
    """Editor, status line and terminal, placed by the caller. Desktop and phone differ only in where."""

    def __init__(self, cfg, W: int, code, now_idx: int, qcol: int, n_rows: int, now_row: int):
        self.quotes, self.code, self.now_idx, self.qcol, self.W = cfg["now"], code, now_idx, qcol, W
        self.S, self.P = schedule(self.quotes, now_idx, qcol, n_rows, now_row)
        self.tl = Timeline(self.P)
        self.body: list[str] = []
        self.defs: list[str] = []

    def add(self, s: str) -> None:
        self.body.append(s)

    def states(self, key: str, draw) -> None:
        """Every value of a state, visible while it holds."""
        for s, iv in intervals(self.S[key], self.P).items():
            if s != "":
                o, a = self.tl.vis(iv)
                self.add(f'<g opacity="{o}">{a}{draw(s)}</g>')

    def tabs(self, x: float, h: float, inactive: str = "", note: str = "") -> None:
        W, tl, mod = self.W, self.tl, intervals(self.S["mod"], self.P).get(True, [])
        self.add(f'<rect width="{W}" height="{h}" fill="{INK["bg"]}"/>'
                 f'<rect y="{h - 1}" width="{W}" height="1" fill="{INK["edge"]}"/>'
                 f'<rect x="{x}" y="{h - 2}" width="{10 * CW}" height="2" fill="{INK["blue"]}"/>'
                 f'<text x="{x}" y="{h / 2 + 5}" fill="{INK["white"]}">profile.py</text>')
        o, a = tl.vis(mod)
        self.add(f'<circle cx="{x + 10 * CW + 12}" cy="{h / 2}" r="3.5" fill="{INK["blue"]}" opacity="{o}">{a}</circle>')
        if inactive:
            self.add(f'<text x="{x + 13.5 * CW}" y="{h / 2 + 5}" fill="{INK["dim"]}">{inactive}</text>')
        if note:
            self.add(f'<text x="{W - x}" y="{h / 2 + 5}" fill="{INK["dim"]}" text-anchor="end">{note}</text>')

    def editor(self, y: float, w: float, gutter: float, code_x: float, n: int) -> None:
        S, tl, P = self.S, self.tl, self.P
        longest = max(self.quotes, key=len)
        if code_x + (self.qcol + len(longest) + 1) * CW > w:
            raise SystemExit(f"now-фраза слишком длинная для редактора (ширина {w:.0f}): {longest!r}")
        base = lambda i: y + i * LH + 16
        cur = S["cur"]
        self.add(f'<rect y="{y}" width="{w}" height="{LH}" fill="{INK["edge"]}" opacity=".7">'
                 f'{tl.disc("y", [(t, f"{y + c[0] * LH:.0f}") for t, c in cur])}</rect>')
        self.add(f'<rect x="{code_x}" y="{y + 2}" width="{CW:.0f}" height="{LH - 4}" fill="{INK["blue"]}" opacity=".7">'
                 f'{tl.disc("x", [(t, f"{code_x + c[1] * CW:.0f}") for t, c in cur])}'
                 f'{tl.disc("y", [(t, f"{y + c[0] * LH + 2:.0f}") for t, c in cur])}'
                 f'{tl.disc("width", [(t, f"{CW:.0f}" if c[2] == "block" else "2") for t, c in cur])}</rect>')
        for i in range(n):
            self.add(f'<text x="{gutter}" y="{base(i)}" fill="{INK["dim"]}" text-anchor="end">{i + 1}</text>')
        for ln, iv in intervals([(t, c[0]) for t, c in cur], P).items():
            o, a = tl.vis(iv)
            self.add(f'<text x="{gutter}" y="{base(ln)}" fill="{INK["white"]}" text-anchor="end" opacity="{o}">{ln + 1}{a}</text>')
        for i, toks in enumerate(self.code):
            if toks:
                self.add(tok_text(code_x, base(i), toks))
        qx, ny = code_x + self.qcol * CW, base(self.now_idx)
        for k, q in enumerate(self.quotes):
            w0 = f"{len(q) * CW:.0f}" if k == 0 else "0"
            ev = [(0, w0)] + [(t, f"{c * CW:.0f}") for t, c in S["quote"][q] if t > 0]
            self.defs.append(f'<clipPath id="q{k}"><rect x="{qx:.0f}" y="{y + self.now_idx * LH}" height="{LH}" '
                             f'width="{w0}">{tl.disc("width", ev)}</rect></clipPath>')
            self.add(f'<text x="{qx:.0f}" y="{ny}" fill="{STR}" clip-path="url(#q{k})">{esc(q)}</text>')
        cx = [(t, f"{code_x + c * CW:.0f}") for t, c in S["close"]]
        self.add(f'<text x="{cx[0][1]}" y="{ny}" fill="{STR}">"{tl.disc("x", cx)}</text>')

    def status(self, y: float, x: float, note: str = "") -> None:
        """Mode, file and position; the command area sits on the line below."""
        S, W = self.S, self.W
        self.add(f'<rect y="{y}" width="{W}" height="60" fill="{INK["bg"]}"/>'
                 f'<rect y="{y}" width="{W}" height="1" fill="{INK["edge"]}"/>')
        fills = [(t, MODE[m]) for t, m in S["mode"]]
        self.add(f'<rect x="{x}" y="{y + 7}" width="78" height="20" rx="4" fill="{MODE["NORMAL"]}">'
                 f'{self.tl.disc("fill", fills)}</rect>')
        self.states("mode", lambda m: f'<text x="{x + 39}" y="{y + 21.5}" fill="{INK["bg"]}" font-weight="700" '
                                      f'text-anchor="middle" style="font-size:13px">{m}</text>')
        self.add(f'<text x="{x + 94}" y="{y + 22}" fill="{INK["gray"]}">profile.py</text>')
        o, a = self.tl.vis(intervals(S["mod"], self.P).get(True, []))
        self.add(f'<text x="{x + 94 + 11 * CW}" y="{y + 22}" fill="{INK["blue"]}" opacity="{o}">[+]{a}</text>')
        if note:
            self.add(f'<text x="{W - x - 7 * CW}" y="{y + 22}" fill="{INK["dim"]}" text-anchor="end">{note}</text>')
        pos = intervals([(t, f"{c[0] + 1}:{c[1] + 1}") for t, c in S["cur"]], self.P)
        for s, iv in pos.items():
            o, a = self.tl.vis(iv)
            self.add(f'<text x="{W - x}" y="{y + 22}" fill="{INK["gray"]}" text-anchor="end" opacity="{o}">{s}{a}</text>')
        self.states("cmd", lambda s: f'<text x="{x}" y="{y + 49}" fill="{INK["soft"]}">{esc(s)}</text>')
        self.states("showcmd", lambda s: f'<text x="{W - x}" y="{y + 49}" fill="{INK["blue"]}" '
                                         f'text-anchor="end">{esc(s)}</text>')

    def printed(self, k: float, markup: str) -> None:
        """Terminal row k: gone from each run until its turn to print."""
        iv, start = [], 0.0
        for r in self.S["runs"]:
            iv.append((start, r))
            start = r + 0.3 + k * PRINT
        o, a = self.tl.vis(iv + [(start, self.P + 1)])
        self.add(f'<g opacity="{o}">{a}{markup}</g>')

    def logo(self, x: float, y: float, cols: int, n: int, fs: float, lh: float, row0: float) -> None:
        """The D key in its ASCII finish, printed row by row like the rest of the output."""
        plate, legend = ascii_planes(x, y, cols * fs * .6, n * lh)
        self.printed(row0, plate)
        for j, line in enumerate(ascii_key(cols, n)):
            spans = "".join(f'<tspan fill="{c}">{esc(s)}</tspan>' for s, c in line)
            self.printed(row0 + j * lh / LH, f'<text x="{x}" y="{y + (j + .82) * lh:.1f}" font-weight="700" '
                                             f'style="font-size:{fs}px">{spans}</text>')
        self.printed(row0, legend)

    def now(self, x: float, y: float, w: float, cols: int, label: int) -> None:
        """The row this whole scene is about; it stays marked for a moment after a run."""
        n = max(len(wrap(q.split(), cols, " ")) for q in self.quotes)
        o, a = self.tl.vis(self.S["fresh"])
        self.add(f'<g opacity="{o}">{a}<rect x="{x - 10}" y="{y - 17}" width="{w}" height="{n * LH + 2}" rx="4" '
                 f'fill="{INK["frost"]}" opacity=".13"/><rect x="{x - 10}" y="{y - 17}" width="2" height="{n * LH + 2}" '
                 f'fill="{INK["frost"]}"/></g>')
        for q in self.quotes:
            o, a = self.tl.vis(self.S["qwin"][q])
            text = "".join(f'<text x="{x + label * CW}" y="{y + j * LH}" fill="{INK["frost"]}">{esc(s)}</text>'
                           for j, s in enumerate(wrap(q.split(), cols, " ")))
            self.add(f'<g opacity="{o}">{a}<text x="{x}" y="{y}" fill="{INK["blue"]}">now</text>{text}</g>')

    def finish(self, H: float, label: str) -> str:
        frame = f'<clipPath id="win"><rect width="{self.W}" height="{H}" rx="{RADIUS}"/></clipPath>'
        body = (f'<g clip-path="url(#win)"><rect width="{self.W}" height="{H}" fill="{INK["raised"]}"/>'
                f'{"".join(self.body)}</g>')
        css = body_fonts(body) + ".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
        return svg(self.W, H, label, css, frame + "".join(self.defs), body)


def _prompt(x: float, y: float, cmd: str = "") -> str:
    return tok_text(x, y, [("~/profile ", INK["blue"]), ("$ ", INK["lilac"]), (cmd, INK["white"])])


def _label(cfg) -> str:
    return (f'{cfg["name"]}, {cfg["role"]}. Neovim edits the now field of profile.py, runs it, '
            f'and the terminal prints the updated profile.')


def render(cfg) -> str:
    W, split, top, pad = 1000, 560, 40, 14
    code_x, tx = 62, split + 24
    cols = int((W - tx - 14) // CW) - LABEL_COLS
    code, now_idx, qcol = build_code(cfg, int((split - code_x - 8) // CW))
    # terminal rows: 0 prompt, 2–9 logo and name, 11… facts, then `now`, a gap and the next prompt
    facts = [(g["label"], g["items"], " · ") for g in cfg["stack"]] + [("focus", cfg["focus"].split(), " ")]
    lines = [(lab if k == 0 else "", chunk) for lab, items, sep in facts
             for k, chunk in enumerate(wrap(items, cols, sep))]
    now_row = 11 + len(lines)
    n_now = max(len(wrap(q.split(), cols, " ")) for q in cfg["now"])
    last = now_row + n_now + 1
    n = max(len(code), last + 1)
    sc = Scene(cfg, W, code, now_idx, qcol, last + 1, now_row)
    y0 = top + pad
    base = lambda i: y0 + i * LH + 16
    st_y = y0 + n * LH + pad

    sc.add(f'<rect x="{split}" y="{top}" width="{W - split}" height="{st_y - top}" fill="{INK["bg"]}"/>')
    sc.tabs(INSET, top, "profile.toml", "NVIM v0.11")
    sc.editor(y0, split, INSET, code_x, len(code))

    sc.add(_prompt(tx, base(0), "python profile.py"))
    sc.logo(tx, y0 + 2 * LH - 6, 34, 21, 7.9, 8.4, 2)
    sc.printed(5, f'<text x="{tx + 184}" y="{base(5)}" fill="{INK["white"]}" font-weight="700" '
                  f'style="font-size:20px">{esc(cfg["name"])}</text>')
    sc.printed(6, f'<text x="{tx + 184}" y="{base(6) + 4}" fill="{INK["gray"]}">{esc(cfg["role"])}</text>')
    for k, (lab, chunk) in enumerate(lines):
        sc.printed(11 + k, tok_text(tx, base(11 + k), [(lab.ljust(LABEL_COLS), INK["blue"]), (chunk, INK["soft"])]))
    sc.now(tx, base(now_row), W - tx - 4, cols, LABEL_COLS)
    sc.printed(last, _prompt(tx, base(last)) + f'<rect class="blink" x="{tx + 12 * CW}" y="{base(last) - 13}" '
                                               f'width="{CW:.0f}" height="17" fill="{INK["gray"]}"/>')
    sc.status(st_y, INSET, "utf-8 · python")

    # ── the keyboard: information keys on the left, the keys Neovim is receiving on the right ──
    deck, kh, gap, cmd_w = st_y + 60, 46, 8, 100
    labels = [b["value"] for b in cfg["badges"]]
    left_w = W - 2 * INSET - 2 * cmd_w - gap - 28
    grid = key_rows(labels, left_w, 17, gap)
    row_y = [deck + 24 + r * (kh + 14) for r in range(2)]
    H = row_y[1] + kh + 30
    sc.add(f'<rect y="{deck}" width="{W}" height="{H - deck}" fill="{INK["bg"]}"/>'
           f'<rect y="{deck}" width="{W}" height="1" fill="{INK["edge"]}"/>')
    slots, idx = sc.S["quiet"], 0
    for r, row in enumerate(grid):
        x = INSET
        for lab, w in row:
            sc.add(keycap(sc.tl, x, row_y[r], w, kh, lab, [slots[idx * len(slots) // len(labels)]]))
            x, idx = x + w + gap, idx + 1
    for i, (lab, key) in enumerate(COMMAND_KEYS):
        sc.add(keycap(sc.tl, W - INSET - 2 * cmd_w - gap + (i % 2) * (cmd_w + gap), row_y[i // 2], cmd_w, kh, lab,
                      sc.S["keys"][key], action=True))
    return sc.finish(H, _label(cfg))


def render_mobile(cfg) -> str:
    """A shorter file and the same story: edit, save, run, read the result."""
    W, top, x = 440, 38, 24
    code = [[("# profile.py", CMT, "i")],
            [("name", ID), (" = ", PUN)] + _quoted(cfg["name"]),
            [("role", ID), (" = ", PUN)] + _quoted(cfg["role"]),
            [("focus", ID), (" = ", PUN)] + _quoted(cfg["focus"]),
            [("now", ID), (" = ", PUN), ('"', STR)]]
    cols = int((W - 2 * x) // CW) - 5
    n = len(code)
    sc = Scene(cfg, W, code, n - 1, 7, 11, 8)
    y0 = top + 12
    st_y = y0 + n * LH + 12
    ty = st_y + 60 + 14
    base = lambda i: ty + i * LH + 16
    kh, gap = 46, 8
    ky = base(8) + 4 + max(len(wrap(q.split(), cols, " ")) for q in cfg["now"]) * LH + 6
    H = ky + kh + 26
    sc.tabs(x, top)
    sc.editor(y0, W, x, x + 14, n)
    sc.status(st_y, x)
    sc.add(f'<rect y="{st_y + 60}" width="{W}" height="{H - st_y - 60}" fill="{INK["bg"]}"/>'
           f'<rect y="{st_y + 60}" width="{W}" height="1" fill="{INK["edge"]}"/>')
    sc.add(_prompt(x, base(0), "python profile.py"))
    sc.logo(x, ty + 2 * LH - 10, 28, 17, 7.6, 8, 2)
    sc.printed(4, f'<text x="{x + 150}" y="{base(3) + 14}" fill="{INK["white"]}" font-weight="700" '
                  f'style="font-size:20px">{esc(cfg["name"])}</text>')
    sc.printed(5, f'<text x="{x + 150}" y="{base(4) + 18}" fill="{INK["gray"]}">{esc(cfg["role"])}</text>')
    sc.now(x, base(8) + 4, W - 2 * x + 20, cols, 5)
    w = (W - 2 * x - 3 * gap) / 4
    for i, (lab, key) in enumerate(COMMAND_KEYS):
        sc.add(keycap(sc.tl, x + i * (w + gap), ky, w, kh, lab, sc.S["keys"][key], action=True))
    return sc.finish(H, _label(cfg))
