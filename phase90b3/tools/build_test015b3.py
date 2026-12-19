#!/usr/bin/env python3
"""Test015-B.3: chest reward cinematic and native APU treasure jingle."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw
from build_test015b import Asm,word,sha,pix
from build_test015b2 import GLYPHS,rgb555,freq,MUSIC,TIMER,FX,FT,PREV
P=Path(__file__).resolve().parents[1]
REF=P/'roms/PocketDungeon-Test015-B.2.gbc'
OUT=P/'roms/PocketDungeon-Test015-B.3.gbc'
BASE_SHA='a969eb756c12789986da2723290a366a458e9f5b69d7a360a2c68cf7921df2a3'
ACTIVE,ITEM,PHASE,COUNT,OLDLCD,OLDY,OLDX,OLDVBK,OLDBGPI,DELAY=range(0xc390,0xc39a)
NAMES=['STEEL SWORD','LEATHER ARMOR','CHAINMAIL','GOLD SWORD','GOLD PLATE','15 GOLD','10 GOLD']
BG=(40,48,56)
BASE_PALS=[
 (BG,(64,72,80),(88,96,104),(144,152,160)),
 (BG,(136,88,32),(240,184,64),(255,248,200)),
 (BG,(16,16,24),(0,248,0),(248,248,248)),
 (BG,(56,28,16),(144,80,32),(248,192,72)),
 (BG,(40,40,56),(160,184,208),(248,248,255)),
 (BG,(112,80,32),(248,200,72),(255,248,224)),
 (BG,(32,40,48),(56,64,72),(80,88,96)),
 (BG,(32,40,48),(56,64,72),(80,88,96))
]
ITEM_PALS=[
 (BG,(40,48,72),(144,176,208),(240,248,255)),
 (BG,(88,40,24),(176,104,48),(255,208,128)),
 (BG,(48,64,80),(144,160,176),(240,248,255)),
 (BG,(120,64,16),(240,168,40),(255,248,160)),
 (BG,(112,64,24),(224,152,32),(255,248,176)),
 (BG,(112,64,16),(248,184,32),(255,248,144)),
 (BG,(112,64,16),(248,184,32),(255,248,144))
]
ARMORS=[(0,248,0),(208,136,64),(184,192,208),(248,200,40)]
THEMES=[BASE_PALS[0],(BG,(64,72,80),(104,112,128),(160,176,192)),(BG,(48,72,56),(80,120,80),(144,192,128)),(BG,(64,56,96),(112,96,144),(184,168,224)),(BG,(80,56,40),(128,88,48),(224,160,88))]
GLYPHS.update({'1':"00100 01100 00100 00100 00100 00100 01110",'5':"11111 10000 10000 11110 00001 00001 11110",'0':"01110 10001 10011 10101 11001 10001 01110"})

def art(item,phase):
 im=Image.new('L',(160,144),0);d=ImageDraw.Draw(im);attrs=[[0]*32 for _ in range(18)]
 def attr(x,y,w,h,p):
  for ty in range(y//8,(y+h-1)//8+1):
   for tx in range(x//8,(x+w-1)//8+1):attrs[ty][tx]=p
 def txt(s,y,scale=1):
  stride=8 if scale==1 else 6*scale
  w=len(s)*stride;x=((160-w)//16)*8 if scale==1 else (160-w)//2
  attr(x,y,w,7*scale+1,1)
  for k,c in enumerate(s):
   for j,row in enumerate(GLYPHS[c].split()):
    for i,v in enumerate(row):
     if v=='1':
      xx=x+k*stride+i*scale;yy=y+j*scale
      d.rectangle((xx+1,yy+1,xx+scale,yy+scale),fill=2)
      d.rectangle((xx,yy,xx+scale-1,yy+scale-1),fill=3)
 # Dungeon chamber frame and low-contrast stone floor; central art space clear.
 d.rectangle((2,2,157,141),outline=2);d.rectangle((5,5,154,138),outline=1)
 for y in (34,50,66,82,98):
  for x in (8,136):
   d.rectangle((x,y,x+15,y+11),outline=1);d.line((x+7,y,x+7,y+5),fill=1)
 d.line((16,111,143,111),fill=1)
 for x in (16,48,80,112,144):d.line((x,112,x-3,115),fill=1)
 txt('TREASURE!',12,2);txt(NAMES[item],120)
 # Chest opens beautifully, warm lining and gold clasp.
 attr(24,80,32,32,3)
 d.rectangle((27,88,53,108),fill=1,outline=3)
 d.rectangle((29,94,51,106),fill=2)
 d.polygon([(27,88),(30,80),(49,80),(53,88)],fill=2,outline=3)
 d.line((29,89,51,89),fill=1,width=2)
 d.line((33,94,33,107),fill=1,width=2);d.line((47,94,47,107),fill=1,width=2)
 d.rectangle((37,91,43,98),fill=3,outline=1);d.point((40,95),fill=1)
 # Faithful enlarged hero: existing approved head and body. Hands are redrawn
 # in a dedicated reaching or raised pose, keeping original round head.
 hero=Image.open(P/'assets/hero-existing.png').convert('RGBA')
 cols={(40,40,40,255):1,(0,248,0,255):2,(248,248,248,255):3,(0,0,0,0):0}
 attr(64,64,32,48,2)
 for y in range(16):
  for x in range(16):
   c=cols[hero.getpixel((x,y))]
   if c:d.rectangle((64+2*x,76+2*y,65+2*x,77+2*y),fill=c)
 # Rounded outlines and bright mitten hands. Final pose reaches right up to item.
 if phase>=2:
  for xx,dx,hand in [(65,1,75),(94,-1,85)]:
   d.line((xx+dx*3,98,xx,84,hand,66),fill=1,width=6)
   d.line((xx+dx*3,97,xx+dx,84,hand,66),fill=2,width=3)
   d.rounded_rectangle((hand-3,63,hand+3,70),radius=2,fill=3,outline=1)
 elif phase==1:
  d.line((68,99,63,86,61,76),fill=1,width=6);d.line((68,99,63,86,61,76),fill=2,width=3)
  d.rounded_rectangle((58,72,64,79),radius=2,fill=3,outline=1);attr(56,72,8,8,2)
 # 24x24 native item icons, deliberately distinct silhouette and metallic shades.
 ix,iy=[(24,56),(48,40),(72,40),(72,40)][phase]
 attr(ix,iy,24,24,4)
 icon=Image.new('L',(24,24),0);q=ImageDraw.Draw(icon)
 if item in (0,3):
  q.polygon([(18,1),(22,1),(22,5),(9,18),(5,14)],fill=2,outline=1)
  q.line((19,3,8,14),fill=3,width=2)
  q.polygon([(4,11),(13,20),(15,18),(6,9)],fill=3,outline=1)
  q.line((8,16,3,21),fill=1,width=4);q.line((7,17,3,21),fill=2,width=2)
  q.rectangle((1,20,4,23),fill=3,outline=1)
 elif item in (1,2,4):
  q.polygon([(3,3),(20,3),(21,5),(20,13),(17,18),(12,22),(7,18),(4,13),(2,5)],fill=2,outline=1)
  q.line((4,5,19,5,18,12,12,19,6,12,4,5),fill=3,width=2)
  if item==1:q.line((5,6,12,16,18,6),fill=1,width=2)
  elif item==2:
   for y in range(7,16,3):
    for x in range(7+(y%2)*2,18,4):q.rectangle((x,y,x+1,y+1),fill=1)
  else:q.polygon([(12,6),(16,11),(12,17),(8,11)],fill=3,outline=1)
 else:
  for x,y in ((2,10),(10,12),(7,2)):
   q.ellipse((x,y,x+11,y+11),fill=2,outline=1);q.arc((x+2,y+2,x+9,y+9),200,320,fill=3,width=2);q.line((x+5,y+3,x+5,y+8),fill=3)
 for y in range(24):
  for x in range(24):
   c=icon.getpixel((x,y))
   if c:im.putpixel((ix+x,iy+y),c)
 # Sparkles use item palette (light gold / cool metallic), new positions final phase.
 for x,y in ([(16,55),(56,69)] if phase==0 else [(39,39),(76,32)] if phase==1 else [(62,43),(101,56),(106,37)] if phase==2 else [(61,35),(105,48),(102,63)]):
  # avoid overwriting adjacent character/title palette tiles
  if x//8 in (7,8,9,10,11) and y>=64:continue
  attr((x//8)*8,(y//8)*8,8,8,5)
  d.line((x-2,y,x+2,y),fill=3);d.line((x,y-2,x,y+2),fill=3)
 return im,attrs

def graphics():
 atlas=[];frames={}
 for item in range(len(NAMES)):
  for phase in range(4):
   im,attrs=art(item,phase);mp=bytearray();at=bytearray()
   for y in range(18):
    for x in range(20):
     t=pix([[im.getpixel((x*8+i,y*8+j)) for i in range(8)] for j in range(8)])
     if t not in atlas:atlas.append(t)
     idx=atlas.index(t);mp.append(idx%128);at.append(attrs[y][x]|(8 if idx>=128 else 0))
    mp.extend(bytes(12));at.extend(bytes(12))
   frames[item,phase]=(bytes(mp),bytes(at))
 assert len(atlas)<=256,len(atlas)
 return b''.join(atlas),frames

def sequence():
 tiles,frames=graphics()
 a=Asm(0x4000)
 def io(reg,v):a.e(0x3e,v,0xe0,reg)
 def copy(tag,dst,n):a.j(0x21,tag);a.de(dst);a.at(0x01,n);a.call('copy')
 def pal(pal_idx,tag):
  io(0x68,0x80|pal_idx*8);a.j(0x21,tag);a.e(0x06,8);a.call('pal_loop')
 def note(n1,n2):
  for duty,env,lo,hi,n,vol in ((0x11,0x12,0x13,0x14,n1,0xa3),(0x16,0x17,0x18,0x19,n2,0x63)):
   f=freq(n);io(duty,0x80);io(env,vol);io(lo,f[0]);io(hi,f[1]|0x80)
 def wait(n,phase):
  a.val(PHASE,phase);a.val(DELAY,n);a.label('hold_'+str(len(a.code)))
  lab=list(a.labels)[-1];a.call('vblank');a.load(DELAY);a.e(0x3d);a.store(DELAY);a.j(0xc2,lab)
 def patch(before,after):
  # Two maps changed in one bounded VBlank; no VRAM writes outside VBlank.
  a.call('vblank')
  count=0
  for bank,(old,new) in enumerate(zip(before,after)):
   diff=[(i,v) for i,v in enumerate(new) if old[i]!=v]
   count+=len(diff)
   if diff:io(0x4f,bank)
   for i,v in diff:a.hl(0x9c00+i);a.e(0x36,v)
  assert count<=130,count
 a.label('entry')
 # A=0..6 exact reward id, stored before touching registers.
 a.store(ITEM);a.val(ACTIVE,1);a.load(COUNT);a.e(0x3c);a.store(COUNT)
 for reg,mem in [(0x40,OLDLCD),(0x42,OLDY),(0x43,OLDX),(0x4f,OLDVBK),(0x68,OLDBGPI)]:a.e(0xf0,reg);a.store(mem)
 a.call('vblank');a.e(0xaf,0xe0,0x40,0xe0,0x42,0xe0,0x43,0xe0,0x4f)
 # Borrow inactive menu's palette scratch, exactly as its signed-tile overlay.
 a.hl(0xce20);a.e(0x06,0);a.label('pal_save');a.e(0x78,0xe0,0x68,0xf0,0x69,0x22,0x04,0x78,0xfe,64);a.j(0xc2,'pal_save')
 io(0x68,0x80);a.j(0x21,'base_pal');a.e(0x06,64);a.call('pal_loop')
 # Dungeon theme palette and the current armor on the hero's costume.
 a.load(0xc350);a.e(0xfe,5);a.j(0xda,'theme_ok');a.e(0xaf);a.label('theme_ok');a.e(0x87,0x87,0x87,0x5f,0x16,0);a.j(0x21,'theme_pal');a.e(0x19);io(0x68,0x80);a.e(0x06,8);a.call('pal_loop')
 a.load(0xc023);a.e(0xe6,3,0x87,0x5f,0x16,0);a.j(0x21,'armor_pal');a.e(0x19);io(0x68,0x94);a.e(0x06,2);a.call('pal_loop')
 copy('tiles',0x9000,min(2048,len(tiles)))
 if len(tiles)>2048:
  io(0x4f,1);a.de(0x9000);a.at(0x01,len(tiles)-2048);a.call('copy')
 # Pause music while preserving its sequence position. Wave/noise are silent;
 # two pulse channels play the short chest motif.
 io(0x12,0);io(0x17,0);io(0x1a,0);io(0x21,0)
 a.load(ITEM)
 for i in range(7):a.e(0xfe,i);a.j(0xca,'reward'+str(i))
 a.j(0xc3,'reward0')
 for i in range(7):
  a.label('reward'+str(i));pal(4,'itempal'+str(i));io(0x4f,0);a.j(0x21,'map'+str(i));a.call('copy_map');io(0x4f,1);a.j(0x21,'attr'+str(i));a.call('copy_map');io(0x4f,0);io(0x40,0x89)
  note('D5','F#4');wait(12,0);patch(frames[i,0],frames[i,1])
  note('F#5','A4');wait(12,1);patch(frames[i,1],frames[i,2])
  note('A5','D5');wait(18,2);patch(frames[i,2],frames[i,3])
  note('D6','F#5');wait(30,3);a.j(0xc3,'exit')
 a.label('exit');a.call('vblank');io(0x68,0x80);a.hl(0xce20);a.e(0x06,64);a.call('pal_loop')
 for mem,reg in [(OLDBGPI,0x68),(OLDX,0x43),(OLDY,0x42),(OLDVBK,0x4f),(OLDLCD,0x40)]:a.load(mem);a.e(0xe0,reg)
 # Resume the dungeon score at the next note, with no redundant pickup chime.
 io(0x12,0);io(0x17,0);io(0x21,0);io(0x1a,0);io(0x11,0x80);io(0x16,0x40)
 a.e(0xaf);a.store(TIMER);a.store(FX);a.store(FT)
 for i,mem in enumerate((0xc002,0xc021,0xc020,0xc059,0xc022,0xc023,0xc007)):a.load(mem);a.store(PREV+i)
 a.e(0xaf);a.store(ACTIVE);a.e(0xc9)
 a.label('vblank');a.e(0xf0,0x44,0xfe,144);a.j(0xd2,'vblank');a.label('vblank_in');a.e(0xf0,0x44,0xfe,144);a.j(0xda,'vblank_in');a.e(0xc9)
 a.label('copy');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy');a.e(0xc9)
 a.label('copy_map');a.de(0x9c00);a.e(0x06,18);a.label('map_row');a.e(0xc5);a.at(0x01,20);a.call('copy');a.e(*([0x13]*12),0xc1,0x05);a.j(0xc2,'map_row');a.e(0xc9)
 a.label('pal_loop');a.e(0x2a,0xe0,0x69,0x05);a.j(0xc2,'pal_loop');a.e(0xc9)
 def palbytes(p):return b''.join(word(rgb555(c)) for c in p)
 for tag,data in [('base_pal',b''.join(palbytes(p) for p in BASE_PALS)),('theme_pal',b''.join(palbytes(p) for p in THEMES)),('armor_pal',palbytes(ARMORS)),('tiles',tiles)]+[(f'itempal{i}',palbytes(p)) for i,p in enumerate(ITEM_PALS)]+[(f'map{i}',b''.join(frames[i,0][0][y*32:y*32+20] for y in range(18))) for i in range(7)]+[(f'attr{i}',b''.join(frames[i,0][1][y*32:y*32+20] for y in range(18))) for i in range(7)]:
  a.label(tag);a.code.extend(data)
 return a.finish(),a.labels,len(tiles)//16

def build(base):
 assert len(base)==262144 and sha(base)==BASE_SHA
 b=bytearray(base);regions={}
 def put(off,data,name,old=None):
  if old is None:assert not any(b[off:off+len(data)]),(name,hex(off))
  else:assert b[off:off+len(old)]==old and len(data)==len(old),(name,hex(off))
  b[off:off+len(data)]=data;regions[name]=[off,off+len(data)]
 raw,syms,nt=sequence();assert len(raw)<=0x4000,len(raw)
 put(14*0x4000,raw,'treasure_scene_bank14')
 # Hooks only execute AFTER the original reward and chest flag have been granted.
 a=Asm(0x1040)
 def invoke(item):
  a.e(0x3e,14);a.store(0x2000);a.e(0x3e,item);a.at(0xcd,0x4000);a.val(0x2000,5)
 a.label('main');a.load(0xc340);a.e(0xf6,8);a.store(0xc340);a.load(0xc350)
 for n in range(1,5):a.e(0xfe,n);a.j(0xca,'theme'+str(n))
 invoke(6);a.j(0xc3,'main_done')
 for n,items in ((1,[0,1]),(2,[2]),(3,[3]),(4,[4])):
  a.label('theme'+str(n))
  for item in items:invoke(item)
  a.j(0xc3,'main_done')
 a.label('main_done');a.at(0xc3,0x4b03)
 a.label('secret');a.load(0xc340);a.e(0xf6,32);a.store(0xc340);invoke(5);a.e(0xc9)
 bridge=a.finish();assert len(bridge)<=192,len(bridge);put(0x1040,bridge,'fixed_chest_bridge')
 # Replace dirty setters, leaving preceding atomic reward/flag code intact.
 old=bytes.fromhex('fa 40 c3 f6 08 ea 40 c3');put(0x14afb,b'\xc3'+word(a.labels['main'])+bytes(5),'main_chest_hook',old)
 old=bytes.fromhex('fa 40 c3 f6 20 ea 40 c3');put(0x14b5b,b'\xc3'+word(a.labels['secret'])+bytes(5),'secret_chest_hook',old)
 b[0x14e:0x150]=bytes(2);b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
 return bytes(b),dict(build='Test015-B.3 Treasure Celebration',base_sha256=BASE_SHA,sha256=sha(b),regions=regions,tiles=nt,scene_bytes=len(raw),reward_names=NAMES,frame_durations=[12,12,18,30],scope='Native signed-tile treasure scene, original four-note jingle; existing reward logic and save schema unchanged.')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,default=REF);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
 b,m=build(args.base.read_bytes());args.output.write_bytes(b);args.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m)
if __name__=='__main__':main()
