#!/usr/bin/env python3
"""Munki (macOS) items: macos/munki.toml manifests and the pkginfo sidecars
crossdock publishes them with.

    tools/munkipack.py --check [pkgdir ...]       validate macos/munki.toml (default: all)
    tools/munkipack.py --check-pkginfo FILE ...   validate a .dmg.pkginfo as crossdock will
    tools/munkipack.py --list                     package directories that build-all publishes
    tools/munkipack.py --check-staging DIR        check that DIR holds every published item, whole, and
                                                  nothing else (before mirroring it to crossdock)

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
    enabled = false                 # optional: not published yet (build-all skips it)

    [[source]]                      # downloaded into $PT_CACHE/<name>-munki/
    name = "Bugdom-1.3.4-mac.dmg"
    url = "https://github.com/jorio/Bugdom/releases/download/1.3.4/Bugdom-1.3.4-mac.dmg"
    sha256 = "..."

    [repack]                        # publish an upstream disk image as it is
    source = "Bugdom-1.3.4-mac.dmg" # a [[source]] name
    app = "Bugdom.app"              # the app at the image's top level

An item is a [repack], as above, or an [app] that mac-build assembles:

    [app]
    name = "Quake III Arena.app"    # no colons: Wine's path lists are split on them
    id = "quake3"                   # its gamelaunch config: macos/<id>.conf, else <id>.conf
    base = "Quake3e.app"            # the upstream app to start from, in a [[source]]
    build = "make app"              # optional: a command that builds the base app, run in the
                                    # source's directory
    remove = ["Contents/MacOS/x"]   # optional: paths in the base app to leave out
    game = {"etmain" = "etmain"}    # optional: files or directories to move to the game files, by their
                                    # path from where the base app is ("Prey2006.app/Contents/...")
    icon = "quake3.png"             # in the package directory, or game:<glob> for a .png, .ico
                                    # or .exe among the game files (default: the base app's)

    [[payload]]                     # game files, from the published GooGet packages
    package = "quake3-data-gog"     # a goo package name
    dir = "quake3"                  # its directory (default: the only one)
    to = ""                         # optional: where in the bundle's Resources/game
    exclude = ["*.exe"]             # optional

    [[stub]]                        # a small app that starts a variant of the main one
    name = "Quake III Team Arena.app"
    variant = "ta"                  # a VARIANTS flag in the config

    [wine]                          # a Windows game, instead of a base app
    runtime = "2026.11"             # in tools/macos/runtimes.toml
    settings = ["D3DMETAL=1"]       # gamelaunch's MAC_SIKARUGIR
    conf = "PREREQS=()"             # optional: more lines for the gamelaunch config

Files in macos/game/ are added to the game files. A Windows game has no
version: it has its payload's (goo version and release), then the release here.

A repack publishes the upstream image byte for byte, so the upstream code
signature (and notarization) survives. Its pkginfo describes the app as the
image holds it: bundle identifier and version from its Info.plist,
architectures from its executable.

No pkginfo scripts: a manifest key ending in _script is an error, so a
published item can only copy an app into place.
"""
from __future__ import annotations

import hashlib
import plistlib
import re
import sys
import tomllib
from pathlib import Path
from xml.parsers.expat import ExpatError

REPO = Path(__file__).resolve().parent.parent
DESTINATION = "/Applications/Games"
# crossdock's item, catalog and repo name pattern (internal/munki/pkginfo.go).
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

TOP_KEYS = {"name", "display_name", "version", "release", "description", "developer",
            "license", "url", "category", "min_os", "enabled", "source", "repack",
            "app", "payload", "stub", "wine"}
SOURCE_KEYS = {"name", "url", "sha256"}
REPACK_KEYS = {"source", "app"}
APP_KEYS = {"name", "id", "base", "build", "remove", "game", "icon"}
PAYLOAD_KEYS = {"package", "dir", "to", "exclude"}
STUB_KEYS = {"name", "variant"}
WINE_KEYS = {"runtime", "settings", "conf"}
ID_PREFIX = "io.github.jm2.game-packages."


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


def app_name(v) -> bool:
    """Colons and slashes can't be in an app's name: Wine's and dyld's search
    paths are split on colons."""
    return isinstance(v, str) and v.endswith(".app") and v != ".app" and not set(v) & set("/:")


def _strings(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x for x in v)


def _inside(v) -> bool:
    """A relative path that stays where it is put."""
    return isinstance(v, str) and not v.startswith("/") and ".." not in v.split("/")


