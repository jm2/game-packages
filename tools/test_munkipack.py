#!/usr/bin/env python3
"""Tests for tools/munkipack.py and the Munki part of tools/promote.

    python3 -m unittest discover -s tools -p 'test_*.py'
"""
import hashlib
import os, plistlib, subprocess, sys, tempfile, textwrap, unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import munkipack  # noqa: E402

SHA = "0" * 64
MANIFEST = textwrap.dedent(f'''\
    name = "bugdom"
    display_name = "Bugdom"
    version = "1.3.4"
    release = 1
    description = "Save Bugdom."
    developer = "Pangea Software"

    [[source]]
    name = "Bugdom-1.3.4-mac.dmg"
    url = "https://example.invalid/Bugdom-1.3.4-mac.dmg"
    sha256 = "{SHA}"

    [repack]
    source = "Bugdom-1.3.4-mac.dmg"
    app = "Bugdom.app"
    ''')
APP = {"name": "Bugdom.app", "id": "io.jor.bugdom", "short_version": "1.3.4", "bundle_version": "1.3.4",
       "min_os": "10.13", "archs": ["x86_64", "arm64"], "size": 70_000_000}


class Versions(unittest.TestCase):
    # crossdock's internal/munki TestCompareVersions cases, so both agree.
    CASES = [
        ("1.0", "1.0", 0), ("1.0", "1.0.0", 0), ("1", "1.0.0.0", 0), ("1..2", "1.2", 0),
        ("1.01", "1.1", 0), ("1.9", "1.10", -1), ("2", "10", -1), ("10.0", "9.9.9", 1),
        ("1.0", "1.0.1", -1), ("1.0a", "1.0.1", 1), ("1.0b1", "1.0b2", -1),
        ("1.27.16986367.2", "1.27.16986367.10", -1), ("1.27.16986367.9", "1.27.16986368.1", -1),
        ("1.27.16986367", "1.27.16986367.1", -1), ("B", "a", -1),
    ]

    def test_compare_matches_crossdock(self):
        for a, b, want in self.CASES:
            self.assertEqual(munkipack.munki_compare(a, b), want, (a, b))
            self.assertEqual(munkipack.munki_compare(b, a), -want, (b, a))

    def test_munki_version(self):
        self.assertEqual(munkipack.munki_version("1.3.4", 1), "1.3.4.1")
        self.assertEqual(munkipack.munki_version("1.0o", 2), "1.0.15.2")
        self.assertEqual(munkipack.munki_version("1.27.b16986367", 1), "1.27.16986367.1")
        self.assertEqual(munkipack.munki_version("2026.10.14", 3), "2026.10.14.3")
        with self.assertRaises(munkipack.ManifestError):
            munkipack.munki_version("-.-", 1)
        with self.assertRaises(munkipack.ManifestError):
            munkipack.munki_version("1.0", 0)

    def test_bumps_sort_higher(self):
        v = munkipack.munki_version
        for old, new in [(v("1.3.4", 1), v("1.3.4", 2)),     # release bump
                         (v("1.3.4", 9), v("1.3.5", 1)),     # upstream bump resets release
                         (v("1.3.4", 9), v("1.4", 1)),       # shorter version
                         (v("1.27.b16986367", 4), v("1.27.b16986368", 1))]:  # new Steam build
            self.assertEqual(munkipack.munki_compare(old, new), -1, (old, new))


