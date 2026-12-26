# Sizing, availability and recovery

This page summarises, for the whole suite, how big to make each application, what high
availability it supports, what to back up, and how to recover or roll back. Each product's own
page has the details:

- [CertAlert](cert-alert/availability-and-sizing.md)
- [Directory Services Portal](directory-services-portal/availability-and-sizing.md)
- [ReadyRoom](readyroom/availability-and-sizing.md)
- [RSA Operations Portal](rsa-operations-portal/availability-and-sizing.md)
- [syncd](syncd/availability-and-sizing.md)

## Sizing

!!! warning "Unbenchmarked"
    ENS has not load-tested any of the applications and publishes no capacity figures. In
    particular, CertAlert has not been tested with 100,000 certificates. The figures below are the
    Helm charts' defaults; the product pages explain what drives each application's size, which
    metrics to watch, and (for CertAlert) conservative starting points for a large directory.

| Product | Application (Helm default) | What makes it grow |
|---|---|---|
| CertAlert | request `250m` CPU, `768Mi`; limit `1536Mi` | Directory sweeps and revocation runs (time, and cached CRLs in memory); one database row per certificate; the audit trail |
| Directory Services Portal | API: request `250m`, `768Mi`; limit `1536Mi`. Web tier: request `50m`, `64Mi`; limit `256Mi` | Metric scans and analyses (up to `METRICS_MAX_ENTRIES`, 100,000 entries, per source) in the API's heap; the audit store on disk |
| ReadyRoom | request `250m`, `768Mi`; limit `1536Mi` | Workstation events, and the `check_in_out_records` table, kept for ever unless `application.retention.events-days` is set (see [ReadyRoom's configuration](readyroom/configuration.md)); the audit trail |
| RSA Operations Portal | Portal: request `250m`, `768Mi`; limit `1536Mi`. Connector: request `100m`, `512Mi`; limit `1Gi` | Calls to Authentication Manager, whose latency is usually AM's; the audit table |

With the charts' defaults the Java heap is 75% of the memory limit (`-XX:MaxRAMPercentage=75`; in
CertAlert from 0.0.9, 65%, leaving room for the G1 collector, metaspace and threads), so raising the
limit raises the heap. The product pages name the metrics to watch.

**syncd** is the one application with measured figures, from its own benchmarks on a 4 vCPU host:
the engine needs about 1.2 GiB of memory per million entities (twice that during the first full
load) and about 250 MB of disk per million, plus entity history. Its `syncd` service may use 80% of
the host's memory (`MemoryMax=80%`). On Kubernetes, from 0.10.0, the chart's engine requests the
memory it is limited to (4Gi by default), so a node without that much free leaves it pending, and
the console's limit is 1Gi. See [syncd's page](syncd/availability-and-sizing.md).

## High availability

**Every application can run as several replicas** (syncd's engine as an active/passive pair) behind one Service or load balancer, with
the Helm chart. Sessions, scheduled-job locks, single sign-on requests in progress and the license
state (installation id, license, revisions seen, and the latest time seen) are kept in the database, so any replica serves any
request, each scheduled job runs on one replica at a time, and a restart or rolling update signs
nobody out. Each product page lists exactly what is shared and what stays per replica.

| Product | Several replicas | What stays on one |
|---|---|---|
| CertAlert | `replicaCount` | Nothing that matters: per-replica caches, sign-in failure counts and collapsed audit events |
| Directory Services Portal | `api.replicaCount`, with a shared PostgreSQL (`DSP_DATABASE_URL`, `database.url` in the chart); without it the API stays one instance, as before. The web tier (`web.replicaCount`) is stateless | Background tasks run on the instance that started them (their progress is shared) |
| ReadyRoom | `replicaCount` | Per-replica caches and limits; two replicas also keep events flowing through an upgrade |
| RSA Operations Portal | `replicaCount` for the Portal | **The Connector runs as one replica** (the chart refuses more), and emergency access codes are shown only by the replica that made them, so the Portal needs session affinity |

With more than one replica each chart uses a RollingUpdate strategy (a new pod ready before an old
one goes) and a PodDisruptionBudget (`podDisruptionBudget.minAvailable`, default 1). The license
volume is ReadWriteOnce, so above one replica the chart needs it turned off (once the first start
of this release has copied the license state into the database) or ReadWriteMany; it refuses
otherwise. Run that first start with one replica. ReadyRoom's chart, from 0.0.13, mounts the volume
only while an earlier release's claim is there and not yet imported (`persistence.license.enabled`
`auto`), so a new installation starts without it. The Compose release package runs one instance
of each application. From CertAlert 0.0.9 and ReadyRoom 0.0.13 it also limits the application
container's memory, which the heap is sized from (before, it was sized from the whole host, next to
the database): CertAlert to 2 GB (`CERT_ALERT_MEMORY` in `.env`), ReadyRoom to
`READYROOM_MEM_LIMIT`, which `install.sh` sets to half the host's memory (`upgrade.sh` gives an
earlier release's `.env` the host's whole memory, so its heap stays as it was).

Also:

- **Automatic restart**: Docker's restart policy, systemd (the Directory Services Portal's native
  package), or Kubernetes probes and rescheduling.
- **Database high availability** is yours: run PostgreSQL (CertAlert, ReadyRoom, and the Directory
  Services Portal when it has a database) or MySQL (RSA Operations Portal) with your own
  replication or failover, and point the application at it.
- **Cold standby** remains an option for a site without Kubernetes: a second host with the same
  release installed and stopped, with backups copied to it. Never run it while the primary could
  still be running.
