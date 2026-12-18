#!/usr/bin/env python3
"""Reproducible Test014-C patch against the exact accepted 128KiB Test014-B."""
import argparse,hashlib,json
from pathlib import Path
from save_engine_014c import Asm,word,engine
from encounter_proposal import graphs,compose,validate
ROOT=Path(__file__).resolve().parents[1]
BASE_SHA='2912ac17621defd686130f8644897f6f739f104fe83ce4f41eb2b9de883dfdf4'
sha=lambda b:hashlib.sha256(b).hexdigest()
META=0xc1c0;MIX=0xc1c8;DESIRED=0xc1c9;LAST=0xc1ca;PACKED=0xc1cb
OLDPALS=bytes.fromhex('0000ff7f7f02ff030000ff7f10427b6f0000ff7f5001b522000017009f52bf73')
def pal(v):return b''.join(word(i) for i in v)
def fixed():
 a=Asm(0x2f62)
 a.label('gen_bridge') # A graph index, choose 128 compiled random variants per graph.
 a.e(0x47,0xfe,16);a.j(0xda,'gen6');a.e(0xd6,16,0x47,0x3e,7);a.j(0xc3,'gen_bank')
 a.label('gen6');a.e(0x3e,6)
 a.label('gen_bank');a.store(0x2000);a.e(0x78,0x87,0x87,0xc6,0x40,0x67,0x2e,0)
 # offset = seed*8; three SLA/RL pairs on DE (reset to original masked seed).
 a.load(0xc180);a.e(0xe6,127,0x5f,0x16,0)
 for _ in range(3):a.e(0xcb,0x23,0xcb,0x12)
 a.e(0x19);a.de(META);a.e(0x06,8)
 a.label('copy8');a.e(0x2a,0x12,0x13,0x05);a.j(0xc2,'copy8')
 a.val(0x2000,2);a.e(0xc9)
 a.label('room_bridge');a.at(0xcd,0x2bf7);a.val(0x2000,5);a.at(0xcd,0x4000);a.val(0x2000,1);a.at(0xc3,0x7680)
 a.label('diag_init');a.e(0x3e,4);a.at(0xcd,0x7e8);a.at(0xc3,0x6b79)
 return a.finish(),a.labels
def room(enemy,theme):
 a=Asm(0x4000)
 # LCD is off at all original call sites. Cleanup alternate map IDs from prior room.
 a.e(0xaf);a.store(PACKED);a.e(0xe0,0x4f);a.load(0xc055);a.e(0xfe,8);a.j(0xd2,'exit')
 a.e(0x5f,0x16,0);a.hl(META);a.e(0x19,0x7e);a.store(PACKED)
 # Always restore old decorated cells before redraw, but don't modify any other tile.
 a.hl(0x9820);a.at(0x01,0x220)
 a.label('clean');a.e(0x7e,0xfe,0xd0);a.j(0xca,'clean_tile');a.e(0xfe,0xd1);a.j(0xc2,'clean_next')
 a.label('clean_tile');a.e(0xd6,0xd0,0x77)
 a.label('clean_next');a.e(0x23,0x0b,0x78,0xb1);a.j(0xc2,'clean')
 a.load(PACKED);a.e(0xe6,0xc0);a.j(0xca,'sprites')
 for i,k in enumerate(['moss','crypt','ember'],1):
  a.e(0xfe,i<<6);a.j(0xca,k)
 a.j(0xc3,'sprites')
 for k in ['moss','crypt','ember']:
  a.label(k);a.e(0x3e,0x80,0xe0,0x68);a.j(0x21,k+'_pal');a.e(0x06,8)
  a.label(k+'_p');a.e(0x2a,0xe0,0x69,0x05);a.j(0xc2,k+'_p')
  a.j(0x21,k+'_tiles');a.de(0x8d00);a.at(0x01,32);a.call('copy');a.j(0xc3,'decorate')
 a.label('decorate')
 # Exactly 17 rows x 32 columns; only tile IDs 0 and 1 replaced. Sparse phase
 # based on both X and Y. HUD and active collision coordinates untouched.
 a.hl(0x9820);a.at(0x01,0x220)
 a.label('decor_loop');a.e(0x7e,0xfe,2);a.j(0xd2,'decor_next');a.e(0x57,0x7d,0x0f,0x0f,0x0f,0xad,0xe6,0x0f);a.j(0xc2,'decor_next');a.e(0x7a,0xc6,0xd0,0x77)
 a.label('decor_next');a.e(0x23,0x0b,0x78,0xb1);a.j(0xc2,'decor_loop')
 a.label('sprites');a.load(PACKED);a.e(0xe6,0x3f);a.j(0xca,'exit')
 a.e(0x3e,1,0xe0,0x4f);a.j(0x21,'enemy_tiles');a.de(0x8b00);a.at(0x01,256);a.call('copy')
 a.label('exit');a.e(0xaf,0xe0,0x4f,0xc9)
 a.label('copy');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy');a.e(0xc9)
 for k in ['moss','crypt','ember']:
  v=theme[k];a.label(k+'_pal');a.code.extend(pal(v['bg0_rgb555']));a.label(k+'_tiles');a.code.extend(bytes.fromhex(v['decorative_floor_tile_2bpp']+v['decorative_wall_tile_2bpp']))
 a.label('enemy_tiles')
 for k in ['bat','skeleton']:
  for f in enemy[k]['frames']:a.code.extend(bytes.fromhex(f))
 return a.finish(),a.labels