class Manifests(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "munki.toml"
            p.write_text(text)
            return munkipack.load(p)

    def test_valid(self):
        m = self.load(MANIFEST)
        self.assertEqual(m["category"], "Games")
        self.assertEqual(m["repack"]["app"], "Bugdom.app")

    def test_rejects(self):
        bad = {
            "unknown key": MANIFEST + 'colour = "red"\n',
            "script": MANIFEST.replace('developer = "Pangea Software"', 'postinstall_script = "rm -rf /"'),
            "short sha": MANIFEST.replace(SHA, "abc"),
            "http": MANIFEST.replace("https://", "http://"),
            "bad name": MANIFEST.replace('name = "bugdom"', 'name = "bug dom"'),
            "dmg name": MANIFEST.replace('name = "bugdom"', 'name = "bugdom.dmg"'),
            "unknown source": MANIFEST.replace('source = "Bugdom-1.3.4-mac.dmg"', 'source = "other.dmg"'),
            "nested app": MANIFEST.replace('app = "Bugdom.app"', 'app = "Games/Bugdom.app"'),
            "no repack": MANIFEST.split("[repack]")[0],
            "release 0": MANIFEST.replace("release = 1", "release = 0"),
            "release true": MANIFEST.replace("release = 1", "release = true"),
        }
        for why, text in bad.items():
            with self.assertRaises(munkipack.ManifestError, msg=why):
                self.load(text)

    def test_repo_manifests(self):
        self.assertEqual(munkipack.check(), 0)


APP_MANIFEST = '''
name = "quake3"
display_name = "Quake III Arena"
version = "1.32"
description = "d"
[[source]]
name = "engine.dmg"
url = "https://example.invalid/engine.dmg"
sha256 = "%s"
[app]
name = "Quake III Arena.app"
id = "quake3"
base = "Quake3e.app"
[[payload]]
package = "quake3-data-gog"
[[stub]]
name = "Quake III Team Arena.app"
variant = "ta"
''' % ("ab" * 32)
WINE_MANIFEST = '''
name = "tf2"
display_name = "Team Fortress 2"
description = "d"
enabled = false
[app]
name = "Team Fortress 2.app"
id = "tf2"
icon = "tf2.png"
[[payload]]
package = "tf2-steam"
[wine]
runtime = "2026.11"
settings = ["D3DMETAL=1"]
'''


class Apps(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "munki.toml"
            p.write_text(text)
            return munkipack.load(p)

    def test_accepts(self):
        m = self.load(APP_MANIFEST)
        self.assertTrue(m["enabled"])
        self.assertEqual(m["payload"][0]["exclude"], [])
        m = self.load(WINE_MANIFEST)
        self.assertFalse(m["enabled"])
        self.assertNotIn("version", m)

    def test_rejects(self):
        bad = {
            "colon in the app": APP_MANIFEST.replace("Quake III Arena.app", "Quake: III.app"),
            "slash in the app": APP_MANIFEST.replace("Quake III Arena.app", "Split/Second.app"),
            "both kinds": APP_MANIFEST + '[repack]\nsource = "engine.dmg"\napp = "A.app"\n',
            "base and wine": APP_MANIFEST + '[wine]\nruntime = "2026.11"\n',
            "no base, no wine": APP_MANIFEST.replace('base = "Quake3e.app"\n', ""),
            "stub with the app's name": APP_MANIFEST.replace("Quake III Team Arena.app", "Quake III Arena.app"),
            "payload outside": APP_MANIFEST.replace('package = "quake3-data-gog"', 'package = "quake3-data-gog"\nto = "../x"'),
            "wine with a version": WINE_MANIFEST.replace('name = "tf2"\n', 'name = "tf2"\nversion = "1"\n', 1),
            "wine without an icon": WINE_MANIFEST.replace('icon = "tf2.png"\n', ""),
            "wine without a payload": WINE_MANIFEST.replace('[[payload]]\npackage = "tf2-steam"\n', ""),
            "unknown runtime": WINE_MANIFEST.replace("2026.11", "2000.01"),
            "bad setting": WINE_MANIFEST.replace("D3DMETAL=1", "D3DMETAL=1; rm"),
            "script": WINE_MANIFEST + 'postinstall_script = "x"\n',
        }
        for why, text in bad.items():
            with self.assertRaises(munkipack.ManifestError, msg=why):
                self.load(text)

    def test_staging(self):
        want = [munkipack.load(p)["name"] for p in munkipack.manifests() if munkipack.load(p)["enabled"]]
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            for name in want + ["not-in-the-repo"]:
                (d / f"{name}.dmg").write_bytes(name.encode())
                info = munkipack.pkginfo(dict(self.load(APP_MANIFEST), name=name), [APP], "1", hashlib.sha256(name.encode()).hexdigest(), 1)
                munkipack.write_pkginfo(info, d / f"{name}.dmg.pkginfo")
            self.assertEqual(munkipack.check_staging(d), 1, "not enabled")
            (d / "not-in-the-repo.dmg.pkginfo").unlink()
            self.assertEqual(munkipack.check_staging(d), 1, "an image without a sidecar")
            (d / "not-in-the-repo.dmg").unlink()
            self.assertEqual(munkipack.check_staging(d), 0)
            (d / f"{want[0]}.dmg").write_bytes(b"another image")
            self.assertEqual(munkipack.check_staging(d), 1, "not the image described")
            (d / f"{want[0]}.dmg.pkginfo").unlink()
            self.assertEqual(munkipack.check_staging(d), 1, "lost its sidecar")
            (d / f"{want[0]}.dmg").unlink()
            self.assertEqual(munkipack.check_staging(d), 0, "some of the items are enough")
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(munkipack.check_staging(Path(d)), 1, "empty")

    def test_pkginfo_lists_every_app(self):
        m = self.load(APP_MANIFEST)
        other = dict(APP, name="Quake III Team Arena.app", id="other")
        info = munkipack.pkginfo(m, [APP, other], "1.32.1", "ab" * 32, 1)
        self.assertEqual([i["source_item"] for i in info["items_to_copy"]], [APP["name"], other["name"]])
        self.assertEqual([i["CFBundleIdentifier"] for i in info["installs"]], [APP["id"], "other"])
        self.assertEqual(info["installed_size"], munkipack.size_kb(2 * APP["size"]))
        self.assertEqual(info["version"], "1.32.1")


class Pkginfo(unittest.TestCase):
    def setUp(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "munki.toml"
            p.write_text(MANIFEST)
            self.m = munkipack.load(p)

    def test_fields(self):
        info = munkipack.pkginfo(self.m, [APP], "1.3.4.1", "ab" * 32, 56_385_078)
        self.assertEqual(info["version"], "1.3.4.1")
        self.assertEqual(info["installer_type"], "copy_from_dmg")
        self.assertEqual(info["items_to_copy"][0]["source_item"], "Bugdom.app")
        self.assertEqual(info["items_to_copy"][0]["destination_path"], "/Applications/Games")
        self.assertEqual(info["installs"][0]["path"], "/Applications/Games/Bugdom.app")
        self.assertEqual(info["installs"][0]["CFBundleShortVersionString"], "1.3.4")
        self.assertEqual(info["installed_size"], 68360)          # 70,000,000 bytes, KB rounded up
        self.assertEqual(info["installer_item_size"], 55064)     # what crossdock's SizeKB gives
        self.assertEqual(info["supported_architectures"], ["arm64", "x86_64"])
        self.assertEqual(info["minimum_os_version"], "10.13")
        self.assertNotIn("catalogs", info)                       # crossdock assigns the repo's
        self.assertFalse([k for k in info if k.endswith("_script")])

    def test_min_os_override(self):
        self.m["min_os"] = "26.0"
        self.assertEqual(munkipack.pkginfo(self.m, [APP], "1.3.4.1", SHA, 1)["minimum_os_version"], "26.0")

    def test_check_pkginfo(self):
        info = munkipack.pkginfo(self.m, [APP], "1.3.4.1", SHA, 1)
        self.assertEqual(munkipack.check_pkginfo(info), [])
        for k, v in [("PackageURL", "http://x"), ("installer_type", "nopkg"), ("installed_size", 0),
                     ("preinstall_script", "#!/bin/sh"), ("items_to_copy", [{"source_item": "/abs"}])]:
            bad = dict(info, **{k: v})
            with self.assertRaises(munkipack.ManifestError, msg=k):
                munkipack.check_pkginfo(bad)
        self.assertTrue(munkipack.check_pkginfo({k: v for k, v in info.items() if k != "installs"}))

    def test_reproducible(self):
        info = munkipack.pkginfo(self.m, [APP], "1.3.4.1", SHA, 1)
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            munkipack.write_pkginfo(info, a)
            munkipack.write_pkginfo(dict(reversed(list(info.items()))), b)
            self.assertEqual(a.read_bytes(), b.read_bytes())


class Promote(unittest.TestCase):
    """tools/promote: Munki images bring their sidecars; other formats as before."""

    def run_promote(self, dest, *files):
        return subprocess.run([sys.executable, str(TOOLS / "promote"), str(dest), *map(str, files)],
                              capture_output=True, text=True)

    def item(self, d: Path, stem: str, name: str, icon=True) -> Path:
        dmg = d / f"{stem}.dmg"
        dmg.write_bytes(stem.encode())
        with open(d / f"{stem}.dmg.pkginfo", "wb") as f:
            plistlib.dump({"name": name, "version": stem}, f)
        if icon:
            (d / f"{stem}.dmg.png").write_bytes(b"png")
        return dmg

    def test_dmg_with_sidecars_replaces_older(self):
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as dest:
            src, dest = Path(src), Path(dest)
            old = self.item(src, "bugdom-1.3.4.1", "bugdom")
            other = self.item(src, "nanosaur-1.4.4.1", "nanosaur", icon=False)
            self.assertEqual(self.run_promote(dest, old, other).returncode, 0)
            (dest / "stray.dmg").write_bytes(b"download only")
            (dest / "list.dmg").write_bytes(b"a sidecar that isn't a dictionary")
            (dest / "list.dmg.pkginfo").write_bytes(plistlib.dumps(["bugdom"]))
            new = self.item(src, "bugdom-1.3.4.2", "bugdom")
            r = self.run_promote(dest, new)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(sorted(p.name for p in dest.iterdir()), [
                "bugdom-1.3.4.2.dmg", "bugdom-1.3.4.2.dmg.pkginfo", "bugdom-1.3.4.2.dmg.png",
                "list.dmg", "list.dmg.pkginfo",
                "nanosaur-1.4.4.1.dmg", "nanosaur-1.4.4.1.dmg.pkginfo", "stray.dmg"])
            for p in dest.iterdir():
                if not p.name.startswith(("stray", "list")):
                    self.assertEqual(p.stat().st_mode & 0o777, 0o664, p.name)

    def test_refusals(self):
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as dest:
            src = Path(src)
            dmg = self.item(src, "bugdom-1.3.4.1", "bugdom")
            self.assertNotEqual(self.run_promote(dest, src / "bugdom-1.3.4.1.dmg.pkginfo").returncode, 0)
            (src / "bugdom-1.3.4.1.dmg.pkginfo").unlink()
            self.assertNotEqual(self.run_promote(dest, dmg).returncode, 0)
            self.assertEqual(os.listdir(dest), [])

    def test_rpm_unchanged(self):
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as dest:
            src, dest = Path(src), Path(dest)
            for n in ("quake3e-2026.10.14-1.x86_64.rpm", "quake3e-2026.10.14-2.x86_64.rpm"):
                (src / n).write_bytes(n.encode())
                self.assertEqual(self.run_promote(dest, src / n).returncode, 0)
            self.assertEqual(os.listdir(dest), ["quake3e-2026.10.14-2.x86_64.rpm"])


if __name__ == "__main__":
    unittest.main()
