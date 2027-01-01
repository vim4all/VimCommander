import json
import os
import tempfile
import unittest
from unittest import mock

from vimcommander import config
from vimcommander import bar
from vimcommander.bar import MAC, WINDOWS, expand_args, split_command
from vimcommander.vim import NORMAL, VISUAL, KeyEngine, user_bindings


class UserBindingsTest(unittest.TestCase):
    def engine(self, user):
        bindings, arg_bindings = user_bindings(user)
        return KeyEngine(bindings, arg_bindings)

    def test_add_and_override(self):
        engine = self.engine({"normal": {"Q": "edit", "j": "up"}})
        self.assertEqual(engine.feed("Q").name, "edit")
        self.assertEqual(engine.feed("j").name, "up")

    def test_colon_value_runs_a_command(self):
        engine = self.engine({"normal": {"gd": ":cd ~/Downloads"}})
        engine.feed("g")
        action = engine.feed("d")
        self.assertEqual((action.name, action.arg), ("ex", "cd ~/Downloads"))

    def test_empty_value_unbinds(self):
        bindings, arg_bindings = user_bindings({"normal": {"dd": "", "m": ""}, "visual": {"y": ""}})
        self.assertNotIn("dd", bindings[NORMAL])
        self.assertNotIn("m", arg_bindings[NORMAL])
        self.assertNotIn("y", bindings[VISUAL])

    def test_defaults_untouched(self):
        user_bindings({"normal": {"j": "up"}})
        self.assertEqual(KeyEngine().feed("j").name, "down")


class CommandTest(unittest.TestCase):
    ctx = {"cwd": "/here", "other": "/there", "current": "/here/a.txt", "selected": []}

    def test_list_is_taken_as_split(self):
        self.assertEqual(split_command(["C:/x y/app.exe", "%f"]), ["C:/x y/app.exe", "%f"])

    @unittest.skipIf(WINDOWS, "POSIX quoting")
    def test_quoted_program(self):
        self.assertEqual(split_command('"/opt/my app/run" -n %f'), ["/opt/my app/run", "-n", "%f"])

    def test_placeholders(self):
        self.assertEqual(expand_args("%d %o %f %s", self.ctx, ["/x", "/y"]),
                         ["/here", "/there", "/here/a.txt", "/x", "/y"])


class ConfigFileTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "config.json")
        os.environ["VIMCOMMANDER_CONFIG"] = self.path

    def tearDown(self):
        del os.environ["VIMCOMMANDER_CONFIG"]
        self.dir.cleanup()

    def test_missing_file_is_empty(self):
        self.assertEqual(config.load(), {})

    def test_bad_json_raises(self):
        with open(self.path, "w") as f:
            f.write('{"show_hidden": true,}')
        with self.assertRaises(config.ConfigError):
            config.load()

    def test_defaults_merge_one_level(self):
        merged = config.with_defaults({"window": {"width": 1400}, "marks": {"a": ["/", ""]}})
        self.assertEqual(merged["window"]["width"], 1400)
        self.assertEqual(merged["window"]["height"], config.DEFAULTS["window"]["height"])
        self.assertEqual(merged["marks"], {"a": ["/", ""]})
        self.assertEqual(config.DEFAULTS["window"]["width"], 1100)  # defaults not mutated

    def test_save_round_trip(self):
        config.save({"a": "ü"})
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"a": "ü"})

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def test_backups(self):
        config.save({"theme": "mine"})  # nothing to copy yet
        self.assertEqual(config.backups(), [])
        config.save({"theme": "second"})  # the first file is kept before it is replaced
        [first] = config.backups()
        self.assertEqual(self.read(first), {"theme": "mine"})
        config.save({"theme": "third"})  # within the hour: no new copy
        self.assertEqual(config.backups(), [first])
        old = os.path.getmtime(first) - config.BACKUP_EVERY - 1
        os.utime(first, (old, old))
        config.save({"theme": "fourth"})  # an hour later: one more, newest first
        self.assertEqual(len(config.backups()), 2)
        self.assertEqual(self.read(config.backups()[0]), {"theme": "third"})
        self.assertEqual(os.path.dirname(first), os.path.join(self.dir.name, "config-backups"))

    def test_backup_skips_unchanged_and_prunes(self):
        config.save({"a": 1})
        self.assertIsNotNone(config.back_up(force=True))
        self.assertIsNone(config.back_up(force=True))  # the same as the newest copy
        for i in range(config.BACKUP_KEEP + 3):
            config.save({"a": i + 2})
            config.back_up(force=True)
        self.assertEqual(len(config.backups()), config.BACKUP_KEEP)
        self.assertEqual(self.read(config.backups()[0])["a"], config.BACKUP_KEEP + 4)

    def test_restore(self):
        config.save({"theme": "catppuccin-mocha", "relativenumber": True})
        good = config.back_up(force=True)
        config.save({"theme": ""})  # lost
        config.restore(good)
        self.assertEqual(config.load(), {"theme": "catppuccin-mocha", "relativenumber": True})
        self.assertEqual(self.read(config.backups()[0]), {"theme": ""})  # the replaced one is kept
        broken = os.path.join(self.dir.name, "config-backups", "config-broken.json")
        with open(broken, "w") as f:
            f.write("{oops")
        with self.assertRaises(ValueError):
            config.restore(broken)
        self.assertEqual(config.load()["theme"], "catppuccin-mocha")  # untouched


