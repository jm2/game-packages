# tf2-steam

Team Fortress 2 (native Linux) with data via Steam

Run it with `tf2` or from the desktop menu.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam tf2-steam` and build offline from
the cache.

## Formats

Not built for:

- Fedora (RPM): the engine links libcurl-gnutls.so.4, which Fedora doesn't ship; install tf2-wine-steam instead

## Notes

Valve's native 64-bit Linux build, with Goldberg (gbe-fork) in place of Steam:
LAN games need no Steam client and no internet. gamelaunch starts tf_linux64
directly; Valve's tf.sh only runs inside Steam's runtime. Fedora users install
tf2-wine-steam instead. Linux and Windows players can play together.

LAN play: the launcher passes `-console +sv_lan 1`. One player starts a game
with Create Server; the others type `connect <host IP>` in the console. Games
started from the menu don't appear in the LAN server list. Ports: UDP and TCP
27015 (game) on the host; UDP 47584 (broadcast) and TCP 47584 (Goldberg's LAN
discovery) on every machine.

Your player name is this computer's host name (gamelaunch sets it). To choose
another, set account_name under [user::general] in
`~/.local/share/GSE Saves/settings/configs.user.ini`.
