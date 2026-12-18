#!/usr/bin/env python3
"""Test014-A exact baseline patch; standard library, original graphics unchanged."""
import argparse, hashlib, json
from pathlib import Path
BASE_SHA = "5a95788562e7df1ba45b48c4d4e42c9823decde786902be3b9c84cab74833d25"
def sha(b): return hashlib.sha256(b).hexdigest()
def word(v): return v.to_bytes(2, "little")
class Asm:
    def __init__(self,base):self.base=base;self.code=bytearray();self.labels={};self.fix=[]
    def e(self,*b):self.code.extend(b)
    def label(self,n):assert n not in self.labels;self.labels[n]=self.base+len(self.code)
    def at(self,op,addr):self.e(op,*word(addr))
    def j(self,op,n):self.fix.append((len(self.code)+1,n));self.e(op,0,0)
    def call(self,n):self.j(0xcd,n)
    def load(self,addr):self.at(0xfa,addr)
    def store(self,addr):self.at(0xea,addr)
    def val(self,addr,v):self.e(0x3e,v);self.store(addr)
    def hl(self,addr):self.at(0x21,addr)
    def de(self,addr):self.at(0x11,addr)
    def finish(self):
        for i,n in self.fix:self.code[i:i+2]=word(self.labels[n])
        return bytes(self.code)
# Original 5x7 lettering, one tile per menu glyph.
FONT={
'A':'01110 10001 10001 11111 10001 10001 10001','B':'11110 10001 10001 11110 10001 10001 11110','C':'01111 10000 10000 10000 10000 10000 01111','D':'11110 10001 10001 10001 10001 10001 11110','E':'11111 10000 10000 11110 10000 10000 11111','F':'11111 10000 10000 11110 10000 10000 10000','G':'01111 10000 10000 10111 10001 10001 01111','H':'10001 10001 10001 11111 10001 10001 10001','I':'111 010 010 010 010 010 111','J':'00111 00010 00010 00010 10010 10010 01100','K':'10001 10010 10100 11000 10100 10010 10001','L':'10000 10000 10000 10000 10000 10000 11111','M':'10001 11011 10101 10101 10001 10001 10001','N':'10001 11001 10101 10011 10001 10001 10001','O':'01110 10001 10001 10001 10001 10001 01110','P':'11110 10001 10001 11110 10000 10000 10000','Q':'01110 10001 10001 10001 10101 10010 01101','R':'11110 10001 10001 11110 10100 10010 10001','S':'01111 10000 10000 01110 00001 00001 11110','T':'11111 00100 00100 00100 00100 00100 00100','U':'10001 10001 10001 10001 10001 10001 01110','V':'10001 10001 10001 10001 10001 01010 00100','W':'10001 10001 10001 10101 10101 11011 10001','X':'10001 10001 01010 00100 01010 10001 10001','Y':'10001 10001 01010 00100 00100 00100 00100','Z':'11111 00001 00010 00100 01000 10000 11111','?':'01110 10001 00001 00010 00100 00000 00100','/':'00001 00010 00010 00100 01000 01000 10000','-':'00000 00000 00000 11111 00000 00000 00000'}

# Scratch uses the five unused bytes at the end of C's cold-cleared mailbox.
# Additional pause-only scratch lies between the old diagnostic buffers; the
# production journal does not use these addresses.
ACTIVE, SEL, DIALOG, REASON, NOTICE = range(0xcf5b,0xcf60)
OLDLCD, OLDX, OLDY, OLDVBK, LATCH, DIR, BTN, BGPI, PALLO, PALHI, RESERVED = range(0xcfb5,0xcfc0)
MODE=0xcf40; HELD=0xcf42; RESULT=0xcf45; SEQ=0xcf68
# SEQ in original title buffer starts at MAIL+8; unchanged by this patch.
FONT['&']='01100 10010 10100 01000 10101 10010 01101'
FONT['>']='10000 01000 00100 00010 00100 01000 10000'
FONT['!']='00100 00100 00100 00100 00100 00000 00100'

