"""python -m engine build [--only nvim,hero] [--no-readme] [--offline]"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import tomllib
from functools import partial
from pathlib import Path

from . import stats
from .cards import algorithms, aura, divider, hero, nvim, slob_boy
from .kit import still

ROOT = Path(__file__).resolve().parent.parent
_projects = dict(num=2, title="projects")
CARDS = {                                                 # name → (desktop, phone); order = order in README
    "hero": (hero.render, hero.render_mobile),
    "nvim": (nvim.render, nvim.render_mobile),
    "div_projects": (partial(divider.render, **_projects), partial(divider.render_mobile, **_projects)),
    "slob_boy": (slob_boy.render, slob_boy.render_mobile),
    "algorithms": (algorithms.render, algorithms.render_mobile),
    "aura": (aura.render, aura.render_mobile),
}
PHONE, CALM = "(max-width: 640px)", "(prefers-reduced-motion: reduce)"
VARIANTS = {                                              # file suffix → media query, most specific first
    ".mobile.still": f"{PHONE} and {CALM}",
    ".mobile": PHONE,
    ".still": CALM,
}
NEEDS_STATS = {"slob_boy", "algorithms", "aura"}


def load_config() -> dict:
    with open(ROOT / "config" / "profile.toml", "rb") as f:
        return tomllib.load(f)


def draw(name: str, cfg: dict) -> dict[str, str]:
    """{file suffix: svg} for one card: desktop, phone, and a motionless copy of each."""
    desktop, phone = (f(cfg) for f in CARDS[name])
    return {"": desktop, ".mobile": phone, ".still": still(desktop), ".mobile.still": still(phone)}


def refresh_readme(cfg: dict, rendered: dict[str, dict[str, str]]) -> None:
    """Replace what sits between <!-- ENGINE:NAME:START/END --> markers; prose stays untouched."""
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    user = cfg.get("github_user", "").strip()

    def src(name: str, suffix: str) -> str:
        if not user:
            return f"./assets/{name}{suffix}.svg"
        h = hashlib.sha1(rendered[name][suffix].encode()).hexdigest()[:10]
        return f"https://raw.githubusercontent.com/{user}/{user}/main/assets/{name}{suffix}.svg?v={h}"

    for name, files in rendered.items():
        alt = re.search(r'aria-label="([^"]*)"', files[""]).group(1)      # one wording for SVG and README
        sources = "".join(f'    <source media="{q}" srcset="{src(name, s)}"/>\n' for s, q in VARIANTS.items())
        img = f'  <picture>\n{sources}    <img src="{src(name, "")}" alt="{alt}" width="100%"/>\n  </picture>'
        if name in NEEDS_STATS:                           # project cards open their repo
            img = f'  <a href="https://github.com/{cfg[name]["repo"]}">\n{img}\n  </a>'
        tag = f"ENGINE:{name.upper()}"
        block = f'<!-- {tag}:START -->\n<p align="center">\n{img}\n</p>\n<!-- {tag}:END -->'
        pat = re.compile(rf"<!-- {tag}:START -->.*?<!-- {tag}:END -->", re.S)
        if pat.search(text):
            text = pat.sub(lambda _: block, text)
        else:
            print(f"  ! в README нет меток {tag} — блок пропущен")
    path.write_text(text, encoding="utf-8")

def main() -> int:
    ap = argparse.ArgumentParser(prog="engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="render cards and refresh README")
    b.add_argument("--only", default="", help="comma list of cards, e.g. nvim")
    b.add_argument("--no-readme", action="store_true")
    b.add_argument("--offline", action="store_true", help="no GitHub API: use assets/stats.json")
    args = ap.parse_args()

    cfg = load_config()
    only = [c for c in args.only.split(",") if c] or list(CARDS)
    unknown = [c for c in only if c not in CARDS]
    if unknown:
        print(f"unknown card: {', '.join(unknown)}  (есть: {', '.join(CARDS)})")
        return 2
    if NEEDS_STATS & set(only):
        cfg["stats"] = stats.load(cfg, offline=args.offline)
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    rendered = {}
    for name in only:
        rendered[name] = draw(name, cfg)
        for suffix, svg in rendered[name].items():
            (out / f"{name}{suffix}.svg").write_text(svg, encoding="utf-8")
        print(f"  ✓ assets/{name}.svg  " + " · ".join(f"{s or 'desktop'} {len(v)//1024} KB"
                                                       for s, v in rendered[name].items()))
    if not args.no_readme:
        refresh_readme(cfg, rendered)
        print("  ✓ README.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
