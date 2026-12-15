from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
from pathlib import Path
import random
p=Path(__file__).parent
rng=np.random.default_rng(1405)
rnd=random.Random(141)
w,h=4096,3072
def noise(n,m):
 return np.array(Image.fromarray(rng.normal(size=(m,n)).astype('float32')).resize((w,h),Image.Resampling.BICUBIC))
y,x=np.ogrid[:h,:w]
edge=np.minimum(np.minimum(x%2048,2048-x%2048),np.minimum(y,h-y))
v=2.3*noise(31,25)+3*noise(360,382)+3.6*noise(1300,3072)+rng.normal(0,4,(h,w))-21*np.exp(-edge/57)-25*np.exp(-abs(x-2048)/83)
for _ in range(54):
 a,b=rnd.randrange(w),rnd.choice([rnd.randrange(h),rnd.randrange(250)])
 r=rnd.randrange(2,27)
 v[max(0,b-r):b+r,max(0,a-r):a+r]-=rnd.randint(8,28)*np.exp(-(((y[max(0,b-r):b+r]-b)/r)**2+((x[:,max(0,a-r):a+r]-a)/r)**2)*2)
im=Image.fromarray(np.stack([np.clip(k+v,0,255) for k in (211,195,161)],2).astype('uint8'))
d=ImageDraw.Draw(im)
black=(61,52,43);red=(133,66,46);blue=(58,69,76)
def text(x,y,s,font,size,ink=black,anc='lt'):
 d.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/'+font+'.TTF',size),fill=ink,anchor=anc)
for i in range(2):
 a=i*2048
 text(a+1024,176,'T H E    M E R I D I A N    S O C I E T Y','BASKVILL',60,black,'mt')
 text(a+1024,286,'PRIVATE INQUIRIES     \u00b7     LINCOLN\u2019S INN FIELDS','GARA',41,red,'mt')
 text(a+176,207,str(146+i),'GARA',43)
 for j in [375,385,2790,2800]:d.line((a+150,j,a+1898,j),black,width=3)
 for j in range(18):
  yy=682+j*115
  d.line((a+155,yy,a+1894,yy),(146,151,143),width=2)
 for xx in [a+365,a+374]:d.line((xx,468,xx,2790),red,width=2)
 text(a+190,505,'HOUR','GARABD',39)
 text(a+415,480,['Thursday, 9 November 1905','Friday, 10 November 1905'][i],'GARAIT',69)
 text(a+1820,484,'No. 417','GARAIT',61,red,'rt')
 text(a+1024,2860,'CONFIDENTIAL','GARA',37,black,'mt')
lines=[[
('4.15','Mrs Alderton called again this afternoon.'),('','She brought the key in a black envelope,'),('','tied with the same blue silk as before.'),('5.20','Sent H. to enquire at the reading room.'),('','The porter recalls a gentleman in grey,'),('','but will give no account of his visitor.'),('6.45','A cab from Holborn to the Embankment.'),('','Heavy rain. The steps were quite deserted.'),('','No trace of the boatman.'),('8.10','Returned to the office. On the blotter,'),('','a single visiting card with my own name'),('','written in a hand I recognised.'),('',''),('','I had locked the door myself.')],[
('7.30','Checked the seal on the cabinet.'),('','The wax is intact. The packet is gone.'),('8.00','At the Temple, to see Mr Bell.'),('','His clerk insists that no such client'),('','has ever been entered in their books.'),('9.10','Telegram from the station at Charing Cross.'),('','A second trunk arrived during the night.'),('','The initials on the lid are not hers.'),('',''),('','To be seen before noon'),('','The night porter at the hotel.'),('','The driver of the hansom, No. 36.'),('','The woman in the upstairs window.'),('',''),('','Do not send word to the house.')]]
for i,ls in enumerate(lines):
 for j,(hour,s) in enumerate(ls):
  a=i*2048
  text(a+190,720+j*115,hour,'GARAIT',55,black)
  text(a+420+rnd.randint(-8,24),709+j*115+rnd.randint(-5,5),s,'FRSCRIPT',81,blue if j<13 else black)
d.line((2470,1820,3085,1813),red,4)
d.line((434,2324,1280,2308),blue,3)
im.filter(ImageFilter.GaussianBlur(.68)).save(p/'T_Registry.png')
