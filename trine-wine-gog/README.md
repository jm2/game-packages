# trine-wine-gog

Trine Enchanted Edition using Wine with data via GOG

Run it with `trine` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine trine` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/trine/`; the first start takes a while.

`trine -h` lists the available modes:

- `-g`: 32-bit game (default)
- `-c`: 32-bit settings launcher, then the game

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/trine-wine-gog/` before building:

- `setup_trine_enhanced_edition_2.12(a)_(50506).exe` - GOG (lgogdownloader: trine_enchanted_edition/en1installer0)
- `setup_trine_enhanced_edition_2.12(a)_(50506)-1.bin` - GOG (lgogdownloader: trine_enchanted_edition/en1installer1)

## Notes

GOG's Windows build also contains the original 2009 Trine (`trine.exe` and its
data in /opt/trine; Frozenbyte's launcher, `trine -c`, has a "Game type"
setting). It is untested here: GOG's installer sets it up with NVIDIA's PhysX
9.12 system software and the Windows Media Format runtime, which this package
does not install.

LAN co-op: the Enchanted Edition hosts through Frozenbyte's master server by
default, which fails without the internet ("Hosting online game failed"). The
package switches it to LAN only (a loose data/misc/default_module_properties.txt,
the game's own plus `setOption(networkModule, "UseLANOnly", true)`; the game
ignores the command-line switch), so internet play is off. Host from the
multiplayer menu; the others find the game in their list. Ports: TCP 27300 and
UDP 27301 on the host, UDP 27299 (multicast discovery to 225.0.0.37, answered
from port 27299) on every PC. Verified between two PCs running this build.
