"""Run with py -m unittest test_grm from remaster-tools/assets."""
import struct
import unittest
from unittest.mock import patch

import numpy as np

import lba2data as L


def scripts(track, life):
    return struct.pack("<H", len(track)) + track + struct.pack("<H", len(life)) + life


def zone(kind, grm, x, y, z):
    return struct.pack("<14i2h", x, y, z, 0, 0, 0, grm, *([0] * 7), kind, 42)


class TestGrm(unittest.TestCase):
    def test_room_overlay(self):
        actors = struct.pack("<HI", 2, 1 << 18) + bytes(34 + 6) + scripts(b"track", b"life")
        scene = bytes(62) + scripts(b"hero", b"life") + actors + struct.pack("<IH", 123, 3)
        scene += zone(2, 4, 512, 0, 0) + zone(3, 5, 512, 0, 0) + zone(3, 4, -1, 513, 1537)
        grid = bytes([0, 7]) + bytes(32) + struct.pack("<H", 8192) * 4096 + bytes([1, 0x98, 1, 7])
        overlay = bytes(range(16))
        archives = {
            "SCENE.HQR": {16: scene},
            "LBA_BKG.HQR": {22: grid, 111: bytes([2, 2, 2]) + overlay},
        }
        with patch.object(L, "hqr", side_effect=lambda name: Archive(archives[name])) as hqr:
            with patch.object(L, "bkg_header", return_value={"gri": 20, "grm": 100}):
                with patch.object(L, "cube_table", return_value={15: (0, 2)}), patch.object(L, "library"):
                    base = L.Room(15).cells
                    hqr.assert_called_once_with("LBA_BKG.HQR")
                    changed = L.Room(15, grm=4).cells
                    with self.assertRaisesRegex(ValueError, "GRM 9"):
                        L.Room(15, grm=9)

        self.assertTrue(np.all(base == [1, 7]))
        expected = base.copy()
        expected[3:5, :2, 2:4] = np.frombuffer(overlay, np.uint8).reshape(2, 2, 2, 2)
        np.testing.assert_array_equal(changed, expected)


class Archive:
    def __init__(self, entries):
        self.entry = entries.__getitem__
