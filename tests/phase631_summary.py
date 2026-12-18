"""Aggregate actual reports without promoting REVIEW or SKIP to PASS."""
from pathlib import Path
import argparse,json
def main():
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--static-only',action='store_true');a=a.parse_args()
    root=a.root;root.mkdir(parents=True,exist_ok=True)
    sections={};findings=[];missing=[]
    for name in (('boss','effects','doors','visual','restart') if a.static_only else ('preflight','boss','effects','doors','visual','restart')):
        path=root/name/'report.json'
        if not path.exists():missing.append(name);continue
        data=json.loads(path.read_text());checks=data['checks']
        counts={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
        sections[name]=counts
        for c in checks:
            if c['status']!='PASS':findings.append(dict(suite=name,**c))
    aggregate={s:sum(x[s] for x in sections.values()) for s in ('PASS','FAIL','REVIEW','SKIP')}
    status='FAIL' if missing or aggregate['FAIL'] or (not a.static_only and aggregate['SKIP']) else ('STATIC_ONLY' if a.static_only else ('REVIEW' if aggregate['REVIEW'] else 'PASS'))
    report=dict(status=status,mode='static' if a.static_only else 'runtime',sections=sections,totals=aggregate,missing_reports=missing,findings=findings)
    (root/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    md=['# Phase 6.3.2 run summary',f'**{status}** — {aggregate}', '', '| Suite | PASS | FAIL | REVIEW | SKIP |','|---|---:|---:|---:|---:|']
    md += [f"| {n} | {c['PASS']} | {c['FAIL']} | {c['REVIEW']} | {c['SKIP']} |" for n,c in sections.items()]
    if missing:md+=['','Missing required reports (failure): '+', '.join(missing)]
    md+=['','## Non-pass findings']+[f"- {f['status']} — {f['suite']}: {f['name']}" for f in findings]
    md+=['','Review findings are not passes and must be addressed before stable promotion. The retained Phase 6.3 visual suite still emits legacy heuristic reviews; use the new effects and doors reports to assess those specific issues. Required invalid captures and missing reports fail CI.']
    (root/'summary.md').write_text('\n'.join(md)+'\n');print(status,aggregate)
    return int(status=='FAIL')
if __name__=='__main__':raise SystemExit(main())
