#!/usr/bin/env python3
"""Live GBC economy/scroll and journal migration regression. Controlled fixtures
set starting balances/loot/enemy state, actual game code handles input/pickups.
No emulator ROM patch or player battery data."""
import argparse,hashlib,json,sys,tempfile,traceback,zlib
from pathlib import Path
from contextlib import contextmanager
from importlib.metadata import version
from pyboy import PyBoy
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parent
sys.path.insert(0,str(REPO/'phase70c/tests'))
sys.path.insert(0,str(REPO/'phase80a/tests'))
from phase70c_persistence import tick,wait,press,state,expect,payload,pack,start,continue_run,STAGE,RECLEN,BODY,BLANK
from phase80a_pause import open_pause,choose,resume,sequence
sys.path.insert(0,str(ROOT/'tools'))
from build_test014b import build,sha,PRICES,PAGE,SEL,NOTICE,ACTIVE
ROM=ROOT/'roms/PocketDungeon-Test014-B.gbc'; BASE=ROOT/'roms/PocketDungeon-Test014-A.gbc'
ASSETS=json.loads((ROOT/'assets/runtime-scroll.json').read_text())
GLYPH=ASSETS['glyph']
def gold(p):return p.memory[0xc020]+10*p.memory[0xc021]
def setgold(p,g):p.memory[0xc020]=g%10;p.memory[0xc021]=g//10
def parse2(raw,i):
    v=raw[i*4096:i*4096+RECLEN]
    assert v[:4]==b'PDSV' and v[4] in (1,2) and v[5:7]==bytes([12,1]) and v[-1]==165
    assert zlib.crc32(v[:BODY])==int.from_bytes(v[BODY:BODY+4],'little')
    return int.from_bytes(v[8:12],'little'),v[7],v[4],v[12:BODY]
def newest(raw):return max((x for i in (0,1) for x in [try_parse(raw,i)] if x),key=lambda r:r[0])
def try_parse(raw,i):
    try:return parse2(raw,i)
    except AssertionError:return None
def key(p,k,hold=10,after=12):press(p,k,hold,after)
def menu(p,keyname,page):
    assert p.memory[ACTIVE]==0
    key(p,keyname,hold=8,after=16);assert p.memory[ACTIVE]==1 and p.memory[PAGE]==page and p.memory[0xff40]==0x89,state(p)
def select(p,n):
    for _ in range(4):
        if p.memory[SEL]==n:return
        key(p,'down')
    raise AssertionError('selection failed')
def click(p,n,hold=10):
    select(p,n);key(p,'a',hold=hold,after=14)
def closemenu(p):
    if p.memory[PAGE]>=2:key(p,'b')
    key(p,'b',after=12);assert p.memory[ACTIVE]==0 and p.memory[0xff40]==0x93
def vram(p,b,lo,hi):return bytes(p.memory[b,lo:hi])
def palette(p):
    m=p.memory;old=m[0xff68];r=[]
    for i in range(64):m[0xff68]=i;r.append(m[0xff69])
    m[0xff68]=old;return bytes(r)
def menu_text(p,x,y,n):
    vals=vram(p,0,0x9c00+32*y+x,0x9c00+32*y+x+n)
    reverse={v:k for k,v in GLYPH.items()}
    return ''.join(reverse.get(v,'?') for v in vals)
def hud(p,g):
    assert vram(p,0,0x9807,0x980a)==bytes(151+int(x) for x in f'{g:03d}'),(g,vram(p,0,0x9806,0x980b))
    assert vram(p,0,0x9806,0x9807)==bytes([164]) and vram(p,0,0x980a,0x980c)==bytes([148,173])
    assert vram(p,1,0x9800,0x9814)==bytes([143]*20)
def coins(p,amount):
    # Natural collection routine on controlled nearby loot; active slot set
    # explicitly to make overflow/digit boundary conditions deterministic.
    m=p.memory
    for adr in (0xc012,0xc015,0xc018):m[adr]=0
    m[0xc004]=32
    x,y=m[0xc000],m[0xc001]
    m[0xc030:0xc042]=[x,y,1,amount,0,0]+[0]*12
    wait(p,lambda:m[0xc032]==0,30);tick(p,4)