def graphics():
    tiles=[bytes(16)]; indices={}
    for color in (1,2):
        for ch,rows in FONT.items():
            raw=bytearray()
            for row in rows.split()+['0']:
                bits=sum((int(v)<< (6-i)) for i,v in enumerate(row))
                raw.extend((bits if color&1 else 0,bits if color&2 else 0))
            assert len(raw)==16
            indices[ch,color]=len(tiles);tiles.append(bytes(raw))
    assert len(tiles)<128
    def row(s='',color=1,x=None):
        assert len(s)<=20,s
        if x is None:x=(20-len(s))//2
        r=[0]*20
        for i,c in enumerate(s):
            if c!=' ':r[x+i]=indices[c,color]
        return bytes(r)
    def menu(reason,sel):
        r=[row() for _ in range(18)]
        r[1]=row('PAUSED',2);r[2]=row('----------------',2)
        r[4]=row(['DUNGEON CHECKPOINT','BOSS ENCOUNTER','ATTACK IN PROGRESS','DIAGNOSTIC RUN'][reason],2)
        for i,t in enumerate(['RESUME','SAVE','SAVE & QUIT','RETURN TO TITLE']):
            # Arrow is bright even when a save command is unavailable.
            r[6+i*2]=row(('>' if i==sel else ' ' )+' '+t,2 if i==sel or (reason and i in (1,2)) else 1,1)
        r[14]=row(['','BOSS SAVE LOCKED','FINISH ATTACK FIRST','SAVES DISABLED'][reason],2)
        r[16]=row('A SELECT  B BACK')
        r[17]=row('UP/DOWN  START BACK',2)
        return b''.join(r)
    def confirm(boss,sel):
        r=[row() for _ in range(18)]
        r[1]=row('RETURN TO TITLE',2);r[2]=row('----------------',2)
        r[5]=row('LEAVE BOSS FIGHT?' if boss else 'QUIT WITHOUT SAVING?',2)
        r[7]=row('UNSAVED PROGRESS')
        r[8]=row('WILL BE LOST')
        r[10]=row('> NO' if not sel else '  NO',2 if not sel else 1,5)
        r[12]=row('> YES' if sel else '  YES',2 if sel else 1,5)
        r[16]=row('A SELECT  B CANCEL')
        return b''.join(r)
    return b''.join(tiles),[menu(reason,sel) for reason in range(4) for sel in range(4)]+[confirm(boss,sel) for boss in range(2) for sel in range(2)], [row(s,2) for s in ['','GAME SAVED','SAVE FAILED','SAVE UNAVAILABLE']]

