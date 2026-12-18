#!/usr/bin/env python3
"""Live Gate A. All primary writes are driven by ROM code and cold-boot input.
Each worker is a new process. No load_state/save_state or cartridge RAM injection.
File edits in corruption scenarios are separate synthetic fixtures.
"""
import argparse, hashlib, json, subprocess, sys, tempfile, traceback
from pathlib import Path
from importlib.metadata import version

ROOT=Path(__file__).resolve().parents[1]
A_ROOT=ROOT.parent/'phase70'
if not A_ROOT.exists():A_ROOT=ROOT.parent/'test013a'
sys.path.insert(0,str(A_ROOT/'build'))
sys.path.insert(0,str(ROOT/'tools'))
from build_test013b import build as build_b
from title_adapter import install
from build_test013a import (BASE_SHA,MAIL,STATUS,SLOT,SEQ,BANK3,RECORD_BYTES,SRAM_BYTES,MARK,probe_record,selected,sha,build)
ROMNAME='PocketDungeon-Test013-B.gbc'

def tick(p,n=1):
    if not p.tick(n,render=True):raise RuntimeError('PyBoy stopped')

def worker(a):
    install(sha((ROOT/'roms'/ROMNAME).read_bytes()))
    from pyboy import PyBoy
    p=PyBoy(str(a.rom),window='null',sound_emulated=False);p.set_emulation_speed(0)
    keys=[k for k in a.keys.split(',') if k]
    try:
        for k in keys:p.button_press(k)
        tick(p,180)
        for k in keys:p.button_release(k)
        tick(p,60)
        m=p.memory
        state=dict(signature=bytes(m[MAIL:MAIL+4]).hex(),status=m[STATUS],slot=m[SLOT],
                   sequence=int.from_bytes(bytes(m[SEQ:SEQ+4]),'little'),bank3=m[BANK3],
                   room=m[0xc055],boss=m[0xc05f],hp=m[0xc002],boss_hp=m[0xc012],lcd=m[0xff40],
                   kills=m[0xc024],enemy_total=m[0xc19f],terminal=m[0xc054],
                   position=[m[0xc000],m[0xc001]],colors=len(p.screen.image.convert('RGB').getcolors(23040) or []))
        p.screen.image.save(a.output.with_suffix('.png'))
        a.output.write_text(json.dumps(state,indent=2)+'\n')
    finally:p.stop(save=True)

