"""Exercise the renderer's pure flow helpers without loading the engine."""
import subprocess
import sys
import unittest

PROBE = sys.argv.pop(1)


def probe(*values):
    return int(subprocess.check_output([PROBE, *map(str, values)], text=True))


class FlowDotTest(unittest.TestCase):
    def test_the_whole_bank_of_a_fire_is_sparks(self):
        for bank in (4, 5, 6, 15):
            for shade in (0, 8, 15):
                with self.subTest(bank=bank, shade=shade):
                    self.assertEqual(probe(16 * bank + shade), 1)

    def test_other_banks_are_water(self):
        for bank in (0, 1, 2, 3, 7, 8, 9, 10, 11, 12, 13, 14):
            with self.subTest(bank=bank):
                self.assertEqual(probe(16 * bank + 8), 0)

    def test_previous_y_matches_simulation(self):
        for age in (1, 2, 5, 6, 8, 24):
            for vx, vz in ((7, 0), (0, -3), (-7, 3)):
                with self.subTest(age=age, velocity=(vx, vz)):
                    origin_y, vy, weight = 100, 4, 9
                    y = origin_y + vy * age - weight * age**2 // 20
                    previous = age - 1
                    expected = origin_y + vy * previous - weight * previous**2 // 20
                    self.assertEqual(probe(y, vx * age, vz * age, vx, vy, vz, weight), expected)

    def test_vertical_dot_uses_launch_direction(self):
        self.assertEqual(probe(100, 0, 0, 0, 12, 0, 9), 88)
        self.assertEqual(probe(100, 0, 0, 0, 0, 0, 0), 100)


if __name__ == "__main__":
    unittest.main()
