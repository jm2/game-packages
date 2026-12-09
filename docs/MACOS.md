# macOS items (Munki)

The repo also builds macOS items: disk images with a Munki pkginfo sidecar,
published by crossdock's `munki` format (`munki/game-packages/`, crossdock
0.3.0 or later). The same `.dmg` serves two kinds of client:

- Munki installs it from the repo's catalogs and keeps it updated.
- A person downloads it from the repo's page, opens it, and drags the app
  to `/Applications/Games`.

The design, and what's still to do, is in
[plans/macos-app-bundles.md](plans/macos-app-bundles.md). This page covers
what's built today.

## What a macOS item is

| Kind | What's in the disk image | Packages |
| --- | --- | --- |
| Repack (`[repack]`) | upstream's own image, byte for byte, so its code signature survives | the jorio ports (`billy-frontier`, `bugdom`, `bugdom2`, `mightymike`, `nanosaur`, `nanosaur2`, `ottomatic`) and `cro-mag-rally-net-bin` |
| Native app (`[app]` with a `base`) | an upstream Mac engine with the game's files inside | the engines: `quake3e`, `yamagi-quake2`, `dhewm3`, `rbdoom-3-bfg`, `prey2006-git`, `openq4-bin`, `openetqw-bin`, `etlegacy-bin`, `unreal-tournament-bin`, `ut2004-bin`, `lilium-voyager-git` (built from source), `rvgl-bin` |
| Windows game (`[app]` with `[wine]`) | the Windows package's files, with Wine | everything else: 46 of the `-wine-*` packages, one per game |

