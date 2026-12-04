# minimetro-wine-steam

Mini Metro, the minimalist subway layout game by Dinosaur Polo Club, from the
Windows depot of the Steam release. The Steam build is DRM-free: it runs
without the Steam client, so no Steam emulator is involved.

Run it with `minimetro` or from the desktop menu.

This is a Windows game run by `gamelaunch` through umu-launcher (Proton) when
it is installed, otherwise system wine with your distribution's DXVK. Use
`GAMELAUNCH_RUNNER=wine minimetro` to force system wine. Prefixes and saves
live in `~/.local/share/gamelaunch/minimetro/`; the first start takes a while.

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam minimetro-wine-steam` and build offline from
the cache.

## Notes

The Windows twin of minimetro-steam; it runs without Steam. Steam Workshop
content needs the client.
