#!/usr/bin/env python3
"""Reproducible, standard-library-only patch of the exact revised Test012.4f ROM.
The new routine clamps *only* composite render origins, not simulation coordinates.
"""
import argparse, hashlib, json
from pathlib import Path

BASE_SHA='af2e7c3c1eb5aa71dafcc5ccca050f73f78b7b9216c5cd69605d463f2c0ec193'
def sha(b): return hashlib.sha256(b).hexdigest()
def jp(addr): return bytes((0xc3,addr&255,addr>>8))
def clamp(addr,lo,hi):
    # LD A,(addr); CP lo; JR NC,+2; LD A,lo;
    # CP hi+1; JR C,+2; LD A,hi; LD (addr),A
    return bytes((0xfa,addr&255,addr>>8,0xfe,lo,0x30,2,0x3e,lo,
                  0xfe,hi+1,0x38,2,0x3e,hi,0xea,addr&255,addr>>8))
def build(base):
    if sha(base)!=BASE_SHA or len(base)!=32768:
        raise ValueError('Expected exact revised Test012.4f, not original or another build')
    b=bytearray(base)
    assert base[0xd18:0xd1b]==jp(0xd3d) and base[0xd3a:0xd3d]==jp(0xe11)
    small=clamp(0xc9a5,32,128)+clamp(0xc9a6,16,136)+jp(0xd3d)
    large=clamp(0xc9a5,32,120)+clamp(0xc9a6,16,128)+jp(0xe11)
    start=0xf90;end=start+len(small)+len(large)
    assert end<=0x1002 and not any(base[start:end])
    b[0xd18:0xd1b]=jp(start);b[0xd3a:0xd3d]=jp(start+len(small))
    b[start:end]=small+large
    # Keep the CGB flag unchanged; title is 15 bytes in CGB-compatible header.
    b[0x134:0x143]=b'POCKET 12.4F.1 '
    b[0x14d]=(-sum(b[0x134:0x14d])-25)&255
    b[0x14e:0x150]=b'\0\0'
    b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
    regions={'title':[0x134,0x143],'checksums':[0x14d,0x150],
             'small_hook':[0xd18,0xd1b],'large_hook':[0xd3a,0xd3d],'clamp_code':[start,end]}
    assert len(b)==len(base)
    assert all(x==y or any(l<=i<r for l,r in regions.values()) for i,(x,y) in enumerate(zip(base,b)))
    return bytes(b),dict(build='Test012.4f.1',base_sha256=BASE_SHA,sha256=sha(b),rom_bytes=len(b),
        regions=regions,raw_oam_bounds={'24x24':{'x':[16,136],'y':[32,128]},'32x32':{'x':[16,128],'y':[32,120]}},
        floor=[8,16,152,136],symbols={'clamp_small':start,'clamp_large':start+len(small)},
        altered_bytes=sum(x!=y for x,y in zip(base,b)),scope='render-only, composite origin; original tiles, collision, simulation, OAM budget, DMA and restart unchanged')
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    rom,m=build(a.base.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(rom)
    a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m,indent=2))
if __name__=='__main__':main()
