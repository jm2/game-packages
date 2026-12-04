# torchlight2-gog

Torchlight II (native Linux) with data via GOG

Run it with `torchlight2` or from the desktop menu.

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/torchlight2-gog/` before building:

- `gog_torchlight_2_2.0.0.2.sh` - GOG (lgogdownloader: torchlight_ii/en3installer2)

## Notes

LAN play: games are found by UDP broadcast on port 4549 (from 4549 to 4549).
Game traffic uses a random UDP port unless you set `UDPORT :<n>` in
`local_settings.txt` (under `~/.local/share/Runic Games/Torchlight 2/`), so a
firewall needs UDP 4549 plus that port open. Offline LAN play between two
Linux-native instances was verified on 2026-12-04.

This is Torchlight II 1.25.9.7; GOG's Windows build (torchlight2-wine-gog and
the Windows package) is 1.25.9.5. They play LAN games together all the same:
verified offline in both directions (either one hosting) on 2026-12-04.
