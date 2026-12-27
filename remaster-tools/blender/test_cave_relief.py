"""Run directly to write an 8-bit PGM proof, bank first then block order."""
import unittest
from pathlib import Path

from cave_relief import SHAPES, eyes, folds, sculpt


class ReliefTest(unittest.TestCase):
    def test_range_and_edges(self):
        for kind in SHAPES:
            for i in range(-40, 41):
                for j in range(-32, 33):
                    u, v = i/20, j/20
                    base = folds(u, -1, v)
                    value = sculpt(base, u, v, kind)
                    self.assertTrue(0 <= value <= 1)
                    if abs(i) == 40 or abs(j) == 32:
                        self.assertEqual(value, base)

    def test_sockets(self):
        for kind in SHAPES:
            for u, v, _ in eyes(kind):
                with self.subTest(kind=kind):
                    self.assertLess(sculpt(.5, u, v, kind), .36)

    def test_gaping_mouths(self):
        for kind in (164, 165, 166):
            w, h, lean = SHAPES[kind][:3]
            self.assertLess(sculpt(.5, -.43*w*lean, -.43*h, kind), .08)


def proof():
    kinds = [None, *sorted(SHAPES)]
    width, height = 5*240, 4*200
    pixels = bytearray(width*height)
    for k, kind in enumerate(kinds):
        print(k, kind or "bank")
        for j in range(198):
            for i in range(238):
                u, v = (119-i)/82, (99-j)/82
                f = folds(u, -1, v)
                if kind:
                    f = sculpt(f, u, v, kind)
                pixels[(200*(k//5)+j)*width+240*(k%5)+i] = round(255*f)
    path = Path(__file__).resolve().parents[2]/"remaster-work"/"cave-relief.pgm"
    path.write_bytes(f"P5\n{width} {height}\n255\n".encode()+pixels)
    print(path)


if __name__ == "__main__":
    proof()
    unittest.main()
