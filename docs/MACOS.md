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

Items install into `/Applications/Games`, owned by root and not writable by
users (`go-w`). Munki creates the directory. Each Munki item name is the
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
crossdock's own cases. A release bump or an upstream bump always sorts
higher.

A repack's `installs` entry uses the app's real
`CFBundleShortVersionString`, since its Info.plist can't change without
breaking the upstream signature. So a release bump that republishes the
same app doesn't reinstall it.

## Publishing to enthoo

enthoo's crossdock reads Munki items from `/media/r6/crossdock/incoming/munki`.
Builds run on a Mac, so either:

- point `--munki-dest` at that directory mounted from enthoo; or
- promote into a local staging directory and copy it across with only the
  Munki files:

  ```sh
  rsync -av --no-g --chmod=F664 --delete-after \
    --include='*.dmg' --include='*.dmg.pkginfo' --include='*.dmg.png' --exclude='*' \
    staging/ enthoo:/media/r6/crossdock/incoming/munki/
  ```

  rsync may land an image before its sidecar. crossdock only catalogs a
  sidecar whose `installer_item_hash` matches the image beside it, so the
  image is download-only until then.

## Clients

Munki client setup belongs to lan-ipxe's macOS `games-repo` and `games`
profiles, planned in [plans/macos-app-bundles.md](plans/macos-app-bundles.md).
Munki catalogs aren't signed, so how Macs reach the repo safely is still an
open decision there.

By hand: download the `.dmg` from `http://<crossdock host>:8080/munki/game-packages/`.
A browser download is quarantined. Ad-hoc-signed apps, such as Cro-Mag
Rally's unsigned build, then need System Settings' Open Anyway the first
time. A `curl` download isn't quarantined. jorio's images are signed and
notarized upstream.

## Tested (2026-11-26, macOS 27.2, crossdock 0.3.0)

- All eight items built through `tools/build-all --formats munki`. Each is
  arm64 and x86_64, and each image is the upstream file unchanged.
- Mighty Mike's executable also carries a PowerPC slice, which this
  macOS's `lipo` refuses. That's why `mac-build` reads Mach-O headers
  itself.
- `crossdock inspect` and a local `crossdock publish` accept every sidecar.
  The catalogs, the generated manifests (`game-packages`, `site_default`),
  the icons and `SHA256SUMS` are all published.
- Not yet tested: a real Munki client, which needs munkitools installed.
