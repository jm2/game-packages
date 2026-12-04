# trine3-wine-gog

Trine 3: The Artifacts of Power using Wine with data via GOG

Run it with `trine3` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine trine3` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/trine3/`; the first start takes a while.

`trine3 -h` lists the available modes:

- `-g`: 64-bit game (default)
- `-c`: 32-bit settings launcher, then the game

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/trine3-wine-gog/` before building:

- `setup_trine_3_-_artifacts_of_power_1.11(build_3102)_(16714).exe` - GOG (lgogdownloader: trine_3_the_artifacts_of_power/en1installer0)
- `setup_trine_3_-_artifacts_of_power_1.11(build_3102)_(16714)-1.bin` - GOG (lgogdownloader: trine_3_the_artifacts_of_power/en1installer1)

## Notes

LAN co-op: the game hosts through Frozenbyte's master server by default, which
fails without the internet ("Hosting online game failed"). The package
switches it to LAN only (a loose data/misc/default_module_properties.txt, the
game's own plus `setOption(networkModule, "UseLANOnly", true)`; the game
ignores the command-line switch), so internet play is off. Host with "Host an
Online Game"; the others find it under "Join an Online Game". Ports: TCP 27300
and UDP 27301 on the host, UDP 27299 (multicast discovery to 225.0.0.37,
answered from port 27299) on every PC. Verified between two PCs running this
build, up to both loading the first level.
