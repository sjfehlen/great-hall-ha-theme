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

## Disclaimer

Original colors and styling only, with no official artwork or logos. Not affiliated with or endorsed by any film, book, or studio franchise.

## Extras

`extras/great-hall-vacuum-broom.js` replaces the robot in the vacuum more-info dialog with a broom that sweeps and wanders while the vacuum cleans, leans on the dock when docked, and wobbles red on error. With "reduce motion" enabled it moves slowly instead of stopping. It makes no external requests and does not need card-mod. HACS does not install it. Add it as a dashboard resource of type **JavaScript module**, either hosted inline or copied to `/config/www/` and referenced as `/local/great-hall-vacuum-broom.js`, then hard-refresh the browser.
