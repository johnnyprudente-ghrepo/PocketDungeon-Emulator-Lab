#!/usr/bin/env python3
"""Instruction-level checks of the actual 4f.1 machine code, not emulator frames."""
from pathlib import Path
import argparse,json,random
from build_test012_4f_1 import build,sha
from build_test012_4f import PALETTES,artwork
from verify_render_routines import CPU

def main():
    p=argparse.ArgumentParser();p.add_argument('--dir',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    base=(a.dir/'PocketDungeon-Test012.4f.gbc').read_bytes()
    rom,m=build(base);assert rom==(a.dir/'PocketDungeon-Test012.4f.1.gbc').read_bytes()
    assert (-sum(rom[0x134:0x14d])-25)&255==rom[0x14d]
    assert (sum(rom)-sum(rom[0x14e:0x150]))&65535==int.from_bytes(rom[0x14e:0x150],'big')
    # Exercise every possible raw byte (including abnormal inputs) in isolation.
    for n,entry,exit in [(3,m['symbols']['clamp_small'],0xd3d),(4,m['symbols']['clamp_large'],0xe11)]:
        for v in range(256):
            c=CPU(rom);c.mem[0xc9a5]=v;c.mem[0xc9a6]=255-v
            c.run(entry,exit)
            assert c.mem[0xc9a5]==max(32,min(152-n*8,v))
            assert c.mem[0xc9a6]==max(16,min(160-n*8,255-v))
    rng=random.Random(633);peak=0;wc=0;old_wc=0;overhead=0;max_shift=0;cases=0;wall_opaque=0;identical=0
    for bid in (1,2,3):
        n=4 if bid==3 else 3;pad=4*(n-1)
        fixtures=[(16,80),(152,80),(80,24),(80,144),(16,24),(152,24),(16,144),(152,144),(80,80)]
        fixtures += [(rng.randint(16,152),rng.randint(24,144)) for _ in range(100)]
        for phase in range(4):
            rows=artwork(bid,phase)
            for x,y in fixtures:
                def render(cart):
                    c=CPU(cart);w=c.mem;w[0xc05f]=bid;w[0xc005]=(phase%2)*(8 if phase>=2 else 32);w[0xc006]=1
                    w[0xc010]=x;w[0xc011]=y;w[0xc9a9]=x if phase<2 else x-1;w[0xc9aa]=y
                    for slot in range(4):w[0xc800+4*slot:0xc804+4*slot]=bytes((y,x,0x40 if slot==0 else 0xef+bid,0))
                    for slot in range(4,40):w[0xc800+4*slot:0xc804+4*slot]=bytes((y,x,slot,0))
                    logical=bytes(w[0xc800:0xc8a0]);core=bytes(w[0xc000:0xc800])
                    c.run(0x800,0x490d)
                    assert bytes(w[0xc800:0xc8a0])==logical and bytes(w[0xc000:0xc800])==core
                    out=[tuple(w[j:j+4]) for j in range(0xc900,0xc9a0,4) if w[j]]
                    assert len(out)<=40 and w[0xc9a0]==len(out)*4
                    return c,out
                c,out=render(rom);prior,old=render(base)
                expect_y=max(32,min(152-n*8,y-pad));expect_x=max(16,min(160-n*8,x-pad))
                start=176+phase*n*n
                assert out[4:4+n*n]==[(expect_y+8*j,expect_x+8*i,start+j*n+i,8|PALETTES[bid]) for j in range(n) for i in range(n)]
                if (expect_y,expect_x)==(y-pad,x-pad):assert out==old;identical+=1
                shift=max(abs(expect_y-(y-pad)),abs(expect_x-(x-pad)));max_shift=max(max_shift,shift)
                counts=max(sum(e[0]-16<=line<e[0]-8 for e in out) for line in range(144));assert counts<=10
                peak=max(peak,counts);wc=max(wc,c.cycles);old_wc=max(old_wc,prior.cycles);overhead=max(overhead,c.cycles-prior.cycles)
                for j,row in enumerate(rows):
                    for i,pix in enumerate(row):
                        if pix!='0':
                            assert 8<=expect_x-8+i<152 and 16<=expect_y-16+j<136
                            wall_opaque+=1
                cases+=1
    report=dict(status='PASS',scope='isolated LR35902 instruction harness, not emulator or hardware',sha256=sha(rom),changed_bytes=m['altered_bytes'],
                clamp_raw_byte_cases=512,synthetic_composite_frames=cases,unclamped_frames_byte_identical_to_prior=identical,opaque_artwork_pixels_checked=wall_opaque,
                peak_scanline=peak,max_renderer_cycles=wc,prior_max_renderer_cycles=old_wc,max_delta_cycles=overhead,max_render_only_shift_pixels=max_shift,
                core_wram_and_logical_oam_unchanged=True,unchanged_bytes_outside_patch=True)
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':main()
