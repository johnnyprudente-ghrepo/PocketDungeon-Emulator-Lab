#!/usr/bin/env python3
"""Rebuild Test012.4d from the exact 012.4c ROM; standard-library only."""
from pathlib import Path
import argparse, hashlib, json

BASE_SHA='03dc37d8844cc2f2f84b224f9be2e463bcc9407295fa889b287c4bcd961bb4da'
LOGO=bytes.fromhex('CEED6666CC0D000B03730083000C000D0008111F8889000EDCCC6EE6DDDDD999BBBB67636E0EECCCDDDC999FBBB9333E')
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
def tiles(rows):
    assert len(rows)==16 and all(len(x)==16 for x in rows)
    return b''.join(tile([r[x:x+8] for r in rows[y:y+8]]) for y,x in ((0,0),(0,8),(8,0),(8,8)))
def decode(data):
    rows=[['0']*16 for _ in range(16)]
    for t in range(4):
        for y in range(8):
            lo,hi=data[t*16+y*2:t*16+y*2+2]
            for x in range(8):
                rows[(t//2)*8+y][(t%2)*8+x]=str(((lo>>(7-x))&1)|(((hi>>(7-x))&1)<<1))
    return [''.join(x) for x in rows]

# Side profile faces right; left is its exact tile-swapped hardware mirror.
# Back view preserves the helmet silhouette, removes face, adds hood seam.
RIGHT=['0000033333300000','0003322222233000','0032222222222300','0322222222222230','0322222211111230','0322222111111130','0322222113111130','0322222113311130','0322222111111330','0032222111333000','0003333333330000','0000322222300000','0000322222130000','0000322222300000','0000330033000000','0000330033000000']
UP=['0000033333300000','0003322222233000','0032222222222300','0322222322222230','0322222322222230','0322222322222230','0322222322222230','0322222322222230','0322222222222230','0032222222223300','0003333333330000','0000322222300000','0003122222130000','0000322222300000','0000330033000000','0000330033000000']
def directional_art(base):
    out=bytearray()
    for template in (UP,RIGHT):
        for armor in range(4):
            for frame in range(3):
                r=template.copy()
                starter=decode(base[0x380d+armor*192+frame*64:0x380d+armor*192+frame*64+64])
                # Preserve distinct helmet silhouette from existing tier.
                if armor==3:r[:4]=starter[:4]
                if armor==2:r[3]='0322333333322230'
                if armor==1:r[11:14]=starter[11:14]
                if armor==2:r[11:14]=['0000333333300000','0003132323130000','0000333333300000']
                if armor==3:r[11:14]=['0000323322300000','0003123322130000','0000333333300000']
                r[14:]=starter[14:]
                out+=tiles(r)
    assert len(out)==1536
    return bytes(out)

FONT={
'0':['01110','10001','10011','10101','11001','10001','01110'],
'1':['00100','01100','00100','00100','00100','00100','01110'],
'2':['01110','10001','00001','00110','01000','10000','11111'],
'3':['11110','00001','00001','01110','00001','00001','11110'],
'4':['00010','00110','01010','10010','11111','00010','00010'],
'5':['11111','10000','10000','11110','00001','00001','11110'],
'6':['01110','10000','10000','11110','10001','10001','01110'],
'7':['11111','00001','00010','00100','01000','01000','01000'],
'8':['01110','10001','10001','01110','10001','10001','01110'],
'9':['01110','10001','10001','01111','00001','00001','01110'],
'A':['01110','10001','10001','11111','10001','10001','10001'],
'C':['01111','10000','10000','10000','10000','10000','01111'],
'E':['11111','10000','10000','11110','10000','10000','11111'],
'G':['01111','10000','10000','10111','10001','10001','01111'],
'I':['11111','00100','00100','00100','00100','00100','11111'],
'M':['10001','11011','10101','10101','10001','10001','10001'],
'O':['01110','10001','10001','10001','10001','10001','01110'],
'P':['11110','10001','10001','11110','10000','10000','10000'],
'R':['11110','10001','10001','11110','10100','10010','10001'],
'S':['01111','10000','10000','01110','00001','00001','11110'],
'T':['11111','00100','00100','00100','00100','00100','00100'],
'V':['10001','10001','10001','10001','10001','01010','00100'],
'W':['10001','10001','10001','10101','10101','11011','10001'],
'Y':['10001','10001','01010','00100','00100','00100','00100'],
}
HUD_BASE=148; BLANK=148; FULL=149; EMPTY=150; DIGIT=151
GLYPHS={c:DIGIT+i for i,c in enumerate(FONT)}
def hud_art():
    full=['03303300','32232230','32222230','32222230','03222300','00323000','00030000','00000000']
    empty=['03303300','30030030','30000030','30000030','03000300','00303000','00030000','00000000']
    values=tile(['00000000']*8)+tile(full)+tile(empty)
    for r in FONT.values():values+=tile(['0'+s+'00' for s in r]+['00000000'])
    return values

def build(base):
    assert len(base)==32768 and hashlib.sha256(base).hexdigest()==BASE_SHA
    b=bytearray(base); changes={}
    def insert(at,data,name):
        assert at+len(data)<=len(b) and not any(base[at:at+len(data)]),(name,hex(at))
        b[at:at+len(data)]=data; changes[name]=[at,at+len(data)]
    def patch(at,expected,data,name):
        old=bytes.fromhex(expected); assert base[at:at+len(old)]==old,(name,hex(at))
        assert len(data)==len(old);b[at:at+len(data)]=data;changes[name]=[at,at+len(data)]
    def jump(at,expected,target,name,op=0xc3):patch(at,expected,bytes((op,target&255,target>>8)),name)
    # ROM 1500..18ff is the original CGB map attribute source; do not overwrite.
    extra=directional_art(base);insert(0x1900,extra,'up_and_side_tiles')
    hud=hud_art();insert(0x3b50,hud,'hud_and_terminal_tiles')
    # WRAM: C800 logical OAM (original); C900..C99f output; C9a0 pointer;
    # C9a4 facing; C9a5..a8 group scratch; CA00..CAff raw-Y budgets.
    a=Asm(0x0800)
    a.label('render')
    a.e(0xaf,0x21,0x00,0xc9,0x06,20)
    a.label('clear_oam')
    a.e(*([0x22]*8),0x05);a.jr(0x20,'clear_oam')
    a.e(0x21,0,0xca,0x06,32);a.label('clear_budget');a.e(*([0x22]*8),0x05);a.jr(0x20,'clear_budget')
    a.st(0xc9a0)
    # Maintain facing while idle. Movement bits: right, left, up, down.
    a.ld(0xc006)
    for bit,name in [(2,'face_up'),(3,'face_down'),(1,'face_left'),(0,'face_right')]:
        a.e(0xcb,0x47+8*bit);a.jr(0x20,name)
    a.jr(0x18,'hero')
    for name,v in [('face_up',1),('face_down',0),('face_left',3),('face_right',2)]:
        a.label(name);a.val(0xc9a4,v);a.jr(0x18,'hero')
    a.label('hero')
    # Logical actor slot 0: 12 existing armor/step tile IDs. Same stat/step logic.
    for i in range(4):
        a.ld(0xc800+i*4);a.e(0xb7);a.j(0xca,'next'+str(i))
        if i==1:
            a.ld(0xc05f);a.e(0xb7);a.jr(0x28,'regular1')
            a.e(0x21,4,0xc8);a.j(0xcd,'logical');a.j(0xc3,'next1')
            a.label('regular1')
        a.ld(0xc800+i*4);a.e(0xd6,4);a.st(0xc9a5)
        a.ld(0xc801+i*4);a.e(0xd6,4);a.st(0xc9a6)
        if i==0:
            a.ld(0xc802);a.e(0xd6,0x40,0xfe,12);a.jr(0x38,'valid_tile');a.e(0xaf)
            a.label('valid_tile');a.e(0x87,0x87,0x47)
            a.ld(0xc9a4);a.e(0xb7);a.jr(0x28,'down_tile');a.e(0xfe,1);a.jr(0x28,'up_tile')
            a.e(0x78,0xc6,100);a.jr(0x18,'tile_ready')
            a.label('up_tile');a.e(0x78,0xc6,52);a.jr(0x18,'tile_ready')
            a.label('down_tile');a.e(0x78);a.label('tile_ready')
        else:a.e(0x3e,48)
        a.st(0xc9a7)
        a.ld(0xc803+i*4);a.e(0xe6,7,0xf6,8)
        if i==0:
            a.e(0x47);a.ld(0xc9a4);a.e(0xfe,3,0x78);a.jr(0x20,'flags_ready');a.e(0xf6,0x20)
            a.label('flags_ready')
        a.st(0xc9a8);a.j(0xcd,'group');a.label('next'+str(i))
    # Actors always first; four 16x16 groups can consume at most 8 per scanline.
    # Sword and effects before loot. All HUD slots 4..15 and 24..25 excluded.
    for i in [19,20,21,22,23,35,36,37,38,39,16,17,18,*range(26,35)]:
        a.e(0x21,i*4,0xc8);a.j(0xcd,'logical')
    a.addr(0xc3,0x490d)
    a.label('logical');a.e(0x2a,0x47,0x2a,0x4f,0x2a,0x57,0x7e,0x5f);a.j(0xc3,'emit')
    a.label('group')
    for i,(dx,dy) in enumerate(((0,0),(8,0),(0,8),(8,8))):
        a.ld(0xc9a5)
        if dy:a.e(0xc6,dy)
        a.e(0x47);a.ld(0xc9a6)
        if dx:a.e(0xc6,dx)
        a.e(0x4f);a.ld(0xc9a8);a.e(0x5f,0xcb,0x6b) # BIT 5,E
        a.ld(0xc9a7) # LD A,(a16) preserves flags
        a.jr(0x28,'normal'+str(i));a.e(0xc6,i^1);a.jr(0x18,'group_tile'+str(i))
        a.label('normal'+str(i));a.e(0xc6,i)
        a.label('group_tile'+str(i));a.e(0x57);a.j(0xcd,'emit_actor')
    a.e(0xc9)
    # Emit an 8x8 sprite only if every covered scanline has capacity.
    # All raw Y rows [B,B+7] correspond to screen rows [B-16,B-9].
    # Count offscreen edge lines conservatively. Reject invisible X/Y.
    a.label('emit');a.e(0x78,0xfe,9,0xd8,0xfe,160,0xd0,0x79,0xb7,0xc8,0xfe,168,0xd0)
    a.ld(0xc9a0);a.e(0xfe,160,0xd0,0x26,0xca,0x68)
    for i in range(8):
        a.e(0x7e,0xfe,10,0xd0) # RET NC
        if i<7:a.e(0x2c)
    a.jr(0x18,'count_commit')
    # Actor path is provably <=8 per row by construction, so omit redundant test.
    a.label('emit_actor');a.e(0x78,0xfe,9,0xd8,0xfe,160,0xd0,0x79,0xb7,0xc8,0xfe,168,0xd0)
    a.ld(0xc9a0);a.e(0xfe,160,0xd0,0x26,0xca)
    a.label('count_commit');a.e(0x68)
    for i in range(8):
        a.e(0x34)
        if i<7:a.e(0x2c)
    a.ld(0xc9a0);a.e(0x6f,0x26,0xc9,0x78,0x22,0x79,0x22,0x7a,0x22,0x7b,0x22,0x7d);a.st(0xc9a0);a.e(0xc9)
    render=a.finish();assert 0x0800+len(render)<=0x1000
    insert(0x0800,render,'budgeted_renderer')
    jump(0x400,'c39413',a.labels['render'],'render_hook')
    # Bypass legacy sprite-HUD construction entirely. The old heart/room
    # chain ended at 26c2 (sword), the old text chain ended at 612f (loot).
    # Timers immediately preceding 278c remain unchanged.
    jump(0x372,'c3f855',0x26c2,'skip_legacy_hearts_room')
    jump(0x278c,'2124c8',0x612f,'skip_legacy_text')

    # HUD static background map row is populated only with LCD off at room redraw.
    # Dynamic map writes at VBlank; original bottom boss HUD is preserved.
    h=Asm(0x2b40)
    h.label('load');h.addr(0xcd,0x1334)
    h.e(0x3e,1,0xe0,0x4f,0x21,0,0x19,0x11,0x40,0x83,0x01,0,6);h.j(0xcd,'copy')
    h.e(0x21,0x50,0x3b,0x11,(0x8000+HUD_BASE*16)&255,(0x8000+HUD_BASE*16)>>8,0x01,len(hud)&255,len(hud)>>8);h.j(0xcd,'copy')
    # Palette 7 dedicated to the HUD: dark, white, pink, red.
    h.e(0x3e,0xb8,0xe0,0x68)
    for v in (0x10a5,0x7fff,0x5abf,0x001f):
        h.e(0x3e,v&255,0xe0,0x69,0x3e,v>>8,0xe0,0x69)
    h.e(0x21,0,0x98,0x06,20,0x3e,0x0f);h.label('attrs');h.e(0x22,0x05);h.jr(0x20,'attrs')
    h.e(0xaf,0xe0,0x4f);h.st(0xc9a4)
    # Static background strip: 5 hearts, Gdd, Wd, Ad, Rd.
    strip=[BLANK]+[EMPTY]*5+[BLANK,GLYPHS['G'],DIGIT,DIGIT,BLANK,GLYPHS['W'],DIGIT,BLANK,GLYPHS['A'],DIGIT,BLANK,GLYPHS['R'],DIGIT,BLANK]
    assert len(strip)==20
    h.e(0x21,0,0x98)
    for v in strip:h.e(0x3e,v,0x22)
    h.j(0xcd,'hud');h.e(0xc9)
    h.label('copy');h.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);h.jr(0x20,'copy');h.e(0xc9)
    h.label('vblank');h.e(0xf3);h.addr(0xcd,0xff80)
    # At most 10 dynamic tiles; preserve time for original bottom meter.
    h.ld(0xc054);h.e(0xb7);h.addr(0xc2,0x6000)
    h.e(0xf0,0x44,0xfe,150);h.jr(0x30,'original_hud');h.j(0xcd,'hud')
    h.label('original_hud');h.addr(0xc3,0x795d)
    h.label('hud');h.e(0xaf,0xe0,0x4f,0x21,1,0x98);h.ld(0xc002);h.e(0x47)
    for i in range(1,6):
        h.e(0x78,0xfe,i,0x3e,EMPTY);h.jr(0x38,'heart'+str(i));h.e(0x3e,FULL)
        h.label('heart'+str(i));h.e(0x22)
    for mem,at,offset in [(0xc021,0x9808,0),(0xc020,0x9809,0),(0xc022,0x980c,0),(0xc023,0x980f,0),(0xc055,0x9812,1)]:
        h.ld(mem);h.e(0xc6,DIGIT+offset);h.st(at)
    h.e(0xc9)
    # Menu uses same 9800 map. Remove HUD map attributes after LCD-off.
    h.label('menu_off');h.addr(0xcd,0x493d);h.e(0x3e,1,0xe0,0x4f,0x21,0,0x98,0x06,20,0xaf)
    h.label('menu_attrs');h.e(0x22,0x05);h.jr(0x20,'menu_attrs');h.e(0xe0,0x4f,0xc9)
    # Terminal screens: no LCD power-off. Two bounded VBlank updates; hide OBJ,
    # blank top strip, restore arena bottom wall (boss meter), then draw text.
    h.label('terminal');h.ld(0xc054);h.e(0xb7);h.addr(0xc2,0x2b29);h.val(0xc054,1)
    h.j(0xcd,'next_vblank');h.e(0x3e,0x91,0xe0,0x40,0xaf,0xe0,0x4f,0x21,0,0x98,0x06,20,0x3e,BLANK)
    h.label('terminal_top');h.e(0x22,0x05);h.jr(0x20,'terminal_top')
    h.ld(0xc055);h.e(0xfe,8);h.jr(0x20,'terminal_wait')
    h.e(0x21,0x20,0x9a,0x06,20,0x3e,0xb1);h.label('terminal_bottom');h.e(0x22,0x05);h.jr(0x20,'terminal_bottom')
    h.label('terminal_wait');h.j(0xcd,'next_vblank')
    # message rows chosen away from HUD, 11 columns wide; attributes + tiles
    h.e(0x3e,1,0xe0,0x4f,0x21,0x24,0x99,0x06,12,0x3e,0x0f)
    h.label('line1_attr');h.e(0x22,0x05);h.jr(0x20,'line1_attr')
    h.e(0x21,0x64,0x99,0x06,12);h.label('line2_attr');h.e(0x22,0x05);h.jr(0x20,'line2_attr')
    h.e(0xaf,0xe0,0x4f,0x21,0x24,0x99);h.ld(0xc057);h.e(0xb7);h.jr(0x28,'game_over')
    def emit_text(msg):
        assert len(msg)==12
        for c in msg:h.e(0x3e,GLYPHS[c] if c!=' ' else BLANK,0x22)
    emit_text('  VICTORY   ');h.jr(0x18,'second_line')
    h.label('game_over');emit_text(' GAME OVER  ')
    h.label('second_line');h.e(0x21,0x64,0x99);emit_text('PRESS START ')
    h.addr(0xc3,0x2b29)
    h.label('next_vblank')
    h.e(0xf0,0x44,0xfe,144);h.jr(0x30,'next_vblank')
    h.label('wait_vblank');h.e(0xf0,0x44,0xfe,144);h.jr(0x38,'wait_vblank');h.e(0xc9)
    hud_code=h.finish();assert 0x2b40+len(hud_code)<0x3000
    insert(0x2b40,hud_code,'hud_scene_engine')
    jump(0x6b79,'c33413',h.labels['load'],'load_hook')
    jump(0x300,'c38d13',h.labels['vblank'],'vblank_hook')
    jump(0x50b0,'cd3d49',h.labels['menu_off'],'menu_hook',0xcd)
    jump(0x2acb,'fa54c0',h.labels['terminal'],'terminal_hook')
    patch(0x134,base[0x134:0x143].hex(),b'POCKET 012.4D  ','title')
    b[0x14d]=(-sum(b[0x134:0x14d])-25)&255
    b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
    changes['checksums']=[0x14d,0x150]
    assert len(b)==32768 and b[0x104:0x134]==LOGO and b[0x143]==base[0x143]
    assert all(x==y or any(l<=i<r for l,r in changes.values()) for i,(x,y) in enumerate(zip(base,b)))
    assert (sum(b[0x134:0x14e])+25)&255==0 and (sum(b)-sum(b[0x14e:0x150]))&65535==int.from_bytes(b[0x14e:0x150],'big')
    meta={'base_sha256':BASE_SHA,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'changed_bytes':sum(x!=y for x,y in zip(base,b)),'regions':changes,'symbols':{**a.labels,**h.labels},'hud_tiles':{'base':HUD_BASE,'full':FULL,'empty':EMPTY,'font':GLYPHS},'direction_tiles':{'down':0,'up':52,'right':100,'left':100}}
    return bytes(b),meta

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,default=Path(__file__).with_name('PocketDungeon-Test012.4c.gbc'));p.add_argument('--output',type=Path,default=Path(__file__).with_name('PocketDungeon-Test012.4d.gbc'));args=p.parse_args()
    rom,meta=build(args.base.read_bytes());args.output.write_bytes(rom);args.output.with_suffix('.manifest.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({k:meta[k] for k in ('sha256','bytes','changed_bytes')},indent=2))
if __name__=='__main__':main()
