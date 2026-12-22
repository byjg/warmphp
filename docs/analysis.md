---
sidebar_position: 4
sidebar_label: "Analysis"
---

# Analysis: which server, for which framework

What the [benchmark](benchmark.md) shows: the CRUD journey on 5 frameworks, as APIs and as full
applications, on PHP-FPM, WarmPHP (`-mode worker` and `-mode prefork`) and FrankenPHP (classic and worker
mode). All the numbers are with OPcache on and 4 PHP workers unless it says otherwise.

Sentences marked **(judgment)** are not measured: they come from how each server works, not from
this benchmark.

**How to read the numbers:** ↑ means higher is better; ↓ means lower is better.
Journeys/s measures complete journeys per second (higher is better);
post-login time is the sum of the mean times of seven operations, excluding login (ms; lower is better).
Container memory is an end-of-run reading (MiB; lower is better), including nginx for PHP-FPM and
WarmPHP. One MiB is 1,048,576 bytes. These are four-worker measurements with OPcache on.
Bold numbers mark the best **observed** value, not a statistically established advantage.
Differences under about 4 % in journeys/s are too close to call in these short runs: the rounds
differed by up to 2.7 % in this run, and earlier runs by up to 4 %. That threshold is for journeys/s; step times and memory vary by their own
amounts, so a small gap in them is not an established difference either.
See [measurement method and variation](benchmark.md#results).

**How these numbers were made.** One build at a time, with only its database up, MySQL's data on
tmpfs; Laravel's session sweep off and Symfony's cache cleared before each run; within each build, the servers in a
random order. What the run recorded (written from the results and
[`benchmark/run-info.txt`](https://github.com/byjg/warmphp/blob/master/benchmark/run-info.txt)):

| Run parameter | Value |
|---|---|
| Journeys per run, measured | 100 |
| Warm-up journeys per run, not measured | 5 |
| Concurrent clients, and PHP workers per server | 4 |
| Rounds | 3 |
| Runs per round (build × server × OPcache on and off) | 102 |
| Journeys measured, all rounds | 30,600 |
| CPU governor | performance performance |
| Machine | AMD Ryzen 5 7640HS w/ Radeon 760M Graphics, 12 CPUs, 29 GiB, Linux 7.3.0-15-generic |

## The short answer

In this four-worker CRUD benchmark, WarmPHP prefork improved median journey throughput by about 11 %
over FPM and reduced combined post-login latency by about 38 %, while using about 51 % more container
memory. After the login, it was within about 1 ms of FrankenPHP's worker mode on five of the nine
shared-application builds, 2.4 ms behind on full-stack CakePHP, and faster on the other three: a small absolute gap, not an established
equivalence (on Gluo, 6.7 against 5.8 ms, 15 % apart). These results do not establish production capacity or long-running reliability.

- **Is WarmPHP valid? With `-mode prefork`, yes, as a technical result.** In all 9
  shared-application builds, its seven post-login operations were at most 1.4 ms slower than FrankenPHP's
  combined time, and faster on three of them: by 7 and 11 ms on CodeIgniter's two builds, 8 ms on
  full-stack Laravel. It beats FPM on whole journeys in
  9 of 11 builds, without touching the application or the PHP build. It is not proven in production.
- **Highest observed throughput**: FrankenPHP's worker mode, in all 11 configurations; prefork is
  level on full-stack CodeIgniter (13.1 against 13.1).
  Its lead over prefork goes from 0 % to 18 % (Laravel's new application per request), about 9 % at the median, and most of it is the login:
  its PHP build runs bcrypt about 9 % faster.
- **The speed is the worker mode, not FrankenPHP**: in its classic mode, which runs the front
  controller on every request, FrankenPHP is FPM's speed, ×1.04 FPM's journeys/s at the median, all of
  it from its faster login.
- **WarmPHP prefork improves on FPM in most tested builds**, while its shared-application
  throughput is close to WarmPHP worker. It runs the PHP you already have: a distribution's `php-cli` or any image. A PHP
  security fix arrives with your PHP packages, not with a server release; the gateway is a Go binary
  you keep up to date as well **(judgment)**. When memory decides, FPM is the second choice.
- **Least memory**: the two servers that boot on every request, FPM first: it reads 2–6 MiB less
  than FrankenPHP classic in all 11 builds, with nginx in its figure and not in classic's.
- **With `-mode worker`, the gateway is the fallback**: the same speed as pre-fork with a shared
  application, and ×1.6 to ×2.1 its memory. It is for a PHP without `pcntl`, or an application that
  does not survive a fork.
- **What decides most is not the server**: bcrypt is half or more of each journey, and a Laravel
  application with a new instance per request gives away the gain of any worker.

| | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|--------------------------------------------|-------:|-------:|-------:|-------:|-------:|
| Throughput ratio: server / FPM (↑) | 1.00× | ×1.04 (0.98–1.07) | ×1.11 (0.78–1.22) | ×1.11 (0.94–1.23) | ×1.22 (1.07–1.35) |
| Post-login speedup: FPM time / server time (↑) | 1.00× | ×0.92 (0.80–0.95) | ×1.53 (0.54–3.40) | ×1.62 (0.84–3.69) | ×1.72 (1.03–4.13) |
| Container memory ratio: server / FPM (↓) | 1.00× | ×1.06 (1.03–1.10) | ×2.93 (2.05–3.47) | ×1.51 (1.26–1.97) | ×1.38 (1.23–2.33) |
| Journeys that failed checks (count; lower is better) |      0 |      0 |      0 |      0 |      0 |
| Application changed                        |     no |     no |     no |     no |     no |
| One boot file per framework needed         |     no |     no |    yes |    yes |    yes |

Ratios are unitless: 1.00× is the FPM baseline. The first three rows give the median and min–max range
of the per-build ratios across 11 configurations, with OPcache on. This is a median across builds,
not a pooled throughput measurement. Each build uses the round selected by median throughput;
latency and memory come from that round. A 1.62× speedup means about 38 % less elapsed time
(`1 − 1/1.62`), while a 1.51× memory ratio means 51 % more memory.
The zero failures cover **30,600 journeys in total across all servers, OPcache settings and rounds**,
not 30,600 per server.

## Best observed results

These rankings describe this workload and its selected rounds. Near-ties are not established wins.
Throughout this table, "FrankenPHP" means worker mode unless explicitly marked classic; "prefork" means WarmPHP prefork.
Throughput is in journeys/s (higher is better); operation times are in ms and memory in MiB
(lower is better).

| Category | Best observed configuration | Measurements |
|---|---|---|
| Most journeys/s | **Gluo on FrankenPHP** | 24.9; CakePHP API 24.5 (a near-tie); on prefork Gluo 22.7, CakePHP API 22.4 |
| Most journeys/s, FPM | **Gluo** | 20.4; CakePHP API 20.1 (a near-tie), CodeIgniter API 18.6 |
| Highest full-stack throughput (journeys/s) | **CakePHP full-stack** | 20.4 on FrankenPHP, 18.7 on prefork, 16.4 on FPM |
| Lowest combined latency (7 steps) | **Gluo** | 6 ms on FrankenPHP, 7 on prefork, 7 on the plain worker; on FrankenPHP CakePHP API 10, Symfony API 11; on FPM Gluo 24, CakePHP API 29 |
| Pages of 50 products (the APIs) | **Gluo** | 0.9–1.1 ms; CakePHP API 1.6–1.7, Symfony API 1.8–1.9 |
| Read one product (the APIs) | **Gluo** | 0.5–0.6 ms; CakePHP API 0.9–1.1, Symfony API 1.0–1.2 |
| Writes, edit + add (the APIs) | **Gluo** | 1.6 ms; CakePHP API 2.7, Symfony API 2.9, Laravel API, shared 5.1, CodeIgniter API 9.2 (the best of prefork and FrankenPHP) |
| Least memory | **Gluo on FPM** | 39 MiB with nginx; 43 on FrankenPHP classic, 98 on the plain worker, 51 on prefork, 49 on FrankenPHP |
| Most journeys/s without OPcache, booting per request | **Gluo on FrankenPHP classic** | 12.9 journeys/s, 135 ms in 7 steps; the other APIs on FPM 5.0–9.5, 221–552 ms |
| Largest gain from staying booted (7 steps) | **Gluo** | 24 → 7 ms on prefork, 6 on FrankenPHP (×4.1); Symfony API 43 → 12 ms on prefork, 11 on FrankenPHP (×4.0) |
| Smallest gain | **Laravel full-stack, shared** | 191 → 150 ms on prefork, 155 on FrankenPHP (×1.3); CodeIgniter full-stack 142 → 111 ms on prefork, 121 on FrankenPHP (×1.3) |
| Lowest full-stack throughput | **Laravel full-stack, new app** | 7.6 journeys/s at best: it has no paging, so each list sends the whole table through Inertia |

Gluo and CakePHP's API are level at the top (24.9 against 24.5 on FrankenPHP, 22.7 against 22.4 on
prefork): Gluo's 7 steps are faster (6 ms against 10), and CakePHP's login slightly (153 ms against
155 on FrankenPHP). Symfony comes last among the APIs in
journeys/s only because its hasher uses cost 13, twice the work: its 7 steps are in the top group.

## Each server

The **Use it** and **Avoid it** lines are recommendations **(judgment)**: they come from these
measurements and from how each server works, not from a test of each case.

### PHP-FPM

**Strongest at: memory, and asking nothing.** One OPcache shared by all its children, and the
application freed after every request.

- **Measured, strong**: the least memory in all 11 builds, 39–86 MiB with nginx counted; with nginx
  at 4 processes, not this machine's 12, about 33–80 MiB. FrankenPHP classic, without nginx, reads
  2–6 MiB more. Steady: the slowest journey is 1.01–1.11 times the median journey duration (`p50`).
- **Measured, weak**: after FrankenPHP classic, the slowest 7 steps in 9 of 11 builds (the plain
  worker is slower with Laravel's new application per request), which is consistent with booting on
  every request: Gluo's 7 steps take 24 ms against 6, Symfony's API 43 against 10. Without OPcache
  its throughput falls to about 30–61 % of its OPcache-on value. FrankenPHP classic shows a similar
  drop; workers are less affected.
- **Pros (judgment)**: decades in production, every framework runs on it unchanged, no state can
  cross requests, and a bad request cannot corrupt the next one.
- **Cons (judgment)**: the boot is paid for ever, and it has to be tuned (`pm`, `max_children`). It
  needs FastCGI, so a proxy that does not speak it needs something in between.

**Use it** when memory is tight, when the code cannot be trusted to be free of leaks across requests,
or when the boot is cheap against the rest of the request. **Avoid it** when the framework's boot is
a large part of the response time and you pay for that CPU.

### FrankenPHP, classic mode

**Strongest at: FPM's model in one binary.** Caddy and PHP in one process, which runs the front
controller on every request, as FPM does: no boot file, no worker.

- **Measured, strong**: FPM's speed, ×1.04 its journeys/s at the median (0.98–1.07), all of it from
  its login, about 8 % faster (its PHP build; 6 % on full-stack CodeIgniter). Memory close
  to FPM's, 43–90 MiB, without nginx in it: 2–6 MiB more than FPM, 8–12 MiB more with nginx
  estimated at 4 processes. Steady: the slowest journey is 1.02–1.11 × p50, the narrowest of the five.
- **Measured, weak**: its 7 steps are slower than FPM's in all 11 builds, ×0.92 at the median
  (0.80–0.95): most on CodeIgniter (53 against 42 ms as an API, 157 against 142 full-stack); the
  cause was not measured. Without OPcache, throughput falls to about 29–59 % of its OPcache-on value.
- **The worker mode is FrankenPHP's gain**: on the same PHP build and server, the worker mode gives
  ×1.15 journeys/s at the median (1.08–1.28) and a post-login speedup of 2.62× (classic time / worker time; range 1.30–4.48), with a shared
  application, for ×1.21 the memory (1.13–1.51).
- **Pros (judgment)**: any application runs as on FPM, with no state crossing requests and no boot
  file. FrankenPHP's deployment: HTTPS, HTTP/2 and HTTP/3, one binary, no FastCGI.
- **Cons (judgment)**: FrankenPHP's, below: a ZTS PHP in its own image, and a PHP fix that comes
  when that is rebuilt; PHP inside the server process. And the boot is paid on every request, as on FPM.

**Use it** to move to FrankenPHP's deployment without changing how the application runs, or as the
step before its worker mode. **Avoid it** if you expect speed from it: it is FPM's.

### FrankenPHP, worker mode

**Strongest at: speed and simplicity of deployment.** A web server and PHP in one binary, with no
nginx and no extra hop.

- **Measured, strong**: the highest observed journeys/s in all 11 builds, some of them near-ties
  (prefork is level on full-stack CodeIgniter, 13.1 against 13.1, and 3 to 5 % behind on the
  CodeIgniter API and full-stack Laravel, shared), the best 7 steps in 8 of 11 (not CodeIgniter's two
  builds and full-stack Laravel, shared, where prefork is faster), and close to flat with OPcache
  off. Memory close to prefork's: Gluo 49 against 52 MiB,
  with nginx not included, so it serves static files in that figure too.
- **Measured, weak**: Laravel with a new application per request costs more than twice FPM's memory
  (203 against 86 MiB, full-stack), the largest ratio of any build. Most of its lead is not the
  server: its PHP build takes about 9 % less time on bcrypt than the Alpine build the others use, and
  its login is faster in every build (155 against 169 ms on Gluo, against prefork), while its 7 steps
  are close to prefork's. Without nginx in its figure, its memory is not as low as it looks: an
  estimate with nginx at 4 processes puts prefork at 46 against its 49 on Gluo, 57 against 59 on
  CodeIgniter's API and 95 against 105 on Laravel's.
- **Pros (judgment)**: an official Laravel integration through Octane, HTTP/2, HTTP/3 and HTTPS built
  in, one binary to ship, and an active project.
- **Cons (judgment)**: it requires a ZTS PHP, so its own image or build, and C extensions must be
  thread-safe. PHP is inside its image or binary, so a PHP security fix reaches you when that is
  rebuilt, by the project or by you. It can replace nginx, which changes how a team with an nginx setup runs; kept behind nginx, that process and its memory come back. PHP runs inside the
  server process, so a crash in an extension takes everything down. The application must be free of
  leaks across requests, as in any worker.

**Use it** for a new deployment, or one that can change its web server and image. **Avoid it** when
you depend on an extension that is not thread-safe, or your PHP image is fixed.

### WarmPHP with `-mode prefork`

**Strongest at: a worker's speed with what you already run.** The plain PHP CLI, NTS, from a
distribution package or any image, behind any proxy, close to FrankenPHP in speed and memory.

- **Measured, strong**: 11 % more journeys/s and 38 % less post-login time than FPM at the median across builds;
  the largest post-login reduction is about 73 %.
  The 7 steps are ahead of FrankenPHP on CodeIgniter's API (31 against 38), full-stack CodeIgniter
  (111 against 121) and full-stack Laravel, shared (150 against 155), and 0.9–2.4 ms behind on the
  other six shared-application builds: Gluo, the Symfony, CakePHP and shared Laravel APIs, and
  full-stack Symfony and CakePHP (7 to 10 requests, so 0.34 ms or less each). It uses about 40–53 %
  less container memory than the plain worker (Gluo 98 → 51 MiB, Laravel API 213 → 100 MiB),
  with throughput within the observed noise for shared-application builds. With OPcache off and a shared application, its journeys/s stay within 3 % of OPcache on
  (full-stack CodeIgniter: 4 %), and its memory stays near FPM's on some builds (Gluo 55 against 50 MiB).
- **Measured, weak**: behind FrankenPHP in journeys/s: level on full-stack CodeIgniter, 3 % on
  the CodeIgniter API, 5 % on full-stack Laravel, shared, 8–10 % on Gluo, the Symfony, CakePHP and shared
  Laravel APIs, and full-stack Symfony and CakePHP, and 11–18 % with Laravel's new application per
  request. Where its 7 steps are level, that gap is the login, FrankenPHP's faster bcrypt (169 against
  155 ms on Gluo).
  More memory than FPM, ×1.26 to ×1.97, because the booted application's memory gets unshared as
  PHP's reference counts touch it. With a shared application, Symfony and CakePHP lose the most
  (CakePHP's API: 90 against 47 MiB).
- **Pros (judgment)**: no change to PHP, the SAPI or FPM. Works with any HTTP proxy, as a sidecar or
  in the same container. A replacement worker is a new fork, so it needs no boot. A worker past its
  timeout is killed, and the other requests go on. PHP stays in separate processes, so a crash takes
  down one worker. The gateway is a single static binary. PHP is yours, so a PHP security fix is a
  package or image update, with no WarmPHP release to wait for.
- **Cons (judgment)**: new, and no one has run it in production. The gateway is one more binary to
  keep up to date: it parses HTTP, and a fix in it or in Go needs a new build. It needs `pcntl` and
  `posix`, so Linux or macOS: Ubuntu's `php-cli` has both, Fedora's needs `php-process`, and the
  official `php` image needs `docker-php-ext-install pcntl`.
  A connection opened at boot would be shared by all the workers: it must be opened on the first
  request. It needs a boot file per framework, and `PhpWorker::input()` instead of `php://input`, and
  the compatibility is what `compat/` covers: Laravel's is a part of what Octane resets. If the master
  dies the gateway stops, and something must restart it. Two extra moving parts against FrankenPHP
  running alone: the proxy and the gateway.

**Use it** when you want a worker but keep your image, your PHP build and your proxy, or when a
non-thread-safe extension rules out FrankenPHP. **Avoid it**, for now, when you need a mature product
with a support history, or the framework's own worker runtime is available and you can use it.

### WarmPHP with `-mode worker`

**Strongest at: simplicity of the process model.** Each worker is an independent `php` that boots by
itself.

- **Measured, strong**: the same speed as prefork in the shared-application builds, within the noise.
  With OPcache off it barely loses speed.
- **Measured, weak**: the most memory in all 11 builds, ×2.05 to ×3.47 FPM's, since each worker
  keeps its own OPcache and application. The worst with Laravel's new application per request: 13.0
  journeys/s against 15.7 on prefork, and the slowest journey at 2.06 × p50, which fits every `-max-requests` being a cold boot.
- **Pros (judgment)**: needs no `pcntl`, so it is the mode for a PHP build without it. Boot-time
  connections are safe. There is no master to lose. It suits PHP run through another command, as
  `docker run`.
- **Cons (judgment)**: every replacement worker boots from zero, and all of the above on application
  state and on the boot file apply.

**Use it** when pre-fork cannot be: no `pcntl`, or an application that does not survive a fork.
**Prefer pre-fork** in the other cases, for the same speed with about half the memory.

### Side by side

| | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|------------------------------------|---------------|----------------|-------------------|-------------------|----------------|
| Boots the application              | every request | every request  | once per worker   | once              | once per worker |
| OPcache                            | shared        | shared         | one per worker    | shared            | shared         |
| Booted application in memory       | none          | none           | one per worker    | shared until written | one per worker |
| PHP build                          | any           | ZTS, its own   | any CLI           | CLI with `pcntl` and `posix` | ZTS, its own   |
| A PHP security fix comes from      | your PHP packages | its image or binary | your PHP packages | your PHP packages | its image or binary |
| Other parts to keep patched        | the FastCGI proxy | Caddy, inside it | the gateway and the proxy | the same | Caddy, inside it |
| Needs in front                     | FastCGI proxy | nothing        | HTTP proxy, for static files | the same | nothing |
| Request state can leak             | no            | no             | yes               | yes               | yes            |
| A crash takes down                 | one child     | possibly the server | one worker   | one worker; the master, all | possibly the server |
| Replacing a worker                 | a fork        | nothing to replace | a whole boot  | a fork            | re-running the worker script |
| Maturity                           | decades       | a few years    | new               | new               | a few years    |

## Each framework

↑ means higher is better; ↓ means lower is better. Bold marks the best observed value and its exact
ties; a value close to it may be as good, within the noise. Post-login time covers seven operations and excludes login.
FrankenPHP classic, like FPM, boots on every request, and its rows are within a few percent of FPM's;
its memory reads 2–6 MiB above FPM's, though nginx is not in its figure.

The rankings between frameworks are for these applications as configured: CodeIgniter in
`development` and Laravel with its development tools, as the projects ship, different paging, and
different password hashing (Symfony at cost 13). Comparing the servers within one framework is the
stronger evidence.

### Gluo

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 20.4 | 24 | **39** |
| FrankenPHP classic | 21.7 | 26 | 43 |
| WarmPHP worker + nginx | 22.5 | 7 | 98 |
| WarmPHP prefork + nginx | 22.7 | 7 | 51 |
| FrankenPHP worker | **24.9** | **6** | 49 |

The fastest 7 steps and the least memory on every server; in journeys/s, CakePHP's API is level
(24.5 against 24.9), with a slightly faster login. The workers' lead over FPM, 17–18 ms in 7 steps, is consistent with avoiding the repeated boot.
Prefork is level with FrankenPHP in those 7 steps (7 against 6 ms): the difference in journeys/s is the login.

### Symfony

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

**API — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 10.3 | 43 | **55** |
| FrankenPHP classic | 11.0 | 47 | 59 |
| WarmPHP worker + nginx | 11.5 | 13 | 161 |
| WarmPHP prefork + nginx | 11.5 | 12 | 82 |
| FrankenPHP worker | **12.6** | **11** | 76 |

**Full-stack — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 8.8 | 92 | **60** |
| FrankenPHP classic | 9.2 | 101 | 65 |
| WarmPHP worker + nginx | 10.4 | 42 | 202 |
| WarmPHP prefork + nginx | 10.5 | 40 | 113 |
| FrankenPHP worker | **11.4** | **38** | 85 |


One of the clearest gains from staying booted: on any worker, about a quarter of FPM's 7-step time as
an API, under half full-stack. Its low journeys/s come from
bcrypt at cost 13, which hides this, and FrankenPHP's faster bcrypt shows most here: 12.6 journeys/s
against 11.5 on prefork as an API, with 7 steps 1 ms apart. Worst on FPM
without OPcache after Laravel: 387 ms in 7 steps, as an API.

### CakePHP

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

**API — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 20.1 | 29 | **46** |
| FrankenPHP classic | 21.3 | 32 | 51 |
| WarmPHP worker + nginx | 22.2 | 12 | 152 |
| WarmPHP prefork + nginx | 22.4 | 11 | 89 |
| FrankenPHP worker | **24.5** | **10** | 60 |

**Full-stack — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 16.4 | 64 | **53** |
| FrankenPHP classic | 17.0 | 69 | 56 |
| WarmPHP worker + nginx | 18.5 | 42 | 165 |
| WarmPHP prefork + nginx | 18.7 | 40 | 99 |
| FrankenPHP worker | **20.4** | **37** | 67 |


CakePHP has the highest observed full-stack throughput, and as an API it is level with Gluo. FrankenPHP
worker recorded 9 % more full-stack journeys/s than WarmPHP prefork, with 7 steps 2 ms apart (37
against 40), and used 32 MiB less container memory (67 against 99). With Symfony, this is prefork's worst memory
result against FPM among the shared-application builds.

### CodeIgniter

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

**API — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 18.6 | 42 | **47** |
| FrankenPHP classic | 18.8 | 53 | 50 |
| WarmPHP worker + nginx | 19.5 | 33 | 119 |
| WarmPHP prefork + nginx | 19.8 | **31** | 64 |
| FrankenPHP worker | **20.4** | 38 | 60 |

**Full-stack — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 11.6 | 142 | **63** |
| FrankenPHP classic | 11.4 | 157 | 68 |
| WarmPHP worker + nginx | 12.8 | 116 | 140 |
| WarmPHP prefork + nginx | **13.1** | **111** | 81 |
| FrankenPHP worker | **13.1** | 121 | 78 |


The smallest gain in this benchmark, as configured. Prefork and the plain worker have the fastest 7 steps (31–33 ms against 38 on
FrankenPHP as an API, 111–116 against 121 full-stack), and FrankenPHP's lead in journeys/s is its login
(3 % as an API, level full-stack). Most of its work happens on every request, and it
runs in `development`, as configured, with the debug toolbar writing a file per request. FPM with
OPcache is a sound choice here, unless the application is on `production` and measures otherwise.

### Laravel

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

Three ways to run it. FPM is the reference, "new app" builds an application per request, and "shared"
keeps one, with the resets of [`compat/laravel-shared.php`](https://github.com/byjg/warmphp/blob/master/compat/laravel-shared.php).

**API — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 16.7 | 62 | **66** |
| FrankenPHP classic | 17.5 | 65 | 70 |
| new app: WarmPHP worker + nginx | 13.0 | 114 | 135 |
| new app: WarmPHP prefork + nginx | 15.7 | 73 | 83 |
| new app: FrankenPHP worker | 18.5 | 54 | 106 |
| shared: WarmPHP worker + nginx | 20.3 | 24 | 213 |
| shared: WarmPHP prefork + nginx | 20.6 | 22 | 100 |
| shared: FrankenPHP worker | **22.4** | **21** | 104 |

**Full-stack — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 7.1 | 191 | **87** |
| FrankenPHP classic | 7.3 | 203 | 90 |
| new app: WarmPHP worker + nginx | 5.9 | 265 | 300 |
| new app: WarmPHP prefork + nginx | 6.8 | 205 | 171 |
| new app: FrankenPHP worker | 7.6 | 186 | 202 |
| shared: WarmPHP worker + nginx | 7.9 | **149** | 251 |
| shared: WarmPHP prefork + nginx | 7.9 | 150 | 130 |
| shared: FrankenPHP worker | **8.3** | 155 | 136 |


- **A new application per request gains little**: at best 11 % over FPM's journeys/s, with more memory;
  prefork is 4–6 % below FPM, and the plain worker 16–22 % below.
- **Shared cuts the API's 7 steps to a third** (62 → 21–24 ms), and its journeys/s go from 16.7 to 20.3–22.4;
  prefork is close to FrankenPHP on memory (100 against 104 MiB).
- **As a full application, the gain is small** (191 → 149–155 ms): the time goes to Inertia sending the
  whole table on every list, not to the boot, and the build is in `local`, with Inertia's DevTools
  recording each request.
- **The shared mode resets what the application in this benchmark needs**: session, authentication,
  array cache, queued cookies. It is a part of Octane: a real Laravel application should use Octane
  on FrankenPHP, or check [compatibility.md](compatibility.md) first.

## OPcache on a worker

Once booted, a worker has already compiled its code, so OPcache changes little with a shared
application: within 5 % in journeys/s, and mostly within 2 %. The exception is rebuilding the
application per request, as `compat/laravel-fresh.php` does, where it costs 10 to 16 % of the
journeys/s on prefork and FrankenPHP. FPM and FrankenPHP classic, which boot on every request, retain
about 29–61 % of their OPcache-on throughput when it is disabled.

| Group | Throughput (journeys/s ↑), OPcache on → off |
|---|---|
| Booting per request: what is left without OPcache | FPM 30–61 %, FrankenPHP classic 29–59 % |
| APIs and Gluo, shared application | Within 2 % |
| Full-stack, shared application | Within 5 %; beyond 2 %: CakePHP full-stack on prefork (18.7 → 18.2, −3 %), CakePHP full-stack on FrankenPHP (20.4 → 19.8, −3 %), CodeIgniter full-stack on the plain worker (12.8 → 12.4, −3 %), CodeIgniter full-stack on prefork (13.1 → 12.6, −4 %), CodeIgniter full-stack on FrankenPHP (13.1 → 12.5, −5 %) |
| Laravel, new application per request | Laravel API: prefork 15.7 → 13.7 (−13 %), FrankenPHP 18.5 → 15.7 (−15 %), the plain worker 13.0 → 13.8 (+6 %); Laravel full-stack: prefork 6.8 → 6.1 (−10 %), FrankenPHP 7.6 → 6.7 (−12 %), the plain worker 5.9 → 6.1 (+3 %) |

Initial startup is excluded through warm-up. Worker recycling during the measured workload is
included: `-max-requests 30` in the Laravel new-application builds, the only ones that set it. Keep
OPcache on in production **(judgment)**: a plain worker compiles the code again each time it is
replaced, and the other builds do not measure that.

## Memory, compared fairly

Memory is one `docker stats` reading at the end of a run, not a peak or a steady state. FPM, worker
and prefork carry nginx in their figure, and FrankenPHP does not. `worker_processes auto`
starts 12 processes on this machine, 11.2 MiB; with 4 it would be 4.6 MiB. An estimate,
subtracting the difference from the measured figures, as nginx was measured idle:

**Estimated container memory (MiB; lower is better), OPcache on, four PHP workers.**
These are adjusted estimates for four nginx processes, not measurements on a four-core machine.

| Build                      | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|----------------------------|----:|-------------------:|-------:|--------:|-----------:|
| Gluo                       | 33 | 43 | 92 | 44 | 49 |
| Symfony API                | 48 | 59 | 154 | 76 | 76 |
| CakePHP API                | 40 | 51 | 145 | 83 | 60 |
| CodeIgniter API            | 41 | 50 | 112 | 57 | 60 |
| Laravel API, shared        | 59 | 70 | 206 | 93 | 104 |
| Symfony full-stack         | 54 | 65 | 195 | 106 | 85 |
| CakePHP full-stack         | 46 | 56 | 158 | 93 | 67 |
| CodeIgniter full-stack     | 56 | 68 | 133 | 75 | 78 |
| Laravel full-stack, shared | 80 | 90 | 245 | 124 | 136 |

So FPM stays the lowest even in this estimate, and FrankenPHP classic, with no nginx to subtract,
is second. Between prefork and FrankenPHP the table is only
illustrative: it takes a run with `worker_processes 4` to name a winner. The per-process gap against FPM grows
with more workers, for all of them; the benchmark only ran 4.

## What this benchmark does not show

- **One machine, 4 clients and 4 PHP workers, short runs.** 100 journeys a run, 4 to 38 seconds,
  from four clients that each wait for a response before the next request. It does not show capacity,
  what happens above the workers' capacity, or with hundreds of connections, and one memory reading
  at the end of a run is not a steady state.
- **The frameworks are as configured**: CodeIgniter in `development`, Laravel in `local`, with
  Laravel's sweep of expired sessions on 2 % of the requests, as it ships. The benchmark turns that
  sweep off since these results ([why](benchmark.md#how-each-server-runs)): a later run measures a
  different Laravel workload.
- **These results predate stricter checks**: no plan per round to prove that no build or server is
  missing from every round, and a FrankenPHP image that can no longer be inspected (see
  [Results](benchmark.md#results)).
- **The runtime is not a neutral comparison**: FPM and the gateway run on Alpine's NTS PHP 8.5.13,
  FrankenPHP on Debian's ZTS 8.5.14. FrankenPHP's build is faster at bcrypt and
  md5, the other at a plain PHP loop: see [the CPU comparison](benchmark.md#how-each-server-runs).
  FrankenPHP classic shows the effect on this journey: its login is about 8 % faster than FPM's (6 %
  on full-stack CodeIgniter).
- **No crash, leak or long-running test.** `-max-requests`, a worker replacing after a fatal error and
  timeouts are covered by the gateway's tests, not measured under load. Nothing here ran for days.
- **Static files were not part of it**: the journey skips the SPA's pages, so nginx's and Caddy's
  speed with them is not measured.
