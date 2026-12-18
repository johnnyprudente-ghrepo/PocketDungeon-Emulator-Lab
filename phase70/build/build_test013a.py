#!/usr/bin/env python3
"""Build Test013-A, a cold-boot cartridge persistence probe, NOT a game save release.
Pure Python; only the pinned 4f.1 base is accepted. All addresses are LR35902.
"""
import argparse, hashlib, json, zlib
from pathlib import Path

BASE_SHA = 'c07abdf152004ea4b144541337fab688f261aea4065d82d1ca873ea66e657b45'
ENTRY, LEGACY, TRAMP = 0x101, 0x0BC0, 0x3F80
MAIL, STATUS, SLOT, SEQ = 0xCF80, 0xCF84, 0xCF85, 0xCF86
VA, VB, BANK3, TARGET, JOYP, COMMAND = range(0xCF8A, 0xCF90)
CRC, BUF_A, BUF_B, NEW = 0xCF90, 0xCFA0, 0xCFC0, 0xCFE0
PREFIX = b'PDPB\x01\x04\x00\xd1'  # probe magic, version, payload length, kind
PAYLOAD = b'BANK'
MARK = 0xA5
RECORD_BYTES = 21
SRAM_BYTES = 8192

def sha(data): return hashlib.sha256(data).hexdigest()
def word(addr): return addr.to_bytes(2, 'little')
def probe_record(seq):
    body = PREFIX + (seq & 0xffffffff).to_bytes(4, 'little') + PAYLOAD
    return body + zlib.crc32(body).to_bytes(4, 'little') + bytes([MARK])

def decode_probe(raw):
    if len(raw) != RECORD_BYTES or raw[:8] != PREFIX or raw[12:16] != PAYLOAD or raw[20] != MARK:
        return None
    if zlib.crc32(raw[:16]) != int.from_bytes(raw[16:20], 'little'):
        return None
    return int.from_bytes(raw[8:12], 'little')

def selected(sram):
    assert len(sram) == SRAM_BYTES
    a, b = (decode_probe(sram[i:i+RECORD_BYTES]) for i in (0, 4096))
    if a is None: return (0, 0) if b is None else (2, b)
    if b is None: return 1, a
    return (2, b) if 0 < ((b-a) & 0xffffffff) < 0x80000000 else (1, a)

class Asm:
    def __init__(self, base): self.base=base; self.code=bytearray(); self.labels={}; self.fix=[]
    def e(self,*b): self.code.extend(b)
    def label(self,n):
        assert n not in self.labels; self.labels[n]=self.base+len(self.code)
    def at(self,op,addr): self.e(op,*word(addr))
    def j(self,op,label):
        self.fix.append((len(self.code)+1,label)); self.e(op,0,0)
    def call(self,n): self.j(0xcd,n)
    def load(self,addr): self.at(0xfa,addr)
    def store(self,addr): self.at(0xea,addr)
    def val(self,addr,v): self.e(0x3e,v); self.store(addr)
    def hl(self,addr): self.at(0x21,addr)
    def de(self,addr): self.at(0x11,addr)
    def finish(self):
        for at,n in self.fix: self.code[at:at+2]=word(self.labels[n])
        return bytes(self.code)

def trampoline():
    a=Asm(TRAMP)
    a.e(0xf3); a.at(0x31,0xdffe)   # DI, known stack; legacy entry resets SP again
    a.e(0xf5,0xc5,0xd5,0xe5)      # preserve boot register pairs
    a.e(0xaf); a.store(0x0000); a.store(0x3000); a.store(0x4000)
    a.val(0x2000,3); a.at(0xcd,0x4000); a.store(BANK3)
    a.val(0x2000,2); a.at(0xcd,0x4000)
    a.e(0xaf); a.store(0x0000); a.store(0x3000); a.store(0x4000)
    a.val(0x2000,1)
    a.e(0xe1,0xd1,0xc1,0xf1); a.at(0xc3,LEGACY)
    return a.finish()

