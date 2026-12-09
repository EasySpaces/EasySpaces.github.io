"""Plan data for Infinite Coworking, 11th floor (visualization model).

All coordinates are taken from the supplied plan image
("Existing Conditions / Furnished Plan v1", 2000 x 1298 px).
Scale: the sheet's graphic scale (0'-32' bar = 229 px) and the 30'-0"
column bays (215 px) both give ~7.16 px per foot.

Plan pixels -> model metres: X = (px - 192) * K, Y = (1040 - py) * K
(north is +Y, origin at the SW extreme of the floor plate).
"""

PX_PER_FT = 7.16
FT = 0.3048
K = FT / PX_PER_FT
X0, Y0 = 192, 1040


def P(x, y):
    return ((x - X0) * K, (Y0 - y) * K)


def R(rect):
    """Plan rect (x0, y0, x1, y1) px -> (mx0, my0, mx1, my1) metres."""
    x0, y0, x1, y1 = rect
    a, b = P(x0, y1)
    c, d = P(x1, y0)
    return (a, b, c, d)


# ---------------------------------------------------------------- perimeter
# (x, y, type of the segment that STARTS at this point)
PERIMETER = [
    (305, 203, "glass"), (1180, 203, "solid"), (1180, 215, "glass"),
    (1690, 215, "solid"), (1690, 285, "glass"), (1800, 285, "glass"),
    (1800, 880, "solid"), (1680, 880, "solid"), (1680, 940, "solid"),
    (885, 940, "solid"), (885, 1040, "glass"), (750, 1035, "glass"),
    (600, 1024, "glass"), (450, 1008, "glass"), (305, 985, "glass"),
    (305, 880, "glass"), (192, 880, "glass"), (192, 285, "glass"),
    (305, 285, "solid"),
]

# Perimeter steel columns (H symbols on plan), px
COLUMNS = [
    (383, 213), (528, 213), (743, 213), (958, 213), (1175, 213),
    (1388, 225), (1533, 225), (1678, 228),
    (203, 297), (203, 440), (203, 727), (203, 868),
    (1785, 297), (1785, 440), (1785, 727), (1785, 868),
    (378, 990), (520, 1012), (662, 1024), (876, 1030),
    (876, 935), (1175, 932), (1460, 932), (1672, 932),
    (498, 512), (1490, 512), (498, 727), (1490, 727),
]

# ------------------------------------------------------------------- core
# Base-building core: elevator shafts and thick core walls (solid, dark)
CORE = [
    ("Core_ElevBank_West", (690, 500, 768, 740)),
    ("Core_ElevBank_Center", (835, 518, 965, 718)),
    ("Core_Band_North_A", (835, 500, 993, 518)),
    ("Core_Band_North_B", (1025, 500, 1110, 518)),
    ("Core_Band_North_C", (1160, 500, 1268, 518)),
    ("Core_Band_North_D", (1293, 500, 1390, 518)),
    ("Core_Band_South_A", (835, 718, 1130, 740)),
    ("Core_Band_South_B", (1175, 718, 1390, 740)),
    ("Core_Shafts_Center_East", (1045, 518, 1110, 718)),
    ("Core_Shaft_SE", (1110, 550, 1160, 625)),
    ("Core_Wall_E1", (1160, 518, 1180, 718)),
    ("Core_Shafts_East_A", (1180, 587, 1238, 718)),
    ("Core_Shafts_East_B", (1318, 590, 1375, 718)),
    ("Core_Wall_E2", (1375, 518, 1390, 718)),
    ("Core_Wall_WC_M", (965, 518, 968, 718)),
]
# Elevator cars: (bank face x, face direction (+1 east / -1 west), y-centres)
ELEVATORS = [
    (768, +1, [540, 610, 680]),
    (835, -1, [552, 620, 688]),
]

