import unittest

from vimcommander import flash
from vimcommander.vim import KeyEngine


NAMES = {1: "main.py", 2: "Makefile", 3: "notes.md", 4: "data.csv", 5: "README.md"}


class FlashTest(unittest.TestCase):
    def test_find_smartcase(self):
        self.assertEqual(flash.find(NAMES, "ma"), [1, 2])
        self.assertEqual(flash.find(NAMES, "Ma"), [2])  # a capital: case matters
        self.assertEqual(flash.find(NAMES, ".md"), [3, 5])
        self.assertEqual(flash.find(NAMES, ""), [])

    def test_labels_skip_letters_that_continue(self):
        labels = flash.labels(NAMES, "ma", [1, 2], cursor=2)
        self.assertEqual(labels["a"], 2)  # nearest the cursor first
        self.assertNotIn("i", labels)  # "mai…" could go on: never a label
        self.assertNotIn("k", labels)  # "Mak…"

    def test_jump(self):
        jump = flash.Jump(NAMES, cursor=1)
        self.assertIs(jump.key("q"), False)  # nothing matches: dropped
        self.assertEqual(jump.typed, "")
        self.assertIs(jump.key("m"), True)
        label = next(k for k, row in jump.labels.items() if row == 3)
        self.assertEqual(jump.key(label), 3)  # a label: the row
        jump.back()
        self.assertEqual((jump.typed, jump.rows), ("", []))

    def test_key(self):
        a = KeyEngine().feed("s")
        self.assertEqual(a.name, "flash")


if __name__ == "__main__":
    unittest.main()
