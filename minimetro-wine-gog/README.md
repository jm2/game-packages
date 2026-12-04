# minimetro-wine-gog

Mini Metro using Wine with data via GOG

Run it with `minimetro` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine minimetro` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/minimetro/`; the first start takes a while.

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/minimetro-wine-gog/` before building:

- `setup_mini_metro_202609291137_(release-57)_(94413).exe` - GOG (lgogdownloader: mini_metro/en1installer0)

## Notes

GOG's Windows installer for release-57 (build 202609291137, game version
2.57.1), a 32-bit build (the only executable it ships).

Settings and saves stay in the Wine prefix (its registry and
`AppData/LocalLow/Dinosaur Polo Club/Mini Metro/`, under
`~/.local/share/gamelaunch/minimetro/prefix-*/drive_c/users/`): gamelaunch's
shared `userdata/` doesn't include LocalLow, so the umu and system-wine
prefixes keep separate progress.