def render():
 a=Asm(0x7254)
 # At most two reserved palettes: #4, and an unused slot among 1..3.
 a.label('prepare');a.e(0xaf);a.store(DESIRED);a.load(0xc05f);a.e(0xb7);a.j(0xc2,'prepared');a.load(PACKED);a.e(0xe6,0x3f);a.j(0xca,'prepared')
 a.load(0xc023);a.e(0x87,0x87,0x47);a.load(0xc022);a.e(0x3d,0x80,0x5f,0x16,0);a.j(0x21,'choice');a.e(0x19,0x7e);a.store(DESIRED)
 a.label('prepared');a.e(0xaf);a.hl(0xc900);a.e(0xc9)
 for i in range(3):
  a.label('actor'+str(i));a.load(PACKED)
  for _ in range(2*i):a.e(0xcb,0x3f)
  a.e(0xe6,3);a.j(0xc3,'kind')
 a.label('kind');a.e(0xb7);a.j(0xca,'slime');a.e(0xfe,1);a.j(0xca,'bat')
 a.load(0xc005);a.e(0xe6,8,0x0f,0xc6,184);a.store(0xc9a7);a.load(DESIRED);a.e(0xf6,8);a.store(0xc9a8);a.e(0xc9)
 a.label('bat');a.load(0xc005);a.e(0xe6,4,0xc6,176);a.store(0xc9a7);a.val(0xc9a8,12);a.e(0xc9)
 a.label('slime');a.val(0xc9a7,48);a.val(0xc9a8,8);a.e(0xc9)
 # Regular cadence. Original boss movement uses the exact old dispatch.
 a.label('regular');a.load(PACKED);a.e(0xe6,0x3f);a.j(0xca,'old_tick');a.at(0xc3,0x060b)
 a.label('old_tick');a.load(0xc005);a.e(0xe6,3);a.at(0xc3,0x7a84)
 for i,(start,contact,skip) in enumerate([(0x0612,0x063e,0x0675),(0x067c,0x06a8,0x06df),(0x06e6,0x0712,0x0749)]):
  a.label('move'+str(i));a.load(0xc05f);a.e(0xb7);a.j(0xc2,'move_due'+str(i));a.load(PACKED)
  for _ in range(i*2):a.e(0xcb,0x3f)
  a.e(0xe6,3,0xfe,1);a.j(0xca,'bat_move'+str(i));a.e(0xfe,2);a.j(0xca,'ske_move'+str(i))
  a.load(0xc005);a.e(0xe6,3);a.at(0xc2,skip);a.j(0xc3,'move_due'+str(i))
  a.label('bat_move'+str(i));a.load(0xc005);a.e(0xe6,1);a.at(0xc2,skip);a.j(0xc3,'move_due'+str(i))
  a.label('ske_move'+str(i));a.load(0xc005);a.e(0xe6,7);a.at(0xc2,contact)
  a.label('move_due'+str(i));a.load(0xc000);a.at(0xc3,start+3)
 a.label('choice')
 for hero in (0,3,2,1):
  for weapon in (2,2,1,1):a.e(next(x for x in (1,2,3) if x not in (hero,weapon)))
 return a.finish(),a.labels
def contact_code():
 a=Asm(0x6520)
 for i,(contact,skip) in enumerate([(0x063e,0x0675),(0x06a8,0x06df),(0x0712,0x0749)]):
  a.label('contact'+str(i));a.load(0xc05f);a.e(0xb7);a.j(0xc2,'old'+str(i))
  a.load(0xc005);a.e(0xe6,3);a.at(0xc2,skip)
  a.label('old'+str(i));a.load(0xc004);a.at(0xc3,contact+3)
 return a.finish(),a.labels
