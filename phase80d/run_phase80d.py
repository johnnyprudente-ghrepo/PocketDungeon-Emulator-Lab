#!/usr/bin/env python3
"""Phase 8.0-D: frozen baseline gate plus exact candidate runtime suites."""
import argparse,collections,hashlib,json,subprocess,sys
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parent
sys.path.insert(0,str(P/'tools'))
from build_test014d import build,BASE_SHA
SHA='e6cf738f6780bdb70775aefafe0a4f740ae30347edf2891d60d493b920878bf6'
EXPECTED=dict(preflight=4,boss=278,effects=190,doors=None,visual=170,restart=36,economy=10,pause=10,diversity=4,actors=3,puzzles=13)
REVIEW={'revised combat effect retention','candidate combat effect retention','ordinary room transition blanking','candidate vs baseline doorway blanking'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
 for p,h in json.loads((P/'frozen-c-identities.json').read_text()).items():
  assert (ROOT/p).is_file() and sha(ROOT/p)==h,'Frozen C changed: '+p
 subprocess.run([sys.executable,str(ROOT/'phase80c/run_phase80c.py'),'--part','verify'],cwd=ROOT,check=True)
 base=P/'roms/PocketDungeon-Test014-C.gbc';cand=P/'roms/PocketDungeon-Test014-D.gbc'
 assert sha(base)==BASE_SHA==sha(ROOT/'phase80c/roms/PocketDungeon-Test014-C.gbc')
 assert sha(cand)==SHA
 b,m=build(base.read_bytes());assert b==cand.read_bytes() and m==json.loads(cand.with_suffix('.manifest.json').read_text())
 print('PASS exact IDs, frozen baseline and byte-reproducible candidate',SHA)
def aggregate(out):
 issues=[];suites={};counts=collections.Counter();reviews=[]
 def check(ok,msg):
  if not ok:issues.append(msg)
 try:
  f=json.loads((out/'frozen-c/summary.json').read_text())
  check(f['candidate_sha256']==BASE_SHA,'Wrong frozen C')
  check(f['candidate_totals']==dict(PASS=748,FAIL=0,REVIEW=3,SKIP=0) and not f['issues'],'Frozen C gate failed')
  check(f['frozen_b_totals']==dict(PASS=742,FAIL=0,REVIEW=3,SKIP=0),'Frozen B gate failed')
  check(f['frozen_a_totals']==dict(PASS=745,FAIL=0,REVIEW=3,SKIP=0),'Frozen A gate failed')
  check(f['frozen_013c_totals']==dict(PASS=778,FAIL=0,REVIEW=3,SKIP=0),'Frozen 013 gate failed')
 except Exception as e:issues.append('Frozen result unavailable: '+str(e));f={}
 for name,n in EXPECTED.items():
  try:
   r=json.loads((out/name/'report.json').read_text());c=collections.Counter(x['status'] for x in r['checks'])
   check(r.get('rom_sha256',r.get('adapter',{}).get('candidate_sha256'))==SHA,name+': candidate identity mismatch')
   if n is not None:check(c['PASS']==n,name+': unexpected count '+str(c))
   else:
    # Different generated graphs have different directed-edge counts.
    check(set(r['builds'])=={'previous','candidate'},name+': missing graph results')
    for label,b in r['builds'].items():
     expected=sum(v is not None for row in b['graph'] for v in row)
     check(len(b['crossings'])==expected and all(x['restored'] for x in b['crossings']),label+': incomplete actual graph traversal')
    check(c['PASS']+c['REVIEW']>=25,'door checks unexpectedly incomplete')
   check(c['FAIL']==c['SKIP']==0,name+': failed/skipped checks '+str(c))
   for x in r['checks']:
    if x['status']=='REVIEW':
     check(x['name'] in REVIEW,'unexpected review '+x['name']);reviews.append(dict(suite=name,**x))
   suites[name]={k:c[k] for k in ('PASS','FAIL','REVIEW','SKIP')};counts.update(c)
  except Exception as e:issues.append(name+': missing/invalid report '+str(e))
 totals={k:counts[k] for k in ('PASS','FAIL','REVIEW','SKIP')}
 data=dict(status='FAIL' if issues else 'PASS_WITH_REVIEW' if reviews else 'PASS',candidate_sha256=SHA,baseline_sha256=BASE_SHA,candidate_totals=totals,frozen_c_totals=f.get('candidate_totals'),suites=suites,reviews=reviews,issues=issues,limitations=['C and every earlier gate run independently unchanged. C v3-only tests are replaced on D by version-aware checks; diagnostic actor/theme coverage also runs on D.','Natural door adapter collects the key with D-pad, routes around the chest and holds a direction until actual movement (up to four frames); original traversal/restoration checks and blank thresholds retained.','Some scenarios use explicitly labeled position, balance, completion or enemy-HP fixtures. All 5,120 graph/seed cases are a model, not a live emulator exhaustive run.','No physical cartridge, actual power interruption, or manual acceptance.'])
 (out/'summary.json').write_text(json.dumps(data,indent=2)+'\n')
 lines=['# Pocket Dungeon Phase 8.0-D — automated regression','',f"**{data['status']}**",'',f'Candidate SHA-256: `{SHA}`','',f"Frozen Test014-C: {data['frozen_c_totals']}",'','| Suite | PASS | FAIL | REVIEW | SKIP |','|---|---:|---:|---:|---:|']+[f"| {k} | {v['PASS']} | {v['FAIL']} | {v['REVIEW']} | {v['SKIP']} |" for k,v in suites.items()]+[f"| **Total** | **{totals['PASS']}** | **{totals['FAIL']}** | **{totals['REVIEW']}** | **{totals['SKIP']}** |",'','## Review items']+[f"- {x['name']}: {x.get('detail')}" for x in reviews]+['','## Issues']+[f'- {x}' for x in issues or ['None.']]+['','## Limitations']+[f'- {x}' for x in data['limitations']]
 (out/'summary.md').write_text('\n'.join(lines)+'\n');print('\n'.join(lines));return bool(issues)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--part',choices=['all','verify','frozen','candidate','summary'],default='all');ap.add_argument('--output',type=Path,default=ROOT/'test-results/phase80d');a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);failed=[]
 def run(path,*args,log):
  cmd=[sys.executable,str(ROOT/path),*map(str,args)];print('RUN',*cmd,flush=True)
  with (out/log).open('w') as file:r=subprocess.run(cmd,cwd=ROOT,stdout=file,stderr=subprocess.STDOUT)
  print((out/log).read_text(),end='')
  if r.returncode:failed.append(str(path))
 if a.part in ('all','verify','frozen','candidate'):verify()
 if a.part in ('all','frozen'):run('phase80c/run_phase80c.py','--output',out/'frozen-c',log='frozen-c.log')
 if a.part in ('all','candidate'):
  for s in EXPECTED:
   if s=='puzzles':run('phase80d/tests/phase80d_puzzles.py','--output',out/s,log=s+'.log')
   elif s in ('economy','pause','diversity','actors'):run('phase80d/tests/inherited_'+s+'.py','--output',out/s,log=s+'.log')
   else:run('phase80d/tests/inherited_visual.py','--suite',s,'--output',out/s,log=s+'.log')
 if a.part in ('all','summary') and aggregate(out):failed.append('aggregate')
 if failed:print('FAILED',failed)
 return int(bool(failed))
if __name__=='__main__':raise SystemExit(main())
