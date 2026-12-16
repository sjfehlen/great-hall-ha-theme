"""Render a preview of every house and mode to images/, for the README.

    python3 tools/preview.py

Needs PyYAML and Google Chrome or Chromium. The preview is a mock dashboard
painted with each theme's own variables and uix card style over its hall:
close to Home Assistant, not Home Assistant itself.
"""

import html
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "images"


# A tile card the way the frontend lays it out, flattened out of its shadow
# roots, so the theme's tile styles land on the same elements.
TILE_BASE = """
.tiles{grid-column:1/-1;display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.tile{padding:10px 8px;display:flex;align-items:center;gap:10px;--tile-color:var(--state-inactive-color,#8a7f6a)}
.tile.active{--tile-color:var(--state-icon-color)}
ha-tile-icon{display:block;position:relative;--tile-icon-color:var(--tile-color);--tile-icon-opacity:.2}
ha-tile-icon .container{position:relative;display:flex;align-items:center;justify-content:center;width:36px;height:36px;border-radius:var(--tile-icon-border-radius);overflow:hidden}
ha-tile-icon .container::before{content:"";position:absolute;inset:0;background:var(--tile-icon-color);opacity:var(--tile-icon-opacity)}
ha-tile-icon .glyph{position:relative;color:var(--tile-icon-color);font-size:19px;line-height:1}
ha-tile-info{display:flex;flex-direction:column;font-size:15px;line-height:1.3}
ha-tile-info [slot=secondary]{font-size:13px;color:var(--ha-tile-info-secondary-color)}
"""

# (name, state shown, domain, state, active, colour, glyph)
TILE_DATA = (
    ("Great Hall chandelier", "On · 80%", "light", "on", True, "#ffc857", "\u2737"),
    ("Tower lamp", "On · violet", "light", "on", True, "#9b6bff", "\u2737"),
    ("Front door", "Locked", "lock", "locked", True, "var(--state-lock-locked-color)", "\u26bf"),
    ("Cellar door", "Unlocked", "lock", "unlocked", True, "var(--state-lock-unlocked-color)", "\u26bf"),
    ("Wards", "Armed away", "alarm_control_panel", "armed_away", True, "var(--success-color)", "\u2742"),
    ("The hearth", "Heat · 21 \u00b0C", "climate", "heat", True, "var(--state-climate-heat-color)", "\u2668"),
    ("Music room", "Playing", "media_player", "playing", True, "var(--primary-color)", "\u266b"),
    ("Kitchen fan", "Off", "fan", "off", False, None, "\u2742"),
)


# Badges, a heading card and a toast, the way the frontend lays them out.
MOCK_BASE = """
.badges{grid-column:1/-1;display:flex;gap:8px;margin-top:-4px}
ha-badge{display:inline-flex;align-items:center;gap:8px;height:36px;padding:0 12px;box-sizing:border-box;background:var(--card-background-color);border:1px solid var(--ha-card-border-color);box-shadow:var(--ha-card-box-shadow);font-size:13px;color:var(--primary-text-color)}
ha-badge>[slot=icon]{font-size:15px;line-height:1;width:18px;text-align:center}
ha-badge small{display:block;font-size:10px;color:var(--secondary-text-color);line-height:10px}
.alcove{grid-column:1/-1;display:grid;gap:10px}
.heading-card .content{display:inline-flex;align-items:center;gap:8px;font-size:20px;color:var(--primary-text-color)}
.heading-card .content.subtitle{font-size:15px;color:var(--secondary-text-color)}
.heading-card .heading{margin:0;font:inherit}
.heading-card ha-icon{font-size:15px}
.side .stitle{font-size:18px;color:var(--sidebar-selected-text-color);font-variant:small-caps;letter-spacing:.14em;border-bottom:1px solid rgba(var(--gh-gilt),.35);padding-bottom:12px;margin-bottom:6px}
ha-toast{position:fixed;left:calc(50% + 100px);bottom:18px;transform:translateX(-50%)}
ha-toast .toast{display:flex;flex-direction:column;min-width:330px;padding:12px 16px;color:var(--ha-color-on-neutral-loud);background-color:var(--ha-color-neutral-10);border-radius:var(--ha-border-radius-sm);box-shadow:var(--wa-shadow-l);font-size:15px}
ha-toast .sup{color:var(--ha-color-neutral-70);font-size:13px}
"""

