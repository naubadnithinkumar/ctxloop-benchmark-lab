import json, pathlib, statistics
p=pathlib.Path(__file__).parent/'results/runs.jsonl'
if not p.exists(): raise SystemExit('No measured runs yet.')
rows=[json.loads(x) for x in p.read_text().splitlines()]; base=None
for mode in ['native','ctxloop','memory','combined','agents-md']:
 r=[x for x in rows if x['mode']==mode]; v=[x for x in r if x['metrics_valid'] and x['agent_exit']==0]; print(mode, 'quality passes',sum(x['public_pass'] and x['hidden_pass'] and x['agent_exit']==0 for x in r),'/',len(r),'valid usage',len(v))
 if not v: continue
 m=statistics.mean(x['metrics']['input_tokens'] for x in v); c=statistics.mean(sum(x['metrics'][k] for k in ['cost_usd','setup_cost_usd','retrieval_cost_usd']) for x in v)
 if mode=='native': base=(m,c)
 print(' mean input tokens:',m,'mean total cost USD:',c)
 if base: print(' savings vs native:',*[round(100*(1-y/b),2) if b else None for y,b in zip((m,c),base)])
