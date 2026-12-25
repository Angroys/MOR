# mor-dock

Saves Dock layouts as presets and switches between them, from the menu bar or the command
line.

```sh
cargo build --release -p mor-dock
mor-dock                 # menu bar item
mor-dock save Work       # save the current Dock (--force replaces a preset)
mor-dock list            # * marks the preset the Dock shows now
mor-dock show Work       # print and check a preset
mor-dock switch Work     # apply it and restart the Dock
mor-dock delete Work
mor-dock backups
mor-dock restore         # undo the last switch, or name a backup
```

A preset holds the apps, folders, files, links and spacers of the Dock. Size, position and
other settings are not touched.

## How switching works

1. The preset is checked. Damaged presets are refused, and so are presets with missing apps
   unless you pass `--allow-missing`.
2. The current layout is saved to a backup. If that fails, nothing changes.
3. Both lists are written through the preferences system (cfprefsd) and read back. If they
   do not match, the previous layout is put back.
4. The Dock restarts, because it reads its lists only at launch. `--no-restart` skips this.

If the Dock already looks like the preset, nothing is written or restarted. The menu bar
item has no timers. Files are kept in `~/Library/Application Support/mor-dock`, readable
only by you. Backups are never deleted automatically.

To try it safely, use another preferences domain. The Dock is then never restarted:

```sh
mor-dock switch Work --domain /tmp/try/domain
```

## Status and credit

Tested against temporary preferences domains. Applying a preset to the real Dock and
restarting it has not been tested yet. Missing: shortcuts, automatic switching, preset
editing, icons, app bundle and open at login.

GPL-3.0-or-later. An original program, inspired by the idea of DockFlow. It contains no
DockFlow code, text or artwork and is not affiliated with it.