def bank3():
    tiles,maps,notices=graphics()
    a=Asm(0x4100)
    a.label('pause')
    # Preserve live LCD registers. Gameplay always uses unsigned tile area
    # and primary BG map. Private signed tiles and secondary map are dormant.
    for reg,dst in [(0x40,OLDLCD),(0x42,OLDY),(0x43,OLDX),(0x4f,OLDVBK)]:
        a.e(0xf0,reg);a.store(dst)
    a.val(ACTIVE,1);a.e(0xaf);a.store(SEL);a.store(DIALOG);a.store(NOTICE);a.store(REASON)
    a.load(0xc05f);a.e(0xb7);a.j(0xc2,'boss')
    a.load(0xc055);a.e(0xfe,8);a.j(0xd2,'boss')
    a.load(MODE);a.e(0xfe,1);a.j(0xc2,'diagnostic')
    a.load(0xc007);a.e(0xb7);a.j(0xca,'prepare')
    a.val(REASON,2);a.j(0xc3,'prepare')
    a.label('boss');a.val(REASON,1);a.j(0xc3,'prepare')
    a.label('diagnostic');a.val(REASON,3)
    a.label('prepare');a.call('vblank')
    a.e(0xaf,0xe0,0x40,0xe0,0x42,0xe0,0x43,0xe0,0x4f)
    a.j(0x21,'tiles');a.de(0x9000);a.at(0x01,len(tiles));a.call('copy16')
    # HUD palette 7 deliberately hides color 1 during gameplay. Temporarily
    # make it white for pause text; restore the exact two bytes and index.
    a.e(0xf0,0x68);a.store(BGPI)
    for index,dst in [(58,PALLO),(59,PALHI)]:
        a.e(0x3e,index,0xe0,0x68,0xf0,0x69);a.store(dst)
    a.e(0x3e,0xba,0xe0,0x68,0x3e,0xff,0xe0,0x69,0x3e,0x7f,0xe0,0x69)
    # Populate attributes of private map only.
    a.e(0x3e,1,0xe0,0x4f);a.hl(0x9c00);a.at(0x01,576)
    a.label('attrs');a.e(0x3e,7,0x22,0x0b,0x78,0xb1);a.j(0xc2,'attrs')
    a.e(0xaf,0xe0,0x4f);a.call('map_ptr');a.de(0x9c00);a.e(0x06,18)
    a.label('initial_rows');a.e(0xc5);a.call('rowcopy');a.e(0xc1,0x05);a.j(0xc2,'initial_rows')
    a.e(0x3e,0x89,0xe0,0x40)
    a.val(LATCH,1)
    a.label('loop');a.call('vblank');a.call('keys')
    a.load(DIR);a.e(0x47);a.load(BTN);a.e(0xb0);a.j(0xc2,'pressed')
    a.e(0xaf);a.store(LATCH);a.j(0xc3,'loop')
    a.label('pressed');a.load(LATCH);a.e(0xb7);a.j(0xc2,'loop')
    a.val(LATCH,1)
    a.load(DIALOG);a.e(0xb7);a.j(0xc2,'confirm_input')
    a.load(BTN);a.e(0xb7);a.j(0xc2,'menu_button')
    a.load(DIR);a.e(0xfe,4);a.j(0xca,'up')
    a.e(0xfe,8);a.j(0xca,'down');a.j(0xc3,'loop')
    a.label('up');a.load(SEL);a.e(0x3d,0xe6,3);a.j(0xc3,'select')
    a.label('down');a.load(SEL);a.e(0x3c,0xe6,3)
    a.label('select');a.store(SEL);a.j(0xc3,'redraw')
    a.label('menu_button');a.load(DIR);a.e(0xb7);a.j(0xc2,'loop')
    a.load(BTN);a.e(0xfe,2);a.j(0xca,'resume')
    a.e(0xfe,8);a.j(0xca,'resume')
    a.e(0xfe,1);a.j(0xc2,'loop')
    a.load(SEL);a.e(0xb7);a.j(0xca,'resume')
    a.e(0xfe,3);a.j(0xca,'confirm')
    a.load(REASON);a.e(0xb7);a.j(0xc2,'unavailable')
    # Save bridge restores bank3 before returning. The gameplay model remains
    # paused; original save codes synchronize active actors and commit SRAM.
    a.at(0xcd,0x3fdf)
    a.load(RESULT);a.e(0xfe,1);a.j(0xc2,'failed')
    a.val(NOTICE,1);a.load(SEL);a.e(0xfe,2);a.j(0xca,'quit')
    a.j(0xc3,'redraw')
    a.label('failed');a.val(NOTICE,2);a.j(0xc3,'redraw')
    a.label('unavailable');a.val(NOTICE,3);a.j(0xc3,'redraw')
    a.label('confirm');a.val(DIALOG,1);a.e(0xaf);a.store(SEL);a.store(NOTICE);a.j(0xc3,'redraw')
    a.label('confirm_input');a.load(BTN);a.e(0xb7);a.j(0xc2,'confirm_button')
    a.load(DIR);a.e(0xfe,4);a.j(0xca,'toggle')
    a.e(0xfe,8);a.j(0xca,'toggle')
    a.e(0xfe,2);a.j(0xca,'toggle')
    a.e(0xfe,1);a.j(0xc2,'loop')
    a.label('toggle');a.load(SEL);a.e(0xee,1);a.j(0xc3,'select')
    a.label('confirm_button');a.load(DIR);a.e(0xb7);a.j(0xc2,'loop')
    a.load(BTN);a.e(0xfe,2);a.j(0xca,'cancel')
    a.e(0xfe,8);a.j(0xca,'cancel')
    a.e(0xfe,1);a.j(0xc2,'loop')
    a.load(SEL);a.e(0xb7);a.j(0xc2,'quit')
    a.label('cancel');a.e(0xaf);a.store(DIALOG);a.val(SEL,3);a.j(0xc3,'redraw')
    a.label('redraw');a.call('draw_live');a.j(0xc3,'loop')
    a.label('resume');a.call('release')
    a.call('vblank');a.e(0x3e,0xba,0xe0,0x68);a.load(PALLO);a.e(0xe0,0x69);a.load(PALHI);a.e(0xe0,0x69);a.load(BGPI);a.e(0xe0,0x68)
    a.load(OLDY);a.e(0xe0,0x42);a.load(OLDX);a.e(0xe0,0x43)
    a.load(OLDVBK);a.e(0xe0,0x4f);a.load(OLDLCD);a.e(0xe0,0x40)
    a.e(0xaf);a.store(ACTIVE);a.e(0xc9)
    a.label('quit');a.call('release');a.e(0xaf);a.store(ACTIVE);a.e(0x3e,1,0xc9)
    a.label('release');a.call('vblank');a.call('keys');a.load(DIR);a.e(0x47);a.load(BTN);a.e(0xb0);a.j(0xc2,'release');a.e(0xc9)
    a.label('keys')
    for row,dest in [(0x20,DIR),(0x10,BTN)]:
        a.e(0x3e,row,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,15);a.store(dest)
    a.e(0x3e,0x30,0xe0,0,0xc9)
    a.label('vblank')
    a.label('vblank_leave');a.e(0xf0,0x44,0xfe,144);a.j(0xd2,'vblank_leave')
    a.label('vblank_enter');a.e(0xf0,0x44,0xfe,144);a.j(0xda,'vblank_enter');a.e(0xc9)
    a.label('copy16');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy16');a.e(0xc9)
    a.label('rowcopy');a.e(0x06,20)
    a.label('rowbyte');a.e(0x2a,0x12,0x13,0x05);a.j(0xc2,'rowbyte')
    # DE next row (+12), preserve HL and B.
    a.e(0x7b,0xc6,12,0x5f,0x7a,0xce,0,0x57,0xc9)
    a.label('map_ptr');a.load(DIALOG);a.e(0xb7);a.j(0xc2,'confirm_map')
    a.load(REASON);a.e(0x87,0x87,0x47);a.load(SEL);a.e(0x80);a.j(0xc3,'map_index')
    a.label('confirm_map');a.load(REASON);a.e(0xfe,1,0x3e,16);a.j(0xc2,'confirm_offset');a.e(0x3e,18)
    a.label('confirm_offset');a.e(0x47);a.load(SEL);a.e(0x80)
    a.label('map_index');a.j(0x21,'maps');a.e(0xb7,0xc8);a.de(360);a.e(0x47)
    a.label('map_add');a.e(0x19,0x05);a.j(0xc2,'map_add');a.e(0xc9)
    a.label('draw_live');a.call('map_ptr');a.de(0x9c00);a.e(0x06,6)
    a.label('row_group');a.e(0xc5);a.call('vblank')
    for _ in range(3):a.call('rowcopy')
    a.e(0xc1,0x05);a.j(0xc2,'row_group')
    a.load(NOTICE);a.e(0xb7,0xc8,0x47);a.j(0x21,'notices');a.de(20)
    a.label('notice_add');a.e(0x19,0x05);a.j(0xc2,'notice_add')
    a.call('vblank');a.de(0x9de0);a.call('rowcopy');a.e(0xc9)
    a.label('tiles');a.code.extend(tiles)
    a.label('maps');a.code.extend(b''.join(maps))
    a.label('notices');a.code.extend(b''.join(notices))
    return a.finish(),a.labels,len(tiles)//16

