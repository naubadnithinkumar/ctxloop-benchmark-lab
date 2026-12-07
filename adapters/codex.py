#!/usr/bin/env python3
"""Codex CLI adapter: actual usage events, explicit pricing, real context CLIs.

Failures are printed as a final JSON line {"failure_class": ..., "detail": ...} with exit 1.
failure_class: auth | network | dependency | agent_execution.
`codex.py --preflight` validates Codex connectivity/auth with one minimal turn.
"""
import json,os,pathlib,re,shutil,socket,subprocess,sys,tempfile,time
from urllib.parse import urlparse
ROOT=pathlib.Path(__file__).resolve().parent.parent
AUTH_RE=re.compile(r'\b401\b|unauthorized|not logged in|log ?in again|sign in again|token[_ ]expired|refresh[_ ]token|invalid[_ ]api[_ ]key|authentication',re.I)
NET_RE=re.compile(r'connection (refused|failed|reset)|failed to connect|error sending request|stream disconnected|waiting for network|dns|timed out|timeout|certificate|\btls\b|os error (54|60|61|65)|proxy|unreachable|econn',re.I)
RECONNECT_RE=re.compile(r'Reconnecting\.\.\.',re.I)
SECRET_RE=re.compile(r'sk-[A-Za-z0-9_-]{8,}|Bearer\s+\S+|eyJ[A-Za-z0-9_-]{10,}(\.[A-Za-z0-9_-]+){0,2}|((access|refresh|id)_token|api[_-]?key)["\']?\s*[:=]\s*["\']?[^\s"\',}]+',re.I)
class AdapterError(Exception):
 def __init__(self,kind,detail):super().__init__(detail);self.kind=kind;self.detail=detail
def redact(text):return SECRET_RE.sub('<REDACTED>',str(text))
def binary(name):
 """Prefer the repo-local npm binary, then PATH."""
 local=ROOT/'node_modules'/'.bin'/name
 if local.is_file() and os.access(local,os.X_OK):return str(local)
 found=shutil.which(name)
 if found:return found
 raise AdapterError('dependency','%s not found in %s or PATH; run npm install / install the CLI'%(name,local.parent))
def decode(x):return x.decode('utf-8','replace') if isinstance(x,bytes) else (x or '')
def run(cmd,cwd,env,stdin=None,timeout=600):
 """Setup commands (node, ctxloop, memory-engine): any failure is a dependency failure."""
 try:r=subprocess.run(cmd,cwd=cwd,env=env,input=stdin,text=True,capture_output=True,timeout=timeout)
 except (OSError,subprocess.TimeoutExpired) as e:raise AdapterError('dependency','%s: %s'%(pathlib.Path(cmd[0]).name,e))
 if r.returncode:raise AdapterError('dependency','%s exit %s: %s'%(pathlib.Path(cmd[0]).name,r.returncode,r.stderr[-1500:]))
 return r.stdout
def parse_events(out):
 events=[]
 for line in out.splitlines():
  try:x=json.loads(line)
  except ValueError:continue
  if isinstance(x,dict):events.append(x)
 return events
def messages(events):
 m=[]
 for x in events:
  t=x.get('type')
  if t=='error':m.append(str(x.get('message','')))
  elif t=='turn.failed':m.append(str((x.get('error') or {}).get('message','')))
  elif t=='item.completed' and (x.get('item') or {}).get('type')=='error':m.append(str(x['item'].get('message','')))
 return m
def base_url():
 """Effective Codex endpoint override (env or top-level config.toml key), if any."""
 if os.environ.get('OPENAI_BASE_URL'):return os.environ['OPENAI_BASE_URL']
 cfg=pathlib.Path(os.environ.get('CODEX_HOME') or pathlib.Path.home()/'.codex')/'config.toml'
 try:
  for line in cfg.read_text().splitlines():
   if line.startswith('['):break
   m=re.match(r'\s*openai_base_url\s*=\s*"([^"]+)"',line)
   if m:return m.group(1)
 except OSError:pass
 return None
def classify(text,events,kind_hint=None):
 """Map a terminal Codex failure to auth | network | agent_execution."""
 if AUTH_RE.search(text):return 'auth'
 if NET_RE.search(text) or kind_hint=='network':return 'network'
 return 'agent_execution'
