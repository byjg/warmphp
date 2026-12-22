#!/usr/bin/env python3
"""Writes the numeric tables of docs/benchmark.md and docs/analysis.md from the results, so that no
number in them is copied by hand. From the repository's root, after median.py:
    python3 benchmark/gen.py              writes the tables
    python3 benchmark/gen.py --facts      prints the derived figures the prose quotes
    python3 benchmark/gen.py --check      fails on a number in the prose that is in none of them
A table is found by its header row, and the run stops if a header is not there as many times as it
should be: the prose and the hand-written tables around them are left as they are."""
import csv, glob, io, re, statistics as st, sys
from contextlib import redirect_stdout

# nginx with the benchmark's configuration and nothing behind it, measured apart on the machine of
# the results (docs/benchmark.md): worker_processes auto (12 processes there), and 4
NGINX_AUTO, NGINX_4 = 11.2, 4.6

rows = list(csv.DictReader(open('benchmark/results.tsv'), delimiter='\t'))
rounds = [list(csv.DictReader(open(f), delimiter='\t')) for f in sorted(glob.glob('benchmark/results-round*.tsv'))]
S = ['fpm', 'frankenphp-classic', 'worker', 'prefork', 'frankenphp']
NAME = {'fpm': 'FPM', 'frankenphp-classic': 'FrankenPHP classic', 'worker': 'the plain worker',
        'prefork': 'prefork', 'frankenphp': 'FrankenPHP'}
STEPS = ['list1', 'list2', 'get', 'edit', 'add', 'relist1', 'relist2']
NEAR = 0.04  # journeys/s closer than this are a near-tie: the largest spread between rounds is about 4 %


def ms(v):
    if v.endswith('ms'): return float(v[:-2])
    if v.endswith('µs'): return float(v[:-2]) / 1000
    return float(v[:-1]) * 1000


def mib(v): return float(v[:-3]) * (1024 if v.endswith('GiB') else 1)


idx = {(r['target'], r['server'], r['opcache']): r for r in rows}
B = {  # build: (target of FPM and FrankenPHP classic, which boot per request; target of the workers)
    'Gluo': ('gluo', 'gluo'),
    'Symfony API': ('api-symfony', 'api-symfony'),
    'CakePHP API': ('api-cakephp', 'api-cakephp'),
    'CodeIgniter API': ('api-codeigniter', 'api-codeigniter'),
    'Laravel API, new app': ('api-laravel', 'api-laravel-fresh'),
    'Laravel API, shared': ('api-laravel', 'api-laravel-shared'),
    'Symfony full-stack': ('symfony', 'symfony'),
    'CakePHP full-stack': ('cakephp', 'cakephp'),
    'CodeIgniter full-stack': ('codeigniter', 'codeigniter'),
    'Laravel full-stack, new app': ('laravel', 'laravel-fresh'),
    'Laravel full-stack, shared': ('laravel', 'laravel-shared'),
}
APIS = list(B)[:6]
FULL = list(B)[6:]
SHARED = [b for b in B if 'new app' not in b]


def get(b, s, op='on'): return idx[(B[b][0] if s in ('fpm', 'frankenphp-classic') else B[b][1], s, op)]
def jps(b, s, op='on'): return float(get(b, s, op)['journeys/s'])
def post(b, s, op='on'): return sum(ms(get(b, s, op)[k]) for k in STEPS)
def step(b, s, *keys): return sum(ms(get(b, s)[k]) for k in keys)
def mem(b, s, op='on'): return mib(get(b, s, op)['memory'])
def f0(v): return f'{v:.0f}'
def f1(v): return f'{v:.1f}'
def pct(x): return f'{100 * x:+.0f} %'.replace('-', '−')
def near(a, b): return ' (a near-tie)' if abs(a - b) / max(a, b) < NEAR else ''


# --- docs/benchmark.md ---------------------------------------------------------------------------
HEAD = '| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |\n|---|---:|---:|---:|---:|---:|'


def grid(builds, f, fmt, label=lambda b: b):
    return HEAD + '\n' + '\n'.join(f'| {label(b)} | ' + ' | '.join(fmt(f(b, s)) for s in S) + ' |' for b in builds)


