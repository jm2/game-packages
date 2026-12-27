#!/bin/sh
# Shared install step for the PKGBUILD, the RPM spec and debian/rules.
#   install.sh <unpacked upstream package> <destdir> <doc dir> [<license dir>]
# The unpacked tree is the payload of one of upstream's release packages (the
# .pkg.tar.zst, .rpm or .deb; all hold the same files under usr/). The doc and
# license dirs are absolute paths inside <destdir>. Without <license dir>
# (Debian), THIRD-PARTY-LICENSES.txt goes to <doc dir> and the GPL-3.0 text is
# left to common-licenses.
set -eu
src=$1 dest=$2 doc=$3 lic=${4:-}
here=$(cd "$(dirname "$0")" && pwd)
id=io.github.jm2.Wakeline

install -Dm755 "$src/usr/bin/wakeline" "$dest/usr/bin/wakeline"
install -Dm755 "$src/usr/bin/wakeline-server" "$dest/usr/bin/wakeline-server"
install -Dm644 "$src/usr/share/applications/$id.desktop" \
    "$dest/usr/share/applications/$id.desktop"
install -Dm644 "$src/usr/share/metainfo/$id.metainfo.xml" \
    "$dest/usr/share/metainfo/$id.metainfo.xml"
for size in 16 24 32 48 64 128 256 512; do
    install -Dm644 "$src/usr/share/icons/hicolor/${size}x${size}/apps/$id.png" \
        "$dest/usr/share/icons/hicolor/${size}x${size}/apps/$id.png"
done
install -Dm644 "$src/usr/share/icons/hicolor/scalable/apps/$id.svg" \
    "$dest/usr/share/icons/hicolor/scalable/apps/$id.svg"

install -Dm644 "$here/README.md" "$dest$doc/README.md"

for f in LICENSE THIRD-PARTY-LICENSES.txt; do
    for d in licenses doc; do
        [ -e "$src/usr/share/$d/wakeline/$f" ] || continue
        if [ -n "$lic" ]; then
            install -Dm644 "$src/usr/share/$d/wakeline/$f" "$dest$lic/$f"
        elif [ "$f" != LICENSE ]; then
            install -Dm644 "$src/usr/share/$d/wakeline/$f" "$dest$doc/$f"
        fi
        break
    done
done
