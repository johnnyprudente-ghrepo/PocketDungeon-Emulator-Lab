#!/usr/bin/env python3
"""Offline design simulator over the 20 exact Test014-B graph layouts.
Not implemented in the ROM. All tuning/metadata proposed for approval.
"""
from pathlib import Path
from collections import deque,Counter
import hashlib,json,random,sys
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'test014b-stable-deliverables/PocketDungeon-Test014-B.gbc'
SHA='2912ac17621defd686130f8644897f6f739f104fe83ce4f41eb2b9de883dfdf4'
NAMES=['Slime','Cave Bat','Skeleton'];THEMES=['Stone Keep','Mossbound Ruins','Moonstone Crypt','Amber Vault']
# S=0, bat=1, skeleton=2. Each regular room always three slots.
EARLY=((0,0,1),(0,0,2))
MID=((0,0,1),(0,0,2),(0,1,2),(0,1,2),(0,1,1),(0,2,2))
LATE=MID+((1,1,2),(1,2,2))
def graphs(rom):
    assert hashlib.sha256(rom).hexdigest()==SHA
    for n in range(4,9):
        for layout in range(4):
            p=0x7400+(n-4)*128+layout*32
            raw=rom[p:p+32]
            adjacent=[list(raw[4*i:4*i+4]) for i in range(n)]
            assert all(j==255 or 0<=j<n for row in adjacent for j in row)
            for i,row in enumerate(adjacent):
                assert all(j==255 or i in adjacent[j] for j in row)
            yield n,layout,adjacent

def distances(g):
    d={0:0};q=deque([0])
    while q:
        i=q.popleft()
        for j in g[i]:
            if j!=255 and j not in d:d[j]=d[i]+1;q.append(j)
    assert len(d)==len(g)
    return d
def pack(types,theme):
    assert len(types)==3 and all(0<=v<=2 for v in types) and 0<=theme<=3
    return sum(v<<(2*i) for i,v in enumerate(types))|(theme<<6)
def unpack(b):
    assert 0<=b<=255
    types=[(b>>(2*i))&3 for i in range(3)];assert 3 not in types
    return types,b>>6

def compose(g,seed):
    r=random.Random(seed);d=distances(g);order=list(range(1,len(g)));r.shuffle(order);order.sort(key=lambda i:d[i])
    # Introduction order randomized within actual graph depths; both
    # variants guaranteed, even in the 4-room case.
    intro=list(EARLY);r.shuffle(intro)
    themes=[1,2,3];r.shuffle(themes)
    room={0:dict(depth=0,types=[0,0,0],theme=0)}
    for k,i in enumerate(order):
        choices=EARLY if d[i]==1 else MID if d[i]==2 else LATE
        e=list(intro[k] if k<2 else r.choice(choices));r.shuffle(e)
        if not themes:themes=[0,1,2,3];r.shuffle(themes)
        room[i]=dict(depth=d[i],types=e,theme=themes.pop())
    return [room[i] for i in range(len(g))]
def validate(rooms,g):
    n=len(g);assert len(rooms)==n
    assert rooms[0]==dict(depth=0,types=[0,0,0],theme=0)
    packed=[]
    for i,r in enumerate(rooms):
        assert r['depth']==distances(g)[i]
        t=r['types'];assert len(t)==3 and (r['depth']!=1 or t.count(0)>=2)
        assert r['depth']>2 or 0 in t
        b=pack(t,r['theme']);assert unpack(b)==(t,r['theme'])
        packed.append(b)
    assert set(v for r in rooms for v in r['types'])==set(range(3))
    assert set(r['theme'] for r in rooms)==set(range(4))
    return bytes(packed+[0]*(8-n))

def main():
    base=Path(sys.argv[1]) if len(sys.argv)>1 else BASE
    entries=list(graphs(base.read_bytes()));assert len(entries)==20
    hist=Counter();count=0
    for n,i,g in entries:
        for seed in range(256):
            a=compose(g,seed);b=validate(a,g);assert a==compose(g,seed)
            hist.update(tuple(sorted(r['types'])) for r in a);count+=1
    assert count==5120
    examples=[]
    for n,i,g in entries:
        if i!=1:continue
        seed=14003+n;a=compose(g,seed);b=validate(a,g)
        examples.append(dict(size=n,layout=i,design_seed=seed,packed_metadata_hex=b.hex(),rooms=[dict(room=j+1,door_targets=[x+1 for x in g[j] if x!=255],depth=r['depth'],enemies=[NAMES[k] for k in r['types']],theme=THEMES[r['theme']]) for j,r in enumerate(a)]))
    out={'status':'PASS_DESIGN_MODEL_ONLY','baseline_sha256':SHA,'graphs':len(entries),'seed_samples_per_graph':256,'total_simulated_dungeons':count,'rooms_per_dungeon':'4-8','checks':['all exact baseline graph layouts connected; reciprocal doorway edges','three enemies per regular room','start remains all slime / Stone Keep','distance-one rooms no more than one variant','both new variants and all four themes in every dungeon','repeat identical seed produces identical metadata','8-byte proposed metadata round-trip, reserved type 3 invalid and inactive room bytes zero'],'examples':examples,'composition_histogram':{'/'.join(NAMES[i] for i in k):v for k,v in sorted(hist.items())},'limitations':['Python design model, not game runtime or regression gate.','Exact PRNG, ROM integration, palette allocation, animation timing, and save version changes pending approval.']}
    (ROOT/'encounter-design-report.json').write_text(json.dumps(out,indent=2)+'\n')
    lines=['# Encounter composition concept validation','','**Design simulation only** — not a new ROM.','',f"Validated {count:,} proposed compositions across the 20 exact existing ROM graph templates, sizes 4–8.","",'All samples preserved the starting room, three enemies per regular room, existing reciprocal doorways, guaranteed both new variants elsewhere, all four themes, deterministic output, and 8-byte metadata round-trip. The boss chamber is outside the regular-room composition.','']
    for e in examples:
        lines+= [f"## {e['size']}-room example — seed {e['design_seed']}",'', '| Room | Graph depth | Enemies | Theme |','|---|---:|---|---|']+[f"| {r['room']} | {r['depth']} | {', '.join(r['enemies'])} | {r['theme']} |" for r in e['rooms']]+['']
    (ROOT/'Encounter-Composition-Examples.md').write_text('\n'.join(lines))
    print('PASS_DESIGN_MODEL_ONLY',count,'dungeons;',len(entries),'real graph templates')
if __name__=='__main__':main()
