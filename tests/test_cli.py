import os
import subprocess
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from vimcommander import __version__
from vimcommander.app import USAGE, info_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CommandLineTest(unittest.TestCase):
    def test_info_text(self):
        self.assertIsNone(info_text([]))
        self.assertIsNone(info_text(["/tmp", "/home"]))
        for option in ("-h", "--help"):
            self.assertEqual(info_text([option]), USAGE)
        for option in ("-V", "--version"):
            self.assertEqual(info_text(["/tmp", option]), f"VimCommander {__version__}")

    def test_prints_and_exits(self):
        for option, text in (("--version", f"VimCommander {__version__}"), ("--help", USAGE)):
            p = subprocess.run([sys.executable, "main.py", option], cwd=ROOT, timeout=60,
                               capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stdout.strip()), (0, text))


if __name__ == "__main__":
    unittest.main()
