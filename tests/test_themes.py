"""Tests for the Great Hall themes.

The contrast checks follow the approach of the themes in Spook
(https://github.com/frenck/spook, MIT licence, (c) Franck Nijhof): every
colour a theme decides is held to level AA against every background it
sets, buttons in every state, so a tweak that stops reading does not ship.

Needs PyYAML and pytest:  python3 -m pytest
"""

from __future__ import annotations

import itertools
from pathlib import Path
import re
import sys
from urllib.parse import unquote
import xml.etree.ElementTree as ET

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402
from colour import AA_NON_TEXT, AA_TEXT, blend, contrast, distance, luminance  # noqa: E402

THEME_FILE = ROOT / "themes" / "great-hall.yaml"
HOUSES = ("Great Hall Lion", "Great Hall Serpent", "Great Hall Eagle", "Great Hall Badger")
MODES = ("dark", "light")
FAMILIES = ("primary", "neutral", "danger", "warning", "success")


class _UniqueKeyLoader(yaml.SafeLoader):
    """A loader that fails on a key set twice in one mapping, merges included.

    Home Assistant warns on every load about a key that a `<<:` merge brings
    in and the mapping sets again; this catches that and plain repeats.
    """


def _construct_mapping(loader: _UniqueKeyLoader, node: yaml.MappingNode, deep: bool = False):
    seen = set()
    for key_node, _ in node.value:
        if key_node.tag == "tag:yaml.org,2002:merge":
            raise yaml.constructor.ConstructorError(None, None, "merge key", key_node.start_mark)
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"duplicate key {key!r}", key_node.start_mark)
        seen.add(key)
    return loader.construct_mapping(node, deep)


_UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


@pytest.fixture(scope="module")
def themes() -> dict:
    return yaml.load(THEME_FILE.read_text(), Loader=_UniqueKeyLoader)  # noqa: S506


def _colours(themes: dict, house: str, mode: str) -> dict[str, str]:
    theme = themes[house]
    return {k: v for k, v in {**theme, **theme["modes"][mode]}.items() if isinstance(v, str)}


def _hex(colours: dict[str, str], *names: str) -> dict[str, str]:
    return {n: colours[n] for n in names if re.fullmatch(r"#[0-9a-f]{6}", colours.get(n, ""))}


# --- The file -----------------------------------------------------------------


def test_theme_file_is_built_from_the_sources() -> None:
    """The committed theme file is what tools/build.py makes: nobody edited it by hand."""
    assert THEME_FILE.read_text() == build.render()


def test_houses_and_modes(themes: dict) -> None:
    """Four houses, each with a light and a dark mode, and no YAML merges."""
    assert tuple(themes) == HOUSES
    for theme in themes.values():
        assert set(theme["modes"]) == set(MODES)


def test_every_value_is_a_string(themes: dict) -> None:
    """Home Assistant's theme schema takes strings only; anything else drops the theme."""
    for name, theme in themes.items():
        for key, value in theme.items():
            if key == "modes":
                for mode in value.values():
                    assert all(isinstance(k, str) and isinstance(v, str) for k, v in mode.items()), name
            else:
                assert isinstance(key, str) and isinstance(value, str), (name, key)


def test_uix_not_card_mod(themes: dict) -> None:
    """Each house points uix at itself, and nothing is left for card-mod."""
    for name, theme in themes.items():
        assert theme["uix-theme"] == name
        assert not [k for k in theme if k.startswith("card-mod")]
        assert "uix-card" not in theme, "uix-card-yaml replaces it; uix ignores one beside the other"
        card = yaml.safe_load(theme["uix-card-yaml"])
        assert set(card) == {".", "ha-tile-icon $"}, name
        styles = [*card.values()]
        styles += [theme[k] for k in ("uix-root", "uix-sidebar", "uix-more-info", "uix-dialog",
                                      "uix-badge", "uix-heading-badge", "uix-toast", "uix-grid-section")]  # fmt: skip
        for css in styles:
            assert css.count("{") == css.count("}"), name


def test_no_legacy_variables(themes: dict) -> None:
    """Variables the frontend no longer reads are gone."""
    legacy = re.compile(r"^(paper-|mdc-theme-|label-badge-)")
    for name, theme in themes.items():
        for mode in theme["modes"].values():
            assert not [k for k in mode if legacy.match(k)], name


