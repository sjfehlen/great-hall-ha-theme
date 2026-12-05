# Great Hall Themes for Home Assistant

Four castle-hall themes for Home Assistant. Each has a dark mode (a vaulted hall by candlelight) and a light mode (aged parchment), with serif type, gilt card borders, and house-style colors on switches, sliders, and the sidebar.

| Theme | Colors |
|---|---|
| Great Hall Lion | Scarlet and gold |
| Great Hall Serpent | Emerald and silver |
| Great Hall Eagle | Blue and bronze |
| Great Hall Badger | Yellow and black |

## Install with HACS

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

Copy `themes/great-hall/great-hall.yaml` into your `config/themes/` folder and reload themes.

## Customizing

All four themes share one base through YAML anchors at the top of `great-hall.yaml`. Only the accent colors differ per theme, so tweaking the base changes all four.

## Disclaimer

Original colors and styling only, with no official artwork or logos. Not affiliated with or endorsed by any film, book, or studio franchise.