def run_suite(out,rom,base):
    out.mkdir(parents=True,exist_ok=True);checks=[];detail={}
    def check(n,fn):
        try:d=fn();checks.append(dict(name=n,status='PASS',detail=d))
        except Exception:checks.append(dict(name=n,status='FAIL',detail=traceback.format_exc()))
    def run(path,name,keys=()):
        dest=out/(name+'.json')
        call=[sys.executable,str(Path(__file__).resolve()),'--worker','--rom',str(path),'--output',str(dest),'--keys',','.join(keys)]
        result=subprocess.run(call,capture_output=True,text=True,timeout=90)
        (out/(name+'.log')).write_text(result.stdout+result.stderr)
        if result.returncode:raise RuntimeError(f'worker failed: {name}: {result.stderr[-2000:]}')
        data=json.loads(dest.read_text());detail[name]=data
        return data
    def assert_game(s,boss=0,hp=None,allow_travel=False):
        assert s['lcd']&0x82==0x82 and s['colors']>1 and s['terminal']==0 and s['hp']>0,s
        assert s['boss']==boss and (0<=s['room']<s['enemy_total']//3 if allow_travel and not boss else s['room']==(8 if boss else 0)),s
        if hp is not None:assert s['boss_hp']==hp,s
        if not boss:assert s['enemy_total'] in (12,15,18,21,24),s
    def assert_probe(s,status,slot,seq):
        assert (s['signature'],s['status'],s['slot'],s['sequence'],s['bank3'])==('50443133',status,slot,seq,0xd3),s
    with tempfile.TemporaryDirectory(prefix='pd013-live-') as tmp:
        tmp=Path(tmp);path=tmp/ROMNAME;path.write_bytes(rom);ref=tmp/'baseline.gbc';ref.write_bytes(base)
        ram=Path(str(path)+'.ram')
        def read_ram():
            assert ram.is_file(),'PyBoy did not flush cartridge .ram'
            data=ram.read_bytes();assert len(data)==SRAM_BYTES,('RAM file size',len(data))
            return data
        def clean():
            if ram.exists():ram.unlink()
        def primary():
            clean()
            r=run(ref,'reference-normal');assert_game(r)
            s=run(path,'candidate-empty');assert_game(s);assert_probe(s,0,0,0)
            blank=read_ram()
            assert selected(blank)==(0,0)
            s=run(path,'candidate-write-a',('b','select'));assert_game(s);assert_probe(s,2,1,1)
            a=read_ram();assert a[:21]==probe_record(1) and a[21:]==blank[21:]
            s=run(path,'candidate-reopen-a');assert_game(s);assert_probe(s,1,1,1);assert read_ram()==a
            s=run(path,'candidate-write-b',('b','select'));assert_game(s);assert_probe(s,2,2,2)
            b=read_ram();assert b[4096:4096+21]==probe_record(2) and b[:4096]==a[:4096]
            s=run(path,'candidate-reopen-b');assert_game(s);assert_probe(s,1,2,2);assert read_ram()==b
            s=run(path,'candidate-write-a-again',('b','select'));assert_game(s);assert_probe(s,2,1,3)
            c=read_ram();assert c[:21]==probe_record(3) and c[4096:]==b[4096:]
            s=run(path,'candidate-reopen-a-again');assert_game(s);assert_probe(s,1,1,3);assert read_ram()==c
            (out/'synthetic-probe.ram').write_bytes(c)
            return dict(graceful_flush_bytes=len(c),sha256=sha(c),writes=3,independent_reopens=3,save_states_used=False)
        check('Actual ROM writes three checkpoints and fresh processes reload battery RAM only',primary)
        def corrupt():
            # Externally construct only synthetic probe fixtures. These are not natural interrupted writes.
            orig=bytearray([0xff]*SRAM_BYTES);orig[:21]=probe_record(7);orig[4096:4117]=probe_record(8)
            scenarios=[('bad-marker',4116),('bad-crc',4112),('bad-magic',4096),('bad-length',4101),('bad-version',4100),('bad-payload',4108)]
            for name,i in scenarios:
                raw=bytearray(orig);raw[i]^=1;ram.write_bytes(raw)
                s=run(path,'corrupt-'+name);assert_game(s);assert_probe(s,1,1,7);assert read_ram()==raw
            for name,v in [('all-zero',0),('all-ff',255)]:
                raw=bytes([v])*SRAM_BYTES;ram.write_bytes(raw);s=run(path,name);assert_game(s);assert_probe(s,0,0,0);assert read_ram()==raw
            raw=bytearray(orig);raw[4096+20]=0;raw[20]=0;ram.write_bytes(raw)
            s=run(path,'both-uncommitted');assert_probe(s,0,0,0);assert read_ram()==raw
            raw=bytearray(orig);raw[:4]=b'PDSV';ram.write_bytes(raw)
            s=run(path,'production-magic-refused',('b','select'));assert_probe(s,3,2,8);assert read_ram()==raw
            return {'corruption_cases':10,'all_read_only_or_refused':True}
        check('Actual ROM rejects corrupt records and recovers previous complete record',corrupt)
        def diagnostics():
            raw=bytearray([0xff]*SRAM_BYTES);raw[:21]=probe_record(5);raw=bytes(raw);ram.write_bytes(raw)
            cases=[('slime','left',1,8),('knight','up',2,12),('dragon','right',3,16)]
            for name,dir,bid,hp in cases:
                s=run(path,'quick-'+name,('start',dir));assert_game(s,bid,hp);assert_probe(s,1,1,5);assert read_ram()==raw
            for name,keys,total in [('rooms4',('right',),12),('rooms5',('left',),15),('rooms6',('up',),18),('rooms7',('down',),21),('rooms8',('a',),24)]:
                s=run(path,name,keys);assert_game(s,allow_travel=True);assert_probe(s,1,1,5);assert s['enemy_total']==total,s;assert read_ram()==raw
            return {'quick_bosses':3,'dungeon_sizes':5,'battery_file_unchanged':True}
        check('Cold boot quick bosses and all size controls do not change the saved probe',diagnostics)
        def unchanged_after_restart():
            from pyboy import PyBoy
            raw=bytearray([0xff]*SRAM_BYTES);raw[:21]=probe_record(15);raw=bytes(raw);ram.write_bytes(raw)
            p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
            p.button_press('start');p.button_press('left');tick(p,180);p.button_release('start');p.button_release('left');tick(p,60)
            try:
                assert p.memory[0xc05f]==1
                # Controlled terminal fixture, not a naturally earned victory.
                p.memory[0xc012]=0
                for _ in range(240):
                    tick(p)
                    if p.memory[0xc054] and p.memory[0xc057]:break
                else:raise AssertionError('victory not entered')
                tick(p,16);p.button_press('start')
                for _ in range(90):
                    tick(p)
                    if p.memory[0xc054]==0 and p.memory[0xc05f]==0 and p.memory[0xc055]==0:break
                else:raise AssertionError('victory restart did not reset')
                p.button_release('start');tick(p,60)
                assert p.memory[0xc05f]==0 and p.memory[0xc054]==0 and p.memory[0xc055]==0
                p.screen.image.save(out/'restart-sram-isolation.png')
            finally:p.stop(save=True)
            assert read_ram()==raw
            return 'Actual diagnostic victory restart leaves cartridge RAM byte-identical (controlled boss HP fixture).'
        check('Victory restart does not execute the write probe or mutate SRAM',unchanged_after_restart)
    return dict(mode='live PyBoy, isolated cartridge file',versions={p:version(p) for p in ('pyboy','Pillow','numpy')},
                rom_sha256=sha(rom),base_sha256=sha(base),checks=checks,boot_captures=detail,
                limitations=['Synthetic probe records, not game saves or Continue.','Corruption cases are file fixtures; instruction harness handles per-store simulated cuts.','Graceful PyBoy flush does not prove physical battery or abrupt OS power-loss durability.','Restart fixture injects boss HP zero.'])

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--worker',action='store_true');ap.add_argument('--rom',type=Path);ap.add_argument('--keys',default='');ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    if a.worker:worker(a);return 0
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    try:
        rom=(ROOT/'roms'/ROMNAME).read_bytes();base=(A_ROOT/'roms'/'PocketDungeon-Test012.4f.1.gbc').read_bytes()
        assert build_b(build(base)[0])[0]==rom
        r=run_suite(out,rom,base)
    except Exception:r=dict(mode='live PyBoy',checks=[dict(name='Live preflight/execution',status='FAIL',detail=traceback.format_exc())])
    summary={s:sum(c['status']==s for c in r['checks']) for s in ('PASS','FAIL')}
    r['summary']=summary;(out/'report.json').write_text(json.dumps(r,indent=2)+'\n')
    (out/'report.md').write_text('# Phase 7.0-B cartridge persistence\n\n'+str(summary)+'\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in r['checks'])+'\n')
    for c in r['checks']:print(c['status'],c['name'],c['detail'] if c['status']=='FAIL' else '')
    return int(summary['FAIL']>0)
if __name__=='__main__':raise SystemExit(main())
