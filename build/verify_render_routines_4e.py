#!/usr/bin/env python3
"""Execute the new machine-code routines in a deliberately limited LR35902
instruction harness. NOT a full Game Boy emulator; legacy routines are stubs."""
from pathlib import Path
import argparse,json,random,hashlib
from build_test012_4d import HUD_BASE,GLYPHS,FULL,EMPTY,DIGIT
from build_test012_4e import build

class CPU:
    def __init__(self,rom):
        self.mem=bytearray(65536);self.mem[:len(rom)]=rom;self.vram=[bytearray(8192),bytearray(8192)]
        self.r=[0]*8;self.z=False;self.c=False;self.pc=0;self.stack=[];self.cycles=0;self.writes=[];self.stubs={};self.mem[0xff40]=0x93;self.ly_origin=0
    def read(self,a):
        if a==0xff44:return ((self.cycles+self.ly_origin)//456)%154
        if 0x8000<=a<0xa000:return self.vram[self.mem[0xff4f]&1][a-0x8000]
        return self.mem[a]
    def write(self,a,v):
        v&=255
        if 0x8000<=a<0xa000:
            ly=self.read(0xff44)
            if self.mem[0xff40]&0x80 and ly<144 and 80<=(self.cycles+self.ly_origin)%456<252:raise AssertionError(f'VRAM mode 3 at {a:04x}, LY {ly}')
            self.vram[self.mem[0xff4f]&1][a-0x8000]=v
        else:self.mem[a]=v
        if a in (0xff40,0xff46,0xff68,0xff69):self.writes.append((a,v,self.cycles))
    def get(self,n):return self.read(self.hl()) if n==6 else self.r[n]
    def put(self,n,v):
        if n==6:self.write(self.hl(),v)
        else:self.r[n]=v&255
    def hl(self):return self.r[4]*256+self.r[5]
    def pair(self,n):return self.r[n*2]*256+self.r[n*2+1]
    def setpair(self,n,v):self.r[n*2]=(v>>8)&255;self.r[n*2+1]=v&255
    def byte(self):v=self.read(self.pc);self.pc=(self.pc+1)&65535;return v
    def word(self):return self.byte()|(self.byte()<<8)
    def cond(self,k):return [not self.z,self.z,not self.c,self.c][k]
    def ret(self):self.pc=self.stack.pop()
    def run(self,start,stop=None,max_steps=300000):
        self.pc=start;self.stack=[0xffff]
        for _ in range(max_steps):
            if self.pc==0xffff or self.pc==stop:return self.cycles
            if self.pc in self.stubs:self.stubs[self.pc](self);self.ret();continue
            pc=self.pc;o=self.byte();t=4
            if o==0x00:pass
            elif o==0xf3:pass
            elif o in (0x01,0x11,0x21):self.setpair(o>>4,self.word());t=12
            elif o in (0x03,0x13,0x23):n=o>>4;self.setpair(n,self.pair(n)+1);t=8
            elif o in (0x0b,0x1b,0x2b):n=o>>4;self.setpair(n,self.pair(n)-1);t=8
            elif o==0x12:self.write(self.pair(1),self.r[7]);t=8
            elif o==0x1a:self.r[7]=self.read(self.pair(1));t=8
            elif o in (0x22,0x2a):
                h=self.hl()
                if o==0x22:self.write(h,self.r[7])
                else:self.r[7]=self.read(h)
                self.setpair(2,h+1);t=8
            elif o==0xfa:self.r[7]=self.read(self.word());t=16
            elif o==0xea:self.write(self.word(),self.r[7]);t=16
            elif o==0xf0:self.r[7]=self.read(0xff00+self.byte());t=12
            elif o==0xe0:self.write(0xff00+self.byte(),self.r[7]);t=12
            elif o in (0xc3,0xc2,0xca,0xd2,0xda):
                a=self.word();ok=o==0xc3 or self.cond((o-0xc2)//8)
                if ok:self.pc=a
                t=16 if ok else 12
            elif o in (0x18,0x20,0x28,0x30,0x38):
                a=self.byte();ok=o==0x18 or self.cond((o-0x20)//8)
                if ok:self.pc=(self.pc+(a if a<128 else a-256))&65535
                t=12 if ok else 8
            elif o==0xcd:
                a=self.word();self.stack.append(self.pc);self.pc=a;t=24
            elif o in (0xc9,0xc0,0xc8,0xd0,0xd8):
                ok=o==0xc9 or self.cond((o-0xc0)//8)
                if ok:self.ret()
                t=16 if o==0xc9 else (20 if ok else 8)
            elif o==0xcb:
                b=self.byte();assert 0x40<=b<0x80,(hex(pc),hex(b));self.z=not bool(self.get(b&7)&(1<<((b-0x40)//8)));t=8
            elif 0x40<=o<=0x7f:self.put((o>>3)&7,self.get(o&7));t=8 if 6 in ((o>>3)&7,o&7) else 4
            elif o&0xc7==0x06:self.put((o>>3)&7,self.byte());t=12 if (o>>3)&7==6 else 8
            elif o&0xc7 in (0x04,0x05):
                n=(o>>3)&7;v=(self.get(n)+(1 if o&7==4 else -1))&255;self.put(n,v);self.z=v==0;t=12 if n==6 else 4
            elif o in (0xaf,0xb7,0xb1,0xe6,0xf6,0x87,0xc6,0xd6,0xfe):
                a=self.r[7];v=self.byte() if o in (0xe6,0xf6,0xc6,0xd6,0xfe) else None
                if v is not None:t=8
                if o==0xaf:n=0;self.c=False
                elif o==0xb7:n=a;self.c=False
                elif o==0xb1:n=a|self.r[1];self.c=False
                elif o==0xe6:n=a&v;self.c=False
                elif o==0xf6:n=a|v;self.c=False
                elif o in (0x87,0xc6):n=a+(a if v is None else v);self.c=n>255
                else:n=a-v;self.c=n<0
                self.z=(n&255)==0
                if o!=0xfe:self.r[7]=n&255
            else:raise AssertionError(f'unsupported opcode {o:02x} at {pc:04x}')
            self.cycles+=t
        raise AssertionError(f'instruction limit at {self.pc:04x}')

def main():
    p=argparse.ArgumentParser();p.add_argument('--dir',type=Path,default=Path(__file__).resolve().parent);p.add_argument('--report',type=Path);args=p.parse_args()
    base=(args.dir/'PocketDungeon-Test012.4d.gbc').read_bytes();rom,meta=build(base);actual=(args.dir/'PocketDungeon-Test012.4e.gbc').read_bytes();assert rom==actual
    sy=json.loads((args.dir/'PocketDungeon-Test012.4d.manifest.json').read_text())['symbols'];rng=random.Random(61024);max_cycles=0;baseline_max_cycles=0;max_peak=0;dropped=0
    for i in range(600):
        cpu=CPU(rom);m=cpu.mem
        direction=i%4;key=(8,4,1,2)[direction];m[0xc006]=key;m[0xc05f]=1 if i%5==0 else 0
        armor=i%4;step=i%3
        # All actors on screen, frequently sharing a scanline. Random crowded FX/loot.
        y=rng.randint(24,140)
        for actor in range(4):
            x=rng.randint(16,152);ay=y if i%2 else rng.randint(24,140)
            tile=0x40+armor*3+step if actor==0 else (0xf0 if actor==1 and m[0xc05f] else 5)
            m[0xc800+actor*4:0xc804+actor*4]=bytes((ay,x,tile,armor if actor==0 else 0))
        for slot in range(4,40):
            m[0xc800+slot*4:0xc804+slot*4]=bytes((y if i%2 else rng.randint(1,159),rng.randint(1,167),rng.randrange(256),0))
        original=bytes(m[0xc800:0xc8a0]);oldcpu=CPU(base);oldcpu.mem[0xc800:0xc8a0]=original;oldcpu.mem[0xc006]=key;oldcpu.mem[0xc05f]=m[0xc05f];oldcpu.run(sy['render'],0x490d);baseline_max_cycles=max(baseline_max_cycles,oldcpu.cycles);cpu.run(sy['render'],0x490d)
        assert bytes(m[0xc800:0xc8a0])==original
        max_cycles=max(max_cycles,cpu.cycles)
        out=[tuple(m[j:j+4]) for j in range(0xc900,0xc9a0,4) if m[j]]
        counts=[sum(a[0]-16<=row<a[0]-8 for a in out) for row in range(144)]
        peak=max(counts);assert peak<=10;max_peak=max(max_peak,peak)
        assert len(out)<=40 and m[0xc9a0]==len(out)*4
        expected=4+(1 if m[0xc05f] else 4)+8
        assert len(out)>=expected
        if len(out)<expected+22:dropped+=1
        # Exact tile/coordinate/attribute identity, including left mirror.
        ay,x,_,_=original[:4];t=armor*12+step*4+(0,52,100,100)[direction]
        flags=8|armor|(32 if direction==3 else 0)
        for j,(dx,dy) in enumerate(((0,0),(8,0),(0,8),(8,8))):
            assert out[j]==(ay-4+dy,x-4+dx,t+(j^1 if direction==3 else j),flags),(i,out[j])
        cursor=4
        for actor in range(1,4):
            ay,x,t,flags=original[actor*4:actor*4+4]
            if actor==1 and m[0xc05f]:
                assert out[cursor]==(ay,x,t,flags);cursor+=1
            else:
                for j,(dx,dy) in enumerate(((0,0),(8,0),(0,8),(8,8))):
                    assert out[cursor+j]==(ay-4+dy,x-4+dx,48+j,8|(flags&7))
                cursor+=4
        # Slots 4..15 and 24..25 must not appear as output when only HUD populated.
    cpu=CPU(rom);m=cpu.mem
    for i in [*range(4,16),24,25]:m[0xc800+i*4:0xc804+i*4]=bytes((25,24,6,0))
    cpu.run(sy['render'],0x490d);assert m[0xc9a0]==0 and not any(m[0xc900:0xc9a0])
    # HUD upload/readback with old room draw stub (LCD off).
    cpu=CPU(rom);cpu.mem[0xff40]=0;cpu.stubs[0x1334]=lambda c:None
    for loc,v in [(0xc002,3),(0xc020,7),(0xc021,2),(0xc022,2),(0xc023,3),(0xc055,8)]:cpu.mem[loc]=v
    cpu.run(sy['load'])
    load_cycles=cpu.cycles
    oldcpu=CPU(base);oldcpu.mem[0xff40]=0;oldcpu.stubs[0x1334]=lambda c:None;oldcpu.run(sy['load']);baseline_load_cycles=oldcpu.cycles
    assert load_cycles<baseline_load_cycles
    assert cpu.vram[1][0x340:0x940]==rom[0x1900:0x1f00]
    assert cpu.vram[1][0x940:0x940+432]==rom[0x3b50:0x3d00]
    assert cpu.vram[1][0x1800:0x1814]==bytes([143]*20)
    assert list(cpu.vram[0][0x1801:0x1806])==[FULL]*3+[EMPTY]*2
    assert [cpu.vram[0][0x1800+i] for i in (8,9,12,15,18)]==[DIGIT+v for v in (2,7,2,3,9)]
    # Real VBlank hook with DMA timing represented by a measured-size stub.
    cpu.mem[0xff40]=0x93;cpu.cycles=0;cpu.ly_origin=144*456;cpu.stubs[0xff80]=lambda c:setattr(c,'cycles',c.cycles+680)
    cpu.mem[0xc002]=2;cpu.run(sy['vblank'],0x795d);assert list(cpu.vram[0][0x1801:0x1806])==[FULL]*2+[EMPTY]*3 and cpu.read(0xff44)<154
    cpu.mem[0xc054]=1;cpu.mem[0xc002]=1;cpu.cycles=0;cpu.run(sy['vblank'],0x6000);assert list(cpu.vram[0][0x1801:0x1806])==[FULL]*2+[EMPTY]*3
    cpu.stubs[0x493d]=lambda c:c.write(0xff40,0);cpu.run(sy['menu_off']);assert not any(cpu.vram[1][0x1800:0x1814])
    # Terminal path from active PPU. Simulate LY with cycle count; no LCD disable.
    for victory in (0,1):
        cpu=CPU(rom);cpu.mem[0xc057]=victory;cpu.mem[0xc055]=8;cpu.ly_origin=144*456
        cpu.run(sy['terminal'],0x2b29)
        assert cpu.mem[0xc054]==1 and cpu.mem[0xff40]==0x91
        assert all(v&128 for a,v,t in cpu.writes if a==0xff40)
        assert cpu.vram[0][0x1a20:0x1a34]==bytes([0xb1]*20)
        assert cpu.vram[1][0x1924:0x1930]==bytes([15]*12)
    # Verify new wrappers with actual opcodes, legacy LCD-off routine stubbed.
    cpu=CPU(rom);cpu.mem[0xff40]=0;cpu.run(meta['symbols']['menu_fill'],0x50c5)
    assert cpu.vram[0][0x1800:0x1c00]==bytes([0x70]*1024)
    fill_cycles=cpu.cycles
    cpu=CPU(rom);cpu.mem[0xff40]=0;cpu.mem[0xff4f]=1;cpu.setpair(2,0x9a20);cpu.r[0]=19
    cpu.run(meta['symbols']['boss_attrs'],0x7b28)
    assert cpu.vram[1][0x1a20:0x1a33]==bytes([128]*19) and cpu.mem[0xff4f]==0
    for lo,hi in zip(rom[0x3b50:0x3d00:2],rom[0x3b51:0x3d00:2]):assert lo|hi==255
    for lo,hi in zip(rom[0x7d30:0x7dc0:2],rom[0x7d31:0x7dc0:2]):assert lo|hi==255
    cpu=CPU(rom);cpu.mem[0xff40]=0;cpu.vram[1][0x1a20:0x1a33]=bytes([128]*19)
    cpu.run(meta['symbols']['load'],0x2b40);assert cpu.vram[1][0x1a20:0x1a33]==bytes(19)
    cpu=CPU(rom);cpu.stubs[0x2c5c]=lambda c:c.write(0xff40,0);cpu.run(meta['symbols']['menu']);assert cpu.mem[0xff40]==0
    assert [v for a,v,t in cpu.writes if a==0xff69]==[0x42,0x08,255,127,255,127,255,127]
    # Four actors share one scanline (8 sprites); two remaining slots must be sword,
    # or pickup icons when sword is absent, before optional shadow slots.
    for sword in (True,False):
        cpu=CPU(rom);m=cpu.mem
        for i in range(4):m[0xc800+4*i:0xc804+4*i]=bytes([80,40+i*24,64 if i==0 else 5,0])
        for i in [16,17,19,20,35,36]:
            if i in (19,20) and not sword:continue
            m[0xc800+4*i:0xc804+4*i]=bytes([76,100+i,i,0])
        cpu.run(sy['render'],0x490d);out=[tuple(m[j:j+4]) for j in range(0xc900,0xc9a0,4) if m[j]]
        assert [v[2] for v in out[16:]]==([19,20] if sword else [16,17])
    assert max_cycles<baseline_max_cycles
    report={'baseline_room_upload_t_cycles':baseline_load_cycles,'candidate_room_upload_t_cycles':load_cycles,'baseline_worst_renderer_t_cycles':baseline_max_cycles,'priority_fixture':'PASS','menu_fill_t_cycles':fill_cycles,'hud_nonzero_pixels':True,'boss_priority':True,'status':'PASS','scope':'isolated machine-code routines; NOT full ROM emulation','synthetic_frames':600,'max_scanline_sprites':max_peak,'worst_renderer_t_cycles':max_cycles,'capacity_limited_synthetic_frames':dropped,'actor_composites':'complete in 600 synthetic cases','hud':'banked graphics, map attributes, dynamic values and menu cleanup checked','terminal':'game-over/victory writes stayed outside simulated mode 3; no LCD off','sha256':hashlib.sha256(rom).hexdigest()}
    report_path=args.report or args.dir/'routine-verification.json';report_path.parent.mkdir(parents=True,exist_ok=True);report_path.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