# The journeys/s tables name the builds by framework, within their suite
API = ['Gluo', 'Symfony', 'CakePHP', 'CodeIgniter', 'Laravel, new app', 'Laravel, shared app']
FS = ['Symfony', 'CakePHP', 'CodeIgniter', 'Laravel, new app', 'Laravel, shared app']
api = lambda n: 'Gluo' if n == 'Gluo' else n.replace(' shared app', ' shared').replace(',', ' API,') if ',' in n else n + ' API'
fs = lambda n: n.replace(' shared app', ' shared').replace(',', ' full-stack,') if ',' in n else n + ' full-stack'

grids = [grid(API, lambda n, s, op=op: jps(api(n), s, op), f1) for op in ('on', 'off')]
grids += [grid(FS, lambda n, s, op=op: jps(fs(n), s, op), f1) for op in ('on', 'off')]
grids += [grid(list(B), lambda b, s, op=op: post(b, s, op), f0) for op in ('on', 'off')]
grids += [grid(list(B), lambda b, s, op=op: mem(b, s, op), f0) for op in ('on', 'off')]

STEP_HEAD = '| Build                      | Server     | page (ms ↓) | login (ms ↓) | list1 (ms ↓) | list2 (ms ↓) | get (ms ↓) | edit (ms ↓) | add (ms ↓) | Post-login total (ms ↓) |'
steps = [STEP_HEAD, '|----------------------------|------------|-----:|-------:|------:|------:|----:|-----:|-----:|--------:|']
for b in SHARED:
    for i, (s, name) in enumerate([('prefork', 'WarmPHP prefork + nginx'), ('frankenphp', 'FrankenPHP worker')]):
        r = get(b, s)
        page = '—' if ms(r['page']) == 0 else f1(ms(r['page']))
        steps.append(f'| {b if i == 0 else "":<26} | {name} | {page:>4} | {ms(r["login"]):6.0f} | ' +
                     ' | '.join(f'{f1(ms(r[k])):>{w}}' for k, w in (('list1', 5), ('list2', 5), ('get', 3), ('edit', 4), ('add', 4)))
                     + f' | {post(b, s):7.0f} |')
steps = '\n'.join(steps)

# --- docs/analysis.md ----------------------------------------------------------------------------
def summ(vals): return f'×{st.median(vals):.2f} ({min(vals):.2f}–{max(vals):.2f})'


failed = {s: sum(int(r['errors']) for rs in rounds for r in rs if r['server'] == s) for s in S}
ratio_rows = [
    '| Throughput ratio: server / FPM (↑) | 1.00× | ' + ' | '.join(summ([jps(b, s) / jps(b, 'fpm') for b in B]) for s in S[1:]) + ' |',
    '| Post-login speedup: FPM time / server time (↑) | 1.00× | ' + ' | '.join(summ([post(b, 'fpm') / post(b, s) for b in B]) for s in S[1:]) + ' |',
    '| Container memory ratio: server / FPM (↓) | 1.00× | ' + ' | '.join(summ([mem(b, s) / mem(b, 'fpm') for b in B]) for s in S[1:]) + ' |',
    '| Journeys that failed checks (count; lower is better) | ' + ' | '.join(f'{failed[s]:6d}' for s in S) + ' |',
]


# Why a build is where it is, when the table names it: not measured, so not generated
WHY = {'Laravel full-stack': ': it has no paging, so each list sends the whole table through Inertia'}


def ranked(builds, f, s, low=False): return sorted(builds, key=lambda b: f(b, s), reverse=not low)


