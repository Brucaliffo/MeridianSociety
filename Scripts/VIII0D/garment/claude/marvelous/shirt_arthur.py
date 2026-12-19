# Arthur's day shirt, c.1905: full front with band collar (studs and placket are texture detail), back, set-in sleeves with
# gathered cuffs. Body coordinates (x from centre, z height) in mm as in vest2_arthur.py; front +x = wearer's left, back mirrored.
# Sleeve and cuff are in their own flat coordinates (x across, y along the arm, cap at the top).
from mdh import *
S, C = 0, 2
Z0 = 1056
BT = 72   # back collar band: top half-width
def half(L):  # right half (x>=0) listed from the bottom centre to the top centre -> full symmetric outline
    R = [(-x, z, c) for x, z, c in reversed(L[1:-1])]
    return L + R
FS = half([(0, 1010, S), (120, 1015, C), (238, 1035, S), (226, 1150, C), (248, 1290, S), (200, 1330, C), (184, 1420, C),
           (195, 1503, S), (82, 1562, S), (72, 1528, C), (30, 1495, C), (0, 1494, S)])
# front of the stand collar, cut along the neckline the texture marks; interfaced like the back band
CFR = half([(0, 1494, S), (30, 1495, C), (72, 1528, C), (82, 1562, S), (72, 1594, S), (40, 1548, C), (0, 1524, S)])
BS = half([(0, 1025, S), (110, 1030, C), (210, 1035, S), (195, 1150, C), (215, 1290, S), (205, 1340, C), (196, 1420, C),
           (195, 1503, S), (82, 1562, S), (40, 1554, C), (0, 1544, S)])
# back of the stand collar: its own interfaced (strengthened) band, sewn to the back neckline and to the band ends of the front.
# Its top is shorter than its base so the band leans in to the nape.
CB = half([(0, 1544, S), (40, 1554, C), (82, 1562, S), (BT, 1594, S), (32, 1588, C), (0, 1586, S)])
SW, SH, SB, CAP = 195, 410, 135, 515          # sleeve half-width at the underarm, underarm height, half-width at the cuff, cap top. v41: cut to the arm (Arthur shoulder-wrist 46-50 cm in A-pose) so no spare length folds on the forearm; in game the cuff is slid onto the hand base by sleeve_slide in Blender
SL = [(-SB, 0, S), (SB, 0, S), (SW, SH, S), (130, SH + 63, C), (45, CAP, C), (0, CAP, S), (-45, CAP, C), (-130, SH + 63, C), (-SW, SH, S)]
CW, CH = 120, 65
CF = [(-CW, 0, S), (CW, 0, S), (CW, CH, S), (-CW, CH, S)]
def P(L): return [(x, z - Z0, c) for x, z, c in L]
def b(p): return (p[0], p[1] - Z0)
def full_shirt(A, fab='V2_Woven_Poplin_1', cap_front=1, collar_elastic=0, stiff_collar=True, stiff_front=True):
    sf = pat('ShirtFront', P(FS), 'Body_Front_Center_2', A, None, None, None, 'Curved')
    sb = pat('ShirtBack', P(BS), 'Body_Back_Center_2', A, None, None, None, 'Curved')
    cb = pat('CollarBack', P(CB), 'Neck_Back', A, None, None, None, 'Curved')
    cf_ = pat('CollarFront', P(CFR), 'Neck_Front', A, None, None, None, 'Curved')
    pieces = [sf, sb, cb, cf_]
    for s in (1, -1):
        sewpts(sb, b((-82 * s, 1562)), b((0, 1544)), cb, b((-82 * s, 1562)), b((0, 1544)))  # back neckline
        sewpts(sf, b((82 * s, 1562)), b((0, 1494)), cf_, b((82 * s, 1562)), b((0, 1494)))    # front neckline
    for s, side in ((1, 'L'), (-1, 'R')):
        sewpts(sf, b((82 * s, 1562)), b((195 * s, 1503)), sb, b((-82 * s, 1562)), b((-195 * s, 1503)))   # shoulder
        sewpts(cf_, b((82 * s, 1562)), b((72 * s, 1594)), cb, b((-82 * s, 1562)), b((-BT * s, 1594)))    # collar band ends
        sewpts(sf, b((238 * s, 1035)), b((248 * s, 1290)), sb, b((-210 * s, 1035)), b((-215 * s, 1290)))  # side seam
        sl = pat('Sleeve_' + side, SL, 'Arm_Outside_1_' + side, A, None, None, None, 'Curved')
        cf = pat('Cuff_' + side, CF, 'Wrist_Outside_' + side, A, None, None, None, 'Curved')
        f = SW * s * cap_front
        sewpts(sf, b((248 * s, 1290)), b((195 * s, 1503)), sl, (f, SH), (0, CAP))      # front armhole
        sewpts(sb, b((-215 * s, 1290)), b((-195 * s, 1503)), sl, (-f, SH), (0, CAP))   # back armhole
        sewpts(sl, (SW, SH), (SB, 0), sl, (-SW, SH), (-SB, 0))                         # underarm seam
        sewpts(cf, (CW, 0), (CW, CH), cf, (-CW, 0), (-CW, CH))                         # cuff ends (closed cuff)
        sewpts(sl, (-SB, 0), (SB, 0), cf, (-CW, CH), (CW, CH))                         # sleeve into cuff (gathered)
        pieces += [sl, cf]
    k = fabric_api.AddFabric(FAB + fab + '.zfab'); fabric_api.SetFabricName(k, 'shirt')
    for p in pieces: fabric_api.AssignFabricToPattern(k, p, 0); pattern_api.SetPatternLayer(p, 0)
    if collar_elastic:  # back of the band collar: an elastic top edge pulls the band in to the nape instead of standing off it
        for s in (1, -1):
            li, _ = find_line(cb, b((BT * s, 1594)), b((0, 1586)))
            ln = next(l['length'] for l in lines(cb)['lines'] if l['lineIndex'] == li)
            pattern_api.SetPatternPieceElastic(cb, li, True)
            pattern_api.SetPatternPieceElasticTotalLength(cb, li, float(ln * collar_elastic))
            print('elastic', li, round(ln), '->', round(ln * collar_elastic))
    if stiff_collar:
        for p in (cb, cf_): pattern_api.SetPatternStrengthen(p, True)
    if stiff_front: pattern_api.SetPatternStrengthen(sf, True)   # starched shirt front (bosom), as worn c.1905
    for p in pieces:
        L = lines(p)['lines']; print('lines', p, [(l['lineIndex'], round(l.get('length', 0))) for l in L][:20])
    return pieces
