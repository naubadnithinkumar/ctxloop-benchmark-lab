import argparse,json,pathlib,statistics,math,html,webbrowser
ROOT=pathlib.Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--experiment');p.add_argument('--html',action='store_true');p.add_argument('--open',action='store_true');a=p.parse_args()
path=ROOT/'results/runs.jsonl'
if not path.exists():raise SystemExit('No measured runs yet.')
all_rows=[json.loads(x) for x in path.read_text().splitlines() if x.strip()]
if not all_rows:raise SystemExit('No measured runs yet.')
experiment=a.experiment or all_rows[-1].get('experiment','legacy')
rows=[x for x in all_rows if x.get('experiment','legacy')==experiment]
if not rows:raise SystemExit('Experiment not found')
modes={'native':'Native Codex','ctxloop':'Ctxloop','memory':'Memory Engine','combined':'Ctxloop + Memory Engine','agents-md':'AGENTS.md'}
def valid(r):return r.get('metrics_valid') and r.get('agent_exit')==0
def passed(r):return bool(r.get('public_pass') and r.get('hidden_pass'))
def number(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>=0
def mean(rs,key):
 vals=[r.get('metrics',{}).get(key) for r in rs]
 return statistics.mean(vals) if vals and all(number(x) for x in vals) else None
def cost(rs):
 keys=['cost_usd','setup_cost_usd','retrieval_cost_usd']
 return sum(mean(rs,k) for k in keys) if all(mean(rs,k) is not None for k in keys) else None
def fmt(x,d=0):return '—' if x is None else f'{x:,.{d}f}'
def savings(x,b):return 100*(1-x/b) if x is not None and b else None
def esc(x):return html.escape(str(x),quote=True)
def pct(x):return '—' if x is None else f'{x:+.1f}%'
groups={m:[r for r in rows if r.get('mode')==m] for m in modes}
good={m:[r for r in rs if valid(r)] for m,rs in groups.items()}
base=mean(good['native'],'input_tokens');basecost=cost(good['native'])
print('Experiment:',experiment)
for m,rs in groups.items():
 v=good[m]
 print(m,'quality passes',sum(passed(r) for r in v),'/',len(v),'valid usage',len(v),'infrastructure failures',len(rs)-len(v))
 if v:print(' mean input tokens:',fmt(mean(v,'input_tokens')),'mean total cost USD:',fmt(cost(v),6),'input savings:',pct(savings(mean(v,'input_tokens'),base)))
if not (a.html or a.open):raise SystemExit(0)
parts=[]
def add(s):parts.append(s)
add("""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ctxloop benchmark lab</title><style>
:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#101419;color:#e5e9ef;font:14px ui-monospace,SFMono-Regular,Consolas,monospace}main{max-width:1350px;margin:auto;padding:32px}h1{font-size:26px}h2{font-size:18px;margin-top:32px;color:#9ce7bd}p,small{color:#aab6c5;line-height:1.6}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}.card,details,.panel{background:#171e26;border:1px solid #34404d;border-radius:8px;padding:16px;margin:8px 0}.big{font-size:28px;color:#9ce7bd;margin-top:8px}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap}td,th{text-align:right;padding:12px;border-bottom:1px solid #34404d}td:first-child,th:first-child{text-align:left}th{color:#aab6c5}.track{height:12px;background:#28333e;border-radius:4px;margin:6px 0 18px}.bar{height:100%;background:#79c9a0;border-radius:4px}.bad{color:#ffad9f}.ok{color:#9ce7bd}pre{white-space:pre-wrap;overflow-wrap:anywhere}summary{cursor:pointer}select{padding:8px;background:#171e26;color:#e5e9ef;border:1px solid #34404d}a{color:#9ce7bd}@media(max-width:600px){main{padding:16px}}
</style><main><small>CTXLOOP / BENCHMARK LAB</small><h1>Agent efficiency report</h1>""")
add(f'<p>Experiment {esc(experiment)} · measured records only · cost estimates depend on supplied rates.</p>')
v=[r for r in rows if valid(r)];q=sum(passed(r) for r in v)
add('<div class="cards">')
for label,value in [('Recorded trials',len(rows)),('Valid usage',len(v)),('Quality passes',f'{q}/{len(v)}'),('Infrastructure failures',len(rows)-len(v)),('Combined input savings',pct(savings(mean(good['combined'],'input_tokens'),base)))]:add(f'<div class="card">{esc(label)}<div class="big">{esc(value)}</div></div>')
add('</div><h2>Average input tokens</h2><div class="panel">')
maxval=max([mean(rs,'input_tokens') or 0 for rs in good.values()]+[1])
for m,label in modes.items():
 x=mean(good[m],'input_tokens')
 add(f'<div>{esc(label)} · {fmt(x)}</div><div class="track"><div class="bar" style="width:{100*(x or 0)/maxval:.2f}%"></div></div>')
add('</div><h2>Configuration comparison</h2><div class="scroll"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in ['Configuration','Recorded','Valid','Quality','Infra failures','Input','Cached input','Output','Input savings','Cost USD','Cost savings','Elapsed s','Setup s'])+'</tr></thead><tbody>')
for m,label in modes.items():
 rs=groups[m];vs=good[m];i=mean(vs,'input_tokens');c=cost(vs);times=[r.get('elapsed_seconds') for r in vs];elapsed=statistics.mean(times) if times and all(number(x) for x in times) else None
 cells=[label,len(rs),len(vs),f'{sum(passed(r) for r in vs)}/{len(vs)}' if vs else '—',len(rs)-len(vs),fmt(i),fmt(mean(vs,'cached_input_tokens')),fmt(mean(vs,'output_tokens')),pct(savings(i,base)),fmt(c,6),pct(savings(c,basecost)),fmt(elapsed,2),fmt(mean(vs,'setup_seconds'),2)]
 add('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in cells)+'</tr>')
add('</tbody></table></div><p>Means include all valid agent runs, including quality failures. Compare quality alongside savings. Missing measurements are not zero. Recorded counts are not planned counts.</p><h2>Trial inspector</h2><label>Configuration <select id="filter"><option value="all">All</option>')
for m,label in modes.items():add(f'<option value="{esc(m)}">{esc(label)}</option>')
add('</select></label>')
for r in rows:
 m=r.get('mode','unknown');status='Passed' if valid(r) and passed(r) else 'Quality failed' if valid(r) else 'Infrastructure failure'
 add(f'<details data-mode="{esc(m)}"><summary>{esc(modes.get(m,m))} · Trial {esc(r.get("run"))} · <span class="{"ok" if status=="Passed" else "bad"}">{status}</span></summary><pre>{esc(json.dumps(r,indent=2,ensure_ascii=False))}</pre></details>')
add('<h2>Library E2E results</h2><p>Latest local suite files; not necessarily from this live experiment.</p>')
for name in ['e2e.json','e2e-memory.json','e2e-ctxloop.json']:
 file=ROOT/'results'/name
 if not file.exists():continue
 try: tests=json.loads(file.read_text())
 except (ValueError,OSError):add(f'<p>{esc(name)} could not be read.</p>');continue
 add(f'<h3>{esc(name)}</h3>')
 for t in tests:add(f'<details><summary>{esc(t.get("test"))} · {esc(t.get("status"))}</summary><pre>{esc(json.dumps(t,indent=2,ensure_ascii=False))}</pre></details>')
add('<h2>Experiment history</h2><p>Regenerate with <code>python3 report.py --experiment ID --html --open</code>.</p>')
for eid in dict.fromkeys(r.get('experiment','legacy') for r in all_rows):
 add(f'<p>{esc(eid)} · {sum(r.get("experiment","legacy")==eid for r in all_rows)} records</p>')
add("""<p>Report includes local execution logs. Review for sensitive information before sharing.</p></main><script>document.getElementById('filter').addEventListener('change',e=>{document.querySelectorAll('[data-mode]').forEach(d=>d.hidden=e.target.value!=='all'&&d.dataset.mode!==e.target.value)})</script></html>""")
out=ROOT/'results/benchmark-report.html';out.write_text(''.join(parts),encoding='utf-8');print('HTML report:',out)
if a.open:webbrowser.open(out.as_uri())
