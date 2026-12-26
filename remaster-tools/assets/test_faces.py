"""Run with python -m unittest test_faces from remaster-tools/assets."""
from types import SimpleNamespace
import unittest

import numpy as np

import faces


def plane(z):
    p = np.array([[-200., 900., z], [200., 900., z], [200., 1500., z], [-200., 1500., z]])
    p[:, 2] += p[:, 0] * .2
    return p[[[0, 1, 2], [0, 2, 3]]]


class TestFaces(unittest.TestCase):
    def test_cast(self):
        x, y = np.meshgrid([-100., 0., 100.], [1000., 1200., 1400.])
        surface = np.vstack([plane(80), plane(130)[:, ::-1]])
        np.testing.assert_allclose(faces.cast(surface, x, y), 130 + .2*x)

    def test_grids(self):
        self.assertEqual(set(faces.FACES), {37, 44, 45, 61, 170, 180, 189, 201,
                                            46, 47, 48, 84, 85, 153, 154, 155})
        for number, face in faces.FACES.items():
            with self.subTest(number=number):
                v, tri, slot = faces.sculpt(face, plane(100), plane(110) if face.glasses else None)
                self.assertEqual(tri.shape, (len(slot), 3))
                self.assertTrue(np.issubdtype(tri.dtype, np.integer))
                np.testing.assert_array_equal(np.unique(tri), np.arange(len(v)))
                a, b, c = v[tri].transpose(1, 0, 2)
                self.assertTrue((np.cross(b-a, c-a)[:, 2] > 0).all())
                eyes = v[tri[slot == faces.WHITE]].reshape(-1, 3)
                if face.glasses:
                    self.assertTrue((eyes[:, 2] <= 106 + .2*eyes[:, 0] + 1e-6).all())
                rgb = np.full_like(a, np.nan)
                faces.paint(face, rgb, slot, (a+b+c)/3, np.array([.7, .5, .4]))
                self.assertTrue(np.isfinite(rgb).all())

    def test_nose_is_continuous_skin(self):
        for number in (37, 44, 61, 170, 180, 201):
            face = faces.FACES[number]
            tip, width, reach = face.nose
            top = face.eye[1]
            y = np.array([tip-width, tip, (tip+top)/2, top])
            h = faces.nose_height(face, np.zeros_like(y), y)
            self.assertTrue(face.bridge)
            self.assertEqual(h[0], 0)
            self.assertTrue(.7*reach < h[1] < reach)
            self.assertTrue(h[1] > h[2] > h[3])
            self.assertLess(h[3], .01)

        face = faces.FACES[37]
        v = np.array([[-24., 1224., 90.], [24., 1224., 90.],
                      [24., 1284., 90.], [-24., 1284., 90.]])
        tri = np.array([[0, 1, 2], [0, 2, 3]])
        w = np.zeros((4, 18))
        w[:, face.group] = 1
        v, tri, uv, tag, w = faces.shape_nose(face, v, tri, v[tri, :2], np.array([2, 3]), w, set())
        self.assertGreater(v[:, 2].max(), 100)
        self.assertEqual(len(tag), len(tri))
        np.testing.assert_allclose(uv, v[tri, :2])
        np.testing.assert_array_equal(w[:, face.group], np.ones(len(v)))
        a, b, c = v[tri].transpose(1, 0, 2)
        self.assertTrue((np.cross(b-a, c-a)[:, 2] > 0).all())
        edges = np.stack([tri, tri[:, [1, 2, 0]]], -1).reshape(-1, 2)
        pairs, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        x, y = v[pairs, :2].mean(1).T
        boundary = (abs(x) == 24) | (y == 1224) | (y == 1284)
        np.testing.assert_array_equal(count, np.where(boundary, 1, 2))

    def test_lid_margins(self):
        for number in (37, 180, 44, 189, 84, 153, 155, 46):
            face = faces.FACES[number]
            x, y, r = face.eye
            v, tri, slot = faces.sculpt(face, plane(100))
            white = v[np.unique(tri[slot == faces.WHITE])]
            low = white[white[:, 0] == x, 1].min()
            self.assertAlmostEqual((y-low)/r, (.51 if number in (37, 180) else .62)*np.sqrt(1.01))
            self.assertEqual(face.folds, number in (84, 153, 155))
            if number in (44, 189):
                p = np.array([[x, y + r*(face.lid-gap), 100.] for gap in (.01, .095)])
                rgb = np.zeros_like(p)
                faces.paint(face, rgb, np.full(2, faces.WHITE), p, np.ones(3))
                np.testing.assert_allclose(rgb[0], [.095, .055, .045])
                self.assertEqual(bool(np.allclose(rgb[1], rgb[0])), number == 189)

    def test_sewn_mouth_and_loose_eye(self):
        rest = np.array([[0, y, 100] for y in (1276, 1218, 1260, 1276) for _ in range(3)])
        body = SimpleNamespace(point_group=np.repeat([17, 17, 17, 1], 3),
                               faces=[(range(i*3, i*3+3), col, None, 0)
                                      for i, col in enumerate([16, 16, 28, 16])])
        tri = np.arange(12).reshape(4, 3)
        uv = np.zeros((4, 3, 2))
        t, u, tag, skin = faces.prepare(faces.FACES[37], body, rest, tri, uv, np.arange(4))
        np.testing.assert_array_equal(t, tri[1:])
        self.assertEqual(u.shape, (3, 3, 2))
        np.testing.assert_array_equal(tag, [2, 2, 3])
        self.assertEqual(skin, 2)


if __name__ == "__main__":
    unittest.main()
