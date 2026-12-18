#!/usr/bin/env python3
"""Live 014-A pause menu tests. Exact stable C saves, real button navigation.
No live ROM patches; controlled fixtures are explicitly marked.
"""
import argparse,hashlib,json,sys,tempfile,traceback
from pathlib import Path
from contextlib import contextmanager
from importlib.metadata import version
from pyboy import PyBoy
ROOT=Path(__file__).resolve().parents[1]
C=ROOT.parent/'phase70c'
if not C.exists():C=ROOT.parent/'test013c'
A=ROOT.parent/'phase70'
if not A.exists():A=ROOT.parent/'test013a'
sys.path.insert(0,str(C/'tests'));sys.path.insert(0,str(A/'frozen/tests'))
from phase70c_persistence import tick,wait,press,state,expect,payload,parse,pack,record,start,continue_run,checkpoint as old_checkpoint,STAGE,RECLEN,BODY,SEQ,BLANK
from phase631_capture import read_vram
from PIL import Image
ACTIVE,SEL,DIALOG,REASON,NOTICE=range(0xcf5b,0xcf60)
CAND=ROOT/'roms/PocketDungeon-Test014-A.gbc'
BASE=C/'roms/PocketDungeon-Test013-C.gbc'
def step(p,k,hold=10,after=12):press(p,k,hold,after)
def paused(p,sel=None,reason=None,dialog=None):
    m=p.memory;assert m[ACTIVE]==1 and m[0xff40]==0x89,(state(p),list(m[ACTIVE:NOTICE+1]))
    if sel is not None:assert m[SEL]==sel,(m[SEL],sel)
    if reason is not None:assert m[REASON]==reason,(m[REASON],reason)
    if dialog is not None:assert m[DIALOG]==dialog,(m[DIALOG],dialog)
def open_pause(p):
    p.button_press('start');lat=wait(p,lambda:p.memory[ACTIVE] and p.memory[0xff40]==0x89,15)
    p.button_release('start');tick(p,10);paused(p,0)
    return lat
def choose(p,n):
    paused(p)
    while p.memory[SEL]!=n:step(p,'down')
    paused(p,n)
def confirm(p):step(p,'a')
def resume(p,k='b'):
    step(p,k,after=4);wait(p,lambda:p.memory[ACTIVE]==0 and p.memory[0xff40]==0x93)
def pal(p):
    m=p.memory;old=m[0xff68];r=[]
    for i in range(56,64):m[0xff68]=i;r.append(m[0xff69])
    m[0xff68]=old
    return bytes(r)
def model(p):
    m=p.memory
    return bytes(m[0xc000:0xc060])+bytes(m[0xc180:0xc300])
def active_graphics(p):
    return b''.join(read_vram(p,b,lo,hi) for b in (0,1) for lo,hi in [(0x8000,0x9000),(0x9800,0x9c00)])
