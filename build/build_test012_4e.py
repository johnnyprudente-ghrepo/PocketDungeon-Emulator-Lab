#!/usr/bin/env python3
"""Deterministic 4e patch against the accepted 4d binary. No third-party dependencies."""
from pathlib import Path
import argparse, hashlib, json
from build_test012_4d import Asm, decode, tiles
BASE_SHA='08610199ff42ef2a2cb222a67bed5708761543fb984f887e06de23f57ba5fff4'
def build(base):
    assert len(base)==32768 and hashlib.sha256(base).hexdigest()==BASE_SHA
    b=bytearray(base); regions={}
    def patch(at,old,new,name):
        assert base[at:at+len(old)]==old and len(old)==len(new),name
        b[at:at+len(new)]=new;regions[name]=[at,at+len(new)]
    def put(at,data,name):patch(at,bytes(len(data)),data,name)
    def call(at,old,target,name,op=0xcd):patch(at,bytes.fromhex(old),bytes([op,target&255,target>>8]),name)
    # Only 9..166 can be indexed by emit; clear 168 rather than 256 bytes.
    patch(0x815,b'\x20',b'\x15','shorter_budget_clear')
    # Sword first; pickup icon slots ahead of optional shadows/feedback.
    order=[19,20,21,22,16,17,18,*range(26,35),23,35,36,37,38,39]
    old=[19,20,21,22,23,35,36,37,38,39,16,17,18,*range(26,35)]
    seq=lambda ids:b''.join(bytes([0x21,i*4,0xc8,0xcd,0xba,0x09]) for i in ids)
    patch(0x933,seq(old),seq(order),'effect_priority')
    # All top HUD pixels nonzero so CGB BG priority actually protects the strip.
    # Color 1 becomes dark; text uses pink color 2; hearts retain pink/red.
    old=base[0x3b50:0x3d00]; new=bytearray()
    for i in range(0,len(old),2):
        lo,hi=old[i:i+2]; zero=~(lo|hi)&255; one=lo&~hi&255
        new.extend(( (lo|zero)&~one, hi|one ))
    patch(0x3b50,old,bytes(new),'nonzero_hud_background')
    patch(0x2b6c,bytes.fromhex('ff e0 69 3e 7f'),bytes.fromhex('a5 e0 69 3e 10'),'hud_dark_color1')
    patch(0x2b89,b'\x0f',b'\x8f','hud_priority')
    # Subtle arm motion on side/back walk frames; preserve head and armor silhouette.
    for direction in range(3):
        for armor in range(4):
            for frame in (1,2):
                at=(0x1900+direction*768 if direction<2 else 0x380d)+armor*192+frame*64
                r=decode(base[at:at+64]); row=list(r[12]);
                # Alter only existing body pixels; do not grow the silhouette.
                x=5 if frame==1 else 10
                if row[x]!='0':row[x]='1' if row[x]!='1' else '2'
                r[12]=''.join(row);patch(at,base[at:at+64],tiles(r),f'arm_motion_{direction}_{armor}_{frame}')
    # Menu uses legacy palette 0. Set it only while menu LCD is off, then restore
    # original palette on every room load, including menu exit and restart.
    a=Asm(0x0b00)
    def palette(values):
        a.e(0x3e,0x80,0xe0,0x68)
        for v in values:a.e(0x3e,v&255,0xe0,0x69,0x3e,v>>8,0xe0,0x69)
    a.label('menu');a.addr(0xcd,0x2c5c);palette((0x0842,0x7fff,0x7fff,0x7fff));a.e(0xc9)
    a.label('load');palette((0x294a,0x35ad,0x6318,0x1084))
    # Reset boss strip attributes on room reload, before the existing HUD upload.
    a.e(0x3e,1,0xe0,0x4f,0x21,0x20,0x9a,0x06,19,0xaf);a.label('reset_bottom');a.e(0x22,0x05);a.jr(0x20,'reset_bottom');a.e(0xe0,0x4f);a.addr(0xc3,0x2b40)
    # Existing boss name already uses nonzero colors. Protect name and meter.
    a.label('boss_attrs');a.e(0x3e,0x80);a.label('boss_loop');a.e(0x22,0x05);a.jr(0x20,'boss_loop');a.e(0xaf,0xe0,0x4f);a.addr(0xc3,0x7b28)
    # Faster menu map clear while LCD is off: 128 groups of eight writes.
    a.label('menu_fill');a.e(0x21,0,0x98,0x06,128,0x3e,0x70);a.label('fill_loop');a.e(*([0x22]*8),0x05);a.jr(0x20,'fill_loop');a.addr(0xc3,0x50c5)
    # Room/menu-exit graphics uploads are fixed multiples of 16 bytes.
    a.label('fast_copy');a.label('copy_loop');a.e(*([0x2a,0x12,0x13]*16),0x05);a.jr(0x20,'copy_loop');a.e(0xc9)
    put(0x0b00,a.finish(),'menu_palette_wrappers')
    patch(0x2b4d,bytes.fromhex('010006'),bytes.fromhex('010060'),'direction_copy_blocks')
    patch(0x2b59,bytes.fromhex('01b001'),bytes.fromhex('01001b'),'hud_copy_blocks')
    call(0x2b50,'cdd72b',a.labels['fast_copy'],'direction_fast_copy')
    call(0x2b5c,'cdd72b',a.labels['fast_copy'],'hud_fast_copy')
    patch(0x7b20,bytes.fromhex('af2205c2217be04f'),bytes([0xc3,a.labels['boss_attrs']&255,a.labels['boss_attrs']>>8])+bytes(5),'boss_priority_hook')
    meter=base[0x7d30:0x7dc0];new_meter=bytearray()
    for i in range(0,len(meter),2):
        lo,hi=meter[i:i+2];zero=~(lo|hi)&255;new_meter.extend((lo|zero,hi|zero))
    patch(0x7d30,meter,bytes(new_meter),'opaque_boss_meter_background')
    patch(0x50b6,bytes.fromhex('2100980100043e70220b78b1c2bc50'),bytes([0xc3,a.labels['menu_fill']&255,a.labels['menu_fill']>>8])+bytes(12),'fast_menu_fill_hook')
    call(0x50b0,'cd5c2c',a.labels['menu'],'menu_palette_hook')
    call(0x6b79,'c3402b',a.labels['load'],'restore_palette_hook',0xc3)
    patch(0x134,base[0x134:0x143],b'POCKET 012.4E  ','title')
    b[0x14d]=(-sum(b[0x134:0x14d])-25)&255;b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big');regions['checksums']=[0x14d,0x150]
    assert all(x==y or any(l<=i<r for l,r in regions.values()) for i,(x,y) in enumerate(zip(base,b)))
    return bytes(b),{'base_sha256':BASE_SHA,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'changed_bytes':sum(x!=y for x,y in zip(base,b)),'regions':regions,'symbols':a.labels}
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();rom,m=build(a.base.read_bytes());a.output.write_bytes(rom);a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(json.dumps(m,indent=2))
if __name__=='__main__':main()
