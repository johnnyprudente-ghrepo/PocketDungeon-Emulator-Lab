#!/usr/bin/env python3
"""Offline/CI gate. All original Phase 8.0-A files are frozen, not overwritten."""
import argparse,collections,hashlib,json,subprocess,sys
from pathlib import Path
PHASE=Path(__file__).resolve().parent
ROOT=PHASE.parent
sys.path.insert(0,str(PHASE/'tools'))
from build_test014b import BASE_SHA,build
CANDIDATE='2912ac17621defd686130f8644897f6f739f104fe83ce4f41eb2b9de883dfdf4'
EXPECTED={'pause':10,'persistence':11,'frozen/preflight':4,'frozen/boss':278,'frozen/effects':190,'frozen/doors':33,'frozen/visual':170,'frozen/restart':36,'economy':10}
REVIEW={'revised combat effect retention','candidate combat effect retention','ordinary room transition blanking'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
    pins=json.loads((PHASE/'frozen-identities.json').read_text())
    for p,h in pins.items():
        # The baseline's locally generated reports are evidence, not execution dependencies.
        if p.startswith('phase80a/local-verification/') and not (ROOT/p).exists():continue
        assert (ROOT/p).is_file() and sha(ROOT/p)==h, f'Frozen file missing or changed: {p}'
    base=PHASE/'roms/PocketDungeon-Test014-A.gbc'
    cand=PHASE/'roms/PocketDungeon-Test014-B.gbc'
    assert sha(base)==BASE_SHA==sha(ROOT/'phase80a/roms/PocketDungeon-Test014-A.gbc')
    assert sha(cand)==CANDIDATE
    rebuilt,manifest=build(base.read_bytes())
    assert rebuilt==cand.read_bytes()
    assert manifest==json.loads(cand.with_suffix('.manifest.json').read_text())
    print(f'PASS exact baseline {BASE_SHA}; candidate {CANDIDATE}; reproducible 128KiB ROM; frozen paths verified')
def summary(out):
    issues=[];findings=[];suites={};counts=collections.Counter()
    def check(ok,msg):
        if not ok:issues.append(msg)
    try:
        a=json.loads((out/'frozen-a/summary.json').read_text())
        check(a['candidate_sha256']==BASE_SHA,'wrong frozen baseline')
        check(a['candidate_totals']==dict(PASS=745,FAIL=0,REVIEW=3,SKIP=0),'frozen A result changed')
        check(a['stable_totals']==dict(PASS=778,FAIL=0,REVIEW=3,SKIP=0),'frozen C result changed')
        check(a['helper_oracle_checks']==18 and not a['issues'],'frozen helper/gate result changed')
    except Exception as e:issues.append(f'frozen baseline report unavailable: {e}');a={}
    for s,n in EXPECTED.items():
        try:
            r=json.loads((out/'candidate'/s/'report.json').read_text())
            check(r.get('rom_sha256',r.get('adapter',{}).get('candidate_sha256'))==CANDIDATE,f'{s}: wrong ROM')
            c=collections.Counter(x['status'] for x in r['checks'])
            suites[s]={k:c[k] for k in ('PASS','FAIL','REVIEW','SKIP')}
            counts.update(c)
            check(c['PASS']==n and c['FAIL']==c['SKIP']==0,f'{s}: changed count or failure: {c}')
            names={x['name'] for x in r['checks'] if x['status']=='REVIEW'}
            check(names==(REVIEW if s=='frozen/visual' else set()),f'{s}: unexpected review: {names}')
            if 'summary' in r:check(r['summary']==suites[s],f'{s}: report counts mismatch')
            findings.extend(dict(suite=s,**x) for x in r['checks'] if x['status']=='REVIEW')
        except Exception as e:issues.append(f'{s}: report unavailable: {e}')
    totals={k:counts[k] for k in ('PASS','FAIL','REVIEW','SKIP')}
    check(totals==dict(PASS=742,FAIL=0,REVIEW=3,SKIP=0),'candidate total changed')
    data=dict(status='FAIL' if issues else 'PASS_WITH_INHERITED_REVIEW',candidate_sha256=CANDIDATE,baseline_sha256=BASE_SHA,candidate_totals=totals,suites=suites,frozen_a_totals=a.get('candidate_totals'),frozen_c_totals=a.get('stable_totals'),helper_oracle_checks=a.get('helper_oracle_checks'),findings=findings,issues=issues,limitations=['Candidate uses original frozen routines through explicit identity/menu adapters; original gate rerun independently.','No physical hardware/power-loss testing. Controlled high-gold and loot fixtures labeled in economy report.','GitHub results are not implied by a local run.'])
    (out/'summary.json').write_text(json.dumps(data,indent=2)+'\n')
    lines=['# Pocket Dungeon Phase 8.0-B', '',f"**{data['status']}**", '',f'ROM SHA-256: `{CANDIDATE}`','', '| Suite | PASS | FAIL | REVIEW | SKIP |','|---|---:|---:|---:|---:|']
    lines += [f"| {s} | {v['PASS']} | {v['FAIL']} | {v['REVIEW']} | {v['SKIP']} |" for s,v in suites.items()]
    lines += [f"| **Candidate total** | **{totals['PASS']}** | **{totals['FAIL']}** | **{totals['REVIEW']}** | **{totals['SKIP']}** |",'',f"Frozen Test014-A: {a.get('candidate_totals')}",f"Frozen Test013-C: {a.get('stable_totals')}",f"Frozen helper/oracle checks: {a.get('helper_oracle_checks')}",'','## Inherited visual review items']+[f"- {x['name']}: {x.get('detail')}" for x in findings]+['','## Issues']+[f'- {x}' for x in issues or ['None.']]+['','## Limitations']+[f'- {x}' for x in data['limitations']]
    (out/'summary.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines));return int(bool(issues))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--part',choices=['all','verify','frozen','candidate','summary'],default='all');ap.add_argument('--output',type=Path,default=ROOT/'test-results/phase80b');a=ap.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);failed=[]
    def run(path,*args,log):
        cmd=[sys.executable,str(ROOT/path),*map(str,args)];print('RUN',*cmd,flush=True)
        dest=out/log;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('w') as f:r=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
        print(dest.read_text(),end='')
        if r.returncode:failed.append(str(path))
    if a.part in ('all','verify','frozen','candidate'):verify()
    if a.part in ('all','frozen'):
        run('phase80a/run_phase80a.py','--output',out/'frozen-a',log='frozen-a.log')
    if a.part in ('all','candidate'):
        for s in EXPECTED:
            if s=='economy':run('phase80b/tests/phase80b_economy.py','--output',out/'candidate'/s,log='economy.log')
            else:run('phase80b/tests/inherited_candidate.py','--suite',s.split('/')[-1],'--output',out/'candidate'/s,log=s.replace('/','-')+'.log')
    if a.part in ('all','summary') and summary(out):failed.append('summary')
    if failed:print('FAILED:',failed)
    return int(bool(failed))
if __name__=='__main__':raise SystemExit(main())
