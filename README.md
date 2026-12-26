# ayaz-packs

Theme, icon and language packs and plugins for [Ayaz](https://github.com/Mirac61/ayaz). The editor
reads [`index.json`](index.json) when the Themes, Languages or Plugins page is opened. Themes and
icons are data. A language pack names shell commands, which the editor shows before it installs one.
A plugin is a WebAssembly program: it gets the selection or file and can replace it, and has no files
and no network. A UI plugin is JavaScript in a sandbox and asks before it first runs; the sandbox
has one known gap, see [`PLUGINS.md`](PLUGINS.md).

## Layout

```
index.json                 the catalogue
themes/<id>/theme.json     a theme; extends one of the editor's built-in themes
themes/<id>/preview.png    optional, 480×300
icons/<id>/icons.json      an icon pack
icons/<id>/preview.png     optional
languages/<id>/language.json  a language pack; server, formatter and install commands
<<<<<<< HEAD
plugins/<id>/<id>.wasm     a WebAssembly plugin, at most 4 MB, with its Go source
ui/<id>/plugin.json        a UI plugin: panel, status item, commands, CSS
=======
plugins/<id>/<id>.wasm     a plugin, at most 4 MB
plugins/<id>/README.md     optional, shown when the plugin is opened in the marketplace
>>>>>>> origin/main
```

## Install a pack

The editor reads the packs that are installed in its config folder (`~/.config/ayaz` on Linux,
`~/Library/Application Support/ayaz` on macOS, `%AppData%\ayaz` on Windows):

```
<config>/themes/<id>/theme.json     a theme pack
<config>/icons/<id>/icons.json       an icon pack
<config>/languages/<id>/language.json a language pack; install it from the Languages page, which shows its commands
```

So a pack from this repository is installed by copying its file into that folder: `themes/dracula/theme.json`
becomes `<config>/themes/dracula/theme.json`, `icons/nord/icons.json` becomes `<config>/icons/nord/icons.json`.
The Settings window lists what it finds there: the **Themes** page its themes, the **Icon packs** tab its icon packs.

## Add a theme pack

1. Create `themes/<id>/` with a `theme.json` (see [`themes/dracula`](themes/dracula)) and, if you
   like, a preview. `license` and `source` are required; add the row to [`CREDITS.md`](CREDITS.md).
2. Add an entry to `index.json` with `id`, `name`, `version`, `author`, `description` and the
   URL of `theme.json`.
3. `python3 scripts/check.py --update` fills in `size` and `sha256`, `python3 scripts/check.py`
   verifies the catalogue against the files.
4. Open a pull request; CI runs the same check.

## Add a language pack

1. Create `languages/<id>/language.json` (see [`languages/python`](languages/python)). The editor
   refuses unknown fields and invisible characters; `scripts/check.py` checks the same.
2. Add an entry to `languages` in `index.json` with `id`, `name`, `version`, `author`,
   `description` and the URL of `language.json` under `language`.
3. `python3 scripts/check.py --update`, then open a pull request.

## Add an icon pack

1. Create `icons/<id>/` with an `icons.json` (see [`icons/devicons`](icons/devicons)) and, if you
   like, a preview. The file holds three maps of `name → [glyph, color]`:

   | Map | The name is | The glyph is |
   |---|---|---|
   | `file` | a file extension without the dot (`ts`), or a file name (`.gitignore`, `Makefile`) | a Nerd Font codepoint |
   | `folder` | a folder name (`src`, `.git`) | a Nerd Font codepoint |
   | `symbol` | an LSP symbol kind (`class`, `function`) | a Nerd Font codepoint |

   The colour is a colour like `#7e9cd8`. A pack holds only these keys: `id`, `name`, `version`,
   `author`, `description`, `file`, `folder`, `symbol`. The licence and the source of the palette
   belong in [`CREDITS.md`](CREDITS.md).
2. Add an entry to `index.json` with `id`, `name`, `version`, `author`, `description` and the
   URL of `icons.json`.
3. `python3 scripts/check.py --update` fills in `size` and `sha256`, `python3 scripts/check.py`
   verifies the catalogue against the files.
4. Open a pull request; CI runs the same check.

`scripts/theme-keys.json` mirrors the colour names and built-in themes of the editor and has
to follow when the editor adds one. `python3 scripts/make-preview.py themes/<id>` draws a
preview from the theme's own colours.

## Add a plugin

<<<<<<< HEAD
See [`PLUGINS.md`](PLUGINS.md). Plugins with their own UI live in `ui/<id>/`, WebAssembly plugins in
`plugins/<id>/` with their source. The `.wasm` files contain the Go runtime; see
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
=======
A plugin's source lives in the Ayaz repository under
[`examples/plugins/<id>`](https://github.com/Mirac61/ayaz/tree/main/examples/plugins). Only the built
file is kept here. From the Ayaz repository, with this one next to it (the shipped files were built
with Go 1.27.4):

```sh
GOOS=wasip1 GOARCH=wasm go build -trimpath -ldflags="-s -w -buildid=" \
  -o ../ayaz-packs/plugins/<id>/<id>.wasm ./examples/plugins/<id>
```

Then add the entry to the `plugins` list of `index.json` (`id`, `name`, `version`, `author`,
`description`, `plugin.url`, and `readme.url` if there is a `README.md`) and run `scripts/check.py` as above. The `.wasm` files contain the Go
runtime; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
>>>>>>> origin/main
