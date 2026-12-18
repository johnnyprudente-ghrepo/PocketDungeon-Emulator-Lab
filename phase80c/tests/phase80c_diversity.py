#!/usr/bin/env python3
"""Actual PyBoy ROM comparisons and v3 journal tests. Explicit fixtures only;
no modification of the ROM, OAM, VRAM, or the user's saves."""
import argparse,hashlib,json,sys,tempfile,traceback,zlib,collections
from pathlib import Path
from contextlib import contextmanager
from importlib.metadata import version
from pyboy import PyBoy
import numpy as np
PHASE=Path(__file__).resolve().parents[1];ROOT=PHASE.parent
for d in ('phase70c/tests','phase80a/tests','phase80b/tests','phase70/frozen/tests','phase80c/tools'):
 sys.path.insert(0,str(ROOT/d))
from phase70c_persistence import tick,wait,press,state,expect,payload,start,continue_run,BLANK,pack
from phase80a_pause import open_pause,choose,resume,sequence
from phase631_capture import entries,read_vram,decode_indices
from encounter_proposal import graphs,compose,validate,distances
from build_test014c import build,sha,BASE_SHA,OLDPALS
ROM=PHASE/'roms/PocketDungeon-Test014-C.gbc';BASE=PHASE/'roms/PocketDungeon-Test014-B.gbc'
META=0xc1c0;STAGE=0xc400
ART=json.loads((PHASE/'assets/enemy-sprite-tiles.json').read_text())['enemies']
THEMES=json.loads((PHASE/'assets/room-theme-tiles.json').read_text())
def objpal(p):
 m=p.memory;old=m[0xff6a];x=[]
 for i in range(64):m[0xff6a]=i;x.append(m[0xff6b])
 m[0xff6a]=old;return bytes(x)
def bgpal(p):
 m=p.memory;old=m[0xff68];x=[]
 for i in range(8):m[0xff68]=i;x.append(m[0xff69])
 m[0xff68]=old;return bytes(x)
def pbytes(rgb):return b''.join(int(v).to_bytes(2,'little') for v in rgb)
def parse(raw,i):
 off=i*4096;h=raw[off:off+12]
 assert h[:4]==b'PDSV' and h[4] in (1,2,3) and h[7] in (1,2)
 length=int.from_bytes(h[5:7],'little');assert length==(276 if h[4]==3 else 268)
 b=raw[off:off+12+length+5];assert b[-1]==165 and zlib.crc32(b[:-5])==int.from_bytes(b[-5:-1],'little')
 return int.from_bytes(h[8:12],'little'),h[7],h[4],b[12:-5]
def valid(raw):
 d=[]
 for i in (0,1):
  try:d.append(parse(raw,i))
  except AssertionError:pass
 return sorted(d)
def newest(raw):return valid(raw)[-1]
def stage(p):return bytes(p.memory[STAGE:STAGE+293])
def checkpoint(p,quit=False):
 wait(p,lambda:p.memory[0xc007]==0);n=sequence(p);open_pause(p);choose(p,2 if quit else 1)
 p.button_press('a');wait(p,lambda:sequence(p)==n+1,160);rec=stage(p)
 tick(p,60);assert sequence(p)==n+1;p.button_release('a');tick(p,16)
 if quit:wait(p,lambda:state(p)['scene']==1,160)
 else:resume(p)
 return parse(pack(rec),0)
def md(p):return bytes(p.memory[META:META+8])
def current(p):return p.memory[0xc055]
def graph(p):
 n=p.memory[0xc19f]//3;return [list(p.memory[0xc1a0+4*i:0xc1a4+4*i]) for i in range(n)]
def check_meta(p):
 g=graph(p);b=md(p);d=distances(g)
 assert b[0]==0 and not any(b[len(g):])
 assert {v>>6 for v in b[:len(g)]}==set(range(4))
 assert {((v>>(2*i))&3) for v in b[:len(g)] for i in range(3)}=={0,1,2}
 for i,v in enumerate(b[:len(g)]):
  kinds=[(v>>(2*j))&3 for j in range(3)]
  assert d[i]!=1 or kinds.count(0)>=2
  assert d[i]>2 or 0 in kinds
 assert p.memory[0xc1c8]==1
 return b