def _load_app(m: dict, need) -> None:
    app, wine = m["app"], m.get("wine")
    need(isinstance(app, dict) and not set(app) - APP_KEYS, f"[app]: keys are {sorted(APP_KEYS)}")
    need(app_name(app.get("name")), f"[app] name {app.get('name')!r} must be an .app, without / or :")
    need(isinstance(app.get("id"), str) and NAME_RE.match(app["id"]), f"[app] id {app.get('id')!r} isn't a gamelaunch id")
    need(("base" in app) != (wine is not None), "an [app] has either a base or a [wine] table")
    need("base" not in app or app_name(app["base"]) and m.get("source"), "[app] base is an .app in a [[source]]")
    need("build" not in app or isinstance(app["build"], str) and "base" in app, "[app] build is a command, for a base app")
    app.setdefault("remove", [])
    need(_strings(app["remove"]) and all(map(_inside, app["remove"])), "[app] remove is a list of paths in the app")
    app.setdefault("game", {})
    need(isinstance(app["game"], dict) and all(_inside(x) for kv in app["game"].items() for x in kv),
         "[app] game is a table of paths")
    need("icon" not in app or _inside(app["icon"]), "[app] icon is a path")
    need(wine is None or "icon" in app, "[app] icon is required for a [wine] item")
    payloads = m.setdefault("payload", [])
    need(isinstance(payloads, list) and (payloads or wine is None), "a [wine] item needs a [[payload]]")
    for i, pl in enumerate(payloads):
        need(isinstance(pl, dict) and not set(pl) - PAYLOAD_KEYS, f"payload[{i}]: keys are {sorted(PAYLOAD_KEYS)}")
        need(isinstance(pl.get("package"), str) and NAME_RE.match(pl["package"]), f"payload[{i}]: package is required")
        need(all(k not in pl or _inside(pl[k]) for k in ("dir", "to")), f"payload[{i}]: bad path")
        need(_strings(pl.setdefault("exclude", [])), f"payload[{i}]: exclude is a list of globs")
    stubs = m.setdefault("stub", [])
    need(isinstance(stubs, list), "[[stub]] must be an array of tables")
    seen = {app["name"]}
    for i, st in enumerate(stubs):
        need(isinstance(st, dict) and set(st) == STUB_KEYS, f"stub[{i}]: keys are {sorted(STUB_KEYS)}")
        need(app_name(st["name"]) and st["name"] not in seen, f"stub[{i}]: bad or repeated name {st['name']!r}")
        need(isinstance(st["variant"], str) and re.match(r"^[A-Za-z0-9]+$", st["variant"]), f"stub[{i}]: bad variant")
        seen.add(st["name"])
    if wine is not None:
        need(isinstance(wine, dict) and not set(wine) - WINE_KEYS, f"[wine]: keys are {sorted(WINE_KEYS)}")
        need(wine.get("runtime") in runtimes(), f"[wine] runtime {wine.get('runtime')!r} isn't in tools/macos/runtimes.toml")
        need(_strings(wine.setdefault("settings", []))
             and all(re.match(r"^[A-Z0-9_]+=[01]$", x) for x in wine["settings"]), "[wine] settings are KEY=0 or KEY=1")
        need(isinstance(wine.setdefault("conf", ""), str), "[wine] conf is a string")


def runtimes() -> dict:
    """The pinned Wine engines and Sikarugir templates."""
    return tomllib.loads((REPO / "tools" / "macos" / "runtimes.toml").read_text())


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
    for k in ("name", "display_name", "description") + (() if "wine" in m else ("version",)):
        need(isinstance(m.get(k), str) and m[k].strip(), f"{k} (a string) is required")
    need("wine" not in m or "version" not in m, "a [wine] item has its payload's version")
    m.setdefault("enabled", True)
    need(isinstance(m["enabled"], bool), "enabled must be true or false")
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
    need(("repack" in m) != ("app" in m), "an item is either a [repack] or an [app]")
    if "repack" in m:
        need(not {"payload", "stub", "wine"} & set(m), "[[payload]], [[stub]] and [wine] go with [app]")
        rp = m["repack"]
        need(isinstance(rp, dict) and not set(rp) - REPACK_KEYS, f"[repack]: keys are {sorted(REPACK_KEYS)}")
        need(isinstance(rp.get("source"), str) and rp["source"] in names,
             f"[repack] source {rp.get('source')!r} isn't a [[source]] name")
        need(app_name(rp.get("app")), f"[repack] app {rp.get('app')!r} must be an .app at the image's top level")
    else:
        _load_app(m, need)
    if "version" in m:
        munki_version(m["version"], m["release"])
    return m


def manifests(dirs=None) -> list[Path]:
    if dirs:
        return [Path(d) / "macos" / "munki.toml" for d in dirs]
    return sorted(REPO.glob("*/macos/munki.toml"))


def config(pkgdir: Path, m: dict) -> Path:
    """The gamelaunch config of an [app]: the Mac's own, or the Linux package's."""
    own = pkgdir / "macos" / f"{m['app']['id']}.conf"
    return own if own.exists() else pkgdir / f"{m['app']['id']}.conf"


def goo_packages() -> set[str]:
    return {tomllib.loads(f.read_text())["name"] for f in REPO.glob("*/windows/goo.toml")}


