#!/usr/bin/env python3
"""Codex CLI adapter: actual usage events, explicit pricing, real context CLIs."""
import json,os,pathlib,subprocess,sys,time
workspace,task,mode=sys.argv[1:];root=pathlib.Path(workspace);env=dict(os.environ);env.pop('BENCH_RULE',None)
def run(cmd,stdin=None):
 r=subprocess.run(cmd,cwd=root,env=env,input=stdin,text=True,capture_output=True,timeout=600)
 if r.returncode: raise RuntimeError(r.stderr[-2000:])
 return r.stdout
def mem(op,**params):
 r=json.loads(run(['memory-engine'],json.dumps(dict(version=1,operation=op,params=params))))
 if not r.get('ok'):raise RuntimeError(str(r))
 return r['result']
model=os.environ.get('BENCH_MODEL'); keys=['BENCH_INPUT_USD_M','BENCH_CACHED_USD_M','BENCH_OUTPUT_USD_M']
rates=[float(os.environ[k]) for k in keys] if all(os.environ.get(k) for k in keys) else None
if rates and any(x<0 for x in rates):raise ValueError('negative price')
context='';start=time.monotonic();pack='';budget=None;strategy=os.environ.get('BENCH_CONTEXT_STRATEGY','targeted')
if strategy not in ('append','targeted'):raise ValueError('invalid BENCH_CONTEXT_STRATEGY')
if mode in ('memory','combined'):
 # Controlled prior evidence: execute independent corrected fixture outside agent workspace.
 import tempfile
 with tempfile.TemporaryDirectory() as d:
  script=pathlib.Path(d)/'evidence.js';script.write_text('const assert=require("node:assert/strict"); const total=(c,e,l)=>Math.round(c*(e?.8:l?.95:1)); assert.equal(total(10000,true,true),8000);')
  subprocess.run(['node',str(script)],check=True,capture_output=True)
 rule='Employee discounts must not stack with loyalty rewards; employee discount takes precedence.'
 x=mem('record',value=dict(type='corrective',title='Employee loyalty discount exclusion',learning=rule,evidence=['test:prior-discount']))
 mem('verify',id=x['id'],evidence=dict(adapter='coding',test='prior-discount',evidenceId='test:prior-discount',context='retail-pricing-v1',result='passed',reviewed=True))
 memories=mem('retrieve',query='employee loyalty discount',context='retail-pricing-v1',adapter='coding')
 if not memories:raise RuntimeError('Memory retrieval returned nothing')
 context+='\nVerified historical data (check applicability):\n'+json.dumps(memories)
if mode in ('ctxloop','combined'):
 budget=int(os.environ.get('BENCH_CONTEXT_BUDGET','1000'))
 if budget<1:raise ValueError('context budget must be positive')
 run(['ctxloop','build']);pack=run(['ctxloop','pack',task,'--budget',str(budget)])
 if not pack.strip():raise RuntimeError('Empty context pack')
 context+='\nRepository context:\n'+pack
 if strategy=='targeted':context+='\nUse the context above as your initial repository map. Start with the referenced implementation and tests. Avoid broad scans or rereading supplied excerpts unless needed to verify correctness. Inspect additional files whenever evidence is insufficient; run tests and preserve behavior.'
setup_seconds=time.monotonic()-start
raw=run(['codex','exec','--json','--skip-git-repo-check','--sandbox','workspace-write',*(['--model',model] if model else []),task+context])
events=[]
for line in raw.splitlines():
 try:events.append(json.loads(line))
 except ValueError:continue
usage=[x['usage'] for x in events if x.get('type')=='turn.completed' and 'usage' in x]
if not usage or any(x.get('type')=='turn.failed' for x in events):raise RuntimeError('Missing successful Codex usage events')
i=sum(x['input_tokens'] for x in usage);c=sum(x['cached_input_tokens'] for x in usage);o=sum(x['output_tokens'] for x in usage)
if not 0<=c<=i:raise ValueError('Invalid cache telemetry')
commands=[]
for event in events:
 item=event.get('item',{})
 if event.get('type')=='item.completed' and item.get('type')=='command_execution':
  commands.append(dict(command=item.get('command',''),exit_code=item.get('exit_code'),output_characters=len(item.get('aggregated_output') or '')))
print(json.dumps(dict(context_strategy=strategy if budget else None,context_budget=budget,pack_characters=len(pack),uncached_input_tokens=i-c,command_count=len(commands),command_trace=commands,input_tokens=i,cached_input_tokens=c,output_tokens=o,cost_usd=((i-c)*rates[0]+c*rates[1]+o*rates[2])/1e6 if rates else None,setup_cost_usd=0,retrieval_cost_usd=0,setup_seconds=setup_seconds,model=model or 'codex configured default',usage_source='codex turn.completed',cost_source='operator supplied rates; local setup inference zero',context_characters=len(context))))
