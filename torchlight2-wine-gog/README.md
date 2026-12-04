# torchlight2-wine-gog

Torchlight II using Wine with data via GOG

Run it with `torchlight2` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine torchlight2` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/torchlight2/`; the first start takes a while.

`torchlight2 -h` lists the available modes:

- `-g`: the game (default)
- `-m`: GOG's mod launcher

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/torchlight2-wine-gog/` before building:

- `setup_torchlight_2_1.25.9.5b_(23102).exe` - GOG (lgogdownloader: torchlight_ii/en1installer0)

## Notes

GOG's Windows build is Torchlight II 1.25.9.5 (installer 1.25.9.5b, build
23102); torchlight2-gog, the native Linux build, is 1.25.9.7. Native and
Wine/Windows players can only play LAN games together when the versions
match.

`torchlight2` starts the game (Torchlight2.exe); `torchlight2 -m` starts GOG's
mod launcher (ModLauncher.exe) instead.

LAN play: games are found by UDP broadcast on port 4549 (from 4549 to 4549).
Game traffic uses a random UDP port unless you set `UDPORT :<n>` in
`local_settings.txt` (in `Documents/My Games/Runic Games/Torchlight 2/` under
`~/.local/share/gamelaunch/torchlight2/userdata/`, or your Documents folder on
Windows), so a firewall needs UDP 4549 plus that port open. Offline LAN play
was verified between two native Linux instances on 2026-12-04, not yet with
this build.
