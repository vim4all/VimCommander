import unittest
from unittest import mock

from PySide6.QtWidgets import QApplication

from vimcommander import theme


class ThemeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qapp = QApplication.instance() or QApplication([])

    def test_names(self):
        self.assertEqual(theme.resolve("Latte"), "catppuccin-latte")
        self.assertEqual(theme.resolve("frappé"), "catppuccin-frappe")
        self.assertEqual(theme.resolve(""), "")
        self.assertEqual(theme.resolve("nope"), "nope")
        with mock.patch.object(theme, "system_dark", return_value=True):
            self.assertEqual(theme.resolve("auto"), "catppuccin-mocha")
        with mock.patch.object(theme, "system_dark", return_value=False):
            self.assertEqual(theme.resolve("auto"), "catppuccin-latte")

    def test_flavours(self):
        for name, palette in theme.FLAVOURS.items():
            self.assertEqual(set(palette), set(theme.MOCHA), name)
            t = theme.THEMES[name]()
            self.assertEqual(t["colors"]["cursor"], palette["blue"])
            self.assertEqual(len(t["terminal"]), 16)
        # the light flavour's terminal black is dark text, not a light surface
        self.assertEqual(theme.THEMES["catppuccin-latte"]()["terminal"][0], theme.LATTE["subtext1"])

    def test_apply(self):
        try:
            self.assertTrue(theme.apply("macchiato"))
            self.assertFalse(theme.apply("nope"))
        finally:
            theme.apply("")


if __name__ == "__main__":
    unittest.main()