def check_files(path: Path, m: dict) -> str | None:
    """What an [app] needs from the rest of the repo: a problem, or None."""
    if "app" not in m:
        return None
    pkgdir = path.parent.parent
    conf = config(pkgdir, m)
    if not conf.exists():
        return f"no gamelaunch config {conf.name}"
    flags = {f for block in re.findall(r"^VARIANTS=\((.*?)\)$", conf.read_text(), re.M | re.S)
             for f in re.findall(r"""['"]([A-Za-z0-9]+)\|""", block)}
    for st in m["stub"]:
        if st["variant"] not in flags:
            return f"{conf.name} has no variant {st['variant']!r}"
    icon = m["app"].get("icon", "")
    if icon and not icon.startswith("game:") and not (pkgdir / icon).exists():
        return f"no icon {icon}"
    for pl in m["payload"]:
        if pl["package"] not in goo_packages():
            return f"payload {pl['package']!r} isn't a GooGet package"
    return None


def check(dirs=None) -> int:
    """Validate every manifest, and that no two items share a name or an app."""
    bad, seen, apps = 0, {}, {}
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
        problem = check_files(path, m)
        for a in [m.get("app", m.get("repack"))[k] for k in ("name", "app") if k in m.get("app", m.get("repack"))] + \
                [st["name"] for st in m.get("stub", [])]:
            if a in apps:
                problem = f"{a} is also {apps[a]}'s"
            apps[a] = path
        if problem:
            print(f"munkipack: {path}: {problem}", file=sys.stderr)
            bad += 1
    print(f"munkipack: {len(seen)} manifest(s) ok" + (f", {bad} bad" if bad else ""))
    return 1 if bad else 0


def check_staging(d: Path) -> int:
    """Mirroring a directory to crossdock deletes what it lacks and publishes
    what it holds, so it must hold the enabled items, all of them."""
    want = {m["name"] for m in map(load, manifests()) if m["enabled"]}
    bad, have = 0, {}
    for side in sorted(d.glob("*.dmg.pkginfo")):
        dmg = side.with_name(side.name[:-len(".pkginfo")])
        try:
            with open(side, "rb") as f:
                info = plistlib.load(f)
            check_pkginfo(info)
            with open(dmg, "rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            if digest != info.get("installer_item_hash"):
                raise ManifestError(f"{dmg.name} isn't the image it describes")
            if info["name"] in have:
                raise ManifestError(f"{info['name']} is there twice")
            have[info["name"]] = side
        except (OSError, ValueError, ExpatError, ManifestError) as e:
            print(f"munkipack: {side.name}: {e}", file=sys.stderr)
            bad += 1
    # crossdock publishes an image without a sidecar too, for download.
    for dmg in sorted(d.glob("*.dmg")):
        if not dmg.with_name(dmg.name + ".pkginfo").exists():
            print(f"munkipack: {dmg.name} has no sidecar", file=sys.stderr)
            bad += 1
    for name in sorted(want - set(have)):
        print(f"munkipack: {d}: {name} is missing", file=sys.stderr)
    for name in sorted(set(have) - want):
        print(f"munkipack: {d}: {name} isn't enabled", file=sys.stderr)
    bad += len(want ^ set(have))
    print(f"munkipack: {len(have)} item(s) in {d}" + (f", {bad} problem(s)" if bad else ", ready to publish"))
    return 1 if bad else 0


# ----------------------------------------------------------------- pkginfo ----

def size_kb(n_bytes: int) -> int:
    """Munki's unit, rounded up as crossdock does (internal/munki SizeKB)."""
    return (n_bytes + 1023) // 1024


def pkginfo(m: dict, apps: list[dict], version: str, dmg_sha256: str, dmg_size: int) -> dict:
    """The pkginfo sidecar of a disk image.

    apps: what mac-build read from each app in the image: "name" (the .app), "id",
    "short_version", "bundle_version", "min_os", "archs" and "size" (bytes)."""
    installs = []
    for app in apps:
        install = {
            "type": "application",
            "path": f"{DESTINATION}/{app['name']}",
            "CFBundleIdentifier": app["id"],
            "CFBundleName": app["name"][:-len(".app")],
            "CFBundleShortVersionString": app["short_version"],
            "version_comparison_key": "CFBundleShortVersionString",
        }
        if app.get("bundle_version"):
            install["CFBundleVersion"] = app["bundle_version"]
        installs.append(install)
    app = apps[0]
    info = {
        "name": m["name"],
        "display_name": m["display_name"],
        "description": m["description"].strip(),
        "version": version,
        "category": m["category"],
        "installer_type": "copy_from_dmg",
        "items_to_copy": [{
            "source_item": a["name"],
            "destination_path": DESTINATION,
            "user": "root",
            "group": "admin",
            "mode": "go-w",
        } for a in apps],
        "installs": installs,
        "installed_size": size_kb(sum(a["size"] for a in apps)),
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
    if argv[0] == "--list":
        for path in manifests():
            if load(path)["enabled"]:
                print(path.parent.parent.name)
        return 0
    if argv[0] == "--check-staging" and len(argv) == 2:
        return check_staging(Path(argv[1]))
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
