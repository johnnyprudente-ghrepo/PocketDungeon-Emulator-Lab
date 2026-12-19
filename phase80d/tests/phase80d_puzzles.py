#!/usr/bin/env python3
"""Live puzzle / v4 journal tests. Fixtures are named; no ROM, VRAM or OAM writes."""
import argparse,collections,hashlib,json,sys,tempfile,traceback,zlib
from pathlib import Path
from contextlib import contextmanager
from importlib.metadata import version
import numpy as np
P=Path(__file__).resolve().parents[1]; ROOT=P.parent
for d in ('phase80c/tests','phase70c/tests','phase80a/tests','phase80b/tests','phase70/frozen/tests','phase80d/tools'):
 sys.path.insert(0,str(ROOT/d))
from phase80c_diversity import graph,door,go,scan
from phase70c_persistence import tick,wait,press,state,expect,start,continue_run,BLANK,pack
from phase80a_pause import open_pause,choose,resume,sequence
from build_test014d import build,sha,BASE_SHA,gen_art,GATE_CELLS
from pyboy import PyBoy
D=0xc320;STAGE=0xc400;ROM=P/'roms/PocketDungeon-Test014-D.gbc';BASE=P/'roms/PocketDungeon-Test014-C.gbc'
DIR=('left','right','up','down')
EDGE=((16,88),(152,88),(80,24),(80,144))
def meta(p):return bytes(p.memory[D:D+32])
def pos(p,x,y):
 # Controlled placement. Only actor coordinates and temporary protection.
 p.memory[0xc000]=x;p.memory[0xc001]=y;p.memory[0xc004]=250;tick(p,2)
def gold(p,v=None):
 if v is not None:p.memory[0xc020]=v%10;p.memory[0xc021]=v//10
 return state(p)['gold']
def flag(p):return p.memory[D+6]
def parse(raw,i):
 off=i*4096;h=raw[off:off+12]
 assert h[:4]==b'PDSV' and h[4] in (1,2,3,4) and h[7] in (1,2)
 n=int.from_bytes(h[5:7],'little');assert n=={1:268,2:268,3:276,4:308}[h[4]]
 r=raw[off:off+17+n];assert r[-1]==165 and zlib.crc32(r[:-5])==int.from_bytes(r[-5:-1],'little')
 return (int.from_bytes(h[8:12],'little'),h[7],h[4],r[12:-5])
def records(raw):
 out=[]
 for i in range(2):
  try:out.append((i,parse(raw,i)))
  except AssertionError:pass
 return sorted(out,key=lambda x:x[1][0])
def cp(p,quit=False):
 wait(p,lambda:p.memory[0xc007]==0)
 before=sequence(p);open_pause(p);choose(p,2 if quit else 1)
 p.button_press('a');wait(p,lambda:sequence(p)==before+1,180)
 b=bytes(p.memory[STAGE:STAGE+325]);r=parse(pack(b),0)
 tick(p,60);assert sequence(p)==before+1
 p.button_release('a');tick(p,16)
 if quit:wait(p,lambda:state(p)['scene']==1,180)
 else:resume(p)
 return r
def room(p):return p.memory[0xc055]
def unlock(p):
 d,t,q,s=meta(p)[2:6];pos(p,72,56);wait(p,lambda:meta(p)[1]==1)
 door(p,d,t);assert meta(p)[1]==2
 return d,t,q,s
def solve(p):
 d,t,q,s=unlock(p);go(p,q);pos(p,56,56);wait(p,lambda:flag(p)&1)
 pos(p,16,56);press(p,'a',after=25);assert flag(p)&3==3
 return d,t,q,s
def reveal(p,s):
 go(p,s);pos(p,152,56);press(p,'a',after=25);assert flag(p)&8
def enter(p):
 n=sequence(p);press(p,'right',hold=20,after=20);assert room(p)==9 and sequence(p)==n+1