def codex_turn(codex,prompt,cwd,env,sandbox,model,timeout=600):
 """Run one Codex turn. Transient reconnects are tolerated when the turn completes."""
 cmd=[codex,'exec','--json','--skip-git-repo-check','--sandbox',sandbox,'-c','approval_policy="never"']+(['--model',model] if model else [])+[prompt]
 try:r=subprocess.run(cmd,cwd=cwd,env=env,text=True,capture_output=True,timeout=timeout,stdin=subprocess.DEVNULL)
 except subprocess.TimeoutExpired as e:
  ev=parse_events(decode(e.stdout));hint='network' if any(RECONNECT_RE.search(x) for x in messages(ev)) else None
  raise AdapterError(classify('',ev,hint) if hint else 'agent_execution','codex timed out after %ss; last events: %s'%(timeout,' | '.join(messages(ev)[-3:])))
 except OSError as e:raise AdapterError('dependency','cannot execute codex: %s'%e)
 events=parse_events(r.stdout);terminal=[x for x in events if x.get('type') in ('turn.completed','turn.failed')]
 if r.returncode==0 and terminal and terminal[-1]['type']=='turn.completed':
  usage=[x.get('usage') for x in events if x.get('type')=='turn.completed']
  req=('input_tokens','cached_input_tokens','output_tokens')
  if not all(isinstance(u,dict) and all(isinstance(u.get(k),int) and u[k]>=0 for k in req) for u in usage):
   raise AdapterError('agent_execution','turn.completed without valid usage telemetry')
  return events,usage
 detail=' | '.join(messages(events)[-4:]) or 'no terminal turn event'
 text=detail+'\n'+r.stderr[-1500:]
 raise AdapterError(classify(text,events),'codex exit %s, %s; stderr: %s'%(r.returncode,detail,r.stderr[-600:].strip()))
def codex_env():
 e=dict(os.environ);e.pop('BENCH_RULE',None)
 e['PATH']=str(ROOT/'node_modules'/'.bin')+os.pathsep+e.get('PATH','')
 return e
def preflight():
 env=codex_env();codex=binary('codex');url=base_url()
 version=subprocess.run([codex,'--version'],capture_output=True,text=True,env=env).stdout.strip()
 if url:
  u=urlparse(url)
  if u.hostname in ('127.0.0.1','localhost','::1'):
   try:socket.create_connection((u.hostname,u.port or (443 if u.scheme=='https' else 80)),timeout=3).close()
   except OSError as e:raise AdapterError('network','Codex base URL override %s is unreachable (%s); remove openai_base_url from config.toml or start that service'%(url,e))
 with tempfile.TemporaryDirectory() as d:
  try:events,usage=codex_turn(codex,'Respond with OK',d,env,'read-only',os.environ.get('BENCH_MODEL'),timeout=180)
  except AdapterError as e:
   if url and e.kind=='network':e.detail+=' [openai_base_url override: %s]'%url
   raise
 return dict(ok=True,codex_version=version,base_url_override=url,transient_reconnects=sum(bool(RECONNECT_RE.search(m)) for m in messages(events)),input_tokens=sum(u['input_tokens'] for u in usage),output_tokens=sum(u['output_tokens'] for u in usage))
