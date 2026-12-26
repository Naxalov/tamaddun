"""Draw the Telegram report: nine illustrated slides and every drawing as SVG.

Run: uv run --with pillow python scripts/build_telegram_slides.py
Needs Google Chrome, and the internet for the two fonts.
The look follows docs/design/DESIGN.md, plus flat drawings with a flat pale shadow.
Put the official logo at docs/design/logos/logo.svg and logo-white.svg to replace the plain name.
"""

import base64
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

import registan_drawings as d
from PIL import Image

from registan_search.store import Store

OUT, ASSETS = Path("docs/telegram"), Path("docs/telegram/assets")
LOGOS = Path("docs/design/logos")
FONTS = (
    "https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600"
    "&family=Inter:wght@400;600&display=swap"
)
SLATE = "#475569"
SOURCE = "Source: Wikimedia Commons and Openverse, 26 Dec 2026"


def count() -> dict:
    records = [r for r in Store("data/search/collection.db").records() if r.status == "candidate"]
    years = []
    for r in records:
        found = re.search(r"\b(1[89]\d\d|20[0-2]\d)", r.date_taken or r.date_taken_text or "")
        years.append(int(found[1]) if found else None)

    def between(first, last):
        return sum(y is not None and first <= y <= last for y in years)

    def labelled(*words):
        names = [
            " | ".join(s.query for s in r.found_at if s.query.startswith("Category:")).lower()
            for r in records
        ]
        return sum(any(word in name for word in words) for name in names)

    result = {
        "total": len(records),
        "large": sum(max(r.width or 0, r.height or 0) >= 2000 for r in records),
        "gap": between(1900, 1990),
        "years": [
            ("Before 1900", between(0, 1899)),
            ("1900–1945", between(1900, 1945)),
            ("1946–1990", between(1946, 1990)),
            ("1991–1999", between(1991, 1999)),
            ("2000–2009", between(2000, 2009)),
            ("2010–2019", between(2010, 2019)),
            ("2020–2026", between(2020, 2026)),
            ("No year given", years.count(None)),
        ],
        "madrasas": [
            ("Tilya-Kori", labelled("tilakari")),
            ("Sher-Dor", labelled("sherdar")),
            ("Ulugh Beg", labelled("ulugh be")),
        ],
        "subjects": [
            ("Portals", labelled("iwan")),
            ("Glazed tiles", labelled("majolica")),
            ("Courtyards", labelled("courtyard")),
            ("Domes", labelled("dome of", "cupola", "domes in")),
            ("Interiors", labelled("interior of")),
            ("Exteriors", labelled("exterior of")),
            ("Inscriptions", labelled("inscription")),
            ("Night views", labelled("at night")),
        ],
    }
    assert sum(n for _, n in result["years"]) == result["total"]
    return result


def text(x, y, value, size=36, color=SLATE, title=False, bold=False, anchor="start"):
    font = "'Space Grotesk'" if title else "Inter"
    weight = 600 if title or bold else 400
    spacing = -0.02 * size if title else 0
    return (
        f'<text x="{x}" y="{y}" font-family="{font},Arial,sans-serif" font-weight="{weight}" '
        f'font-size="{size}" letter-spacing="{spacing}" text-anchor="{anchor}" '
        f'fill="{color}">{escape(str(value))}</text>'
    )


def heading(value):
    return text(128, 180, value, 76, d.INK, title=True)


