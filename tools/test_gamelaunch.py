"""gamelaunch, on Linux and macOS: the overlay, native games, and (on macOS) the
environment it gives an app bundle's Wine."""
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "gamelaunch" / "gamelaunch"
MAC = sys.platform == "darwin"
BASH = "/bin/bash" if MAC else "bash"       # 3.2 there
PRINT = '#!/bin/bash\necho "ran: ${0##*/}"; echo "cwd: $PWD"; printf "arg: %s\\n" "$@"; env\n'


class Game(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="game launch ")      # spaces, as in an app's path
        self.root = Path(os.path.realpath(self.tmp.name))
        self.home, self.conf, self.game = (self.root / n for n in ("home", "conf", "game"))
        for d in (self.home, self.conf, self.game / "data" / "deep"):
            d.mkdir(parents=True)
        self.exe = self.game / "play"
        self.program(self.exe)
        (self.game / "data" / "a.pak").write_text("a")
        (self.game / "data" / "deep" / ".hidden").write_text("h")
        (self.game / "data" / "name with spaces").write_text("s")
        (self.game / "settings.ini").write_text("shipped")
        self.data = (self.home / "Library/Application Support" if MAC else self.home / ".local/share")

    def tearDown(self):
        self.tmp.cleanup()

    def program(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(PRINT)
        path.chmod(0o755)

    def launch(self, conf: str, *args, env=None, check=True) -> str:
        (self.conf / "test.conf").write_text(f"GAME_NAME='Test Game'\nGAME_DIR='{self.game}'\n{conf}\n")
        e = {"HOME": str(self.home), "PATH": os.environ["PATH"], "GAMELAUNCH_CONF_DIR": str(self.conf), "USER": "player"}
        r = subprocess.run([BASH, str(SCRIPT), *(args or ["test"])], capture_output=True, text=True, env={**e, **(env or {})})
        if check:
            self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout + r.stderr


@unittest.skipUnless(platform.machine() in ("x86_64", "AMD64") or MAC, "Linux needs an emulator elsewhere")
class Native(Game):
    def test_runs_with_arguments_and_variants(self):
        conf = "GAME_TYPE=native\nGAME_EXE=play\nGAME_ARGS=(-x 'two words')\nVARIANTS=('v|data/other|-y|Other')\nNATIVE_ENV=(GL_TEST=yes)"
        out = self.launch(conf, "test", "extra")
        for line in ("ran: play", f"cwd: {self.game}", "arg: -x", "arg: two words", "arg: extra", "GL_TEST=yes"):
            self.assertIn(line + "\n", out)
        self.program(self.game / "data" / "other")
        out = self.launch(conf, "test", "-v")
        self.assertIn("ran: other\n", out)
        self.assertIn("arg: -y\n", out)
        self.assertIn(f"cwd: {self.game}/data\n", out)

    def test_exe_dir(self):
        self.program(self.root / "engine dir" / "engine")
        out = self.launch(f"GAME_TYPE=native\nGAME_EXE=engine\nEXE_DIR='{self.root}/engine dir'")
        self.assertIn("ran: engine\n", out)
        self.assertIn(f"cwd: {self.game}\n", out)

    def test_overlay(self):
        conf = "GAME_TYPE=native\nGAME_EXE=play\nWRITABLE=1\nWRITABLE_COPY=(settings.ini)"
        ov = self.data / "gamelaunch/test/game"
        self.assertIn(f"cwd: {ov}\n", self.launch(conf))
        for rel in ("data/a.pak", "data/deep/.hidden", "data/name with spaces"):
            self.assertTrue((ov / rel).is_symlink(), rel)
            self.assertEqual((ov / rel).resolve(), self.game / rel)
        self.assertFalse((ov / "data").is_symlink() or (ov / "settings.ini").is_symlink())
        # The player's own files and changes stay when the game is updated.
        (ov / "settings.ini").write_text("mine")
        (ov / "data" / "save").write_text("save")
        (self.game / "data" / "a.pak").unlink()
        (self.game / "data" / "b.pak").write_text("b")
        (self.game / ".gamelaunch-stamp").write_text("2")
        self.launch(conf)
        self.assertFalse(os.path.lexists(ov / "data/a.pak"), "a link to nothing")
        self.assertTrue((ov / "data/b.pak").is_symlink())
        self.assertEqual((ov / "settings.ini").read_text(), "mine")
        self.assertEqual((ov / "data/save").read_text(), "save")
        self.assertEqual((self.game / "settings.ini").read_text(), "shipped")

    def test_overlay_of_many_files(self):
        for i in range(1200):
            (self.game / "data" / f"{i}.pk3").write_text("")
        self.launch("GAME_TYPE=native\nGAME_EXE=play\nWRITABLE=1")
        self.assertEqual(len(list((self.data / "gamelaunch/test/game/data").glob("*.pk3"))), 1200)

    def test_overlay_dir(self):
        where = self.home / "Engine Data"
        out = self.launch(f"GAME_TYPE=native\nGAME_EXE=play\nWRITABLE=1\nOVERLAY_DIR='{where}'")
        self.assertIn(f"cwd: {where}\n", out)
        self.assertTrue((where / "data/a.pak").is_symlink())

    def test_goldberg_name(self):
        (self.game / "steam_settings").mkdir()
        self.launch("GAME_TYPE=native\nGAME_EXE=play")
        ini = self.data / "GSE Saves/settings/configs.user.ini"
        host = re.sub(r"[^a-z0-9._-]", "", platform.node().split(".")[0].lower())[:32]
        if host and not host.startswith("localhost") and host != "archiso":
            self.assertIn(f"account_name={host}", ini.read_text())

    def test_settings_defaults(self):
        f = self.data / "Game/settings.txt"
        f.parent.mkdir(parents=True)
        f.write_text("PORT = 1\nOTHER = 2\n")
        f.chmod(0o640)
        self.launch("GAME_TYPE=native\nGAME_EXE=play\nSETTINGS_DEFAULTS=('@data/Game/settings.txt|^PORT = 4560|PORT = 4560|')")
        self.assertEqual(f.read_text(), "PORT = 4560\nOTHER = 2\n")
        self.assertEqual(f.stat().st_mode & 0o777, 0o640)


@unittest.skipUnless(MAC, "app bundles are for macOS")
class Bundle(Game):
    def setUp(self):
        super().setUp()
        self.bundle = self.root / "Test Game.app"
        c = self.bundle / "Contents"
        (c / "Resources").mkdir(parents=True)
        self.conf = c / "Resources/gamelaunch"
        self.conf.mkdir()
        shutil.move(self.game, c / "Resources/game")
        self.game = c / "Resources/game"
        for p in ("wine", "wineserver"):
            self.program(c / "SharedSupport/wine/bin" / p)
        (c / "SharedSupport/wine/version").write_text("wine sikarugir 11.0 (revision 1)\n")
        (self.game / "game.exe").write_text("")

    def launch(self, conf, *args, env=None, check=True):
        # The Linux package's directory, which a bundle doesn't have.
        conf = "GAME_DIR=/opt/test\n" + conf
        return super().launch(conf, *args, env={"GAMELAUNCH_CONF_DIR": "", "GAMELAUNCH_BUNDLE": str(self.bundle), **(env or {})},
                              check=check)

    def test_native(self):
        self.program(self.bundle / "Contents/MacOS/engine")
        out = self.launch("GAME_TYPE=native\nGAME_EXE=engine\nEXE_DIR=$GAMELAUNCH_BUNDLE/Contents/MacOS")
        self.assertIn("ran: engine\n", out)
        self.assertIn(f"cwd: {self.game}\n", out)

    def wine(self, conf="", **env):
        out = self.launch("GAME_TYPE=wine\nGAME_EXE=game.exe\nGAME_ARGS=(-console)\n" + conf, env=env)
        ran = out[out.rindex("ran: wine\n"):]
        self.assertIn(f"arg: {self.game}/game.exe\narg: -console\n", ran)
        return dict(l.split("=", 1) for l in ran.splitlines() if "=" in l), out

    def test_wine(self):
        e, out = self.wine(WINEDLLPATH_OTHER="/elsewhere", CX_BOTTLE="other")
        c = f"{self.bundle}/Contents"
        self.assertIn("setting up Wine prefix", out)
        self.assertEqual(e["WINEPREFIX"], f"{self.data}/gamelaunch/test/prefix-sikarugir-11.0-revision-1")
        self.assertEqual(e["CX_ROOT"], f"{c}/SharedSupport/wine")
        self.assertEqual(e["WINEDLLPATH_PREPEND"], f"{c}/SharedSupport/renderer/dxmt/wine")
        self.assertEqual(e["WINEDLLPATH_D9VK"], f"{c}/SharedSupport/renderer/d9vk/wine")
        self.assertEqual(e["VK_DRIVER_FILES"], f"{c}/Resources/vulkan/icd.d/kosmickrisp_mesa_icd.json")
        for k in ("WINEDLLPATH_OTHER", "CX_BOTTLE", "CX_D3DMETALPATH", "WINEDLLPATH_DXVK"):
            self.assertNotIn(k, e)
        _, out = self.wine()
        self.assertNotIn("setting up Wine prefix", out)

    def test_wine_options(self):
        r = f"{self.bundle}/Contents/SharedSupport/renderer"
        e, _ = self.wine("MAC_SIKARUGIR=(D3DMETAL=1 METAL_HUD=1 CNC_DDRAW=0)")
        self.assertEqual((e["WINEDLLPATH_PREPEND"], e["CX_D3DMETALPATH"], e["MTL_HUD_ENABLED"]), (f"{r}/d3dmetal/wine", f"{r}/d3dmetal", "1"))
        self.assertNotIn("WINEDLLPATH_CNCD", e)
        e, _ = self.wine("MAC_SIKARUGIR=(DXVK=1 MOLTENVK=1)")
        self.assertEqual((e["WINEDLLPATH_PREPEND"], e["WINEDLLPATH_DXVK"]), (f"{r}/dxvk/wine", f"{r}/dxvk3/wine"))
        self.assertNotIn("WINEDLLPATH_D9VK", e)
        self.assertTrue(e["VK_DRIVER_FILES"].endswith("/MoltenVK_icd.json"))

    def test_xlln_comes_with_the_game_files(self):
        (self.game / "XLiveLessNess").mkdir()
        (self.game / "XLiveLessNess/xlln.ini").write_text("shipped")
        out = self.launch("GAME_TYPE=wine\nGAME_EXE=game.exe\nXLLN=1")
        self.assertIn("WINEDLLOVERRIDES=xlive=n\n", out)
        ini = self.data / "gamelaunch/test/game/XLiveLessNess/xlln.ini"
        self.assertTrue(ini.is_file() and not ini.is_symlink())

    def test_saves_stay_out_of_the_prefix(self):
        prefix = self.data / "gamelaunch/test/prefix-sikarugir-11.0-revision-1"
        low = prefix / "drive_c/users/player/AppData/LocalLow"
        low.mkdir(parents=True)
        (low / "save").write_text("save")
        docs = self.home / "Documents"
        docs.mkdir()
        (prefix / "drive_c/users/player/Documents").symlink_to(docs)
        self.wine()
        ud = self.data / "gamelaunch/test/userdata"
        self.assertEqual(low.resolve(), ud / "AppData/LocalLow")
        self.assertEqual((ud / "AppData/LocalLow/save").read_text(), "save")
        # Not the player's ~/Documents, which macOS guards.
        self.assertEqual((prefix / "drive_c/users/player/Documents").resolve(), ud / "Documents")

    def test_moved_app(self):
        conf = "GAME_TYPE=wine\nGAME_EXE=game.exe\nWRITABLE=1"
        self.launch(conf)
        link = self.data / "gamelaunch/test/game/data/a.pak"
        self.assertEqual(link.resolve(), self.game / "data/a.pak")
        moved = self.root / "Moved Game.app"
        self.bundle.rename(moved)
        self.bundle, self.conf = moved, moved / "Contents/Resources/gamelaunch"
        self.launch(conf)
        self.assertEqual(link.resolve(), moved / "Contents/Resources/game/data/a.pak")

    def test_needs_its_bundle(self):
        out = self.launch("GAME_TYPE=wine\nGAME_EXE=game.exe", env={"GAMELAUNCH_BUNDLE": "/nonexistent.app"}, check=False)
        self.assertNotIn("ran: wine", out)


if __name__ == "__main__":
    unittest.main()
