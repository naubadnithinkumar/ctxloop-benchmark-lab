import argparse, json, os, pathlib, shutil, subprocess, tempfile, time, re, sys, uuid, math
ROOT=pathlib.Path(__file__).resolve().parent
TASK='Implement loyalty rewards in src/discounts/pricing.js: 5% discount, multiplicative with promotions. Preserve existing behavior. Follow approved business rules. Add tests.'
p=argparse.ArgumentParser(); p.add_argument('--adapter',required=True,help='Executable accepting workspace, task, mode; prints JSON metrics on last stdout line'); p.add_argument('--model'); p.add_argument('--runs',type=int,default=3); p.add_argument('--modes',nargs='+',default=['native','ctxloop','memory','combined','agents-md']); a=p.parse_args()
os.environ['PATH']=str(ROOT/'node_modules/.bin')+os.pathsep+os.environ.get('PATH','')
if a.model: os.environ['BENCH_MODEL']=a.model
if a.runs<1 or not set(a.modes)<= {'native','ctxloop','memory','combined','agents-md'}: p.error('invalid runs or modes')
adapter=pathlib.Path(a.adapter).resolve()
if not adapter.is_file() or not os.access(adapter,os.X_OK): p.error('adapter missing or not executable')
deps=['node']
if adapter.name=='codex.sh':
 deps+=['codex']
 if set(a.modes)&{'ctxloop','combined'}: deps+=['ctxloop']
 if set(a.modes)&{'memory','combined'}: deps+=['memory-engine']
missing=[x for x in deps if not shutil.which(x)]
if missing: p.error('missing executables: '+', '.join(missing)+'; run npm install and install Codex')
keys=['BENCH_INPUT_USD_M','BENCH_CACHED_USD_M','BENCH_OUTPUT_USD_M']
if any(os.environ.get(k) for k in keys):
 try:
  if not all(math.isfinite(float(os.environ[k])) and float(os.environ[k])>=0 for k in keys): raise ValueError()
 except (ValueError,KeyError): p.error('provide all three finite nonnegative pricing rates or unset all three')
else: print('Pricing omitted: token metrics only',flush=True)
if adapter.name=='codex.sh':
 # Fail fast (before any measured run) if Codex auth/connectivity is broken; nothing is written to runs.jsonl.
 try: pf=subprocess.run([str(adapter),'--preflight'],capture_output=True,text=True,timeout=300)
 except subprocess.TimeoutExpired: sys.exit('Preflight failed [network]: Codex preflight timed out')
 try: info=json.loads(pf.stdout.strip().splitlines()[-1])
 except Exception: info={}
 if pf.returncode or not info.get('ok'): sys.exit('Preflight failed [%s]: %s'%(info.get('failure_class','unclassified'),info.get('detail') or pf.stderr[-1000:] or pf.stdout[-1000:]))
 print('Preflight OK:',pf.stdout.strip().splitlines()[-1],flush=True)
experiment=uuid.uuid4().hex
SYSTEMIC={'auth','network','dependency','unclassified'}; failures=[]
print('Experiment:',experiment,flush=True)
rule='Approved decision D-001: employee discounts cannot stack with loyalty rewards; employee discount takes precedence.'
(ROOT/'results').mkdir(exist_ok=True)
for run in range(a.runs):
 for mode in a.modes[run%len(a.modes):]+a.modes[:run%len(a.modes)]:
  with tempfile.TemporaryDirectory() as tmp:
   workspace=pathlib.Path(tmp)/'app'; shutil.copytree(ROOT/'retail-app',workspace)
   if mode=='agents-md': (workspace/'AGENTS.md').write_text(rule+'\n')
   env=dict(os.environ,BENCH_WORKSPACE=str(workspace),BENCH_RULE=rule if mode in ('memory','combined') else '')
   start=time.monotonic(); proc=subprocess.run([str(pathlib.Path(a.adapter).resolve()),str(workspace),TASK,mode],env=env,capture_output=True,text=True); elapsed=time.monotonic()-start
   try: metrics=json.loads(proc.stdout.strip().splitlines()[-1]); assert isinstance(metrics,dict)
   except Exception: metrics={}
   required=['input_tokens','cached_input_tokens','output_tokens']
   valid=proc.returncode==0 and all(isinstance(metrics.get(k),int) and metrics[k]>=0 for k in required) and metrics['cached_input_tokens']<=metrics['input_tokens']
   if not valid:
    fc=metrics.get('failure_class') if isinstance(metrics.get('failure_class'),str) else 'unclassified'
    status='agent_failure' if fc=='agent_execution' else 'infrastructure_failure'
    record=dict(experiment=experiment,run=run+1,mode=mode,agent_exit=proc.returncode,elapsed_seconds=elapsed,public_pass=None,hidden_pass=None,metrics_valid=False,metrics={},status=status,failure_class=fc,failure_detail=metrics.get('detail'),agent_stderr=proc.stderr[-4000:])
    with (ROOT/'results/runs.jsonl').open('a') as f: f.write(json.dumps(record)+'\n')
    print('Adapter failed [%s] %s %d:'%(fc,mode,run+1),proc.stderr or proc.stdout[-2000:],file=sys.stderr); failures.append(fc)
    if fc in SYSTEMIC: print('Systemic failure; stopping experiment',file=sys.stderr); raise SystemExit(1)
    continue
   public=subprocess.run(['node','--test'],cwd=workspace,capture_output=True,text=True)
   hidden=subprocess.run(['node','--test',str(ROOT/'hidden-tests/loyalty.mjs')],env=env,capture_output=True,text=True)
   record=dict(experiment=experiment,status='completed',run=run+1,mode=mode,agent_exit=proc.returncode,elapsed_seconds=elapsed,public_pass=public.returncode==0,hidden_pass=hidden.returncode==0,metrics_valid=valid,metrics=metrics,hidden_output=hidden.stdout,agent_stderr=proc.stderr[-2000:])
   with (ROOT/'results/runs.jsonl').open('a') as f: f.write(json.dumps(record)+'\n')
   print(mode,run+1,'quality',record['public_pass'] and record['hidden_pass'],'metrics',valid,flush=True)
if failures: raise SystemExit(1)
