"""Packing tests with a synthetic bake and grid."""

import contextlib
import io
import runpy
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image


SCRIPT = Path(__file__).with_name("pack_room.py")


class PathsPackTest(unittest.TestCase):
    def run_packer(self, *args):
        data = ModuleType("lba2data")
        data.Room = lambda cube, grm: SimpleNamespace(cells=np.array([cube], dtype="<u4"))
        data.palette = lambda: np.zeros((256, 3), dtype=np.uint8)
        with patch.dict(sys.modules, {"lba2data": data}), patch.object(sys, "path", sys.path.copy()), \
                patch.object(sys, "argv", [str(SCRIPT), *args]), patch.object(sys, "dont_write_bytecode", True):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                runpy.run_path(str(SCRIPT), run_name="__main__")

    def test_paths_use_the_same_grid_and_format_as_the_room(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = Image.new("RGBA", (3, 1), (80, 60, 40, 255))
            image.putpixel((2, 0), (0, 0, 0, 0))
            image.save(root / "colour.png")
            np.savez(root / "depth.npz", xz=np.array([[512, 520, np.nan]]), window=[0, 0, 3, 1], scale=1)
            args = ("--cube", "26", "--baked", tmp, "--out", tmp)
            self.run_packer(*args)
            self.run_packer(*args, "--paths")
            room = (root / "room_026.hdp").read_bytes()
            paths = (root / "room_026_paths.hdp").read_bytes()
            self.assertEqual(paths, room)
            self.assertEqual(struct.unpack_from("<4sI", paths), (b"LBHD", 2))
            tex_w, tex_h = struct.unpack_from("<2I", paths, 48)
            depth_offset = 56 + tex_w * tex_h * 4
            self.assertEqual(struct.unpack_from("<3H", paths, depth_offset), (512, 520, 0))

    def test_paths_require_room_26(self):
        for args in (("--cube", "25"), ("--cube", "26", "--sprite", "422"),
                     ("--cube", "26", "--grm", "1")):
            with self.subTest(args=args), self.assertRaises(SystemExit) as result:
                self.run_packer(*args, "--paths")
            self.assertEqual(result.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
