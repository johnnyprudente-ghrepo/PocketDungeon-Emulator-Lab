"""Deterministic sword and loot visibility on BOTH unchanged ROMs.
Use actual A input to initiate sword attack. Pin animation timers for stable
captures and seed only documented live loot records, never OAM or VRAM.
"""
from pathlib import Path
from contextlib import contextmanager
import argparse,json,traceback
from phase63_visual import BUILDS
from compare_roms import static,tick
from phase631_capture import paired_capture,match_logical,metrics,pixel_ok
ROOT=Path(__file__).resolve().parents[1]

@contextmanager
def boot(path):
    from pyboy import PyBoy
    p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
    try:tick(p,240);yield p
    finally:p.stop(save=False)
def put(p,addr,values):
    for i,v in enumerate(values):p.memory[addr+i]=v
def isolated(p,hero=(80,128)):
    # Suppress AI/collection interference; this is NOT an earned kill or loot.
    m=p.memory
    for a,v in [(0xc000,hero[0]),(0xc001,hero[1]),(0xc004,32),(0xc012,0),(0xc015,0),(0xc018,0),
                (0xc050,0),(0xc051,0),(0xc052,0),(0xc053,0),(0xc005,2),(0xc05a,0),(0xc05b,0)]:
        m[a]=v
def sword_setup(p,tier):
    isolated(p,(80,88));put(p,0xc030,[0]*18);p.memory[0xc022]=tier;p.memory[0xc003]=0;p.memory[0xc007]=0
def sword_pin(tier,phase):
    def prep(p):
        isolated(p,(80,88));put(p,0xc030,[0]*18)
        p.memory[0xc022]=tier;p.memory[0xc003]=20;p.memory[0xc007]=16-2*phase
    return prep

def loot_pin(records,bob):
    def prep(p):
        isolated(p);p.memory[0xc007]=0;p.memory[0xc003]=0
        p.memory[0xc022]=1;p.memory[0xc023]=0;p.memory[0xc05a]=bob
        for i,record in enumerate(records):put(p,0xc030+i*6,record)
    return prep

# Record: x, y, active, gold count, weapon flag, armor flag.
GOLD=[(48,48,1,1,0,0),(112,48,1,2,0,0),(80,88,1,3,0,0)]
GEAR=[(48,48,1,1,1,0),(112,48,1,1,0,1),(80,88,1,3,0,0)]
SLOTS={'gold':([16],[17],[18]),'gear':([16,26,27,28],[17],[18])}
EXPECTED={'gold':([7],[0x65],[0x66]),'gear':([0x67,0x68,0x69,0x6a],[9],[0x66])}
NAMES={'gold':('one-coin','two-coin','three-coin'),'gear':('sword-pickup','shield-pickup','three-coin')}

