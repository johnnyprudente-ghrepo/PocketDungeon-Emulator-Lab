#!/usr/bin/env python3
"""Native-GBC overworld/campaign integration preview, exact A.1 reference."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[1]
BASE_SHA='cf9652985a5935da657dd8678a7c0a0d11d1a750ccd5670694dcdecd7f1253cc'
sha=lambda b:hashlib.sha256(b).hexdigest()
def word(v):return v.to_bytes(2,'little')
class Asm:
 def __init__(self,base):self.base=base;self.code=bytearray();self.labels={};self.fix=[]
 def e(self,*b):self.code.extend(b)
 def label(self,n):assert n not in self.labels;self.labels[n]=self.base+len(self.code)
 def at(self,op,addr):self.e(op,*word(addr))
 def j(self,op,n):self.fix.append((len(self.code)+1,n));self.e(op,0,0)
 def call(self,n):self.j(0xcd,n)
 def load(self,addr):self.at(0xfa,addr)
 def store(self,addr):self.at(0xea,addr)
 def val(self,addr,v):self.e(0x3e,v);self.store(addr)
 def hl(self,addr):self.at(0x21,addr)
 def de(self,addr):self.at(0x11,addr)
 def finish(self):
  for i,n in self.fix:self.code[i:i+2]=word(self.labels[n])
  return bytes(self.code)
CAMP,ENTRY,MAP,X,Y,VIS,CLEAR,ACTIVE,STAGE,LATCH,COOL,DIR,BTN,OLD,SP=range(0xc360,0xc36f)
# SP occupies two bytes (36e,36f)
SHARED=0xc370;NX=0xc378;NY=0xc379;WALK=0xc37a
MODE=0xcf40;RESUME=0xcf41
FIELDS=[(0xc000,3),(0xc020,5),(0xc055,1),(0xc059,1),(0xc180,1),(0xc190,8),(0xc19f,1),(0xc1a0,32)]+[(0xc200+32*i,27) for i in range(8)]+[(0xc1c0,8),(0xc320,32)]
GLOBAL=[0xc002,0xc020,0xc021,0xc022,0xc023,0xc059]
NAMES=['clearing','stone-keep','mossbound-ruins','moonstone-crypt','amber-vault']
def pix(tile):
 return bytes(v for row in tile for k in (0,1) for v in [sum(((int(x)>>k)&1)<<(7-i) for i,x in enumerate(row))])
def hero_tiles():
 im=Image.open(P/'assets/hero-existing.png').convert('RGBA')
 colors={(40,40,40,255):1,(0,248,0,255):2,(248,248,248,255):3,(0,0,0,0):0}
 return b''.join(pix([[colors[im.getpixel((x+i,y+j))] for i in range(8)] for j in range(8)]) for y in (0,8) for x in (0,8))
def text_tiles(s):
 im=Image.new('1',(160,8)); ImageDraw.Draw(im).text((0,-2),s,fill=1,font=ImageFont.load_default())
 return [pix([[1 if im.getpixel((x+i,y)) else 0 for i in range(8)] for y in range(8)]) for x in range(0,160,8)]
def copy(a,src,dst,n):
 a.hl(src);a.de(dst);a.at(0x01,n);a.call('copy')
def screenbank(j,idx):
 s=j['screens'][NAMES[idx]]; pal=s['palettes']; ui=pal.index('ui'); blocks=[]
 for state in range(3 if idx else 1):
  atlas=[];mp=[];attrs=[]
  def tile(b):
   if b not in atlas:atlas.append(b)
   return atlas.index(b)
  for row in s['map']:
   for name in row:
    if idx:
     for st in ('open','locked','complete'):
      if ('-'+st+'-') in name:
       tgt=name.replace('-'+st+'-','-'+['locked','open','complete'][state]+'-')
       if tgt in j['tiles']:name=tgt
    t=j['tiles'][name];mp.append(tile(bytes.fromhex(t['2bpp'])));attrs.append(pal.index(t['palette']))
   mp.extend([0]*12);attrs.extend([0]*12)
  prompt=['D-pad: Explore','Locked - clear prior','A: Enter dungeon','Cleared - A revisit'][0 if not idx else state+1]
  if idx==4 and state==2:prompt='ALL 4 CLEAR! A revisit'
  for x,t in enumerate(text_tiles(prompt)):mp[17*32+x]=tile(t);attrs[17*32+x]=ui
  # live stats: background tiles drawn into each scene using a reserved UI font.
  digits=[tile(text_tiles(str(n))[0]) for n in range(10)]
  for y,x,t in [(0,5,'G'),(0,12,'DONE')]:
   ts=text_tiles(t)
   for k in range(2 if len(t)<=2 else 4):mp[y*32+x+k]=tile(ts[k]);attrs[y*32+x+k]=ui
  for x in (7,8,9,17):mp[x]=digits[0];attrs[x]=ui
  for x in (6,10,11,16,18,19):mp[x]=tile(bytes(16));attrs[x]=ui
  assert len(atlas)<=127,(idx,state,len(atlas))
  # Reserve tile 127 across all maps: dark empty heart with red outline.
  atlas.extend([bytes(16)]*(127-len(atlas)))
  atlas.append(pix(['00000000','00110110','01001001','01000001','00100010','00010100','00001000','00000000']))
  palette=b''.join(word(v) for name in pal for v in j['palettes'][name]['rgb555']).ljust(64,b'\0')
  blocks.append((b''.join(atlas).ljust(2048,b'\0')+bytes(mp)+bytes(attrs)+palette+bytes(int(x) for r in s['collision'] for x in r),digits))
 a=Asm(0x4000);a.label('render')
 if idx:
  a.load(CLEAR);a.e(0xfe,idx);a.j(0xd2,'completed');a.e(0xfe,idx-1);a.j(0xca,'open')
 a.j(0xc3,'state0')
 if idx:
  a.label('open');a.j(0xc3,'state1')
  a.label('completed');a.j(0xc3,'state2')
 for k,(data,digits) in enumerate(blocks):
  a.label('state'+str(k));a.hl(0x4400+k*0xf00);a.at(0xc3,0x4100)
 assert len(a.code)<=0x100
 a.code.extend(bytes(0x100-len(a.code)))
 # HL selected block; copy sequentially.
 a.label('load');a.e(0xaf,0xe0,0x4f);a.de(0x8000);a.at(0x01,2048);a.call('copy')
 a.de(0x9800);a.at(0x01,576);a.call('copy')
 a.e(0x3e,1,0xe0,0x4f);a.de(0x9800);a.at(0x01,576);a.call('copy')
 a.e(0x3e,0x80,0xe0,0x68,0x06,64);a.label('pal');a.e(0x2a,0xe0,0x69,0x05);a.j(0xc2,'pal')
 a.de(0xc400);a.at(0x01,360);a.call('copy')
 a.e(0x3e,1,0xe0,0x4f);copy(a,0x4300,0x8000,64)
 a.e(0x3e,0x80,0xe0,0x6a);a.load(SHARED+4);a.e(0xe6,3,0x87,0x87,0x87,0x5f,0x16,0);a.hl(0x4340);a.e(0x19,0x06,8)
 a.label('objpal');a.e(0x2a,0xe0,0x6b,0x05);a.j(0xc2,'objpal')
 a.e(0xaf,0xe0,0x4f)
 # Empty-heart redraw in the overworld HUD; existing palette stays pink/red.
 a.load(SHARED);a.e(0xfe,5);a.j(0xd2,'hearts_done');a.e(0x5f,0x16,0);a.hl(0x9800);a.e(0x19,0x47,0x3e,5,0x90,0x47,0x3e,127);a.label('empty_hearts');a.e(0x22,0x05);a.j(0xc2,'empty_hearts');a.label('hearts_done')
 # Digit lookups selected per state. Store numeric HUD directly while LCD off.
 for pos,addr,div in [(7,SHARED+2,1),(8,SHARED+2,2),(9,SHARED+1,0),(17,CLEAR,0)]:
  a.load(addr)
  if div==1:
   a.e(0x06,0);a.label('div'+str(pos));a.e(0xfe,10);a.j(0xda,'divend'+str(pos));a.e(0xd6,10,0x04);a.j(0xc3,'div'+str(pos));a.label('divend'+str(pos));a.e(0x78)
  if div==2:
   a.label('mod'+str(pos));a.e(0xfe,10);a.j(0xda,'modend'+str(pos));a.e(0xd6,10);a.j(0xc3,'mod'+str(pos));a.label('modend'+str(pos))
  a.e(0x5f,0x16,0)
  if idx:
   a.load(CLEAR);a.e(0xfe,idx);a.j(0xd2,'dig2'+str(pos));a.e(0xfe,idx-1);a.j(0xca,'dig1'+str(pos))
  a.hl(0x4380);a.j(0xc3,'digit'+str(pos))
  if idx:
   a.label('dig1'+str(pos));a.hl(0x438a);a.j(0xc3,'digit'+str(pos));a.label('dig2'+str(pos));a.hl(0x4394)
  a.label('digit'+str(pos));a.e(0x19,0x7e);a.store(0x9800+pos)
 a.e(0xc9)
 a.label('copy');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy');a.e(0xc9)
 assert len(a.code)<=0x300,len(a.code)
 a.code.extend(bytes(0x300-len(a.code)));a.code.extend(hero_tiles())
 for color in (0x03e0,0x225a,0x6318,0x03ff):a.code.extend(b''.join(word(v) for v in (0,0x14a5,color,0x7fff)))
 a.code.extend(bytes(0x380-len(a.code)))
 for data,digits in blocks:a.code.extend(bytes(digits))
 a.code.extend(bytes(0x400-len(a.code)))
 for data,digits in blocks:assert len(data)<=0xf00;a.code.extend(data.ljust(0xf00,b'\0'))
 return a.finish()
def make_engine(f):
 a=Asm(0x4000)
 for label in ('new','dungeon_init','return_world','victory'):a.j(0xc3,label)
 a.label('new');a.val(CAMP,0xa7);a.e(0xaf)
 for addr in (ENTRY,MAP,VIS,CLEAR,ACTIVE,STAGE,LATCH,COOL):a.store(addr)
 a.call('capture_global');a.val(X,10);a.val(Y,11);a.j(0xc3,'world')
 a.label('dungeon_init');a.val(ENTRY,0);a.val(STAGE,0)
 # New dungeon uses the accepted exact generator and economy initialization.
 a.call('mask');a.load(VIS);a.e(0xa0);a.j(0xc2,'revisit')
 a.val(MODE,1);a.at(0xcd,f['generate']);a.val(MODE,0)
 a.load(ACTIVE);a.store(0xc350);a.store(0xc327)
 a.call('mask');a.load(VIS);a.e(0xb0);a.store(VIS);a.call('shared_to_game')
 a.at(0xcd,f['sync']);a.call('record_store');a.j(0xc3,'dungeon_done')
 a.label('revisit');a.call('record_load');a.call('shared_to_game')
 a.load(ACTIVE);a.store(0xc350);a.store(0xc327)
 a.label('dungeon_done');a.at(0xcd,f['rerender']);a.e(0xc9)
 a.label('return_world');a.at(0xcd,f['sync']);a.call('capture_global');a.call('record_store');a.j(0xc3,'return_common')
 a.label('victory');a.call('capture_global')
 a.load(ACTIVE);a.e(0x47);a.load(CLEAR);a.e(0x3c,0xb8);a.j(0xc2,'return_common');a.store(CLEAR)
 # Canonical root records were synchronized before entering arena; do not copy boss into root.
 a.load(0xc19f);a.store(0xc024);a.val(0xc055,0);a.val(0xc000,80);a.val(0xc001,112);a.call('record_store')
 a.label('return_common');a.load(ACTIVE);a.store(MAP);a.call('approach');a.e(0x7a);a.store(X);a.e(0x7b);a.store(Y)
 a.label('world');a.at(0x31,0xdffe);a.val(STAGE,1);a.val(MODE,0);a.val(LATCH,1);a.val(COOL,0);a.call('render')
 a.label('loop');a.call('frame');a.call('keys')
 a.load(BTN);a.e(0xb7);a.j(0xc2,'held');a.store(LATCH);a.j(0xc3,'move')
 a.label('held');a.load(LATCH);a.e(0xb7);a.j(0xc2,'move');a.val(LATCH,1)
 a.load(BTN);a.e(0xe6,1);a.j(0xca,'move');a.load(MAP);a.e(0xb7);a.j(0xca,'move')
 a.e(0x47);a.load(CLEAR);a.e(0x3c,0xb8);a.j(0xda,'move')
 a.call('approach');a.load(X);a.e(0x92);a.call('abs');a.e(0x47);a.load(Y);a.e(0x93);a.call('abs');a.e(0x80,0xfe,2);a.j(0xd2,'move')
 a.load(MAP);a.store(ACTIVE);a.val(ENTRY,1);a.at(0xc3,f['enter'])
 a.label('move');a.load(COOL);a.e(0xb7);a.j(0xca,'move_now');a.e(0x3d);a.store(COOL);a.j(0xc3,'loop')
 a.label('move_now');a.load(DIR);a.e(0xb7);a.j(0xca,'loop');a.val(COOL,5)
 # Edge transitions both at declared exits and only while pressing outward.
 for i,(key,edge,sx,sy,dx,dy) in enumerate([(2,'west',0,9,18,9),(1,'east',19,9,1,9),(4,'north',10,2,10,15),(8,'south',10,16,10,3)]):
  a.load(DIR);a.e(0xfe,key);a.j(0xc2,'edge_next'+str(i));a.load(X);a.e(0xfe,sx);a.j(0xc2,'edge_next'+str(i));a.load(Y);a.e(0xfe,sy);a.j(0xc2,'edge_next'+str(i))
  a.load(MAP);a.e(0xb7);a.j(0xca,'out'+str(i));a.e(0xfe,[3,1,4,2][i]);a.j(0xc2,'edge_next'+str(i));a.e(0xaf);a.j(0xc3,'go'+str(i))
  a.label('out'+str(i));a.e(0x3e,[1,3,2,4][i]);a.label('go'+str(i));a.store(MAP);a.val(X,dx);a.val(Y,dy);a.call('render');a.j(0xc3,'loop')
  a.label('edge_next'+str(i))
 a.load(X);a.store(NX);a.load(Y);a.store(NY)
 for i,(key,addr,op,lo,hi) in enumerate([(1,NX,0x3c,0,19),(2,NX,0x3d,0,19),(4,NY,0x3d,2,16),(8,NY,0x3c,2,16)]):
  a.load(DIR);a.e(0xfe,key);a.j(0xc2,'dirnext'+str(i));a.load(addr);a.e(op,0xfe,lo);a.j(0xda,'loop');a.e(0xfe,hi+1);a.j(0xd2,'loop');a.store(addr);a.j(0xc3,'check')
  a.label('dirnext'+str(i))
 a.j(0xc3,'loop')
 a.label('check');a.load(NY);a.e(0x6f,0x26,0,0x29,0x29,0x54,0x5d,0x29,0x29,0x19);a.load(NX);a.e(0x5f,0x16,0,0x19);a.de(0xc400);a.e(0x19,0x7e,0xb7);a.j(0xc2,'loop')
 a.load(NX);a.store(X);a.load(NY);a.store(Y);a.j(0xc3,'loop')
 a.label('abs');a.e(0xcb,0x7f,0xc8,0x2f,0x3c,0xc9)
 a.label('approach');a.load(MAP);a.e(0x3d,0x87,0x5f,0x16,0);a.j(0x21,'approaches');a.e(0x19,0x2a,0x57,0x7e,0x5f,0xc9)
 a.label('approaches');a.e(6,7,10,7,13,7,14,13)
 a.label('keys');a.e(0x3e,0x20,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,15);a.store(DIR);a.e(0x3e,0x10,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,15);a.store(BTN);a.e(0x3e,0x30,0xe0,0,0xc9)
 a.label('render');a.e(0xf0,0x40,0xcb,0x7f);a.j(0xca,'lcd_off');a.call('vblank')
 a.label('lcd_off');a.e(0xaf,0xe0,0x40,0xe0,0x42,0xe0,0x43);a.hl(0xfe00);a.e(0x06,160)
 a.label('clear_oam');a.e(0x22,0x05);a.j(0xc2,'clear_oam');a.load(MAP);a.e(0xc6,9);a.at(0xcd,f['render']);a.call('oam');a.e(0x3e,0x93,0xe0,0x40,0xc9)
 a.label('frame');a.call('vblank');a.call('oam');a.e(0xc9)
 a.label('vblank');a.e(0xf0,0x44,0xfe,144);a.j(0xd2,'vblank');a.label('vwait');a.e(0xf0,0x44,0xfe,144);a.j(0xda,'vwait');a.e(0xc9)
 a.label('oam');a.hl(0xfe00);a.load(X);a.e(0x87,0x87,0x87,0xc6,4,0x47);a.load(Y);a.e(0x87,0x87,0x87,0xc6,12,0x4f)
 for i in range(4):
  a.e(0x79,0xc6,8*(i//2),0x22,0x78,0xc6,8*(i%2),0x22,0x3e,i,0x22,0x3e,8,0x22)
 a.e(0xc9)
 a.label('capture_global')
 for i,addr in enumerate(GLOBAL):a.load(addr);a.store(SHARED+i)
 a.e(0xc9)
 a.label('shared_to_game')
 for i,addr in enumerate(GLOBAL):a.load(SHARED+i);a.store(addr)
 a.e(0xc9)
 a.label('mask');a.load(ACTIVE);a.e(0x47,0x3e,1);a.label('bit');a.e(0x05);a.j(0xca,'bit_done');a.e(0x87);a.j(0xc3,'bit');a.label('bit_done');a.e(0x47,0xc9)
 # Save all canonical rooms, puzzle metadata and generation seed in banked WRAM.
 for name,store in [('record_store',True),('record_load',False)]:
  a.label(name);a.e(0x08,*word(SP));a.at(0x31,0xc3f0);a.e(0x3e,2,0xe0,0x70)
  for i in range(1,5):
   a.load(ACTIVE);a.e(0xfe,i);a.j(0xc2,name+'next'+str(i));a.hl(0xd000+(i-1)*0x140);a.j(0xc3,name+'ptr');a.label(name+'next'+str(i))
  a.hl(0xd000);a.label(name+'ptr')
  if store:a.e(0x54,0x5d)
  for addr,n in FIELDS:
   if store:a.hl(addr)
   else:a.de(addr)
   a.at(0x01,n);a.call('copy')
  a.e(0x3e,1,0xe0,0x70);a.load(SP);a.e(0x6f);a.load(SP+1);a.e(0x67,0xf9,0xc9)
 a.label('copy');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy');a.e(0xc9)
 return a.finish(),a.labels
def fixed():
 a=Asm(0x3660)
 def bank(n):a.val(0x2000,n)
 a.label('init');a.load(CAMP);a.e(0xfe,0xa7);a.j(0xca,'campaign_init')
 a.load(MODE);a.e(0xfe,1);a.at(0xc2,0x3f65);a.load(RESUME);a.e(0xb7);a.at(0xc2,0x3f65);bank(8);a.at(0xc3,0x4000)
 a.label('campaign_init');bank(8);a.at(0xcd,0x4003);bank(1);a.e(0xc9)
 a.label('enter');bank(1);a.at(0xc3,0x0150)
 a.label('render');a.store(0x2000);a.at(0xcd,0x4000);bank(8);a.e(0xc9)
 a.label('generate');bank(1);a.e(0x3e,4);a.at(0xcd,0x07e8);bank(8);a.e(0xc9)
 a.label('sync');bank(1);a.at(0xcd,0x6a3f);bank(8);a.e(0xc9)
 a.label('rerender');bank(1);a.at(0xcd,0x6a54);a.at(0xcd,0x6b79);bank(8);a.e(0xc9)
 a.label('cold');a.e(0xf3);a.at(0x31,0xdffe);a.e(0xaf);a.store(CAMP);a.at(0xc3,0x3f84)
 a.label('terminal');a.load(CAMP);a.e(0xfe,0xa7);a.at(0xc2,0x3f13);a.load(0xc057);a.e(0xb7);a.at(0xca,0x3f13);bank(8);a.at(0xc3,0x4009)
 return a.finish(),a.labels
def build(base):
 assert sha(base)==BASE_SHA
 b=bytearray(base)+bytearray(131072);regions={}
 def put(addr,data,name,over=False):
  if not over:assert not any(b[addr:addr+len(data)]),(name,hex(addr))
  b[addr:addr+len(data)]=data;regions[name]=[addr,addr+len(data)]
 raw,f=fixed();assert len(raw)<=0xa0,len(raw);put(0x3660,raw,'fixed')
 put(0x3266,b'\xcd'+word(f['init']),'initial_hook',True)
 put(0x3f80,b'\xc3'+word(f['cold'])+b'\0','cold_hook',True)
 put(0x2acb,b'\xc3'+word(f['terminal']),'terminal_hook',True)
 # Root-room B+SELECT return, before puzzle logic. No menu entry on this frame.
 a=Asm(0x7f30);a.load(CAMP);a.e(0xfe,0xa7);a.at(0xc2,0x7860)
 a.load(0xc055);a.e(0xb7);a.at(0xc2,0x7860)
 a.e(0x3e,0x10,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,6,0xfe,6);a.at(0xc2,0x7860)
 # bank switch must execute in fixed bank
 a.at(0xc3,0x3658)
 put(0x7f30,a.finish(),'return_guard')
 put(0x3658,b'\x3e\x08\xea\x00\x20\xc3\x06\x40','return_bridge')
 put(0x490d,b'\xc3'+word(0x7f30),'frame_hook',True)
 a=Asm(0x7f70);a.load(CAMP);a.e(0xfe,0xa7);a.j(0xc2,'old_boss');a.load(ACTIVE);a.e(0x47);a.load(CLEAR);a.e(0xb8);a.j(0xda,'old_boss');a.e(0x37,0xc9);a.label('old_boss');a.load(0xc05f);a.at(0xc3,0x6b13)
 put(0x7f70,a.finish(),'cleared_boss_guard')
 put(0x6b10,b'\xc3'+word(0x7f70),'no_boss_respawn',True)
 raw,e=make_engine(f);put(8*0x4000,raw,'world_engine')
 j=json.loads((P/'assets/overworld-native-concept.json').read_text())
 for i,name in enumerate(NAMES):put((9+i)*0x4000,screenbank(j,i),'screen_'+name)
 b[0x148]=3;b[0x14d]=(-sum(b[0x134:0x14d])-25)&255;b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
 return bytes(b),dict(base_sha256=sha(base),sha256=sha(b),regions=regions,symbols=e,fixed=f,bytes=len(b),scope='World and in-session campaign preview; v5 journal deferred')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,default=P/'roms/PocketDungeon-Test015-A.1.gbc');ap.add_argument('--output',type=Path,default=P/'roms/PocketDungeon-Test015-B-Preview.gbc');args=ap.parse_args();b,m=build(args.base.read_bytes());args.output.write_bytes(b);args.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['sha256'])