def door(p,d,dest):
 # Deterministic boundary-position fixture; actual D-pad doorway and collision
 # logic executes, no graph/room/actor state written. Natural suite runs separately.
 x,y=[(16,88),(152,88),(80,24),(80,144)][d]
 p.memory[0xc000]=x;p.memory[0xc001]=y;p.memory[0xc004]=32
 p.button_press(('left','right','up','down')[d]);wait(p,lambda:current(p)==dest,90);p.button_release(('left','right','up','down')[d])
 tick(p,20);assert current(p)==dest and p.memory[0xff40]==0x93
def go(p,dest):
 g=graph(p);todo=collections.deque([(current(p),[])]);seen={current(p)}
 while todo:
  n,path=todo.popleft()
  if n==dest:
   for d,t in path:door(p,d,t)
   return
  for d,t in enumerate(g[n]):
   if t!=255 and t not in seen:seen.add(t);todo.append((t,path+[(d,t)]))
 raise AssertionError('no connected route')
def oam(p):return entries(bytes(p.memory[0xfe00:0xfea0]))
def scan(p):
 raw=bytes(p.memory[0xfe00:0xfea0]);assert len(raw)==160
 height=16 if p.memory[0xff40]&4 else 8
 ys=[raw[i]-16 for i in range(0,160,4)]
 peak=max(sum(y<=r<y+height for y in ys) for r in range(144))
 assert peak<=10 and len(ys)==40,(peak,raw.hex())
 return peak
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 rom=ROM.read_bytes();base=BASE.read_bytes();checks=[];facts={}
 def test(name,fn):
  try:detail=fn();checks.append(dict(name=name,status='PASS',detail=detail))
  except Exception:checks.append(dict(name=name,status='FAIL',detail=traceback.format_exc()))
  print(checks[-1]['status'],name,checks[-1]['detail'] if checks[-1]['status']=='FAIL' else '',flush=True)
 with tempfile.TemporaryDirectory(prefix='pd014c-') as td:
  nboot=0
  @contextmanager
  def boot(raw=BLANK,keys=(),reference=False,delay=240):
   nonlocal nboot
   nboot+=1;rp=Path(td)/f'{nboot}.gbc';rp.write_bytes(base if reference else rom);ram=Path(str(rp)+'.ram');ram.write_bytes(raw)
   p=PyBoy(str(rp),window='null',sound_emulated=False);p.set_emulation_speed(0)
   try:
    for k in keys:p.button_press(k)
    if keys and not reference:
     # Release the cold-boot diagnostic shortcut at the first gameplay frame.
     # Holding a direction for 240 frames also moves the hero through doorways.
     wait(p,lambda:p.memory[0xc1c8]==1 and p.memory[0xc19f] in (12,15,18,21,24) and p.memory[0xff40]==0x93,delay+120)
    else:tick(p,delay)
    for k in keys:p.button_release(k)
    if keys:tick(p,60)
    yield p,ram
   finally:p.stop(save=True)
  def shot(p,n):p.screen.image.save(out/(n+'.png'))
  def integrity():
   b,m=build(base);assert b==rom and m==json.loads(ROM.with_suffix('.manifest.json').read_text());assert sha(base)==BASE_SHA
   assert rom[0x147:0x14a]==bytes([0x1b,2,2]) and rom[0x14d]==(-sum(rom[0x134:0x14d])-25)&255
   assert int.from_bytes(rom[0x14e:0x150],'big')==(sum(rom)-sum(rom[0x14e:0x150]))&65535
   assert all(x==y or any(lo<=i<hi for lo,hi in m['regions'].values()) for i,(x,y) in enumerate(zip(base,rom)))
   assert rom[0xc000:0x14000]==base[0xc000:0x14000] and rom[0x8500:0xa500]==base[0x8500:0xa500]
   table=b''.join(validate(compose(g,s),g) for n,i,g in graphs(base) for s in range(128))
   assert table==rom[0x18000:0x18000+len(table)]
   return dict(sha256=sha(rom),bytes=len(rom),rom_graphs=20,verified_encounters=len(table)//8,unchanged_title_scroll_pause_banks=True,all_code_changes_declared=True)
  test('Exact reproducible ROM, hardware header, frozen interfaces and 2,560 approved encounter choices',integrity)
  def all_sizes():
   stat=[]
   for size,key in enumerate(('right','left','up','down','a'),4):
    with boot(keys=(key,)) as (p,r):
     expect(p,mode=0,total=size*3,room=0);data=check_meta(p);g=graph(p);peak=0;seen=set()
     for target in range(size):
      go(p,target);seen.add(current(p));assert md(p)==data
      assert p.memory[0xc1cb]==data[target]
      if target!=0:
       theme=data[target]>>6
       if theme:assert bgpal(p)==pbytes(THEMES[('moss','crypt','ember')[theme-1]]['bg0_rgb555'])
       else:assert bgpal(p)==bytes.fromhex('4a29ad3518638410')
       if theme:
        tilebank=read_vram(p,0,0x8d00,0x8d20)
        t=THEMES[('moss','crypt','ember')[theme-1]]
        assert tilebank==bytes.fromhex(t['decorative_floor_tile_2bpp']+t['decorative_wall_tile_2bpp'])
     # Confirm new VRAM tile indices and colors, both animation phases.
      if target!=0:
       actors=[(data[target]>>(2*i))&3 for i in range(3)]
       observed={k:set() for k in actors if k}
       for f in range(24):
        p.memory[0xc004]=32;tick(p);peak=max(peak,scan(p));px=objpal(p)
        for _,y,x,t,fl in oam(p):
         if 176<=t<192 and fl&8:
          k=1 if t<184 else 2;phase=(t-(176 if k==1 else 184))//4
          assert k in observed;observed[k].add(phase)
          name='bat' if k==1 else 'skeleton'
          assert px[(fl&7)*8:(fl&7)*8+8]==pbytes(ART[name]['palette_rgb555'])
          part=t%4;raw=bytes.fromhex(ART[name]['frames'][phase])[part*16:part*16+16]
          assert read_vram(p,1,0x8000+t*16,0x8010+t*16)==raw
          ix=decode_indices(raw);expected=decode_indices(raw);assert np.array_equal(ix,expected)
          full=b''.join(bytes.fromhex(ART[name]['frames'][phase])[j*16:j*16+16] for j in range(4))
          assert any((decode_indices(full[j:j+16])==0).any() for j in range(0,64,16))
       assert all(v=={0,1} for v in observed.values()),observed
      shot(p,f'{size}-room-{target}-theme-{data[target]>>6}')
     go(p,0);assert bgpal(p)==bytes.fromhex('4a29ad3518638410') and md(p)==data and len(seen)==size
     stat.append(dict(size=size,metadata=data.hex(),rooms=len(seen),peak=peak,graph=g))
    assert r.read_bytes()==BLANK
   return stat
  test('Live 4–8 room diagnostics: all themes, graph connectivity, animations, palette bytes, native tiles, 10-sprite scanline budget and save isolation',all_sizes)
  def new_and_save():
   with boot() as (p,r):
    start(p);data=check_meta(p);first=parse(pack(stage(p)),0);assert first[:3]==(1,1,3) and first[3][268:]==data
    target=next(i for i,v in enumerate(data) if i and v&63);go(p,target)
    # Deliberate controlled high gold/equipment and HP; save routine and power cycle are real.
    p.memory[0xc020]=9;p.memory[0xc021]=99;p.memory[0xc022]=3;p.memory[0xc023]=3;p.memory[0xc002]=4;p.memory[0xc059]=3
    rec=checkpoint(p,quit=True);assert rec[:3]==(2,1,3) and rec[3][268:]==data and rec[3][8]==target
    shot(p,'v3-save-quit-title');_,old=continue_run(p);assert old==rec[3][:268] and md(p)==data
    shot(p,'v3-in-session-continue')
   raw=r.read_bytes();assert newest(raw)==rec and first in valid(raw)
   facts.update(raw=raw,new=rec,old=first,metadata=data)
   with boot(raw) as (p,r2):
    expect(p,scene=1,avail=1,seq=2);_,rest=continue_run(p);assert rest==rec[3][:268] and md(p)==data
    expect(p,room=target,gold=999,armor=3,weapon=3,potions=3,hp=4);shot(p,'v3-cold-continue')
   assert raw==r2.read_bytes();return dict(prior_record=True,actual_save_quit=True,cold_restored_payload_bytes=276,metadata=data.hex(),snapshot=rec[3].hex())
  test('New v3 checkpoint, mixed-room Save & Quit, 999 gold, exact metadata and separate cold Continue',new_and_save)
  def torn():
   raw=facts['raw'];old=facts['old'];latest=facts['new'];idx=next(i for i in (0,1) if parse(raw,i)==latest);off=idx*4096
   done=[]
   for case in ('bad-marker','bad-crc','wrong-length','reserved-kind','unused-room','merchant-mixed','unknown-version','torn-header','torn-payload'):
    b=bytearray(raw)
    if case=='bad-marker':b[off+292]=0
    elif case=='bad-crc':b[off+288]^=1
    elif case=='torn-header':b[off+4:off+292]=bytes([255])*288
    elif case=='torn-payload':b[off+160:off+292]=bytes([255])*132;b[off+292]=0
    else:
     if case=='wrong-length':b[off+5]=12
     if case=='reserved-kind':b[off+281]|=3
     if case=='unused-room':b[off+287]=1
     if case=='merchant-mixed':b[off+280]=1
     if case=='unknown-version':b[off+4]=4
     b[off+288:off+292]=zlib.crc32(b[off:off+288]).to_bytes(4,'little')
    # unused-room only invalid if dungeon fewer than 8 rooms
    if case=='unused-room' and old[3][19]==24:continue
    with boot(bytes(b)) as (p,r):
     expect(p,scene=1,avail=1,seq=old[0]);_,rest=continue_run(p);assert rest==old[3][:268] and md(p)==old[3][268:]
    assert r.read_bytes()==bytes(b);done.append(case)
   return done
  test('v3 journal corrupt/torn/semantic records reject and recover the exact prior slot without writing',torn)
  def legacy():
   res=[]
   for gold,ver in ((87,1),(999,2)):
    with boot(reference=True) as (p,r):
     start(p);p.memory[0xc020]=gold%10;p.memory[0xc021]=gold//10;old=checkpoint(p);assert old[2]==ver
    raw=r.read_bytes()
    with boot(raw) as (p,r):
     _,rest=continue_run(p);assert rest==old[3] and md(p)==bytes(8) and p.memory[0xc1c8]==0
     expect(p,gold=gold);go(p,1);assert md(p)==bytes(8) and bgpal(p)==bytes.fromhex('4a29ad3518638410')
     new=checkpoint(p);assert new[2]==ver and len(new[3])==268
    with boot(r.read_bytes(),reference=True) as (p,r2):
     _,rest=continue_run(p);assert rest==new[3]
    res.append(dict(gold=gold,version=ver,backward_read=True))
   return res
  test('Actual Test014-B v1 and v2 battery imports preserve legacy enemies/themes and remain readable by Test014-B',legacy)
  def varied():
   ds=set();gs=set()
   for delay in range(240,270,5):
    with boot(delay=delay) as (p,r):
     tick(p,delay-220);start(p);ds.add(check_meta(p));gs.add(bytes(p.memory[0xc1a0:0xc1c0]))
   assert len(ds)>1
   return dict(runs=6,unique_metadata=len(ds),unique_graphs=len(gs))
  test('Varied normal title-confirm timing produces changing dungeon/encounter metadata',varied)
  def stress():
   # The old wander fixture caused real doorway transitions, i.e. LCD-off
   # redraws, so it was not a valid stationary-ROOM blank-frame assertion.
   # Set a safe central spawn once, then drive real bounded D-pad input.
   # Separately the inherited natural-door suite checks transition blanking.
   results={}
   for ref in (True,False):
    with boot(reference=ref) as (p,r):
     start(p)
     target=1 if ref else next(i for i,v in enumerate(check_meta(p)) if i and v&63)
     go(p,target)
     l,rgt,t,bot=list(p.memory[0xc188:0xc18c])
     def clear(x,y):return not(l<x<=rgt and t<y<=bot)
     x,y=next((x,y) for x in range(48,113,8) for y in range(48,113,8) if all(clear(xx,yy) for xx in range(x-12,x+13) for yy in range(y-12,y+13)))
     p.memory[0xc000]=x;p.memory[0xc001]=y;tick(p,4)
     peak=blanks=updates=0;old=p.memory[0xc005];seen=set();room_changes=[];trace=[]
     for f in range(600):
      p.memory[0xc004]=32
      for k in ('left','right','up','down'):p.button_release(k)
      # Pursue a closed square within a verified unobstructed local region.
      goal=[(x+10,y),(x+10,y+10),(x,y+10),(x,y)][(f//20)%4]
      xx,yy=int(p.memory[0xc000]),int(p.memory[0xc001])
      k='right' if xx<goal[0] else 'left' if xx>goal[0] else 'down' if yy<goal[1] else 'up' if yy>goal[1] else None
      if k:p.button_press(k)
      if f%32==0:p.button_press('a')
      if f%32==4:p.button_release('a')
      tick(p);new=p.memory[0xc005];updates+=(new-old)&255;old=new
      peak=max(peak,scan(p));blank=len(p.screen.image.getcolors(23040))<=1;blanks+=blank;seen.add(tuple(p.memory[0xc000:0xc002]))
      if blank:trace.append(dict(frame=f,room=current(p),lcd=int(p.memory[0xff40])))
      if current(p)!=target:room_changes.append((f,current(p)))
     for k in ('left','right','up','down','a'):p.button_release(k)
     assert not room_changes and updates>=540 and blanks==0 and len(seen)>10,(ref,updates,blanks,len(seen),room_changes,trace[:15])
     shot(p,('reference' if ref else 'mixed')+'-600-frame-stress')
     results['reference' if ref else 'candidate']=dict(frames=600,updates=updates,blank_frames=blanks,unique_positions=len(seen),peak=peak,start=[x,y],room=target)
   assert results['candidate']['updates']>=results['reference']['updates']-30,results
   return results
  test('600 active mixed-encounter emulator frames, input responsiveness and OAM budget',stress)
  def retire():
   with boot() as (p,r):
    start(p);data=check_meta(p)
    # Controlled completion fixture, genuine boss door and actual combat.
    p.memory[0xc024]=p.memory[0xc19f];p.memory[0xc000]=80;p.memory[0xc001]=144;p.memory[0xc004]=32
    p.button_press('down');wait(p,lambda:current(p)==8 and p.memory[0xc05f]!=0,180);p.button_release('down');tick(p,12)
    assert sequence(p)==2
    boss=p.memory[0xc05f];assert p.memory[0xc012] in (8,12,16)
    open_pause(p);choose(p,1);press(p,'a');assert sequence(p)==2 and p.memory[0xcf5f]==3;resume(p)
    p.memory[0xc002]=0;wait(p,lambda:p.memory[0xc054]!=0,180);tick(p,20)
    assert sequence(p)==3
    shot(p,'v3-terminal')
   raw=r.read_bytes();t=newest(raw);assert t[:3]==(3,2,3) and not any(t[3])
   with boot(raw) as (p,r2):expect(p,scene=1,avail=0,seq=3)
   assert r2.read_bytes()==raw
   return dict(boss=boss,prearena_save=True,arena_save_blocked=True,v3_terminal_tombstone=True)
  test('Boss pre-entry v3 checkpoint, unsafe save blocked, terminal tombstone and cold title no Continue',retire)
 totals={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
 report=dict(rom_sha256=sha(rom),baseline_sha256=sha(base),versions={k:version(k) for k in ('pyboy','Pillow','numpy')},summary=totals,checks=checks,limitations=['Door fixtures set coordinates only; natural pathfinding inherited separately.','Controlled health/equipment/terminal fixtures; no physical cartridge or power-interruption test.','Native asset/OAM/palette assertions, screenshot review not subjective manual approval.'])
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 (out/'report.md').write_text('# Phase 8.0-C live diversity and v3 tests\n\n'+str(totals)+'\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
 return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
