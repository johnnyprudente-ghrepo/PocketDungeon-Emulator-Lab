#!/usr/bin/env python3
"""Native LR35902 patch, exact Test014-C base.  No emulator memory changes."""
import argparse,hashlib,json,sys,types
from pathlib import Path
P=Path(__file__).resolve().parents[1];ROOT=P.parent
sys.path.insert(0,str(ROOT/'phase80c/tools'))
from save_engine_014c import Asm,word
from save_engine_014d import module
BASE_SHA='3c6349172f2591ca0d81f8f03e8c4d2428ff506b3315a5329eaf81a2633daf1b'
sha=lambda b:hashlib.sha256(b).hexdigest()
D=0xc320;ACTIVE=D;KEY=D+1;DIR=D+2;TARGET=D+3;PUZZLE=D+4;SECRET=D+5;FLAGS=D+6
DIRTY=D+32
# Object screen tile cells. Coordinate system: logical actor anchor = pixel center + (4,12).
KEYPOS=(72,56);CHEST=(76,76);PLATE=(56,56);SWITCH=(8,56);CRACK=(160,56)
GATE_CELLS=((0x98e0,0x9900,0x9920,0x9940),(0x98f3,0x9913,0x9933,0x9953),(0x9828,0x9829,0x982a,0x982b),(0x9a28,0x9a29,0x9a2a,0x9a2b))
def addr(x,y):return 0x9800+y*32+x
def gen_art():
 art=json.loads((P/'assets/puzzle-tile-concepts.json').read_text())
 tiles=[];ids={}
 for name,obj in art['objects'].items():
  ids[name]=0xd2+len(tiles);tiles.extend(bytes.fromhex(x) for x in obj['tiles_2bpp_row_major'])
 assert len(tiles)==23 and 0xd2+len(tiles)<=0xf3
 return art,ids,b''.join(tiles)
def near(a,lab,x,y,n):
 # A flags carry iff inside both abs bounds. Shared comparison uses original actor anchors.
 a.label(lab)
 for mem,center in ((0xc000,x),(0xc001,y)):
  a.load(mem);a.e(0xd6,center);a.j(0xd2,lab+'pos'+str(mem));a.e(0x2f,0x3c);a.label(lab+'pos'+str(mem));a.e(0xfe,n);a.e(0xd0)
 a.e(0x37,0xc9)