def journal_code():
    a=Asm(0x4000)
    # Read cold input, only exact B+SELECT, with no direction, requests a write.
    # Read JOYP twice after selecting each row; restore original selection.
    a.label('probe')
    a.e(0xf0,0x00,0xe6,0x30); a.store(JOYP)
    a.e(0xaf); a.store(COMMAND); a.store(STATUS)
    a.e(0x3e,0x10,0xe0,0x00,0xf0,0x00,0xf0,0x00,0xe6,0x0f,0xfe,0x09)
    a.j(0xc2,'read_slots') # B=bit1, SELECT=bit2, active low
    a.e(0x3e,0x20,0xe0,0x00,0xf0,0x00,0xf0,0x00,0xe6,0x0f,0xfe,0x0f)
    a.j(0xc2,'read_slots')
    a.val(COMMAND,1)
    a.label('read_slots'); a.e(0xaf); a.store(0x4000); a.val(0x0000,0x0a)
    a.call('scan')
    a.load(SLOT); a.e(0xb7); a.j(0xca,'maybe_write')
    a.val(STATUS,1)
    a.label('maybe_write'); a.load(COMMAND); a.e(0xb7); a.j(0xca,'done')
    # Never write over a production-format save, even if the user reuses a RAM file.
    for tag,buf in [('a',BUF_A),('b',BUF_B)]:
        for i,v in enumerate(b'PDSV'):
            a.load(buf+i); a.e(0xfe,v); a.j(0xc2,'not_production_'+tag)
        a.val(STATUS,3); a.j(0xc3,'done')
        a.label('not_production_'+tag)
    a.call('write_probe')
    a.label('done')
    a.e(0xaf); a.store(0x0000)
    # Only the NEW probe chord requires release. Never forward its held B/SELECT
    # into the legacy shop/inventory or reinterpret it as a legacy diagnostic.
    a.load(COMMAND); a.e(0xb7); a.j(0xca,'restore_joy')
    a.label('wait_release')
    a.e(0x3e,0x10,0xe0,0x00,0xf0,0x00,0xf0,0x00,0xe6,0x0f,0xfe,0x0f)
    a.j(0xc2,'wait_release')
    a.e(0x3e,0x20,0xe0,0x00,0xf0,0x00,0xf0,0x00,0xe6,0x0f,0xfe,0x0f)
    a.j(0xc2,'wait_release')
    a.label('restore_joy'); a.load(JOYP); a.e(0xe0,0x00)
    # Publish marker only after operation has finished. Scratch is for test observability.
    for i,v in enumerate(b'PD13'): a.val(MAIL+i,v)
    a.e(0xc9)

    # Scan slot A and B into separate WRAM buffers and validate.
    a.label('scan')
    for tag,sram,buf,flag in [('a',0xa000,BUF_A,VA),('b',0xb000,BUF_B,VB)]:
        a.hl(sram); a.de(buf); a.e(0x06,RECORD_BYTES); a.call('copy')
        a.call('valid_'+tag); a.store(flag)
    a.e(0xaf); a.store(SLOT)
    for i in range(4): a.store(SEQ+i)
    a.load(VA); a.e(0xb7); a.j(0xca,'only_b')
    a.load(VB); a.e(0xb7); a.j(0xca,'select_a')
    # B-A modulo 2^32. Carry is propagated by SBC; INC HL/DE don't alter flags.
    # Prefer A on ties or ambiguous half-range difference.
    a.hl(BUF_A+8); a.de(BUF_B+8)
    a.e(0x1a,0x96,0x4f,0x23,0x13) # sub (hl); ld c,a
    for i in range(3):
        a.e(0x1a,0x9e,0x23,0x13) # SBC A,(HL); preserve A and flags
        # OR for zero detection would clobber carry; accumulate after subtraction below.
        # Store each result in consecutive CRC scratch bytes with flags unchanged.
        a.store(CRC+i+1)
    a.e(0x79); a.store(CRC)
    a.load(CRC+3); a.e(0xe6,0x80); a.j(0xc2,'select_a')
    a.hl(CRC); a.e(0x2a,0xb6,0x23,0xb6,0x23,0xb6); a.j(0xca,'select_a')
    a.j(0xc3,'select_b')
    a.label('only_b'); a.load(VB); a.e(0xb7,0xc8)
    a.label('select_b'); a.val(SLOT,2); a.hl(BUF_B+8); a.j(0xc3,'copy_seq')
    a.label('select_a'); a.val(SLOT,1); a.hl(BUF_A+8)
    a.label('copy_seq'); a.de(SEQ); a.e(0x06,4); a.call('copy'); a.e(0xc9)

    # Validator: verify fixed magic/version/length/kind, sample payload, marker, CRC.
    for tag,buf in [('a',BUF_A),('b',BUF_B)]:
        a.label('valid_'+tag)
        for i,v in list(enumerate(PREFIX))+[(12+i,v) for i,v in enumerate(PAYLOAD)]+[(20,MARK)]:
            a.load(buf+i); a.e(0xfe,v); a.j(0xc2,'invalid')
        a.de(buf); a.e(0x06,16); a.call('crc32')
        a.hl(CRC); a.de(buf+16); a.e(0x06,4); a.call('equal')
        a.j(0xc2,'invalid'); a.e(0x3e,1,0xc9)
    a.label('invalid'); a.e(0xaf,0xc9)

    a.label('write_probe')
    a.load(SLOT); a.e(0xfe,1,0x3e,0xa0); a.j(0xc2,'target_ready')
    a.e(0x3e,0xb0)
    a.label('target_ready'); a.store(TARGET)
    # Sequence = last accepted +1; wraps modulo 32 bits. Initial sequence 1.
    for i,v in enumerate(PREFIX): a.val(NEW+i,v)
    a.hl(SEQ); a.de(NEW+8); a.e(0x06,4); a.call('copy')
    for i in range(4):
        a.load(NEW+8+i); a.e(0x3c); a.store(NEW+8+i)
        a.j(0xc2,'incremented')
    a.label('incremented')
    for i,v in enumerate(PAYLOAD): a.val(NEW+12+i,v)
    a.de(NEW); a.e(0x06,16); a.call('crc32')
    a.hl(CRC); a.de(NEW+16); a.e(0x06,4); a.call('copy')
    a.val(NEW+20,MARK)
    # Invalidate the inactive record FIRST and verify the marker is clear.
    a.load(TARGET); a.e(0x57,0x1e,20,0xaf,0x12,0x1a,0xb7)
    a.j(0xc2,'write_fail')
    # Write all 20 body/CRC bytes then verify their exact readback.
    a.load(TARGET); a.e(0x57,0x1e,0); a.hl(NEW); a.e(0x06,20); a.call('copy')
    a.load(TARGET); a.e(0x57,0x1e,0); a.hl(NEW); a.e(0x06,20); a.call('equal')
    a.j(0xc2,'write_fail')
    # Commit marker LAST. Compare full record then rescan from cartridge.
    a.load(TARGET); a.e(0x57,0x1e,20,0x3e,MARK,0x12)
    a.load(TARGET); a.e(0x57,0x1e,0); a.hl(NEW); a.e(0x06,RECORD_BYTES); a.call('equal')
    a.j(0xc2,'write_fail')
    a.call('scan')
    a.hl(NEW+8); a.de(SEQ); a.e(0x06,4); a.call('equal')
    a.j(0xc2,'write_fail')
    a.load(TARGET); a.e(0xfe,0xb0,0x3e,1); a.j(0xc2,'check_selected')
    a.e(0x3c)
    a.label('check_selected'); a.hl(SLOT); a.e(0xbe); a.j(0xc2,'write_fail')
    a.val(STATUS,2); a.e(0xc9)
    a.label('write_fail'); a.call('scan'); a.val(STATUS,3); a.e(0xc9)

    # Copy B bytes from HL to DE.
    a.label('copy'); a.e(0x2a,0x12,0x13,0x05); a.j(0xc2,'copy'); a.e(0xc9)
    # Compare B bytes HL and DE; return Z if exact match; early return NZ on mismatch.
    a.label('equal'); a.e(0x1a,0xbe,0xc0,0x23,0x13,0x05); a.j(0xc2,'equal'); a.e(0xc9)

    # CRC32 IEEE reflected (0xEDB88320), DE source, B length >0; scratch result LE.
    a.label('crc32')
    a.hl(CRC); a.e(0x3e,0xff,0x22,0x22,0x22,0x77)
    a.label('crc_byte'); a.hl(CRC); a.e(0x1a,0x13,0xae,0x77,0x0e,8)
    a.label('crc_bit'); a.hl(CRC+3); a.e(0xcb,0x3e,0x2b,0xcb,0x1e,0x2b,0xcb,0x1e,0x2b,0xcb,0x1e)
    a.j(0xd2,'crc_no_poly')
    for i,v in enumerate((0x20,0x83,0xb8,0xed)):
        a.e(0x7e,0xee,v,0x77)
        if i<3: a.e(0x23)
    a.label('crc_no_poly'); a.e(0x0d); a.j(0xc2,'crc_bit')
    a.e(0x05); a.j(0xc2,'crc_byte')
    a.hl(CRC)
    for i in range(4):
        a.e(0x7e,0x2f,0x22)
    a.e(0xc9)
    return a.finish(),a.labels