def sequence(p):return state(p)['seq']
def newest(raw):
    candidates=[]
    for i in (0,1):
        try:candidates.append(parse(raw,i))
        except AssertionError:pass
    assert candidates
    return max(candidates,key=lambda r:r[0])
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    checks=[];counter=0;facts={}
    with tempfile.TemporaryDirectory(prefix='phase80a-pause-') as td:
        @contextmanager
        def boot(rom=CAND,raw=BLANK,keys=()):
            nonlocal counter
            counter+=1;path=Path(td)/f'run-{counter}.gbc';path.write_bytes(rom.read_bytes())
            ram=Path(str(path)+'.ram');ram.write_bytes(raw)
            p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
            try:
                for k in keys:p.button_press(k)
                tick(p,240)
                for k in keys:p.button_release(k)
                if keys:tick(p,60)
                yield p,ram
            finally:p.stop(save=True)
        def shot(p,name):p.screen.image.save(out/(name+'.png'))
        def test(name,fn):
            try:d=fn();checks.append(dict(name=name,status='PASS',detail=d))
            except Exception:checks.append(dict(name=name,status='FAIL',detail=traceback.format_exc()))
            print(checks[-1]['status'],name,checks[-1]['detail'] if checks[-1]['status']=='FAIL' else '',flush=True)
        def freeze():
            with boot() as (p,ram):
                start(p);expect(p,seq=1)
                before=pal(p)
                p.button_press('start');lat=wait(p,lambda:p.memory[ACTIVE] and p.memory[0xff40]==0x89,15)
                tick(p,10);paused(p,0,0,0);frozen=model(p);vr=active_graphics(p);oam=bytes(p.memory[0xfe00:0xfea0]);image=p.screen.image.copy()
                # Every visible menu label must have non-background pixels;
                # catches invisible palette entry and missing row errors.
                for r in (1,4,6,8,10,12,16,17):
                    patch=image.crop((0,r*8,160,(r+1)*8))
                    assert len(patch.getcolors(1280))>=2,(r,patch.getcolors(1280))
                tick(p,180);paused(p,0)
                assert model(p)==frozen and active_graphics(p)==vr and bytes(p.memory[0xfe00:0xfea0])==oam
                assert p.screen.image.tobytes()==image.tobytes() and sequence(p)==1
                shot(p,'pause-menu')
                p.button_release('start');tick(p,5)
                # resume with START, prove still unpaused after release
                resume(p,'start');assert pal(p)==before,(pal(p),before)
                shot(p,'resume-dungeon')
                assert p.memory[ACTIVE]==0
                return dict(open_frames=lat,frozen_frames=180,model_bytes=len(frozen),active_tile_maps_bytes=len(vr),oam_preserved=True,menu_rows_visible=8,palette_restored=True)
        test('Responsive pause, complete visible menu, 180-frame state and graphics freeze, palette restoration',freeze)
        def save():
            with boot() as (p,ram):
                start(p);p.button_press('right');tick(p,9);p.button_release('right');tick(p,5)
                open_pause(p);choose(p,1);before=sequence(p)
                p.button_press('a');wait(p,lambda:sequence(p)==before+1,120);tick(p,100)
                paused(p,1,0,0);assert p.memory[NOTICE]==1 and sequence(p)==before+1
                p.button_release('a');tick(p,12)
                expected=bytes(p.memory[STAGE+12:STAGE+BODY]);assert expected==payload(p)
                shot(p,'save-success');resume(p);expect(p,seq=before+1)
            raw=ram.read_bytes();assert newest(raw)==(before+1,1,expected)
            with boot(raw=raw) as (p,ram2):
                expect(p,scene=1,avail=1);_,rest=continue_run(p);assert rest==expected
            assert ram2.read_bytes()==raw
            facts['new_raw']=raw;facts['new_expected']=expected
            return dict(seq=before+1,held_confirm_frames=100,exact_268_bytes=True,cold_restart=True)
        test('Save commits once despite held A, stays paused, and cold Continue restores exact payload',save)
        def compatibility():
            with boot(BASE) as (p,ram):
                start(p);p.button_press('right');tick(p,7);p.button_release('right');tick(p,8)
                old_checkpoint(p);old=bytes(p.memory[STAGE+12:STAGE+BODY])
            source=ram.read_bytes();assert newest(source)==(2,1,old)
            with boot(raw=source) as (p,ram):
                expect(p,scene=1,avail=1,seq=2);_,rest=continue_run(p);assert rest==old
                # controlled valid economy/equipment fixture to verify backward save compatibility.
                m=p.memory;m[0xc020]=8;m[0xc021]=4;m[0xc022]=2;m[0xc023]=1;m[0xc059]=2;m[0xc002]=4
                open_pause(p);choose(p,2);p.button_press('a');wait(p,lambda:sequence(p)==3,120)
                expected=bytes(p.memory[STAGE+12:STAGE+BODY]);tick(p,60);assert p.memory[ACTIVE]==1 and p.memory[0xcf64]==0
                p.button_release('a');wait(p,lambda:p.memory[0xcf64]==1,120);tick(p,12)
                expect(p,scene=1,avail=1,seq=3);shot(p,'save-and-quit-title')
                _,rest=continue_run(p);assert rest==expected;expect(p,gold=48,weapon=2,armor=1,potions=2,hp=4)
                shot(p,'save-and-quit-continue')
            new=ram.read_bytes();assert newest(new)==(3,1,expected)
            with boot(BASE,raw=new) as (p,ram):
                expect(p,scene=1,avail=1,seq=3);_,rest=continue_run(p);assert rest==expected
            assert ram.read_bytes()==new
            return dict(old_rom_read=True,new_rom_read=True,backward_compatibility=True,exact_payload_bytes=len(expected),held_a_frames=60,controlled_equipment_fixture=True)
        test('Bidirectional Test013 save compatibility, Save & Quit, release gating, title Continue',compatibility)
        def discard():
            with boot() as (p,ram):
                start(p);initial=bytes(p.memory[STAGE+12:STAGE+BODY]);before=sequence(p)
                # Controlled unsaved state different from the real initial checkpoint.
                p.memory[0xc020]=7;p.memory[0xc002]=3
                open_pause(p);choose(p,3);confirm(p);paused(p,0,0,1);shot(p,'return-confirmation')
                confirm(p);paused(p,3,0,0);expect(p,seq=before,gold=7,hp=3)
                confirm(p);paused(p,0,0,1);step(p,'down');paused(p,1,0,1)
                step(p,'b');paused(p,3,0,0)
                confirm(p);paused(p,0,0,1);step(p,'down');paused(p,1,0,1)
                p.button_press('a');tick(p,100);assert p.memory[ACTIVE]==1
                p.button_release('a');wait(p,lambda:p.memory[0xcf64]==1 and p.memory[0xff40]==0x91,120);tick(p,8);expect(p,seq=before,avail=1)
                _,rest=continue_run(p);assert rest==initial;expect(p,gold=0,hp=5)
                shot(p,'discard-restored')
            raw=ram.read_bytes();assert newest(raw)==(before,1,initial)
            return dict(default_no=True,b_cancel=True,held_yes_release=True,discard_restores_last_checkpoint=True,controlled_unsaved_fixture=True)
        test('Return to Title defaults to No, B cancels, explicit Yes discards unsaved changes',discard)
        def failure():
            with boot() as (p,ram):
                start(p);initial=bytes(p.memory[STAGE+12:STAGE+BODY]);before=sequence(p)
                # Invalid gold digit forces original semantic validation to refuse commit.
                p.memory[0xc020]=10;open_pause(p);choose(p,2);confirm(p);paused(p,2,0,0)
                assert p.memory[NOTICE]==2 and p.memory[0xcf45]==2 and sequence(p)==before
                tick(p,30);assert p.memory[0xcf64]==0;shot(p,'save-failed')
                p.memory[0xc020]=0;confirm(p);wait(p,lambda:p.memory[0xcf64]==1,120)
                expect(p,seq=before+1,avail=1)
            raw=ram.read_bytes();assert newest(raw)[:2]==(before+1,1) and parse(raw,0)==(before,1,initial)
            return dict(validation_failure_fixture=True,remains_paused=True,no_invalid_commit=True,retry_success=True,old_record_intact=True)
        test('Save & Quit failure remains paused, protects earlier record, and supports successful retry',failure)
        def attack():
            with boot() as (p,ram):
                start(p);p.button_press('a');wait(p,lambda:p.memory[0xc007]!=0,20);p.button_release('a')
                open_pause(p);paused(p,0,2,0);before=sequence(p);attacktime=p.memory[0xc007]
                choose(p,1);confirm(p);paused(p,1,2,0);assert p.memory[NOTICE]==3 and sequence(p)==before
                choose(p,2);confirm(p);paused(p,2,2,0);assert p.memory[0xc007]==attacktime and sequence(p)==before
                shot(p,'attack-save-blocked');resume(p);wait(p,lambda:p.memory[0xc007]==0,120)
                open_pause(p);paused(p,0,0,0);choose(p,1);confirm(p);assert sequence(p)==before+1
            return dict(attack_frozen=True,save_refused=True,save_after_attack=True)
        test('Pause during an active slash freezes attack; Save and Save & Quit blocked until safe',attack)
        def bosses():
            assert 'new_raw' in facts
            raw=facts['new_raw'];observed=[]
            for d,bid,hp in [('left',1,8),('up',2,12),('right',3,16)]:
                with boot(raw=raw,keys=('start',d)) as (p,ram):
                    expect(p,boss=bid,room=8,mode=0);assert p.memory[ACTIVE]==0
                    open_pause(p);paused(p,0,1,0);before=model(p);seq=sequence(p)
                    choose(p,1);confirm(p);paused(p,1,1,0);assert p.memory[NOTICE]==3
                    choose(p,2);confirm(p);paused(p,2,1,0)
                    assert sequence(p)==seq and model(p)==before
                    shot(p,'boss-'+d+'-pause')
                    choose(p,3);confirm(p);paused(p,0,1,1);shot(p,'boss-'+d+'-confirm')
                    step(p,'b');resume(p);expect(p,boss=bid,room=8)
                    open_pause(p);choose(p,3);confirm(p);step(p,'down');confirm(p);wait(p,lambda:p.memory[0xcf64]==1,120)
                    expect(p,avail=1,seq=newest(raw)[0]);observed.append(bid)
                assert ram.read_bytes()==raw
            return dict(bosses=observed,all_production_sram_bytes_unchanged=True,all_pause_resume=True,all_return_to_title=True)
        test('All three quick bosses pause, resume, refuse saves, and return to title without modifying production SRAM',bosses)
        def normal_boss():
            with boot() as (p,ram):
                start(p);m=p.memory
                # Controlled cleared dungeon, then real D-pad entry via the actual gate.
                m[0xc024]=m[0xc19f];m[0xc000]=80;m[0xc001]=144;m[0xc004]=32
                p.button_press('down');wait(p,lambda:m[0xc055]==8 and m[0xc05f]!=0,120);p.button_release('down')
                wait(p,lambda:sequence(p)==2);tick(p,8);checkpoint=bytes(m[STAGE+12:STAGE+BODY])
                open_pause(p);paused(p,0,1,0);choose(p,2);confirm(p);assert sequence(p)==2 and p.memory[NOTICE]==3
                choose(p,3);confirm(p);step(p,'down');confirm(p);wait(p,lambda:m[0xcf64]==1,120);expect(p,seq=2,avail=1)
                _,rest=continue_run(p);assert rest==checkpoint;expect(p,room=0,boss=0)
                shot(p,'boss-checkpoint-continue')
            assert newest(ram.read_bytes())==(2,1,checkpoint)
            return dict(controlled_completed_dungeon=True,natural_entry=True,preboss_checkpoint=True,save_refused=True,return_title_continue=True)
        test('Normal boss arena pre-entry checkpoint survives pause/quit and restores before arena',normal_boss)
        def diagnostic():
            raw=facts['new_raw']
            with boot(raw=raw,keys=('right',)) as (p,ram):
                expect(p,mode=0,total=12);open_pause(p);paused(p,0,3,0)
                choose(p,1);confirm(p);assert p.memory[NOTICE]==3
                choose(p,2);confirm(p);assert p.memory[NOTICE]==3
                choose(p,3);confirm(p);step(p,'down');confirm(p);wait(p,lambda:p.memory[0xcf64]==1,120)
                expect(p,avail=1,seq=newest(raw)[0]);shot(p,'diagnostic-returns-title')
            assert ram.read_bytes()==raw
            return 'Normal-size diagnostic cannot save/overwrite production SRAM; returns to normal title'
        test('Diagnostic dungeon save isolation and return to title',diagnostic)
        def repeats():
            with boot() as (p,ram):
                start(p)
                traces=[]
                for i in range(10):
                    # Protect from unrelated enemy damage while repeatedly testing UI.
                    p.memory[0xc004]=32
                    lat=open_pause(p);resume(p,['b','start','a'][i%3]);assert p.memory[ACTIVE]==0
                    traces.append(lat)
                before=tuple(p.memory[0xc000:0xc002]);p.button_press('right');tick(p,8);p.button_release('right');tick(p,4)
                after=tuple(p.memory[0xc000:0xc002]);assert after!=before,(before,after)
                shot(p,'after-ten-pauses');assert sequence(p)==1
            return dict(cycles=10,open_frames=traces,movement_restored=True,invulnerability_fixture=True)
        test('Ten pause/resume cycles; A, B and START resume, movement remains responsive',repeats)
    totals={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
    report=dict(rom_sha256=hashlib.sha256(CAND.read_bytes()).hexdigest(),baseline_sha256=hashlib.sha256(BASE.read_bytes()).hexdigest(),versions={p:version(p) for p in ('pyboy','Pillow','numpy')},summary=totals,checks=checks,limitations=['Physical cartridge/power interruption untested; failed save simulated by invalid field.', 'Controlled equipment, completion and invulnerability fixtures identified above.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'report.md').write_text('# Phase 8.0-A — pause and Save & Quit\n\n'+str(totals)+'\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
    return int(bool(totals['FAIL']))
if __name__=='__main__':raise SystemExit(main())
