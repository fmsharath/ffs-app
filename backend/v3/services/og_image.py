"""Deterministic Open Graph preview image generator.

Renders a branded, byte-stable PNG suitable for social/messaging previews
(WhatsApp, iMessage, Slack, LinkedIn, Twitter, Teams, email). Generation
is purely deterministic — same inputs produce the same PNG bytes on any
host. No AI, no external calls.

Design intent:
- 1200 x 630 canvas (industry standard OG aspect ratio).
- Solid brand background (#0F1E47) with a gold accent bar (#C6A052).
- Two text lines: eyebrow ("FFQ · Reflection shared") and title.
- Optional footer line (expiry date short form).

The image is cached in-memory. First request generates + caches; subsequent
requests hit the cache directly.
"""
from __future__ import annotations

import io
import logging
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

_log = logging.getLogger("ffq.v3.og_image")

# Brand palette (kept identical to the frontend Reflection UI).
BG = (15, 30, 71)         # #0F1E47
ACCENT = (198, 160, 82)   # #C6A052
INK = (255, 255, 255)
MUTED = (200, 205, 213)

WIDTH = 1200
HEIGHT = 630
MARGIN = 80


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    """Best-effort font loader. Falls back to Pillow's built-in bitmap font
    if no TrueType face is available on the host.
    """
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


def render_share_og_png(
    *,
    eyebrow: str = "FFQ · A shared reflection",
    title: str = "A private, deterministic view — no AI-written prose.",
    footer: Optional[str] = None,
) -> bytes:
    """Return PNG bytes for the given text triple. Deterministic."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    # Gold accent bar (top-left)
    draw.rectangle([(0, 0), (10, HEIGHT)], fill=ACCENT)
    # Small badge dot
    draw.ellipse([(MARGIN, MARGIN), (MARGIN + 44, MARGIN + 44)], fill=ACCENT)

    # Eyebrow
    eye_font = _load_font(28)
    draw.text(
        (MARGIN, MARGIN + 80),
        eyebrow.upper(),
        fill=ACCENT,
        font=eye_font,
    )

    # Title (wrap manually into 2 lines if long)
    title_font = _load_font(52)
    max_chars = 32
    lines: list[str] = []
    words = title.split(" ")
    line = ""
    for w in words:
        candidate = (line + " " + w).strip()
        if len(candidate) > max_chars and line:
            lines.append(line)
            line = w
        else:
            line = candidate
    if line:
        lines.append(line)
    if len(lines) > 3:
        lines = lines[:3]
        lines[-1] = lines[-1].rstrip() + "…"

    y = MARGIN + 140
    for ln in lines:
        draw.text((MARGIN, y), ln, fill=INK, font=title_font)
        y += 66

    # Footer
    if footer:
        foot_font = _load_font(22)
        draw.text((MARGIN, HEIGHT - MARGIN - 30), footer, fill=MUTED, font=foot_font)

    # Bottom-right integrity mark
    mark_font = _load_font(18)
    mark = "Financial Fitness Quotient"
    _bbox = draw.textbbox((0, 0), mark, font=mark_font)
    mark_w = _bbox[2] - _bbox[0]
    draw.text((WIDTH - MARGIN - mark_w, HEIGHT - MARGIN - 30),
              mark, fill=MUTED, font=mark_font)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Simple in-memory cache. Key = (eyebrow, title, footer).
# ---------------------------------------------------------------------------
_CACHE: dict[Tuple[str, str, Optional[str]], bytes] = {}
_CACHE_MAX = 128


def cached_share_og(
    *,
    eyebrow: str,
    title: str,
    footer: Optional[str] = None,
) -> bytes:
    """Cache-aware wrapper. Bounded cache (evicts oldest on overflow)."""
    key = (eyebrow, title, footer)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    png = render_share_og_png(eyebrow=eyebrow, title=title, footer=footer)
    if len(_CACHE) >= _CACHE_MAX:
        # FIFO-ish eviction — remove the first inserted key
        try:
            _CACHE.pop(next(iter(_CACHE)))
        except StopIteration:
            pass
    _CACHE[key] = png
    return png
