#!/usr/bin/env python3
"""Execute the actual new LR35902 bytes with a small MBC5/SRAM bus model.
Stops at baseline cold entry. No PPU, timers, game logic or real emulator/disk flush.
Unsupported opcodes, unexpected writes and wrong bank transitions are fatal.
"""
import argparse, json, random, traceback
from pathlib import Path
from build_test013a import *

class PowerCut(Exception): pass

class CPU:
    def __init__(self, rom, sram, buttons=(), cut=None, ignore=None, damage=None):
        self.rom=rom; self.sram=bytearray(sram); self.mem=bytearray(65536)
        self.r=[0x15,0x26,0x37,0x48,0x59,0x6a,0,0x11] # B C D E H L (HL) A
        self.f=0xb0; self.sp=0xfffe; self.pc=0x100; self.cycles=0
        self.bank=1; self.rambank=0; self.enabled=False; self.di=False
        self.buttons=set(buttons); self.joy=0x30; self.events=[]
        self.cut=cut; self.ignore=ignore; self.damage=damage; self.attempts=[]
        self.calls=[]; self.minsp=0xffff; self.release_polls=0; self.release_pc=journal_code()[1]['wait_release']
    def read(self,a):
        a &= 0xffff
        if a<0x4000:return self.rom[a]
        if a<0x8000:return self.rom[self.bank*0x4000+a-0x4000]
        if 0xa000<=a<0xc000:return self.sram[a-0xa000] if self.enabled and self.rambank==0 else 0xff
        if a==0xff00:
            # Simulate physical release only after probe reaches its explicit
            # release gate, verifying SRAM was disabled before waiting.
            if self.mem[COMMAND]==1 and not self.enabled and self.buttons and self.pc>=self.release_pc:
                self.release_polls+=1
                if self.release_polls>=5:self.buttons.clear()
            v=15
            for mask,names in ((0x10,['a','b','select','start']),(0x20,['right','left','up','down'])):
                # ROW mapping: P15 low selects buttons, P14 low selects direction.
                if self.joy==mask or self.joy==0:
                    for i,n in enumerate(names):
                        if n in self.buttons:v &= ~(1<<i)
            return 0xc0|self.joy|v
        return self.mem[a]
    def write(self,a,v):
        a &= 0xffff; v &= 255
        if a<0x8000:
            assert self.di and self.pc<0x8000
            assert a in (0x0000,0x2000,0x3000,0x4000),hex(a)
            if a==0:self.enabled=(v&15)==10
            elif a==0x2000:
                assert self.pc<0x4000,'ROM switch from switchable bank'
                self.bank=(self.bank&256)|v
            elif a==0x3000:self.bank=(self.bank&255)|((v&1)<<8)
            else:self.rambank=v&15
            assert 0<=self.bank<4 and self.rambank==0
            self.events.append((a,v,self.bank,self.enabled));return
        if 0xa000<=a<0xc000:
            assert self.enabled and self.rambank==0
            assert 0xa000<=a<0xa000+RECORD_BYTES or 0xb000<=a<0xb000+RECORD_BYTES
            n=len(self.attempts)
            if self.cut==n:raise PowerCut()
            self.attempts.append((a,v))
            if self.ignore!=n:self.sram[a-0xa000]=v^(1 if self.damage==n else 0)
            return
        if a==0xff00:self.joy=v&0x30;return
        assert 0xcf80<=a<0xd000 or 0xdfa0<=a<0xdffe, f'unexpected WRAM/IO write {a:04x}'
        self.mem[a]=v
    def byte(self):v=self.read(self.pc);self.pc=(self.pc+1)&65535;return v
    def word(self):return self.byte()|(self.byte()<<8)
    def pair(self,n):return self.r[2*n]*256+self.r[2*n+1] if n<3 else self.sp
    def setpair(self,n,v):
        v&=65535
        if n==3:self.sp=v
        else:self.r[n*2]=v>>8;self.r[n*2+1]=v&255
    def get(self,n):return self.read(self.pair(2)) if n==6 else self.r[n]
    def put(self,n,v):
        if n==6:self.write(self.pair(2),v)
        else:self.r[n]=v&255
    def push(self,v):
        self.sp=(self.sp-1)&65535;self.write(self.sp,v>>8)
        self.sp=(self.sp-1)&65535;self.write(self.sp,v&255);self.minsp=min(self.minsp,self.sp)
    def pop(self):
        v=self.read(self.sp)|(self.read(self.sp+1)<<8);self.sp=(self.sp+2)&65535;return v
    def cond(self,k):return [not self.f&0x80,bool(self.f&0x80),not self.f&0x10,bool(self.f&0x10)][k]
    def alu(self,k,v):
        a=self.r[7];carry=int(bool(self.f&0x10))
        if k in (0,1):
            c=carry if k==1 else 0;n=a+v+c;self.f=(0x20 if (a&15)+(v&15)+c>15 else 0)|(0x10 if n>255 else 0)
        elif k in (2,3,7):
            c=carry if k==3 else 0;n=a-v-c;self.f=0x40|(0x20 if (a&15)<(v&15)+c else 0)|(0x10 if n<0 else 0)
        else:
            n={4:a&v,5:a^v,6:a|v}[k];self.f=0x20 if k==4 else 0
        if not n&255:self.f|=0x80
        if k!=7:self.r[7]=n&255
    def run(self,max_steps=150000):
        for _ in range(max_steps):
            if self.pc==LEGACY:return
            pc=self.pc;o=self.byte();t=4
            if o==0:pass
            elif o==0xf3:self.di=True
            elif (o&0xcf)==1:self.setpair(o>>4,self.word());t=12
            elif (o&0xcf) in (3,11):
                n=o>>4;self.setpair(n,self.pair(n)+(1 if o&15==3 else -1));t=8
            elif o in (0xc5,0xd5,0xe5,0xf5):
                n=(o>>4)&3;self.push(self.pair(n) if n<3 else self.r[7]*256+self.f);t=16
            elif o in (0xc1,0xd1,0xe1,0xf1):
                n=(o>>4)&3;v=self.pop()
                if n<3:self.setpair(n,v)
                else:self.r[7]=v>>8;self.f=v&0xf0
                t=12
            elif o==0x12:self.write(self.pair(1),self.r[7]);t=8
            elif o==0x1a:self.r[7]=self.read(self.pair(1));t=8
            elif o in (0x22,0x2a):
                h=self.pair(2)
                if o==0x22:self.write(h,self.r[7])
                else:self.r[7]=self.read(h)
                self.setpair(2,h+1);t=8
            elif o==0xfa:self.r[7]=self.read(self.word());t=16
            elif o==0xea:self.write(self.word(),self.r[7]);t=16
            elif o==0xf0:self.r[7]=self.read(0xff00+self.byte());t=12
            elif o==0xe0:self.write(0xff00+self.byte(),self.r[7]);t=12
            elif o in (0xc3,0xc2,0xca,0xd2,0xda):
                addr=self.word();ok=o==0xc3 or self.cond((o-0xc2)//8)
                if ok:self.pc=addr
                t=16 if ok else 12
            elif o==0xcd:
                addr=self.word();self.push(self.pc);self.calls.append((pc,self.bank,addr));self.pc=addr;t=24
            elif o in (0xc9,0xc0,0xc8,0xd0,0xd8):
                ok=o==0xc9 or self.cond((o-0xc0)//8)
                if ok:self.pc=self.pop()
                t=16 if o==0xc9 else (20 if ok else 8)
            elif o==0xcb:
                op=self.byte();x=op>>3;n=op&7;v=self.get(n);assert x in (3,7),hex(op)
                new=(v>>1)|(0x80 if x==3 and self.f&0x10 else 0)
                self.f=(0x80 if not new else 0)|(0x10 if v&1 else 0);self.put(n,new);t=16 if n==6 else 8
            elif 0x40<=o<=0x7f and o!=0x76:
                self.put((o>>3)&7,self.get(o&7));t=8 if 6 in ((o>>3)&7,o&7) else 4
            elif o&0xc7==0x06:self.put((o>>3)&7,self.byte());t=12 if (o>>3)&7==6 else 8
            elif o&0xc7 in (4,5):
                n=(o>>3)&7;old=self.get(n);inc=o&7==4;v=(old+(1 if inc else -1))&255
                self.put(n,v);self.f=(self.f&0x10)|(0x80 if not v else 0)|(0 if inc else 0x40)|(0x20 if (old&15)==(15 if inc else 0) else 0);t=12 if n==6 else 4
            elif 0x80<=o<=0xbf:self.alu((o-0x80)>>3,self.get(o&7));t=8 if o&7==6 else 4
            elif o in (0xc6,0xce,0xd6,0xde,0xe6,0xee,0xf6,0xfe):self.alu((o-0xc6)//8,self.byte());t=8
            elif o==0x2f:self.r[7]^=255;self.f|=0x60
            else:raise AssertionError(f'unsupported opcode {o:02x} at {pc:04x}, bank {self.bank}')
            self.cycles+=t
        raise AssertionError(f'instruction limit at {self.pc:04x}')

def blank(v=0xff):return bytes([v])*SRAM_BYTES
def make_sram(a=None,b=None):
    s=bytearray(blank())
    for i,r in ((0,a),(4096,b)):
        if r is not None:s[i:i+RECORD_BYTES]=r
    return bytes(s)

def mailbox(cpu):
    m=cpu.mem
    assert m[MAIL:MAIL+4]==b'PD13' and m[BANK3]==0xd3
    assert cpu.bank==1 and not cpu.enabled and cpu.rambank==0 and cpu.di and cpu.sp==0xdffe
    assert cpu.joy==0x30
    assert cpu.r==[0x15,0x26,0x37,0x48,0x59,0x6a,0,0x11] and cpu.f==0xb0
    # Check execution in bank 3 and bank 2 and return to untouched bank 1.
    assert [x[1] for x in cpu.calls if x[2]==0x4000]==[3,2]
    assert cpu.read(0x4000)==cpu.rom[0x4000]
    return (m[STATUS],m[SLOT],int.from_bytes(m[SEQ:SEQ+4],'little'))

def verify(rom,base):
    expected,meta=build(base);checks=[];counts={'executions':0,'max_t_cycles':0,'min_stack_address':0xffff}
    def check(name,fn):
        try:detail=fn();checks.append(dict(name=name,status='PASS',detail=detail))
        except Exception:checks.append(dict(name=name,status='FAIL',detail=traceback.format_exc()))
    def execute(s,keys=(),**kwargs):
        c=CPU(rom,s,keys,**kwargs);counts['executions']+=1;c.run()
        counts['max_t_cycles']=max(counts['max_t_cycles'],c.cycles)
        counts['min_stack_address']=min(counts['min_stack_address'],c.minsp)
        return c,mailbox(c)
    def static():
        assert expected==rom and len(rom)==65536 and rom[0x147:0x14a]==bytes([0x1b,1,2])
        assert rom[0x104:0x134]==base[0x104:0x134] and rom[0x143]==0x80
        assert (-sum(rom[0x134:0x14d])-25)&255==rom[0x14d]
        assert (sum(rom)-sum(rom[0x14e:0x150]))&65535==int.from_bytes(rom[0x14e:0x150],'big')
        assert rom[0x4000:0x8000]==base[0x4000:0x8000]
        return meta
    check('Exact reproducible build, legacy bank1, cartridge header and checksums',static)
    def readonly():
        chords=[(),('start',),('start','left'),('start','up'),('start','right'),('select','left'),('select','up'),('select','right'),('a',),('left',),('up',),('down',),('right',),('b',),('select',),('b','select','start'),('b','select','a'),('b','select','left')]
        for s in (blank(),blank(0),make_sram(probe_record(9),probe_record(10))):
            for keys in chords:
                c,m=execute(s,keys);slot,seq=selected(s)
                assert m==(int(bool(slot)),slot,seq),(keys,m)
                assert not c.attempts and c.sram==s
        return {'cold_key_cases':len(chords)*3,'writes':0}
    check('Normal boot and legacy diagnostic chords are read-only',readonly)
    def cycles():
        s=blank();old=0
        for i in range(1,13):
            c,m=execute(s,('b','select'));slot=1 if i%2 else 2
            assert m==(2,slot,i) and selected(c.sram)==(slot,i)
            dest=0 if slot==1 else 4096
            assert c.sram[dest:dest+21]==probe_record(i)
            assert c.attempts[0]==(0xa000+dest+20,0) and c.attempts[-1]==(0xa000+dest+20,MARK)
            assert len(c.attempts)==22
            assert c.sram[4096-dest:4096-dest+4096]==s[4096-dest:4096-dest+4096]
            s=bytes(c.sram)
            r,m=execute(s);assert m==(1,slot,i) and r.sram==s and not r.attempts
        return '12 alternating writes, fresh CPU readbacks, previous slot unchanged each time'
    check('Alternating redundant records and independent cold reads',cycles)
    def crc_and_corruption():
        count=0
        # Every one-bit change in the newer record must fall back.
        for offset in range(RECORD_BYTES):
            for bit in range(8):
                r=bytearray(probe_record(12));r[offset]^=1<<bit
                s=make_sram(probe_record(11),r);c,m=execute(s)
                assert m==(1,1,11) and not c.attempts,(offset,bit,m)
                count+=1
        for r in (bytes(21),bytes([255])*21,b'PDSV'+bytes(17)):
            c,m=execute(make_sram(r,r));assert m==(0,0,0)
        return {'single_bit_corruptions':count,'both_invalid':3}
    check('CRC, magic, version, length, kind, payload and marker reject corruption',crc_and_corruption)
    def sequence():
        rng=random.Random(1300)
        pairs=[(0xffffffff,0),(0,0xffffffff),(0,0),(0,0x80000000),(0x80000000,0),(0x00ffffff,0x01000000),(0x0000ffff,0x00010000)]
        pairs += [(rng.getrandbits(32),rng.getrandbits(32)) for _ in range(128)]
        for a,b in pairs:
            s=make_sram(probe_record(a),probe_record(b));slot,seq=selected(s)
            c,m=execute(s);assert m==(1,slot,seq),(a,b,m,slot,seq)
            w,m=execute(s,('b','select'))
            assert m==(2,3-slot,(seq+1)&0xffffffff),(a,b,m)
        return {'sequence_pairs':len(pairs),'includes_wrap_tie_and_half_range':True}
    check('32-bit sequence ordering including rollover and ambiguous ties',sequence)
    def cuts():
        ncase=0
        for s in (blank(),make_sram(probe_record(5),probe_record(4)),make_sram(probe_record(5),probe_record(6))):
            old=selected(s)
            for n in range(22):
                c=CPU(rom,s,('b','select'),cut=n)
                try:c.run();raise AssertionError('expected simulated interruption')
                except PowerCut:pass
                # Independent reboot, no WRAM/state snapshot.
                r,m=execute(bytes(c.sram));assert m==(int(bool(old[0])),*old),(n,m,old)
                ncase+=1
            c,m=execute(s,('b','select'));r,m2=execute(bytes(c.sram))
            assert m2==(1,m[1],m[2])
        return {'power_cuts_before_each_store':ncase,'post_commit_reboots':3}
    check('Interrupted commit recovers the previous complete checkpoint',cuts)
    def faults():
        s=make_sram(probe_record(7),probe_record(6));count=0
        for fault in ('ignore','damage'):
            for n in range(22):
                c,m=execute(s,('b','select'),**{fault:n})
                assert c.sram[:4096]==s[:4096]
                assert m[0] in (2,3)
                slot,seq=selected(c.sram)
                assert (slot,seq) in ((1,7),(2,8))
                assert m[1:]==(slot,seq)
                if m[0]==2:assert (slot,seq)==(2,8)
                # Faults on bytes already identical may not change the record. No false success.
                count+=1
        for s in (make_sram(b'PDSV'+bytes(17)),make_sram(None,b'PDSV'+bytes(17))):
            c,m=execute(s,('b','select'));assert m[0]==3 and not c.attempts and c.sram==s
        return {'single_store_faults':count,'production_magic_write_refusals':2}
    check('Readback failures never report invalid data as committed; production magic protected',faults)
    return dict(mode='isolated instruction + mapper model (NOT PyBoy)',rom_sha256=sha(rom),checks=checks,metrics={**counts,'min_stack_address':hex(counts['min_stack_address'])},
                limitations=['No PPU, emulator or actual battery-file flush tested here.','Legacy code not executed; only verified unchanged.','Probe records contain synthetic BANK payload, not game data.','Power-cut tests model individual SRAM writes, not filesystem or physical voltage behavior.'])

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--rom-dir',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    r=verify((a.rom_dir/'PocketDungeon-Test013-A.gbc').read_bytes(),(a.rom_dir/'PocketDungeon-Test012.4f.1.gbc').read_bytes())
    a.output.mkdir(parents=True,exist_ok=True);(a.output/'report.json').write_text(json.dumps(r,indent=2)+'\n')
    summary={s:sum(c['status']==s for c in r['checks']) for s in ('PASS','FAIL')}
    lines=['# Test013-A — isolated routine verification',str(summary),'']+[f"- {c['status']}: {c['name']}" for c in r['checks']]+['','## Limitations']+['- '+x for x in r['limitations']]
    (a.output/'report.md').write_text('\n'.join(lines)+'\n')
    for c in r['checks']:print(c['status'],c['name'],c['detail'] if c['status']=='FAIL' else '')
    print(r['metrics']);return int(summary['FAIL']>0)
if __name__=='__main__':raise SystemExit(main())
