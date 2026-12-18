#!/usr/bin/env python3
"""Native title flows with real buttons; only save-preview fixture files are synthesized."""
import argparse,json,sys,tempfile,traceback
from pathlib import Path
from importlib.metadata import version
from pyboy import PyBoy
from PIL import ImageChops
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from build_test013b import *
def tick(p,n=1):
    assert p.tick(n,render=True)
def press(p,key,hold=8):
    p.button_press(key);tick(p,hold);p.button_release(key);tick(p,10)
def state(p):
    m=p.memory
    return {'signature':bytes(m[MAIL:MAIL+4]).decode(errors='replace'),'scene':m[SCENE],'selection':m[SEL],'availability':m[AVAIL],'slot':m[SLOT],'sequence':int.from_bytes(bytes(m[SEQ:SEQ+4]),'little'),'lcd':m[0xff40],'boss':m[0xc05f],'room':m[0xc055],'hp':m[0xc002],'total':m[0xc19f],'manual':m[0xc1e0],'quick':m[0xc1e1],'gold':m[0xc020],'weapon':m[0xc022],'armor':m[0xc023]}
def check_state(p,**expect):
    s=state(p);assert all(s[k]==v for k,v in expect.items()),(expect,s);return s
def game(p):
    s=check_state(p,scene=0,boss=0,room=0,manual=0,quick=0,weapon=1,armor=0,gold=0)
    assert s['lcd']&0x82==0x82 and 0<s['hp']<=5 and s['total'] in (12,15,18,21,24),s
    return s
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--baseline',required=True,type=Path);a=ap.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True)
    rom=(ROOT/'roms/PocketDungeon-Test013-B.gbc').read_bytes();base=a.baseline.read_bytes();assert build(base)[0]==rom
    checks=[]
    def test(name,fn):
        try:detail=fn();checks.append(dict(name=name,status='PASS',detail=detail))
        except Exception:checks.append(dict(name=name,status='FAIL',detail=traceback.format_exc()))
        print(checks[-1]['status'],name,checks[-1]['detail'] if checks[-1]['status']=='FAIL' else '',flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'test.gbc';path.write_bytes(rom);ram=Path(str(path)+'.ram')
        def boot(raw=None,keys=()):
            if ram.exists():ram.unlink()
            if raw is not None:ram.write_bytes(raw)
            p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
            for k in keys:p.button_press(k)
            tick(p,180)
            for k in keys:p.button_release(k)
            tick(p,60)
            return p
        def run(raw,fn,keys=()):
            p=boot(raw,keys)
            try:return fn(p)
            finally:
                p.stop(save=True)
                if raw is not None:assert ram.read_bytes()==raw,'unexpected SRAM mutation'
        def shot(p,n):p.screen.image.save(out/(n+'.png'))
        blank=bytes([255])*8192
        def image_checks(p):
            check_state(p,scene=1,availability=0,selection=0)
            im=p.screen.image.convert('RGB');shot(p,'title-no-save')
            assert len(im.getcolors(23040))>=9
            # All 180 consecutive frames rendered; only torch areas change during idle.
            hashes=set();changes=[];prev=im
            for _ in range(180):
                tick(p);now=p.screen.image.convert('RGB')
                assert len(now.getcolors(23040))>=9 and p.memory[0xff40]&0x80
                assert not ImageChops.difference(im.crop((0,96,160,144)),now.crop((0,96,160,144))).getbbox()
                bbox=ImageChops.difference(prev,now).getbbox()
                if bbox:changes.append(bbox)
                hashes.add(now.tobytes());prev=now
            assert len(hashes)>=2 and changes
            assert all(b[1]>=48 and b[3]<=80 for b in changes),changes
            shot(p,'title-torch-phase')
            return {'frames':180,'unique_frames':len(hashes),'changes':changes,'colors':len(im.getcolors(23040))}
        test('Native title, 180-frame idle stability and torch animation',lambda:run(blank,image_checks))
        def no_save(p):
            press(p,'down');check_state(p,scene=1,selection=1,availability=0);shot(p,'continue-disabled')
            press(p,'a');check_state(p,scene=1,selection=1)
            press(p,'start');check_state(p,scene=1,selection=1)
            press(p,'up');p.button_press('a');tick(p,90);check_state(p,scene=1,selection=0);p.button_release('a');tick(p,150);shot(p,'new-game');return game(p)
        test('No save: Continue disabled and hold-to-release New Game',lambda:run(blank,no_save))
        def raw_records(first=None,second=None):
            r=bytearray(blank)
            for i,v in enumerate((first,second)):
                if v is not None:r[i*4096:i*4096+len(v)]=v
            return bytes(r)
        valid=raw_records(fixture(17),fixture(18))
        def menu_valid(p):
            check_state(p,scene=1,selection=0,availability=1,slot=2,sequence=18);shot(p,'title-save-preview')
            press(p,'down');press(p,'a');check_state(p,scene=3);shot(p,'continue-preview')
            press(p,'b');check_state(p,scene=1,selection=0);press(p,'a');check_state(p,scene=2,selection=0);shot(p,'overwrite-default-no')
            press(p,'a');check_state(p,scene=1,selection=0)
            press(p,'a');press(p,'right');check_state(p,scene=2,selection=1);shot(p,'overwrite-yes');press(p,'b');check_state(p,scene=1,selection=0)
            press(p,'start');press(p,'right');p.button_press('start');tick(p,90);check_state(p,scene=2,selection=1);p.button_release('start');tick(p,150);shot(p,'confirmed-game');return game(p)
        test('Valid preview: newest record, Continue notice, cancel/default-No, explicit confirmation and release protection',lambda:run(valid,menu_valid))
        def corrupted(i):
            v=bytearray(fixture(18));v[i]^=1;return bytes(v)
        for i,n in [(0,'magic'),(4,'version'),(5,'length'),(7,'kind'),(12,'payload'),(16,'CRC'),(20,'marker')]:
            test('Fallback from damaged '+n,lambda i=i:run(raw_records(fixture(17),corrupted(i)),lambda p:check_state(p,scene=1,availability=1,slot=1,sequence=17)))
        def incompatible(p):
            check_state(p,scene=1,availability=2,slot=0);shot(p,'incompatible-save');press(p,'down');press(p,'start');check_state(p,scene=1,selection=1);press(p,'up');press(p,'a');check_state(p,scene=2,selection=0);press(p,'b');return check_state(p,scene=1)
        test('Unreadable save protected; Continue not offered; confirmation required',lambda:run(raw_records(corrupted(16),corrupted(20)),incompatible))
        test('Zeroed cartridge is empty',lambda:run(bytes(8192),lambda p:check_state(p,scene=1,availability=0)))
        test('Sequence rollover picks newest',lambda:run(raw_records(fixture(0xffffffff),fixture(0)),lambda p:check_state(p,availability=1,slot=2,sequence=0)))
        test('Equal sequence chooses first record',lambda:run(raw_records(fixture(10),fixture(10)),lambda p:check_state(p,availability=1,slot=1,sequence=10)))
        def held(p):
            p.button_press('down');tick(p,120);check_state(p,selection=1,scene=1);p.button_press('a');tick(p,30);check_state(p,scene=1);p.button_release('down');tick(p,30);check_state(p,scene=1);p.button_release('a');tick(p,8)
            press(p,'up');p.button_press('a');p.button_press('start');tick(p,30);check_state(p,scene=1);p.button_release('a');tick(p,30);check_state(p,scene=1);p.button_release('start');tick(p,10)
            press(p,'start');tick(p,120);return game(p)
        test('Held direction, mixed buttons and partial release cannot activate menu',lambda:run(blank,held))
        # Actual manual selection and quick tests with existing cold-boot key chords.
        def quick(p,bid,hp):
            assert p.memory[0xc012]==hp,'boss HP'
            return check_state(p,scene=0,boss=bid,room=8,quick=0)
        for d,bid,hp in [('left',1,8),('up',2,12),('right',3,16)]:
            test('Quick cold boot '+d,lambda d=d,bid=bid,hp=hp:run(valid,lambda p:quick(p,bid,hp),('start',d)))
            test('Manual selection '+d,lambda d=d,bid=bid:run(valid,lambda p:check_state(p,scene=0,boss=0,manual=bid),('select',d)))
        def random_quick(p):
            q=state(p);assert q['scene']==0 and q['boss'] in (1,2,3) and q['room']==8,q
            assert p.memory[0xc012]=={1:8,2:12,3:16}[q['boss']],q
            return q
        test('START alone launches a random quick encounter only at cold boot',lambda:run(valid,random_quick,('start',)))
        for k,count in [('right',12),('left',15),('up',18),('down',21),('a',24)]:
            test('Cold boot dungeon size '+str(count//3),lambda k=k,count=count:run(valid,lambda p:check_state(p,scene=0,boss=0,total=count),(k,)))
        # Cold boot Select held alone opens menu; it must be released before handling input.
        test('SELECT-alone cold boot still opens title',lambda:run(blank,lambda p:check_state(p,scene=1,selection=0),('select',)))
    summary={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL')}
    report={'summary':summary,'checks':checks,'rom_sha256':sha(rom),'baseline_sha256':sha(base),'pyboy':version('pyboy'),'limitations':['PDSV records are synthetic and read-only; Continue displays explicit preview notice.','All menu input is real emulator button input; SRAM fixtures are deliberately generated.','No physical hardware test.']}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');(out/'report.md').write_text('# Phase 7.0-B title and menu\n\n'+str(summary)+'\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
    return int(summary['FAIL']>0)
if __name__=='__main__':raise SystemExit(main())
