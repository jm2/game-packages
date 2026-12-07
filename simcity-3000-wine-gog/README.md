# simcity-3000-wine-gog

SimCity 3000 Unlimited using Wine with data via GOG

Run it with `simcity3000` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine simcity3000` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/simcity3000/`; the first start takes a while.

## Building

Place these files next to the build files or in
`${TMPDIR:-/var/tmp}/linux-packages-cache/simcity-3000-wine-gog/` before building:

- `setup_simcity_3000_unlimited_2.0.949(a)_ddrawfix_(77026).exe` - GOG (lgogdownloader: simcity_3000/en1installer0)

## Notes

Runs GOG's patched Windows `Apps/SC3U.exe` (2.0.949) with its DDrawCompat
`ddraw.dll`, from the same GOG installer as simcity-3000-gog (Loki's Linux
port). Cities are saved in `Cities/` next to the game, which gamelaunch keeps
in a per-user overlay (`~/.local/share/gamelaunch/simcity3000/game/`).
