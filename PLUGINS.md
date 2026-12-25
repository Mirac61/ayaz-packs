# Writing a plugin for Ayaz

There are two kinds. Pick the smallest one that does the job.

| | WASM plugin | UI plugin |
|---|---|---|
| For | transforming the selection or file | own panel, status line item, commands, app CSS |
| Written in | Go (standard library only) | plain JavaScript and CSS |
| Can reach | what it is given; no network | what `ayaz.*` offers; no network except the gap below |
| Folder | `plugins/<id>/` | `ui/<id>/` |

An `id` is 1-32 lowercase letters, digits or `-`, not starting with `-`, and equals the folder name.

## UI plugins

Copy [`ui/word-count`](ui/word-count); it is complete.

`plugin.json`:

```json
{
  "id": "word-count",
  "name": "Word count",
  "version": "1.0.0",
  "description": "Counts the words of the selection or the open file.",
  "permissions": ["editor:read"],
  "files": { "main.js": "<sha256 of main.js>", "style.css": "<sha256 of style.css>" }
}
```

`files` names only the files you have (`shasum -a 256 main.js`). No other files, except a `README.md`.

### The script

`main.js` runs once in a sandboxed frame. Its `document` is your panel.

| Call | What it does | Right |
|---|---|---|
| `ayaz.addCommand(id, title, run)` | a command in the palette (at most 30; `id`: `a-z0-9-`) | |
| `ayaz.setStatus(text, commandId?)` | your status line item; `""` removes it | |
| `ayaz.showPanel()`, `ayaz.hidePanel()` | | |
| `ayaz.toast(text)` | a short message | |
| `await ayaz.load()`, `await ayaz.save(text)` | your own storage, one string, at most 64 KB | |
| `await ayaz.read()` | `{ path, text, selection }` of the open file, or `null` | `editor:read` |
| `await ayaz.replaceSelection(text)` | | `editor:write` |

A call without its right rejects. There is no other file and no access to the app.

The sandbox blocks requests, images, navigation and popups. It cannot fully block **WebRTC** or DNS
prefetch: a deliberately malicious script could use them to send out what it was allowed to read.
That is why every listed plugin is reviewed, and why `editor:read` needs a reason.
Build the panel with `textContent`, never `innerHTML` with text from a file.

### The style sheet

`style.css` applies to the whole app and is off while a dialog is open. It must not load anything:
no `url()`, `@import`, `src()`, `image()` or backslashes.

### Try it

Copy the folder to `<config>/ui/<id>/`, run **Plugins: Manage UI plugins** and allow it. A listed plugin is installed with
**Plugins: Install a UI plugin**.
`<config>` is `~/.config/ayaz` (Linux), `~/Library/Application Support/ayaz` (macOS),
`%AppData%\ayaz` (Windows). After every change, update the hashes; Ayaz asks again.

## WASM plugins

The plugin reads the text on standard input and writes the replacement to standard output
(see [`plugins/sortlines/main.go`](plugins/sortlines/main.go)). The `.go` source sits beside the
`.wasm`, and CI checks that they match byte for byte. Build with Go 1.27.4:

```sh
tmp=$(mktemp -d) && cp plugins/<id>/*.go "$tmp" && printf 'module wasmplugin\n\ngo 1.24\n' > "$tmp/go.mod"
(cd "$tmp" && GOTOOLCHAIN=local GOOS=wasip1 GOARCH=wasm CGO_ENABLED=0 \
  go build -trimpath -buildvcs=false -ldflags="-s -w -buildid=" -o out.wasm .)
cp "$tmp/out.wasm" plugins/<id>/<id>.wasm
```

## Get it listed

1. Add your entry to `index.json` (`id`, `name`, `version`, `author`, `description`, and the URL of
   `plugin.wasm` under `plugin` or of `plugin.json` under `manifest`; see the existing entries).
2. `python3 scripts/check.py --update`, then `python3 scripts/check.py`.
3. Open a pull request that says what the plugin does and why it needs each right.

The owner reads the source before merging. Rejected: minified or generated code, anything that
tries to reach the network or the app, more rights than the plugin needs. A changed plugin needs a
higher `version`, or people are not offered the update.
