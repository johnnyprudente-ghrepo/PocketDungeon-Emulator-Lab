#!/usr/bin/env python3
"""Test014-B exact Test014-A patch. No live emulator edits. 128 KiB MBC5 ROM.
Runtime assets pinned in assets/runtime-scroll.json; old saves keep v1 when <=99.
"""
import argparse,hashlib,json
from pathlib import Path
from save_engine_014b import Asm,word,engine
ROOT=Path(__file__).resolve().parents[1]
BASE_SHA='4ac6236382ffd2838806da60dbccca5215bc015755879e919c5ea0109a780e7d'
sha=lambda b:hashlib.sha256(b).hexdigest()
PAGE,SEL,NOTICE,LATCH,DIR,BTN,ACTIVE,OLDLCD,OLDX,OLDY,OLDVBK,OLDBGPI,PRICE,TARGET,OLDSVBK,LIVE=range(0xce60,0xce70)
PALSAVE=0xce20
MAP=0xc530;ATTR=MAP+360
PRICES={'potion':5,'steel_sword':15,'gold_sword':30,'leather':10,'chainmail':20,'gold_plate':30}

def fixed():
    a=Asm(0x2f00)
    a.label('menu_bridge');a.e(0xf3);a.val(0x2000,4);a.at(0xcd,0x4000);a.val(0x2000,1);a.at(0xc3,0x02f2)
    a.label('gold_add');a.e(0x47);a.load(0xc020);a.e(0x80)
    a.label('gold_loop');a.e(0xfe,10);a.j(0xda,'gold_store');a.e(0xd6,10,0x47);a.load(0xc021);a.e(0xfe,99);a.j(0xd2,'gold_cap');a.e(0x3c);a.store(0xc021);a.e(0x78);a.j(0xc3,'gold_loop')
    a.label('gold_cap');a.val(0xc021,99);a.e(0x3e,9)
    a.label('gold_store');a.store(0xc020);a.e(0xc9)
    a.label('split');a.load(0xc021);a.e(0x06,0)
    a.label('split_loop');a.e(0xfe,10,0xd8,0xd6,10,0x04);a.j(0xc3,'split_loop')
    a.label('gold_hud');a.call('split');a.e(0x4f,0x78,0xc6,0x97);a.store(0x9807);a.e(0x79,0xc6,0x97);a.store(0x9808);a.load(0xc020);a.e(0xc6,0x97);a.store(0x9809);a.at(0xc3,0x2c43)
    return a.finish(),a.labels

