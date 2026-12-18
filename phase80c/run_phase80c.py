#!/usr/bin/env python3
"""Independent frozen B gate, live C tests, strict aggregate report."""
import argparse,collections,hashlib,json,subprocess,sys
from pathlib import Path
PHASE=Path(__file__).resolve().parent;ROOT=PHASE.parent
sys.path.insert(0,str(PHASE/'tools'))
from build_test014c import BASE_SHA,build
CANDIDATE='3c6349172f2591ca0d81f8f03e8c4d2428ff506b3315a5329eaf81a2633daf1b'
EXPECTED=dict(preflight=4,boss=278,effects=190,doors=39,visual=170,restart=36,economy=10,pause=10,diversity=8,actors=3)
REVIEW={'revised combat effect retention','candidate combat effect retention','ordinary room transition blanking'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
 for p,h in json.loads((PHASE/'frozen-identities.json').read_text()).items():
  assert (ROOT/p).is_file() and sha(ROOT/p)==h,f'Frozen file missing or changed: {p}'
 subprocess.run([sys.executable,str(ROOT/'phase80b/run_phase80b.py'),'--part','verify'],cwd=ROOT,check=True)
 base=PHASE/'roms/PocketDungeon-Test014-B.gbc';cand=PHASE/'roms/PocketDungeon-Test014-C.gbc'
 assert sha(base)==BASE_SHA==sha(ROOT/'phase80b/roms/PocketDungeon-Test014-B.gbc')
 assert sha(cand)==CANDIDATE
 b,m=build(base.read_bytes());assert b==cand.read_bytes() and m==json.loads(cand.with_suffix('.manifest.json').read_text())
 print('PASS exact frozen identities and reproducible candidate',CANDIDATE)
def summary(out):
 issues=[];suites={};counts=collections.Counter();findings=[]
 def check(ok,msg):
  if not ok:issues.append(msg)
 try:
  b=json.loads((out/'frozen-b/summary.json').read_text())
  check(b['candidate_sha256']==BASE_SHA,'frozen B ROM mismatch')
  check(b['candidate_totals']==dict(PASS=742,FAIL=0,REVIEW=3,SKIP=0),'frozen B regression changed')
  check(b['frozen_a_totals']==dict(PASS=745,FAIL=0,REVIEW=3,SKIP=0),'frozen A regression changed')
  check(b['frozen_c_totals']==dict(PASS=778,FAIL=0,REVIEW=3,SKIP=0),'frozen 013-C regression changed')
  check(b['helper_oracle_checks']==18 and not b['issues'],'frozen helper/gate failure')
 except Exception as e:issues.append(f'Frozen B report missing or invalid: {e}');b={}
 for s,n in EXPECTED.items():
  try:
   r=json.loads((out/s/'report.json').read_text())
   check(r.get('rom_sha256',r.get('adapter',{}).get('candidate_sha256'))==CANDIDATE,f'{s}: ROM mismatch')
   c=collections.Counter(x['status'] for x in r['checks']);suites[s]={k:c[k] for k in ('PASS','FAIL','REVIEW','SKIP')};counts.update(c)
   check(c['PASS']==n and c['FAIL']==c['SKIP']==0,f'{s}: changed count or failure {c}')
   names={x['name'] for x in r['checks'] if x['status']=='REVIEW'}
   check(names==(REVIEW if s=='visual' else set()),f'{s}: unexpected review {names}')
   if 'summary' in r:check(r['summary']==suites[s],f'{s}: report totals mismatch')
   findings.extend(dict(suite=s,**x) for x in r['checks'] if x['status']=='REVIEW')
  except Exception as e:issues.append(f'{s}: missing/invalid report: {e}')
 totals={k:counts[k] for k in ('PASS','FAIL','REVIEW','SKIP')}
 check(totals==dict(PASS=sum(EXPECTED.values()),FAIL=0,REVIEW=3,SKIP=0),'candidate total changed')
 limits=['Original Test014-B gate (including its original persistence suite) reruns independently. C uses dedicated version-aware journal tests and inherited pause/economy adapters, not the old v1/v2-only persistence suite.','Controlled actor/equipment/doorway fixtures are labeled in reports; inherited natural door, boss, menu and restart tests also run.','No physical hardware, power-interruption or subjective manual acceptance.','Local reports do not establish GitHub Actions completion.']
 data=dict(status='FAIL' if issues else 'PASS_WITH_INHERITED_REVIEW',candidate_sha256=CANDIDATE,baseline_sha256=BASE_SHA,candidate_totals=totals,suites=suites,frozen_b_totals=b.get('candidate_totals'),frozen_a_totals=b.get('frozen_a_totals'),frozen_013c_totals=b.get('frozen_c_totals'),helper_oracle_checks=b.get('helper_oracle_checks'),findings=findings,issues=issues,limitations=limits)
 (out/'summary.json').write_text(json.dumps(data,indent=2)+'\n')
 lines=['# Pocket Dungeon Phase 8.0-C regression results','',f"**{data['status']}**",'',f'Candidate SHA-256: `{CANDIDATE}`','', '| Suite | PASS | FAIL | REVIEW | SKIP |','|---|---:|---:|---:|---:|']
 lines += [f"| {s} | {v['PASS']} | {v['FAIL']} | {v['REVIEW']} | {v['SKIP']} |" for s,v in suites.items()]
 lines += [f"| **Candidate total** | **{totals['PASS']}** | **{totals['FAIL']}** | **{totals['REVIEW']}** | **{totals['SKIP']}** |",'',f"Frozen Test014-B: {data['frozen_b_totals']}",f"Frozen Test014-A: {data['frozen_a_totals']}",f"Frozen Test013-C: {data['frozen_013c_totals']}",f"Helper/oracle checks: {data['helper_oracle_checks']}",'','## Inherited visual review items']+[f"- {x['name']}: {x.get('detail')}" for x in findings]+['','## Issues']+[f'- {x}' for x in issues or ['None.']]+['','## Limitations']+[f'- {x}' for x in limits]
 (out/'summary.md').write_text('\n'.join(lines)+'\n');print('\n'.join(lines));return int(bool(issues))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--part',choices=['all','verify','frozen','candidate','summary'],default='all');ap.add_argument('--output',type=Path,default=ROOT/'test-results/phase80c');a=ap.parse_args()
 out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);failed=[]
 def run(path,*args,log):
  cmd=[sys.executable,str(ROOT/path),*map(str,args)];print('RUN',*cmd,flush=True)
  with (out/log).open('w') as f:r=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
  print((out/log).read_text(),end='')
  if r.returncode:failed.append(path)
 if a.part in ('all','verify','frozen','candidate'):verify()
 if a.part in ('all','frozen'):run('phase80b/run_phase80b.py','--output',out/'frozen-b',log='frozen-b.log')
 if a.part in ('all','candidate'):
  for s in EXPECTED:
   if s in ('diversity','actors'):run(f'phase80c/tests/phase80c_{s}.py','--output',out/s,log=s+'.log')
   elif s in ('economy','pause'):run(f'phase80c/tests/inherited_{s}.py','--output',out/s,log=s+'.log')
   else:run('phase80c/tests/inherited_visual.py','--suite',s,'--output',out/s,log=s+'.log')
 if a.part in ('all','summary') and summary(out):failed.append('summary')
 if failed:print('FAILED',failed)
 return int(bool(failed))
if __name__=='__main__':raise SystemExit(main())