def main():
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a.add_argument('--static-only',action='store_true');a=a.parse_args()
    a.output.mkdir(parents=True,exist_ok=True);checks=[];details={}
    def mark(name,status,detail):checks.append(dict(name=name,status=status,detail=detail))
    def check(name,ok,detail):mark(name,'PASS' if ok else 'FAIL',detail)
    for label,(suffix,sha) in BUILDS.items():
        path=ROOT/'roms'/f'PocketDungeon-Test012.{suffix}.gbc';s=static(path,sha)
        for name,ok in s.items():check(label+' '+name,ok,ok)
        if a.static_only or not all(s.values()):continue
        out=a.output/label;out.mkdir(exist_ok=True)
        # Test real A-button initiation, then each phase of each exact tier.
        for tier in (1,2,3):
            try:
                with boot(path) as p:
                    for _ in range(4):sword_setup(p,tier);tick(p)
                    p.button_press('a');triggered=False
                    for _ in range(8):
                        isolated(p,(80,88));tick(p);triggered|=p.memory[0xc007]>0
                        if triggered:break
                    p.button_release('a')
                    check(f'{label} weapon {tier} actual A attack',triggered,{'attack_timer':p.memory[0xc007]})
                    for phase in range(8):
                        name=f'weapon-{tier}-phase-{phase}'
                        try:
                            pair=paired_capture(p,sword_pin(tier,phase),out,name)
                            ids,missing=match_logical(p,[19],pair)
                            tile=p.memory[0xc84e];wanted=0x4c+9*(tier-1)+phase
                            check(f'{label} {name} exact sword identity',len(ids)==1 and not missing and tile==wanted,
                                  {'expected_tile':wanted,'actual_tile':tile,'missing':missing,'stable_ticks':pair['ticks']})
                            c=metrics(pair,ids)
                            check(f'{label} {name} visible pixels',len(ids)==1 and pixel_ok(c),c)
                        except Exception as exc:check(f'{label} {name} capture',False,f'{type(exc).__name__}: {exc}')
            except Exception:check(f'{label} weapon {tier} execution',False,traceback.format_exc())
        # All loot records set to explicit, active known values; test at bottom
        # and top of floating cycle. Actual graphics are rendered by game.
        for kind,records in [('gold',GOLD),('gear',GEAR)]:
            try:
                with boot(path) as p:
                    observations={}
                    for bob in (2,70):
                        try:
                            pair=paired_capture(p,loot_pin(records,bob),out,f'{kind}-bob-{bob}')
                            slots=SLOTS[kind];wanted=EXPECTED[kind];names=NAMES[kind];info={}
                            for name,group,expected in zip(names,slots,wanted):
                                ids,missing=match_logical(p,group,pair)
                                tiles=[p.memory[0xc802+4*k] for k in group]
                                check(f'{label} {kind} {bob} {name} exact sprite',len(ids)==len(group) and not missing and tiles==expected,
                                      {'expected_tiles':expected,'actual_tiles':tiles,'missing':missing})
                                c=metrics(pair,ids);check(f'{label} {kind} {bob} {name} visible pixels',len(ids)==len(group) and pixel_ok(c),c)
                                info[name]=[list(p.memory[0xc800+4*k:0xc804+4*k]) for k in group]
                            shadow_ids,missing=match_logical(p,[35,36,37],pair)
                            info['shadows']=[list(p.memory[0xc800+4*k:0xc804+4*k]) for k in (35,36,37)]
                            check(f'{label} {kind} {bob} stationary shadow sprites emitted',len(shadow_ids)==3 and not missing,{'tuples':info['shadows'],'missing':missing})
                            observations[bob]=info
                        except Exception as exc:check(f'{label} {kind} {bob} capture',False,f'{type(exc).__name__}: {exc}')
                    if 2 in observations and 70 in observations:
                        low,high=observations[2],observations[70]
                        check(f'{label} {kind} bobbing shifts icons upward',all(1<=low[n][0][0]-high[n][0][0]<=4 and low[n][0][1]==high[n][0][1] for n in NAMES[kind]),observations)
                        check(f'{label} {kind} shadows fixed while loot floats',low['shadows']==high['shadows'],{'low':low['shadows'],'high':high['shadows']})
                    else:check(f'{label} {kind} both bob phases available',False,observations)
                    details[label+' '+kind]=observations
            except Exception:check(f'{label} {kind} execution',False,traceback.format_exc())
    if a.static_only:mark('Full emulator execution','SKIP','static only')
    report=dict(mode='static' if a.static_only else 'runtime',checks=checks,details=details,
                limitations=['WRAM fixtures isolate actual renderer; no unassisted loot acquisition or combat damage claimed.','Opaque overlap from other sprites excluded; exact zero-index pixels outside overlap must remain unchanged.','Color coincidence permitted only within fixed 85% opaque coverage threshold.'])
    report['summary']={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
    (a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.output/'report.md').write_text('# Phase 6.3.1 deterministic sword and loot\n\n'+str(report['summary'])+'\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
    print(report['summary']);return int(any(c['status']=='FAIL' for c in checks))
if __name__=='__main__':raise SystemExit(main())
