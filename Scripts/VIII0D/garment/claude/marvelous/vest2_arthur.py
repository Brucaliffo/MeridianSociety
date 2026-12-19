# Arthur's waistcoat, c.1905 single-breasted, no collar. Coordinates are (x from centre outward, z body height) in mm;
# pattern y = z - Z0. Fronts overlap 20 mm past centre front for real buttons; back is lining.
import sys; sys.path.insert(0, 'C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/ClaudeWardrobe/marvelous')
import importlib, mdh; importlib.reload(mdh)
from mdh import *
Z0 = 1056
EXT = 20
S, C, B = 0, 2, 3  # straight / spline
# front, wearer's left, x outward from centre front
FZ = [(-EXT, 1295, S), (-EXT, 975, S), (-EXT + 4, 930, S),          # front edge down to the point
      (60, 960, C), (112, 978, S),                                    # hem to the dart
      (115, 1150, S), (126, 1262, S), (137, 1150, S), (140, 980, S),    # waist dart (open at hem)
      (196, 986, C), (252, 990, S),                                   # hem to side
      (232, 1150, C), (258, 1228, S),                                 # side seam
      (240, 1268, C), (200, 1335, C), (172, 1405, C), (158, 1470, C), (152, 1522, S),  # armhole, cut in at the shoulder
      (88, 1555, S),                                                  # shoulder
      (70, 1490, C), (38, 1390, C), (-EXT, 1295, S)][:-1]             # neck / V opening
BZ = [(0, 984, S), (214, 992, S), (192, 1150, C), (218, 1230, S),     # hem, side
      (206, 1272, C), (182, 1370, C), (166, 1450, C), (158, 1528, S),   # armhole
      (78, 1556, S), (38, 1540, C), (0, 1535, S),                        # shoulder, back neck
      (8, 1300, C), (18, 1150, C)]                                       # centre back, shaped into the small of the back
def P(L): return [(x, z - Z0, c) for x, z, c in L]
def M(L):
    R = [(-x, y, c) for x, y, c in reversed(L)]
    k = next(i for i, q in enumerate(R) if q[2] == 0)  # a pattern must start on a straight point
    return R[k:] + R[:k]
def mxy(p, m): return (-p[0], p[1] - Z0) if m else (p[0], p[1] - Z0)
def build(body, Y=56, off=30, fab_front='V2_Woven_Flannel_1', fab_back='V2_Woven_Satin_1'):
    A = new(body)
    F = P(FZ); Bk = P(BZ)
    fl = pat('VestFront_L', F, 'Body_Front_2_L', A, None, Y, off, 'Curved')
    fr = pat('VestFront_R', M(F), 'Body_Front_2_R', A, None, Y, off, 'Curved')
    bl = pat('VestBack_L', M(Bk), 'Body_Back_2_L', A, None, Y, off, 'Curved')
    br = pat('VestBack_R', Bk, 'Body_Back_2_R', A, None, Y, off, 'Curved')
    for f, b, m in ((fl, bl, False), (fr, br, True)):
        fm, bm = m, not m
        sewpts(f, mxy((252, 990), fm), mxy((258, 1228), fm), b, mxy((214, 992), bm), mxy((218, 1230), bm))  # side seam (spline points are not line ends)
        sewpts(f, mxy((152, 1522), fm), mxy((88, 1555), fm), b, mxy((158, 1528), bm), mxy((78, 1556), bm))
        # dart legs
        sewpts(f, mxy((112, 978), fm), mxy((115, 1150), fm), f, mxy((140, 980), fm), mxy((137, 1150), fm))
        sewpts(f, mxy((115, 1150), fm), mxy((126, 1262), fm), f, mxy((137, 1150), fm), mxy((126, 1262), fm))
    sewpts(bl, mxy((0, 984), True), mxy((0, 1535), True), br, mxy((0, 984), False), mxy((0, 1535), False))  # centre back
    pattern_api.SetPatternLayer(fl, 1)   # wearer's left front laps over the right
    kf = fabric_api.AddFabric(FAB + fab_front + '.zfab'); fabric_api.SetFabricName(kf, 'wool_vest')
    kb = fabric_api.AddFabric(FAB + fab_back + '.zfab'); fabric_api.SetFabricName(kb, 'silk_back')
    for p in (fl, fr): fabric_api.AssignFabricToPattern(kf, p, 0)
    for p in (bl, br): fabric_api.AssignFabricToPattern(kb, p, 0)
    return fl, fr, bl, br, kf, kb

