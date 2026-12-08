# gamelaunch game config (`/usr/share/gamelaunch/games/<id>.conf`)

A bash fragment of plain assignments, sourced by `gamelaunch`. A copy in
`/etc/gamelaunch/games/<id>.conf` takes precedence (local overrides).

| Key | Default | Meaning |
|---|---|---|
| `GAME_NAME` | id | Human-readable name for messages. |
| `GAME_TYPE` | `wine` | `wine` or `native`. |
| `GAME_DIR` | – | Install directory, e.g. `/opt/dirt2`. Required. `@prefix`: the program lives inside the Wine prefix (a self-updating client such as Battle.net), and `GAME_EXE` and `GAME_WORKDIR` are relative to the prefix's `drive_c`. |
| `GAME_EXE` | – | Program relative to `GAME_DIR`. |
| `GAME_WORKDIR` | dir of exe | Working directory relative to `GAME_DIR`. |
| `GAME_ARGS=( )` | – | Arguments always passed. |
| `VARIANTS=( "flag\|exe\|args\|description" )` | – | Alternate executables chosen with `-flag` (replaces the old getopts blocks). An empty exe keeps `GAME_EXE`. |
| `DEFAULT_VARIANT` | – | Flag used when none is given. |
| `WRITABLE` | `0` | `1`: run from a per-user overlay (real dirs + symlinks into `GAME_DIR`) so the game can create files next to its binaries. |
| `WRITABLE_COPY=( globs )` | – | Files the game rewrites in place; copied (not linked) into the overlay on first use. |
| `NATIVE_ENV=( "K=V" )` | – | Exported for native games. |
| `EXE_DIR` | `GAME_DIR` | Where a native game's program is, if not among the game files. `GAME_WORKDIR` then defaults to `GAME_DIR` itself. A macOS app bundle keeps programs in `Contents/MacOS`. |
| `OVERLAY_DIR` | `game/` | With `WRITABLE=1`: where the overlay goes, for an engine that looks for its files in a fixed place. |
| `MAC_SIKARUGIR=( "K=1" )` | – | macOS: the Sikarugir wrapper options of a Windows game. `D3DMETAL=1` runs Direct3D 11 and 12 through Apple's D3DMetal instead of DXMT, `DXVK=1` Direct3D 9 to 11 through DXVK, `MOLTENVK=1` Vulkan through MoltenVK instead of KosmicKrisp. Also `D9VK` and `CNC_DDRAW` (on), `WINEMSYNC` (on), `FASTMATH` and `METAL_HUD` (off). |
| `DXVK` | `1` | Wine backend: link DXVK into the prefix and load d3d8/9/10core/11/dxgi native first. Each architecture uses the first of `$DXVK_DIR`, dxvk-bin (`/usr/share/dxvk`) and Debian's `dxvk-wine64`/`dxvk-wine32`. Fedora's `wine-dxvk` can't be linked (builtin DLLs, 64-bit only); it counts where its alternatives select it. Without DXVK for the game's architecture, Direct3D runs on WineD3D and gamelaunch warns, naming the package to install. Ignored under umu (Proton ships DXVK). `0` for games that don't use Direct3D 8-11 (Vulkan or OpenGL). |
| `UMU_ID` | `umu-default` | umu GAMEID (`umu-<steam appid>` picks up protonfixes). |
| `WINE_ARCH` | `win64` | WINEARCH for new wine-backend prefixes. |
| `WINE_DLL_OVERRIDES` | – | Extra `WINEDLLOVERRIDES` entries. |
| `WINE_ENV=( "K=V" )` | – | Exported for Wine games (e.g. `WINE_LARGE_ADDRESS_AWARE=1`). |
| `PREREQS=( "name\|exe args" )` | – | Run once per prefix from the game root (bundled redistributables, offline). `name\|winetricks:verb...` runs winetricks (umu's bundled copy under umu, system winetricks under wine). |
| `XLLN` | `0` | Game uses XLiveLessNess (`xlive.dll` from xlln-bin); forces `xlive=n`. Combine with `WRITABLE=1` and `WRITABLE_COPY=("XLiveLessNess/*.ini")`. |
| `WINE_PRELOAD=( paths )` | – | Linux libraries added to `LD_PRELOAD` for the Wine/Proton processes (keep them under `/opt` so umu's container sees them). Missing files are skipped. `GAMELAUNCH_NO_PRELOAD=1` turns this off for one run. |
| `WINE_PRELOAD_VARIANTS=( flags )` | all | Only preload for these variants (e.g. not for a dedicated-server variant). |
| `GBE_STEAMCLIENT` | `0` | `1`: a native game that links the Steam API statically, so the packaged `libsteam_api.so` is never loaded. For the run, gamelaunch puts gbe-fork's `steamclient.so` in `~/.steam/sdk32` and `~/.steam/sdk64` and its own PID in `~/.steam/steam.pid`, and puts the user's files back when the game exits (or on the next start after a crash). If Steam is running, it is left alone and the game uses it. |
| `NEEDS_X86_32` | `0` | `1`: a 32-bit x86 native program; on non-x86 hosts it needs FEX (box64 can't run it). |
| `WINE_USER` | – | `hostname`: run as a Windows user named after the machine's short host name (generic names such as `localhost` get `player-<random hex>`), for games that derive a LAN identity from the username. Needs the wine backend, which is then preferred; Proton always reports `steamuser`. `GAMELAUNCH_USER=<name>` overrides the name for one run, for any Wine game. |
| `BOOTSTRAP_URL` | – | With `GAME_DIR=@prefix`: if `GAME_EXE` is missing from the prefix, download this installer (with curl or wget) and run it once. The client then updates itself. Each backend has its own prefix, so switching backend installs the client again. |
| `BOOTSTRAP_FILE` | last URL component | File name to save the installer as. |
| `BOOTSTRAP_ARGS=( )` | – | Arguments for the installer. |
| `LEGACY_DIRS=( paths )` | – | Old prefix locations (e.g. `~/.dirt2/wine`) adopted once by the wine backend. |
| `SETTINGS_DEFAULTS=( "file\|pattern\|line\|encoding" )` | – | Settings written into the game's own per-user settings file before each start (e.g. a fixed LAN port a firewall can allow). `file`: `@data/<path>` (XDG data dir), `@userdata/<path>` (a Wine game's shared Documents/AppData/Saved Games) or `~/<path>`. A line matching the extended regex `pattern` means the setting is already as wanted (this value or one the user chose) and nothing changes. Otherwise `line` (`KEY = value` or `KEY : value`, which must match `pattern`) replaces the first line with the same KEY, such as the game's default, drops any others, or is appended. `encoding`: `utf-16le` or empty (UTF-8), used when gamelaunch creates the file; an existing file keeps its encoding (a UTF-16LE byte-order mark is recognised), BOM and line endings. To opt out, set `SETTINGS_DEFAULTS=()` in a copy of the config under `/etc/gamelaunch/games/`. |

Per-user state: `${XDG_DATA_HOME:-~/.local/share}/gamelaunch/<id>/` with
`prefix-umu/`, `prefix-wine/`, `userdata/` (Documents, AppData, Saved Games
shared by both prefixes) and `game/` (the overlay).

On macOS, gamelaunch is part of each game's app bundle, which also holds the
config and the game files (`Contents/Resources/game`, in place of `GAME_DIR`)
and, for a Windows game, Wine (the `sikarugir` backend). Per-user state is in
`~/Library/Application Support/gamelaunch/<id>/`, with one prefix per Wine
version and `userdata/` shared by them all. A config in
`/Library/Application Support/gamelaunch/games/` takes precedence over the
bundle's. `docs/MACOS.md` has the rest.

On non-x86 hosts (aarch64) x86 code runs through FEX or box64 via
binfmt_misc; on systems with non-4K pages (Apple Silicon) gamelaunch wraps
the game in `muvm --`. `GAMELAUNCH_WRAPPER` overrides the wrapper.

Goldberg player name: for a game with a `steam_settings` folder (gbe-fork),
gamelaunch sets `account_name` in gbe's global user settings to the machine's
short host name in lower case. Wine games keep that file in
`userdata/AppData/Roaming/GSE Saves/settings/configs.user.ini`, native games in
`${XDG_DATA_HOME:-~/.local/share}/GSE Saves/settings/configs.user.ini`. The
name is rewritten on each start while it is unset, gbe's default `gse orca`,
or the name gamelaunch last wrote (recorded in `account_name.gamelaunch` next
to the file), so it follows a renamed host. A name you set yourself is kept.
Generic host names such as `localhost` are not used. `GAMELAUNCH_NO_GBE_NAME=1`
turns this off.
