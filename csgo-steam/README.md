# csgo-steam

Counter-Strike: Global Offensive (2023, native Linux) with data via Steam

Run it with `csgo` or from the desktop menu.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam csgo-steam` and build offline from
the cache.

## Formats

Not built for:

- Fedora (RPM): the engine links libcurl-gnutls.so.4 and libpng12.so.0, which Fedora doesn't ship; install csgo-wine-steam instead
- Debian (.deb): the engine links libpng12.so.0, which Debian doesn't ship; install csgo-wine-steam instead

## Notes

The final 2023 release of CS:GO (1.38.8.1), from Steam app 4465480: Valve's
native 64-bit Linux build, with Goldberg (gbe-fork) in place of Steam. LAN
games need no Steam client and no internet. Goldberg reports CS:GO's own app
ID, 730. gamelaunch starts csgo_linux64 directly; Valve's csgo.sh only runs
inside Steam's runtime. The game needs the 64-bit libpng12 (the libpng12
package). Fedora and Debian users install csgo-wine-steam instead. Linux and
Windows players can play together.

Without Valve's game coordinator the main menu keeps showing "Connecting to
the CS:GO network"; ignore it. There is no inventory and no progression.

LAN play: the launcher passes `-console +sv_lan 1`. One player starts a map
from the console (`game_type 0; game_mode 1; map de_dust2`); the others type
`connect <host IP>` in the console. Games started this way don't appear in
the LAN server list. Ports: UDP and TCP 27015 (game) on the host; UDP 47584
(broadcast) and TCP 47584 (Goldberg's LAN discovery) on every machine.

Your player name is this computer's host name (gamelaunch sets it). To choose
another, set account_name under [user::general] in
`~/.local/share/GSE Saves/settings/configs.user.ini`.