if __name__ == "__main__":
    unittest.main()


class ConfigPathTest(unittest.TestCase):
    """Where a packaged build keeps its settings."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.app = os.path.join(self.root, "VimCommander")
        os.mkdir(self.app)

    def path(self):
        env = {k: v for k, v in os.environ.items() if k != "VIMCOMMANDER_CONFIG"}
        with (mock.patch.dict(os.environ, env, clear=True),
              mock.patch.object(config.sys, "frozen", True, create=True),
              mock.patch.object(config.sys, "executable", os.path.join(self.app, "VimCommander.exe"))):
            return config.config_path()

    def test_portable_build_keeps_them_next_to_the_exe(self):
        self.assertEqual(self.path(), os.path.join(self.app, "config.json"))

    def test_winget_build_keeps_them_outside_its_folder(self):
        # winget replaces the folder on an upgrade, so settings in it would be lost
        open(os.path.join(self.root, "vim4all.VimCommander_Microsoft.Winget.Source_8wekyb3d8bbwe.db"), "w").close()
        self.assertFalse(self.path().startswith(self.root), self.path())

    def test_winget_folders(self):
        root = r"C:\Users\me\AppData\Local\Microsoft\WinGet"
        self.assertTrue(config.from_winget(root + r"\Packages\vim4all.VimCommander_x\VimCommander"))
        self.assertTrue(config.from_winget(root + r"\Links"))
        self.assertFalse(config.from_winget(r"C:\Tools\VimCommander"))


@unittest.skipIf(WINDOWS or MAC, "$TERMINAL is only read on Linux and other Unixes")
class DefaultTerminalTest(unittest.TestCase):
    def which(self, *found):
        return mock.patch.object(bar.shutil, "which", side_effect=lambda name: name if name in found else None)

    def test_terminal_env_wins(self):
        with mock.patch.dict(os.environ, {"TERMINAL": "kitty --single-instance"}), \
                self.which("kitty", "x-terminal-emulator"):
            self.assertEqual(bar.default_terminal(), "kitty --single-instance")

    def test_missing_terminal_env_is_ignored(self):
        with mock.patch.dict(os.environ, {"TERMINAL": "nosuchterm"}), self.which("xterm"):
            self.assertEqual(bar.default_terminal(), "xterm")

    def test_detects_without_env(self):
        env = {k: v for k, v in os.environ.items() if k != "TERMINAL"}
        with mock.patch.dict(os.environ, env, clear=True), self.which("konsole", "xterm"):
            self.assertEqual(bar.default_terminal(), "konsole")
