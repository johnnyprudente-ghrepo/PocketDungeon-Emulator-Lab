"""Deterministic sword and loot visibility on BOTH unchanged ROMs.
Use actual A input to initiate sword attack. Pin animation timers for stable
captures and seed only documented live loot records, never OAM or VRAM.
"""
from pathlib import Path
from contextlib import contextmanager
import argparse,json,traceback
from phase63_visual import BUILDS
from compare_roms import static,tick
from phase631_capture import paired_capture,match_logical,metrics,pixel_ok,render_stable
from phase633_oracles import sword_tile,bob_offsets,palette,palette_metrics,palette_ok,sword_pickup_indices
import numpy as np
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
        if not all(s.values()):continue
        rom=path.read_bytes()
        try:
            tiles=[sword_tile(rom,tier,phase) for tier in (1,2,3) for phase in range(8)]
            bob_table=[bob_offsets(rom,t) for t in range(144)]
            check(label+' ROM-verified sword stride and 24 tiles',tiles==list(range(0x4c,0x64)),tiles)
            check(label+' ROM-verified independent full bob cycle',all(set(row[i] for row in bob_table)==set(range(5)) for i in range(3)) and len({tuple(row[i] for row in bob_table) for i in range(3)})==3,{'period_frames':144,'phase_offsets':[0,48,96]})
            pickup=sword_pickup_indices(rom)
            check(label+' ROM palette and sword pickup readback oracle',len(pickup)==4 and all(len(palette(rom,i))==4 for i in (5,6,7)),{'tiles':list(pickup),'palettes':{str(i):palette(rom,i).tolist() for i in (5,6,7)}})
        except Exception as exc:
            check(label+' ROM oracle',False,str(exc));continue
        if a.static_only:continue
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
                            tile=pair['logical'][0x4e];wanted=sword_tile(rom,tier,phase)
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
                                tiles=[pair['logical'][2+4*k] for k in group]
                                check(f'{label} {kind} {bob} {name} exact sprite',len(ids)==len(group) and not missing and tiles==expected,
                                      {'expected_tiles':expected,'actual_tiles':tiles,'missing':missing})
                                pal=6 if name=='sword-pickup' else 7 if name=='shield-pickup' else 5
                                c=palette_metrics(pair,ids,palette(rom,pal))
                                exact_art=all(np.array_equal(pair['indices'][i],pickup[tiles[j]]) for j,i in enumerate(ids)) if name=='sword-pickup' and len(ids)==len(group) else name!='sword-pickup'
                                check(f'{label} {kind} {bob} {name} palette-aware visible pixels',len(ids)==len(group) and exact_art and palette_ok(c),{**c,'exact_sword_art':exact_art})
                                info[name]=[list(pair['logical'][4*k:4*k+4]) for k in group]
                            shadow_ids,missing=match_logical(p,[35,36,37],pair)
                            info['shadows']=[list(pair['logical'][4*k:4*k+4]) for k in (35,36,37)]
                            check(f'{label} {kind} {bob} stationary shadow sprites emitted',len(shadow_ids)==3 and not missing,{'tuples':info['shadows'],'missing':missing})
                            observations[bob]=info
                        except Exception as exc:check(f'{label} {kind} {bob} capture',False,f'{type(exc).__name__}: {exc}')
                    # Each independently phased slot must match ROM lookup, not
                    # move in lockstep. Check full-cycle sample positions in actual
                    # synchronized logical OAM and ensure vertical amplitude = 4.
                    measured=[[],[],[]];shadow_rows=[];good=True;samples=[]
                    for bob in range(0,144,12):
                        sig,im,steps=render_stable(p,loot_pin(records,bob),True)
                        timer=p.memory[0xc05a]
                        expected=bob_offsets(rom,timer)
                        actual=[]
                        for i,group in enumerate(SLOTS[kind]):
                            v=sig[2][group[0]*4:group[0]*4+4]
                            pad=4 if kind=='gear' and i==0 else 0
                            actual.append(records[i][1]-pad-v[0]);measured[i].append(actual[-1])
                            good &= v[1]==records[i][0]-pad
                        shadows=[list(sig[2][4*k:4*k+4]) for k in (35,36,37)]
                        shadow_rows.append(shadows)
                        good &= actual==expected and shadows==[[r[1]+4,r[0],107,0] for r in records]
                        good &= timer in (bob,(bob+1)%144)
                        samples.append({'pinned':bob,'observed_timer':timer,'expected':expected,'actual':actual,'shadows':shadows,'stable_ticks':steps})
                        if bob in (0,36,72,108):im.save(out/f'{kind}-cycle-{bob:03}.png')
                    check(f'{label} {kind} independent bob trajectories',good and all(max(v)-min(v)==4 for v in measured) and len({tuple(v) for v in measured})==3,samples)
                    check(f'{label} {kind} shadows fixed while loot floats',all(row==shadow_rows[0] for row in shadow_rows) and len(shadow_rows)==12,shadow_rows)
                    if 2 in observations and 70 in observations:
                        low,high=observations[2],observations[70]
                        actual=[low[n][0][0]-high[n][0][0] for n in NAMES[kind]]
                        want=[b-a for a,b in zip(bob_offsets(rom,3),bob_offsets(rom,71))]
                        check(f'{label} {kind} paired displacement per slot',actual==want and low['shadows']==high['shadows'],{'actual':actual,'expected':want})
                    else:check(f'{label} {kind} both bob phases available',False,observations)
                    observations['cycle_samples']=samples
                    details[label+' '+kind]=observations
            except Exception:check(f'{label} {kind} execution',False,traceback.format_exc())
    if a.static_only:mark('Full emulator execution','SKIP','static only')
    report=dict(mode='static' if a.static_only else 'runtime',checks=checks,details=details,
                limitations=['WRAM fixtures isolate actual renderer; no unassisted loot acquisition or combat damage claimed.','Opaque overlap from other sprites excluded; exact zero-index pixels outside overlap must remain unchanged.','Loot palette compositing requires exact RGB555 output including coincident background colors; sword attack retains prior visibility threshold.'])
    report['summary']={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
    (a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.output/'report.md').write_text('# Phase 6.3.3 deterministic sword and loot\n\n'+str(report['summary'])+'\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
    print(report['summary']);return int(any(c['status']=='FAIL' for c in checks))
if __name__=='__main__':raise SystemExit(main())
