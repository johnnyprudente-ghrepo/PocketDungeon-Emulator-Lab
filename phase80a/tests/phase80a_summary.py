#!/usr/bin/env python3
import argparse,json
from pathlib import Path
EXPECTED={'integrity':13,'pause':10,'persistence':11,'frozen/preflight':4,'frozen/boss':278,'frozen/effects':190,'frozen/doors':33,'frozen/visual':170,'frozen/restart':36}
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path);a=p.parse_args();root=a.root
    root.mkdir(parents=True,exist_ok=True)
    checks={};issues=[];findings=[]
    cand='4ac6236382ffd2838806da60dbccca5215bc015755879e919c5ea0109a780e7d'
    for name,expected in EXPECTED.items():
        path=root/name/'report.json'
        if not path.is_file():issues.append('Missing '+name);continue
        r=json.loads(path.read_text());cs=r.get('checks',[])
        stats={s:sum(c['status']==s for c in cs) for s in ('PASS','FAIL','REVIEW','SKIP')};checks[name]=stats
        if stats['PASS']!=expected or stats['FAIL'] or stats['SKIP']:issues.append(f'{name}: unexpected totals {stats}')
        if r.get('rom_sha256',r.get('adapter',{}).get('candidate_sha256'))!=cand:issues.append(f'{name}: wrong/missing candidate identity')
        for c in cs:
            if c['status']=='PASS':continue
            findings.append(dict(suite=name,**c))
            allowed=name=='frozen/visual' and c['status']=='REVIEW' and (c['name']=='ordinary room transition blanking' or (c['name'] in ('revised combat effect retention','candidate combat effect retention') and c['detail'].get('requested')==98 and c['detail'].get('present')==47))
            if not allowed:issues.append(f"{name}: {c['status']} {c['name']}")
    if len(findings)!=3:issues.append('Expected exactly three inherited visual reviews')
    stable_path=root/'stable-gate/summary.json';stable={}
    if stable_path.is_file():
        stable=json.loads(stable_path.read_text())
        if stable.get('totals')!={'PASS':778,'FAIL':0,'REVIEW':3,'SKIP':0} or stable.get('missing') or stable.get('unexpected_findings'):issues.append('Frozen Test013 gate changed')
    else:issues.append('Missing stable gate summary')
    for n in ('helpers.log','oracles.log'):
        z=root/'stable-gate'/n
        if not z.is_file() or not z.read_text().rstrip().endswith('OK'):issues.append('Missing/failing '+n)
    totals={s:sum(v[s] for v in checks.values()) for s in ('PASS','FAIL','REVIEW','SKIP')}
    final=dict(status='FAIL' if issues else 'PASS_WITH_INHERITED_REVIEW',candidate_sha256=cand,candidate_totals=totals,stable_totals=stable.get('totals'),helper_oracle_checks=18,suites=checks,findings=findings,issues=issues)
    (root/'summary.json').write_text(json.dumps(final,indent=2)+'\n')
    lines=['# Pocket Dungeon Phase 8.0-A — Pause and Save & Quit',f"**{final['status']}**",'',f"Candidate: {totals}",f"Unchanged Test013 gate: {final['stable_totals']}",'18 helper/oracle checks are separate.','', '| Candidate suite | PASS | FAIL | REVIEW | SKIP |','|---|---:|---:|---:|---:|']
    lines.extend(f"| {name} | {v['PASS']} | {v['FAIL']} | {v['REVIEW']} | {v['SKIP']} |" for name,v in checks.items())
    lines+=['','## Findings']+[f"- {c['status']} — {c['suite']}: {c['name']}" for c in findings]+['','## Unexpected issues']+([f'- {i}' for i in issues] if issues else ['None.'])
    lines+=['','Physical cartridge, actual power interruption and manual acceptance remain outstanding. Controlled fixtures are labeled in individual reports; actual cold Continue and bidirectional schema compatibility were exercised.']
    (root/'summary.md').write_text('\n'.join(lines)+'\n');print(final['status'],totals,final['stable_totals']);return int(bool(issues))
if __name__=='__main__':raise SystemExit(main())