def best_observed():
    allbs = [(b, s) for b in B for s in S]
    top_b, top_s = max(allbs, key=lambda x: jps(*x))
    r1 = ranked(B, jps, top_s)
    rp = ranked(B, jps, 'prefork')
    rf = ranked(B, jps, 'fpm')
    full = max(FULL, key=lambda b: jps(b, 'frankenphp'))
    low_b, low_s = min(allbs, key=lambda x: post(*x))
    lp = ranked(APIS, post, 'frankenphp', low=True)
    lf = ranked(B, post, 'fpm', low=True)

    def api_step(keys, n):
        """APIs on prefork and FrankenPHP: the best build, with the range of each across the two servers"""
        val = {b: [step(b, s, *keys) / n for s in ('prefork', 'frankenphp')] for b in SHARED if b in APIS}
        order = sorted(val, key=lambda b: min(val[b]))
        rng = lambda b: f'{min(val[b]):.1f}–{max(val[b]):.1f}' if f'{min(val[b]):.1f}' != f'{max(val[b]):.1f}' else f'{min(val[b]):.1f}'
        return order[0], f'{rng(order[0])} ms; ' + ', '.join(f'{b} {rng(b)}' for b in order[1:3])

    lists, lists_m = api_step(('list1', 'list2'), 2)
    reads, reads_m = api_step(('get',), 1)
    writes = {b: min(step(b, s, 'edit', 'add') for s in ('prefork', 'frankenphp')) for b in SHARED if b in APIS}
    wo = sorted(writes, key=writes.get)
    mem_b, mem_s = min(allbs, key=lambda x: mem(*x))
    off = [(b, s) for b in APIS for s in ('fpm', 'frankenphp-classic')]
    off_b, off_s = max(off, key=lambda x: jps(*x, 'off'))
    others = [b for b in APIS if b != off_b and 'new app' not in b]
    gain = {b: post(b, 'fpm') / min(post(b, 'prefork'), post(b, 'frankenphp')) for b in SHARED}
    go = sorted(gain, key=gain.get, reverse=True)

    def booted(b): return f'{f0(post(b, "fpm"))} → {f0(post(b, "prefork"))} ms on prefork, {f0(post(b, "frankenphp"))} on FrankenPHP (×{gain[b]:.1f})'

    slow = min(FULL, key=lambda b: max(jps(b, s) for s in S))
    rows_ = [
        ('Most journeys/s', f'**{top_b} on {NAME[top_s]}**',
         f'{f1(jps(top_b, top_s))}; {r1[1]} {f1(jps(r1[1], top_s))}{near(jps(top_b, top_s), jps(r1[1], top_s))}; '
         f'on prefork {rp[0]} {f1(jps(rp[0], "prefork"))}, {rp[1]} {f1(jps(rp[1], "prefork"))}'),
        ('Most journeys/s, FPM', f'**{rf[0]}**',
         f'{f1(jps(rf[0], "fpm"))}; {rf[1]} {f1(jps(rf[1], "fpm"))}{near(jps(rf[0], "fpm"), jps(rf[1], "fpm"))}, {rf[2]} {f1(jps(rf[2], "fpm"))}'),
        ('Highest full-stack throughput (journeys/s)', f'**{full}**',
         f'{f1(jps(full, "frankenphp"))} on FrankenPHP, {f1(jps(full, "prefork"))} on prefork, {f1(jps(full, "fpm"))} on FPM'),
        ('Lowest combined latency (7 steps)', f'**{low_b}**',
         f'{f0(post(low_b, "frankenphp"))} ms on FrankenPHP, {f0(post(low_b, "prefork"))} on prefork, {f0(post(low_b, "worker"))} on the plain worker; '
         f'on FrankenPHP {lp[1]} {f0(post(lp[1], "frankenphp"))}, {lp[2]} {f0(post(lp[2], "frankenphp"))}; '
         f'on FPM {lf[0]} {f0(post(lf[0], "fpm"))}, {lf[1]} {f0(post(lf[1], "fpm"))}'),
        ('Pages of 50 products (the APIs)', f'**{lists}**', lists_m),
        ('Read one product (the APIs)', f'**{reads}**', reads_m),
        ('Writes, edit + add (the APIs)', f'**{wo[0]}**',
         f'{f1(writes[wo[0]])} ms; ' + ', '.join(f'{b} {f1(writes[b])}' for b in wo[1:]) + ' (the best of prefork and FrankenPHP)'),
        ('Least memory', f'**{mem_b} on {NAME[mem_s]}**',
         f'{f0(mem(mem_b, mem_s))} MiB with nginx; ' + ', '.join(f'{f0(mem(mem_b, s))} on {NAME[s]}' for s in S if s != mem_s)),
        ('Most journeys/s without OPcache, booting per request', f'**{off_b} on {NAME[off_s]}**',
         f'{f1(jps(off_b, off_s, "off"))} journeys/s, {f0(post(off_b, off_s, "off"))} ms in 7 steps; the other APIs on FPM '
         f'{f1(min(jps(b, "fpm", "off") for b in others))}–{f1(max(jps(b, "fpm", "off") for b in others))}, '
         f'{f0(min(post(b, "fpm", "off") for b in others))}–{f0(max(post(b, "fpm", "off") for b in others))} ms'),
        ('Largest gain from staying booted (7 steps)', f'**{go[0]}**', f'{booted(go[0])}; {go[1]} {booted(go[1])}'),
        ('Smallest gain', f'**{go[-1]}**', f'{booted(go[-1])}; {go[-2]} {booted(go[-2])}'),
        ('Lowest full-stack throughput', f'**{slow}**', f'{f1(max(jps(slow, s) for s in S))} journeys/s at best' + WHY.get(slow.split(',')[0], '')),
    ]
    out = ['| Category | Best observed configuration | Measurements |', '|---|---|---|']
    return '\n'.join(out + [f'| {a} | {b} | {c} |' for a, b, c in rows_])


