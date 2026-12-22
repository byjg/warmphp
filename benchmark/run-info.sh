#!/bin/bash
# Prints what a run of the benchmark ran on, so it can be repeated: the machine, the CPU governor,
# the images by id, the PHP and FrankenPHP versions, and the revisions of both repositories with a
# hash of every composer.lock (the dependencies decide the results as much as the code).
#   benchmark/run-info.sh > benchmark/run-info.txt      from the repository's root; rounds.sh runs it
# before the first round, so it shows the state the run starts from
#   benchmark/run-info.sh images                          only the images, to check them after the run
set -u
comparison=${COMPAT_DIR:-../gluo-framework-comparison}
image=${BENCH_IMAGE:-byjg/php:8.5-fpm-nginx}

# Each image by its local id, and by its registry digest where it has one: the digest is what can be
# pulled again. The FrankenPHP image is built here from benchmark/frankenphp/Dockerfile, so it has no
# digest, and its id changes on every build, even from the cache: it is named by the hash of its
# layers and of its configuration (environment, entry point, user...), which do not, and of its
# Dockerfile, with the base image it starts from (the build does not keep the base's digest).
# An image that is not there fails it
images() {
    local missing=0
    for i in "$image" mysql:8.4 warmphp-bench-frankenphp; do
        id=$(docker image inspect --format '{{.Id}}' "$i" 2>/dev/null) || { echo "image          $i not present"; missing=1; continue; }
        if [ "$i" = warmphp-bench-frankenphp ]; then
            echo "image          $i, a local build:" \
                 "layers sha256 $(docker image inspect --format '{{json .RootFS.Layers}}' "$i" | sha256sum | cut -c1-16)," \
                 "config sha256 $(docker image inspect --format '{{json .Config}}' "$i" | sha256sum | cut -c1-16)," \
                 "Dockerfile sha256 $(sha256sum benchmark/frankenphp/Dockerfile | cut -c1-16), $(grep -m1 '^FROM' benchmark/frankenphp/Dockerfile)"
        else
            echo "image          $i $id $(docker image inspect --format '{{join .RepoDigests " "}}' "$i")"
        fi
    done
    return "$missing"
}
if [ "${1:-}" = images ]; then
    images
    exit
fi

echo "recorded       $(date -Iseconds)"
echo "cpu            $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2- | xargs), $(nproc) CPUs"
echo "memory         $(free -g | awk '/^Mem:/{print $2}') GiB"
echo "kernel         $(uname -sr)"
echo "governor       $(sort -u /sys/devices/system/cpu/cpufreq/policy*/scaling_governor 2>/dev/null | xargs)" \
     "$(sort -u /sys/devices/system/cpu/cpufreq/policy*/energy_performance_preference 2>/dev/null | xargs)"
echo "docker         $(docker version --format '{{.Server.Version}}')"
echo "go             $(go version | cut -d' ' -f3-)"
status=0
images || status=1
echo "php            $(docker run --rm "$image" php -r 'echo PHP_VERSION, PHP_ZTS ? " ZTS" : " NTS";' 2>/dev/null)," \
     "nginx $(docker run --rm "$image" nginx -v 2>&1 | cut -d/ -f2)"
echo "frankenphp     $(docker run --rm warmphp-bench-frankenphp frankenphp version 2>/dev/null)"
for repo in . "$comparison"; do
    echo "repository     $(basename "$(git -C "$repo" rev-parse --show-toplevel)") $(git -C "$repo" rev-parse HEAD)," \
         "$(git -C "$repo" status --porcelain | wc -l) files changed from it, diff sha256 $(git -C "$repo" diff HEAD | sha256sum | cut -c1-16)"
done
(cd "$comparison" && sha256sum frameworks/*/composer.lock frameworks/*/*/composer.lock 2>/dev/null) | sed 's/^/composer.lock  /'
env | grep '^BENCH_' | sort | sed 's/^/setting        /'
exit "$status"
