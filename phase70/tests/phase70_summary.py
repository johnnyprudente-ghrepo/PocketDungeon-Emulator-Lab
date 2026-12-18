"""Summarize separate Gate A suites. Missing tests, FAIL/SKIP and NEW reviews block."""
import argparse,json
from pathlib import Path
SUITES=['routines','live','regression/preflight','regression/boss','regression/effects','regression/doors','regression/visual','regression/restart']
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path);a=p.parse_args();root=a.root;root.mkdir(parents=True,exist_ok=True)
 results={};missing=[];findings=[];unexpected=[]
 for n in SUITES:
  report=root/n/'report.json'
  if not report.exists():missing.append(n);continue
  r=json.loads(report.read_text());checks=r.get('checks',[])
  if not checks:missing.append(n);continue
  results[n]={s:sum(x['status']==s for x in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
  for x in checks:
   if x['status']=='PASS':continue
   findings.append(dict(suite=n,**x))
   allowed=n=='regression/visual' and x['status']=='REVIEW' and (
     x['name']=='ordinary room transition blanking' or
     (x['name'] in ('revised combat effect retention','candidate combat effect retention') and
      x['detail'].get('requested')==98 and x['detail'].get('present')==47))
   if not allowed:unexpected.append(dict(suite=n,**x))
 totals={s:sum(v[s] for v in results.values()) for s in ('PASS','FAIL','REVIEW','SKIP')}
 status='FAIL' if missing or unexpected or totals['FAIL'] or totals['SKIP'] else ('REVIEW' if totals['REVIEW'] else 'PASS')
 summary=dict(status=status,totals=totals,suites=results,missing=missing,findings=findings,unexpected_findings=unexpected,
   scope='Gate A only: actual PyBoy cartridge probe and full frozen-suite candidate adapter. Not a gameplay save, title screen or Continue release.')
 (root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
 lines=['# Phase 7.0-A — cartridge persistence gate',f'**{status}** — {totals}','',
        '| Suite | PASS | FAIL | REVIEW | SKIP |','|---|---:|---:|---:|---:|']
 lines += [f"| {n} | {v['PASS']} | {v['FAIL']} | {v['REVIEW']} | {v['SKIP']} |" for n,v in results.items()]
 lines+=['','## Findings']+[f"- {f['status']} — {f['suite']}: {f['name']}" for f in findings]
 if missing:lines+=['','Missing required reports: '+', '.join(missing)]
 lines+=['','Known frozen heuristic reviews remain reviews; deterministic effects and natural doorway suites must pass independently.','No physical cartridge testing and no gameplay save/continue implementation.']
 (root/'summary.md').write_text('\n'.join(lines)+'\n');print(status,totals);return int(status=='FAIL')
if __name__=='__main__':raise SystemExit(main())
