"""Phase 6.3 boss regression. Controlled emulator fixtures, not earned victories."""
from pathlib import Path
import argparse,io,json,traceback,sys
from compare_roms import static,tick
from phase63_visual import snapshot,hero_parts,active,uniform
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build'))
from build_test012_4f import art,PALETTES
SHA='af2e7c3c1eb5aa71dafcc5ccca050f73f78b7b9216c5cd69605d463f2c0ec193'
def boss_parts(state,n,palette):
 entries=[e for e in state['oam']['entries'] if e[4]==(8|palette) and 176<=e[3]<176+4*n*n]
 if len(entries)!=n*n:return None
 entries.sort(key=lambda e:e[3]);t=entries[0][3];y,x=entries[0][1:3]
 if (t-176)%(n*n) or not all((e[1],e[2],e[3])==(y+8*(j//n),x+8*(j%n),t+j) for j,e in enumerate(entries)):return None
 return {'x':x,'y':y,'frame':(t-176)//(n*n),'entries':entries}
def main():
 a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a.add_argument('--static-only',action='store_true');a=a.parse_args();a.output.mkdir(parents=True,exist_ok=True);checks=[];path=ROOT/'roms/PocketDungeon-Test012.4f.gbc'
 def mark(name,status,detail):checks.append(dict(name=name,status=status,detail=detail))
 def check(name,ok,detail):mark(name,'PASS' if ok else 'FAIL',detail)
 for name,ok in static(path,SHA).items():check(name,ok,ok)
 if a.static_only:mark('Full emulator execution','SKIP','static only')
 else:
  from pyboy import PyBoy
  for bid,d,hp,n in [(1,'left',8,3),(2,'up',12,3),(3,'right',16,4)]:
   p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0);palette=PALETTES[bid]
   try:
    p.button_press('start');p.button_press(d);tick(p,180);p.button_release('start');p.button_release(d);tick(p,60)
    check(d+' boss identity',p.memory[0xc05f]==bid and p.memory[0xc012]==hp and p.memory[0xc055]==8,snapshot(p))
    def vram_ok():return bytes(p.memory[1,0x8b00:0x8b00+len(art(bid))])==art(bid)
    check(d+' VRAM graphics',vram_ok(),'active boss four frames')
    # No movement: same center, no attack. Observe actual timer/idle selection.
    idle=set()
    for i in range(96):
     p.memory[0xc004]=32;p.memory[0xc000]=p.memory[0xc010]=80;p.memory[0xc001]=p.memory[0xc011]=80
     tick(p);parts=boss_parts(snapshot(p),n,palette)
     if parts and i>=16:idle.add(parts['frame'])
     if i in (32,64):p.screen.image.save(a.output/f'{d}-idle-{i}.png')
    check(d+' both idle frames',idle=={0,1},sorted(idle))
    phases=set();complete=0;hero=0;peaks=[];updates=0;last=None;attacks=0;blank=0;active_count=0;trace=[]
    # Alternate player target; periodic reset of boss and hero positions creates
    # actual movement/weapon activity in an interior corridor, not offscreen clipping.
    for i in range(600):
     p.memory[0xc004]=32;p.memory[0xc012]=hp
     if i%60==0:
      p.memory[0xc000]=80;p.memory[0xc001]=96 if (i//60)%2==0 else 64;p.memory[0xc010]=80;p.memory[0xc011]=80
     if i%30==0:p.button_press('a')
     if i%30==2:p.button_release('a')
     tick(p);s=snapshot(p);peaks.append(s['oam']['peak']);attacks+=bool(p.memory[0xc007]);f=s['frame_counter'];updates+=0 if last is None else (f-last)&255;last=f
     part=boss_parts(s,n,palette)
     if part:complete+=1;phases.add(part['frame'])
     hero+=bool(hero_parts(s));active_count+=active(s);blank+=uniform(p.screen.image.convert('RGB'));trace.append([p.memory[0xc010],p.memory[0xc011]])
     if i%60==0:p.screen.image.save(a.output/f'{d}-combat-{i:03}.png')
    p.button_release('a')
    check(d+' complete interior composites',complete>=598,{'complete':complete,'frames':600})
    check(d+' both movement phases',{2,3}.issubset(phases),sorted(phases))
    check(d+' hero complete',hero>=598,hero);check(d+' active unblanked frames',active_count==600 and blank==0,{'active':active_count,'blank':blank})
    check(d+' scanline budget',max(peaks)<=10,max(peaks));check(d+' cadence',updates>=539,updates);check(d+' attacks exercised',attacks>0,attacks);check(d+' boss movement',len({tuple(v) for v in trace})>4,trace[:60])
    # Paired OBJ-on/off frames with centered boss and separate hero; compare
    # exact color-zero mask using actual tile data. If an unexpected overlap
    # invalidates the setup, report REVIEW rather than misleading PASS.
    p.memory[0xc000]=80;p.memory[0xc001]=128;p.memory[0xc010]=80;p.memory[0xc011]=56
    for _ in range(3):p.memory[0xc004]=32;tick(p)
    saved=io.BytesIO();p.save_state(saved);p.memory[0xc004]=32;tick(p);part=boss_parts(snapshot(p),n,palette);on=p.screen.image.copy().convert('RGB')
    saved.seek(0);p.load_state(saved);p.memory[0xff40]&=0xfd;p.memory[0xc004]=32;tick(p);off=p.screen.image.copy().convert('RGB')
    on.save(a.output/f'{d}-boss-obj-on.png');off.save(a.output/f'{d}-boss-obj-off.png')
    if part and 0<=part['x']<=160-n*8 and 8<=part['y']<=136-n*8 and not p.memory[0xff40]&2:
     zeros=opaque=zero_changed=opaque_changed=0
     for _,y,x,t,_ in part['entries']:
      raw=p.memory[1,0x8000+16*t:0x8010+16*t]
      for dy in range(8):
       for dx in range(8):
        visible=bool((raw[2*dy]|raw[2*dy+1])&(128>>dx));changed=on.getpixel((x+dx,y+dy))!=off.getpixel((x+dx,y+dy))
        if visible:opaque+=1;opaque_changed+=changed
        else:zeros+=1;zero_changed+=changed
     check(d+' pixel transparency',zeros>0 and zero_changed==0 and opaque_changed>=int(opaque*.85),dict(zeros=zeros,zero_changed=zero_changed,opaque=opaque,opaque_changed=opaque_changed))
    else:mark(d+' pixel transparency','REVIEW','paired frame unavailable or clipped')
    saved.seek(0);p.load_state(saved)
    # Inventory open/exit reload path must restore bank 1 graphics.
    p.button_press('select');tick(p,2);p.button_release('select');tick(p,16)
    p.button_press('b');tick(p,2);p.button_release('b');tick(p,16)
    check(d+' arena graphics after inventory',vram_ok() and p.memory[0xc055]==8 and p.memory[0xff40]&2,'tile readback and scene')
    # Natural obstacle navigation fixture (player is stationary; boss moves without position injection).
    p.memory[0xc000]=30;p.memory[0xc001]=80;p.memory[0xc010]=80;p.memory[0xc011]=50
    lastpos=(80,50);dist=[];invalid=0;pad=12 if bid==3 else 8
    for _ in range(480):
     p.memory[0xc004]=32;tick(p);x,y=p.memory[0xc010],p.memory[0xc011];dist.append(abs(x-30)+abs(y-80))
     invalid+=any(px-pad<x<=px+23+pad and py-pad<y<=py+23+pad for px,py in ((32,40),(112,40),(32,96),(112,96)))
    check(d+' padded pillar exclusion',invalid==0,invalid)
    check(d+' natural navigation progress',min(dist)<=30,{'initial':dist[0],'closest':min(dist),'final':dist[-1]})
    p.screen.image.save(a.output/f'{d}-navigation.png')
   except Exception:check(d+' execution',False,traceback.format_exc())
   finally:p.stop(save=False)
 report={'checks':checks,'limitations':['Stress uses controlled positions, health and invulnerability; no natural completion claimed.','Natural navigation fixture covers one route; walls and complete playthrough require manual testing.','Physical hardware not tested.']};(a.output/'report.json').write_text(json.dumps(report,indent=2));(a.output/'report.md').write_text('# Phase 6.3 boss checks\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks));return int(any(c['status']=='FAIL' for c in checks))
if __name__=='__main__':raise SystemExit(main())
