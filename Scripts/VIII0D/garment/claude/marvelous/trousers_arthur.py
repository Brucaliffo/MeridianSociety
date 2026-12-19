# Arthur's dress trousers, c.1905: high rise (waist at the natural waist, hidden under the waistcoat), braces worn (no belt),
# straight narrow leg, no turn-ups. Four panels (front and back for each leg).
# Drafted per leg in body coordinates (mm): x outward from the centre front/back line, z height from the floor.
# Front +x = wearer's left, as in shirt_arthur.py; the back is seen from behind, so the left-leg back is mirrored.
# Hem 172 front / 115 back at the seams, curved down to ~77 at the centre back (a dropped back hem that falls over the heel), hem round 468 mm (wide enough to pass over the shoe): simulated on the avatar wearing the shoes (MH_arthurshod), the back falls straight past the heel to mid-shoe.
# Arthur (MH_arthur.obj): waist ~820 at z 1150, seat ~915 at z 940, crotch ~870, knee ~480, ankle ~100.
from mdh import *
S, C = 0, 2
TZ = 600   # vertical offset to keep the 2D layout near the origin
# front, left leg
TF = [(22, 172, S), (240, 172, S), (245, 480, S), (234, 800, C), (228, 950, S), (222, 1060, C), (205, 1150, S),
      (100, 1152, C), (0, 1150, S), (0, 950, S), (-4, 880, C), (-48, 848, S), (-15, 700, C), (25, 480, S)]
# back, left leg, drafted with x outward (mirrored when built); the waist rises to the centre back for the seat
TB = [(10, 115, S), (135, 40, C), (260, 115, S), (255, 480, S), (262, 800, C), (258, 950, S), (250, 1060, C), (232, 1140, S),
      (130, 1162, C), (25, 1185, S), (0, 950, S), (-20, 843, C), (-122, 822, S), (-40, 680, C), (15, 480, S)]
def T(L, sx=1): return [(sx * x, z - TZ, c) for x, z, c in L]
WF, WB, WH = 195, 210, 40   # waistband: front and back lengths per side (total 810), height
# one interfaced waistband round the waist, centred at the centre front and closed at the centre back (+x = wearer's left)
WBAND = [(-WF - WB, 0, S), (-WF, 0, S), (0, 0, S), (WF, 0, S), (WF + WB, 0, S), (WF + WB, WH, S), (0, WH, S), (-WF - WB, WH, S)]
def full_trousers(A, fab='V2_Woven_Twill_1', waist_elastic=0, band=True, arr=('Leg_Front_', 'Leg_Back_'), back_off=None):
    # back_off: start the back panels this far (mm) from the leg, so with the shoes on the avatar the hem begins outside the heel
    # counter (cloth that starts inside a collider stays inside it)
    pcs = {}
    for side, s in (('L', 1), ('R', -1)):
        f = pat('TrouserFront_' + side, T(TF, s) if s == 1 else mirror(T(TF)), arr[0] + side, A, None, None, None, 'Curved')
        b = pat('TrouserBack_' + side, mirror(T(TB)) if s == 1 else T(TB), arr[1] + side, A, None, None if back_off is None else 55, back_off, 'Curved')
        pcs[side] = (f, b, s)
    def pf(x, z, s): return (s * x, z - TZ)        # point on a front panel of side s
    def pb(x, z, s): return (-s * x, z - TZ)       # point on a back panel of side s (mirrored for the left leg)
    for side, (f, b, s) in pcs.items():
        sewpts(f, pf(240, 172, s), pf(245, 480, s), b, pb(260, 115, s), pb(255, 480, s))       # side seam, lower leg
        sewpts(f, pf(245, 480, s), pf(228, 950, s), b, pb(255, 480, s), pb(258, 950, s))     # side seam, thigh
        sewpts(f, pf(228, 950, s), pf(205, 1150, s), b, pb(258, 950, s), pb(232, 1140, s))   # side seam, hip
        sewpts(f, pf(-48, 848, s), pf(25, 480, s), b, pb(-122, 822, s), pb(15, 480, s))      # inseam, thigh
        sewpts(f, pf(25, 480, s), pf(22, 172, s), b, pb(15, 480, s), pb(10, 115, s))           # inseam, lower leg
    fL, bL, _ = pcs['L']; fR, bR, _ = pcs['R']
    sewpts(fL, pf(0, 1150, 1), pf(0, 950, 1), fR, pf(0, 1150, -1), pf(0, 950, -1))           # centre front (fly)
    sewpts(fL, pf(0, 950, 1), pf(-48, 848, 1), fR, pf(0, 950, -1), pf(-48, 848, -1))         # front crotch
    sewpts(bL, pb(25, 1185, 1), pb(0, 950, 1), bR, pb(25, 1185, -1), pb(0, 950, -1))         # centre back seam
    sewpts(bL, pb(0, 950, 1), pb(-122, 822, 1), bR, pb(0, 950, -1), pb(-122, 822, -1))       # back crotch
    pieces = [fL, bL, fR, bR]
    if band:
        wb = pat('Waistband', WBAND, 'Body_Front_Waist', A, None, None, None, 'Curved')
        for side, (f, b, s) in pcs.items():
            sewpts(wb, (0, 0), (s * WF, 0), f, pf(0, 1150, s), pf(205, 1150, s))
            sewpts(wb, (s * WF, 0), (s * (WF + WB), 0), b, pb(232, 1140, s), pb(25, 1185, s))
        sewpts(wb, (WF + WB, 0), (WF + WB, WH), wb, (-WF - WB, 0), (-WF - WB, WH))   # closed at the centre back
        pattern_api.SetPatternStrengthen(wb, True)
        pieces.append(wb)
    k = fabric_api.AddFabric(FAB + fab + '.zfab'); fabric_api.SetFabricName(k, 'wool_trousers')
    for p in pieces: fabric_api.AssignFabricToPattern(k, p, 0)
    if waist_elastic:   # the waistband grips the waist (braces hold it in life; here the top edge is drawn in slightly)
        for side, (f, b, s) in pcs.items():
            for p, a0, a1 in ((f, pf(205, 1150, s), pf(0, 1150, s)), (b, pb(232, 1140, s), pb(25, 1185, s))):
                li, _ = find_line(p, a0, a1)
                ln = next(l['length'] for l in lines(p)['lines'] if l['lineIndex'] == li)
                pattern_api.SetPatternPieceElastic(p, li, True)
                pattern_api.SetPatternPieceElasticTotalLength(p, li, float(ln * waist_elastic))
                print('waist', p, round(ln), '->', round(ln * waist_elastic))
    for p in pieces:
        print('lines', p, [(l['lineIndex'], round(l.get('length', 0))) for l in lines(p)['lines']])
    return pieces