- **syncd** runs its engine as one instance, or from 0.4.0 as an **active/passive pair** on hosts or
  with the Helm chart (`engine.ha.enabled`). The pair shares a lease in PostgreSQL (the console's
  database works), a file, or from 0.5.0 a Kubernetes Lease; the standby keeps a warm copy of the
  store from incremental snapshots (every 60 s by default from 0.5.0) and takes over within the
  lease's TTL (15 s by default). From 0.5.0 `syncdctl ha` sets a pair up on two hosts, and queued
  password changes survive a failover. A single engine restarts on failure and resumes each
  source from its checkpoint.

## Backups and disaster recovery

| Product | What to back up | Backup tooling in the release |
|---|---|---|
| CertAlert | The PostgreSQL database; the license volume | None scheduled. `upgrade.sh` writes a database dump before it upgrades; otherwise use `pg_dump` or your database's backups |
| Directory Services Portal | The data directory (configuration, audit store, analysis results); the license directory. With a shared database (`DSP_DATABASE_URL`), that database instead: the configuration, the audit trail and the license state are in it | `./portal.sh backup` and `./portal.sh restore` (Docker package; the license volume and a shared database are not included: `pg_dump` the database). From 0.0.9 a backup is written whole or not at all, and a restore checks the archive before it stops or replaces anything. Native and Helm: `tar` or volume snapshots |
| ReadyRoom | The PostgreSQL database; the license volume | `./backup.sh` (database and license volume, kept 14 days) and `./restore.sh`. Helm: a backup CronJob, off by default (`backup.enabled`) |
| RSA Operations Portal | The MySQL database; the license volume; the AM trust store and the Connector's certificates | `util/backupdb.sh`. Helm: a backup CronJob, off by default (`backup.enabled`) |
| syncd | The engine store (`/var/lib/syncd/engine`), the console's PostgreSQL database, its master key (`/var/lib/syncd/console/master.key`) and `/etc/syncd` | `syncd backup --to <dir or s3://...>` of the running engine, on a schedule with `engine.backup`; `syncdctl backup` and `restore` (adds the console database and `/etc/syncd`); `syncdctl upgrade` takes one first. Helm: snapshot the engine's volume or run `syncd backup --to s3://...` in its pod, `pg_dump` the database and keep the `syncd-console` Secret |

For every product, also keep the settings (`.env` files, or your values file and the Secrets it
names), the release you installed (or the image digests and chart version), and the license file
you received. Directory data, and for the RSA Operations Portal everything in Authentication
Manager, are backed up by those systems, not by the applications.

**The installation id** is in the database (for the Directory Services Portal without a database,
in the license volume), next to the license, the revisions seen and, from CertAlert 0.0.4, the
Directory Services Portal 0.0.9, ReadyRoom 0.0.11 and the RSA Operations Portal 0.0.3, the latest
time the installation has seen (see [Licensing](licensing.md#the-clock)). Restore it with the
data, and a license bound to the installation keeps working. A restored backup carries an older
latest time, which the first license check simply brings forward. Before you start a restored or
standby host, check its clock: a clock far ahead is recorded, and has to be
[cleared](licensing.md#the-clock) afterwards. If it is lost, the application gets a new id: an unbound license
works again once you upload the file, but a bound license is refused, and ENS Solutions has to
re-bind or re-issue it.

**Recovering** follows the same order everywhere: install the **same release** that was running,
restore the settings and the license volume, restore the data, start, and check the license screen,
**Verify integrity** on the audit page, and a sign-in.

**The audit trail after a restore** ends at the backup. Events recorded afterwards reuse sequence
numbers your SIEM may already have from the lost period, so de-duplicate on `id`, never on `seq`,
and reset a pull-API collector's cursor to the restored trail's newest sequence number. Restore
the audit store whole: the events together with the record of the chain's head and of how far
retention deleted (the same database for CertAlert, ReadyRoom and the RSA Operations Portal; for
the Directory Services Portal without a database, the whole audit directory, its `audit-pruned`
file included). **Verify integrity** reports a trail whose start or end does not match that record
as broken. See [Audit logging](audit-logging.md#what-verify-integrity-checks).

## Rolling back an upgrade

No application undoes its own data changes on a downgrade, and an older release is not built to
run on data a newer one has written. Every rollback therefore means:

1. a backup taken **before** the upgrade. CertAlert's, the Directory Services Portal's, the RSA
   Operations Portal's and ReadyRoom's `upgrade.sh` write one, and so does syncd's `syncdctl upgrade`;
   with Helm and the native package, take it yourself. The Directory Services Portal's `upgrade.sh`
   does not back up a shared database (`DSP_DATABASE_URL`), which the new release may update as it
   starts: from 0.0.9 it warns, and asks before going on when run from a terminal. Run `pg_dump`
   first;
2. stopping the new release, restoring that backup, and starting the previous release (or
   `helm rollback`, which restores the previous manifests and values but never the data).

syncd automates step 2: `syncdctl upgrade` rolls back by itself when the new release is not
healthy, and `syncdctl rollback` goes back to the previous release later. It keeps the console's
database unless the newer release changed its schema; going back from 0.5.0 to 0.4.1 needs the
console database backup taken before the upgrade, which `syncdctl` takes. Going back from 0.10.0 to
0.9.4 needs the backup the upgrade took, the engine store's too: 0.10.0 can write history entries
that 0.9.4 cannot read, and its console schema is newer. 0.11.0 and 0.12.0 each change the console's
database schema too (from 66 to 75, and to 112), so going back from either needs that database from
before the upgrade; Helm takes no backup, so take it yourself. See
[syncd's install guide](syncd/install.md#rollback).

Anything recorded since the upgrade is lost from the application; forwarded audit events stay in
your SIEM. ENS has not tested these rollbacks as procedures: practise one on a test installation
before you rely on it.
