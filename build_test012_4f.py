#!/usr/bin/env python3
"""Deterministic boss composite patch; standard library only."""
from pathlib import Path
import argparse,hashlib,json
class Asm:
    def __init__(self,base): self.base=base; self.code=bytearray(); self.labels={}; self.fix=[]
    def e(self,*v): self.code.extend(v)
    def addr(self,op,v): self.e(op,v&255,v>>8)
    def ld(self,v): self.addr(0xfa,v)
    def st(self,v): self.addr(0xea,v)
    def val(self,v,n): self.e(0x3e,n); self.st(v)
    def label(self,n): assert n not in self.labels; self.labels[n]=self.base+len(self.code)
    def j(self,op,n): self.e(op,0,0); self.fix.append((len(self.code)-2,n,False))
    def jr(self,op,n): self.e(op,0); self.fix.append((len(self.code)-1,n,True))
    def finish(self):
        for i,n,rel in self.fix:
            v=self.labels[n]
            if rel:
                d=v-(self.base+i+1); assert -128<=d<=127,(n,d); self.code[i]=d&255
            else: self.code[i:i+2]=v.to_bytes(2,'little')
        return bytes(self.code)

def tile(rows):
    assert len(rows)==8 and all(len(x)==8 for x in rows)
    return bytes(sum(((int(v)>>bit)&1)<<(7-i) for i,v in enumerate(r)) for r in rows for bit in (0,1))

BASE_SHA='36fddffe873a47ac1d4eeacac506fec6ed4d9f707026a173e3979b28dc334e86'
ART=0x5b30; FIRST=176
PALETTES={1:0,2:2,3:5}
# Reuse existing palettes without modifying hero/loot/effects. Map outline/body/highlight.
REMAP={1:{0:0,1:2,2:1,3:3},2:{0:0,1:3,2:1,3:2},3:{0:0,1:2,2:3,3:1}}

def artwork(boss,frame):
 phase=frame%2; moving=frame>=2
 n=32 if boss==3 else 24; p=[[0]*n for _ in range(n)]
 def ellipse(cx,cy,rx,ry,c):
  for y in range(n):
   for x in range(n):
    if (x-cx)**2*ry**2+(y-cy)**2*rx**2<=rx**2*ry**2:p[y][x]=c
 def rect(x,y,w,h,c):
  for yy in range(max(0,y),min(n,y+h)):
   for xx in range(max(0,x),min(n,x+w)):p[yy][xx]=c
 def eye(x,y):
  rect(x,y,4,5,3);rect(x,y,2,2,2)
 if boss==1:
  ellipse(11,15+phase,11,8-phase,3);ellipse(11,15+phase,9,6-phase,1);ellipse(6,12+phase,3,2,2)
  rect(6,4+phase,12,5,3);rect(7,5+phase,10,3,2)
  for x in (6,11,16):rect(x,2+phase,2,4,3);rect(x,3+phase,1,2,2)
  eye(6,13+phase);eye(14,13+phase);rect(10,19,4,1,3)
  if not moving and phase:rect(6,16,4,1,1);rect(14,16,4,1,1)
  if moving:rect(4+phase*12,22,5,2,3)
 elif boss==2:
  rect(5,17,5,6-(phase if moving else 0),3);rect(14,17,5,5+(phase if moving else 1),3);ellipse(11,16,8,6,3);ellipse(11,16,6,4,1)
  ellipse(11,9,10,8,3);ellipse(11,8,8,6,1);rect(3,8,17,5,3);rect(5,9,5,2,2);rect(14,9,5,2,2);rect(11,3,2,4,2)
  ellipse(3,16+phase,3,5,3);ellipse(3,16+phase,2,3,2);rect(20,12-phase*(2 if moving else 1),2,10,3);rect(19,13-phase*(2 if moving else 1),4,2,2)
  if not moving and phase:rect(5,9,5,1,3);rect(14,9,5,1,3)
 else:
  flap=phase*(3 if moving else 1);ellipse(8,16-flap,7,8,3);ellipse(8,16-flap,5,6,1);ellipse(24,16-flap,7,8,3);ellipse(24,16-flap,5,6,1)
  ellipse(26,25-phase,5,4,3);ellipse(26,25-phase,3,2,1);ellipse(16,23,10,8,3);ellipse(16,23,7,6,1);ellipse(16,24,4,5,2)
  rect(8,27,6,4-(phase if moving else 0),3);rect(19,27,6,3+(phase if moving else 1),3);ellipse(16,12,12,10,3);ellipse(16,12,10,8,1)
  rect(7,1,4,7,3);rect(8,2,2,5,2);rect(22,1,4,7,3);rect(23,2,2,5,2);eye(9,10);eye(20,10);ellipse(16,17,6,4,3);ellipse(16,17,4,2,2);rect(13,16,1,1,3);rect(19,16,1,1,3)
 return [''.join(str(REMAP[boss][v]) for v in r) for r in p]