def bank5(art,ids,tiles):
 a=Asm(0x4300)
 def cell(tile,mem,pal):
  a.e(0x3e,1,0xe0,0x4f);a.val(mem,pal);a.e(0xaf,0xe0,0x4f);a.val(mem,tile)
 def quad(name,x,y,pal):
  for i in range(4):cell(ids[name]+i,addr(x+i%2,y+i//2),pal)
 def flagtest(bit,target):
  a.load(FLAGS);a.e(0xcb,0x47+8*bit);a.j(0xc2,target)
 def setflag(mask):
  a.load(FLAGS);a.e(0xf6,mask);a.store(FLAGS)
 def dirty(mask):
  a.load(DIRTY);a.e(0xf6,mask);a.store(DIRTY)
 a.label('setup')
 a.load(ACTIVE);a.e(0xb7,0xc8);a.val(DIRTY,0)
 a.load(0xc055);a.e(0xfe,8);a.j(0xca,'restorepals')
 a.e(0xaf,0xe0,0x4f);a.j(0x21,'tiles');a.de(0x8d20);a.at(0x01,len(tiles));a.call('copy')
 # Use the actual theme's floor RGB555 for each object palette index 0.
 # Only 3 BG slots in the primary map, all other palette registers unchanged.
 a.e(0xaf,0xe0,0x68,0xf0,0x69,0x57,0x3e,1,0xe0,0x68,0xf0,0x69,0x5f)
 for i,fam in enumerate(('gold','device','latched'),1):
  a.e(0x3e,0x80+i*8,0xe0,0x68,0x7a,0xe0,0x69,0x7b,0xe0,0x69)
  for rgb in art['palettes'][fam][1:]:
   v=sum((c//8)<<(5*k) for k,c in enumerate(rgb))
   a.e(0x3e,v&255,0xe0,0x69,0x3e,v>>8,0xe0,0x69)
 a.load(0xc055);a.e(0xfe,9);a.j(0xca,'secret_draw')
 a.e(0xb7);a.j(0xc2,'not_root');a.call('key_draw');a.load(DIR);a.call('gate_draw')
 a.label('not_root');a.load(TARGET);a.e(0x47);a.load(0xc055);a.e(0xb8);a.j(0xc2,'not_gate_target');a.load(DIR);a.e(0xee,1);a.call('gate_draw')
 a.label('not_gate_target');a.load(PUZZLE);a.e(0x47);a.load(0xc055);a.e(0xb8);a.j(0xc2,'not_puzzle');a.call('plate_draw');a.call('switch_draw');a.call('chest_draw')
 a.label('not_puzzle');a.load(SECRET);a.e(0x47);a.load(0xc055);a.e(0xb8,0xc0);a.j(0xc3,'crack_draw')
 a.label('secret_draw')
 # Close stray legacy door openings in this non-graph room. Only
 # the bottom-centre exit is passable; do not write HUD row 0.
 for d in (0,1,2):
  for mem in GATE_CELLS[d]:cell(1,mem,0)
 for mem in GATE_CELLS[3]:cell(0,mem,0)
 a.j(0xc3,'secret_chest_draw')
 a.label('restorepals')
 # Existing initialized palette values restored on arena transition. 0 and 7 untouched.
 a.e(0x3e,0x88,0xe0,0x68)
 # Exact BG1–3 bytes read from C with LCD disabled.
 for v in bytes.fromhex('831cca1496113f33831c4839552e7f47831c461dac263f4b'):
  a.e(0x3e,v,0xe0,0x69)
 a.e(0xc9)
 a.label('key_draw');a.load(KEY);a.e(0xb7);a.j(0xc2,'key_empty');cell(ids['Gold key'],addr(8,5),1);a.e(0xc9)
 a.label('key_empty');cell(0,addr(8,5),0);a.e(0xc9)
 a.label('gate_draw')
 # A direction. Four-tile strip spans exact door width; top strip below HUD.
 a.e(0x47);a.load(KEY);a.e(0xfe,2);a.j(0xca,'gopen')
 for d,cells in enumerate(GATE_CELLS):
  a.e(0x78,0xfe,d);a.j(0xc2,'glock_next'+str(d))
  for i,mem in enumerate(cells):cell(ids['Locked gate']+i,mem,1)
  a.e(0xc9);a.label('glock_next'+str(d))
 a.e(0xc9)
 a.label('gopen')
 # Remove bars while retaining an open passage and frame at the endpoints.
 for d,cells in enumerate(GATE_CELLS):
  a.e(0x78,0xfe,d);a.j(0xc2,'gopen_next'+str(d))
  for i,mem in enumerate(cells):cell(ids['Open gate']+(0 if i==0 else 3),mem,1) if i in (0,3) else cell(0,mem,0)
  a.e(0xc9);a.label('gopen_next'+str(d))
 a.e(0xc9)
 a.label('plate_draw');flagtest(0,'plate_on');cell(ids['Plate ready'],addr(6,5),2);a.e(0xc9)
 a.label('plate_on');cell(ids['Plate latched'],addr(6,5),3);a.e(0xc9)
 a.label('switch_draw');flagtest(1,'switch_on');cell(ids['Switch off'],addr(0,5),2);a.e(0xc9)
 a.label('switch_on');cell(ids['Switch on'],addr(0,5),3);a.e(0xc9)
 a.label('chest_draw');flagtest(2,'chest_open');quad('Chest closed',8,7,1);a.e(0xc9)
 a.label('chest_open');quad('Chest open',8,7,1);a.e(0xc9)
 a.label('crack_draw');flagtest(3,'revealed');cell(ids['Cracked wall'],addr(19,5),0);a.e(0xc9)
 a.label('revealed');cell(ids['Secret passage'],addr(19,5),0);a.e(0xc9)
 a.label('secret_chest_draw');flagtest(4,'secret_open');quad('Chest closed',8,7,1);a.e(0xc9)
 a.label('secret_open');quad('Chest open',8,7,1);a.e(0xc9)
 # At most one redraw operation per frame. All state mutations are logical
 # before VBlank. Multi-tile chest is one bounded four-cell update.
 a.label('redraw')
 for bit,fn in enumerate(('key_draw','plate_draw','switch_draw','chest_draw','crack_draw','secret_chest_draw')):
  a.load(DIRTY);a.e(0xcb,0x47+bit*8);a.j(0xca,'dirty_next'+str(bit));a.e(0xe6,255^(1<<bit));a.store(DIRTY);a.j(0xc3,fn);a.label('dirty_next'+str(bit))
 a.e(0xc9)
 a.label('logic')
 a.load(ACTIVE);a.e(0xb7,0xc8);a.load(0xc055);a.e(0xfe,8,0xc8);a.e(0xfe,9);a.j(0xca,'secret_logic')
 a.e(0xb7);a.j(0xc2,'logic_nonroot');a.load(KEY);a.e(0xb7,0xc0);a.call('near_key');a.e(0xd0);a.val(KEY,1);dirty(1);a.e(0xc9)
 a.label('logic_nonroot');a.load(PUZZLE);a.e(0x47);a.load(0xc055);a.e(0xb8);a.j(0xc2,'check_crack')
 flagtest(0,'check_switch');a.call('near_plate');a.j(0xd2,'check_switch');setflag(1);dirty(2)
 a.label('check_switch');flagtest(1,'check_chest')
 a.load(0xc007);a.e(0xfe,16);a.j(0xc2,'check_chest');a.call('near_switch');a.j(0xd2,'check_chest');setflag(2);dirty(4)
 a.label('check_chest');a.load(FLAGS);a.e(0xe6,7,0xfe,3);a.j(0xc2,'check_crack')
 a.call('near_chest');a.j(0xd2,'check_crack');a.call('b_down');a.j(0xca,'check_crack')
 # 10G, all or nothing. If capacity insufficient leave chest closed for later.
 a.load(0xc021);a.e(0xfe,99);a.j(0xd2,'check_crack');a.e(0x3e,10);a.at(0xcd,0x2f11);setflag(4);dirty(8)
 a.label('check_crack');a.load(SECRET);a.e(0x47);a.load(0xc055);a.e(0xb8,0xc0);flagtest(3,'logic_done')
 a.load(0xc007);a.e(0xfe,16,0xc0);a.call('near_crack');a.e(0xd0);setflag(8);dirty(16)
 a.label('logic_done');a.e(0xc9)
 a.label('secret_logic');flagtest(4,'logic_done');a.call('near_chest');a.e(0xd0);a.call('b_down');a.e(0xc8)
 # 15G all-or-nothing, check <=984.
 a.load(0xc021);a.e(0xfe,98);a.j(0xda,'secret_award');a.e(0xc0);a.load(0xc020);a.e(0xfe,5,0xd0)
 a.label('secret_award');a.e(0x3e,15);a.at(0xcd,0x2f11);setflag(16);dirty(32);a.e(0xc9)
 a.label('b_down');a.e(0x3e,0x10,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,2,0xc9)
 for name,(x,y),n in [('near_key',KEYPOS,9),('near_plate',PLATE,9),('near_switch',SWITCH,19),('near_chest',CHEST,19),('near_crack',CRACK,19)]:near(a,name,x,y,n)
 a.label('copy');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy');a.e(0xc9)
 a.label('tiles');a.code.extend(tiles)
 return a.finish(),a.labels
def bank1():
 a=Asm(0x5298)
 # Entry wrappers for existing four door transition sites. Preserve normal
 # destination calculation; reject only the declared reciprocal edge.
 a.label('gate')
 a.store(0xc056)
 # The boss gate always has priority at the root bottom aperture once
 # all regular enemies are defeated, even if this frame was already past
 # the ordinary boss-dispatch check when position/input changed.
 a.e(0xfe,3);a.j(0xc2,'gate_regular')
 a.load(0xc055);a.e(0xb7);a.j(0xc2,'gate_regular')
 a.load(0xc19f);a.e(0x47);a.load(0xc024);a.e(0xb8);a.j(0xc2,'gate_regular')
 a.at(0xcd,0x6b10);a.at(0xc3,0x33b9)
 a.label('gate_regular');a.load(ACTIVE);a.e(0xb7);a.j(0xca,'allow')
 a.load(KEY);a.e(0xfe,2);a.j(0xca,'allow')
 a.load(0xc055);a.e(0xb7);a.j(0xca,'gate_root')
 a.e(0x47);a.load(TARGET);a.e(0xb8);a.j(0xc2,'allow')
 a.load(DIR);a.e(0xee,1);a.j(0xc3,'gate_compare')
 a.label('gate_root');a.load(DIR)
 a.label('gate_compare');a.e(0x47);a.load(0xc056);a.e(0xb8);a.j(0xc2,'allow')
 a.load(KEY);a.e(0xb7);a.at(0xca,0x33b9);a.val(KEY,2)
 a.label('allow');a.load(0xc056)
 for d,(mem,v) in enumerate(((0xc000,152),(0xc000,16),(0xc001,144),(0xc001,24))):
  a.e(0xfe,d);a.j(0xc2,'gate_next'+str(d));a.val(mem,v);a.at(0xc3,0x33bc);a.label('gate_next'+str(d))
 a.at(0xc3,0x33b9)
 # Secret special doorway dispatcher, before normal boss/door logic.
 a.label('dispatch')
 a.load(ACTIVE);a.e(0xb7);a.j(0xca,'base_dispatch')
 a.load(0xc055);a.e(0xfe,9);a.j(0xca,'secret_exit')
 a.e(0x47);a.load(SECRET);a.e(0xb8);a.j(0xc2,'base_dispatch')
 a.load(FLAGS);a.e(0xcb,0x5f);a.j(0xca,'base_dispatch')
 a.load(0xc000);a.e(0xfe,152);a.j(0xc2,'base_dispatch')
 a.load(0xc001);a.e(0xfe,48);a.j(0xda,'base_dispatch');a.e(0xfe,65);a.j(0xd2,'base_dispatch')
 a.call('keys');a.e(0xcb,0x47);a.j(0xca,'base_dispatch')
 # Pre-entry checkpoint contains the revealed opening, never room9.
 a.at(0xcd,0x6a3f);a.e(0x3e,1);a.at(0xcd,0x07e8);a.load(0xcf45);a.e(0xfe,1);a.at(0xc2,0x33b9)
 a.at(0xcd,0x493d);a.val(0xc055,9);a.val(0xc000,80);a.val(0xc001,128)
 a.e(0xaf)
 for m in (0xc012,0xc015,0xc018):a.store(m)
 a.hl(0xc030);a.e(0x06,18,0xaf);a.label('clear_loot');a.e(0x22,0x05);a.j(0xc2,'clear_loot')
 a.at(0xc3,0x3509)
 a.label('secret_exit')
 a.load(0xc001);a.e(0xfe,144);a.at(0xc2,0x33b9)
 a.load(0xc000);a.e(0xfe,72);a.at(0xda,0x33b9);a.e(0xfe,96);a.at(0xd2,0x33b9)
 a.call('keys');a.e(0xcb,0x5f);a.at(0xca,0x33b9)
 a.at(0xcd,0x493d);a.load(SECRET);a.store(0xc055);a.val(0xc000,140);a.val(0xc001,56);a.at(0xcd,0x6a54);a.at(0xc3,0x3509)
 a.label('base_dispatch');a.at(0xcd,0x6b10);a.at(0xc3,0x32e0)
 a.label('keys');a.e(0x3e,0x20,0xe0,0,0xf0,0,0xf0,0,0x2f,0xc9)
 # chest collision: original rectangle is still checked afterwards.
 first=a.finish(); labels=a.labels; a=Asm(0x7030); a.label('collision')
 a.load(ACTIVE);a.e(0xb7);a.j(0xca,'base_collision');a.load(0xc055);a.e(0xfe,9);a.j(0xca,'secret_col')
 a.e(0x57);a.load(PUZZLE);a.e(0xba);a.j(0xc2,'base_collision');a.load(FLAGS);a.e(0xcb,0x57);a.j(0xc2,'base_collision');a.j(0xc3,'chest_col')
 a.label('secret_col');a.load(FLAGS);a.e(0xcb,0x67);a.j(0xc2,'base_collision')
 a.label('chest_col')
 for reg,lo,hi in ((0xb8,64,88),(0xb9,64,88)):
  a.e(0x3e,lo,reg);a.j(0xd2,'base_collision');a.e(0x3e,hi,reg);a.j(0xda,'base_collision')
 a.e(0x37,0xc9)
 a.label('base_collision');a.at(0xc3,0x6f80)
 return first,a.finish(),labels|a.labels
def fixed(bs):
 a=Asm(0x1f00)
 a.label('logic');a.load(ACTIVE);a.e(0xb7);a.j(0xca,'logic_done');a.val(0x2000,5);a.at(0xcd,bs['logic']);a.val(0x2000,1)
 a.label('logic_done');a.load(0xc005);a.at(0xc3,0x0602)
 a.label('room');a.at(0xcd,0x2bf7);a.val(0x2000,5);a.at(0xcd,0x4000);a.at(0xcd,bs['setup']);a.val(0x2000,1);a.at(0xc3,0x7680)
 a.label('vblank');a.at(0xcd,0x7698);a.load(DIRTY);a.e(0xb7);a.j(0xca,'vblank_done')
 a.load(ACTIVE);a.e(0xb7);a.j(0xca,'vblank_done')
 a.e(0xf0,0x44,0xfe,0x90);a.j(0xda,'vblank_done');a.e(0xfe,0x94);a.j(0xd2,'vblank_done')
 a.val(0x2000,5);a.at(0xcd,bs['redraw']);a.val(0x2000,1)
 a.label('vblank_done');a.e(0xc9)
 a.label('map_reset');a.load(ACTIVE);a.e(0xb7);a.j(0xca,'base_map')
 a.e(0xaf,0xe0,0x4f);a.hl(0x1120);a.de(0x9820);a.e(0x06,34);a.at(0xcd,0x0b80)
 a.e(0x3e,1,0xe0,0x4f);a.hl(0x9820);a.e(0x06,68,0xaf)
 a.label('zero_attr');a.e(*([0x22]*8),0x05);a.j(0xc2,'zero_attr');a.e(0xaf,0xe0,0x4f)
 a.label('base_map');a.at(0xc3,0x1334)
 a.label('room_dispatch');a.load(0xc055);a.e(0xfe,8);a.at(0xca,0x6b84);a.e(0xfe,9);a.at(0xc2,0x6226)
 a.e(0xaf)
 for m in range(0xc188,0xc18c):a.store(m)
 a.e(0xc9)
 a.label('room_hud');a.load(0xc055);a.e(0xfe,9);a.j(0xca,'secret_hud');a.e(0xc6,0x98);a.j(0xc3,'hud_store')
 a.label('secret_hud');a.e(0x3e,0xaa)
 a.label('hud_store');a.store(0x9812);a.e(0xc9)
 return a.finish(),a.labels
def menu():
 # Re-emit exact predecessor menu with a single inventory-only key line,
 # using the same approved glyph assets and existing map/transaction code.
 p=ROOT/'phase80b/tools/build_test014b.py';src=p.read_text()
 old="a.label('armor_eq');line(6,13,'Equipped');line(2,16,'A Use   B Back');a.j(0xc3,'compose_finish')"
 new="""a.label('armor_eq');line(6,13,'Equipped');a.load(0xc320);a.e(0xb7);a.j(0xca,'no_key_line');line(6,15,'Key x');a.load(0xc321);a.e(0xfe,1,0x3e,0);a.j(0xc2,'key_digit');a.e(0x3c);a.label('key_digit');digit(MAP+15*20+11);a.label('no_key_line');line(2,16,'A Use   B Back');a.j(0xc3,'compose_finish')"""
 assert src.count(old)==1;src=src.replace(old,new)
 sys.path.insert(0,str(p.parent));m=types.ModuleType('menu_d');m.__file__=str(p);exec(compile(src,str(p),'exec'),m.__dict__)
 art=json.loads((ROOT/'phase80b/assets/runtime-scroll.json').read_text())
 return m.menu({'split':0x2f39},art)
def build(base):
 assert len(base)==131072 and sha(base)==BASE_SHA,'wrong stable C ROM'
 b=bytearray(base);regions={}
 def put(addr,data,name,old=False):
  assert addr+len(data)<=len(b)
  if not old:assert not any(b[addr:addr+len(data)]),(name,hex(addr))
  b[addr:addr+len(data)]=data;regions[name]=[addr,addr+len(data)]
 def hook(addr,op,t,n,name):put(addr,bytes([op])+word(t)+bytes(n-3),name,True)
 art,ids,tiles=gen_art();bank5raw,bs=bank5(art,ids,tiles);put(0x14300,bank5raw,'puzzle_bank5')
 bank1raw,col,b1=bank1();assert len(bank1raw)<=0x5400-0x5298 and len(col)<=0x7100-0x7030;put(0x5298,bank1raw,'gate_secret');put(0x7030,col,'chest_collision_code')
 fixedraw,fs=fixed(bs);assert len(fixedraw)<=0x100;put(0x1f00,fixedraw,'bridges')
 save,ss=module().engine(base,18146,0x2f62);assert len(save)<0x1b00;put(0xa500,save,'save_v4',True)
 mr,ms=menu();assert len(mr)<=0x4000;put(0x10000,mr,'inventory_key_line',True)
 hook(0x05ff,0xc3,fs['logic'],3,'frame_logic')
 hook(0x2bd3,0xcd,fs['room'],3,'room_setup')
 hook(0x2be0,0xcd,fs['vblank'],4,'vblank')
 hook(0x0c20,0xcd,fs['map_reset'],3,'map_reset')
 hook(0x1382,0xc3,fs['room_dispatch'],11,'room_dispatch')
 hook(0x2c53,0xc3,fs['room_hud'],9,'secret_hud')
 hook(0x32dd,0xc3,b1['dispatch'],3,'secret_transition')
 hook(0x6bc0,0xc3,b1['collision'],3,'chest_collision')
 for d,at in enumerate((0x3316,0x3348,0x337a,0x33ac)):
  put(at,bytes([0x3e,d,0xc3])+word(b1['gate'])+bytes(8),'gate_'+str(d),True)
 b[0x14d]=(-sum(b[0x134:0x14d])-25)&255;b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big');regions['checksums']=[0x14d,0x150]
 return bytes(b),dict(build='Test014-D',base_sha256=BASE_SHA,sha256=sha(b),rom_bytes=len(b),sram_bytes=8192,regions=regions,save_symbols=ss,puzzle_symbols=bs,fixed_symbols=fs,gate_symbols=b1,menu_symbols=ms,tiles=ids,puzzle_wram=hex(D),save_schema='v4 308-byte payload / 325-byte record; prior v1/v2/v3 accepted',secret_room=9,coords={'key':list(KEYPOS),'chest':list(CHEST),'plate':list(PLATE),'switch':list(SWITCH),'crack':list(CRACK)})
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 r,m=build(a.base.read_bytes());a.output.write_bytes(r);a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['sha256'])
if __name__=='__main__':main()
