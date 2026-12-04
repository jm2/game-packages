# broforce-wine-steam

Broforce using Wine with data via Steam

Run it with `broforce` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine broforce` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/broforce/`; the first start takes a while.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam broforce-wine-steam` and build offline from
the cache.

## Notes

The Windows twin of broforce-steam, with Goldberg (gbe-fork) in place of Steam
and the same LAN join fix (36 bytes of Assembly-CSharp.dll, game build 3148):
online play works offline on a LAN. Open UDP and TCP 47584 for gbe's LAN
discovery.
