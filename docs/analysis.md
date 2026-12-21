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
Differences under about 5 % are too close to call in these short runs, and some rows vary more.
See [measurement method and variation](benchmark.md#results).

## The short answer

In this four-worker CRUD benchmark, WarmPHP prefork improved median journey throughput by about 10 %
over FPM and reduced combined post-login latency by about 31 %, while using about 50 % more container
memory. After the login, its performance matched FrankenPHP's worker mode on the shared-application
workloads. These results do not establish production capacity or long-running reliability.

- **Is WarmPHP valid? With `-mode prefork`, yes, as a technical result.** In all 9
  shared-application builds, its seven post-login operations were at most 4 ms slower than FrankenPHP's
  combined time, and 10–11 ms faster on CodeIgniter's two builds. It beats FPM on whole journeys in
  9 of 11 builds, without touching the application or the PHP build. It is not proven in production.
- **Highest observed throughput**: FrankenPHP's worker mode, in 10 of 11 configurations; on
  full-stack CodeIgniter the plain worker is level with it (11.4 against 11.4) and prefork reads 11.3.
  Its lead over prefork goes from 1 % to 11 %, about 8 % at the median, and most of it is the login:
  its PHP build runs bcrypt about 9 % faster.
- **The speed is the worker mode, not FrankenPHP**: in its classic mode, which runs the front
  controller on every request, FrankenPHP is FPM's speed, ×1.04 FPM's journeys/s at the median, all of
  it from its faster login.
- **WarmPHP prefork improves on FPM in most tested builds**, while its shared-application
  throughput is close to WarmPHP worker. It runs the PHP you already have: a distribution's `php-cli` or any image. A PHP
  security fix arrives with your PHP packages, not with a server release; the gateway is a Go binary
  you keep up to date as well **(judgment)**. When memory decides, FPM is the second choice.
- **Least memory**: the two servers that boot on every request, FPM first: it reads 0–5 MiB less
  than FrankenPHP classic in all 11 builds, with nginx in its figure and not in classic's.
- **With `-mode worker`, the gateway is the fallback**: the same speed as pre-fork with a shared
  application, and ×1.7 to ×2.2 its memory. It is for a PHP without `pcntl`, or an application that
  does not survive a fork.
- **What decides most is not the server**: bcrypt is half or more of each journey, and a Laravel
  application with a new instance per request gives away the gain of any worker.

| | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|--------------------------------------------|-------:|-------:|-------:|-------:|-------:|
| Throughput ratio: server / FPM (↑) | 1.00× | ×1.04 (0.97–1.06) | ×1.10 (0.81–1.19) | ×1.10 (0.97–1.19) | ×1.17 (1.03–1.29) |
| Post-login speedup: FPM time / server time (↑) | 1.00× | ×0.94 (0.87–0.97) | ×1.45 (0.58–2.04) | ×1.46 (0.93–1.98) | ×1.53 (1.01–2.14) |
| Container memory ratio: server / FPM (↓) | 1.00× | ×1.05 (1.00–1.11) | ×3.07 (2.19–3.43) | ×1.50 (1.25–1.91) | ×1.31 (1.18–2.23) |
| Journeys that failed checks (count; lower is better) |      0 |      0 |      0 |      0 |      0 |
| Application changed                        |     no |     no |     no |     no |     no |
| One boot file per framework needed         |     no |     no |    yes |    yes |    yes |

Ratios are unitless: 1.00× is the FPM baseline. The first three rows give the median and min–max range
of the per-build ratios across 11 configurations, with OPcache on. This is a median across builds,
not a pooled throughput measurement. Each build uses the round selected by median throughput;
latency and memory come from that round. A 1.46× speedup means about 31 % less elapsed time
(`1 − 1/1.46`), while a 1.50× memory ratio means 50 % more memory.
The zero failures cover **30,600 journeys in total across all servers, OPcache settings and rounds**,
not 30,600 per server.

## Best observed results

These rankings describe this workload and its selected rounds. Near-ties are not established wins.
Throughout this table, "FrankenPHP" means worker mode unless explicitly marked classic; "prefork" means WarmPHP prefork.
Throughput is in journeys/s (higher is better); operation times are in ms and memory in MiB
(lower is better).

| Category                                    | Best observed configuration              | Measurements                                                                        |
|---------------------------------------------|------------------------------------------|--------------------------------------------------------------------------------|
| Most journeys/s                             | **CakePHP API on FrankenPHP**            | 21.9; Gluo 21.1; on prefork CakePHP 19.9, Gluo 19.6                            |
| Most journeys/s, FPM                        | **CakePHP API**                          | 18.3; Gluo 18.1, CodeIgniter API 16.3                                          |
| Highest full-stack throughput (journeys/s)                       | **CakePHP**                              | 18.5 on FrankenPHP, 17.1 on prefork, 15.0 on FPM                               |
| Lowest combined latency (7 steps)           | **Gluo**                                 | 23 ms on all three workers; CakePHP and Symfony APIs 28–35; with FPM, Gluo 38, CakePHP 47 |
| Pages of 50 products                        | **Gluo**                                 | 0.9–1.1 ms; CakePHP and Symfony 1.4–1.9                                        |
| Read one product                            | **Gluo**                                 | 0.4–0.6 ms; 0.9–1.1 for Symfony and CakePHP                                    |
| Writes (edit + add)                         | **Gluo**                                 | 18 ms; CakePHP 20, Laravel 23, Symfony 24, CodeIgniter 28 (the APIs, the best of prefork and FrankenPHP) |
| Least memory                                | **Gluo on FPM**                          | 39 MiB with nginx; 43 on FrankenPHP classic, 49 on FrankenPHP, 50 on prefork   |
| Highest FPM/classic throughput without OPcache                | **Gluo**, among the FPM and classic runs | 11.5 journeys/s, 148 ms on FPM; the other APIs 4.8–8.9, 249–567 ms             |
| Largest gain from staying booted            | **Laravel API, shared**                  | 80 → 39 ms on FrankenPHP (×2.1), 43 on prefork; Symfony API 68 → 32 on FrankenPHP (×2.1), 35 on prefork |
| Smallest gain                               | **CodeIgniter**                          | API 65 → 50 ms at best (prefork), full-stack 167 → 137; full-stack Laravel 239 → 191 |
| Lowest full-stack throughput                                     | **Laravel full-stack**                   | 6.6 journeys/s at best: it has no paging, so each list sends the whole table through Inertia |

CakePHP's API and Gluo are level at the top (21.9 against 21.1 on FrankenPHP, 19.9 against 19.6 on
prefork): CakePHP's login is faster (154 ms against 164 on FrankenPHP), and Gluo's 7 steps are faster
(23 ms against 28). Symfony comes last among the APIs in
journeys/s only because its hasher uses cost 13, twice the work: its 7 steps are in the top group.

