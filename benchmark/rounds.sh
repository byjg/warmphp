#!/bin/bash
# Runs the benchmark in rounds, one target at a time, with only that target's database up, and
# keeps each round in benchmark/results-round<n>.tsv, the runs it meant to make in plan-round<n>.tsv,
# and what it ran on in benchmark/run-info.txt.
# `median.py` then writes results.tsv.
#   benchmark/rounds.sh <rounds> <test binary, or "go test">     from the repository's root
# BENCH_* pass through to the benchmark: BENCH_ONLY and BENCH_SUITE select the targets, and a build
# with none of them selected is skipped. It stops at the first failure, of the benchmark or of Docker.
set -u
rounds=${1:-3}
bench=${2:-go test}
comparison=${COMPAT_DIR:-../gluo-framework-comparison}
[ "$bench" = "go test" ] && run() { go test -tags compat -run TestBenchmark -v -timeout 3h ./...; } \
                         || run() { "$bench" -test.run TestBenchmark -test.v -test.timeout 3h; }

#        suite     BENCH_ONLY       project                      compose files                               database service
targets="fullstack symfony          fullstack/symfony-official   compose.yaml,compose.override.yaml          database
fullstack cakephp                   fullstack/cakephp            compose.yaml                                database
fullstack codeigniter               fullstack/codeigniter        compose.yaml                                database
fullstack laravel                   fullstack/laravel            compose.yaml                                mysql
api       gluo                      gluo                         docker-compose.yml                          gluo-database
api       api-symfony               api/symfony                  compose.yaml                                database
api       api-cakephp               api/cakephp                  compose.yaml                                database
api       api-codeigniter           api/codeigniter              compose.yaml                                database
api       api-laravel               api/laravel                  docker-compose.yml                          mysql"

# MySQL's data on tmpfs, not on the build's volume: on disk, every commit waits for an fsync (about
# 7 ms on the machine of docs/benchmark.md), and how long varies with whatever else the disk does, so
# the write steps of a run were slower now and then. The data is lost at `down`; every server's reset
# builds it again
tmpfs=$(mktemp)
plan=$(mktemp)
trap 'rm -f "$tmpfs" "$plan"' EXIT

die() { echo "== $*, stopping" >&2; exit 1; }
# The images, checked against run-info.txt after every build: the FrankenPHP image is built by each
# run of the benchmark (from the cache), and nothing else should change one
images() { diff <(grep '^image' benchmark/run-info.txt) <(benchmark/run-info.sh images) || die "an image changed: run-info.txt does not name what ran"; }

rm -f benchmark/results-round*.tsv benchmark/plan-round*.tsv
# The FrankenPHP image is built first, as the benchmark builds it, so that run-info.txt names the
# image the runs use
docker build -q -t warmphp-bench-frankenphp benchmark/frankenphp >/dev/null || die "docker build failed"
benchmark/run-info.sh > benchmark/run-info.txt || die "run-info.sh failed (an image is missing?)"
for round in $(seq 1 "$rounds"); do
    rm -f benchmark/results.tsv
    # The plan of the round: every run the benchmark means to make, from its own list of targets
    BENCH_PLAN="benchmark/plan-round$round.tsv" run >/dev/null || die "the plan of round $round failed"
    while read -r -u 3 suite only project files service; do
        BENCH_PLAN=$plan BENCH_TARGET=$only BENCH_TARGET_SUITE=$suite run >/dev/null || die "the plan of $only failed"
        [ "$(wc -l < "$plan")" -gt 1 ] || continue  # a header alone: nothing of this build is selected
        compose=(docker compose --project-directory "$comparison/frameworks/$project")
        for file in ${files//,/ }; do compose+=(-f "$comparison/frameworks/$project/$file"); done
        printf 'services:\n  %s:\n    volumes:\n      - type: tmpfs\n        target: /var/lib/mysql\n' "$service" > "$tmpfs"
        compose+=(-f "$tmpfs")
        echo "== round $round $only $(date +%H:%M)"
        "${compose[@]}" up -d --wait "$service" >/dev/null 2>&1 || { "${compose[@]}" down >/dev/null 2>&1; die "round $round $only: the database did not start"; }
        # MySQL starts empty: it reports healthy on a temporary server, then restarts; TCP is the real one
        ready=
        for _ in $(seq 1 120); do
            "${compose[@]}" exec -T "$service" sh -c 'mysql -h127.0.0.1 -uroot -p"$MYSQL_ROOT_PASSWORD" -e "select 1"' >/dev/null 2>&1 && { ready=1; break; }
            sleep 1
        done
        [ -n "$ready" ] || { "${compose[@]}" down >/dev/null 2>&1; die "round $round $only: the database does not answer"; }
        output=$(BENCH_TARGET=$only BENCH_TARGET_SUITE=$suite run 2>&1)
        status=$?
        grep -E -- '^\s+--- FAIL|^FAIL|journeys failed|docker run:|nothing answers|reseed' <<< "$output"
        "${compose[@]}" down >/dev/null 2>&1 || die "round $round $only: docker compose down failed"
        [ "$status" -eq 0 ] || die "round $round $only failed"
        images
    done 3<<< "$targets"
    mv benchmark/results.tsv "benchmark/results-round$round.tsv" || die "round $round has no results"
done
date +%H:%M
