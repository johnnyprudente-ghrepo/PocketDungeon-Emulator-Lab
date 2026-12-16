#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json
BASE_SHA='d8f84101752e5e712d9fbc878a3acd4dc4cedcdbc6fa619ab347ed5a75b5e93d'
def build(base):
 assert len(base)==32768 and hashlib.sha256(base).hexdigest()==BASE_SHA
 b=bytearray(base); regions={}
 def patch(at,old,new,name):
  assert len(old)==len(new) and base[at:at+len(old)]==old,name
  b[at:at+len(new)]=new;regions[name]=[at,at+len(new)]
 # Small assembler with absolute labels, no dependencies.
 code=bytearray();labels={};fix=[];origin=0xbc0
 def e(*v):code.extend(v)
 def label(n):labels[n]=origin+len(code)
 def j(op,n):
  e(op,0,0);fix.append((len(code)-2,n))
 def addr(op,n):e(op,n&255,n>>8)
 def sample():e(0x3e,0x10,0xe0,0,0xf0,0,0xf0,0,0xcb,0x5f) # Z if START pressed
 label('cold');e(0xaf,0xe0,0xf1);addr(0xc3,0x150)
 label('terminal_entry');addr(0xfa,0xc054);e(0xb7);j(0xc2,'draw');sample();e(0x3e,0);j(0xca,'store_armed');e(0x3c)
 label('store_armed');e(0xe0,0xf0)
 label('draw');addr(0xc3,0x2c70)
 label('poll');sample();j(0xca,'pressed');e(0x3e,1,0xe0,0xf0);addr(0xc3,0x2f2)
 label('pressed');e(0xf0,0xf0,0xb7);addr(0xca,0x2f2);e(0x3e,1,0xe0,0xf1,0xaf,0xe0,0xf0);addr(0xc3,0x150)
 label('diagnostic');e(0xf0,0xf1,0xb7);addr(0xca,0x7c00);e(0xaf);addr(0xea,0xc1e0);addr(0xea,0xc1e1);addr(0xea,0xc05f);addr(0xc3,0x3800)
 for i,n in fix:code[i:i+2]=labels[n].to_bytes(2,'little')
 patch(origin,bytes(len(code)),code,'restart_dispatch')
 for at,old,n,op in [(0x101,'c35001','cold',0xc3),(0x2acb,'c3702c','terminal_entry',0xc3),(0x2b29,'3e10e0','poll',0xc3),(0x6700,'cd007c','diagnostic',0xcd)]:
  patch(at,bytes.fromhex(old),bytes([op,labels[n]&255,labels[n]>>8]),n+'_hook')
 patch(0x134,base[0x134:0x143],b'POCKET 012.4E1 ','title')
 b[0x14d]=(-sum(b[0x134:0x14d])-25)&255;b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
 regions['checksums']=[0x14d,0x150]
 assert all(x==y or any(l<=i<r for l,r in regions.values()) for i,(x,y) in enumerate(zip(base,b)))
 return bytes(b),dict(base_sha256=BASE_SHA,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),changed_bytes=sum(x!=y for x,y in zip(base,b)),regions=regions,symbols=labels)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();rom,m=build(a.base.read_bytes());a.output.write_bytes(rom);a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m,indent=2))