def card(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="{d.PALE}"/>'


def icon(name, x, y, size=200, shadow=10):
    return d.place(d.ICONS[name](), x, y, size / 200, shadow)


def arrow(x1, y1, x2, y2):
    """A straight blue arrow, along one axis."""
    if y1 == y2:
        head = f"M{x2 - 16} {y2 - 14}L{x2} {y2}L{x2 - 16} {y2 + 14}"
    else:
        back = y2 - 16 if y2 > y1 else y2 + 16
        head = f"M{x2 - 14} {back}L{x2} {y2}L{x2 + 14} {back}"
    return (
        f'<path d="M{x1} {y1}L{x2} {y2}{head}" fill="none" stroke="{d.BLUE}" stroke-width="6" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def logo(name, x, y, size):
    data = base64.b64encode((ASSETS / name).read_bytes()).decode()
    return (
        f'<image x="{x}" y="{y}" width="{size}" height="{size}" '
        f'href="data:image/svg+xml;base64,{data}"/>'
    )


def cover(n):
    base = 880
    rays = [(1130, 330, 366, 628), (1400, 230, 960, 684), (1670, 330, 1554, 636)]
    out = "".join(
        f'<path d="M{x} {y}L{tx - 90} {ty}M{x} {y}L{tx + 90} {ty}" '
        f'stroke="{d.BLUE}" stroke-width="3" '
        'stroke-dasharray="4 12" stroke-linecap="round"/>'
        for x, y, tx, ty in rays
    )
    out += "".join(d.place(d.picture(-80, -60, 160, 120), x, y - 20) for x, y, _, _ in rays)
    out += (
        d.place(d.ulugh_beg(), 366, base)
        + d.place(d.tilya_kori(), 960, base)
        + d.place(d.sher_dor(), 1554, base)
    )
    out += f'<path d="M128 {base}H1792" stroke="{d.INK}" stroke-width="6" stroke-linecap="round"/>'
    out += text(128, 150, "First results · 26 December 2026", 30, d.BLUE, bold=True)
    out += text(128, 275, "The Registan", 120, d.INK, title=True) + text(
        128, 400, "in 3D", 120, d.INK, title=True
    )
    return out + f'<rect x="128" y="448" width="96" height="6" fill="{d.BLUE}"/>'


def collected(n):
    items = [
        ("photos", f"{n['total']:,}", "images so far"),
        ("large", f"{n['large']:,}", "are 2,000 pixels or more"),
        ("libraries", "2", "sources: Commons, Flickr"),
    ]
    out = heading("What did I collect?")
    for i, (name, value, line) in enumerate(items):
        x = 128 + i * 565
        out += card(x, 268, 534, 612) + icon(name, x + 137, 316, 260)
        out += text(x + 267, 736, value, 112, d.INK, title=True, anchor="middle")
        out += text(x + 267, 812, line, 34, anchor="middle")
    return out


def years(n):
    names = [
        "plate_camera",
        "box_camera",
        "film_camera",
        "film_camera",
        "digital_camera",
        "phone",
        "phone",
        "unknown",
    ]
    out, base = heading("When were they taken?"), 640
    out += f'<path d="M128 {base + 6}H1792" stroke="#DCE4F5" stroke-width="3"/>'
    for i, ((label, value), name) in enumerate(zip(n["years"], names, strict=True)):
        mid = 232 + i * 208
        tiles = max(1, round(value / 25))
        for t in range(tiles):
            x, y = mid - (min(tiles, 4) * 46 - 6) / 2 + (t % 4) * 46, base - 34 - (t // 4) * 40
            fill = d.SOFT if label == "No year given" else d.BLUE
            out += f'<rect x="{x}" y="{y}" width="40" height="34" rx="4" fill="{fill}"/>'
            out += f'<path d="M{x + 13} {y + 28}v-10q0-7 7-11q7 4 7 11v10z" fill="{d.WHITE}"/>'
        rows = -(-tiles // 4)
        out += text(mid, base - rows * 40 - 14, value, 44, d.INK, title=True, anchor="middle")
        out += icon(name, mid - 75, 680, 150) + text(
            mid, 890, label.replace(" given", ""), 30, d.INK, bold=True, anchor="middle"
        )
    return out


def madrasas(n):
    found = dict(n["madrasas"])
    out = heading("Which madrasa?") + d.place(d.square_plan(), 128, 262, 1.02)
    for x, y, label in ((566, 560, "Registan Square"),):
        out += (
            f'<rect x="{x - 150}" y="{y + 90}" width="300" height="56" rx="28" fill="{d.WHITE}"/>'
        )
        out += text(x, y + 129, label, 30, d.INK, bold=True, anchor="middle")
    for i, mark in enumerate(((566, 379), (255, 700), (878, 700)), 1):
        out += f'<circle cx="{mark[0]}" cy="{mark[1]}" r="32" fill="{d.BLUE}"/>'
        out += text(mark[0], mark[1] + 13, i, 38, d.WHITE, title=True, anchor="middle")
    rows = [
        ("Tilya-Kori", d.tilya_kori, 0.56),
        ("Ulugh Beg", d.ulugh_beg, 0.68),
        ("Sher-Dor", d.sher_dor, 0.68),
    ]
    for i, (name, draw, scale) in enumerate(rows):
        y = 262 + i * 216
        out += card(1072, y, 720, 196) + d.place(draw(), 1270, y + 180, scale, 8)
        out += f'<circle cx="1500" cy="{y + 54}" r="24" fill="{d.BLUE}"/>'
        out += text(1500, y + 64, i + 1, 30, d.WHITE, title=True, anchor="middle")
        out += text(1536, y + 68, name, 40, d.INK, title=True) + text(
            1476, y + 160, found[name], 84, d.INK, title=True
        )
        out += text(1640, y + 160, "images", 32)
    return (
        out
        + text(1060, 938, "")
        + d.place(d.path("M0 50V0M-14 16L0 0L14 16"), 1010, 290, 1, 0)
        + text(1010, 382, "N", 30, d.INK, title=True, anchor="middle")
    )


def subjects(n):
    names = ["portal", "tiles", "courtyard", "dome", "interior", "exterior", "inscription", "night"]
    out = heading("What do they show?")
    for i, ((label, value), name) in enumerate(zip(n["subjects"], names, strict=True)):
        x, y = 128 + (i % 4) * 424, 250 + (i // 4) * 340
        out += card(x, y, 392, 312) + icon(name, x + 30, y + 28, 170)
        out += text(x + 356, y + 140, value, 76, d.INK, title=True, anchor="end")
        out += text(x + 34, y + 272, label, 36, d.INK, bold=True)
    return out


def steps(n):
    items = [
        ("search", "Search", "Two open", "image libraries"),
        ("save", "Save", "Link, author,", "date and licence"),
        ("merge", "Merge", "Repeated images", "become one"),
        ("filter", "Filter", "Next: AI finds", "off-topic images"),
    ]
    out = heading("How does it work?")
    for i, (name, title, one, two) in enumerate(items):
        x = 128 + i * 434
        out += card(x, 268, 362, 612) + icon(name, x + 61, 316, 240)
        out += (
            text(x + 40, 690, title, 48, d.INK, title=True)
            + text(x + 40, 754, one, 34)
            + text(x + 40, 800, two, 34)
        )
        if i < 3:
            out += arrow(x + 374, 440, x + 422, 440)
    return out


def tools(n):
    out = heading("Which tools?") + icon("libraries", 128, 612, 220)
    out += text(238, 900, "Open libraries", 32, d.INK, bold=True, anchor="middle")
    boxes = [
        ("python.svg", "Python", "Runs the search", 470, 560),
        ("sqlite.svg", "SQLite", "Stores the records", 930, 560),
        ("ollama.svg", "Ollama", "Runs Gemma 4", 1390, 560),
    ]
    for file, name, line, x, y in boxes:
        out += card(x, y, 402, 330) + logo(file, x + 40, y + 40, 110)
        out += text(x + 40, y + 218, name, 48, d.INK, title=True) + text(x + 40, y + 276, line, 34)
    out += card(470, 250, 862, 210) + logo("claude-code.svg", 510, 300, 110)
    out += text(660, 350, "Claude Code", 48, d.INK, title=True) + text(
        660, 404, "Wrote the code that runs it all", 34
    )
    out += arrow(671, 474, 671, 544) + arrow(1131, 474, 1131, 544)
    out += arrow(376, 725, 454, 725) + arrow(884, 725, 918, 725) + arrow(1344, 725, 1378, 725)
    out += arrow(1481, 544, 1481, 474) + icon("filter", 1396, 262, 180)
    out += text(1604, 350, "Next: filter", 34, d.INK, bold=True)
    return out + text(1604, 396, "off-topic", 32) + text(1604, 438, "images", 32)


def question(n):
    out = icon("album", 1040, 250, 700, 0)
    out += text(128, 470, "Do you have", 128, d.WHITE, title=True) + text(
        128, 610, "old photos?", 128, d.WHITE, title=True
    )
    out += text(128, 712, f"Only {n['gap']} of {n['total']:,} images", 44, d.WHITE)
    return out + text(128, 772, "are from 1900–1990.", 44, d.WHITE)


def sources(n):
    rows = [
        ("photos", "Images", "Wikimedia Commons and Openverse (Flickr)"),
        ("exterior", "Drawings", "Simplified vector drawings, not to scale"),
        ("brush", "Logos", "Devicon and Lobe Icons"),
        ("data", "Data", "github.com/Naxalov/tamaddun"),
        ("note", "Note", "Some off-topic images and repeats are still included"),
    ]
    out = heading("Sources")
    for i, (name, title, line) in enumerate(rows):
        y = 258 + i * 132
        out += (
            icon(name, 128, y, 104, 8)
            + text(280, y + 66, title, 40, d.INK, title=True)
            + text(540, y + 65, line, 36)
        )
    return out


def icon_sheet(n):
    out = heading("The drawing set")
    for i, name in enumerate(d.ICONS):
        out += icon(name, 128 + (i % 9) * 190, 240 + (i // 9) * 170, 136)
    for draw, x in ((d.ulugh_beg, 330), (d.tilya_kori, 900), (d.sher_dor, 1480)):
        out += d.place(draw(), x, 965, 0.66, 8)
    return out


SLIDES = [
    ("drawing-set", icon_sheet, ""),
    ("1-cover", cover, "Drawing: simplified, not to scale"),
    ("2-collected", collected, SOURCE),
    ("3-years", years, "One small picture is about 25 images. " + SOURCE),
    (
        "4-madrasas",
        madrasas,
        "Plan: simplified, not to scale. Counts: Wikimedia Commons labels, 26 Dec 2026",
    ),
    (
        "5-subjects",
        subjects,
        "Source: Wikimedia Commons labels, 26 Dec 2026. An image can have several.",
    ),
    ("6-steps", steps, ""),
    ("7-tools", tools, ""),
    ("8-question", question, SOURCE),
    ("9-sources", sources, "Counted on 26 Dec 2026"),
]


def slide(body, foot, blue):
    ink = d.WHITE if blue else d.INK
    file = LOGOS / ("logo-white.svg" if blue else "logo.svg")
    if file.exists():
        data = base64.b64encode(file.read_bytes()).decode()
        brand = (
            f'<image x="1392" y="992" width="400" height="32" preserveAspectRatio="xMaxYMid meet" '
            f'href="data:image/svg+xml;base64,{data}"/>'
        )
    else:
        brand = text(1792, 1018, "naxalov.ai", 32, ink, title=True, anchor="end")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" '
        'viewBox="0 0 1920 1080">'
        f'<style>@import url("{escape(FONTS)}");{d.STYLE}</style>'
        f'<rect width="1920" height="1080" fill="{d.BLUE if blue else d.WHITE}"/>{body}'
        f"{text(128, 1016, foot, 26, d.WHITE if blue else SLATE)}{brand}</svg>\n"
    )


def render(item):
    name, page, folder = item
    shot = Path(folder) / f"{name}.png"
    target = OUT / "drawings" if name == "drawing-set" else OUT
    subprocess.run(
        [
            "google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run",
            "--no-proxy-server", "--password-store=basic", f"--user-data-dir={folder}/{name}",
            "--window-size=1920,1250", "--timeout=8000", f"--screenshot={shot}", page.as_uri(),
        ],
        check=True, capture_output=True, timeout=60,
    )  # fmt: skip
    with Image.open(shot) as image:
        image.convert("RGB").crop((0, 0, 1920, 1080)).save(target / f"{name}.png", optimize=True)


def main():
    for old in OUT.glob("*.png"):
        old.unlink()
    for name in ("svg", "drawings"):
        shutil.rmtree(OUT / name, ignore_errors=True)
        (OUT / name).mkdir(parents=True)
    for name, draw in d.ICONS.items():
        (OUT / "drawings" / f"{name}.svg").write_text(
            d.standalone(draw(), "0 0 216 216"), encoding="utf-8"
        )
    for name, draw in d.MADRASAS.items():
        (OUT / "drawings" / f"{name}.svg").write_text(
            d.standalone(draw(), "-330 -310 670 330"), encoding="utf-8"
        )
    (OUT / "drawings" / "square_plan.svg").write_text(
        d.standalone(d.square_plan(), "-20 -20 900 630"), encoding="utf-8"
    )
    numbers, jobs = count(), []
    with tempfile.TemporaryDirectory(
        dir=Path.cwd() / "data/search/previews", ignore_cleanup_errors=True
    ) as folder:
        for name, draw, foot in SLIDES:
            page = (OUT / "svg" / f"{name}.svg").resolve()
            page.write_text(slide(draw(numbers), foot, name == "8-question"), encoding="utf-8")
            jobs.append((name, page, folder))
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(render, jobs))
    print(f"{len(jobs)} slides, {len(d.ICONS) + 4} drawings")


if __name__ == "__main__":
    main()
