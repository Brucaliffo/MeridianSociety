# Phase V step 2: photographic cameras (production and maximum-quality twins) and their sequences.
in_slice()
SHOTS={
 'Wide':  dict(loc=(-150,40,150), target=(60,-90,70),  focal=24,fstop=4.0,iso=6400,shutter=30),
 'Desk':  dict(loc=(-5,-25,125),  target=(52,-62,82),  focal=50,fstop=4.0,iso=6400,shutter=30),
 'Brass': dict(loc=(-5,-45,102),  target=(41,5,92),  focal=85,fstop=4.0,iso=6400,shutter=30),
 'Chair': dict(loc=(70,10,120),   target=(201,-56,60), focal=35,fstop=4.0,iso=6400,shutter=30),
 'Window':dict(loc=(-10,-150,150),target=(55,-240,160),focal=35,fstop=5.6,iso=6400,shutter=30),
}
order=list(SHOTS)
for n,s in SHOTS.items():
  camera('C_'+n,tier='prod',**s)
  camera('M_'+n,tier='max',**s)
sequence('LS_SliceProd',['C_'+n for n in order])
sequence('LS_SliceMax',['M_'+n for n in order])
assert LES.save_current_level()
(DOC).mkdir(parents=True,exist_ok=True)
(DOC/'cameras.json').write_text(json.dumps(dict(order=order,shots=SHOTS,sensor='36 x 20.25 mm',note='EV100 = log2(N^2/t) - log2(ISO/100)'),indent=1))
submit(u.load_asset(FOLDER+'/LS_SliceProd'),'Preview',width=1280,temporal=1,warm=16)
order
