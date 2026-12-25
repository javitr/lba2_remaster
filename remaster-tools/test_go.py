import unittest
from pathlib import Path

import go


class Go(unittest.TestCase):
    def test_places_file(self):
        known = go.places((Path(go.__file__).parent / "places.txt").read_text("utf-8"))
        self.assertEqual(known["faro"][0], 46)
        self.assertEqual(len({v[0] for v in known.values()}), len(known))

    def test_refuses(self):
        for bad in ("a b | 1 | | x", "a | x | | x", "a | 1 | 1 2 | x", "a | 1 | | x\na | 2 | | y"):
            with self.assertRaises(ValueError):
                go.places(bad)

    def test_script(self):
        self.assertEqual(go.script(46, "", go.SUN), "vargame 253 2\ncube 46\n")
        self.assertEqual(go.script(1, "1 2 3 4"), "cube 1\nwait 3\nteleport 1 2 3 4\n")


unittest.main()
