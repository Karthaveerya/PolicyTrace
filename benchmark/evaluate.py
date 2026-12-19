import argparse,json,hashlib,platform
from pathlib import Path
from collections import Counter
from pipeline import Search,MODES,generate

def score(case,out,committees):
    gold=set(case['gold'])
    seen={r['id'] for r in out['evidence']}
    expected={committees[x] for x in gold}
    actual={committees[x] for x in seen}
    flags={'exact':gold==seen,'cases':True}
    if gold:
        flags.update(answerable=True,all_at_5=gold<=set(out['retrieved']),missed=not seen)
        if len(gold)==1:
            flags.update(single=True,wrong_committee=bool(actual-expected),single_returned=bool(seen),
                         right_committee_only=actual==expected)
    else:
        flags.update(unanswerable=True,correct_abstention=not seen)
    if 'generation' in out:
        gen=out['generation']
        flags.update(generation_requested=gen['status']!='skipped',valid_quote=gen['status']=='cited',
                     cited_gold=gen.get('citation') in gold)
    return {k:int(v) for k,v in flags.items()}

def run(mode,cases,model):
    engine=Search(mode)
    committees={r['id']:r['committee'] for r in engine.rows}
    totals=Counter()
    groups={}
    rows=[]
    for c in cases:
        out=engine.ask(c['question'])
        if model:
            out['generation']=generate(c['question'],out,model)
        flags=score(c,out,committees)
        totals.update(flags)
        groups.setdefault(c['kind'],Counter()).update(flags)
        rows.append(dict(case=c,output=out,metrics=flags))
    return dict(mode=mode,model=model,totals=totals,groups=groups,rows=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--modes',nargs='+',choices=MODES,default=MODES[:4])
    p.add_argument('--ollama')
    p.add_argument('--output',default='results')
    a=p.parse_args()
    target=Path(a.output)
    target.mkdir(exist_ok=True)
    cases=json.loads(Path('cases.json').read_text())
    paths=[Path(s) for s in ['cases.json','sources.psv','pipeline.py','engine.py','evaluate.py']]+sorted(Path('reports').glob('*.md'))
    hashes={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in paths}
    for mode in a.modes:
        data=run(mode,cases,a.ollama)
        data.update(inputs=hashes,python=platform.python_version())
        print(mode,dict(data['totals']))
        (target/(mode+('-generated' if a.ollama else '')+'.json')).write_text(json.dumps(data,indent=2)+'\n')
