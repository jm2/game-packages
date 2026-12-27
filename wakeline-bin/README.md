# wakeline-bin

Wakeline (<https://github.com/jm2/wakeline>) is an open-source arena racing
game on a grid of light: every rider leaves a wall of light behind it, turns
at right angles, speeds up by riding close to walls, and is out when it hits
one.

This package repackages upstream's release builds: the `.pkg.tar.zst`
(Arch x86_64; Arch Linux ARM uses the arm64 `.deb`), the `.rpm` (Fedora)
and the `.deb` (Debian/Ubuntu).

## Running

Run `wakeline`, or start "Wakeline" from the desktop menu. Use
`wakeline-server` to host a headless LAN game. Settings are saved in
`~/.config/wakeline/settings.txt`.
