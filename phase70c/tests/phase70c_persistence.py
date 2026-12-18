#!/usr/bin/env python3
"""Live production SRAM regression. Natural combat/doors and cold Continue;
separate labeled synthetic corruption, controlled terminal and equipment fixtures."""
import argparse,json,sys,tempfile,traceback,subprocess
from pathlib import Path
from importlib.metadata import version
from pyboy import PyBoy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_test013c import *
ROM='PocketDungeon-Test013-C.gbc'
BLANK=bytes([255])*8192
def tick(p,n=1):assert p.tick(n,render=True)
def wait(p,pred,limit=300):
    for i in range(limit):
        tick(p)
        if pred():return i+1
    raise AssertionError('condition timeout: '+str(state(p)))
def press(p,k,hold=8,after=12):
    p.button_press(k);tick(p,hold);p.button_release(k);tick(p,after)
def state(p):
    m=p.memory
    return dict(scene=m[SCENE],avail=m[AVAIL],slot=m[SLOT],seq=int.from_bytes(bytes(m[SEQ:SEQ+4]),'little'),mode=m[MODE],loaded=m[LOADED],result=m[RESULT],lcd=m[0xff40],room=m[0xc055],boss=m[0xc05f],hp=m[0xc002],position=list(m[0xc000:0xc002]),gold=m[0xc020]+10*m[0xc021],weapon=m[0xc022],armor=m[0xc023],potions=m[0xc059],kills=m[0xc024],total=m[0xc19f],terminal=m[0xc054],victory=m[0xc057])
def expect(p,**kwargs):
    s=state(p);assert all(s[k]==v for k,v in kwargs.items()),(kwargs,s);return s
def payload(p):return b''.join(bytes(p.memory[adr:adr+n]) for adr,n in FIELDS)
def parse(raw,i):
    v=raw[i*4096:i*4096+RECLEN]
    assert v[:7]==PROD and v[-1]==165 and zlib.crc32(v[:BODY])==int.from_bytes(v[BODY:BODY+4],'little'),v[:12].hex()
    return (int.from_bytes(v[8:12],'little'),v[7],v[12:BODY])
def pack(a,b=None):
    r=bytearray(BLANK)
    for i,v in enumerate((a,b)):
        if v is not None:r[i*4096:i*4096+len(v)]=v
    return bytes(r)
def start(p):
    press(p,'a',after=2)
    wait(p,lambda:p.memory[RESULT]==1 and p.memory[0xff40]==0x93 and not p.memory[SCENE])
    expect(p,room=0,boss=0,mode=1)
def continue_run(p):
    press(p,'down');expect(p,scene=1,avail=1)
    p.button_press('a');tick(p,8);p.button_release('a')
    frames=wait(p,lambda:p.memory[LOADED]==1)
    restored=payload(p)
    wait(p,lambda:p.memory[0xff40]==0x93)
    # At first LCD enable the current room actor arrays must match the saved
    # canonical record, before gameplay resumes.
    room=restored[8];r=restored[52+room*27:52+(room+1)*27]
    assert bytes(p.memory[0xc010:0xc019])+bytes(p.memory[0xc030:0xc042])==r,'active actors did not restore'
    tick(p,8)
    assert len(p.screen.image.convert('RGB').getcolors(23040))>=8,'restored gameplay not visible'
    return frames,restored
def checkpoint(p):
    # Let any attack/hurt animation finish. No synthetic state injection here.
    wait(p,lambda:p.memory[0xc007]==0)
    old=state(p)['seq'];oldpos=state(p)['position']
    p.button_press('start');frames=wait(p,lambda:state(p)['seq']!=old,120)
    p.button_release('start');tick(p,3);expect(p,result=1)
    return frames,oldpos
