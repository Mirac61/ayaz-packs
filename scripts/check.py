#!/usr/bin/env python3
"""Checks index.json against the files it lists and the rules Ayaz applies when it reads a pack.

    python3 scripts/check.py            verify
    python3 scripts/check.py --update   fill in size and sha256 from the files, then verify
    python3 scripts/check.py --root DIR check another checkout with these rules (CI does this for pull requests)

It only reads: nothing from the checked tree is run. Plugin sources are compiled (which runs none of their code) to
prove that each .wasm is exactly what the visible source builds.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = "https://raw.githubusercontent.com/Mirac61/ayaz-packs/main/"
COLOR = re.compile(r"^(#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})|(rgb|hsl)a?\([^()]*\)|transparent)$", re.I)
ID = re.compile(r"^[a-z0-9-]{1,32}$")
KEYS = json.loads((Path(__file__).parent / "theme-keys.json").read_text())
THEME_FIELDS = {"id", "name", "version", "author", "description", "license", "source", "extends", "ui", "syntax", "terminal"}
ICON_FIELDS = {"id", "name", "version", "author", "description", "file", "folder", "symbol"}
# A language pack carries shell commands; these mirror parseLanguagePack in the editor's app/langpacks.go.
LANGUAGE_FIELDS = {"id", "name", "version", "extensions", "languageId", "languageIds", "server", "debuggerInstall", "formatter", "debugger", "tests"}
PLATFORMS = {"all", "darwin", "windows", "linux", "linux-arch", "linux-debian", "linux-fedora"}
EXTENSION = re.compile(r"[a-z0-9_+-]{1,16}")
DEBUGGERS = {"go", "python", "lldb", "coreclr"}
TESTS = {"go", "js", "py"}
# A plugin's id is its file name and command; the editor refuses a leading "-" and more than 4 MB.
PLUGIN_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")
MAX_DOWNLOAD = 4 << 20
# UI plugins; these mirror internal/uiplugins in the editor.
UI_FILES = {"main.js", "style.css"}
UI_PERMISSIONS = {"editor:read", "editor:write"}
UI_FIELDS = {"id", "name", "version", "description", "permissions", "files"}
CSS_LOADS = re.compile(r"@import|url\s*\(|src\s*\(|image(-set)?\s*\(|\\", re.I)
# Not the security boundary (the editor's sandbox is): a plugin that even tries these is not listed.
JS_BANNED = re.compile(
    r"\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|RTCPeerConnection|webkitRTCPeerConnection|WebTransport"
    r"|eval|Function|importScripts|postMessage|createElement\(\s*['\"](iframe|script|link|meta))\b"
    r"|\bimport\s*\("
    r"|(?<![.\w-])(parent|top|opener|location)\s*[.\[=]|\b(window|self|globalThis)\.(parent|top|opener|location|open)\b"
)
MAX_UI_FILE = 256 << 10
MAX_LINE = 400

errors = []


def fail(msg):
    errors.append(msg)


def is_color(value):
    return isinstance(value, str) and bool(COLOR.match(value))


def local(url, what):
    """The file a raw URL names, inside this repository."""
    if not isinstance(url, str) or not url.startswith(RAW):
        fail(f"{what}: url must start with {RAW}")
        return None
    path = (ROOT / url[len(RAW) :]).resolve()
    if ROOT not in path.parents:
        fail(f"{what}: url leaves the repository")
        return None
    if not path.is_file():
        fail(f"{what}: {path.relative_to(ROOT)} is missing")
        return None
    return path


def check_file(entry, key, what):
    """The size and checksum of one download, and the file behind it."""
    meta = entry.get(key)
    if meta is None:
        return None
    if not isinstance(meta, dict):
        fail(f"{what}.{key} must be an object")
        return None
    path = local(meta.get("url"), f"{what}.{key}")
    if path is None:
        return None
    data = path.read_bytes()
    if meta.get("size") != len(data):
        fail(f"{what}.{key}: size is {meta.get('size')}, the file has {len(data)} bytes")
    if meta.get("sha256") != hashlib.sha256(data).hexdigest():
        fail(f"{what}.{key}: sha256 does not match the file")
    return path


def check_meta(entry, what):
    eid = entry.get("id")
    if not isinstance(eid, str) or not ID.match(eid):
        fail(f'{what}: id must be 1-32 lowercase letters, digits or "-", got {eid!r}')
        return None
    for key in ("name", "version"):
        if not isinstance(entry.get(key), str) or not entry.get(key).strip():
            fail(f"{what} {eid}: {key} must be a non-empty string")
    return eid


def check_theme(entry):
    eid = check_meta(entry, "themes")
    if eid is None:
        return
    what = f"themes/{eid}"
    path = check_file(entry, "theme", what)
    check_file(entry, "preview", what)
    if path is None:
        return
    spec = json.loads(path.read_text())
    if not isinstance(spec, dict):
        fail(f"{what}: theme.json must be an object")
        return
    if spec.get("id") != eid:
        fail(f'{what}: "id" in theme.json must be "{eid}"')
    for key in ("license", "source"):
        if not isinstance(spec.get(key), str) or not spec.get(key).strip():
            fail(f"{what}: {key} must name the palette's licence or where it comes from")
    if spec.get("extends") not in KEYS["builtinThemes"]:
        fail(f'{what}: "extends" must name a built-in theme, one of {", ".join(KEYS["builtinThemes"])}')
    for part in ("ui", "syntax", "terminal"):
        if part not in spec:
            continue
        colours = spec[part]
        if not isinstance(colours, dict):
            fail(f"{what}.{part} must be an object of colors")
            continue
        for key, value in colours.items():
            if key not in KEYS[part]:
                fail(f'{what}.{part}: unknown color "{key}"')
            if not is_color(value):
                fail(f'{what}.{part}.{key} must be a color like "#7e9cd8" or "rgb(255 255 255 / 0.1)"')
    unknown = set(spec) - THEME_FIELDS
    if unknown:
        fail(f"{what}: unknown field(s) {', '.join(sorted(unknown))}")


def check_icons(entry):
    eid = check_meta(entry, "icons")
    if eid is None:
        return
    what = f"icons/{eid}"
    path = check_file(entry, "icons", what)
    check_file(entry, "preview", what)
    if path is None:
        return
    spec = json.loads(path.read_text())
    if not isinstance(spec, dict):
        fail(f"{what}: icons.json must be an object")
        return
    if spec.get("id") != eid:
        fail(f'{what}: "id" in icons.json must be "{eid}"')
    for part in ("file", "folder", "symbol"):
        if part not in spec:
            continue
        icons = spec[part]
        if not isinstance(icons, dict):
            fail(f"{what}.{part} must be an object of name → [glyph, color]")
            continue
        for name, value in icons.items():
            if not isinstance(value, list) or len(value) != 2:
                fail(f'{what}.{part}.{name} must be [glyph, color]')
                continue
            glyph, colour = value
            if not isinstance(glyph, str) or not 1 <= len(glyph) <= 4:
                fail(f"{what}.{part}.{name}: glyph must be 1-4 characters")
            if not is_color(colour):
                fail(f"{what}.{part}.{name}: color must be a color like \"#7e9cd8\"")
    unknown = set(spec) - ICON_FIELDS
    if unknown:
        fail(f"{what}: unknown field(s) {', '.join(sorted(unknown))}")


def printable(value):
    """No newline, control, bidi or zero-width character in any key or string: the editor shows commands verbatim."""
    if isinstance(value, str):
        return value.isprintable()
    if isinstance(value, list):
        return all(printable(v) for v in value)
    if isinstance(value, dict):
        return all(printable(k) and printable(v) for k, v in value.items())
    return True


def check_block(block, fields, what):
    """A server or formatter object, or an install map: only known keys, no empty values."""
    if not isinstance(block, dict) or not block:
        fail(f"{what} must be a non-empty object")
        return
    for key, value in block.items():
        if key not in fields:
            fail(f'{what}: unknown field "{key}"')
        elif key == "install":
            check_block(value, PLATFORMS, f"{what}.install")
        elif not isinstance(value, str) or not value.strip():
            fail(f"{what}.{key} must be a non-empty string")


def check_language(entry):
    eid = check_meta(entry, "languages")
    if eid is None:
        return
    what = f"languages/{eid}"
    path = check_file(entry, "language", what)
    if path is None:
        if "language" not in entry:
            fail(f"{what}: language is missing")
        return
    spec = json.loads(path.read_text())
    if not isinstance(spec, dict):
        fail(f"{what}: language.json must be an object")
        return
    if not printable(spec):
        fail(f"{what}: control or invisible character in a value")
    for key in ("id", "version", "name"):
        if spec.get(key) != entry.get(key):
            fail(f'{what}: "{key}" in language.json and in index.json must match')
    unknown = set(spec) - LANGUAGE_FIELDS
    if unknown:
        fail(f"{what}: unknown field(s) {', '.join(sorted(unknown))}")
    for key, limit in (("name", 64), ("version", 32)):
        if isinstance(spec.get(key), str) and len(spec[key].encode()) > limit:
            fail(f"{what}: {key} is longer than {limit} bytes")
    if "languageId" in spec and (not isinstance(spec["languageId"], str) or not spec["languageId"]):
        fail(f"{what}: languageId must be a non-empty string")
    extensions = spec.get("extensions")
    if not isinstance(extensions, list) or not extensions or not all(
        isinstance(e, str) and EXTENSION.fullmatch(e) for e in extensions
    ):
        fail(f"{what}: extensions must be a list of lower case endings without the dot")
    if isinstance(extensions, list) and len(extensions) > 16:
        fail(f"{what}: more than 16 extensions")
    ids = spec.get("languageIds")
    if "languageIds" in spec and (
        not isinstance(ids, dict)
        or not ids
        or not all(k in (extensions or []) and isinstance(v, str) and v.strip() for k, v in ids.items())
    ):
        fail(f"{what}: languageIds names one id per extension of the pack")
    server_name = spec.get("server", {}).get("name") if isinstance(spec.get("server"), dict) else None
    if isinstance(server_name, str) and len(server_name.encode()) > 64:
        fail(f"{what}: server.name is longer than 64 bytes")
    if "server" in spec:
        check_block(spec["server"], {"name", "command", "install"}, f"{what}.server")
        server = spec["server"] if isinstance(spec["server"], dict) else {}
        if not server.get("name") or not server.get("command") or not spec.get("languageId"):
            fail(f"{what}: a server needs name, command and languageId")
    if "formatter" in spec:
        check_block(spec["formatter"], {"command", "install"}, f"{what}.formatter")
        if not isinstance(spec["formatter"], dict) or not spec["formatter"].get("command"):
            fail(f"{what}: a formatter needs a command")
    if "debuggerInstall" in spec:
        check_block(spec["debuggerInstall"], PLATFORMS, f"{what}.debuggerInstall")
    for key, known in (("debugger", DEBUGGERS), ("tests", TESTS)):
        if key in spec and spec[key] not in known:
            fail(f'{what}: "{key}" must be one of {", ".join(sorted(known))}')


def check_plugin(entry):
    eid = check_meta(entry, "plugins")
    if eid is None:
        return
    what = f"plugins/{eid}"
    if not PLUGIN_ID.match(eid):
        fail(f'{what}: a plugin id must not start with "-"')
    path = check_file(entry, "plugin", what)
    if path is None:
        if "plugin" not in entry:
            fail(f"{what}: plugin is missing")
        return
    if path != ROOT / "plugins" / eid / f"{eid}.wasm":
        fail(f"{what}: the file must be plugins/{eid}/{eid}.wasm")
    readme = check_file(entry, "readme", what)
    if readme is not None and readme != ROOT / "plugins" / eid / "README.md":
        fail(f"{what}: the readme must be plugins/{eid}/README.md")
    data = path.read_bytes()
    check_source(path, data, what)
    if not data.startswith(b"\0asm"):
        fail(f"{what}: not a WebAssembly file")
    if len(data) > MAX_DOWNLOAD:
        fail(f"{what}: larger than 4 MB")


def check_source(path, data, what):
    """The .wasm has to be what the .go files beside it build, so there is nothing in it nobody could read."""
    sources = sorted(path.parent.glob("*.go"))
    if not sources:
        fail(f"{what}: no Go source beside the .wasm")
        return
    with tempfile.TemporaryDirectory() as tmp:
        for source in sources:
            shutil.copyfile(source, Path(tmp) / source.name)
        # our own go.mod: standard library only, no downloads, no other toolchain
        (Path(tmp) / "go.mod").write_text("module wasmplugin\n\ngo 1.24\n")
        env = os.environ | {"GOOS": "wasip1", "GOARCH": "wasm", "CGO_ENABLED": "0", "GOTOOLCHAIN": "local",
                            "GOPROXY": "off", "GOWORK": "off", "GOFLAGS": ""}
        run = subprocess.run(
            ["go", "build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w -buildid=", "-o", "out.wasm", "."],
            cwd=tmp, env=env, capture_output=True, text=True,
        )
        if run.returncode != 0:
            fail(f"{what}: the source does not build: {run.stderr.strip()[:500]}")
        elif (Path(tmp) / "out.wasm").read_bytes() != data:
            fail(f"{what}: the .wasm is not what the source builds (see PLUGINS.md for the exact command)")


def check_ui(entry):
    eid = check_meta(entry, "ui")
    if eid is None:
        return
    what = f"ui/{eid}"
    if not PLUGIN_ID.match(eid):
        fail(f'{what}: a plugin id must not start with "-"')
    path = check_file(entry, "manifest", what)
    if path is None:
        if "manifest" not in entry:
            fail(f"{what}: manifest is missing")
        return
    folder = ROOT / "ui" / eid
    if path != folder / "plugin.json":
        fail(f"{what}: the manifest must be ui/{eid}/plugin.json")
        return
    if path.stat().st_size > 16 << 10:
        fail(f"{what}: plugin.json is larger than 16 KB")
    spec = json.loads(path.read_text())
    if not isinstance(spec, dict) or not printable(spec):
        fail(f"{what}: plugin.json must be an object without control or invisible characters")
        return
    for key in ("id", "name", "version"):
        if spec.get(key) != entry.get(key):
            fail(f'{what}: "{key}" in plugin.json and in index.json must match')
    if set(spec) - UI_FIELDS:
        fail(f"{what}: unknown field(s) {', '.join(sorted(set(spec) - UI_FIELDS))}")
    if len(str(spec.get("name")).encode()) > 60:
        fail(f"{what}: name is longer than 60 bytes")
    if len(str(spec.get("version")).encode()) > 32:
        fail(f"{what}: version is longer than 32 bytes")
    permissions = spec.get("permissions", [])
    if not isinstance(permissions, list) or any(p not in UI_PERMISSIONS for p in permissions):
        fail(f"{what}: permissions may only be {', '.join(sorted(UI_PERMISSIONS))}")
    files = spec.get("files")
    if not isinstance(files, dict) or not files or set(files) - UI_FILES:
        fail(f"{what}: files must name main.js and/or style.css")
        return
    extra = {p.name for p in folder.iterdir()} - set(files) - {"plugin.json", "README.md"}
    if extra:
        fail(f"{what}: unlisted file(s) {', '.join(sorted(extra))}")
    for name, sha in files.items():
        file = folder / name
        if not file.is_file():
            fail(f"{what}: {name} is missing")
            continue
        data = file.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            fail(f"{what}: sha256 of {name} does not match plugin.json")
        if len(data) > MAX_UI_FILE:
            fail(f"{what}: {name} is larger than 256 KB")
        text = data.decode("utf-8", errors="replace")
        if any(not (c.isprintable() or c in "\n\t") for c in text):
            fail(f"{what}: {name} has control or invisible characters")
        if any(len(line) > MAX_LINE for line in text.split("\n")):
            fail(f"{what}: {name} has a line over {MAX_LINE} characters; ship readable source, not a minified build")
        if name == "style.css" and CSS_LOADS.search(text):
            fail(f"{what}: style.css may not use @import, url(), src(), image() or backslashes")
        if name == "main.js":
            for word in sorted({m.group(0) for m in JS_BANNED.finditer(text)}):
                fail(f"{what}: main.js uses {word!r}, which listed plugins may not")


def update(index):
    """Fill in size and sha256 from the files, so a new pack only needs its JSON."""
<<<<<<< HEAD
    for entry in index.get("themes", []) + index.get("icons", []) + index.get("languages", []) + index.get("plugins", []) + index.get("ui", []):
        for key in ("theme", "icons", "language", "plugin", "manifest", "preview"):
=======
    for entry in index.get("themes", []) + index.get("icons", []) + index.get("languages", []) + index.get("plugins", []):
        for key in ("theme", "icons", "language", "plugin", "preview", "readme"):
>>>>>>> origin/main
            meta = entry.get(key)
            if not isinstance(meta, dict) or not isinstance(meta.get("url"), str):
                continue
            path = (ROOT / meta["url"][len(RAW) :]) if meta["url"].startswith(RAW) else None
            if path is None or not path.is_file():
                continue
            data = path.read_bytes()
            meta["size"] = len(data)
            meta["sha256"] = hashlib.sha256(data).hexdigest()
    (ROOT / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")


def main():
    global ROOT
    if "--root" in sys.argv[1:]:
        ROOT = Path(sys.argv[sys.argv.index("--root") + 1]).resolve()
    update_mode = "--update" in sys.argv[1:]
    index = json.loads((ROOT / "index.json").read_text())
    for path in ROOT.rglob("*"):
        if path.is_symlink():
            fail(f"{path.relative_to(ROOT)}: symbolic links are not allowed")
    if update_mode:
        update(index)
        index = json.loads((ROOT / "index.json").read_text())
    if index.get("version") != 1:
        fail("index.json: \"version\" must be 1")
    for entry in index.get("themes", []):
        check_theme(entry)
    for entry in index.get("icons", []):
        check_icons(entry)
    for entry in index.get("languages", []):
        check_language(entry)
    for entry in index.get("plugins", []):
        check_plugin(entry)
    for entry in index.get("ui", []):
        check_ui(entry)
    if errors:
        print(f"{len(errors)} problem(s):")
        for e in errors:
            print(f"  - {e}")
        return 1
    themes = len(index.get("themes", []))
    icons = len(index.get("icons", []))
    languages = len(index.get("languages", []))
    plugins = len(index.get("plugins", []))
    print(f"ok: {themes} theme(s), {icons} icon pack(s), {languages} language pack(s), {plugins} plugin(s), {len(index.get('ui', []))} UI plugin(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
