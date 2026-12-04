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
