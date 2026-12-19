"""Run a frozen question set and retain the evidence for every decision."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from evaluate import score
from pipeline import MODES, Search, generate


def render(result):
    evidence = result['evidence']
    if not evidence:
        return 'Insufficient evidence.'
    lines = []
    if result['status'] == 'partial':
        lines.append('Insufficient evidence for part of the question.')
    if len(evidence) > 1:
        lines.append('Compare these sources. No priority is inferred.')
    for row in evidence:
        lines.append(f"{row['committee']} [{row['id']}] “{row['quote']}”")
    return '\n'.join(lines)


def validate(cases, rows):
    known = {row['id'] for row in rows}
    dev = json.loads(Path('cases.json').read_text())
    seen = {case['question'].strip().casefold() for case in dev}
    for case in cases:
        key = case['question'].strip().casefold()
        if not key or key in seen or not set(case['gold']) <= known:
            raise ValueError(f"Invalid, repeated or development case: {case}")
        seen.add(key)


def audit(mode, cases, model=None):
    search = Search(mode)
    validate(cases, search.rows)
    committees = {row['id']: row['committee'] for row in search.rows}
    totals = Counter()
    decisions = []
    for case in cases:
        output = search.ask(case['question'])
        output['answer'] = render(output)
        if model:
            output['generation'] = generate(case['question'], output, model)
        metrics = score(case, output, committees)
        if case['gold']:
            metrics['top1_hit'] = int(bool(set(output['retrieved'][:1]) & set(case['gold'])))
        if len(case['gold']) == 1:
            metrics['wrong_top1_committee'] = int(bool(output['retrieved']) and
                committees[output['retrieved'][0]] != committees[case['gold'][0]])
        totals.update(metrics)
        decisions.append(dict(case=case, output=output, metrics=metrics))
    return dict(mode=mode, model=model, totals=totals, rows=decisions)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--modes', nargs='+', choices=MODES, default=MODES[:4])
    parser.add_argument('--questions', type=Path, default=Path('challenge.json'))
    parser.add_argument('--output', type=Path, default=Path('runs'))
    parser.add_argument('--ollama')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    cases = json.loads(args.questions.read_text())
    inputs = [args.questions, *sorted(Path('reports').glob('*.md')),
              *map(Path, ['sources.psv', 'engine.py', 'pipeline.py', 'evaluate.py', 'challenge.py'])]
    hashes = {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs}
    for mode in args.modes:
        result = audit(mode, cases, args.ollama)
        result['inputs'] = hashes
        print(mode, dict(result['totals']))
        name = mode + ('-generated' if args.ollama else '') + '.json'
        (args.output / name).write_text(json.dumps(result, indent=2) + '\n')
