# Phase V step 6: macro-detail cameras (100 mm, after-only) and their sequences.
in_slice()
MACRO={
 'Grain':   dict(loc=(-22,-168,98),  target=(4,-140,80.5),  focal=100,fstop=8.0,iso=6400,shutter=8),
 'Leather': dict(loc=(104,-82,94),   target=(139,-58,72),   focal=100,fstop=8.0,iso=6400,shutter=8),
 'Blotting':dict(loc=(28,-118,108),  target=(56,-90,81),    focal=100,fstop=8.0,iso=6400,shutter=8),
 'Post':    dict(loc=(100,-140,104), target=(72,-108,81.3), focal=100,fstop=8.0,iso=6400,shutter=8),
}
for n,s in MACRO.items():
  camera('C_'+n,tier='prod',**s);camera('M_'+n,tier='max',**s)
sequence('LS_MacroProd',['C_'+n for n in MACRO]);sequence('LS_MacroMax',['M_'+n for n in MACRO])
assert LES.save_current_level()
cams=json.loads((DOC/'cameras.json').read_text());cams['macro']=MACRO;cams['macro_order']=list(MACRO)
(DOC/'cameras.json').write_text(json.dumps(cams,indent=1))
submit(u.load_asset(FOLDER+'/LS_MacroProd'),'MacroPreview',width=1280,temporal=1,warm=16)
list(MACRO)
