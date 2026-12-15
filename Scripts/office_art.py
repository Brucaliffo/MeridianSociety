"""Generate original procedural rain-on-frosted-glass transmission map."""
from pathlib import Path
import math,random,struct,zlib
p=Path(__file__).parent/'Art'
p.mkdir(exist_ok=True)
rng=random.Random(1905)
w,h=1024,1536
rows=[bytearray(w*3) for y in range(h)]
for y,row in enumerate(rows):
    for x in range(w):
        i=x*3
        v=196-104*y/h+8*math.sin(x*.012+y*.002)+rng.gauss(0,2)
        row[i:i+3]=bytes([int(v*.64),int(v*.84),int(v*1.08)])
def spot(x,y,r,alpha,fall):
    for j in range(max(0,y-r*fall),min(h,y+r*fall+1)):
        line=rows[j]
        for k in range(max(0,x-r),min(w,x+r+1)):
            a,b=(k-x)/r,(j-y)/(r*fall)
            d=a*a+b*b
            if d>1:continue
            f=alpha*(1-d*.8)
            tone=245 if b>.23 else 58 if b<-.1 else 140
            for c in range(3):
                i=k*3+c
                line[i]=int(line[i]*(1-f)+tone*f)
for _ in range(240):
    x,y=rng.randrange(w),rng.randrange(h)
    for i in range(rng.randrange(20,440)):
        x+=rng.choice([0,0,0,0,0,0,1,-1])
        spot(x,y+i,2,.19,1)
    spot(x,y+i,4,.85,2)
for _ in range(27000):
    spot(rng.randrange(w),rng.randrange(h),rng.choice([1,1,1,2,2,3,4]),rng.uniform(.24,.96),rng.choice([1,1,2]))
def chunk(tag,b):
    return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b))
(p/'T_Rain.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+r for r in rows)))+chunk(b'IEND',b''))