# --- Contrast -----------------------------------------------------------------

_BACKGROUNDS = (
    "primary-background-color",
    "secondary-background-color",
    "card-background-color",
    "ha-color-form-background",
    "ha-color-form-background-hover",
)
_TEXT = (
    "primary-text-color",
    "secondary-text-color",
    "ha-color-text-primary",
    "ha-color-text-secondary",
    "ha-color-text-link",
    "primary-color",
    "accent-color",
    "error-color",
    "warning-color",
    "success-color",
    "info-color",
    "ha-card-header-color",
    "input-hover-line-color",
)
_NON_TEXT = (
    "ha-color-focus",
    "state-icon-color",
    "state-icon-active-color",
    "state-light-active-color",
    "state-climate-heat-color",
    "state-climate-cool-color",
    "state-lock-locked-color",
    "state-lock-unlocked-color",
    "ha-color-border-neutral-normal",
    "ha-color-border-danger-normal",
    *(f"ha-color-border-{f}-loud" for f in FAMILIES),
)


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_text_and_icons_read_on_every_background(themes: dict, house: str, mode: str) -> None:
    """Text at 4.5:1, icons, borders and the focus ring at 3:1, on every background."""
    colours = _colours(themes, house, mode)
    backgrounds = _hex(colours, *_BACKGROUNDS)
    assert len(backgrounds) == len(_BACKGROUNDS)
    too_low = [
        f"{name} on {bg}: {ratio:.2f}"
        for minimum, names in ((AA_TEXT, _TEXT), (AA_NON_TEXT, _NON_TEXT))
        for name, colour in _hex(colours, *names).items()
        for bg, bg_colour in backgrounds.items()
        if (ratio := contrast(colour, bg_colour)) < minimum
    ]
    assert not too_low


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_every_button_reads_in_every_state(themes: dict, house: str, mode: str) -> None:
    """Every family and level of button: its text on its fill, resting, hovered and pressed."""
    colours = _colours(themes, house, mode)
    too_low = []
    for fam, level in itertools.product(FAMILIES, ("quiet", "normal", "loud")):
        text = colours[f"ha-color-on-{fam}-{level}"]
        for state in ("resting", "hover", "active"):
            fill = colours[f"ha-color-fill-{fam}-{level}-{state}"]
            if (ratio := contrast(text, fill)) < AA_TEXT:
                too_low.append(f"{level} {fam}, {state}: {ratio:.2f}")
    assert not too_low


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_text_on_the_primary_and_accent(themes: dict, house: str, mode: str) -> None:
    """The text set on the primary and accent colour reads on them."""
    c = _colours(themes, house, mode)
    assert contrast(c["text-primary-color"], c["primary-color"]) >= AA_TEXT
    assert contrast(c["text-accent-color"], c["accent-color"]) >= AA_TEXT


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_header_and_sidebar_read(themes: dict, house: str, mode: str) -> None:
    """The header title and the sidebar's text and selected item read on their own backgrounds."""
    c = _colours(themes, house, mode)
    assert contrast(c["app-header-text-color"], c["app-header-background-color"]) >= AA_TEXT
    for name in ("sidebar-text-color", "sidebar-selected-text-color"):
        assert contrast(c[name], c["sidebar-background-color"]) >= AA_TEXT, name
    assert contrast(c["sidebar-icon-color"], c["sidebar-background-color"]) >= AA_NON_TEXT


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_code_reads(themes: dict, house: str, mode: str) -> None:
    """Every code colour reads on the code editor, and the line numbers do too."""
    c = _colours(themes, house, mode)
    page = c["code-editor-background-color"]
    too_low = [
        f"{name}: {ratio:.2f}"
        for name, colour in c.items()
        if name.startswith("codemirror-") and (ratio := contrast(colour, page)) < AA_TEXT
    ]
    assert not too_low
    assert contrast(c["secondary-text-color"], c["secondary-background-color"]) >= AA_TEXT


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_status_colours_look_apart(themes: dict, house: str, mode: str) -> None:
    """Danger, warning and success look different, and none looks like the house colour."""
    c = _colours(themes, house, mode)
    colours = {n: c[f"{n}-color"] for n in ("error", "warning", "success", "primary")}
    too_close = [
        f"{a} and {b}: {d:.3f}"
        for a, b in itertools.combinations(colours, 2)
        if (d := distance(colours[a], colours[b])) < 0.08
    ]
    assert not too_close


