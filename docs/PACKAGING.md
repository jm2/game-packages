# Packaging conventions

Every package directory builds three ways: `PKGBUILD` (Arch), `<name>.spec`
(Fedora/RPM, built locally with rpmbuild) and `debian/` (Debian/Ubuntu, built
locally with dpkg-buildpackage). Nothing here can go to Copr/OBS/PPA: most
packages contain proprietary game data or prebuilt third-party binaries.

Exception: software that has its own Fedora COPR (the jm2 projects balun,
tributary, switchworks, crossdock, carryout and transom, in `jmsqrd/<name>`) gets no
spec here, so the COPR package is the only one on Fedora; their package README
points to it.

## Two kinds of package

1. **Generated** (`package.toml` present): game and game-data packages. Edit
   `package.toml` (and any `extra_files` it lists), then run
   `tools/gen.py <dir>`. It writes `build.sh`, `PKGBUILD`, the spec,
   `debian/*`, `README.md`, and for games `<id>.conf` and `<id>.desktop`. Never
   hand-edit generated files; `tools/gen.py --check` fails in CI if they drift.
   The shared logic is in `tools/pkgtool.sh` (copied into each `build.sh`).
   The schema is documented in `tools/gen.py`; copy an existing package of
   the same family as a starting point.
2. **Hand-maintained** (no `package.toml`): engines, source ports, the shared
   runtime packages and non-game software. When the install logic is more
   than a few lines, put it in a shared `install.sh` in the package directory
   that all three formats call (see `gbe-fork-bin/`, `xlln-bin/`) so the formats
   can't drift.

## Common rules

- Maintainer: `John-Michael Mulesa <jmulesa at gmail dot com>` (PKGBUILD
  comment), `John-Michael Mulesa <jmulesa@gmail.com>` (spec/debian).
- Licenses: SPDX identifiers (`GPL-2.0-or-later`, `LicenseRef-Proprietary`
  for game data, ...). No bare `GPL` or `custom`.
- Quote `"${pkgdir}"`/`"${srcdir}"`; prefer `install -Dm644 file -t dir/`.
- Checksums: real `sha256sums` for every file that has fixed content; `SKIP`
  only for VCS sources. Local files are checksummed too.
- Icons go to `/usr/share/icons/hicolor/<size>/apps/`, not `pixmaps`.
- Desktop files: `Type=Application`, `Exec=<command>` (no absolute path),
  `Categories=Game;...` (no `Application` category). They must pass
  `desktop-file-validate`.
- No world-writable install dirs (`chmod o+w`/`777`/`666`). Games that write
  next to their binaries use gamelaunch's per-user overlay (`WRITABLE=1`).
- No `.install` echo banners: user-facing notes go in the package README
  (`/usr/share/doc/<pkg>/README.md`), which RPM and Debian also ship.
- Drop `i686` from `arch` (Arch has no i686 port); 32-bit runtime libraries are
  `lib32-*` (Arch), `foo(x86-32)` (Fedora) and `foo:i386` (Debian).
- Prebuilt binaries: `options=('!strip' '!debug')`, `%global debug_package %{nil}`
  plus `__provides_exclude_from`/`__requires_exclude_from` for private library
  dirs, and empty `override_dh_strip override_dh_dwz override_dh_shlibdeps` in
  `debian/rules`.
- Large payloads: `%global _binary_payload w3.zstdio` and
  `dh_builddeb -- -Zzstd -z1`. A .deb can't exceed about 9.3 GiB (ar header
  limit), so generated packages with more data than that set `[deb] parts = N`
  to split it into `<name>-dataN` packages.
- Debian source format is `3.0 (native)`; upstream files are listed in
  `debian/sources` and fetched by `debian/fetch-sources` (master copy:
  `tools/debian-fetch-sources`), which `debian/rules` calls before building.
