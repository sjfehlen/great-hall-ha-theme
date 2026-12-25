# Great Hall Themes for Home Assistant

Four castle-hall themes for Home Assistant. Each has a dark mode, a vaulted hall by candlelight, and a light mode, the same hall by day on aged parchment. Both have serif type and house colours throughout, with the hall itself painted behind your dashboard.

| | Dark | Light |
|---|---|---|
| **Great Hall Lion**: scarlet and gold | ![Lion, dark](images/lion-dark.webp) | ![Lion, light](images/lion-light.webp) |
| **Great Hall Serpent**: emerald and silver | ![Serpent, dark](images/serpent-dark.webp) | ![Serpent, light](images/serpent-light.webp) |
| **Great Hall Eagle**: sapphire and bronze | ![Eagle, dark](images/eagle-dark.webp) | ![Eagle, light](images/eagle-light.webp) |
| **Great Hall Badger**: yellow and black | ![Badger, dark](images/badger-dark.webp) | ![Badger, light](images/badger-light.webp) |

## What you get

On its own, with nothing else installed:

- **The hall behind the dashboard.** Lancet windows under a ribbed vault, banners in the house colours bearing the house emblem, floating candles over the long tables, moonlit at night and sunlit by day. The scene is drawn inline as SVG: no downloads, no external requests, and nothing to host.
- **Home Assistant's full colour system.** Each house sets the colour scales the current frontend builds buttons, chips, fields and focus rings from, so nothing falls back to Home Assistant blue.
- **Readable everywhere.** All text meets WCAG level AA (4.5:1) on every background it sits on: cards, fields, the code editor, the sidebar, every button in every state, notifications, heading ribbons, lit tiles, section alcoves, and the hall scene itself. Icons, borders and the focus ring meet 3:1. The tests enforce this, so a colour change that breaks readability fails the build.
- **Cards on a thin gilt edge** warmed by candlelight, plus status colours (danger, warning, success) that stay distinct from each house's own colour, and code-editor colours in each house's palette.