def menu(fixedsyms,asset):
    tiles=bytes.fromhex(asset['tiles']);maps=[bytes.fromhex(v) for v in asset['maps']];pal=bytes.fromhex(asset['palettes']);glyph=asset['glyph']
    assert len(tiles)%16==0 and len(tiles)<=4096 and len(maps)==4 and len(pal)==64
    assert all(x<128 for x in glyph.values())
    a=Asm(0x4000)
    def text(x,y,tag):
        a.j(0x21,tag);a.de(MAP+y*20+x);a.call('text')
    strings={}
    def addstr(s):
        if s not in strings: strings[s]=f'str{len(strings)}'
        return strings[s]
    def line(x,y,s):text(x,y,addstr(s))
    def digit(dest):
        # A=0..9, font digits not necessarily sequential? generator adds 0..9 sequential after alphabet.
        assert all(glyph[str(i)]==glyph['0']+i for i in range(10))
        a.e(0xc6,glyph['0']);a.store(dest);a.val(dest+360,0)
    a.label('entry')
    # Preserve LCD/scroll and complete BG palette. Menu uses secondary map
    # plus signed tiles 0..127 in VRAM banks 0/1, not active unsigned graphics.
    for reg,mem in [(0x40,OLDLCD),(0x42,OLDY),(0x43,OLDX),(0x4f,OLDVBK),(0x68,OLDBGPI)]:
        a.e(0xf0,reg);a.store(mem)
    a.load(0xc058);a.store(PAGE);a.e(0xaf);a.store(SEL);a.store(NOTICE);a.store(LIVE)
    a.val(ACTIVE,1);a.val(LATCH,1)
    a.call('vblank')
    a.e(0xaf,0xe0,0x40,0xe0,0x42,0xe0,0x43,0xe0,0x4f)
    # Save all 64 palette bytes by explicit palette index (reads don't autoincrement).
    a.hl(PALSAVE);a.e(0x06,0)
    a.label('pal_save');a.e(0x78,0xe0,0x68,0xf0,0x69,0x22,0x04,0x78,0xfe,64);a.j(0xc2,'pal_save')
    a.e(0x3e,0x80,0xe0,0x68);a.j(0x21,'palettes');a.e(0x06,64)
    a.label('pal_upload');a.e(0x2a,0xe0,0x69,0x05);a.j(0xc2,'pal_upload')
    a.j(0x21,'tiles');a.de(0x9000);a.at(0x01,min(len(tiles),2048));a.call('copy')
    if len(tiles)>2048:
        a.e(0x3e,1,0xe0,0x4f);a.de(0x9000);a.at(0x01,len(tiles)-2048);a.call('copy')
    a.call('compose');a.call('draw');a.e(0x3e,0x89,0xe0,0x40);a.val(LIVE,1)
    a.label('loop');a.call('vblank');a.call('keys');a.load(DIR);a.e(0x47);a.load(BTN);a.e(0xb0);a.j(0xc2,'pressed')
    a.e(0xaf);a.store(LATCH);a.j(0xc3,'loop')
    a.label('pressed');a.load(LATCH);a.e(0xb7);a.j(0xc2,'loop');a.val(LATCH,1)
    a.load(BTN);a.e(0xb7);a.j(0xc2,'button')
    a.load(DIR);a.e(0xfe,4);a.j(0xca,'up');a.e(0xfe,8);a.j(0xca,'down');a.j(0xc3,'loop')
    a.label('up');a.load(SEL);a.e(0xb7,0x3e,2);a.j(0xca,'select');a.load(SEL);a.e(0x3d);a.j(0xc3,'select')
    a.label('down');a.load(SEL);a.e(0x3c,0xfe,3);a.j(0xda,'select');a.e(0xaf)
    a.label('select');a.store(SEL);a.e(0xaf);a.store(NOTICE);a.j(0xc3,'redraw')
    a.label('button');a.load(DIR);a.e(0xb7);a.j(0xc2,'loop');a.load(BTN);a.e(0xfe,2);a.j(0xca,'back');a.e(0xfe,1);a.j(0xc2,'loop')
    a.load(PAGE);a.e(0xb7);a.j(0xca,'inventory');a.e(0xfe,1);a.j(0xca,'merchant');a.e(0xfe,2);a.j(0xca,'weapon')
    a.j(0xc3,'armor')
    a.label('back');a.load(PAGE);a.e(0xfe,2);a.j(0xda,'exit');a.e(0x3d);a.store(SEL);a.val(PAGE,1);a.e(0xaf);a.store(NOTICE);a.j(0xc3,'redraw')
    a.label('inventory');a.load(SEL);a.e(0xb7);a.j(0xc2,'equipped');a.load(0xc059);a.e(0xb7);a.j(0xca,'empty');a.load(0xc002);a.e(0xfe,5);a.j(0xd2,'full_hp');a.e(0xc6,2,0xfe,6);a.j(0xda,'heal');a.e(0x3e,5)
    a.label('heal');a.store(0xc002);a.load(0xc059);a.e(0x3d);a.store(0xc059);a.val(NOTICE,1);a.j(0xc3,'redraw')
    a.label('merchant');a.load(SEL);a.e(0xb7);a.j(0xca,'buy_potion');a.e(0x3c);a.store(PAGE);a.e(0xaf);a.store(SEL);a.store(NOTICE);a.j(0xc3,'redraw')
    a.label('buy_potion');a.load(0xc059);a.e(0xfe,9);a.j(0xd2,'full_stock');a.e(0x3e,PRICES['potion']);a.call('pay');a.j(0xda,'no_gold')
    a.load(0xc059);a.e(0x3c);a.store(0xc059);a.j(0xc3,'purchased')
    a.label('weapon');a.load(SEL);a.e(0x3c);a.store(TARGET);a.e(0x47);a.load(0xc022);a.e(0xb8);a.j(0xd2,'equipped');a.load(TARGET);a.e(0xfe,2,0x3e,PRICES['steel_sword']);a.j(0xca,'buy_sword');a.e(0x3e,PRICES['gold_sword'])
    a.label('buy_sword');a.call('pay');a.j(0xda,'no_gold');a.load(TARGET);a.store(0xc022);a.j(0xc3,'purchased')
    a.label('armor');a.load(SEL);a.e(0x3c);a.store(TARGET);a.e(0x47);a.load(0xc023);a.e(0xb8);a.j(0xd2,'equipped');a.load(TARGET);a.e(0xfe,1,0x3e,PRICES['leather']);a.j(0xca,'buy_armor');a.load(TARGET);a.e(0xfe,2,0x3e,PRICES['chainmail']);a.j(0xca,'buy_armor');a.e(0x3e,PRICES['gold_plate'])
    a.label('buy_armor');a.call('pay');a.j(0xda,'no_gold');a.load(TARGET);a.store(0xc023)
    a.label('purchased');a.val(NOTICE,2);a.j(0xc3,'redraw')
    for lab,no in [('no_gold',3),('equipped',4),('full_stock',5),('full_hp',6),('empty',7)]:a.label(lab);a.val(NOTICE,no);a.j(0xc3,'redraw')
    a.label('pay')
    # All current prices <=30. A cost, returned carry on insufficient funds.
    a.store(PRICE);a.e(0x47);a.load(0xc021);a.e(0xfe,3);a.j(0xd2,'affordable')
    a.e(0x4f,0x87,0x87,0x81,0x87,0x4f);a.load(0xc020);a.e(0x81,0xb8,0xd8)
    a.label('affordable');a.load(PRICE);a.e(0x4f)
    a.label('pay_loop');a.load(0xc020);a.e(0xb7);a.j(0xc2,'pay_dec');a.load(0xc021);a.e(0x3d);a.store(0xc021);a.e(0x3e,10)
    a.label('pay_dec');a.e(0x3d);a.store(0xc020);a.e(0x0d);a.j(0xc2,'pay_loop');a.e(0xa7,0xc9)
    a.label('redraw');a.call('compose');a.call('draw');a.j(0xc3,'loop')
    a.label('exit')
    # Release B before gameplay can sample it. Restore exact palettes and
    # screen registers in one vblank; original map and unsigned tiles untouched.
    a.call('vblank');a.call('keys');a.load(DIR);a.e(0x47);a.load(BTN);a.e(0xb0);a.j(0xc2,'exit')
    a.call('vblank');a.e(0x3e,0x80,0xe0,0x68);a.hl(PALSAVE);a.e(0x06,64)
    a.label('pal_restore');a.e(0x2a,0xe0,0x69,0x05);a.j(0xc2,'pal_restore')
    for mem,reg in [(OLDBGPI,0x68),(OLDX,0x43),(OLDY,0x42),(OLDVBK,0x4f),(OLDLCD,0x40)]:
        a.load(mem);a.e(0xe0,reg)
    a.e(0xaf);a.store(ACTIVE);a.e(0xc9)
    a.label('keys')
    for row,dest in [(0x20,DIR),(0x10,BTN)]:
        a.e(0x3e,row,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,15);a.store(dest)
    a.e(0x3e,0x30,0xe0,0,0xc9)
    a.label('vblank');a.e(0xf0,0x44,0xfe,144);a.j(0xd2,'vblank')
    a.label('vblank_in');a.e(0xf0,0x44,0xfe,144);a.j(0xda,'vblank_in');a.e(0xc9)
    a.label('copy');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy');a.e(0xc9)
    a.label('text');a.e(0x2a,0xfe,0xff,0xc8,0x12,0xe5);a.hl(360);a.e(0x19,0x36,0,0xe1,0x13);a.j(0xc3,'text')
    a.label('compose');a.load(PAGE);a.e(0x47);a.j(0x21,'maps');a.de(720);a.e(0xb7);a.j(0xca,'map_ready')
    a.label('map_next');a.e(0x19,0x05);a.j(0xc2,'map_next')
    a.label('map_ready');a.de(MAP);a.at(0x01,720);a.call('copy')
    # Fixed text rows and live currency / inventory, using one glyph per 8px tile.
    line(4,5,'Gold')
    a.at(0xcd,fixedsyms['split']);a.e(0x4f,0x78);digit(MAP+5*20+9);a.e(0x79);digit(MAP+5*20+10);a.load(0xc020);digit(MAP+5*20+11)
    a.load(PAGE);a.e(0xb7);a.j(0xca,'compose_inventory');a.e(0xfe,1);a.j(0xca,'compose_merchant');a.e(0xfe,2);a.j(0xca,'compose_weapons');a.j(0xc3,'compose_armor')
    a.label('compose_inventory');line(6,6,'Potion x');a.load(0xc059);digit(MAP+6*20+14);line(6,7,'Heal 2 HP')
    a.load(0xc022);a.e(0xfe,1);a.j(0xca,'iron_name');a.e(0xfe,2);a.j(0xca,'steel_name');line(6,9,'Gold sword');a.j(0xc3,'sword_eq')
    a.label('iron_name');line(6,9,'Iron sword');a.j(0xc3,'sword_eq')
    a.label('steel_name');line(6,9,'Steel sword')
    a.label('sword_eq');line(6,10,'Equipped')
    a.load(0xc023);a.e(0xb7);a.j(0xca,'green_name');a.e(0xfe,1);a.j(0xca,'leather_name');a.e(0xfe,2);a.j(0xca,'chain_name');line(6,12,'Gold plate');a.j(0xc3,'armor_eq')
    a.label('green_name');line(6,12,'Green outfit');a.j(0xc3,'armor_eq')
    a.label('leather_name');line(6,12,'Leather');a.j(0xc3,'armor_eq')
    a.label('chain_name');line(6,12,'Chainmail')
    a.label('armor_eq');line(6,13,'Equipped');line(2,16,'A Use   B Back');a.j(0xc3,'compose_finish')
    a.label('compose_merchant');line(6,6,'Potion');line(6,7,'5G Owned x');a.load(0xc059);digit(MAP+7*20+16)
    line(6,9,'Weapons');line(6,10,'View stock');line(6,12,'Armor');line(6,13,'View stock');a.j(0xc3,'compose_controls')
    a.label('compose_weapons');line(6,6,'Iron sword');line(6,7,'Starter');
    line(6,9,'Steel sword');line(6,10,'15G Damage 2');line(6,12,'Gold sword');line(6,13,'30G Damage 3');a.j(0xc3,'weapon_stock')
    a.label('compose_armor');line(6,6,'Leather');line(6,7,'10G Guard 1');line(6,9,'Chainmail');line(6,10,'20G Guard 2');line(6,12,'Gold plate');line(6,13,'30G Guard 3');a.j(0xc3,'armor_stock')
    for tag,mem in [('weapon',0xc022),('armor',0xc023)]:
        a.label(tag+'_stock')
        for i,y in enumerate((7,10,13),1):
            a.load(mem);a.e(0xfe,i);a.j(0xda,tag+'_next'+str(i));a.j(0xc2,tag+'_better'+str(i));line(6,y,'Equipped    ');a.j(0xc3,tag+'_next'+str(i));a.label(tag+'_better'+str(i));line(6,y,'Better owned');a.label(tag+'_next'+str(i))
        a.j(0xc3,'compose_controls')
    a.label('compose_controls');line(2,16,'A Select B Back')
    a.label('compose_finish')
    # Selected row highlight using palette6, dark arrow. Only text columns;
    # preserve icon palettes and map bank on graphic tiles.
    a.load(SEL);a.e(0x47,0x87,0x80,0x47,0x87,0x87,0x80,0x87,0x47,0x78) # Calculate selection*30 prior to doubling for row stride 60
    # B=selection*60? above sequence 3n, then 15n, then 30n. double:
    a.e(0x87,0x5f,0x16,0);a.hl(MAP+6*20+5);a.e(0x19,0x36,glyph['>'])
    a.hl(ATTR+6*20+5);a.e(0x19,0x06,13)
    a.label('selection0');a.e(0x3e,6,0x22,0x05);a.j(0xc2,'selection0')
    a.de(7);a.e(0x19,0x06,13)
    a.label('selection1');a.e(0x3e,6,0x22,0x05);a.j(0xc2,'selection1')
    a.load(NOTICE);a.e(0xb7,0xc8)
    for i,msg in enumerate(['','Potion used','Purchased','Not enough gold','Owned or better','Potions full','Health full','No potions']):
        if not i:continue
        a.e(0xfe,i);a.j(0xca,'notice'+str(i))
    a.e(0xc9)
    for i,msg in enumerate(['','Potion used','Purchased','Not enough gold','Owned or better','Potions full','Health full','No potions']):
        if not i:continue
        a.label('notice'+str(i));line(2,14,msg);a.e(0xc9)
    # Copy 3 visible map rows and matching attributes per VBlank. Initial
    # upload is LCD-off. 120 bytes / group, within vblank timing.
    a.label('draw')
    for group in range(6):
        a.load(LIVE);a.e(0xb7);a.j(0xca,f'group{group}');a.call('vblank')
        a.label(f'group{group}')
        for bank,src in [(0,MAP),(1,ATTR)]:
            a.e(0x3e,bank,0xe0,0x4f);a.hl(src+group*60);a.de(0x9c00+group*96)
            for _ in range(3):a.call('rowcopy')
    a.e(0xaf,0xe0,0x4f,0xc9)
    a.label('rowcopy');a.e(0x06,20)
    a.label('rowbyte');a.e(0x2a,0x12,0x13,0x05);a.j(0xc2,'rowbyte')
    a.e(0x7b,0xc6,12,0x5f,0x7a,0xce,0,0x57,0xc9)
    for s,name in strings.items():
        a.label(name);a.code.extend(bytes(glyph[ch] for ch in s)+b'\xff')
    a.label('palettes');a.code.extend(pal);a.label('tiles');a.code.extend(tiles)
    a.label('maps');a.code.extend(b''.join(maps))
    return a.finish(),a.labels