def art(boss):
 return b''.join(tile([r[x:x+8] for r in rows[y:y+8]]) for phase in range(4) for rows in [artwork(boss,phase)] for y in range(0,len(rows),8) for x in range(0,len(rows),8))
def build(base):
 assert len(base)==32768 and hashlib.sha256(base).hexdigest()==BASE_SHA
 b=bytearray(base);regions={}
 def patch(at,old,new,name):
  assert len(old)==len(new) and base[at:at+len(old)]==old,(name,hex(at));b[at:at+len(new)]=new;regions[name]=[at,at+len(new)]
 def put(at,data,name):patch(at,bytes(len(data)),data,name)
 small_art=art(1)+art(2); dragon=art(3)
 assert len(small_art)==1152 and len(dragon)==1024
 put(ART,small_art,'small_boss_tiles');put(0x3d00,dragon[:512],'dragon_idle_tiles');put(0x6c80,dragon[512:],'dragon_move_tiles')
 a=Asm(0xc20)
 a.label('load');a.addr(0xcd,0x1334);a.ld(0xc055);a.e(0xfe,8,0xc0);a.ld(0xc05f);a.e(0xb7,0xc8)
 a.label('upload');a.e(0x3e,1,0xe0,0x4f,0x11,0,0x8b);a.ld(0xc05f);a.e(0xfe,3);a.jr(0x28,'upload_dragon');a.e(0xfe,2,0x21,ART&255,ART>>8);a.jr(0x20,'upload_small');a.e(0x21,(ART+576)&255,(ART+576)>>8)
 a.label('upload_small');a.e(0x06,36);a.j(0xcd,'copy');a.jr(0x18,'uploaded')
 a.label('upload_dragon');a.e(0x21,0,0x3d,0x06,32);a.j(0xcd,'copy');a.e(0x21,0x80,0x6c,0x06,32);a.j(0xcd,'copy')
 a.label('uploaded');a.e(0xaf,0xe0,0x4f);a.st(0xc9ab);a.ld(0xc010);a.st(0xc9a9);a.ld(0xc011);a.st(0xc9aa);a.e(0xc9)
 a.label('copy');a.e(*([0x2a,0x12,0x13]*16),0x05);a.jr(0x20,'copy');a.e(0xc9)
 # Movement state persists ten frames, longer than even Slime King's chase cadence.
 a.label('boss');a.ld(0xc010);a.e(0x47);a.ld(0xc9a9);a.e(0xb8);a.jr(0x20,'moving');a.ld(0xc011);a.e(0x47);a.ld(0xc9aa);a.e(0xb8);a.jr(0x20,'moving')
 a.ld(0xc9ab);a.e(0xb7);a.jr(0x28,'idle');a.e(0x3d);a.st(0xc9ab);a.jr(0x18,'moving_phase')
 a.label('moving');a.ld(0xc010);a.st(0xc9a9);a.ld(0xc011);a.st(0xc9aa);a.val(0xc9ab,10)
 a.label('moving_phase');a.ld(0xc005);a.e(0xe6,8,0x3e,2);a.jr(0x28,'phase');a.e(0x3c);a.jr(0x18,'phase')
 a.label('idle');a.ld(0xc005);a.e(0xe6,32,0x3e,0);a.jr(0x28,'phase');a.e(0x3c)
 a.label('phase');a.e(0x47);a.ld(0xc05f);a.e(0xfe,3);a.jr(0x28,'dragon');a.e(0xfe,2,0x3e,8);a.jr(0x20,'small_flags');a.e(0x3e,10)
 a.label('small_flags');a.st(0xc9a8);a.e(0x78,0x87,0x87,0x87,0x80,0xc6,176);a.st(0xc9a7)
 a.ld(0xc804);a.e(0xd6,8);a.st(0xc9a5);a.ld(0xc805);a.e(0xd6,8);a.st(0xc9a6);a.j(0xc3,'small')
 a.label('dragon');a.val(0xc9a8,13);a.e(0x78,0x87,0x87,0x87,0x87,0xc6,176);a.st(0xc9a7)
 a.ld(0xc804);a.e(0xd6,12);a.st(0xc9a5);a.ld(0xc805);a.e(0xd6,12);a.st(0xc9a6);a.j(0xc3,'large')
 for name,n in [('small',3),('large',4)]:
  a.label(name)
  for y in range(n):
   for x in range(n):
    a.ld(0xc9a5)
    if y:a.e(0xc6,y*8)
    a.e(0x47);a.ld(0xc9a6)
    if x:a.e(0xc6,x*8)
    a.e(0x4f);a.ld(0xc9a7)
    if y*n+x:a.e(0xc6,y*n+x)
    a.e(0x57);a.ld(0xc9a8);a.e(0x5f);a.addr(0xcd,0x0a81)
  a.e(0xc9)
 code=a.finish();assert 0xc20+len(code)<=0x1002,hex(0xc20+len(code));put(0xc20,code,'boss_renderer_upload')
 patch(0x8b6,bytes.fromhex('2104c8cdba09'),bytes([0xcd,a.labels['boss']&255,a.labels['boss']>>8,0,0,0]),'boss_hook')
 patch(0x2b40,bytes.fromhex('cd3413'),bytes([0xcd,a.labels['load']&255,a.labels['load']>>8]),'upload_hook')
 patch(0x7a04,bytes(3),bytes([0xcd,a.labels['upload']&255,a.labels['upload']>>8]),'spawn_upload_hook')
 # Boss-specific expanded pillar collision. Keep the existing sidestep
 # policy by exporting the padded rectangle through the original scratch.
 c=Asm(0x2d50);c.label('boss_collision');c.ld(0xc05f);c.e(0xb7);c.addr(0xca,0x628a);c.e(0xfe,3);c.j(0xca,'dragon_collision')
 for tag,pad in [('small_collision',8),('dragon_collision',12)]:
  c.label(tag)
  for i,(x,y) in enumerate(((32,40),(112,40),(32,96),(112,96))):
   bounds=(x-pad,x+23+pad,y-pad,y+23+pad)
   for reg,v,op in [(0xb8,bounds[0],0xd2),(0xb8,bounds[1],0xda),(0xb9,bounds[2],0xd2),(0xb9,bounds[3],0xda)]:
    c.e(0x3e,v,reg);c.j(op,tag+str(i))
   for j,v in enumerate(bounds):c.val(0xc188+j,v)
   c.e(0x37,0xc9);c.label(tag+str(i))
  c.e(0xb7,0xc9)
 put(0x2d50,c.finish(),'boss_pillar_collision')
 for at in (0x62dd,0x62f3,0x6361,0x637f,0x6393,0x63b1):patch(at,bytes.fromhex('cd8a62'),bytes([0xcd,0x50,0x2d]),'boss_collision_hook_'+hex(at))
 patch(0x134,base[0x134:0x143],b'POCKET 012.4F  ','title')
 b[0x14d]=(-sum(b[0x134:0x14d])-25)&255;b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big');regions['checksums']=[0x14d,0x150]
 return bytes(b),dict(base_sha256=BASE_SHA,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),changed_bytes=sum(x!=y for x,y in zip(base,b)),regions=regions,symbols={**a.labels,**c.labels})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();rom,m=build(a.base.read_bytes());a.output.write_bytes(rom);a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m,indent=2))
