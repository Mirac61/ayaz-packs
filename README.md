# ayaz-packs

Theme and icon packs for [Ayaz](https://github.com/Mirac61/ayaz). The editor reads
[`index.json`](index.json) when the Themes or Icons page is opened; everything here is data
(colour names and glyphs), never code.

## Layout

```
index.json                 the catalogue
themes/<id>/theme.json     a theme; extends one of the editor's built-in themes
themes/<id>/preview.png    optional, 480×300
icons/<id>/icons.json      an icon pack
icons/<id>/preview.png     optional
```

## Add a pack

1. Create `themes/<id>/` with a `theme.json` (see [`themes/dracula`](themes/dracula)) and, if you
   like, a preview. `license` and `source` are required; add the row to [`CREDITS.md`](CREDITS.md).
2. Add an entry to `index.json` with `id`, `name`, `version`, `author`, `description` and the
   URL of `theme.json`.
3. `python3 scripts/check.py --update` fills in `size` and `sha256`, `python3 scripts/check.py`
   verifies the catalogue against the files.
4. Open a pull request; CI runs the same check.

`scripts/theme-keys.json` mirrors the colour names and built-in themes of the editor and has
to follow when the editor adds one. `python3 scripts/make-preview.py themes/<id>` draws a
preview from the theme's own colours.
