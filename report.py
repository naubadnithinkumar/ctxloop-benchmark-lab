import argparse,json,pathlib,statistics,math
p=argparse.ArgumentParser();p.add_argument('--experiment');a=p.parse_args()
path=pathlib.Path(__file__).parent/'results/runs.jsonl'
if not path.exists():raise SystemExit('No measured runs yet.')
rows=[json.loads(x) for x in path.read_text().splitlines() if x.strip()]
if not rows:raise SystemExit('No measured runs yet.')
experiment=a.experiment or rows[-1].get('experiment','legacy')
rows=[x for x in rows if x.get('experiment','legacy')==experiment]
if not rows:raise SystemExit('Experiment not found')
print('Experiment:',experiment)
base=None
for mode in ['native','ctxloop','memory','combined','agents-md']:
 r=[x for x in rows if x['mode']==mode]
 if not r:continue
 v=[x for x in r if x['metrics_valid'] and x['agent_exit']==0]
 q=sum(bool(x['public_pass'] and x['hidden_pass']) for x in v)
 print(mode,'quality passes',q,'/',len(v),'valid usage',len(v),'infrastructure failures',len(r)-len(v))
 if not v:continue
 m=statistics.mean(x['metrics']['input_tokens'] for x in v)
 keys=['cost_usd','setup_cost_usd','retrieval_cost_usd']
 costs=[sum(x['metrics'][k] for k in keys) for x in v if all(isinstance(x['metrics'].get(k),(int,float)) and math.isfinite(x['metrics'][k]) for k in keys)]
 c=statistics.mean(costs) if len(costs)==len(v) else None
 print(' mean input tokens:',m,'mean total cost USD:',c if c is not None else 'unavailable')
 if mode=='native':base=(m,c)
 if base:print(' savings vs native:',*[round(100*(1-y/b),2) if b and y is not None else None for y,b in zip((m,c),base)])
