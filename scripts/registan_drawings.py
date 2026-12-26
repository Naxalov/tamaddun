"""Flat vector drawings of the Registan and its icons, in the colours of docs/design/DESIGN.md.

Icons fit a 200x200 box. Madrasas stand on y=0, centred on x=0. They are simplified, not measured.
"""

INK, BLUE, SOFT = "#0F172A", "#2F5BEA", "#CBD7F2"
LIGHT, PALE, WHITE = "#E0E8FF", "#EEF3FF", "#FFFFFF"
STYLE = (
    ".d *{vector-effect:non-scaling-stroke}"
    f".s *{{fill:{SOFT}!important;stroke:{SOFT}!important}}.s .n{{fill:none!important}}"
)


def shape(tag: str, fill: str, more: str, width: float = 4) -> str:
    css = ' class="n"' if fill == "none" else ""
    return (
        f'<{tag}{css} fill="{fill}" stroke="{INK}" stroke-width="{width}" '
        f'stroke-linejoin="round" stroke-linecap="round" {more}/>'
    )


def rect(x, y, w, h, fill=WHITE, r=0, width=4):
    return shape("rect", fill, f'x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"', width)


def circle(x, y, r, fill=WHITE, width=4):
    return shape("circle", fill, f'cx="{x}" cy="{y}" r="{r}"', width)


def path(d, fill="none", width=4):
    return shape("path", fill, f'd="{d}"', width)


def arch(x, base, w, h, fill=BLUE, width=4):
    """A pointed arch with its left foot at x."""
    top, spring, mid = base - h, base - h * 0.58, x + w / 2
    return path(
        f"M{x} {base}V{spring}Q{x} {base - h * 0.84} {mid} {top}"
        f"Q{x + w} {base - h * 0.84} {x + w} {spring}V{base}Z",
        fill,
        width,
    )


def star(x, y, r, fill=BLUE, width=3):
    """The eight-pointed star of the tilework: two squares."""
    k = r * 0.707
    square = f"M{x - k} {y - k}H{x + k}V{y + k}H{x - k}Z"
    diamond = f"M{x} {y - r}L{x + r} {y}L{x} {y + r}L{x - r} {y}Z"
    return path(square, fill, width) + path(diamond, fill, width)


def dome(x, base, w, h, drum=0, ribs=False, fill=BLUE):
    half, y = w / 2, base - drum
    out = rect(x - half * 0.82, y, w * 0.82, drum, WHITE) if drum else ""
    out += path(
        f"M{x - half * 0.82} {y}C{x - half * 1.25} {y - h * 0.55} {x - half * 0.45} "
        f"{y - h * 0.86} {x} {y - h}C{x + half * 0.45} {y - h * 0.86} {x + half * 1.25} "
        f"{y - h * 0.55} {x + half * 0.82} {y}Z",
        fill,
    )
    if ribs:
        for k in (-0.4, 0, 0.4):
            out += path(
                f"M{x + half * k} {y}Q{x + half * k * 1.5} {y - h * 0.6} {x} {y - h}", width=2
            )
    return out + path(f"M{x} {y - h}v-14")


def minaret(x, h, w=30):
    out = path(f"M{x - w / 2} 0L{x - w * 0.38} {-h}H{x + w * 0.38}L{x + w / 2} 0Z", WHITE)
    for k in range(1, 5):
        y = -h * k / 5
        out += path(f"M{x - w * 0.4} {y}L{x} {y - 12}L{x + w * 0.4} {y}", width=2)
    return out + path(
        f"M{x - w * 0.38} {-h}L{x - w * 0.7} {-h - 18}H{x + w * 0.7}L{x + w * 0.38} {-h}Z", SOFT
    )


def niches(start, count, step, base, w, h):
    return "".join(arch(start + i * step, base, w, h, LIGHT, 2) for i in range(count))


def portal(half, h, arch_w, arch_h):
    out = rect(-half, -h, half * 2, h, WHITE) + rect(
        -half + 13, -h + 13, half * 2 - 26, h - 13, PALE, width=2
    )
    return (
        out
        + arch(-arch_w / 2, 0, arch_w, arch_h)
        + arch(-arch_w * 0.2, 0, arch_w * 0.4, arch_h * 0.42, WHITE)
    )