def fixed_gate():
    a=Asm(0x780)
    a.e(0x3e,0x10,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,15,0x47,0x3e,0x30,0xe0,0,0xcb,0x58)
    a.j(0xc2,'start_down');a.e(0xaf);a.store(HELD);a.at(0xc3,0x800)
    a.label('start_down');a.load(HELD);a.e(0xb7);a.at(0xc2,0x800)
    a.val(HELD,1);a.e(0x78,0xfe,8);a.at(0xc2,0x800)
    # Do not intercept START at the terminal boundary or during a menu.
    a.load(0xc002);a.e(0xb7);a.at(0xca,0x800)
    a.load(0xc054);a.e(0xb7);a.at(0xc2,0x800)
    a.load(0xc05f);a.e(0xb7);a.j(0xca,'lcd')
    a.load(0xc012);a.e(0xb7);a.at(0xca,0x800)
    a.label('lcd');a.e(0xf0,0x40,0xfe,0x93);a.at(0xc2,0x800);a.at(0xc3,0x3fc0)
    return a.finish(),a.labels

def fixed_bridge():
    a=Asm(0x3fc0)
    a.e(0xf3);a.val(0x2000,3);a.at(0xcd,0x4100)
    a.e(0xb7);a.at(0xc2,0x3f80) # title, cold entry resets stack only after release
    a.val(0x2000,1);a.at(0xc3,0x800)
    assert a.base+len(a.code)<=0x3fdf
    a.code.extend(bytes(0x3fdf-a.base-len(a.code)))
    a.label('save_bridge');a.val(0x2000,1);a.at(0xcd,0x6a3f);a.e(0x3e,1);a.at(0xcd,0x7e8);a.val(0x2000,3);a.e(0xc9)
    assert a.base+len(a.code)<=0x4000
    return a.finish(),a.labels