def snapshot(p):return (gold(p),p.memory[0xc022],p.memory[0xc023],p.memory[0xc059],p.memory[0xc002])
def checkpoint(p,quit=False):
    wait(p,lambda:p.memory[0xc007]==0)
    n=sequence(p);open_pause(p);choose(p,2 if quit else 1)
    p.button_press('a');wait(p,lambda:sequence(p)==n+1,120)
    rec=bytes(p.memory[STAGE:STAGE+RECLEN]);p.button_release('a');tick(p,16)
    if quit:wait(p,lambda:state(p)['scene']==1,120)
    else:resume(p)
    return rec
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    rom=ROM.read_bytes();base=BASE.read_bytes();assert build(base)[0]==rom
    checks=[];facts={}
    with tempfile.TemporaryDirectory(prefix='phase80b-') as td:
      counter=0
      @contextmanager
      def boot(raw=BLANK,ref=False,keys=()):
        nonlocal counter
        counter+=1;rp=Path(td)/f'{counter}.gbc';rp.write_bytes(base if ref else rom);ram=Path(str(rp)+'.ram');ram.write_bytes(raw)
        p=PyBoy(str(rp),window='null',sound_emulated=False);p.set_emulation_speed(0)
        try:
            for k in keys:p.button_press(k)
            tick(p,240)
            for k in keys:p.button_release(k)
            if keys:tick(p,60)
            yield p,ram
        finally:p.stop(save=True)
      def shot(p,name):p.screen.image.save(out/(name+'.png'))
      def check(name,fn):
        try:d=fn();checks.append(dict(name=name,status='PASS',detail=d))
        except Exception:checks.append(dict(name=name,status='FAIL',detail=traceback.format_exc()))
        print(checks[-1]['status'],name,checks[-1]['detail'] if checks[-1]['status']=='FAIL' else '',flush=True)
      def integrity():
        assert len(rom)==131072 and rom[0x147:0x14a]==bytes([0x1b,2,2])
        assert rom[0x104:0x134]==base[0x104:0x134] and rom[0x143]==0x80
        assert rom[0x14d]==(-sum(rom[0x134:0x14d])-25)&255
        assert int.from_bytes(rom[0x14e:0x150],'big')==(sum(rom)-sum(rom[0x14e:0x150]))&65535
        man=json.loads(ROM.with_suffix('.manifest.json').read_text());assert man['sha256']==sha(rom) and man['base_sha256']==sha(base)
        assert all(x==y or any(lo<=i<hi for lo,hi in man['regions'].values()) for i,(x,y) in enumerate(zip(base,rom)))
        assert rom[0xc000:0x10000]==base[0xc000:0x10000],'pause bank not exact'
        assert rom[0x8500:0xa500]==base[0x8500:0xa500],'title bank changed'
        return dict(sha256=sha(rom),base=sha(base),bytes=len(rom),declared_changes_only=True,pause_bank_identical=True,title_identical=True)
      check('Exact ROM rebuild, header/checksum, declared changes only; frozen pause and title bytes',integrity)
      def pickup():
        with boot() as (p,ram):
          start(p);cases=[]
          for before,amt,want in [(0,1,1),(9,1,10),(99,1,100),(255,1,256),(997,3,999),(998,1,999),(999,3,999)]:
            setgold(p,before);coins(p,amt);assert gold(p)==want,(before,amt,want,gold(p));hud(p,want);cases.append([before,amt,want])
            if want in (100,256,999):shot(p,'gold-pickup-'+str(want))
          return dict(controlled_pickup_starting_values=True,actual_collection=True,cases=cases)
      check('Actual coin pickup, decimal boundaries, 999 saturation and three-digit HUD',pickup)
      def scroll_visual():
        with boot() as (p,ram):
          start(p);setgold(p,999);p.memory[0xc059]=3;p.memory[0xc022]=2;p.memory[0xc023]=2
          tick(p,4);before=palette(p);map_before=vram(p,1,0x9800,0x9c00);pic=p.screen.image.copy()
          for k,page,name in [('select',0,'inventory'),('b',1,'merchant')]:
            menu(p,k,page);tick(p,15)
            assert menu_text(p,9,5,3)=='999'
            assert p.screen.image.size==(160,144) and len(p.screen.image.getcolors(23040))>=8
            # all glyph rows correct palette bank, selection highlight in palette6;
            # exact glyph IDs plus palette attrs, not screenshot-only presence.
            assert vram(p,1,0x9c00+32*6+6,0x9c00+32*6+18)==bytes([6]*12)
            assert menu_text(p,2,16,1)=='A'
            if page==0:assert menu_text(p,6,9,11)=='Steel sword' and menu_text(p,6,12,9)=='Chainmail'
            shot(p,name+'-999');frozen=bytes(p.memory[0xc000:0xc060]);seq=sequence(p)
            tick(p,120);assert bytes(p.memory[0xc000:0xc060])==frozen and sequence(p)==seq
            key(p,'start');assert p.memory[ACTIVE]==1 and sequence(p)==seq
            closemenu(p);assert palette(p)==before and vram(p,1,0x9800,0x9c00)==map_before
            hud(p,999)
          shot(p,'dungeon-restored');return dict(visible_gold='999',real_menu_tile_ids=True,menu_frozen_frames=120,full_palette_restored=True,prior_room_attributes_exact=True)
      check('Calligraphy scrolls, readable live values, frozen gameplay, START isolation and full palette/map restoration',scroll_visual)
      def potion_money():
        with boot() as (p,ram):
          start(p);setgold(p,4);menu(p,'b',1);click(p,0);assert snapshot(p)[:4]==(4,1,0,0) and p.memory[NOTICE]==3;shot(p,'insufficient-gold')
          setgold(p,100);click(p,0,hold=100);assert gold(p)==95 and p.memory[0xc059]==1 and p.memory[NOTICE]==2;shot(p,'purchase-success')
          setgold(p,5);click(p,0);assert gold(p)==0 and p.memory[0xc059]==2
          setgold(p,998);p.memory[0xc059]=9;click(p,0);assert gold(p)==998 and p.memory[0xc059]==9 and p.memory[NOTICE]==5
          closemenu(p);p.memory[0xc059]=2;p.memory[0xc002]=4;menu(p,'select',0);click(p,0,hold=80);expect(p,hp=5,potions=1);assert p.memory[NOTICE]==1
          click(p,0);expect(p,hp=5,potions=1);assert p.memory[NOTICE]==6
          p.memory[0xc059]=0;p.memory[0xc002]=3;click(p,0);expect(p,hp=3,potions=0);assert p.memory[NOTICE]==7;closemenu(p)
          return dict(insufficient_4=True,exact_5=True,cross_100_to_95=True,held_A_once=True,cap_9=True,heal_two_capped=True,full_health_no_consumption=True,empty_no_effect=True)
      check('Potion transactions, cross-digit subtraction, insufficient funds, held A and potion/HP caps',potion_money)
      def gear():
        with boot() as (p,ram):
          start(p);setgold(p,100);menu(p,'b',1);click(p,1);assert p.memory[PAGE]==2;shot(p,'weapon-stock')
          click(p,0);assert gold(p)==100 and p.memory[NOTICE]==4
          click(p,1,hold=100);assert snapshot(p)[:3]==(85,2,0) and p.memory[NOTICE]==2
          assert menu_text(p,6,10,8)=='Equipped';click(p,1);assert gold(p)==85 and p.memory[NOTICE]==4
          click(p,2);assert snapshot(p)[:3]==(55,3,0);click(p,1);assert gold(p)==55 and p.memory[NOTICE]==4
          key(p,'b');assert p.memory[PAGE]==1;click(p,2);assert p.memory[PAGE]==3;shot(p,'armor-stock')
          click(p,0);assert snapshot(p)[:3]==(45,3,1)
          click(p,1);assert snapshot(p)[:3]==(25,3,2)
          click(p,2);assert snapshot(p)[:3]==(25,3,2) and p.memory[NOTICE]==3
          setgold(p,30);click(p,2,hold=90);assert snapshot(p)[:3]==(0,3,3) and p.memory[NOTICE]==2
          click(p,0);assert snapshot(p)[:3]==(0,3,3) and p.memory[NOTICE]==4;shot(p,'armor-purchased');closemenu(p);tick(p,10)
          shot(p,'gold-armor-after-purchase')
          return dict(prices=PRICES,iron_already_equipped=True,all_upgrades=True,duplicate_and_downgrade_rejected=True,insufficient_funds=True,held_A_once=True)
      check('All equipment tiers purchased with exact deductions; owned/lower tier and funds protection',gear)
      def repeat():
        with boot() as (p,ram):
          start(p);colors=palette(p);before=state(p)['position']
          for i in range(10):
            menu(p,'select' if i%2==0 else 'b',0 if i%2==0 else 1);closemenu(p);assert palette(p)==colors
          p.button_press('right');tick(p,12);p.button_release('right');assert state(p)['position']!=before
          return dict(menu_cycles=10,responsive=True,palette_restored=True)
      check('Ten actual inventory/shop transitions, restored colors and responsive movement',repeat)
      def legacy_migrate():
        with boot(ref=True) as (p,r):
          start(p);setgold(p,87);p.memory[0xc022]=2;p.memory[0xc023]=1;p.memory[0xc059]=3
          rec=checkpoint(p);assert rec[4]==1
        raw=r.read_bytes();facts['old']=raw;old=newest(raw);assert old[2]==1 and old[3][3:5]==bytes([7,8])
        with boot(raw=raw) as (p,r):
          _,payload_restore=continue_run(p);assert payload_restore==old[3];assert gold(p)==87
          setgold(p,999);p.memory[0xc022]=3;p.memory[0xc023]=3;p.memory[0xc059]=4
          rec=checkpoint(p,quit=True);assert rec[4]==2;shot(p,'save-and-quit-v2-title')
        new=r.read_bytes();cur=newest(new);assert cur[2]==2 and cur[3][3:5]==bytes([9,99]);facts['new']=new;facts['newest']=cur;facts['oldrecord']=old
        assert any(try_parse(new,i)==old for i in (0,1)),'previous good record lost'
        with boot(new) as (p,r):
          expect(p,avail=1,seq=cur[0]);_,rest=continue_run(p);assert rest==cur[3];expect(p,gold=999,weapon=3,armor=3,potions=4);hud(p,999);shot(p,'cold-continue-999')
        assert r.read_bytes()==new
        return dict(old_record_V1=True,exact_payload_restore=True,new_record_V2=True,prior_record_preserved=True,independent_cold_continue=True)
      check('Real Test014-A v1 battery import, 999-gold v2 checkpoint, redundant prior record and cold Continue',legacy_migrate)
      def corrupt():
        raw=facts['new'];cur=facts['newest'];old=facts['oldrecord'];active=next(i for i in (0,1) if try_parse(raw,i)==cur)
        off=active*4096;accepted=[]
        for kind in ('marker','crc','invalid-v1-tens','invalid-v2-tens','unknown-version'):
          b=bytearray(raw)
          if kind=='marker':b[off+RECLEN-1]=0
          elif kind=='crc':b[off+BODY]^=1
          else:
            if kind=='invalid-v1-tens':b[off+4]=1
            elif kind=='invalid-v2-tens':b[off+12+4]=100
            else:b[off+4]=3
            b[off+BODY:off+BODY+4]=zlib.crc32(b[off:off+BODY]).to_bytes(4,'little')
          b=bytes(b)
          with boot(b) as (p,r):
            expect(p,avail=1,seq=old[0]);_,rest=continue_run(p);assert rest==old[3];expect(p,gold=87)
          assert r.read_bytes()==b;accepted.append(kind)
        return dict(synthetic_corruption=accepted,fallback_exact_prior_v1=True,no_write_on_scan=True)
      check('Mixed-version journal rejects torn commits, CRC, invalid digits and unknown version; v1 fallback',corrupt)
      def compat_down():
        # <=99 writes old format, so valid older builds can read it. A v2
        # record >99 is not backward-readable: user must not downgrade.
        raw=facts['new'];cur=facts['newest']
        with boot(raw) as (p,r):
          _,_=continue_run(p);setgold(p,96);rec=checkpoint(p);assert rec[4]==1
        latest=r.read_bytes();oldread=newest(latest);assert oldread[2]==1 and oldread[0]==cur[0]+1
        with boot(latest,ref=True) as (p,r):
          expect(p,avail=1,seq=oldread[0]);_,rest=continue_run(p);assert rest==oldread[3];expect(p,gold=96)
        assert r.read_bytes()==latest
        return dict(v1_roundtrip_96=True,legacy_reader_restored=True,v2_not_backward_readable=True)
      check('Return to <=99 checkpoints in v1, exact old-ROM backward read',compat_down)
      def diagnostic():
        raw=facts['new']
        with boot(raw,keys=('start','right')) as (p,r):
          expect(p,boss=3,mode=0);setgold(p,999);menu(p,'select',0);shot(p,'boss-inventory-999');closemenu(p);expect(p,boss=3)
          open_pause(p);choose(p,1);key(p,'a');assert p.memory[0xcf5f]==3;resume(p)
          # No production commit during quick-boss test.
        assert r.read_bytes()==raw
        with boot(raw,keys=('a',)) as (p,r):
          expect(p,mode=0,total=24,room=0);setgold(p,999);menu(p,'b',1);click(p,0);expect(p,gold=994,potions=1);closemenu(p)
        assert r.read_bytes()==raw
        return dict(v2_normal_journal_untouched=True,quick_boss_and_size_diagnostics=True,boss_menu_visibility=True)
      check('Diagnostic save isolation and boss inventory restoration with 999 gold',diagnostic)
    summary={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
    report=dict(rom_sha256=sha(rom),reference_sha256=sha(base),dependencies={k:version(k) for k in ('pyboy','Pillow','numpy')},summary=summary,checks=checks,limitations=['Controlled high balances, loot and equipment fixtures explicitly labeled; real ROM pickups, UI, journal and cold boot executed. Physical cartridge/power-loss not tested. v2 >99 saves are not readable on old ROMs.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'report.md').write_text('# Phase 8.0-B economy and parchment regression\n\n'+str(summary)+'\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
    print(summary);return int(bool(summary['FAIL']))
if __name__=='__main__':raise SystemExit(main())
