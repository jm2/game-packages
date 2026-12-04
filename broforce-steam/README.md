# broforce-steam

Broforce (native Linux) with data via Steam

Run it with `broforce` or from the desktop menu.

`broforce -h` lists the available modes:

- `-m`: 64-bit build (default)
- `-l`: legacy 32-bit build

## Building

Game data comes from Steam via steamcmd, using an account that owns the
game. Either set `STEAM_USER` (steamcmd asks for the password and Steam Guard
code), or download once with `tools/fetch-steam broforce-steam` and build offline from
the cache.

## Notes

Online play works offline on a LAN through Goldberg (gbe-fork) in place of
Steam: host with Start → Host Online, join with Join Online (the game shows up
in the list). Players need gbe's LAN discovery open: UDP and TCP 47584.

The package patches 36 bytes of the game's Assembly-CSharp.dll (game build
3148) so joining works: Goldberg answers lobby joins faster than Steam, and the
unpatched game then loses the joined lobby and waits at JOINING forever. A
Steam update that changes the game stops the build until the fix is redone.
Only the default 64-bit build has Goldberg; the legacy 32-bit build (-l) still
needs Steam for online play.
