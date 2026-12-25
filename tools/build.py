"""Build themes/great-hall.yaml from the houses, the uix styles and the art.

    python3 tools/build.py          write the theme file
    python3 tools/build.py --check  fail if the theme file is out of date

Every colour is written out in full for each house and mode, with no YAML
merge keys: Home Assistant warns about a key set both by a merge and on
top of it, and a file with nothing merged has nothing to warn about.
"""

from __future__ import annotations

import json
from pathlib import Path
import random
import re
from string import Template
import sys

sys.path.insert(0, str(Path(__file__).parent))

from colour import (  # noqa: E402
    AA_NON_TEXT,
    blend,
    contrast,
    luminance,
    oklch,
    reaching,
    to_oklab,
    to_oklch,
)
from houses import HALL, HOUSES, STATUS_HUES, House  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
THEME_FILE = ROOT / "themes" / "great-hall.yaml"

# Text aims a little above level AA, so rounding never drops it below.
TEXT = 4.6
NON_TEXT = AA_NON_TEXT + 0.1

STEPS = ("05", "10", "20", "30", "40", "50", "60", "70", "80", "90", "95")
# The lightness of each step of Home Assistant's own primary scale
# (`core.globals.ts` in the frontend), so the frontend's mapping of steps
# to fills and borders lands where it expects in every Great Hall scale.
_HA_PRIMARY = (
    "#001721", "#002e3e", "#004156", "#006787", "#009ac7", "#18bcf2",
    "#37c8fd", "#7bd4fb", "#b9e6fc", "#dff3fc", "#eff9fe",
)  # fmt: skip
STEP_LIGHTNESS = dict(zip(STEPS, (to_oklab(c)[0] for c in _HA_PRIMARY), strict=True))

# Which uix style goes in which theme key.
# The card style reaches into the tile icon's own shadow root, so it is
# written as `uix-card-yaml`: `.` is the card, `ha-tile-icon $` inside the
# icon. uix reads `uix-card-yaml` in place of `uix-card`.
UIX_CARD = {".": ("card.css", "tile.css", "heading.css"), "ha-tile-icon $": ("tile-icon.css",)}

UIX = {
    "uix-root": ("root.css",),
    "uix-sidebar": ("sidebar.css",),
    "uix-more-info": ("dialog.css", "more-info.css"),
    "uix-dialog": ("dialog.css",),
    "uix-badge": ("badge.css",),
    "uix-heading-badge": ("heading-badge.css",),
    "uix-toast": ("toast.css",),
    "uix-grid-section": ("section.css",),
}

FONT = "Georgia, 'Palatino Linotype', 'Book Antiqua', serif"


def scale(hue: float, chroma: float) -> dict[str, str]:
    """Return a full scale for a hue: chroma peaks mid-scale, fades at the ends."""
    out = {}
    for step, lightness in STEP_LIGHTNESS.items():
        # Ends of the scale are near black and near white: less colour.
        taper = 1 - abs(lightness - 0.6) * 1.1
        out[step] = oklch(lightness, max(0.0, chroma * taper), hue)
    return out


def readable(colour: str, backgrounds: list[str], minimum: float) -> str:
    """Return `colour`, moved until it reads on every background."""
    for _ in range(4):
        worst = min(backgrounds, key=lambda bg: contrast(colour, bg))
        colour = reaching(colour, worst, minimum)
    return colour


def rgb_triplet(colour: str) -> str:
    """Return `r,g,b` for a `#rrggbb` colour."""
    return ",".join(str(int(colour[i : i + 2], 16)) for i in (1, 3, 5))


def triplet_hex(triplet: str) -> str:
    """Return `#rrggbb` for an `r,g,b` triplet."""
    return "#" + "".join(f"{int(c):02x}" for c in triplet.split(","))


