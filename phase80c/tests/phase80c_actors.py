#!/usr/bin/env python3
"""Live controlled enemy fixtures: equipment palette conflicts, synchronized
color-zero compositing, regular enemy movement and damage cadence."""
from phase80c_diversity import *
from phase631_capture import paired_capture
from phase633_oracles import palette_metrics,palette_ok
from phase631_effects import isolated
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 checks=[]
 def test(name,fn):
  try:checks.append(dict(name=name,status='PASS',detail=fn()))
  except Exception:checks.append(dict(name=name,status='FAIL',detail=traceback.format_exc()))
  print(checks[-1]['status'],name,checks[-1]['detail'] if checks[-1]['status']=='FAIL' else '',flush=True)
 with tempfile.TemporaryDirectory() as td:
  rp=Path(td)/'actors.gbc';rp.write_bytes(ROM.read_bytes());ram=Path(str(rp)+'.ram');ram.write_bytes(BLANK)
  p=PyBoy(str(rp),window='null',sound_emulated=False);p.set_emulation_speed(0)
  try:
   p.button_press('a');wait(p,lambda:p.memory[0xc1c8]==1 and p.memory[0xc19f]==24 and p.memory[0xff40]==0x93,360);p.button_release('a');tick(p,60)
   go(p,0);b=md(p);initial=objpal(p)
   targets={k:next((i,j) for i,v in enumerate(b) if i for j in range(3) if (v>>(2*j))&3==k) for k in range(3)}
   def palettes():
    go(p,targets[2][0]);result=[]
    for armor,hero in enumerate((0,3,2,1)):
     for weapon,sw in enumerate((2,2,1),1):
      p.memory[0xc023]=armor;p.memory[0xc022]=weapon;p.memory[0xc004]=32;tick(p,8)
      want=next(x for x in (1,2,3) if x not in (hero,sw));actual=objpal(p)
      assert p.memory[0xc1ca]==want and p.memory[0xc1c9]==want
      assert actual[want*8:want*8+8]==pbytes(ART['skeleton']['palette_rgb555'])
      assert actual[32:40]==pbytes(ART['bat']['palette_rgb555'])
      for j in range(8):
       if j not in (want,4):assert actual[j*8:j*8+8]==initial[j*8:j*8+8],(armor,weapon,j,actual.hex(),initial.hex())
      result.append([armor,weapon,want])
    go(p,0);assert objpal(p)==initial
    return dict(combinations=result,full_restoration=True)
   test('All 12 equipment combinations retain hero, sword and other unreserved OBJ palettes; original colors restore',palettes)
   def prep(kind,phase,slot,pos,hero):
    def inner(p):
     isolated(p,hero);p.memory[0xc003]=0;p.memory[0xc007]=0
     p.memory[0xc022]=1;p.memory[0xc023]=0;p.memory[0xc005]=(1+phase*(4 if kind==1 else 8))
     for i in range(18):p.memory[0xc030+i]=0
     p.memory[0xc010+3*slot]=pos[0];p.memory[0xc011+3*slot]=pos[1];p.memory[0xc012+3*slot]=2
    return inner
   def composite():
    results=[]
    for k,kind in ((1,'bat'),(2,'skeleton')):
     room,slot=targets[k];go(p,room)
     for phase in (0,1):
      pair=paired_capture(p,prep(k,phase,slot,(48,48),(112,112)),out,f'{kind}-phase{phase}')
      tiles=range((176 if k==1 else 184)+4*phase,(176 if k==1 else 184)+4*phase+4)
      ids=[e[0] for e in pair['entries'] if e[3] in tiles and e[4]&8]
      assert len(ids)==4,(kind,phase,ids,pair['entries'])
      colors=np.array([[((v>>s)&31)*8 for s in (0,5,10)] for v in ART[kind]['palette_rgb555']],dtype=np.uint8)
      c=palette_metrics(pair,ids,colors);assert palette_ok(c),(kind,phase,c)
      results.append(dict(enemy=kind,phase=phase,**c))
    return results
   test('Synchronized OBJ-on/off/replay: both bat and skeleton phases have exact opaque colors and zero transparent-pixel changes',composite)
   def movement():
    result=[]
    for k,period in ((0,4),(1,2),(2,8)):
     room,slot=targets[k];go(p,room)
     l,r,t,b=list(p.memory[0xc188:0xc18c])
     def clear(x,y):return not(l<x<=r and t<y<=b)
     x,y=next((x,y) for x in range(32,65,8) for y in range(40,113,8) if all(clear(xx,yy) for xx in range(x-4,x+45) for yy in range(y-4,y+5)))
     prep(k,0,slot,(x,y),(x+40,y))(p)
     old=int(p.memory[0xc005]);updates=0
     for f in range(32):
      p.memory[0xc004]=32;tick(p);new=int(p.memory[0xc005]);updates+=(new-old)&255;old=new
     newpos=tuple(p.memory[0xc010+3*slot:0xc012+3*slot])
     assert updates==32 and newpos==(x+32//period,y),(k,period,updates,(x,y),newpos)
     result.append(dict(kind=k,period=period,updates=updates,displacement=newpos[0]-x))
    return result
   test('Native regular enemy AI advances slime 8, bat 16, skeleton 4 pixels over 32 unobstructed gameplay frames',movement)
  finally:p.stop(save=True)
  assert ram.read_bytes()==BLANK
 totals={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
 report=dict(rom_sha256=sha(ROM.read_bytes()),summary=totals,checks=checks,limitations=['Controlled WRAM actor positioning, not an earned gameplay event. No ROM, VRAM, OAM or production save modifications.'])
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');(out/'report.md').write_text('# Enemy rendering and movement\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
 return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
