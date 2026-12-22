#!/usr/bin/env python3
"""Writes benchmark/results.tsv: for each run (suite, target, server, OPcache), the round with the
median journeys/s, whole, plus the spread of journeys/s between the rounds. Stops if the rounds are
not complete: a run with an error, rounds that differ, or a round without every run of its plan.
    python3 benchmark/median.py              from the repository's root, after rounds.sh
    python3 benchmark/median.py --legacy     rounds from before the plans: a weaker check, said so"""
import csv, glob, os, statistics, sys

files = sorted(glob.glob('benchmark/results-round*.tsv'))
readers = [csv.DictReader(open(f), delimiter='\t') for f in files]
rounds = [list(r) for r in readers]
if not rounds:
    sys.exit('no rounds in benchmark/')
fields = readers[0].fieldnames + ['spread']
key = lambda r: (r['suite'], r['target'], r['server'], r['opcache'])
runs = sorted(key(r) for r in rounds[0])
servers = ['fpm', 'frankenphp-classic', 'worker', 'prefork', 'frankenphp']
for n, rows in enumerate(rounds, 1):
    if sorted(key(r) for r in rows) != runs or len(set(runs)) != len(runs):
        sys.exit(f'round {n} does not have the same runs as round 1')
    for r in rows:
        if r['errors'] != '0' or r['first error']:
            sys.exit(f'round {n}, {key(r)}: {r["errors"]} errors, {r["first error"]}')
# The rounds can agree and still all miss the same run. The benchmark writes the runs it means to
# make, before it makes them, in plan-round<n>.tsv: each round must have exactly those. Only what
# BENCH_ONLY, BENCH_SUITE and BENCH_SERVERS left out of the plan may be absent
plans = [f.replace('results-round', 'plan-round') for f in files]
if all(os.path.exists(p) for p in plans):
    for n, (p, rows) in enumerate(zip(plans, rounds), 1):
        plan = sorted(key(r) for r in csv.DictReader(open(p), delimiter='\t'))
        if plan != sorted(key(r) for r in rows):
            missing = sorted(set(plan) - {key(r) for r in rows})
            extra = sorted({key(r) for r in rows} - set(plan))
            sys.exit(f'round {n} is not its plan: missing {missing[:5]}, not planned {extra[:5]}')
elif any(os.path.exists(p) for p in plans):
    sys.exit('some rounds have a plan-round<n>.tsv and others not')
elif sys.argv[1:] != ['--legacy']:
    sys.exit('no plan-round<n>.tsv: these rounds cannot be checked to be complete (--legacy, for rounds from before the plans)')
else:
    # Rounds from before the benchmark wrote its plan: only each build can be checked, to have every
    # server it runs on with OPcache on and off. A build or a server missing from every round passes
    print('--legacy: a build or a server missing from every round is not detected', file=sys.stderr)
    boot = {'fpm', 'frankenphp-classic'}
    seen = {r['server'] for r in rounds[0]}
    for target in sorted({(r['suite'], r['target']) for r in rounds[0]}):
        has = {(r['server'], r['opcache']) for r in rounds[0] if (r['suite'], r['target']) == target}
        for group in (seen & boot, seen - boot):
            if has & {(s, o) for s in group for o in ('on', 'off')}:
                missing = sorted({(s, o) for s in group for o in ('on', 'off')} - has)
                if missing:
                    sys.exit(f'{target}: no run for {missing} in any round')
with open('benchmark/results.tsv', 'w', newline='') as out:
    writer = csv.DictWriter(out, fields, delimiter='\t', lineterminator='\n')
    writer.writeheader()
    # The rounds run in a random order: the results do not
    for first in sorted(rounds[0], key=lambda r: (r['suite'], r['target'], r['opcache'] != 'on', servers.index(r['server']))):
        same = sorted((r for rows in rounds for r in rows if key(r) == key(first)), key=lambda r: float(r['journeys/s']))
        median = same[(len(same) - 1) // 2]
        values = [float(r['journeys/s']) for r in same]
        spread = (max(values) - min(values)) / statistics.median(values) if statistics.median(values) else 0
        writer.writerow({**median, 'spread': f'{100 * spread:.0f}%'})