def build(base):
    assert len(base)==65536 and sha(base)==BASE_SHA,'wrong accepted baseline'
    b=bytearray(base)+bytearray(65536);regions={}
    def put(at,data,name,old=None):
        if old is not None:assert b[at:at+len(old)]==old and len(data)==len(old),(name,hex(at))
        else:assert not any(b[at:at+len(data)]),(name,hex(at))
        b[at:at+len(data)]=data;regions[name]=[at,at+len(data)]
    f,fs=fixed();put(0x2f00,f,'fixed_economy_and_bridge')
    put(0x50b0,b'\xc3'+word(fs['menu_bridge']),'menu_hook',base[0x50b0:0x50b3])
    put(0x2a76,b'\xc3'+word(fs['gold_add']),'gold_hook',base[0x2a76:0x2a79])
    put(0x2c33,b'\xc3'+word(fs['gold_hud']),'gold_hud_hook',base[0x2c33:0x2c36])
    assert base[0x2c33:0x2c36]==bytes.fromhex('fa21c0')
    put(0x2ba9,bytes.fromhex('3ea4223e97223e97223e97223e9422'),'hud_three_digit_strip',base[0x2ba9:0x2bb8])
    save,ss=engine(base,18146);assert len(save)<0x1b00
    put(0xa500,save,'extended_save_engine',base[0xa500:0xa500+len(save)])
    assets=json.loads((ROOT/'assets/runtime-scroll.json').read_text())
    menu_code,ms=menu(fs,assets);assert len(menu_code)<0x4000
    put(0x10000,menu_code,'bank4_scroll_menu')
    put(0x134,b'POCKETDUNGEON14', 'title',base[0x134:0x143])
    put(0x148,b'\x02','128KiB_rom_header',base[0x148:0x149])
    b[0x14d]=(-sum(b[0x134:0x14d])-25)&255;b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
    regions['checksums']=[0x14d,0x150]
    return bytes(b),dict(build='Test014-B',base_sha256=BASE_SHA,sha256=sha(b),rom_bytes=len(b),sram_bytes=8192,regions=regions,prices=PRICES,save_schema='v1 for <=99, v2 for >99; same payload (268), CRC, slots and record length, v2 validates tens<=99; v1 tens<=9',menu_wram=dict(active=ACTIVE,page=PAGE,selection=SEL,notice=NOTICE),symbols=fs|ms,save_symbols=ss,menu_tiles=len(bytes.fromhex(assets['tiles']))//16,menu_bytes=len(menu_code))
def main():
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    b,m=build(a.base.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(b);a.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['sha256'],m['menu_tiles'],m['menu_bytes'])
if __name__=='__main__':main()
