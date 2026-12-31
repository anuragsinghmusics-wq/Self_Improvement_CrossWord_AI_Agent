"""Run five autonomous rounds, then optionally a frozen three-day evaluation."""
import argparse
import os
import hashlib
import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from experiment import distance, evaluate, scores, update
from grid import layouts
from news import IST, prepare, save


def split(submit):
    dates = [(submit-timedelta(days=i)).isoformat() for i in range(8, 0, -1)]
    return dates[:5], dates[5:]


def metrics(rows, key):
    values = [n for row in rows for n in row[key].values()]
    return dict(in_band=sum(5 <= n <= 6 for n in values), total=len(values),
                mean_distance=round(sum(map(distance, values))/len(values), 3))


def run(submit, final, out, provider):
    train, test = split(submit)
    state, log, held, files = {}, [], [], []
    for phase, days in [('train', train), ('final', test if final else [])]:
        for i, day in enumerate(days, 1):
            articles, pool = provider(day)
            options = list(layouts(pool, day))
            if not options:
                raise RuntimeError(f'{day}: no legal layouts from {len(pool)} candidates')
            name = f'{phase}-{i}'
            puzzle = evaluate(day, name, articles, pool, options, state)
            base = evaluate(day, 'baseline-'+day, articles, pool, options, {})
            fingerprint = hashlib.sha256(json.dumps([articles, pool], sort_keys=True).encode()).hexdigest()
            row = dict(day=day, scores=scores(puzzle), baseline=scores(base),
                       gave_up=[x['persona'] for x in puzzle['plays'] if x['gave_up']],
                       candidates=len(pool), layouts=len(options), input_sha256=fingerprint)
            path = out/phase/(name+'.json')
            save(path, puzzle)
            files.append(str(path))
            save(out/'baseline'/(day+'.json'), base)
            if phase == 'train':
                row['round'] = i
                row['changes'] = update(state, puzzle)
                log.append(row)
                save(out/'improvement_log.json', log)
                save(out/'frozen_policy.json', state)
            else:
                held.append(row)
            print(name, day, row['scores'], 'baseline', row['baseline'], flush=True)
    subprocess.run([sys.executable, str(Path(__file__).with_name('check_puzzle.py')), *files], check=True)
    summary = {phase: {key:metrics(rows, key) for key in ('scores','baseline')}
               for phase, rows in [('train',log), ('held_out',held)] if rows}
    save(out/'evaluation.json', dict(summary=summary, held_out=held))
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['train','final','demo'])
    parser.add_argument('--submit', type=date.fromisoformat, default=datetime.now(IST).date())
    args = parser.parse_args()
    if args.mode == 'demo':
        from fixtures import synthetic
        run(date(2025, 1, 9), True, Path('runs/demo'), synthetic)
    else:
        env = Path(".env")
        if env.exists():
            for line in env.read_text(encoding="utf-8-sig").splitlines():
                name, _, value = line.partition("=")
                if name.strip() == "GEMINI_API_KEY" and value.strip():
                    os.environ.setdefault("GEMINI_API_KEY", value.strip().strip(chr(34)))
        days = split(args.submit)[int(args.mode == 'final')]
        if date.fromisoformat(days[-1]) > datetime.now(IST).date():
            parser.error('Required news date is still in the future.')
        run(args.submit, args.mode == 'final', Path('runs')/str(args.submit)/args.mode,
            lambda day: prepare(day, 'cache'))
