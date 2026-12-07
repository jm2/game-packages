#!/usr/bin/env python3
"""Munki (macOS) items: macos/munki.toml manifests and the pkginfo sidecars
crossdock publishes them with.

    tools/munkipack.py --check [pkgdir ...]       validate macos/munki.toml (default: all)
    tools/munkipack.py --check-pkginfo FILE ...   validate a .dmg.pkginfo as crossdock will

tools/mac-build imports this module to write the sidecar. A Munki item is a
disk image (installer_type copy_from_dmg) that Munki, or a person, copies to
/Applications/Games. crossdock's munki format publishes <file>.dmg with its
<file>.dmg.pkginfo and optional <file>.dmg.png icon. See docs/MACOS.md and
docs/plans/macos-app-bundles.md.

macos/munki.toml:

    name = "bugdom"                 # Munki item name: one per game, no source suffix
    display_name = "Bugdom"
    version = "1.3.4"               # upstream version (see munki_version)
    release = 1                     # bump to republish the same upstream version
    description = "..."
    developer = "Pangea Software, Iliyas Jorio"
    license = "CC-BY-NC-SA-4.0 AND MIT"
    url = "https://github.com/jorio/Bugdom"
    category = "Games"              # optional (default Games)
    min_os = "13.0"                 # optional: overrides the app's LSMinimumSystemVersion

    [[source]]                      # downloaded into $PT_CACHE/<name>-munki/
    name = "Bugdom-1.3.4-mac.dmg"
    url = "https://github.com/jorio/Bugdom/releases/download/1.3.4/Bugdom-1.3.4-mac.dmg"
    sha256 = "..."

    [repack]                        # publish an upstream disk image as it is
    source = "Bugdom-1.3.4-mac.dmg" # a [[source]] name
    app = "Bugdom.app"              # the app at the image's top level

A repack publishes the upstream image byte for byte, so the upstream code
signature (and notarization) survives. Its pkginfo describes the app as the
image holds it: bundle identifier and version from its Info.plist,
architectures from its executable.

No pkginfo scripts: a manifest key ending in _script is an error, so a
published item can only copy an app into place.
"""
from __future__ import annotations

import plistlib
import re
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DESTINATION = "/Applications/Games"
# crossdock's item, catalog and repo name pattern (internal/munki/pkginfo.go).
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

TOP_KEYS = {"name", "display_name", "version", "release", "description", "developer",
            "license", "url", "category", "min_os", "source", "repack"}
SOURCE_KEYS = {"name", "url", "sha256"}
REPACK_KEYS = {"source", "app"}


class ManifestError(Exception):
    pass


# ---------------------------------------------------------------- versions ----

def _numbers(version: str) -> list[int]:
    """The numeric parts of an upstream version, by goopack.goo_version's rules
    (a trailing letter run counts as a number, 1.0o -> 1.0.15; letters followed
    by digits are dropped, 1.27.b16986367 -> 1.27.16986367), without its cap at
    three parts."""
    nums: list[int] = []
    for part in re.split(r"[^0-9A-Za-z]+", version):
        if not part:
            continue
        for tok in re.findall(r"\d+|[A-Za-z]+", part):
            if tok.isdigit():
                nums.append(int(tok))
            elif not re.search(r"\d", part[part.index(tok) + len(tok):]):
                n = 0
                for ch in tok.lower():
                    n = n * 26 + (ord(ch) - 96)
                nums.append(n)
    return nums


def munki_version(version: str, release: int) -> str:
    """The Munki version of an upstream version and a release: its numbers,
    dotted, with the release as the last part (1.3.4 release 2 -> 1.3.4.2).
    Release and upstream bumps sort higher under munki_compare, as long as
    upstream keeps the same number of parts (1.3.4.1 release 1 -> 1.3.4.1.1,
    which is below 1.3.4.2)."""
    nums = _numbers(version)
    if not nums:
        raise ManifestError(f"can't turn version {version!r} into numbers")
    if release < 1:
        raise ManifestError(f"release must be 1 or more, not {release}")
    return ".".join(str(n) for n in nums + [release])


def munki_compare(a: str, b: str) -> int:
    """Order two versions as Munki's MunkiVersion does (a port of crossdock's
    internal/munki/version.go): pad both with ".0" parts to the same length,
    then compare with NSString's numeric compare, where digit runs compare by
    value. Returns -1, 0 or 1."""
    pa, pb = [p for p in a.split(".") if p], [p for p in b.split(".") if p]
    n = max(len(pa), len(pb))
    sa = ".".join(pa + ["0"] * (n - len(pa)))
    sb = ".".join(pb + ["0"] * (n - len(pb)))
    ta, tb = re.findall(r"\d+|\D", sa), re.findall(r"\d+|\D", sb)
    for x, y in zip(ta, tb):
        if x.isdigit() and y.isdigit():
            xi, yi = int(x), int(y)
            if xi != yi:
                return -1 if xi < yi else 1
        elif x != y:
            return -1 if x < y else 1
    return (len(ta) > len(tb)) - (len(ta) < len(tb))


