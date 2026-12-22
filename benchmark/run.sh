#!/bin/bash
# The whole benchmark of docs/benchmark.md, the same way every time, and the docs' numbers written
# from what it recorded, never by hand:
#   benchmark/run.sh [rounds]                          from anywhere; 3 rounds by default
#   BENCH_JOURNEYS=200 BENCH_CLIENTS=4 benchmark/run.sh 3
# 1. The CPU governor on `performance` for the run, put back as it was however the run ends.
# 2. A smoke run: one round of Gluo, 10 journeys. A failure stops it before the long run.
# 3. rounds.sh: every build, each round with its plan, and what it ran on in run-info.txt.
# 4. median.py, gen.py and gen.py --check: results.tsv and every table of docs/ come from the rounds
#    alone. The prose is written by hand: --check fails on a number in it that no table has, which is
#    expected after a new run, until the prose says what the new tables say.
# BENCH_JOURNEYS (100) and BENCH_CLIENTS (4) are always exported, so that run-info.txt records them
# and gen.py can write them. A run of some builds only (BENCH_ONLY, BENCH_SUITE, BENCH_SERVERS) cannot
# write the docs' tables: run rounds.sh for that. The output goes to benchmark/logs/, not in git.
set -euo pipefail
cd "$(dirname "$0")/.."
rounds=${1:-3}
export BENCH_JOURNEYS=${BENCH_JOURNEYS:-100} BENCH_CLIENTS=${BENCH_CLIENTS:-4}
for v in BENCH_ONLY BENCH_SUITE BENCH_SERVERS; do
    [ -z "${!v:-}" ] || { echo "$v is set: the docs need every build; run benchmark/rounds.sh for a part" >&2; exit 2; }
done
logs=benchmark/logs/$(date +%Y%m%d-%H%M)
mkdir -p "$logs"

# The governor of each CPU policy, as it is now, to put back
governors=$(grep -H . /sys/devices/system/cpu/cpufreq/policy*/scaling_governor 2>/dev/null || true)
if [ -n "$governors" ]; then
    restore() { while IFS=: read -r file governor; do echo "$governor" | sudo tee "$file" >/dev/null; done <<< "$governors"; }
    trap restore EXIT
    echo performance | sudo tee /sys/devices/system/cpu/cpufreq/policy*/scaling_governor >/dev/null
else
    echo "== no cpufreq governor here: the run goes on without setting it" >&2
fi

echo "== smoke run, Gluo, 10 journeys: $logs/smoke.log"
BENCH_ONLY=gluo BENCH_JOURNEYS=10 benchmark/rounds.sh 1 2>&1 | tee "$logs/smoke.log"
echo "== $rounds rounds, $BENCH_JOURNEYS journeys, $BENCH_CLIENTS clients: $logs/rounds.log"
benchmark/rounds.sh "$rounds" 2>&1 | tee "$logs/rounds.log"

python3 benchmark/median.py
python3 benchmark/gen.py
python3 benchmark/gen.py --check || { echo "== the tables are written; the prose above quotes numbers the new results do not have" >&2; exit 1; }
