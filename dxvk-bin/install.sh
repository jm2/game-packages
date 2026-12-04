#!/bin/sh
# Shared install step for the PKGBUILD, the RPM spec and debian/rules.
#   install.sh <extracted dxvk-<version> release> <setup_dxvk.sh> <destdir>
set -eu
src=$1 setup=$2 dest=$3
# /usr/share/dxvk/{x64,x32}: upstream's release layout, where the AUR package
# installs it too. gamelaunch links these DLLs into its wine-backend prefixes;
# umu/Proton brings its own DXVK, so they needn't be under /opt.
lib=$dest/usr/share/dxvk
for a in x64 x32; do
    install -d "$lib/$a"
    for f in "$src/$a"/*.dll; do install -m644 "$f" "$lib/$a/"; done
done
# setup_dxvk (from the AUR package; upstream dropped it from its releases)
# installs DXVK into any other Wine prefix.
install -m755 "$setup" "$lib/setup_dxvk.sh"
install -d "$dest/usr/bin"
ln -s /usr/share/dxvk/setup_dxvk.sh "$dest/usr/bin/setup_dxvk"
