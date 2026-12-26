# ayaz-packs

Official community catalogue of themes, icon packs, language packs, and plugins for the
[Ayaz](https://github.com/Mirac61/ayaz) editor.

When you open the **Themes**, **Languages**, or **Plugins** page in Ayaz, the editor reads
[`index.json`](index.json) from this repository and lets you install items directly.

## What's in here?

| Type | Folder | What it does | Runs code? |
|---|---|---|---|
| **Theme** | `themes/<id>/` | Colors extending a built-in Ayaz theme | No (JSON data) |
| **Icon pack** | `icons/<id>/` | Nerd Font icons and colors for files, folders, and symbols | No (JSON data) |
| **Language pack** | `languages/<id>/` | LSP server, formatter, and install commands | Shows shell commands before running |
| **WASM plugin** | `plugins/<id>/` | Transforms the selected text or open file | Sandboxed WebAssembly (no files, no network) |
| **UI plugin** | `ui/<id>/` | Adds a panel, status item, commands, or custom CSS | Sandboxed JavaScript (asks permission first; see [`PLUGINS.md`](PLUGINS.md) for the known WebRTC/DNS gap) |

## Use a pack

### Easiest way (in Ayaz)
Open **Settings** (or the **Marketplace**) in Ayaz, pick a theme, icon pack, language pack, or
plugin, and click **Install**. For language packs, Ayaz shows the shell commands before running them.
For UI plugins, Ayaz asks before running the script for the first time.

### Manual install (for local testing)
Copy a pack folder into your Ayaz config directory:

| OS | Config folder (`<config>`) |
|---|---|
| Linux | `~/.config/ayaz` |
| macOS | `~/Library/Application Support/ayaz` |
| Windows | `%AppData%\ayaz` |

| Type | Destination |
|---|---|
| Theme | `<config>/themes/<id>/theme.json` |
| Icon pack | `<config>/icons/<id>/icons.json` |
| Language pack | `<config>/languages/<id>/language.json` |
| UI plugin | `<config>/ui/<id>/` (run **Plugins: Manage UI plugins** to allow it) |

Example: copying `themes/dracula/theme.json` to `<config>/themes/dracula/theme.json` makes
**Dracula** appear on the **Themes** page.

## Repository layout

```text
index.json                     catalogue read by Ayaz (generated checksums & sizes)
themes/<id>/theme.json         theme definition; extends a built-in theme
themes/<id>/preview.png        optional preview image (480×300)
icons/<id>/icons.json          icon pack definition
icons/<id>/preview.png         optional preview image
languages/<id>/language.json   language pack (LSP, formatter, install commands)
plugins/<id>/<id>.wasm         WebAssembly plugin (max 4 MB) + Go source
plugins/<id>/README.md         optional, shown in the marketplace
ui/<id>/plugin.json            UI plugin manifest, script, optional CSS & README.md
```

## Contribute a pack or plugin

All packs follow the same 4-step workflow:

1. **Create a folder** with a lowercase `id` (`a-z`, `0-9`, `-`; matching the folder name).
2. **Add an entry** to the matching list in [`index.json`](index.json) (copy an existing entry).
3. **Update checksums & validate** with Python 3:
   ```sh
   python3 scripts/check.py --update
   python3 scripts/check.py
   python3 scripts/test_check.py
   ```
4. **Open a pull request** — CI runs the same checks automatically.

> [!TIP]
> The easiest way to start is to copy an existing example folder and modify it.

### Add a theme pack

1. Copy [`themes/dracula`](themes/dracula) to `themes/<id>/` and edit `theme.json`.
   Both `license` and `source` are required. Add a row to [`CREDITS.md`](CREDITS.md).
2. Optional: generate a preview image from your theme's colors:
   ```sh
   python3 scripts/make-preview.py themes/<id>
   ```
   *(If the editor adds new color keys or built-in themes, update `scripts/theme-keys.json`.)*
3. Add your entry to `themes` in `index.json` (`id`, `name`, `version`, `author`, `description`,
   and the URL of `theme.json`).
4. Run `scripts/check.py --update`, `scripts/check.py`, and open a pull request.

### Add an icon pack

1. Copy [`icons/devicons`](icons/devicons) to `icons/<id>/` and edit `icons.json`.
   Only these top-level keys are allowed: `id`, `name`, `version`, `author`, `description`,
   `file`, `folder`, `symbol`.

   Each map contains `name -> [glyph, color]` entries (color like `#7e9cd8`):

   | Map | Key is | Glyph is |
   |---|---|---|
   | `file` | extension without dot (`ts`) or filename (`.gitignore`, `Makefile`) | Nerd Font codepoint |
   | `folder` | folder name (`src`, `.git`) | Nerd Font codepoint |
   | `symbol` | LSP symbol kind (`class`, `function`) | Nerd Font codepoint |

   Add the palette's license and source to [`CREDITS.md`](CREDITS.md).
2. Add your entry to `icons` in `index.json` (`id`, `name`, `version`, `author`, `description`,
   and the URL of `icons.json`).
3. Run `scripts/check.py --update`, `scripts/check.py`, and open a pull request.

### Add a language pack

1. Copy [`languages/python`](languages/python) to `languages/<id>/` and edit `language.json`.
   Unknown fields and invisible characters are rejected by both the editor and `scripts/check.py`.
2. Add your entry to `languages` in `index.json` (`id`, `name`, `version`, `author`,
   `description`, and the URL of `language.json` under `language`).
3. Run `scripts/check.py --update`, `scripts/check.py`, and open a pull request.

### Add a plugin (WASM or UI)

See [`PLUGINS.md`](PLUGINS.md) for the complete guide, permissions, sandbox rules, and Go build
command.

- **UI plugins** live in `ui/<id>/` (plain JavaScript + optional CSS; copy
  [`ui/word-count`](ui/word-count) to start).
- **WebAssembly plugins** live in `plugins/<id>/` with their Go source alongside `<id>.wasm`
  (copy [`plugins/sortlines`](plugins/sortlines) to start). CI checks that `.wasm` matches the
  source byte for byte.
- Add an optional `README.md` inside the plugin folder to display it in the Ayaz marketplace
  (linked via `readme.url` in `index.json`).
- The `.wasm` files bundle the Go runtime; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
