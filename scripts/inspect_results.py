"""Inspect the published experiment artifacts using only the Python standard library."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', type=Path, default=ROOT / 'starter/artifacts')
    parser.add_argument('--job', help='Show outcome and recording structure for one job ID')
    args = parser.parse_args()
    rows = [json.loads(s) for s in (args.artifacts / 'results.jsonl').read_text().splitlines() if s.strip()]
    if args.job:
        row = next((r for r in rows if r['job_id'] == args.job), None)
        if row is None:
            parser.error('Unknown job ID; try team/resolver/r0')
        payload = json.loads((args.artifacts / 'transcripts' / (args.job.replace('/', '__') + '.json')).read_text())
        print(json.dumps(row, indent=2))
        print('Transcript:', 'keys=' + ', '.join(payload) if isinstance(payload, dict) else f'{len(payload)} records')
        return
    configs = sorted({r['config'] for r in rows})
    print(f'{len(rows)} attempts across {len(configs)} configurations; recorded outcomes, no new model calls.\n')
    print(f'{"Configuration":25} {"Solved":>8} {"Rate":>8} {"Tokens/attempt":>15}')
    for config in configs:
        mine = [r for r in rows if r['config'] == config]
        solved = sum(r['solved'] for r in mine)
        tokens = sum(r.get('prompt_tokens', 0) + r.get('completion_tokens', 0) for r in mine)
        print(f'{config:25} {str(solved)+"/"+str(len(mine)):>8} {solved/len(mine):>7.1%} {tokens/len(mine):>15,.0f}')
    audit = list(csv.DictReader((args.artifacts / 'mast_audit.csv').open()))
    counts = Counter()
    for row in audit:
        counts.update({mode.strip().split('.')[0] for mode in row['mast_failure_modes'].split(';') if mode.strip() != 'none'})
    print('\nAudit group counts (selected 20 transcripts; groups overlap):', dict(sorted(counts.items())))


if __name__ == '__main__':
    main()
