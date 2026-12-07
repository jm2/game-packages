# distance-steam

Distance (native Linux) with data via Steam

Run it with `distance` or from the desktop menu.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam distance-steam` and build offline from
the cache.

## Notes

Goldberg (gbe-fork) stands in for Steam, which the game otherwise needs to start.
