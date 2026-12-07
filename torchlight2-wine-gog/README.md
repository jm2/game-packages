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
23102); torchlight2-gog, the native Linux build, is 1.25.9.7. They play LAN
games together all the same (verified offline in both directions).

`torchlight2` starts the game (Torchlight2.exe); `torchlight2 -m` starts GOG's
mod launcher (ModLauncher.exe) instead.

LAN play: games are found by UDP broadcast on port 4549 (from 4549 to 4549),
and on Linux game traffic uses UDP port 4560, so a firewall needs UDP 4549 and
4560 open. The game's own default is a random port (`UDPORT :0` in
`local_settings.txt`, in `Documents/My Games/Runic Games/Torchlight 2/` under
`~/.local/share/gamelaunch/torchlight2/userdata/`); `torchlight2` sets
`UDPORT :4560` there before each start unless you chose another port yourself.
The Windows package keeps the random port: its firewall rule allows the
program. Offline LAN play with the native build was verified on 2026-12-04,
either one hosting.
