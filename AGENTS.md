# Instructions for coding agents

Read [`PLUGINS.md`](PLUGINS.md) before writing or changing a plugin; packs are described in [`README.md`](README.md).

- Copy an existing plugin or pack and change it. Keep scripts short, readable and unminified.
- Ask for no right the plugin does not use.
- Never work around the sandbox or the checks. If a plugin needs something `ayaz.*` does not offer, say so.
- Do not change `scripts/`, `.github/` or another author's folder in a plugin pull request.
- After a change: `python3 scripts/check.py --update`, `python3 scripts/check.py`,
  `python3 scripts/test_check.py`. Update the hashes in `plugin.json` first.
- The word list in `check.py` is a filter for honest mistakes, not the security boundary: the editor's sandbox
  and the owner's review are. Passing it does not make a plugin safe.