# ------------------------------------------------------------------ rooms
# id, name, kind, rect px, doors [(side, centre px, width ft, open?)], floor
# kinds drive wall style, furniture and lighting.
D = 3.0  # standard door, ft
ROOMS = [
    # --- north perimeter offices (west run)
    ("11-111", "Private Office", "office", (305, 205, 383, 290), [("S", 370, D, 1)], "carpet"),
    ("11-112", "Private Office", "office", (383, 205, 456, 290), [("S", 444, D, 1)], "carpet"),
    ("11-128", "Private Office", "office", (456, 205, 528, 290), [("S", 516, D, 1)], "carpet"),
    ("11-129", "Private Office", "office", (528, 205, 600, 290), [("S", 588, D, 1)], "carpet"),
    ("11-131", "Private Office", "office", (600, 205, 672, 290), [("S", 660, D, 1)], "carpet"),
    ("11-133", "Private Office", "office", (672, 205, 750, 290), [("S", 737, D, 1)], "carpet"),
    # --- north perimeter offices (east run)
    ("11-135", "Private Office", "office", (1185, 215, 1326, 290), [("S", 1310, D, 1)], "carpet"),
    ("11-139", "Private Office", "office", (1326, 215, 1396, 290), [("S", 1384, D, 1)], "carpet"),
    ("11-142", "Private Office", "office", (1396, 215, 1527, 290), [("S", 1512, D, 1)], "carpet"),
    ("11-145", "Private Office", "office", (1527, 215, 1688, 290), [("S", 1672, D, 1)], "carpet"),
    # --- northwest
    ("11-110", "Large AV", "conf_large", (195, 290, 315, 370), [("E", 352, D, 1)], "carpet"),
    ("11-114", "Small AV", "meet_round", (367, 323, 447, 398), [("W", 385, D, 1)], "carpet"),
    ("11-113", "Private Office", "office", (478, 322, 570, 368), [("W", 356, D, 1)], "carpet"),
    ("11-115", "Private Office", "office", (478, 368, 570, 415), [("W", 403, D, 1)], "carpet"),
    ("11-117", "Private Office", "office", (478, 415, 570, 462), [("W", 450, D, 1)], "carpet"),
    ("11-130", "Private Office", "office", (570, 322, 640, 415), [("N", 628, D, 1)], "carpet"),
    ("11-132", "F&B", "fb", (640, 322, 710, 415), [("N", 698, D, 1)], "lvt"),
    ("11-126", "Mail Room", "mail", (570, 415, 710, 462), [("S", 690, D, 1)], "lvt"),
    # --- west wing
    ("11-125", "Small Conference", "meet_round", (367, 735, 447, 812), [("N", 380, D, 1)], "carpet"),
    ("11-103", "Private Office", "office", (192, 800, 315, 880), [("N", 290, D, 1)], "carpet"),
    # --- west core (back of house)
    ("11-836", "Trash", "trash", (478, 500, 540, 555), [("N", 520, D, 0)], "sealed"),
    ("11-801", "IT", "it", (540, 500, 635, 590), [("N", 592, 6.0, 0)], "sealed"),
    ("11-839", "Elec Room", "elec", (635, 500, 690, 585), [("N", 655, D, 0)], "sealed"),
    ("11-120", "Private Office", "office", (478, 555, 540, 625), [("W", 610, D, 1)], "carpet"),
    ("11-122", "Private Office", "office", (478, 625, 540, 670), [("W", 657, D, 1)], "carpet"),
    ("11-124W", "Private Office", "office", (478, 670, 540, 738), [("W", 722, D, 1)], "carpet"),
    ("11-871", "Mech", "mech", (540, 590, 635, 738), [("S", 622, D, 0)], "sealed"),
    ("STAIR-W", "Exit Stair (West)", "stair", (635, 615, 690, 738), [("S", 675, D, 0)], "sealed"),
    ("11-701", "Printer", "printer", (478, 738, 510, 812), [("S", 494, D, 1)], "lvt"),
    ("11-811", "Storage", "stor", (510, 738, 605, 812), [("S", 592, D, 0)], "sealed"),
    ("11J", "Small Conference (Lounge)", "lounge_11J", (678, 740, 768, 812), [("S", 754, D, 2)], "carpet"),
    ("11-002", "Elevator Lobby", "lobby", (768, 500, 835, 740), [("N", 801, 6.0, 1), ("S", 801, 6.0, 1)], "porcelain"),
    # --- south of core: meeting rooms
    ("11A", "Small Conference (Lounge)", "lounge_11A", (838, 740, 910, 812), [("S", 880, D, 2)], "carpet"),
    ("11B", "Small AV", "meet_round", (910, 740, 980, 812), [("S", 968, D, 1)], "carpet"),
    ("11C", "Large AV", "conf_large", (980, 740, 1120, 812), [("S", 1106, D, 1)], "carpet"),
    ("11F", "Small Conference", "meet_round", (1163, 740, 1228, 812), [("S", 1215, D, 1)], "carpet"),
    ("11G", "Small Conference", "conf_med", (1228, 740, 1325, 812), [("S", 1310, D, 1)], "carpet"),
    ("11H", "Small Conference", "meet_round", (1325, 740, 1390, 812), [("S", 1376, D, 1)], "carpet"),
    # --- core restrooms and support
    ("TOILET-VEST", "Toilet Vestibule", "vestibule", (968, 518, 1035, 550), [], "porcelain"),
    ("11-751", "Men's WC", "wc_men", (968, 550, 1045, 718), [("N", 990, D, 0)], "porcelain"),
    ("SE-VEST", "SE Vestibule", "vestibule", (1110, 518, 1160, 550), [], "sealed"),
    ("110", "Electrical Room", "elec", (1110, 625, 1160, 718), [("N", 1135, D, 0)], "sealed"),
    ("BLRC", "BLRC (label illegible)", "closet", (1180, 518, 1238, 587), [("E", 540, D, 0)], "sealed"),
    ("11-741", "Women's WC", "wc_women", (1238, 550, 1318, 718), [("N", 1260, D, 0)], "porcelain"),
    ("CLOSET", "Closet", "closet", (1318, 518, 1375, 555), [("W", 536, D, 0)], "sealed"),
    ("FA-TERM", "Fire Alarm Terminal", "closet", (1318, 555, 1375, 590), [("W", 572, D, 0)], "sealed"),
    ("STAIR-E", "Exit Stair (East)", "stair", (1390, 500, 1443, 625), [("N", 1428, D, 0)], "sealed"),
    ("TELECOM-E", "Telecom Riser Rm", "telecom", (1390, 625, 1443, 665), [("S", 1428, D, 0)], "sealed"),
    ("11-821", "JC (Janitor)", "janitor", (1390, 665, 1443, 740), [("S", 1405, D, 0)], "sealed"),
    ("11-752", "Restroom", "wc_unisex", (1455, 500, 1540, 620), [("N", 1525, D, 0)], "porcelain"),
    ("11-742", "Restroom", "wc_unisex", (1455, 620, 1540, 740), [("S", 1525, D, 0)], "porcelain"),
    ("11-806", "Mother's Room", "mother", (1437, 740, 1510, 812), [("S", 1452, D, 0)], "carpet"),
    ("11-702", "Printer", "printer", (1510, 760, 1540, 812), [("S", 1525, D, 1)], "lvt"),
    # --- northeast office block
    ("11-124", "Private Office", "office", (1185, 325, 1229, 465), [("N", 1218, D, 1)], "carpet"),
    ("11-136", "Private Office", "office", (1229, 325, 1300, 465), [("N", 1288, D, 1)], "carpet"),
    ("11-138", "Private Office", "office", (1300, 325, 1371, 465), [("N", 1359, D, 1)], "carpet"),
    ("11-141", "Private Office", "office", (1371, 325, 1447, 465), [("N", 1435, D, 1)], "carpet"),
    ("11-152", "Private Office", "office", (1447, 325, 1493, 428), [("N", 1481, D, 1)], "carpet"),
    ("11-144", "Private Office", "office", (1493, 325, 1540, 428), [("N", 1528, D, 1)], "carpet"),
    ("11-150", "Private Office", "office", (1447, 428, 1493, 465), [("S", 1481, D, 1)], "carpet"),
    ("11-148", "Private Office", "office", (1493, 428, 1540, 465), [("S", 1528, D, 1)], "carpet"),
    # --- east narrow office column
    ("11-146", "Private Office", "office", (1575, 328, 1609, 378), [("W", 366, D, 1)], "carpet"),
    ("11-154", "Private Office", "office", (1609, 328, 1645, 378), [("E", 366, D, 1)], "carpet"),
    ("11-147", "Private Office", "office", (1575, 378, 1609, 450), [("W", 438, D, 1)], "carpet"),
    ("11-155", "Private Office", "office", (1609, 378, 1645, 450), [("E", 438, D, 1)], "carpet"),
    ("11-149", "Private Office", "office", (1575, 450, 1609, 495), [("W", 483, D, 1)], "carpet"),
    ("11-157", "Private Office", "office", (1609, 450, 1645, 495), [("E", 483, D, 1)], "carpet"),
    ("11-158", "Private Office", "office", (1609, 495, 1645, 545), [("E", 533, D, 1)], "carpet"),
    ("11-160", "Private Office", "office", (1609, 545, 1645, 620), [("E", 608, D, 1)], "carpet"),
    ("11-161", "Private Office", "office", (1609, 620, 1645, 690), [("E", 678, D, 1)], "carpet"),
    ("11-163", "Private Office", "office", (1609, 690, 1645, 760), [("E", 748, D, 1)], "carpet"),
    ("11-164", "Private Office", "office", (1609, 760, 1645, 812), [("E", 800, D, 1)], "carpet"),
    ("11-151", "Private Office", "office", (1575, 760, 1609, 812), [("W", 800, D, 1)], "carpet"),
    # --- east wing
    ("11-156", "Private Office", "office", (1678, 290, 1800, 470), [("W", 455, D, 1)], "carpet"),
    ("E-U1", "Office (unlabeled)", "office", (1678, 470, 1745, 545), [("W", 485, D, 1)], "carpet"),
    ("E-U2", "Office (unlabeled)", "office", (1745, 470, 1800, 545), [("S", 1760, D, 1)], "carpet"),
    ("11-159", "Private Office", "office", (1678, 545, 1800, 615), [("W", 600, D, 1)], "carpet"),
    ("E-U3", "Office (unlabeled)", "office", (1678, 615, 1745, 690), [("W", 630, D, 1)], "carpet"),
    ("E-U4", "Office (unlabeled)", "office", (1745, 615, 1800, 690), [("S", 1760, D, 1)], "carpet"),
    ("11-162", "Private Office", "office", (1678, 690, 1800, 880), [("W", 705, D, 1)], "carpet"),
    # --- southwest suites
    ("SW-A", "Meeting Room (unlabeled)", "meet_round", (305, 845, 370, 915), [("E", 860, D, 1)], "carpet"),
    ("SW-B", "Office (unlabeled)", "office", (305, 915, 370, 985), [("E", 930, D, 1)], "carpet"),
    ("11-102", "Private Office", "office", (395, 845, 518, 1010), [("N", 408, D, 1)], "carpet"),
    ("11-101", "Private Office", "office", (518, 845, 645, 1022), [("N", 632, D, 1)], "carpet"),
    ("S-C", "Meeting Room (unlabeled)", "meet_round", (668, 845, 733, 915), [("W", 860, D, 1)], "carpet"),
    ("S-D", "Office (unlabeled)", "office", (668, 915, 733, 960), [("W", 930, D, 1)], "carpet"),
    ("S-E", "Office (unlabeled)", "office", (668, 960, 733, 1030), [("W", 975, D, 1)], "carpet"),
    ("11-174", "Private Office", "office", (735, 845, 880, 1038), [("N", 868, D, 1)], "carpet"),
    # --- south perimeter row
    ("S-F", "Office (unlabeled)", "office", (885, 845, 948, 940), [("N", 935, D, 1)], "carpet"),
    ("11-173", "Private Office", "office", (948, 845, 1090, 940), [("N", 1077, D, 1)], "carpet"),
    ("11-172", "Private Office", "office", (1090, 845, 1162, 940), [("N", 1150, D, 1)], "carpet"),
    ("11-171", "Private Office", "office", (1162, 845, 1236, 940), [("N", 1224, D, 1)], "carpet"),
    ("11-170", "Private Office", "office", (1236, 845, 1308, 940), [("N", 1296, D, 1)], "carpet"),
    ("11-169", "Private Office", "office", (1308, 845, 1380, 940), [("N", 1368, D, 1)], "carpet"),
    ("11-168", "Private Office", "office", (1380, 845, 1460, 940), [("N", 1448, D, 1)], "carpet"),
    ("11-167", "Private Office", "office", (1460, 845, 1539, 940), [("N", 1527, D, 1)], "carpet"),
    ("11-166", "Private Office", "office", (1539, 845, 1610, 940), [("N", 1598, D, 1)], "carpet"),
    ("11-165", "Private Office", "office", (1610, 845, 1680, 940), [("N", 1668, D, 1)], "carpet"),
]

