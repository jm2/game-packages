# warcraft3-wine

Warcraft III Classic (1.29.2) using Wine

Run it with `warcraft3` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine warcraft3` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/warcraft3/`; the first start takes a while.

`warcraft3 -h` lists the available modes:

- `-x`: The Frozen Throne (default)
- `-o`: Reign of Chaos
- `-e`: World Editor

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/warcraft3-wine/` before building:

- `wc3-legacy-1.29.2.9232.zip` - Warcraft III 1.29.2.9232 legacy download, a zip of its 'Warcraft III (Legacy)' folder

## Notes

Build from the Warcraft III 1.29.2 (build 9232) legacy download: the zip
`wc3-legacy-1.29.2.9232.zip`, whose top folder is `Warcraft III (Legacy)`.

`warcraft3` starts The Frozen Throne, `warcraft3 -o` Reign of Chaos and
`warcraft3 -e` the World Editor. Warcraft III remembers that it was started
with `-classic` (Reign of Chaos) and opens Reign of Chaos from then on, even
without it. `warcraft3 -o` therefore runs a small batch file that resets this
when the game exits.

The package leaves out the Battle.net launcher and agent (`Warcraft III
Launcher.exe`, `.battle.net`, `Data`, `Launcher.db`, `.product.db`,
`.build.info`, `.patch.result`) and `War3LegacyInstaller.exe`.
`Warcraft III.exe` starts without them.

1.29 doesn't write to its install folder. Replays, your own and downloaded
maps and logs go to `Documents/Warcraft III`, and profiles,
campaign progress and saved games to `Saved Games/Warcraft III`. Both are under
`~/.local/share/gamelaunch/warcraft3/userdata/`. The 1.27 package kept these
in the per-user copy of the game folder, `~/.local/share/gamelaunch/warcraft3/game/`.
Nothing is moved from there: copy any maps and replays you want to keep
yourself.

Known issue: in testing under umu (Proton 10), the first Frozen Throne
campaign map (Night Elf chapter one) stopped with ERROR #131. Reign of Chaos
campaigns, custom games and LAN games worked.
