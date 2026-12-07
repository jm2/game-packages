# csgo-wine-steam

Counter-Strike: Global Offensive (2023) using Wine with data via Steam

Run it with `csgo` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine csgo` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/csgo/`; the first start takes a while.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam csgo-wine-steam` and build offline from
the cache.

## Notes

The final 2023 release of CS:GO (1.38.8.1), from Steam app 4465480, with
Goldberg (gbe-fork) in place of Steam: LAN games need no Steam client and no
internet. Goldberg reports CS:GO's own app ID, 730. The Windows build is
32-bit only; `-insecure` lets it start without a Steam client. On Fedora and
Debian, which can't run the native build, this is the package to use;
elsewhere csgo-steam is the native Linux build. Windows and Linux players can
play together.

Without Valve's game coordinator the main menu keeps showing "Connecting to
the CS:GO network"; ignore it. There is no inventory and no progression.

LAN play: the launcher passes `-insecure -console +sv_lan 1`. One player
starts a map from the console (`game_type 0; game_mode 1; map de_dust2`); the
others type `connect <host IP>` in the console. Games started this way don't
appear in the LAN server list. Ports: UDP and TCP 27015 (game) on the host;
UDP 47584 (broadcast) and TCP 47584 (Goldberg's LAN discovery) on every
machine.

Your player name is this computer's host name (gamelaunch sets it). To choose
another, set account_name under [user::general] in
`~/.local/share/gamelaunch/csgo/userdata/AppData/Roaming/GSE Saves/settings/configs.user.ini`.
