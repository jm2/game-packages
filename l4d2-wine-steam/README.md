# l4d2-wine-steam

Left 4 Dead 2 using Wine with data via Steam

Run it with `l4d2` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine l4d2` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/l4d2/`; the first start takes a while.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam l4d2-wine-steam` and build offline from
the cache.

## Notes

The Windows build (32-bit, the only one), with Goldberg (gbe-fork) in place of
Steam: LAN games need no Steam client and no internet. There is no native
Linux package: Valve's Linux build is 32-bit and needs old libraries. Players
on Windows and Linux can play together.

LAN play: the launcher passes `-console +sv_lan 1
+sv_allow_lobby_connect_only 0`. One player starts a campaign from the
console (e.g. `map c1m1_hotel`); the others type `connect <host IP>` in the
console. Games started this way don't appear in the LAN server list. Ports:
UDP and TCP 27015 (game) on the host; UDP 47584 (broadcast) and TCP 47584
(Goldberg's LAN discovery) on every machine.

Your player name is this computer's host name (gamelaunch sets it). To choose
another, set account_name under [user::general] in
`~/.local/share/gamelaunch/l4d2/userdata/AppData/Roaming/GSE Saves/settings/configs.user.ini`.
