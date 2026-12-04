# serioussam3-wine-steam

Serious Sam 3: BFE using Wine with data via Steam

Run it with `serioussam3` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine serioussam3` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/serioussam3/`; the first start takes a while.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam serioussam3-wine-steam` and build offline from
the cache.

## Notes

The Windows twin of serioussam3-steam, with Goldberg (gbe-fork) in place of
Steam. The Digital Edition bonus folder (soundtrack, artbook, movies; 3.2 GB)
is left out. A "Workshop update failed" message at start is harmless (no
Steam Workshop offline).
