---
sidebar_position: 3
sidebar_label: "Benchmark"
---

# Benchmark: PHP-FPM, WarmPHP and FrankenPHP

The same user journey, run on the builds of
[gluo-framework-comparison](https://github.com/byjg/gluo-framework-comparison), by five servers:

- **fpm**: nginx and PHP-FPM, which boots the application on every request.
- **frankenphp-classic**: FrankenPHP without its worker mode: like FPM, it runs the project's front
  controller on every request, without nginx.
- **worker**: nginx and WarmPHP, one booted PHP process per worker.
- **prefork**: the same with `-mode prefork`: one boot, forked into the workers.
- **frankenphp**: FrankenPHP's worker mode, without nginx.

There are two suites:

- **fullstack**: each framework the way it builds a whole application (server-rendered pages, or
  Inertia for Laravel), against Gluo.
- **api**: each framework as a JSON API in front of Gluo's SPA, the same contract as Gluo's API.
  This one compares like with like: the same endpoints, the same JSON, a JWT everywhere.

The conclusions, per server and per framework, are in [analysis.md](analysis.md).

## The projects

| Build                              | Framework                                       | How it runs in the worker                                                                                                                                       |
|------------------------------------|-------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `frameworks/fullstack/symfony-official` | Symfony 8.1, Doctrine, Twig, form login    | [`compat/symfony.php`](https://github.com/byjg/warmphp/blob/master/compat/symfony.php): one kernel                                                                                                       |
| `frameworks/fullstack/cakephp`     | CakePHP 5.4, Authentication plugin              | [`compat/cakephp.php`](https://github.com/byjg/warmphp/blob/master/compat/cakephp.php): one application, a new DI container per request                                                                  |
| `frameworks/fullstack/codeigniter` | CodeIgniter 4.7, Shield                         | [`compat/codeigniter.php`](https://github.com/byjg/warmphp/blob/master/compat/codeigniter.php): its own worker mode                                                                                      |
| `frameworks/fullstack/laravel`     | Laravel 13, Inertia (React), Fortify            | [`compat/laravel-fresh.php`](https://github.com/byjg/warmphp/blob/master/compat/laravel-fresh.php): a new application per request; [`compat/laravel-shared.php`](https://github.com/byjg/warmphp/blob/master/compat/laravel-shared.php): one application |
| `frameworks/gluo`                  | Gluo 7.0, JSON API with JWT, React SPA          | [`compat/gluo.php`](https://github.com/byjg/warmphp/blob/master/compat/gluo.php): one `ByJG\Gluo\Http\Application`                                                                                       |
| `frameworks/api/symfony`           | Symfony 8.1, Doctrine, lexik JWT                | `compat/symfony.php`                                                                                                                                            |
| `frameworks/api/cakephp`           | CakePHP 5.4, Authentication plugin (Jwt)        | `compat/cakephp.php`                                                                                                                                            |
| `frameworks/api/codeigniter`       | CodeIgniter 4.7, Shield JWT                     | `compat/codeigniter.php`                                                                                                                                        |
| `frameworks/api/laravel`           | Laravel 13, Passport (JWT access tokens)        | `compat/laravel-fresh.php` and `compat/laravel-shared.php`                                                                                                      |

The boot files are the same for both suites, and for FrankenPHP's worker mode: they only need the project's root.
[docs/compatibility.md](compatibility.md) explains each one. No application is changed for the
benchmark.

## The journey

Every iteration is one visitor, with a new browser (cookies, connections): log in as the seeded
admin, then a whole CRUD session. A journey counts if every response passes the benchmark's checks: the status, the redirect to the
expected page, a list with products; anything else is an error. After each run, outside the timed
work, the database is checked too: each edited product has one of the prices sent for it, every new
product is there with its price, and nothing else appeared. A failed check fails the run.
Each framework does every step the way it does it; no application is changed.

| # | Step     | fullstack                                                             | api (and Gluo)                     |
|---|----------|-----------------------------------------------------------------------|------------------------------------|
| 1 | page     | the login page                                                        | — (a static file of the SPA)       |
| 2 | login    | the login form, with its CSRF token, and the redirect it answers      | `POST /login`, returns a JWT       |
| 3 | list1    | the product list, page 1                                              | `GET /product?page=0&size=50`      |
| 4 | list2    | the product list, page 2                                              | `GET /product?page=1&size=50`      |
| 5 | get      | the edit page of a random product (1–100)                             | `GET /product/{id}`                |
| 6 | edit     | the edit form posted with a new price, and the redirect it answers    | `PUT /product/{id}`, a new price   |
| 7 | add      | the new-product form, posted, and the redirect it answers             | `POST /product`                    |
| 8 | relist1  | page 1 again                                                          | page 1 again                       |
| 9 | relist2  | page 2 again                                                          | page 2 again                       |

The pages are each framework's own:

| Build                  | list pages                               | edit page               | after a save |
|------------------------|------------------------------------------|-------------------------|--------------|
| Symfony                | `/product` (no paging: the whole table)  | `/product/{id}/edit`    | the list     |
| CakePHP                | `/products?page=1&limit=50`, `page=2`    | `/products/edit/{id}`   | `/`          |
| CodeIgniter            | `/products?page=1`, `?page=2`            | `/products/edit/{id}`   | the list     |
| Laravel                | `/products` (no paging: the whole table) | `/products/{id}/edit`   | the list     |
| every API, Gluo        | `/product?page=0&size=50`, `page=1`      | —                       | —            |

So in the full-stack suite, *edit* and *add* include a list page (the redirect), and *get* is an
HTML form: compare their steps with each other, not with the API's.

**The data.** Before each run (each build, server and OPcache setting), the build is reset with its
own commands (tables recreated, seeds run), then one SQL statement adds products 6 to 100: 100
products, ids from 1. The run stops if the count or the first id is wrong. Each journey adds one
product, so a run ends with about 205.

| Build       | Reset                                                                                              |
|-------------|----------------------------------------------------------------------------------------------------|
| Symfony     | `cache:clear --env=prod --no-debug`, `doctrine:schema:drop --force --full-database`, `doctrine:migrations:migrate`, `doctrine:fixtures:load` |
| CakePHP     | `migrations rollback -t 0`, `migrations migrate`, `seeds run -q -f`                                |
| CodeIgniter | `spark migrate:refresh --all -f`, `spark db:seed ProductSeeder`, and the files of `writable/debugbar` and `writable/session` |
| Laravel     | `artisan migrate:fresh --seed --force`, and `storage/inertia-devtools`                             |
| Gluo        | `gluo --env=dev migrate:reset`                                                                     |

Symfony's fixtures are loaded into a recreated schema, not with `--purge-with-truncate`: MySQL
commits on `TRUNCATE`, which breaks Doctrine's transaction.

**MySQL keeps its data on tmpfs, not on the disk.** `rounds.sh` adds a compose file of its own to
each build's, with a tmpfs on `/var/lib/mysql`; the projects are not changed. On the disk, MySQL
could cause fluctuation in the tests: every commit waits for an fsync, and how long depends on
whatever else the disk is doing at that moment. On this machine that added about 7 ms to each write,
and a write step was now and then up to 2.6 times slower in one round than in the others, enough
to move a build's journeys/s by 18 % between rounds. Gluo on FPM with OPcache, 6 runs on each,
alternated:

| MySQL data          | `edit`  | spread of `edit` | `get` (a read) | journeys/s | spread of journeys/s |
|---------------------|--------:|-----------------:|---------------:|-----------:|---------------------:|
| docker volume, disk | 9.9 ms  |             17 % |         2.1 ms |       18.7 |                1.9 % |
| tmpfs               | 2.8 ms  |            1.8 % |         2.1 ms |       21.1 |                0.4 % |

The benchmark compares PHP servers, not disks, so the database stays in memory; nothing needs to
survive, as every run resets the data. A deployment whose database writes to disk adds that time to
every write, whatever the PHP server.

Two development tools write a file per request, and they stay on, as the projects are configured;
only their folders are cleared. Inertia's DevTools matters most: on every request it rewrites an
index of all its entries, under a lock. With 11,000 entries that is 3.9 MB per request, and full-stack
Laravel ran three times slower, with results that changed by up to 221 % between rounds.

## How each server runs

**fpm**, **worker** and **prefork** run in one container of the same Docker image,
`byjg/php:8.5-fpm-nginx` (Alpine, PHP 8.5.13 NTS, nginx 1.30.7, its `php`, `php-fpm` and `nginx`), with the same
user, mounts and environment, **nginx in front** on `127.0.0.1:18811`, and **4 PHP processes**:

- **fpm**: `php-fpm` with `pm = static` and 4 children, on a Unix socket; nginx serves the
  project's public folder and falls back to its front controller (`try_files $uri /index.php?...`),
  as the image does with `NGINX_ROOT` and `PHP_CONTROLLER`: `public/index.php` (Symfony,
  CodeIgniter, Laravel), `webroot/index.php` (CakePHP), Gluo's `public/app.php`.
- **worker**: the gateway (built static, `CGO_ENABLED=0`) on `127.0.0.1:18812`, with `-workers 4`
  and the boot file of `compat/`; its workers are the image's `php`, as its child processes (the
  frames go through plain pipes). nginx proxies to it over HTTP/1.1 with keep-alive.
- **prefork**: the same with `-mode prefork`; the workers are forks of one booted master, and talk to
  the gateway over a Unix socket.

The nginx configuration is the same for the three except that `location`: the image's defaults
(worker processes, mime types), no access log, `client_max_body_size 1m` (the gateway's
`-max-body`). The image's start scripts are not used: they listen on port 80 as the image's user,
and here nginx and PHP run as the user that owns the projects (they write their caches), on the
host network (the databases are on `127.0.0.1`). So the benchmark writes the FPM pool and the nginx
configuration itself, with their temporary files in a folder of its own.

**frankenphp** runs in its own image, [`benchmark/frankenphp/Dockerfile`](https://github.com/byjg/warmphp/blob/master/benchmark/frankenphp/Dockerfile):
`dunglas/frankenphp:1-php8.5` (Debian; FrankenPHP 1.14.2, PHP 8.5.14 ZTS, Caddy 2.11.9) with the extensions the projects need, and a
Caddyfile of its own: 4 PHP threads, no admin API, no HTTPS, no compression. Caddy also serves the
static files, so nginx is not there. Its worker script is [`compat/frankenphp.php`](https://github.com/byjg/warmphp/blob/master/compat/frankenphp.php),
which runs the same boot files of `compat/`, with 4 workers.

**frankenphp-classic** is the same image and Caddyfile without the worker: `php_server` with the
project's front controller as its fallback (`try_files {path} /index.php`, `/app.php` for Gluo),
the files FPM runs. So it boots the application on every request, as FPM does, and its difference
from **frankenphp** is only the worker mode: the same PHP build, the same server, the same memory
reading without nginx.

**The two PHP builds are not equally fast**, which matters for the comparison. On this machine, in
the same CPU test, one process, without OPcache: the median of 15 `password_hash()` at bcrypt cost
12, and of 7 runs of 20 million integer additions and of a chain of 2 million `md5()`. All values
are elapsed milliseconds (ms); lower is better:

| PHP build | bcrypt, cost 12 (ms ↓) | Integer loop (ms ↓) | md5 (ms ↓) |
|---------------------------|----------------:|-------------:|----:|
| byjg (Alpine, NTS)        |        161 ms |       69 ms | 220 ms |
| FrankenPHP (Debian, ZTS)  |        147 ms |       72 ms | 205 ms |

So FrankenPHP's login is faster whatever the server does, in both its modes: about 8 % against
FPM's in this benchmark, 6 % on full-stack CodeIgniter, whose login does more than bcrypt
(frankenphp-classic against fpm, which do the same work).

The **memory** column is what `docker stats` shows for that container after the run (without the
page cache): nginx, and PHP-FPM or the gateway with its workers; or FrankenPHP alone, in both modes. nginx with
this configuration and nothing behind it takes 11.2 MiB on this machine, because it starts one
process per CPU (12); with 4 processes, 4.6 MiB.

4 clients run the journeys concurrently, after a warm-up of 5 % of the journeys. The runs of a
build go in a random order, so no server is always the first after the database starts.

OPcache on and off: `-d opcache.enable=0|1 -d opcache.enable_cli=0|1`. Xdebug is off
(`-d xdebug.mode=off`): the byjg image loads it, in `develop` mode.

Settings, given as environment variables (no file changed). Symfony's Dotenv only reads them from
`$_SERVER` and `$_ENV`: FPM keeps them (`clear_env = no`) and runs with `variables_order=EGPCS`;
the workers put the environment in `$_SERVER` themselves, as the CLI does. An API build runs with the settings of its full-stack sibling:

| Build       | Environment                                                                                                                                                        |
|-------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Symfony     | `APP_ENV=prod APP_DEBUG=0`                                                                                                                                         |
| CakePHP     | `DEBUG=false APP_FULL_BASE_URL=http://localhost:8084` (API: `:9083`; CakePHP requires it in production)                                                            |
| CodeIgniter | none: `development`, as the projects are configured                                                                                                                |
| Laravel     | `CACHE_STORE=array`, and for the full-stack build `DB_HOST=127.0.0.1 DB_PORT=3307` (its `.env` is Sail's); the array cache removes Fortify's limit of 5 logins per minute, which the database cache keeps across requests. `SESSION_LOTTERY=0`: see below                                                |
| Gluo        | `APP_ENV=dev`                                                                                                                                                      |

**Laravel's session sweep is off.** Full-stack Laravel
keeps its sessions in MySQL, and on 2 % of the requests it deletes the expired ones (its session
`lottery`). With four clients two of those deletes can deadlock, and the request that ran one fails
with a 500. A failed journey now stops the run, warm-up included, and this one stopped a smoke run.
The benchmark sets `SESSION_LOTTERY=0`, read by the project's `config/session.php` (whose default
stays 2 out of 100), so no request does that work: the Laravel rows do not include it. Results from
before this change ran with the sweep on, as Laravel ships, and are not the same workload.

Laravel with a new application per request runs with `-max-requests 30`: each application stays in
memory with its database connection (see [compatibility.md](compatibility.md)), and MySQL accepts
151 connections.

**Every build hashes passwords with bcrypt**: cost 12, except Symfony, whose `auto` hasher uses
cost 13 (twice the work). Gluo's users moved from unsalted SHA-1 to bcrypt in Gluo 7.0
(byjg/authuser), so its login is no longer cheaper than the others'.

## Results

The gateway's logs are on in every `worker` and `prefork` run: a record per request, with PHP's
metrics. They cost about 40 to 70 µs per request. On Gluo's journey, measured apart with 300 journeys
and the median of 5 rounds, with the logs on and off, journeys/s did not change, and the 7 steps
took 1.1 to 1.9 % longer, within the difference between rounds.

One build at a time, with only that build's database up, **no journey failed the checks**. What the
run recorded, written from the results and `benchmark/run-info.txt`:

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

Each row is the complete round selected by its median journeys/s across the three rounds;
its step times and memory are from that same round, not independent medians. The
`spread` column of [`benchmark/results.tsv`](https://github.com/byjg/warmphp/blob/master/benchmark/results.tsv) is `(maximum journeys/s − minimum journeys/s) / median journeys/s × 100`:
at most 2.7 %, and under 1 % at the median; earlier runs reached 4 %, so treat a difference under about 4 % as too close to call; three short rounds are not a significance test. Each round is also in `benchmark/results-round<n>.tsv`, and what the run ran on in [`benchmark/run-info.txt`](https://github.com/byjg/warmphp/blob/master/benchmark/run-info.txt).

**What these results check about themselves.** Each round has its plan, `plan-round<n>.tsv`, and
`median.py` found every planned run in every round, with no error. `run-info.txt` was written when the
run started and names each image, the FrankenPHP build by the hashes of its layers and of its
configuration; `rounds.sh` found them unchanged after every build. Laravel's session sweep was off.

AMD Ryzen 5 7640HS (6 cores, 12 CPUs), 30 GB, Linux 7.3, the `performance` governor for the run,
Docker, every build on MySQL 8.4 with its data on tmpfs (see [The data](#the-journey)). No other
container was running, a `pidstat` record of the run shows nothing else using the CPU, and the
machine-wide `cpu` column reads 32 to 36 % across the rounds. A journey's login is bcrypt, about half of it or more, so
the "7 steps" tables below show the frameworks and the servers better.

**The rounds agree.** All 102 rows differ by 3 % or less between rounds, 84 of them by 1 % or
less; the widest is the Laravel API with a new application per request, on prefork without OPcache,
2.7 %. The run before this one, with Laravel's session sweep on, had 3.5 % at the widest. Two earlier runs
of the same benchmark varied more, and showed why: with MySQL on the disk, single runs by up to 18 %
(see [The data](#the-journey)); and with something outside the benchmark taking about one CPU now
and then, the runs of those moments by up to 8 %, every step slower, while the machine-wide `cpu`
column read 43 % instead of 34 %.

### Reading the results

- **Throughput (journeys/s): higher is better.** One journey is the complete login and CRUD sequence,
  not one HTTP request. Throughput is the aggregate across four concurrent clients.
- **Post-login time (ms): lower is better.** The sum of the average client-observed times of the
  seven operations from `list1` to `relist2`; it excludes login and the login page.
- **Container memory (MiB): lower is better for the same workload.** One MiB is 1,048,576 bytes.
  This is the end-of-run reading for the whole container with four PHP workers, not memory per request
  or peak memory. PHP-FPM and WarmPHP include nginx; FrankenPHP serves HTTP itself.
- **↑ means higher is better; ↓ means lower is better.** Small differences may be noise; see the
  variation between rounds above. These measurements do not establish maximum server capacity.

### Journeys per second (higher is better)

**api**

**OPcache on — Throughput (journeys/s ↑); four PHP workers.**

| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|---|---:|---:|---:|---:|---:|
| Gluo | 20.4 | 21.7 | 22.5 | 22.7 | 24.9 |
| Symfony | 10.3 | 11.0 | 11.5 | 11.5 | 12.6 |
| CakePHP | 20.1 | 21.3 | 22.2 | 22.4 | 24.5 |
| CodeIgniter | 18.6 | 18.8 | 19.5 | 19.8 | 20.4 |
| Laravel, new app | 16.7 | 17.5 | 13.0 | 15.7 | 18.5 |
| Laravel, shared app | 16.7 | 17.5 | 20.3 | 20.6 | 22.4 |

**OPcache off — Throughput (journeys/s ↑); four PHP workers.**

| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|---|---:|---:|---:|---:|---:|
| Gluo | 12.4 | 12.9 | 22.6 | 22.6 | 24.8 |
| Symfony | 5.2 | 5.3 | 11.5 | 11.5 | 12.6 |
| CakePHP | 9.0 | 9.1 | 22.2 | 22.2 | 24.4 |
| CodeIgniter | 9.5 | 9.5 | 19.5 | 19.5 | 20.1 |
| Laravel, new app | 5.0 | 5.0 | 13.8 | 13.7 | 15.7 |
| Laravel, shared app | 5.0 | 5.0 | 20.2 | 20.3 | 22.1 |


**fullstack** (Gluo is the API above)

**OPcache on — Throughput (journeys/s ↑); four PHP workers.**

| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|---|---:|---:|---:|---:|---:|
| Symfony | 8.8 | 9.2 | 10.4 | 10.5 | 11.4 |
| CakePHP | 16.4 | 17.0 | 18.5 | 18.7 | 20.4 |
| CodeIgniter | 11.6 | 11.4 | 12.8 | 13.1 | 13.1 |
| Laravel, new app | 7.1 | 7.3 | 5.9 | 6.8 | 7.6 |
| Laravel, shared app | 7.1 | 7.3 | 7.9 | 7.9 | 8.3 |

**OPcache off — Throughput (journeys/s ↑); four PHP workers.**

| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|---|---:|---:|---:|---:|---:|
| Symfony | 3.4 | 3.5 | 10.3 | 10.4 | 11.2 |
| CakePHP | 6.1 | 6.1 | 18.2 | 18.2 | 19.8 |
| CodeIgniter | 5.5 | 5.4 | 12.4 | 12.6 | 12.5 |
| Laravel, new app | 2.6 | 2.7 | 6.1 | 6.1 | 6.7 |
| Laravel, shared app | 2.6 | 2.7 | 7.8 | 7.8 | 8.2 |


### The 7 steps after the login, ms (lower is better)

The combined latency of the seven operations after the login: the sum of the average time of list1
to relist2, as the client sees it, without bcrypt. It includes HTTP, the database, the response and,
in the full-stack suite, the redirects and the new-product form: 9 or 10 requests there, 7 in the API
suite.

**OPcache on — Post-login time (ms ↓); four PHP workers.**

| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|---|---:|---:|---:|---:|---:|
| Gluo | 24 | 26 | 7 | 7 | 6 |
| Symfony API | 43 | 47 | 13 | 12 | 11 |
| CakePHP API | 29 | 32 | 12 | 11 | 10 |
| CodeIgniter API | 42 | 53 | 33 | 31 | 38 |
| Laravel API, new app | 62 | 65 | 114 | 73 | 54 |
| Laravel API, shared | 62 | 65 | 24 | 22 | 21 |
| Symfony full-stack | 92 | 101 | 42 | 40 | 38 |
| CakePHP full-stack | 64 | 69 | 42 | 40 | 37 |
| CodeIgniter full-stack | 142 | 157 | 116 | 111 | 121 |
| Laravel full-stack, new app | 191 | 203 | 265 | 205 | 186 |
| Laravel full-stack, shared | 191 | 203 | 149 | 150 | 155 |

**OPcache off — Post-login time (ms ↓); four PHP workers.**

| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|---|---:|---:|---:|---:|---:|
| Gluo | 133 | 135 | 7 | 7 | 6 |
| Symfony API | 387 | 397 | 13 | 13 | 12 |
| CakePHP API | 245 | 253 | 12 | 12 | 11 |
| CodeIgniter API | 221 | 233 | 34 | 34 | 41 |
| Laravel API, new app | 552 | 559 | 102 | 98 | 85 |
| Laravel API, shared | 552 | 559 | 25 | 24 | 23 |
| Symfony full-stack | 666 | 678 | 44 | 43 | 42 |
| CakePHP full-stack | 393 | 401 | 45 | 45 | 42 |
| CodeIgniter full-stack | 437 | 456 | 123 | 121 | 133 |
| Laravel full-stack, new app | 912 | 923 | 259 | 257 | 231 |
| Laravel full-stack, shared | 912 | 923 | 155 | 156 | 159 |


### Memory, MiB (lower is better)

The whole container, with 4 PHP workers: one `docker stats` reading at the end of the run, not a
peak or a steady state. FPM, worker and prefork include nginx (11.2 MiB here);
FrankenPHP, in both modes, is alone.

**OPcache on — Container memory (MiB ↓); four PHP workers.**

| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|---|---:|---:|---:|---:|---:|
| Gluo | 39 | 43 | 98 | 51 | 49 |
| Symfony API | 55 | 59 | 161 | 82 | 76 |
| CakePHP API | 46 | 51 | 152 | 89 | 60 |
| CodeIgniter API | 47 | 50 | 119 | 64 | 60 |
| Laravel API, new app | 66 | 70 | 135 | 83 | 106 |
| Laravel API, shared | 66 | 70 | 213 | 100 | 104 |
| Symfony full-stack | 60 | 65 | 202 | 113 | 85 |
| CakePHP full-stack | 53 | 56 | 165 | 99 | 67 |
| CodeIgniter full-stack | 63 | 68 | 140 | 81 | 78 |
| Laravel full-stack, new app | 87 | 90 | 300 | 171 | 202 |
| Laravel full-stack, shared | 87 | 90 | 251 | 130 | 136 |

**OPcache off — Container memory (MiB ↓); four PHP workers.**

| Build | PHP-FPM + nginx | FrankenPHP classic | WarmPHP worker + nginx | WarmPHP prefork + nginx | FrankenPHP worker |
|---|---:|---:|---:|---:|---:|
| Gluo | 50 | 54 | 84 | 55 | 57 |
| Symfony API | 91 | 94 | 141 | 112 | 107 |
| CakePHP API | 71 | 73 | 133 | 101 | 77 |
| CodeIgniter API | 67 | 70 | 100 | 71 | 73 |
| Laravel API, new app | 129 | 133 | 105 | 66 | 178 |
| Laravel API, shared | 129 | 133 | 174 | 108 | 146 |
| Symfony full-stack | 99 | 103 | 178 | 145 | 126 |
| CakePHP full-stack | 76 | 80 | 143 | 111 | 89 |
| CodeIgniter full-stack | 86 | 86 | 125 | 95 | 98 |
| Laravel full-stack, new app | 160 | 166 | 267 | 231 | 294 |
| Laravel full-stack, shared | 160 | 166 | 212 | 142 | 183 |


Laravel with a new application per request is measured at whatever point `-max-requests 30` left it,
so its memory moves between rounds (105 to 168 MiB, API worker without OPcache; 240 to 300 MiB,
full-stack worker with OPcache).

### Selected step timings, OPcache on

WarmPHP prefork and FrankenPHP worker, four PHP workers. All times are means in milliseconds
(ms; lower is better). "page" is the login page; `—` means that step is not performed in the API suite.
`list1` and `list2` request product lists (50 products in the API; full-stack paging varies above).
The post-login total includes `list1`, `list2`, `get`, `edit`, `add`, **`relist1` and `relist2`**.
The two relist columns are omitted here, so the displayed individual steps do not sum to the total.
Login and the login page are excluded from that total.

| Build                      | Server     | page (ms ↓) | login (ms ↓) | list1 (ms ↓) | list2 (ms ↓) | get (ms ↓) | edit (ms ↓) | add (ms ↓) | Post-login total (ms ↓) |
|----------------------------|------------|-----:|-------:|------:|------:|----:|-----:|-----:|--------:|
| Gluo                       | WarmPHP prefork + nginx |    — |    169 |   1.1 |   1.0 | 0.6 |  1.1 |  0.8 |       7 |
|                            | FrankenPHP worker |    — |    155 |   1.0 |   0.9 | 0.5 |  1.0 |  0.7 |       6 |
| Symfony API                | WarmPHP prefork + nginx |    — |    335 |   2.0 |   1.7 | 1.2 |  1.7 |  1.5 |      12 |
|                            | FrankenPHP worker |    — |    306 |   1.9 |   1.6 | 1.0 |  1.6 |  1.3 |      11 |
| CakePHP API                | WarmPHP prefork + nginx |    — |    168 |   1.8 |   1.6 | 1.1 |  1.6 |  1.3 |      11 |
|                            | FrankenPHP worker |    — |    153 |   1.7 |   1.5 | 0.9 |  1.5 |  1.2 |      10 |
| CodeIgniter API            | WarmPHP prefork + nginx |    — |    171 |   4.4 |   4.4 | 4.2 |  4.7 |  4.5 |      31 |
|                            | FrankenPHP worker |    — |    158 |   5.6 |   5.5 | 5.2 |  5.9 |  5.6 |      38 |
| Laravel API, shared        | WarmPHP prefork + nginx |    — |    173 |   3.6 |   3.5 | 2.2 |  2.9 |  2.5 |      22 |
|                            | FrankenPHP worker |    — |    158 |   3.5 |   3.3 | 2.0 |  2.7 |  2.3 |      21 |
| Symfony full-stack         | WarmPHP prefork + nginx |  2.3 |    339 |   5.2 |   4.8 | 3.4 |  6.9 |  9.6 |      40 |
|                            | FrankenPHP worker |  2.3 |    310 |   4.8 |   4.7 | 3.5 |  6.7 |  9.4 |      38 |
| CakePHP full-stack         | WarmPHP prefork + nginx |  1.7 |    172 |   6.1 |   6.3 | 2.3 |  5.4 |  6.9 |      40 |
|                            | FrankenPHP worker |  1.4 |    157 |   5.8 |   6.1 | 2.1 |  5.0 |  6.3 |      37 |
| CodeIgniter full-stack     | WarmPHP prefork + nginx |  4.8 |    190 |  14.2 |  14.2 | 6.7 | 19.9 | 26.5 |     111 |
|                            | FrankenPHP worker |  5.9 |    178 |  15.3 |  15.2 | 7.8 | 22.0 | 29.9 |     121 |
| Laravel full-stack, shared | WarmPHP prefork + nginx |  7.2 |    349 |  20.2 |  21.2 | 7.8 | 29.5 | 29.0 |     150 |
|                            | FrankenPHP worker |  7.0 |    320 |  21.1 |  21.9 | 8.0 | 30.2 | 29.4 |     155 |

Every step of every run, with p50, p99 and the CPU, is in [`benchmark/results.tsv`](https://github.com/byjg/warmphp/blob/master/benchmark/results.tsv).
Here `p50` is the median journey duration and `p99` is the 99th-percentile duration, both in ms
(lower is better). With this benchmark's 100-sample calculation, `p99` is the slowest journey.
`cpu` and `steal` are machine-wide percentages used to spot interference, not server rankings.

## Screenshots

Taken after each build's run: the login page and the product list, with
the prices the journeys edited and the `Bench …` products they added. Each list keeps its own
order: Symfony and CakePHP by id, CodeIgniter and Gluo by name, Laravel newest first. The API
builds have none: they all serve Gluo's SPA, unchanged, so their pages look like Gluo's.

The pages are what each framework gives. Symfony's are `make:crud`'s templates, unstyled (the
sky-blue background is the AssetMapper recipe's `app.css`); CodeIgniter has no view generator, so
its two views are written by hand in plain HTML; CakePHP's `bake` templates come with its CSS;
Laravel's are the React starter kit's. The screenshots use the benchmark's settings: Symfony in
`prod`, CodeIgniter in `development`, which shows its debug toolbar button (bottom right).

| Build              | Login                                                             | Products                                                                |
|--------------------|-------------------------------------------------------------------|-------------------------------------------------------------------------|
| Symfony            | [login](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/fullstack-symfony-login.jpg)     | [products](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/fullstack-symfony-products.jpg)     |
| CakePHP            | [login](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/fullstack-cakephp-login.jpg)     | [products](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/fullstack-cakephp-products.jpg)     |
| CodeIgniter        | [login](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/fullstack-codeigniter-login.jpg) | [products](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/fullstack-codeigniter-products.jpg) |
| Laravel            | [login](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/fullstack-laravel-login.jpg)     | [products](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/fullstack-laravel-products.jpg)     |
| Gluo               | [login](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/gluo-login.jpg)                  | [products](https://github.com/byjg/warmphp/blob/master/benchmark/screenshots/gluo-products.jpg)                  |

## Reproducing

From fresh clones of both repositories, side by side (`COMPAT_DIR` points elsewhere). Each build
has its own MySQL in Docker, and the ports do not overlap.

**fullstack and Gluo** — migrated and seeded as [compatibility.md](compatibility.md#reproducing)
shows.

**api** — in `gluo-framework-comparison` (each guide in its `docs/api-*.md` has the details):

```bash
cd frameworks/api/laravel && composer install && cp .env.example .env && php artisan key:generate \
  && php artisan passport:keys && docker compose up -d --wait && php artisan migrate:fresh --seed && cd -
cd frameworks/api/symfony && composer install && php bin/console lexik:jwt:generate-keypair \
  && docker compose up -d --wait && php bin/console doctrine:migrations:migrate -n \
  && php bin/console doctrine:fixtures:load -n && cd -
cd frameworks/api/cakephp && composer install && docker compose up -d --wait \
  && bin/cake migrations migrate && bin/cake seeds run -q && cd -
cd frameworks/api/codeigniter && composer install && cp .env.example .env && docker compose up -d --wait \
  && php spark migrate --all && php spark db:seed ProductSeeder && cd -
```

Optionally, check each API against the contract of Gluo's SPA (it needs the API served, e.g.
`php artisan serve --port=9081`):

```bash
php frameworks/api/contract-test.php http://localhost:9081 http://localhost:7081
```

Then, from this repository:

```bash
benchmark/run.sh 3                                              # all of it, below: about 1 h 30
```

`run.sh` is what made these results, and the way to repeat them: it puts the CPU governor on
`performance` and back as it was, makes a smoke run of Gluo, runs `rounds.sh` with `BENCH_JOURNEYS`
(100) and `BENCH_CLIENTS` (4) recorded in `run-info.txt`, then writes `results.tsv` and every table of
these docs, and checks the prose. Only the number of rounds, `BENCH_JOURNEYS` and `BENCH_CLIENTS`
change it; a run of some builds is `rounds.sh`'s. Its steps, one by one:

```bash
BENCH_JOURNEYS=10 BENCH_ONLY=gluo make benchmark                # a smoke run of one build; its database must be up
BENCH_CLIENTS=4 BENCH_JOURNEYS=100 benchmark/rounds.sh 3        # the rounds
python3 benchmark/median.py                                     # benchmark/results.tsv, from the rounds
python3 benchmark/median.py --legacy                            # rounds from before the plans: a weaker check
python3 benchmark/gen.py                                        # the tables of these docs
python3 benchmark/gen.py --facts                                # the derived figures the prose quotes
python3 benchmark/gen.py --check                                # fails on a number of the prose that is in no table
```

`rounds.sh` erases the earlier rounds, builds the FrankenPHP image, records what the run starts from
in `benchmark/run-info.txt` (the machine and governor, each image by id and registry digest, the
FrankenPHP build by the hashes of its layers and of its configuration, the PHP and FrankenPHP
versions, the revisions of both repositories and a hash of every `composer.lock`), and stops if an
image is missing. Each round starts with its plan, `plan-round<n>.tsv`: the benchmark lists every run
it means to make, from its own list of targets, before any runs. Then, one build at a time, it starts
the build's database with its data on tmpfs, waits for it, runs the build, stops it (the data goes
with it), and checks that the images are still the ones recorded; each round's rows go to
`benchmark/results-round<n>.tsv`. `BENCH_ONLY`, `BENCH_SUITE` and `BENCH_SERVERS` select what runs, and
a build with nothing selected is skipped. It stops at the first failure: of a run (a failed warm-up
included), of Docker, of a database that does not answer, or an image that changed. `median.py`
refuses rounds that are not complete: an error in a run, rounds that differ, or a round that is not
its plan, so a run or a whole build that never wrote its rows is found. Rounds without plans it
refuses too, unless `--legacy`, for rounds from before the plans: then it checks only that each build has every
server it runs on with OPcache on and off, and says so. The images are checked after each build, not
while it runs: an image changed and put back within one build would not be seen, and the same layers
and configuration of the FrankenPHP build do not prove the same base image. `gen.py` writes every
numeric table of this page and of [analysis.md](analysis.md) (the nginx figures in it are measured
apart, and kept at its top); the prose around them is written by hand. `gen.py --check` first fails if
a generated table is not what the results give now, then on a number of the prose that is in none of
the generated values, the derived figures, the tables written by hand or a short list of constants.
It finds a stale number, not one in the wrong sentence. Run it on a quiet machine, and stop it from sleeping: the `cpu` and `steal`
columns help to spot a disturbed run, and a `pidstat -u -d -l 5` beside it shows what disturbed it.
These results ran with the CPU on the `performance` governor. `run.sh` sets it and puts it back;
`rounds.sh` does not change it, so a run of `rounds.sh` alone sets it by hand:

```bash
echo performance | sudo tee /sys/devices/system/cpu/cpufreq/policy*/scaling_governor
```

| Variable          | Default                              |                                                                                   |
|-------------------|--------------------------------------|-----------------------------------------------------------------------------------|
| `BENCH_JOURNEYS`  | 3000                                 | journeys per run                                                                  |
| `BENCH_CLIENTS`   | 4                                    | concurrent clients, and PHP processes on each server                              |
| `BENCH_SUITE`     |                                      | `fullstack` or `api`; Gluo runs in both                                           |
| `BENCH_ONLY`      |                                      | only the targets whose name contains it (`cakephp`, `api-laravel`...)             |
| `BENCH_SERVERS`   | `fpm,frankenphp-classic,worker,prefork,frankenphp` | the servers to run, comma separated                                 |
| `BENCH_PHP_INI`   | `xdebug.mode=off`                    | PHP settings for every server, space separated (`name=value`); the image loads Xdebug |
| `BENCH_IMAGE`     | `byjg/php:8.5-fpm-nginx`             | the image of FPM and the gateway: php, php-fpm and nginx                          |
| `BENCH_GATEWAY`   |                                      | a gateway binary already built (default: `go build`)                              |
| `COMPAT_DIR`      | `../gluo-framework-comparison`       | the comparison repository (the compatibility tests read it too)                   |

The benchmark sets two more for FrankenPHP's worker script (`compat/frankenphp.php`):
`WARMPHP_BOOT`, the boot file of `compat/` it runs, and `WARMPHP_MAX_REQUESTS`, the build's
`-max-requests` (it ends the script after that many requests, and FrankenPHP starts it again).

The benchmark resets the databases before every run (see [The data](#the-journey)): it erases what
they had. It writes to the projects' ignored folders and databases: sessions (Laravel's `sessions`
table, CodeIgniter's `writable/session`), Passport's tokens (`oauth_access_tokens`) and logs. It also
rewrites the tracked `config/Migrations/schema-dump-default.lock` of both CakePHP builds: restore it
with `git checkout` afterwards.