NAMES = {'fpm': 'PHP-FPM + nginx', 'frankenphp-classic': 'FrankenPHP classic', 'worker': 'WarmPHP worker + nginx',
         'prefork': 'WarmPHP prefork + nginx', 'frankenphp': 'FrankenPHP worker'}


def fw(builds):
    """Per-framework table; builds: [(prefix, build)], FPM and classic once, from the first"""
    lines = [(NAMES[s], builds[0][1], s) for s in ('fpm', 'frankenphp-classic')]
    lines += [(prefix + NAMES[s], b, s) for prefix, b in builds for s in ('worker', 'prefork', 'frankenphp')]
    vals = [(n, f1(jps(b, s)), f0(post(b, s)), f0(mem(b, s))) for n, b, s in lines]
    best = [max(vals, key=lambda v: float(v[1]))[1], min(vals, key=lambda v: float(v[2]))[2], min(vals, key=lambda v: float(v[3]))[3]]
    mark = lambda v, i: f'**{v}**' if float(v) == float(best[i]) else v
    out = ['| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |', '|---|---:|---:|---:|']
    return '\n'.join(out + [f'| {n} | {mark(a, 0)} | {mark(p, 1)} | {mark(m, 2)} |' for n, a, p, m in vals])


frameworks = [fw([('', 'Gluo')]),
              fw([('', 'Symfony API')]), fw([('', 'Symfony full-stack')]),
              fw([('', 'CakePHP API')]), fw([('', 'CakePHP full-stack')]),
              fw([('', 'CodeIgniter API')]), fw([('', 'CodeIgniter full-stack')]),
              fw([('new app: ', 'Laravel API, new app'), ('shared: ', 'Laravel API, shared')]),
              fw([('new app: ', 'Laravel full-stack, new app'), ('shared: ', 'Laravel full-stack, shared')])]


def opcache():
    def change(b, s): return jps(b, s, 'off') / jps(b, s) - 1

    def group(builds):
        cases = [(b, s) for b in builds for s in ('worker', 'prefork', 'frankenphp')]
        worst = max(abs(change(*c)) for c in cases)
        beyond = [c for c in cases if abs(change(*c)) > 0.02]
        text = f'Within {100 * worst:.0f} %'
        if beyond:
            text += '; beyond 2 %: ' + ', '.join(f'{b} on {NAME[s]} ({f1(jps(b, s))} → {f1(jps(b, s, "off"))}, {pct(change(b, s))})' for b, s in beyond)
        return text

    def kept(s):
        r = [jps(b, s, 'off') / jps(b, s) for b in B]
        return f'{NAME[s]} {100 * min(r):.0f}–{100 * max(r):.0f} %'

    fresh = '; '.join(f'{b.split(",")[0]}: ' + ', '.join(f'{NAME[s]} {f1(jps(b, s))} → {f1(jps(b, s, "off"))} ({pct(change(b, s))})'
                                                         for s in ('prefork', 'frankenphp', 'worker'))
                      for b in B if 'new app' in b)
    out = ['| Group | Throughput (journeys/s ↑), OPcache on → off |', '|---|---|',
           f'| Booting per request: what is left without OPcache | {kept("fpm")}, {kept("frankenphp-classic")} |',
           f'| APIs and Gluo, shared application | {group([b for b in SHARED if b in APIS])} |',
           f'| Full-stack, shared application | {group([b for b in SHARED if b in FULL])} |',
           f'| Laravel, new application per request | {fresh} |']
    return '\n'.join(out)


