"""PolicyTrace v2. Run from the repository root."""
import argparse
import json
import re
import urllib.request
from pathlib import Path
from collections import Counter
from engine import Index, tokens

MODES = ['body','headings','dense','fusion','neural','rerank']

def terms(s):
    return set(tokens(s))-set('discuss discussed about say committees changes'.split())

class Search:
    def __init__(self,mode):
        self.mode=mode
        self.urls={k:url for k,_,_,url in (s.split('|') for s in Path('sources.psv').read_text().splitlines())}
        self.base=Index('reports', 'baseline' if mode=='body' else 'hybrid' if mode=='rerank' else 'bm25')
        self.rows=self.base.rows
        if mode in ('dense','fusion'):
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.decomposition import TruncatedSVD
            from sklearn.pipeline import make_pipeline
            from sklearn.preprocessing import Normalizer
            self.pipe=make_pipeline(TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5)),
                                    TruncatedSVD(n_components=12,random_state=42),Normalizer())
            self.mat=self.pipe.fit_transform(self.base.docs)
        if mode=='neural':
            from sentence_transformers import SentenceTransformer
            self.model=SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
            self.mat=self.model.encode(self.base.docs,normalize_embeddings=True)

    def rank(self,q):
        lexical=self.base.rank(q)
        if self.mode not in ('dense','fusion','neural'):
            return lexical
        vec=self.model.encode(q,normalize_embeddings=True) if self.mode=='neural' else self.pipe.transform([q])[0]
        scores=self.mat @ vec
        dense=[int(i) for i in (-scores).argsort() if scores[i]>0]
        if self.mode!='fusion':
            return dense
        weights=Counter()
        for ranking in [lexical,dense]:
            for pos,i in enumerate(ranking):
                weights[i]+=1/(61+pos)
        return sorted(weights,key=weights.get,reverse=True)

    def ask(self,q):
        # Split explicit multi-topic questions only. Preserve other conjunctions.
        parts=re.split(r'\s+and\s+',q,flags=re.I) if q.lower().startswith('which committees discussed ') else [q]
        rankings=[self.rank(p)[:5] for p in parts]
        pool=list(dict.fromkeys(i for pair in zip_longest(*rankings) for i in pair if i is not None))[:5]
        selected=[]
        missing=False
        for part,ranking in zip(parts,rankings):
            wanted=terms(part)
            matches=[]
            for i in ranking:
                if i not in pool or not wanted:
                    continue
                coverage=len(wanted.intersection(self.base.freq[i]))/len(wanted)
                if coverage>=0.75:
                    matches.append((coverage,i))
            if not matches:
                missing=True
            else:
                best=max(v for v,_ in matches)
                selected.extend(i for v,i in matches if v==best)
        evidence=[]
        for i in dict.fromkeys(selected):
            row=self.rows[i]
            evidence.append(dict(row,source=self.urls[row['id'].split('.')[0]]))
        status='abstain' if not evidence else 'partial' if missing else 'review' if len(evidence)>1 else 'answer'
        return dict(status=status,retrieved=[self.rows[i]['id'] for i in pool],evidence=evidence)

from itertools import zip_longest

def generate(q,result,model):
    """Optional local generation. A valid ID does not guarantee entailment."""
    if result['status']!='answer':
        return dict(status='skipped')
    e=result['evidence'][0]
    prompt=('Use only this policy note. Answer briefly or abstain. Return JSON with answer, citation '
            'and an exact supporting excerpt in quote. Use an empty answer if unsupported. '
            +json.dumps(dict(question=q,note=e['quote'],committee=e['committee'],citation=e['id'])))
    body=dict(model=model,prompt=prompt,stream=False,format='json',options={'temperature':0})
    req=urllib.request.Request('http://127.0.0.1:11434/api/generate',data=json.dumps(body).encode(),
                               headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=180) as response:
        raw=json.load(response)['response']
    try:
        obj=json.loads(raw)
        if not isinstance(obj,dict) or not isinstance(obj.get('answer'),str):
            return dict(status='invalid')
        if not obj['answer'].strip():
            return dict(status='abstain')
        quote=obj.get('quote')
        if obj.get('citation')==e['id'] and isinstance(quote,str) and quote.strip() and quote in e['quote']:
            return dict(status='cited',answer=obj['answer'],citation=e['id'],quote=quote)
    except ValueError:
        pass
    return dict(status='invalid')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('question')
    p.add_argument('--mode',choices=MODES,default='headings')
    p.add_argument('--ollama')
    a=p.parse_args()
    result=Search(a.mode).ask(a.question)
    if a.ollama:
        result['generation']=generate(a.question,result,a.ollama)
    print(json.dumps(result,indent=2))
