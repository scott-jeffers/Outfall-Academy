"""Teaching diagrams for the image library, drawn as SVG in the site's Learn with Rainy style.

Each diagram is a function returning a complete SVG document. `outfall diagrams` writes them to
images/<id>.svg. Every fact a diagram states must match the citations in images/<id>.yaml, so
edit the drawing and its metadata together.

The SVGs are plain shapes and text (no scripts, links or embedded images) so they are safe to
serve as files and to drop into slides or handouts.
"""
from __future__ import annotations

from html import escape
from pathlib import Path

from .art import AQUA, CORAL, GREEN, INK, LEAF, SUN, rainy_g

W, H = 1200, 750
SKY = "#E3F4FC"
PAPER = "#FFFFFF"
SOIL = "#C9A27A"
SOIL_DARK = "#9C7650"
CONCRETE = "#C9D3DD"
MUTED = "#4A6283"
WATER = "#1FA9A2"
BROWN_WATER = "#B5976A"
FONT = "'Bricolage Grotesque', 'Segoe UI', Arial, sans-serif"
DISPLAY = "'Unbounded', 'Arial Black', Arial, sans-serif"


def _doc(id_: str, title: str, desc: str, body: str, credit: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'role="img" aria-labelledby="{id_}-t {id_}-d" font-family="{FONT}">\n'
            f'<title id="{id_}-t">{escape(title)}</title>\n<desc id="{id_}-d">{escape(desc)}</desc>\n'
            f'<rect width="{W}" height="{H}" fill="{PAPER}"/>\n{body}\n'
            f'<text x="{W - 24}" y="{H - 16}" text-anchor="end" font-size="15" fill="{MUTED}">{escape(credit)}</text>\n'
            f'</svg>\n')


def _t(x, y, s, size=20, weight=600, fill=INK, anchor="start", family=None, italic=False) -> str:
    fam = f' font-family="{family}"' if family else ""
    it = ' font-style="italic"' if italic else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{fam}{it}>{escape(s)}</text>')


def _lines(x, y, lines, size=19, weight=500, fill=INK, anchor="start", gap=1.3) -> str:
    return "".join(_t(x, y + i * size * gap, s, size, weight, fill, anchor) for i, s in enumerate(lines))


def _title(s: str, sub: str = "") -> str:
    out = _t(40, 62, s, 34, 800, INK, family=DISPLAY)
    if sub:
        out += _t(40, 96, sub, 20, 500, MUTED)
    return out


def _num(x, y, n, fill=SUN) -> str:
    return (f'<circle cx="{x}" cy="{y}" r="19" fill="{fill}" stroke="{INK}" stroke-width="3"/>'
            + _t(x, y + 7, str(n), 20, 800, INK, "middle"))


def _arrow(d: str, color=INK, width=4, head=True) -> str:
    marker = ' marker-end="url(#ah)"' if head else ""
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"{marker}/>'


ARROW_DEFS = (f'<defs><marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
              f'<path d="M0 0 L10 5 L0 10 z" fill="{INK}"/></marker>'
              f'<marker id="ahw" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
              f'<path d="M0 0 L10 5 L0 10 z" fill="{WATER}"/></marker></defs>')


def _rain(x0, x1, y0, y1, n=18) -> str:
    out = []
    for i in range(n):
        x = x0 + (x1 - x0) * ((i * 37) % n) / n
        y = y0 + (y1 - y0) * ((i * 53) % n) / n
        out.append(f'<path d="M{x:.0f} {y:.0f} l-7 16"/>')
    return f'<g stroke="#8FD3FF" stroke-width="4" stroke-linecap="round">{"".join(out)}</g>'


def _house(x, y, wall=PAPER, roof=CORAL, s=1.0) -> str:
    return (f'<g transform="translate({x},{y}) scale({s})"><path d="M-6 40 L50 0 L106 40 Z" fill="{roof}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
            f'<rect x="4" y="40" width="92" height="70" fill="{wall}" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="58" y="66" width="24" height="44" fill="{INK}"/><rect x="18" y="58" width="26" height="22" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/></g>')


def _tree(x, y, s=1.0) -> str:
    return (f'<g transform="translate({x},{y}) scale({s})"><rect x="-6" y="0" width="12" height="44" fill="#7A4A2A"/>'
            f'<circle cx="0" cy="-14" r="34" fill="{LEAF}" stroke="{INK}" stroke-width="3"/></g>')


def _callout(x, y, w, h, n, head, lines, fill=PAPER) -> str:
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>'
            + _num(x + 4, y + 4, n) + _t(x + 34, y + 32, head, 20, 800)
            + _lines(x + 18, y + 60, lines, 17, 500, INK))


# --------------------------------------------------------------------------------------------
# 1. How runoff reaches the creek


def runoff_to_creek() -> str:
    id_ = "runoff-to-creek"
    wa = lambda d: _arrow(d, WATER, 5).replace('url(#ah)', 'url(#ahw)')
    b = [ARROW_DEFS, _title("How street runoff reaches the creek",
                            "In a separate storm sewer system, rain that runs off streets goes to the creek, not to the treatment plant.")]
    b.append(f'<rect x="0" y="120" width="{W}" height="540" fill="{SKY}"/>')
    b.append(_rain(60, 700, 130, 230, 22))
    b.append(_house(90, 246, PAPER, CORAL))
    b.append(_house(250, 246, SUN, INK))
    b.append(_tree(440, 316, 0.9))
    # ground: level under the street, then a bank sloping down to the creek
    b.append(f'<path d="M0 356 H660 Q820 362 930 452 H1200 V660 H0 Z" fill="#EFE4D6"/>')
    b.append(f'<path d="M640 356 H660 Q820 362 930 452" fill="none" stroke="{GREEN}" stroke-width="8" stroke-linecap="round"/>')
    b.append(f'<path d="M0 356 H560 V368 H0 Z" fill="{CONCRETE}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M560 356 H640 V376 H560 Z" fill="#7C8794" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<rect x="578" y="352" width="44" height="10" fill="{INK}"/>')
    b.append(f'<rect x="572" y="362" width="56" height="96" fill="#AEB8C2" stroke="{INK}" stroke-width="3"/>')
    # creek
    b.append(f'<path d="M930 452 Q1060 446 1200 452 V510 H930 Z" fill="{WATER}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M980 476 q16 -8 32 0 M1050 472 q16 -8 32 0 M1120 478 q16 -8 32 0" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>')
    b.append(_t(1080, 545, "Creek", 22, 800, INK, "middle"))
    # storm sewer to the outfall headwall in the bank
    b.append(f'<path d="M628 424 H880" fill="none" stroke="{INK}" stroke-width="30"/>')
    b.append(f'<path d="M626 424 H882" fill="none" stroke="#AEB8C2" stroke-width="22"/>')
    b.append(f'<rect x="880" y="396" width="22" height="58" fill="{CONCRETE}" stroke="{INK}" stroke-width="3"/>')
    b.append(wa("M650 424 H860"))
    b.append(wa("M906 426 Q926 432 940 462"))
    b.append(wa("M200 350 H540"))
    b.append(wa("M556 346 Q590 340 598 356"))
    # sanitary sewer
    b.append(f'<path d="M150 356 V560 H760" fill="none" stroke="{INK}" stroke-width="18" stroke-linejoin="round"/>')
    b.append(f'<path d="M150 356 V560 H760" fill="none" stroke="{SOIL}" stroke-width="11" stroke-linejoin="round"/>')
    b.append(_arrow("M760 560 H812"))
    b.append(_lines(820, 556, ["Sanitary sewer: to the", "wastewater treatment plant"], 18, 700))
    b.append(_num(380, 172, 1) + _lines(408, 166, ["Rain falls on roofs,", "streets and parking lots"], 18, 700))
    b.append(_num(220, 404, 2) + _t(246, 410, "Runoff flows along the gutter", 18, 700))
    b.append(_num(560, 500, 3) + _lines(586, 496, ["The inlet and storm sewer carry it,", "kept separate from sewage"], 18, 700))
    b.append(_num(870, 220, 4) + _lines(896, 214, ["The outfall discharges to", "the creek, often untreated"], 18, 700))
    b.append(_arrow("M900 250 Q920 320 896 384", INK, 3))
    b.append(f'<rect x="40" y="600" width="740" height="104" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_lines(60, 632, ["A municipal separate storm sewer includes streets, curbs, gutters, catch basins,",
                              "ditches and storm drains. It is not a combined sewer and not part of a sewage",
                              "treatment plant, so anything washed into it can reach the creek."], 17, 500))
    b.append(rainy_g(880, 650, 1.3, "worried"))
    return _doc(id_, "How street runoff reaches the creek",
                "Cross-section: rain falls on houses and a street, runs along the gutter into a storm drain inlet, "
                "travels through a storm sewer pipe and leaves through an outfall into a creek. A separate sanitary "
                "sewer pipe from the house goes to the wastewater treatment plant instead.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: 40 CFR 122.26(b)(8); U.S. EPA MS4 program page")


# --------------------------------------------------------------------------------------------
# 2. The six minimum control measures

_MCM = [
    ("Public education and outreach", "Tell residents and businesses how", "to keep pollutants out of runoff"),
    ("Public involvement and participation", "Give the public a say in the program", "and ways to take part"),
    ("Illicit discharge detection and elimination", "Map outfalls, find non-stormwater", "flows and stop them"),
    ("Construction site runoff control", "Erosion and sediment control on sites", "that disturb an acre or more"),
    ("Post-construction stormwater management", "Long-term controls on new development", "and redevelopment"),
    ("Pollution prevention and good housekeeping", "Clean up the municipality's own", "operations and train staff"),
]
_MCM_COLORS = [SKY, "#E9FBF8", "#FFE3DC", "#FFF6DC", "#DDF3E8", "#EEF3F6"]


