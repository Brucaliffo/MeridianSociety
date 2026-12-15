"""Phase VII-B inspection shots for the real player camera (-MeridianShots). Every position is snapped to the nearest
reachable cell of Documentation/Office/VII/navmap.json, and the view aims at a target point from the 170 cm eye.
python Scripts/VIIB/shotlist.py > Saved/VIIB/shots.txt"""
import json,math
cells=json.load(open('Documentation/Office/VII/navmap.json'))['cells_list']
def snap(x,y):return min(cells,key=lambda c:(c[0]-x)**2+(c[1]-y)**2)
S=[  # name, stand (x,y), look-at (x,y,z), turn deg/s, walk (x,y)
 # reported: paintings on the north wall and over the fireplace, oblique and close
 ('paint_north_oblique_w',(-250,190),(150,245,200)),
 ('paint_north_oblique_e',(185,195),(-120,245,170)),
 ('paint_long_close',(140,195),(150,243,210)),
 ('paint_square_close',(-110,195),(-112,243,160)),
 ('paint_medium_side',(-60,200),(-14,243,200)),
 ('paint_fireplace_side',(185,60),(238,119,225)),
 ('paint_fireplace_side2',(185,190),(238,119,225)),
 # reported: clock and candlesticks on the mantelpiece
 ('mantel_front',(185,119),(226,119,142)),
 ('mantel_oblique_s',(185,40),(226,119,145)),
 ('mantel_oblique_n',(185,195),(226,119,145)),
 ('mantel_low',(120,119),(226,119,141)),
 # reported: the exterior through both windows
 ('window_w_level',(-75,-205),(-75,-600,260)),
 ('window_w_up',(-75,-205),(-75,-500,560)),
 ('window_w_left',(-20,-205),(-400,-600,350)),
 ('window_e_level',(75,-205),(75,-600,260)),
 ('window_e_up',(75,-205),(75,-500,560)),
 ('window_e_right',(20,-205),(400,-600,350)),
 ('window_far',(0,-60),(0,-600,330)),
 ('window_far_up',(0,-130),(0,-600,520)),
 # architecture: corners, ceiling, floor, skirting, frames
 ('corner_ne_up',(175,195),(300,250,330)),
 ('corner_ne_down',(175,195),(300,250,0)),
 ('corner_nw_up',(-260,195),(-300,250,330)),
 ('corner_nw_down',(-260,195),(-300,250,0)),
 ('corner_se_up',(175,-200),(300,-250,330)),
 ('corner_se_down',(175,-200),(300,-250,0)),
 ('corner_sw_up',(-260,-200),(-300,-250,330)),
 ('corner_sw_down',(-260,-200),(-300,-250,0)),
 ('ceiling_centre',(0,30),(0,30.5,340)),
 ('ceiling_north',(0,150),(0,250,335)),
 ('ceiling_east',(150,-40),(300,-40,335)),
 ('seam_north_mid',(0,195),(0,250,150)),
 ('seam_east_mid',(185,-20),(300,0,150)),
 ('skirting_north',(-200,195),(200,250,5)),
 ('skirting_west',(-260,150),(-300,-200,5)),
 ('door_frame',(-200,0),(-300,0,200)),
 ('door_frame_up',(-240,30),(-300,0,300)),
 ('window_frame_w',(-120,-205),(-75,-250,150)),
 ('window_frame_e',(120,-205),(75,-250,150)),
 ('window_wall_mid',(0,-205),(0,-250,250)),
 ('bookshelf_side',(185,-150),(265,-104,200)),
 ('desk_close',(100,-60),(44,-60,80)),
 ('floor_overview',(-230,-40),(150,60,0)),
]
M=[  # moving shots: turning (deg/s) or walking, captured in motion
 ('move_turn_ne',(170,190),(300,250,300),25,None),
 ('move_turn_sw',(-255,-195),(-300,-250,300),-25,None),
 ('move_turn_window',(0,-200),(-75,-600,300),20,None),
 ('move_walk_north',(-240,190),(150,245,230),0,(1,0)),
 ('move_walk_mantel',(150,40),(226,119,145),0,(0,1)),
]
def aim(s,t):
  dx,dy,dz=t[0]-s[0],t[1]-s[1],t[2]-170
  return math.degrees(math.atan2(dy,dx)),math.degrees(math.atan2(dz,math.hypot(dx,dy)))
print('# name x y yaw pitch [turn walk_x walk_y]')
for n,s,t in S:
  s=snap(*s);y,p=aim(s,t);print(f'{n} {s[0]} {s[1]} {y:.2f} {p:.2f}')
for n,s,t,turn,w in M:
  s=snap(*s);y,p=aim(s,t);print(f'{n} {s[0]} {s[1]} {y:.2f} {p:.2f} {turn} {w[0] if w else 0} {w[1] if w else 0}')