def estimate(auto, four):
    d = auto - four
    out = ['| Build                      | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |',
           '|----------------------------|----:|-------------------:|-------:|--------:|-----------:|']
    return '\n'.join(out + [f'| {b:<26} | ' + ' | '.join(f0(mem(b, s) - (d if s in ('fpm', 'worker', 'prefork') else 0)) for s in S) + ' |'
                            for b in SHARED])


# The parameters of the run, from what it recorded: the results and benchmark/run-info.txt. A value
# that was not recorded stops gen.py rather than being guessed
PARAMS_HEAD = '| Run parameter | Value |'


def params():
    info = {}
    for line in open('benchmark/run-info.txt'):
        if line.strip() and not line.startswith('#'):
            k, _, v = line.partition(' ')
            if k == 'setting':
                k, _, v = v.strip().partition('=')
            info.setdefault(k, v.strip())
    if 'BENCH_CLIENTS' not in info:
        sys.exit('benchmark/run-info.txt records no BENCH_CLIENTS: run rounds.sh with BENCH_CLIENTS set')
    journeys = {r['journeys'] for rs in rounds for r in rs}
    if len(journeys) != 1:
        sys.exit(f'the runs have different journeys per run: {sorted(journeys)}')
    j, clients = int(journeys.pop()), int(info['BENCH_CLIENTS'])
    total = sum(int(r['journeys']) for rs in rounds for r in rs)
    return '\n'.join([PARAMS_HEAD, '|---|---|',
        f'| Journeys per run, measured | {j:,} |',
        f'| Warm-up journeys per run, not measured | {max(clients, j // 20)} |',
        f'| Concurrent clients, and PHP workers per server | {clients} |',
        f'| Rounds | {len(rounds)} |',
        f'| Runs per round (build × server × OPcache on and off) | {len(rounds[0])} |',
        f'| Journeys measured, all rounds | {total:,} |',
        f'| CPU governor | {info.get("governor", "not recorded")} |',
        f'| Machine | {info.get("cpu", "not recorded")}, {info.get("memory", "?")}, {info.get("kernel", "?")} |'])


# --- splicing ------------------------------------------------------------------------------------
def key(line): return ' '.join(line.split())


def splice(path, plan, write=True):
    """plan: [(header row, [new table, or callable(old lines) -> new table, one per occurrence;
    None leaves that occurrence])]. Every header must occur exactly as many times as listed.
    Returns the number of tables written, the new text, and the tables written by hand: every other"""
    lines = open(path).read().split('\n')
    blocks, i = [], 0
    while i < len(lines):
        if lines[i].startswith('|'):
            j = i
            while j < len(lines) and lines[j].startswith('|'): j += 1
            blocks.append((i, j)); i = j
        else:
            i += 1
    edits = []
    for header, tables in plan:
        found = [(a, z) for a, z in blocks if key(lines[a]) == key(header)]
        if len(found) != len(tables):
            sys.exit(f'{path}: {len(found)} tables headed {header[:60]!r}, expected {len(tables)}')
        edits += [(a, z, t) for (a, z), t in zip(found, tables) if t is not None]
    generated = {(a, z) for a, z, _ in edits}
    by_hand = ['\n'.join(lines[a:z]) for a, z in blocks if (a, z) not in generated]
    for a, z, t in sorted(edits, reverse=True):
        lines[a:z] = (t(lines[a:z]) if callable(t) else t).split('\n')
    if write:
        open(path, 'w').write('\n'.join(lines))
    return len(edits), '\n'.join(lines), by_hand


def tables():
    """What gen.py writes: per document, the plan of splice()"""
    return {
        'docs/benchmark.md': [(HEAD.split('\n')[0], grids), (STEP_HEAD, [steps]), (PARAMS_HEAD, [params()])],
        'docs/analysis.md': [
            (PARAMS_HEAD, [params()]),
            ('| | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |',
             [lambda old: '\n'.join(old[:2] + ratio_rows + old[6:]), None]),  # the second is "Side by side", by hand
            ('| Category | Best observed configuration | Measurements |', [best_observed()]),
            ('| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |', frameworks),
            ('| Group | Throughput (journeys/s ↑), OPcache on → off |', [opcache()]),
            (estimate(0, 0).split('\n')[0], [estimate(NGINX_AUTO, NGINX_4)]),
        ],
    }