def exit_secret(p):
 pos(p,80,144);press(p,'down',hold=10,after=20);assert room(p)==meta(p)[5]
def bg(p,bank,start,end):return bytes(p.memory[bank,start:end])
def scroll(p):
 press(p,'select',after=20);assert p.memory[0xce66]==1 and p.memory[0xff40]==0x89
def close_scroll(p):
 press(p,'b',after=20);assert p.memory[0xce66]==0 and p.memory[0xff40]==0x93
def natural_axis(p,key,axis,target):
 p.button_press(key)
 try:
  wait(p,lambda:abs(state(p)['position'][axis]-target)<=1,100)
 finally:p.button_release(key)
 tick(p,1)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 rom=ROM.read_bytes();baseline=BASE.read_bytes();checks=[];facts={}
 def test(name,fn):
  try:checks.append(dict(name=name,status='PASS',detail=fn()))
  except Exception:checks.append(dict(name=name,status='FAIL',detail=traceback.format_exc()))
  print(checks[-1]['status'],name,checks[-1]['detail'] if checks[-1]['status']=='FAIL' else '',flush=True)
 def shot(p,n):p.screen.image.save(out/(n+'.png'))
 with tempfile.TemporaryDirectory(prefix='pd014d-') as td:
  count=0
  @contextmanager
  def boot(raw=BLANK,ref=False,delay=240,keys=()):
   nonlocal count
   count+=1;rp=Path(td)/f'{count}.gbc';rp.write_bytes(baseline if ref else rom);ram=Path(str(rp)+'.ram');ram.write_bytes(raw)
   p=PyBoy(str(rp),window='null',sound_emulated=False);p.set_emulation_speed(0)
   try:
    for k in keys:p.button_press(k)
    tick(p,delay)
    for k in keys:p.button_release(k)
    if keys:tick(p,40)
    yield p,ram
   finally:p.stop(save=True)
  def integrity():
   b,m=build(baseline);assert b==rom and m==json.loads(ROM.with_suffix('.manifest.json').read_text())
   assert sha(baseline)==BASE_SHA and rom[0x147:0x14a]==bytes([0x1b,2,2])
   assert rom[0x14d]==(-sum(rom[0x134:0x14d])-25)&255
   assert int.from_bytes(rom[0x14e:0x150],'big')==(sum(rom)-sum(rom[0x14e:0x150]))&65535
   assert all(x==y or any(lo<=i<hi for lo,hi in m['regions'].values()) for i,(x,y) in enumerate(zip(baseline,rom)))
   for lo,hi in [(0x8500,0xa500),(0xc000,0x10000),(0x18000,0x20000),(0x7400,0x7680)]:
    assert rom[lo:hi]==baseline[lo:hi]
   art,ids,tiles=gen_art();assert len(tiles)==23*16
   return dict(rom=sha(rom),base=sha(baseline),unchanged_title_pause_encounters_graphs=True,puzzle_tiles=23)
  test('Exact ROM rebuild, checksum, declared changes and frozen graph/title/pause bytes',integrity)
  def model():
   # Exhaustive abstract proof over exact graph templates and all 256 seed values.
   # Coordinate checks use all four exact original collision rectangles.
   ncases=0
   for n in range(4,9):
    for layout in range(4):
     i=0x7400+(n-4)*128+layout*32;g=[list(rom[i+j*4:i+j*4+4]) for j in range(n)]
     for sd in range(256):
      d=sd&3
      while g[0][d]==255:d=(d+1)&3
      t=g[0][d];assert g[t][d^1]==0
      q=(sd&15)%(n-1)+1;s=q+1 if q+1<n-1 else 1
      assert 0<q<n and 0<s<n and q!=s
      reached={0};todo=[0]
      while todo:
       v=todo.pop()
       for w in g[v]:
        if w!=255 and w not in reached:reached.add(w);todo.append(w)
      assert len(reached)==n;ncases+=1
   for i in range(4):
    x1,x2,y1,y2=rom[0x6500+8*i:0x6504+8*i]
    def allowed(x,y,chest):
     return not (x1<x<=x2 and y1<y<=y2) and not (chest and 64<x<=88 and 64<y<=88)
    for chest in (False,True):
     cells={(x,y) for x in range(16,153,2) for y in range(24,145,2) if allowed(x,y,chest)}
     seen={(16,24)};todo=[(16,24)]
     while todo:
      x,y=todo.pop()
      for dx,dy in ((2,0),(-2,0),(0,2),(0,-2)):
       v=(x+dx,y+dy)
       if v in cells and v not in seen:seen.add(v);todo.append(v)
     assert seen==cells
     for a in ((72,56),(56,56),(16,56),(60,76),(152,56),*EDGE):assert a in seen
   return dict(exact_graph_templates=20,seed_combinations=ncases,exact_collision_rectangles=4,coordinate_components=8,scope='model, not emulator input')
  test('5,120 abstract puzzle layouts, reciprocal gate and coordinate connectivity',model)
  def natural():
   with boot() as (p,r):
    shot(p,'title');start(p);assert meta(p)[0]==1 and meta(p)[1]==0;tick(p,4);shot(p,'locked-root')
    d,t,q,s=meta(p)[2:6];assert graph(p)[0][d]==t
    natural_axis(p,'up',1,56);natural_axis(p,'left',0,72);wait(p,lambda:meta(p)[1]==1)
    shot(p,'key-collected');scroll(p);shot(p,'inventory-key')
    # Key row contains a visible glyph, and item UI restores correct scene.
    assert bg(p,0,0x9c00+15*32+6,0x9c00+15*32+7)!=bg(p,0,0x9c00+15*32+5,0x9c00+15*32+6)
    close_scroll(p)
    goal=EDGE[d]
    # use an unobstructed central corridor to approach its actual doorway
    if d in (0,1):
     natural_axis(p,'down',1,88)
     # obstacle sits in one side of y88: route below/above before final approach.
     rect=list(p.memory[0xc188:0xc18c])
     if min(72,goal[0])<rect[1] and max(72,goal[0])>rect[0] and rect[2]<88<=rect[3]:
      natural_axis(p,'up',1,72);natural_axis(p,DIR[d],0,goal[0]);natural_axis(p,'down',1,88)
     else:natural_axis(p,DIR[d],0,goal[0])
    else:
     natural_axis(p,'right',0,80);natural_axis(p,DIR[d],1,goal[1])
    if room(p)==0:press(p,DIR[d],after=30)
    assert room(p)==t and meta(p)[1]==2;shot(p,'gate-unlocked')
    return dict(real_dpad_key=True,real_dpad_gate=True,room=t,damage=5-state(p)['hp'])
  test('Natural D-pad path collects key, visible inventory counter and opens gate',natural)
  def gate_checks():
   with boot() as (p,r):
    start(p);d,t,q,s=meta(p)[2:6];pos(p,*EDGE[d]);press(p,DIR[d],hold=20,after=12);expect(p,room=0);assert meta(p)[1]==0
    shot(p,'blocked-gate');pos(p,72,56);tick(p,4);assert meta(p)[1]==1
    door(p,d,t);assert meta(p)[1]==2;door(p,d^1,0);assert meta(p)[1]==2
    for i in range(len(graph(p))):go(p,i)
    go(p,0);assert meta(p)[1]==2
    return dict(all_rooms=len(graph(p)),both_directions=True,key_single_use=True,fixture='boundary positions only')
  test('Locked doorway refuses entry, single-use key unlocks both directions, every room accessible',gate_checks)
  def rewards():
   with boot() as (p,r):
    start(p);d,t,q,s=unlock(p);go(p,q);shot(p,'puzzle-before')
    pos(p,60,76);press(p,'b');assert gold(p)==0 and flag(p)==0
    pos(p,64,76);press(p,'right',hold=14,after=2);assert state(p)['position'][0]<=64
    pos(p,56,56);tick(p,5);assert flag(p)&1
    pos(p,60,76);press(p,'b');assert gold(p)==0 and flag(p)&4==0
    pos(p,16,56);press(p,'a',after=25);assert flag(p)&3==3;shot(p,'puzzle-latched')
    pos(p,60,76);gold(p,990);press(p,'b');assert gold(p)==990 and flag(p)&4==0
    gold(p,989);press(p,'b',hold=40);assert gold(p)==999 and flag(p)&4;shot(p,'chest-open')
    press(p,'b',hold=40);assert gold(p)==999
    gold(p,100);press(p,'b');assert gold(p)==100
    go(p,0);go(p,q);assert flag(p)&7==7;pos(p,60,76);press(p,'b');assert gold(p)==100
    scroll(p);close_scroll(p);assert flag(p)&7==7
    return dict(chest_collision=True,both_latches=True,cap_rejection=True,no_repeat_reward=True,persistence=True,fixture='positions and gold')
  test('Pressure plate and sword switch latch, chest collision, 999G safety and no duplicate collection',rewards)
  def secret():
   with boot() as (p,r):
    start(p);d,t,q,s=solve(p);pos(p,60,76);press(p,'b');assert gold(p)==10
    go(p,s);pos(p,152,56);press(p,'right',hold=14,after=12);assert room(p)==s and flag(p)&8==0
    shot(p,'crack-closed');reveal(p,s);shot(p,'crack-open');enter(p)
    assert state(p)['boss']==0 and all(p.memory[i]==0 for i in (0xc012,0xc015,0xc018)) and state(p)['total']==len(graph(p))*3
    shot(p,'secret-room');n=sequence(p);open_pause(p);choose(p,1);press(p,'a');assert sequence(p)==n and p.memory[0xcf5f]==3;shot(p,'secret-save-blocked');resume(p)
    pos(p,60,76);gold(p,985);press(p,'b');assert flag(p)&16==0 and gold(p)==985
    gold(p,984);press(p,'b',hold=25);assert flag(p)&16 and gold(p)==999;shot(p,'secret-chest-open')
    gold(p,25);press(p,'b');assert gold(p)==25;exit_secret(p)
    assert flag(p)==31 and room(p)==s
    record=cp(p,quit=True);assert record[:3]==(n+1,1,4) and record[3][-32:]==meta(p)
    shot(p,'saved-title')
   raw=r.read_bytes();facts['raw']=raw;facts['latest']=records(raw)[-1][1];facts['prior']=records(raw)[-2][1]
   assert facts['latest']==record and facts['prior'][3][-32+6]==15
   with boot(raw) as (p,r):
    expect(p,avail=1,seq=record[0]);_,prefix=continue_run(p);assert prefix==record[3][:268] and meta(p)==record[3][-32:] and flag(p)==31
    expect(p,room=s,gold=25);shot(p,'cold-continue')
    pos(p,152,56);enter(p);pos(p,60,76);press(p,'b');assert gold(p)==25 and flag(p)==31;exit_secret(p)
   return dict(secret_optional=True,actual_preentry_checkpoint=True,save_blocked=True,reward_capacity=True,restored_all_flags=True,repeat_reward_blocked=True,fixture='positions, gold')
  test('Secret reveal, separate bonus chamber, safe checkpoint, blocked saves, exit, cold Continue and one reward',secret)
  def corrupt():
   raw=facts['raw'];slot,latest=records(raw)[-1];prior=facts['prior'];off=slot*4096
   for kind in ('marker','crc','unknown','target','reserved','bad_flags','invalid_room'):
    bad=bytearray(raw)
    if kind=='marker':bad[off+324]=0
    elif kind=='crc':bad[off+320]^=1
    else:
     if kind=='unknown':bad[off+4]=5
     elif kind=='target':bad[off+12+276+3]=255
     elif kind=='reserved':bad[off+12+276+7]=1
     elif kind=='bad_flags':bad[off+12+276+6]=16
     else:bad[off+12+8]=9
     bad[off+320:off+324]=zlib.crc32(bad[off:off+320]).to_bytes(4,'little')
    with boot(bytes(bad)) as (p,r):
     expect(p,avail=1,seq=prior[0]);continue_run(p);assert meta(p)==prior[3][-32:]
    assert r.read_bytes()==bytes(bad)
   return dict(cases=7,redundant_fallback=True,no_write_on_continue=True)
  test('Torn marker, CRC, unknown version and invalid puzzle metadata recover previous record',corrupt)
  def legacy():
   with boot(ref=True) as (p,r):
    start(p);gold(p,123);record=cp(p,quit=True);assert record[2]==3
   raw=r.read_bytes()
   for version in (1,2,3):
    v=record[3][:268] if version!=3 else record[3]
    if version==1:v=v[:3]+bytes([7,8])+v[5:]
    # v3 uses actual predecessor checkpoint; v1/v2 fixtures are bounded canonical payloads.
    body=b'PDSV'+bytes([version])+len(v).to_bytes(2,'little')+b'\1'+record[0].to_bytes(4,'little')+v
    source=raw if version==3 else pack(body+zlib.crc32(body).to_bytes(4,'little')+b'\xa5')
    with boot(source) as (p,r):
     expect(p,avail=1,seq=record[0]);_,prefix=continue_run(p);assert prefix==v[:268] and meta(p)[0]==0
     saved=cp(p,quit=True);assert saved[2]==version and saved[3][3:20]==v[3:20];assert len(saved[3])==len(v)
   return dict(actual_v3=True,fixture_v1_v2=True,legacy_runs_no_new_locks=True)
  test('Version 1/2 canonical fixtures and real version 3 save remain playable and writable',legacy)
  def diagnostic():
   for keys,hp in [(('start','left'),8),(('start','up'),12),(('start','right'),16)]:
    with boot(facts['raw'],keys=keys) as (p,r):
     assert state(p)['boss'] and meta(p)[0]==0 and state(p)['mode']==0
     assert p.memory[0xc012]<=hp and p.memory[0xc012]>0
     tick(p,20);shot(p,'diagnostic-'+keys[1])
    assert r.read_bytes()==facts['raw']
   return dict(all_three_bosses=True,save_isolation=True)
  test('All three cold quick boss encounters leave production v4 SRAM untouched',diagnostic)
  def retire():
   with boot() as (p,r):
    start(p);unlock(p);go(p,0);p.memory[0xc024]=p.memory[0xc19f];pos(p,80,144)
    p.button_press('down');wait(p,lambda:room(p)==8 and state(p)['boss']!=0,180);p.button_release('down');tick(p,12)
    assert sequence(p)==2;shot(p,'normal-boss')
    p.memory[0xc002]=0;wait(p,lambda:state(p)['terminal']!=0,180);tick(p,20);assert sequence(p)==3;shot(p,'terminal')
   raw=r.read_bytes();latest=records(raw)[-1][1];assert latest[:3]==(3,2,4) and not any(latest[3])
   with boot(raw) as (p,r):expect(p,avail=0,seq=3,scene=1)
   return dict(actual_boss_entry=True,actual_terminal_retirement=True,controlled_completion_and_hp=True)
  test('Normal boss unlock/entry and game over retire the v4 save safely',retire)
  def cycles():
   with boot() as (p,r):
    start(p);sizes=set();dirs=set()
    for i in range(10):
     sizes.add(state(p)['total']//3);dirs.add(meta(p)[2]);assert meta(p)[0]==1 and flag(p)==0
     p.memory[0xc024]=p.memory[0xc19f];p.memory[0xc000]=80;p.memory[0xc001]=144;p.memory[0xc004]=32
     p.button_press('down');wait(p,lambda:room(p)==8 and state(p)['boss']!=0,240);p.button_release('down')
     p.memory[0xc012]=0;wait(p,lambda:state(p)['terminal'] and state(p)['victory'],240);tick(p,16)
     p.button_press('start')
     for _ in range(90):
      tick(p)
      if room(p)==0 and not state(p)['terminal']:p.memory[0xc004]=32
     p.button_release('start')
     for _ in range(60):p.memory[0xc004]=32;tick(p)
     expect(p,room=0,boss=0,hp=5,gold=0,weapon=1,armor=0,potions=0,kills=0,terminal=0,victory=0)
     assert meta(p)[0]==1 and meta(p)[1]==0 and flag(p)==0
    shot(p,'ten-victory-restarts')
    return dict(cycles=10,sizes=sorted(sizes),gate_directions=sorted(dirs),controlled_completion_and_boss_hp=True)
  test('Ten consecutive normal victory cycles reset puzzle state and prioritize the boss gate',cycles)
  def sizes():
   seen=set();seeds=set()
   for i in range(64):
    with boot(delay=180+i*13) as (p,r):
     start(p);n=state(p)['total']//3;sd=p.memory[0xc180];d,t,q,s=meta(p)[2:6]
     assert 4<=n<=8 and 0<t<n and 0<q<n and 0<s<n and q!=s and graph(p)[0][d]==t
     seeds.add(sd);seen.add(n)
     if len(seen)==5 and len(seeds)>=10:break
   assert seen==set(range(4,9)),(seen,seeds)
   return dict(normal_boots=i+1,sizes=sorted(seen),distinct_seeds=len(seeds))
  test('Normal title-mode generation creates valid puzzle layouts in all dungeon sizes',sizes)
  def stress():
   results={}
   for ref in (True,False):
    with boot(ref=ref) as (p,r):
     start(p);pos(p,80,56);updates=0;blank=0;peak=0;previous=state(p)['position'];k=None
     for i in range(600):
      if i%12==0:
       if k:p.button_release(k)
       k=('right','left','down','up')[(i//12)%4];p.button_press(k)
       if i%24==0:p.button_press('a')
       else:p.button_release('a')
      p.memory[0xc004]=32;tick(p);v=state(p)['position'];updates+=v!=previous;previous=v
      blank+=len(p.screen.image.getcolors(23040))<=1;peak=max(peak,scan(p))
     p.button_release(k);p.button_release('a');shot(p,'stress-'+('reference' if ref else 'candidate'))
     assert blank==0 and updates>=200
     results['reference' if ref else 'candidate']=dict(frames=600,movement_updates=updates,blank_frames=blank,peak_scanline=peak)
   assert results['candidate']['movement_updates']>=results['reference']['movement_updates']-30,results
   return results
  test('600 active gameplay frames vs stable C; scanline budget, blank frames and movement throughput',stress)
 summary={s:sum(x['status']==s for x in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
 result=dict(rom_sha256=sha(rom),baseline_sha256=sha(baseline),dependencies={k:version(k) for k in ('pyboy','Pillow','numpy')},summary=summary,checks=checks,limitations=['Explicit boundary / position, gold, game-over and completion fixtures; separate real D-pad path.','Model tests are not an exhaustive emulator traversal. Physical cartridge power-loss and subjective art acceptance untested.'])
 (out/'report.json').write_text(json.dumps(result,indent=2)+'\n')
 (out/'report.md').write_text('# Phase 8.0-D puzzle regression\n\n'+str(summary)+'\n\n'+'\n'.join(f"- **{x['status']}** {x['name']}" for x in checks)+'\n')
 return int(bool(summary['FAIL']))
if __name__=='__main__':raise SystemExit(main())
