# dungeondefenders-wine-steam

Dungeon Defenders using Wine with data via Steam

Run it with `dungeondefenders` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine dungeondefenders` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/dungeondefenders/`; the first start takes a while.

`dungeondefenders -h` lists the available modes:

- `-m`: 64-bit build (default)
- `-l`: 32-bit build

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam dungeondefenders-wine-steam` and build offline from
the cache.

## Notes

Steam ships Dungeon Defenders for Windows only; the Linux build was a Humble
Bundle download (dungeondefenders-hib). Goldberg (gbe-fork) stands in for
Steam. Goldberg unlocks every DLC, so the first start shows one "Unlocked"
message per hero and outfit; click through them once.
