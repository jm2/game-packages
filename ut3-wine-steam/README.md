# ut3-wine-steam

Unreal Tournament 3 Black using Wine with data via Steam

Run it with `ut3` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine ut3` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/ut3/`; the first start takes a while.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam ut3-wine-steam` and build offline from
the cache.

## Notes

Without the Steam client, the first start asks for the game's CD key: enter
your own key for Unreal Tournament 3 Black.