# Open zones (no enclosing walls): floor finish + lighting + furniture
ZONES = [
    ("11-616", "Open Desks Area / Lounge", "lounge", (750, 292, 1080, 500), "lvt"),
    ("11-686", "Open Desks Area (north)", "opendesk", (750, 205, 1185, 292), "lvt"),
    ("11-886", "Pantry", "pantry", (1080, 292, 1185, 500), "lvt"),
    ("11-118", "Private Office (open workspace)", "openoffice", (195, 370, 447, 800), "carpet"),
    ("SERVERY", "Servery counter (unlabeled)", "servery", (710, 322, 748, 462), "lvt"),
]

# Explicit partitions not described by a room edge: (orient, coord, a, b, style)
EXTRA_WALLS = [
    ("V", 447, 398, 735, "drywall"),   # east side of 11-118
    ("V", 748, 322, 462, "drywall"),   # servery back wall (doors at both ends left open)
    ("H", 290, 192, 195, "drywall"),
]

# Desk zones for big open rooms (px), override the room rect for layout
DESK_ZONES = {
    "11-118": [(200, 400, 312, 790), (355, 405, 445, 728)],
}

# Lounge furniture, explicit (piece, px x, px y, look-at px x, px y, fabric)
# Counts follow the brief's lounge key; positions follow the CAD blocks on v1.
LOUNGE = {
    # From "Lounge Furniture Plan v1" (highlighted pieces), mapped to v1 plan px
    # via the column grid (x_v1 = 204 + (x - 230) / 0.967, y_v1 = 213 + (y - 200) / 0.967).
    "11-616": [  # 11 pieces (assignment estimated on the key)
        ("lounge_chair", 843, 354, 866, 388, "teal"),
        ("lounge_chair", 824, 384, 866, 390, "teal"),
        ("sofa_2", 887, 360, 850, 360, "oat"),
        ("sofa_2", 851, 420, 851, 380, "char"),
        ("sofa_mod1", 887, 420, 887, 380, "char"),
        ("lounge_chair", 924, 333, 953, 347, "teal"),
        ("coffee_table", 954, 347, None, None, None),
        ("sofa_2", 954, 375, 954, 340, "oat"),
        ("sofa_2", 959, 408, 959, 440, "char"),
        ("coffee_table", 958, 434, None, None, None),
        ("lounge_chair", 990, 446, 958, 434, "teal"),
    ],
    "11J": [  # 8 pieces
        ("sofa_mod1", 690, 763, 720, 763, "oat"),
        ("sofa_mod1", 690, 787, 720, 787, "oat"),
        ("coffee_table_long", 721, 775, None, None, None),
        ("lounge_chair", 753, 762, 721, 762, "teal"),
        ("lounge_chair", 753, 792, 721, 792, "teal"),
        ("table_sq", 752, 777, None, None, None),
        ("side_table", 686, 747, None, None, None),
        ("side_table", 686, 803, None, None, None),
    ],
    "11A": [  # 6 pieces
        ("lounge_chair", 852, 761, 880, 761, "teal"),
        ("lounge_chair", 852, 788, 880, 788, "teal"),
        ("table_sq", 851, 775, None, None, None),
        ("coffee_table_long", 875, 775, None, None, None),
        ("side_table", 904, 747, None, None, None),
        ("side_table", 904, 802, None, None, None),
    ],
    "11-806": [  # 3 pieces
        ("glider", 1482, 800, 1482, 760, "teal"),
        ("side_table", 1497, 803, None, None, None),
        ("ottoman", 1499, 786, None, None, "oat"),
    ],
}
# Side tables (key 5): corner positions as highlighted, v1 px
SIDE_TABLES = {"11-114": (380, 332), "11B": (972, 748), "11F": (1220, 748), "11H": (1333, 748)}
SIDE_TABLE_ROOMS = list(SIDE_TABLES)

