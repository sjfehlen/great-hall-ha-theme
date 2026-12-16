"""The four houses of the Great Hall, and the hall they share.

Each house names its colours by hue and role; the build turns them into
full Home Assistant colour scales, picks every shade so text reads, and
writes the theme file. Change a colour here, then run `python3 tools/build.py`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# The hall itself, the same for every house.
HALL = {
    "dark": {
        # The hall at night: charred stone, oak, candlelight.
        "page": "#14110f",
        "sunken": "#1d1915",
        "card": "#241f1a",
        "header": "#0e0c0a",
        "text": "#efe3c8",
        "text-secondary": "#b9a987",
        "text-disabled": "#6f6451",
        "ink": "255,255,255",
        "stone_hue": 70,
    },
    "light": {
        # The hall by day: aged parchment, sepia ink, brass.
        "page": "#e9dcbc",
        "sunken": "#dccba3",
        "card": "#f4ead0",
        "header": "#3a2a17",
        "text": "#2b2118",
        "text-secondary": "#5e4d38",
        "text-disabled": "#9c8b6e",
        "ink": "90,60,20",
        "stone_hue": 80,
    },
}

# Status colours, by OKLCH hue. A house moves one when it would look like
# its own primary colour.
STATUS_HUES = {"danger": 25, "warning": 62, "success": 150}


@dataclass(frozen=True)
class House:
    """One house: its name, story, and colours by OKLCH hue and chroma."""

    name: str
    story: str
    # The house colour: buttons, links, switches.
    primary_hue: float
    primary_chroma: float
    # The second colour: the accent, the count next to Settings, info.
    accent_hue: float
    accent_chroma: float
    # Gilt is the trim of frames and titles, glow the candlelight, both as
    # `r,g,b` so CSS can lay them over at any opacity.
    gilt: dict[str, str]
    glow: dict[str, str]
    # A simple heraldic charge for the banners, as SVG drawn in a box from
    # -30 to 30, stroked and filled with `currentColor`.
    charge: str
    status_hues: dict[str, float] = field(default_factory=dict)


HOUSES = (
    House(
        name="Great Hall Lion",
        story=(
            "Scarlet and gold. Scarlet leads: buttons, links and switches.\n"
            "Gold is the accent, the trim of every frame and the candlelight.\n"
            "Danger leans to crimson-rose so it stays apart from the scarlet."
        ),
        primary_hue=31,
        primary_chroma=0.21,
        accent_hue=86,
        accent_chroma=0.14,
        gilt={"dark": "211,166,37", "light": "138,106,16"},
        glow={"dark": "255,170,70", "light": "217,142,4"},
        # A sun in splendour.
        charge=(
            "<circle r='9'/><path d='M0-26 3-12-3-12ZM0 26 3 12-3 12ZM-26 0-12 3-12-3Z"
            "M26 0 12 3 12-3ZM-18-18-6-10-10-6ZM18 18 6 10 10 6ZM18-18 10-6 6-10Z"
            "M-18 18-10 6-6 10Z'/>"
        ),
        status_hues={"danger": 4},
    ),
    House(
        name="Great Hall Serpent",
        story=(
            "Emerald and silver. Emerald leads: buttons, links and switches.\n"
            "Silver is the accent and the trim of every frame, with a green\n"
            "candle glow. Success turns teal so it stays apart from the emerald."
        ),
        primary_hue=156,
        primary_chroma=0.15,
        accent_hue=165,
        accent_chroma=0.015,
        gilt={"dark": "170,181,174", "light": "90,100,94"},
        glow={"dark": "80,200,130", "light": "40,130,80"},
        # A serpent, coiled once.
        charge=(
            "<path fill='none' stroke='currentColor' stroke-width='5' stroke-linecap='round' "
            "d='M-14 24C-26 12-6 4 0 0S20-14 8-22C2-26-6-22-6-16'/><circle cx='-6' cy='-16' r='4'/>"
        ),
        status_hues={"success": 215},
    ),
    House(
        name="Great Hall Eagle",
        story=(
            "Sapphire and bronze. Sapphire leads: buttons, links and switches.\n"
            "Bronze is the accent and the trim of every frame, under a cool\n"
            "blue candle glow."
        ),
        primary_hue=262,
        primary_chroma=0.16,
        accent_hue=68,
        accent_chroma=0.09,
        gilt={"dark": "176,141,87", "light": "122,90,42"},
        glow={"dark": "110,150,255", "light": "63,111,176"},
        # Wings spread: three chevrons.
        charge=(
            "<path fill='none' stroke='currentColor' stroke-width='5' stroke-linejoin='round' "
            "d='M-26-6 0 8 26-6M-22 6 0 18 22 6M-16 18 0 26 16 18'/><circle cy='-12' r='6'/>"
        ),
    ),
    House(
        name="Great Hall Badger",
        story=(
            "Yellow and black. Yellow leads: buttons, links and switches, with\n"
            "coal-dark text on them. The accent is umber, the trim is gold.\n"
            "Danger leans crimson and warnings orange, apart from the yellow."
        ),
        primary_hue=88,
        primary_chroma=0.17,
        accent_hue=70,
        accent_chroma=0.04,
        gilt={"dark": "224,168,0", "light": "176,127,0"},
        glow={"dark": "255,210,90", "light": "230,170,40"},
        # A bend between two paws: a diagonal stripe and two pads.
        charge=(
            "<path d='M-26-18-18-26 26 18 18 26Z'/><circle cx='-12' cy='12' r='7'/>"
            "<circle cx='12' cy='-12' r='7'/>"
        ),
        status_hues={"danger": 5, "warning": 44},
    ),
)