def worker(a):
    p=PyBoy(str(a.worker),window='null',sound_emulated=False);p.set_emulation_speed(0)
    try:
        tick(p,240);s=state(p);frames,g=continue_run(p)
        a.output.write_text(json.dumps(dict(title=s,restored=g.hex(),frames=frames,game=state(p))))
        p.screen.image.save(a.output.with_suffix('.png'))
    finally:p.stop(save=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--worker',type=Path);a=ap.parse_args()
    if a.worker:worker(a);return 0
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    rom=(ROOT/'roms'/ROM).read_bytes()
    bdir=ROOT.parent/'phase70b'
    if not bdir.exists():bdir=ROOT.parent/'test013b'
    base=(bdir/'roms'/'PocketDungeon-Test013-B.gbc').read_bytes()
    assert build(base)[0]==rom
    checks=[];facts={}
    def test(name,fn):
        try:detail=fn();checks.append(dict(name=name,status='PASS',detail=detail))
        except Exception:checks.append(dict(name=name,status='FAIL',detail=traceback.format_exc()))
        print(checks[-1]['status'],name,checks[-1]['detail'] if checks[-1]['status']=='FAIL' else '',flush=True)
    with tempfile.TemporaryDirectory(prefix='phase70c-') as d:
        path=Path(d)/ROM;path.write_bytes(rom);ram=Path(str(path)+'.ram')
        def boot(raw=BLANK,keys=(),delay=240):
            if raw is None:ram.unlink(missing_ok=True)
            else:ram.write_bytes(raw)
            p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
            for k in keys:p.button_press(k)
            tick(p,delay)
            for k in keys:p.button_release(k)
            if keys:tick(p,60)
            return p
        def close(p):
            p.stop(save=True);r=ram.read_bytes();assert len(r)==8192
            return r
        def shot(p,name):p.screen.image.save(out/(name+'.png'))
        def title_only(raw,**kwargs):
            p=boot(raw)
            try:s=expect(p,scene=1,**kwargs)
            finally:assert close(p)==raw,'title changed SRAM'
            return s
        def natural():
            p=boot()
            try:
                expect(p,scene=1,avail=0);shot(p,'title-empty')
                press(p,'down');press(p,'a');expect(p,scene=1,avail=0)
                press(p,'up');start(p)
                s=state(p);assert s['hp']>0 and s['seq']==1
                first=bytes(p.memory[STAGE:STAGE+RECLEN]);initial=parse(pack(first),0)
                assert initial[0:2]==(1,1) and initial[2][2]==5
                # Attack using real button input while moving to enemies.
                p.button_press('right');tick(p,12);p.button_release('right')
                p.button_press('a');wait(p,lambda:p.memory[0xc024]>=3,240);p.button_release('a')
                tick(p,20);s=state(p);assert s['kills']==3 and s['hp']>0,s
                # Natural pathfinding through the actual room geometry.
                from collections import deque
                m=p.memory;keys=('left','right','up','down');dirs=((-1,0),(1,0),(0,-1),(0,1))
                rect=tuple(m[0xc188:0xc18c]);pos=lambda:tuple(m[0xc000:0xc002])
                def walk(goals):
                    prev={pos():None};q=deque(prev);end=None
                    while q:
                        u=q.popleft()
                        if u in goals:end=u;break
                        for i,(dx,dy) in enumerate(dirs):
                            v=(u[0]+dx,u[1]+dy)
                            if v in prev or not(17<=v[0]<=151 and 25<=v[1]<=143) or rect[0]<v[0]<=rect[1] and rect[2]<v[1]<=rect[3]:continue
                            prev[v]=(u,i);q.append(v)
                    assert end is not None,(goals,rect,pos())
                    seq=[];u=end
                    while prev[u] is not None:u,i=prev[u];seq.append(i)
                    for i in seq[::-1]:
                        old=pos();p.button_press(keys[i]);tick(p);p.button_release(keys[i]);tick(p,3)
                        assert pos()==(old[0]+dirs[i][0],old[1]+dirs[i][1]),(old,pos(),keys[i])
                if not s['gold']:
                    drops=[tuple(m[0xc030+i:0xc033+i]) for i in (0,6,12)]
                    goals={(x+dx,y+dy) for x,y,f in drops if f for dx in range(-3,4) for dy in range(-3,4)}
                    walk(goals);tick(p,10)
                s=state(p);assert s['gold']>0,s
                # Freeze input and save; held START must produce exactly one commit.
                frames,xy=checkpoint(p);expect(p,slot=2,seq=2)
                shot(p,'checkpoint-after-combat')
                p.button_press('start');wait(p,lambda:state(p)['seq']==3);tick(p,100);expect(p,seq=3);p.button_release('start');tick(p,4)
                # Walk through actual doorway without position or health injection.
                graph=list(m[0xc1a0:0xc1a4]);di=next(i for i,x in enumerate(graph) if x!=255)
                goal=((20,80),(148,80),(80,28),(80,140))[di]
                walk({goal})
                p.button_press(keys[di]);wait(p,lambda:p.memory[0xc055]==graph[di],60);p.button_release(keys[di])
                wait(p,lambda:p.memory[0xff40]==0x93);tick(p,8)
                expect(p,room=graph[di]);checkpoint(p);expect(p,seq=4,slot=2)
                shot(p,'checkpoint-second-room')
                canonical=bytes(p.memory[STAGE+12:STAGE+BODY]);observed=payload(p)
                assert canonical==observed,(canonical.hex(),observed.hex())
                s=state(p);assert s['kills']==3 and s['room']!=0 and s['hp']>0
            finally:raw=close(p)
            assert parse(raw,0)[0:2]==(3,1) and parse(raw,1)==(4,1,canonical)
            facts['raw']=raw;facts['canonical']=canonical
            # New OS process, not a save-state or the previous PyBoy instance.
            proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(path),'--output',str(out/'cold-continue.json')],capture_output=True,text=True,timeout=90)
            assert proc.returncode==0,proc.stdout+proc.stderr
            res=json.loads((out/'cold-continue.json').read_text())
            assert res['title']['seq']==4 and res['title']['avail']==1 and bytes.fromhex(res['restored'])==canonical,res
            assert ram.read_bytes()==raw,'Continue mutated SRAM'
            assert res['game']['room']==s['room'] and res['game']['kills']==3 and res['game']['boss']==0
            return dict(natural_combat=s,natural_door=keys[di],manual_commit_frames=frames,cold_restore_frames=res['frames'],payload_bytes=len(canonical),exact_payload=True,independent_process=True)
        test('Natural kills, gold/equipment collection, doorway, held START, real journal and cold Continue',natural)
        def need():assert 'raw' in facts,'natural gameplay prerequisite failed';return facts['raw']
        def valid_fixture():
            raw=need();canon=facts['canonical'];return pack(record(canon,17),record(canon,18))
        def corrupt():
            raw=valid_fixture();canon=facts['canonical'];cases=[]
            for idx in [0,4,5,7,8,12,52,BODY,BODY+4]:
                v=bytearray(raw);v[4096+idx]^=1
                title_only(bytes(v),avail=1,slot=1,seq=17);cases.append(idx)
            # Valid CRC but invalid semantic fields.
            for idx,value in [(0,0),(2,0),(5,4),(8,8),(11,4),(19,13),(20,0x99),(54,9),(63,2)]:
                v=bytearray(canon);v[idx]=value
                title_only(pack(record(canon,17),record(v,18)),avail=1,slot=1,seq=17)
            # A torn inactive copy at selected store boundaries, marker clear.
            new=record(canon,18)
            for n in (0,1,7,12,64,148,BODY,BODY+4):
                v=bytearray([255])*RECLEN;v[:n]=new[:n];v[-1]=0
                title_only(pack(record(canon,17),v),avail=1,slot=1,seq=17)
            damaged=bytearray(raw);damaged[4096+BODY]^=1
            p=boot(bytes(damaged))
            try:_,rest=continue_run(p);assert rest==canon;shot(p,'fallback-continue')
            finally:assert close(p)==bytes(damaged)
            return dict(checksum_corruptions=len(cases),semantic_cases=9,interrupted_record_fixtures=8,fallback_restored=True)
        test('CRC, header, semantic bounds and partial-write recovery (synthetic SRAM corruption)',corrupt)
        def sequences():
            c=facts['canonical'];title_only(pack(record(c,0xffffffff),record(c,0)),avail=1,slot=2,seq=0)
            title_only(pack(record(c,10),record(c,10)),avail=1,slot=1,seq=10)
            title_only(pack(record(c,17),record(bytes(PAYLEN),18,2)),avail=0,slot=2,seq=18)
            title_only(bytes(8192),avail=0,slot=0,seq=0)
            title_only(pack(fixture(12),fixture(13)),avail=2,slot=0,seq=0)
            return 'Sequence rollover, tie, retirement, zeroed RAM and old preview incompatible'
        test('Sequence ordering and schema compatibility',sequences)
        def overwrite():
            raw=valid_fixture();p=boot(raw)
            try:
                expect(p,avail=1,seq=18);shot(p,'title-save-found')
                press(p,'a');expect(p,scene=2);shot(p,'overwrite-default-no')
                press(p,'a');expect(p,scene=1,seq=18)
                press(p,'a');press(p,'right');press(p,'b');expect(p,scene=1,seq=18)
            finally:assert close(p)==raw
            p=boot(raw)
            try:
                press(p,'a');press(p,'right');expect(p,scene=2)
                p.button_press('start');tick(p,60);expect(p,scene=2,seq=18)
                p.button_release('start');wait(p,lambda:state(p)['seq']==19)
                wait(p,lambda:p.memory[0xff40]==0x93);expect(p,room=0,kills=0,gold=0,weapon=1,armor=0,potions=0)
                tick(p,8);shot(p,'overwrite-confirmed')
            finally:new=close(p)
            assert new[4096:]==raw[4096:] and parse(new,0)[:2]==(19,1)
            return 'Default No, cancel, held accept, explicit overwrite; original copy retained'
        test('Overwrite protection and release gating',overwrite)
        def incompatible():
            raw=pack(bytes([0xcc])*RECLEN,fixture(3));p=boot(raw)
            try:
                expect(p,avail=2);shot(p,'title-unreadable')
                press(p,'down');press(p,'a');expect(p,scene=1,avail=2)
                press(p,'up');press(p,'a');expect(p,scene=2);press(p,'b');expect(p,scene=1)
            finally:assert close(p)==raw
            return 'Unreadable records require explicit replacement; Continue not available'
        test('Unreadable data is not silently overwritten',incompatible)
        def all_fields():
            # Controlled valid fixture: set gameplay values not easily reached in
            # a short natural run, then let real START serialize the state.
            p=boot(need());continue_run(p)
            try:
                m=p.memory
                m[0xc020]=7;m[0xc021]=8;m[0xc022]=3;m[0xc023]=3;m[0xc059]=4
                m[0xc002]=3;m[0xc004]=32
                checkpoint(p);expected=bytes(m[STAGE+12:STAGE+BODY]);shot(p,'equipment-checkpoint')
                assert expected[2:10]==bytes([3,7,8,3,3,3,state(p)['room'],4])
            finally:raw=close(p)
            p=boot(raw)
            try:
                _,rest=continue_run(p);assert rest==expected
                expect(p,hp=3,gold=87,weapon=3,armor=3,potions=4)
                shot(p,'equipment-restored')
                # Validate actual restored menu and potion use.
                press(p,'select',after=20);shot(p,'continued-inventory')
                assert p.memory[0xff40]==0x91
                before=state(p)['seq'];press(p,'start');expect(p,seq=before,potions=4)
                press(p,'a',after=20);expect(p,hp=5,potions=3,seq=before)
                press(p,'b',after=20);assert p.memory[0xff40]==0x93;shot(p,'continued-potion-used')
            finally:assert close(p)==raw
            return 'All 268 serialized bytes equal, including 87 gold, gold equipment, 4 potions, 3 hearts; inventory rendered'
        test('Controlled full-value checkpoint and Continue',all_fields)
        def diagnostics():
            raw=need()
            for keys,boss,total in [(('start','left'),1,None),(('start','up'),2,None),(('start','right'),3,None),(('right',),0,12),(('left',),0,15),(('up',),0,18),(('down',),0,21),(('a',),0,24),(('select','left'),0,None),(('select','up'),0,None),(('select','right'),0,None)]:
                p=boot(raw,keys)
                try:
                    expect(p,mode=0,boss=boss)
                    if total:expect(p,total=total)
                    press(p,'start');expect(p,mode=0)
                    if boss:
                        p.memory[0xc012]=0;wait(p,lambda:p.memory[0xc054] and p.memory[0xc057]);tick(p,20)
                        press(p,'start',after=30);expect(p,mode=0,boss=0,room=0,terminal=0)
                finally:assert close(p)==raw,(keys,'changed SRAM')
            # Dedicated probe operates only in disjoint offsets.
            p=boot(raw,('b','select'));probe1=bytes(p.memory[0xcf80:0xcf90]);expect(p,mode=0);new=close(p)
            assert new[:2048]==raw[:2048] and new[4096:6144]==raw[4096:6144]
            assert new[2048:2069][:4]==b'PDPB' and new[2048:2069][-1]==165,probe1.hex()
            p=boot(new,('b','select'));new2=close(p)
            assert new2[6144:6165][:4]==b'PDPB' and new2[:6144]==new[:6144]
            return dict(legacy_diagnostics=11,quick_restarts=3,probe_offsets=[2048,6144],production_bytes_unchanged=True)
        test('All cold diagnostic modes and isolated synthetic probe journal',diagnostics)
        def revisit():
            raw=need();p=boot(raw)
            try:
                _,saved=continue_run(p);current=p.memory[0xc055]
                # Read-only path planning; invulnerability fixture prevents
                # unrelated death on the way back to the cleared room.
                aroot=ROOT.parent/'phase70'
                if not aroot.exists():aroot=ROOT.parent/'test013a'
                sys.path.insert(0,str(aroot/'frozen'/'tests'))
                from phase631_doors import cross
                d=list(p.memory[0xc1a0+current*4:0xc1a0+current*4+4]).index(0)
                sub=out/'revisit';sub.mkdir(exist_ok=True)
                result=cross(p,current,d,0,sub,1)
                assert result['restored'] and p.memory[0xc055]==0
                assert [p.memory[a] for a in (0xc012,0xc015,0xc018)]==[0,0,0]
                room0=saved[52:79];assert room0[2]==room0[5]==room0[8]==0
                # Uncollected loot remains where it was unless naturally collected
                # while crossing the doorway.
                for i in (0,6,12):
                    if room0[9+i+2] and p.memory[0xc030+i+2]:
                        assert bytes(p.memory[0xc030+i:0xc036+i])==room0[9+i:15+i]
                shot(p,'revisited-cleared-room')
                return dict(room=current,returned_to=0,dead_enemies=3,natural_door=True,invulnerability_fixture=True,loot_records_directly_verified=True)
            finally:assert close(p)==raw
        test('Continue rebuilds active actors; D-pad return to saved cleared room',revisit)
        def terminal():
            p=boot();start(p)
            try:
                # Natural damage and death, no WRAM fixture.
                wait(p,lambda:p.memory[0xc054],2000);wait(p,lambda:p.memory[ENDED] and state(p)['seq']==2)
                expect(p,terminal=1,victory=0,avail=0);shot(p,'game-over-retired')
            finally:raw=close(p)
            assert parse(raw,1)[:2]==(2,2);title_only(raw,avail=0,seq=2)
            # Repeat via real terminal restart, no emulator reset.
            p=boot();start(p)
            try:
                for i in range(5):
                    # Controlled terminal fixture to exercise repeated input and commit.
                    p.memory[0xc002]=0
                    wait(p,lambda:p.memory[0xc054] and p.memory[ENDED] and p.memory[RESULT]==1)
                    tick(p,16);before=state(p)['seq'];press(p,'start',after=2)
                    wait(p,lambda:state(p)['seq']==before+1 and p.memory[0xff40]==0x93)
                    expect(p,room=0,boss=0,terminal=0,avail=1,kills=0,weapon=1,armor=0,gold=0)
                shot(p,'five-normal-restarts')
            finally:raw=close(p)
            assert parse(raw,0)[0]==11 and parse(raw,0)[1]==1
            return 'Natural Game Over retires save; five controlled Game Over restart cycles create new checkpoints'
        test('Game over retirement and repeated normal restart cycles',terminal)
        def arena():
            p=boot();start(p)
            try:
                # Controlled completion fixture, then natural doorway input.
                m=p.memory;m[0xc024]=m[0xc19f];m[0xc000]=80;m[0xc001]=144;m[0xc004]=32
                p.button_press('down');wait(p,lambda:m[0xc055]==8 and m[0xc05f]!=0);p.button_release('down')
                wait(p,lambda:state(p)['seq']==2)
                tick(p,8);expect(p,room=8,seq=2);shot(p,'boss-arena')
                press(p,'start');expect(p,seq=2)
            finally:raw=close(p)
            rec=parse(raw,1);assert rec[:2]==(2,1) and rec[2][8]==0 and rec[2][7]==rec[2][19]
            p=boot(raw)
            try:
                _,rest=continue_run(p);assert rest==rec[2];expect(p,room=0,boss=0,seq=2)
                shot(p,'continue-before-boss')
                p.button_press('down');wait(p,lambda:p.memory[0xc055]==8);p.button_release('down')
                wait(p,lambda:state(p)['seq']==3)
                # Controlled boss HP fixture, actual victory logic.
                p.memory[0xc012]=0;wait(p,lambda:p.memory[0xc054] and p.memory[0xc057])
                wait(p,lambda:state(p)['seq']==4);expect(p,avail=0,victory=1);shot(p,'victory-retired')
            finally:raw=close(p)
            assert parse(raw,1)[:2]==(4,2);title_only(raw,avail=0,seq=4)
            return 'Pre-arena checkpoint, no mid-boss saves, Continue at entrance, retirement after victory (controlled completion/HP fixture)'
        test('Safe pre-boss checkpoint, mid-boss save refusal and victory retirement',arena)
        def generated():
            sizes=set();layouts=set();seen=[];restored_sizes=set()
            for delay in range(220,260):
                p=boot(delay=delay)
                try:
                    start(p);s=state(p);sizes.add(s['total']//3);layouts.add(bytes(p.memory[0xc1a0:0xc1c0]));seen.append((delay,s['total']//3))
                finally:raw=close(p)
                q=parse(raw,0);assert q[0:2]==(1,1)
                size=s['total']//3
                if size not in restored_sizes:
                    p=boot(raw)
                    try:_,rest=continue_run(p);assert rest==q[2];expect(p,total=size*3)
                    finally:assert close(p)==raw
                    restored_sizes.add(size)
                if len(sizes)==5 and len(layouts)>=10:break
            assert sizes=={4,5,6,7,8},seen
            return dict(sizes=sorted(sizes),unique_graphs=len(layouts),boots=len(seen),cold_restored_sizes=sorted(restored_sizes))
        test('Natural randomized checkpoint generation across every dungeon size',generated)
    summary={s:sum(x['status']==s for x in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
    r=dict(rom_sha256=sha(rom),versions={p:version(p) for p in ('pyboy','Pillow','numpy')},summary=summary,checks=checks,limitations=['PyBoy graceful battery file flush, not physical hardware power-loss test.','Corruption and interrupted records are synthetic file fixtures, not physical power interruption.','Controlled field/arena/terminal fixtures explicitly identified; natural combat, doorway and game over use controller inputs.','Full unassisted victory and cartridge compatibility require manual acceptance.'])
    (out/'report.json').write_text(json.dumps(r,indent=2)+'\n')
    (out/'report.md').write_text('# Phase 7.0-C production persistence\n\n'+str(summary)+'\n\n'+'\n'.join(f"- {x['status']}: {x['name']}" for x in checks)+'\n')
    return bool(summary['FAIL'])
if __name__=='__main__':raise SystemExit(main())
