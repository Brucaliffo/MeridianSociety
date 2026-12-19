# Arthur's waistcoat for Marvelous (mm, pattern y=0 at the front point, x outward toward the side seam)
import sys; sys.path.insert(0, 'C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/ClaudeWardrobe/marvelous')
import importlib, mdh; importlib.reload(mdh)
from mdh import *
F = [(0,-30,0),(120,20,0),(245,40,0),(235,150,0),(250,290,0),(205,330,0),(180,385,0),(168,450,0),(162,510,0),(70,555,0),(30,420,0),(0,250,0)]
B = [(0,40,0),(245,40,0),(235,150,0),(250,290,0),(215,345,0),(185,420,0),(170,515,0),(75,570,0),(0,560,0)]
def mx(p): return (-p[0], p[1])
def build(body, Y=56, off=30):
    A = new(body)
    fl = pat('VestFront_L', F, 'Body_Front_2_L', A, None, Y, off, 'Curved')
    fr = pat('VestFront_R', mirror(F), 'Body_Front_2_R', A, None, Y, off, 'Curved')
    bl = pat('VestBack_L', mirror(B), 'Body_Back_2_L', A, None, Y, off, 'Curved')
    br = pat('VestBack_R', B, 'Body_Back_2_R', A, None, Y, off, 'Curved')
    for f, b, m in ((fl, bl, True), (fr, br, False)):
        fx = (lambda p: p) if m else mx; bx = mx if m else (lambda p: p)
        print('side', sewpts(f, fx((245,40)), fx((235,150)), b, bx((245,40)), bx((235,150))), sewpts(f, fx((235,150)), fx((250,290)), b, bx((235,150)), bx((250,290))))
        print('shoulder', sewpts(f, fx((162,510)), fx((70,555)), b, bx((170,515)), bx((75,570))))
    print('cb', sewpts(bl, (0,40), (0,560), br, (0,40), (0,560)))
    print('cf', sewpts(fl, (0,-30), (0,250), fr, (0,-30), (0,250)))
    fabric('V2_Woven_Twill_1', [fl, fr, bl, br], 'wool_vest')
    return fl, fr, bl, br
