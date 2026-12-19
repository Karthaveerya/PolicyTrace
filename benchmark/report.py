import json,html
from pathlib import Path
from html import escape as esc
modes=['body','headings','dense','fusion']
data={m:json.loads(Path('results',m+'.json').read_text()) for m in modes}
page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>PolicyTrace v2 • Evidence audit</title>
<style>body{max-width:960px;margin:auto;padding:4%;font:16px/1.5 system-ui;color:#162937;background:#f8faf9}h1{font-size:2.2em;line-height:1.1}b,h2{color:#00695d}details,table{background:white;padding:12px;margin:8px 0;border:1px solid #d8e6e0;border-radius:8px}summary{cursor:pointer}td,th{text-align:left;padding:6px}table{width:100%;font-size:90%}a{color:#00695d}select,input{font:inherit;padding:7px;max-width:95%}small{color:#586472}p{max-width:75ch}div{overflow:auto}</style>
<small>POLICYTRACE V2 &nbsp; / &nbsp; 19 DECEMBER 2026</small><h1>Where did the evidence go?</h1>
<p>This follow-up compares 100 templated development questions over 20 paraphrased notes. It measures retrieval and citation selection. No language model generated these results.</p>
<div><table><tr><th>Mode</th><th>All gold in top 5</th><th>Exact citations</th><th>Answerable but skipped</th></tr>"""
for m,d in data.items():
 t=d['totals']
 page+=f"<tr><td>{m}</td><td>{t['all_at_5']}/70</td><td>{t['exact']}/100</td><td>{t['missed']}/70</td></tr>"
page+='''</table></div><p>All four methods correctly abstained on 30 unsupported prompts. Those count toward exact citations. Fusion found evidence for 16 of 20 paraphrases, but the lexical filter rejected all 20.</p>
<h2>Inspect each decision</h2><input id="search" aria-label="Search questions" placeholder="Search questions"> <select id="filter" aria-label="Filter"><option value="">All cases</option><option value="miss">Fusion citation mismatches</option><option value="gate">Fusion retrieved all but abstained</option></select><p id="count"></p>'''
for rows in zip(*(d['rows'] for d in data.values())):
 c=rows[0]['case']
 last=rows[-1]['metrics']
 tags=('miss ' if not last['exact'] else '')+('gate' if last.get('all_at_5') and last.get('missed') else '')
 page+=f"""<details data-tag="{tags}"><summary>{c['id']}. {esc(c['question'])} <small>{c['kind']}</small></summary><p>Expected: {esc(', '.join(c['gold']) or 'No supporting note')}</p>"""
 for m,r in zip(modes,rows):
  out=r['output']
  page+=f"<p><b>{m} · {out['status']}</b><br><small>Retrieved: {esc(', '.join(out['retrieved']) or 'none')}</small></p>"
  for e in out['evidence']:
   page+=f"""<p>{esc(e['quote'])} <a href="{esc(e['source'])}">{esc(e['id'])} · PIB source</a></p>"""
 page+='</details>'
page+='''<script>const q=document.querySelector('#search'),f=document.querySelector('#filter');function refresh(){let n=0;document.querySelectorAll('details').forEach(d=>{d.hidden=!(d.dataset.tag.includes(f.value)&&d.querySelector('summary').textContent.toLowerCase().includes(q.value.toLowerCase()));if(!d.hidden)n++});document.querySelector('#count').textContent=n+' cases'}q.oninput=f.onchange=refresh;refresh()</script></html>'''
Path('report.html').write_text(page)
