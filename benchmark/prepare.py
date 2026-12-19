"""Create an explicit, templated diagnostic set before running retrieval."""
from pathlib import Path
import json

def rows(path):
    return [line.split('|') for line in Path(path).read_text().splitlines()]

sources = {key:(name,url) for key,name,_,url in rows('sources.psv')}
notes = rows('notes.psv')
assert len(notes)==20
Path('reports').mkdir(exist_ok=True)
ids, cases = [], []
for key,(name,url) in sources.items():
    lines = ['# '+name]
    for author,section,body,_ in notes:
        if author!=key:
            continue
        lines.extend(['## '+section,body,''])
        ids.append(f'{key}.md:L{len(lines)-1}-L{len(lines)-1}')
    Path('reports',key+'.md').write_text('\n'.join(lines))
assert [n[0] for n in notes]==[s for s in sources for i in range(4)]
def add(kind,q,*targets):
    cases.append(dict(id=len(cases)+1,kind=kind,question=q,gold=[ids[i] for i in targets]))
for i,(key,topic,body,phrase) in enumerate(notes):
    add('topic',f'Which committee discussed {topic.lower()}?',i)
    add('named',f'What did {key} say about {topic.lower()}?',i)
    add('paraphrase',f'Who discussed {phrase}?',i)
    wrong=notes[(i+8)%20][0]
    add('wrong premise',f'What did {wrong} recommend about {phrase}?')
for i in range(10):
    j=i+10
    add('two topics',f'Which committees discussed {notes[i][1].lower()} and {notes[j][1].lower()}?',i,j)
for subject in ['lunar exploration','airport taxes','electric scooters','vaccine imports','solar panel tariffs','marine conservation','school meals','university scholarships','library grants','industrial robotics']:
    add('absent',f'Who proposed changes to {subject}?')
assert len(set(c['question'] for c in cases))==100
Path('cases.json').write_text(json.dumps(cases,indent=2)+'\n')
