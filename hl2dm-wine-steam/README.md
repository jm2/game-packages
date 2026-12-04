# hl2dm-wine-steam

Half-Life 2: Deathmatch using Wine with data via Steam

Run it with `hl2dm` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine hl2dm` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/hl2dm/`; the first start takes a while.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam hl2dm-wine-steam` and build offline from
the cache.

## Notes

The Windows build (64-bit), with Goldberg (gbe-fork) in place of Steam: LAN
games need no Steam client and no internet. On Fedora, which can't run the
native build (no libcurl-gnutls), this is the package to use; elsewhere
hl2dm-steam is the native Linux build. Windows and Linux players can play
together.

LAN play: the launcher passes `-console +sv_lan 1`. One player starts a game
with Create Server; the others type `connect <host IP>` in the console. Games
started from the menu don't appear in the LAN server list. Ports: UDP and TCP
27015 (game) on the host; UDP 47584 (broadcast) and TCP 47584 (Goldberg's LAN
discovery) on every machine.

Your player name is this computer's host name (gamelaunch sets it). To choose
another, set account_name under [user::general] in
`~/.local/share/gamelaunch/hl2dm/userdata/AppData/Roaming/GSE Saves/settings/configs.user.ini`.