Every game in the repo has a rule. Published so far (`tools/munkipack.py
--list`): the repacks, the native games, and the Windows games in the plan's
Phase 3 that ran or reached their product key (see
[What to try first](#what-to-try-first)), except `codmw2` and `knockoutcity`.
The rest say `enabled = false`, including the plan's Phase 4 games, which were
Linux games before they were Windows ones: `broforce`, `distance`,
`dungeondefenders`, `minimetro`, `serioussam2`, `serioussam3`,
`serioussamfusion`, `simcity3000`, `torchlight2`, `trine`, `trine2` and
`trine3`.

Items install into `/Applications/Games`, owned by root and writable only by
root (`go-w`). Munki creates the directory itself like `/Applications`, so
administrators can move or delete apps in it. Each Munki item name is the
game, as the goo name is (`cro-mag-rally-net`, not `-bin`).

## Files

- `<pkg>/macos/munki.toml`: the manifest. Its format is documented in
  `tools/munkipack.py`. `[[source]]` entries are pinned by SHA-256, and a
  key ending in `_script` is refused: Munki runs pkginfo scripts as root,
  and no item here needs one.
- `tools/mac-build <pkgdir> [out]` runs on macOS. It downloads the sources
  into `$PT_CACHE/<name>-munki/` and mounts the image read-only. It then
  reads the app's Info.plist and Mach-O header (bundle identifier, version,
  minimum macOS, architectures) and writes `<name>-<version>.dmg`,
  `.dmg.pkginfo` and `.dmg.png` (the app's icon at 512 px).
- `tools/munkipack.py --check` validates every manifest; CI runs it with
  `tools/test_munkipack.py`. `--check-pkginfo FILE` checks a sidecar against
  crossdock's rules.
- For an `[app]`, `mac-build` streams the game's files from the GooGet
  packages that crossdock publishes, checked against its signed `SHA256SUMS`.
  It needs `crossdock` and its key, which lan-ipxe's `games-repo` profile
  installs, and about twice the game's size free in `$TMPDIR`.
- `tools/macos/runtimes.toml` pins the Wine that Windows games embed: a
  Sikarugir engine and template. They add about 700 MB to each game.
- `tools/macos/gamelaunch-stub.c` is each app's executable. It starts the
  bundle's copy of gamelaunch, which reads `macos/<id>.conf`, or the Linux
  package's `<id>.conf`.
- `tools/promote <dest> <file>.dmg` brings the sidecar and icon along. It
  copies the icon, then the sidecar, then the image, and removes older
  versions of the same item, image first.
- `tools/build-all --formats munki --munki-dest DIR` builds every enabled
  item, on a Mac. It rebuilds one when its `macos/`, config or icon changes,
  and nothing else reads `macos/`. After a change to gamelaunch, to the
  runtime pins or to a game's GooGet package, rebuild with `--force` and the
  package's name. Bump the rule's `release` too, unless a Windows game got new
  files: its version is the GooGet package's.

## Trying a game

```sh
tools/mac-build --app ~/Desktop quake3e      # Quake III Arena.app, a few seconds
open ~/Desktop/"Quake III Arena.app"
```

Output goes to `~/Library/Logs/gamelaunch/<id>.log`. Started from a terminal
(`Quake III Arena.app/Contents/MacOS/gamelaunch-stub`), it goes there instead,
and `--info`, `--run` and `--reset-overlay` work as on Linux. From an SSH
session a Windows game can't open its window: Wine needs the login session.

What to check: the menus, sound, a controller, a LAN game with a Linux or
Windows PC, and that a saved game is still there the next time. If graphics
are wrong in a Windows game, try other `settings` in its `[wine]` table (they
are the [Sikarugir wrapper's](../gamelaunch/gamelaunch.conf.5.md)). To try one
without rebuilding, copy the bundle's config to
`/Library/Application Support/gamelaunch/games/` and change `MAC_SIKARUGIR`
there.

When a game that isn't published yet plays, delete its `enabled = false` line.
Then publish it.

### What to try first

All but the largest were launched from their apps on Dec 7 and 8, 2026 (macOS
27.2, M1 Max) and left for a minute or more, with nobody playing.

| Result | Games |
| --- | --- |
| Native, picture checked | `doom3`, `enemy-territory`, `quake2`, `quake3` |
| Native, runs | `doom3bfg`, `eliteforce`, `etqw`, `prey`, `quake4`, `revolt`, `unreal-tournament`, `ut2004` |
| Windows, picture checked | `blur`, `cod4`, `codwaw`, `css`, `dungeondefenders`, `grid`, `hl2dm`, `l4d1`, `serioussam2`, `serioussam3`, `torchlight2` (its menu takes over two minutes), `trine`, `trine2`, `warcraft3` |
| Windows, runs | `broforce`, `codmw2` (unpacks its maps first), `csgo`, `dirt3`, `dirt4`, `dirtshowdown`, `distance`, `knockoutcity` (but see below), `l4d2`, `minimetro`, `serioussamfusion`, `simcity3000`, `tf2`, `trine3`, `wreckfest2` |
| Windows, waits at its own settings window | `flatout2`, `wreckfest` |
| Asks for a product key | `aoe3`, `ut3` |
| "Could not initialize Direct Draw" | `simcity4`. With `CNC_DDRAW=0` it crashes instead, also on WineD3D's Vulkan renderer. |
| Stopped by copy protection | `splitsecond` (SecuROM's window), and probably `aoe2-de`, `aoe3-de`, `aom-retold` and `dirt2`, which crash in code that's scrambled in the file |
| Not launched: over 60 GB | `codbo3`, `codiw`, `codmwr`, `codww2`, `doom-eternal`, `doom2016`, `grid2019` |

"Picture checked" means that a screenshot of its menu, opening or a level looked
right. "Runs" says nothing about the picture.

Neither Direct3D 9 renderer suits every game, so a game that looks wrong may
need the other one (`settings = ["D9VK=0"]` in its `[wine]` table, or without):

- D9VK, the default, leaves the sky, ground or whole level out of the Source
  games, and shows UT3's key prompt as a black screen.
- WineD3D (`D9VK=0`) shows nothing in `serioussam2`, and only fills a corner of
  the screen when a game (`trine`) runs below the Mac's own resolution. Keep the
  Source games at that resolution, or in a window.

Also:

- `css` reports 108 sounds that it can't find, such as `pl_swim3.wav`. They
  aren't in its GooGet package either.
- `cod4` asks about safe mode if it didn't quit properly the last time.
- `knockoutcity` needs a server's address and a player name, which
  `knockoutcity-server` gives it on Linux and Windows. The Mac app can't yet.
- `doom2016` may need `mfc140.dll`, which Linux installs with winetricks.
- `trine` lost its full-screen picture when a macOS prompt took the focus.
- A Windows game's window belongs to "wine", so the Dock may call it that.

## Versions

A Munki version is the upstream version's numbers plus the release
(`tools/munkipack.py munki_version`): `1.3.4` release 1 is `1.3.4.1`. The
numbers follow goopack's rules, without its three-part cap. Munki orders
versions by padding them to the same length and comparing digit runs by
value; `munkipack.munki_compare` ports that, and the tests check it against
crossdock's own cases. Release and upstream bumps sort higher, as long as
upstream's version keeps the same number of parts. If it gains one after a
release above 1, check the order with `munki_compare` first: `1.3.4` release
2 is `1.3.4.2`, but `1.3.4.1` release 1 is `1.3.4.1.1`, which is lower.

A repack's `installs` entry uses the app's real
`CFBundleShortVersionString`, since its Info.plist can't change without
breaking the upstream signature. So a release bump that republishes the
same app doesn't reinstall it.

## Publishing to enthoo

enthoo's crossdock reads Munki items from `/media/r6/crossdock/incoming/munki`
(crossdock:crossdock, mode 2775). Builds run on a Mac, which promotes into a
local staging directory and then copies that across with a key that can do
nothing else. All the games together are too large for that, so name a few:

```sh
S=$(mktemp -d ~/crossdock-staging.XXXXXX)
export PT_CACHE=~/Library/Caches/game-packages/sources OUT=~/Library/Caches/game-packages/out
tools/build-all --formats munki --munki-dest $S quake3e yamagi-quake2 &&
tools/munkipack.py --check-staging $S &&
rsync -a -e /usr/bin/ssh --no-g --chmod=D2775,F664 --omit-dir-times --delay-updates \
  --include='*.dmg' --include='*.dmg.pkginfo' --include='*.dmg.png' --exclude='*' \
  $S/ crossdock-incoming:
```

Don't add `--delete`: the staging directory holds only what was just built,
so everything else on enthoo would go. Delete `$S` once the new images are in
`http://<crossdock host>:8080/munki/game-packages/SHA256SUMS`, which can take
ten minutes or more. An item's older version, or an item that's withdrawn, is
deleted by hand from `incoming/munki` on enthoo.

`--check-staging` refuses a directory that holds an item that isn't enabled,
or an image that isn't the one its sidecar describes. `build-all` skips what
its stamps say is built, wherever that went, so use `--force` to build it
again. It's Apple's `ssh` because macOS can keep Homebrew's from reaching the
LAN ("No route to host").

`crossdock-incoming` is an `~/.ssh/config` entry for enthoo with its own
key (`IdentitiesOnly yes`). On enthoo, that key's line in
`~/.ssh/authorized_keys` pins it to rsync uploads into that one directory:

```
from="<Mac's addresses>",restrict,command="/usr/bin/rrsync -wo /media/r6/crossdock/incoming/munki" ssh-ed25519 AAAA... crossdock incoming from <Mac>
```

- `restrict` turns off forwarding and terminals, and the forced command
  runs rsync's `rrsync` instead of anything the client asks for.
- The addresses are the Mac's on every interface it may use, such as Wi-Fi
  and an Ethernet adapter, separated by commas.
- `rrsync` keeps rsync inside the directory, and `-wo` makes it
  upload-only. The rsync destination is just `crossdock-incoming:`. It allows
  one upload at a time.
- The root is `incoming/munki`, not `incoming`, so an upload can't reach the
  Arch, RPM or GooGet items that enthoo's own builds promote.
- The directory belongs to `crossdock`, so rsync mustn't try to change it.
  Without `--omit-dir-times` and `D2775` (its mode on enthoo), rsync tries
  to set the directory's mtime and mode, can't, and exits 23.
- `--delay-updates` lands all the files together at the end. crossdock only
  catalogs a sidecar whose `installer_item_hash` matches
  the image beside it, so a half-copied item would only be download-only,
  never broken.

Each upload triggers `crossdock-publish`, which also publishes whatever
enthoo's builds last promoted into the other formats.

## Clients

lan-ipxe sets up Munki on a Mac (`setup-macos-workstation.sh --profile
games-repo`); its macOS `games` profile is planned in
[plans/macos-app-bundles.md](plans/macos-app-bundles.md). Macs check the
catalogs before Munki reads them, because Munki doesn't check signatures and
a pkginfo can run scripts as root. From crossdock 0.4, the repo's signed
`SHA256SUMS` lists the catalogs, manifests and icons too. crossdock's
`examples/munki-preflight` checks them with `crossdock verify`, and Munki
reads the checked copies through `file://` `CatalogURL`, `ManifestURL` and
`IconURL`. `ClientResourceURL` points at nothing, since nothing checks client
resources. The `games-repo` profile sets all of that up. A Mac set up with
only the repo page's snippet reads the catalogs over plain HTTP, unchecked.

By hand: download the `.dmg` from `http://<crossdock host>:8080/munki/game-packages/`.
A browser download is quarantined. Ad-hoc-signed apps, such as Cro-Mag
Rally's unsigned build, then need System Settings' Open Anyway the first
time. A `curl` download isn't quarantined. jorio's images are signed and
notarized upstream.

## Tested (macOS 27.2, crossdock 0.3.0)

- All eight items built through `tools/build-all --formats munki`. Each is
  arm64 and x86_64, and each image is the upstream file unchanged.
- Mighty Mike's executable also carries a PowerPC slice, which this
  macOS's `lipo` refuses. That's why `mac-build` reads Mach-O headers
  itself.
- `crossdock inspect` and a local `crossdock publish` accept every sidecar.
  The catalogs, the generated manifests (`game-packages`, `site_default`),
  the icons and `SHA256SUMS` are all published.
- Uploaded to enthoo over `crossdock-incoming`. Its catalog lists all
  eight with icons, the `game-packages` manifest offers them, and
  `pkgs/nanosaur/nanosaur-1.4.4.1.dmg` downloads with the pinned hash.
- A real client (2026-11-29, munkitools 7.4.2, macOS 27.2) with
  `SoftwareRepoURL` set to enthoo's repo and `ClientIdentifier` set to
  `game-packages`. Managed Software Center listed all eight with icons.
  Choosing Nanosaur downloaded its image, checked `installer_item_hash`,
  and copied `Nanosaur.app` into `/Applications/Games`: root:admin, nothing
  writable by group or other, and every file identical to the image's. So
  the app still passes `codesign --verify --deep --strict` and Gatekeeper
  accepts it as notarized. The next check found it installed through its
  `installs` entry. Munki created `/Applications/Games` as root:admin
  `rwxrwxr-x`, the same as `/Applications`.
- `hdiutil attach` still works on macOS 27, but it warns that it's
  deprecated in favour of `diskutil image attach`. `mac-build` will need to
  move over at some point.