With [UI eXtension (uix)](https://github.com/Lint-Free-Technology/uix) installed it goes further:

- **Cards** get a faint candle glow and stone-course texture on their thin gilt edge, and the edge brightens on hover. Card titles are small caps on a gilt rule, with a faint candle glow.
- **Sidebar** becomes a stone wall with a gilt rail. The open page gets a gilt bar and a candle-lit wash. The house's name and seal head it in place of "Home Assistant".
- **Dashboard header** gets a gilt underline and a small-caps title.
- **Dialogs** get a gilt outline and a glow. **More-info** dialogs show the house seal, pressed in wax, beside the entity's name.
- **Heading cards** become ribbon banners in the house colour, notched at both ends with gilt piping. Subtitles get small caps on a gilt rule.
- **Sections** become alcoves in the hall wall, arched at the top: deeper than the stone at night, lit by the windows by day. Not while you edit the dashboard.
- **Badges** become rounded plaques whose icon is a little wax seal in the colour of the state. Heading badges get tiny seals.
- **Notifications** arrive as letters: parchment and ink with a gilt edge and a band of the house's sealing wax down the side.
- **The sidebar** carries the house seal beside its title while it's open. Each house has its own seal: its emblem struck into its wax, in its metal, or in coal on Badger's yellow.
- **Tile cards** come alive, with no changes to your cards:
  - Every icon becomes a hand-poured wax seal with a gilt rim.
  - A tile that's on is lit, with its colour spreading from the seal like candlelight.
  - Lights that are on glow in their own colour, whatever colour you set the bulb to.
  - Armed alarms and locked locks wear a glowing ward ring; unlocked locks and open covers get an amber one.
  - Heating smoulders like embers, cooling glows with frost, and playing music gets a soft halo.
  - Names are in small caps, with the state beneath in italic, like a note in ink.

  Nothing animates on its own: glows and rings are still, so the theme stays light on a wall tablet.

uix is a drop-in successor to card-mod and reads old `card_mod:` configuration too. If you still run card-mod, switch to uix: card-mod no longer loads the dialog styling on current Home Assistant.

## Install with HACS

For the full look, install **UI eXtension** from HACS first. It's an integration, so add it under **Settings → Devices & services** if HACS doesn't do that for you.

1. In HACS, open the three-dot menu and choose **Custom repositories**.
2. Add this repository's URL with category **Theme**.
3. Download **Great Hall Themes**.
4. Make sure themes are loaded in `configuration.yaml`, then restart or call `frontend.reload_themes`:

   ```yaml
   frontend:
     themes: !include_dir_merge_named themes
   ```

5. Pick a theme under **Profile → Theme**, or set it for every user with the `frontend.set_theme` action.

## Manual install

Copy `themes/great-hall.yaml` into your `config/themes/` folder and reload themes.

## Opting a card out of the frame

Give a card the class `gh-plain` and it sits straight on the hall, with no frame or background:

```yaml
type: markdown
content: "# The Great Hall"
uix:
  class: gh-plain
```

## Changing the themes

`themes/great-hall.yaml` is generated, so don't edit it by hand. It's built from:

- `tools/houses.py`: the hall's shared colours, and each house's colours by OKLCH hue and chroma, with its description.
- `tools/uix/`: the uix styles, one CSS file per part of the interface. `tile.css` and `tile-icon.css` style tile cards.
- `tools/art/`: the night and day scenes, as SVG templates filled with each house's colours.

`tools/build.py` turns each house into full Home Assistant colour scales and adjusts every shade until it meets the contrast targets. Then build, test and refresh the previews:

```sh
python3 tools/build.py
pip install -r requirements-test.txt && python3 -m pytest
python3 tools/preview.py   # needs Chrome or Chromium; Pillow for WebP
```

CI runs the HACS check, confirms the theme file matches its sources, and runs the tests.

## Extras

`extras/great-hall-vacuum-broom.js` replaces the robot in the vacuum more-info dialog with a broom that sweeps and wanders while the vacuum cleans, leans on the dock when docked, and wobbles red on error. With "reduce motion" enabled it moves slowly instead of stopping. It makes no external requests and does not need card-mod. HACS does not install it. Add it as a dashboard resource of type **JavaScript module**, either hosted inline or copied to `/config/www/` and referenced as `/local/great-hall-vacuum-broom.js`, then hard-refresh the browser.

Two optional custom cards replace the stock vacuum and alarm tiles with spell-book styled cards: `extras/great-hall-filch-card.js` (`custom:great-hall-filch-card`, entity a vacuum: controls, strength, per-room cleaning, room toggles, upkeep), `extras/great-hall-wards-card.js` (`custom:great-hall-wards-card`, entity an alarm panel: arm/disarm, live doors, windows, motion, who is home). Add each as a **JavaScript module** dashboard resource like the broom, then hard-refresh. They skip hidden, diagnostic and labelled entities, make no external requests, and need no card-mod. The Filch upkeep bars assume filter, main brush and side brush counts are hours; set `maxes` to match your vacuum.

`extras/great-hall-dashboard.yaml` is an example dashboard, "The Great Hall", laid out like Home Assistant's built-in Home dashboard: an overview with favorites, room cards, and a spellbook of shortcuts, plus one subpage per control type and one per room. The spell pages are Lumos (lights, with a Nox button to turn them all off), Protego (alarm, doors and windows, motion, who is home), Incendio & Glacius (heating, cooling, humidity and fans), Sonorus (media), Scourgify (robot vacuum), Accio (to-do lists), Meteolojinx (weather), Reparo (updates), and Episkey (low batteries). Most lists fill themselves with the `auto-entities` card (HACS), so new devices appear on their own. Create a label named "Hide in the Great Hall" and put it on any entity to keep it off those lists. The room buttons are a parchment map built with a `picture-elements` card; the example has two rooms to replace with your own floor plan. The file shows one room subpage; copy it for each area. The live version of this dashboard goes further than the example file: each spell and room opens as a **Bubble Card** pop-up (HACS, `custom:bubble-card`, standalone `cards:` format) instead of a subpage, lists use Bubble Card buttons and sliders, and the Protego and Incendio books glow when the alarm is armed or the furnace or air conditioning is running. The glow reads two template helpers you create yourself: `binary_sensor.furnace_running` (thermostat `hvac_action` is `heating`) and `binary_sensor.air_conditioning_running` (`cooling`). Cards that should sit on the hall without a frame, like the map and the spell shelf, carry `uix: {class: gh-plain}`. Paste it into a new dashboard's raw configuration editor and swap the placeholder entity and area IDs for your own.

## Credits

The house emblems are from [game-icons.net](https://game-icons.net), licensed [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/): [Lion](https://game-icons.net/1x1/lorc/lion.html) and [Snake](https://game-icons.net/1x1/lorc/snake.html) by Lorc, [Eagle head](https://game-icons.net/1x1/delapouite/eagle-head.html) by Delapouite, and [Badger](https://game-icons.net/1x1/caro-asercion/badger.html) by Caro Asercion. They are recoloured and scaled, not otherwise changed. Their data is in `tools/art/emblems.json`.

The approach of these themes is modelled on the themes in [Spook](https://github.com/frenck/spook) by Franck Nijhof (MIT): full colour scales, every colour tested for contrast, and a picture of the theme behind the dashboard. The contrast tests follow Spook's.

## Disclaimer

This is an unofficial, fan-made project. It is **not affiliated with, endorsed by, or sponsored by** Harry Potter, J.K. Rowling, Warner Bros. Entertainment Inc., or any of their licensors. Harry Potter, Hogwarts, the house names, and the spell names referenced in the example dashboard are trademarks or property of their respective owners and are used here only as light-hearted references in labels. The themes and scripts use original colors and styling, with no official artwork, logos, or text.