def lighter(colour: str, amount: float) -> str:
    """Return a colour with its OKLCH lightness moved by `amount`."""
    lightness, chroma, hue = to_oklch(colour)
    return oklch(min(1, max(0, lightness + amount)), chroma, hue)


class Mode:
    """The colours of one house in one mode, grouped under comments."""

    def __init__(self) -> None:
        self.groups: list[tuple[str, dict[str, str]]] = []

    def group(self, comment: str, values: dict[str, str]) -> None:
        self.groups.append((comment, values))

    def flat(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for _, values in self.groups:
            out.update(values)
        return out


def family(
    name: str, hues: tuple[float, float], mode: str, on_loud: str, backgrounds: list[str]
) -> dict[str, str]:
    """Return the scale, fills, text and borders of one family of buttons."""
    hue, chroma = hues
    steps = scale(hue, chroma)
    out = {f"ha-color-{name}-{step}": value for step, value in steps.items()}
    fam = {"primary": "primary", "neutral": "neutral", "red": "danger",
           "orange": "warning", "green": "success"}[name]  # fmt: skip
    dark = mode == "dark"

    # Loud buttons: a fill with `on_loud` text on it, in every state.
    # Dark text sits on a light fill, light text on a dark one.
    light_fill = luminance(on_loud) < 0.18
    loud = reaching(oklch(0.8 if light_fill else 0.5, chroma, hue), on_loud, TEXT)
    hover = lighter(loud, 0.05 if light_fill else -0.05)
    loud = readable(loud, [on_loud], TEXT)
    hover = readable(hover, [on_loud], TEXT)
    out |= {
        f"ha-color-fill-{fam}-loud-resting": loud,
        f"ha-color-fill-{fam}-loud-hover": hover,
        f"ha-color-fill-{fam}-loud-active": loud,
        f"ha-color-on-{fam}-loud": on_loud,
    }
    # Quiet and normal buttons: a tint of the scale, its own text on it.
    tints = (
        {"quiet": ("05", "10", "05"), "normal": ("10", "20", "10")}
        if dark
        else {"quiet": ("95", "90", "95"), "normal": ("90", "80", "90")}
    )
    text_step = {"quiet": "70", "normal": "60"} if dark else {"quiet": "40", "normal": "30"}
    for level, fills in tints.items():
        colours = [steps[s] for s in fills]
        for state, colour in zip(("resting", "hover", "active"), colours, strict=True):
            out[f"ha-color-fill-{fam}-{level}-{state}"] = colour
        out[f"ha-color-on-{fam}-{level}"] = readable(
            steps[text_step[level]], [*colours, *backgrounds], TEXT
        )
    # Borders: the quiet one is decoration, the others must be found.
    out[f"ha-color-border-{fam}-quiet"] = steps["30" if dark else "80"]
    for level, step in (("normal", "50"), ("loud", "50" if dark else "40")):
        out[f"ha-color-border-{fam}-{level}"] = readable(steps[step], backgrounds, NON_TEXT)
    return out


def build_mode(house: House, mode: str) -> tuple[Mode, dict[str, str]]:
    """Return every colour of a house in a mode, and the colours of its scene."""
    hall = HALL[mode]
    dark = mode == "dark"
    page, sunken, card, text = hall["page"], hall["sunken"], hall["card"], hall["text"]
    form = blend(text, card, 0.05 if dark else 0.04)
    form_hover = blend(text, card, 0.09 if dark else 0.08)
    backgrounds = [page, sunken, card, form, form_hover]
    on_dark = page  # text on a light fill in dark mode
    on_light = card  # text on a dark fill in light mode
    on_fill = on_dark if dark else on_light

    secondary = readable(hall["text-secondary"], backgrounds, TEXT)
    gilt = triplet_hex(house.gilt[mode])
    gilt_text = readable(gilt, backgrounds, TEXT)
    primary = readable(oklch(0.72 if dark else 0.45, house.primary_chroma, house.primary_hue),
                       backgrounds, TEXT)  # fmt: skip
    accent = readable(oklch(0.78 if dark else 0.42, house.accent_chroma, house.accent_hue),
                      backgrounds, TEXT)  # fmt: skip
    status = {**STATUS_HUES, **house.status_hues}

    m = Mode()
    m.group("The hall: page, cards and text.", {
        "primary-background-color": page,
        "secondary-background-color": sunken,
        "card-background-color": card,
        "ha-card-background": card,
        "clear-background-color": page,
        "primary-text-color": text,
        "secondary-text-color": secondary,
        "disabled-text-color": hall["text-disabled"],
        "ha-color-text-primary": text,
        "ha-color-text-secondary": secondary,
        "ha-color-text-disabled": hall["text-disabled"],
        "divider-color": f"rgba({house.gilt[mode]}, 0.25)",
    })  # fmt: skip

    m.group(
        "The house colours. Text on them is the page in dark mode, parchment in light.",
        {
            "primary-color": primary,
            "rgb-primary-color": rgb_triplet(primary),
            "text-primary-color": on_fill,
            "accent-color": accent,
            "text-accent-color": on_fill,
            "ha-color-text-link": primary,
            "ha-color-focus": readable(
                triplet_hex(house.glow[mode]), backgrounds, NON_TEXT
            ),
        },
    )

    # Badger's yellow buttons carry coal text in both modes.
    primary_on = HALL["dark"]["page"] if house.name.endswith("Badger") else on_fill
    scales = {}
    scales |= family("primary", (house.primary_hue, house.primary_chroma), mode, primary_on, backgrounds)
    # Neutral loud text is light in both modes, as in Home Assistant's own
    # theme: the frontend also lays it on neutral-10, the toast.
    scales |= family("neutral", (hall["stone_hue"], 0.02 if dark else 0.035), mode, text if dark else on_fill, backgrounds)
    scales |= family("red", (status["danger"], 0.19), mode, on_fill, backgrounds)
    scales |= family("orange", (status["warning"], 0.16), mode, on_fill, backgrounds)
    scales |= family("green", (status["success"], 0.14), mode, on_fill, backgrounds)
    m.group(
        "Home Assistant's colour scales and the buttons built on them: house\n"
        "colour, stone or parchment neutrals, and the status colours.",
        scales,
    )

    m.group("Fields: the box, hovered, and the border that shows where it is.", {
        "ha-color-form-background": form,
        "ha-color-form-background-hover": form_hover,
        "input-fill-color": form,
        "input-ink-color": text,
        "input-label-ink-color": secondary,
        "input-idle-line-color": readable(gilt, [form, form_hover], NON_TEXT),
        "input-hover-line-color": gilt_text,
    })  # fmt: skip

    error = readable(scales["ha-color-red-50" if dark else "ha-color-red-40"], backgrounds, TEXT)
    warning = readable(scales["ha-color-orange-50" if dark else "ha-color-orange-40"], backgrounds, TEXT)
    success = readable(scales["ha-color-green-50" if dark else "ha-color-green-40"], backgrounds, TEXT)
    m.group("Status. Information is in the accent.", {
        "error-color": error,
        "warning-color": warning,
        "success-color": success,
        "info-color": accent,
    })  # fmt: skip

    def icon(colour: str) -> str:
        return readable(colour, backgrounds, NON_TEXT)

    m.group("States, retuned to candle, ember, frost and potion.", {
        "state-icon-color": icon(gilt),
        "state-icon-active-color": icon(lighter(primary, 0.08 if dark else -0.04)),
        "state-light-active-color": icon("#ffc857" if dark else "#c27c00"),
        "state-climate-heat-color": icon("#e0702a" if dark else "#b5521a"),
        "state-climate-cool-color": icon("#6d9bd6" if dark else "#3f6fb0"),
        "state-lock-locked-color": icon(success),
        "state-lock-unlocked-color": icon(warning),
        "switch-checked-color": primary,
        "switch-checked-button-color": primary,
        "slider-color": primary,
        "slider-bar-color": icon(lighter(primary, -0.1 if dark else 0.1)),
    })  # fmt: skip

    border = blend(gilt, card, 0.38)
    m.group("Cards on a thin gilt edge, warmed by the candles.", {
        "ha-card-border-width": "1px",
        "ha-card-border-color": border,
        "ha-card-border-radius": "4px",
        "ha-card-box-shadow": (
            f"0 4px 18px rgba(0, 0, 0, 0.55), 0 0 24px rgba({house.glow[mode]}, 0.08)"
            if dark
            else f"0 3px 12px rgba(60, 40, 10, 0.22), 0 0 20px rgba({house.glow[mode]}, 0.10)"
        ),
        "ha-card-header-color": gilt_text,
        "ha-card-header-font-size": "1.15rem",
    })  # fmt: skip

    header = hall["header"]
    sidebar = header if dark else "#d8c79c"
    m.group("Header and sidebar.", {
        "app-header-background-color": header,
        "app-header-text-color": readable(gilt if dark else card, [header], TEXT),
        "sidebar-background-color": sidebar,
        "sidebar-text-color": readable(secondary if dark else header, [sidebar], TEXT),
        "sidebar-icon-color": readable(secondary if dark else hall["text-secondary"], [sidebar], NON_TEXT),
        "sidebar-selected-text-color": readable(lighter(primary, 0.06) if dark else primary, [sidebar], TEXT),
        "sidebar-selected-icon-color": readable(lighter(primary, 0.06) if dark else primary, [sidebar], NON_TEXT),
        "sidebar-selected-background-color": f"rgba({house.gilt[mode]}, {0.12 if dark else 0.15})",
    })  # fmt: skip

    m.group("Tables, scrollbars and the code editor's page.", {
        "table-row-background-color": card if not dark else sunken,
        "table-row-alternative-background-color": form,
        "code-editor-background-color": sunken,
        "scrollbar-thumb-color": f"rgba({house.gilt[mode]}, 0.4)",
    })  # fmt: skip

    def code(colour: str) -> str:
        return readable(colour, [sunken, card], TEXT)

    gold, string, number = code(gilt_text), code(warning), code(error)
    blue = code(oklch(0.7 if dark else 0.45, 0.06, 240))
    m.group("YAML and templates in house colours, every one readable.", {
        "codemirror-keyword": primary,
        "codemirror-tag": primary,
        "codemirror-operator": primary,
        "codemirror-property": gold,
        "codemirror-def": gold,
        "codemirror-attribute": gold,
        "codemirror-string": string,
        "codemirror-string-2": string,
        "codemirror-meta": string,
        "codemirror-qualifier": string,
        "codemirror-number": number,
        "codemirror-type": code(success),
        "codemirror-variable-3": code(success),
        "codemirror-atom": blue,
        "codemirror-builtin": blue,
        "codemirror-variable-2": blue,
        "codemirror-comment": secondary,
        "codemirror-variable": text,
    })  # fmt: skip

    m.group("Bubble Card (variable names from the Bubble Card README).", {
        "bubble-border-radius": "4px",
        "bubble-icon-border-radius": "50%",
        "bubble-button-border-radius": "4px",
        "bubble-pop-up-border-radius": "6px",
        "bubble-sub-button-border-radius": "4px",
        "bubble-accent-color": "rgb(var(--gh-gilt))",
        "bubble-border": "1px solid rgba(var(--gh-gilt), .45)",
        "bubble-line-background-color": "rgba(var(--gh-gilt), .6)",
        "bubble-icon-background-color": "rgba(var(--gh-gilt), .16)",
        "bubble-button-icon-background-color": "rgba(var(--gh-gilt), .16)",
        "bubble-media-player-icon-background-color": "rgba(var(--gh-gilt), .16)",
        "bubble-light-color": "rgb(var(--gh-glow))",
        "bubble-main-background-color": form if dark else blend(text, card, 0.04),
        "bubble-secondary-background-color": sunken,
        "bubble-button-main-background-color": form if dark else blend(text, card, 0.04),
        "bubble-pop-up-main-background-color": card,
        "bubble-pop-up-background-color": card,
        "bubble-backdrop-background-color": "rgba(10,8,6,.78)" if dark else "rgba(60,40,10,.55)",
        "bubble-sub-button-background-color": f"rgba(var(--gh-gilt), {0.14 if dark else 0.18})",
        "bubble-box-shadow": "0 2px 10px rgba(0,0,0,.5)" if dark else "0 2px 8px rgba(60,40,10,.25)",
    })  # fmt: skip

    m.group("Type.", {
        "ha-font-family-body": FONT,
        "ha-font-family-heading": FONT,
    })

    m.group(
        "Great Hall's own, as r,g,b for the uix styles: gilt is the trim,\n"
        "glow the candlelight, ink the stone courses.",
        {"gh-gilt": house.gilt[mode], "gh-glow": house.glow[mode], "gh-ink": hall["ink"]},
    )

    primary_scale = scale(house.primary_hue, house.primary_chroma)
    ribbon = reaching(primary_scale["20" if dark else "90"], text, TEXT + 0.6)
    light = HALL["light"]
    letter_ink_secondary = readable(light["text-secondary"], [light["card"]], TEXT)
    m.group(
        "For the uix styles: the ribbon of a heading, the alcove of a section\n"
        "and the shade at the top of its arch (r,g,b and how much), the letter a notification arrives on, the\n"
        "house's sealing wax, and its seal.",
        {
            "gh-ribbon": ribbon,
            "gh-ribbon-text": text,
            "gh-alcove": "0,0,0" if dark else "255,251,240",
            "gh-alcove-alpha": "0.28" if dark else "0.4",
            "gh-alcove-shade": "0,0,0" if dark else "90,60,20",
            "gh-alcove-shade-alpha": "0.28" if dark else "0.1",
            "gh-letter": light["card"],
            "gh-letter-ink": light["text"],
            "gh-letter-ink-secondary": letter_ink_secondary,
            "gh-wax": primary_scale["40"],
            "gh-seal": data_uri(seal(house, mode)),
            "gh-title": f'"{house.title}"',
        },
    )
    if dark:
        art = {
            "page": page,
            "vault": "#0b0908",
            "wall": "#17130f",
            "rib": "#2a231c",
            "course": "#1f1914",
            "window_top": blend(oklch(0.3, 0.04, 255), page, 0.7),
            "window_bottom": "#121418",
            "tracery": "#2c2620",
            "banner": primary_scale["20"],
            "banner_shade": primary_scale["10"],
            "trim": blend(gilt, page, 0.42),
            "glow": triplet_hex(house.glow[mode]),
            "candle": "#3a3226",
            "flame": "#ffcf7a",
            "floor": "#100d0b",
            "table": "#241b14",
            "table_edge": "#33271c",
        }
    else:
        art = {
            "page": page,
            "vault": "#f5eedb",
            "wall": "#ebdfc2",
            "rib": "#d9cba8",
            "course": "#e0d3b3",
            "window_top": "#fffaf0",
            "window_bottom": "#f6eedb",
            "tracery": "#d4c5a2",
            "sun": "#fffdf6",
            "banner": primary_scale["90"],
            "banner_shade": primary_scale["80"],
            "trim": blend(gilt, page, 0.3),
            "candle": "#f6efdf",
            "wick": "#cdbd9a",
            "floor": "#e4d6b6",
            "table": "#dccaa6",
            "table_edge": "#d3c09a",
        }
    # Everything in the scene sits under text: push each colour away from
    # the text until both text colours read on it. Light itself (the glow,
    # the flames, the sun) is laid on see-through and checked by the tests.
    for key, colour in art.items():
        if key not in ("glow", "flame", "sun", "page"):
            # Headroom for the candle glow laid over it in the dark.
            art[key] = readable(colour, [text, secondary], TEXT + (0.9 if dark else 0.1))
    return m, art


# Floating candles, placed once: the same in every scene and every build.
def _candles() -> str:
    rng = random.Random(1137)
    spots = []
    while len(spots) < 26:
        x, y = rng.randint(60, 1540), rng.randint(70, 520)
        if all(abs(x - a) > 70 or abs(y - b) > 60 for a, b in spots):
            spots.append((x, y))
    return "".join(f"<use href='#c' x='{x}' y='{y}'/>" for x, y in spots)


CANDLES = _candles()


# The house emblems, from game-icons.net (CC BY 3.0): see the file.
EMBLEMS = json.loads((TOOLS / "art" / "emblems.json").read_text())["emblems"]


def emblem(house: House, size: float, colour: str, dx: float = 0, dy: float = 0) -> str:
    """Return the house emblem in a square box of `size`, centred on 0,0."""
    icon = EMBLEMS[house.emblem]
    k = size / icon["size"]
    return (
        f"<g transform='translate({dx - size / 2:g} {dy - size / 2:g}) scale({k:.5f})' "
        f"color='{colour}' fill='{colour}'>{icon['body'].replace(chr(34), chr(39))}</g>"
    )


# A blob of wax, poured a little unevenly.
_WAX = (
    "M0-37C9-37 13-31 21-30S35-22 34-13 38 2 35 9 33 24 24 30 11 37 1 36-11 38-20 32"
    "-33 26-35 16-39 4-35-6-37-20-27-27-17-36-9-36 0-37Z"
)


def seal_colours(house: House) -> tuple[str, str, str, str]:
    """Return a seal's wax lit, its wax, its wax in shadow, and its emblem."""
    steps = scale(house.primary_hue, house.primary_chroma)
    if house.seal == "coal":
        return steps["70"], steps["60"], steps["40"], HALL["dark"]["page"]
    return steps["40"], steps["20"], steps["10"], triplet_hex(house.gilt["dark"])


def seal(house: House, mode: str) -> str:
    """Return the house seal: its emblem in gold, pressed into its wax.

    The wax is lit from the top left, the pressed disc is a little shadowed
    at its edge, and the emblem stands up from it with a shadow of its own.
    """
    light, wax, deep, gold = seal_colours(house)
    # Ids of its own, in case two seals ever share a page.
    w, p = f"w{house.emblem[:3]}", f"p{house.emblem[:3]}"
    return (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='-40 -40 80 80'><defs>"
        f"<radialGradient id='{w}' cx='.36' cy='.3' r='.8'><stop offset='0' stop-color='{light}'/>"
        f"<stop offset='.5' stop-color='{wax}'/><stop offset='1' stop-color='{deep}'/></radialGradient>"
        f"<radialGradient id='{p}'><stop offset='.78' stop-color='{deep}' stop-opacity='0'/>"
        f"<stop offset='1' stop-color='{deep}' stop-opacity='.85'/></radialGradient></defs>"
        f"<path d='{_WAX}' fill='url(#{w})'/>"
        f"<circle r='26' fill='{wax}'/><circle r='26' fill='url(#{p})'/>"
        f"<circle r='26' cx='.8' cy='1' fill='none' stroke='{light}' stroke-opacity='.45'/>"
        + emblem(house, 38, deep, 1, 1.2)
        + emblem(house, 38, gold)
        + "</svg>"
    )


def scene(mode: str, house: House, art: dict[str, str]) -> str:
    """Return the scene for a house and mode, as SVG."""
    template = Template((TOOLS / "art" / f"hall-{'night' if mode == 'dark' else 'day'}.svg").read_text())
    svg = template.substitute(art, charge=emblem(house, 60, art["trim"]), candles=CANDLES)
    return re.sub(r">\s+<", "><", svg).strip()


def data_uri(svg: str) -> str:
    """Return SVG as a `data:` URI, escaped only where CSS and URLs need it."""
    for char, code in (("%", "%25"), ("#", "%23"), ("<", "%3C"), (">", "%3E"),
                       ('"', "%22"), ("{", "%7B"), ("}", "%7D")):  # fmt: skip
        svg = svg.replace(char, code)
    return f'url("data:image/svg+xml,{svg}")'


def card_yaml() -> str:
    """Return the card style as uix YAML: each target with its CSS as a block."""
    lines = []
    for target, names in UIX_CARD.items():
        css = "\n".join((TOOLS / "uix" / name).read_text().rstrip() for name in names)
        lines.append(f"{json.dumps(target)}: |")
        lines += [f"  {line}".rstrip() for line in css.splitlines()]
    return "\n".join(lines) + "\n"


def _comment(text: str, indent: str) -> list[str]:
    return [f"{indent}# {line}".rstrip() for line in text.splitlines()]


def _block(key: str, text: str, indent: str) -> list[str]:
    lines = [f"{indent}{key}: |"]
    lines += [f"{indent}  {line}".rstrip() for line in text.rstrip().splitlines()]
    return lines


HEADER = """\
# Great Hall themes for Home Assistant.
#
# GENERATED by tools/build.py from tools/houses.py, tools/uix/ and
# tools/art/. Do not edit this file: change those and run
#   python3 tools/build.py
#
# Install via HACS (theme) or copy into /config/themes/, with
#   frontend:
#     themes: !include_dir_merge_named themes
# Colours, type, card edges and the hall behind the dashboard work on their
# own. The castle styling (card glow, tiles, sidebar, header, dialogs) also
# needs UI eXtension (uix) from HACS.
#
# Every bit of text reads at level AA, 4.5:1 or more, on every background
# it sits on, buttons in every state included; tests/ hold it to that.
"""


def render() -> str:
    """Return the whole theme file."""
    uix = {"uix-card-yaml": card_yaml()}
    uix |= {
        key: "\n".join((TOOLS / "uix" / name).read_text().rstrip() for name in names) + "\n"
        for key, names in UIX.items()
    }
    lines = HEADER.splitlines()
    for house in HOUSES:
        lines.append("")
        lines += _comment(f"{house.name}.\n\n{house.story}", "")
        lines.append(f"{house.name}:")
        lines.append(f"  uix-theme: {house.name}")
        for key, css in uix.items():
            lines += _block(key, css, "  ")
        lines.append("  modes:")
        for mode in ("dark", "light"):
            built, art = build_mode(house, mode)
            lines.append(f"    {mode}:")
            for comment, values in built.groups:
                lines += _comment(comment, "      ")
                lines += [f"      {k}: {json.dumps(v, ensure_ascii=False)}" for k, v in values.items()]
            what = (
                "The hall at night behind the dashboard: lancet windows under a\n"
                "ribbed vault, house banners, floating candles over the long tables."
                if mode == "dark"
                else "The hall by day: the same hall in sunlight and parchment."
            )
            lines += _comment(what, "      ")
            background = f"{data_uri(scene(mode, house, art))} center bottom / cover no-repeat fixed, {art['page']}"
            lines.append(f"      lovelace-background: {json.dumps(background)}")
    return "\n".join(lines) + "\n"


def main() -> int:
    content = render()
    if "--check" in sys.argv:
        if THEME_FILE.read_text() != content:
            print("themes/great-hall.yaml is out of date: run python3 tools/build.py")
            return 1
        return 0
    THEME_FILE.write_text(content)
    print(f"wrote {THEME_FILE.relative_to(ROOT)} ({len(content) // 1024} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
