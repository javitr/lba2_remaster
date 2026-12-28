"""Room 79, Grand Hotel of Otringal. Bake with Blender as for den.py."""
from math import cos, pi, radians, sin, tau
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house_kit import M, TEX, box, lathe, paint, picture_material, rod, sheet
from house_parts import LAMPS, aim, bake, fill, light, options, ring
from otringal_parts import armchair, carpet, crest, materials, panel, return_edge, spindle, standard, stone, stool, tree

WINDOW = (-320, -168, 304, 320)
a = options()
materials()
M["quilt"] = (picture_material("quilt", "alcoba2_quilt.png", .84)
              if (TEX / "alcoba2_quilt.png").is_file() else paint("quilt", "427578", .84))


# 24-26, 37, 88-89. The darker patches under the furniture are its baked shadows.
carpet(1, 1, 2, 11, 10)
carpet(6, 1, 12, 2, 1, "sill")
# 39-40. A striped plinth continues across the threshold.
for side, start in (("x", 1), ("z", 0)):
    for bottom, top, mat in ((0, .13, "slate"), (.13, .22, "fret"), (.22, .58, "band"),
                             (.58, .67, "fret"), (.67, .81, "slate"), (.81, .84, "pewter"),
                             (.84, 1, "band")):
        stone(side, 13, start, 13 if side == "x" else 12, bottom, top if top < 1 else .986, mat)

# 1-2, 32-33. The back walls meet at (1, 2).
for side, c, lo in (("x", 1, 2), ("z", 2, 1)):
    stone(side, c-.012, lo, 12, 1, 9.94)
    panel(side, c, lo, 12, 1)
    stone(side, c, lo, 12, 9.94, 10, "slate")
stone("z", 2, 0, 1, 1, 10, "slate")
# 19, 49-55, 57, 95. Low front, two tall returns, open portal x=6..8.
for side, lo, hi, bottom, top in (
        ("z", 0, 1.48, 1, 10), ("x", 1, 2.48, 1, 10),
        ("x", 2.48, 13, 1, 2), ("z", 1.48, 5.5, 1, 2), ("z", 8.5, 12, 1, 2),
        ("z", 5.5, 6, 1, 9), ("z", 8, 8.5, 1, 9), ("z", 5.5, 8.5, 9, 9.08)):
    stone(side, 13, lo, hi, bottom, top-.065)
    stone(side, 13, lo, hi, top-.065, top, "slate")
for side, u, high, sign in (("z", 1.48, 10, 1), ("x", 2.48, 10, 1),
                            ("z", 5.5, 9, -1), ("z", 8.5, 9, 1)):
    return_edge(side, 13, u, 2, high, sign)
for x in (5.96, 8):
    box("jamb", x, 1, 12, x+.04, 9, 13, "slate", .006, carve=False)
box("soffit", 6, 8.96, 12, 8, 9.01, 13, "slate", .006, carve=False)


# 44, 47-48, 57, 90-94. Trace both lips separately in the annotated double-size
# capture. Its grid origin is (682,352). Convert to absolute brick runs and rises.
def trace(side, c, level, inward, points):
    path = []
    for px, py in points:
        u = c + (px-682)/48 * (1 if side == "z" else -1)
        rise = (352+24*(c+u)-py)/30-level
        path.append((u, max(.09, rise)))
    crest(side, c, level, path, inward)


trace("z", 1, 10, 1, [
    (634, 57), (650, 47), (666, 72), (686, 78), (699, 71), (714, 96), (742, 104),
    (753, 100), (767, 124), (781, 125), (793, 116), (806, 136), (817, 130), (830, 149),
    (845, 150), (856, 168), (877, 175), (890, 168), (905, 193), (934, 201), (945, 196),
    (959, 220), (973, 221), (985, 212), (998, 232), (1009, 226), (1022, 245),
    (1037, 246), (1048, 264), (1069, 271), (1082, 264), (1097, 289), (1114, 295),
    (1129, 284), (1144, 304), (1154, 298), (1168, 317), (1184, 321), (1195, 337),
    (1215, 344), (1227, 335), (1241, 360), (1258, 364)])
trace("z", 2, 10, -1, [
    (634, 96), (648, 90), (663, 116), (677, 110), (688, 124), (697, 114), (711, 140),
    (725, 135), (737, 145), (749, 148), (762, 164), (776, 153), (790, 178), (802, 184),
    (814, 173), (829, 194), (841, 186), (854, 212), (869, 206), (880, 220), (889, 210),
    (903, 236), (917, 231), (929, 241), (941, 244), (954, 260), (968, 249), (982, 274),
    (994, 280), (1006, 269), (1021, 290), (1033, 282), (1046, 308), (1061, 302),
    (1072, 316), (1081, 306), (1095, 332), (1109, 327), (1121, 337), (1133, 340), (1154, 361)])
