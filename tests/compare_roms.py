import argparse, hashlib, json, time, traceback
from pathlib import Path
from importlib.metadata import version
from reference_validation import LOGO
ROOT=Path(__file__).resolve().parents[1]
ROMS={'reference':('3a','ffcfedbf65e6baa365a1b3ef853bc0239f53bec9794829d502153b0505ba97c9'),'candidate':('4c','03dc37d8844cc2f2f84b224f9be2e463bcc9407295fa889b287c4bcd961bb4da')}
def static(path,expected):
 b=path.read_bytes(); return {'sha256':hashlib.sha256(b).hexdigest()==expected,'size':len(b)==32768,'logo':b[260:308]==LOGO,'cgb':b[323] in (128,192),'header':(-sum(b[308:333])-25)&255==b[333],'global':(sum(b)-sum(b[334:336]))&65535==int.from_bytes(b[334:336],'big')}
def tick(p,n=1):
 if not p.tick(n,render=True): raise RuntimeError('emulator stopped')
def pos(p): return [p.memory[0xc000],p.memory[0xc001]]
def oam(p):
 raw=list(p.memory[0xfe00:0xfea0]); h=16 if p.memory[0xff40]&4 else 8
 entries=[(i//4,raw[i]-16,raw[i+1]-8,raw[i+2],raw[i+3]) for i in range(0,160,4)]
 visible=[s for s in entries if -h<s[1]<144 and -8<s[2]<160]
 counts=[sum(s[1]<=y<s[1]+h for s in entries) for y in range(144)]
 # Offscreen X still consumes scanline selection capacity.
 return {'visible':len(visible),'peak':max(counts),'over':sum(n>10 for n in counts),'height':h,'entries':visible}
def run(path,out):
 from pyboy import PyBoy
 from PIL import Image,ImageChops
 out.mkdir(parents=True,exist_ok=True)
 result={'movement':{},'bosses':{}}
 def start():
  p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0);return p
 def snap(p,name):
  im=p.screen.image.copy().convert('RGB');im.save(out/(name+'.png'));return im
 p=start()
 try:
  tick(p,240);im=snap(p,'boot');result['boot']={'position':pos(p),'colors':len(im.getcolors(23040) or []),'lcd_on':bool(p.memory[0xff40]&128)}
  t=time.perf_counter();tick(p,120);result['host_fps']=120/max(time.perf_counter()-t,1e-9)
  frames=[]; prev=None
  for i in range(60):
   tick(p);im=snap(p,f'idle-{i:02}');s=oam(p);s['changed_pixels']=0 if prev is None else sum(v!=(0,0,0) for v in ImageChops.difference(prev,im).get_flattened_data());prev=im;frames.append(s)
  result['idle_frames']=frames
  result['sprite_summary']={'peak':max(s['peak'] for s in frames),'frames_over_limit':sum(s['over']>0 for s in frames),'visible_min':min(s['visible'] for s in frames),'visible_max':max(s['visible'] for s in frames)}
  # Inspect actual VRAM tile indices through PyBoy bank override. Color 0 is transparent for OBJ; counts do not prove compositing correctness.
  tiles={}
  for s in frames[-1]['entries']:
   _,_,_,tile,flags=s;bank=(flags>>3)&1
   for t in ([tile&254,(tile&254)+1] if frames[-1]['height']==16 else [tile]):
    key=f'{bank}:{t}'
    try:
     data=list(p.memory[bank,0x8000+t*16:0x8010+t*16]); zeros=sum(8-(data[i]|data[i+1]).bit_count() for i in range(0,16,2));tiles[key]={'transparent_pixels':zeros,'opaque_pixels':64-zeros}
    except Exception as e: tiles[key]={'unavailable':str(e)}
  result['tile_color_zero']=tiles
 finally:p.stop(save=False)
 for direction,axis,sign in [('right',0,1),('left',0,-1),('up',1,-1),('down',1,1)]:
  trials=[]
  for trial in range(3):
   p=start()
   try:
    tick(p,240+trial*8);before=pos(p);p.button_press(direction);samples=[];occupancy=[]
    for f in range(1,25):
     tick(p);samples.append(pos(p));occupancy.append(oam(p)['peak'])
     if trial==0:snap(p,f'{direction}-{f:02}')
    p.button_release(direction);d=[sign*(v[axis]-before[axis]) for v in samples];trials.append({'start':before,'samples':samples,'latency':next((i+1 for i,v in enumerate(d) if v>0),None),'peak_px':max(0,*d),'peak_oam':max(occupancy)})
   finally:p.stop(save=False)
  result['movement'][direction]=trials
 for direction,boss,hp in [('left',1,8),('up',2,12),('right',3,16)]:
  p=start()
  try:
   p.button_press('start');p.button_press(direction);tick(p,180);p.button_release('start');p.button_release(direction);tick(p,60);snap(p,'boss-'+direction)
   result['bosses'][direction]={'expected_id':boss,'actual_id':p.memory[0xc05f],'expected_hp':hp,'actual_hp':p.memory[0xc012],'room':p.memory[0xc055],'selection':p.memory[0xc1e0]}
  finally:p.stop(save=False)
 return result

def main():
 a=argparse.ArgumentParser();a.add_argument('--static-only',action='store_true');a.add_argument('--output',type=Path,default=ROOT/'test-results/comparison');args=a.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
 report={'mode':'static' if args.static_only else 'runtime','builds':{},'checks':[]};checks=report['checks']
 def check(name,ok,detail):checks.append({'name':name,'status':'PASS' if ok else 'FAIL','detail':detail})
 for label,(suffix,digest) in ROMS.items():
  path=ROOT/'roms'/f'PocketDungeon-Test012.{suffix}.gbc';r=report['builds'][label]={}
  try:
   r['static']=static(path,digest)
   for k,v in r['static'].items():check(label+' '+k,v,v)
   if not args.static_only and all(r['static'].values()):
    r['runtime']=run(path,out/label);b=r['runtime']['boot'];check(label+' boot',b['colors']>1 and b['lcd_on'] and 16<=b['position'][0]<=152 and 24<=b['position'][1]<=144,b)
    for d,trials in r['runtime']['movement'].items():check(label+' move '+d,any(t['latency'] is not None for t in trials),trials)
    for d,boss in r['runtime']['bosses'].items():check(label+' boss '+d,boss['actual_id']==boss['expected_id'] and boss['actual_hp']==boss['expected_hp'],boss)
  except Exception:check(label+' execution',False,traceback.format_exc())
 if not args.static_only:
  try:
   report['versions']={k:version(k) for k in ('pyboy','Pillow','numpy')};ref=report['builds']['reference']['runtime'];cand=report['builds']['candidate']['runtime'];report['comparison']={}
   for d in ref['movement']:
    r=max(ref['movement'][d],key=lambda t:t['peak_px']);c=max(cand['movement'][d],key=lambda t:t['peak_px']);detail={'reference_px':r['peak_px'],'candidate_px':c['peak_px'],'reference_latency':r['latency'],'candidate_latency':c['latency']};report['comparison'][d]=detail
    check('relative movement '+d,r['peak_px']>0 and c['peak_px']>=0.9*r['peak_px'] and c['latency'] is not None and r['latency'] is not None and c['latency']<=r['latency']+2,detail)
   check('candidate scanline budget',cand['sprite_summary']['frames_over_limit']==0,cand['sprite_summary'])
   from PIL import Image
   for name in ['boot','right-24','left-24','up-24','down-24','boss-left','boss-up','boss-right']:
    im=Image.new('RGB',(320,144));im.paste(Image.open(out/'reference'/(name+'.png')),(0,0));im.paste(Image.open(out/'candidate'/(name+'.png')),(160,0));im.save(out/('compare-'+name+'.png'))
  except Exception:check('comparison execution',False,traceback.format_exc())
 report['summary']={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL')};(out/'report.json').write_text(json.dumps(report,indent=2));lines=['# Phase 5 comparison',f'Mode: {report["mode"]}',str(report['summary']),'| Test | Result |','|---|---|']+[f'| {c["name"]} | {c["status"]} |' for c in checks];lines+=['','Movement comparison uses best of three trials; obstacles/RNG can confound results. Thresholds: 90% displacement and +2 frames latency. OAM and color-zero counts are diagnostics, not proof of flicker or transparency. Host FPS is not gameplay FPS. Screenshots: reference left, candidate right. Boss tests check initialization only. See JSON for details.'];(out/'report.md').write_text('\n'.join(lines)+'\n');print(report['summary']);return int(report['summary']['FAIL']>0)
if __name__=='__main__':raise SystemExit(main())