def _mcm_icon(i: int, x: float, y: float) -> str:
    g = f'<g transform="translate({x},{y})">'
    if i == 0:  # megaphone
        g += (f'<path d="M-22 -8 L10 -24 V24 L-22 8 Z" fill="{CORAL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
              f'<rect x="-32" y="-10" width="12" height="20" rx="3" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>'
              f'<path d="M18 -12 q8 12 0 24 M26 -20 q14 20 0 40" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
    elif i == 1:  # people
        for dx, c in ((-16, SUN), (16, AQUA)):
            g += (f'<circle cx="{dx}" cy="-12" r="10" fill="{c}" stroke="{INK}" stroke-width="3"/>'
                  f'<path d="M{dx - 16} 24 Q{dx - 16} 2 {dx} 2 Q{dx + 16} 2 {dx + 16} 24 Z" fill="{c}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    elif i == 2:  # outfall pipe with drip
        g += (f'<rect x="-30" y="-20" width="34" height="30" fill="{CONCRETE}" stroke="{INK}" stroke-width="3"/>'
              f'<circle cx="-4" cy="-5" r="11" fill="{INK}"/>'
              f'<path d="M8 2 C2 12 0 16 0 20 A8 8 0 0 0 16 20 C16 16 14 12 8 2 Z" fill="{BROWN_WATER}" stroke="{INK}" stroke-width="2.5"/>'
              f'<circle cx="20" cy="-14" r="12" fill="none" stroke="{INK}" stroke-width="3"/><path d="M28 -6 l10 10" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    elif i == 3:  # silt fence on slope
        g += (f'<path d="M-34 24 L34 -4 V24 Z" fill="{SOIL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
              f'<path d="M0 -26 V12 M16 -30 V6" stroke="#7A4A2A" stroke-width="4"/>'
              f'<path d="M-4 -22 L20 -26 V4 L-4 10 Z" fill="#2F3A46" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>')
    elif i == 4:  # rain garden
        g += (f'<path d="M-34 4 Q0 30 34 4 Z" fill="{AQUA}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
              f'<path d="M-36 4 H36" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'
              f'<path d="M-14 4 V-14 M-14 -8 q-8 -6 -6 -14 M-14 -6 q8 -6 8 -14 M14 4 V-12 M14 -6 q-8 -6 -6 -14" fill="none" stroke="{GREEN}" stroke-width="3.5" stroke-linecap="round"/>')
    else:  # broom
        g += (f'<path d="M22 -30 L-4 8" stroke="#7A4A2A" stroke-width="5" stroke-linecap="round"/>'
              f'<path d="M-18 4 L6 12 L0 28 L-28 20 Z" fill="{SUN}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    return g + "</g>"


def six_mcms() -> str:
    id_ = "six-minimum-control-measures"
    b = [_title("The six minimum control measures", "What every small MS4 stormwater management program must cover")]
    cw, ch, gx, gy = 360, 270, 30, 30
    x0, y0 = 40, 130
    for i, (name, l1, l2) in enumerate(_MCM):
        col, row = i % 3, i // 3
        x, y = x0 + col * (cw + gx), y0 + row * (ch + gy)
        b.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="20" fill="{_MCM_COLORS[i]}" stroke="{INK}" stroke-width="3"/>')
        b.append(_num(x + 34, y + 36, i + 1, PAPER))
        b.append(_mcm_icon(i, x + cw - 64, y + 64))
        words, lines, cur = name.split(), [], ""
        for wd in words:
            if len(cur) + len(wd) + 1 > 22 and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = f"{cur} {wd}".strip()
        lines.append(cur)
        b.append(_lines(x + 24, y + 128, lines, 24, 800, INK, gap=1.2))
        b.append(_lines(x + 24, y + 128 + len(lines) * 29 + 22, [l1, l2], 17, 500, MUTED))
    return _doc(id_, "The six minimum control measures",
                "Six numbered tiles: 1 public education and outreach, 2 public involvement and participation, "
                "3 illicit discharge detection and elimination, 4 construction site stormwater runoff control, "
                "5 post-construction stormwater management in new development and redevelopment, "
                "6 pollution prevention and good housekeeping for municipal operations.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: 40 CFR 122.34(b)(1)-(6)")


# --------------------------------------------------------------------------------------------
# 3. Silt fence: how it is installed and when to clean it


def silt_fence() -> str:
    id_ = "silt-fence-installation"
    wa = lambda d: _arrow(d, WATER, 5).replace('url(#ah)', 'url(#ahw)')
    ft = 70  # pixels per foot in the cross-section
    gy, fx = 470, 620  # ground level at the fence, fabric x
    b = [ARROW_DEFS, _title("Silt fence: installed to hold, cleaned before half full",
                            "Cross-section of a silt fence at the bottom of a disturbed slope (drawn to scale)")]
    b.append(_rain(80, 520, 130, 230, 14))
    b.append(f'<path d="M40 262 Q300 330 600 {gy} L1160 {gy + 4} V620 H40 Z" fill="{SOIL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    b.append(wa("M110 290 Q300 344 500 430"))
    b.append(_t(140, 262, "Sheet flow off bare soil", 19, 700))
    # trapped sediment and ponded water upslope of the fabric
    b.append(f'<path d="M430 {gy - 34} Q520 {gy - 30} {fx} {gy - 44} V{gy} L520 {gy - 18} Z" fill="{SOIL_DARK}"/>')
    b.append(f'<path d="M470 {gy - 36} Q540 {gy - 46} {fx} {gy - 86} V{gy - 44} Q520 {gy - 30} 470 {gy - 36} Z" fill="{BROWN_WATER}" opacity="0.85"/>')
    top = gy - 2 * ft
    b.append(f'<rect x="{fx}" y="{top}" width="7" height="{3 * ft}" fill="#2F3A46" stroke="{INK}" stroke-width="2"/>')
    px = fx + 9
    b.append(f'<rect x="{px}" y="{top - 6}" width="16" height="{4 * ft + 6}" fill="#8A5A34" stroke="{INK}" stroke-width="2.5"/>')
    for dx in (-36, -20, 44, 60):
        b.append(f'<path d="M{fx + dx - 7} {gy + 18} h14 M{fx + dx - 7} {gy + 32} h14" stroke="{INK}" stroke-width="2.5"/>')
    half = gy - ft
    b.append(f'<path d="M300 {half} H{fx}" stroke="{CORAL}" stroke-width="4" stroke-dasharray="12 8"/>')
    b.append(_t(fx - 12, top - 14, "Filter fabric on posts", 19, 800, INK, "end"))

    def dim(x, y1, y2, lines):
        return (f'<path d="M{x} {y1} V{y2} M{x - 10} {y1} H{x + 10} M{x - 10} {y2} H{x + 10}" stroke="{INK}" stroke-width="3"/>'
                + _lines(x + 18, (y1 + y2) / 2 - 8, lines, 18, 700))
    b.append(f'<path d="M{fx} {gy + ft} H690" stroke="{INK}" stroke-width="2" stroke-dasharray="4 6"/>')
    b.append(dim(700, gy, gy + ft, ["Fabric buried in a", "slit about 12 in deep,", "soil compacted on", "both sides"]))
    b.append(f'<path d="M{px + 16} {gy + 2 * ft} H950" stroke="{INK}" stroke-width="2" stroke-dasharray="4 6"/>')
    b.append(dim(960, gy, gy + 2 * ft, ["Posts driven about", "2 ft into the ground,", "about 5 ft apart"]))
    b.append(f'<rect x="60" y="{half + 60}" width="360" height="84" rx="12" fill="{PAPER}" stroke="{CORAL}" stroke-width="3"/>')
    b.append(_lines(78, half + 94, ["Remove sediment before it", "reaches half the fence height"], 19, 800))
    b.append(f'<path d="M300 {half + 60} V{half + 4}" stroke="{CORAL}" stroke-width="3"/>')
    # plan view inset
    ix, iy, iw, ih = 820, 130, 340, 250
    b.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" rx="16" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(ix + 18, iy + 34, "Seen from above", 20, 800))
    for yy in (70, 110, 150):
        b.append(f'<path d="M{ix + 20} {iy + yy} Q{ix + 170} {iy + yy - 12} {ix + iw - 20} {iy + yy}" fill="none" stroke="{MUTED}" stroke-width="1.5" stroke-dasharray="6 6"/>')
    b.append(_t(ix + iw - 22, iy + 62, "contours", 14, 600, MUTED, "end"))
    fy = iy + 180
    b.append(f'<path d="M{ix + 40} {fy - 56} Q{ix + 36} {fy} {ix + 80} {fy} H{ix + iw - 80} Q{ix + iw - 36} {fy} {ix + iw - 40} {fy - 56}" '
             f'fill="none" stroke="#2F3A46" stroke-width="7" stroke-linecap="round"/>')
    b.append(wa(f"M{ix + 170} {iy + 78} V{fy - 14}"))
    b.append(_t(ix + 18, iy + ih - 22, "On the contour, ends turned upslope", 17, 700))
    b.append(f'<rect x="40" y="640" width="1000" height="72" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_lines(58, 670, ["Keep the drainage area above any fence to about a quarter acre; water over the top in a normal rain",
                              "means it is too large. Silt fence is a last line of defense, so stabilize the soil first."], 17, 500))
    b.append(rainy_g(1110, 440, 1.0, "curious"))
    return _doc(id_, "Silt fence: installed to hold, cleaned before half full",
                "Cross-section of a silt fence at the bottom of a bare slope. Runoff carries sediment down the slope, where it "
                "ponds behind filter fabric. The fabric's bottom is buried in a slit about 12 inches deep with soil compacted on "
                "both sides, and support posts are driven about 2 feet into the ground, about 5 feet apart. A dashed line marks "
                "half the fence height: sediment must be removed before it reaches that line. An inset plan view shows the fence "
                "following the contour with both ends turned upslope.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: EPA Silt Fences fact sheet (2021); EPA 2022 CGP Part 2.2.3")


# --------------------------------------------------------------------------------------------
# 4. Outfall screening: what to look for


def outfall_indicators() -> str:
    id_ = "outfall-screening-indicators"
    b = [ARROW_DEFS, _title("Dry-weather outfall screening: what to look for",
                            "Visit at least 48 hours after the last rain that produced runoff. Any flow you find is probably not stormwater.")]
    b.append('<g transform="translate(330,0) scale(0.9,1) translate(-300,0)">')
    # scene: stream bank with headwall and pipe at left-center
    b.append(f'<rect x="300" y="130" width="600" height="440" rx="20" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<circle cx="840" cy="190" r="34" fill="{SUN}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M300 330 Q450 330 560 380 L900 380 V570 H300 Z" fill="{SOIL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    b.append(f'<path d="M300 300 Q450 300 560 360 L900 360 V384 L560 384 Q450 334 300 334 Z" fill="{LEAF}"/>')
    # headwall
    b.append(f'<rect x="420" y="300" width="160" height="150" fill="{CONCRETE}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<circle cx="500" cy="390" r="44" fill="#5B6B7C" stroke="{INK}" stroke-width="4"/>')
    b.append(f'<circle cx="500" cy="390" r="34" fill="#1F2B38"/>')
    # stain below pipe
    b.append(f'<path d="M470 434 Q468 470 480 520 L520 520 Q532 470 530 434 Z" fill="#B0763C" opacity="0.65"/>')
    # flow out
    b.append(f'<path d="M500 420 C500 460 540 480 600 500" fill="none" stroke="{BROWN_WATER}" stroke-width="14" stroke-linecap="round"/>')
    # pool / stream
    b.append(f'<path d="M560 490 Q700 470 900 490 V570 H520 Q520 510 560 490 Z" fill="#7FA88E" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M620 520 q10 -6 20 0 M700 530 q10 -6 20 0 M790 515 q10 -6 20 0" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>')
    # floatable bits
    b.append(f'<rect x="660" y="500" width="16" height="8" rx="2" fill="{PAPER}" stroke="{INK}" stroke-width="2" transform="rotate(-12 668 504)"/>')
    # abnormal vegetation tufts at the pool edge
    for x in (575, 840):
        b.append(f'<path d="M{x} 494 q-6 -20 -2 -34 M{x} 494 q4 -22 12 -30 M{x} 494 q10 -14 22 -16" fill="none" stroke="{GREEN}" stroke-width="4" stroke-linecap="round"/>')
    # benthic growth inside pipe lip
    b.append(f'<path d="M470 416 Q500 430 530 416" fill="none" stroke="#6FBF4A" stroke-width="6" stroke-linecap="round"/>')
    # crack in headwall (damage)
    b.append(f'<path d="M560 310 l-12 22 l10 14 l-14 26" fill="none" stroke="{INK}" stroke-width="3"/>')
    b.append(rainy_g(360, 520, 1.1, "curious"))
    b.append("</g>")
    # left column: flowing outfalls
    b.append(f'<rect x="30" y="130" width="282" height="440" rx="16" fill="#FFF6DC" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_lines(48, 166, ["If it is flowing,", "rate each one:"], 21, 800))
    for i, (h, d) in enumerate([("Odor", "sewage, sulfide, sour, gas"), ("Color", "brown, gray, yellow, green"),
                                ("Turbidity", "slightly cloudy to opaque"), ("Floatables", "sewage, suds, oil sheen")]):
        y = 246 + i * 76
        b.append(_t(48, y, h, 21, 800) + _t(48, y + 26, d, 17, 500, MUTED))
    b.append(_lines(48, 544, ["Rate 1 to 3. Trash doesn't count."], 16, 700, MUTED))
    # right column: any outfall
    b.append(f'<rect x="888" y="130" width="282" height="440" rx="16" fill="#DDF3E8" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_lines(906, 166, ["Flowing or not,", "look for:"], 21, 800))
    for i, (h, d) in enumerate([("Outfall damage", "spalling, cracking, corrosion"), ("Deposits and stains", "oily, flow line, paint"),
                                ("Abnormal vegetation", "excessive or inhibited"), ("Poor pool quality", "odor, color, suds, sheen, algae"),
                                ("Pipe benthic growth", "brown, orange or green")]):
        y = 236 + i * 62
        b.append(_t(906, y, h, 20, 800) + _t(906, y + 24, d, 16, 500, MUTED))
    # bottom
    b.append(f'<rect x="30" y="600" width="1140" height="96" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_lines(50, 632, ["Also record the background (date, crew, weather, rain in the last 24 and 48 hours), the outfall's ID,",
                              "location, material, shape and size, and for flowing outfalls an estimate of the flow rate and the",
                              "results of any field tests."], 17, 500))
    return _doc(id_, "Dry-weather outfall screening: what to look for",
                "A storm sewer outfall in a concrete headwall on a creek bank on a dry, sunny day, with flow coming out. "
                "The left panel lists indicators to rate for flowing outfalls: odor, color, turbidity and floatables (not trash), each rated "
                "1 to 3. The right panel lists indicators for any outfall, flowing or not: outfall damage, deposits and "
                "stains, abnormal vegetation, poor pool quality and pipe benthic growth.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: CWP/EPA IDDE Guidance Manual (2004), pp. 91, 103-109")


# --------------------------------------------------------------------------------------------
# 5. Outfall designations and next steps


def outfall_designations() -> str:
    id_ = "outfall-designations"
    rows = [
        ("Obvious discharge", "An illicit discharge so clear it doesn't need a sample to confirm",
         ["Stop the survey, track down the source", "and call the enforcement agency"], CORAL),
        ("Suspect discharge", "Flowing, with high severity on one or more physical indicators",
         ["Problem outfall: test it with indicator", "monitoring to find the flow type"], SUN),
        ("Potential discharge", "Flowing or not, with two or more physical indicators",
         ["Problem outfall: counts toward", "the reach's problem-outfall total"], "#8FD3FF"),
        ("Unlikely discharge", "Not flowing, with no physical indicators of an illicit discharge",
         ["Not counted as a problem outfall"], "#9ED9B8"),
    ]
    b = [ARROW_DEFS, _title("After the outfall visit: designate, then decide",
                            "Each outfall screened in dry weather gets one of four designations")]
    b.append(_t(330, 160, "What you saw", 20, 800, MUTED))
    b.append(_t(760, 160, "What it means", 20, 800, MUTED))
    for i, (name, saw, nxt, col) in enumerate(rows):
        y = 180 + i * 122
        b.append(f'<rect x="40" y="{y}" width="1120" height="104" rx="18" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>')
        b.append(f'<path d="M40 {y + 18} Q40 {y} 58 {y} H300 V{y + 104} H58 Q40 {y + 104} 40 {y + 86} Z" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        words = name.split()
        b.append(_lines(64, y + 46, words, 24, 800, INK, gap=1.15))
        # wrap "saw" text at ~38 chars
        sw, cur, lines = saw.split(), "", []
        for wd in sw:
            if len(cur) + len(wd) + 1 > 32 and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = f"{cur} {wd}".strip()
        lines.append(cur)
        b.append(_lines(330, y + 44 + (0 if len(lines) > 1 else 12), lines, 19, 600, INK))
        b.append(_arrow(f"M{690} {y + 52} H740"))
        b.append(_lines(760, y + 46 + (0 if len(nxt) > 1 else 12), nxt, 18, 800, INK))
    b.append(rainy_g(1120, 690, 0.9, "happy"))
    return _doc(id_, "After the outfall visit: designate, then decide",
                "Four rows. Obvious discharge: an illicit discharge so clear it needs no sample to confirm; stop the survey, "
                "track down the source and call the enforcement agency. Suspect discharge: flowing with high severity on one or "
                "more physical indicators; a problem outfall to test with indicator monitoring. Potential discharge: flowing or "
                "not, with two or more physical indicators; counts as a problem outfall. Unlikely discharge: not flowing, no "
                "physical indicators; not counted as a problem outfall.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: CWP/EPA IDDE Guidance Manual (2004), pp. 63, 98, 113-114")


# --------------------------------------------------------------------------------------------
# 6. The MS4 permit cycle


def ms4_permit_cycle() -> str:
    id_ = "ms4-permit-cycle"
    steps = [
        ("Permit", ["Coverage for a fixed term", "of up to 5 years"]),
        ("Written program", ["How you will meet each", "of the six measures"]),
        ("Do the work", ["Tasks, schedules and", "measurable requirements"]),
        ("Evaluate", ["Compliance, effectiveness,", "progress on goals"]),
        ("Keep records", ["At least 3 years,", "open to the public"]),
        ("Report", ["Each year in the first term,", "then years 2 and 4"]),
    ]
    cx, cy, r = 600, 418, 236
    import math
    b = [ARROW_DEFS, _title("The MS4 permit cycle", "What a small MS4 permit requires, step by step, every permit term")]
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{AQUA}" stroke-width="10" stroke-dasharray="2 22" stroke-linecap="round"/>')
    n = len(steps)
    pts = []
    for i in range(n):
        a = -math.pi / 2 + 2 * math.pi * i / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(n):
        a0 = -math.pi / 2 + 2 * math.pi * (i + 0.28) / n
        a1 = -math.pi / 2 + 2 * math.pi * (i + 0.72) / n
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        b.append(_arrow(f"M{x0:.0f} {y0:.0f} A{r} {r} 0 0 1 {x1:.0f} {y1:.0f}", INK, 5))
    fills = [SUN, SKY, "#E9FBF8", "#FFE3DC", "#EEF3F6", "#DDF3E8"]
    for i, ((name, lines), (x, y)) in enumerate(zip(steps, pts)):
        bw, bh = 270, 108
        bx, by = x - bw / 2, y - bh / 2
        b.append(f'<rect x="{bx:.0f}" y="{by:.0f}" width="{bw}" height="{bh}" rx="16" fill="{fills[i]}" stroke="{INK}" stroke-width="3"/>')
        b.append(_num(bx + 2, by + 2, i + 1, PAPER))
        b.append(_t(bx + 30, by + 36, name, 22, 800))
        b.append(_lines(bx + 18, by + 64, lines, 17, 500))
    b.append(rainy_g(cx, cy - 64, 1.5, "happy"))
    b.append(_lines(cx, cy + 6, ["Each report also", "lists changes made", "to the program"], 17, 700, INK, "middle"))
    return _doc(id_, "The MS4 permit cycle",
                "A loop of six steps. 1 Permit: coverage for a fixed term of up to 5 years. 2 Written program describing how "
                "each of the six minimum control measures will be met. 3 Do the work: tasks, schedules and measurable "
                "requirements. 4 Evaluate compliance, program effectiveness and progress on measurable goals. 5 Keep records "
                "for at least 3 years and make them available to the public. 6 Report: each year in the first permit term, "
                "then in years two and four of later terms unless the permitting authority requires more. In the center: each report "
                "also lists changes made to the program.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: 40 CFR 122.34(a), (b), (d); 40 CFR 122.46(a)")


# --------------------------------------------------------------------------------------------
# 7. Stabilization deadlines (EPA 2022 CGP)


def stabilization_deadlines() -> str:
    id_ = "stabilization-deadlines"
    b = [ARROW_DEFS, _title("When to stabilize exposed soil (EPA 2022 CGP)",
                            "Where EPA is the permitting authority. Your state's permit may set different deadlines.")]
    # timeline track
    y = 300
    b.append(f'<path d="M80 {y} H1120" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
    pts = [(140, "Work stops", ["Permanently, or for", "14 or more days"], SOIL),
           (470, "Start", ["Immediately: no later", "than the end of the", "next business day"], SUN),
           (900, "Finish", ["14 or 7 calendar days", "after you start", "(see the two cases below)"], LEAF)]
    for x, head, lines, col in pts:
        b.append(f'<circle cx="{x}" cy="{y}" r="30" fill="{col}" stroke="{INK}" stroke-width="4"/>')
        b.append(_t(x, y - 52, head, 26, 800, INK, "middle"))
        b.append(_lines(x, y + 66, lines, 18, 600, INK, "middle"))
    b.append(_arrow(f"M180 {y - 4} H420"))
    b.append(_arrow(f"M510 {y - 4} H850"))
    b.append(rainy_g(1100, 196, 1.0, "curious"))
    # two cases
    cases = [("5 acres or less disturbed at any one time", "Finish within 14 calendar days", "#DDF3E8"),
             ("More than 5 acres disturbed at any one time", "Finish within 7 calendar days", "#FFE3DC")]
    for i, (h, d, col) in enumerate(cases):
        x = 40 + i * 570
        b.append(f'<rect x="{x}" y="470" width="550" height="120" rx="18" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_t(x + 24, 512, h, 21, 800))
        b.append(_t(x + 24, 556, d, 26, 800, INK, family=DISPLAY))
    b.append(_lines(40, 630, ["Stabilization means seeding protected by erosion controls until vegetation is established, sodding,",
                              "mulching, erosion control blankets, hydromulch or gravel. Exceptions apply in arid, semi-arid and drought",
                              "areas and for unforeseen circumstances; check Part 2.2.14."], 17, 500, MUTED))
    return _doc(id_, "When to stabilize exposed soil (EPA 2022 CGP)",
                "A timeline. When work stops in an area permanently or for 14 or more days, start stabilizing immediately, "
                "meaning no later than the end of the next business day. Finish within 14 calendar days if 5 acres or less is "
                "disturbed at any one time, or within 7 calendar days if more than 5 acres is disturbed at once.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA 2022 CGP Part 2.2.14, pp. 16-18")


# --------------------------------------------------------------------------------------------
# 8. Construction exits and track-out


def construction_exit() -> str:
    id_ = "construction-exit-track-out"
    wa = lambda d: _arrow(d, WATER, 5).replace('url(#ah)', 'url(#ahw)')
    b = [ARROW_DEFS, _title("Construction exits and track-out",
                            "Seen from above: keep mud on the site, and clean up what gets out the same day")]
    # site area
    b.append(f'<rect x="40" y="130" width="560" height="440" rx="18" fill="{SOIL}" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(70, 170, "Construction site", 22, 800))
    # perimeter control along the site edge except the exit
    b.append(f'<path d="M600 160 V330 M600 450 V540" stroke="#2F3A46" stroke-width="8" stroke-dasharray="16 8"/>')
    # stabilized exit pad
    b.append(f'<rect x="420" y="330" width="180" height="120" fill="#B9C2CC" stroke="{INK}" stroke-width="3"/>')
    for i in range(36):
        cx, cy = 432 + (i % 9) * 19, 344 + (i // 9) * 26
        b.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="#8D99A6" stroke="{INK}" stroke-width="1.5"/>')
    b.append(_lines(70, 486, ["Stabilized exit (gray pad):", "stone over geotextile, or turf mats"], 17, 800))
    b.append(_arrow("M330 476 Q390 470 414 440", INK, 3))
    # road
    b.append(f'<rect x="600" y="130" width="140" height="440" fill="#7C8794" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M670 140 V560" stroke="{SUN}" stroke-width="5" stroke-dasharray="24 18"/>')
    b.append(_t(670, 600, "Paved road", 18, 800, INK, "middle"))
    # truck
    b.append(f'<g transform="translate(470,372)"><rect x="0" y="0" width="90" height="40" rx="6" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<rect x="90" y="6" width="34" height="28" rx="5" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<circle cx="20" cy="42" r="9" fill="{INK}"/><circle cx="70" cy="42" r="9" fill="{INK}"/><circle cx="108" cy="42" r="9" fill="{INK}"/></g>')
    # track-out smudges on road
    for (x, y) in ((620, 392), (640, 404), (662, 388), (690, 400), (712, 394)):
        b.append(f'<ellipse cx="{x}" cy="{y}" rx="10" ry="5" fill="{SOIL_DARK}"/>')
    # inlet with no-hose sign
    b.append(f'<rect x="704" y="470" width="30" height="40" fill="{INK}"/>')
    b.append(f'<path d="M690 440 L748 528 M748 440 L690 528" stroke="{CORAL}" stroke-width="6" stroke-linecap="round"/>')
    # rules panel
    rx = 780
    rules = [("1", "Use only the designated exits", ["Keep vehicles to the exit points", "you planned"]),
             ("2", "Stabilize every exit onto pavement", ["Stone over geotextile or filter", "fabric, or turf mats"]),
             ("3", "Add controls if mud still gets out", ["Wheel washing, rumble strips,", "rattle plates"]),
             ("4", "Remove track-out by end of day", ["Same business day, or the next one", "if it happens on a non-business day:", "sweep, shovel or vacuum"]),
             ("5", "Never hose or sweep it into drains", ["Not into an inlet, a drainage", "feature or a stream"])]
    y = 150
    for n, h, lines in rules:
        b.append(_num(rx + 18, y + 6, n))
        b.append(_t(rx + 48, y + 12, h, 19, 800))
        b.append(_lines(rx + 48, y + 38, lines, 16, 500, MUTED))
        y += 54 + len(lines) * 21
    b.append(rainy_g(1130, 680, 1.0, "happy"))
    return _doc(id_, "Construction exits and track-out",
                "Plan view of a construction site beside a paved road. A truck leaves over a stabilized exit pad of stone. "
                "Mud tracked onto the road is shown, and a storm drain inlet is crossed out to show sediment must never be hosed "
                "or swept into it. A list gives five rules: use only designated exits; stabilize every exit onto pavement with "
                "stone over geotextile or turf mats; add wheel washing, rumble strips or rattle plates if needed; remove "
                "track-out by the end of the same business day (or the next business day if it happens on a non-business day) "
                "by sweeping, shoveling or vacuuming; and never hose or sweep it into drains or waters.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA 2022 CGP Part 2.2.4, pp. 13-14")


# --------------------------------------------------------------------------------------------
# 9. Storm drain inlet protection


def inlet_protection() -> str:
    id_ = "inlet-protection"
    b = [ARROW_DEFS, _title("Storm drain inlet protection",
                            "Catch sediment before it enters an inlet that carries site runoff to a stream")]
    # cross-section of a drop inlet with protection
    b.append(f'<rect x="40" y="130" width="560" height="480" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    gy = 360
    b.append(f'<path d="M40 {gy} H250 V610 H40 Z M350 {gy} H600 V610 H350 Z" fill="{SOIL}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="250" y="{gy}" width="100" height="{610 - gy}" fill="#AEB8C2" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="240" y="{gy - 6}" width="120" height="10" fill="{INK}"/>')
    b.append(f'<path d="M350 520 H600" stroke="{INK}" stroke-width="26"/><path d="M350 520 H600" stroke="#AEB8C2" stroke-width="18"/>')
    b.append(_t(470, 560, "To the stream", 17, 700, INK, "middle"))
    # filter fabric frame around the inlet
    b.append(f'<path d="M226 {gy} V{gy - 70} M374 {gy} V{gy - 70}" stroke="#8A5A34" stroke-width="8"/>')
    b.append(f'<path d="M230 {gy - 66} V{gy} M370 {gy - 66} V{gy}" stroke="#2F3A46" stroke-width="5"/>')
    # sediment and water ponding outside
    b.append(f'<path d="M80 {gy} Q160 {gy - 26} 226 {gy - 30} V{gy} Z" fill="{SOIL_DARK}"/>')
    b.append(f'<path d="M110 {gy - 16} Q170 {gy - 50} 226 {gy - 56} V{gy - 30} Q160 {gy - 26} 110 {gy - 16} Z" fill="{BROWN_WATER}" opacity="0.85"/>')
    b.append(_arrow(f"M70 {gy - 70} Q140 {gy - 90} 200 {gy - 70}", WATER, 5).replace('url(#ah)', 'url(#ahw)'))
    b.append(_arrow(f"M300 {gy - 40} V{gy + 60}", WATER, 5).replace('url(#ah)', 'url(#ahw)'))
    b.append(_lines(70, 190, ["Muddy runoff ponds against the", "filter; cleaner water drops in"], 18, 700))
    b.append(_t(300, gy - 84, "Filter around the inlet", 17, 800, INK, "middle"))
    b.append(rainy_g(520, 220, 1.1, "curious"))
    # rules
    rx = 640
    rules = [("Install it", ["On every storm drain inlet that carries", "runoff from your site to a stream, if", "you have authority to access it"]),
             ("Unless it's already treated", ["Not needed for inlets that drain to a", "sediment basin, sediment trap or", "similarly effective control"]),
             ("Keep it working", ["Clean it, or remove and replace it, as", "sediment builds up, the filter clogs or", "performance drops"]),
             ("Clear sediment beside it", ["By the end of the same business day,", "or the next business day if same-day", "removal isn't feasible"])]
    y = 150
    for i, (h, lines) in enumerate(rules):
        b.append(f'<rect x="{rx}" y="{y}" width="520" height="{40 + len(lines) * 22}" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
        b.append(_num(rx + 4, y + 4, i + 1))
        b.append(_t(rx + 34, y + 30, h, 20, 800))
        b.append(_lines(rx + 34, y + 56, lines, 16, 500, MUTED))
        y += 60 + len(lines) * 22
    return _doc(id_, "Storm drain inlet protection",
                "Cross-section of a storm drain inlet with a filter fence around it. Muddy runoff ponds against the filter and "
                "drops its sediment; cleaner water enters the inlet and travels by pipe to a stream. Four rules: install "
                "protection on every inlet that carries site runoff to a receiving water if you have authority to access it; it "
                "is not needed for inlets that drain to a sediment basin, trap or similar control; clean or replace it as "
                "sediment builds up or it clogs; remove sediment beside it by the end of the same business day, or the next "
                "business day if same-day removal is not feasible.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA 2022 CGP Part 2.2.10, p. 15")


# --------------------------------------------------------------------------------------------
# 10. Erosion prevention vs sediment control


def erosion_vs_sediment() -> str:
    id_ = "erosion-vs-sediment-control"
    b = [ARROW_DEFS, _title("Erosion prevention first, sediment control as backup",
                            "Keep soil in place, then catch what moves anyway")]
    panels = [(40, "#DDF3E8", "Erosion prevention", "Keeps soil in place",
               ["Seeding protected until it grows", "Sod", "Mulch and hydromulch", "Erosion control blankets", "Gravel"]),
              (620, "#FFF6DC", "Sediment control", "Catches soil that already moved",
               ["Silt fence, compost filter socks, filter berms", "Gravel barriers", "Inlet protection", "Sediment basins", "Stabilized exits"])]
    for x, col, head, sub, items in panels:
        b.append(f'<rect x="{x}" y="130" width="540" height="480" rx="20" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_t(x + 28, 178, head, 28, 800, INK, family=DISPLAY))
        b.append(_t(x + 28, 210, sub, 19, 600, MUTED))
        # slope picture
        b.append(f'<path d="M{x + 30} 260 Q{x + 200} 280 {x + 380} 370 L{x + 510} 380 V420 H{x + 30} Z" fill="{SOIL}" stroke="{INK}" stroke-width="3"/>')
        for i, it in enumerate(items):
            b.append(f'<circle cx="{x + 42}" cy="{458 + i * 30}" r="6" fill="{INK}"/>' + _t(x + 58, 464 + i * 30, it, 18, 600))
    # left: grass tufts on slope; right: silt fence at toe with sediment
    for i in range(9):
        xx = 80 + i * 38
        yy = 266 + (i * 38) ** 1.25 / 18
        b.append(f'<path d="M{xx} {yy} q-4 -14 -2 -22 M{xx} {yy} q4 -14 10 -20" fill="none" stroke="{GREEN}" stroke-width="4" stroke-linecap="round"/>')
    b.append(f'<path d="M1040 300 V384" stroke="#2F3A46" stroke-width="8"/><path d="M930 372 Q990 362 1036 352 V384 Z" fill="{SOIL_DARK}"/>')
    b.append(_arrow("M700 280 Q820 300 930 352", BROWN_WATER, 6))
    b.append(rainy_g(1120, 672, 1.0, "happy"))
    b.append(_lines(40, 650, ["EPA calls silt fence a \u201clast line of defense\u201d: consider pairing it with a sediment basin or other primary control."], 18, 700))
    return _doc(id_, "Erosion prevention first, sediment control as backup",
                "Two panels. Erosion prevention keeps soil in place: seeding protected until it grows, sod, mulch and hydromulch, "
                "erosion control blankets, gravel; the slope is shown covered in grass. Sediment control catches soil that has "
                "already moved: silt fence, compost filter socks and filter berms, gravel barriers, inlet protection, sediment basins and stabilized exits; "
                "the slope is bare and a silt fence at the bottom holds back sediment.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: EPA 2022 CGP Part 2.2; EPA Silt Fences fact sheet (2021)")


# --------------------------------------------------------------------------------------------
# 11. Salt storage and handling


def salt_storage() -> str:
    id_ = "salt-storage"
    b = [ARROW_DEFS, _title("Storing road salt so it stays out of streams",
                            "Salt dissolves, so keeping it dry and contained is the main control")]
    # floodplain ground with stream
    b.append(f'<rect x="40" y="130" width="640" height="470" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M40 430 H460 Q520 430 560 500 H680 V600 H40 Z" fill="#9ED9B8" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M560 500 H680 V540 H560 Z" fill="{WATER}" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<path d="M480 482 H680" stroke="{CORAL}" stroke-width="3" stroke-dasharray="10 8"/>')
    b.append(_lines(580, 448, ["100-year", "floodplain"], 15, 800, CORAL))
    # dome shed
    b.append(f'<path d="M80 430 Q80 250 230 250 Q380 250 380 430 Z" fill="{PAPER}" stroke="{INK}" stroke-width="4"/>')
    b.append(f'<path d="M180 430 V350 H280 V430" fill="#6B7B8C" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M190 430 Q230 360 270 430 Z" fill="#F1F4F7" stroke="{INK}" stroke-width="2"/>')
    # wash pad + truck
    b.append(f'<rect x="390" y="420" width="80" height="14" fill="#B9C2CC" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<g transform="translate(392,384)"><rect x="0" y="0" width="50" height="32" rx="5" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<rect x="50" y="6" width="22" height="26" rx="4" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<circle cx="14" cy="34" r="7" fill="{INK}"/><circle cx="56" cy="34" r="7" fill="{INK}"/></g>')
    b.append(_lines(230, 230, ["Covered all year"], 18, 800, INK, "middle"))
    b.append(_lines(430, 458, ["Wash area"], 14, 800, INK, "middle"))
    b.append(rainy_g(620, 210, 1.0, "happy"))
    # rules
    rx = 710
    rules = [("Cover it all year", ["In a barn, dome, silo or other", "permanent structure"]),
             ("Build above the flood", ["Site storage outside the", "100-year floodplain"]),
             ("Clean up as you load", ["Put spilled salt back in the", "shed right away"]),
             ("Wash and capture", ["Wash spreaders after each use;", "capture, treat or reuse the water"]),
             ("Fix it off-season", ["Repair leaks, weak spots and", "corrosion in the building"])]
    y = 140
    for i, (h, lines) in enumerate(rules):
        b.append(_num(rx + 18, y + 6, i + 1))
        b.append(_t(rx + 48, y + 12, h, 20, 800))
        b.append(_lines(rx + 48, y + 38, lines, 16, 500, MUTED))
        y += 94
    b.append(_lines(40, 640, ["Salt use has led states, mostly in the Northeast and Midwest, to list thousands of miles of streams",
                              "and thousands of acres of lakes as threatened or impaired for chloride."], 17, 500, MUTED))
    return _doc(id_, "Storing road salt so it stays out of streams",
                "A covered salt dome on high ground with a wash area and a spreader truck beside it; a dashed line marks the "
                "100-year floodplain near a stream below. Five practices: cover salt all year in a permanent structure; site "
                "storage outside the 100-year floodplain; put salt spilled during loading back in the shed right away; wash "
                "spreaders after each use and capture, treat or reuse the wash water; repair leaks, weak spots and corrosion in "
                "the off-season.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA MS4 fact sheet, Deicing Material Application and Storage (2021)")


# --------------------------------------------------------------------------------------------
# 12. IDDE: tracing a discharge up the storm drain network


def idde_tracing() -> str:
    id_ = "idde-tracing-up-the-network"
    b = [ARROW_DEFS, _title("Tracing an illicit discharge up the storm drain",
                            "Check manholes until the flow is isolated between two of them")]
    b.append(f'<rect x="40" y="130" width="660" height="470" rx="18" fill="#EEF5EC" stroke="{INK}" stroke-width="2.5"/>')
    # creek on the left edge
    b.append(f'<path d="M40 148 Q40 130 58 130 H96 Q80 260 100 380 Q120 480 92 600 H58 Q40 600 40 582 Z" fill="{WATER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(50, 620 - 30, "Creek", 14, 800, PAPER))
    y = 420
    # trunk and branches
    b.append(f'<path d="M108 {y} H660" stroke="#7C8794" stroke-width="14" stroke-linecap="round"/>')
    b.append(f'<path d="M330 {y} V200 M660 {y} V560" stroke="#7C8794" stroke-width="9" stroke-linecap="round"/>')
    b.append(f'<path d="M96 {y - 14} h16 v28 h-16 z" fill="{INK}"/>')
    b.append(_t(118, y + 46, "Outfall", 17, 800))
    # house with the bad connection
    b.append(_house(470, 200, PAPER, CORAL, 0.8))
    b.append(f'<path d="M512 288 V{y - 14}" stroke="{BROWN_WATER}" stroke-width="7" stroke-dasharray="8 6"/>')
    b.append(_lines(560, 230, ["Wrong pipe:", "wash water into", "the storm drain"], 15, 700, INK))
    # manholes: dirty downstream of the connection, clean upstream
    mhs = [(210, y, True, 1), (330, y, True, 2), (450, y, True, 3), (570, y, False, 4), (330, 200, False, None), (660, 560, False, None), (660, y, False, None)]
    for x, yy, dirty, n in mhs:
        col = BROWN_WATER if dirty else "#8FD3FF"
        b.append(f'<circle cx="{x}" cy="{yy}" r="20" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        if n:
            b.append(_num(x, yy - 50, n))
    # flow arrows toward outfall
    for x in (300, 420, 540):
        b.append(_arrow(f"M{x} {y + 34} h-50", WATER, 4).replace('url(#ah)', 'url(#ahw)'))
    # isolated segment
    b.append(f'<rect x="440" y="{y - 40}" width="140" height="80" rx="14" fill="none" stroke="{CORAL}" stroke-width="4" stroke-dasharray="12 8"/>')
    b.append(_lines(400, 500, ["Discharge isolated between", "manholes 3 and 4"], 16, 800, CORAL))
    # legend
    b.append(f'<circle cx="150" cy="540" r="12" fill="{BROWN_WATER}" stroke="{INK}" stroke-width="2.5"/>' + _t(170, 546, "Indicators present", 15, 700))
    b.append(f'<circle cx="150" cy="572" r="12" fill="#8FD3FF" stroke="{INK}" stroke-width="2.5"/>' + _t(170, 578, "Clean", 15, 700))
    b.append(_t(150, 510, "Move up the trunk: 1, 2, 3, 4", 16, 800, MUTED))
    # approaches panel
    rx = 730
    b.append(_t(rx, 160, "Three ways to work the network", 21, 800))
    rows = [("Move up the trunk", ["Small outfall (under 36 in.), simple", "network. No advance prep: start", "as soon as you find the flow."]),
            ("Split into segments", ["Large outfall (over 36 in.), complex", "network, or traffic problems. Pick", "junction manholes from the map first."]),
            ("Move down from the top", ["Very large area (over one square", "mile) with many suspected problems.", "Needs advance prep."])]
    yy = 186
    for i, (h, lines) in enumerate(rows):
        b.append(f'<rect x="{rx}" y="{yy}" width="430" height="122" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
        b.append(_num(rx + 4, yy + 4, i + 1, AQUA))
        b.append(_t(rx + 34, yy + 32, h, 19, 800))
        b.append(_lines(rx + 34, yy + 58, lines, 15.5, 500, MUTED))
        yy += 136
    b.append(_lines(40, 640, ["All three need an accurate storm drain map; without one, dye can show which manholes connect.",
                              "Once the flow is isolated to one pipe segment, dye, smoke or video testing finds the exact connection."], 17, 500, MUTED))
    return _doc(id_, "Tracing an illicit discharge up the storm drain",
                "Plan view of a storm drain network draining to an outfall at a creek. Crews check manholes moving up the "
                "trunk from the outfall: manholes 1, 2 and 3 show indicators of the discharge and manhole 4 is clean, so the "
                "discharge is isolated between manholes 3 and 4, where a house's wash water pipe is wrongly connected. A panel "
                "lists three ways to work the network: move up the trunk for small outfalls under 36 inches and simple networks, "
                "with no advance preparation; split the network into segments for outfalls over 36 inches, complex networks or "
                "traffic problems; move down from the headwaters for very large areas over one square mile with many suspected "
                "problems.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: CWP IDDE Guidance Manual (2004), Ch. 13, pp. 147-149")


# --------------------------------------------------------------------------------------------
# 13. Spill response plan


def spill_response() -> str:
    id_ = "spill-response-plan"
    b = [ARROW_DEFS, _title("What a spill response plan covers",
                            "EPA's list for municipal facilities, sorted by when you need it")]
    cols = [("Before a spill", "#DDF3E8", ["Map where spills can happen:", "loading, storage, processing", "and waste areas", "", "Name who carries out the plan", "", "Keep spill supplies where staff", "can reach them, and in vehicles", "", "Line up a contractor for", "larger spills", "", "Train staff on the plan"]),
            ("During a spill", "#FFF6DC", ["Follow the safety steps for", "each kind of material", "", "Notify the right authorities:", "police, fire, hospitals, or the", "wastewater treatment plant", "", "Contain, divert, isolate and", "clean up the spill", "", "Use the listed safety and", "cleanup equipment"]),
            ("After a spill", "#FFE3DC", ["Dispose of contaminated", "materials properly", "", "Document the spill and", "the response", "", "On private property, recover", "cleanup costs from the", "responsible party", "", "Update the plan when", "procedures or sites change"])]
    for i, (h, col, lines) in enumerate(cols):
        x = 40 + i * 380
        b.append(f'<rect x="{x}" y="130" width="360" height="490" rx="20" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_num(x + 34, 170, i + 1))
        b.append(_t(x + 64, 178, h, 24, 800, INK, family=DISPLAY))
        yy = 222
        for ln in lines:
            if ln:
                b.append(_t(x + 28, yy, ln, 17.5, 600))
                yy += 25
            else:
                yy += 14
        if i < 2:
            b.append(_arrow(f"M{x + 352} 600 h34", INK, 4))
    b.append(rainy_g(1130, 680, 0.95, "curious"))
    b.append(_lines(40, 655, ["Keep the plan short and clear, check that staff understand it, and use inspection checklists and",
                              "response forms as records."], 17, 500, MUTED))
    return _doc(id_, "What a spill response plan covers",
                "Three columns. Before a spill: identify spill areas such as loading, storage, processing and waste areas; name "
                "who carries out the plan; keep spill supplies in accessible places and in staff vehicles; identify a contractor "
                "for larger spills; train staff. During a spill: follow safety measures for each kind of material; notify "
                "police, fire departments, hospitals or the treatment plant as appropriate; contain, divert, isolate and clean "
                "up the spill; use the listed equipment. After a spill: dispose of contaminated materials; document the spill "
                "and response; on private property recover cleanup costs from the responsible party; update the plan when "
                "procedures or sites change.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA MS4 fact sheet, Spill Response and Prevention (2021), pp. 1-2")


# --------------------------------------------------------------------------------------------
# 14. Storm drain system cleaning


def storm_drain_cleaning() -> str:
    id_ = "storm-drain-cleaning"
    b = [ARROW_DEFS, _title("Cleaning the storm drain system",
                            "Debris left in pipes and catch basins clogs them and washes out in the next storm")]
    # cross-section of a catch basin with sediment and a vacuum truck
    b.append(f'<rect x="40" y="130" width="560" height="490" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    gy = 330
    b.append(f'<path d="M40 {gy} H230 V620 H40 Z M330 {gy} H600 V620 H330 Z" fill="{SOIL}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="40" y="{gy - 14}" width="560" height="14" fill="#7C8794" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<rect x="230" y="{gy}" width="100" height="{620 - gy}" fill="#AEB8C2" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M232 500 Q280 470 328 500 V578 H232 Z" fill="{SOIL_DARK}"/>')
    b.append(f'<path d="M330 450 H600" stroke="{INK}" stroke-width="30"/><path d="M330 450 H600" stroke="#AEB8C2" stroke-width="22"/>')
    b.append(f'<path d="M420 458 q40 -10 80 0 v2 h-80 z" fill="{SOIL_DARK}"/>')
    for (x, y) in ((250, 488), (300, 480), (270, 470)):
        b.append(f'<rect x="{x}" y="{y}" width="14" height="8" rx="2" fill="{CORAL}" stroke="{INK}" stroke-width="1.5" transform="rotate(-20 {x} {y})"/>')
    b.append(_lines(350, 500, ["Sediment, trash and", "leaves build up"], 16, 700))
    # truck
    b.append(f'<g transform="translate(70,214)"><rect x="0" y="20" width="150" height="70" rx="8" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<rect x="150" y="40" width="54" height="50" rx="6" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<rect x="20" y="0" width="110" height="26" rx="10" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>'
             f'<circle cx="30" cy="94" r="12" fill="{INK}"/><circle cx="120" cy="94" r="12" fill="{INK}"/><circle cx="182" cy="94" r="12" fill="{INK}"/></g>')
    b.append(f'<path d="M200 230 Q270 200 280 300 V480" fill="none" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>')
    b.append(_t(110, 200, "Vactor truck", 17, 800))
    b.append(rainy_g(530, 220, 1.0, "curious"))
    # steps
    rx = 630
    steps = [("Map and prioritize first", ["Inventory drains; clean problem spots and", "busy or leafy areas more often"]),
             ("Clean dry first", ["Remove debris by hand, vacuum or shovel"]),
             ("Then wet", ["Jet and flush; vactor trucks for", "larger systems"]),
             ("Catch the rinse water", ["Contain and dispose of it; it may count", "as hazardous waste"]),
             ("Store and dispose of debris", ["Protect piles from wind, rain and runoff;", "follow waste rules"]),
             ("Write it down", ["Crew, place, date, equipment, structures", "cleaned and amount removed"])]
    y = 140
    for i, (h, lines) in enumerate(steps):
        b.append(_num(rx + 18, y + 6, i + 1))
        b.append(_t(rx + 48, y + 12, h, 19, 800))
        b.append(_lines(rx + 48, y + 36, lines, 15.5, 500, MUTED))
        y += 80
    b.append(_lines(40, 655, ["Example: Brighton, Colorado's guidelines call for cleaning the system every 5 years,", "about 20 percent of it each year."], 16, 500, MUTED))
    return _doc(id_, "Cleaning the storm drain system",
                "Cross-section of a catch basin and pipe holding sediment, trash and leaves, with a vacuum truck hose lowered into "
                "it. Six steps: map and inventory the system and prioritize problem areas; clean dry first by hand, vacuum or "
                "shovel; then clean wet by jetting and flushing, using vactor trucks for larger systems; contain and properly "
                "dispose of rinse water, which may qualify as hazardous waste; protect stored debris from wind, rain and runoff "
                "and dispose of it under waste rules; record the crew, location, date, equipment, structures cleaned and amount "
                "removed.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA MS4 fact sheet, Storm Drain System Cleaning (2021), pp. 1-2")


# --------------------------------------------------------------------------------------------
# 15. Bioretention cross-section


def bioretention_section() -> str:
    id_ = "bioretention-cross-section"
    b = [ARROW_DEFS, _title("Inside a bioretention cell",
                            "The parts to know, with typical depths for street planters (not to scale)")]
    b.append(f'<rect x="40" y="130" width="720" height="500" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    top, crest, surf = 262, 300, 340
    x0, x1 = 210, 640
    # surrounding soil
    b.append(f'<path d="M40 {top} H{x0} V600 H{x1} V{top} H760 V612 Q760 630 742 630 H58 Q40 630 40 612 Z" fill="#E2D2BC" stroke="{INK}" stroke-width="3"/>')
    # street and curb with curb cut
    b.append(f'<rect x="40" y="{top - 16}" width="150" height="16" fill="#7C8794" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<rect x="186" y="{top - 26}" width="24" height="26" fill="{CONCRETE}" stroke="{INK}" stroke-width="2"/>')
    b.append(_t(60, top - 30, "Street", 16, 800))
    b.append(_arrow(f"M80 {top - 50} Q160 {top - 60} 226 {surf - 46}", WATER, 5).replace('url(#ah)', 'url(#ahw)'))
    # layers inside the cell
    layers = [(surf, 14, "#7A4A2A"), (surf + 14, 190, "#5E4632"), (surf + 204, 16, "#D8C9A8"), (surf + 220, 40, "#9AA4AE")]
    for yy, h, col in layers:
        b.append(f'<rect x="{x0}" y="{yy}" width="{x1 - x0}" height="{h}" fill="{col}" stroke="{INK}" stroke-width="2"/>')
    for i in range(18):
        cx = x0 + 14 + i * 24
        b.append(f'<circle cx="{cx}" cy="{surf + 240}" r="8" fill="#C4CCD4" stroke="{INK}" stroke-width="1.2"/>')
    # underdrain
    b.append(f'<rect x="{x0 + 20}" y="{surf + 232}" width="{x1 - x0 - 40}" height="18" rx="9" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    for i in range(12):
        b.append(f'<circle cx="{x0 + 50 + i * 30}" cy="{surf + 241}" r="3" fill="{INK}"/>')
    # ponding water
    b.append(f'<rect x="{x0}" y="{crest}" width="{x1 - x0 - 40}" height="{surf - crest}" fill="{WATER}" opacity="0.55"/>')
    # stone forebay at the inlet
    for i in range(5):
        b.append(f'<circle cx="{x0 + 14 + i * 14}" cy="{surf - 6}" r="8" fill="#A4ADB6" stroke="{INK}" stroke-width="1.5"/>')
    # plants
    for cx in (330, 420, 510):
        b.append(f'<path d="M{cx} {surf} q-14 -40 -30 -56 M{cx} {surf} q0 -46 4 -66 M{cx} {surf} q14 -40 30 -52" fill="none" stroke="{GREEN}" stroke-width="5" stroke-linecap="round"/>')
        b.append(f'<path d="M{cx} {surf + 14} q-8 40 -20 70 M{cx} {surf + 14} q4 50 2 90 M{cx} {surf + 14} q10 40 24 64" fill="none" stroke="#D9C2A0" stroke-width="3" stroke-linecap="round"/>')
    # overflow riser to storm sewer
    b.append(f'<rect x="{x1 - 40}" y="{crest}" width="30" height="{surf + 260 - crest}" fill="{CONCRETE}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M{x1 - 40} {surf + 241} H{x1 - 10}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M{x1 - 10} {surf + 250} H760" stroke="{INK}" stroke-width="22"/><path d="M{x1 - 10} {surf + 250} H760" stroke="{CONCRETE}" stroke-width="15"/>')
    b.append(_t(752, surf + 282, "To storm sewer", 15, 700, INK, "end"))
    # dimension brackets (left side inside the cell)
    def dim(x, y_a, y_b, label, sub=""):
        out = f'<path d="M{x} {y_a} V{y_b} M{x - 8} {y_a} h16 M{x - 8} {y_b} h16" stroke="{CORAL}" stroke-width="3"/>'
        out += _t(x - 14, (y_a + y_b) / 2 + 6, label, 15, 800, INK, "end")
        if sub:
            out += _t(x - 14, (y_a + y_b) / 2 + 24, sub, 13, 600, INK, "end")
        return out
    b.append(dim(196, top, crest, "Freeboard 2-6 in."))
    b.append(dim(196, crest, surf, "Ponding 6-12 in.", "18 in. max"))
    b.append(dim(196, surf + 14, surf + 204, "Soil media 2-4 ft"))
    b.append(dim(196, surf + 204, surf + 220, "Choker 3 in.+", ""))
    b.append(_t(x0 + 50, top + 22, "Overflow level", 14, 800, INK))
    b.append(f'<path d="M{x0} {crest} H{x1 - 40}" stroke="{INK}" stroke-width="2" stroke-dasharray="6 6"/>')
    # parts list
    rx = 790
    parts = [("Inflow and pretreatment", "Curb cut; stone forebay slows flow and catches grit"),
             ("Ponding area", "Stores runoff on the surface before it soaks in"),
             ("Mulch", "Holds water, traps pollutants, blocks weeds"),
             ("Plants", "Slow runoff, help infiltration, take up nutrients"),
             ("Bioretention soil media", "Filters runoff; most solids and metals stop in the top 2-8 in."),
             ("Choker layer", "Sand and gravel that keeps media out of the stone"),
             ("Stone layer and underdrain", "Perforated pipe for soils that drain poorly"),
             ("Overflow", "Lets big storms bypass safely")]
    y = 150
    for i, (h, d) in enumerate(parts):
        b.append(_num(rx + 14, y + 4, i + 1, AQUA))
        b.append(_t(rx + 42, y + 10, h, 16.5, 800))
        words, line, out = d.split(), "", []
        for w in words:
            if len(line) + len(w) > 42:
                out.append(line); line = w
            else:
                line = (line + " " + w).strip()
        out.append(line)
        b.append(_lines(rx + 42, y + 30, out, 13.5, 500, MUTED))
        y += 24 + len(out) * 18 + 16
    b.append(_lines(40, 662, ["Depths are EPA's typical ranges for street planters and boxes;", "your local manual sets the actual values."], 16, 500, MUTED))
    return _doc(id_, "Inside a bioretention cell",
                "Cross-section of a bioretention cell beside a street. Runoff enters through a curb cut over a stone forebay and "
                "ponds on the surface above mulch and plants. Below are bioretention soil media, a thin choker layer, and a stone "
                "layer with a perforated underdrain. An overflow riser sets the maximum ponding level and connects to a pipe to "
                "the storm sewer. Typical depths for street planters: freeboard 2 to 6 inches, ponding 6 to 12 inches (18 "
                "maximum), soil media 2 to 4 feet, choker at least 3 inches.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA Bioretention Design Handbook (2023), pp. 2-2 to 2-4, 5-3")


# --------------------------------------------------------------------------------------------
# 16. EPA CGP inspection schedules


def cgp_inspections() -> str:
    id_ = "cgp-inspection-schedule"
    b = [ARROW_DEFS, _title("How often to inspect a construction site (EPA 2022 CGP)",
                            "Pick one standard schedule; some sites must inspect more, some may inspect less")]
    # two-week strips
    days = 14
    x0, cw = 300, 60
    def strip(y, label, sub, marks, rain):
        out = _t(40, y + 26, label, 20, 800) + _t(40, y + 52, sub, 15, 500, MUTED)
        for d in range(days):
            x = x0 + d * cw
            out += f'<rect x="{x}" y="{y}" width="{cw - 6}" height="60" rx="8" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>'
            out += _t(x + (cw - 6) / 2, y + 18, f"Day {d + 1}", 11, 700, MUTED, "middle")
        for d in rain:
            x = x0 + d * cw
            out += _rain(x + 8, x + cw - 14, y + 24, y + 40, 4)
        for d, kind in marks:
            x = x0 + d * cw + (cw - 6) / 2
            col = SUN if kind == "routine" else AQUA
            out += f'<circle cx="{x}" cy="{y + 42}" r="13" fill="{col}" stroke="{INK}" stroke-width="2.5"/>'
            out += f'<path d="M{x - 6} {y + 42} l4 5 l8 -10" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>'
        return out
    b.append(_t(40, 150, "The two standard schedules (Part 4.2)", 21, 800, INK))
    b.append(strip(170, "Option A", "At least every 7 days", [(0, "routine"), (7, "routine")], [4]))
    b.append(strip(262, "Option B", "Every 14 days + after storms", [(0, "routine"), (5, "storm")], [4]))
    b.append(_lines(x0, 352, ["Rain on day 5 reached 0.25 in. in 24 hours, so Option B adds an inspection within 24 hours.",
                              "Snowmelt from 3.25 in. or more of snow in 24 hours triggers one too. Option A needs no storm inspection."], 15, 600, INK))
    b.append(f'<circle cx="{x0 + 640}" cy="142" r="10" fill="{SUN}" stroke="{INK}" stroke-width="2"/>' + _t(x0 + 656, 147, "Routine", 14, 700))
    b.append(f'<circle cx="{x0 + 740}" cy="142" r="10" fill="{AQUA}" stroke="{INK}" stroke-width="2"/>' + _t(x0 + 756, 147, "Storm inspection", 14, 700))
    # more / less boxes
    boxes = [("Inspect more (Part 4.3)", "#FFE3DC",
              ["Parts that drain to sediment- or nutrient-", "impaired waters, or Tier 2, 2.5 or 3 waters:", "every 7 days AND within 24 hours of a", "0.25 in. storm or 3.25 in. snowmelt"]),
             ("Inspect less (Part 4.4)", "#DDF3E8",
              ["Stabilized areas: twice in the first month,", "then monthly", "Arid areas in the dry season: monthly", "plus after storms", "Frozen sites: may pause, if conditions met"])]
    for i, (h, col, lines) in enumerate(boxes):
        x = 40 + i * 570
        b.append(f'<rect x="{x}" y="410" width="550" height="200" rx="18" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_t(x + 24, 448, h, 22, 800, INK, family=DISPLAY))
        b.append(_lines(x + 24, 484, lines, 17, 600))
    b.append(_lines(40, 646, ["“Within 24 hours” is a continuous 24 hours; if it falls entirely outside working hours, inspect by the end of the",
                              "next business day. Measure rain with an on-site gauge or a representative weather station."], 16, 500, MUTED))
    return _doc(id_, "How often to inspect a construction site (EPA 2022 CGP)",
                "Two 14-day strips compare the standard schedules. Option A: inspect at least every 7 days. Option B: inspect "
                "every 14 days and within 24 hours of a storm producing 0.25 inches of rain in 24 hours, or snowmelt from 3.25 "
                "inches or more of snow. A red box: parts of a site discharging to sediment- or nutrient-impaired waters or Tier "
                "2, 2.5 or 3 waters must inspect every 7 days and within 24 hours of such a storm. A green box: stabilized areas "
                "may drop to twice in the first month then monthly; arid areas in the dry season to monthly plus after storms; "
                "frozen sites may pause if conditions are met.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA 2022 CGP Parts 4.2-4.4, pp. 30-33")


# --------------------------------------------------------------------------------------------
# 17. Permeable pavement layers


def permeable_pavement() -> str:
    id_ = "permeable-pavement-layers"
    b = [ARROW_DEFS, _title("Permeable pavement, layer by layer",
                            "Rain soaks through the surface and is stored in stone below (not to scale)")]
    x0, x1 = 60, 620
    b.append(_rain(120, 560, 130, 190, 20))
    layers = [("Permeable surface", 210, 44, "#6E7884", ["Porous asphalt 2-4 in.; pervious concrete", "4-8 in.; pavers 3 1/8 in. (vehicles)"]),
              ("Choker or bedding course", 254, 22, "#B9C2CC", ["1-2 in. of small, uniform stone", "for a level bed"]),
              ("Filter course or base reservoir", 276, 44, "#9AA4AE", ["Typically 3-4 in. (e.g. No. 57 stone);", "transition layer, adds storage"]),
              ("Subbase reservoir", 320, 170, "#7F8A96", ["Main storage and support; often 4 in.", "minimum, can exceed 24 in."]),
              ("Subgrade (native soil)", 490, 110, "#C9A27A", ["Do not compact it: its infiltration", "rate sets how much water soaks out"])]
    for i, (h, y, hh, col, lines) in enumerate(layers):
        b.append(f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="{hh}" fill="{col}" stroke="{INK}" stroke-width="2.5"/>')
    # surface texture: pavers on right third
    for i in range(7):
        b.append(f'<rect x="{x0 + 392 + i * 24}" y="212" width="20" height="40" fill="#8E98A3" stroke="{INK}" stroke-width="1.2"/>')
    for i in range(40):
        cx = x0 + 10 + (i * 37) % (x1 - x0 - 20)
        cy = 330 + (i * 53) % 150
        b.append(f'<circle cx="{cx}" cy="{cy}" r="{9 + i % 4}" fill="#A9B2BC" stroke="{INK}" stroke-width="1.2"/>')
    # stored water band
    b.append(f'<rect x="{x0}" y="420" width="{x1 - x0}" height="70" fill="{WATER}" opacity="0.35"/>')
    b.append(_t(x0 + 20, 446, "Stored water", 16, 800, INK))
    # underdrain optional
    b.append(f'<rect x="{x0 + 30}" y="458" width="{x1 - x0 - 60}" height="18" rx="9" fill="{PAPER}" stroke="{INK}" stroke-width="2" stroke-dasharray="6 4"/>')
    b.append(_t(x0 + 300, 472, "Underdrain (optional, for poorly draining soils)", 13, 700, INK, "middle"))
    for xx in (180, 340, 500):
        b.append(_arrow(f"M{xx} 194 V560", WATER, 4).replace('url(#ah)', 'url(#ahw)'))
    b.append(_t(x0 + 392, 204, "Pavers", 13, 700, INK))
    # labels on the right
    rx = 650
    ys = [176, 250, 318, 404, 545]
    for (h, y, hh, col, lines), ly in zip(layers, ys):
        b.append(f'<path d="M{x1} {y + hh / 2} H{rx - 30} L{rx - 8} {ly - 9}" fill="none" stroke="{INK}" stroke-width="2"/>')
        b.append(_t(rx, ly - 4, h, 17, 800))
        b.append(_lines(rx, ly + 16, lines, 14, 500, MUTED))
    # maintenance strip
    b.append(f'<rect x="40" y="620" width="1120" height="60" rx="14" fill="#FFF6DC" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_lines(60, 646, ["Clogging is the main maintenance issue. Keep sediment off it: don't use sand on snow or ice, divert runoff from",
                              "disturbed areas until they're stabilized, remove fines periodically, and don't site it where hazardous materials are handled."], 15, 600))
    return _doc(id_, "Permeable pavement, layer by layer",
                "Cross-section of permeable pavement with rain passing through. From top: permeable surface (porous asphalt 2 to "
                "4 inches, pervious concrete 4 to 8 inches, or pavers about 3 1/8 inches thick for vehicles); choker or bedding "
                "course 1 to 2 inches; filter course or base reservoir typically 3 to 4 inches; subbase reservoir, the main "
                "storage layer, often at least 4 inches and sometimes over 24; and the uncompacted subgrade soil. An optional "
                "underdrain sits in the subbase. A note lists maintenance points to prevent clogging.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA Permeable Pavements fact sheet (2021), pp. 1-4")


# --------------------------------------------------------------------------------------------
# 18. Vehicle wash water


def vehicle_washing() -> str:
    id_ = "vehicle-wash-water"
    b = [ARROW_DEFS, _title("Where fleet wash water should go",
                            "Wash water carries sediment, detergents, oil, grease and metals: keep it out of storm drains")]
    b.append(f'<rect x="40" y="130" width="700" height="480" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    gy = 420
    b.append(f'<rect x="40" y="{gy}" width="700" height="190" fill="#B89B7C" stroke="{INK}" stroke-width="2"/>')
    # roof over wash pad
    b.append(f'<path d="M90 200 H470 L450 176 H110 Z" fill="{CORAL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    b.append(f'<path d="M110 200 V{gy} M450 200 V{gy}" stroke="{INK}" stroke-width="6"/>')
    # sloped pad with berm
    b.append(f'<path d="M80 {gy} L460 {gy} L460 {gy - 14} L270 {gy - 2} L80 {gy - 14} Z" fill="{CONCRETE}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M72 {gy} q8 -22 16 0 M452 {gy} q8 -22 16 0" fill="{CONCRETE}" stroke="{INK}" stroke-width="2.5"/>')
    # truck
    b.append(f'<g transform="translate(160,{gy - 96})"><rect x="0" y="10" width="140" height="62" rx="8" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<rect x="140" y="28" width="54" height="44" rx="6" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<circle cx="30" cy="78" r="12" fill="{INK}"/><circle cx="160" cy="78" r="12" fill="{INK}"/></g>')
    # sump and pipes
    b.append(f'<rect x="254" y="{gy}" width="32" height="50" fill="#7C8794" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M286 {gy + 40} H380" stroke="{INK}" stroke-width="12"/><path d="M286 {gy + 40} H380" stroke="#8FD3FF" stroke-width="6"/>')
    b.append(f'<rect x="380" y="{gy + 16}" width="110" height="56" rx="8" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_lines(435, gy + 40, ["Oil/water", "separator"], 13, 800, INK, "middle"))
    b.append(f'<path d="M490 {gy + 44} H600" stroke="{INK}" stroke-width="12"/><path d="M490 {gy + 44} H600" stroke="#8FD3FF" stroke-width="6"/>')
    b.append(_lines(606, gy + 40, ["To sanitary sewer", "(with permission),", "holding tank or", "recycling"], 13, 800))
    b.append(_t(240, gy + 76, "Sump", 14, 800, INK, "end"))
    # storm drain crossed out
    b.append(f'<rect x="580" y="{gy - 12}" width="60" height="12" fill="{INK}"/>')
    b.append(_lines(560, gy - 78, ["Storm drain:", "stencil “wash in", "wash area only”"], 13, 800))
    b.append(f'<path d="M570 {gy - 30} l80 30 M650 {gy - 30} l-80 30" stroke="{CORAL}" stroke-width="5" stroke-linecap="round"/>')
    b.append(_t(124, 228, "Covered when not in use", 14, 800))
    b.append(_t(60, gy + 120, "Wash pad: paved, sloped to a sump; berms keep water in", 14, 700, INK))
    b.append(rainy_g(640, 230, 1.0, "happy"))
    # practices
    rx = 770
    tips = [("Wash only in the wash area", ["Mark it clearly; it collects and", "holds the water"]),
            ("Skip detergents when you can", ["Otherwise use phosphate-free,", "biodegradable soap; a high-", "pressure nozzle helps"]),
            ("Keep a spill kit there", ["Mount it near the rack with", "instructions"]),
            ("Washing in the field?", ["Small job: berm it and use a", "wet/dry vacuum. Bigger: berms", "and a vacuum truck"]),
            ("Inspect and train", ["Clean the pad and sump, check", "for leaks or overspray, refresh", "staff training"])]
    y = 150
    for i, (h, lines) in enumerate(tips):
        b.append(_num(rx + 16, y + 4, i + 1))
        b.append(_t(rx + 44, y + 10, h, 17, 800))
        b.append(_lines(rx + 44, y + 32, lines, 14, 500, MUTED))
        y += 34 + len(lines) * 19 + 10
    return _doc(id_, "Where fleet wash water should go",
                "A covered, paved wash pad sloped to a sump, with berms at the edges. Wash water flows from the sump through an "
                "oil/water separator to the sanitary sewer with permission, a holding tank or a recycling system. A nearby storm "
                "drain is crossed out and stenciled to remind staff to wash only in the wash area. Practices: wash only in the "
                "marked wash area; avoid detergents or use phosphate-free biodegradable soap and a high-pressure nozzle; mount "
                "a spill kit near the rack; in the field, berm the area and use a wet/dry vacuum or vacuum truck; inspect the "
                "pad, sump and surroundings and train staff.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA MS4 fact sheet, Municipal Vehicle and Equipment Washing (2021), pp. 1-3")


# --------------------------------------------------------------------------------------------
# 19. Outreach strategy steps


def outreach_steps() -> str:
    id_ = "outreach-strategy-steps"
    b = [ARROW_DEFS, _title("Building a stormwater outreach campaign",
                            "EPA's steps for reaching residents and businesses, with a lawn-fertilizer example")]
    steps = [("Set goals and objectives", "Goal: cut fertilizer use to curb algae.", "Objective: mail and canvass owners about alternatives."),
             ("Understand your audience", "What they care about, whom they trust,", "how they get news, what they know."),
             ("Find barriers and benefits", "Pet waste: people know, but it's a hassle.", "Fix: a pet waste station with signs."),
             ("Write clear messages", "Ask for one specific action, like a soil", "test before fertilizing; skip jargon."),
             ("Pick formats and go to people", "Short, visual, mobile-friendly; events,", "groups, social media; mind language."),
             ("Measure and refine", "Count reach (views, handouts) AND", "outcomes (water quality); fix what fails.")]
    cx, cy, rad = 420, 400, 210
    import math
    pos = []
    for i in range(6):
        a = -math.pi / 2 + i * math.pi / 3
        pos.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="none" stroke="{AQUA}" stroke-width="6" stroke-dasharray="2 14" stroke-linecap="round"/>')
    b.append(rainy_g(cx, cy + 40, 1.3, "happy"))
    b.append(_t(cx, cy - 50, "Repeat", 20, 800, MUTED, "middle"))
    for i, (x, y) in enumerate(pos):
        b.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="44" fill="{[SUN, AQUA, CORAL, LEAF, SUN, AQUA][i]}" stroke="{INK}" stroke-width="3"/>')
        b.append(_t(x, y + 11, str(i + 1), 32, 800, INK, "middle", family=DISPLAY))
    # list on right
    rx = 720
    y = 150
    for i, (h, l1, l2) in enumerate(steps):
        b.append(_num(rx + 16, y + 4, i + 1))
        b.append(_t(rx + 44, y + 10, h, 18, 800))
        b.append(_lines(rx + 44, y + 32, [l1, l2], 14, 500, MUTED))
        y += 82
    return _doc(id_, "Building a stormwater outreach campaign",
                "A six-step cycle. 1, set goals and objectives (for example, reduce fertilizer use to curb algal blooms, by "
                "mailing and canvassing property owners). 2, understand your audience: what they care about, whom they trust, "
                "how they like to get information and what they already know. 3, find barriers and benefits (dog owners may "
                "know to pick up waste but find it inconvenient; a pet waste station helps). 4, write clear messages that ask "
                "for a specific action. 5, choose formats and take messages to where people are. 6, measure reach and outcomes "
                "and refine.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA fact sheet, Developing Outreach Strategies for Residents and Businesses (2023), pp. 1-3")


# --------------------------------------------------------------------------------------------
# 20. Concrete washout


def concrete_washout() -> str:
    id_ = "concrete-washout"
    b = [ARROW_DEFS, _title("Concrete and paint washout",
                            "Catch the wash water; never let it reach a drain or soak into the ground")]
    b.append(f'<rect x="40" y="130" width="680" height="480" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    gy = 400
    b.append(f'<path d="M40 {gy} H720 V610 H40 Z" fill="#C9A27A" stroke="{INK}" stroke-width="2.5"/>')
    # lined pit
    b.append(f'<path d="M150 {gy} L180 {gy + 110} H400 L430 {gy} Z" fill="#2F3A46" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M160 {gy + 6} L186 {gy + 102} H394 L420 {gy + 6}" fill="none" stroke="#5E6B78" stroke-width="5"/>')
    b.append(f'<path d="M188 {gy + 40} H392 L394 {gy + 100} H186 Z" fill="#A9B1B8"/>')
    b.append(f'<path d="M120 {gy} h340" stroke="{INK}" stroke-width="4"/>')
    b.append(_lines(290, gy + 140, ["Leak-proof, lined pit (or container),", "sized so it can't overflow, even in rain"], 15, 800, INK, "middle"))
    # truck chute
    b.append(f'<g transform="translate(70,{gy - 150})"><rect x="0" y="40" width="170" height="80" rx="10" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
             f'<ellipse cx="90" cy="34" rx="70" ry="40" fill="#E9EDF1" stroke="{INK}" stroke-width="3"/>'
             f'<circle cx="34" cy="126" r="16" fill="{INK}"/><circle cx="140" cy="126" r="16" fill="{INK}"/></g>')
    b.append(f'<path d="M230 {gy - 90} L300 {gy + 20}" stroke="#7C8794" stroke-width="12" stroke-linecap="round"/>')
    b.append(_arrow(f"M302 {gy + 24} V{gy + 50}", "#7C8794", 5))
    # inlet and stream crossed out, far away
    b.append(f'<rect x="520" y="{gy - 10}" width="60" height="12" fill="{INK}"/>')
    b.append(f'<path d="M620 {gy} Q660 {gy + 30} 720 {gy + 20} V{gy + 60} Q660 {gy + 70} 620 {gy + 40} Z" fill="{WATER}" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<path d="M510 {gy - 40} l80 50 M590 {gy - 40} l-80 50" stroke="{CORAL}" stroke-width="5" stroke-linecap="round"/>')
    b.append(_lines(520, gy - 64, ["Inlets, ditches,", "streams"], 15, 800))
    b.append(f'<path d="M440 {gy - 120} H600" stroke="{INK}" stroke-width="3" stroke-dasharray="8 6" marker-end="url(#ah)"/>')
    b.append(_t(520, gy - 130, "As far away as possible", 15, 800, INK, "middle"))
    b.append(rainy_g(640, 210, 1.0, "curious"))
    # rules
    rx = 750
    rules = [("Contain the wash water", ["Leak-proof container or lined pit", "that can't overflow"]),
             ("Never into drains or water", ["Not into inlets, drainage features", "or receiving waters"]),
             ("Never onto the ground", ["No dumping and no letting it", "soak in"]),
             ("Dispose of it properly", ["Follow state, tribal or local rules;", "hardened concrete goes out with", "other construction waste"]),
             ("Use one designated spot", ["Far from waters, drainage features", "and inlets; wash out only there"])]
    y = 150
    for i, (h, lines) in enumerate(rules):
        b.append(_num(rx + 16, y + 4, i + 1))
        b.append(_t(rx + 44, y + 10, h, 17, 800))
        b.append(_lines(rx + 44, y + 32, lines, 14, 500, MUTED))
        y += 34 + len(lines) * 19 + 12
    b.append(_lines(40, 648, ["Applies to washing tools and containers used for concrete, stucco, paint, form release oils and curing compounds."], 16, 500, MUTED))
    return _doc(id_, "Concrete and paint washout",
                "A concrete truck's chute drains into a leak-proof, lined washout pit dug into the ground. A storm drain inlet "
                "and a stream are crossed out, with an arrow showing the washout should be as far from them as possible. Rules: "
                "direct wash water into a leak-proof container or lined pit sized so it can't overflow; never let liquid "
                "washout enter inlets, drainage features or waters; never dump it on the ground or let it infiltrate; dispose "
                "of it under state, tribal or local rules, with hardened concrete handled like other construction waste; and "
                "use a designated washout area far from waters, drainage features and inlets.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA 2022 CGP Part 2.3.4, p. 23")


# --------------------------------------------------------------------------------------------
# 21. Construction dewatering


def dewatering() -> str:
    id_ = "construction-dewatering"
    b = [ARROW_DEFS, _title("Pumping water out of an excavation",
                            "Dewatering water must be treated before it leaves the site (EPA 2022 CGP)")]
    b.append(f'<rect x="40" y="130" width="700" height="440" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    gy = 330
    # ground with trench at left, vegetated flat area center-right
    b.append(f'<path d="M40 {gy} H110 V470 H250 V{gy} H740 V570 H40 Z" fill="#C9A27A" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<rect x="112" y="420" width="136" height="48" fill="{BROWN_WATER}"/>')
    b.append(_t(180, 500, "Trench", 15, 800, INK, "middle"))
    # pump and hose
    b.append(f'<rect x="268" y="{gy - 40}" width="50" height="40" rx="6" fill="{SUN}" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(293, gy - 50, "Pump", 14, 800, INK, "middle"))
    b.append(f'<path d="M150 440 V{gy - 20} H268" fill="none" stroke="{INK}" stroke-width="7"/>')
    b.append(f'<path d="M318 {gy - 20} H400" fill="none" stroke="{INK}" stroke-width="7"/>')
    # filter bag on stone pad over grass
    b.append(f'<rect x="380" y="{gy - 8}" width="200" height="8" fill="#A4ADB6" stroke="{INK}" stroke-width="1.5"/>')
    b.append(f'<path d="M400 {gy - 8} Q400 {gy - 60} 480 {gy - 60} Q560 {gy - 60} 560 {gy - 8} Z" fill="#8E7B5E" stroke="{INK}" stroke-width="3"/>')
    b.append(_lines(480, gy - 84, ["Filter bag on a stable,", "flat surface"], 14, 800, INK, "middle"))
    # grass upland
    for i in range(14):
        xx = 590 + i * 10
        b.append(f'<path d="M{xx} {gy} q-2 -14 -6 -20 M{xx} {gy} q2 -14 6 -18" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linecap="round"/>')
    b.append(_arrow(f"M570 {gy - 6} H700", WATER, 5).replace('url(#ah)', 'url(#ahw)'))
    b.append(_lines(640, gy + 30, ["Clear water spreads", "over vegetated upland", "before it discharges"], 14, 800, INK, "middle"))
    b.append(rainy_g(160, 220, 1.0, "curious"))
    # check box: what the discharge must not show
    b.append(f'<rect x="300" y="420" width="420" height="130" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(320, 450, "The discharge must not have:", 17, 800))
    b.append(_lines(330, 478, ["✖  Visual turbidity: a plume, cloudy or opaque water", "✖  Floating solids or foam", "✖  A sheen or oily deposits in the receiving water"], 15, 600, INK))
    # rules
    rx = 770
    rules = [("Treat it first", ["Through a sediment trap, basin or", "pumped filter bag"]),
             ("Oil? Add a separator", ["Oil-water separator or cartridge", "filter if oil is expected"]),
             ("Discharge onto stable ground", ["Grass, clean stone or geotextile;", "no filter bags on steep slopes;", "dissipate velocity"]),
             ("Never treat in a stream", ["Receiving waters can't be part", "of the treatment area"]),
             ("Look after the media", ["Haul off or recycle backwash; clean", "filters at the rated pressure drop"]),
             ("Inspect during discharge", ["Once a day on days you discharge", "(Part 4.3.2)"])]
    y = 150
    for i, (h, lines) in enumerate(rules):
        b.append(_num(rx + 16, y + 4, i + 1))
        b.append(_t(rx + 44, y + 10, h, 17, 800))
        b.append(_lines(rx + 44, y + 30, lines, 13.5, 500, MUTED))
        y += 32 + len(lines) * 18 + 4
    b.append(_lines(40, 640, ["Dewatering means draining collected stormwater or groundwater from foundations, vaults, trenches and similar spots."], 16, 500, MUTED))
    return _doc(id_, "Pumping water out of an excavation",
                "A pump draws muddy water from a trench through a hose into a filter bag set on a stable, flat stone pad. "
                "Filtered water spreads across vegetated upland before discharging. A box lists what the discharge must not "
                "have: visual turbidity, floating solids or foam, or a sheen or oily deposits. Rules: route dewatering water "
                "through a sediment trap, basin or filter bag; add an oil-water separator or cartridge filter if oil is "
                "expected; discharge onto stable surfaces, not on steep slopes, with velocity dissipation; never use receiving "
                "waters for treatment; haul away or recycle backwash and clean filter media at the rated pressure differential; "
                "inspect once per day of discharge.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA 2022 CGP Parts 2.4 and 4.3.2, pp. 24-25, 32")


# --------------------------------------------------------------------------------------------
# 22. What goes in a SWPPP


def swppp_contents() -> str:
    id_ = "swppp-contents"
    b = [ARROW_DEFS, _title("What goes in a SWPPP (EPA 2022 CGP)",
                            "The stormwater pollution prevention plan's minimum contents, Part 7.2")]
    items = [("7.2.1", "Site operators", "Every operator and the areas each controls"),
             ("7.2.2", "Stormwater team", "Names, roles, who inspects, proof of training"),
             ("7.2.3", "Construction activities", "Type of work, site size, acres disturbed"),
             ("7.2.4", "Site map", "Boundaries, work areas, slopes, stockpiles"),
             ("7.2.5", "Non-stormwater discharges", "Every allowed one that may occur"),
             ("7.2.6", "Stormwater controls", "Each control for Parts 2.2-2.4, with design specs"),
             ("7.2.7", "Inspection and fixes", "Schedule, upkeep and corrective action"),
             ("7.2.8", "Turbidity monitoring", "If dewatering into sensitive waters"),
             ("7.2.9", "Other requirements", "Endangered species, historic sites, UIC wells"),
             ("7.2.10", "Certification", "Signed and dated by your signatory"),
             ("7.2.11", "After authorization", "Add your NOI, NPDES ID letter and the permit")]
    cols, cw, ch = 3, 366, 112
    for i, (part, h, d) in enumerate(items):
        c, r = i % cols, i // cols
        x, y = 40 + c * (cw + 16), 130 + r * (ch + 12)
        col = ["#DDF3E8", "#FFF6DC", "#E3F4FC", "#FFE3DC"][r % 4]
        b.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="14" fill="{col}" stroke="{INK}" stroke-width="2.5"/>')
        b.append(_t(x + 18, y + 30, f"Part {part}", 14, 800, MUTED))
        b.append(_t(x + 18, y + 58, h, 21, 800, INK))
        b.append(_t(x + 18, y + 88, d, 14.5, 500, INK))
    # last cell: note + Rainy
    x, y = 40 + 2 * (cw + 16), 130 + 3 * (ch + 12)
    b.append(rainy_g(x + 40, y + 70, 0.9, "happy"))
    b.append(_lines(x + 80, y + 36, ["Keep it current and on site,", "or post where it is; update it", "within 7 days when things change."], 15, 700, INK))
    return _doc(id_, "What goes in a SWPPP (EPA 2022 CGP)",
                "Eleven cards list the minimum SWPPP contents in Part 7.2 of EPA's 2022 Construction General Permit: site "
                "operators; the stormwater team with roles and training; the nature of construction activities; the site map; "
                "allowed non-stormwater discharges; descriptions of each stormwater control with design specifications; "
                "inspection, maintenance and corrective action procedures; turbidity benchmark monitoring if applicable; "
                "compliance with other requirements such as endangered species, historic properties and underground injection "
                "control; certification; and documents added after authorization. A note says to keep the SWPPP current and "
                "available and to update it within 7 days of changes.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA 2022 CGP Parts 7.2-7.4, pp. 41-48")


# --------------------------------------------------------------------------------------------
# 23. IDDE flow chart method


def idde_flow_chart() -> str:
    id_ = "idde-flow-chart-method"
    b = [ARROW_DEFS, _title("The flow chart method: what is this dry-weather flow?",
                            "Four or five cheap, safe tests sort a sample into one of four flow types")]
    def box(x, y, w, h, lines, fill=PAPER, size=17):
        out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{INK}" stroke-width="3"/>'
        n = len(lines)
        top = y + h / 2 - (n - 1) * size * 0.65 + size * 0.35
        out += _lines(x + w / 2, top, lines, size, 800, INK, "middle")
        return out
    def diamond(cx, cy, lines):
        w, h = 140, 92
        out = f'<path d="M{cx} {cy - h} L{cx + w} {cy} L{cx} {cy + h} L{cx - w} {cy} Z" fill="{SUN}" stroke="{INK}" stroke-width="3"/>'
        n = len(lines)
        out += _lines(cx, cy - (n - 1) * 10 + 6, lines, 15.5, 800, INK, "middle")
        return out
    b.append(box(40, 360, 120, 64, ["Dry-weather", "sample"], "#E3F4FC", 16))
    b.append(_arrow("M160 392 H206"))
    b.append(diamond(350, 392, ["Step 1", "Surfactants > 0.25 mg/L", "or boron > 0.35 mg/L?"]))
    b.append(_arrow("M350 300 V230 H520"))
    b.append(_t(362, 280, "Yes: detergents", 15, 800, INK))
    b.append(diamond(670, 230, ["Step 2", "Ammonia / potassium", "ratio > 1.0?"]))
    b.append(_arrow("M810 230 H850 V176 H880"))
    b.append(_t(826, 166, "Yes", 15, 800))
    b.append(box(880, 140, 280, 72, ["Possible sewage"], "#FFE3DC", 20))
    b.append(_arrow("M810 230 H850 V290 H880"))
    b.append(_t(826, 312, "No", 15, 800))
    b.append(box(880, 256, 280, 72, ["Possible wash water"], "#FFF6DC", 20))
    b.append(_arrow("M350 484 V560 H520"))
    b.append(_t(362, 528, "No detergents", 15, 800, INK))
    b.append(diamond(670, 560, ["Step 3", "Fluoride", "> 0.25 mg/L?"]))
    b.append(_arrow("M810 560 H850 V500 H880"))
    b.append(_t(826, 490, "Yes", 15, 800))
    b.append(box(880, 464, 280, 72, ["Likely tap or", "irrigation water"], "#E3F4FC", 18))
    b.append(_arrow("M810 560 H850 V620 H880"))
    b.append(_t(826, 642, "No", 15, 800))
    b.append(box(880, 586, 280, 72, ["Likely natural water", "(groundwater, spring)"], "#DDF3E8", 18))
    b.append(rainy_g(110, 230, 1.1, "curious"))
    b.append(_lines(40, 690, ["Cutoffs come from Alabama research: adjust them locally. The text uses fluoride over 0.60 mg/L for tap water",
                              "and 0.13-0.60 for possible irrigation water."], 15, 500, MUTED))
    return _doc(id_, "The flow chart method: what is this dry-weather flow?",
                "A decision flow chart. Step 1: if surfactants exceed 0.25 mg/L or boron exceeds 0.35 mg/L, the flow has "
                "detergents; go to step 2. Step 2: an ammonia to potassium ratio above 1.0 means possible sewage; otherwise "
                "possible wash water. If there are no detergents, step 3: fluoride above 0.25 mg/L means likely tap or "
                "irrigation water; otherwise likely natural water such as groundwater or a spring. A note says the cutoffs come "
                "from Alabama research and should be adjusted locally, and that the manual's text uses 0.60 mg/L fluoride for "
                "tap water and 0.13 to 0.60 for possible irrigation water.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: CWP IDDE Guidance Manual (2004), Sec. 12.4 and Figure 47, pp. 130-131")


def _side_list(rx, y, items, head=17, body=14, gap=10, fill=SUN):
    out = []
    for i, (h, lines) in enumerate(items):
        out.append(_num(rx + 16, y + 4, i + 1, fill))
        out.append(_t(rx + 44, y + 10, h, head, 800))
        out.append(_lines(rx + 44, y + 32, lines, body, 500, MUTED))
        y += 32 + len(lines) * (body + 5) + gap
    return "".join(out)


# --------------------------------------------------------------------------------------------
# 24. Wet pond


def wet_pond() -> str:
    id_ = "wet-pond"
    b = [ARROW_DEFS, _title("How a wet pond works",
                            "A permanent pool lets sediment settle and plants take up nutrients (plan view)")]
    b.append(f'<rect x="40" y="130" width="720" height="500" rx="18" fill="#CFE8C9" stroke="{INK}" stroke-width="2.5"/>')
    # inflow pipe
    b.append(f'<path d="M40 380 H110" stroke="{INK}" stroke-width="18"/><path d="M40 380 H110" stroke="#AEB8C2" stroke-width="11"/>')
    b.append(_t(54, 352, "Inflow", 15, 800))
    # forebay
    b.append(f'<ellipse cx="170" cy="380" rx="70" ry="80" fill="#8FC9C4" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M240 330 Q252 380 240 430" stroke="#8D7A5E" stroke-width="12" stroke-linecap="round"/>')
    b.append(_lines(170, 488, ["Forebay: about 10%", "of the pool volume"], 14, 800, INK, "middle"))
    # main pool with bench
    b.append(f'<path d="M260 220 Q520 170 640 260 Q700 380 640 500 Q520 590 260 540 Q220 380 260 220 Z" fill="#7FD0C8" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M290 250 Q520 210 615 280 Q665 380 615 480 Q520 550 290 510 Q258 380 290 250 Z" fill="{WATER}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="6 5"/>')
    for (x, y) in ((300, 236), (420, 212), (560, 232), (650, 330), (648, 440), (560, 538), (420, 552), (290, 528)):
        b.append(f'<path d="M{x} {y} q-3 -12 -8 -16 M{x} {y} q1 -14 3 -18 M{x} {y} q4 -10 9 -14" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linecap="round"/>')
    b.append(_lines(450, 370, ["Permanent pool", "(sized for the water", "quality volume)"], 16, 800, PAPER, "middle"))
    b.append(_t(450, 196, "Aquatic bench with wetland plants", 14, 800, INK, "middle"))
    b.append(_arrow("M250 380 Q300 330 380 330", PAPER, 4))
    b.append(_t(450, 470, "Length at least 1.5 x width", 14, 800, PAPER, "middle"))
    # riser and outfall
    b.append(f'<rect x="652" y="364" width="36" height="36" rx="4" fill="{CONCRETE}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M688 382 H760" stroke="{INK}" stroke-width="16"/><path d="M688 382 H760" stroke="#AEB8C2" stroke-width="9"/>')
    b.append(_lines(690, 420, ["Riser and", "outlet"], 14, 800))
    b.append(f'<path d="M700 230 l40 -30" stroke="#8D99A6" stroke-width="14" stroke-linecap="round"/>')
    b.append(_lines(626, 176, ["Emergency", "spillway"], 14, 800))
    # buffer label
    b.append(_t(70, 610, "Vegetated buffer around the pond", 15, 800, INK))
    b.append(rainy_g(110, 220, 1.0, "happy"))
    rx = 790
    items = [("Settle coarse grit in a forebay", ["Crews clean the forebay instead", "of dredging the whole pond"]),
             ("Make water stay longer", ["Length-to-width 1.5:1 or more;", "berms lengthen the flow path"]),
             ("Plant the edges", ["An aquatic bench and buffer", "steady banks and take up nutrients"]),
             ("Use a non-clogging outlet", ["Reverse-slope pipe or weir with a", "trash rack; orifices over 3 in."]),
             ("Plan for big storms and upkeep", ["Emergency spillway, stable outfall,", "access, and a drain for dredging"])]
    b.append(_side_list(rx, 150, items))
    b.append(_lines(40, 666, ["Usually not for arid climates or dense urban areas; in humid regions they generally need 10-20 acres draining to them."], 15, 500, MUTED))
    return _doc(id_, "How a wet pond works",
                "Plan view of a wet pond. Runoff enters a forebay holding about 10 percent of the permanent pool volume, then "
                "flows into the main permanent pool, ringed by an aquatic bench with wetland plants and a vegetated buffer. The "
                "pool is at least 1.5 times as long as it is wide. A riser and outlet pipe and an emergency spillway sit at the "
                "far end. Five design points: a forebay so crews clean it instead of dredging the pond; a long flow path; "
                "planted edges; a non-clogging outlet such as a reverse-slope pipe or weir with a trash rack and orifices over "
                "3 inches; an emergency spillway, stable outfall, access and a drain.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA Wet Ponds fact sheet (2021), pp. 1-3")


# --------------------------------------------------------------------------------------------
# 25. Grassed swales


def grassed_swale() -> str:
    id_ = "grassed-swale"
    b = [ARROW_DEFS, _title("Grassed swales: a ditch designed to treat",
                            "Wide, flat and grassy, so runoff slows down, drops sediment and soaks in")]
    # cross-section top
    b.append(_t(40, 152, "Cross-section", 18, 800, MUTED))
    b.append(f'<path d="M40 180 H170 L330 300 H470 L630 180 H760 V400 H40 Z" fill="#C9A27A" stroke="{INK}" stroke-width="3"/>')
    for i in range(30):
        x = 50 + i * 24
        y = 180 if x < 170 or x > 630 else (180 + (x - 170) * 0.75 if x < 330 else (300 if x < 470 else 300 - (x - 470) * 0.75))
        b.append(f'<path d="M{x} {y:.0f} q-2 -12 -6 -16 M{x} {y:.0f} q2 -12 6 -14" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linecap="round"/>')
    b.append(f'<path d="M290 270 H510 L496 260 H304 Z" fill="{WATER}" opacity="0.7"/>')
    b.append(f'<path d="M190 214 h64 v48" fill="none" stroke="{CORAL}" stroke-width="3"/>')
    b.append(_lines(150, 206, ["Side slopes", "flatter than 3:1"], 14, 800, INK, "end"))
    b.append(f'<path d="M40 380 H760" stroke="{WATER}" stroke-width="3" stroke-dasharray="10 6"/>')
    b.append(_t(60, 372, "Seasonal high groundwater", 14, 800, INK))
    b.append(f'<path d="M400 304 V376" stroke="{CORAL}" stroke-width="3" marker-end="url(#ah)"/>')
    b.append(_t(410, 344, "2 ft or more (dry swales, grassed channels)", 13, 800, INK))
    # profile bottom
    b.append(_t(40, 448, "Profile along the swale", 18, 800, MUTED))
    b.append(f'<path d="M40 470 L760 540 V620 H40 Z" fill="#C9A27A" stroke="{INK}" stroke-width="3"/>')
    for x in (260, 480, 700):
        yy = 470 + (x - 40) * 70 / 720
        b.append(f'<path d="M{x} {yy:.0f} v-26 h12 v{26 + 1.2:.0f}" fill="#A4ADB6" stroke="{INK}" stroke-width="2"/>')
        b.append(f'<path d="M{x - 90} {yy - 8:.0f} L{x} {yy - 24:.0f} V{yy:.0f} L{x - 90} {yy - 8:.0f} Z" fill="{WATER}" opacity="0.6"/>')
    b.append(_t(470, 600, "Check dams slow flow where the slope is steeper", 14, 800, INK, "middle"))
    b.append(_t(60, 500, "Ideal slope 1-2%", 14, 800, INK))
    rx = 790
    items = [("Small drainage areas", ["Generally under 1 acre; bigger", "areas need dry or wet swales"]),
             ("Flat, wide channel", ["Trapezoidal or parabolic, side", "slopes flatter than 3:1"]),
             ("Gentle slope", ["1-2% is typical; add check", "dams on steeper ground"]),
             ("Know the variation", ["Dry swale: soil bed, maybe an", "underdrain, drains in 24-48 hr.", "Wet swale: holds water"]),
             ("Keep hot spots out", ["No runoff from gas stations or", "industrial areas"])]
    b.append(_side_list(rx, 150, items))
    b.append(rainy_g(1110, 680, 0.9, "happy"))
    return _doc(id_, "Grassed swales: a ditch designed to treat",
                "Two drawings. A cross-section shows a wide grassy trapezoidal channel with side slopes flatter than 3 to 1 and "
                "its bottom at least 2 feet above the seasonal high groundwater, as for dry swales and grassed channels. A "
                "profile shows the swale's gentle 1 to 2 percent slope with check dams ponding water where the slope is "
                "steeper. Notes: drainage areas generally under 1 acre; trapezoidal or parabolic shape; dry swales use a soil "
                "bed and may have an underdrain and drain in 24 to 48 hours, wet swales hold water; no hot spot runoff.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA Grassed Swales fact sheet (2021), pp. 1-3")


# --------------------------------------------------------------------------------------------
# 26. Sand filter


def sand_filter() -> str:
    id_ = "sand-filter"
    b = [ARROW_DEFS, _title("How a sand filter works",
                            "Two chambers: let the coarse grit settle, then strain out the fines")]
    b.append(f'<rect x="40" y="130" width="740" height="470" rx="18" fill="#E2D2BC" stroke="{INK}" stroke-width="2.5"/>')
    # inflow
    b.append(f'<path d="M40 250 H90" stroke="{INK}" stroke-width="18"/><path d="M40 250 H90" stroke="#AEB8C2" stroke-width="11"/>')
    b.append(_t(46, 190, "Inflow", 15, 800))
    # chambers
    b.append(f'<rect x="90" y="200" width="260" height="330" fill="{CONCRETE}" stroke="{INK}" stroke-width="4"/>')
    b.append(f'<rect x="350" y="200" width="380" height="330" fill="{CONCRETE}" stroke="{INK}" stroke-width="4"/>')
    b.append(f'<rect x="94" y="300" width="252" height="226" fill="{BROWN_WATER}" opacity="0.75"/>')
    b.append(f'<path d="M94 470 Q220 440 346 470 V526 H94 Z" fill="{SOIL_DARK}"/>')
    b.append(_lines(220, 250, ["Settling chamber", "(at least 25% of", "the water quality volume)"], 15, 800, INK, "middle"))
    b.append(f'<path d="M346 300 h8" stroke="{INK}" stroke-width="3"/>')
    b.append(_arrow("M300 310 Q360 290 420 330", WATER, 5).replace('url(#ah)', 'url(#ahw)'))
    # filter layers
    b.append(f'<rect x="354" y="330" width="372" height="22" fill="#8FD3FF" opacity="0.7"/>')
    b.append(f'<rect x="354" y="352" width="372" height="110" fill="#E8D7A8" stroke="{INK}" stroke-width="1.5"/>')
    for i in range(60):
        b.append(f'<circle cx="{360 + (i * 41) % 360}" cy="{360 + (i * 29) % 96}" r="2" fill="#B89B5E"/>')
    b.append(f'<rect x="354" y="462" width="372" height="64" fill="#9AA4AE" stroke="{INK}" stroke-width="1.5"/>')
    b.append(f'<rect x="374" y="482" width="332" height="18" rx="9" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>')
    for i in range(10):
        b.append(f'<circle cx="{392 + i * 32}" cy="491" r="3" fill="{INK}"/>')
    b.append(_t(540, 408, "Sand (or organic) filter bed", 16, 800, INK, "middle"))
    b.append(_t(540, 518, "Gravel with perforated underdrain", 14, 800, INK, "middle"))
    b.append(_t(540, 250, "Filter chamber", 15, 800, INK, "middle"))
    b.append(f'<path d="M726 491 H780" stroke="{INK}" stroke-width="16"/><path d="M726 491 H780" stroke="#AEB8C2" stroke-width="9"/>')
    b.append(_lines(736, 446, ["Filtered", "outflow"], 13, 800))
    b.append(f'<path d="M40 590 H780" stroke="{WATER}" stroke-width="3" stroke-dasharray="10 6"/>')
    b.append(_t(410, 582, "2 ft or more above seasonal high groundwater", 13, 800, INK, "middle"))
    b.append(rainy_g(700, 172, 0.85, "curious"))
    rx = 800
    items = [("Small sites", ["Surface filters up to 10 acres,", "organic 5, underground and", "perimeter 2"]),
             ("Needs a drop", ["Usually 4-8 ft of head; pocket", "filters can work with 2 ft"]),
             ("Fits tight urban sites", ["Little surface space; lined", "versions suit hot spots"]),
             ("Clean the settling chamber", ["When sediment fills half of it"]),
             ("Replace the media", ["When water sits on the bed in", "dry weather"])]
    b.append(_side_list(rx, 150, items))
    b.append(_lines(40, 648, ["Underground filters are confined spaces: follow OSHA's rules for entry."], 15, 500, MUTED))
    return _doc(id_, "How a sand filter works",
                "Cross-section of a two-chamber sand filter. Runoff enters a settling chamber sized for at least 25 percent of "
                "the water quality volume, where coarse sediment settles. Water then flows into a filter chamber, through a "
                "sand or organic filter bed, and into a gravel layer with a perforated underdrain that carries filtered water "
                "out. The bottom is at least 2 feet above the seasonal high groundwater. Notes: drainage areas up to 10 acres "
                "for surface filters, 5 for organic and 2 for underground and perimeter filters; 4 to 8 feet of head; suits "
                "dense urban sites; clean the settling chamber when half full; replace media when water pools in dry weather; "
                "underground filters are confined spaces.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA Sand and Organic Filters fact sheet (2021), pp. 1-3")


# --------------------------------------------------------------------------------------------
# 27. Green roof


def green_roof() -> str:
    id_ = "green-roof-layers"
    b = [ARROW_DEFS, _title("Green roof layers",
                            "Plants and growing media soak up rain on the roof (not to scale)")]
    b.append(_rain(120, 640, 130, 180, 18))
    x0, x1 = 60, 680
    layers = [("Vegetation", 200, 46, None),
              ("Engineered growing medium", 246, 90, "#7A5A3C"),
              ("Filter mat", 336, 14, "#E9E2D0"),
              ("Drainage layer", 350, 44, "#9AA4AE"),
              ("Moisture barrier", 394, 14, "#2F3A46"),
              ("Roof deck", 408, 40, CONCRETE)]
    for h, y, hh, col in layers:
        if col:
            b.append(f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="{hh}" fill="{col}" stroke="{INK}" stroke-width="2"/>')
    for i in range(26):
        x = x0 + 14 + i * 24
        b.append(f'<path d="M{x} 246 q-6 -20 -14 -28 M{x} 246 q0 -26 4 -36 M{x} 246 q8 -18 16 -24" fill="none" stroke="{GREEN}" stroke-width="4" stroke-linecap="round"/>')
    for i in range(14):
        x = x0 + 20 + i * 44
        b.append(f'<path d="M{x} 360 h20 v20 h-20 z" fill="none" stroke="{INK}" stroke-width="1.5"/>')
    ys = [214, 290, 340, 372, 404, 436]
    rx = 720
    for (h, y, hh, col), ly in zip(layers, ys):
        b.append(f'<path d="M{x1} {y + hh / 2} H{rx - 10}" stroke="{INK}" stroke-width="1.5"/>')
        b.append(_t(rx, ly + (hh / 2 if False else 0) + 5, h, 17, 800))
    b.append(f'<path d="M{x1 - 30} 448 v40 h40" fill="none" stroke="{INK}" stroke-width="10"/>')
    b.append(_t(x1 + 20, 500, "Excess water drains off", 14, 700))
    # types
    types = [("Extensive", "6 in. or less of growing medium", ["Sedums, grasses, wildflowers; low", "upkeep; usually no public access"], "#DDF3E8"),
             ("Semi-intensive", "A mix of depths", ["At least 25% of the roof is deeper", "or shallower than 6 in."], "#FFF6DC"),
             ("Intensive", "More than 6 in. of medium", ["Shrubs and small trees; can be a", "park; more cost and upkeep"], "#FFE3DC")]
    for i, (h, l1, l2, col) in enumerate(types):
        x = 40 + i * 380
        b.append(f'<rect x="{x}" y="516" width="360" height="124" rx="14" fill="{col}" stroke="{INK}" stroke-width="2.5"/>')
        b.append(_t(x + 18, 552, h, 20, 800, INK, family=DISPLAY))
        b.append(_t(x + 18, 582, l1, 14.5, 700))
        b.append(_lines(x + 18, 604, l2, 13.5, 500, MUTED))
    b.append(_lines(40, 672, ["Check the roof can carry the saturated load, typically 10-40 lb per sq ft (design-specific), and leak-test before planting."], 15, 500, MUTED))
    b.append(rainy_g(1110, 180, 1.0, "happy"))
    return _doc(id_, "Green roof layers",
                "Cross-section of a green roof under rain. From top to bottom: vegetation, an engineered growing medium, a "
                "filter mat, a drainage layer, a moisture barrier and the roof deck; excess water drains off. Three cards "
                "compare types: extensive roofs have 6 inches or less of growing medium, low-maintenance plants and usually no "
                "public access; semi-intensive roofs mix depths with at least 25 percent of the roof deeper or shallower than 6 "
                "inches; intensive roofs have more than 6 inches and can support shrubs, small trees and public use at higher "
                "cost. A note says to check the roof can carry the saturated load, typically 10 to 40 pounds per square foot, "
                "and to leak-test before planting.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA Green Roofs fact sheet (2021), pp. 2-3")


# --------------------------------------------------------------------------------------------
# 28. From the Clean Water Act to your permit


def cwa_to_permit() -> str:
    id_ = "clean-water-act-to-permits"
    b = [ARROW_DEFS, _title("From the Clean Water Act to your stormwater permit",
                            "How federal law becomes the permit a city, contractor or facility follows")]
    # top: CWA box
    b.append(f'<rect x="40" y="126" width="1120" height="142" rx="18" fill="#E3F4FC" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(64, 162, "Clean Water Act section 402(p), added in 1987", 22, 800, INK, family=DISPLAY))
    b.append(_t(64, 192, "Brings stormwater into the NPDES permit program. MS4 permits must:", 16, 600))
    b.append(_num(84, 216, 1, SUN) + _t(112, 222, "Effectively prohibit non-stormwater discharges into storm sewers", 16, 800))
    b.append(_num(84, 246, 2, SUN) + _t(112, 252, "Reduce pollutants to the maximum extent practicable", 16, 800))
    b.append(_arrow("M600 270 V290"))
    # middle: NPDES issuer
    b.append(f'<rect x="300" y="294" width="600" height="80" rx="16" fill="#FFF6DC" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(600, 326, "NPDES permits, issued by EPA or an authorized state", 18, 800, INK, "middle"))
    b.append(_t(600, 354, "Rules in 40 CFR 122.26 (most states run their own program)", 15, 500, MUTED, "middle"))
    for x in (200, 600, 1000):
        b.append(_arrow(f"M600 376 Q600 396 {x} 412 V424"))
    # bottom: three permits
    cols = [("MS4 permit", "Held by the city or county",
             ["Phase I (1990): cities and certain", "counties of 100,000 or more;", "usually individual permits", "",
              "Phase II (1999): small MS4s in", "urbanized areas, plus systems the", "permitting authority designates"], "#DDF3E8"),
            ("Construction permit", "Held by site operators",
             ["Construction disturbing 1 acre", "or more, including smaller lots", "in a larger common plan", "",
              "Usually a general permit (CGP)", "with a SWPPP"], "#FFE3DC"),
            ("Industrial permit", "Held by facilities",
             ["Stormwater from the industrial", "activities listed in the rule", "", "Usually a multi-sector or state", "general permit"], "#F1E8FF")]
    for i, (h, who, lines, col) in enumerate(cols):
        x = 40 + i * 380
        b.append(f'<rect x="{x}" y="428" width="360" height="230" rx="16" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_t(x + 20, 462, h, 21, 800, INK, family=DISPLAY))
        b.append(_t(x + 20, 488, who, 15, 700, MUTED))
        yy = 518
        for ln in lines:
            if ln:
                b.append(_t(x + 20, yy, ln, 15, 600)); yy += 21
            else:
                yy += 10
    b.append(rainy_g(1110, 340, 1.0, "happy"))
    return _doc(id_, "From the Clean Water Act to your stormwater permit",
                "A three-level chart. Top: Clean Water Act section 402(p), added in 1987, brings stormwater into the NPDES "
                "permit program and requires MS4 permits to effectively prohibit non-stormwater discharges into storm sewers "
                "and reduce pollutants to the maximum extent practicable. Middle: NPDES permits are issued by EPA or an "
                "authorized state under 40 CFR 122.26. Bottom: three kinds of stormwater permits. MS4 permits, held by cities "
                "and counties: Phase I since 1990 for cities and certain counties of 100,000 or more, Phase II since 1999 for "
                "small MS4s in urbanized areas and designated systems. Construction permits, held by site operators, for "
                "disturbance of 1 acre or more including smaller parts of a larger plan, usually a general permit with a SWPPP. "
                "Industrial permits, held by facilities, for listed industrial activities.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: CWA 402(p) (33 U.S.C. 1342(p)); 40 CFR 122.26; EPA MS4 program page")


# --------------------------------------------------------------------------------------------
# 29. MS4 annual reporting


def ms4_annual_report() -> str:
    id_ = "ms4-annual-report-cycle"
    b = [ARROW_DEFS, _title("The MS4 annual report, step by step",
                            "What the federal small MS4 rule (40 CFR 122.34(d) and 122.22) asks for")]
    steps = [("Evaluate", "#DDF3E8", ["Permit compliance", "How well each part of", "the program works", "Progress on the permit's", "measurable requirements"]),
             ("Keep records", "#FFF6DC", ["At least 3 years", "Send them when asked", "Open to the public in", "business hours, including", "the written program"]),
             ("Report", "#E3F4FC", ["Every year in the first", "permit term, then years 2", "and 4 of later terms,", "unless your permit asks", "for more"]),
             ("Sign and submit", "#FFE3DC", ["Principal executive or", "ranking elected official,", "or a duly authorized", "representative; file", "electronically"])]
    for i, (h, col, lines) in enumerate(steps):
        x = 40 + i * 284
        b.append(f'<rect x="{x}" y="130" width="264" height="250" rx="18" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_num(x + 30, 166, i + 1))
        b.append(_t(x + 58, 174, h, 22, 800, INK, family=DISPLAY))
        b.append(_lines(x + 24, 216, lines, 16, 600))
        if i < 3:
            b.append(_arrow(f"M{x + 266} 255 h16", INK, 4))
    # report contents
    b.append(f'<rect x="40" y="404" width="700" height="250" rx="18" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(64, 440, "Every report must include", 21, 800, INK, family=DISPLAY))
    items = ["Status of compliance with the permit's terms and conditions",
             "Results of information collected and analyzed, including monitoring",
             "A summary of the stormwater activities planned for the next cycle",
             "Any changes made to the stormwater management program",
             "Notice if you rely on another entity for some obligations"]
    for i, it in enumerate(items):
        b.append(_num(80, 476 + i * 36, i + 1, AQUA) + _t(110, 482 + i * 36, it, 16, 600))
    # authorized rep box
    b.append(f'<rect x="770" y="404" width="390" height="250" rx="18" fill="#FFE3DC" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(792, 440, "A duly authorized rep needs:", 18, 800))
    b.append(_lines(792, 474, ["✔ Written authorization from", "   the official", "✔ A named individual or position", "   responsible for the activity", "✔ That authorization on file with", "   the permitting authority"], 15, 600))
    b.append(_lines(792, 616, ["Signer certifies the report is true,", "accurate and complete."], 14, 700, MUTED))
    b.append(_lines(40, 686, ["Electronic filing under 40 CFR part 127 applies from December 21, 2025 (or an EPA-approved alternative date). State permits often ask for more."], 14.5, 500, MUTED))
    return _doc(id_, "The MS4 annual report, step by step",
                "Four steps from the federal small MS4 rule. Evaluate permit compliance, the effectiveness of program parts and "
                "progress on measurable requirements. Keep records at least 3 years, provide them on request and make them "
                "available to the public. Report every year in the first permit term, then in years 2 and 4 of later terms "
                "unless the permit requires more. Sign and submit electronically, by a principal executive officer or ranking "
                "elected official or a duly authorized representative. Every report includes compliance status, results of "
                "information collected, planned activities, program changes and notice of reliance on another entity. A duly "
                "authorized representative needs written authorization, a named individual or position, and the authorization "
                "submitted to the permitting authority.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: 40 CFR 122.34(d); 40 CFR 122.22(b)-(d)")


# --------------------------------------------------------------------------------------------
# 30. SWMM model objects and routing


def swmm_objects() -> str:
    id_ = "swmm-model-objects"
    b = [ARROW_DEFS, _title("How SWMM sees a drainage system",
                            "Rain falls on subcatchments, runs off to nodes, and is routed through links")]
    b.append(f'<rect x="40" y="126" width="700" height="446" rx="18" fill="#F4F8FB" stroke="{INK}" stroke-width="2.5"/>')
    # rain gage
    b.append(f'<rect x="70" y="150" width="40" height="56" rx="6" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M78 160 h24 l-6 16 h-12 z" fill="#8FD3FF" stroke="{INK}" stroke-width="2"/>')
    b.append(_t(120, 176, "Rain gage", 15, 800))
    b.append(_rain(130, 420, 190, 230, 10))
    # subcatchments
    subs = [(90, 250, 220, 150, "S1"), (330, 250, 190, 150, "S2")]
    for x, y, w, h, n in subs:
        b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#CFE8C9" stroke="{INK}" stroke-width="2.5" stroke-dasharray="10 6"/>')
        b.append(f'<rect x="{x + 16}" y="{y + 16}" width="{w * 0.45:.0f}" height="{h * 0.4:.0f}" fill="#B9C2CC" stroke="{INK}" stroke-width="1.5"/>')
        b.append(_t(x + w - 14, y + 28, n, 16, 800, INK, "end"))
    # nodes & links
    nodes = [(260, 450, "J1"), (470, 450, "J2"), (600, 360, None)]
    b.append(_arrow("M200 400 L252 440", WATER, 3).replace('url(#ah)', 'url(#ahw)'))
    b.append(_arrow("M425 400 L462 440", WATER, 3).replace('url(#ah)', 'url(#ahw)'))
    b.append(f'<path d="M260 450 H470 L560 450" stroke="{INK}" stroke-width="8"/>')
    b.append(f'<rect x="560" y="420" width="90" height="60" rx="6" fill="#8FD3FF" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(605, 500, "Storage unit", 13.5, 800, INK, "middle"))
    b.append(f'<path d="M650 450 H700" stroke="{INK}" stroke-width="6"/>')
    b.append(f'<path d="M700 434 L722 450 L700 466 Z" fill="{CORAL}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(712, 486, "Outfall", 13.5, 800, INK, "middle"))
    for x, y, n in nodes[:2]:
        b.append(f'<circle cx="{x}" cy="{y}" r="13" fill="{SUN}" stroke="{INK}" stroke-width="3"/>' + _t(x, y + 36, n, 14, 800, INK, "middle"))
    b.append(_t(365, 440, "Conduit (link)", 13.5, 800, INK, "middle"))
    b.append(_lines(70, 524, ["Subcatchments = land draining to one point, with pervious and impervious parts  ·", "Junctions = nodes (manholes, pipe joins)  ·  Conduits = links (pipes, channels)  ·",
                              "orifices, weirs, outlets and pumps are links too"], 13.5, 600, MUTED))
    b.append(rainy_g(660, 210, 0.95, "curious"))
    # routing table
    rx = 770
    b.append(_t(rx, 156, "Three ways to route flow", 20, 800, INK))
    rows = [("Steady flow", "#E3F4FC", ["No real routing: inflow is passed", "straight through. Branching", "networks only; for quick, long-", "term screening."]),
            ("Kinematic wave", "#FFF6DC", ["Water surface slope = pipe slope.", "No backwater, flow reversal or", "pressurized flow. Steps of about", "1-5 minutes."]),
            ("Dynamic wave", "#FFE3DC", ["Full Saint Venant equations:", "backwater, reversal, surcharge,", "loops. Steps of about 30 s or", "less."])]
    y = 176
    for h, col, lines in rows:
        b.append(f'<rect x="{rx}" y="{y}" width="390" height="124" rx="14" fill="{col}" stroke="{INK}" stroke-width="2.5"/>')
        b.append(_t(rx + 18, y + 30, h, 18, 800))
        b.append(_lines(rx + 18, y + 56, lines, 14, 500, INK))
        y += 136
    b.append(_lines(40, 600, ["Every routing method uses Manning's equation to relate flow to depth. Hydrology inputs (area, width, slope,",
                              "imperviousness, infiltration) live on subcatchments; hydraulic inputs (inverts, shapes, roughness) live on nodes and links."], 15, 500, MUTED))
    return _doc(id_, "How SWMM sees a drainage system",
                "A schematic of SWMM objects. A rain gage supplies rainfall to two subcatchments, land areas with pervious and "
                "impervious parts that each drain to one point. Runoff enters junction nodes, flows through a conduit link to a "
                "storage unit and on to an outfall. A note lists links: conduits, orifices, weirs, outlets and pumps. A table "
                "compares routing methods: steady flow passes inflow straight through and suits branching networks and quick "
                "long-term screening; kinematic wave assumes the water surface slope equals the pipe slope, cannot handle "
                "backwater, flow reversal or pressurized flow, and uses steps of about 1 to 5 minutes; dynamic wave solves the "
                "full Saint Venant equations, handles backwater, reversal, surcharge and loops, and needs steps of about 30 "
                "seconds or less.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA SWMM 5.1 User's Manual, Sec. 3.2 and 3.4.5, pp. 46-50, 75-77")


# --------------------------------------------------------------------------------------------
# 31. Bioretention maintenance walk-through


def bioretention_maintenance() -> str:
    id_ = "bioretention-maintenance-walkthrough"
    b = [ARROW_DEFS, _title("Walking a bioretention cell: what to check",
                            "Six stops, from the inlet to the overflow")]
    b.append(f'<rect x="40" y="130" width="610" height="490" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    g = 330
    b.append(f'<path d="M40 {g} H220 L270 420 H560 L600 {g} H650 V602 Q650 620 632 620 H58 Q40 620 40 602 Z" fill="#E2D2BC" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="270" y="420" width="290" height="130" fill="#5E4632" stroke="{INK}" stroke-width="2"/>')
    b.append(_t(415, 500, "Soil media", 15, 800, PAPER, "middle"))
    b.append(f'<path d="M263 408 H565 L560 420 H270 Z" fill="#7A4A2A" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<path d="M248 380 H578 L565 408 H263 Z" fill="{WATER}" opacity="0.5"/>')
    # street, curb cut, forebay
    b.append(f'<rect x="40" y="{g - 16}" width="160" height="16" fill="#7C8794" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<rect x="198" y="{g - 24}" width="22" height="24" fill="{CONCRETE}" stroke="{INK}" stroke-width="2"/>')
    b.append(_t(60, g - 26, "Street", 15, 800))
    b.append(_arrow(f"M90 {g - 40} Q170 {g - 50} 232 {g + 10}", WATER, 5).replace('url(#ah)', 'url(#ahw)'))
    for i, (cx, cy) in enumerate([(232, 352), (246, 372), (258, 392), (238, 384)]):
        b.append(f'<circle cx="{cx}" cy="{cy}" r="9" fill="#A4ADB6" stroke="{INK}" stroke-width="1.5"/>')
    # plants
    for cx in (330, 400, 470):
        b.append(f'<path d="M{cx} 408 q-14 -40 -30 -56 M{cx} 408 q0 -46 4 -66 M{cx} 408 q14 -40 30 -52" fill="none" stroke="{GREEN}" stroke-width="5" stroke-linecap="round"/>')
    # trash and a weed
    b.append(f'<rect x="500" y="392" width="12" height="20" rx="3" fill="{CORAL}" stroke="{INK}" stroke-width="1.5" transform="rotate(-60 506 402)"/>')
    b.append(f'<path d="M290 408 l-6 -22 M290 408 l8 -18 M290 408 l1 -26" stroke="#8A9A3A" stroke-width="3" stroke-linecap="round"/>')
    # overflow riser and pipe
    b.append(f'<rect x="530" y="368" width="24" height="180" fill="{CONCRETE}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M554 536 H650" stroke="{INK}" stroke-width="20"/><path d="M554 536 H650" stroke="{CONCRETE}" stroke-width="13"/>')
    b.append(_t(640, 572, "To storm sewer", 14, 700, INK, "end"))
    marks = [(210, 280, 1), (300, 450, 2), (400, 318, 3), (420, 448, 4), (520, 356, 5), (586, 300, 6)]
    for x, y, n in marks:
        b.append(_num(x, y, n, SUN))
    b.append(rainy_g(120, 210, 1.0, "curious"))
    items = [("Inlet and forebay", ["After the season's first rain, then monthly in the rainy", "season. Clear grit and leaves; dig out sediment at 6 in.", "deep or 50% full"]),
             ("Ponding surface", ["Water still there after 48 hours? Replace the top few", "inches of media. Check quarterly for erosion and settling"]),
             ("Plants", ["Prune 1-2 times a year. Replace dead plants once a year", "(up to 10% can die in year one). Water new plantings"]),
             ("Mulch", ["Replace by hand in spring every 2-3 years. Too much", "floats into the overflow and takes up storage"]),
             ("Trash and weeds", ["Monthly: pick up trash, spot-weed, pull invasives,", "check plant health"]),
             ("Outlet and overflow", ["Same schedule as the inlet. Fix erosion; clear mulch,", "sediment and plants that block the overflow"])]
    b.append(_side_list(676, 146, items, 17, 13.5, 8))
    b.append(_lines(40, 660, ["Inspect every six months, and at least once a year during or right after a storm of 0.5 in. or more.",
                              "Your local manual or maintenance agreement sets the actual schedule."], 15.5, 500, MUTED))
    return _doc(id_, "Walking a bioretention cell: what to check",
                "Cross-section of a bioretention cell beside a street with six numbered stops. 1, inlet and forebay: check after "
                "the season's first rain and then monthly in the rainy season, clear grit and leaves, and remove sediment at 6 "
                "inches deep or 50 percent full. 2, ponding surface: if water stands more than 48 hours, replace the top few "
                "inches of media; check quarterly for erosion and settling. 3, plants: prune once or twice a year, replace dead "
                "plants yearly, water new plantings. 4, mulch: replace by hand in spring every two to three years and do not "
                "overapply. 5, trash and weeds: monthly. 6, outlet and overflow: fix erosion and clear anything blocking it. "
                "Inspect every six months and at least yearly during or right after a storm of half an inch or more.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: EPA Bioretention fact sheet (2021) p. 4; EPA Bioretention Design Handbook (2023) pp. 14-4 to 14-7")


# --------------------------------------------------------------------------------------------
# 32. Healthy vs failing bioretention plants and mulch


def _cell_scene(x, y, healthy: bool) -> str:
    out = []
    w = 500
    out.append(f'<path d="M{x} {y + 60} H{x + 60} L{x + 110} {y + 140} H{x + 390} L{x + 440} {y + 60} H{x + w} V{y + 200} H{x} Z" fill="#E2D2BC" stroke="{INK}" stroke-width="2.5"/>')
    out.append(f'<rect x="{x + 110}" y="{y + 140}" width="280" height="60" fill="#5E4632" stroke="{INK}" stroke-width="2"/>')
    riser = x + 360
    if healthy:
        out.append(f'<path d="M{x + 103} {y + 130} H{x + 397} L{x + 390} {y + 140} H{x + 110} Z" fill="#7A4A2A" stroke="{INK}" stroke-width="1.5"/>')
        for cx in range(x + 130, x + 350, 26):
            out.append(f'<path d="M{cx} {y + 132} q-10 -30 -22 -42 M{cx} {y + 132} q0 -36 3 -52 M{cx} {y + 132} q10 -30 22 -40" fill="none" stroke="{GREEN}" stroke-width="4.5" stroke-linecap="round"/>')
        for cx in (x + 80, x + 420):
            out.append(f'<circle cx="{cx}" cy="{y + 50}" r="18" fill="{LEAF}" stroke="{INK}" stroke-width="2.5"/>')
    else:
        out.append(f'<path d="M{x + 92} {y + 112} H{x + 408} L{x + 390} {y + 140} H{x + 110} Z" fill="#7A4A2A" stroke="{INK}" stroke-width="1.5"/>')
        out.append(f'<rect x="{x + 110}" y="{y + 134}" width="280" height="7" fill="#B9A58A"/>')
        out.append(f'<path d="M{x + 84} {y + 100} H{x + 416} L{x + 408} {y + 112} H{x + 92} Z" fill="{BROWN_WATER}" opacity="0.7"/>')
        for cx in (x + 150, x + 260):
            out.append(f'<path d="M{cx} {y + 112} q-8 -18 -20 -22 M{cx} {y + 112} q2 -20 -4 -30" fill="none" stroke="#A47B4A" stroke-width="4" stroke-linecap="round"/>')
        for cx in (x + 200, x + 216, x + 300):
            out.append(f'<path d="M{cx} {y + 112} V{y + 40}" stroke="{GREEN}" stroke-width="3"/><rect x="{cx - 4}" y="{y + 40}" width="8" height="24" rx="4" fill="#7A4A2A"/>')
        for i in range(6):
            out.append(f'<rect x="{riser - 16 + (i % 3) * 9}" y="{y + 86 - (i // 3) * 7}" width="10" height="5" fill="#9C6B3E" transform="rotate({i * 25} {riser} {y + 90})"/>')
        out.append(f'<path d="M{x + 240} {y + 112} l-6 -20 M{x + 240} {y + 112} l7 -16 M{x + 332} {y + 112} l-4 -60 M{x + 332} {y + 112} q20 -30 30 -70" stroke="#8A9A3A" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
    out.append(f'<rect x="{riser}" y="{y + 70}" width="20" height="130" fill="{CONCRETE}" stroke="{INK}" stroke-width="2"/>')
    return "".join(out)


def bioretention_plant_health() -> str:
    id_ = "bioretention-plant-health"
    b = [_title("Healthy or failing? Reading a bioretention cell",
                "What plants, mulch and water tell an inspector")]
    panels = [(40, "#DDF3E8", "Healthy", True,
               ["Dense plant cover. With 75% or more cover,", "mulch can be skipped",
                "Otherwise 1-2 in. of wood mulch, kept", "clear of the overflow",
                "Water drains within the local drawdown time",
                "Wet-and-dry plants on the bottom,", "upland plants at the edges",
                "Overflow and outlet open"]),
              (620, "#FFE3DC", "Failing", False,
               ["Water standing more than 48 hours:", "clogged media",
                "Cattails moving in: too wet, not draining",
                "Mulch floating into the overflow, or piled", "so deep it cuts storage",
                "Sediment crust on the surface",
                "Dead plants, weeds, invasives; growth", "blocking the overflow"])]
    for x, col, head, ok, lines in panels:
        b.append(f'<rect x="{x}" y="126" width="540" height="520" rx="18" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_t(x + 24, 164, head, 24, 800, INK, family=DISPLAY))
        b.append(_cell_scene(x + 20, 170, ok))
        mark, mcol = ("✔", GREEN) if ok else ("✘", CORAL)
        y = 410
        starts = {0, 2, 4, 5, 7} if ok else {0, 2, 3, 5, 6}
        for i, ln in enumerate(lines):
            if i in starts:
                if i:
                    y += 8
                b.append(_t(x + 28, y, mark, 18, 800, mcol))
            b.append(_t(x + 54, y, ln, 16, 600))
            y += 23
    b.append(rainy_g(1108, 156, 0.6, "curious"))
    b.append(_lines(40, 684, ["Careful: many plants look dead while dormant in the dry season. Don't pull them; replace only dead or diseased",
                              "plants that are beyond treatment. Your local manual sets drawdown times and plant lists."], 15, 500, MUTED))
    return _doc(id_, "Healthy or failing? Reading a bioretention cell",
                "Two cross-sections compared. Healthy: dense plants, a thin mulch layer, no standing water, an open overflow. "
                "Signs listed: dense plant cover (with 75 percent or more cover mulch can be skipped), otherwise 1 to 2 inches "
                "of wood mulch kept clear of the overflow, water drains within the local drawdown time, wet-and-dry tolerant "
                "plants on the bottom and upland plants at the edges, overflow open. Failing: standing brown water, a sediment "
                "crust, thick mulch with chips floating to the overflow, cattails, dead plants and weeds. Signs listed: water "
                "standing more than 48 hours, cattails meaning the cell is too wet, mulch floating or piled too deep, sediment "
                "crust, dead plants, weeds, invasives and growth blocking the overflow. Note: dormant plants can look dead.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: EPA Bioretention fact sheet (2021) pp. 3-4; EPA Bioretention Design Handbook (2023) pp. 5-7, 9-14, 9-15, 14-5 to 14-7")


# --------------------------------------------------------------------------------------------
# 33. Rainwater harvesting cistern system


def cistern_system() -> str:
    id_ = "rainwater-cistern-system"
    b = [ARROW_DEFS, _title("Parts of a rainwater harvesting system",
                            "From roof to tap, with the pieces an inspector checks")]
    b.append(f'<rect x="40" y="126" width="720" height="500" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<rect x="40" y="560" width="720" height="66" fill="#CFE8C9" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_rain(80, 360, 140, 190, 12))
    # house
    b.append(f'<path d="M60 300 L200 206 L340 300 Z" fill="{CORAL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    b.append(f'<rect x="76" y="300" width="248" height="260" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="110" y="360" width="60" height="50" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/><rect x="220" y="470" width="50" height="90" fill="{INK}"/>')
    # gutter + leaf screen
    b.append(f'<rect x="334" y="292" width="40" height="16" rx="4" fill="{CONCRETE}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M336 292 h36" stroke="{INK}" stroke-width="2" stroke-dasharray="3 3"/>')
    # downspout to first flush
    b.append(f'<path d="M362 308 V340 H420 V360" fill="none" stroke="{INK}" stroke-width="12"/><path d="M362 308 V340 H420 V360" fill="none" stroke="{CONCRETE}" stroke-width="7"/>')
    # first flush standpipe
    b.append(f'<rect x="404" y="360" width="32" height="170" rx="6" fill="#D9F1F0" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="404" y="430" width="32" height="100" fill="{BROWN_WATER}" opacity="0.8"/>')
    b.append(f'<circle cx="420" cy="420" r="11" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<path d="M420 530 v14" stroke="{INK}" stroke-width="3"/><path d="M420 548 l-4 8 M424 548 l4 8" stroke="{BROWN_WATER}" stroke-width="2.5"/>')
    # pipe to tank
    b.append(f'<path d="M436 372 H530 V318" fill="none" stroke="{INK}" stroke-width="12"/><path d="M436 372 H530 V318" fill="none" stroke="{CONCRETE}" stroke-width="7"/>')
    # tank
    b.append(f'<rect x="490" y="290" width="160" height="262" rx="14" fill="#6E8396" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="496" y="360" width="148" height="186" rx="8" fill="#8FD3FF" opacity="0.55"/>')
    b.append(f'<path d="M496 360 H644" stroke="{INK}" stroke-width="2" stroke-dasharray="6 5"/>')
    b.append(f'<rect x="480" y="552" width="180" height="12" fill="{CONCRETE}" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<rect x="610" y="276" width="24" height="16" fill="{CONCRETE}" stroke="{INK}" stroke-width="2"/><path d="M610 276 h24" stroke="{INK}" stroke-width="2" stroke-dasharray="2 2"/>')
    # floating filter
    b.append(f'<ellipse cx="580" cy="362" rx="18" ry="8" fill="{SUN}" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<path d="M580 370 V386 Q580 420 615 470 L642 520" fill="none" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<circle cx="580" cy="390" r="7" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>')
    # pump out of tank
    b.append(f'<path d="M650 520 H668" stroke="{INK}" stroke-width="8"/>')
    b.append(f'<rect x="664" y="500" width="36" height="40" rx="8" fill="{SUN}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(682, 526, "P", 16, 800, INK, "middle"))
    b.append(f'<path d="M682 500 V440" stroke="{INK}" stroke-width="6"/>')
    b.append(_arrow("M682 444 V420", INK, 4))
    b.append(_lines(682, 390, ["Non-potable", "use"], 13.5, 800, INK, "middle"))
    # overflow
    b.append(f'<path d="M650 312 H740 V585" fill="none" stroke="{INK}" stroke-width="9"/><path d="M650 312 H740 V585" fill="none" stroke="{CONCRETE}" stroke-width="5"/>')
    b.append(_arrow("M740 588 Q748 604 758 606", WATER, 4).replace('url(#ah)', 'url(#ahw)'))
    # makeup water with air gap
    b.append(f'<path d="M560 150 V250" stroke="{INK}" stroke-width="9"/><path d="M560 150 V250" stroke="{CORAL}" stroke-width="5"/>')
    b.append(f'<path d="M560 284 V300" stroke="{INK}" stroke-width="2" stroke-dasharray="3 3"/>')
    b.append(_t(574, 272, "Air gap", 13.5, 800))
    b.append(_t(574, 158, "Backup supply", 13.5, 800))
    marks = [(354, 270, 1), (388, 420, 2), (520, 470, 3), (548, 336, 4), (712, 470, 5), (706, 296, 6), (540, 200, 7)]
    for x, y, n in marks:
        b.append(_num(x, y, n, SUN))
    b.append(rainy_g(150, 470, 0.9, "happy"))
    items = [("Gutter leaf screen", ["About ¼-in. mesh keeps leaves out; clean it often"]),
             ("First-flush diverter", ["Sends the dirtiest first runoff away. A rule of", "thumb: at least 10 gal per 1,000 sq ft of roof"]),
             ("Storage tank", ["Opaque to stop algae, covered, vents screened", "against mosquitoes; on a stable, level pad"]),
             ("Floating filter intake", ["Draws water 10-16 in. below the surface,", "where it is cleaner"]),
             ("Pump and check valve", ["The check valve keeps pressurized water from", "flowing back into the tank"]),
             ("Overflow", ["Route it away from the pad and foundations,", "never into a septic drainfield"]),
             ("Backup water", ["Air gap on the refill pipe, or an RPZ backflow", "preventer where allowed (tested periodically)"])]
    b.append(_side_list(786, 140, items, 16.5, 13.5, 6))
    b.append(_lines(40, 662, ["Owner checks (Virginia spec, via EPA): gutters twice a year; screens and first flush four times a year; tank lids, vents",
                              "and overflow yearly. A qualified inspector checks sediment, structure and the backflow preventer every third year."], 14.5, 500, MUTED))
    return _doc(id_, "Parts of a rainwater harvesting system",
                "A house roof drains to a gutter with a leaf screen, then a downspout into a first-flush diverter standpipe that "
                "holds the dirtiest first runoff, then into an opaque storage tank on a level pad with a screened vent. A "
                "floating filter draws water from just below the surface to a pump with a check valve that supplies "
                "non-potable uses. An overflow pipe discharges away from the pad. A backup supply pipe ends above the tank with "
                "an air gap. Notes: about quarter-inch leaf mesh; divert at least 10 gallons per 1,000 square feet as a rule of "
                "thumb; intake 10 to 16 inches below the surface; route overflow away from foundations and septic drainfields; "
                "use an air gap or an RPZ backflow preventer where allowed. Maintenance frequencies for owners and inspectors.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: TWDB Texas Manual on Rainwater Harvesting (2005) pp. 7-11, 17; EPA Rainwater Harvesting (2013) pp. 3-4, 6")


# --------------------------------------------------------------------------------------------
# 34. Common stormwater pollutants


def _pollutant_icon(i, x, y) -> str:
    c = f'<circle cx="{x}" cy="{y}" r="34" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>'
    if i == 0:
        g = f'<path d="M{x - 22} {y + 14} Q{x - 6} {y - 18} {x + 4} {y - 4} Q{x + 14} {y - 16} {x + 24} {y + 14} Z" fill="{SOIL}" stroke="{INK}" stroke-width="2"/>'
    elif i == 1:
        g = f'<path d="M{x} {y - 22} C{x + 16} {y} {x + 14} {y + 18} {x} {y + 18} C{x - 14} {y + 18} {x - 16} {y} {x} {y - 22} Z" fill="{INK}"/>'
    elif i == 2:
        g = (f'<path d="M{x} {y + 20} V{y - 4}" stroke="{GREEN}" stroke-width="4"/>'
             + "".join(f'<circle cx="{x + dx}" cy="{y - 10 + dy}" r="8" fill="{SUN}" stroke="{INK}" stroke-width="1.5"/>' for dx, dy in ((-9, 0), (9, 0), (0, -9), (0, 9)))
             + f'<circle cx="{x}" cy="{y - 10}" r="5" fill="{CORAL}"/>')
    elif i == 3:
        g = "".join(f'<circle cx="{x + dx}" cy="{y + dy}" r="{r}" fill="{CORAL}" stroke="{INK}" stroke-width="1.5"/>' for dx, dy, r in ((-10, -6, 7), (8, -10, 5), (10, 10, 8), (-8, 14, 5)))
    elif i == 4:
        g = "".join(f'<rect x="{x + dx}" y="{y + dy}" width="12" height="12" fill="{PAPER}" stroke="{MUTED}" stroke-width="2" transform="rotate(20 {x + dx + 6} {y + dy + 6})"/>' for dx, dy in ((-18, -4), (0, -16), (4, 4), (-10, 12)))
    elif i == 5:
        g = (f'<path d="M{x - 24} {y + 6} L{x} {y - 16} L{x + 24} {y + 6} Z" fill="#7C8794" stroke="{INK}" stroke-width="2"/>'
             + f'<rect x="{x - 14}" y="{y + 6}" width="28" height="12" fill="{CONCRETE}" stroke="{INK}" stroke-width="2"/>')
    else:
        g = (f'<rect x="{x - 5}" y="{y - 22}" width="10" height="32" rx="5" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>'
             + f'<circle cx="{x}" cy="{y + 14}" r="9" fill="{CORAL}" stroke="{INK}" stroke-width="2"/><rect x="{x - 2}" y="{y - 10}" width="4" height="20" fill="{CORAL}"/>')
    return c + g


def stormwater_pollutants() -> str:
    id_ = "common-stormwater-pollutants"
    b = [_title("What urban runoff carries",
                "Pavement and roofs send more runoff, faster, and it picks up pollutants on the way")]
    cards = [("Sediment", ["Soil and grit washed", "off the land"], "#F3E6D6"),
             ("Oil, grease and", ["toxic chemicals", "From motor vehicles"], "#E8ECF1"),
             ("Pesticides and", ["nutrients", "From lawns and gardens"], "#DDF3E8"),
             ("Viruses, bacteria", ["and nutrients", "From pet waste and", "failing septic systems"], "#FFE3DC"),
             ("Road salts", ["Spread on roads", "in winter"], "#E3F4FC"),
             ("Heavy metals", ["From roof shingles,", "motor vehicles and", "other sources"], "#F1E8FF"),
             ("Thermal pollution", ["Heat from streets,", "rooftops and other", "hard surfaces"], "#FFF6DC")]
    for i, (h, lines, col) in enumerate(cards):
        r, c = divmod(i, 4)
        x = 40 + c * 284
        y = 130 + r * 262
        b.append(f'<rect x="{x}" y="{y}" width="268" height="244" rx="18" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_pollutant_icon(i, x + 60, y + 60))
        b.append(_t(x + 20, y + 130, h, 20, 800, INK))
        sub = lines if h.endswith("and") or h.endswith("bacteria") else lines
        first_bold = h.endswith(" and") or h.endswith("bacteria")
        yy = y + 156
        for j, ln in enumerate(lines):
            if j == 0 and first_bold:
                b.append(_t(x + 20, yy, ln, 20, 800, INK)); yy += 32
            else:
                b.append(_t(x + 20, yy, ln, 16, 600, MUTED)); yy += 22
    x, y = 40 + 3 * 284, 130 + 262
    b.append(f'<rect x="{x}" y="{y}" width="268" height="244" rx="18" fill="{PAPER}" stroke="{INK}" stroke-width="3" stroke-dasharray="8 6"/>')
    b.append(rainy_g(x + 210, y + 60, 0.75, "worried"))
    b.append(_t(x + 20, y + 40, "Why it matters", 18, 800))
    b.append(_lines(x + 20, y + 100, ["These pollutants can harm", "fish and wildlife, kill native", "plants, foul drinking water", "and make places to play", "unsafe and unpleasant"], 15, 600))
    return _doc(id_, "What urban runoff carries",
                "Seven cards of pollutants in urban runoff, each with a small icon: sediment; oil, grease and toxic chemicals "
                "from motor vehicles; pesticides and nutrients from lawns and gardens; viruses, bacteria and nutrients from pet "
                "waste and failing septic systems; road salts; heavy metals from roof shingles, motor vehicles and other "
                "sources; and thermal pollution from streets, rooftops and other hard surfaces. An eighth card says these "
                "pollutants can harm fish and wildlife, kill native vegetation, foul drinking water and make recreation areas "
                "unsafe and unpleasant.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA, Nonpoint Source: Urban Areas (web page)")


# --------------------------------------------------------------------------------------------
# 35. Grab vs composite sampling


def grab_vs_composite() -> str:
    id_ = "grab-vs-composite-sampling"
    b = [ARROW_DEFS, _title("Grab sample or composite sample?",
                            "Two ways to sample a storm discharge, and how to get either one to the lab")]
    b.append(f'<rect x="40" y="122" width="1120" height="56" rx="14" fill="#FFF6DC" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(60, 157, "A storm counts when:", 17, 800))
    b.append(_t(252, 157, "more than 0.1 in. of rain, and at least 72 hours since the last storm over 0.1 in. (your permit may differ)", 15.5, 600))
    # grab panel
    b.append(f'<rect x="40" y="196" width="550" height="370" rx="18" fill="#E3F4FC" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(64, 232, "Grab sample", 22, 800, INK, family=DISPLAY))
    b.append(f'<path d="M70 330 H240" stroke="{INK}" stroke-width="30"/><path d="M70 330 H240" stroke="{CONCRETE}" stroke-width="24"/>')
    b.append(f'<path d="M240 322 Q270 330 285 380" stroke="{WATER}" stroke-width="12" fill="none" stroke-linecap="round"/>')
    b.append(f'<rect x="270" y="372" width="36" height="56" rx="6" fill="{PAPER}" stroke="{INK}" stroke-width="3"/><rect x="276" y="364" width="24" height="10" fill="{INK}"/>')
    b.append(f'<rect x="272" y="396" width="32" height="30" fill="{WATER}" opacity="0.5"/>')
    b.append(_lines(330, 270, ["One container, filled", "directly from the flow", "in one go"], 16, 700))
    b.append(_lines(64, 470, ["• Industrial permit applications: take it in the first 30 minutes",
                              "  of discharge, or as soon as practicable",
                              "• Report pH, temperature, cyanide, total phenols, residual chlorine,",
                              "  oil and grease and fecal bacteria from grab samples only",
                              "• Oil and grease: fill the glass bottle straight from the flow"], 14.5, 600))
    # composite panel
    b.append(f'<rect x="610" y="196" width="550" height="370" rx="18" fill="#DDF3E8" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(634, 232, "Flow-weighted composite", 22, 800, INK, family=DISPLAY))
    ox, oy = 640, 420
    b.append(f'<path d="M{ox} {oy} H{ox + 300} M{ox} {oy} V{oy - 150}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M{ox} {oy} C{ox + 40} {oy - 10} {ox + 60} {oy - 140} {ox + 100} {oy - 140} C{ox + 150} {oy - 140} {ox + 200} {oy - 40} {ox + 300} {oy - 16}" fill="none" stroke="{WATER}" stroke-width="4"/>')
    for t, h in ((30, 40), (60, 100), (90, 134), (120, 132), (150, 104), (180, 76), (210, 52), (240, 36), (270, 24)):
        b.append(f'<circle cx="{ox + t}" cy="{oy - h}" r="5.5" fill="{SUN}" stroke="{INK}" stroke-width="1.5"/>')
    b.append(_t(ox + 150, oy + 22, "Time (first 3 hours or the whole discharge)", 13, 700, MUTED, "middle"))
    b.append(_t(ox - 8, oy - 158, "Flow", 13, 700, MUTED))
    b.append(f'<rect x="990" y="300" width="56" height="80" rx="8" fill="{PAPER}" stroke="{INK}" stroke-width="3"/><rect x="996" y="330" width="44" height="46" fill="{WATER}" opacity="0.5"/>')
    b.append(_arrow("M948 340 H984", INK, 3))
    b.append(_lines(1060, 330, ["One", "combined", "sample"], 14, 700))
    b.append(_lines(634, 470, ["• A continuous sampler, or at least 3 aliquots each hour,",
                               "  at least 15 minutes apart, sized to flow",
                               "• Covers the first 3 hours or the whole discharge",
                               "• The lab runs one analysis on the combined sample",
                               "• Automatic samplers help, but cost more"], 14.5, 600))
    # handling chain
    steps = [("Label the bottle", "Site, outfall, time, sampler,", "test, preservative"),
             ("Keep it cold", "On ice, about 39 °F (4 °C);", "preserve at 6 °C or colder"),
             ("Chain of custody", "Form travels with the", "sample, signed at each hand-off"),
             ("Lab, on time", "Within each test's holding", "time; pH within 15 minutes")]
    for i, (h, l1, l2) in enumerate(steps):
        x = 40 + i * 284
        b.append(f'<rect x="{x}" y="590" width="262" height="100" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
        b.append(_num(x + 26, 618, i + 1, AQUA) + _t(x + 54, 625, h, 17, 800))
        b.append(_lines(x + 18, 656, [l1, l2], 13.5, 600, MUTED))
        if i < 3:
            b.append(_arrow(f"M{x + 264} 640 h16", INK, 3))
    return _doc(id_, "Grab sample or composite sample?",
                "A banner says a storm counts for sampling when it brings more than 0.1 inch of rain at least 72 hours after the "
                "last storm over 0.1 inch, unless the permit says otherwise. Left, grab sample: one container filled directly "
                "from the flow; for industrial permit applications take it in the first 30 minutes of discharge or as soon as "
                "practicable; pH, temperature, cyanide, total phenols, residual chlorine, oil and grease and fecal bacteria are "
                "reported from grab samples only; fill oil and grease bottles directly. Right, flow-weighted composite: a "
                "hydrograph with sample points combined into one sample; a continuous sampler or at least three aliquots an "
                "hour at least 15 minutes apart, covering the first three hours or the whole discharge, with one lab analysis. "
                "Bottom: label the bottle, keep it cold, use a chain-of-custody form, and get it to the lab within holding "
                "times, with pH tested within 15 minutes.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: 40 CFR 122.21(g)(7)(ii); EPA Industrial Stormwater Monitoring and Sampling Guide (2021) pp. 22-32")


# --------------------------------------------------------------------------------------------
# 36. Inspection report anatomy (EPA CGP)


def inspection_report() -> str:
    id_ = "inspection-report-anatomy"
    b = [ARROW_DEFS, _title("Anatomy of a construction inspection report",
                            "What EPA's 2022 CGP asks you to write down, and what happens next")]
    # report sheet
    b.append(f'<rect x="52" y="138" width="460" height="560" rx="10" fill="#EEF2F6" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<rect x="40" y="128" width="460" height="560" rx="10" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="210" y="116" width="120" height="26" rx="6" fill="{CONCRETE}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(64, 178, "Inspection report", 21, 800, INK, family=DISPLAY))
    b.append(_t(64, 202, "Done within 24 hours of the inspection", 14.5, 700, CORAL))
    rows = [("Date", ["The inspection date"]),
            ("Who inspected", ["Names and titles"]),
            ("Findings", ["What you saw, including problems that", "need maintenance or corrective action"]),
            ("Rain or snow trigger", ["Gauge or weather reading if a 0.25 in.", "storm (or 3.25 in. of snow) set it off"]),
            ("Unsafe areas", ["Which parts you could not inspect, and why"])]
    y = 238
    for i, (h, lines) in enumerate(rows):
        b.append(_num(80, y + 4, i + 1, SUN))
        b.append(_t(108, y + 11, h, 17, 800))
        b.append(_lines(108, y + 33, lines, 14, 500, MUTED))
        y += 38 + len(lines) * 19 + 6
    b.append(f'<path d="M64 {y + 4} H476" stroke="{INK}" stroke-width="1.5" stroke-dasharray="5 5"/>')
    b.append(_lines(64, y + 30, ["• Signed by the operator's signatory", "• Kept on site or easy to reach", "• Kept 3 years after coverage ends"], 15, 700))
    # flow
    def box(x, y, w, h, col, head, lines, hs=17, ls=13.5):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{col}" stroke="{INK}" stroke-width="2.5"/>'
                + _t(x + 16, y + 28, head, hs, 800) + _lines(x + 16, y + 52, lines, ls, 500, INK))
    b.append(box(700, 128, 300, 52, "#FFF6DC", "A problem is found", []))
    b.append(_arrow("M780 182 Q700 200 690 222", INK, 3))
    b.append(_arrow("M920 182 Q1000 200 1010 222", INK, 3))
    b.append(box(540, 226, 300, 168, "#E3F4FC", "Routine maintenance",
                 ["Minor repair or upkeep", "Start right away; finish by the", "close of the next business day", "(up to 7 days if you document why)", "Note it in the inspection report"]))
    b.append(box(860, 226, 300, 230, "#FFE3DC", "Corrective action",
                 ["Triggered when:", "• a significant repair or new", "  control is needed", "• the same fix is needed 3+ times",
                  "• a control is missing or wrong", "• water quality standards aren't met", "• a prohibited discharge happens"]))
    b.append(box(860, 470, 300, 118, "#FFE3DC", "Deadlines",
                 ["Act immediately; finish by next", "business day, or within 7 calendar", "days for a new control or big repair"]))
    b.append(_arrow("M1010 458 V466", INK, 3))
    b.append(_arrow("M1010 590 V596", INK, 3))
    b.append(box(540, 600, 620, 108, "#DDF3E8", "Corrective action log and SWPPP",
                 ["Log the condition within 24 h of finding it, and what you did within 24 h of finishing.",
                  "Each entry is signed; keep the log 3 years. Update the SWPPP within 7 days of the work,",
                  "and the site map when controls change."], 17, 13.5))
    b.append(rainy_g(690, 490, 0.95, "curious"))
    return _doc(id_, "Anatomy of a construction inspection report",
                "Left, a report sheet completed within 24 hours of an inspection, with five required items: the date, names and "
                "titles of inspectors, a summary of findings including problems needing maintenance or corrective action, the "
                "rain gauge or weather reading if a 0.25-inch storm or 3.25 inches of snow triggered the inspection, and any "
                "unsafe areas and why. It is signed, kept on site and kept three years after coverage ends. Right, a flow chart. "
                "Routine maintenance starts right away and is finished by the close of the next business day, or up to seven "
                "days if documented. Corrective action is triggered by a significant repair or new control, the same fix "
                "three or more times, a missing or wrong control, water quality standards not met, or a prohibited discharge; "
                "act immediately and finish by the next business day, or within seven calendar days for a new control or "
                "significant repair. Both lead to the corrective action log and SWPPP updates.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: EPA 2022 CGP Parts 2.1.4, 4.6.4, 4.7, 5.1, 5.2, 5.4 (pp. 11-12, 35-38)")


# --------------------------------------------------------------------------------------------
# 37-40. Shelby County (Memphis/Shelby County Stormwater Management Manual, 3rd ed.)

LOESS = "#E2C48F"
CYPRESS = "#2F6B4F"
SILT = "#8A4B2A"
WASH = "#F7EEDC"


def shelby_jurisdiction() -> str:
    id_ = "shelby-manual-jurisdiction"
    b = [_title("Where the Shelby manual applies",
                "Memphis and unincorporated Shelby County. The other six towns run their own rules")]
    b.append(f'<rect x="40" y="126" width="700" height="530" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    # county outline (schematic) and river
    b.append(f'<path d="M170 150 H720 V630 H190 C170 580 200 540 180 500 C160 450 200 410 176 360 C156 310 196 270 172 220 C160 190 176 170 170 150 Z" fill="{WASH}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<path d="M140 130 C190 190 120 250 150 320 C180 390 120 450 150 520 C170 570 140 620 160 660" fill="none" stroke="{SILT}" stroke-width="34" opacity="0.85"/>')
    b.append(f'<text x="96" y="420" transform="rotate(-82 96 420)" font-size="16" font-weight="800" fill="{INK}" font-family="{DISPLAY}">Mississippi River</text>')
    # Memphis (applies)
    b.append(f'<path d="M200 330 C230 290 330 280 400 300 C470 320 520 360 520 420 C520 480 470 540 400 560 C320 580 230 570 205 520 C190 470 185 380 200 330 Z" fill="#CFE8C9" stroke="{CYPRESS}" stroke-width="3"/>')
    b.append(_t(350, 440, "Memphis", 22, 800, CYPRESS, "middle", family=DISPLAY))
    b.append(_t(350, 466, "manual applies", 15, 700, CYPRESS, "middle"))
    # six towns (own programs)
    towns = [("Millington", 300, 190, 70, 34), ("Bartlett", 520, 300, 58, 34), ("Lakeland", 650, 300, 50, 30),
             ("Arlington", 660, 210, 52, 30), ("Germantown", 565, 470, 64, 36), ("Collierville", 660, 545, 56, 36)]
    for name, cx, cy, rx, ry in towns:
        b.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#E4E8ED" stroke="{MUTED}" stroke-width="2.5" stroke-dasharray="7 5"/>')
        b.append(_t(cx, cy + 6, name, 14, 800, INK, "middle"))
    b.append(_t(460, 618, "Unincorporated Shelby County: manual applies", 15, 800, SILT, "middle"))
    b.append(_t(700, 646, "Schematic, not to scale", 12.5, 600, MUTED, "end"))
    # legend + scope
    rx = 770
    b.append(f'<rect x="{rx}" y="126" width="390" height="250" rx="16" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(rx + 20, 160, "Who follows it", 19, 800))
    b.append(f'<rect x="{rx + 20}" y="178" width="34" height="22" rx="5" fill="#CFE8C9" stroke="{CYPRESS}" stroke-width="2.5"/>')
    b.append(_lines(rx + 66, 194, ["City of Memphis"], 15.5, 700))
    b.append(f'<rect x="{rx + 20}" y="214" width="34" height="22" rx="5" fill="{WASH}" stroke="{INK}" stroke-width="2"/>')
    b.append(_lines(rx + 66, 230, ["Unincorporated Shelby County"], 15.5, 700))
    b.append(f'<rect x="{rx + 20}" y="250" width="34" height="22" rx="11" fill="#E4E8ED" stroke="{MUTED}" stroke-width="2.5" stroke-dasharray="6 4"/>')
    b.append(_lines(rx + 66, 266, ["Arlington, Bartlett, Collierville,", "Germantown, Lakeland, Millington:", "outside the manual. Check that", "town's own stormwater rules"], 15, 600))
    b.append(f'<rect x="{rx}" y="394" width="390" height="262" rx="16" fill="#FFF6DC" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(rx + 20, 428, "Inside those limits it covers", 18, 800))
    b.append(_lines(rx + 20, 462, ["• Systems built in City or County", "  rights-of-way",
                                   "• Drainage easements across public", "  or private property",
                                   "• Easements for public use",
                                   "• All privately owned conveyance,", "  detention, retention and water", "  quality facilities"], 15, 600))
    b.append(rainy_g(1110, 434, 0.55, "curious"))
    b.append(_lines(40, 690, ["Near a city line? Confirm which government has jurisdiction before you act on a site or a complaint."], 15.5, 600, MUTED))
    return _doc(id_, "Where the Shelby manual applies",
                "A schematic map of Shelby County with the Mississippi River on the west. The City of Memphis and unincorporated "
                "Shelby County are shaded as areas where the Memphis/Shelby County Stormwater Management Manual applies. Six "
                "other incorporated towns, Arlington, Bartlett, Collierville, Germantown, Lakeland and Millington, are shown "
                "with dashed outlines as outside the manual. A box lists what the manual covers inside its limits: systems in "
                "City or County rights-of-way, drainage easements, easements for public use, and all privately owned "
                "conveyance, detention, retention and water quality facilities.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: Shelby manual (3rd ed.) 2.2.8, p. 13; CTAS Shelby County profile")


def shelby_bluff_to_river() -> str:
    id_ = "shelby-bluff-to-river"
    b = [ARROW_DEFS, _title("From the bluff to the big river",
                            "Shelby County's three landscapes, and why its streams behave the way they do (not to scale)")]
    b.append(f'<rect x="40" y="126" width="1120" height="420" rx="18" fill="{SKY}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_rain(560, 1100, 140, 190, 14))
    # ground profile: west (left) Mississippi & delta, bluff, uplands, creek bottom, uplands
    ground = "M40 380 H300 L330 360 C350 300 360 250 400 240 H620 C650 240 660 300 700 320 H820 C860 320 870 250 900 240 H1160"
    b.append(f'<path d="{ground} V546 H40 Z" fill="{LOESS}" stroke="{INK}" stroke-width="3"/>')
    # delta clay band
    b.append(f'<path d="M40 380 H300 L310 400 H40 Z" fill="#7C6A5A" opacity="0.6"/>')
    # fragipan line under uplands
    b.append(f'<path d="M410 300 H610 M910 300 H1150" stroke="{SILT}" stroke-width="5" stroke-dasharray="14 8"/>')
    # Mississippi river
    b.append(f'<path d="M60 370 H260 Q250 390 160 392 Q70 390 60 370 Z" fill="{BROWN_WATER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(160, 360, "Mississippi River", 15, 800, INK, "middle"))
    # channelized creek bottom
    b.append(f'<path d="M730 320 L745 300 H795 L810 320 Z" fill="{BROWN_WATER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(f'<path d="M730 320 L742 304 M810 320 L798 304" stroke="{INK}" stroke-width="2"/>')
    # backwater arrow
    b.append(f'<rect x="60" y="144" width="290" height="96" rx="12" fill="{PAPER}" stroke="{CORAL}" stroke-width="2.5"/>')
    b.append(_lines(76, 168, ["When the Mississippi floods, it backs", "up the Loosahatchie, Wolf and", "Nonconnah, so they can flood even", "with little flow of their own"], 13.5, 700))
    # buildings on bluff
    for x in (430, 470, 520):
        b.append(f'<rect x="{x}" y="200" width="30" height="40" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>')
    b.append(_tree(580, 210, 0.55) + _tree(960, 210, 0.55) + _tree(1040, 210, 0.55))
    # labels for landscapes
    labels = [(170, 430, "1  Mississippi Delta", ["Sandy or clayey topsoil; classic", "Sharkey clay soaks up little"]),
              (510, 340, "2  Memphis Bluff and Coastal Plain", ["Highest ground; some soils have a", "hardpan (fragipan) that limits percolation"]),
              (770, 370, "3  Creek and river bottoms", ["Collins, Convent, Falaya, Waverly soils:", "flood-prone, slow to infiltrate"])]
    for x, y, h, lines in labels:
        b.append(_t(x, y, h, 16, 800, INK, "middle"))
        b.append(_lines(x, y + 22, lines, 13.5, 600, INK, "middle"))
    b.append(_t(1000, 290, "Fragipan", 13.5, 800, SILT, "middle"))
    b.append(_t(770, 296, "Channelized creek", 13, 800, INK, "middle"))
    # aquifer band
    b.append(f'<rect x="40" y="474" width="1120" height="30" fill="#9AA4AE" opacity="0.7"/>')
    b.append(f'<rect x="40" y="504" width="1120" height="40" fill="#8FD3FF" opacity="0.8"/>')
    b.append(_t(60, 494, "Clay layer: protects the water below", 14, 800))
    b.append(_t(60, 530, "Memphis aquifer (Memphis Sand): Shelby County's main drinking water supply", 14, 800))
    # facts strip
    facts = [("784 sq mi", "county area; elevation about 200-440 ft"),
             ("54 in.", "average yearly rain, heaviest in winter and spring"),
             ("1900-1970", "when most channels were dug straight"),
             ("#1 problem", "streams heavy with eroded soil")]
    for i, (big, small) in enumerate(facts):
        x = 40 + i * 284
        b.append(f'<rect x="{x}" y="566" width="268" height="110" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
        b.append(_t(x + 18, 604, big, 24, 800, SILT, family=DISPLAY))
        words, line, out = small.split(), "", []
        for w in words:
            if len(line) + len(w) > 30:
                out.append(line); line = w
            else:
                line = (line + " " + w).strip()
        out.append(line)
        b.append(_lines(x + 18, 632, out, 14.5, 600, MUTED))
    b.append(rainy_g(1110, 170, 0.6, "happy"))
    return _doc(id_, "From the bluff to the big river",
                "A west-to-east cross-section of Shelby County, not to scale. On the west, the Mississippi River and the "
                "Mississippi Delta, with clayey Sharkey soils. Then the Memphis Bluff and West Tennessee Coastal Plain uplands, "
                "where some soils have a fragipan that limits percolation. Then creek and river bottoms with a straight, "
                "channelized creek and flood-prone, slow-infiltrating soils. An arrow shows Mississippi River floods backing up "
                "the tributaries. Under everything, a clay layer protects the Memphis aquifer, the county's main drinking water "
                "supply. Facts: 784 square miles, elevations about 200 to 440 feet, about 54 inches of rain a year, most "
                "channels dug 1900 to 1970, and sediment is the biggest water quality problem.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Sources: Shelby manual (3rd ed.) 1.5, pp. 4-8, and 2.5.7, p. 19; CAESER, The Memphis aquifer")


def shelby_plan_review() -> str:
    id_ = "shelby-plan-review-flow"
    b = [ARROW_DEFS, _title("A project's path under the Shelby manual",
                            "From preliminary plan to long-term maintenance, for the stormwater system")]
    steps = [("Preliminary plan", "#FFF6DC", "3.5.3, p. 33",
              ["To the Land Use Control", "Board. Shows existing and", "proposed watercourses,", "subbasin acreage, inflow", "and outflow points, and", "effects on a receiving pipe"]),
             ("Technical review", "#E3F4FC", "3.5.4, p. 34",
              ["The Technical Review", "Committee (County and City", "public works, engineering,", "planning, code enforcement)", "checks policies, laws and", "a reasonable degree of", "flood safety"]),
             ("Design and build", "#DDF3E8", "2.8.5, 3.6, pp. 24-35",
              ["Use the City engineering", "checklists, including the", "post-construction runoff", "control plan checklist.", "Required detention goes in", "first and may serve as a", "sediment trap"]),
             ("As-built", "#F1E8FF", "3.8, p. 37",
              ["Before bonds are released:", "geo-referenced survey by a", "TN surveyor; a TN engineer", "certifies it matches the", "design; as-built pond", "storage stated"]),
             ("Inspect and maintain", "#FFE3DC", "3.9, pp. 37-38",
              ["An Inspection and", "Maintenance Agreement", "signed by the owner;", "inspection reports to the", "City or County every year"])]
    for i, (h, col, cite, lines) in enumerate(steps):
        x = 40 + i * 226
        b.append(f'<rect x="{x}" y="130" width="208" height="370" rx="16" fill="{col}" stroke="{INK}" stroke-width="3"/>')
        b.append(_num(x + 28, 164, i + 1))
        b.append(_lines(x + 54, 160, h.split(" ", 1) if len(h) > 14 else [h], 17, 800))
        b.append(_lines(x + 16, 226, lines, 13.5, 600))
        b.append(_t(x + 16, 480, cite, 12.5, 700, MUTED))
        if i < 4:
            b.append(_arrow(f"M{x + 210} 315 h14", INK, 4))
    b.append(f'<rect x="40" y="524" width="1120" height="110" rx="16" fill="{PAPER}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(64, 558, "Along the way", 18, 800))
    b.append(_lines(64, 588, ["Every certified product needs a Tennessee-registered professional (2.2.9, p. 13). Where a project could raise peaks",
                              "downstream, the Designer reports detention routing effects to the City or County Engineer (2.8.5.3, p. 25)."], 15, 500))
    b.append(rainy_g(1120, 574, 0.5, "happy"))
    return _doc(id_, "A project's path under the Shelby manual",
                "Five steps for a project's stormwater system under the Memphis/Shelby County manual. 1, preliminary plan to the "
                "Land Use Control Board, showing watercourses, subbasin acreage, inflow and outflow points and effects on a "
                "receiving pipe. 2, technical review by the Technical Review Committee for policy and legal compliance and a "
                "reasonable degree of flood safety. 3, design and build using City engineering checklists, with required "
                "detention installed first and usable as a sediment trap. 4, as-built survey and engineer certification before "
                "bonds are released. 5, an Inspection and Maintenance Agreement signed by the owner with yearly inspection "
                "reports. Note: certified products need Tennessee-registered professionals, and downstream detention routing "
                "effects are reported to the City or County Engineer.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: Shelby manual (3rd ed.) 2.2.9, 2.8.5, 3.5-3.9, pp. 13-38")


def shelby_maintenance_agreement() -> str:
    id_ = "shelby-maintenance-agreement"
    b = [ARROW_DEFS, _title("The Shelby Inspection and Maintenance Agreement",
                            "What keeps a development's stormwater control measures working after construction")]
    # document
    b.append(f'<rect x="52" y="140" width="500" height="540" rx="10" fill="#EEF2F6" stroke="{INK}" stroke-width="2"/>')
    b.append(f'<rect x="40" y="128" width="500" height="540" rx="10" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>')
    b.append(_t(64, 172, "Inspection and Maintenance", 20, 800, INK, family=DISPLAY))
    b.append(_t(64, 198, "Agreement", 20, 800, INK, family=DISPLAY))
    b.append(_t(64, 230, "Made of two parts:", 16, 800, SILT))
    b.append(_num(84, 262, 1, SUN) + _lines(112, 268, ["Maintenance Agreement Plan, signed by", "the Developer or the SCM owner"], 15, 600))
    b.append(_num(84, 324, 2, SUN) + _lines(112, 330, ["TDEC Post-Construction Runoff", "Control Plan"], 15, 600))
    b.append(f'<path d="M64 372 H516" stroke="{INK}" stroke-width="1.5" stroke-dasharray="5 5"/>')
    b.append(_t(64, 402, "The agreement must:", 16, 800, SILT))
    b.append(_lines(64, 430, ["• Go to the City or County with the planned",
                              "  development and site plan applications",
                              "• Make the property owner responsible for",
                              "  inspecting and maintaining the SCMs and",
                              "  private system parts outside the right-of-way",
                              "• Include a plat or system map locating",
                              "  easements and SCMs",
                              "• Be signed by the Developer or SCM owner"], 15, 600))
    # requirements
    rx = 590
    b.append(f'<rect x="{rx}" y="128" width="570" height="200" rx="16" fill="#DDF3E8" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(rx + 20, 162, "What it requires", 19, 800))
    b.append(_lines(rx + 20, 196, ["As-built plans of the post-construction runoff control", "plan, certified by a Tennessee professional surveyor,",
                                    "submitted to the City or County"], 15.5, 600))
    b.append(f'<rect x="{rx + 20}" y="262" width="530" height="50" rx="12" fill="{SUN}" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(rx + 40, 294, "Inspection reports to the City or County every year", 17, 800))
    b.append(f'<rect x="{rx}" y="346" width="570" height="150" rx="16" fill="#E3F4FC" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(rx + 20, 380, "Who it covers", 19, 800))
    b.append(_lines(rx + 20, 412, ["TDEC stormwater control measures in a development or", "significant redevelopment, which must be maintained and",
                                    "periodically inspected"], 15.5, 600))
    b.append(f'<rect x="{rx}" y="514" width="570" height="154" rx="16" fill="#FFF6DC" stroke="{INK}" stroke-width="2.5"/>')
    b.append(_t(rx + 20, 548, "A credential to know", 19, 800))
    b.append(_lines(rx + 20, 580, ["The manual lists TDEC's SCM Inspection and Maintenance", "Certification among the Tennessee credentials a project",
                                    "may require."], 15.5, 600))
    b.append(rainy_g(1110, 620, 0.55, "happy"))
    return _doc(id_, "The Shelby Inspection and Maintenance Agreement",
                "Left, an agreement document made of a Maintenance Agreement Plan signed by the Developer or SCM owner and a TDEC "
                "Post-Construction Runoff Control Plan. It must be submitted with planned development and site plan "
                "applications, make the property owner responsible for inspecting and maintaining SCMs and private system parts "
                "outside the right-of-way, include a plat or system map of easements and SCMs, and be signed. Right: it "
                "requires surveyor-certified as-built plans and yearly inspection reports to the City or County; it covers TDEC "
                "stormwater control measures in development or significant redevelopment; and the manual lists TDEC's SCM "
                "Inspection and Maintenance Certification among Tennessee credentials.",
                "".join(b), "Outfall Academy · CC BY-NC 4.0 · Source: Shelby manual (3rd ed.) 3.9, pp. 37-38; Table B.1, p. 127")


DIAGRAMS = {
    "runoff-to-creek": runoff_to_creek,
    "six-minimum-control-measures": six_mcms,
    "silt-fence-installation": silt_fence,
    "outfall-screening-indicators": outfall_indicators,
    "outfall-designations": outfall_designations,
    "ms4-permit-cycle": ms4_permit_cycle,
    "stabilization-deadlines": stabilization_deadlines,
    "construction-exit-track-out": construction_exit,
    "inlet-protection": inlet_protection,
    "erosion-vs-sediment-control": erosion_vs_sediment,
    "salt-storage": salt_storage,
    "idde-tracing-up-the-network": idde_tracing,
    "spill-response-plan": spill_response,
    "storm-drain-cleaning": storm_drain_cleaning,
    "bioretention-cross-section": bioretention_section,
    "cgp-inspection-schedule": cgp_inspections,
    "permeable-pavement-layers": permeable_pavement,
    "vehicle-wash-water": vehicle_washing,
    "outreach-strategy-steps": outreach_steps,
    "concrete-washout": concrete_washout,
    "construction-dewatering": dewatering,
    "swppp-contents": swppp_contents,
    "idde-flow-chart-method": idde_flow_chart,
    "wet-pond": wet_pond,
    "grassed-swale": grassed_swale,
    "sand-filter": sand_filter,
    "green-roof-layers": green_roof,
    "clean-water-act-to-permits": cwa_to_permit,
    "ms4-annual-report-cycle": ms4_annual_report,
    "swmm-model-objects": swmm_objects,
    "bioretention-maintenance-walkthrough": bioretention_maintenance,
    "bioretention-plant-health": bioretention_plant_health,
    "rainwater-cistern-system": cistern_system,
    "common-stormwater-pollutants": stormwater_pollutants,
    "grab-vs-composite-sampling": grab_vs_composite,
    "inspection-report-anatomy": inspection_report,
    "shelby-manual-jurisdiction": shelby_jurisdiction,
    "shelby-bluff-to-river": shelby_bluff_to_river,
    "shelby-plan-review-flow": shelby_plan_review,
    "shelby-maintenance-agreement": shelby_maintenance_agreement,
}


def write_diagrams(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for id_, fn in DIAGRAMS.items():
        p = out_dir / f"{id_}.svg"
        p.write_text(fn(), encoding="utf-8")
        written.append(p)
    return written
