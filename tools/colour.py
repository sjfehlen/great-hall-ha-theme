"""Colour maths for the Great Hall themes: WCAG contrast and OKLab/OKLCH.

Used by the build to pick colours that read, and by the tests to prove it.
"""

from __future__ import annotations

import math

AA_TEXT = 4.5
AA_NON_TEXT = 3.0


def hex_to_rgb(colour: str) -> tuple[float, float, float]:
    """Return red, green and blue of `#rrggbb`, 0 to 1."""
    colour = colour.lstrip("#")
    return tuple(int(colour[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    """Return `#rrggbb` for red, green and blue, 0 to 1, clamped."""
    return "#" + "".join(f"{round(max(0.0, min(1.0, c)) * 255):02x}" for c in rgb)


def _to_linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _to_gamma(channel: float) -> float:
    return 12.92 * channel if channel <= 0.0031308 else 1.055 * channel ** (1 / 2.4) - 0.055


def luminance(colour: str) -> float:
    """Return the WCAG relative luminance of a colour."""
    red, green, blue = (_to_linear(c) for c in hex_to_rgb(colour))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    """Return the WCAG contrast ratio of two colours."""
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def blend(top: str, bottom: str, opacity: float) -> str:
    """Return `top` laid over `bottom` at an opacity, in sRGB like a browser."""
    return rgb_to_hex(
        tuple(t * opacity + b * (1 - opacity) for t, b in zip(hex_to_rgb(top), hex_to_rgb(bottom)))  # type: ignore[arg-type]
    )


def to_oklab(colour: str) -> tuple[float, float, float]:
    """Return a colour in OKLab."""
    r, g, b = (_to_linear(c) for c in hex_to_rgb(colour))
    l_ = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m_ = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s_ = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = (math.copysign(abs(v) ** (1 / 3), v) for v in (l_, m_, s_))
    return (
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    )


def _oklab_to_linear(lab: tuple[float, float, float]) -> tuple[float, float, float]:
    lightness, a, b = lab
    l_ = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )


def oklch(lightness: float, chroma: float, hue: float) -> str:
    """Return `#rrggbb` for an OKLCH colour, chroma reduced until it fits sRGB."""
    while True:
        a = chroma * math.cos(math.radians(hue))
        b = chroma * math.sin(math.radians(hue))
        linear = _oklab_to_linear((lightness, a, b))
        if all(-1e-4 <= c <= 1 + 1e-4 for c in linear) or chroma <= 0:
            return rgb_to_hex(tuple(_to_gamma(max(0.0, min(1.0, c))) for c in linear))  # type: ignore[arg-type]
        chroma = max(0.0, chroma - 0.002)


def to_oklch(colour: str) -> tuple[float, float, float]:
    """Return a colour in OKLCH."""
    lightness, a, b = to_oklab(colour)
    return lightness, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def distance(first: str, second: str) -> float:
    """Return how different two colours look: their distance in OKLab."""
    return math.dist(to_oklab(first), to_oklab(second))


def reaching(colour: str, against: str, minimum: float, *, step: float = 0.005) -> str:
    """Return `colour`, lightened or darkened until it reads on `against`.

    Keeps hue and chroma; moves away from the background's lightness.
    """
    if contrast(colour, against) >= minimum:
        return colour
    lightness, chroma, hue = to_oklch(colour)
    direction = 1 if luminance(against) < 0.18 else -1
    while 0 <= lightness <= 1:
        lightness += direction * step
        candidate = oklch(lightness, chroma, hue)
        if contrast(candidate, against) >= minimum:
            return candidate
    return "#ffffff" if direction > 0 else "#000000"