BADGES = (
    '<ha-badge style="--badge-color:var(--state-light-active-color)"><span slot="icon">\u2737</span><span><small>Lights</small>4 on</span></ha-badge>'
    '<ha-badge style="--badge-color:var(--state-climate-heat-color)"><span slot="icon">\u2668</span><span><small>Hall</small>21 \u00b0C</span></ha-badge>'
    '<ha-badge style="--badge-color:var(--success-color)"><span slot="icon">\u2742</span><span><small>Wards</small>Armed</span></ha-badge>'
)


def tiles() -> str:
    """Return the row of mock tile cards."""
    out = []
    for name, shown, domain, state, active, colour, glyph in TILE_DATA:
        style = f' style="--tile-color:{colour}"' if colour else ""
        out.append(
            f'<div class="card tile{" active" if active else ""}"{style}>'
            f'<ha-tile-icon data-domain="{domain}" data-state="{state}"><div class="container">'
            f'<span class="glyph">{glyph}</span></div></ha-tile-icon>'
            f'<ha-tile-info><span>{html.escape(name)}</span><span slot="secondary">{html.escape(shown)}</span></ha-tile-info></div>'
        )
    return '<div class="tiles">' + "".join(out) + "</div>"


def pages() -> dict[str, str]:
    """Return a preview page for each house and mode, by file stem."""
    themes = yaml.safe_load((ROOT / "themes" / "great-hall.yaml").read_text())
    out = {}
    for name, t in themes.items():
        for mode in ('dark', 'light'):
            v = t['modes'][mode]
            css = ";".join(f"--{k}:{val}" for k, val in v.items() if k != 'lovelace-background')
            uix_card = yaml.safe_load(t['uix-card-yaml'])
            card_css = (uix_card['.'].replace(':host(hui-heading-card) ha-card,', '')
                        .replace(':host(hui-heading-card) ', '.heading-card ').replace('ha-card', '.card'))
            icon_css = uix_card['ha-tile-icon $'].replace('.container', 'ha-tile-icon .container')
            extra = "\n".join((
                t['uix-badge'].replace(':host', '.badges'),
                t['uix-heading-badge'],
                t['uix-toast'],
                t['uix-grid-section'].replace('.container:not(.edit-mode)', '.alcove'),
                t['uix-sidebar'].split('/* The house seal')[1].split('*/', 1)[1].replace(':host([expanded]) .title', '.side .stitle'),
            )).replace(':host(hui-heading-card) ', '.heading-card ')
            doc = f"""<!doctype html><html><head><style>
    :root{{{css}}}
    body{{margin:0;font-family:var(--ha-font-family-body);color:var(--primary-text-color);height:100vh;background:{v['lovelace-background']};}}
    .top{{height:56px;background:var(--app-header-background-color);color:var(--app-header-text-color);display:flex;align-items:center;padding:0 20px;font-size:20px;font-variant:small-caps;letter-spacing:.12em;border-bottom:1px solid rgba(var(--gh-gilt),.5)}}
    .side{{position:fixed;left:0;top:56px;bottom:0;width:200px;background:var(--sidebar-background-color);color:var(--sidebar-text-color);border-right:1px solid rgba(var(--gh-gilt),.45);padding-top:8px}}
    .side div{{padding:10px 16px}} .side .sel{{color:var(--sidebar-selected-text-color);background:linear-gradient(90deg,rgba(var(--gh-gilt),.2),transparent);box-shadow:inset 3px 0 0 rgb(var(--gh-gilt))}}
    main{{margin-left:200px;padding:24px;display:grid;grid-template-columns:repeat(3,300px);gap:16px}}
    h2{{grid-column:1/-1;margin:8px 0 0;font-weight:normal}} h2 small{{display:block;color:var(--secondary-text-color);font-size:14px}}
    .card{{background:var(--card-background-color);border:var(--ha-card-border-width) solid var(--ha-card-border-color);border-radius:var(--ha-card-border-radius);box-shadow:var(--ha-card-box-shadow);padding:16px}}
    .card-header{{font-size:var(--ha-card-header-font-size);padding:0 0 12px !important;margin-bottom:10px;background-position:0 100% !important;background-size:100% 1px !important}}
    {TILE_BASE}
{card_css}
{icon_css}
{MOCK_BASE}
{extra}
    .sec{{color:var(--secondary-text-color);font-size:14px}}
    .btn{{display:inline-block;padding:8px 14px;border-radius:18px;margin:6px 4px 0 0;font-size:14px}}
    .l{{background:var(--ha-color-fill-primary-loud-resting);color:var(--ha-color-on-primary-loud)}}
    .n{{background:var(--ha-color-fill-primary-normal-resting);color:var(--ha-color-on-primary-normal)}}
    .d{{background:var(--ha-color-fill-danger-loud-resting);color:var(--ha-color-on-danger-loud)}}
    .w{{background:var(--ha-color-fill-warning-quiet-resting);color:var(--ha-color-on-warning-quiet)}}
    .s{{background:var(--ha-color-fill-success-normal-resting);color:var(--ha-color-on-success-normal)}}
    .tile{{display:flex;gap:12px;align-items:center}} .ic{{width:36px;height:36px;border-radius:50%;background:rgba(var(--gh-gilt),.16);display:grid;place-items:center;color:var(--state-light-active-color);font-size:20px}}
    a{{color:var(--primary-color)}} .sw{{width:34px;height:14px;border-radius:7px;background:var(--slider-bar-color);margin-left:auto;position:relative}} .sw::after{{content:"";position:absolute;right:-2px;top:-3px;width:20px;height:20px;border-radius:50%;background:var(--switch-checked-color)}}
    .field{{background:var(--ha-color-form-background);border-bottom:1px solid var(--ha-color-border-neutral-normal);padding:10px;color:var(--secondary-text-color);font-size:14px;margin-top:8px}}
    .st span{{margin-right:10px;font-size:14px}}
    </style></head><body><div class="top">The Great Hall</div>
    <div class="side"><div class="stitle">Home Assistant</div><div>Overview</div><div class="sel">The Great Hall</div><div>Energy</div><div>Map</div><div>Settings</div></div>
    <main><h2>Good evening<small>The candles are lit and the wards are up.</small></h2>
    <div class="badges">{BADGES}</div>
    <div class="card"><div class="card-header">The Hearth</div><div class="tile"><div class="ic">✺</div><div>Lumos<div class="sec">On · 80%</div></div><div class="sw"></div></div><div class="field">Target temperature</div></div>
    <div class="card"><div class="card-header">Spells</div><span class="btn l">Lumos</span><span class="btn n">Nox</span><span class="btn d">Remove</span><span class="btn w">Check</span><span class="btn s">Done</span><p class="sec">A <a href="#">link in the house colour</a>.</p></div>
    <div class="card"><div class="card-header">Status</div><div class="st"><span style="color:var(--error-color)">Error</span><span style="color:var(--warning-color)">Warning</span><span style="color:var(--success-color)">OK</span><span style="color:var(--info-color)">Info</span></div><p class="sec">Secondary text on a card.</p></div>
    <div class="alcove"><div class="heading-card"><div class="content title"><ha-icon>\u2726</ha-icon><h2 class="heading">Main floor</h2></div></div>{tiles()}<div class="heading-card"><div class="content subtitle"><h3 class="heading">Text in the alcove</h3></div></div></div>
    </main>
    <ha-toast><div class="toast"><span>The wards are up</span><span class="sup">Front door locked by Samuel</span></div></ha-toast></body></html>"""
            out[f"{name.split()[-1].lower()}-{mode}"] = doc
    return out


def _shrink(png: Path) -> None:
    """Turn a screenshot into a small WebP, if Pillow is there; else keep the PNG."""
    try:
        from PIL import Image
    except ImportError:
        return
    with Image.open(png) as image:
        image.convert("RGB").resize((1050, 645)).save(png.with_suffix(".webp"), quality=82)
    png.unlink()


def main() -> int:
    chrome = next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser"))), None)
    if not chrome:
        print("needs Google Chrome or Chromium")
        return 1
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for stem, doc in pages().items():
            page = Path(tmp) / f"{stem}.html"
            page.write_text(doc)
            subprocess.run(
                [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                 "--window-size=1400,860", f"--screenshot={OUT / (stem + '.png')}", page.as_uri()],
                check=True, capture_output=True,
            )
            _shrink(OUT / f"{stem}.png")
            print(f"images/{stem}.webp")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