# --------------------------------------------------------------- manifests ----

def _no_scripts(value, where: str) -> None:
    if isinstance(value, dict):
        for k, v in value.items():
            if k.endswith("_script"):
                raise ManifestError(f"{where}{k}: pkginfo scripts aren't allowed (Munki runs them as root)")
            _no_scripts(v, f"{where}{k}.")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _no_scripts(v, f"{where}[{i}].")


def load(path: Path) -> dict:
    """Read and validate a macos/munki.toml."""
    try:
        m = tomllib.loads(Path(path).read_text())
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise ManifestError(f"{path}: {e}") from None
    def need(cond, msg):
        if not cond:
            raise ManifestError(f"{path}: {msg}")
    _no_scripts(m, "")
    need(not set(m) - TOP_KEYS, f"unknown keys {sorted(set(m) - TOP_KEYS)}")
    for k in ("name", "display_name", "version", "description"):
        need(isinstance(m.get(k), str) and m[k].strip(), f"{k} (a string) is required")
    need(NAME_RE.match(m["name"]) and not m["name"].endswith(".dmg"),
         f"name {m['name']!r}: use letters, digits and . _ + - (not ending in .dmg)")
    m.setdefault("release", 1)
    need(type(m["release"]) is int and m["release"] >= 1, "release must be an integer, 1 or more")
    for k in ("developer", "license", "url", "category", "min_os"):
        need(k not in m or isinstance(m[k], str), f"{k} must be a string")
    m.setdefault("category", "Games")
    if "min_os" in m:
        need(re.match(r"^\d+(\.\d+)*$", m["min_os"]), f"min_os {m['min_os']!r} isn't a macOS version")
    sources = m.get("source", [])
    need(isinstance(sources, list), "[[source]] must be an array of tables")
    names = set()
    for i, s in enumerate(sources):
        need(isinstance(s, dict) and not set(s) - SOURCE_KEYS, f"source[{i}]: keys are {sorted(SOURCE_KEYS)}")
        for k in SOURCE_KEYS:
            need(isinstance(s.get(k), str) and s[k], f"source[{i}]: {k} is required")
        need("/" not in s["name"] and s["name"] not in (".", ".."), f"source[{i}]: name must be a file name")
        need(s["url"].startswith("https://"), f"source[{i}]: url must be https")
        need(SHA256_RE.match(s["sha256"]), f"source[{i}]: sha256 must be 64 lowercase hex digits")
        need(s["name"] not in names, f"source[{i}]: duplicate name {s['name']!r}")
        names.add(s["name"])
    rp = m.get("repack")
    need(isinstance(rp, dict), "[repack] is required (the only kind of item so far)")
    need(not set(rp) - REPACK_KEYS, f"[repack]: keys are {sorted(REPACK_KEYS)}")
    need(rp.get("source") in names, f"[repack] source {rp.get('source')!r} isn't a [[source]] name")
    app = rp.get("app")
    need(isinstance(app, str) and app.endswith(".app") and "/" not in app and app != ".app",
         f"[repack] app {app!r} must be an .app at the image's top level")
    munki_version(m["version"], m["release"])
    return m


def manifests(dirs=None) -> list[Path]:
    if dirs:
        return [Path(d) / "macos" / "munki.toml" for d in dirs]
    return sorted(REPO.glob("*/macos/munki.toml"))


def check(dirs=None) -> int:
    """Validate every manifest, and that no two items share a name."""
    bad, seen = 0, {}
    for path in manifests(dirs):
        try:
            m = load(path)
        except ManifestError as e:
            print(f"munkipack: {e}", file=sys.stderr)
            bad += 1
            continue
        if m["name"] in seen:
            print(f"munkipack: {path}: item name {m['name']!r} is also {seen[m['name']]}'s", file=sys.stderr)
            bad += 1
        seen[m["name"]] = path
    print(f"munkipack: {len(seen)} manifest(s) ok" + (f", {bad} bad" if bad else ""))
    return 1 if bad else 0


# ----------------------------------------------------------------- pkginfo ----

def size_kb(n_bytes: int) -> int:
    """Munki's unit, rounded up as crossdock does (internal/munki SizeKB)."""
    return (n_bytes + 1023) // 1024


