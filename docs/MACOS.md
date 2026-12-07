# macOS items (Munki)

The repo also builds macOS items: disk images with a Munki pkginfo sidecar,
published by crossdock's `munki` format (`munki/game-packages/`, crossdock
0.3.0 or later). The same `.dmg` serves two kinds of client:

- Munki installs it from the repo's catalogs and keeps it updated.
- A person downloads it from the repo's page, opens it, and drags the app
  to `/Applications/Games`.

Where this is going (self-contained native-engine and Wine bundles, the
gamelaunch runner, lan-ipxe's profiles) is in
[plans/macos-app-bundles.md](plans/macos-app-bundles.md). This page covers
what's built today.

## What a macOS item is

| Kind | What's in the disk image | Packages |
| --- | --- | --- |
| Repack (`[repack]`) | upstream's own image, byte for byte, so its code signature survives | the jorio ports (`billy-frontier`, `bugdom`, `bugdom2`, `mightymike`, `nanosaur`, `nanosaur2`, `ottomatic`) and `cro-mag-rally-net-bin` |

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
- `tools/promote <dest> <file>.dmg` brings the sidecar and icon along. It
  copies the icon, then the sidecar, then the image, and removes older
  versions of the same item, image first.
- `tools/build-all --formats munki --munki-dest DIR` builds every item, on a
  Mac. The `munki` source id is `macos/` alone, so changing it rebuilds only
  the Munki item, and nothing else reads `macos/`.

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
nothing else:

```sh
S=~/crossdock-staging/munki
export PT_CACHE=~/Library/Caches/game-packages/sources OUT=~/Library/Caches/game-packages/out
mkdir -p $S
tools/build-all --formats munki --munki-dest $S
[ "$(ls $S/*.dmg.pkginfo | wc -l)" -ge "$(ls */macos/munki.toml | wc -l)" ] &&
rsync -a --no-g --chmod=D2775,F664 --omit-dir-times --delay-updates --delete-after \
  --include='*.dmg' --include='*.dmg.pkginfo' --include='*.dmg.png' --exclude='*' \
  $S/ crossdock-incoming:
```

The staging directory has to hold every item, because the rsync mirrors it.
`build-all` skips by its stamps, not by what's in the destination, so a
fresh staging directory would stay partly empty. The `[ ... ]` test refuses
to sync one that holds fewer items than there are manifests. After switching
to a new staging directory, run `build-all` with `--force` once.

`crossdock-incoming` is an `~/.ssh/config` entry for enthoo with its own
key (`IdentitiesOnly yes`). On enthoo, that key's line in
`~/.ssh/authorized_keys` pins it to rsync uploads into that one directory:

```
from="<Mac's address>",restrict,command="/usr/bin/rrsync -wo /media/r6/crossdock/incoming/munki" ssh-ed25519 AAAA... crossdock incoming from <Mac>
```

- `restrict` turns off forwarding and terminals, and the forced command
  runs rsync's `rrsync` instead of anything the client asks for.
- `rrsync` keeps rsync inside the directory, and `-wo` makes it
  upload-only. The rsync destination is just `crossdock-incoming:`.
- The root is `incoming/munki`, not `incoming`, so a `--delete` can't reach
  the Arch, RPM or GooGet items that enthoo's own builds promote.
- The directory belongs to `crossdock`, so rsync mustn't try to change it.
  Without `--omit-dir-times` and `D2775` (its mode on enthoo), rsync tries
  to set the directory's mtime and mode, can't, and exits 23.
- `--delay-updates` lands all the files together at the end. The filters
  keep `--delete-after` away from anything that isn't a Munki file.
  crossdock only catalogs a sidecar whose `installer_item_hash` matches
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
