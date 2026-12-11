#!/usr/bin/env python3
"""Checks index.json against the files it lists and the rules Ayaz applies when it reads a pack.

    python3 scripts/check.py            verify
    python3 scripts/check.py --update   fill in size and sha256 from the files, then verify
"""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = "https://raw.githubusercontent.com/Mirac61/ayaz-packs/main/"
COLOR = re.compile(r"^(#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})|(rgb|hsl)a?\([^()]*\)|transparent)$", re.I)
ID = re.compile(r"^[a-z0-9-]{1,32}$")
KEYS = json.loads((Path(__file__).parent / "theme-keys.json").read_text())
THEME_FIELDS = {"id", "name", "version", "author", "description", "license", "source", "extends", "ui", "syntax", "terminal"}
ICON_FIELDS = {"id", "name", "version", "author", "description", "file", "folder", "symbol"}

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


def update(index):
    """Fill in size and sha256 from the files, so a new pack only needs its JSON."""
    for entry in index.get("themes", []) + index.get("icons", []):
        for key in ("theme", "icons", "preview"):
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
    update_mode = "--update" in sys.argv[1:]
    index = json.loads((ROOT / "index.json").read_text())
    if update_mode:
        update(index)
        index = json.loads((ROOT / "index.json").read_text())
    if index.get("version") != 1:
        fail("index.json: \"version\" must be 1")
    for entry in index.get("themes", []):
        check_theme(entry)
    for entry in index.get("icons", []):
        check_icons(entry)
    if errors:
        print(f"{len(errors)} problem(s):")
        for e in errors:
            print(f"  - {e}")
        return 1
    themes = len(index.get("themes", []))
    icons = len(index.get("icons", []))
    print(f"ok: {themes} theme(s), {icons} icon pack(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
