# helpers used by bridge jobs (runs inside Marvelous Designer)
import import_api, export_api, utility_api, pattern_api, fabric_api, ApiTypes, json
ROOT = 'C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/ClaudeWardrobe/marvelous/'
def new(body):
    utility_api.NewProject()
    o = ApiTypes.ImportExportOption(); o.ImportObjectType = 0; o.scale = 10.0; o.bAutoTranslate = False; o.bAddArrangementPoints = True
    assert import_api.ImportOBJ(ROOT + 'avatars/MH_%s.obj' % body, o)
    global ARR
    ARR = {a['ArrangementName']: a for a in map(dict, pattern_api.GetArrangementList())}
    return {k: int(a['ArrangementIndex']) for k, a in ARR.items()}
def pat(name, pts, arr=None, A=None, x=None, y=None, offset=None, shape='Curved'):
    i = pattern_api.CreatePatternWithPoints([(float(a), float(b), int(c)) for a, b, c in pts])
    pattern_api.SetPatternPieceName(i, name)
    pattern_api.SelectPatternViaIndex(i, False)
    if arr is not None:
        pattern_api.SetArrangement(i, A[arr])
        if y is not None:
            if x is None: x = int(float(ARR[arr]['ArrangementOffsetX']))  # X = position around the body, keep the point's default
            pattern_api.SetArrangementPosition(i, int(x), int(y), int(offset))
        pattern_api.SetArrangementShapeStyle(i, shape)
    return i
def lines(i): return json.loads(pattern_api.GetPatternLineInfo(i))
def sew(a, la, b, lb, da=True, db=True):
    r = pattern_api.AddSeamlinePairGroup(a, la, b, lb, da, db); return r
def snap(name):
    return export_api.ExportSnapshot3D(ROOT + 'shots/' + name + '.png')
def export(name):
    o = ApiTypes.ImportExportOption(); o.bExportGarment = True; o.bExportAvatar = False; o.bSingleObject = False
    o.weldType = ApiTypes.FULLY_WELDED; o.bThin = True; o.bClothUnifiedUVCoordinates = True; o.scale = 0.1
    return export_api.ExportOBJ(ROOT + 'garments/' + name + '.obj', o)
def views(name, n=4, w=600, h=800):
    return export_api.ExportTurntableImages(ROOT + 'shots/' + name + '.png', n, w, h, 0)
FAB = 'C:/Users/Public/Documents/MarvelousDesigner/New Assets/Fabric/'
def fabric(name, pats, label=None):
    k = fabric_api.AddFabric(FAB + name + '.zfab')
    if label: fabric_api.SetFabricName(k, label)
    for p in pats: fabric_api.AssignFabricToPattern(k, p, 0)
    return k
def bbox():
    b = utility_api.GetGarmentBoundingBox(); return [round(b.min.x), round(b.min.y), round(b.min.z), round(b.max.x), round(b.max.y), round(b.max.z)]
def yfor(point_top, L, c0=88, k=7.92):  # Leg_Skirt_* calibration: pattern centre = c0 + k*Y (mm)
    return round((point_top - L / 2 - c0) / k)
def pin_edge(p, x0, x1, y, n=8):
    ids = [pattern_api.AddPin(p, float(x0 + (x1 - x0) * t / (n - 1)), float(y)) for t in range(n)]
    return ids
def export_named(name):
    r = export(name)
    m = {'FABRIC_%d' % k: fabric_api.GetFabricName(k) for k in range(fabric_api.GetFabricCount())}
    json.dump(m, open(ROOT + 'garments/' + name + '.names.json', 'w'))
    return r, m
def mirror(P): return [(-x, y, c) for x, y, c in reversed(P)]
def find_line(i, a, b, tol=1.0):
    for L in lines(i)['lines']:
        s = (L['start']['x'], L['start']['y']); e = (L['end']['x'], L['end']['y'])
        def eq(p, q): return abs(p[0] - q[0]) < tol and abs(p[1] - q[1]) < tol
        if eq(s, a) and eq(e, b): return L['lineIndex'], True
        if eq(s, b) and eq(e, a): return L['lineIndex'], False
    raise ValueError('no line %s-%s in pattern %d' % (a, b, i))
def sewpts(pa, a0, a1, pb, b0, b1):
    la, da = find_line(pa, a0, a1); lb, db = find_line(pb, b0, b1)
    return sew(pa, la, pb, lb, da, db)
