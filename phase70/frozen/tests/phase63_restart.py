"""Restart regression. Fixtures trigger real gate/terminal code, not earned kills."""
from pathlib import Path
import argparse,json,traceback
from compare_roms import static,tick
from phase63_visual import snapshot,active
ROOT=Path(__file__).resolve().parents[1]
BUILDS={'baseline':('4e.1','36fddffe873a47ac1d4eeacac506fec6ed4d9f707026a173e3979b28dc334e86'),'revised':('4f','af2e7c3c1eb5aa71dafcc5ccca050f73f78b7b9216c5cd69605d463f2c0ec193'), 'candidate':('4f.1','c07abdf152004ea4b144541337fab688f261aea4065d82d1ca873ea66e657b45')}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--static-only',action='store_true');ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True);checks=[]
 def mark(n,ok,detail,baseline=False):checks.append(dict(name=n,status='PASS' if ok else 'FAIL',detail=detail))
 for label,(suffix,sha) in BUILDS.items():
  path=ROOT/'roms'/f'PocketDungeon-Test012.{suffix}.gbc'
  for n,ok in static(path,sha).items():mark(label+' '+n,ok,ok)
  if a.static_only:continue
  from pyboy import PyBoy
  folder=a.output/label;folder.mkdir(exist_ok=True)
  def start(direction=None):
   p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
   if direction:p.button_press('start');p.button_press(direction)
   tick(p,180)
   if direction:p.button_release('start');p.button_release(direction)
   tick(p,60);return p
  def wait(p,predicate,n=240):
   for i in range(n):
    tick(p)
    if predicate():return True
   return False
  def state(p):
   m=p.memory;return dict(hp=m[0xc002],boss=m[0xc05f],room=m[0xc055],terminal=m[0xc054],victory=m[0xc057],manual=m[0xc1e0],quick=m[0xc1e1],kills=m[0xc024],total=m[0xc19f],gold=m[0xc020],inventory=m[0xc021],weapon=m[0xc022],armor=m[0xc023],enemies=[m[x] for x in (0xc012,0xc015,0xc018)],lcd=m[0xff40])
  def fresh(p):
   s=state(p);return s['hp']==5 and s['boss']==s['room']==s['terminal']==s['victory']==s['manual']==s['quick']==s['kills']==s['gold']==s['inventory']==s['armor']==0 and s['weapon']==1 and s['total'] in (12,15,18,21,24) and s['enemies']==[2,2,2] and s['lcd']&0x82==0x82
  def enter_normal(p):
   assert p.memory[0xc055]==0 and p.memory[0xc05f]==0
   # Simulate completed kill count, then use actual arena entrance and gate.
   p.memory[0xc024]=p.memory[0xc19f];p.memory[0xc000]=80;p.memory[0xc001]=144;p.memory[0xc004]=32
   p.button_press('down');ok=wait(p,lambda:p.memory[0xc055]==8 and p.memory[0xc05f] in (1,2,3));p.button_release('down');assert ok,'normal arena gate did not activate'
  def terminal(p,victory,held=False):
   if held:p.button_press('start')
   p.memory[0xc012 if victory else 0xc002]=0
   assert wait(p,lambda:bool(p.memory[0xc054]) and bool(p.memory[0xc057])==victory),'terminal not reached'
   tick(p,16)
  def restart(p,name,held=False):
   if held:
    tick(p,30);assert p.memory[0xc054], 'held START auto-restarted';p.button_release('start');tick(p,4)
   p.button_press('start');ok=False;first=None
   for _ in range(90):
    tick(p)
    if fresh(p) and first is None:first=state(p);ok=True
    if first is not None:p.memory[0xc004]=32
   p.button_release('start')
   if not ok:ok=wait(p,lambda:fresh(p));first=state(p)
   # Verify subsequent frames, not a transient reset before quick mode activates.
   stable=True
   for _ in range(60):
    p.memory[0xc004]=32;tick(p);s=state(p);stable &= s['boss']==s['quick']==s['manual']==s['terminal']==s['victory']==0 and s['room']==0 and s['hp']>0
   p.screen.image.save(folder/(name+'.png'));return ok and stable,{'reset':first,'after_60':state(p),'stable':stable}
  scenarios=[('slime','left',True,False),('knight','up',True,False),('dragon','right',True,False),('normal_gate',None,True,False),('game_over',None,False,False),('held_at_victory','left',True,True)]
  for name,d,v,h in scenarios:
   p=start(d)
   try:
    if d:assert p.memory[0xc05f]=={'left':1,'up':2,'right':3}[d],'quick boot boss mismatch'
    elif v:enter_normal(p)
    terminal(p,v,h);ok,detail=restart(p,name,h);mark(label+' '+name,ok,detail,label=='baseline')
   except Exception:mark(label+' '+name,False,traceback.format_exc(),label=='baseline')
   finally:p.stop(save=False)
  p=start()
  try:
   for i in range(5):
    enter_normal(p);terminal(p,True);ok,detail=restart(p,f'cycle-{i+1}');mark(label+f' victory cycle {i+1}',ok,detail,label=='baseline')
    if not ok:break
  except Exception:mark(label+' repeated victory',False,traceback.format_exc(),label=='baseline')
  finally:p.stop(save=False)
 if a.static_only:checks.append(dict(name='Full emulator execution',status='SKIP',detail='static only'))
 report={'checks':checks,'limitations':['Normal gate uses injected kill count and position; boss HP zero is injected. No unassisted dungeon completion claimed.','Both accepted baseline and candidate must pass.','Static-only does not execute emulator.'],'mode':'static' if a.static_only else 'runtime'}
 (a.output/'report.json').write_text(json.dumps(report,indent=2));(a.output/'report.md').write_text('# Phase 6.3 restart regression\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n');print({s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')});return int(any(c['status']=='FAIL' for c in checks))
if __name__=='__main__':raise SystemExit(main())
