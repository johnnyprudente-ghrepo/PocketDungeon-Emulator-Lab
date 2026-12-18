from pathlib import Path
import argparse,json,random,hashlib
from build_test012_4f import build,art,artwork,PALETTES
from verify_render_routines import CPU

def main():
 p=argparse.ArgumentParser();p.add_argument('--dir',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();base=(a.dir/'PocketDungeon-Test012.4e.1.gbc').read_bytes();rom,m=build(base);assert rom==(a.dir/'PocketDungeon-Test012.4f.gbc').read_bytes();assert len(rom)==32768 and (-sum(rom[308:333])-25)&255==rom[333] and (sum(rom)-sum(rom[334:336]))&65535==int.from_bytes(rom[334:336],'big')
 assert all(x==y or any(l<=i<r for l,r in m['regions'].values()) for i,(x,y) in enumerate(zip(base,rom)))
 # Explicitly preserve restart and core combat/hero sequences.
 for l,r in [(0xbc0,0xc19),(0x1900,0x1f00),(0x380d,0x3b50),(0x600,0x75d),(0x7a6f,0x7a87),(0x7c00,0x7cf0),(0x2b29,0x2b2c),(0x6700,0x6703),(0x101,0x104)]:
  assert base[l:r]==rom[l:r],hex(l)
 rng=random.Random(63);peak=0;cycles=0;phases={1:set(),2:set(),3:set()}
 for i in range(1200):
  c=CPU(rom);w=c.mem;bid=i%3+1;phase=(i//3)%4;n=4 if bid==3 else 3;start=176+phase*n*n;w[0xc05f]=bid;w[0xc005]=(phase%2)*(8 if phase>=2 else 32);w[0xc006]=1
  y=rng.randint(28,136);x=rng.randint(24,144)
  w[0xc010]=x;w[0xc011]=y;w[0xc9a9]=x if phase<2 else x-1;w[0xc9aa]=y
  for slot in range(4):w[0xc800+4*slot:0xc804+4*slot]=bytes((y,x,0x40 if slot==0 else 0xf0+bid-1,0))
  for slot in range(4,40):w[0xc800+4*slot:0xc804+4*slot]=bytes((y,x,slot,0))
  original=bytes(w[0xc800:0xc8a0]);c.run(0x800,0x490d);assert bytes(w[0xc800:0xc8a0])==original
  out=[tuple(w[j:j+4]) for j in range(0xc900,0xc9a0,4) if w[j]];offset=4*(n-1)
  expected=[(y-offset+8*yy,x-offset+8*xx,start+yy*n+xx,8|PALETTES[bid]) for yy in range(n) for xx in range(n)]
  assert out[4:4+n*n]==expected,(i,out,expected);phases[bid].add(phase)
  assert len(out)<=40 and w[0xc9a0]==len(out)*4
  count=max(sum(e[0]-16<=line<e[0]-8 for e in out) for line in range(144));assert count<=10;peak=max(peak,count);cycles=max(cycles,c.cycles)
 # Walk state countdown, all four phase uploads, unchanged bank zero, no extra VRAM writes.
 for bid in (1,2,3):
  c=CPU(rom);c.mem[0xff40]=0;c.mem[0xc05f]=bid;c.mem[0xc010]=80;c.mem[0xc011]=40;c.run(m['symbols']['upload'])
  blob=art(bid);assert c.vram[1][0xb00:0xb00+len(blob)]==blob and not any(c.vram[0]) and c.mem[0xff4f]==0 and c.mem[0xc9ab]==0
  assert phases[bid]==set(range(4))
  for phase in range(4):
   rows=artwork(bid,phase);assert any('0' in r for r in rows) and any(v!='0' for r in rows for v in r)
  assert len({tuple(artwork(bid,i)) for i in range(4)})==4
 # Check machine-code collision against rectangle oracle at all grid positions
 # and at every rectangle edge; compare center corridor and sidestep bounds.
 collision=0
 for bid in (1,2,3):
  pad=12 if bid==3 else 8
  bounds=[(x-pad,x+23+pad,y-pad,y+23+pad) for x,y in [(32,40),(112,40),(32,96),(112,96)]]
  xs=set(range(16,153,4));ys=set(range(24,145,4))
  for l,r,t,b in bounds:xs.update((l,l+1,r,r+1));ys.update((t,t+1,b,b+1))
  for x in sorted(xs):
   for y in sorted(ys):
    c=CPU(rom);c.mem[0xc05f]=bid;c.r[0]=x;c.r[1]=y;c.run(m['symbols']['boss_collision']);expected=next((q for q in bounds if q[0]<x<=q[1] and q[2]<y<=q[3]),None)
    assert c.c==bool(expected),(bid,x,y,expected)
    if expected:assert tuple(c.mem[0xc188:0xc18c])==expected
    assert c.r[0:2]==[x,y];collision+=1
 report=dict(status='PASS',synthetic_frames=1200,peak_scanline=peak,worst_cycles=cycles,collision_cases=collision,upload_bytes_by_boss=[len(art(b)) for b in (1,2,3)],scope='isolated instruction harness; not full ROM emulator',sha256=m['sha256']);a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':main()