# --- The hall behind the dashboard ----------------------------------------------

_SVG = "{http://www.w3.org/2000/svg}"
_PAINT = re.compile(r"#[0-9a-f]{6}")


def _scene(colours: dict[str, str]) -> ET.Element:
    background = colours["lovelace-background"]
    match = re.search(r'url\("data:image/svg\+xml,(.*?)"\)', background)
    assert match, "the background is not a data URI"
    return ET.fromstring(unquote(match[1]))


def _painted(root: ET.Element) -> list[tuple[str, float, bool]]:
    """Return every colour a scene paints: colour, opacity, and if it is a spark."""
    out = []
    for element in root.iter():
        spark = element.get("class") == "spark"
        for attr, opacity_attr in (("fill", "fill-opacity"), ("stroke", "stroke-opacity"),
                                   ("stop-color", "stop-opacity")):  # fmt: skip
            value = element.get(attr, "")
            if _PAINT.fullmatch(value):
                opacity = float(element.get(opacity_attr, 1)) * float(element.get("opacity", 1))
                out.append((value, opacity, spark))
    return out


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_text_reads_over_the_hall(themes: dict, house: str, mode: str) -> None:
    """Text right on the page reads over every colour of the hall behind it.

    A see-through colour is laid over the scene's most difficult solid
    colour, not just the page: the worst place it can land. Sparks, the
    candle flames, are smaller than a stroke of a letter and are left out.
    """
    c = _colours(themes, house, mode)
    painted = _painted(_scene(c))
    solids = [colour for colour, opacity, spark in painted if opacity >= 1 and not spark]
    dark = mode == "dark"
    worst_under = max(solids, key=luminance) if dark else min(solids, key=luminance)
    too_low = []
    for colour, opacity, spark in painted:
        if spark:
            continue
        seen = {colour} if opacity >= 1 else {blend(colour, c["primary-background-color"], opacity),
                                               blend(colour, worst_under, opacity)}  # fmt: skip
        for shown in seen:
            for text in ("primary-text-color", "secondary-text-color"):
                if (ratio := contrast(c[text], shown)) < AA_TEXT:
                    too_low.append(f"{text} on {shown} (from {colour} at {opacity}): {ratio:.2f}")
    assert not sorted(set(too_low))


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_sparks_stay_small(themes: dict, house: str, mode: str) -> None:
    """A spark is exempt from contrast because it is tiny: keep it that way."""
    root = _scene(_colours(themes, house, mode))
    for element in root.iter():
        if element.get("class") == "spark":
            assert element.tag == f"{_SVG}ellipse"
            assert float(element.get("rx")) <= 3 and float(element.get("ry")) <= 6


def test_scenes_stay_light(themes: dict) -> None:
    """Every house sends every scene to every browser: keep each one small."""
    for theme in themes.values():
        for mode in theme["modes"].values():
            assert len(mode["lovelace-background"]) < 9000


# The wash a lit tile spreads from its seal, and how much of the tile's
# colour it mixes in (tools/uix/tile.css).
_TILE_WASH = 0.14
_TILE_WASH_RE = re.compile(r"var\(--tile-color\) (\d+)%, transparent\), transparent 70%")


