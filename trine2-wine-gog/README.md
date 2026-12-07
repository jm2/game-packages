# trine2-wine-gog

Trine 2: Complete Story using Wine with data via GOG

Run it with `trine2` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine trine2` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/trine2/`; the first start takes a while.

`trine2 -h` lists the available modes:

- `-g`: 64-bit game (default)
- `-c`: 32-bit settings launcher, then the game

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/trine2-wine-gog/` before building:

- `setup_trine_2_-_complete_story_2.01_build_447_(15973).exe` - GOG (lgogdownloader: trine_2_complete_story/en1installer0)
- `setup_trine_2_-_complete_story_2.01_build_447_(15973)-1.bin` - GOG (lgogdownloader: trine_2_complete_story/en1installer1)

## Notes

LAN co-op: the game hosts through Frozenbyte's master server by default, which
fails without the internet ("Hosting online game failed"). The launcher starts
it with `-NetworkModule:UseLANOnly=true`, so internet play is off; Frozenbyte's
settings launcher (`trine2 -c`) starts the game without it. Host from the
multiplayer menu; the others find the game in their list (they probe TCP 27300
on every address of their /24 rather than broadcast). Ports on the host: TCP
27300 and UDP 27301. Verified between two PCs running this build.
