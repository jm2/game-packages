# broforce-wine-gog

Broforce using Wine with data via GOG

Run it with `broforce` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine broforce` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/broforce/`; the first start takes a while.

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/broforce-wine-gog/` before building:

- `setup_broforce_forever_hf_-_win_(71320).exe` - GOG (lgogdownloader: broforce/en1installer0)

## Notes

GOG's Windows build is 64-bit only (Broforce.exe; GOG's separate 32-bit
installer isn't used). Like broforce-gog it writes `Saves/`, `Levels/` and
`DebugConfig.txt` next to the game, which gamelaunch keeps in a per-user
overlay (`~/.local/share/gamelaunch/broforce/game/`).

JOIN ONLINE opens a non-Steam server browser; without internet it stays at
"REFRESHING". LAN play without internet is untested. GOG's bundled
`steam_api64.dll` was not loaded when tested under UMU-Proton 10.0-4.