trace("x", 0, 10, 1, [
    (634, 57), (622, 50), (614, 62), (602, 55), (590, 74), (578, 69), (563, 94),
    (550, 89), (540, 98), (526, 101), (512, 117), (499, 106), (486, 130), (474, 138),
    (458, 126), (445, 146), (433, 140), (420, 164), (407, 160), (395, 171), (382, 174),
    (368, 190), (355, 179), (342, 202), (329, 210), (316, 198), (302, 218), (292, 214),
    (279, 230), (266, 228), (254, 246), (242, 237), (227, 263), (213, 258), (202, 267),
    (189, 270), (175, 286), (162, 275), (149, 298), (136, 306), (123, 294),
    (109, 314), (99, 310), (86, 326), (75, 319), (58, 339)])
trace("x", 1, 10, -1, [
    (634, 94), (623, 100), (606, 99), (592, 122), (580, 123), (568, 113), (553, 132),
    (542, 126), (529, 147), (516, 146), (503, 163), (477, 173), (463, 169), (450, 193),
    (437, 194), (425, 185), (410, 204), (399, 198), (386, 219), (373, 218), (360, 235),
    (334, 245), (320, 241), (307, 265), (294, 266), (282, 257), (267, 276), (256, 270),
    (243, 291), (230, 290), (217, 307), (206, 295), (193, 316), (181, 314), (166, 335), (154, 337)])

# End caps and both sides of the low perimeter.
trace("z", 13, 10, -1, [(58, 339), (71, 324), (85, 355), (99, 349), (116, 375), (129, 379)])
trace("z", 12, 10, 1, [(106, 315), (121, 311), (134, 329), (153, 336), (165, 354), (177, 359)])
trace("x", 13, 10, -1, [(1258, 364), (1233, 361), (1219, 385), (1208, 382), (1195, 403), (1187, 406)])
trace("x", 12, 10, 1, [(1210, 340), (1196, 333), (1181, 352), (1168, 351), (1156, 377), (1139, 383)])
trace("z", 13, 2, -1, [(129, 610), (143, 618), (153, 612), (168, 623), (182, 644), (194, 639),
                      (206, 648), (222, 653), (236, 669), (249, 658), (264, 682), (277, 690),
                      (288, 678), (305, 697), (322, 701)])
trace("z", 12, 2, 1, [(177, 585), (190, 596), (205, 603), (222, 600), (238, 628), (251, 631),
                     (263, 620), (278, 640), (290, 634), (305, 654), (319, 658), (332, 676), (370, 686)])
trace("z", 13, 9, -1, [(322, 509), (335, 520), (347, 510), (360, 533), (371, 525),
                      (386, 538), (401, 540), (417, 552), (431, 539), (446, 560), (466, 578)])
trace("z", 12, 9, 1, [(370, 490), (383, 498), (395, 489), (411, 496), (422, 493),
                     (438, 514), (449, 513), (465, 521), (477, 535), (489, 534), (501, 551), (514, 555)])
trace("z", 13, 2, -1, [(466, 779), (481, 783), (493, 779), (508, 794), (522, 802),
                      (538, 800), (553, 811), (569, 832), (580, 825), (594, 836), (610, 840),
                      (623, 855), (636, 845), (650, 868), (663, 881), (676, 871), (682, 886)])
trace("z", 12, 2, 1, [(514, 758), (528, 758), (545, 772), (560, 774), (572, 797), (586, 799),
                     (599, 789), (612, 807), (625, 802), (639, 821), (654, 824), (665, 841), (682, 846)])
trace("x", 13, 2, -1, [(1187, 625), (1175, 648), (1157, 649), (1144, 665), (1131, 654),
                      (1118, 678), (1105, 685), (1093, 675), (1079, 694), (1069, 691), (1054, 711),
                      (1041, 710), (1028, 724), (997, 737), (985, 730), (971, 754), (957, 756),
                      (945, 746), (932, 766), (918, 760), (905, 780), (892, 779), (878, 796),
                      (849, 805), (835, 800), (822, 824), (808, 826), (796, 816), (782, 836),
                      (770, 832), (757, 853), (744, 852), (730, 869), (707, 864), (690, 891), (682, 886)])
trace("x", 12, 2, 1, [(1139, 601), (1127, 621), (1112, 626), (1098, 617), (1084, 641),
                     (1070, 649), (1058, 639), (1044, 658), (1034, 655), (1019, 675), (1006, 674),
                     (992, 690), (964, 700), (950, 695), (936, 718), (922, 719), (910, 710),
                     (896, 730), (885, 724), (871, 746), (859, 745), (845, 761), (816, 772),
                     (802, 767), (788, 790), (774, 792), (761, 782), (747, 802), (736, 797),
                     (722, 818), (710, 817), (695, 838), (682, 846)])