## Each server

### PHP-FPM

**Strongest at: memory, and asking nothing.** One OPcache shared by all its children, and the
application freed after every request.

- **Measured, strong**: the least memory in all 11 builds, 39–91 MiB with nginx counted; with nginx
  at 4 processes, not this machine's 12, about 32–84 MiB. FrankenPHP classic, without nginx, reads
  0–5 MiB more. Steady: the slowest journey is 1.04–1.13 times the median journey duration (`p50`),
  with FrankenPHP classic (1.03–1.11) the narrowest of the five.
- **Measured, weak**: after FrankenPHP classic, the slowest 7 steps in 9 of 11 builds (the plain
  worker is slower with Laravel's new application per request), which is consistent with booting on
  every request: Gluo's 7 steps take 38 ms against 23, Symfony's API 68 against 32. Without OPcache
  its throughput falls to about 33–64 % of its OPcache-on value. FrankenPHP classic shows a similar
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

- **Measured, strong**: FPM's speed, ×1.04 its journeys/s at the median (0.97–1.06), all of it from
  its login, 7–11 % faster (its PHP build; 2–4 % on full-stack CodeIgniter and Laravel). Memory close
  to FPM's, 43–91 MiB, without nginx in it: 0–5 MiB more than FPM, 7–12 MiB more with nginx
  estimated at 4 processes. Steady: the slowest journey is 1.03–1.11 × p50, the narrowest of the five.
- **Measured, weak**: its 7 steps are slower than FPM's in every build, ×0.94 at the median
  (0.87–0.97): most on CodeIgniter (74 against 65 ms as an API, 184 against 167 full-stack) and
  full-stack Symfony (125 against 114); the cause was not measured. Without OPcache, throughput falls
  to about 32–61 % of its OPcache-on value.
- **The worker mode is FrankenPHP's gain**: on the same PHP build and server, the worker mode gives
  ×1.14 journeys/s at the median (1.07–1.24) and a post-login speedup of 1.75× (classic time / worker time; range 1.22–2.24), with a shared
  application, for ×1.20 the memory (1.15–1.49).
- **Pros (judgment)**: any application runs as on FPM, with no state crossing requests and no boot
  file. FrankenPHP's deployment: HTTPS, HTTP/2 and HTTP/3, one binary, no FastCGI.
- **Cons (judgment)**: FrankenPHP's, below: a ZTS PHP in its own image, and a PHP fix that comes
  when that is rebuilt; PHP inside the server process. And the boot is paid on every request, as on FPM.

**Use it** to move to FrankenPHP's deployment without changing how the application runs, or as the
step before its worker mode. **Avoid it** if you expect speed from it: it is FPM's.

### FrankenPHP, worker mode

**Strongest at: speed and simplicity of deployment.** A web server and PHP in one binary, with no
nginx and no extra hop.

- **Measured, strong**: the highest observed journeys/s in 10 of 11 builds, some of them
  near-ties (on full-stack CodeIgniter the plain worker is level, 11.4 against 11.4, with prefork at
  11.3; prefork is under 2 % behind on the CodeIgniter API and full-stack Laravel, shared), the best
  or level 7 steps in 8 of 11 (not CodeIgniter's two builds and full-stack Laravel, shared, where
  prefork is faster), and close to flat with OPcache off. Memory close to prefork's: Gluo 49 against
  50 MiB, with nginx not included, so it serves static files in that figure too.
- **Measured, weak**: Laravel with a new application per request costs more than twice FPM's memory
  (203 against 91 MiB, full-stack), the largest ratio of any build. Most of its lead is not the
  server: its PHP build takes about 9 % less time on bcrypt than the Alpine build the others use, and
  its login is faster in every build (164 against 179 ms on Gluo, against prefork), while its 7 steps
  are level with prefork's. Without nginx in its figure, its memory is not as low as it looks: an
  estimate with nginx at 4 processes puts prefork at 44 against its 49 on Gluo, 56 against 59 on
  CodeIgniter's API and 92 against 102 on Laravel's.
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

- **Measured, strong**: 10 % more journeys/s and 31 % less post-login time than FPM at the median across builds;
  the largest post-login reduction is about 50 %.
  The 7 steps are ahead of FrankenPHP on CodeIgniter's API (50 against 61), full-stack CodeIgniter
  (137 against 148) and full-stack Laravel, shared (191 against 195), level on Gluo (23) and
  full-stack Symfony (58), and 2–4 ms behind on the Symfony and CakePHP APIs, the shared Laravel API
  and full-stack CakePHP (7 to 10 requests, so under 0.5 ms each). It uses about 40–54 %
  less container memory than the plain worker (Gluo 99 → 50 MiB, Laravel API 213 → 99 MiB),
  with throughput within the observed noise for shared-application builds. With OPcache off and a shared application, its journeys/s stay within 2 % of OPcache on,
  and its memory stays near FPM's on some builds (Gluo 54 against 50 MiB).
- **Measured, weak**: behind FrankenPHP in journeys/s: under 2 % on CodeIgniter and full-stack
  Laravel, shared, 8–10 % on Gluo, the Symfony, CakePHP and shared Laravel APIs, and full-stack
  Symfony and CakePHP, and 7–12 % with Laravel's new application per request. Where its 7 steps are
  level, that gap is the login, FrankenPHP's faster bcrypt (179 against 164 ms on Gluo).
  More memory than FPM, ×1.25 to ×1.91, because the booted application's memory gets unshared as
  PHP's reference counts touch it. With a shared application, Symfony and CakePHP lose the most
  (CakePHP's API: 89 against 47 MiB).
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
- **Measured, weak**: the most memory in all 11 builds, ×2.19 to ×3.43 FPM's, since each worker
  keeps its own OPcache and application. The worst with Laravel's new application per request: 11.6
  journeys/s against 14.0 on prefork, and the slowest journey at 2.35 × p50, which fits every `-max-requests` being a cold boot.
- **Pros (judgment)**: needs no `pcntl`, so it is the mode for a PHP build without it. Boot-time
  connections are safe. There is no master to lose. It suits PHP run through another command, as
  `docker run`.
- **Cons (judgment)**: every replacement worker boots from zero, and all of the above on application
  state and on the boot file apply.

**Use it** only when pre-fork cannot be: no `pcntl`, or an application that does not survive a fork.
**Avoid it** in every other case.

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

↑ means higher is better; ↓ means lower is better. Bold marks the best observed value, including
near-ties within measurement noise. Post-login time covers seven operations and excludes login.
FrankenPHP classic, like FPM, boots on every request, and its rows are within a few percent of FPM's;
its memory is the lowest only because nginx is not in its figure.

### Gluo

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 18.1 | 38 | **39** |
| FrankenPHP classic | 19.1 | 40 | 43 |
| WarmPHP worker + nginx | 19.6 | **23** | 99 |
| WarmPHP prefork + nginx | 19.6 | **23** | 50 |
| FrankenPHP worker | **21.1** | **23** | 49 |

The fastest 7 steps and the least memory on every server; in journeys/s, CakePHP's API is level
(21.9 against 21.1), with a faster login. The workers' lead over FPM, 15 ms in 7 steps, is consistent with avoiding the repeated boot.
Prefork is level with FrankenPHP in those 7 steps (23 ms): the difference in journeys/s is the login.

### Symfony

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

**API — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 9.6 | 68 | **53** |
| FrankenPHP classic | 10.2 | 71 | 56 |
| WarmPHP worker + nginx | 10.8 | 33 | 155 |
| WarmPHP prefork + nginx | 10.8 | 35 | 79 |
| FrankenPHP worker | **11.8** | **32** | 69 |

**Full-stack — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 8.3 | 114 | **59** |
| FrankenPHP classic | 8.7 | 125 | 64 |
| WarmPHP worker + nginx | 9.9 | 60 | 200 |
| WarmPHP prefork + nginx | 10.0 | **58** | 112 |
| FrankenPHP worker | **10.8** | **58** | 83 |


One of the clearest gains from staying booted: about half the time on any worker. Its low journeys/s come from
bcrypt at cost 13, which hides this, and FrankenPHP's faster bcrypt shows most here: 11.8 journeys/s
against 10.8 on prefork as an API, with 7 steps 3 ms apart. Worst on FPM without OPcache after
Laravel: 414 ms in 7 steps, as an API.

### CakePHP

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

**API — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 18.3 | 47 | **47** |
| FrankenPHP classic | 19.2 | 50 | 50 |
| WarmPHP worker + nginx | 20.0 | 30 | 152 |
| WarmPHP prefork + nginx | 19.9 | 30 | 89 |
| FrankenPHP worker | **21.9** | **28** | 59 |

**Full-stack — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 15.0 | 85 | **53** |
| FrankenPHP classic | 15.7 | 88 | 54 |
| WarmPHP worker + nginx | 17.0 | 59 | 163 |
| WarmPHP prefork + nginx | 17.1 | 59 | 98 |
| FrankenPHP worker | **18.5** | **56** | 65 |


CakePHP has the highest observed API and full-stack throughput. FrankenPHP worker recorded
8.5 % more full-stack journeys/s than WarmPHP prefork, with 7 steps 3 ms apart (56 against 59), and
used 33 MiB less container memory (65 against 98). With Symfony, this is prefork's worst memory
result against FPM among the shared-application builds.

### CodeIgniter

OPcache on; four PHP workers. Memory is the end-of-run container reading, including nginx for
PHP-FPM and WarmPHP. Lower times and memory are better; higher throughput is better.

**API — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 16.3 | 65 | **47** |
| FrankenPHP classic | 17.0 | 74 | 50 |
| WarmPHP worker + nginx | 17.0 | 56 | 118 |
| WarmPHP prefork + nginx | 18.0 | **50** | 62 |
| FrankenPHP worker | **18.3** | 61 | 59 |

**Full-stack — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 10.4 | 167 | **64** |
| FrankenPHP classic | 10.1 | 184 | 66 |
| WarmPHP worker + nginx | **11.4** | 138 | 140 |
| WarmPHP prefork + nginx | 11.3 | **137** | 80 |
| FrankenPHP worker | **11.4** | 148 | 76 |


The smallest gain, and the workers are level in journeys/s; prefork has the fastest 7 steps (50 ms
against 61 on FrankenPHP as an API, 137 against 148 full-stack). Most of its work happens on every request, and it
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
| PHP-FPM + nginx | 14.4 | 80 | **65** |
| FrankenPHP classic | 15.0 | 82 | 69 |
| new app: WarmPHP worker + nginx | 11.6 | 137 | 224 |
| new app: WarmPHP prefork + nginx | 14.0 | 85 | 95 |
| new app: FrankenPHP worker | 15.6 | 71 | 107 |
| shared: WarmPHP worker + nginx | 17.0 | 42 | 213 |
| shared: WarmPHP prefork + nginx | 16.8 | 43 | 99 |
| shared: FrankenPHP worker | **18.3** | **39** | 102 |

**Full-stack — OPcache on, four PHP workers.**

| Server | Throughput (journeys/s ↑) | Post-login time (ms ↓) | Container memory (MiB ↓) |
|---|---:|---:|---:|
| PHP-FPM + nginx | 5.9 | 239 | **91** |
| FrankenPHP classic | 5.9 | 254 | **91** |
| new app: WarmPHP worker + nginx | 5.1 | 319 | 301 |
| new app: WarmPHP prefork + nginx | 5.7 | 256 | 172 |
| new app: FrankenPHP worker | 6.1 | 236 | 203 |
| shared: WarmPHP worker + nginx | 6.5 | 192 | 254 |
| shared: WarmPHP prefork + nginx | 6.5 | **191** | 132 |
| shared: FrankenPHP worker | **6.6** | 195 | 134 |


- **A new application per request gains little**: at best 8 % over FPM's journeys/s, with more memory;
  prefork is level with FPM, and the plain worker is slower.
- **Shared halves the API's 7 steps** (80 → 39–43 ms), and its journeys/s go from 14.4 to 16.8–18.3;
  prefork is close to FrankenPHP on memory (99 against 102 MiB).
- **As a full application, the gain is small** (239 → 191–195 ms): the time goes to Inertia sending the
  whole table on every list, not to the boot, and the build is in `local`, with Inertia's DevTools
  recording each request.
- **The shared mode resets what the application in this benchmark needs**: session, authentication,
  array cache, queued cookies. It is a part of Octane: a real Laravel application should use Octane
  on FrankenPHP, or check [compatibility.md](compatibility.md) first.

## OPcache on a worker

Once booted, a worker has already compiled its code, so OPcache changes little with a shared
application: within 4 % in journeys/s, and mostly within 2 %. The exception is rebuilding the
application per request, as `compat/laravel-fresh.php` does, where it costs 9 to 15 % of the
journeys/s on prefork and FrankenPHP. FPM and FrankenPHP classic, which boot on every request, retain
about 32–64 % of their OPcache-on throughput when it is disabled.

| Group                                | Throughput (journeys/s ↑), OPcache on → off                                                                   |
|--------------------------------------|------------------------------------------------------------------------------------------------|
| APIs and Gluo, shared application    | Within 2 %, except the CodeIgniter API on FrankenPHP (18.3 → 17.5, −4 %)                       |
| Full-stack, shared application       | Within 2 % on prefork; up to 4 % on the plain worker and FrankenPHP (CodeIgniter 11.4 → 10.9 and 11.4 → 11.0, CakePHP −3 %) |
| Laravel, new application per request | API: prefork 14.0 → 12.0 (−15 %), FrankenPHP 15.6 → 13.6 (−13 %); full-stack: 5.7 → 5.2, 6.1 → 5.5 (−9 %, −10 %). The plain worker reads 3–5 % more without it (11.6 → 12.2, 5.1 → 5.2) |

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
| Gluo                       | 32 | 43 | 92 | 44 | 49 |
| Symfony API                | 46 | 56 | 148 | 72 | 69 |
| CakePHP API                | 40 | 50 | 145 | 83 | 59 |
| CodeIgniter API            | 41 | 50 | 111 | 56 | 59 |
| Laravel API, shared        | 59 | 69 | 206 | 92 | 102 |
| Symfony full-stack         | 53 | 64 | 193 | 105 | 83 |
| CakePHP full-stack         | 47 | 54 | 157 | 92 | 65 |
| CodeIgniter full-stack     | 57 | 66 | 133 | 73 | 76 |
| Laravel full-stack, shared | 84 | 91 | 247 | 125 | 134 |

So FPM stays the lowest even in this estimate, and FrankenPHP classic, with no nginx to subtract,
is second. Between prefork and FrankenPHP the table is only
illustrative: it takes a run with `worker_processes 4` to name a winner. The per-process gap against FPM grows
with more workers, for all of them; the benchmark only ran 4.

## What this benchmark does not show

- **One machine, 4 clients and 4 PHP workers.** It does not show what happens above the workers'
  capacity, or with hundreds of connections.
- **The frameworks are as configured**: CodeIgniter in `development`, Laravel in `local`.
- **The runtime is not a neutral comparison**: FPM and the gateway run on Alpine's NTS PHP 8.5.13,
  FrankenPHP on Debian's ZTS 8.5.14. FrankenPHP's build is faster at bcrypt and
  md5, the other at a plain PHP loop: see [the CPU comparison](benchmark.md#how-each-server-runs).
  FrankenPHP classic shows the effect on this journey: its login is 7–11 % faster than FPM's (2–4 %
  on full-stack CodeIgniter and Laravel).
- **No crash, leak or long-running test.** `-max-requests`, a worker replacing after a fatal error and
  timeouts are covered by the gateway's tests, not measured under load. Nothing here ran for days.
- **Static files were not part of it**: the journey skips the SPA's pages, so nginx's and Caddy's
  speed with them is not measured.