def test_tile_wash_is_what_is_tested(themes: dict) -> None:
    """The wash in the style is the strength the next test checks."""
    card = yaml.safe_load(themes[HOUSES[0]]["uix-card-yaml"])["."]
    assert [int(m) / 100 for m in _TILE_WASH_RE.findall(card)] == [_TILE_WASH]


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_text_reads_on_a_lit_tile(themes: dict, house: str, mode: str) -> None:
    """A lit tile's name and state read over the wash, whatever colour is on.

    A light can be any colour, so the full-strength primaries and white are
    tried along with the theme's own state colours.
    """
    c = _colours(themes, house, mode)
    tile_colours = {
        "#ffffff", "#ff0000", "#00ff00", "#0000ff", "#ffff00", "#00ffff", "#ff00ff", "#000000",
        *(v for k, v in _hex(c, *c).items() if k.startswith("state-") or k in ("primary-color", "accent-color")),
    }  # fmt: skip
    too_low = [
        f"{text} on {tile}: {ratio:.2f}"
        for tile in sorted(tile_colours)
        for text in ("primary-text-color", "secondary-text-color")
        if (ratio := contrast(c[text], blend(tile, c["card-background-color"], _TILE_WASH))) < AA_TEXT
    ]
    assert not too_low


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_toast_reads_without_uix(themes: dict, house: str, mode: str) -> None:
    """The frontend paints a toast in neutral-10, its text in on-neutral-loud and neutral-70."""
    c = _colours(themes, house, mode)
    toast = c["ha-color-neutral-10"]
    assert contrast(c["ha-color-on-neutral-loud"], toast) >= AA_TEXT
    assert contrast(c["ha-color-neutral-70"], toast) >= AA_TEXT


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_heading_ribbon_reads(themes: dict, house: str, mode: str) -> None:
    """A heading's text reads on its ribbon, under the sheen and the shade laid over it."""
    c = _colours(themes, house, mode)
    ribbon = c["gh-ribbon"]
    for shown in (ribbon, blend("#ffffff", ribbon, 0.06), blend("#000000", ribbon, 0.14)):
        assert contrast(c["gh-ribbon-text"], shown) >= AA_TEXT, shown


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_letter_reads(themes: dict, house: str, mode: str) -> None:
    """A notification's text and its second line read on the letter."""
    c = _colours(themes, house, mode)
    for ink in ("gh-letter-ink", "gh-letter-ink-secondary"):
        assert contrast(c[ink], c["gh-letter"]) >= AA_TEXT, ink


@pytest.mark.parametrize("house", HOUSES)
@pytest.mark.parametrize("mode", MODES)
def test_text_reads_in_an_alcove(themes: dict, house: str, mode: str) -> None:
    """A section's heading reads in its alcove, over every colour of the hall.

    Where it is deepest, the shade at the top of the arch is laid over its fill.
    """
    c = _colours(themes, house, mode)

    def rgb(name: str) -> str:
        return "#" + "".join(f"{int(v):02x}" for v in c[name].split(","))

    tint, alpha = rgb("gh-alcove"), float(c["gh-alcove-alpha"])
    shade, shade_alpha = rgb("gh-alcove-shade"), float(c["gh-alcove-shade-alpha"])
    solids = {colour for colour, opacity, spark in _painted(_scene(c)) if opacity >= 1 and not spark}
    too_low = []
    for under in sorted(solids | {c["primary-background-color"]}):
        once = blend(tint, under, alpha)
        for shown in (once, blend(shade, once, shade_alpha)):
            for text in ("primary-text-color", "secondary-text-color"):
                if (ratio := contrast(c[text], shown)) < AA_TEXT:
                    too_low.append(f"{text} on {shown}: {ratio:.2f}")
    assert not sorted(set(too_low))


def test_seals_are_pictures(themes: dict) -> None:
    """Every house seal is an SVG that parses."""
    for theme in themes.values():
        for mode in theme["modes"].values():
            match = re.fullmatch(r'url\("data:image/svg\+xml,(.*)"\)', mode["gh-seal"])
            assert match
            assert ET.fromstring(unquote(match[1])).tag == f"{_SVG}svg"


def test_nothing_loops(themes: dict) -> None:
    """No style animates forever: a wall tablet repaints every frame of a loop.

    Glows and rings stay, still. Transitions on hover are fine.
    """
    for name, theme in themes.items():
        for key, css in theme.items():
            if key.startswith("uix-"):
                assert "animation" not in css and "@keyframes" not in css, (name, key)


def test_seal_emblems_stand_out() -> None:
    """Each house's emblem stands out from the wax of its seal, at 3:1."""
    for house in build.HOUSES:
        svg = build.seal(house, "dark")
        wax = re.search(r"<circle r='26' fill='(#[0-9a-f]{6})'", svg)[1]
        drawn = re.findall(r"color='(#[0-9a-f]{6})'", svg)[-1]
        assert contrast(drawn, wax) >= AA_NON_TEXT, house.name
