#!/usr/bin/env python3
import argparse,json
from pathlib import Path
SUITES=['integrity','persistence','baseline/integrity','baseline/menu','baseline/live','baseline/routines']+['frozen/'+s for s in ('preflight','boss','effects','doors','visual','restart')]
def main():
    a=argparse.ArgumentParser();a.add_argument('--root',required=True,type=Path);p=a.parse_args().root;p.mkdir(parents=True,exist_ok=True)
    suites={};findings=[];missing=[];unexpected=[]
    for name in SUITES:
        f=p/name/'report.json'
        if not f.exists():missing.append(name);continue
        data=json.loads(f.read_text());cs=data.get('checks',[])
        if not cs:missing.append(name);continue
        suites[name]={s:sum(x['status']==s for x in cs) for s in ('PASS','FAIL','REVIEW','SKIP')}
        for c in cs:
            if c['status']=='PASS':continue
            findings.append(dict(suite=name,**c))
            allowed=name=='frozen/visual' and c['status']=='REVIEW' and (c['name']=='ordinary room transition blanking' or (c['name'] in ('revised combat effect retention','candidate combat effect retention') and c['detail'].get('requested')==98 and c['detail'].get('present')==47))
            if not allowed:unexpected.append(dict(suite=name,**c))
    for n in ('helpers.log','oracles.log'):
        if not (p/n).is_file() or not (p/n).read_text().rstrip().endswith('OK'):missing.append(n)
    totals={s:sum(v[s] for v in suites.values()) for s in ('PASS','FAIL','REVIEW','SKIP')}
    status='FAIL' if missing or unexpected else ('REVIEW' if findings else 'PASS')
    r=dict(status=status,totals=totals,suites=suites,missing=missing,findings=findings,unexpected_findings=unexpected,scope='Exact B legacy gate and frozen inherited gameplay plus actual C production save regression; physical hardware and manual acceptance not proven.')
    (p/'summary.json').write_text(json.dumps(r,indent=2)+'\n')
    lines=['# Phase 7.0-C — Persistent Gameplay Save and Continue',f'**{status}** — {totals}','', '| Suite | PASS | FAIL | REVIEW | SKIP |','|---|---:|---:|---:|---:|']
    lines.extend(f"| {n} | {v['PASS']} | {v['FAIL']} | {v['REVIEW']} | {v['SKIP']} |" for n,v in suites.items())
    lines+=['','## Findings']+[f"- {x['status']} — {x['suite']}: {x['name']}" for x in findings]
    if missing:lines+=['','Missing: '+', '.join(missing)]
    lines+=['','The inherited three visual heuristic reviews are retained; deterministic effects and natural doorway suites must pass. Controlled fixtures and physical testing limits are documented in the individual reports.']
    (p/'summary.md').write_text('\n'.join(lines)+'\n');print(status,totals);return int(status=='FAIL')
if __name__=='__main__':raise SystemExit(main())