TRIM = 'C:/Users/Public/Documents/MarvelousDesigner/New Assets/Trim/'
def buttons(fl, fr, btn='1_Sew-through_Button_02_Cross', hole='Buttonhole_Eyelet_A_Taper_Bartacking_A', n=6, top=20, step=52):
    print('imp btn', import_api.ImportFile(TRIM + 'Button/' + btn + '.btn'), 'imp hole', import_api.ImportFile(TRIM + 'Buttonhole/' + hole + '.bth'))
    print('heads', utility_api.GetButtonHeadStyleListWithIndex())
    lh, _ = find_line(fl, mxy((-EXT, 1295), False), mxy((-EXT, 975), False))
    lb, _ = find_line(fr, mxy((-EXT, 1295), True), mxy((-EXT, 975), True))
    o = ApiTypes.ButtonPairPlacementOption()
    r = pattern_api.PlaceButtonPairsOnEdge(fr, lb, fl, lh, float(EXT), [float(top + step * k) for k in range(n)], o)
    print('place', r[:400])
    return r

def details(fl, fr, kf, kb, colour=(0.20, 0.17, 0.15), lining=(0.33, 0.24, 0.13), topstitch=False):
    # welt pockets (outline + topstitch) and the watch pocket on the wearer's left
    for p, m in ((fl, False), (fr, True)):
        for (x0, z0, x1, z1) in ((70, 1048, 196, 1060),):
            pts = [mxy((x0, z0), m), mxy((x1, z1), m), mxy((x1, z1 + 16), m), mxy((x0, z0 + 16), m)]
            print('welt', p, pattern_api.CreateInternalShapeWithPoints(p, [(float(a), float(b), 0) for a, b in pts], True))
    pts = [mxy((92, 1196), False), mxy((172, 1204), False), mxy((172, 1218), False), mxy((92, 1210), False)]
    print('watch', pattern_api.CreateInternalShapeWithPoints(fl, [(float(a), float(b), 0) for a, b in pts], True))
    print('ts styles', pattern_api.GetTopstitchStyleList())
    if topstitch:
        for p in (fl, fr):
            for L in lines(p)['lines']:
                print('ts', p, L['lineIndex'], pattern_api.AddSegmentTopstitch(p, L['lineIndex'], 0))
    for k, c in ((kf, colour), (kb, lining)):
        for face in (0, 1, 2):
            print('col', k, face, fabric_api.SetFabricPBRMaterialBaseColor(k, face, c[0], c[1], c[2], 1.0))

# Shirt front ("dickey"): a false shirt front with a band collar, worn under the waistcoat. Period-correct (c.1900) and it
# fills the V where the MetaHuman base body would otherwise show. Full-width panels, symmetric; front +x = wearer's left.
SF = [(-110, 1230, S), (110, 1230, S), (112, 1420, C), (118, 1527, S), (82, 1562, S), (72, 1594, S),
      (40, 1548, C), (0, 1524, S), (-40, 1548, C), (-72, 1594, S), (-82, 1562, S), (-118, 1527, S), (-112, 1420, C)]
SB = [(-110, 1400, S), (110, 1400, S), (118, 1527, S), (82, 1562, S), (72, 1594, S),
      (40, 1586, C), (0, 1582, S), (-40, 1586, C), (-72, 1594, S), (-82, 1562, S), (-118, 1527, S)]
def shirt(A, fab='V2_Woven_Poplin_1', off=12):
    sf = pat('ShirtFront', P(SF), 'Body_Front_Center_2', A, None, None, None, 'Curved')
    sb = pat('ShirtBack', P(SB), 'Body_Back_Center_2', A, None, None, None, 'Curved')
    for s in (1, -1):
        sewpts(sf, mxy((118 * s, 1527), False), mxy((82 * s, 1562), False), sb, mxy((-118 * s, 1527), False), mxy((-82 * s, 1562), False))  # shoulder
        sewpts(sf, mxy((82 * s, 1562), False), mxy((72 * s, 1594), False), sb, mxy((-82 * s, 1562), False), mxy((-72 * s, 1594), False))  # collar side
    k = fabric_api.AddFabric(FAB + fab + '.zfab'); fabric_api.SetFabricName(k, 'shirt')
    for p in (sf, sb): fabric_api.AssignFabricToPattern(k, p, 0); pattern_api.SetPatternLayer(p, 0)
    return sf, sb