def pkginfo(m: dict, app: dict, dmg_sha256: str, dmg_size: int) -> dict:
    """The pkginfo sidecar for a repack.

    app: what mac-build read from the image's app: "name" (the .app), "id",
    "short_version", "bundle_version", "min_os", "archs" and "size" (bytes)."""
    path = f"{DESTINATION}/{app['name']}"
    install = {
        "type": "application",
        "path": path,
        "CFBundleIdentifier": app["id"],
        "CFBundleName": app["name"][:-len(".app")],
        "CFBundleShortVersionString": app["short_version"],
        "version_comparison_key": "CFBundleShortVersionString",
    }
    if app.get("bundle_version"):
        install["CFBundleVersion"] = app["bundle_version"]
    info = {
        "name": m["name"],
        "display_name": m["display_name"],
        "description": m["description"].strip(),
        "version": munki_version(m["version"], m["release"]),
        "category": m["category"],
        "installer_type": "copy_from_dmg",
        "items_to_copy": [{
            "source_item": app["name"],
            "destination_path": DESTINATION,
            "user": "root",
            "group": "admin",
            "mode": "go-w",
        }],
        "installs": [install],
        "installed_size": size_kb(app["size"]),
        "installer_item_hash": dmg_sha256,
        "installer_item_size": size_kb(dmg_size),
        "unattended_install": True,
        "uninstallable": True,
        "uninstall_method": "remove_copied_items",
    }
    if m.get("developer"):
        info["developer"] = m["developer"]
    min_os = m.get("min_os") or app.get("min_os")
    if min_os:
        info["minimum_os_version"] = min_os
    if app.get("archs"):
        info["supported_architectures"] = sorted(app["archs"])
    check_pkginfo(info)
    return info


def check_pkginfo(info: dict) -> list[str]:
    """crossdock's sidecar rules (internal/munki/pkginfo.go ParsePkginfo), plus
    this repo's: no scripts. Raises ManifestError; returns warnings."""
    def need(cond, msg):
        if not cond:
            raise ManifestError(msg)
    need(isinstance(info, dict), "not a dictionary")
    name = info.get("name")
    need(isinstance(name, str) and NAME_RE.match(name) and not name.endswith(".dmg"), f"bad name {name!r}")
    v = info.get("version")
    need(isinstance(v, str) and v.strip() and not any(ord(c) < 0x20 for c in v), f"bad version {v!r}")
    need(info.get("installer_type") == "copy_from_dmg", "installer_type must be copy_from_dmg")
    items = info.get("items_to_copy")
    need(isinstance(items, list) and items, "items_to_copy (a non-empty array) is required")
    for i, it in enumerate(items):
        need(isinstance(it, dict), f"items_to_copy[{i}] must be a dictionary")
        src = it.get("source_item", "")
        need(isinstance(src, str) and src and not src.startswith("/") and ".." not in src.split("/"),
             f"items_to_copy[{i}]: bad source_item {src!r}")
        for k in ("destination_path", "destination_item", "user", "group", "mode"):
            need(k not in it or isinstance(it[k], str), f"items_to_copy[{i}]: {k} must be a string")
        dst = it.get("destination_path") or it.get("destination_item", "")
        need(dst.startswith("/") and ".." not in dst.split("/"), f"items_to_copy[{i}]: bad destination {dst!r}")
    size = info.get("installed_size")
    need(isinstance(size, int) and not isinstance(size, bool) and size > 0, "installed_size (KB) is required")
    for k in ("PackageURL", "PackageCompleteURL", "uninstaller_item_location"):
        need(k not in info, f"{k} isn't allowed")
    for k in ("icon_name", "display_name", "description"):
        need(k not in info or isinstance(info[k], str), f"{k} must be a string")
    archs = info.get("supported_architectures", [])
    need(isinstance(archs, list) and all(isinstance(a, str) for a in archs),
         "supported_architectures must be an array of strings")
    _no_scripts(info, "")
    if not info.get("installs"):
        return ["no installs array: Munki can't tell an old version from a new one"]
    return []


def write_pkginfo(info: dict, path: Path) -> None:
    """XML plist with sorted keys, so the same input writes the same bytes."""
    with open(path, "wb") as f:
        plistlib.dump(info, f, fmt=plistlib.FMT_XML, sort_keys=True)


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if argv else 2
    if argv[0] == "--check":
        return check(argv[1:])
    if argv[0] == "--check-pkginfo":
        bad = 0
        for f in argv[1:]:
            try:
                with open(f, "rb") as fh:
                    for w in check_pkginfo(plistlib.load(fh)):
                        print(f"munkipack: {f}: warning: {w}", file=sys.stderr)
            except (OSError, plistlib.InvalidFileException, ManifestError) as e:
                print(f"munkipack: {f}: {e}", file=sys.stderr)
                bad += 1
        return 1 if bad else 0
    print(f"munkipack: unknown option {argv[0]}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
