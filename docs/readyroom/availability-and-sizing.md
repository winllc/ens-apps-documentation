# Sizing, availability and recovery

This page covers how big to make ReadyRoom and its database, what high availability it supports,
how to recover it after losing a host or cluster, and how to go back to the previous release.
Backups themselves are in [Operations](operator-guide.md#backups).

## Sizing

!!! warning "Unbenchmarked starting points"
    ENS has not load-tested ReadyRoom and publishes no capacity figures. The figures below are the
    shipped defaults and the reasoning behind them, not measured capacities. Start with them, watch
    the signals named here, and adjust.

### What drives the size

| Driver | How the code handles it | Settings |
|---|---|---|
| Workstations | Every logon, lock, unlock and logoff is one request from the Windows client and one row in `check_in_out_records`. Logons bunch up at the start of the working day | |
| Database growth | `check_in_out_records` grows by one row per workstation event, and by default nothing is deleted: 5,000 users over 90 days make about 1.2 million rows. With `APPLICATION_RETENTION_EVENTSDAYS` set, older rows are summarised by month and deleted. The audit trail grows too, until `ENS_AUDIT_RETENTION_DAYS` removes old events | [Retention](operator-guide.md#retention), `APPLICATION_RETENTION_EVENTSDAYS`, `ENS_AUDIT_RETENTION_DAYS` |
| The directory | Users are cached (up to 150,000 by default, about 1 KB each), group trees and the org chart too (at most 5,000 entries each), all refreshed in the background; group memberships are cached for 300 s. LDAP connections are pooled, by default one for every request, job and, from 0.0.13, cache refresh thread (220), opened only when needed. From 0.0.13 the caches are refreshed on 4 threads of their own, with a queue of 1,000; a refresh the queue cannot take keeps the cached value until a later read, and exports read people from the directory 200 at a time instead of one by one. A group report takes each member's employee type, organization and location from their user record, which the directory refresh keeps, and reads the directory only for members without one | `application.cache-duration-*`, `application.ldap.user-cache-size`, `application.ldap.group-membership-cache-seconds`, `application.ldap.pool-max-size` |
| Scheduled jobs | Auto check-out every minute, absence alerts every 5 minutes with their emails sent by a job of their own every 30 seconds, the directory refresh hourly, and, when set, the retention purge daily (one day at a time, 500 people per transaction). They run on 16 threads, one for each job with room to spare, so a slow run of one does not delay another | `application.inactive-cron.*`, `application.send-absent-notification-cron.*`, `application.refresh-user-records-cron.*`, `application.retention.*`, `spring.task.scheduling.pool.size` |
| Audited actions | Every sign-in, status change, request, answer and administrative change stores an audit event in its own transaction. Before 0.0.6 each one also waited for the single audit chain head row, held until its transaction committed, so audited actions queued one behind another across all replicas, whatever the hardware. From 0.0.6 they are stored without that lock and added to the chain in batches by a background chainer, so they no longer queue | `ENS_AUDIT_CHAIN_MILLIS` |
| Database connections | One pool per replica, of at most `DB_POOL_SIZE` connections (20; it was 10 up to 0.0.10), shared by the request threads and the scheduled jobs. Requests release their connection when the service call ends (`open-in-view: false`). Keep the number of replicas times `DB_POOL_SIZE` under PostgreSQL's `max_connections` (100 by default): 4 replicas of 20 leave 20 connections for everything else. From 0.0.11 a connection gives up on an answer after `DB_SOCKET_TIMEOUT` (600 s), and PostgreSQL cancels a statement after `DB_STATEMENT_TIMEOUT` (570 s) and a lock wait after `DB_LOCK_TIMEOUT` (120 s), so a lost connection or a statement waiting on a lock cannot hold a connection, or a job's lock, indefinitely. From 0.0.13 a request waits at most `DB_POOL_TIMEOUT_MS` (5 s; 30 s before) for a free connection, and a Windows client event that cannot get one is answered `503` and sent again by the client. A change's webhook event is written on the change's own connection, so a check-in no longer takes a second connection when a webhook is configured | `DB_POOL_SIZE`, `DB_POOL_TIMEOUT_MS`, `DB_SOCKET_TIMEOUT`, `DB_STATEMENT_TIMEOUT`, `DB_LOCK_TIMEOUT` (Helm `database.poolSize`, `.poolTimeoutMs`, `.socketTimeout`, `.statementTimeout`, `.lockTimeout`); see [Configuration](configuration.md#database) |
| Who may see whom | For a viewer who is not an administrator, ReadyRoom works out whom they are responsible for from the directory (the groups they own, those groups' members, their direct reports). From 0.0.11 each replica keeps those answers for a minute, per viewer and per group, instead of reading them on every call. Delegates and groups' alternate managers, which ReadyRoom stores, are read on every call through the `pg_trgm` indexes where those exist | |

`db/perf/seed_volume.sql` and the manual `QueryPerformanceMeasurement` test in the source tree fill a
throwaway database with 5,000 users over 90 days and time the main queries. They are tools for
measuring on your own hardware; ENS has published no results from them.

### Starting figures

| Component | Shipped default | Notes |
|---|---|---|
| ReadyRoom memory | Helm: request `768Mi`, limit `1536Mi`. Release package, from 0.0.13: `READYROOM_MEM_LIMIT`, half the host's memory on a new installation (at least `1024m`). The heap is 75% of the limit (`-XX:MaxRAMPercentage=75.0`), with the G1 collector and a restart on an `OutOfMemoryError` from 0.0.13 | Up to 0.0.12 the release package set no limit. The Helm limit carried the load tests' 5,000 people. Keep `-XX:+UseG1GC` in your own `JAVA_OPTS`: below 2 CPUs or 1792 MiB the JVM otherwise picks its single-threaded collector, which spent 55 to 75% more time collecting in those tests |
| ReadyRoom CPU | Helm: request `250m`, no limit | |
| Embedded PostgreSQL (evaluation only) | request `100m` / `256Mi`, limit `1Gi`, `8Gi` volume | In production, size your PostgreSQL for `check_in_out_records`' growth |
| Backup PVC | `10Gi` (`backup.persistence.size`) | Holds `retentionDays` (14) of dumps |
| License volume | `100Mi` | Read only on the first start after upgrading from a release that kept the license in files |

How to adjust:

- **Heap.** Watch `jvm_memory_used_bytes{area="heap"}` (Prometheus, on the management port). If it
  nears the maximum, raise the memory limit (Helm `resources.limits.memory`; release package
  `READYROOM_MEM_LIMIT`).
- **Slow pages.** Turn on `application.diagnostics.request-metrics` to see SQL statements and LDAP
  operations per request, and check the directory's response times first: the LDAP timeouts are 5 s
  (connect) and 30 s (read).
- **Database connections.** Watch `hikaricp_connections_pending` and
  `hikaricp_connections_active` (Spring Boot's pool metrics). Requests waiting for a connection for
  long mean the pool is too small for the load: raise `DB_POOL_SIZE`, within PostgreSQL's
  `max_connections`, and the directory pool with it (see
  [Configuration → LDAP connection](configuration.md#ldap-connection)). From 0.0.13
  `ens_readyroom_database_busy_total` counts the Windows client's events turned away for it.
- **Database.** Watch its size, and set `APPLICATION_RETENTION_EVENTSDAYS` if it grows more than
  you want ([Retention](operator-guide.md#retention)).

## High availability

ReadyRoom can run as several replicas behind one Service, against one PostgreSQL database. A
rolling update then keeps one replica serving throughout, so the Windows client's events are not
lost during an upgrade. From 0.0.13 the client also sends an event again after a dropped
connection, a time-out or a `502`, `503` or `504`, but only for about a minute and a half, so a
rolling update is still what keeps events from being lost. For the suite-wide picture, see
[Sizing, availability and recovery](../availability-and-sizing.md).

**Shared through the database:**

| State | How |
|---|---|
| Browser sessions | Spring Session JDBC |
| Scheduled jobs | Each job (the directory sync, auto check-out, absence alerts and their emails, scheduled reports, webhook deliveries, the retention purge, audit retention and session clean-up) holds a lock (`shedlock`) while it runs, so it runs on one replica at a time. A replica that finds the lock held skips that run. A lock left by a replica that died lapses within the job's interval (two minutes at least). From 0.0.11 a lock is kept alive for at most 30 times that (an hour for the auto check-out), so a run that hangs on one replica no longer stops the job on all of them |
| Audit chain (from 0.0.6) | Every replica stores its audit events without a lock and runs a chainer that adds stored events to the hash chain. Chainers take turns on the chain head's row lock, which the database releases if a replica dies, so one replica's failure never holds up the others' events. Each event is chained once, whichever replica recorded it; its line goes to the stdout and audit file of the replica that chained it |
| Audit forwarding (Splunk, syslog) | Every replica runs a forwarder; each batch is delivered under a lock, so none goes out twice |
| License, installation id, revisions seen | The `ens_license_*` tables. An upload on one replica is in force on all within seconds |
| License mode changes | Each replica notices; the change is recorded once |
| Group cache evictions | **Evict** and **Evict All** on Settings drop the entries on the replica that served the page and record the eviction (table `cache_invalidations`, Flyway `V13`, rows kept a day); every other replica reads new ones every `application.cache-invalidation-poll-millis` (10 s) and drops the same entries |

**Rate limits** (from 0.0.3): a public API token's requests a minute,
`application.logoff.refused-per-minute` per client address and, from 0.0.11, failed password
sign-ins (`application.login.*`) are counted in the database (table
`rate_limit_windows`, Flyway `V11`), once for all replicas: with N replicas a token gets its rate, not
N times it, and the one request that goes over is audited once. Window times are the database's
clock. If the database cannot count for a moment, each replica counts in its own memory meanwhile (a
WARN at most once a minute) rather than refuse requests. Before 0.0.3 they were counted
in each replica's memory, so a token could make up to N times its rate, and an address get up to N
times as many refusals, before `429`.

**Per replica**, by design: the access-denial summaries (each replica collapses and records its
own), the count of a webhook's failed tries in a row (for its `WARN`), and the caches of directory
users and groups, revocation answers and CRLs, which are re-read on their own; an eviction made on
Settings reaches every replica (above), expiry does not need to. From 0.0.11 each replica also
keeps, for a minute, what the directory says about whom a viewer is responsible for (the groups
they own, a group's members, their direct reports), so such a change in the directory applies
everywhere within a minute; a delegate or a group's alternate manager set in ReadyRoom applies at
once on every replica.

**Helm.** Several replicas need the license volume off. From 0.0.13 a new installation has none
(`persistence.license.enabled: auto`, the default), and needs only `replicaCount`. An existing
installation drops it once the first start of a release that keeps the license in the database
(0.0.2 or later) has imported it:

```yaml
replicaCount: 2
persistence:
  license:
    imported: true      # an existing installation, once the import has happened
```

Up to 0.0.12, `enabled: false` was needed as well. With more than one replica the chart adds a
PodDisruptionBudget (`podDisruptionBudget.minAvailable`, 1) and prefers to put the replicas on
different nodes; the chart's README shows `topologySpreadConstraints` that spread them over zones
too. The strategy is `RollingUpdate` (`maxSurge` 1, `maxUnavailable` 0). Each pod leaves the Service
before it stops (`preStopSleepSeconds`, 10), then finishes requests (up to 30 s) and any running job
(up to 45 s), within `terminationGracePeriodSeconds` (100 from 0.0.13; 60 before, which could cut a
job off). While the
license is on a ReadWriteOnce volume, the chart refuses `replicaCount` above 1 and uses `Recreate`,
so an upgrade is a short outage. `audit.file.persistence` is refused with several replicas: forward
the audit trail to syslog or Splunk instead.

**Release package.** It runs one ReadyRoom container, as before, so an upgrade is a short outage.
From 0.0.13 the container is given 90 seconds to stop, so a running job finishes.

**Automatic restart and the database.** Docker restarts the container; Kubernetes restarts a pod
whose liveness probe fails and reschedules it if its node fails. Liveness checks ReadyRoom's own
state only, so a database or directory outage never restarts it. From 0.0.13 readiness does too,
so such an outage no longer takes every replica out of the Service at once: the Windows client gets
a `503` it sends again instead of *connection refused*. Alert on `/actuator/health/deep`, which
checks the database, the directory and the audit store. With the default `JAVA_OPTS` from 0.0.13,
an `OutOfMemoryError` ends the process, and the container restarts. Run PostgreSQL with your own
high-availability setup (with Helm, an external server).

**Outages and absence alerts.** Every replica updates a heartbeat in the database every 15 seconds,
from 0.0.11 on a thread of its own, so job threads that are all busy are not taken for an outage.
When the whole service was down for more than 45 seconds (with one replica, every upgrade), the gap
is recorded (`service_outage`), because check-ins sent during it were lost. Then:

- absence alerts about people whose check-in time plus grace fell after the outage began wait
  until `application.ha.outage-grace` (`APPLICATION_HA_OUTAGEGRACE`, `30m`; `0` turns this off)
  after its end, so their next logon or unlock can arrive first;
- a session last seen locked before the outage is checked out automatically that much later:
  `checkOutAfterMinutes` after the lock plus the time the service was down since, because its
  unlock may have been lost. A two-minute restart postpones it by two minutes. The postponement is
  at most `application.ha.max-check-out-postponement` (`APPLICATION_HA_MAXCHECKOUTPOSTPONEMENT`,
  `24h`; `0` turns it off). Up to 0.0.10 the whole `checkOutAfterMinutes` started again at the
  outage's end;
- locks made before a long outage are checked out on the first run after it, however long it
  lasted. Up to 0.0.10 a lock older than two days and the limit was never checked out.

With two replicas and rolling updates there is no such gap.

**What a workstation does while ReadyRoom is down.** The Windows client posts each event when it
happens; an event that fails is logged on the workstation (exit code 3) and is not recorded by the
server. From 0.0.11 that includes an event the server could not store (a database error, a lock
timeout), which it answers `500`; up to 0.0.10 such an event was answered `200` and the client
took it for accepted. From 0.0.13 the client sends an event again for about a minute and a half
when it got no answer, or a `502`, `503` or `504`, and the server answers a database it cannot use
for the moment with `503` rather than `500`, so an interruption shorter than that loses no logon,
lock or unlock (a logoff, sent by the SYSTEM task, is sent once); an event still not sent after
that is logged and dropped, as before. The client keeps no events to send
later. A logoff can still be recorded after an outage while its logon's session id is valid (7
days by default). See [Windows client](windows-client.md).

## Disaster recovery

### What to keep, and where

| Item | Holds | Back it up with |
|---|---|---|
| The PostgreSQL database | Attendance history and monthly summaries, statuses and status requests, roles, notes, delegates and group managers, notifications, the calendar, parse rules, the audit trail, sessions, and the license and **this installation's id** | `./backup.sh`, the Helm backup CronJob, or your database's backups ([Operations](operator-guide.md#backups)) |
| The license volume (`readyroom_ens-license`, or the license PVC) | The license state of a release that kept it in files, imported into the database on the first start after upgrading, and not read after that | `./backup.sh` (release package), or a PVC snapshot. Keep the `.lic` file you received as well |
| Settings | `.env`, `license/`, `tls/`, `kerberos/` (release package); your values file and the Secrets it names (Helm) | Your configuration management. They hold secrets |
| The release | The package you installed, or the image digests and chart version | Keep the download, or mirror the images |
| People and groups | The LDAP directory | The directory's own backups |

Your recovery point is your backup interval: check-ins and changes after the last backup are lost.
Audit events already forwarded to a SIEM are still there.

### Recovering on a new host (release package)

1. Unpack the **same release** as the one that was running and restore `.env`, `license/`, `tls/`
   and `kerberos/` into its directory.
2. Run `./install.sh` to load the images and start ReadyRoom on an empty database.
3. Restore the latest backup:
   `./restore.sh backups/readyroom-db-<stamp>.dump backups/readyroom-license-<stamp>.tar.gz`. It
   stops ReadyRoom, replaces the whole database schema and the license volume, and starts it again.
   The restore is one transaction: if it fails, or the dump is truncated, the database is unchanged
   and ReadyRoom stays stopped.
4. The installation id is in the database, so the restore keeps it. If no database backup
   survives, the installation has a new id:
    - an unbound license works again once you upload the `.lic` file on the license screen;
    - a bound license is refused by the new id. Note it on the license screen and ask ENS Solutions
      to re-bind or re-issue the license.
5. Check: `docker compose ps` shows it healthy; readiness is `UP`; the license screen shows the
   expected state and installation id; **Audit log → Verify integrity** reports the chain intact;
   sign in, and a test check-in from a workstation arrives.

With Helm: install the same chart version into the new cluster with your values and Secrets and
`replicaCount: 0`, restore the database into your PostgreSQL (the chart's `README.md` gives the
steps for a dump from the backup PVC: like `restore.sh`, they replace the whole `public` schema in
one transaction, run as the account that owns ReadyRoom's tables; the database holds the license and
the installation id), then set `replicaCount` back to what you ran.

### The audit trail after a restore

The trail and its chain head are restored together from the same dump, so the chain is intact, but
it ends at the backup. Events recorded afterwards continue from the restored sequence number,
reusing numbers your SIEM may already have from the lost period:

- de-duplicate on `id`, never on `seq`;
- a SIEM that pulls with the pull API remembers the last `seq` it read: reset its cursor to the
  restored trail's newest sequence number, or it skips new events until the numbers pass its old
  cursor;
- Splunk HEC and syslog outputs resume from the positions saved in the database and resend what
  followed them, which Splunk can de-duplicate on `id`.

## Rolling back an upgrade

Migrations are not undone, and `restore.sh` restores only into the same or a newer release. A
rollback therefore needs the backup taken before the upgrade, restored by the **older** release.
`restore.sh` replaces the whole `public` schema, so none of the newer release's tables survive the
restore. Earlier releases' `restore.sh` dropped only what the dump holds: rolled back to such a
release, the newer release's tables stay, and upgrading again stops at startup with "relation
already exists".
With the release package, `upgrade.sh` takes that backup with the older release's `backup.sh`, into
its `backups/` directory, unless it was run with `--no-backup`.

=== "Release package"

    ```bash
    cd readyroom-<new>
    docker compose stop app
    cd ../readyroom-<old>
    docker compose up -d                       # the old release's images and compose file
    ./restore.sh backups/readyroom-db-<stamp-before-upgrade>.dump
    ```

    The volumes are shared between the two directories, so the old release starts on the newer
    schema until `restore.sh` replaces it: if it refuses to start, run `restore.sh` first
    (it starts ReadyRoom when it is done). The old images must still be loaded (`docker image ls`).

=== "Helm"

    Scale the Deployment to 0, restore the pre-upgrade dump into your PostgreSQL with the steps in the
    chart's `README.md`, which replace the whole `public` schema, then
    `helm rollback readyroom <revision> -n readyroom`. `helm rollback` restores the previous
    manifests and values, not the database. The license PVC is kept.

!!! warning "Not tested by ENS"
    These rollback steps follow from how the releases are built, but ENS has not run them as a
    procedure. Practise a rollback on a test installation before you rely on it.

Check-ins and changes recorded since the upgrade are lost; forwarded audit events stay in your SIEM.