def build(base):
    if len(base)!=32768 or sha(base)!=BASE_SHA: raise ValueError('Wrong frozen Test012.4f.1 baseline')
    b=bytearray(base)+bytearray(32768); regions={}
    def patch(at,data,expected,name):
        assert len(data)==len(expected) and b[at:at+len(data)]==expected,(name,hex(at))
        b[at:at+len(data)]=data; regions[name]=[at,at+len(data)]
    assert base[0x100:0x104]==bytes.fromhex('00c3c00b') and base[LEGACY:LEGACY+6]==bytes.fromhex('afe0f1c35001')
    assert base[0x147:0x14a]==b'\0\0\0'
    code,sy=journal_code(); tr=trampoline()
    assert TRAMP+len(tr)<=0x4000 and len(code)<0x4000
    patch(ENTRY,b'\xc3'+word(TRAMP),base[ENTRY:ENTRY+3],'cold_entry_only')
    patch(TRAMP,tr,bytes(len(tr)),'fixed_bank_trampoline')
    patch(0x8000,code,bytes(len(code)),'bank2_probe_journal')
    patch(0xc000,bytes.fromhex('3ed3c9'),bytes(3),'bank3_return_probe')
    patch(0x134,b'POCKET 013-A   ',base[0x134:0x143],'title_header')
    patch(0x147,bytes([0x1b,0x01,0x02]),bytes(3),'mbc5_battery_ram_header')
    b[0x14d]=(-sum(b[0x134:0x14d])-25)&255
    b[0x14e:0x150]=b'\0\0'; b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
    regions['checksums']=[0x14d,0x150]
    assert len(b)==65536 and b[0x4000:0x8000]==base[0x4000:0x8000]
    assert all(x==y or any(l<=i<r for l,r in regions.values()) for i,(x,y) in enumerate(zip(base,b)))
    m=dict(build='Test013-A cartridge persistence prototype',base_sha256=BASE_SHA,sha256=sha(b),rom_bytes=len(b),
           cartridge_type='MBC5+RAM+BATTERY',header={'0143':0x80,'0147':0x1b,'0148':1,'0149':2},
           sram_bytes=SRAM_BYTES,rom_banks=4,legacy_bank1_exact=True,regions=regions,
           altered_legacy_bytes=sum(x!=y for x,y in zip(base,b)),symbols_cpu={'trampoline':TRAMP,**sy},
           probe={'magic':'PDPB','mailbox':hex(MAIL),'status':hex(STATUS),'slot':hex(SLOT),'sequence':hex(SEQ),
                  'bank3_signature':hex(BANK3),'record_bytes':RECORD_BYTES,'slot_offsets':[0,4096],
                  'command':'exact B+SELECT held at cold boot, no other keys','status_values':{'0':'no valid record','1':'valid read','2':'write verified','3':'write failed'}},
           scope='cold boot banking and synthetic journal only; no gameplay saves, title menu, continue or SRAM writes during legacy gameplay')
    return bytes(b),m

def main():
    p=argparse.ArgumentParser(); p.add_argument('--base',type=Path,required=True); p.add_argument('--output',type=Path,required=True); args=p.parse_args()
    rom,m=build(args.base.read_bytes()); args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_bytes(rom)
    args.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n'); print(json.dumps(m,indent=2))
if __name__=='__main__': main()
