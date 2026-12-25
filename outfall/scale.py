"""The laptop scale: head tags that show a site page on a laptop as Chrome does at 80% zoom.

Only pages of our own sites get these. Course packages for other training systems (SCORM, cmi5) run in a frame
on someone else's page, so they are built without them.
"""
from __future__ import annotations

from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"


def scale_tag() -> str:
    """The script, inline: it must run before the first paint, also on a locked page that is decrypted in place."""
    return f'<script>{(ASSETS / "scale.js").read_text(encoding="utf-8").strip()}</script>\n'


def player_scale_tags() -> str:
    """For a module player on a client review site. Goes last in the head, after the player's own styles."""
    return scale_tag() + '<link rel="stylesheet" href="player-scale.css">\n'
