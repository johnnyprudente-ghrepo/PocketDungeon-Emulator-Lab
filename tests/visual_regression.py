import argparse,json,traceback,hashlib
from pathlib import Path
from compare_roms import ROMS,ROOT,static,tick,pos,oam

def main():
 a=argparse.ArgumentParser();a.add_argument('--static-only',action='store_true');a.add_argument('--output',type=Path,default=ROOT/'test-results/visual');args=a.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
 report={'mode':'static' if args.static_only else 'runtime','checks':[],'builds':{}}
 def check(name,status,detail):report['checks'].append(dict(name=name,status=status,detail=detail))
 def runtime(path,label):
  from pyboy import PyBoy
  from PIL import Image,ImageChops
  folder=out/label;folder.mkdir(exist_ok=True);result={}
  def start(boss=None):
   p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
   if boss:p.button_press('start');p.button_press(boss)
   tick(p,180)
   if boss:p.button_release('start');p.button_release(boss)
   tick(p,60);return p
  def image(p):return p.screen.image.copy().convert('RGB')
  def state(p):return dict(position=pos(p),lcd=p.memory[0xff40],ly=p.memory[0xff44],room=p.memory[0xc055],boss=p.memory[0xc05f],hp=p.memory[0xc012],oam=oam(p))
  def capture(p,name):im=image(p);im.save(folder/(name+'.png'));return im
  p=start();frames=[];prev=None;prevstate=None
  try:
   capture(p,'boot')
   for i in range(600):
    tick(p);im=image(p);s=state(p);x,y=s['position'];box=(max(0,min(159,x-16)),max(0,min(143,y-16)),max(1,min(160,x+16)),max(1,min(144,y+16)))
    colors=im.getcolors(23040);s.update(frame=i,uniform=len(colors)==1,white=colors==[(23040,(255,255,255))],changed=0,hero_region_changed=0)
    if prev is not None:
     diff=ImageChops.difference(prev,im);s['changed']=sum(v!=(0,0,0) for v in diff.get_flattened_data());s['hero_region_changed']=sum(v!=(0,0,0) for v in diff.crop(box).get_flattened_data())
    if i%60==0 or s['uniform'] or s['changed']==23040:
     im.save(folder/f'stress-{i:03}.png')
     if prev is not None and s['changed']==23040:prev.save(folder/f'preceding-{i:03}.png')
    frames.append(s);prev=im;prevstate=s
   result['stress']=frames;white=[s['frame'] for s in frames if s['white']];check(label+' 600 frames','PASS' if len(frames)==600 else 'FAIL',len(frames));check(label+' blank frames','REVIEW' if white else 'PASS',white);check(label+' scanline budget','FAIL' if any(s['oam']['over'] for s in frames) else 'PASS',max(s['oam']['peak'] for s in frames));check(label+' region flicker','REVIEW',{'region_changes':[s['frame'] for s in frames if s['hero_region_changed'] and not s['uniform']], 'note':'Motion and transitions can change pixels; inspect captures.'})
  finally:p.stop(save=False)
  p=start();walk=[]
  try:
   p.button_press('right')
   for i in range(48):
    tick(p);s=state(p);x,y=s['position'];near=[e for e in s['oam']['entries'] if abs(e[2]-x)<=16 and abs(e[1]-y)<=16];s['near_hero']=near;walk.append(s);capture(p,f'walk-{i:02}')
   p.button_release('right');result['walk']=walk;check(label+' movement sprite visibility','PASS' if all(s['near_hero'] for s in walk) else 'FAIL','OAM proximity proxy, not pixel identity');patterns={tuple((e[3],e[4]) for e in s['near_hero']) for s in walk};check(label+' walking tile variation','REVIEW' if len(patterns)>1 else 'FAIL',len(patterns))
   # Toggle OBJ rendering for a controlled paired capture; save/restore state to keep frame timing identical.
   import io
   saved=io.BytesIO();p.save_state(saved);tick(p);on=capture(p,'obj-on');saved.seek(0);p.load_state(saved);p.memory[0xff40]=p.memory[0xff40]&0xfd;tick(p);off=capture(p,'obj-off');diff=ImageChops.difference(on,off);diff.save(folder/'obj-difference.png');check(label+' OBJ compositing','REVIEW',{'changed_pixels':sum(v!=(0,0,0) for v in diff.get_flattened_data()),'note':'Game may rewrite LCDC; paired images require visual review, not proof of color-zero transparency.'})
  finally:p.stop(save=False)
  result['bosses']={}
  for direction,bid,hp in [('left',1,8),('up',2,12),('right',3,16)]:
   p=start(direction)
   try:
    initial=state(p);capture(p,'boss-'+direction);samples=[]
    for move in ['up','left','down','right']:
     p.button_press(move);tick(p,24);p.button_release(move);samples.append(state(p));capture(p,f'boss-{direction}-{move}')
    result['bosses'][direction]={'initial':initial,'navigation':samples};check(label+' boss '+direction,'PASS' if initial['boss']==bid and initial['hp']==hp else 'FAIL',{'id':initial['boss'],'hp':initial['hp']});check(label+' boss visibility '+direction,'REVIEW','Inspect screenshot and OAM; actor identity not inferred from HP');check(label+' arena navigation '+direction,'PASS' if any(s['position']!=initial['position'] for s in samples) and all(s['room']==initial['room'] for s in samples) else 'FAIL','Movement and room retention only; pillar collision not proven')
   finally:p.stop(save=False)
  result['menus']={}
  for menu,key in [('inventory','select'),('shop','b')]:
   p=start()
   try:
    before=capture(p,menu+'-before');p.button_press(key);tick(p,2);p.button_release(key);tick(p,12);opened=capture(p,menu+'-open');p.button_press('b');tick(p,2);p.button_release('b');tick(p,12);closed=capture(p,menu+'-closed');result['menus'][menu]={'opened_changed':before.tobytes()!=opened.tobytes(),'closed_changed':opened.tobytes()!=closed.tobytes(),'state':state(p)};check(label+' '+menu+' transition','REVIEW',result['menus'][menu])
   finally:p.stop(save=False)
  return result
 for label,(suffix,digest) in ROMS.items():
  path=ROOT/'roms'/f'PocketDungeon-Test012.{suffix}.gbc'
  try:
   checks=static(path,digest);report['builds'][label]={'static':checks};
   for k,v in checks.items():check(label+' '+k,'PASS' if v else 'FAIL',v)
   if not args.static_only and all(checks.values()):report['builds'][label]['runtime']=runtime(path,label)
  except Exception:check(label+' execution','FAIL',traceback.format_exc())
 report['summary']={s:sum(c['status']==s for c in report['checks']) for s in ['PASS','FAIL','REVIEW']};(out/'report.json').write_text(json.dumps(report,indent=2));(out/'report.md').write_text('# Phase 6 visual regression\n\n'+str(report['summary'])+'\n\n| Check | Status |\n|---|---|\n'+'\n'.join(f"| {c['name']} | {c['status']} |" for c in report['checks'])+'\n\nREVIEW is not a pass. See JSON and PNG evidence. Static mode does not execute gameplay.\n');print(report['summary']);return int(report['summary']['FAIL']>0)
if __name__=='__main__':raise SystemExit(main())