def ulugh_beg():
    out = rect(-205, -112, 410, 112, WHITE)
    for side in (-190, 100):
        out += niches(side, 2, 48, -58, 36, 42) + niches(side, 2, 48, 0, 36, 46)
    out += minaret(-218, 225) + minaret(218, 225) + portal(88, 252, 116, 190)
    return out + star(-54, -205, 13) + star(54, -205, 13) + star(0, -218, 13)


def sher_dor():
    out = dome(-140, -108, 78, 76, 42, True) + dome(140, -108, 78, 76, 42, True)
    out += rect(-205, -108, 410, 108, WHITE)
    for side in (-190, 100):
        out += niches(side, 2, 48, -56, 36, 40) + niches(side, 2, 48, 0, 36, 44)
    out += minaret(-218, 218) + minaret(218, 218) + portal(88, 244, 116, 180)
    for x in (-50, 50):  # the two suns above the arch
        rays = "".join(
            path(f"M{x + 15 * a} {-196 + 15 * b}l{7 * a} {7 * b}", width=2)
            for a, b in (
                (1, 0),
                (-1, 0),
                (0, 1),
                (0, -1),
                (0.7, 0.7),
                (-0.7, 0.7),
                (0.7, -0.7),
                (-0.7, -0.7),
            )
        )
        out += circle(x, -196, 11, BLUE, 3) + rays
    return out


def tilya_kori():
    out = dome(-178, -118, 124, 104, 56) + rect(-290, -118, 580, 118, WHITE)
    for side in (-274, 84):
        out += niches(side, 4, 48, -62, 36, 42) + niches(side, 4, 48, 0, 36, 48)
    for x in (-298, 298):
        out += rect(x - 14, -136, 28, 136, WHITE) + dome(x, -136, 34, 28, fill=SOFT)
    return out + portal(76, 196, 100, 146) + star(-46, -164, 11) + star(46, -164, 11)


