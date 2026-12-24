"""python tools/zoom.py OUT.png SCALE PER_ROW TIM_NAME...   (names as in work/tims, e.g. GAME_WINDOW.TIM_00)"""
import sys,os
from PIL import Image
out,sc,per=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
im=[Image.open(f'work/tims/{n}.png').convert('RGB') for n in sys.argv[4:]]
w=max(i.width for i in im)*sc+8;rows=[im[i:i+per] for i in range(0,len(im),per)]
hs=[max(i.height for i in r)*sc+8 for r in rows]
s=Image.new('RGB',(w*per,sum(hs)),(90,0,90));y=0
for r,h in zip(rows,hs):
    for k,i in enumerate(r): s.paste(i.resize((i.width*sc,i.height*sc),0),(k*w,y))
    y+=h
s.save(out)