def palette_code(art):
 a=Asm(0x7680)
 a.label('reset');a.e(0xaf);a.store(LAST);a.store(DESIRED)
 # Restore palettes on scene change while LCD remains disabled.
 a.e(0x3e,0x88,0xe0,0x6a);a.j(0x21,'original');a.e(0x06,32)
 a.label('reset_loop');a.e(0x2a,0xe0,0x6b,0x05);a.j(0xc2,'reset_loop')
 a.e(0xc9)
 a.label('vblank');a.e(0xf3);a.at(0xcd,0xff80)
 a.load(DESIRED);a.e(0x47);a.load(LAST);a.e(0xb8,0xc8)
 a.e(0xb7);a.j(0xca,'set_new');a.e(0x47,0x3d,0x87,0x87,0x87,0x5f,0x16,0);a.j(0x21,'original');a.e(0x19,0x78,0x87,0x87,0x87,0xf6,0x80);a.call('eight')
 a.label('set_new');a.load(DESIRED);a.store(LAST);a.e(0xb7);a.j(0xca,'restore_bat');a.e(0x87,0x87,0x87,0xf6,0x80);a.j(0x21,'skeleton');a.call('eight')
 a.e(0x3e,0xa0);a.j(0x21,'bat');a.j(0xc3,'eight')
 a.label('restore_bat');a.e(0x3e,0xa0);a.j(0x21,'original4');a.j(0xc3,'eight')
 a.label('eight');a.e(0xe0,0x6a,0x06,8);a.label('eight_loop');a.e(0x2a,0xe0,0x6b,0x05);a.j(0xc2,'eight_loop');a.e(0xc9)
 a.label('original');a.code.extend(OLDPALS[:24]);a.label('original4');a.code.extend(OLDPALS[24:])
 for name in ['bat','skeleton']:a.label(name);a.code.extend(pal(art[name]['palette_rgb555']))
 return a.finish(),a.labels
def build(base):
 assert len(base)==131072 and sha(base)==BASE_SHA,'wrong frozen Test014-B ROM'
 b=bytearray(base);regions={}
 def put(at,data,name,old=False):
  assert at+len(data)<=len(b)
  if not old:assert not any(b[at:at+len(data)]),(name,hex(at))
  b[at:at+len(data)]=data;regions[name]=[at,at+len(data)]
 def hook(at,op,target,n,name):put(at,bytes([op])+word(target)+bytes(n-3),name,True)
 art=json.loads((ROOT/'assets/enemy-sprite-tiles.json').read_text())['enemies'];theme=json.loads((ROOT/'assets/room-theme-tiles.json').read_text())
 fixedraw,fs=fixed();assert len(fixedraw)<=0x3000-0x2f62;put(0x2f62,fixedraw,'fixed_bridges')
 rr,rs=render();assert len(rr)<=0x7400-0x7254;put(0x7254,rr,'enemy_render_movement')
 pr,ps=palette_code(art);assert len(pr)<=0x7800-0x7680;put(0x7680,pr,'palette_allocator')
 cc,cs=contact_code();assert len(cc)<=0x6600-0x6520;put(0x6520,cc,'unchanged_contact_cadence')
 roomraw,rooms=room(art,theme);assert len(roomraw)<=0x4000;put(0x14000,roomraw,'bank5_room_art')
 save,ss=engine(base,18146,fs['gen_bridge']);assert len(save)<0x1b00;put(0xa500,save,'save_v3',True)
 # 128 choices per original graph, each generated from approved model. Full table fits banks 6/7.
 table=b''.join(validate(compose(g,seed),g) for n,i,g in graphs(base) for seed in range(128))
 assert len(table)==20480;put(0x18000,table,'banks6_7_encounter_table')
 hook(0x0762,0xc2,fs['diag_init'],3,'diagnostic_generation')
 hook(0x2bd3,0xcd,fs['room_bridge'],3,'room_theme_hook')
 hook(0x0800,0xcd,rs['prepare'],4,'palette_selection_prepare')
 for i,at in enumerate((0x08cf,0x08f8,0x0921)):hook(at,0xcd,rs['actor'+str(i)],15,'actor'+str(i)+'_hook')
 hook(0x2be0,0xcd,ps['vblank'],4,'vblank_palette_sync')
 hook(0x7a6f,0xc3,rs['regular'],8,'regular_movement_dispatch')
 for i,at in enumerate((0x0612,0x067c,0x06e6)):hook(at,0xc3,rs['move'+str(i)],3,'movement'+str(i))
 for i,at in enumerate((0x063e,0x06a8,0x0712)):hook(at,0xc3,cs['contact'+str(i)],3,'contact'+str(i))
 b[0x14d]=(-sum(b[0x134:0x14d])-25)&255;b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big');regions['checksums']=[0x14d,0x150]
 return bytes(b),dict(build='Test014-C',base_sha256=BASE_SHA,sha256=sha(b),rom_bytes=len(b),sram_bytes=8192,regions=regions,save_symbols=ss,room_symbols=rooms,render_symbols=rs,palette_symbols=ps,fixed_symbols=fs,metadata_wram=hex(META),metadata_bytes=8,save_schema='v3 276-byte payload, 293-byte record; legacy v1/v2 continue with original formats',encounter_samples=2560,enemy_tiles={'bat':[176,180],'skeleton':[184,188]},movement_periods={'slime':4,'bat':2,'skeleton':8},palette_policy='Bat #4, skeleton dynamically selected unused slot among #1–3; original palette restored at VBlank or room reload; old OAM budget unchanged')
def main():
 p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 b,m=build(a.base.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(b);a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['sha256'])
if __name__=='__main__':main()