- `gbe-fork-bin`: Goldberg is never vendored. Generated packages declare
  `[gbe] libs = [...]`; the original library's interfaces are recorded at build
  time and the library is replaced by a symlink into `/opt/gbe-fork` (Windows
  builds; umu's pressure-vessel container hides `/usr`) or `/usr/lib/gbe-fork`
  (Linux builds). A native game that links the Steam API statically (no
  `libsteam_api.so` to replace, e.g. DiRT 4) sets `[launcher] gbe_steamclient
  = true` instead: gamelaunch (≥ 1.4.0) puts gbe's `steamclient.so` in
  `~/.steam/sdk{32,64}` for the run and restores the user's files afterwards.
- `xlln-bin`: GFWL games set `[xlln] enabled = true`; gamelaunch links
  XLiveLessNess into the per-user game directory.
- `dxvk-bin`: upstream's DXVK release in `/usr/share/dxvk/{x64,x32}`, which
  gamelaunch (≥ 1.6.0) links into the prefixes of the system wine backend
  (Proton ships its own DXVK). gamelaunch depends on it on Arch (no repo
  package), requires `(dxvk-bin if wine-core(x86-64))` on Fedora (Fedora's
  `wine-dxvk` is 64-bit only and can only be switched on for every prefix,
  with alternatives) and recommends `dxvk-bin | dxvk` on Debian (`dxvk-wine32`
  needs the i386 architecture; neither pulls in wine). Games set
  `[launcher] dxvk = false` only when they don't use Direct3D 8-11.
- `wine-ipv6only`: `[launcher] preload = ["/opt/wine-ipv6only/lib64/ipv6only.so"]`
  (with `preload_variants` to leave out e.g. a dedicated server) forces
  IPV6_V6ONLY for games that bind `[::]` and `0.0.0.0` on the same port, which
  Linux otherwise refuses (Wreckfest hosting). x86_64 only; packages depend on
  it on x86 and gamelaunch skips it where it is missing.
- Per-user settings a game needs, such as a fixed LAN port a firewall can
  allow: `[launcher] settings_defaults = [{ file, match, line, encoding }]`
  (gamelaunch ≥ 1.5.0, `SETTINGS_DEFAULTS` in gamelaunch.conf(5)). Before each
  start gamelaunch leaves the file alone if a line matches `match` (our value
  or one the user chose), otherwise `line` replaces the line with the same key
  (e.g. the game's default) or is appended. `file` starts with `@data/` (XDG
  data dir), `~/` or, for Wine games, `@userdata/` (shared Documents/AppData);
  `encoding = "utf-16le"` for games that keep UTF-16 settings (Torchlight II).
- Game data available from more than one source (`<app>-data-steam`,
  `-gog`, `-archiveorg`, ...): every source package declares the same
  relations. `provides` lists the virtual `<app>-data` name (plus any other
  virtuals, all sources alike, e.g. `quake3-ta-data`); `conflicts` lists
  those same virtual names, not the sibling packages, so a new source needs
  no changes to the others (pacman, dnf and apt ignore a package's conflict
  with its own provides); retired package names go in `conflicts` (and
  `replaces` on the one natural successor only: two packages replacing the
  same name make pacman offer both). Engines depend on (or, if they can find
  a store install themselves, suggest) `<app>-data`, never a source package. The
  Windows manifests expand the virtual conflicts into sibling names
  (see docs/GOOGET.md).

## DLC of Steam packages

Windows (wine-*) games include every DLC the Steam account owns.
`steamcmd app_update` already installs owned DLC, except optional DLC (the
"install this DLC" checkbox in the Steam client, e.g. AoE2 DE's Enhanced
Graphics Pack). `tools/fetch-steam` therefore reads the app's depot list and
the account's licenses after the download, and fetches every owned DLC depot
that is still missing (English or language-neutral, for the download's
platform) in a second steamcmd run. `[source.steam] dlc = false` leaves DLC
beyond app_update's out, and `dlc = true` turns this on for other families.
`depots` lists depots that must be present: the fetch fails without them.
This needs `tools/fetch-steam`: a build that runs steamcmd itself
(`pt_steam_fetch`, with no cached download) only gets app_update's DLC and
`depots`.

## Versions of Steam packages

Steam packages have no hand-written version. At build time pkgtool reads
the Steam build ID from steamcmd's `appmanifest` and the game's own version
from the download:

- Unity games: the bundle version in `*_Data/globalgamemanagers` (their exe
  carries the Unity engine version, so it is never used);
- other Windows games: the FileVersion of the main exe (`[launcher] exe`).

The version is `<game version>.b<build ID>` (`2.57.1.b25333770`), or
`0.b<build ID>` when the game carries no version. The build ID makes every
Steam update an upgrade even when the game's own version doesn't change.
Arch sets it in `pkgver()`, Debian through `dh_gencontrol -v`, and the RPM
spec computes it before the build from the cached download, so RPM builds of
Steam packages need `tools/fetch-steam` first. GOG/Humble/data-url packages
keep the version in `package.toml`, which their pinned installer checksums
make exact.

## aarch64

- aarch64 means Fedora RPMs (and Windows arm64 goo packages). There are no
  Arch Linux ARM packages: the Arch repo is x86_64 only. A PKGBUILD may still
  list `aarch64` for anyone running makepkg there, but nothing builds it.
- Native arm64 upstream binaries or source builds: list `aarch64` in the spec
  (`ExclusiveArch`) and in `debian/control`.
- Generated game packages contain x86 code. On Fedora aarch64 it runs through
  FEX (`fex-emu`, with `fex-emu-rootfs-fedora`, `fex-emu-thunks` and `muvm`
  recommended); on Debian arm64 through `fex-emu | box64`. gamelaunch checks
  that binfmt emulation is registered and wraps games in `muvm` on 16K-page
  systems. Wine games require umu-launcher there (the distros' arm64 Wine
  can't run x86 Windows programs). x86 library dependencies of native games
  apply to x86_64 only.
- Emulated game packages hold the same files on both architectures, so they
  are built once: `BuildArch: noarch` on Fedora, `Architecture: all` on Debian
  (the data parts already were). Their per-architecture dependencies become
  conditions:
  - Fedora: `(dep if glibc(x86-64))` for the x86 runtime and libraries,
    `(dep if glibc(aarch-64))` for FEX, umu-launcher and the Recommends. The
    spec sets `_binaries_in_noarch_packages_terminate_build 0`, since native
    games ship x86 ELF files.
  - Debian: an "all" package can't have per-architecture dependencies, so each
    gets an alternative that is only installed on the other architecture:
    `dep | libc6:arm64` for x86 dependencies, `libc6:amd64 | dep` for the
    emulator.
  Adding aarch64 to a repo then needs no rebuild of the game packages.
- Per package: `aarch64 = false` opts out (Feral ports, which need AUR-only x86
  libraries); those stay x86_64 packages. `native32 = true` marks 32-bit x86
  native games, which FEX can run but box64 can't, so on Debian they stay
  amd64 packages; on Fedora they're noarch like the rest.
- Arch PKGBUILDs of emulated packages stay x86_64: Arch has no aarch64 port and
  Arch Linux ARM packages neither FEX nor box64.
- No emulation for engines that have (or should get) source ports: build them
  natively instead (quake2rtx is source-only; daikatana-bin was dropped).

## Testing

`tools/container-build <dir> [arch|fedora|debian|all] [extra deps]` builds
in clean podman containers and runs namcap / rpmlint / lintian. Game packages
need their data: point `PT_CACHE` at a cache directory (real data from
`tools/fetch-steam`, or a fake tree for build-logic tests), set
`LOCAL="dxvk-bin gamelaunch xlln-bin gbe-fork-bin wine-ipv6only"` to preinstall locally built
dependencies (in that order: they are installed one at a time, and the Arch
gamelaunch depends on dxvk-bin), and `NODEPS=1` on Arch where makedepends are
AUR-only (steamcmd).

## Building the repos

`tools/build-all` builds every package for Arch and Fedora, one at a time,
and hands them to `tools/promote`, which moves them into crossdock's incoming
directories and removes the old versions. It can be rerun after a failure.
A package rebuilds in a format when the files that format reads change: the
spec doesn't rebuild the Arch package, the PKGBUILD doesn't rebuild the Fedora
one, neither (nor `debian/`) rebuilds the goo package, and `windows/` only
rebuilds the goo package.

Packages in `CROSSDOCK_ONLY` (in `tools/build-all`) are never built, even when
named: their upstream release downloads are gone, so a rebuild would fail or
roll crossdock back, and crossdock keeps the build it has. `kisakcod-bin` is
one: jm2/kisakcod was deleted, and crossdock carries 0.1.1, built from local
copies of the release, while its recipes still name 0.1.0's GitHub downloads.
To rebuild such a package by hand, point its recipes at the release you have
and put the files in `$PT_CACHE/<package>/`, which `tools/container-build`
copies next to the recipe so nothing is downloaded.

`--repack` rebuilds a Fedora package from its RPM in `--rpm-dest`
(`tools/rpm-repack`) instead of downloading it again: the files are the old
RPM's, checked file by file, and the header is the new spec's. It does so for
a game whose spec became noarch, when the Fedora build was current just before
the switch and nothing else has changed since, and for a package whose spec
changed only in its release and changelog since its last build; anything else
builds from the download. Like `tools/container-build`, a repack clears
set-ID bits from directories (older builds have drwxr-sr-x ones, which make
RPM refuse to install two packages that share the directory).

For an RPM-only release of a generated package, add an `[rpm]` table as the
last table of `package.toml`, after a blank line:

```toml
[rpm]
release_offset = 1
changelog = ["Rebuilt without set-group-ID bits on its directories"]
```

The spec's release becomes `release` + `release_offset`, with those changelog
lines; the Arch and goo packages and their source ids stay as they were, so
only the Fedora package rebuilds (or repacks). The next time `release` goes
up, take it past the RPM's release (`release` + `release_offset`) and remove
the table, or the RPM would go backwards.
Fedora builds target one release (`FEDORA_RELEASE`, default 45), and a single
repo serves them all: only native packages depend on the release at all.

`--target-arch aarch64 --formats fedora` builds the native Fedora packages
whose specs list aarch64 (noarch packages already serve both), with
`TARGET_ARCH=aarch64` passed to `tools/container-build` (arm64 Fedora image).
Results and stamps are kept apart (`$OUT/<pkg>/fedora-aarch64/`), nothing is
preinstalled, and `--rpm-dest` is the same rpm incoming directory as for
x86_64: crossdock sorts RPMs by architecture. The builds run on an arm64 host (macmini-m1); on x86_64 they work
through qemu-user-static but compile slowly. macmini-m1 runs Asahi with 16K
pages, so a build there that runs its tests also checks that the result copes
with them.

Set `TMPDIR`, `PT_CACHE` and `OUT` first, on a disk with room for the largest
game several times over. podman needs `/etc/subuid` and `/etc/subgid` entries
for the user.