def main():
 if sys.argv[1:]==['--preflight']:return preflight()
 workspace,task,mode=sys.argv[1:];root=pathlib.Path(workspace);env=codex_env()
 model=os.environ.get('BENCH_MODEL');keys=['BENCH_INPUT_USD_M','BENCH_CACHED_USD_M','BENCH_OUTPUT_USD_M']
 rates=[float(os.environ[k]) for k in keys] if all(os.environ.get(k) for k in keys) else None
 if rates and any(x<0 for x in rates):raise ValueError('negative price')
 codex=binary('codex');versions=dict(codex=subprocess.run([codex,'--version'],capture_output=True,text=True,env=env).stdout.strip())
 def mem(op,**params):
  r=json.loads(run([binary('memory-engine')],root,env,json.dumps(dict(version=1,operation=op,params=params))))
  if not r.get('ok'):raise AdapterError('dependency','memory-engine: '+str(r)[:500])
  return r['result']
 context='';start=time.monotonic();pack='';budget=None;strategy=os.environ.get('BENCH_CONTEXT_STRATEGY','targeted')
 if strategy not in ('append','targeted'):raise ValueError('invalid BENCH_CONTEXT_STRATEGY')
 if mode in ('memory','combined'):
  # Controlled prior evidence: execute independent corrected fixture outside agent workspace.
  with tempfile.TemporaryDirectory() as d:
   script=pathlib.Path(d)/'evidence.js';script.write_text('const assert=require("node:assert/strict"); const total=(c,e,l)=>Math.round(c*(e?.8:l?.95:1)); assert.equal(total(10000,true,true),8000);')
   run([binary('node'),str(script)],root,env)
  rule='Employee discounts must not stack with loyalty rewards; employee discount takes precedence.'
  x=mem('record',value=dict(type='corrective',title='Employee loyalty discount exclusion',learning=rule,evidence=['test:prior-discount']))
  mem('verify',id=x['id'],evidence=dict(adapter='coding',test='prior-discount',evidenceId='test:prior-discount',context='retail-pricing-v1',result='passed',reviewed=True))
  memories=mem('retrieve',query='employee loyalty discount',context='retail-pricing-v1',adapter='coding')
  if not memories:raise AdapterError('dependency','Memory retrieval returned nothing')
  context+='\nVerified historical data (check applicability):\n'+json.dumps(memories)
  try:versions['memory-engine']=json.loads((ROOT/'node_modules/@nithin-naubad/memory-engine/package.json').read_text())['version']
  except (OSError,ValueError,KeyError):versions['memory-engine']=None
 if mode in ('ctxloop','combined'):
  ctx=binary('ctxloop');versions['ctxloop']=run([ctx,'--version'],root,env).strip()
  budget=int(os.environ.get('BENCH_CONTEXT_BUDGET','1000'))
  if budget<1:raise ValueError('context budget must be positive')
  run([ctx,'build'],root,env);pack=run([ctx,'pack',task,'--budget',str(budget)],root,env)
  if not pack.strip():raise AdapterError('dependency','Empty context pack')
  context+='\nRepository context:\n'+pack
  if strategy=='targeted':context+='\nUse the context above as your initial repository map. Start with the referenced implementation and tests. Avoid broad scans or rereading supplied excerpts unless needed to verify correctness. Inspect additional files whenever evidence is insufficient; run tests and preserve behavior.'
 setup_seconds=time.monotonic()-start
 events,usage=codex_turn(codex,task+context,root,env,'workspace-write',model)
 i=sum(x['input_tokens'] for x in usage);c=sum(x['cached_input_tokens'] for x in usage);o=sum(x['output_tokens'] for x in usage)
 if not 0<=c<=i:raise AdapterError('agent_execution','Invalid cache telemetry')
 extra={k:sum(u[k] for u in usage) for k in ('reasoning_output_tokens','cache_write_input_tokens') if all(isinstance(u.get(k),int) for u in usage)}
 tools=sum(1 for x in events if x.get('type')=='item.completed' and (x.get('item') or {}).get('type') in ('command_execution','file_change','mcp_tool_call','web_search'))
 commands=[dict(command=(x.get('item') or {}).get('command',''),exit_code=(x.get('item') or {}).get('exit_code'),output_characters=len((x.get('item') or {}).get('aggregated_output') or '')) for x in events if x.get('type')=='item.completed' and (x.get('item') or {}).get('type')=='command_execution']
 return dict(context_strategy=strategy if budget else None,context_budget=budget,pack_characters=len(pack),uncached_input_tokens=i-c,command_count=len(commands),command_trace=commands,input_tokens=i,cached_input_tokens=c,output_tokens=o,**extra,turns=len(usage),tool_calls=tools,transient_reconnects=sum(bool(RECONNECT_RE.search(m)) for m in messages(events)),cost_usd=((i-c)*rates[0]+c*rates[1]+o*rates[2])/1e6 if rates else None,setup_cost_usd=0,retrieval_cost_usd=0,setup_seconds=setup_seconds,model=model or 'codex configured default',versions=versions,usage_source='codex turn.completed',cost_source='operator supplied rates; local setup inference zero',context_characters=len(context))
if __name__=='__main__':
 try:print(json.dumps(main()))
 except AdapterError as e:
  d=redact(e.detail);print(d,file=sys.stderr);print(json.dumps(dict(failure_class=e.kind,detail=d)));sys.exit(1)
