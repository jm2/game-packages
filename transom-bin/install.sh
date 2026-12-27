#!/bin/sh
# Shared install step for the PKGBUILD and debian/rules.
#   install.sh <unpacked upstream package> <destdir> <doc dir name> [<license dir>]
# The unpacked tree is the payload of upstream's release .pkg.tar.zst or .deb
# (files under usr/). When <license dir> is set (Arch), upstream's license
# files are installed there; without it (Debian), RUST-CRATE-LICENSES.txt goes
# to /usr/share/doc/<doc dir name>/ and GPL-3.0 / Apache-2.0 point to
# common-licenses.
set -eu
src=$1 dest=$2 doc=$3 licdir=${4:-}
id=io.github.jm2.Transom

install -Dm755 "$src/usr/bin/transom" "$dest/usr/bin/transom"
install -Dm644 "$src/usr/share/applications/$id.desktop" "$dest/usr/share/applications/$id.desktop"
install -Dm644 "$src/usr/share/metainfo/$id.metainfo.xml" "$dest/usr/share/metainfo/$id.metainfo.xml"
install -Dm644 "$src/usr/share/mime/packages/$id.xml" "$dest/usr/share/mime/packages/$id.xml"
for size in 16 24 32 48 64 128 256 512; do
    install -Dm644 "$src/usr/share/icons/hicolor/${size}x${size}/apps/$id.png" \
        "$dest/usr/share/icons/hicolor/${size}x${size}/apps/$id.png"
done
install -Dm644 "$src/usr/share/icons/hicolor/scalable/apps/$id.svg" \
    "$dest/usr/share/icons/hicolor/scalable/apps/$id.svg"

for f in COPYING LICENSE-APACHE RUST-CRATE-LICENSES.txt; do
    for d in licenses doc; do
        [ -e "$src/usr/share/$d/transom/$f" ] || continue
        if [ -n "$licdir" ]; then
            install -Dm644 "$src/usr/share/$d/transom/$f" "$dest/$licdir/$f"
        elif [ "$f" = RUST-CRATE-LICENSES.txt ]; then
            install -Dm644 "$src/usr/share/$d/transom/$f" "$dest/usr/share/doc/$doc/$f"
        fi
        break
    done
done
install -Dm644 "$(dirname "$0")/README.md" "$dest/usr/share/doc/$doc/README.md"