def fixed_init():
    # On terminal restart suppress START only if physically held, not on a
    # freshly displayed dungeon after normal title confirmation/release.
    a=Asm(0x3f65);a.at(0xcd,0x75d)
    a.e(0x3e,0x10,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,8);a.store(HELD)
    a.e(0x3e,0x30,0xe0,0,0xc9)
    assert a.base+len(a.code)<=0x3f80
    return a.finish()

def build(base):
    assert len(base)==65536 and sha(base)==BASE_SHA,'requires exact stable Test013'
    b=bytearray(base);regions={}
    def insert(at,raw,name,old=None):
        old=bytes(len(raw)) if old is None else old
        assert len(old)==len(raw) and b[at:at+len(raw)]==old,(name,hex(at))
        b[at:at+len(raw)]=raw;regions[name]=[at,at+len(raw)]
    gate,gate_syms=fixed_gate();assert len(gate)<=0x68
    insert(0x780,gate+bytes(0x68-len(gate)),'start_pause_hook',base[0x780:0x7e8])
    bridge,bridge_syms=fixed_bridge();insert(0x3fc0,bridge,'fixed_bank_bridge')
    insert(0x3f65,fixed_init(),'init_release_guard')
    insert(0x3266,bytes([0xcd])+word(0x3f65),'new_run_release_guard',bytes.fromhex('cd5d07'))
    body,symbols,tile_count=bank3()
    assert len(body)<=0x3f00,(len(body))
    insert(0xc100,body,'pause_bank3')
    insert(0x134,b'POCKETDUNGEON14','title_header',base[0x134:0x143])
    b[0x14d]=(-sum(b[0x134:0x14d])-25)&255
    b[0x14e:0x150]=bytes(2);b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
    regions['checksums']=[0x14d,0x150]
    meta=dict(build='Test014-A',base_sha256=BASE_SHA,sha256=sha(b),rom_bytes=len(b),sram_bytes=8192,
        regions=regions,bank3_bytes=len(body),pause_tiles=tile_count,pause_symbols=symbols,fixed_symbols=gate_syms|bridge_syms,
        pause_wram={'active':ACTIVE,'selection':SEL,'dialog':DIALOG,'reason':REASON,'notice':NOTICE},
        save_compatibility='Unchanged PDSV v1, 268-byte payload, 285-byte record, original engine and offsets',
        limitations=['Save disabled in boss fights, diagnostic mode and active sword attack; finish attack before saving.','Return to title always asks for discard confirmation.','No autosave policy changes.'])
    return bytes(b),meta

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    b,m=build(a.base.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(b);a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['sha256'],m['bank3_bytes'],m['pause_tiles'])
if __name__=='__main__': main()