def facts():
    """The figures the prose quotes, from the same data as the tables"""
    def say(*a): print(*a)
    def ratios(f, s, builds=B): return summ([f(b, s) for b in builds])
    say('# Ratios to FPM, OPcache on, all 11 builds: median (min–max)')
    for s in S[1:]:
        say(f'  {s:19} journeys/s {ratios(lambda b, s: jps(b, s) / jps(b, "fpm"), s)}  speedup {ratios(lambda b, s: post(b, "fpm") / post(b, s), s)}'
            f'  memory {ratios(lambda b, s: mem(b, s) / mem(b, "fpm"), s)}')
    pf = [post(b, 'fpm') / post(b, 'prefork') for b in B]
    say(f'  prefork post-login reduction: median {100 * (1 - 1 / st.median(pf)):.0f} %, largest {100 * (1 - 1 / max(pf)):.0f} %')
    say(f'  prefork beats FPM in journeys/s in {sum(jps(b, "prefork") > jps(b, "fpm") for b in B)} of {len(B)}')
    say('# FrankenPHP worker against classic, shared builds')
    say(f'  journeys/s {summ([jps(b, "frankenphp") / jps(b, "frankenphp-classic") for b in SHARED])}  speedup '
        f'{summ([post(b, "frankenphp-classic") / post(b, "frankenphp") for b in SHARED])}  memory {summ([mem(b, "frankenphp") / mem(b, "frankenphp-classic") for b in SHARED])}')
    say('# Per build, OPcache on: FrankenPHP lead over prefork; 7 steps prefork − FrankenPHP; logins')
    lead = []
    for b in B:
        lead.append(jps(b, 'frankenphp') / jps(b, 'prefork') - 1)
        say(f'  {b:28} lead {pct(lead[-1]):>6}  steps {post(b, "prefork") - post(b, "frankenphp"):+5.1f} ms ({post(b, "prefork"):.2f} / {post(b, "frankenphp"):.2f})'
            f'  login fpm {ms(get(b, "fpm")["login"]):.0f} classic {ms(get(b, "frankenphp-classic")["login"]):.0f} prefork {ms(get(b, "prefork")["login"]):.0f} frankenphp {ms(get(b, "frankenphp")["login"]):.0f}'
            f'  fastest: {max(S, key=lambda s: jps(b, s))}')
    say(f'  lead: median {100 * st.median(lead):.1f} %, {100 * min(lead):.0f} to {100 * max(lead):.0f} %')
    say('  classic login faster than FPM by: ' + ', '.join(f'{b} {100 * (1 - ms(get(b, "frankenphp-classic")["login"]) / ms(get(b, "fpm")["login"])):.1f} %' for b in B))
    say('# prefork against the plain worker, memory, shared builds')
    say('  ' + ', '.join(f'{b} {100 * (1 - mem(b, "prefork") / mem(b, "worker")):.0f} % less' for b in SHARED))
    say(f'  worker / prefork {summ([mem(b, "worker") / mem(b, "prefork") for b in SHARED])}')
    say('# Without OPcache: journeys/s off / on')
    for s in S:
        say(f'  {s:19} ' + ', '.join(f'{b} {pct(jps(b, s, "off") / jps(b, s) - 1)}' for b in B))
    say('# p99 / p50, OPcache on')
    for s in S:
        r = [ms(get(b, s)['p99']) / ms(get(b, s)['p50']) for b in B]
        say(f'  {s:19} {min(r):.2f}–{max(r):.2f} ({max(B, key=lambda b: ms(get(b, s)["p99"]) / ms(get(b, s)["p50"]))} highest)')
    say('# Spread of journeys/s between rounds: (max − min) / median')
    runs = {}
    for rs in rounds:
        for r in rs:
            runs.setdefault((r['suite'], r['target'], r['server'], r['opcache']), []).append(float(r['journeys/s']))
    sp = sorted(((max(v) - min(v)) / st.median(v) * 100, k) for k, v in runs.items())
    x = [a for a, _ in sp]
    say(f'  {len(sp)} runs, {len(rounds)} rounds: median {st.median(x):.2f} %, max {x[-1]:.2f} % ({" ".join(sp[-1][1][1:])}); '
        f'within 1 % {sum(a <= 1 for a in x)}, within 3 % {sum(a <= 3 for a in x)}')
    say('# Memory between rounds, Laravel with a new application per request (it is read wherever -max-requests left it)')
    for (suite, target, server, op) in sorted(k for k in runs if 'fresh' in k[1]):
        m = [mib(r['memory']) for rs in rounds for r in rs if (r['suite'], r['target'], r['server'], r['opcache']) == (suite, target, server, op)]
        say(f'  {target} {server} {op}: {min(m):.0f}–{max(m):.0f} MiB')
    cpu = [int(r['cpu'].rstrip('%')) for rs in rounds for r in rs]
    say(f'  machine-wide cpu column {min(cpu)}–{max(cpu)} %, journeys {sum(int(r["journeys"]) for rs in rounds for r in rs):,}, errors {sum(failed.values())}')


