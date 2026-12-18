#!/usr/bin/env python3
"""Reproducible Test013-C gameplay checkpoint and Continue patch. Requires exact Test013-B."""
import argparse,hashlib,json,zlib
from pathlib import Path
BASE_SHA='ddbda9aab660b6dae4f309968985cf4e2ad2b8e14b063e099bece504846f9ea1'
PREFIX=b'PDSV\xb1\x04\x00\x01'
PAYLOAD=b'MENU'
MAIL=0xcf60; SCENE=MAIL+4; SEL=MAIL+5; AVAIL=MAIL+6; SLOT=MAIL+7; SEQ=MAIL+8
LATCH=MAIL+12; DIR=MAIL+13; BTN=MAIL+14; COUNTER=MAIL+15
COLD_DIR=0xcf94; COLD_BTN=0xcf95; FLAGS=0xcf96; VALID_A=0xcf97; VALID_B=0xcf98
BUF_A=0xcfa0;BUF_B=0xcfc0;CRC=0xcf90
COPY=0x4394; EQUAL=0x439c; CRC_FN=0x43a6
def sha(b):return hashlib.sha256(b).hexdigest()
def word(v):return v.to_bytes(2,'little')
def fixture(seq):
    b=PREFIX+word(seq&65535)+word(seq>>16)+PAYLOAD
    return b+zlib.crc32(b).to_bytes(4,'little')+b'\xa5'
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
# GBC native 5-bit RGB. Every tile has one 4-color palette.
PAL=[[(3,4,7),(7,9,14),(12,15,18),(18,20,22)],
[(3,4,7),(10,6,5),(22,12,4),(31,25,12)],
[(3,4,7),(8,10,14),(21,18,11),(31,27,17)],
[(3,4,7),(6,10,7),(12,21,9),(31,25,18)],
[(3,4,7),(7,8,13),(14,17,19),(29,30,29)],
[(3,4,7),(8,9,12),(12,14,16),(17,19,20)],
[(3,4,7),(12,7,5),(28,13,7),(31,27,14)],
[(3,4,7),(5,6,9),(10,10,12),(22,19,15)]]
class Canvas:
    def __init__(self):self.p=[[0]*160 for _ in range(144)];self.a=[[0]*20 for _ in range(18)]
    def palette(self,x,y,w,h,p):
        for j in range(y//8,(y+h+7)//8):
            for i in range(x//8,(x+w+7)//8):self.a[j][i]=p
    def rect(self,x,y,w,h,v):
        for j in range(max(y,0),min(y+h,144)):
            for i in range(max(x,0),min(x+w,160)):self.p[j][i]=v
    def glyph(self,ch,x,y,s=1,c=3):
        for j,r in enumerate(FONT.get(ch,'').split()):
            for i,k in enumerate(r):
                if k=='1':self.rect(x+i*s,y+j*s,s,s,c)
    def text(self,t,y,s=1,c=3,step=None,x=None):
        step=step or (8 if s==1 else 6*s)
        if x is None:x=(160-(len(t)*step-s))//2
        if s==1:x=(x//8)*8+1;y=(y//8)*8
        for i,ch in enumerate(t):self.glyph(ch,x+i*step,y,s,c)
def art(base):
    import copy
    c=Canvas()
    # Masonry backdrop with recessed arch and warm stones.
    for y in range(0,96,8):
        for x in range(0,160,8):
            if y>=40 and (x<48 or x>=112):
                c.rect(x,y,8,8,1);c.rect(x,y,8,1,2)
                if (x//8+y//8)%2==0:c.rect(x,y,1,8,0)
    c.palette(0,0,160,40,2)
    c.text('POCKET',5,2,2);c.text('POCKET',4,2,3)
    c.text('DUNGEON',22,2,2);c.text('DUNGEON',20,2,3)
    # Recessed doorway outlined in staggered blocks.
    for y in range(40,96):
        half= min(32, max(8, (y-38)*2))
        c.rect(80-half,y,half*2,1,1)
        c.rect(80-half+6,y,max(0,half*2-12),1,0)
    c.palette(48,40,64,56,7)
    for y in range(56,96,8):
        c.rect(48,y,6,7,2);c.rect(106,y,6,7,2)
    c.rect(48,94,64,2,2)
    # Floor step, title hero derived from exact approved baseline tile pixels.
    c.palette(64,80,32,16,3)
    c.rect(64,94,32,2,1)
    raw=base[0x380d:0x384d]
    for n in range(4):
        for y in range(8):
            lo,hi=raw[n*16+y*2:n*16+y*2+2]
            for x in range(8):
                v=((lo>>(7-x))&1)|(((hi>>(7-x))&1)<<1)
                if v:c.rect(72+(n%2)*8+x,80+(n//2)*8+y,1,1,v)
    for x in [24,120]:
        c.palette(x,56,16,24,6)
        c.rect(x+6,69,4,10,1);c.rect(x+5,69,6,3,2)
        c.rect(x+4,61,8,8,2);c.rect(x+6,57,4,10,3);c.rect(x+7,55,2,7,2)
        c.rect(x+7,63,2,5,3)
    # Panel, menu variants share same upper 12 rows.
    for x in range(160):c.rect(x,96,1,1,2)
    c.palette(0,96,160,48,4)
    def menu(status,sel,scene):
        d=copy.deepcopy(c)
        d.rect(0,98,160,46,0)
        if scene==1:
            status_label=['NO GAME SAVE','SAVED GAME FOUND','SAVE UNREADABLE'][status]
            d.palette(0,96,160,8,5 if status==0 else 1)
            d.text(status_label,97,1,3)
            for i,t in enumerate(['NEW GAME','CONTINUE']):
                y=112+i*8
                p=4 if i==0 or status==1 else 5
                d.palette(40,y//8*8,104,8,p)
                d.text(t,y,1,3,x=56)
                if i==sel:
                    for k in range(5):d.rect(46, y+k,1+min(k,4-k)*2,1,3)
            d.palette(0,136,160,8,5);d.text('A/START SELECT',136)
        elif scene==2:
            d.text('START NEW GAME?',98)
            d.text('REPLACE SAVED RUN',112,1,2)
            d.text('NO',120,1,3,x=48);d.text('YES',120,1,3,x=104)
            x=40 if sel==0 else 96
            for k in range(5):d.rect(x,120+k,1+min(k,4-k)*2,1,3)
            d.text('B CANCEL',136,1,2)
        else:
            d.text('SAVE UNREADABLE',99)
            d.text('RETURN TO TITLE',112,1,2)
            d.text('A/B BACK',136,1,2)
        return d
    tiles=[];lookup={}
    def encode(d,y0,y1):
        ids=[];attrs=[]
        for ty in range(y0,y1):
            for tx in range(32):
                raw=bytearray()
                for y in range(8):
                    vals=d.p[ty*8+y][tx*8:tx*8+8] if tx<20 else [0]*8
                    raw.extend([sum(((v>>bit)&1)<<(7-i) for i,v in enumerate(vals)) for bit in (0,1)])
                key=bytes(raw)
                if key not in lookup:lookup[key]=len(tiles);tiles.append(key)
                ids.append(lookup[key]);attrs.append(d.a[ty][tx] if tx<20 else 0)
        return bytes(ids)+bytes(attrs)
    upper=encode(c,0,12)
    maps=[encode(menu(s,v,1),12,18) for s in range(3) for v in range(2)]
    maps += [encode(menu(0,v,2),12,18) for v in range(2)]
    maps += [encode(menu(0,0,3),12,18)]
    # Torch second phase changes two top tiles. Same attributes, safe single vblank update.
    alt=copy.deepcopy(c)
    for x in [24,120]:
        alt.rect(x+5,56,6,8,0);alt.rect(x+6,57,5,7,2);alt.rect(x+8,56,2,8,3)
    altmap=encode(alt,0,12)
    assert len(tiles)<=256,len(tiles)
    torch=[]
    for i in range(384):
        if upper[i]!=altmap[i]:torch.append((0x9800+i,upper[i],altmap[i]))
    palettes=b''.join(word(r|(g<<5)|(b<<10)) for pal in PAL for r,g,b in pal)
    return b''.join(tiles),upper,maps,palettes,torch
def code(base):
    tiles,upper,maps,palettes,torch=art(base)
    a=Asm(0x4500)
    a.label('entry')
    # Snapshot cold input once, independently of title and legacy initialization.
    a.at(0xcd,0x6500);a.load(DIR);a.store(COLD_DIR);a.load(BTN);a.store(COLD_BTN)
    a.at(0xcd,0x4000) # exact Gate A mapper + probe
    a.e(0xaf)
    for i in range(16):a.store(MAIL+i)
    for i,v in enumerate(b'PDMB'):a.val(MAIL+i,v)
    a.load(0xcf8f);a.e(0xb7);a.j(0xc2,'normal_exit')
    a.load(COLD_DIR);a.e(0xb7);a.j(0xc2,'diag_exit')
    a.load(COLD_BTN);a.e(0xe6,9);a.j(0xc2,'diag_exit')
    a.at(0xcd,0x6503)
    # Safely switch LCD off before full title upload; no sprite layer.
    a.e(0xf0,0x40,0xe6,0x80);a.j(0xca,'lcd_off')
    a.call('vblank')
    a.label('lcd_off');a.e(0xaf,0xe0,0x40,0xe0,0x42,0xe0,0x43,0xe0,0x4f)
    a.j(0x21,'tiles');a.de(0x8000);a.at(0x01,len(tiles));a.call('copy16')
    a.j(0x21,'upper');a.de(0x9800);a.at(0x01,384);a.call('copy16')
    a.e(0x3e,1,0xe0,0x4f);a.j(0x21,'upper_attrs');a.de(0x9800);a.at(0x01,384);a.call('copy16')
    a.e(0xaf,0xe0,0x4f,0x3e,0x80,0xe0,0x68)
    a.j(0x21,'palettes');a.e(0x06,64)
    a.label('pal_loop');a.e(0x2a,0xe0,0x69,0x05);a.j(0xc2,'pal_loop')
    a.val(SCENE,1);a.val(LATCH,1)
    # Draw complete lower area while LCD off, then turn it on.
    a.call('map_ptr');a.call('draw_off');a.e(0x3e,0x91,0xe0,0x40)
    a.label('loop');a.call('vblank');a.call('animate');a.call('keys')
    a.load(DIR);a.e(0x47);a.load(BTN);a.e(0xb0);a.j(0xc2,'pressed')
    a.e(0xaf);a.store(LATCH);a.j(0xc3,'loop')
    a.label('pressed');a.load(LATCH);a.e(0xb7);a.j(0xc2,'loop')
    a.val(LATCH,1)
    a.load(SCENE);a.e(0xfe,3);a.j(0xca,'notice')
    a.e(0xfe,2);a.j(0xca,'confirm')
    a.load(BTN);a.e(0xb7);a.j(0xc2,'title_button')
    a.load(DIR);a.e(0xfe,4);a.j(0xca,'select_no')
    a.e(0xfe,8);a.j(0xca,'select_yes');a.j(0xc3,'loop')
    a.label('title_button');a.call('accept');a.j(0xc2,'loop')
    a.load(SEL);a.e(0xb7);a.j(0xc2,'continue')
    a.load(AVAIL);a.e(0xb7);a.j(0xca,'wait_exit')
    a.val(SCENE,2);a.j(0xc3,'select_no')
    a.label('continue');a.load(AVAIL);a.e(0xfe,1);a.j(0xc2,'loop')
    a.val(0xcf41,1);a.j(0xc3,'wait_exit')
    a.label('notice');a.load(DIR);a.e(0xb7);a.j(0xc2,'loop')
    a.load(BTN);a.e(0xfe,2);a.j(0xca,'back')
    a.call('accept');a.j(0xca,'back');a.j(0xc3,'loop')
    a.label('confirm');a.load(BTN);a.e(0xb7);a.j(0xc2,'confirm_button')
    a.load(DIR);a.e(0xfe,2);a.j(0xca,'select_no')
    a.e(0xfe,1);a.j(0xca,'select_yes');a.j(0xc3,'loop')
    a.label('confirm_button');a.load(DIR);a.e(0xb7);a.j(0xc2,'loop')
    a.load(BTN);a.e(0xfe,2);a.j(0xca,'back')
    a.call('accept');a.j(0xc2,'loop')
    a.load(SEL);a.e(0xb7);a.j(0xc2,'wait_exit')
    a.label('back');a.val(SCENE,1);a.j(0xc3,'select_no')
    a.label('select_no');a.e(0xaf);a.store(SEL);a.j(0xc3,'redraw')
    a.label('select_yes');a.val(SEL,1)
    a.label('redraw');a.call('map_ptr');a.call('draw_live');a.j(0xc3,'loop')
    a.label('accept');a.load(DIR);a.e(0xb7,0xc0);a.load(BTN);a.e(0xfe,1,0xc8,0xfe,8,0xc9)
    a.label('wait_exit');a.call('vblank');a.call('keys')
    a.load(DIR);a.e(0x47);a.load(BTN);a.e(0xb0);a.j(0xc2,'wait_exit')
    a.e(0xaf,0xe0,0x40);a.store(SCENE)
    a.label('normal_exit');a.e(0xaf);a.store(COLD_DIR);a.store(COLD_BTN)
    a.label('diag_exit');a.e(0x3e,0x30,0xe0,0x00,0xc9)
    a.label('keys')
    for row,dest in [(0x20,DIR),(0x10,BTN)]:
        a.e(0x3e,row,0xe0,0x00,0xf0,0x00,0xf0,0x00,0x2f,0xe6,0x0f);a.store(dest)
    a.e(0x3e,0x30,0xe0,0x00,0xc9)
    a.label('vblank')
    a.label('vblank_leave');a.e(0xf0,0x44,0xfe,144);a.j(0xd2,'vblank_leave')
    a.label('vblank_enter');a.e(0xf0,0x44,0xfe,144);a.j(0xda,'vblank_enter');a.e(0xc9)
    a.label('copy16');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy16');a.e(0xc9)
    a.label('animate');a.load(COUNTER);a.e(0x3c);a.store(COUNTER);a.e(0xe6,0x1f,0xc0)
    a.load(COUNTER);a.e(0xe6,0x20);a.j(0xca,'torch0')
    for dest,t0,t1 in torch:a.val(dest,t1)
    a.e(0xc9);a.label('torch0')
    for dest,t0,t1 in torch:a.val(dest,t0)
    a.e(0xc9)
    a.label('map_ptr')
    a.load(SCENE);a.e(0xfe,3,0x3e,8);a.j(0xca,'map_index')
    a.load(SCENE);a.e(0xfe,2);a.j(0xca,'confirm_map')
    a.load(AVAIL);a.e(0x87,0x47);a.load(SEL);a.e(0x80);a.j(0xc3,'map_index')
    a.label('confirm_map');a.load(SEL);a.e(0xc6,6)
    a.label('map_index');a.j(0x21,'maps');a.e(0xb7,0xc8);a.de(384);a.e(0x47)
    a.label('map_index_loop');a.e(0x19,0x05);a.j(0xc2,'map_index_loop');a.e(0xc9)
    # HL points to 192-byte map, then 192-byte attrs. Store pointer. Draw each
    # pair of rows in a fresh vblank (128 bytes; under 4560 T cycles).
    for live in (False,True):
        a.label('draw_live' if live else 'draw_off')
        a.e(0x7d);a.store(0xcf99);a.e(0x7c);a.store(0xcf9a)
        for r in range(3):
            if live:a.call('vblank')
            for bank in (0,1):
                a.e(0x3e,bank,0xe0,0x4f)
                a.load(0xcf99);a.e(0x6f);a.load(0xcf9a);a.e(0x67)
                a.de(r*64+bank*192);a.e(0x19)
                a.de(0x9980+r*64);a.e(0x06,64);a.at(0xcd,COPY)
        a.e(0xaf,0xe0,0x4f,0xc9)
    a.label('scan_menu')
    # A probe already copied both records into WRAM. No SRAM writes here.
    a.e(0xaf);a.store(FLAGS)
    for tag,buf,valid in [('a',BUF_A,VALID_A),('b',BUF_B,VALID_B)]:
        a.call('classify_'+tag);a.store(valid)
    a.load(FLAGS);a.e(0xb7);a.j(0xca,'check_a');a.val(AVAIL,2)
    a.label('check_a');a.load(VALID_A);a.e(0xb7);a.j(0xca,'only_b')
    a.load(VALID_B);a.e(0xb7);a.j(0xca,'choose_a')
    a.hl(BUF_A+8);a.de(BUF_B+8)
    a.e(0x1a,0x96,0x4f,0x23,0x13)
    for i in range(3):a.e(0x1a,0x9e,0x23,0x13);a.store(CRC+i+1)
    a.e(0x79);a.store(CRC)
    a.load(CRC+3);a.e(0xe6,0x80);a.j(0xc2,'choose_a')
    a.hl(CRC);a.e(0x2a,0xb6,0x23,0xb6,0x23,0xb6);a.j(0xca,'choose_a')
    a.j(0xc3,'choose_b')
    a.label('only_b');a.load(VALID_B);a.e(0xb7,0xc8)
    a.label('choose_b');a.val(SLOT,2);a.hl(BUF_B+8);a.j(0xc3,'save_seq')
    a.label('choose_a');a.val(SLOT,1);a.hl(BUF_A+8)
    a.label('save_seq');a.de(SEQ);a.e(0x06,4);a.at(0xcd,COPY);a.val(AVAIL,1);a.e(0xc9)
    for tag,buf in [('a',BUF_A),('b',BUF_B)]:
        a.label('classify_'+tag)
        # Ignore exact diagnostic magic. Blank all-zero or all-FF records count as absent.
        for i,v in enumerate(b'PDPB'):
            a.load(buf+i);a.e(0xfe,v);a.j(0xc2,'blank_'+tag)
        a.e(0xaf,0xc9)
        a.label('blank_'+tag);a.load(buf);a.e(0xfe,0xff);a.j(0xca,'check_blank_'+tag);a.e(0xb7);a.j(0xc2,'nonblank_'+tag)
        a.label('check_blank_'+tag);a.e(0x4f);a.hl(buf);a.e(0x06,21)
        a.label('blank_loop_'+tag);a.e(0x2a,0xb9);a.j(0xc2,'nonblank_'+tag);a.e(0x05);a.j(0xc2,'blank_loop_'+tag);a.e(0xaf,0xc9)
        a.label('nonblank_'+tag);a.val(FLAGS,1)
        for i,v in list(enumerate(PREFIX))+list(enumerate(PAYLOAD,12))+[(20,0xa5)]:
            a.load(buf+i);a.e(0xfe,v);a.j(0xc2,'invalid')
        a.de(buf);a.e(0x06,16);a.at(0xcd,CRC_FN)
        a.hl(CRC);a.de(buf+16);a.e(0x06,4);a.at(0xcd,EQUAL);a.j(0xc2,'invalid');a.e(0x3e,1,0xc9)
    a.label('invalid');a.e(0xaf,0xc9)
    a.label('tiles');a.code.extend(tiles)
    a.label('upper');a.code.extend(upper[:384])
    a.label('upper_attrs');a.code.extend(upper[384:])
    a.label('palettes');a.code.extend(palettes)
    a.label('maps');a.code.extend(b''.join(maps))
    return a.finish(),a.labels,len(tiles)//16
# Canonical gameplay state. 8 room records store 9 enemy bytes and 18 loot
# bytes each; five unused bytes per legacy room omitted. Current room is
# synchronized to its record by original routine $6A3F before writing.
FIELDS=[(0xc000,3),(0xc020,5),(0xc055,1),(0xc059,1),(0xc180,1),
        (0xc190,8),(0xc19f,1),(0xc1a0,32)]+[(0xc200+32*i,27) for i in range(8)]
PAYLEN=sum(n for _,n in FIELDS); BODY=12+PAYLEN; RECLEN=BODY+5
PROD=b'PDSV\x01'+word(PAYLEN)
MODE=0xcf40; RESUME=0xcf41; HELD=0xcf42; ENDED=0xcf43; LOADED=0xcf44
RESULT=0xcf45; TIMER=0xcf46; KIND=0xcf47; TARGET=0xcf48; NEWSEQ=0xcf49
PTR=0xcf50; CANDKIND=0xcf52; TEMP=0xcf53; TOTAL=0xcf54; ROOM=0xcf55
GRAPHSEL=0xcf56; VA=0xcf57; VB=0xcf58; UNKNOWN=0xcf59; CHOSENKIND=0xcf5a
STAGE=0xc400; REC_A=0xcb00; REC_B=0xcd00
def record(payload,seq,kind=1):
    assert len(payload)==PAYLEN and kind in (1,2)
    body=PROD+bytes([kind])+seq.to_bytes(4,'little')+payload
    return body+zlib.crc32(body).to_bytes(4,'little')+b'\xa5'
def engine(base,keys_addr):
    a=Asm(0x6500)
    for n in ['cold','scan_title','dispatch']:a.j(0xc3,n)
    a.label('cold');a.e(0xaf)
    for i in range(0xcf40,0xcf60):a.store(i)
    a.at(0xc3,keys_addr)
    a.label('scan_title');a.call('scan');a.val(MODE,1);a.e(0xc9)
    a.label('dispatch')
    # Action A=0 initial/restore, 1 ordinary checkpoint, 2 prearena, 3 retire.
    a.e(0xfe,3);a.j(0xca,'retire')
    a.e(0xb7);a.j(0xc2,'save_active')
    a.e(0xaf);a.store(ENDED);a.store(LOADED);a.store(HELD)
    a.load(RESUME);a.e(0xb7);a.j(0xca,'save_active')
    a.e(0xaf);a.store(RESUME)
    a.load(CHOSENKIND);a.e(0xfe,1);a.j(0xc2,'bad')
    a.call('selected_ptr');a.de(12);a.e(0x19)
    for addr,n in FIELDS:
        a.de(addr);a.at(0x01,n);a.call('copy16')
    # Derived rendering, collision, and room active actors regenerated by bank1.
    a.val(LOADED,1);a.val(0xc004,30);a.val(RESULT,3);a.val(TIMER,90);a.e(0xc9)
    a.label('save_active');a.val(KIND,1);a.j(0xc3,'write')
    a.label('retire');a.load(ENDED);a.e(0xb7,0xc0);a.val(ENDED,1);a.val(KIND,2)
    a.label('write')
    # Build bounded record in a separate WRAM staging buffer.
    for i,v in enumerate(PROD):a.val(STAGE+i,v)
    a.load(KIND);a.store(STAGE+7)
    a.hl(SEQ);a.de(STAGE+8);a.at(0x01,4);a.call('copy16')
    for i in range(4):
        a.load(STAGE+8+i);a.e(0x3c);a.store(STAGE+8+i);a.j(0xc2,'seq_done')
    a.label('seq_done')
    a.load(KIND);a.e(0xfe,2);a.j(0xca,'zero_payload')
    a.de(STAGE+12)
    for addr,n in FIELDS:
        a.hl(addr);a.at(0x01,n);a.call('copy16')
    a.j(0xc3,'crc_stage')
    a.label('zero_payload');a.hl(STAGE+12);a.at(0x01,PAYLEN);a.call('zero')
    a.label('crc_stage');a.de(STAGE);a.at(0x01,BODY);a.call('crc32')
    a.hl(CRC);a.de(STAGE+BODY);a.at(0x01,4);a.call('copy16');a.val(STAGE+BODY+4,0xa5)
    a.hl(STAGE);a.call('validate');a.e(0xb7);a.j(0xca,'bad')
    # Inactive copy only. Invalid marker first, body/CRC readback, marker last.
    a.load(SLOT);a.e(0xfe,1,0x3e,0xa0);a.j(0xc2,'target_set')
    a.e(0x3e,0xb0)
    a.label('target_set');a.store(TARGET)
    a.call('ram_on');a.call('target_ptr');a.de(BODY+4);a.e(0x19,0xaf,0x77,0x7e,0xb7);a.j(0xc2,'write_bad')
    a.call('target_ptr');a.e(0x54,0x5d);a.hl(STAGE);a.at(0x01,BODY+4);a.call('copy16')
    a.call('target_ptr');a.e(0x54,0x5d);a.hl(STAGE);a.at(0x01,BODY+4);a.call('equal16');a.j(0xc2,'write_bad')
    a.call('target_ptr');a.de(BODY+4);a.e(0x19,0x3e,0xa5,0x77,0xbe);a.j(0xc2,'write_bad')
    # Read back entire committed record; compare byte-for-byte before changing selected metadata.
    a.call('target_ptr');a.e(0x54,0x5d);a.hl(STAGE);a.at(0x01,RECLEN);a.call('equal16');a.j(0xc2,'write_bad')
    a.call('ram_off')
    a.load(TARGET);a.e(0xfe,0xb0,0x3e,1);a.j(0xc2,'slot_set');a.e(0x3c)
    a.label('slot_set');a.store(SLOT)
    a.hl(STAGE+8);a.de(SEQ);a.at(0x01,4);a.call('copy16')
    a.load(KIND);a.store(CHOSENKIND);a.e(0xfe,1,0x3e,0);a.j(0xc2,'avail_set');a.e(0x3c)
    a.label('avail_set');a.store(AVAIL);a.val(RESULT,1);a.val(TIMER,90);a.e(0xc9)
    a.label('write_bad');a.call('ram_off')
    a.label('bad');a.val(RESULT,2);a.val(TIMER,90);a.e(0xc9)
    a.label('target_ptr');a.load(TARGET);a.e(0x67,0x2e,0,0xc9)
    a.label('ram_on');a.e(0xaf);a.store(0x4000);a.val(0x0000,0x0a);a.e(0xc9)
    a.label('ram_off');a.e(0xaf);a.store(0x0000);a.e(0xc9)
    a.label('scan')
    a.call('ram_on')
    for source,dst in [(0xa000,REC_A),(0xb000,REC_B)]:
        a.hl(source);a.de(dst);a.at(0x01,RECLEN);a.call('copy16')
    a.call('ram_off');a.e(0xaf)
    for addr in [UNKNOWN,SLOT,AVAIL,CHOSENKIND,*range(SEQ,SEQ+4)]:a.store(addr)
    for buf,flag in [(REC_A,VA),(REC_B,VB)]:
        a.hl(buf);a.call('classify');a.store(flag)
    a.load(UNKNOWN);a.e(0xb7);a.j(0xca,'scan_a');a.val(AVAIL,2)
    a.label('scan_a');a.load(VA);a.e(0xb7);a.j(0xca,'only_b')
    a.load(VB);a.e(0xb7);a.j(0xca,'choose_a')
    # Sequence comparison modulo 2^32; same/half-range tie resolves to A.
    a.hl(REC_A+8);a.de(REC_B+8);a.e(0x1a,0x96,0x4f,0x23,0x13)
    for i in range(3):a.e(0x1a,0x9e,0x23,0x13);a.store(CRC+i+1)
    a.e(0x79);a.store(CRC);a.load(CRC+3);a.e(0xe6,0x80);a.j(0xc2,'choose_a')
    a.hl(CRC);a.e(0x2a,0xb6,0x23,0xb6,0x23,0xb6);a.j(0xca,'choose_a')
    a.j(0xc3,'choose_b')
    a.label('only_b');a.load(VB);a.e(0xb7,0xc8)
    a.label('choose_b');a.val(SLOT,2);a.hl(REC_B);a.j(0xc3,'chosen')
    a.label('choose_a');a.val(SLOT,1);a.hl(REC_A)
    a.label('chosen');a.de(7);a.e(0x19,0x2a);a.store(CHOSENKIND);a.e(0xfe,1,0x3e,0);a.j(0xc2,'choose_avail');a.e(0x3c)
    a.label('choose_avail');a.store(AVAIL);a.de(SEQ);a.at(0x01,4);a.call('copy16');a.e(0xc9)
    a.label('selected_ptr');a.load(SLOT);a.e(0xfe,2);a.hl(REC_A);a.e(0xc0);a.hl(REC_B);a.e(0xc9)
    a.label('classify')
    # classify blank and legacy probe as absent; all other unknowns protected.
    a.e(0xe5)
    for v in b'PDPB':
        a.e(0x2a,0xfe,v);a.j(0xc2,'not_probe')
    a.e(0xe1,0xaf,0xc9)
    a.label('not_probe');a.e(0xe1,0xe5,0x7e,0xfe,0xff);a.j(0xca,'maybe_blank');a.e(0xb7);a.j(0xc2,'nonblank')
    a.label('maybe_blank');a.e(0x57);a.at(0x01,RECLEN)
    a.label('blank_loop');a.e(0x2a,0xba);a.j(0xc2,'nonblank');a.e(0x0b,0x78,0xb1);a.j(0xc2,'blank_loop');a.e(0xe1,0xaf,0xc9)
    a.label('nonblank');a.e(0xe1);a.val(UNKNOWN,1);a.j(0xc3,'validate')
    a.label('validate')
    a.e(0x7d);a.store(PTR);a.e(0x7c);a.store(PTR+1)
    for v in PROD:a.e(0x2a,0xfe,v);a.j(0xc2,'invalid')
    a.e(0x2a);a.store(CANDKIND);a.e(0xfe,1);a.j(0xca,'kind_ok');a.e(0xfe,2);a.j(0xc2,'invalid')
    a.label('kind_ok')
    # CRC validated before semantic checks; bounded fixed-length header.
    a.de(BODY+4);a.call('ptr_offset');a.e(0x7e,0xfe,0xa5);a.j(0xc2,'invalid')
    a.de(0);a.call('ptr_offset');a.e(0x54,0x5d);a.at(0x01,BODY);a.call('crc32')
    a.de(BODY);a.call('ptr_offset');a.e(0x54,0x5d);a.hl(CRC);a.at(0x01,4);a.call('equal16');a.j(0xc2,'invalid')
    a.de(12);a.call('ptr_offset');a.load(CANDKIND);a.e(0xfe,2);a.j(0xc2,'validate_run')
    a.at(0x01,PAYLEN)
    a.label('tomb_loop');a.e(0x2a,0xb7);a.j(0xc2,'invalid');a.e(0x0b,0x78,0xb1);a.j(0xc2,'tomb_loop');a.e(0x3e,1,0xc9)
    a.label('validate_run')
    def bound(lo,hi):
        a.e(0xfe,lo);a.j(0xda,'invalid');a.e(0xfe,hi+1);a.j(0xd2,'invalid')
    # HL payload; A loaded by caller except bound checks themselves.
    for lo,hi in [(16,152),(24,144),(1,5),(0,9),(0,9),(1,3),(0,3),(0,24),(0,7),(0,9),(1,255)]:
        a.e(0x2a)
        if hi==255:a.e(0xb7);a.j(0xca,'invalid')
        else:bound(lo,hi)
    for _ in range(8):a.e(0x2a,0xfe,4);a.j(0xd2,'invalid')
    a.e(0x2a);a.store(TOTAL)
    # Match one of the four exact compiled graphs of the declared size.
    for i,total in enumerate([12,15,18,21,24]):
        a.e(0xfe,total);a.j(0xca,'graph_group'+str(i))
    a.j(0xc3,'invalid')
    for i in range(5):
        a.label('graph_group'+str(i));a.val(GRAPHSEL,4+i);a.e(0x54,0x5d);a.j(0x21,'graphs'+str(i));a.j(0xc3,'graph_compare')
    a.label('graph_compare');a.e(0x0e,4)
    a.label('graph_loop');a.e(0xc5,0xd5,0xe5,0x06,32);a.at(0xcd,EQUAL);a.e(0xe1,0xd1,0xc1);a.j(0xca,'graph_ok')
    a.e(0xc5,0x01,32,0,0x09,0xc1,0x0d);a.j(0xc2,'graph_loop');a.j(0xc3,'invalid')
    a.label('graph_ok')
    # kill count <= total and room less than declared number of rooms.
    a.de(12+7);a.call('ptr_offset');a.load(TOTAL);a.e(0xbe);a.j(0xda,'invalid')
    a.e(0x23,0x7e);a.store(ROOM);a.e(0x47);a.load(GRAPHSEL);a.e(0xb8);a.j(0xda,'invalid');a.j(0xca,'invalid')
    # Player position may abut rectangle edges but must not be inside obstacle (same legacy comparisons).
    a.de(12+11);a.call('ptr_offset');a.load(ROOM);a.e(0x5f,0x16,0,0x19,0x7e,0x87,0x87,0x87,0x5f,0x16,0)
    a.j(0x21,'rectangles');a.e(0x19,0xe5);a.de(12);a.call('ptr_offset');a.e(0x2a,0x47,0x7e,0x4f,0xe1)
    a.e(0x2a,0xb8);a.j(0xd2,'obstacle_clear')
    a.e(0x2a,0xb8);a.j(0xda,'obstacle_clear')
    a.e(0x2a,0xb9);a.j(0xd2,'obstacle_clear')
    a.e(0x7e,0xb9);a.j(0xd2,'invalid')
    a.label('obstacle_clear')
    # Every room record: actual enemy coordinates and HP, loot flag and amounts.
    a.de(12+52);a.call('ptr_offset');a.val(TEMP,8)
    a.label('room_loop')
    for _ in range(3):
        a.e(0x2a);bound(16,152);a.e(0x2a);bound(24,144);a.e(0x2a,0xfe,3);a.j(0xd2,'invalid')
    for i in range(3):
        a.e(0x2a,0x47,0x2a,0x4f,0x2a,0xfe,2);a.j(0xd2,'invalid');a.e(0xb7);a.j(0xca,'inactive'+str(i))
        a.e(0x78);bound(16,152);a.e(0x79);bound(24,144)
        a.label('inactive'+str(i))
        a.e(0x2a,0xfe,4);a.j(0xd2,'invalid')
        for _ in range(2):a.e(0x2a,0xfe,2);a.j(0xd2,'invalid')
    a.load(TEMP);a.e(0x3d);a.store(TEMP);a.j(0xc2,'room_loop');a.e(0x3e,1,0xc9)
    a.label('invalid');a.e(0xaf,0xc9)
    a.label('ptr_offset');a.load(PTR);a.e(0x6f);a.load(PTR+1);a.e(0x67,0x19,0xc9)
    a.label('copy16');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy16');a.e(0xc9)
    a.label('equal16');a.e(0x1a,0xbe,0xc0,0x23,0x13,0x0b,0x78,0xb1);a.j(0xc2,'equal16');a.e(0xc9)
    a.label('zero');a.e(0xaf,0x22,0x0b,0x78,0xb1);a.j(0xc2,'zero');a.e(0xc9)
    # Table-driven IEEE CRC32, little endian. DE=source, BC=positive length.
    a.label('crc32');a.hl(CRC);a.e(0x3e,0xff,0x22,0x22,0x22,0x77)
    a.label('crc_loop');a.e(0xc5,0x1a,0x13);a.hl(CRC);a.e(0xae,0x6f,0x26,0,0x29,0x29);a.j(0x01,'crc_table');a.e(0x09)
    for i in range(3):
        a.load(CRC+i+1);a.e(0xae);a.store(CRC+i);a.e(0x23)
    a.e(0x7e);a.store(CRC+3);a.e(0xc1,0x0b,0x78,0xb1);a.j(0xc2,'crc_loop')
    a.hl(CRC)
    for _ in range(4):a.e(0x7e,0x2f,0x22)
    a.e(0xc9)
    for i in range(5):a.label('graphs'+str(i));a.code.extend(base[0x7400+i*128:0x7480+i*128])
    a.label('rectangles');a.code.extend(base[0x6500:0x6520])
    a.label('crc_table')
    for val in range(256):
        for _ in range(8):val=(val>>1)^(0xedb88320 if val&1 else 0)
        a.code.extend(val.to_bytes(4,'little'))
    return a.finish(),a.labels

def fixed():
    a=Asm(0x75d)
    a.label('init')
    a.load(MODE);a.e(0xfe,1);a.at(0xc2,0x6b79)
    a.load(RESUME);a.e(0xb7);a.j(0xc2,'init_dispatch')
    a.at(0xcd,0x6a3f)
    a.label('init_dispatch');a.e(0xaf);a.j(0xcd,'common')
    a.load(LOADED);a.e(0xb7);a.j(0xca,'init_draw');a.at(0xcd,0x6a54)
    a.label('init_draw');a.at(0xc3,0x6b79)
    a.label('manual')
    a.load(MODE);a.e(0xfe,1);a.at(0xc2,0x0800)
    a.e(0x3e,0x10,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,15,0x47,0x3e,0x30,0xe0,0,0xcb,0x58)
    a.j(0xc2,'start_down');a.e(0xaf);a.store(HELD);a.at(0xc3,0x0800)
    a.label('start_down');a.load(HELD);a.e(0xb7);a.at(0xc2,0x0800)
    a.val(HELD,1);a.e(0x78,0xfe,8);a.at(0xc2,0x0800)
    for addr,mask in [(0xc006,15),(0xc05f,255),(0xc007,255)]:
        a.load(addr);a.e(0xe6,mask);a.at(0xc2,0x0800)
    a.load(0xc002);a.e(0xb7);a.at(0xca,0x0800)
    a.load(0xc055);a.e(0xfe,8);a.at(0xd2,0x0800)
    a.at(0xcd,0x6a3f);a.e(0x3e,1);a.call('common');a.at(0xc3,0x0800)
    a.label('common');a.e(0xf5,0xc5,0xd5,0xe5,0x47);a.val(0x2000,2);a.e(0x78);a.at(0xcd,0x6506);a.val(0x2000,1);a.e(0xe1,0xd1,0xc1,0xf1,0xc9)
    b=Asm(0x3f00)
    b.label('preboss');b.load(MODE);b.e(0xfe,1);b.at(0xc2,0x493d);b.at(0xcd,0x6a3f);b.e(0x3e,2);b.at(0xcd,a.labels['common']);b.at(0xc3,0x493d)
    b.label('terminal');b.load(MODE);b.e(0xfe,1);b.at(0xc2,0x0bc6);b.e(0x3e,3);b.at(0xcd,a.labels['common']);b.at(0xc3,0x0bc6)
    b.label('status');b.load(0xc05f);b.e(0xb7);b.at(0xc2,0x795d);b.load(TIMER);b.e(0xb7);b.at(0xca,0x795d);b.e(0xf0,0x44,0xfe,144);b.at(0xda,0x795d);b.e(0xfe,149);b.at(0xd2,0x795d)
    b.load(TIMER);b.e(0x3d);b.store(TIMER);b.e(0x3e,148);b.j(0xca,'status_draw');b.load(RESULT);b.e(0xfe,2,0x3e,170);b.j(0xc2,'status_draw');b.e(0x3e,163)
    b.label('status_draw');b.e(0x47,0xaf,0xe0,0x4f,0x78);b.store(0x9813);b.at(0xc3,0x795d)
    return (a.base,a.finish(),a.labels),(b.base,b.finish(),b.labels)

def build(base):
    assert len(base)==65536 and sha(base)==BASE_SHA,'wrong Test013-B baseline'
    b=bytearray(base)
    def patch(addr,new,old):
        assert b[addr:addr+len(old)]==old and len(new)==len(old),(hex(addr),b[addr:addr+len(old)].hex(),old.hex())
        b[addr:addr+len(new)]=new
    title,titles,ntiles=code(base);eng,syms=engine(base,titles['keys'])
    assert len(title)<=0x2000 and len(eng)<=0x1b00
    b[0x8500:0xa500]=title+bytes(0x2000-len(title))
    assert not any(b[0xa500:0xa500+len(eng)])
    b[0xa500:0xa500+len(eng)]=eng
    f1,f2=fixed()
    for (addr,raw,labs),limit in [(f1,0x800),(f2,0x3f80)]:
        assert addr+len(raw)<=limit,(hex(addr),len(raw))
        patch(addr,raw,bytes(len(raw)))
    for addr,opcode,lab,old in [(0x3266,0xcd,'init','cd796b'),(0x400,0xc3,'manual','c30008'),(0x6b4b,0xcd,'preboss','cd3d49'),(0x2acb,0xc3,'terminal','c3c60b'),(0x2bf4,0xc3,'status','c35d79')]:
        patch(addr,bytes([opcode])+word((f1[2]|f2[2])[lab]),bytes.fromhex(old))
    b[0x134:0x143]=b'POCKETDUNGEON C'
    b[0x14d]=(-sum(b[0x134:0x14d])-25)&255
    # Move Gate A's diagnostic journal to physically disjoint 2 KiB-offset slots.
    # Four address operands and one target comparison; leave probe code intact otherwise.
    for at,old,new in [(0x80e8,0xa0,0xa8),(0x80f9,0xb0,0xb8),(0x828c,0xa0,0xa8),(0x8291,0xb0,0xb8),(0x8377,0xb0,0xb8)]:
        patch(at,bytes([new]),bytes([old]))
    b[0x14e:0x150]=bytes(2);b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
    assert b[0xc000:]==base[0xc000:]
    return bytes(b),dict(build='Test013-C',base_sha256=BASE_SHA,sha256=sha(b),size=len(b),cartridge='MBC5+RAM+BATTERY',sram_bytes=8192,title_tiles=ntiles,bank2_title_bytes=len(title),bank2_save_bytes=len(eng),title_symbols=titles,save_symbols=syms,fixed_symbols=f1[2]|f2[2],save_schema=dict(magic='PDSV',version=1,payload_bytes=PAYLEN,record_bytes=RECLEN,offsets=[0,4096],diagnostic_offsets=[2048,6144],crc='IEEE CRC32 LE',commit_marker=165,kind={'checkpoint':1,'retired':2},fields=[{'address':hex(a),'bytes':n} for a,n in FIELDS]),limitations=['Checkpoint saves only; no emulator save state','No mid-boss/menu saves; prearena checkpoint restores before entrance','Transient animation, invulnerability and combat cooldowns are reset','Cold diagnostics isolated from production save records','No save migration from B preview fixtures','Full pause menu deferred to Test013-D'])
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    b,m=build(a.base.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(b);a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['sha256'],m['bank2_title_bytes'],m['bank2_save_bytes'])
if __name__=='__main__':main()
