# serioussam2-wine-steam

Serious Sam 2 using Wine with data via Steam

Run it with `serioussam2` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine serioussam2` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/serioussam2/`; the first start takes a while.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam serioussam2-wine-steam` and build offline from
the cache.

## Notes

The current Windows release (2.224, Croteam's 2026 patch), unlike
serioussam2-steam, which runs flibit's 2.070 Linux port on the same data: the
two are different game versions. Goldberg (gbe-fork) stands in for Steam, which
the game otherwise needs to start.
