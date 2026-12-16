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


def pages() -> dict[str, str]:
    """Return a preview page for each house and mode, by file stem."""
    themes = yaml.safe_load((ROOT / "themes" / "great-hall.yaml").read_text())
    out = {}
    for name, t in themes.items():
        for mode in ('dark', 'light'):
            v = t['modes'][mode]
            css = ";".join(f"--{k}:{val}" for k, val in v.items() if k != 'lovelace-background')
            card_css = t['uix-card'].replace(':host(hui-heading-card) ha-card,', '').replace('ha-card', '.card')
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
    {card_css}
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
    <div class="side"><div>Overview</div><div class="sel">The Great Hall</div><div>Energy</div><div>Map</div><div>Settings</div></div>
    <main><h2>Good evening<small>The candles are lit and the wards are up.</small></h2>
    <div class="card"><div class="card-header">The Hearth</div><div class="tile"><div class="ic">✺</div><div>Lumos<div class="sec">On · 80%</div></div><div class="sw"></div></div><div class="field">Target temperature</div></div>
    <div class="card"><div class="card-header">Spells</div><span class="btn l">Lumos</span><span class="btn n">Nox</span><span class="btn d">Remove</span><span class="btn w">Check</span><span class="btn s">Done</span><p class="sec">A <a href="#">link in the house colour</a>.</p></div>
    <div class="card"><div class="card-header">Status</div><div class="st"><span style="color:var(--error-color)">Error</span><span style="color:var(--warning-color)">Warning</span><span style="color:var(--success-color)">OK</span><span style="color:var(--info-color)">Info</span></div><p class="sec">Secondary text on a card.</p></div>
    <h2 style="margin-top:220px">Main floor<small>Text straight on the hall</small></h2>
    </main></body></html>"""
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
