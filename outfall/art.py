"""Drawings for the public site: Rainy the raindrop, topic icons, the header wave and the landscape footer.

All inline SVG, so pages need no image files. Navy outlines and flat fills, matching the site's palette.
"""
from __future__ import annotations

import math

INK = "#13294B"
AQUA = "#3FD0C9"
GREEN = "#1B7F5A"
LEAF = "#2A9A6E"
SUN = "#FFC845"
CORAL = "#FF6B4A"

DROP = "M0 -34 C-14 -12 -22 0 -22 12 A22 22 0 0 0 22 12 C22 0 14 -12 0 -34 Z"


def _face(mood: str) -> str:
    eyes = f'<circle cx="-6" cy="-2" r="2.4" fill="{INK}"/><circle cx="6" cy="-2" r="2.4" fill="{INK}"/>'
    if mood == "worried":
        return eyes + (f'<path d="M-6 9 Q-3 6 0 9 T6 9" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>'
                       f'<path d="M-10 -9 L-3 -7 M10 -9 L3 -7" stroke="{INK}" stroke-width="2.2" stroke-linecap="round"/>')
    if mood == "curious":
        return eyes + (f'<circle cx="2" cy="8" r="3" fill="none" stroke="{INK}" stroke-width="2.2"/>'
                       f'<path d="M-10 -10 Q-6 -13 -2 -10" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round"/>')
    return eyes + f'<path d="M-7 5 Q0 12 7 5" fill="none" stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>'


def rainy_g(x: float = 0, y: float = 0, s: float = 1.0, mood: str = "happy") -> str:
    """Rainy as an SVG group, centred on (x, y) at scale s."""
    return (f'<g transform="translate({x},{y}) scale({s})"><path d="{DROP}" fill="{AQUA}" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M-10 0 Q-12 8 -8 14" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>'
            f'<g transform="translate(2,10)">{_face(mood)}</g></g>')


def rainy(size: int = 48, mood: str = "happy", label: str = "") -> str:
    a11y = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return f'<svg class="rainy" viewBox="-30 -40 60 80" width="{size}" height="{round(size * 4 / 3)}" {a11y}>{rainy_g(0, 0, 1, mood)}</svg>'


def logo(size: int = 36) -> str:
    return f'<svg viewBox="-30 -40 60 80" width="{round(size * 0.75)}" height="{size}" aria-hidden="true">{rainy_g()}</svg>'


def rainy_hero() -> str:
    rain = "".join(f'<path d="M{x} {y}l-8 18"/>' for x, y in ((30, 30), (190, 14), (176, 96), (20, 120), (86, 6), (214, 150)))
    return (f'<svg viewBox="0 0 240 240" width="240" height="240" aria-hidden="true">'
            f'<g stroke="#8FD3FF" stroke-width="5" stroke-linecap="round" opacity="0.75">{rain}</g>'
            f'{rainy_g(120, 128, 2.6, "happy")}</svg>')


_ICONS = {
    "construction": f'<rect x="10" y="44" width="44" height="6" rx="3" fill="{INK}"/><path d="M32 8 L44 44 H20 Z" fill="{CORAL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><path d="M26 26 H38 M23 35 H41" stroke="#FFFFFF" stroke-width="4"/>',
    "permits": f'<rect x="14" y="6" width="34" height="46" rx="4" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/><path d="M21 17 H41 M21 25 H41 M21 33 H33" stroke="{INK}" stroke-width="3" stroke-linecap="round"/><circle cx="44" cy="46" r="10" fill="{GREEN}" stroke="{INK}" stroke-width="3"/><path d="M39 46 l4 4 l6-7" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>',
    "design": f'<path d="M4 30 Q32 58 60 30" fill="{AQUA}" stroke="{INK}" stroke-width="3"/><path d="M2 30 H62" stroke="{INK}" stroke-width="3" stroke-linecap="round"/><path d="M16 30 V16 M16 20 Q10 14 12 8 M16 22 Q22 16 22 10 M46 30 V18 M46 22 Q40 16 42 10" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linecap="round"/>',
    "field": f'<rect x="4" y="16" width="30" height="22" rx="4" fill="#C9D3DD" stroke="{INK}" stroke-width="3"/><circle cx="34" cy="27" r="13" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/><circle cx="34" cy="27" r="7" fill="{INK}"/><path d="M40 44 q4 6 0 10 M48 42 q4 6 0 10" fill="none" stroke="{AQUA}" stroke-width="3" stroke-linecap="round"/>',
    "operations": f'<path d="M40 6 L24 38" stroke="#7A4A2A" stroke-width="5" stroke-linecap="round"/><path d="M14 36 L34 42 L28 56 L6 50 Z" fill="{SUN}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><path d="M12 50 l4-9 M19 52 l4-9 M26 54 l3-8" stroke="{INK}" stroke-width="2"/>',
    "credentials": f'<path d="M22 40 L16 60 L26 55 L30 62 L34 44 Z M42 40 L48 60 L38 55 L34 62 L30 44 Z" fill="{CORAL}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/><circle cx="32" cy="26" r="20" fill="{SUN}" stroke="{INK}" stroke-width="3"/><path d="M24 26 l6 6 l10-12" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>',
    "contractor": f'<path d="M40 4 V40" stroke="#7A4A2A" stroke-width="5" stroke-linecap="round"/><path d="M30 40 H50 V50 Q40 62 30 50 Z" fill="#C9D3DD" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><path d="M6 56 Q16 44 26 56 Z" fill="#B07B4A" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>',
}


