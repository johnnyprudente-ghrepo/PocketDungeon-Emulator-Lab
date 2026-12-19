#!/usr/bin/env python3
"""Phase 9.0-B preview - actual PyBoy tests; named fixtures only WRAM."""
import argparse,collections,json,tempfile,traceback,sys,hashlib,wave,io
import numpy as np
from pathlib import Path
from pyboy import PyBoy
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'tools'))
from build_test015b import *
from build_test015b1 import build as hotfix, REF as PREVIEW, FIRST, GRACE, WINDOW
from build_test015b2 import build as audiobuild, REF, MUSIC, STEP, FXCOUNT, LASTFX, SEALS
from build_test015b3 import build as newbuild, REF as AUDIO_REF, ACTIVE as TREASURE, ITEM, PHASE, COUNT
J=json.loads((P/'assets/overworld-native-concept.json').read_text());ROM=P/'roms/PocketDungeon-Test015-B.3.gbc';BASE=P/'roms/PocketDungeon-Test015-A.1.gbc'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=P/'results');args=ap.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
 checks=[]
 def check(n,fn):
  try:checks.append(dict(name=n,status='PASS',detail=fn()))
  except Exception:checks.append(dict(name=n,status='FAIL',detail=traceback.format_exc()))
  print(checks[-1]['status'],n,checks[-1]['detail'] if checks[-1]['status']=='FAIL' else '',flush=True)
 def boot(path,raw=None,keys=()):
  rp=Path(td)/('run'+str(len(list(Path(td).glob('*.gbc'))))+'.gbc');rp.write_bytes(path.read_bytes())
  ram=Path(str(rp)+'.ram');ram.write_bytes(raw or bytes([255])*8192)
  p=PyBoy(str(rp),window='null',sound_emulated=True,sound_volume=100);p.set_emulation_speed(0)
  for k in keys:p.button_press(k)
  p.tick(180)
  for k in keys:p.button_release(k)
  return p,ram
 def tick(n=1):assert p.tick(n,render=True)
 def press(k,n=1):p.button_press(k);tick(n);p.button_release(k);tick(10)
 def capture_audio(name,n,protect=False):
  samples=[]
  for i in range(n):
   if protect and i%30==0:p.memory[0xc004]=250
   tick();samples.append(p.sound.ndarray.copy())
  ar=np.concatenate(samples).astype(np.int16)*256
  with wave.open(str(out/(name+'.wav')),'wb') as f:
   f.setnchannels(2);f.setsampwidth(2);f.setframerate(p.sound.sample_rate);f.writeframes(ar.astype('<i2').tobytes())
  assert np.max(np.abs(ar.astype(np.int32)))>1000 and np.count_nonzero(ar)>len(ar)//4,(name,np.max(np.abs(ar.astype(np.int32))))
  return dict(samples=len(ar),peak=int(np.max(np.abs(ar.astype(np.int32)))),sha256=hashlib.sha256(ar.tobytes()).hexdigest())
 def pos():return (p.memory[X],p.memory[Y])
 def shot(n):p.screen.image.save(out/(n+'.png'))
 def go(target):
  s=J['screens'][NAMES[p.memory[MAP]]];start=pos();q=collections.deque([(start,[])]);seen={start}
  while q:
   v,path=q.popleft()
   if v==tuple(target):break
   for k,dx,dy in [('left',-1,0),('right',1,0),('up',0,-1),('down',0,1)]:
    w=v[0]+dx,v[1]+dy
    if 0<=w[0]<20 and 2<=w[1]<=16 and w not in seen and not s['collision'][w[1]][w[0]]:
     seen.add(w);q.append((w,path+[k]))
  else:raise AssertionError(('unreachable',target))
  for k in path:press(k)
  assert pos()==tuple(target),(pos(),target,path)
 def visit(n):
  if p.memory[MAP]:
   edge,key={1:((19,9),'right'),2:((10,16),'down'),3:((0,9),'left'),4:((10,2),'up')}[p.memory[MAP]]
   go(edge);press(key);tick(20);assert p.memory[MAP]==0
  if n:
   edge,key={1:((0,9),'left'),2:((10,2),'up'),3:((19,9),'right'),4:((10,16),'down')}[n]
   go(edge);press(key);tick(20);assert p.memory[MAP]==n
   go(J['screens'][NAMES[n]]['approach'])
  shot('world-'+NAMES[n])
 def enter():
  press('a',8);tick(40);assert p.memory[STAGE]==0 and p.memory[0xc055]==0,(list(p.memory[CAMP:CAMP+32]),p.memory[0xc055],p.memory[0xc05f],p.memory[0xff40])
  p.memory[0xc004]=250
 def exit_root():
  p.button_press('select');p.button_press('b');tick(12);p.button_release('select');p.button_release('b');tick(30);assert p.memory[STAGE]==1
 def staggered_exit(first,second,gap=0,hold=3,overlap=False):
  assert p.memory[STAGE]==0 and p.memory[0xc055]==0
  expected=p.memory[ACTIVE];p.memory[0xc004]=250
  p.button_press(first);tick(hold)
  assert p.memory[STAGE]==0 and p.memory[0xce66]==0
  if not overlap:p.button_release(first);tick(gap)
  assert p.memory[STAGE]==0 and p.memory[0xce66]==0 and p.memory[FIRST] in (2,4)
  p.button_press(second);tick(8);p.button_release(first);p.button_release(second);tick(40)
  assert p.memory[STAGE]==1 and p.memory[MAP]==expected and p.memory[FIRST]==0 and p.memory[GRACE]==0,(expected,first,second,gap,hold,list(p.memory[CAMP:CAMP+32]))
  shot('exit-'+str(expected)+'-'+first+'-'+str(gap)+'-'+str(hold))
 def victory():
  # Fixture: complete regular enemy count, clear all canonical enemy HP, move to real gate.
  p.memory[0xc024]=p.memory[0xc19f]
  for slot in range(3):p.memory[0xc012+3*slot]=0
  for r in range(8):
   for slot in range(3):p.memory[0xc202+r*32+3*slot]=0
  p.memory[0xc000]=80;p.memory[0xc001]=144;p.memory[0xc004]=250
  press('down',12);tick(25);assert p.memory[0xc055]==8 and p.memory[0xc05f] in (1,2,3)
  # Chord must not leave a boss chamber; legacy nonroot SELECT opens inventory.
  p.button_press('b');p.button_press('select');tick(8);p.button_release('b');p.button_release('select');tick(30)
  assert p.memory[STAGE]==0 and p.memory[0xc055]==8
  if p.memory[0xce66]:press('b',8);tick(20)
  assert p.memory[STAGE]==0 and p.memory[0xc055]==8 and not p.memory[0xce66]
  shot('arena-'+str(p.memory[ACTIVE]))
  # Put a one-HP boss within sword range, then use a real A press.
  p.memory[0xc000]=80;p.memory[0xc001]=80;p.memory[0xc010]=94;p.memory[0xc011]=80
  p.memory[0xc012]=1;p.memory[0xc003]=0;p.memory[0xc007]=0;p.memory[0xc004]=250
  if p.memory[ACTIVE]==4:
   p.button_press('a')
   for _ in range(60):
    tick()
    if p.memory[STAGE]==2:break
   assert p.memory[STAGE]==2 and p.memory[CLEAR]==4
   capture_audio('victory-fanfare',170)
   assert p.memory[STAGE]==2 and p.memory[SEALS]==4 and p.memory[MUSIC]==3
   shot('campaign-victory')
   p.button_release('a');tick(15)
   # Waiting or B must not dismiss the completed scene. Fresh A/START does.
   before=bytes(p.memory[SHARED:SHARED+6]);press('b',8);assert p.memory[STAGE]==2
   press('start',8);tick(45);assert p.memory[STAGE]==1 and p.memory[MAP]==4 and p.memory[MUSIC]==1 and bytes(p.memory[SHARED:SHARED+6])==before
  else:
   press('a',8);tick(80)
   assert p.memory[CLEAR]==p.memory[ACTIVE] and p.memory[STAGE]==1 and p.memory[MUSIC]==1
  shot('clear-'+str(p.memory[CLEAR]))
 def identity():
  pre,_=build(BASE.read_bytes());assert pre==PREVIEW.read_bytes();mid,_=hotfix(pre);assert mid==REF.read_bytes();audio,_=audiobuild(mid);assert audio==AUDIO_REF.read_bytes();b,m=newbuild(audio);assert b==ROM.read_bytes();assert b[0x148]==3 and len(b)==262144;assert b[0x14d]==(-sum(b[0x134:0x14d])-25)&255;assert int.from_bytes(b[0x14e:0x150],'big')==(sum(b)-sum(b[0x14e:0x150]))&65535
  return m['sha256']
 check('Exact reference, reproducible ROM, header/global checksums',identity)
 with tempfile.TemporaryDirectory() as td:
  p,ram=boot(ROM)
  try:
   def new():
    assert p.memory[0xcf64]==1;press('a',8);tick(120);assert p.memory[CAMP]==0xa7 and p.memory[STAGE]==1 and p.memory[MAP]==0 and pos()==(10,11);shot('new-game');return 'normal title A, no diagnostic modifier'
   check('New Game launches overworld',new)
   audio_world={}
   def music_world():
    assert p.memory[MUSIC]==1
    audio_world.update(capture_audio('overworld-theme',420))
    assert p.memory[MUSIC]==1 and p.memory[STEP]>0
    return audio_world
   check('Original overworld music produces live stereo APU audio',music_world)
   def exteriors():
    for n in (2,3,4,1,0):visit(n)
    return 'five scenes, natural BFS-guided D-pad movement; all exits reciprocal'
   check('All five exteriors and reciprocal connections',exteriors)
   def stress():
    frames=0;peak=0;mincolors=999
    for n in range(5):
     visit(n)
     for k in range(120):
      # Alternating short directional presses, no fixture-position writes.
      if k%20==0:p.button_press('left' if k%40==0 else 'right')
      if k%20==6:p.button_release('left');p.button_release('right')
      tick();frames+=1
      oam=bytes(p.memory[0xfe00:0xfea0]);ys=[oam[i]-16 for i in range(0,160,4) if 0<oam[i]<160 and 0<oam[i+1]<168]
      scan=max(sum(y<=line<y+8 for y in ys) for line in range(144));peak=max(peak,scan)
      colors=len(p.screen.image.getcolors(23040));mincolors=min(mincolors,colors)
      assert len(ys)==4 and scan<=10 and colors>8 and p.memory[0xff40]==0x93
     shot('stress-'+NAMES[n])
    return dict(frames=frames,peak_scanline=peak,min_screen_colors=mincolors,blank_frames=0)
   check('600-frame overworld movement and sprite/render stress',stress)
   def locked():
    for n in (2,3,4):
     visit(n);press('a',8);tick(12);assert p.memory[STAGE]==1 and p.memory[VIS]==0 and p.memory[CLEAR]==0;shot('locked-'+str(n))
    return 'three locked entrances reject actual A input'
   check('Sequential locks before Stone clear',locked)
   def collision():
    visit(1);s=J['screens'][NAMES[1]]
    for y in range(3,16):
     for x in range(1,19):
      if not s['collision'][y][x] and s['collision'][y][x+1]:
       try:go((x,y))
       except AssertionError:continue
       press('right');assert pos()==(x,y);return (x,y)
    raise AssertionError('no wall')
   check('Solid exterior tile prevents movement',collision)
   def restore():
    visit(1);enter();assert p.memory[0xc350]==1
    seed=p.memory[0xc180];graph=list(p.memory[0xc1a0:0xc1c0])
    p.memory[0xc002]=5;p.memory[0xc020]=7;p.memory[0xc021]=12;p.memory[0xc059]=3;p.memory[0xc022]=2;p.memory[0xc023]=1
    p.memory[0xc012]=0;p.memory[0xc024]=1
    exit_root();assert p.memory[SHARED+1]==7 and p.memory[SHARED+2]==12
    enter();assert p.memory[0xc180]==seed and list(p.memory[0xc1a0:0xc1c0])==graph
    assert p.memory[0xc024]==1 and p.memory[0xc012]==0 and list(p.memory[0xc020:0xc024])==[7,12,2,1] and p.memory[0xc059]==3
    shot('stone-revisited');return 'seed, graph, defeated enemy, gold 127, potion stock and gear; controlled WRAM progression fixture'
   check('Stone Keep exit/re-entry preserves state and global inventory',restore)
   def dungeon_audio():
    assert p.memory[MUSIC]==2
    dungeon=capture_audio('dungeon-theme',420,True)
    assert dungeon['sha256']!=audio_world['sha256']
    return dungeon
   check('Original dungeon music is distinct and plays in dungeon',dungeon_audio)
   def effects():
    m=p.memory;orig=list(m[0xc020:0xc024]);stock=m[0xc059];hp=m[0xc002]
    # Sword: controlled actor position and attack cooldown, actual A input.
    m[0xc000]=80;m[0xc001]=96;m[0xc004]=250;m[0xc003]=0;m[0xc007]=0;tick(3)
    n=m[FXCOUNT];press('a',4);assert m[FXCOUNT]!=n and m[LASTFX]==1,(m[FXCOUNT],n,m[LASTFX],m[0xc007])
    tick(30)
    # Pickup: place gold loot in reachable space and walk over it.
    m[0xc030:0xc036]=[44,48,1,1,0,0];m[0xc000]=44;m[0xc001]=48;m[0xc004]=250;n=m[FXCOUNT];tick(6)
    assert m[0xc032]==0 and m[FXCOUNT]!=n and m[LASTFX]==2,(m[0xc032],m[FXCOUNT],n,m[LASTFX])
    tick(20)
    # Hurt: actual contact damage from a regular enemy placed beside the hero.
    m[0xc000]=80;m[0xc001]=96;m[0xc002]=5;m[0xc004]=0;m[0xc010:0xc013]=[80,96,2]
    tick(1);start=m[FXCOUNT]
    for _ in range(60):
     tick()
     if m[0xc002]<5 and m[LASTFX]==3:break
    assert m[0xc002]<5 and m[LASTFX]==3,(m[0xc002],m[LASTFX],m[FXCOUNT],start)
    m[0xc004]=250;m[0xc012]=0;m[0xc002]=hp;m[0xc020:0xc024]=orig;m[0xc059]=stock;tick(30)
    return 'actual A slash, real gold collection, real contact damage; controlled WRAM placements; one-shot event IDs 1/2/3'
   state=io.BytesIO();p.save_state(state)
   check('Sword, pickup and player damage sounds trigger on gameplay events',effects)
   state.seek(0);p.load_state(state)
   def forgiving_stone():
    for first,second,gap,hold,overlap in [('b','select',20,3,False),('select','b',12,3,False),('b','select',0,90,True),('select','b',0,90,True)]:
     staggered_exit(first,second,gap,hold,overlap);enter()
    return 'Stone: both tap orders, 12 and 20 frame released gaps, both held-first orders (90 frames)'
   check('Forgiving exit timing and repeat re-entry in Stone Keep',forgiving_stone)
   def nonroot():
    # Reach the genuine puzzle-connected room. Position/key fixtures
    # are explicit; transition is produced by actual directional input.
    m=p.memory;d,neighbor=m[0xc322:0xc324];assert 0<=d<4 and neighbor<8
    directions=('left','right','up','down');edges=((16,88),(152,88),(80,24),(80,144))
    if m[0xc321]==0:
     m[0xc000]=72;m[0xc001]=56;m[0xc004]=250;tick(4)
    assert m[0xc321] in (1,2)
    m[0xc000],m[0xc001]=edges[d];m[0xc004]=250
    p.button_press('b');tick(4);assert m[FIRST]==2
    p.button_press(directions[d])
    for _ in range(100):
     tick()
     if m[0xc055]==neighbor:break
    p.button_release('b');p.button_release(directions[d]);tick(20)
    assert m[0xc055]==neighbor and m[STAGE]==0 and m[FIRST]==0 and m[GRACE]==0
    p.button_press('b');p.button_press('select');tick(8);p.button_release('b');p.button_release('select');tick(30)
    assert m[STAGE]==0 and m[0xc055]==neighbor and m[0xce66]
    press('b',8);tick(20);assert not m[0xce66]
    rd=d^1;assert m[0xc1a0+neighbor*4+rd]==0
    m[0xc000],m[0xc001]=edges[rd];m[0xc004]=250
    p.button_press(directions[rd])
    for _ in range(100):
     tick()
     if m[0xc055]==0:break
    p.button_release(directions[rd]);tick(20)
    assert m[0xc055]==0 and m[STAGE]==0
    return 'real reciprocal doorway, pending B cleared leaving room R1, chord cannot leave nonroot'
   check('Exit is root-only and pending inputs clear across room transitions',nonroot)
   def economy():
    # Explicit test fixture: prior audio test may have generated additional loot.
    p.memory[0xc020:0xc024]=[7,12,2,1];p.memory[0xc059]=3
    p.memory[0xc000]=80;p.memory[0xc001]=80;p.memory[0xc004]=250
    press('b',8);tick(40);assert p.memory[0xce66]==1 and p.memory[0xce60]==1
    p.memory[0xc020:0xc022]=[7,12];p.memory[0xc059]=3
    press('down',8);assert p.memory[0xce61]==1
    press('a',8);assert list(p.memory[0xc020:0xc022])==[9,12] and p.memory[0xc059]==2,(list(p.memory[0xc020:0xc024]),p.memory[0xc059],p.memory[0xce61],p.memory[0xce66])
    shot('campaign-sell-potion');press('up',8);press('a',8)
    assert list(p.memory[0xc020:0xc022])==[4,12] and p.memory[0xc059]==3
    press('b',8);p.memory[0xc002]=3;press('select',8);tick(40);press('a',8);assert p.memory[0xc002]==5 and p.memory[0xc059]==2
    shot('campaign-inventory');press('b',8);p.memory[0xc020]=7;p.memory[0xc021]=12;p.memory[0xc059]=3
    assert p.memory[0xff40]==0x93
    return 'real menu inputs: sale +2G, purchase -5G, potion +2 HP, restored dungeon view'
   check('Campaign merchant resale, purchase and inventory potion',economy)
   def progression():
    for n in (1,2,3,4):
     if n>1:
      visit(n);enter();assert p.memory[0xc350]==n and p.memory[0xc327]==n
      assert list(p.memory[0xc020:0xc024])==[7,12,2,1] and p.memory[0xc059]==3
      # Repeat real return/re-entry in each newly unlocked dungeon, especially Moss.
      for first,second,gap,hold,overlap in [('b','select',18,4,False),('select','b',18,4,False),('b','select',0,60,True)]:
       staggered_exit(first,second,gap,hold,overlap);enter()
       assert list(p.memory[0xc020:0xc024])==[7,12,2,1] and p.memory[0xc059]==3
     expected=(bytes.fromhex('4a29ad3518638410'),b''.join(word(v) for v in (6406,7529,19255,3203)),b''.join(word(v) for v in (10471,14698,28438,5219)),b''.join(word(v) for v in (5321,7469,16059,3173)))[n-1]
     palette=[]
     for i in range(8):p.memory[0xff68]=i;palette.append(p.memory[0xff69])
     assert bytes(palette)==expected,(n,bytes(palette).hex(),expected.hex())
     shot('dungeon-'+str(n));p.memory[0xc002]=5;p.memory[0xc004]=250;victory()
    assert p.memory[VIS]==15 and p.memory[CLEAR]==4;return 'four arena events; regular completion and one-HP boss position fixtures; actual sword attack and transitions'
   check('Four sequential dungeon completions, final victory scene and fanfare, forgiving exits, inventory carryover',progression)
   def cleared():
    visit(1)
    enter();assert p.memory[0xc024]==p.memory[0xc19f]
    p.memory[0xc000]=80;p.memory[0xc001]=144;p.memory[0xc004]=250;press('down',12);tick(30);assert p.memory[0xc05f]==0 and p.memory[0xc055]!=8
    return 'cleared Stone entry and no new boss'
   check('Cleared dungeon remains revisitable without boss respawn',cleared)
   def death():
    # Controlled KO in completed dungeon, then actual START restart.
    p.memory[0xc002]=0;tick(50);assert p.memory[0xc054] and not p.memory[0xc057];shot('game-over')
    press('start',8);tick(100)
    assert p.memory[CAMP]==0xa7 and p.memory[STAGE]==0 and p.memory[CLEAR]==4 and p.memory[0xc002]>0 and not p.memory[0xc054]
    return 'session checkpoint restart (not battery Continue); controlled HP=0'
   check('Campaign game-over restores the in-session checkpoint',death)
  finally:p.stop(save=True)
  check('Preview does not write battery SRAM',lambda: ('unchanged' if ram.read_bytes()==bytes([255])*8192 else (_ for _ in ()).throw(AssertionError('SRAM modified'))))
  def legacy():
   nonlocal p
   p,r=boot(BASE);press('a',8);tick(180);assert p.memory[0xcf40]==1;p.stop(save=True);raw=r.read_bytes();assert b'PDSV' in raw
   p,r=boot(ROM,raw);assert p.memory[0xcf66]==1
   press('down',8);press('a',8);tick(180);assert p.memory[CAMP]!=0xa7 and p.memory[0xcf44]==1 and p.memory[0xcf40]==1;shot('legacy-continue');p.stop(save=False)
   # Confirmed New Game launches the preview without writing the occupied slot.
   p,r=boot(ROM,raw);press('a',8);assert p.memory[0xcf64]==2
   press('a',8);assert p.memory[0xcf64]==1
   press('a',8);press('right',8);press('start',8);tick(120)
   assert p.memory[CAMP]==0xa7 and p.memory[STAGE]==1
   visit(1);enter();p.stop(save=True);assert r.read_bytes()==raw
   return 'actual A.1 battery loads via Continue; overwrite confirmation and even confirmed preview leave occupied slot byte-identical'
  check('Existing v4 Continue still works',legacy)
  def diagnostics():
   nonlocal p
   for d,bid,hp in [('left',1,8),('up',2,12),('right',3,16)]:
    p,r=boot(ROM,keys=('start',d));assert p.memory[CAMP]!=0xa7 and p.memory[0xc05f]==bid and p.memory[0xc012]==hp;p.stop(save=False)
   return 'all three cold quick bosses'
  check('Legacy quick boss controls retained',diagnostics)
  def treasures():
   nonlocal p
   p,r=boot(ROM)
   report=[]
   D=0xc320;dirs=('left','right','up','down');edges=((16,88),(152,88),(80,24),(80,144))
   def wait_for(cond,limit=200):
    for _ in range(limit):
     tick()
     if cond():return
    raise AssertionError(('timeout',p.memory[0xc055],p.memory[0xff40],p.register_file.PC))
   def place(x,y):
    p.memory[0xc000]=x;p.memory[0xc001]=y;p.memory[0xc004]=250;tick(2)
   def door(d,dest):
    place(*edges[d]);p.button_press(dirs[d]);wait_for(lambda:p.memory[0xc055]==dest,100);p.button_release(dirs[d]);tick(20);assert p.memory[0xff40]==0x93
   def room_go(dest):
    start=p.memory[0xc055];q=collections.deque([(start,[])]);seen={start}
    graph=[list(p.memory[0xc1a0+i*4:0xc1a4+i*4]) for i in range(p.memory[0xc19f]//3)]
    while q:
     n,path=q.popleft()
     if n==dest:
      for d,v in path:door(d,v)
      return
     for d,v in enumerate(graph[n]):
      if v!=255 and v not in seen:seen.add(v);q.append((v,path+[(d,v)]))
    raise AssertionError('disconnected graph')
   def bgpal():
    m=p.memory;old=m[0xff68];out=[]
    for i in range(8):m[0xff68]=i;out.append(m[0xff69])
    m[0xff68]=old;return bytes(out)
   def celebration(expected,label):
    m=p.memory;before=m[COUNT];location=(m[0xc000],m[0xc001],m[0xc055]);palette=bgpal()
    oldhp=m[0xc002];phase_frames={};aud=[];active_frames=0;frozen=None
    p.button_press('b')
    for _ in range(260):
     tick();aud.append(p.sound.ndarray.copy())
     if m[TREASURE] and m[0xff40]==0x89:
      active_frames+=1;key=(m[ITEM],m[PHASE])
      current=(m[0xc000],m[0xc001],m[0xc055],m[0xc002])
      if frozen is None:frozen=current
      assert current==frozen,(label,current,frozen,location,oldhp)
      # Capture a settled frame after the initial render or tile patch.
      if key not in phase_frames or phase_frames[key][0]<3:
       previous=phase_frames.get(key,(0,''))[0]
       phase_frames[key]=(previous+1,hashlib.sha256(p.screen.image.tobytes()).hexdigest())
       if previous==2:shot(f'{label}-item-{key[0]}-phase-{key[1]}')
     if _==8:p.button_release('b')
     if active_frames and not m[TREASURE] and ((m[COUNT]-before)&255)==len(expected) and m[0xff40]==0x93:break
    else:raise AssertionError((label,active_frames,m[TREASURE],m[COUNT],before,phase_frames))
    assert set(phase_frames)=={(i,j) for i in expected for j in range(4)},phase_frames
    assert all(len({phase_frames[i,j][1] for j in range(4)})==4 for i in expected),phase_frames
    assert active_frames>=65*len(expected) and active_frames<=80*len(expected)
    assert bgpal()==palette and m[MUSIC]==2,(bgpal(),palette,m[MUSIC])
    ar=np.concatenate(aud).astype(np.int16)*256
    assert np.max(np.abs(ar.astype(np.int32)))>1000 and np.count_nonzero(ar)>len(ar)//4
    with wave.open(str(out/(label+'-jingle.wav')),'wb') as f:
     f.setnchannels(2);f.setsampwidth(2);f.setframerate(p.sound.sample_rate);f.writeframes(ar.astype('<i2').tobytes())
    tick(15);shot(label+'-room-restored');count=m[COUNT];press('b',8);tick(90);assert m[COUNT]==count and not m[TREASURE]
    return dict(items=expected,frames=active_frames,phase_hashes={str(k):v[1] for k,v in phase_frames.items()},audio_peak=int(np.max(np.abs(ar.astype(np.int32)))))
   try:
    press('a',8);tick(120);assert p.memory[STAGE]==1
    for n,expected,gear in [(1,[0,1],(2,1)),(2,[2],(2,2)),(3,[3],(3,2)),(4,[4],(3,3))]:
     visit(n);enter();m=p.memory;d,t,q,secret=m[D+2:D+6]
     place(72,56);wait_for(lambda:m[D+1]==1);door(d,t);assert m[D+1]==2
     room_go(q);place(56,56);wait_for(lambda:m[D+6]&1);place(16,56);press('a',8);tick(25);assert m[D+6]&3==3
     place(60,76);gold0=list(m[0xc020:0xc022]);res=celebration(expected,'treasure-'+str(n));assert m[D+6]&7==7 and tuple(m[0xc022:0xc024])==gear and list(m[0xc020:0xc022])==gold0
     report.append(res)
     if n==1:
      # Reveal the secret with real sword input and cross the actual passage.
      room_go(secret);place(152,56);press('a',8);tick(25);assert m[D+6]&8
      p.button_press('right');wait_for(lambda:m[0xc055]==9,100);p.button_release('right');tick(20)
      m[0xc020:0xc022]=[0,0];place(60,76);report.append(celebration([5],'secret-gold'));assert m[D+6]&16 and list(m[0xc020:0xc022])==[5,1]
      place(80,144);p.button_press('down');wait_for(lambda:m[0xc055]==secret,100);p.button_release('down');tick(20)
     room_go(0);exit_root();enter();assert m[D+6]&7==7 and tuple(m[0xc022:0xc024])==gear
     m[0xc002]=5;victory()
    assert p.memory[CLEAR]==4 and p.memory[STAGE]==1
   finally:p.stop(save=True)
   assert r.read_bytes()==bytes([255])*8192
   return report
  check('Actual key/plate/switch and chest inputs: every campaign reward, secret gold, four animated phases, jingle, restoration, no repeat, re-entry and final victory',treasures)
 report=dict(build=ROM.name,checks=checks,limitations=['Preview only: no battery-backed campaign, no v5 journal, no full inherited regression or independent physical hardware validation.','Arena progression and persistence use controlled WRAM fixtures; not a complete natural combat playthrough.'])
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');(out/'report.md').write_text('# Phase 9.0-B.3 Treasure Celebration\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n\n'+'\n'.join(report['limitations'])+'\n');return int(any(x['status']=='FAIL' for x in checks))
if __name__=='__main__':raise SystemExit(main())
