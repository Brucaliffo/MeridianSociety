"""Phase VII-B backing geometry (after the walls move 0.3 cm into the room). Prints JSON for fix_prod.py.
Backing: opaque boxes 1 cm beyond the outermost trim of each wall, over the ceiling and under the floor, with the window
openings (x 38..110, z 136..268, measured on the rendered module) left clear by 18 cm. Corner fillers close the empty
notches between the wall ends. Seam backers sit 0.5 mm behind the wallpaper plane at each in-plane module joint, in the
wall's own colours, so a rasterisation crack shows wall rather than sky."""
import json
Z0,Z1=-26,366
b=[]
b.append([[-348,282,Z0],[348,296,Z1]])            # north
b.append([[332,-283,Z0],[346,296,Z1]])            # east
# west: the doorway (leaf y -51..51, z 0..258) stays open into a closed dark vestibule, so the doorway keeps its Phase IV
# clearances (routes are swept to x -365 with the door open) and a crack round the leaf shows a dark passage, not sky
b.append([[-346,-283,Z0],[-332,-72,Z1]]);b.append([[-346,72,Z0],[-332,296,Z1]]);b.append([[-346,-72,280],[-332,72,Z1]])
b.append([[-440,-114,Z0],[-426,114,Z1]])           # vestibule back wall
b.append([[-426,-114,Z0],[-332,-100,Z1]]);b.append([[-426,100,Z0],[-332,114,Z1]])   # vestibule sides
b.append([[-426,-100,351],[-346,100,Z1]]);b.append([[-426,-100,Z0],[-348,100,-11]])  # vestibule ceiling and floor
# south (window wall): no sheet. Every version of one (deep slab, flush sheet around the openings, flush sheet on the end
# modules) was visible through the glass at some angle (first-person shots, backing_visible.py), because the window
# modules' real outer face lies inside the trims. The wall's cracks are covered without it: corners by the corner fillers,
# module joints by the seam backers inside the wall, wall-to-ceiling and wall-to-floor lines by the ceiling and floor slabs.
b.append([[-348,-283,351],[348,296,Z1]])          # over the ceiling (flush with the window wall's outer face: no overhang to shade its reveals)
b.append([[-348,-283,Z0],[348,296,-11]])          # under the floor
for sx in (-1,1):                                  # corner notches between the wall ends
  for sy in (-1,1):
    xs=sorted((sx*300.2,sx*332));ys=sorted((sy*250.2,-281.7 if sy<0 else 282))
    b.append([[xs[0],ys[0],-11],[xs[1],ys[1],351]])
seams=[]
bands=((-1,113.9,'wood'),(113.9,317.2,'paper'),(317.2,341,'wood'))
def seam(axis,at,plane,inward,depth=29.5):
  # plane: wallpaper plane coordinate after the move; the backer fills the joint from 0.5 mm behind the paper through the
  # wall's thickness (29.5 cm), 4 cm wide, so an oblique ray through a crack cannot pass into the hollow module and out
  for z0,z1,k in bands:
    if axis=='x':   # joint at x=at on a north/south wall
      y=sorted((plane+inward*0.05,plane+inward*depth));seams.append([[at-2,y[0],z0],[at+2,y[1],z1],k])
    else:           # joint at y=at on an east/west wall
      x=sorted((plane+inward*0.05,plane+inward*depth));seams.append([[x[0],at-2,z0],[x[1],at+2,z1],k])
seam('x',0,249.7,1)                               # north
for x in (-150,0,150):seam('x',x,-250.39,-1,9.6)  # window wall: stop at y -259.99, in front of the glass plane (-260.6),
# because the window modules have no outer skin and anything beyond the glass plane is visible through the glass;       # south: behind the window modules' paper plane (-250.39), the deeper one
seam('y',0,299.7,1)                               # east
for y in (-83.33,83.33):seam('y',y,-299.7,-1)     # west
print(json.dumps(dict(backing=b,seams=seams)))