# Numbers the prose may quote that are not in the results: measurements made apart, settings and
# constants. A number of the prose that is neither here nor in the results fails --check
CONSTANTS = {
    '1,048,576': 'bytes in a MiB', '151': "MySQL's max_connections", '0.34': 'ms per request: 2.4 ms over 7 requests',
    '11,000': "Inertia's DevTools entries, measured apart", '3.9': 'MB it rewrote per request', '221': '% between rounds then',
    '300': 'journeys of the measurement of the logs, made apart',
    '500': 'the HTTP status',
}


def check():
    """The generated tables must be what gen.py writes from the results now; then every number of the
    prose must be a value of them, of --facts, of a table written by hand (the measurements made
    apart) or of CONSTANTS, rounded as the prose rounds it. It finds stale numbers, not misplaced
    ones: a number that exists in the results can still be in the wrong sentence"""
    by_hand = []
    for path, plan in tables().items():
        _, text, hand = splice(path, plan, write=False)
        if text != open(path).read():
            sys.exit(f'{path}: its generated tables are not those of the results: run benchmark/gen.py')
        by_hand += hand
    out = io.StringIO()
    with redirect_stdout(out):
        facts()
    generated = '\n'.join([*grids, steps, *ratio_rows, best_observed(), *frameworks, opcache(), params(), estimate(NGINX_AUTO, NGINX_4), out.getvalue()])
    number = r'(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(?![\w]|\.\d)'
    known = set(CONSTANTS) | {str(NGINX_AUTO), str(NGINX_4)}
    known |= set(re.findall(number, '\n'.join(by_hand)))
    for v in re.findall(r'\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?', generated):
        known |= {v} if ',' in v else {v, f'{float(v):.0f}', f'{float(v):.1f}', f'{float(v):.2f}'}
    bad = 0
    for path in ('docs/benchmark.md', 'docs/analysis.md'):
        fence = False
        for n, line in enumerate(open(path).read().split('\n'), 1):
            if line.startswith('```'): fence = not fence
            if fence or line.startswith('|') or n < 5: continue
            prose = re.sub(r'`[^`]*`|\]\([^)]*\)|\d+(?:\.\d+){2,}|\b(?:PHP|MySQL|Gluo|Laravel|Symfony|CakePHP|CodeIgniter|Linux|Caddy|FrankenPHP) \d+(?:\.\d+)?', '', line)
            for m in re.finditer(number, prose):
                v, unit = m.group(1), prose[m.end():m.end() + 4]
                # Counts (7 steps, 4 workers, 9 of 11) are not checked; a small number with a unit is
                if v in known or ('.' not in v and int(v.replace(',', '')) <= 13 and not re.match(r'\s?(%|ms|MiB|×)', unit)):
                    continue
                print(f'{path}:{n}: {v} | {line.strip()[:110]}')
                bad += 1
    sys.exit(f'{bad} numbers of the prose are not in the results' if bad else 0)


if __name__ == '__main__':
    if sys.argv[1:] == ['--facts']:
        facts()
        sys.exit()
    if sys.argv[1:] == ['--check']:
        check()
    if sys.argv[1:]:
        sys.exit(__doc__)
    n = sum(splice(path, plan)[0] for path, plan in tables().items())
    print(f'{n} tables written')