def plan_block(x, y, w, h):
    """A madrasa from above: walls, cells and an open courtyard with four portals."""
    m = 40
    out = rect(x, y, w, h, WHITE)
    cx, cy, iw, ih = x + m, y + m, w - 2 * m, h - 2 * m
    for i in range(1, int(iw // 26)):
        out += path(f"M{cx + i * 26} {y}v{m}M{cx + i * 26} {y + h}v{-m}", width=1.5)
    for i in range(1, int(ih // 26)):
        out += path(f"M{x} {cy + i * 26}h{m}M{x + w} {cy + i * 26}h{-m}", width=1.5)
    out += rect(cx, cy, iw, ih, LIGHT)
    mx, my = x + w / 2, y + h / 2
    out += rect(mx - 17, cy - 26, 34, 26, LIGHT, width=2) + rect(
        mx - 17, cy + ih, 34, 26, LIGHT, width=2
    )
    out += rect(cx - 26, my - 17, 26, 34, LIGHT, width=2) + rect(
        cx + iw, my - 17, 26, 34, LIGHT, width=2
    )
    return out + circle(mx, my, 9, WHITE, 2)


def square_plan():
    """The square from above, north at the top. Not to scale. Box: 860 x 620."""
    out = rect(258, 262, 344, 330, PALE, 0, 2)
    for i in range(1, 6):
        out += path(f"M258 {262 + 55 * i}h344M{258 + 57 * i} 262v330", width=0.6)
    out += plan_block(210, 10, 440, 210) + circle(270, 115, 34) + circle(270, 115, 18, SOFT, 2)
    out += rect(372, 206, 116, 34, BLUE)
    for x in (210, 650):
        out += circle(x, 220, 12, SOFT)
    out += plan_block(10, 290, 230, 280) + rect(226, 372, 34, 116, BLUE)
    for x, y in ((10, 290), (240, 290), (10, 570), (240, 570)):
        out += circle(x, y, 15, SOFT)
    out += plan_block(620, 290, 230, 280) + rect(600, 372, 34, 116, BLUE)
    for y in (290, 570):
        out += circle(620, y, 15, SOFT)
    for y in (330, 530):
        out += circle(654, y, 20) + circle(654, y, 9, SOFT, 2)
    return out


def picture(x, y, w, h, fill=WHITE):
    """A small photo with a dome and a sun."""
    base = y + h * 0.82
    return (
        rect(x, y, w, h, fill, 6)
        + circle(x + w * 0.76, y + h * 0.28, h * 0.09, SOFT, 2)
        + path(f"M{x + w * 0.1} {base}H{x + w * 0.9}", width=3)
        + arch(x + w * 0.28, base, w * 0.4, h * 0.56, BLUE, 3)
    )


def icon_portal():
    return f'<g transform="translate(100 182) scale(.84 .68)">{portal(88, 240, 116, 180)}</g>'


def icon_tiles():
    corners = "".join(
        path(f"M{x} {y}l{dx} 0L{x} {y + dy}Z", LIGHT, 3)
        for x, y, dx, dy in (
            (22, 22, 40, 40),
            (178, 22, -40, 40),
            (22, 178, 40, -40),
            (178, 178, -40, -40),
        )
    )
    return (
        rect(22, 22, 156, 156, WHITE)
        + corners
        + star(100, 100, 62, BLUE, 4)
        + star(100, 100, 24, WHITE)
    )


def icon_courtyard():
    return f'<g transform="translate(18 26) scale(.72)">{plan_block(0, 0, 228, 206)}</g>'


def icon_dome():
    return dome(100, 178, 150, 112, 40, True) + path("M20 178H180")


def icon_interior():
    return (
        rect(24, 20, 152, 160, WHITE)
        + arch(46, 180, 108, 138, LIGHT)
        + path("M100 42V88")
        + path("M78 112Q78 88 100 88Q122 88 122 112Z", BLUE)
        + path("M88 112v12h24v-12")
    )


def icon_exterior():
    out = dome(48, 112, 38, 34, 14) + dome(152, 112, 38, 34, 14) + rect(26, 112, 148, 66, WHITE)
    for x in (20, 180):
        out += rect(x - 7, 48, 14, 130, WHITE) + rect(x - 11, 38, 22, 12, SOFT)
    return out + rect(66, 42, 68, 136, WHITE) + arch(78, 178, 44, 104)


def icon_inscription():
    knot = "M42 118V82H66V118H90V70H114V118H138V82H158"
    return (
        rect(18, 42, 164, 116, WHITE)
        + rect(30, 54, 140, 92, BLUE, width=2)
        + f'<path class="n" d="{knot}" fill="none" stroke="{WHITE}" stroke-width="7"/>'
        + f'<path class="n" d="M42 132H158" fill="none" stroke="{WHITE}" stroke-width="7"/>'
    )


def icon_night():
    small = f'<g transform="translate(84 180) scale(.62)">{portal(88, 190, 116, 146)}</g>'
    return (
        small
        + path("M150 20A34 34 0 1 0 182 64A28 28 0 0 1 150 20Z", BLUE)
        + star(38, 36, 11, WHITE)
    )


def icon_photos():
    back = f'<g transform="rotate(-9 100 100)">{rect(26, 38, 140, 106, SOFT, 6)}</g>'
    return back + picture(36, 58, 144, 112)


def icon_large():
    corners = "M16 44V16H44M156 16H184V44M184 156V184H156M44 184H16V156"
    return picture(38, 48, 124, 104) + path(corners, width=6)


def icon_libraries():
    books = [
        (28, 60, 26, BLUE),
        (54, 44, 22, WHITE),
        (76, 68, 28, SOFT),
        (112, 52, 24, WHITE),
        (136, 62, 30, BLUE),
    ]
    out = "".join(
        rect(x, y, w, 156 - y, f, 2) + path(f"M{x} {y + 16}h{w}", width=2) for x, y, w, f in books
    )
    return out + rect(16, 156, 168, 18, WHITE, 3)


def icon_search():
    return (
        picture(16, 28, 132, 104)
        + path("M146 142L178 174", width=12)
        + circle(122, 118, 36, LIGHT)
        + star(122, 118, 15)
    )


def icon_save():
    lines = "".join(path(f"M94 {y}H156", width=4) for y in (62, 84, 106))
    return (
        rect(20, 24, 160, 152, WHITE, 10)
        + picture(36, 44, 46, 66)
        + lines
        + path("M36 136H112M36 154H92", width=4)
        + circle(150, 146, 19, BLUE)
        + path("M141 146l7 8l12 -15", width=4)
    )


def icon_merge():
    return (
        rect(14, 18, 70, 54, SOFT, 5)
        + rect(116, 18, 70, 54, SOFT, 5)
        + path("M49 76Q49 100 86 100M151 76Q151 100 114 100M100 88V106M90 98L100 109L110 98")
        + picture(50, 116, 100, 70)
    )


def icon_filter():
    return (
        rect(28, 12, 42, 32, SOFT, 4)
        + rect(80, 6, 42, 32, WHITE, 4)
        + rect(132, 12, 42, 32, SOFT, 4)
        + path("M20 54H180L122 114V160L78 178V114Z", WHITE)
        + path("M58 78Q100 46 142 78Q100 108 58 78Z", LIGHT, 3)
        + circle(100, 78, 12, BLUE, 3)
    )


def icon_plate_camera():
    return (
        path("M84 118L46 184M116 118L154 184M100 118V184")
        + rect(30, 34, 40, 84, WHITE, 3)
        + path("M70 40L86 48L98 42L112 50V102L98 110L86 104L70 112Z", SOFT)
        + rect(112, 40, 22, 72, WHITE, 3)
        + rect(134, 58, 32, 36, BLUE, 3)
    )


def icon_box_camera():
    return (
        path("M62 48Q100 14 138 48")
        + rect(34, 48, 132, 118, WHITE, 6)
        + circle(100, 112, 34, LIGHT)
        + circle(100, 112, 16, BLUE)
        + rect(46, 60, 26, 16, SOFT, 2, 3)
    )


def icon_film_camera():
    return (
        rect(18, 62, 164, 98, WHITE, 10)
        + rect(18, 86, 164, 50, SOFT)
        + rect(68, 38, 64, 24, WHITE, 4)
        + rect(28, 48, 28, 14, BLUE, 2)
        + circle(100, 112, 38, WHITE)
        + circle(100, 112, 20, BLUE)
    )


def icon_digital_camera():
    return (
        path("M66 58L80 34H120L134 58Z", WHITE)
        + rect(16, 58, 168, 108, WHITE, 16)
        + rect(16, 70, 40, 96, SOFT, 12)
        + circle(108, 112, 40, WHITE)
        + circle(108, 112, 24, BLUE)
        + circle(164, 78, 6, SOFT, 3)
    )


def icon_phone():
    return (
        rect(54, 12, 92, 176, WHITE, 14) + picture(64, 40, 72, 110) + path("M88 26H112M92 170H108")
    )


def icon_unknown():
    return (
        rect(26, 38, 148, 124, WHITE, 8)
        + path("M78 82Q78 60 100 60Q124 60 124 82Q124 98 100 106V118", width=8)
        + circle(100, 138, 5, INK)
    )


def icon_album():
    return (
        path("M100 48Q56 26 12 40V164Q56 150 100 172Q144 150 188 164V40Q144 26 100 48Z", WHITE)
        + path("M100 48V172")
        + picture(28, 62, 54, 42)
        + picture(118, 62, 54, 42, LIGHT)
        + path("M32 122H78M32 138H64M122 122H168M122 138H152", width=3)
    )


def icon_credit():
    return circle(100, 66, 34, BLUE) + path("M32 176Q32 114 100 114Q168 114 168 176Z", WHITE)


def icon_data():
    return (
        path("M36 52V148Q36 176 100 176Q164 176 164 148V52Z", WHITE)
        + shape("ellipse", BLUE, 'cx="100" cy="52" rx="64" ry="24"')
        + path("M36 84Q36 110 100 110Q164 110 164 84M36 116Q36 142 100 142Q164 142 164 116")
    )


def icon_brush():
    return (
        path("M40 160L52 122L138 36Q152 24 166 36Q178 50 166 64L80 150Z", WHITE)
        + path("M40 160L52 122L80 150Z", BLUE)
        + path("M122 52L150 80")
    )


def icon_note():
    return (
        path("M100 24L182 172H18Z", WHITE)
        + path("M100 74V122", width=9)
        + circle(100, 146, 5, BLUE)
    )


ICONS = {
    name.removeprefix("icon_"): draw
    for name, draw in list(globals().items())
    if name.startswith("icon_")
}
MADRASAS = {"ulugh_beg": ulugh_beg, "tilya_kori": tilya_kori, "sher_dor": sher_dor}


def place(body: str, x: float, y: float, scale: float = 1, shadow: float = 10) -> str:
    """Put a drawing on a slide, with a flat pale copy behind it."""
    back = f'<g class="s" transform="translate({shadow} {shadow})">{body}</g>' if shadow else ""
    return f'<g class="d" transform="translate({x} {y}) scale({scale})">{back}{body}</g>'


def standalone(body: str, box: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}"><style>{STYLE}</style>'
        f"{place(body, 0, 0)}</svg>\n"
    )
