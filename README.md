# Great Hall Themes for Home Assistant

Four castle-hall themes for Home Assistant. Each has a dark mode (a vaulted hall by candlelight) and a light mode (aged parchment), with serif type and house-style colors throughout.

With [card-mod](https://github.com/thomasloven/lovelace-card-mod) installed it goes further:

- **Cards** get a thin gilt frame with corner brackets, a faint candle glow, stone-course texture, and a glow on hover. Card titles are small-caps with a gilt rule and a gentle flicker.
- **Sidebar** becomes a stone wall with a gilt rail. The selected item gets a gilt bar and a candle-lit wash.
- **Dashboard header** gets a gilt underline and small-caps title.
- **Dashboard background** is a candlelit vignette over stone courses (dark) or mottled parchment (light).
- **Dialogs** get a gilt outline and glow.
- **State colors** (lights, climate, locks, success/warning/error) are retuned to candle, ember, and potion tones.

Without card-mod you still get the palette, fonts, background, and state colors.

| Theme | Colors |
|---|---|
| Great Hall Lion | Scarlet and gold |
| Great Hall Serpent | Emerald and silver |
| Great Hall Eagle | Blue and bronze |
| Great Hall Badger | Yellow and black |

## Install with HACS

For the full look, install **card-mod** from HACS (Dashboard category) first.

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

## Customizing

All four themes share one base through YAML anchors at the top of `great-hall.yaml`. Only the accent colors differ per theme, so tweaking the base changes all four.

## Extras

`extras/great-hall-vacuum-broom.js` replaces the robot in the vacuum more-info dialog with a broom that sweeps and wanders while the vacuum cleans, leans on the dock when docked, and wobbles red on error. With "reduce motion" enabled it moves slowly instead of stopping. It makes no external requests and does not need card-mod. HACS does not install it. Add it as a dashboard resource of type **JavaScript module**, either hosted inline or copied to `/config/www/` and referenced as `/local/great-hall-vacuum-broom.js`, then hard-refresh the browser.

Three optional custom cards replace the stock vacuum, alarm and thermostat tiles with spell-book styled cards: `extras/great-hall-filch-card.js` (`custom:great-hall-filch-card`, entity a vacuum: controls, strength, per-room cleaning, room toggles, upkeep), `extras/great-hall-wards-card.js` (`custom:great-hall-wards-card`, entity an alarm panel: arm/disarm, live doors, windows, motion, who is home) and `extras/great-hall-hearth-card.js` (`custom:great-hall-hearth-card`, entity a climate device: a draggable dial like Home Assistant's own thermostat, target − / +, modes, fan, presets, and a Rooms list of temperature sensors that have an area; set `rooms:` to pick the sensors yourself). Add each as a **JavaScript module** dashboard resource like the broom, then hard-refresh. They skip hidden, diagnostic and labelled entities, make no external requests, and need no card-mod. The Filch upkeep bars assume filter, main brush and side brush counts are hours; set `maxes` to match your vacuum.

`extras/great-hall-dashboard.yaml` is an example dashboard, "The Great Hall", laid out like Home Assistant's built-in Home dashboard: an overview with favorites, room cards, and a spellbook of shortcuts, plus one subpage per control type and one per room. The spell pages are Lumos (lights, with a Nox button to turn them all off), Protego (alarm, doors and windows, motion, who is home), Incendio & Glacius (heating, cooling, humidity and fans), Sonorus (media), Scourgify (robot vacuum), Accio (to-do lists), Meteolojinx (weather), Reparo (updates), and Episkey (low batteries). Most lists fill themselves with the `auto-entities` card (HACS), so new devices appear on their own. Create a label named "Hide in the Great Hall" and put it on any entity to keep it off those lists. The room buttons are a parchment map built with a `picture-elements` card; the example has two rooms to replace with your own floor plan. The file shows one room subpage; copy it for each area. The live version of this dashboard goes further than the example file: each spell and room opens as a **Bubble Card** pop-up (HACS, `custom:bubble-card`, standalone `cards:` format) instead of a subpage, lists use Bubble Card buttons and sliders, and the Protego and Incendio books glow when the alarm is armed or the furnace or air conditioning is running. The glow reads two template helpers you create yourself: `binary_sensor.furnace_running` (thermostat `hvac_action` is `heating`) and `binary_sensor.air_conditioning_running` (`cooling`). Paste it into a new dashboard's raw configuration editor and swap the placeholder entity and area IDs for your own.

## Disclaimer

This is an unofficial, fan-made project. It is **not affiliated with, endorsed by, or sponsored by** Harry Potter, J.K. Rowling, Warner Bros. Entertainment Inc., or any of their licensors. Harry Potter, Hogwarts, the house names, and the spell names referenced in the example dashboard are trademarks or property of their respective owners and are used here only as light-hearted references in labels. The themes and scripts use original colors and styling, with no official artwork, logos, or text.
