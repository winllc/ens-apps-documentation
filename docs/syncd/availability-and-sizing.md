# Sizing, availability and recovery

This page covers how big to make the syncd host or pod, what high availability syncd supports (one
engine, or from 0.4.0 an active/passive pair), how to back it up off the host and recover it after
losing the host or the cluster's volume, and how to go back to the previous release. The backup
commands themselves are in the [Operator guide](operator-guide.md#backups). For the suite-wide
picture, see [Sizing, availability and recovery](../availability-and-sizing.md).

It describes syncd 0.7.0 (tag `v0.7.0`, commit `6de2fa1`). For this page, 0.7.0 adds
governance: the console's database grows with the people and access it governs
([Sizing the console for governance](#sizing-the-console-for-governance)), the engine keeps the
grants the console sends in its store and the snapshots carry them, and a store that was replaced
(a takeover, a restore) has every grant sent again
([What happens on failover](#what-happens-on-failover),
[The console and the engines restored to different points](#the-console-and-the-engines-restored-to-different-points)).
The console's schema goes from 33 to 52, which a rollback to 0.6.1 restores
([Rolling back an upgrade](#rolling-back-an-upgrade)); the store's format stays 2. 0.5.5 changes how an
HA pair fences its writes and what a takeover means for Debezium sources
([High availability](#high-availability)), makes the engine's startup budget a Helm value and
documents growing its volume ([Sizing on Kubernetes](#sizing-on-kubernetes)), and changes the
console's schema (30 to 33), which a rollback to 0.5.4 restores
([Rolling back an upgrade](#rolling-back-an-upgrade)). 0.6.0 adds the `dsml` connector, whose
sequence number and waiting exports are kept in the store; 0.6.1 changes only the host installer.
Neither changes the store's format or the console's schema.

0.8.0, 0.8.1 (tag `v0.8.1`, commit `f102341`), 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`), 0.9.1
(tag `v0.9.1`, commit `7919791`), 0.9.2 (tag `v0.9.2`, commit `fb61cab`), 0.9.3 (tag `v0.9.3`,
commit `5379f8b`), 0.9.4 (tag `v0.9.4`, commit `d124a62`), 0.10.0 (tag `v0.10.0`, commit
`987581d`), 0.10.2 (tag `v0.10.2`, commit `021e3bd`), 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the
latest release published) and 0.12.0 (commit `aab2c74`, not yet tagged or published at the time of
writing, 26 December 2026) are noted where they change this page; it has not otherwise been read
through again. 0.8.1 fixes lock-ups
under load at governance's scale (a first projection pass that grew with the square of the people,
saves waiting on it): see [Sizing the console for governance](#sizing-the-console-for-governance).
0.9.0 adds the [master user record](master-user-record.md): the registry's calls, the identity
ledger and the first-load dry run have sizes of their own
([The master user record](#the-master-user-record)), and its store, still in format 2, gains data
0.8.1 cannot always read back ([Rolling back an upgrade](#rolling-back-an-upgrade)).
0.9.1 is noted in [The master user record](#the-master-user-record):
its notes measure the first load with release builds, it adds a rehearsal that runs beside
the engine, and from it a restart with an edited configuration file may run a full sync.
0.9.2 adds `syncd push` ([Starting figures](#starting-figures)) and stops a long pass once an HA
engine has lost its lease ([The active/passive pair](#the-activepassive-pair)). 0.9.3 carries the
thresholds' window across a restart but not across a takeover
([What happens on failover](#what-happens-on-failover)), and adds a correlation rebuild that asks
the registry again ([The master user record](#the-master-user-record)). 0.9.4 changes what the
passive engine of a pair does between snapshots and what a takeover waits for
([The active/passive pair](#the-activepassive-pair)), and cuts the engine's and the console's work
per record and per request; it published no new measurements. None of the three changes the
store's format (2) or the console's schema (62) ([Rolling back an upgrade](#rolling-back-an-upgrade)).
0.10.0 pins the store's filter and index blocks in the block cache, records a large group's
change in history by the values that went and came, and makes large groups, full syncs and
restarts faster, with measurements ([Starting figures](#starting-figures)); on Kubernetes the
engine requests the memory it is limited to and the console's limit is 1Gi
([Sizing on Kubernetes](#sizing-on-kubernetes)); the engine reports its disk space and the
store's health ([The memory limit](#the-memory-limit)); the store keeps format 2 but a rollback to 0.9.4
takes the upgrade's backup, and the console's schema goes from 62 to 66
([Rolling back an upgrade](#rolling-back-an-upgrade)).
0.10.2 changes nothing here. 0.11.0 carries the thresholds' window across a takeover and keeps a
list of the sources that need their data sent again
([What happens on failover](#what-happens-on-failover)), and adds
[recording for a replay](replay.md), which takes disk ([What drives the size](#what-drives-the-size)).
0.12.0 sends a pair's first copy file by file, repairs the `file` lease
([The active/passive pair](#the-activepassive-pair)), takes a failed backup again and reads a
large one back from S3 ([What to keep, and where](#what-to-keep-and-where)), gives a stopping
console 45 seconds, and says when the engine runs out of open files. The console's schema goes
from 66 to 75 in 0.11.0 and to 112 in 0.12.0; the store's format stays 2.

## Sizing

!!! note "Measured by the project's own benchmarks"
    Unlike the other ENS applications, syncd's figures below are measurements: its benchmark
    suite (`docs/phase1/BENCHMARKS.md` in the source repository) runs on a 4 vCPU VM, with every
    person present in two sources (an HR table and a directory). They are not load tests of your
    sources and targets: the speed of an LDAP target or a source database usually sets the pace of
    exports and reads. The 0.4.0 features (held changes, report mode, timers, snapshots) were not
    re-measured: their costs below come from how the code keeps them. The 0.5.0 figures (source
    lag during long operations, held changes, incremental snapshots) were measured with **debug
    builds** on a shared 4 vCPU VM, at 100,000 people or fewer; nothing of 0.5.0 was measured on
    the reference node, at a million people or in a release build. The store's migration to
    format 2, which 0.5.0 runs at its first start, took 1.4 s for 300,000 entities with one record
    each (release build, 4 vCPU); entities with many attributes take longer. 0.5.1 measured
    nothing new; the extra work of its first full sync (claiming `unique()` values) was not
    measured. 0.5.2 measured its faster joins in release builds on 4 vCPU, at 200,000 people and
    some at 1,000,000 (see [Joins and first reads](#joins-and-first-reads)); 0.5.4, 0.5.5, 0.6.0
    and 0.6.1 measured nothing new. 0.7.0 measured the console's governance layer at 10,000,
    100,000 and 1,000,000 people, against a stand-in engine, before the fixes made after the
    release's review (see [Sizing the console for governance](#sizing-the-console-for-governance));
    nothing of the engine's governance work (grants, inventories, SQL and REST targets) was
    measured. Start with these figures, watch the signals named here, and adjust.

### What drives the size

| Driver | How the code handles it | Settings |
|---|---|---|
| Entities and source records | Each entity and source record is held in the engine's in-memory hash and link index and its join index. Memory grows with them: about 1.2 GiB per million entities with two source records each | |
| The first full load | Builds the indexes and writes every entity: about twice the steady memory while it runs | |
| Store block cache | Caches the store's decompressed blocks. It matters little while the operating system's page cache holds the store, so leave RAM free for that rather than raising it. From 0.10.0 it is RocksDB's hyper clock cache, and the filter and index blocks of the store's files stay pinned in it and count in it: about 24 MiB per million entities (6 MiB at 200,000, 24 MiB at 1 million, two source records each). If they outgrow `cache_mb`, the cache holds them anyway and grows past it by the difference | `engine.cache_mb` (256; at most 32 768; takes effect when syncd restarts) |
| Store write buffers | Up to 256 MiB in all, whatever the number of views and publications. Flushed to disk as they fill, and on a clean stop | |
| Entity history | An entry per change, a few hundred bytes each: a full load writes one per entity, and a stream of changes one per changed entity. From 0.10.0 a multi-valued attribute that keeps more than 16 of its values (a large group's members) is recorded by the values that went and came, so one member added to a group of 100,000 is an entry of a few hundred bytes too (0.9.4 and older cannot read such an entry). From 0.4.0 each entity keeps a floor of entries past the age cut (see [Entity history](#entity-history)) | `engine.history.keep_days` (30; 0 records none), `keep_per_entity` (100), `min_per_entity` (10) |
| Held changes | One entry in the store per held entity and publication, replaced as the plan changes. From 0.5.0 they are kept in the store and only counted in memory: 40 MiB less at 475,000 held changes, with passes over such a publication 18 to 35 % slower (debug build). A change window that holds a day's changes, or a threshold that holds a mass change, holds one per changed entity | Change windows, thresholds, canaries (see [Change safety and lifecycle](change-safety.md)) |
| Report mode | Every change a publication in report mode would make is held as a would-do, in the store and in memory, as above. A report-mode publication over a view not yet in its target holds one per entity in scope: allow memory in proportion for a very large view | `mode: report` |
| Persisted timers | In the store, keyed by due time: one per entity with an effective date or a leaver stage ahead, and a few per publication. Their count is kept in memory, not the timers | |
| Data-quality failures | Per failing entity, the checks it fails with their messages, in memory and in the store | A view's `quality` checks |
| Publishing a configuration | Recomputes every entity a page at a time: a few hundred MiB more, not a copy of every entity | |
| Simulations | Run beside the engine on a copy of its store (hard links), with their own indexes and write buffers. Allow about 0.7 GiB per million entities, and about half the store's size on disk, while one runs. One runs at a time. From 0.11.0 one is refused, or stopped, when it would leave less than 1,024 MiB free where the store is | `SYNCD_DRY_RUN_MIN_FREE_MB` in the engine's environment |
| Recording for a replay (from 0.11.0) | Off unless configured. A journal in the store: about 280 bytes per change before compression for people with ten attributes, 268 MiB per million changes. Base copies under `<data_dir>/replay/bases/`: each shares the store's files until they are rewritten, so it costs little at first and at worst as much as the store; about six are kept with the defaults. Backups do not include them | `engine.replay`: `keep_days` (30), `base_every_hours` (168) |
| Backups | A store checkpoint (hard links, little disk) under the data directory while the archive is streamed; no temporary copy of the archive. CPU for the zstd compression | `engine.backup.every_secs` |
| HA snapshots | From 0.5.0 a snapshot is a store checkpoint with a manifest of its files (sizes and SHA-256). The active engine keeps the newest two under `<data_dir>/ha/snapshots/` as hard links to the store's files, so they take the space of the files the store has replaced since. The passive engine keeps the newest one it received, a full store beside its own. The first is sent whole (from 0.12.0 file by file, before as one archive); after it, only the files the passive engine lacks (11 KB instead of 431 KB in the end-to-end test at 3,000 people). Larger stores were not measured | `engine.ha.snapshot_every_secs` (60; 300 before 0.5.0) |
| HA password queue | From 0.5.0 the passive engine keeps a copy of the active one's password queue in `<data_dir>/ha/password-queue.replica`, sealed as in the store | `engine.ha.password_replication_wait_ms` (2000) |
| Grants (from 0.7.0) | Each grant the console sends is kept in the store, in column families of its own, with an index by when its state changed; the snapshots and backups carry them. Grants that ended are forgotten seven days after they ended, once the console has read that they did. The console sends them 500 to a call (the engine takes up to 2,000). Not measured on the engine | A publication's `grants` |
| Inventories (from 0.7.0) | For the console's entitlement catalog, the engine reads a publication's target a page at a time (its accounts, its groups, each group's members) and keeps nothing of it. How long it takes is the target's time to list everything; by default the console asks for each system once a day | A publication's `grants.inventory` |
| SQL and REST targets (from 0.7.0) | A publication to PostgreSQL or MySQL writes up to 50 entities per transaction, each behind a savepoint; SQL Server and the JDBC bridge commit each entity on its own. A REST target writes entities side by side, up to the connection's `max_concurrency` (2 by default), in order for each entity. The database or the service usually sets the pace. Not measured | The connection's `max_concurrency` (REST) |
| Unmanaged entries | From 0.5.0, after each scheduled drift check, a read-only paged search of the target for entries no publication exported, and of its privileged groups; the result is kept in the store. Not measured | A publication's `unmanaged` (`scheduled: false` turns it off) |
| Custom functions in WebAssembly | From 0.5.0, an interpreter (wasmi) runs a package's module: about 5.4 µs a call (release build). Each call is limited in fuel and each instance in memory | `engine.wasm_functions`: `fuel` (10,000,000), `memory_mb` (16) |
| The queue between sources and the engine | Up to 10 000 changes, each a whole record. A few tens of MiB for people; much more for sources that send large groups (thousands of members per entry) while the engine is busy | |
| Large deletes, dead letters, groups, renames | Read a page at a time: about 20 MiB for a full read that finds 400 000 records gone, a few MiB for 400 000 dead letters, a group of 400 000 members, or 800 000 references to a renamed entity | |
| CPU | Recompute and export planning run on every core, and from 0.5.2 the recompute of the entities a source's first read joins or projects too; matching records to entities, applying the results and commits run on one | `engine.shards` (0: one per core) |

### Starting figures

| Entities | Engine memory (steady) | Engine memory (initial load peak) | Store on disk |
|---|---|---|---|
| 1 million | about 1.1 GiB | about 2.3 GiB | about 0.25 GB, plus history |
| 3 million | about 3.4 GiB | about 6 GiB | about 0.8 GB, plus history |

Add, on the same host if they run there: the console (a small Rust server), PostgreSQL for the
console, nginx, and the JDBC bridge's JVM. Disk for `/var/lib/syncd/backups` must hold copies of
the engine store and the console's files: an upgrade refuses to start without room for one, and
the newest three are kept. An engine of an HA pair needs room for snapshots beside its store: on
the active one, the files the store replaced since the older of its two snapshots; on the passive
one, a whole store.

How long the long operations take, at a million entities on 4 vCPU (they grow linearly with the
store):

| Operation | Time |
|---|---|
| Full sync (recompute every entity) | about 9 s |
| Reconciliation | about 6 s |
| Reload that changed every entity (publishing a configuration) | about 2 minutes |
| Restart (rebuilding the indexes, in parallel) | about 20 s for 3 million entities |
| Streaming a change end to end | about 22 000 changes/s, p99 about 0.1 s, in the benchmark harness |

These times were measured with releases before 0.5.0; at 100,000 people with debug builds, 0.5.0
changed them little (a reconciliation 3.6 s before, 3.9 s after; a reload 27.4 s and 27.5 s).

**0.10.0's measurements** (its notes, from the audit's reports in the source repository's
`docs/audit/`), on the audit's 4-vCPU VM with release builds; a single figure is a median of
three runs, a range the lowest and highest:

- **200,000 people, 0.9.4 against 0.10.0:** full sync 192,187 → 244,240 entities/s; streaming
  end to end 31,370 → 36,459 changes/s; export planning 78,049 → 86,358. This workload has no
  groups, no console and no real targets.
- **A reopened store's full sync at 200,000** (as the daemon runs one after a restart or a
  reload): 39,546 → 49,772 entities/s when every entity changes, 73,624 → 116,007 when nothing
  does.
- **A group of 100,000 members:** a full plan 20.48 s → 0.109 to 0.124 s; one member added
  22,572 ms → 215.5 to 223.6 ms, then 141.4 to 146.7 ms with the join index moving only the
  keys that changed and history recording the values that went and came, with peak memory
  544–546 → 440–445 MiB. One member leaving a group of 400,000 that keeps manual members:
  0.31 to 0.35 s → 0.04 s.
- **A restart at 3 million people:** 10.17 to 10.48 s → 9.77 to 9.92 s, and 15.00 to 15.61 s of
  CPU rather than 16.05 to 16.89.

From 0.9.1 a restart of a single engine with an `engine.yaml` that computes
differently from the one it last ran with runs a full sync before the sources start, so such a
restart takes the restart's time and the full sync's (and the reconciliation that follows it).
Up to 0.9.0 a restart never recomputes. See
[Start, stop and status](operator-guide.md#start-stop-and-status).

From 0.9.2 `syncd push` writes every entry a publication exported, and that is still in scope,
to its target again as a whole entry, after reconciling the publication: it costs a
reconciliation plus one write per entry, so the target's pace sets its time, as for a first
export. It is for a target that lost its data, not a routine operation. No figure was published
for it.

While a full sync, reconciliation or reload runs, commands are refused. **From 0.5.0 source
changes no longer wait for it to end**: the engine takes them between the operation's pages.
During a reconciliation they are exported at once; while a full sync recomputes, they are
committed, and the reconciliation that follows exports them. Measured with debug builds on a
shared 4 vCPU VM at 100,000 people:

| Measurement | 0.4.1 | 0.5.0 |
|---|---|---|
| A change during back-to-back reconciliations, from the commit in PostgreSQL to the write in OpenLDAP | p50 2,393 ms, p99 4,963 ms | p50 20 ms, p99 56 ms |
| Source lag during a reload that changes every entity | 27.4 s (the reload's length) | p50 492 ms, p99 666 ms |

Still waiting for the operation to end (they aren't lost): a full read's deletes, the first export
after an initial load, drift checks, the release of held changes, `syncd approve`'s
reconciliation, dead-letter retries and write-back, and the end-of-pass pages for thresholds and
canaries. The figures at a million people on the reference node have not been measured.

### Joins and first reads

New in 0.5.2. A source's first full read (or the first after a view is added) matches each record
against the view's join index one at a time, on one core, and recomputes the entities it joins or
projects in batches, on every core (`engine.shards`). A record waits for the batch's recomputes,
and is matched alone, when they could change what it finds: a key it joins by arrives with them, it
joins by a computed attribute, or one of its candidates is among them. The result is the same as
one record at a time, which a property test checks. A transaction writes each entity once, at its
commit (a join and the recompute after it wrote it twice).

Measured on 4 vCPU at 200,000 people, before and after the change that brought each gain, with
release builds (`docs/phase1/BENCHMARKS.md`, "Several joining sources"):

| Measurement | Before | After |
|---|---|---|
| Initial load of the HR source (projecting) | 52,100 records/s | 61,600 records/s |
| Initial load of the directory (joining) | 41,600 records/s | 47,600 records/s |
| A join rule with a condition many people share (department and employee id) | 561 records/s | 51,200 records/s |
| A full read, with nothing changed, of 200,000 accounts that join by surname alone and wait for review | 17.2 s | 0.21 s |
| A directory that brings the mail address another source joins by | 53,400 records/s | 59,900 records/s |
| Reopening a store of 1,000,000 people (the join index rebuilt at start) | 1.64-1.70 s | 1.34-1.41 s |

- **A join rule starts from its rarest condition** and checks the others for those candidates
  only, so a condition many entities share (a department) costs no more than the rarest one.
- **A record waiting for review** is evaluated again at a full read only when the entities its
  keys find, or its source's joins, changed.
- **A joined record is checked against its entity again** only when its join rules read an
  attribute that changed.
- **The join index** keeps short keys (up to 24 bytes) and single entities inline: smaller, and
  rebuilt faster at start.
- **The later joins and the larger store gain most**: a third source joining by employee id
  gained 21% at 200,000 people and 32% at 1,000,000. A projection with almost nothing to recompute
  gains little, and can pay a few percent for the batch's bookkeeping.
- **What stays serial** is matching each record (reading its candidate, 1.5-3 µs a record at
  200,000), applying the recompute results, and the store's commit: about a quarter of a load.

On 4 vCPU a joining source loads at about 50,000-75,000 records a second, and one whose records
each find a few dozen people (accounts joining by surname alone) at about 12,000. If a first read
is much slower, see [The engine at work](troubleshooting.md#the-engine-at-work) in Troubleshooting.

**Rules that read other entities.** From 0.5.4, when only the key a rule found another entity by
changes (a group's `member`, for a rule computing each person's groups), only the entities of the
values gained or lost are evaluated again: one person added to a group of 10,000 evaluates that
person's rules, where 0.5.2 and older evaluated the rules of all 10,000 members. The groups are
also read for such a rule without their member lists. See
[Computing memberOf from groups](rules.md#computing-memberof-from-groups).

**Known limitation.** In one batch of changes, a record that moves because its own join keys
changed, and records that move because their entity's join attribute changed, are checked in
another order than one change at a time would check them: when both find the same entity, they can
end differently placed. This needs keys that change in the same batch, and was so in 0.5.1.

**From 0.9.0**, records waiting to join wait under the combinations of their join
rule's values, and one tried before with nothing changed for it is not correlated again: a hire
with a common employee type no longer wakes every waiting record of that type (2,000 hires against
4,000 waiting records of the same kind took 259 s, now 0.47 s, against 0.45 s with nothing
waiting; debug builds). A record waiting under a key that more than 256 waiting records share is
not woken when an entity gains that key, and is tried again at the next full read of its source,
which retries waiting records only when what their rules would find has changed.

### The master user record

New in 0.9.0. What the [master user record](master-user-record.md) adds to the
sizing, from its benches (debug builds on a shared 4 vCPU machine, unless said; the daemon was not
timed end to end against a registry). The first table is 0.9.0's, from **debug builds**: read
its times as an upper bound. The second is from 0.9.1's notes, measured with
**release builds**.

| Measure | Figure |
|---|---|
| First reads of two HR sources of 100,000 records each (`syncd-bench --master-record --people 100000`) | 19,000 to 21,000 (A) and 16,000 to 17,000 (B) records a second |
| Registry answers applied | Up to about 3,500 a second with bulk calls, where the engine's own work is the limit |
| An unchanged full read | About 70,000 records a second, with no registry call |
| A first load of 2 × 100,000 records, with the identity ledger | Estimated 67 s with bulk calls of 500 at `concurrency: 4`; 91 s with single calls at `concurrency: 4` and 73 s at 8; 267 s with single calls of 5 ms at `concurrency: 4` |
| The registry on SQL Server 2022, 100,000 rows | Single calls of 0.37 ms (2,680 a second at concurrency 1) to 1.04 ms (7,661 a second at 8); bulk calls of 500 at concurrency 4, 18.2 ms (109,933 requests a second) |
| Peak memory of the bench | 634 to 698 MiB (RSS) at 100,000 people a source, with the identity ledger and the registry's calls simulated |
| The identity ledger | Lowers the rate answers are applied at by 5 to 17 % (20,000 people); bringing it up for 100,000 existing identities takes about 6 s at start |
| Person scoring (release build, 100,000 people) | 0.14 ms a record; a page of 100 suggestions in 15 ms at p95 |

The same bench (`syncd-bench --master-record --people 100000`: the first load of two sources of
100,000 records, every record asked about, with the identity ledger) with **release builds**
on 4 vCPU, from 0.9.1's notes. The registry is a sleep in the bench, as before:

| Measure (release builds) | 0.9.0 | 0.9.1 |
|---|---|---|
| First load of 2 × 100,000, single calls, `concurrency: 4`, 0.74 ms a call | 78.5 s (2,593 answers a second) | 78.5 s (2,593 answers a second) |
| First load of 2 × 100,000, bulk calls of 500, `concurrency: 4`, 1.9 ms + 0.032 ms a record | 11.8 s (19,700 answers a second) | 11.6 s (19,800 answers a second) |
| First reads | About 160,000 records a second (A) and 125,000 (B) | The same |
| An unchanged full read | About 540,000 records a second | The same |
| Peak memory of the bench | About 700 MiB | The same |

So with single calls the hand-out is the limit in a release build too (about 2,600 answers a
second at `concurrency: 4`: 78.5 s, against the debug build's estimate of 91 s), while with
bulk calls a release build is several times faster than the debug-build estimate (11.6 s
against 67 s). What 0.9.1 adds per record is counters kept as records change: no status publication,
command or hand-out walks the records. A debug build of 0.9.1 is about 5% slower than 0.9.0's
on the same load.

- **The registry** is asked once per record, then again when the record's arguments change, and
  every `refresh_after` for known records; an unchanged full read asks nothing. Index what the
  procedures look up by. With single calls, a registry further away matters a lot (raise
  `concurrency` or give the resolver `bulk`); with bulk calls it hardly does. Each worker holds a
  connection to the registry: `concurrency` connections per resolver, plus half as many during a
  first-load dry run.
- **The first-load dry run** runs beside the engine and builds its own scratch store and indexes,
  as the engine does: it stops past 2,000,000 records by default (`--max-records`), needs 1,024 MiB
  free where its scratch store is (`--min-free-mb`), and keeps a 64 MiB cache. **The registry
  gets the first load's calls twice**, once for the dry run and once for the real load.
- **The rehearsal** (`syncd dry-run existing`, from 0.9.1) runs on a copy of the
  store: hard links in the data directory, an engine of its own with its indexes, and what it
  writes for every record the registry answers. With `--engine` it runs beside the running
  engine: allow in memory what a simulation takes, and on disk up to the store's size (it
  refuses to start without that free, and `--min-free-mb` beside it; twice the store's size
  when `--scratch-dir` is on another file system). It refuses above 2,000,000 staged records
  unless `--max-records` (`SYNCD_DRY_RUN_MAX_RECORDS` in the engine's environment, for
  `--engine`) says otherwise; on a host without the memory for a second engine, rehearse
  elsewhere against a restored backup. One runs at a time, and not beside a simulation or a
  first-load dry run. The registry gets the calls twice here too. **It has not been measured
  on a large store yet.**
- **The first start of 0.9.1** looks through the staged records of every source with a
  `resolve`, about 500 a turn between the engine's other work, and makes one registry call
  per record that has no answer for its current values: none where everything was asked, one
  per record of a source that was loaded before its `resolve` was added. Size the registry for
  it as for a first load.
- **A correlation rebuild** (`syncd correlation rebuild --view`, from 0.9.3) forgets the view's
  entities, joins and identity ledger, and the registry's answers for its sources, then runs a
  full sync with the sources stopped that correlates every record of the view again, a page at a
  time, and asks the registry anew about every record of those sources. Size it as a first load
  of the view: the registry gets the first load's calls again, and the rebuild ends once no
  record of the view waits for it. No figure was published for it.
- **The store** keeps each record's registry answers, the waiting reasons, the ledger (per key,
  its newest 500 events and 500 closed spans) and its event feed (pruned with
  `engine.history.keep_days`, 30 days without history), and, for a view with `most_recent`, the
  instant each value changed. No figure for their size on disk was published with 0.9.0.
- **The console** keeps proposals, CSVs of decisions (at most 1 MiB each), dismissals and
  escalation tickets, pruned after 30, 7 and 180 days by default.
- **The source mismatch report and the drift report** run in the engine, off its run loop, on a
  snapshot: at most two mismatch pages at once (5,000 entities a page) and one drift report at a
  time, which makes as many calls as a first read.

### Entity history

Entity history is usually the largest part of the store. The engine prunes it an hour after it
starts and every hour after that (`syncd history prune --now` does it at once):

1. entries older than `keep_days` go, except the newest `min_per_entity` of each entity, so an
   entity's story is never empty;
2. then each entity keeps at most its newest `keep_per_entity`;
3. an entity with an open held change or a dead letter keeps every entry, past both, until it
   clears. Before 0.4.1, `keep_per_entity` applied to those entities too.

```yaml
engine:
  history:
    keep_days: 30          # entries older than this are pruned; 0 records no history
    keep_per_entity: 100   # at most this many per entity, the newest
    min_per_entity: 10     # new in 0.4.0: the newest ones an entity keeps past the age cut
```

So the history holds at most `entities × keep_per_entity` entries, plus the whole history of
entities with a held change or a dead letter, and in a quiet directory about
`entities × min_per_entity`. Each entry is a few hundred bytes (the attributes that changed,
before and after; an export's operations). For a million people at 300 bytes an entry, that is
between 3 GB (the floor) and 30 GB (the cap, reached only with a hundred changes per person inside
`keep_days`).

!!! note "Upgrading from 0.3.0"
    Before 0.4.0 there was no floor: a person with no change for `keep_days` had no history left.
    The first prune after the upgrade keeps up to `min_per_entity` entries for every entity, so
    the store does not shrink as it did, and an entity with a held change or a dead letter keeps
    its whole history until that clears. Lower `min_per_entity` if the disk is tight.

What is kept shows in `syncd status` (`history: N entries, oldest ..., pruned ...`), the
console's engine page, and the metrics `syncd_history_entries`, `syncd_history_pruned_total`,
`syncd_history_oldest_timestamp_seconds` and `syncd_history_last_prune_timestamp_seconds`. See
also [History retention](reports-and-data-quality.md#history-retention).

### The memory limit

The `syncd` service may use 80% of the host's memory (`MemoryMax=80%` in its unit). Past that the
kernel stops syncd, and systemd starts it again from its last commit, rather than the whole host
stalling for memory. Cloud instances usually have no swap, so without a limit that stall can take
the host down. To change the limit, run `systemctl edit syncd` and set `MemoryMax=` under
`[Service]`. Don't remove it.

How to check and adjust:

- **Memory.** `process_resident_memory_bytes` against `syncd_memory_limit_bytes`; the shipped alert
  `SyncdMemoryNearLimit` fires above 90% for 10 minutes. Memory freed after a simulation is not all
  returned to the system. `syncd status` prints memory with its peak since the start, which shows
  how close the first load came to the limit.
- **Held changes and report mode.** `syncd_held_changes` and `syncd_shadow_planned` count what is
  held per publication. A very large count costs memory in proportion: switch a report-mode
  publication to `apply`, or approve or fix what is held.
- **CPU.** `rate(process_cpu_seconds_total[5m])` is the CPUs the engine uses. The console shows
  it live on the engines dashboard and the live metrics page, as a share of the CPUs the engine
  may use (its CPU affinity, capped by `CPUQuota` or a container's CPU limit); threads and open
  files are `process_threads` and `process_open_fds`. A full sync uses every core for its
  recompute; a CPU limit lengthens it.
- **Disk.** The size of `/var/lib/syncd/engine` as entities and history grow; lower
  `engine.history.keep_days` or `min_per_entity` if history dominates. From 0.10.0 the engine
  reports the free and total space of its file system (`syncd_data_dir_free_bytes`,
  `syncd_data_dir_size_bytes`) and the store's files and health (`syncd_store_*`), and the
  shipped rules alert at 15 % and 5 % free (`SyncdDiskSpaceLow`, `SyncdDiskSpaceCritical`), on a
  failed flush or compaction (`SyncdStoreBackgroundErrors`) and on writes RocksDB slows or stops
  (`SyncdStoreWritesSlowed`); see [Troubleshooting](troubleshooting.md).
- **Open files.** The engine keeps all of its store's files open, about 16 per gigabyte. At the
  limit it can write nothing more, and does not start again. The systemd unit sets 65536; a
  container has its runtime's limit, often 1024, which a store of more than about 40 GB outgrows:
  raise it on the nodes (`LimitNOFILE=` of the containerd or CRI-O service), since Kubernetes has
  no setting for it. From 0.12.0 the engine warns when it starts with a low limit, and
  `SyncdOpenFilesNearLimit` fires above 80 % (`process_open_fds` against `process_max_fds`).
- **A stuck run loop.** From 0.10.0 `syncd_loop_last_turn_timestamp_seconds` and the alert
  `SyncdLoopStalled`; `syncd_source_queue_events` against `syncd_source_queue_capacity` shows
  the sources' changes piling up behind it.
- **Long operations.** `syncd_engine_busy_seconds`; `SyncdEngineBusy` fires after an hour.
- **Sources keeping up.** `SyncdSourceStalled`, and for PostgreSQL sources the replication slot's
  retained WAL (`pg_replication_slots`), so the database's disk doesn't fill.

### Sizing the console for governance

New in 0.7.0. With [governance](governance.md) in use the console's database holds the people of
the identity view, every account, group and membership of the entitlement catalog, the campaigns'
items, requests, violations and their history, so it is no longer small. The source repository's
`docs/GOVERNANCE-BENCHMARKS.md` measures the console's share at three sizes: N people, each with one
account in one system and ten group memberships (groups of about 1,000 members), on a shared
4 vCPU VM (Intel Xeon, 2.1 GHz, 15.7 GiB) with PostgreSQL 16 on the same VM at its default
settings (`shared_buffers` 160 MB, `work_mem` 4 MB), release builds:

| Measure | 10,000 people | 100,000 people | 1,000,000 people |
|---|---|---|---|
| Projection (the first pass over the identity view) | 3.0 s | 29.5 s | 320 s (5.3 min) |
| Projection, nothing changed | 2.1 s | 21.1 s | 230 s (3.8 min) |
| Full inventory of one system (accounts, groups, every group's members) | 9.8 s | 110 s (1.8 min) | 1,990 s (33 min) |
| A manager campaign over all access (items) | 5.4 s (100,000) | 49.7 s (1,000,000) | 884 s (14.7 min) (10,000,000) |
| Policy scan of 50 policies, first (45,000 violations opened) | 15.9 s | 29.4 s | 67.9 s |
| Policy scan, again | 8.2 s | 31.3 s | 53.5 s |
| Grants, from the console's outbox to applied | 3,979 / s | 4,050 / s | 4,048 / s |
| A reviewer's page (100 items), 95th percentile | 3.0 ms | 3.7 ms | 4.3 ms |
| Access search (who holds a group), 95th percentile | 130 ms | 39 ms | 18 ms |
| **Console database size** | **0.23 GB** | **1.17 GB** | **10.1 GB** |

!!! warning "What these figures are, and are not"
    - **Measured before the fixes made after the release's review**, which changed how unchanged
      projections and inventories, campaign starts, dashboard counts and grant read-back read and
      write (commits `7aaafb9` for 10,000 and 100,000, `a940085` for 1,000,000). None has been
      measured again since; the release notes single out the 1,000,000-person figures.
    - **The engine is a stand-in** that answers from memory: the projection, inventory and grants
      are the console's and its database's share. A real engine reading Active Directory adds the
      directory's time to an inventory.
    - **Not on the reference hardware** (16 vCPU nodes with NVMe, the database on a host of its
      own), and not with PostgreSQL tuned for a database of 10 GB. The same build run twice on
      the shared VM differed by up to 15 % on the long measures.

Reading them:

- **Linear to 100,000 people; two steps grow faster at 1,000,000.** The inventory and the
  campaign grow about 18 times for ten times the people, writing tens of millions of rows into a
  database whose default `shared_buffers` holds little of its indexes. Until a tuned run says
  otherwise, plan at 1,000,000 people for a full inventory of about half an hour per system and a
  campaign over everyone's access of about a quarter of an hour, on hardware like this.
- **The pages people wait on do not slow down**: a reviewer's page stays under 5 ms and an access
  search under 40 ms from 100,000 people up.
- **Size PostgreSQL for the database**: about 1 to 1.2 GB per 100,000 people at ten memberships each,
  growing with the memberships, and from 1,000,000 people a server set up for 10 GB or more
  (shared buffers of a quarter of its memory, a larger `max_wal_size`), as the benchmark suggests
  and has not yet measured. Backups, and the `pg_dump` an upgrade takes, grow with it.
- **The console's own memory** with governance was not measured: the chart's
  `console.resources` (below) were set before governance.
- **0.8.1** fixes what kept the pages from loading at this scale: 0.8.0's first projection pass
  over many people grew with the square of the people (it did not end from a fresh start at
  100,000 people), and saves waited on it until every database connection was taken. With 0.8.1,
  on the same load test (100,000 people, a stand-in engine), the pages loaded in 1.2 to 2.1 s,
  Save answered in 30 ms and nothing waited for a lock; scope refresh of 50,000 members went from
  22.2 s to 73 ms, and at 100,000 joiners waiting a batch takes 212 ms. The console now waits at
  most 15 s for a database connection and answers `503` "busy" past it: a pool too small for the
  load shows as such answers rather than as pages that never load.

### Sizing on Kubernetes

The [Helm chart](install.md#install-with-helm) gives the engine's pod:

| Value | Default | Size it as |
|---|---|---|
| `engine.resources.limits.memory` | `4Gi` | The memory limit above: at least the initial-load peak, about 2.3 GiB per million entities, plus room for simulations. 4Gi covers about 1.5 million entities. From chart 0.10.0 `values.yaml` gives a table, about 1.2 GiB per million entities, twice that during the first load, plus `engine.cache_mb` and 256 MiB of write buffers: 3Gi for 1 million, 4Gi for 1.4 million, 8Gi for 3 million, 25Gi for 10 million. Too low a limit gets the engine killed during the first load, and again after each restart, since the load starts over |
| `engine.resources.requests` | 250m CPU, `4Gi` (from chart 0.10.0; `512Mi` before) | From chart 0.10.0 the memory request equals the limit, so the scheduler places the pod only where that memory is and it is not the first evicted. An upgrade from chart 0.9.4 may leave the engine pending on a node with less than 4Gi free: give it such a node, or set `requests.memory` lower, knowing it may then be evicted first under memory pressure. The chart sets no CPU limit: the engine then sizes its worker threads by the node's CPUs, not its request; on a large shared node set `engine.shards`, or a CPU limit in whole cores, which the engine then counts |
| `engine.persistence.size` | `10Gi` | The store and its history; the volume also holds the configuration file. Per million people about 250 MB of store and 3 GB (a quiet directory) to 30 GB (a busy one) of history, so 10Gi is for a quiet directory of up to about two million; from 0.10.0 the engine reports the space left (`syncd_data_dir_free_bytes`) and the shipped rules alert below 15 % and 5 % free. Allow about half the store's size again for a simulation's copy. For a pair, each engine has a volume of this size, and needs room for snapshots as well: about the store's size again on the passive one |
| `engine.startupProbe` | `periodSeconds: 5`, `failureThreshold: 120` | New in chart 0.5.5: how long the engine may take to start (10 minutes by default) before Kubernetes restarts it. The control API listens once the store is open, and after a release that changes the store's format, once it is migrated: raise `failureThreshold` for such an upgrade of a large store |
| `engine.minReadySeconds` | `0` | New in chart 0.5.5: how long a new engine pod must stay ready before it counts as available. A rollout of a pair moves on to the other pod only then |
| `console.resources` | 100m CPU, `128Mi` requested; `1Gi` limit (`512Mi` before chart 0.10.0) | Enough for the console alone without governance; with it, not measured (see [Sizing the console for governance](#sizing-the-console-for-governance)): watch the pod's memory against the limit. A governance import of the largest file accepted takes about 700 MiB above the console's idle size while it is read |
| `console.startupProbe` | `periodSeconds: 10`, `failureThreshold: 360` | New in chart 0.10.0: how long the console may take to start (an hour) before Kubernetes restarts it. It listens once its database is migrated. From chart 0.12.0 the registration Job waits as long, and 5 minutes more, so give `helm upgrade` `--timeout 70m`, and more when you raise this |
| `console.terminationGracePeriodSeconds` | `45` | New in chart 0.12.0: how long a stopping console may take (see [What else keeps syncd running](#what-else-keeps-syncd-running)) |

The memory limit acts as `MemoryMax` does on a host: past it the kernel stops the engine, and
Kubernetes restarts the pod from its last commit. The engine reports the limit as
`syncd_memory_limit_bytes`.

#### Growing the engine's volume

`engine.persistence.size` is the size of the claim the StatefulSet makes for each engine
(`data-syncd-engine-0`, and `data-syncd-engine-1` with `engine.ha`). Kubernetes does not let a
StatefulSet's volume claims change, so `helm upgrade` with another size is refused (`updates to
statefulset spec for fields other than ... are forbidden`). With a storage class that allows
expansion (`kubectl get storageclass <class> -o jsonpath='{.allowVolumeExpansion}'` prints
`true`):

1. Grow each claim:

    ```bash
    kubectl patch pvc -n syncd data-syncd-engine-0 -p '{"spec":{"resources":{"requests":{"storage":"50Gi"}}}}'
    ```

    (and `data-syncd-engine-1` for a pair). `kubectl get pvc -n syncd` shows the new capacity
    once the volume and its file system have grown; some drivers grow the file system only when
    the pod starts again (`kubectl delete pod -n syncd syncd-engine-0`).

2. Make the chart say the same, for the claims it makes later: delete the StatefulSet but not its
   pods, and upgrade with the new size, which makes it again and adopts them:

    ```bash
    kubectl delete statefulset -n syncd syncd-engine --cascade=orphan
    helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version <version> -n syncd \
      --reuse-values --set engine.persistence.size=50Gi
    ```

    `<version>` is the one installed (`helm list -n syncd`): without it Helm takes the newest
    chart, and upgrades syncd too.

Without volume expansion, the store moves to a new volume through a backup: back the engine up,
delete the StatefulSet and the engine's claims, run `helm upgrade` with the new size and the
installed `--version`, scale the engine to zero at once (`kubectl scale statefulset -n syncd
syncd-engine --replicas=0`), restore the backup into the new volume as [Backups on
Kubernetes](#backups-on-kubernetes) says, and scale it up again. The source repository's
KUBERNETES.md documents this from 0.5.5.

## High availability

syncd runs as **one engine**, on one host or in one pod, or from 0.4.0 as an **active/passive
pair** of two engines. There is no clustering beyond the pair: never run two engines against the
same sources and targets except as a pair, since each keeps its own store and both would export.

### The active/passive pair

Two engines with the same configuration share a **lease**. The one that holds it is the active
engine: it runs the sources and the exports. The other is passive:

- it serves its control API and its metrics, and its status says who is active;
- it runs no source and writes nothing to any target;
- it keeps a warm copy of the store: every `snapshot_every_secs` (60 from 0.5.0; 300 before) the
  active engine takes a consistent checkpoint of its store, with its key material and
  configuration file, and the passive engine pulls it over the control API (mutual TLS). From
  0.5.0 only the files it does not hold yet are sent, after the first. **From 0.12.0 the first
  copy, too, comes file by file**, in place of one archive of the whole store, once both engines
  run it: a passive engine of 0.11.0 still asks for the archive. A first copy that is cut off
  starts again at the next pull, and a snapshot that cannot be taken in file by file is asked for
  as one archive. From 0.9.4 the passive
  engine loads the CA and the secrets again only when a new snapshot arrives; before, it did so
  every five seconds, at the cost of two key derivations of 600,000 iterations each, and a KMS
  call when the passphrase is wrapped by one;
- from 0.5.0 it follows the active engine's password queue write by write between snapshots, and
  answers on the password ingest port, handing every call to the active engine. From 0.9.4 its
  copy of the queue moves its position only once a write is synced: before, an I/O error (a full
  disk) skipped changes for good;
- when the active engine stops renewing the lease, the lease expires after `ttl_secs` (15) and
  the passive engine takes over.

| Lease backend | Where | Expiry judged by | For |
|---|---|---|---|
| `postgres` | A row per pair in the table `syncd_lease`, taken and renewed in one statement that succeeds only for its holder or over an expired row. The console's database works (its migrations create the table); in another, the engine creates it if its role may | The database's clock | Production, on hosts and on Kubernetes |
| `file` | A file on a file system both hosts share, locked while it is read and written | The hosts' clocks: keep them in NTP sync | Tests and simple setups. Up to 0.11.0 a renewal held up by the file system could overwrite the lease of the engine that had taken over since, so that both took themselves for the active one; from 0.12.0 a late renewal does nothing. Not tested on a mount that hangs |
| `kubernetes` (new in 0.5.0) | A `coordination.k8s.io/v1` Lease object, written with the `resourceVersion` it read, so the API server refuses the second of two writes | Each engine's own clock: an engine takes the lease once the object has stood unchanged for its whole duration as it saw it, so the nodes' clocks need not agree. From 0.5.1 a clock NTP cannot step | Pairs on Kubernetes, so that they depend on nothing but the cluster's API. Tested in kind (the release's CI), not on a cloud cluster |

- **TTL.** `engine.ha.lease.ttl_secs`, 15 by default, at least 3. The holder renews every third
  of it. A failover takes at most the TTL, plus the new engine's reconciliation. An engine that
  starts to a free lease waits a third of the TTL before taking it, so a lone engine becomes
  active 5 seconds after it starts with the default. A shorter TTL
  fails over sooner but makes a short database or network blip enough to step the active engine
  down.
- **Snapshots.** `engine.ha.snapshot_every_secs`, 60 by default from 0.5.0 (300 before; a value
  that is set is kept), at least 10. The interval is the failover window (below): shorter means
  less to catch up after a takeover, and more flushes of the store. From 0.5.0 a snapshot costs
  what changed rather than the whole store, which is why the default came down. A snapshot that
  could not be received whole changes nothing: the passive engine keeps the one before.
- **Password changes.** From 0.5.0 a capture agent or a person changing their own password is
  answered once the passive engine has the change, or after `password_replication_wait_ms` (2000)
  when it does not answer; the change is accepted either way, counted in
  `syncd_ha_password_changes_unreplicated_total` when it has no second copy.
- **A standby.** `role: passive` makes an engine that never takes the lease and only follows.
- **Fencing.** Every export batch (from 0.5.1, again before every 64 exports) and every password
  delivery checks first that this engine holds the lease and that it is not within a second of
  expiring, measured from 0.5.1 on a clock NTP cannot step. An engine cut off from the lease
  stops writing before the other may take over, and steps down to passive when it finds the lease
  gone. From 0.5.5 a chunk of exports still being written when the lease reaches that margin is
  abandoned, not written on beside the engine taking over (a write the target had already taken
  stays, and the takeover's reconciliation finds it), and writing back a target's changes after
  an outage checks the fence before each write. A Kubernetes lease's version is stamped when the
  API server's answer arrives. From 0.9.2 a long pass (a push, a reconciliation, a full sync, a
  drift check) stops at its next page once the lease is lost: before, it went on, and its
  sources' turns acknowledged positions that the engine taking over then missed. From 0.9.4 the
  `file` lease's lock and `fsync` run off the engine's async workers, so the lease's timeout
  fires on a shared file system that hangs.
- **Member names.** Each engine needs its own (`engine.ha.member` or `SYNCD_HA_MEMBER`, the host
  name by default). From 0.5.1 two engines with the same name no longer both hold the lease: the
  second waits, with `LEASE ERROR` in its status.

Setup: on hosts, [An active/passive pair on hosts](install.md#an-activepassive-pair-on-hosts);
on Kubernetes, [An active/passive pair](install.md#an-active-passive-pair). Day-to-day running:
[High availability](operator-guide.md#high-availability) in the Operator guide.

### What happens on failover

1. The active engine stops renewing: it died, its host or its network went away, or it was cut off
   from the lease's database. A clean stop (`systemctl stop`, a pod deleted by a rollout or a
   drain) gives the lease up at once instead, and the passive engine takes it at its next try,
   within a third of the TTL; the stopped engine, restarted, waits that long before it would take
   a free lease, so it does not take it back.
2. The lease expires after `ttl_secs`, and the passive engine takes it (`this engine took the
   lease; taking over`). The console sends `ha.failover`.
3. It swaps the newest snapshot it received in for its own store, in steps a crash can interrupt
   and the next start finishes or undoes. From 0.5.0 it then applies the password queue it
   followed since that snapshot, before it delivers anything.
4. It reconciles every publication with its target, then starts the sources from the checkpoints
   in the snapshot (for a source whose first read is a full one, the reconciliation follows that
   read). From 0.5.1 this happens after a promotion or a restart only, not again at a reload. If
   the store cannot be released for the swap within 30 seconds, the engine exits, and its restart
   swaps the snapshot in. From 0.9.4 a takeover no longer waits for a snapshot pull in flight to
   finish first.
5. The old engine, when it comes back, finds the lease held and starts passive. From 0.5.1 an
   engine that crashed while active and restarts at once waits for its own lease to expire before
   it competes again.

**The failover window.** Changes the old active engine exported after its last snapshot are found
again:

- the sources resume from the snapshot's checkpoints and read again what came since: a syncrepl
  cookie, a change-log number, a binlog position, a resume token, a CSV file;
- a PostgreSQL logical replication stream cannot go back past what its slot confirmed, so after a
  takeover it reads its tables in full first (the slot stays; unchanged rows cost nothing);
- **Debezium sources are the exception:** Debezium keeps its own position and moves on once an
  engine answered, so what the old engine took in after its last snapshot is not sent again.
  After a takeover, have Debezium send the tables again with an incremental snapshot (an
  `execute-snapshot` signal through its signal table); the engine skips what it already has.
  **From 0.11.0** the engine keeps each such source as `recovery required` in `syncd status` and
  on the console's engine page, across restarts, and holds what the thresholds judge for the
  views it feeds, until somebody says that it was sent again: `sudo syncd approve "recovery
  <connector>/<object>"`, or **Mark recovered**. A restore from a backup does the same. From
  0.12.0 the metric `syncd_source_recovery_required` tells of it. From
  0.5.5 the engine that takes over logs a warning naming those sources (`taking the pair over:
  changes the other engine took from Debezium after its last snapshot are not sent again; ...`);
- a `dsml` target (from 0.6.0) numbers its files from the snapshot's sequence number, so its next
  files carry numbers the far side has already read past: start a new generation of file names
  and send a snapshot, as [When the connected side's numbers go back](air-gap.md#when-the-connected-sides-numbers-go-back)
  says;
- the reconciliation finds what is already in the targets: an LDAP entry already there is updated
  in place, a SCIM or Entra ID resource is adopted;
- grants from the console (from 0.7.0) are in the store, so the snapshot carries those the old
  engine took before it, and the new active engine applies them, exported or not. One taken
  after the last snapshot is not in it: the engine that took over starts with a new store
  generation, and the console, seeing it at its next read of the grants' states, sends it every
  grant again (the engine takes those it holds as no change). Nothing needs doing by hand. The
  first is tested end to end (`tests/e2e/ha-backup.sh`), the second in the console's integration
  tests.

**Thresholds after a takeover.** From 0.9.3 an engine that restarts carries on with the
deletion, modification and add thresholds' window of its last run, if it changed less than an
hour before, so a mass change streamed across a restart is judged whole. **From 0.11.0 so does an
engine that takes a pair over**, with the other engine's window from the snapshot (its log:
`thresholds: carrying on with the last run's window`, with `takeover=true`); the age is measured
without comparing the two hosts' clocks. Where the window is not known (a snapshot from before
0.9.3, or a view fed by a Debezium source that needs its data sent again), what a threshold judges
is held until `sudo syncd approve "publication <name>"` or until the sources go quiet. An engine
of 0.10.2 or older that takes over drops the counts and starts from zero, so a mass change
streamed across the takeover is judged in two parts.

**A target that is down.** From 0.12.0 a SCIM or Entra ID target that does not answer when an
engine starts or takes over is reported `UNREACHABLE` (`SyncdTargetDown`) and connected later, as
an LDAP one has been since 0.5.1; up to 0.11.0 it kept the engine from starting.

So nothing is lost, Debezium sources and `dsml` targets aside, but a takeover after a long
interval has more to read and reconcile. From 0.5.0
queued password changes are not lost either while the passive engine follows the queue
(`syncd_ha_password_follower_connected` is 1 on the active engine); a change the old engine had
delivered just before it was lost may be delivered once more (the same password, set twice).

**Configurations.** The engine that takes over adopts the configuration file in the snapshot when
its host settings (`engine.data_dir`, `api`, `engine.ha`; from 0.9.4 also the Kerberos keytab of
SQL Server connections with `auth: kerberos`) are the same as its own, so publishing to the active
engine is enough. When they differ, it runs its own: publish to both.

### Limitations

- **No etcd backend.** The lease is in PostgreSQL, a shared file or, from 0.5.0, a Kubernetes
  Lease. Changing the lease kind of a running pair needs both engines stopped first.
- **The passive engine is as fresh as the last snapshot** for everything but the password queue.
  A capture agent enrolled, or a password key rotated, after the last snapshot is lost with the
  active engine (the agent enrolls again).
- **Password changes without a second copy.** A change accepted while the passive engine was not
  following the queue, and not delivered when the active engine is lost, is not delivered by the
  engine that takes over. The person's next change is.
- **Self-service and agents.** The console sends a self-service change to the member that holds
  the lease (from 0.4.1, when `CONSOLE_SELF_SERVICE_ENGINE` names one engine of the pair). From
  0.5.0 an agent may reach either engine; while neither holds the lease, agents are answered
  `unavailable` and keep their changes in their spools. Self-service through the replicated queue
  was not run end to end. See [Password synchronisation](password-sync.md#high-availability).
- **Sealed password keys need the same passphrase on both engines**, since the snapshots carry
  the key files as they are (see [The password keys](operator-guide.md#the-password-keys)). A
  change of passphrase was not run on a pair.
- **Measured small.** Incremental snapshots were measured at 3,000 people, never near the 1.6 GB
  archive a store of 3 million entities made before 0.5.0, and nor was 0.12.0's first copy file by
  file. A pair of mixed versions (during an
  upgrade) is designed to fall back to whole snapshots, but was not run.
- **`syncdctl ha` opens no firewall port**: open 7443 between the hosts yourself (see
  [Installation](install.md#an-activepassive-pair-on-hosts)).
- **Tested on Kubernetes in kind only.** From 0.5.0 a `kind-ha` CI job installs a pair, fails it
  over and hands it over, once with a PostgreSQL lease and once with a Kubernetes Lease; it passed
  in the runs that built the 0.6.0 and 0.7.0 images, whose publishing waits for it. 0.6.1's run
  failed before it, and published no images or chart; 0.7.0's published its images but not its
  chart. No cloud cluster was used. The pair is
  tested end to end on hosts.
- **Debezium sources after a takeover** resume from Debezium's own position, not the snapshot's:
  catch up with an incremental snapshot (above).
- **The lease's store is a dependency.** Without the lease's database (or, with a Kubernetes
  lease, the API server) neither engine can hold the lease, and nothing is exported
  (`SyncdHaNoActive`). Run the database with your own replication or failover. A freshly
  started engine waits one lease duration before taking over a Kubernetes lease whose holder is
  gone.

### On Kubernetes, without a pair

The engine is a StatefulSet with one replica, and its store is on a `ReadWriteOnce` volume. If its
node fails, Kubernetes starts the pod again where the volume can be attached, and the engine
carries on from its last commit. A StatefulSet does not replace a pod on a node that stops
answering until the node is known to be gone, so that two engines never share the volume; that
wait, and attaching the volume elsewhere, is your outage. With `engine.ha.enabled`, each engine
has its own volume, and the passive one takes over within the lease's TTL instead (with the lease
in the console's database, or from 0.5.0 in a Kubernetes Lease, `engine.ha.lease.kind`). The console's
Deployment can be rescheduled anywhere, as it keeps nothing in its pod.

### What else keeps syncd running

- **Automatic restart.** Both systemd units restart on failure, from 0.5.5 after 10 seconds,
  growing to 5 minutes over six failures in a row (5 seconds every time before; 10 seconds every
  time with systemd older than 254), with no start limit; on Kubernetes, the pods restart, and
  the engine's liveness probe restarts an engine that stops answering `/metrics`. From 0.5.5 the
  console's background tasks (the mail and webhook senders, the engine status watcher, the audit
  outputs) are started again when they stop, and its `/healthz` names one that keeps stopping;
  the chart's probes use `/livez`, so such a task does not take the console's pages out of
  service. The engine starts again from its last commit; a full sync that was interrupted
  resumes where it stopped.
- **Supervised sources.** A source that fails is restarted from its last committed checkpoint,
  with waits that double from 1 second up to `engine.source_retry_max_secs` (60). Other sources
  keep flowing.
- **A console that stops** (a restart, an upgrade, a rollout) lets the requests under way end for
  up to 15 seconds, pushes the versions just saved to Git for up to 10, and ends within 5 more.
  From 0.12.0 systemd and the chart give it 45 seconds for that, 30 before.
- **Directory failover.** LDAP and Active Directory connections take `failover_urls`, tried in
  order when `url` does not answer (see [Connectors](connectors.md)).
- **Target outages.** When a target directory goes away, the engine keeps reading and committing
  its sources; exports to that target go to the dead-letter queue and are sent again by
  `syncd retry` or the next reconciliation once it answers. With `writeback` on a publication,
  changes made in the target during the outage are written back first. From 0.5.1 an LDAP or
  Active Directory target that is down when the engine starts or reloads is reported down and
  connected later, instead of failing the start (or rolling a published configuration back); a
  restored previous configuration that does not start either is tried again every 5 seconds,
  doubling up to a minute, instead of the engine exiting. A `dsml` target (from 0.6.0) that
  cannot write its file keeps its exports in the store and tries again within a minute; none goes
  to the dead-letter queue.
- **Timers survive restarts.** Effective dates, leaver stages, change windows, canaries and group
  expiry are kept in the store, and acted on at their time whether the engine ran throughout or
  was restarted (or, in a pair, failed over).
- **The console is not in the data path.** If the console or its database is down, the engine
  keeps synchronising; only management (publishing, approvals, the live status page) waits. From
  0.7.0 the grants the console gave are held and enforced by the engine, and end at their end
  date, while the console is down; new assignments, requests, reviews and revocations wait for it,
  and so does reading back what the engine did with each grant. A
  pair is the exception when its lease is in the console's database; from 0.5.0, a pair on
  Kubernetes can keep it in a Lease object instead.
- **The license never stops sync.** From 0.5.0 an expired license, or none past the evaluation
  and grace period, only blocks publishing configuration changes (see
  [syncd licensing](licensing.md)).
- **The database** is yours: run the console's PostgreSQL with your own replication or failover,
  and point `CONSOLE_DATABASE_URL` (and a pair's `SYNCD_HA_LEASE_URL`) at it.

**Cold standby** is still an option without a pair: a second host with the same release installed
and its services stopped, with backups available to it (see
[Recovering on a new host](#recovering-on-a-new-host)). Never start it while the primary could
still be running, or both engines export.

## Disaster recovery

### What to keep, and where

| Item | Holds | Back it up with |
|---|---|---|
| The engine store, `/var/lib/syncd/engine` | Entities, their source records, checkpoints of each source, what was exported, dead letters, held changes, timers, history; the password keys (from 0.5.0 also previous ones, `password.key.<id>`) and the agents' CA (and a previous one during a rotation) when passwords are on; from 0.7.0 the grants the console sent, and the store's generation | `syncd backup --to` or `engine.backup` (the running engine, a consistent checkpoint), or `syncdctl backup` (stops the engine while it copies). A copy of the files taken while the engine runs is not consistent |
| The console's database | Accounts, role assignments, settings, registered engines, configuration versions, the audit trail, API tokens, webhooks, environments, scheduled reports, the HA lease; from 0.5.0 also the installation id, the license and its usage history, the configuration signing key and the WebAssembly modules; from 0.7.0 the governance records (`gov_*` tables): people, the catalog, assignments and the grants made of them with what each engine was sent, requests, approvals, reviews, policies and their violations, roles | `syncdctl backup --to` (`pg_dump` beside the engine's archive), `syncdctl backup`, or your database's own backups |
| The master key, `/var/lib/syncd/console/master.key` (or `CONSOLE_MASTER_KEY`) | Decrypts the stored engine client keys, webhook addresses and secrets, secret environment values and, from 0.5.0, the configuration signing key. With `CONSOLE_MASTER_KEY_KMS` (new in 0.5.0) the file holds it wrapped, and the KMS key is needed to open it | `syncdctl backup` (host-local), `syncdctl backup --to` from 0.4.1 (`<name>.console-master.key`), and a copy kept apart from the backups. `engine.backup` and `syncd backup` do not include it |
| The password-key passphrase (the file `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` names), when the password keys are sealed | Opens the sealed password keys and agents' CA key, in the store and in every backup and snapshot. With `SYNCD_PASSWORD_KEY_PASSPHRASE_KMS` (new in 0.5.0) the file holds it wrapped, and the KMS key is needed to open it | A copy kept apart from the backups: a restore needs it. Keep the file outside `/etc/syncd`, for example in `/etc/syncd-keys/`: from 0.5.0 `syncdctl backup --to` leaves a passphrase file inside `/etc/syncd` out of its archive, with a warning |
| `/etc/syncd` | `console.env`, `engine.env` (secrets, S3 keys, how to reach a vault), `engine/engine.yaml`, and the control API's CA and certificates; from 0.5.0, a license installed with `syncdctl license install` (`license.lic`) and the console's signing key for signed configurations (`pki/console-signing.pub`) | `syncdctl backup --to` (`<name>.etc.tar.gz`), `syncdctl backup`, or your configuration management. It holds secrets |
| nginx's configuration and certificate, or the console's own (`CONSOLE_TLS_CERT`) | HTTPS for the console | Your configuration management |
| The release | The bundle or package you installed | Keep the download, with `SHA256SUMS` (and `SHA256SUMS.asc` for a signed release; no release from 0.5.0 to 0.11.0 is). The portal's **Downloads** page keeps earlier versions too, as does the GitHub release. On Kubernetes, the newest published images and chart are 0.11.0's, signed with cosign (0.6.1 and 0.10.1 published neither, and chart 0.7.0 was not published): keep the chart you install from, or its source at the tag |
| A `dsml` connector's files (from 0.6.0) | On the connected side, the target's sequence number and the exports waiting for its next file, which are in the store; the files written, in the outbox and on their way. On the far side, the source's checkpoint (the last file read, each writer's last sequence number), in its store | The store's backups carry the sequence number, the waiting exports and the checkpoint. A store restored from a backup carries on from them as they were then: read [Recovery](air-gap.md#recovery) in the air-gap guide (on the connected side, [When the connected side's numbers go back](air-gap.md#when-the-connected-sides-numbers-go-back)) before restoring either side |
| People, accounts, groups | The source systems and the target directories | Their own backups. The engine reads the sources again |
| The audit trail | Also in your SIEM, when the console sends it there (the journal, `ENS_AUDIT_*`) | The SIEM's own retention |
| A WebAssembly module next to a configuration written by hand on the engine's host (from 0.5.0) | A rule package's custom functions | Your configuration management: such a module is in neither backups nor HA snapshots. Modules uploaded in the console are in its database |

!!! warning "Backups hold the password keys as they are on disk"
    The engine's password key (`password.key`, and from 0.5.0 previous keys `password.key.<id>`
    until they are retired) and the agents' CA key are files in the data directory. Every backup (host-local, off-host and scheduled) and every HA snapshot copies them
    as they are. Without a passphrase they are in the clear, protected on disk only by their mode
    (0600): anyone who can read a backup can open password changes sealed to that key. From 0.4.1,
    `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` seals them, so backups and snapshots carry ciphertext (see
    [The password keys](operator-guide.md#the-password-keys)); backups taken before still hold
    them in the clear. Restrict the backup directory or bucket in any case, and turn on S3
    server-side encryption (`--sse`, `engine.backup.sse`, or the bucket's default). The 0.4.0
    documentation said the key was already encrypted on disk; it was not.

**Keep backups off the host.** From 0.4.0 the engine writes them there itself: a directory on a
mounted share, or S3 (with MinIO and other S3-compatible stores), by hand or on a schedule:

```yaml
engine:
  backup: { to: s3://backups/syncd/prod, every_secs: 86400, keep: 14, sse: aws:kms }
```

A scheduled backup holds the engine's part (the store, its configuration file, the key material).
Add the console's database and `/etc/syncd` with `syncdctl backup --to` from a timer of your own,
or your own database and configuration backups. `SyncdBackupStale` alerts when no scheduled backup
has succeeded for two intervals. Commands and S3 credentials are in
[Backups](operator-guide.md#backups).

What a backup does when something goes wrong:

- **A failure that may pass.** From 0.12.0 a request to S3 is made up to five times, and a role's
  credentials are looked up again when they expire during an upload. A scheduled backup that fails
  all the same is taken again after 10 minutes, then after 20, 40 and so on, never later than the
  next one was due; each failed attempt sends `backup.failed`.
- **Older backups that cannot be removed** (credentials that may write and not delete, for one).
  From 0.12.0 the new backup counts as taken: `syncd status` says `OLDER ONES NOT REMOVED` with
  the reason, and `SyncdBackupPruneFailed` fires, while `backup.failed` and `SyncdBackupStale` do
  not. The console does not show it. Up to 0.11.0 such a backup counted as failed, though it was
  good.
- **An engine that stops while it writes one** gives it 25 seconds, then removes what it wrote;
  the next run takes one a minute after it starts. One that is killed removes nothing: in a
  directory the next backup of the same host does, once the leftovers are a day old.
- **Give an S3 bucket a lifecycle rule for incomplete multipart uploads**
  (`AbortIncompleteMultipartUpload`, a few days). The parts of an upload that never ended are
  stored, and billed, until something removes them, and `keep` does not see them.
- **Large stores.** From 0.12.0 an archive can be about 250 GiB (10,000 parts), about 156 before.
  No archive near that size was tried, nor the new behaviour on Amazon's S3 itself.
- **Reading a large backup back.** From 0.12.0 a restore from S3 takes as long as data keeps
  coming, and goes on where a lost connection left it. **Up to 0.11.0 a download ended after 10
  minutes**, however far it was, so a large backup could be taken and not restored. To restore one
  with such a release, fetch the backup's files (`syncd-<host>-<time>.*`) into a directory with
  another S3 client, and give that directory to `--from`.

**Try a restore of your largest store once**, on a host of its own: it is the only way to know
how long it takes.

On Kubernetes, see [Backups on Kubernetes](#backups-on-kubernetes).

Your recovery point is your backup interval for what syncd owns: configuration versions, accounts
and audit events recorded after the last backup of the console's database are lost (the audit
events stay in your SIEM if they were sent there). The identity data itself is not: after a
restore, the engine reads its sources again and catches up. Password changes delivered after the
backup are not sent again.

### Recovering on a new host

1. Install the **same release** that was running, with `--no-start`, and the same database choice:

    ```bash
    sudo ./syncd-<version>-linux-x86_64/install.sh --local-database --no-start
    ```

2. Restore the backup.

    **From an off-host backup** (`syncdctl backup --to`), with the S3 credentials in
    `/etc/syncd/engine.env` first:

    ```bash
    sudo syncdctl restore --from s3://backups/syncd/prod            # the newest; --name for another
    ```

    This restores the engine store, the console's database from the dump, `/etc/syncd` from
    its archive, keeping the new host's own PKI (which the new console's database does not
    match: run `sudo syncdctl renew-certs` afterwards, which gives the console the new host's
    credentials), and, from 0.4.1, the console's master key. Give it the S3 options the backup
    was taken with (`--endpoint`, `--region`, `--s3-ca`). The backed-up configuration is put
    beside the live one as `/var/lib/syncd/engine/engine.restored.yaml`: compare it with
    `syncd config diff` and publish the one you want. A backup taken with 0.4.0 has no master
    key: copy `master.key` back from where you keep it, to `/var/lib/syncd/console/master.key`
    (owner `syncd-console`, mode 0600), before the console starts. When the password keys were
    sealed, put the passphrase file, from where you keep it apart, at the path
    `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` names in the restored `engine.env` (readable by `syncd`)
    before the engine starts; a passphrase or master key wrapped by a KMS needs the new host to
    reach that KMS, or the program does not start.

    **From a host-local backup directory** copied off the old host: copy it to
    `/var/lib/syncd/backups/` on the new host (root only, mode 0700), then:

    ```bash
    sudo syncdctl restore /var/lib/syncd/backups/<backup>
    ```

    If the new host's console database URL differs from the old one's, correct
    `CONSOLE_DATABASE_URL` in the backup's `etc/console.env` first: the restore puts that file
    back before it loads the database dump, and loads the dump into the database it names. This
    puts back the engine store, the console's files with the master key, `/etc/syncd`
    (configuration, secrets, certificates), and the console's database, then starts the services.
    Sealed password keys need their passphrase, as above.

    The license, and the installation id it may be bound to, are in the console's database (for
    an engine without a console, in its store), so a restore keeps them.

3. The backup keeps the old host's numeric owners. If the `syncd` and `syncd-console` accounts
   have other ids on the new host, the services cannot read their files: give them back the owners
   the installer sets, and restart.

    ```bash
    sudo chown -R syncd:syncd /var/lib/syncd/engine /etc/syncd/engine
    sudo chown -R syncd-console:syncd-console /var/lib/syncd/console
    sudo chown root:syncd /etc/syncd/engine.env /etc/syncd/pki/engine.key /etc/syncd/pki/cli.key
    sudo chown root:syncd-console /etc/syncd/console.env /etc/syncd/pki/console-client.key
    sudo systemctl restart syncd syncd-console
    ```

4. Set up nginx and its certificate again, or the console's own certificate
   ([Installation](install.md#https-in-front-of-the-console)), and check `CONSOLE_PUBLIC_URL`;
   update your identity provider's redirect URI if the address changed.
5. Check: `sudo syncdctl status`; `sudo syncd status` shows every source running and no
   unreachable target; sign in to the console; **Audit log** → **Verify chain** reports the chain
   intact. From 0.5.5 a host installed with `--no-start` counts as an installation that has not
   finished, and `syncdctl status` says `install:   NOT FINISHED`: once the restore (and the
   `renew-certs` above) is done, `sudo syncdctl register` finishes it (the engine is registered
   already, which it accepts).
6. Let the engine catch up: each source carries on from its checkpoint in the restored store, and
   full reads pick up what changed since. `sudo syncd reconcile` compares every target with what
   should be there now.

**Without an engine store backup**, the engine starts empty and reads every source in full, then
exports. Expect the [initial-load](#starting-figures) memory and time. Staged leaver clocks,
held changes and timers start over. **Without the master key**, the console refuses to start over
its sealed secrets. Restore the key; if it is lost for good, start it with
`CONSOLE_NEW_MASTER_KEY=true` and register the engine again (see
[The master key](operator-guide.md#the-master-key)).

**A pair.** The surviving engine is the recovery: it takes over by itself. To rebuild the other
host, install it as in [An active/passive pair on hosts](install.md#an-activepassive-pair-on-hosts)
and start it, with the pair's password-key passphrase if the keys are sealed: it starts passive
and pulls a snapshot, with nothing to restore. To restore a pair
from a backup, stop both engines, restore on one, start that one first, then the other.

### The console and the engines restored to different points

New in 0.7.0, with governance. The console's database and each engine's store hold two halves of
one record: the console what it decided (assignments, the grants made of them, and which of them
each engine has been sent), the engine the grants it holds and enforces. Restore them **to the
same point** where you can: a host-local backup (`syncdctl backup`, and the one an upgrade
takes) holds both from the same moment, and `syncdctl restore` and `syncdctl rollback` restore
them together. An off-host engine backup (`syncd backup`, `engine.backup`) and a database backup
of your own are taken at different moments, and so are the engine's volume and the database on
Kubernetes.

| Restored | What happens | What to do |
|---|---|---|
| The engine, with `syncd restore` (or `syncdctl restore --from`), to an earlier point than the database | The restored store starts with a new generation. The console sees it at its next read of the grants' states and sends that engine every grant it holds for it again, standing ones as upserts, ended ones as removes (`governance.delivery.redelivered` in the audit trail). The engine takes what it holds already as no change | Nothing |
| The engine's files put back another way (a volume snapshot, a copy of the data directory) | The store keeps the generation it had, so the console does not know it was replaced | `syncd-console governance redeliver --engine <name>`, which queues every grant for that engine again in the same way |
| The database alone, to an earlier point than the engine | The engine may hold grants the console has no record of; sending everything again does not remove them | `syncd-console governance redeliver --engine <name>` sends what the console holds; list the engine's grants with `syncd grants` and end the ones the console does not know with `syncd grants --apply` (a file of `removes`), or restore the engine to match |
| Both, from one host-local backup | They agree | Nothing |

The same holds for an HA takeover, which also gives the store a new generation (see
[What happens on failover](#what-happens-on-failover)). Restores to different points, and the
redelivery after them, are tested in the console's integration suite. What to run, and where, is in
[The console and the engine at different points](operator-guide.md#the-console-and-the-engine-at-different-points).

### Backups on Kubernetes

The chart takes no backups, and `syncdctl` does not run there. Back up these:

| Item | How |
|---|---|
| The engine's store | `engine.backup` on a schedule, or `kubectl -n syncd exec syncd-engine-0 -- syncd backup --to s3://backups/syncd/prod --keep 14`, without stopping it. Or a VolumeSnapshot of `data-syncd-engine-0`, with the engine stopped so that the copy is consistent: `kubectl -n syncd scale statefulset syncd-engine --replicas=0`, take the snapshot, then scale it back (the next `helm upgrade` sets it back too) |
| The console's database | `pg_dump --format=custom`, or your database's own backups |
| The `syncd-console` Secret | `kubectl -n syncd get secret syncd-console -o yaml`, kept as a secret. It holds the master key, unless it comes from a Secret of your own (`console.masterKey.existingSecret`, new in 0.5.1; see [GitOps](install.md#gitops)): then keep that one |
| The password-key passphrase Secret (`engine.passwordKeyPassphrase`), when you use one | Your own copy of the passphrase, kept apart from the backups: the chart neither creates nor keeps it |
| The license Secret (`console.license.existingSecret`, new in 0.5.0), when you use one | Your copy of the license file; the portal can issue it again |

The `syncd-pki` Secret is worth keeping with them, but need not be: without it the chart issues new
certificates and its registration Job gives the console the new credentials. From chart 0.4.0 it
is kept by `helm uninstall`.

**S3 credentials** reach the engine's pod the way they reach any AWS client:

- **IRSA:** from 0.5.0 give the engine a service account of its own with the
  role's annotation (`engine.serviceAccount`, see [Service accounts](install.md#service-accounts));
  the engine exchanges the web identity token with STS itself. On EKS the pod identity webhook
  adds the projected token and `AWS_WEB_IDENTITY_TOKEN_FILE` and `AWS_ROLE_ARN` to the pods of an
  annotated account; without it, mount a projected token with `engine.extraVolumes` and
  `extraVolumeMounts` and set the two variables in `engine.env`. This was not run on EKS.
  **EKS Pod Identity is not supported**, though this page said so up to 0.10.0: it hands out
  credentials in another way, which the engine does not read.
- **Static keys:** a Secret with `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`, as
  `engine.envFromSecret` (the same Secret as the sources' passwords, or another).
- **An S3-compatible store** in the cluster (MinIO): `endpoint: http://minio.minio.svc:9000` in
  `engine.backup`, with `ca_file` naming a file from `engine.extraCaCertificates` (new in 0.5.0;
  see [CA certificates](install.md#ca-certificates)) for a private CA. With
  `networkPolicy.egress.enabled`, add its port to `egress.extra`.

**Restoring**, into the same release name and namespace:

1. Put the `syncd-console` Secret back (`kubectl apply -f`) before installing, so the chart reuses
   its master key instead of generating one, the passphrase Secret when the password keys are
   sealed, and the license Secret when you use one.
2. Restore the console's database into an empty database (drop and create it first, then
   `pg_restore --no-owner`), the one `console.database` names.
3. The engine's store, either way:
    - **From an off-host backup:** scale the engine to 0, then run `syncd restore --from
      s3://backups/syncd/prod --replace` in a pod with the engine's image and the
      `data-syncd-engine-0` claim mounted at `/var/lib/syncd` (a Job, or `kubectl debug`), with
      the same S3 credentials and `SYNCD_CONFIG=/var/lib/syncd/engine.yaml`, as the image's user
      (65532): from 0.5.1 the files it puts in place are mode 0600, so they must be the engine's.
      Then scale the engine back to 1 (2 for a pair). An archive without its manifest beside it,
      left by a failed backup of an earlier release, is not a backup: it is passed over, so
      delete it.
    - **From a volume snapshot:** create the PersistentVolumeClaim `data-syncd-engine-0` from the
      snapshot (its `dataSource`) before installing, so the StatefulSet uses it. With the release
      installed, scale the engine to 0 and delete the claim first.
4. `helm install` (or `helm upgrade`) the **same chart version** that took the backups, then check:
   `kubectl -n syncd exec syncd-engine-0 -- syncd status`, sign in, and **Verify chain**. With
   governance (from 0.7.0), an engine restored with `syncd restore` has a new store generation,
   and the console sends it every grant again by itself; after a volume snapshot, run
   `kubectl -n syncd exec deploy/syncd-console -- syncd-console governance redeliver --engine
   <name>`. A database restored to an earlier point than the store needs the steps in
   [The console and the engines restored to different points](#the-console-and-the-engines-restored-to-different-points).

The volume keeps the files' owner, uid 65532, which is what the images run as, so no `chown` is
needed. The engine then catches up from its checkpoints, as on a host. For a pair, restore into
`data-syncd-engine-0` with both pods scaled down: the other engine pulls a snapshot once the first
holds the lease. This procedure is documented in the source repository's runbook; it is not part
of the chart's CI test.

### Moving from a host to Kubernetes

There is no tested procedure for moving a host install's store and console database into the
chart. The simple way is a fresh start:

1. Install the chart (see [Install with Helm](install.md#install-with-helm)), with the secrets the
   configuration refers to in the engine's Secret.
2. Export the running configuration from the host's console and import it into the new console,
   then publish it there. Its `engine` and `api` sections are the image's, not the host's.
3. Stop the host's engine (`sudo systemctl stop syncd`) before the new engine's first full read,
   so that only one engine exports.

The new engine reads every source in full, with the [initial-load](#starting-figures) memory and
time. Accounts, the audit trail and configuration versions stay in the host's console database;
keep its backups. An off-host backup of the host's engine can be restored into the pod's volume as
in [Backups on Kubernetes](#backups-on-kubernetes), which keeps its checkpoints, held changes and
timers; this is untested across the move, and the restored configuration's `engine` and `api`
sections are the host's, so publish the configuration from the new console afterwards.

### The audit trail after a restore

The console's audit trail is a hash-chained table in its database, restored with the same dump, so
the chain is intact but ends at the backup. Events recorded after the backup are lost from the
database. From 0.4.0 there are second copies outside it: every event is written as a JSON line to
the console's standard output (the journal or the pod log), and can go to an audit file, Splunk or
syslog (`ENS_AUDIT_*`), at least once and in order. Those copies keep the events the restore lost.
The console also logs the chain's head (`audit log head`) every hour when it moved: verifying the
restored trail against the last head logged before the backup shows it is intact up to it; a head
logged after the backup names an event the restore lost. See [Security](security.md) and
[Audit logging](../audit-logging.md).

## Rolling back an upgrade

Every upgrade takes a backup before it changes anything. A failed upgrade of a bundle install rolls
back by itself; to go back after a successful one:

```bash
sudo syncdctl rollback
```

- The previous release runs again, and the engine store and `/etc/syncd` are restored from the
  backup taken before the upgrade. The engine picks up changes made since when it next reads its
  sources.
- The console's database is restored only if the newer release changed its schema (from 0.5.5,
  or its schema is not known: the database did not answer when the backup was taken, or does not
  answer now). Otherwise its contents are kept: configuration versions, accounts and audit events
  written since the upgrade, and so are the control API's certificates, which the console's
  stored credentials match.
- `--keep-data` switches the programs back and restores nothing. It is refused when the newer
  release migrated the store to a format the previous one cannot read, and from 0.5.1 when the
  console's schema is not the one the previous release's console had; from 0.5.5 also when that
  cannot be checked, unless `--skip-schema-check` is added.
- **An upgrade taken with `--skip-db-backup`** (or `SYNCD_SKIP_DB_BACKUP=1`) has no copy of the
  database. From 0.5.5 its rollback keeps the database when its schema is the one the previous
  release had, and is refused, before anything is stopped, when it is not or is not known:
  restore the database from a backup of your own first. Back it up yourself before such an
  upgrade if you may want to go back across a schema change, as from 0.5.5 to 0.5.4.
- From 0.5.1 `rollback` checks first that `/var/lib/syncd` has room to copy the backup's store and
  console files in beside the live ones, and restores the data before it switches the programs
  back, so a rollback whose restore fails can be run again. The automatic rollback of a failed
  upgrade removes the failed release's store first, and needs no more room than the backup took.

**From 0.12.0 to 0.11.0**, the console's schema changed (75 to 112), so the rollback restores the
console's database from the backup taken before the upgrade, and loses everything recorded in the
console since. The store's format is the same (2) and the store comes back from the same backup.
Publish a configuration without `api.probe_paths` first where the store is kept. See
[Rolling back 0.12.0 to 0.11.0](install.md#rolling-back-0120-to-0110).

Going *forward* takes time in proportion to the database: the console's 37 migrations build 30
indexes on tables that grow with the people and the events, without blocking writes, and the
console answers only when they are done. **How long that takes on a large database was not
measured.** For a very large one, allow more than the 10 minutes `syncdctl` waits
(`SYNCD_HEALTH_TIMEOUT`) or the hour the chart does (`console.startupProbe`, with Helm's
`--timeout`), and time it on a restored copy first. A console stopped half-way goes on at its
next start.

**From 0.11.0 to 0.10.2**, the console's schema changed (66 to 75), so the same holds; 0.10.2 also
refuses a configuration with 0.11.0's settings. See
[Rolling back 0.11.0 to 0.10.2](install.md#rolling-back-0110-to-0102).

**From 0.10.2 to 0.10.0**, nothing changes: the store's format, the console's schema (66) and the
settings are the same. See
[Rolling back 0.10.2 to 0.10.0](install.md#rolling-back-0102-to-0100).

**From 0.10.0 to 0.9.4**, the console's schema changed (62 to 66), so the rollback restores the
console's database from the backup taken before the upgrade, and the store from the same
backup: the store's format is still 2, but a history entry 0.10.0 wrote for a large group's
change carries a list 0.9.4 refuses ("trailing bytes"), and nothing records it as a feature
that `--keep-data` would check. Use `syncdctl rollback` (on a package install, `syncdctl
restore` the upgrade's backup), not a package downgrade or `helm rollback` alone with the store
kept. See [Rolling back 0.10.0 to 0.9.4](install.md#rolling-back-0100-to-094).

**From 0.9.4 to 0.9.3, 0.9.3 to 0.9.2, 0.9.2 to 0.9.1, and 0.9.1 to 0.9.0**, neither the
store's format (2) nor the console's schema (62) changed, so the console's database is kept, and
`--keep-data`, a package downgrade or `helm rollback` can keep the store too. What a newer release
keeps in the store beside the data (0.9.2's marks of whole-entry writes owed, 0.9.3's thresholds'
window and a rebuild's state) is ignored by the older one: so is a correlation rebuild under
way, and the hold it puts on its publications' deletes, so let a rebuild finish before rolling
back to 0.9.2. Before going back past 0.9.3 with the
store kept, publish a configuration without `auth: kerberos` and `keytab`, which 0.9.2 refuses.
What a release fixed comes back with the one before it: prefer fixing forward. See
[Rollback](install.md#rollback).

**From 0.9.0 to 0.8.1**, the console's schema changed (60 to 62), so the rollback
restores the console's database from the backup taken before the upgrade, and the store from the
same backup. **Restore the store**: once a view has used `precedence.survivorship` with
`most_recent`, 0.8.1 cannot read the records 0.9.0 stamped. The format number did not change,
so the store records a feature, `record-stamps` (`syncd store-format --features`), and
`syncdctl rollback --keep-data` refuses such a store, as it refuses the schema change; a package
downgrade that keeps the store does not check it. See
[Rolling back 0.9.0 to 0.8.1](install.md#rolling-back-090-to-081).

**From 0.8.1 to 0.8.0**, the console's schema changed (58 to 60, indexes only): the rollback
restores the console's database, and the store from the same backup; `--keep-data` is refused.
See [Rolling back 0.8.1 to 0.8.0](install.md#rolling-back-081-to-080).

**From 0.8.0 to 0.7.1**, the console's schema changed (52 to 58, migrations 53 to 58, from the
governance review), so the rollback restores the console's database from the backup taken
before the upgrade, and with it the governance records as they were then; `--keep-data` is
refused. The store's format (2) and the configuration did not change, and the store comes
back from the same backup. See
[Rolling back 0.8.0 to 0.7.1](install.md#rolling-back-080-to-071).

**From 0.7.0 to 0.6.1**, the console's schema changed (33 to 52, migrations 34 to 52: the
governance tables, and those of the integration API, roles, delegation, the IdentityIQ import and
connected products), so the rollback restores the console's database from the backup taken
before the upgrade, and with it the governance records as they were then: what was requested,
approved, reviewed or assigned since, and the grants the console sent since, are gone.
`--keep-data` is refused: 0.6.1's console refuses a database 0.7.0 migrated (`migration 34 was
previously applied but is missing`) and changes nothing in it, so there is no partial rollback.
The store's format is the same (2), and the store comes back from the same backup, so the two
agree. Kept instead (a package downgrade with the store left as it is), the store still holds the
grants in column families 0.6.1 opens and leaves alone: granted access is no longer enforced or
reported, and holds again once 0.7.0 runs. 0.6.1 also refuses a configuration with 0.7.0's
settings (`grants` on a publication, `passwords.self_service.policy_dn`, publications to SQL,
JDBC and REST targets, `external` connectors): publish one without them before rolling back
with the store kept. See [Rolling back 0.7.0 to 0.6.1](install.md#rolling-back-070-to-061) and
[Rolling back once governance is in use](install.md#rolling-back-once-governance-is-in-use).

**From 0.6.1 to 0.6.0**, nothing changes: the store's format (2), the console's schema (33) and
the configuration are the same, so the console's database is kept, and `--keep-data`, a package
downgrade or `helm rollback` can keep the store too. 0.6.1 changed only the host installer:
0.6.0's cannot finish an installation that stopped while it issued the certificates (see
[Finishing an installation](operator-guide.md#finishing-an-installation)). On Kubernetes there is
nothing to roll back: no 0.6.1 chart or images were published.

**From 0.6.0 to 0.5.5**, neither the store's format nor the console's schema changed, and the
store is kept. Two things first:

- **A `dsml` target with exports waiting.** A `dsml` target keeps its files' sequence number, and
  the exports waiting for the end of the interval, as settings beside the data, which 0.5.5
  ignores. Run `sudo syncd reconcile` before rolling back: it writes out what is waiting.
- **A configuration with a `dsml` connector** is refused by 0.5.5. Before rolling back with the
  store kept (`--keep-data`, a package downgrade or `helm rollback`), publish a configuration
  without it. A full `syncdctl rollback` restores the configuration file from the backup taken
  before the upgrade, which had none.

**From 0.5.5 to 0.5.4**, the console's schema changed (30 to 33: publish leases, the published
flag of engine configurations, the expiry of one-time passwords), so the rollback restores the
console's database from the backup taken before the upgrade, and loses everything recorded in the
console since; `--keep-data` is refused, as 0.5.4's console would not start on the newer database.
The store's format is the same (2), and the store comes back from the same backup. On Kubernetes,
restore the console's database into an empty database before `helm rollback`. What 0.5.5 fixed
comes back with 0.5.4, its three critical fixes included: prefer fixing forward. The upgrade
section is [Upgrading from 0.5.4 to 0.6.1](install.md#upgrading-from-054-to-061).

**From 0.6.1 or 0.6.0 straight back to 0.5.4**, after an upgrade that went past 0.5.5, both of
the above apply: run `syncd reconcile` first when a `dsml` target has exports waiting; the
rollback restores the console's database and the store from the backup taken before the upgrade,
with the configuration file that had no `dsml` connector. The steps are in
[Rolling back 0.6.1, 0.6.0 or 0.5.5](install.md#rolling-back-061-060-or-055).

**From 0.5.4 to 0.5.2 or 0.5.1**, neither the store's format nor the console's schema changed, so
the console's database is kept, and `--keep-data`, a package downgrade or `helm rollback` can keep
the store too. See [Rolling back 0.5.4 to 0.5.2 or 0.5.1](install.md#rolling-back-054-to-052-or-051).

**From 0.5.1 to 0.5.0**, the console's schema changed (29 to 30, migration 0030), so the rollback
restores the console's database from the backup taken before the upgrade, and loses everything
recorded in the console since; `--keep-data` is refused, as 0.5.0's console would not start on
the newer database. The store's format is the same (2), and the store comes back from the same
backup. What 0.5.1 fixed comes back with 0.5.0, the critical fixes included: prefer fixing
forward. See [Rolling back 0.5.1 to 0.5.0](install.md#rolling-back-051-to-050).

**From 0.5.0 to 0.4.1**, the console's schema changed (17 to 29, migrations 0018 to 0029), so the
rollback restores the console's database from the backup taken before the upgrade, and loses
everything recorded in the console since: configuration versions, role assignments, licenses and
audit entries. The store's format changed too (1 to 2), and 0.4.1 refuses a format-2 store, so
the rollback restores the store taken before the upgrade, and `--keep-data` is refused: what 0.5.0
kept in the store (agents enrolled, keys rotated, password changes queued since) is lost with it.
0.4.1 also refuses a configuration with 0.5.0's settings where the configuration file is kept.
The details are in [Rolling back 0.5.0 to 0.4.1](install.md#rolling-back-050-to-041).

**From 0.4.1 to 0.4.0**, neither the store's format nor the console's schema changed, so the
console's database is kept. 0.4.0 cannot open sealed password keys: a full rollback restores the
plain files with the store; with `--keep-data`, a package downgrade or `helm rollback`, put the
plain files back first. See [Rolling back 0.4.1 to 0.4.0](install.md#rolling-back-041-to-040).

**From 0.4.0 to 0.3.0**, the console's schema changed (8 to 17), so the rollback restores the
console's database, dropping the tables 0.4.0 added, and loses everything recorded in the console
since the upgrade: configuration versions, accounts, API tokens, webhooks, environments, reports
and audit entries. The store's format did not change, so `--keep-data` is allowed; but 0.3.0
ignores the timers and held changes 0.4.0 keeps in the store, and refuses a configuration with
0.4.0's settings, so publish one without them first. Take an HA pair apart before rolling back.
The details are in [Rolling back 0.4.0 to 0.3.0](install.md#rolling-back-040-to-030).

**Package installs:** install the previous package version with your package manager, then
`sudo syncdctl restore /var/lib/syncd/backups/<time>-upgrade-<old>-to-<new>`. A full restore
always restores the console's database, so anything recorded in the console since the upgrade is
lost.

**Kubernetes:** `helm rollback` puts back the previous images and values only. It restores neither
the engine's volume nor the console's database, nor any Secret. A rollback to a release that
cannot read the store's format leaves the engine refusing to start (`the store has format N,
written by a newer syncd`), and a console older than its database's schema may not start either:
restore the backups taken before the upgrade (see [Backups on Kubernetes](#backups-on-kubernetes)),
then roll back. From the 0.7.0 images back to 0.6.0 (there are no 0.6.1 images), restore the
console's database into an empty database from before the upgrade (0.6.0's console refuses the
schema 0.7.0 migrated), with the engine's store from the same time, and publish a configuration
without 0.7.0's settings first if you keep the store. From chart 0.6.0 to 0.5.5, nothing needs restoring, but run `syncd reconcile` in
the engine's pod first when a `dsml` target has exports waiting, and publish a configuration
without a `dsml` connector (there is no chart 0.6.1 to roll back from). From chart 0.5.5 to 0.5.4,
restore the console's database into an empty database, and the engine's store from the same
time. From chart 0.5.4 to 0.5.2 or 0.5.1, nothing needs restoring. From chart 0.5.1 to
0.5.0, restore the console's database into an empty
database, and the engine's store from the same time. From chart 0.5.0 to 0.4.1, restore both the
console's database into an empty database and the engine's store (0.4.1 refuses the format-2
store), and publish a configuration without 0.5.0's settings first; a pair on the Kubernetes lease
needs both engine pods stopped, as for any change of lease kind. From chart 0.4.0 to 0.3.0, restore the
console's database into an empty database,
turn `engine.ha.enabled` off first if it is on, and publish a configuration without 0.4.0's
settings.

Details are in [Installation](install.md#rollback). The release build tests upgrade, failed
upgrade, rollback, backup and restore on every release, under systemd; still, practise a rollback
on a test installation before you rely on it.
