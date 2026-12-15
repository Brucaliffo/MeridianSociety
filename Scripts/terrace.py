"""Distant backcloth, projected beyond the rain glass for parallax."""
import struct,zlib,random
from pathlib import Path
w,h=2048,768
rng=random.Random(1905)
rows=[bytearray(bytes((100-y//17,131-y//14,161-y//13))*w) for y in range(h)]
def rect(x,y,a,b,col):
 for j in range(max(y,0),min(h,y+b)):
  n=min(w,x+a)-max(x,0)
  if n>0:rows[j][max(0,x)*3:max(0,x)*3+n*3]=bytes(col)*n
for step,top,tone in [(95,320,65),(164,370,42)]:
 for x in range(-20,w,step):
  y=top+rng.randrange(-55,52)
  v=tone+rng.randrange(-5,7)
  c=(v,v+18,v+33)
  rect(x,y,step,h,c)
  rect(x+10,y-23,step-20,28,c)
  rect(x+11,y-60,22,55,c)
  rect(x+8,y-62,28,5,c)
  for i in [12,22]:rect(x+i,y-73,7,13,c)
  for j in range(4):
   b=y+13+j*96
   rect(x,b-9,step,4,(v-8,v+9,v+24))
   for k in range(3):
    left=x+step*k//3+11
    color=(142,108,66) if rng.random()<.1 else (v-17,v,v+16)
    rect(left,b+4,step//3-22,53,color)
    rect(left,b+27,step//3-22,3,c)
    rect(left+(step//3-22)//2,b,2,58,c)
def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
(Path(__file__).parent/'Art/T_Terrace.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+r for r in rows)))+chunk(b'IEND',b''))