# 21. The low foot pair leave the print visible. Roll the quilt into the wooden rails.
def spread(u, v):
    s, t = 2*u-1, 2*v-1
    drop = max(0, (abs(t)-.85)/.15)
    x, z = 3+1.57*s, 6.5-1.065*(t-.085*drop*t)
    fold = .031*sin(17*u+5*v)*sin(23*v-3*u)+.014*cos(36*u+21*v)
    return x, 3.43+fold-.11*s**6-.14*t**6-.29*drop**2, z


for x, height, beads in ((1.38, 6, (2.98, 4.46)), (4.59, 4.4, (2.89,))):
    for z in (5.4, 7.6):
        spindle(x, 1, z, height, beads)
for y, h, lip in ((2.18, .16, .025), (2.34, .68, 0), (3.02, .12, .04)):
    box("bedstead", 1.37-lip, y, 5.39-lip, 4.63+lip, y+h, 7.61+lip, "ebony", .024)
box("mattress", 1.41, 2.95, 5.47, 4.59, 3.24, 7.53, "bone", .075, carve=False)
sheet("quilt", spread, 84, 60, "quilt", thick=.024)


def bolster(u, v):
    t = v*tau
    r = .268*(1-.18*(2*u-1)**14+.019*cos(9*t+5*u)+.016*sin(19*u))
    return 1.76+r*cos(t), 3.88+2*r*sin(t)-.037*sin(pi*u), 5.52+1.96*u


sheet("bolster", bolster, 54, 48, "bone", thick=.012)
for z, sign in ((5.52, -1), (7.48, 1)):
    ring("cord", (1.76, 3.88, z), .222, .017, "silver", (pi/2, 0, 0))
    sheet("gather", lambda u, v: (1.76+.224*u*cos(tau*v),
          3.88+.448*u*sin(tau*v), z+sign*(.065*sin(pi*u)+.009*cos(12*tau*v)*u)),
          12, 48, "bone", thick=.009)

# 63. Long doors on the room side, raised field on the visible end.
for x in (10.37, 11.63):
    for z in (3.36, 5.64):
        spindle(x, 1, z, 7.45, (1.95, 3.68, 5.35), .68)
box("wardrobe", 10.39, 1.4, 3.38, 11.61, 7.83, 5.62, "ebony", .028, 2)
for y in (1.41, 7.74):
    box("cornice", 10.3, y, 3.29, 11.7, y+.21, 5.71, "ebony", .034, 1)
for x, width in ((10.39, .03), (11.57, .03)):
    for z in (3.5, 4.505):
        box("door", x-.045, 1.76, z, x+width+.045, 7.62, z+.985, "ebony", .027, 2)
        box("field", x-.067, 2.02, z+.09, x+width+.067, 7.38, z+.895, "ebony", .023, 2)
for z, s in ((4.39, -1), (4.61, 1)):
    rod("pull", (10.29, 4.9, z), (10.21, 4.9, z), .038, "pewter")
    ring("handle", (10.21, 4.76, z), .082, .015, "pewter", (0, pi/2, 0))
    for h in (2.35, 6.87):
        rod("hinge", (10.32, h, 4.5+s), (10.32, h+.31, 4.5+s), .035, "jet")
box("end_panel", 10.52, 1.84, 5.6, 11.48, 7.56, 5.67, "ebony", .023, 2)
for x in (10.53, 11.47):
    rod("reed", (x, 1.86, 5.68), (x, 7.55, 5.68), .023, "jet")

standard(1.5, 1, 8.5)       # 59
stool(1, 1, 10, 1)          # 60
stool(4, 1, 2, 0)           # 61
armchair(10, 1, 8, 3)       # 45
tree(2, 1, 3)               # 79

bpy.context.view_layer.update()
key = light("SUN", "key", (11, 30, 18), "FFE9D2", 1.3, angle=radians(20))
aim(key, (6, 9, 5))
for at, power, size in LAMPS:
    light("POINT", "lamp", at, "FFB060", 125*power, shadow_soft_size=size)
fill("9AAAB4", .55)
bake(a, WINDOW)

# Painting: alcoba2_quilt.png, 3:2 landscape, head at left, near rail at bottom.
# Block 21. Pale pearl linen. A single large dark petrol-blue curling wave with
# a hooked crest by the bolster, a white foam channel and a smaller countercurl
# at the foot. Broken dry turquoise and white strokes feather the lower edge.
# Fill the cloth edge to edge, without lighting, perspective, pillow or frame.