PLANTS = [(762, 300), (1068, 490), (205, 378), (440, 412), (205, 790),
          (1792, 300), (760, 490), (1792, 870), (395, 838)]

# Walkthrough path (px), follows the corridors
WALK = [(801, 728), (801, 600), (801, 515), (840, 486), (1040, 480),
        (1048, 330), (900, 306), (760, 306), (462, 306), (332, 306),
        (332, 420), (332, 700), (340, 828), (800, 828), (1180, 828),
        (1557, 828), (1557, 480), (1557, 306), (1300, 306), (1150, 306),
        (1135, 340), (1135, 470), (1090, 488), (850, 488), (806, 520),
        (801, 690)]

# Still cameras: name, eye px, eye z (m), target px, target z, lens mm
STILLS = [
    ("01_Entry_ElevatorLobby", (801, 715), 1.6, (860, 380), 1.2, 18),
    ("02_OpenDesks_11-118", (334, 792), 1.65, (300, 430), 0.9, 18),
    ("03_Lounge_11-616", (1060, 488), 1.65, (830, 350), 0.8, 18),
    ("04_Lounge_11J", (765, 806), 1.6, (690, 768), 0.5, 16),
    ("05_Lounge_11A", (897, 807), 1.6, (845, 765), 0.5, 16),
    ("06_Conference_11C", (1088, 805), 1.6, (985, 758), 0.9, 16),
    ("07_Conference_LargeAV_11-110", (309, 366), 1.6, (200, 300), 0.9, 16),
    ("08_PrivateOffice_11-173", (1082, 852), 1.6, (955, 930), 0.8, 16),
    ("09_PrivateOffice_11-136", (1293, 333), 1.6, (1240, 460), 0.8, 16),
    ("10_Pantry_11-886", (1135, 488), 1.6, (1110, 320), 1.0, 18),
    ("11_MothersRoom_11-806", (1442, 748), 1.6, (1495, 800), 0.6, 16),
]