def icon(kind: str, size: int = 64) -> str:
    return f'<svg class="icon" viewBox="0 0 64 64" width="{size}" height="{size}" aria-hidden="true">{_ICONS[kind]}</svg>'


def wave(fill: str = "#FFFFFF") -> str:
    d = "M0 0 H1440 V6 " + "".join(f"Q{1440 - 60 - 120 * i} 16 {1440 - 120 - 120 * i} 6 " for i in range(12)) + "Z"
    return (f'<svg class="wave" viewBox="0 0 1440 16" preserveAspectRatio="none" aria-hidden="true">'
            f'<path d="{d}" fill="{fill}"/></svg>')


def ground_strip() -> str:
    plants = "".join(
        f'<path d="M{x} 20 Q{x - 7} 10 {x - 9} 2 Q{x - 1} 8 {x} 20 Q{x + 5} 8 {x + 11} 4 Q{x + 8} 14 {x} 20Z" fill="{LEAF}" stroke="#0E5A3F" stroke-width="1.5"/>'
        for x in (500, 560, 620, 672))
    return (f'<svg class="ground" viewBox="0 0 700 40" preserveAspectRatio="none" aria-hidden="true">'
            f'<path d="M0 18 Q 175 4 350 16 T 700 12 V40 H0Z" fill="{GREEN}"/>{plants}</svg>')


def landscape() -> str:
    plants = "".join(
        f'<path d="M{x} 80 Q{x - 10} 66 {x - 14} 54 Q{x - 2} 62 {x} 80 Q{x + 4} 62 {x + 14} 56 Q{x + 10} 70 {x} 80Z" fill="{LEAF}" stroke="{INK}" stroke-width="2"/>'
        f'<circle cx="{x}" cy="{56 if i % 2 else 62}" r="5" fill="{CORAL if i % 2 else SUN}" stroke="{INK}" stroke-width="2"/>'
        for i, x in enumerate(range(950, 1120, 34)))
    houses = "".join(
        f'<g transform="translate({x},38)"><path d="M0 18 L16 4 L32 18 Z" fill="{roof}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
        f'<rect x="3" y="18" width="26" height="22" fill="{wall}" stroke="{INK}" stroke-width="2.5"/><rect x="18" y="26" width="7" height="14" fill="{INK}"/></g>'
        for x, wall, roof in ((260, "#FFFFFF", CORAL), (304, SUN, INK), (348, "#E9FBF8", AQUA)))
    return (f'<svg class="landscape" viewBox="0 0 1440 120" preserveAspectRatio="xMidYMax slice" aria-hidden="true">'
            f'<path d="M0 70 Q 200 30 420 62 T 860 50 T 1440 58 V120 H0Z" fill="{LEAF}" stroke="{INK}" stroke-width="3"/>'
            f'{houses}<path d="M0 92 Q 360 76 720 90 T 1440 86 V120 H0Z" fill="{GREEN}"/>'
            f'<path d="M1180 120 Q 1240 92 1320 96 T 1440 84 V120Z" fill="{AQUA}" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M920 80 H1130" stroke="#7A4A2A" stroke-width="8" stroke-linecap="round"/>{plants}'
            f'{rainy_g(1160, 62, 0.7, "happy")}</svg>')


def seal(size: int = 72) -> str:
    pts = " ".join(f"{50 + (46 if i % 2 == 0 else 41) * math.cos(math.pi * i / 24):.1f},"
                   f"{50 + (46 if i % 2 == 0 else 41) * math.sin(math.pi * i / 24):.1f}" for i in range(48))
    return (f'<svg viewBox="0 0 100 100" width="{size}" height="{size}" aria-hidden="true">'
            f'<polygon points="{pts}" fill="{SUN}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<circle cx="50" cy="50" r="33" fill="#FFFFFF" stroke="{INK}" stroke-width="2.5"/>{rainy_g(50, 52, 0.95)}</svg>')
