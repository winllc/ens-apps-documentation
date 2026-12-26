# Connectors

A connector is one system syncd reads, writes, or both. Sources are SQL databases,
MongoDB, LDAP directories, Active Directory, CSV and other delimited files, Microsoft
Entra ID, and since 0.5.0 REST and OData services and the HR services Workday, SAP
SuccessFactors and UKG Pro, plus any database that Debezium Server can capture or that has
a JDBC driver. Targets are LDAP directories, Active Directory, SaaS applications that
speak SCIM 2.0, and Entra ID. Since 0.6.0 a `dsml` connector carries changes across an air
gap as DSML v2 files: a target on the connected side, a source on the far side. Since 0.7.0
PostgreSQL, MySQL, SQL Server, Oracle and Db2 tables are targets too: see
[SQL tables as targets](#sql-tables-as-targets), and so are JSON APIs through request
templates: see [REST services as targets](#rest-services-as-targets). For anything else, a
connector can be written with the [connector SDK](connector-sdk.md) (since 0.7.0).

This page describes syncd 0.8.1 (tag `v0.8.1`, commit `f102341`), 0.9.0 (tag `v0.9.0`, commit
`4a9a6ab`), 0.9.1 (tag `v0.9.1`, commit `7919791`), 0.9.2 (tag `v0.9.2`, commit `fb61cab`), 0.9.3
(tag `v0.9.3`, commit `5379f8b`), 0.9.4 (tag `v0.9.4`, commit `d124a62`), 0.10.0 (tag
`v0.10.0`, commit `987581d`), 0.10.2 (tag `v0.10.2`, commit `021e3bd`), 0.11.0 (tag `v0.11.0`,
commit `feca3d6`, the latest release published) and 0.12.0 (commit `aab2c74`, not yet tagged or
published at the time of writing, 26 December 2026).

**0.12.0** repairs what a review of the whole code found. Most connectors have an entry below,
marked "from 0.12.0", and several sources and targets need one command or one look after the
upgrade: the list is in the [Install guide](install.md#upgrading-from-0110-to-0120). It also
holds every export until a source the engine never read has been read once
([Read modes](#read-modes)). **0.11.0** guards every full read against losing more than half of
its records, checks an entry's id before it writes to it
([How the writer works](#how-the-writer-works)), adds [signed DSML
packages](air-gap.md#signed-packages), and lets PostgreSQL functions, REST endpoints and a
registry of syncd's own answer a `resolve` ([Registry
resolvers](#registry-resolvers-stored-procedures)). **0.10.2** keeps the deletes that a deletion
threshold holds on a streaming source, which a restart used to lose, and has an Active Directory
source in `mode: delta` resume from its checkpoint. 0.10.1 changes no connector.

0.10.0 writes a large LDAP or Active Directory
group in full by its changes, read from the directory, instead of a chunked replace that left it
with its first 1,000 members for a while; takes a leaver out of its groups without reading every
member; sizes the LDAP export window to the directory and sends a write refused as busy once
more; reads a large PostgreSQL transaction of a query object in parts; refuses two streamed
PostgreSQL objects that share a replication slot; and has the Debezium listener check its token
before it reads a body ([LDAP and Active Directory as targets](#ldap-and-active-directory-as-targets),
[PostgreSQL](#postgresql), [Debezium Server sidecar](#debezium-server-sidecar)).
0.9.4 maps MySQL and SQL Server stream results by column name (a schema change under a stream
shifted values before), decodes `UNSIGNED` binary log keys, re-reads changed rows in batches,
gives database calls in a stream a time limit, re-reads a syncrepl refresh in pages, caps REST and
Entra ID answers at 64 MiB and reads Entra ID group members eight groups at a time (see each
connector below). 0.9.3 adds [Windows authentication](#windows-authentication-kerberos) to SQL
Server connections (`auth: kerberos`). 0.9.2 adds `syncd push`, for
[a target that lost its data](#a-target-that-lost-its-data), and fixes what a review of the
engine found in the connectors: SCIM and Entra ID no longer take over another identity's
account on a name collision, Active Directory passwords are refused over a plain-LDAP failover
URL, large Active Directory groups are written in chunks, a Debezium delete without its anchor
is an error, a REST read in pages whose records moved deletes nothing, and the SQL target writes
binary columns as bytes; and connector names may not be empty or hold `/` or NUL. 0.9.0 adds [registry resolvers](#registry-resolvers-stored-procedures)
to SQL Server connectors, and `adopt.key` to LDAP publications (see
[Master user record](master-user-record.md)). 0.9.1 changes how a
resolver's records are asked about ([Registry resolvers](#registry-resolvers-stored-procedures)),
what a resumed stream and a scheduled scrape show in `syncd status`, and when a scheduled
scrape that was a stream reads ([Read modes](#read-modes)). 0.8.1 makes sources that stop answering fail (see
[Sources that stop answering](#sources-that-stop-answering)), lists large groups for the
entitlement catalog faster, and lets the JDBC bridge cancel queries; 0.7.1 and 0.8.0 change no
connector (0.8.0's engine only answers every removal of a grant, see
[Governance](governance.md#what-the-engine-does-with-a-grant)). Besides those targets,
0.7.0 has the LDAP, Active Directory, SCIM, Entra ID, table, REST and SDK targets take the
access the console's governance layer grants (`grants` on a publication; see
[Governance](governance.md)), and list their accounts and groups for the console's
entitlement catalog (`ListInventory`); a `dsml` target takes no grants. An SDK connector can
also be a source; the other sources read as they did in 0.6.1.

This page says how each connector reads, what it needs on the source side, and which
settings matter. Every key is listed in [Configuration](configuration.md#connectors-connectors);
the rules that turn source records into entities are in
[Computed attributes and rules](rules.md).

## At a glance

| Type | Reads | Streams changes with | Delta reads by | Checkpoint | Pack |
|---|---|---|---|---|---|
| `postgres` | Tables, views, SQL queries | Logical replication (`pgoutput`) through a replication slot | A column (`updated_at`, a counter) | LSN | Core |
| `mysql` | Tables, views, SQL queries (MySQL 8, MariaDB 10.5+) | The row-based binary log, read as a replica | A column | Binary log file and position | Core |
| `sql_server` | Tables, views, SQL queries (SQL Server 2016+, Azure SQL Managed Instance) | Change data capture, or change tracking | A column (`rowversion`) | LSN, or change tracking version | Enterprise Database |
| `mongodb` | Collections | Change streams (replica set or sharded cluster) | A field | Resume token | Enterprise Database |
| `ldap` | Entries under a base | syncrepl (RFC 4533), or the directory's change log (`cn=changelog`, OpenLDAP access log) | `modifyTimestamp`, or another ordered attribute | Sync cookie, or change number / log time | Core |
| `active_directory` | Entries under a base | DirSync | `uSNChanged` | DirSync cookie, or USN, per domain controller | Core |
| `debezium` | Change events from a Debezium Server sidecar (Oracle, Db2 and others) | Always streams | | Debezium keeps its own offsets | Enterprise Database |
| `jdbc` | Tables and queries through the JDBC bridge (Db2, Informix, Oracle, any JDBC database) | Not supported; use `debezium` | A column | Watermark | Enterprise Database |
| `csv` | A delimited file (CSV, TSV), or the newest file matching a glob | Not supported: every read is a full snapshot (`watch: true` reads again when the file changes) | | None | Core |
| `entra` | Entra ID users and groups, through Microsoft Graph | Delta queries (always streams) | | Delta link | Cloud and SaaS |
| `rest` | Records of a REST or OData service, page by page | Not supported | An "updated since" parameter in the service's own time, or OData delta links | The service's time, or the delta link | Cloud and SaaS |
| `workday`, `successfactors`, `ukg` | Workday (a RaaS report, or the staffing API's workers), SAP SuccessFactors (OData v2 entities), UKG Pro (personnel APIs), through the REST reader | Not supported | The service's "updated since" filter | As `rest` | Cloud and SaaS |
| `scim` | Nothing: a target only | | | | Cloud and SaaS |
| `dsml` | DSML v2 files in a directory or on an SFTP server: files of changes in order, snapshots as full reads (since 0.6.0) | Always streams: files are read as they arrive | | Each writer's place: its last file and sequence number (up to 0.11.0, one place for the whole directory) | Core |

Publication targets are `ldap`, `active_directory`, `scim`, `entra` and (since 0.6.0)
`dsml` connectors, and since 0.7.0 the SQL types, `jdbc` and `rest`. One
connector can be both a source and a target.

From 0.5.0 each connector type belongs to a license pack: Core is in every license, the
others are named in it. Under a license, a configuration that uses a type the license
leaves out cannot be saved or published (during the evaluation and its grace period
nothing is locked); one that already runs keeps running. Feature packs (Password Sync, High Availability, Extensibility) and
the details are in [Licensing](licensing.md#packs).

## Read modes

Every object has a `mode`:

- **`scrape`** (the default) reads everything in scope every `interval_secs`, or at the
  times of a cron `schedule`. The engine compares each record with what it staged before,
  by anchor and content hash, so only real changes go further. A record not seen in a
  full read is deleted.
- **`delta`** reads what changed since the last read, every `interval_secs`, found by a
  `watermark`. Every `full_interval_secs` (one day by default), or on `schedule`, it reads
  everything instead, which finds deletes. A database read starts from the highest
  watermark seen *before* the previous read, so a row changed while that read ran is read
  again, not missed. A row whose watermark is set before its transaction commits, and
  which commits after a read has passed that value, is only seen at the next full read:
  keep `full_interval_secs` to what that delay may cost.
- **`stream`** follows changes as they happen. On first start it reads everything, then
  follows the change feed from a position taken before the read, so nothing is missed in
  between. Each checkpoint is committed in the same write as the changes before it, so a
  restart resumes where it left off, and a change delivered twice is harmless. (0.5.0 could
  commit and acknowledge a checkpoint before changes of the source still held in its buffer,
  which were then lost if the source failed or the engine stopped; fixed in 0.5.1.)

A `csv` object is always `scrape`, an `entra` object always `stream`, and an object of a
REST connector (`rest`, `workday`, `successfactors`, `ukg`) `scrape` or `delta`, never
`stream`.

**A scheduled scrape.** An object with `schedule` reads at its next scheduled time after its
last full read. A stream's first read is recorded as a full read too, so in 0.9.0 an object
switched from `mode: stream` (or `delta`) to a scheduled scrape does not read at the start: it
shows `starting` in `syncd status` until its time comes, with nothing to say why. From 0.9.1 the engine records the mode an object had at its last full read: switched to a
scheduled scrape, it reads in full at the start, then at its scheduled times. This holds at
the first start after the upgrade too, for a scheduled scrape whose source still has a
committed position from when it streamed: one full read, once. And a scheduled scrape that
waits for its time says so (`scrape scheduled ... next read at 2026-12-10T02:00:00Z`); between
its reads it shows `idle` with the same `next read at`.

**A resumed stream with nothing to read.** A stream resumed from its checkpoint shows
`streaming` at once. In 0.9.0 that holds for PostgreSQL, but a SQL Server change data capture
stream and a MySQL binary log stream show `starting`, and an OpenLDAP syncrepl session
`reading`, until their first change; from 0.9.1 they show `streaming` at once too.
The stream itself works the same in both: only the status differs.

**Changing an object's mode or schedule in the file.** From 0.9.1 a restart with a
configuration file that computes differently runs a full sync before the sources start. An
object's `mode` counts for that. When it is read does not: a change to its `interval_secs`,
`full_interval_secs`, `poll_interval_secs`, `schedule` or `schedule_zone` alone starts none,
published or edited in the file. See
[Changing the configuration](configuration.md#changing-the-configuration).

When a stream's position is no longer available on the server (a purged binary log, CDC
cleanup, an expired resume token, a trimmed change log, a failover to a server with
different counters), the stream starts over with a full read, whose sweep finds the
deletes.

**Guards on what is read.** Four rules guard every source; most are described in
[Change safety](change-safety.md):

- From 0.11.0 a full read that finds more than half of the source's records gone is held for
  approval, also when the connector sets no `deletion_threshold` ([Every full read has a
  guard](change-safety.md#every-full-read-has-a-guard)). Where a source loses most of its records
  in the ordinary course, set `deletion_threshold: { percent: 100 }` on its connector.
- From 0.10.2 a stream whose deletes a threshold holds does not store its position meanwhile, so a
  restart reads in full again instead of losing the hold ([Deletes held on a streaming
  source](change-safety.md#deletes-held-on-a-streaming-source)).
- A full read that skips a record without its anchor deletes nothing, since the record may be one the
  engine already holds: LDAP, Active Directory and REST sources from 0.11.0, external connectors
  from 0.12.0 (before, the person could be deleted), CSV files since 0.5.1. `syncd status` shows
  how many were skipped. As long as the source sends such a record, no delete from it is applied.
  Databases and MongoDB differ: a row whose anchor column is NULL, or a document without its
  anchor field, has left the source, and its record is deleted.
- From 0.12.0 no publication is exported until every source a view uses has been read in full
  once ([Exports wait for a new source's first read](change-safety.md#exports-wait)). A source that
  cannot be read therefore stops every export. A read that ends without a record does not count,
  so a [CSV file](#csv-and-flat-files) or a [DSML inbox](#dsml-files-air-gap) that may rightly be
  empty needs `allow_empty: true`.

**Reading a source in full again.** From 0.11.0 `syncd approve "reread <connector>/<object>"`, or **Read in
full again** on the source's row of the console's engine page (operators and administrators), has a
stream or a delta source forget its position and read in full at once: after its server was
restored from a backup, or where a release note says that an earlier release missed changes.
Unchanged records write nothing, and the deletion thresholds judge what the read finds gone. It is
refused for an object in `mode: scrape` (which keeps no position), for a Debezium source and for a
receiver of signed DSML packages. After a restart during such a read, exports wait for it 30
minutes at most, and not once the source fails (from 0.12.0; before, without a limit for a
stream).

A source that fails is restarted with a wait that doubles from one second up to
`engine.source_retry_max_secs` (60 by default).

Connecting to PostgreSQL, MySQL, SQL Server or MongoDB fails after 10 seconds when the
server does not answer. The limit covers the whole connect, TCP, TLS and login, so a server
that accepts the connection and then never answers (a hung process, a proxy whose backend
is gone) fails the source, which is then restarted, instead of leaving it starting for
good. The error names the server: `postgres: db1:5432: no answer within 10s`. For MySQL the
limit also covers the binary log request and its first event; once a stream is open, a
quiet binary log is normal and has no limit. LDAP and Active Directory connections are
bounded by their `operation_timeout_secs`.

### Sources that stop answering

From 0.8.1 a source that stops answering fails, and is restarted as any failed source is
(`engine.source_retry_max_secs`), rather than holding its read open for ever:

- a PostgreSQL, MySQL, SQL Server or MongoDB read fails when no row arrives for 10 minutes;
  from 0.9.4 so do the database calls a stream makes (MySQL, SQL Server and MongoDB re-reads,
  PostgreSQL re-reads and lookups), which had no limit before, so a hung server stalled the
  stream for good (`... the database sent nothing for 600 s`);
- a SQL source waits at most 60 seconds for a lock;
- the first export after the engine starts waits for the sources it has read before for 30
  minutes at most, then exports with a warning;
- a listing of an [SDK connector](connector-sdk.md) that the engine abandoned closes its stream
  after 5 minutes;
- the [JDBC bridge](#jdbc-bridge) accepts the engine's keepalive pings, cancels a query the
  engine gave up on, and gives queries a 600 s timeout (these changes were compiled but not run
  against a database for 0.8.1).

For the entitlement catalog, 0.8.1 reads a group's members once per listing rather than once per
page (a million members over 100 pages: sorting went from 18.7 s to 0.34 s), and LDAP account
pages hold 1,000 entries.

## PostgreSQL

### What it reads

- **Tables and views** (`table: people`, `table: hr.people`) and **SQL queries**
  (`query: SELECT ...`), including joins across tables. Every column becomes an
  attribute.
- **Values.** Integers and booleans arrive typed, `bytea` as bytes, and everything else as
  its PostgreSQL text form, the same text the replication stream carries. So a row from a
  full read and the same row from the stream compare equal. Dates arrive as text unless
  listed under the object's `timestamps`.
- **TLS** through `tls: require` or `verify_full`, for both the query and the replication
  connection.

### Streaming with logical replication

```yaml
- name: hr_db
  type: postgres
  connection:
    host: hr-db.example.com
    user: syncd
    password: { env: HR_DB_PASSWORD }
    dbname: hr
    tls: verify_full
  objects:
    - type: person
      anchor: id
      table: people
      mode: stream
      cdc:
        slot: syncd_hr          # created if missing
        publication: syncd_hr_pub   # created if missing
```

On the source side:

- The server needs `wal_level = logical`, and free replication slots and WAL senders
  (`max_replication_slots`, `max_wal_senders`). Changing `wal_level` needs a server
  restart.
- syncd creates what is missing when the stream first starts:
  `CREATE PUBLICATION <publication> FOR TABLE <tables>` and a `pgoutput` slot with
  `pg_create_logical_replication_slot`. The account needs the PostgreSQL privileges for
  that (the `REPLICATION` attribute for the slot and the replication connection; for the
  publication, what PostgreSQL requires to publish those tables). Otherwise, have a DBA
  create the publication and the slot under the configured names: syncd uses existing
  ones as they are.
- A publication syncd finds already present is checked when the stream starts. Tables
  the object follows (its `table`, or the tables in `cdc.watch`) that the publication
  lacks are added with `ALTER PUBLICATION <publication> ADD TABLE <tables>`, and the
  addition is logged. When the account may not alter it, the stream fails, naming the
  missing tables and the statement for a DBA to run. A publication `FOR ALL TABLES`
  covers everything and is left alone.
- Deletes are matched by the anchor in the row before the change. Make the anchor the
  table's primary key, or set `REPLICA IDENTITY FULL` on the table.
- Each streamed object names its own slot in `cdc.slot`. A slot keeps WAL on the server while syncd is
  stopped or stalled, so watch `pg_replication_slots`, and drop a slot you no longer use.
  From 0.10.0 two streamed objects (of one connector or of two) that name the same slot on one
  database (the same host, in any case, port and database name) fail validation: the second
  stream was refused while the first held the slot, or, taking turns, each resumed where the
  other had confirmed and skipped changes.

A row whose large (TOASTed) values did not change arrives without them; syncd then reads
the row again.

**`TRUNCATE`.** Since 0.5.0 a `TRUNCATE` of a followed table **deletes the table's
entries in the targets**; 0.4.1 ignored it. When the transaction commits, the stream
reads the object in full, so rows the same transaction put back stay and the rest are
deleted, subject to the deletion thresholds. From 0.11.0 an emptied table is held for approval on
every connector; up to 0.10.2, only on one that sets a `deletion_threshold`. `syncd approve "source
<connector>/<object>"` then has the stream read the object in full at once and apply it.
A publication syncd creates publishes truncates. One created by hand without `truncate`
in its `publish` list is warned about at start (a `TRUNCATE` then goes unnoticed until the
next full read); to have it noticed:

```sql
ALTER PUBLICATION syncd_hr_pub SET (publish = 'insert, update, delete, truncate');
```

**An idle stream.** Since 0.5.0 an idle stream reports its position regularly and is no
longer restarted every five minutes; a dropped connection is noticed within about two
minutes. A stream resumed with nothing to read shows `streaming` at once.

**Since 0.5.5.** A delete whose old row lacks the anchor (a replica identity that leaves
it out) has the table read in full, with a warning saying how to fix the identity; 0.5.4
dropped such deletes. A slot that is gone, or has lost the WAL it needs, starts a full
read, and so does the first start after `syncd restore` (the slot has moved past the
backup's position). Partitioned tables stream (PostgreSQL 13 and later), `char(n)` values
arrive without their padding, and idle replication slots are named in a warning.

**An anchor that changes, from 0.11.0.** When an update changes a row's anchor, or sets it to NULL,
the record under the old anchor is deleted, whatever the table's replica identity. Before, on a
table whose replica identity leaves the anchor out (primary key `id`, anchor `email`), the record
under the old anchor stayed. For such a table the stream now keeps each row's anchor in memory
(about 155 bytes a row), and a row it has not seen since it started has the table read in full
once. An anchor in the primary key, or `ALTER TABLE ... REPLICA IDENTITY FULL`, avoids both; the
stream says so when it starts.

**Rows deleted and inserted again, from 0.12.0.** On a table whose replica identity leaves the
anchor out, a transaction that deleted rows and inserted them again (a nightly reload), read after
a restart of the engine, could have the following full read take those people for gone. They are
kept now. If you have such a table, read the source in full once after the upgrade
(`syncd approve "reread <connector>/<object>"`).

**Keys, from 0.11.0.** Boolean anchors stream as `true` and `false`, as a full read gives them, and
the `char(n)` keys of watched tables without their padding; before, the changes of such rows went
to records the full read never made. A row read again by its anchor uses the anchor's index for
integer and `uuid` columns. Other types are compared as text, which an index on `(col::text)`
serves.

### Streaming a query

A `query` object streams by following the base tables the query reads. `cdc.watch` maps
each table to how a changed row finds the query rows it affects; those rows are read again
through the query when the source transaction commits.

```yaml
- type: dept
  anchor: emp
  query: SELECT p.employee_id AS emp, d.code FROM people p JOIN departments d ON d.name = p.department
  mode: stream
  cdc:
    slot: syncd_dept
    publication: syncd_dept_pub
    watch:
      people: employee_id                         # this column is the query's anchor
      departments:                                # SQL returning the affected anchors
        key: name
        anchors: "SELECT employee_id FROM people WHERE department = $1"
```

`$1` is the changed row's `key` column, as text; cast it if needed (`$1::int`). An update
that changes a watched column, and a delete, carry the value the row had only when the table's
replica identity holds that column (its primary key, or `REPLICA IDENTITY FULL`); otherwise the
query rows of the old value are only read again at the next full read. Since 0.5.1 the stream
checks each watched table when it starts and warns, naming the table and the column, when its
replica identity leaves the column out, with the statement to run
(`ALTER TABLE ... REPLICA IDENTITY FULL`). syncd does not change the setting itself.

From 0.10.0 a source transaction that changes many watched rows is read again a part at a time:
once 10,000 changed keys are held, the query rows they affect are read before the transaction's
end, as MySQL's are, rather than every key being held until it ends. The position is still
checkpointed at the commit, and a restart before it reads them again, which changes nothing.

## MySQL and MariaDB

`type: mysql` covers MySQL 8 and MariaDB 10.5 and newer.

- **Reads** tables and queries as PostgreSQL does: integers as integers, `BINARY`,
  `VARBINARY` and `BLOB` columns as bytes, everything else as text.
- **Streaming** reads the binary log as a replica would, from the last committed file and
  position. It takes only the keys of changed rows from the log (the anchor of a table
  object, or a watched table's key column of a query object), and when the transaction
  commits reads those rows again through the object's own `SELECT`. Rows found are
  upserted; anchors with no row any more are deleted. So column types are exactly what a
  full read sees. From 0.9.4 the changed keys are read again up to 100 in one query (one at
  a time when such a query fails), rather than one round trip per key; a transaction that
  changes more than 10,000 rows has them read again a batch of 10,000 at a time, rather than
  holding every key until it commits.
- Before reading the rows again, a locking read (`LOCK IN SHARE MODE`) waits until the
  transaction holding them has committed, because the binary log can carry a transaction a
  moment before other sessions see it.

```yaml
- name: hr
  type: mysql
  connection:
    host: hr-db.example.com        # port 3306 unless set
    user: syncd
    password: { env: HR_DB_PASSWORD }
    dbname: hr
    tls: verify_full
    ca_file: /etc/syncd/hr-db-ca.pem
  objects:
    - type: person
      anchor: id
      table: people
      mode: stream
      cdc: { server_id: 4101 }     # unique among the server's replicas
    - type: contractor             # where streaming isn't possible
      anchor: id
      table: contractors
      mode: delta
      watermark: updated_at
      interval_secs: 60
      full_interval_secs: 86400
```

On the source side:

- The binary log on, in row format: `log_bin` with `binlog_format=ROW` (the MySQL 8
  defaults). The key columns must be in the row images: `binlog_row_image=FULL`, or
  `MINIMAL` when the key is the primary key.
- The account needs `SELECT`, `REPLICATION SLAVE` and `REPLICATION CLIENT`, and on MySQL
  `LOCK TABLES` (or `UPDATE`) for the locking read. Without it the read goes ahead and
  syncd logs it once.
- `cdc.server_id` must be unique among the server's replicas and other binary log
  readers.
- A position the server has already purged starts over with a full read.
- Since 0.5.1 a `TRUNCATE`, `DROP TABLE` or `RENAME TABLE` (or `ALTER TABLE ... RENAME`) of a
  table the stream follows makes it read the object in full: the binary log carries no rows for
  such a statement, so rows no longer there are found by the read and deleted, subject to the
  deletion thresholds (see [Change safety](change-safety.md#modification-and-add-thresholds)).
  A dropped table fails the read, and the stream with it, until the table is back. 0.5.0 missed
  these statements.
- A binary anchor that is not valid UTF-8 goes through a lossy conversion; select a text
  form of the key instead (`HEX(id)`).
- **A table that changes shape under a stream.** Before 0.9.4 the stream mapped result
  columns by the positions it saw when it started: a column added made the source panic and
  restart, and a column dropped, or added `FIRST` or `AFTER` another, shifted every value by
  one column, so anchors became another column's values, and the re-reads upserted wrong
  records and deleted the real ones, for the life of the stream. From 0.9.4 it checks each
  result's columns by name and, when they changed, reads again with the new ones, logging
  `the object's columns changed since its query was prepared`. The same holds for SQL Server.
- From 0.9.4 `UNSIGNED` keys are decoded from the binary log as unsigned; before, updates to
  rows whose key was past the signed range were missed.
- **From 0.12.0** a stream that catches up over an `ALTER TABLE` reads the table in full, with a
  warning in the log. Before, it could take another column for the key and lose the changes made
  before the statement. An `ALTER TABLE` that a running stream meets as it happens causes no full
  read. If a stream of yours caught up over one before the upgrade, have the source read again in
  full once. This was not tried on a live MySQL or MariaDB.

## SQL Server

`type: sql_server` covers SQL Server 2016 and newer and Azure SQL Managed Instance. Tables
and queries read like PostgreSQL's: integers as integers, `bit` as booleans, `binary`,
`varbinary`, `image` and `rowversion` as bytes, everything else as text.

**Whole decimals.** From 0.12.0 a `decimal` or `numeric` column without decimals (often an employee
number) reads as `12345`, as from every other database. Up to 0.11.0 it read as `12345.0`, in
anchors and attributes alike, and so never matched the same number from another system. A source
that already holds records spelled so keeps the old spelling, or each of them would be deleted and
added again, and logs a warning that names the columns; a new source, or one whose records are all
gone, reads `12345`. To change an older source, read the table through a query object that converts
the column (`SELECT CAST(emp_no AS bigint) AS emp_no, ... FROM dbo.emp`); when the column is the
anchor every record is then a new one, so rehearse it on another host with a restored store and
every publication in `mode: report`. A preview, an assessment and `syncd dry-run first-load`
already show `12345` for the older source, and the answers of
[resolver procedures](#registry-resolvers-stored-procedures) keep the old spelling. This was not
tried on a SQL Server.

**A database restored to an earlier point.** From 0.12.0 change data capture and change tracking
notice that the database was restored or failed over to a point before their checkpoint, log a
warning and read everything again. Before, they waited until the database had come back to the old
position and never read the changes made until then. They cannot tell once the database has gone
past that position: if the engine was stopped or cut off for that long after a restore, run
`syncd approve "reread <connector>/<object>"`. The decision is tested; a real restore was not tried.

**Keys and marks.** From 0.12.0 a key that changed only in letter case or trailing spaces no longer
leaves the old record behind (with change tracking it can stay until the next full read), and a
delta read by a `float`, `real`, `money` or `smallmoney` column no longer passes over rows because
its mark was rounded. Read a source this concerns in full once after the upgrade.

### Change data capture

Streaming polls the change tables of change data capture every `cdc.poll_ms`
(1000 ms by default). It takes the keys of changed rows from them and reads those rows
again through the object's `SELECT` (from 0.9.4 up to 100 keys in one query, one at a time
when such a query fails, and with the columns checked by name, as for
[MySQL](#mysql-and-mariadb)). Change tables hold only committed transactions.
Every capture instance of a table is read, so a second instance made for a schema change
is followed while both exist.

On the server, enable change data capture for the database and each streamed table; SQL
Server Agent runs the capture job:

```sql
EXEC sys.sp_cdc_enable_db;
EXEC sys.sp_cdc_enable_table @source_schema = 'dbo', @source_name = 'people', @role_name = NULL;
```

The account needs `SELECT` on the tables and their captured columns, and membership of the
capture instance's gating role when `@role_name` names one. If the cleanup job has removed
changes after the checkpoint (the retention is three days by default), the stream starts
over with a full read.

```yaml
- name: hr
  type: sql_server
  connection:
    host: hr-db.example.com        # port 1433 unless set
    user: syncd
    password: { env: HR_DB_PASSWORD }
    dbname: hr
    tls: verify_full
    ca_file: /etc/syncd/hr-db-ca.pem
  objects:
    - type: person
      anchor: id
      table: dbo.people
      mode: stream
      cdc: {}                      # cdc: { poll_ms: 1000 } is the default
    - type: contractor             # where change data capture isn't enabled
      anchor: id
      table: dbo.contractors
      mode: delta
      watermark: row_version       # a rowversion column
      interval_secs: 60
      full_interval_secs: 86400
```

### Change tracking

Change tracking needs no SQL Server Agent, so it also works on Express and Azure SQL
Database. Set `cdc: { change_tracking: true }`, and on the server:

```sql
ALTER DATABASE hr SET CHANGE_TRACKING = ON (CHANGE_RETENTION = 2 DAYS, AUTO_CLEANUP = ON);
ALTER TABLE dbo.people ENABLE CHANGE_TRACKING;
GRANT VIEW CHANGE TRACKING ON dbo.people TO syncd;
```

- Change tracking reports only the primary key of changed rows, so the anchor (or a
  watched table's key column) must be part of the table's primary key. The stream checks
  this, and that tracking is on, when it starts.
- The checkpoint is the database's change tracking version. A checkpoint older than a
  table's minimum valid version (the retention passed it, or tracking was switched off and
  on) starts over with a full read. So does switching between change data capture and
  change tracking.

### Windows authentication (Kerberos)

From 0.9.3. A SQL Server connection (a source, a [SQL target](#sql-tables-as-targets) or a
registry with [resolvers](#registry-resolvers-stored-procedures)) signs in with a SQL Server
login, `user` and `password`, unless it says `auth: kerberos`. Then it signs in as a Windows
account with a Kerberos ticket, through GSSAPI (MIT Kerberos), and holds no password:

```yaml
- name: hr
  type: sql_server
  connection:
    host: sql01.corp.example.com   # the DNS name the server's SPN is registered with
    dbname: hr
    auth: kerberos
    keytab: /etc/syncd/syncd.keytab
    tls: verify_full
```

- **The keytab** holds the service account's key (`svc-syncd`, with AES enabled), readable by
  the engine only; the first principal in it is the one syncd signs in as. Kerberos credentials
  belong to the process, not to a connection: every connection that names a keytab names the
  same one (validation refuses two), and syncd takes it when it starts, setting
  `KRB5_CLIENT_KTNAME` to it and keeping its tickets in memory (`KRB5CCNAME=MEMORY:syncd`)
  unless `/etc/syncd/engine.env` sets those itself; the library renews the tickets from the
  keytab. A `KRB5_CLIENT_KTNAME` set outside syncd wins over `keytab`. Without `keytab`, the
  connection uses the system's default credentials (a ticket cache kept by `k5start` or a
  similar service, or a keytab `KRB5_CLIENT_KTNAME` names).
- **Changing the keytab takes a restart.** From 0.9.4 a configuration applied through the
  control API (a publish from the console) whose Kerberos connections name another keytab,
  a first one, or none where one was named, is refused: `the Kerberos
  keytab can only be changed with a restart`. 0.9.3 accepted it, and its connections went on
  with the keytab the engine started with until the next restart.
- **`host`** must be the name the server's SPN (`MSSQLSvc/<host>:<port>`) is registered
  with, usually its fully qualified name: an IP address does not work, and `syncd validate`
  warns about one. `/etc/krb5.conf` names the realm (`dns_lookup_kdc = true` where DNS has
  the domain's SRV records), and the host's clock must be within five minutes of the domain
  controllers'. SQL Server needs a login for the account (`CREATE LOGIN [CORP\svc-syncd] FROM
  WINDOWS`) with the permissions the connector needs.
- **TLS.** SQL Server neither encrypts nor signs the session after a Kerberos sign-in: keep
  `tls: verify_full` (or `require`). `syncd validate` warns about a Kerberos connection with
  `tls: disable`, the default.
- **Refused:** `user` or `password` with `auth: kerberos`, `auth: kerberos` on a `postgres` or
  `mysql` connector, two different keytabs, and, on an engine started with `--fips`, any
  Kerberos connection ("auth: kerberos is not available with --fips"): Kerberos encrypts in the
  system's Kerberos library, outside the FIPS module. NTLM is not offered.
- **A failed sign-in** says why (no ticket, an SPN the domain does not know, a domain
  controller that does not answer, clock skew, an old key, a login SQL Server does not have)
  and what to do.
- **The system library.** The engine links the system's `libgssapi_krb5`: the `.deb` depends on
  `libgssapi-krb5-2`, the `.rpm` on `krb5-libs`, the container image carries it, and
  `syncdctl install` and `syncdctl upgrade` refuse a host that lacks it, naming the package.

The keytab, the SPN and `krb5.conf` are set up as the [Install guide](install.md) describes.
The console's connector editor has a **Sign-in** choice and a **Keytab** field (see
[User guide](user-guide.md#visual-forms)). The release's tests cover the configuration, its
validation and a sign-in without credentials failing with its explanation; no test in the
suite signs in to a domain.

### Registry resolvers (stored procedures)

From 0.9.0. A `sql_server` connector can also name **stored procedures** that
return an identifier for each record of a source object, such as the master user identifier a
registry keeps for life: `resolvers` on the connector, and `resolve` on the object of any source
connector whose records need it. The record waits (reason `registry`) until the procedure has
answered for its current arguments, and the answer becomes a record attribute that flows and
join rules read like any other. syncd only calls the procedure: it never creates, changes or
writes back an identifier.

```yaml
- name: registry
  type: sql_server
  connection: { host: registry-db.example.com, user: syncd_registry,
                password: { env: REGISTRY_DB_PASSWORD }, dbname: IdentityRegistry, tls: verify_full }
  resolvers:
    - name: muid
      procedure: dbo.usp_GetMasterId
      params: ["@EmployeeNumber", "@NationalId", "@EmployeeType"]
      result: MasterId
      bulk: { procedure: dbo.usp_GetMasterIds, param: "@Requests" }
```

- The call is `EXEC [schema].[proc] @P = @P1, ...`, every argument as `nvarchar`; the answer is
  the `result` column of the first result set. No row or NULL means the registry does not know
  the record; several different values are an error. The login needs only `EXECUTE` on the
  procedures. SQL Server 2016 and later, and Azure SQL.
- Each resolver runs `concurrency` workers (4 by default), each on its own connection, beside
  the run loop. A **bulk** procedure answers many records in one call (a JSON array in one
  `nvarchar(max)` parameter) while many wait: a first read, a refresh pass.
- A failing registry backs off from 5 seconds to 5 minutes, and holds back only new records and
  changed identifying values: a joined record keeps its last answer. Answers are kept in the
  store. Errors never carry the values asked about.
- `syncd resolver call <connector/name> <arg>...` makes one call from the engine's host;
  `syncd resolver drift` asks again about every stored answer and reports the differences.
- **Adding `resolve` to an object that is loaded already.** A record is asked about when its
  source sends it, and a stream resumed from its checkpoint or a delta read sends only what
  changes: in 0.9.0 the records already staged are never asked about (switch the object to
  `mode: scrape` for one read, or change each record). From 0.9.1 the engine looks
  through the staged records itself, at a start with a new or changed `resolve`, in every
  full sync, and when `syncd resolver ask <connector/object>` says so. See
  [Adding a registry to sources already loaded](master-user-record.md#adding-a-registry-to-sources-already-loaded).
- **Changing `resolve` or the registry on a loaded view.** A joined record stays on its
  entity while its own data is unchanged and its keys still find it: a full sync keeps the
  registry's answers, the joins and unjoins made by hand and the identity ledger. From 0.9.3
  `syncd correlation rebuild --view <view>` (or **Rebuild view** on the console's Correlation
  page) forgets them, the registry's answers for the view's sources included, and correlates
  every record again, asking the registry anew; see
  [User guide](user-guide.md#rebuild-view-designers).
- From 0.9.1 an answer is taken without the spaces around it (a `char(n)` column
  pads its values) and an empty one is unknown; a record whose arguments are all NULL is not
  asked about; and a single call that times out while others are answered is a slow call,
  asked about again after a second, not a record error.
- **From 0.11.0 a resolver need not be a SQL Server procedure.** A `postgres` connector can name a
  function (`procedure: schema.function`), a `rest` connector an endpoint (`path`), and a
  `postgres` connector can hold **syncd's own registry** (`registry:`), which issues the
  identifiers itself. All answer the same `resolve`; see
  [syncd's own registry](master-user-record.md#own-registry). Views, and other databases, are
  still not supported.
- From 0.11.0 a new configuration whose `resolve` arguments call `now()`, `uuid()` or `ulid()` is
  refused, since their answer can never be matched to the record again; see
  [Master user record](master-user-record.md#the-registrys-resolver).
- Tested end to end against SQL Server 2019 and 2022, with a login that may only execute the
  procedures, and live against SQL Server 2022 (single and bulk calls, 2,000 requests in one
  call, errors reported without values).

The procedures' contract, bulk calls, sizing and what to do when the registry fails are in
[Master user record](master-user-record.md#the-registry); the keys are in
[Configuration](configuration.md#resolvers-resolvers-and-resolve).

## MongoDB

- **An object reads one collection**, optionally narrowed by `filter` (a query document in
  extended JSON) and `attributes` (the fields to read).
- **Values.** Integers and booleans stay typed; strings and the rest are text (an
  ObjectId as hex, a date as RFC 3339, a UUID in its usual form); BSON binary is bytes.
  An embedded document's fields become `outer_inner` attributes (`name.given` is read as
  `source.name_given`), and an array becomes a multi-valued attribute.
- **Streaming** follows the collection's change stream from the last resume token. It
  takes the `_id`s of changed documents and reads them again through the object's filter:
  found documents are upserted, the others deleted. A document that stops matching the
  filter leaves the view like a deleted one. So streamed objects need `anchor: _id`. A
  resume token the server no longer holds, or the collection being dropped or renamed,
  starts over with a full read. From 0.11.0 that read is held for approval when it finds more
  than half of the documents gone, as a dropped collection's are (see
  [Read modes](#read-modes)).
- **`readPreference`.** From 0.12.0 a stream reads the changed documents, and everything at its
  first start, on the primary, whatever `readPreference` the URL gives. Before, a changed document
  was looked up on a secondary that might not have the change yet: a new document was taken for a
  deleted one, and a changed one kept its old values. A URL with `directConnection=true` to a
  secondary still reads there, with a warning in the log. If your URL names another preference
  than `primary`, read the source in full once after the upgrade. Not tried on a replica set with
  a secondary that lags.

On the source side, change streams need a replica set or a sharded cluster (MongoDB Atlas
is one). The account needs the `read` role on the database. Credentials go in `user` and
`password`, never in the URL; `mongodb+srv://` deployments need `tls: verify_full` (or
`require`). Since 0.5.1 `tls: disable`, the default, leaves TLS to the URL: a URL with
`tls=true` stays encrypted (0.5.0 turned its TLS off), and `tls: require` or `verify_full` wins
over what the URL says.

```yaml
- name: hr
  type: mongodb
  connection:
    url: mongodb+srv://hr-cluster.example.mongodb.net/?authSource=admin
    user: syncd
    password: { env: HR_DB_PASSWORD }
    dbname: hr
    tls: verify_full                # the Mozilla roots unless ca_file is set
  objects:
    - type: person
      anchor: _id                   # change streams identify documents by _id
      collection: people
      filter: '{"status": "active"}'
      mode: stream
    - type: contractor              # where change streams aren't available
      anchor: _id
      collection: contractors
      attributes: [login, name.given, name.family]
      mode: delta
      watermark: updatedAt
      interval_secs: 60
```

## LDAP directories

An `ldap` object reads the entries under `base` that match `filter` (with `scope`, `sub` by
default), with the listed `attributes` or every user attribute. Full reads use the paged
results control, 500 entries per page. `failover_urls` lists replicas tried in order when
`url` does not answer.

```yaml
- name: corp_ldap
  type: ldap
  connection:
    url: ldaps://ldap1.corp.example.com
    failover_urls: [ldaps://ldap2.corp.example.com]
    bind_dn: cn=syncd,ou=Services,dc=corp,dc=com
    password: { env: CORP_LDAP_PASSWORD }
  objects:
    - type: person
      anchor: entryUUID
      mode: stream                  # syncrepl
      base: ou=People,dc=corp,dc=com
      filter: (objectClass=inetOrgPerson)
      attributes: [uid, mail, employeeNumber, telephoneNumber, title, jpegPhoto]
```

The bind account needs read access to the entries and attributes the objects read. Since
0.5.1 an entry or a paged results control the server sends malformed fails the read with an
error instead of stopping the source's task.

**Entries without the anchor.** An entry in scope that has no value for the anchor attribute is
skipped: the engine cannot tell such entries apart. From 0.11.0 a full read that skips one
deletes nothing, since the entry may be one the engine already holds; before, it was deleted as
gone. A delta source then reads in full again at its next pass. From 0.12.0 `syncd status` says how
many entries were skipped (`N entries have no <anchor> (the anchor): they were not read`), and a
stream (syncrepl, a change log, DirSync) is read in full again a day later, until a read skips
none; the interval cannot be set. In 0.11.0 such streams went on as if the read had been complete,
and only the log said so (`a full read found entries without the anchor: nothing unseen is
deleted`), so people who had left before that read may still be in syncd and in the targets.
Give the entries their anchor or narrow the object's filter, then run
`syncd approve "reread <connector>/<object>"`. To find them, search the object's base with its
filter and `(!(<anchor>=*))`.

**Groups.** A second object can read the directory's groups (`groupOfNames`) into a view of their
own, flowing `member` and the group's `source.dn`. To compute each person's groups (`memberOf`)
from them, see [Computing memberOf from groups](rules.md#computing-memberof-from-groups).

**A private CA.** An `ldaps://` or StartTLS server's certificate is checked against the
system's trust store unless the connection names a `ca_file` (since 0.5.0): PEM CA
certificates, then the only ones trusted for that connector, such as an Active Directory
domain's own CA. The file is read at each connection, so a renewed CA counts from the
next one, and it serves reads, exports, password delivery and self-service alike. On
Kubernetes, `engine.extraCaCertificates` mounts such files under `/etc/syncd/ca`.

```yaml
connection:
  url: ldaps://dc1.corp.example.com
  ca_file: /etc/syncd/corp-ca.pem
```

**Passwords in the clear.** Since 0.5.0 a configuration that sends passwords (password
delivery, initial passwords, self-service) to a directory on another host over `ldap://`
without `starttls` no longer validates: add TLS, or set
`passwords: { allow_cleartext: true }`. A loopback address and `ldapi://` are exempt.
Active Directory never takes passwords in the clear. A password read from a vault is read
again after a refused bind, so a rotated one is picked up without a restart.

### Containers renamed in a source

Renaming a container (`ou=Contractors` to `ou=Vendors`) changes the DN of every entry
under it, but a directory reports only the container. syncrepl sends nothing for the
entries under it, delta reads miss them (their `modifyTimestamp` and `uSNChanged` do not
change), and DirSync reports the container only. Without help, the entries' `source.dn`
would stay stale until the next full read, which a stream never makes, and anything
matching on a source DN (a group's `member` values, say) would go wrong.

So an `ldap` or `active_directory` object read with `mode: stream` or `delta` and
`scope: sub` has its containers checked every `container_check_secs` (60 by default; `0`
turns it off):

- The check reads the `organizationalUnit`, `container`, `organization`, `locality`,
  `domain`, `nsContainer` and `builtinDomain` entries under the base, with their ids
  (`entryUUID`, `objectGUID` or `nsUniqueId`), and compares their DNs with the last
  check's. A change of spelling alone is not a rename.
- The object's entries under each container renamed since are read again, as updates;
  for nested renames, only those under the outermost one. Each re-read is logged:
  `container renamed in the source; its entries were read again`.
- The last check's DNs are kept as a checkpoint of their own, committed with the entries
  it read again, so a rename made while the engine was stopped is found when it starts.
- Since 0.5.1 the check also follows containers moved across the base. One moved in from
  outside has the object's entries under it read (`container moved into the base; its entries
  were read`). One moved out is found by its id where it went, and the object's entries under
  it are deleted, since they left with it (`container moved out of the base; its entries were
  deleted`). So syncrepl and DirSync streams, which report neither, no longer keep entries that
  left or miss entries that came.
- The check runs alongside the object's reader on its own connection. Either failing
  restarts both. `syncd run --once` makes no check.

A rename is found within `container_check_secs`, not at once. Containers of other object
classes are not checked; a full read still corrects their entries' DNs. Change log streams
also read the entries below a renamed container themselves; see
[Streaming from a change log](#streaming-from-a-change-log).

### Delta reads

`mode: delta` searches for entries whose `watermark` attribute is at or after the mark the
previous read took (`modifyTimestamp` by default, or another attribute with an ordering rule,
such as `entryCSN`). Since 0.5.1 the mark is taken **before** the read, as the databases take
theirs: the entries' marks alone are searched for first, and the highest becomes the next
read's starting point. A paged search is no snapshot, so 0.5.0, which kept the highest mark
the read itself saw, could skip a change made to an entry already read while later entries
were being read.

### Streaming with syncrepl

`mode: stream` without `changelog` uses the Content Synchronization Operation (RFC 4533):
one long-lived `refreshAndPersist` search per object.

- The server needs it: OpenLDAP's `syncprov` overlay, or 389 Directory Server's content
  synchronisation.
- Entries are identified by `entryUUID`, so the object needs `anchor: entryUUID`.
- Without a cookie the server sends the whole content, treated as a full read. With one it
  sends what changed since, then adds, modifies and deletes as they happen.
- OpenLDAP resumes incrementally only while the backlog fits its `syncprov-sessionlog`.
  Beyond it, the refresh falls back to present mode, which still works but sends a marker
  for every unchanged entry. Size the session log to the longest outage you want to resume
  from cheaply.
- `idle_timeout_secs` (900 by default) reconnects a session that stays silent that long; a
  quiet session is probed every minute, so a dead connection is noticed within about a
  minute.

Since 0.5.5 syncrepl against OpenLDAP reads the first time in pages and streams from the
position taken before, rather than holding the whole directory in memory. From 0.9.4 so does a
session whose cookie the server rejects (it asks for a full refresh): before, it fell back to an
unpaged refresh of the whole directory, buffered in memory, and logged `sync cookie rejected;
doing a full refresh`; it now logs `sync cookie rejected; reading everything again, in pages`.

### Streaming from a change log

For directories without syncrepl, or where it is not wanted, a streamed object can follow
the directory's log of changes instead:

```yaml
- type: person
  base: ou=People,dc=example,dc=com
  anchor: nsUniqueId
  mode: stream
  changelog: { format: changelog }    # or { format: accesslog }; base: to override
  poll_interval_secs: 5
```

| `format` | Directory | Ordered by | Default `base` |
|---|---|---|---|
| `changelog` | 389 Directory Server and Red Hat Directory Server (Retro Changelog plugin), ForgeRock / OpenDJ, Ping Directory, Oracle DSEE, Oracle Unified Directory | `changeNumber` | `cn=changelog` |
| `accesslog` | OpenLDAP with the access log overlay (`slapo-accesslog`); only successful writes are read | `reqStart` | `cn=accesslog` |

- Every `poll_interval_secs` (5 by default) the stream reads the change entries after its
  checkpoint, and reads each changed entry again with the object's base, scope, filter and
  attributes. Any anchor works, not only `entryUUID`.
- An entry still in scope is upserted. One deleted, moved out of the base, or no longer
  matching the filter is deleted. A renamed entry keeps its anchor, so the target entry is
  renamed, not replaced. Entries below a renamed container are read again where they are
  now, and from 0.9.2 so are the entries of a container moved into scope. From 0.10.0 the DNs
  the log names are compared as the engine compares DNs (case, spacing, escapes such as `\2C`
  and `\,`, the order of a multi-valued RDN's values), since the log may spell a DN otherwise
  than a search returns it; a delete of an entry the object never read, which deletes nothing, is
  logged.
- **Search by the anchor, from 0.12.0.** Before the stream deletes an entry that is no longer where
  the log says, it searches the object's base for its anchor, up to 50 entries in one search. An
  entry changed and then renamed before the engine read the second change, or a new entry with
  the anchor of a deleted one, is then found; before, the person's accounts were deleted and made
  again. **Give the anchor attribute an equality index**, and let the bind account search by it:
  without an index each of these searches makes the server look through the whole base. Where the
  server refuses the search or does not answer in time, what the log itself says left is deleted
  as before, and for any other missing entry the source fails and says why. Tested on OpenLDAP
  and 389 Directory Server.
- The bind DN needs read access to the log's entries.
- The checkpoint belongs to the server that logged it. After a failover, or when the
  server has trimmed the checkpoint's own change entry, the stream starts over with a full
  read. Without a checkpoint it reads in full, starting from the newest change number (the
  root DSE's `lastChangeNumber`); an access log has no counter, so reading starts five
  minutes before now. Since 0.5.1 a stream that resumes from the position a full read took
  checks that the log still reaches back to it (the log may have been trimmed while the engine
  was stopped), and reads in full again when it does not.
- An access log entry is keyed by when its write started (`reqStart`) but logged when it
  ends, so a long write can be logged after quicker ones a poll has read. Since 0.5.1 each poll
  of an access log reads the last minute before its position again, and skips the changes it
  applied already; a write logged more than a minute late is only seen at the next full read.

Novell / NetIQ eDirectory's change cache is not supported.

## Active Directory

`type: active_directory` reads like `ldap`, with what Active Directory does differently:

- **Full reads** are paged. A multi-valued attribute with more values than the domain
  controller's `MaxValRange` (1 500 by default), such as a large group's `member`, is read
  a range at a time. From 0.11.0 the ranges must be whole: a gap, a repeat, a missing part or
  more than 10,000 parts fail the entry, rather than reading part of the values.
- **Delta reads** use `uSNChanged` by default. Since 0.5.1 the next read starts from the
  domain controller's `highestCommittedUSN` (from the root DSE), taken before the read. USNs
  belong to one domain controller, so a checkpoint from another one (after a failover to a
  `failover_urls` entry) starts with a full read. From 0.10.2 a restart resumes from the
  checkpoint; from 0.7.0 to 0.10.1 the source read the directory in full at every start.
- **Streaming** uses the DirSync control. DirSync is polled every `poll_interval_secs`
  (10 by default). It reports only the changed attributes, so syncd reads each changed
  object again in full by its `objectGUID`. From 0.12.0 the stream asks for changes of the
  attributes the object maps, of every attribute its `filter` names, and for renames and moves
  (see below). Deletes arrive as tombstones identified by
  `objectGUID`, so streamed objects need `anchor: objectGUID`. On first start syncd takes
  a cookie for "now", reads everything, then polls from that cookie. A cookie is only
  trusted on the domain controller that issued it. Since 0.5.1 a `base` written with spaces
  after its commas (`OU=Staff, DC=corp, DC=example, DC=com`) is compared as a DN with the
  server's spelling; in 0.5.0 it turned every change into a delete. Since 0.5.5 every
  changed object is read again in the base with the object's `filter`, so an object that
  stops matching is deleted, and delta reads keep their position per domain controller
  (each reads in full once after the upgrade). Since 0.9.2 the stream reads the entries under
  a container moved into its base.
- **Binary attributes** (`objectGUID`, `objectSid`, `thumbnailPhoto` and others) arrive as
  bytes; rules turn them into text with `guid()`, `sid()`, `hex()` or `base64()`.

```yaml
- name: ad
  type: active_directory
  connection:
    url: ldaps://dc1.corp.example.com
    failover_urls: [ldaps://dc2.corp.example.com]
    bind_dn: svc-syncd@corp.example.com
    password: { env: AD_PASSWORD }
  objects:
    - type: person
      anchor: objectGUID
      mode: stream
      poll_interval_secs: 10
      base: OU=Staff,DC=corp,DC=example,DC=com
      filter: (&(objectClass=user)(!(objectClass=computer)))
      attributes: [sAMAccountName, givenName, sn, title, mail, employeeID]
```

On the source side, DirSync needs the bind account to have the **Replicating Directory
Changes** right on the domain (Domain Admins have it), as for any DirSync client. A change
waits for the next poll, so the delay averages about half the poll interval.

!!! warning "Read every streaming Active Directory source in full once after the upgrade to 0.12.0"
    Up to 0.11.0 a source with `mode: stream` did not hear of an account whose only change was in
    something the object does not map: an account that was disabled, moved to another unit, or
    left the object's filter through another attribute. Such people may still have accounts in
    your targets, and from 0.12.0 the stream finds only new cases by itself. Run
    `syncd approve "reread <connector>/<object>"` for each; the deletion thresholds judge what the
    read finds gone. A filter on a back link such as `memberOf` is still not followed by the
    stream: use delta or full reads for one. Tested on Samba AD, not on Microsoft Active
    Directory.

## Debezium Server sidecar

For databases syncd has no driver of its own for (Oracle, Db2 and the others Debezium
captures), a Debezium Server sidecar captures the changes and posts them to a `debezium`
connector through its HTTP sink.

```yaml
- name: erp
  type: debezium
  connection:
    listen: 127.0.0.1:8085          # Debezium Server posts here
    token: { env: DEBEZIUM_TOKEN }  # required beyond loopback
  objects:
    - type: person
      table: HR.PEOPLE              # schema optional, case ignored
      anchor: ID
      mode: stream                  # Debezium objects always stream
      binary: [PHOTO]               # columns Debezium sends as base64
```

- **One listener serves every object** of the connector; each object names the captured
  table its events come from. Snapshot reads, inserts and updates upsert the row after the
  change; deletes delete by the row before it. Since 0.5.1 a truncate deletes every row staged
  from the table, as a full read that finds nothing would, under the source connector's
  `deletion_threshold` (0.5.0 left the rows for a full read, which a Debezium object never
  makes). A truncate the threshold holds cannot be released by approving it, since the object
  never reads in full: its deletes wait for the next truncate. From 0.11.0 the default guard
  (more than half of the records gone) holds one on every connector: set
  `deletion_threshold: { percent: 100 }` where truncates should go through.
- **Since 0.9.2** a delete whose row before the change has no anchor is answered with an
  error, not "skipped": the sink retries it, or stops, instead of moving past a delete that
  would then be lost. Give the table a replica identity (or supplemental logging) that carries
  the anchor. An update that changes the anchor deletes the record of the old anchor.
- **From 0.12.0** an update that clears the anchor deletes the old record too, and so does one that
  changes the anchor in a row with a binary column that cannot be read (the person is kept under
  the new anchor without that column, with an error in the log). Before, such an update was
  skipped and the old record stayed, with its accounts. Debezium has to send the row as it was
  before the change. Records left behind before the upgrade stay, and a Debezium source cannot be
  read again by command: look for records whose anchor the table no longer has. Such a record goes
  when Debezium sends a delete for its anchor.
- **The first read, from 0.12.0.** [Exports wait](change-safety.md#exports-wait) for a new table
  until its first read ends: with the last row of Debezium's snapshot, or with the first ordinary
  change after it. When Debezium took its snapshot before syncd listened, have it take it anew. An
  incremental snapshot marks none of its rows as the last: once all are in, change a row of the
  table.
- **One object per table on a listener.** Of two objects that name the same table, only the one
  started last receives its events. From 0.12.0 `syncd validate` warns about such
  objects, and a source that stops takes away only its own events.
- **Delivery.** An event is answered only once the engine has committed it, and the sink
  moves its offsets only past answered events. Nothing is lost when either side stops,
  and a repeat is harmless. While an object's source restarts, its events get `503` and
  are retried. Events of tables no object reads are answered and ignored, with a warning.
- **Security.** The sink sends no credentials of its own, so the `token` goes in the URL
  path it posts to (`http://127.0.0.1:8085/<token>`). It is compared in constant time. From
  0.10.0 it is checked before any of the body is read; at most 4 requests are read and handled
  at once (Debezium Server posts one at a time), the others waiting before their bodies are
  read; a body has 120 seconds to arrive; and a request may hold up to 64 MiB, so an event with
  a large column (a photo, a document) is taken where 0.9.4 refused it over 2 MiB and the sink
  retried it for ever, holding up everything behind it.
- **Values.** Debezium's JSON carries no schema: list binary columns under `binary`, and
  dates (which Debezium sends as epoch counts) need converting in rules where a target
  needs text.

The sidecar's configuration (a commented example for Oracle with Db2 settings is in
`deploy/debezium/application.properties` in the source repository) must:

- use the HTTP sink, with `debezium.sink.http.url` ending in the token;
- send plain JSON without schemas (`debezium.format.value=json`,
  `debezium.format.value.schemas.enable=false`, and the same for keys);
- set `debezium.source.tombstones.on.delete=false` and
  `debezium.source.decimal.handling.mode=string`;
- keep retrying while syncd is down (`debezium.sink.http.retries=2147483647`), because
  Debezium Server stops when it gives up;
- include each table an object reads in `debezium.source.table.include.list`.

Run Debezium Server with a restart policy. It keeps its own offsets; the checkpoint syncd
stores is the source position of the last event, for the status. Rows deleted while
Debezium re-snapshots from scratch (after lost offsets) are not swept: its snapshot
carries no deletes.

Since 0.5.5 Debezium events of up to 64 MiB are taken, and MongoDB and Debezium sources
stop adding attribute names at 50,000. After an HA takeover a Debezium source resumes from
Debezium's own position, not the snapshot's, so changes the old engine took in after its
last snapshot are not sent again: have Debezium send the tables again with an incremental
snapshot (its signal table, `execute-snapshot`); see
[Sizing, availability and recovery](availability-and-sizing.md).
From 0.11.0 the engine records such a source as needing recovery after a takeover or a restore
(`syncd status`, `recovery required`), and holds what the thresholds judge for its publications.
Once the incremental snapshot is through, `syncd approve "recovery <connector>/<object>"`, or
**Mark recovered** on the console's engine page.

The changes of 0.12.0 were tested with Debezium's messages, not with a Debezium server.

## JDBC bridge

For any other database with a JDBC driver (Db2, Informix, Oracle, ...), a `jdbc` connector
reads through the JDBC bridge, a small Java service (Java 17 or newer) that runs the SQL
syncd builds with the database's own driver and streams the rows back over gRPC. A
publication can also write such a database's tables through it: see
[Through the JDBC bridge](#through-the-jdbc-bridge-oracle-db2).

```yaml
- name: hr
  type: jdbc
  connection:
    bridge: http://127.0.0.1:50071   # https://host:port when the bridge serves TLS
    token: { file: /etc/syncd/bridge-token }
    url: jdbc:db2://db2.example.com:50000/HR
    user: syncd
    password: { env: HR_DB_PASSWORD }
    properties:
      sslConnection: "true"
  objects:
    - type: person
      table: HR.EMPLOYEE
      anchor: EMPNO
      mode: delta                    # or scrape; jdbc objects do not stream
      watermark: LAST_CHANGED
      interval_secs: 300
      full_interval_secs: 86400
```

- **The bridge holds no configuration.** Each request names its database, so one bridge
  serves every `jdbc` connector. Put the drivers' jars in its `drivers/` directory (or
  point `SYNCD_JDBC_DRIVERS` at them) and run it next to syncd with a restart policy:

  ```sh
  bin/syncd-jdbc-bridge --listen 127.0.0.1:50071 --token-file /etc/syncd/bridge-token
  ```

  `--tls-cert` and `--tls-key` (PKCS#8 PEM) make it serve TLS. It listens on loopback
  unless it has a token.
- **Security.** Every request carries the database password, so syncd refuses a bridge
  beyond loopback without `https://` and a `token`.
- **SQL.** syncd keeps to what every database takes: a derived table without `AS`,
  `WHERE 1 = 0` to learn the columns, `MAX()` for the watermark, row limits through JDBC
  rather than `LIMIT`. Column names are the ones the database reports: Db2 and Oracle
  report unquoted names in upper case, so flows read `source.EMPNO`. Anchors and
  watermarks match regardless of case. A table name is passed as written.
- **Values.** Integers (and `DECIMAL`/`NUMERIC` with no scale up to 18 digits), booleans
  and bytes arrive typed; timestamps, dates, other decimals and the rest as text. A
  watermark is sent back to the database as its column's type.
- **Modes.** Scrape or delta only. To stream a database's changes, use a `debezium`
  connector.

!!! note "Packaging"
    The bridge is not in the release bundle or the packages yet: it is built from
    `bridge/jdbc` in the source repository (`gradle installDist`) and run on its own.

## CSV and flat files

Some systems export a CSV or TSV file to a directory, and that file is the only way to
read them. A `csv` connector reads such a file in full (keys in
[Configuration](configuration.md#csv-files-csv)):

```yaml
- name: contractors
  type: csv
  connection:
    path: /var/lib/syncd/in/contractors-*.csv   # the newest matching file
    delimiter: ","            # one character, "\t" for TSV, or auto
    encoding: utf-8           # utf-8, latin1 or utf-16
    header: true
    columns:                  # optional with a header: types for some columns
      - id
      - { name: active, type: bool }
      - { name: contract_end, type: date }
      - { name: groups, type: "multi:;" }
    watch: true               # read again when the file changes
    done_file: .done          # read only once contractors-<date>.csv.done exists
    on_error: fail            # a bad row fails the whole read
  objects:
    - type: contractor
      anchor: id              # the key column
      schedule: "*/15 * * * *"
  deletion_threshold: { percent: 20, count: 200 }
```

- **One file, read in full.** Each object is one file: its own `file`, or the
  connection's `path`. A glob reads the newest matching file, by modification time. A
  file has no change log, so every read is a full snapshot (`mode: scrape` only): the
  engine compares it with the last one and finds what was added, changed or removed. The
  connector's and the publications' deletion thresholds apply as to any full read.
  `interval_secs` or `schedule` say when it is read.
- **Parsing.** The delimiter is one character, or `auto`, which sniffs `,`, `;`, tab and
  `|` from the first lines. UTF-8 (a byte order mark is stripped), Latin-1
  (Windows-1252) and UTF-16 are read. With `header: true` the first row names the
  columns; without it, `columns` names them in order.
- **Typed columns.** Cells are text unless typed: `int`, `bool`, `date`, `timestamp`,
  or `multi:<separator>` for a cell holding several values (split and trimmed). Dates and
  timestamps are read as `timestamp()` reads text. An empty cell is no value.
- **Bad rows.** A row with the wrong number of columns, a value not of its type, or an
  empty key is a bad row. `on_error: fail` (the default) fails the whole read, so a
  half-good file never deletes half a directory. `on_error: skip` skips the row and
  counts it: the source's status shows a warning, `syncd status` prints it, and
  `syncd_source_rows_skipped_total` counts the rows. A clean read clears the warning.
  Since 0.5.1 a skipped row is no leaver: when its key cell can still be read, its record
  stays as it was; when any skipped row's key cannot be read (the wrong number of columns, an
  empty key), anyone could be in it, so that read deletes nothing (logged as `rows without a
  readable anchor were skipped; this read deletes nothing`). 0.5.0 deleted the records of
  skipped rows. From 0.12.0 the message for a value of the wrong type names the line and the
  column only; before, it quoted the value, for a sensitive column too, so logs written before
  the upgrade may hold such values.
- **A quote that is never closed.** From 0.12.0 a file with one is refused whole, with an error that
  names the line, also with `on_error: skip`, and nothing is deleted. Before, the rest of the file
  was taken for one long field and the people in it could be deleted as gone.
- **Complete files only.** The file is parsed into memory and nothing is sent until the
  end. A file whose size changes between two looks a second apart is still being
  written: the read waits up to a minute, then gives up until next time. With
  `done_file` (`.done` for `<file>.done`, or an absolute path), the file is read only
  once the done file exists, and the done file is deleted once the read is committed
  (since 0.5.5; before, straight after the read). Without a done file, a file is read once
  its modification time is 3 s old (since 0.5.5). `max_bytes` (1 GiB by default) refuses a
  larger file.
- **An empty file.** Since 0.5.5 a file with a header and no rows deletes nothing unless
  the connection sets `allow_empty: true`: far more often it is a failed export than
  everyone leaving. From 0.12.0 such a file does not count as a new source's first read either,
  so [every export waits](change-safety.md#exports-wait) for it: set `allow_empty: true` where the
  file may rightly have no rows (it still needs its header line).
- **Watch.** `watch: true` reads the file again two seconds after it stops changing, or
  when its done file appears, on top of the schedule. Fixed in 0.5.0: a done file that
  appeared just after a read had found it missing could be missed by the watch, leaving
  the file for the next scheduled read; the watch now compares with the file as that read
  judged it.
- **Probes.** `syncd test-connection` names the file, its size and age, whether its done
  file is there, the encoding, the delimiter and the header's columns, reading only the
  first 64 KiB. `syncd discover` lists the files a glob matches, and for one file its
  columns with the kind of values sampled and a few records.

The engine's user must be able to read the inbox, and to delete done files. On Kubernetes
the inbox is mounted through `engine.extraVolumes`.

## REST and OData services

Since 0.5.0. A `rest` connector reads a JSON API page by page and sends each record to the
engine as it arrives, so memory holds one page at a time. It is the reader under the HR
connectors below, which fill in what their service fixes. Keys in
[Configuration](configuration.md#rest-and-hr-services-rest-workday-successfactors-ukg).

!!! warning "Tested against fakes only"
    The REST reader and the Workday, SuccessFactors and UKG Pro presets are built from the
    vendors' published API shapes and tested against fakes of them written in the syncd
    repository (`syncd-fakes rest`, `workday`, `successfactors`, `ukg`). **None has run
    against a real service or tenant.** Nightly tests against real tenants exist, and run
    only once their credentials are configured in the syncd repository; at release they
    were not. Treat these connectors as unverified until you have tried them against your
    own tenant.

```yaml
- name: hr
  type: rest
  connection:
    url: https://api.example.com/v1     # object paths are relative to it
    auth:
      token: { env: HR_TOKEN }           # or basic, oauth2; api_key may go with any
    rate_limit: 10                       # requests per second, over every object
    max_concurrency: 2
  objects:
    - type: person
      anchor: id
      mode: delta
      interval_secs: 60
      full_interval_secs: 86400
      rest:
        path: /people
        records: $.data
        paging: { style: next_link, next: $.links.next }
        fields:
          id: $.id
          givenName: $.name.first
          mail: $.emails[?(@.type=='work')].value
          hired: { path: $.hireDate, type: timestamp }
        delta:
          query: { updated_since: "{since}" }
          modified: $.updatedAt
        deletes:
          tombstone: { path: $.deleted }
```

- **Signing in.** A bearer `token`, `basic` credentials, or `oauth2`, with or without an
  `api_key` header beside it; or a client certificate alone (`tls.client_certificate_file`
  and `tls.client_key`). `oauth2` takes the grants `client_credentials` (with a client
  secret or `private_key_jwt`), `refresh_token`, `jwt_bearer` and `saml2_bearer`. The
  token is renewed a minute before it expires and once after a `401`. From 0.12.0 requests
  refused at the same moment share one new token, and wait for one timeout together when the token
  service does not answer; before, each fetched its own, which a service that accepts only its
  newest token refused.
- **Records and fields.** `records` is the JSON path to the array of records in a page;
  `fields` maps each attribute to a JSON path in the record, with a `type` (`string`,
  `int`, `bool`, `timestamp`, `list`). Timestamp fields arrive typed: rules compute with
  them, LDAP targets get GeneralizedTime, `effective()` reads them. Paths are a subset of
  JSONPath, enough to flatten a nested array "where a field is a value"
  (`$.emails[?(@.type=='work')].value`).
- **Paging** in seven styles: `none`, `next_link`, `link_header`, `offset`, `page`,
  `odata` (`@odata.nextLink` or `__next`) and `cursor`. Offsets count records as they are
  when each page is asked for, so a record removed from an earlier page during the read
  would shift the next one back onto a page already read. Since 0.5.1 offset paging asks for
  the last tenth of each page again with the next (one record when no `page_size` is set),
  and when a page finds none of those records again, records moved between the pages: the
  read is cancelled and deletes nothing (`records moved between two pages of the read`).
  Page-number paging (`page`, UKG Pro's) has no such overlap. From 0.9.2 it sees records move
  by the `total` changing between pages, a record found on two pages, or fewer records read
  than the first `total` said, and the read then ends deleting nothing; the next read takes
  them. Without a `total` it cannot see a record go: give the service's count as `total`, or
  page by `offset` where the service has it.
- **Pages a service caps, from 0.11.0.** `page` and `offset` paging count the records each page
  held, not pages times the page size, so a service that sends 50 records when 100 are asked for
  is read to its `total`; before, a read could end after the second page. A read that ends short of
  the `total`, or a numbered page answered again, is incomplete: a full read deletes nothing, and
  a delta read or a listing of deletes fails and keeps its position.
- **Empty pages with `cursor` paging, from 0.12.0.** A page without a record that still has a cursor
  is followed like any other. Before, the read ended there and counted as complete, so a full read
  deleted every later record. A page with the cursor it was asked with ends the read. A hundred
  empty pages in a row, each with a new cursor, end it as incomplete, so no delete is ever applied
  from a service that gives a new cursor on every empty page at its end.
- **Records without the anchor.** From 0.11.0 a full read that finds a record it cannot name (not an
  object, or without its `anchor`) skips it and deletes nothing, and a delta object reads in full
  again at its next read.
- **Changes** (`mode: delta`). The object is read in full first and every
  `full_interval_secs` (or on `schedule`); in between, a delta read adds `delta.query`
  with `{since}`: the **service's own time** at the start of the last read (from its
  `Date` header or a body field), less `overlap_secs` (60). The engine's clock is never
  used, so a service whose clock disagrees with the engine's loses nothing. Records read
  again in the overlap with an unchanged `delta.modified` stamp are not sent again.
  `delta.style: odata` follows the service's delta links instead. The position is a
  checkpoint, so a restart resumes without a full read. Since 0.5.1 an OData `$filter` a
  delta read adds is joined with `and` to one the object's `query` already has, as
  SuccessFactors' delta does; 0.5.0 sent two, which a service refuses or reads only one of.
- **Deletes.** A full read deletes what it no longer finds, under the source's deletion
  threshold. A delta read finds deletes sooner with `deletes.tombstone` (a field that
  marks a deleted record) or `deletes.endpoint` (a "deleted since" listing).
- **Throttling.** `429` and `503` wait for `Retry-After` (five minutes at most) or a
  growing pause, and are tried again up to `max_retries`, as are server errors and
  answers that do not come. Throttled requests are counted (`throttled=` in
  `syncd status`, the metric `syncd_source_throttled_total`). A read that still fails
  ends where it is: nothing is deleted, and the source is restarted as any source is.
- **Paging, since 0.5.5.** A source without a total count asks for one more page after a
  short one and stops at an empty page, since a service may send fewer records than asked
  for. An answer with nothing where the records are is an error, not an empty page; a page
  answered again, or a next link that repeats, fails the read instead of looping; and a
  next-page or delta link is followed only on the service's own origin. From 0.11.0 an object's
  `path` that leaves the origin (`//host/...`) is refused too.
- **Since 0.9.4** an answer larger than 64 MiB is an error rather than a body held whole in
  memory, and an object without `fields` (whose records' top-level fields become attributes) stops
  taking new names once the engine knows 50,000 attribute names: values of fields with new
  names are left out, with a warning.
- **Probes.** `syncd test-connection <connector>` signs in and reads the first page of the
  first object; `syncd discover <connector>` lists the objects and samples one. In the
  console, the connector form has the connection fields, the object's path (or report,
  entity, resource), records and read mode; fields, paging, delta and OAuth grants are
  edited in the YAML tab.

Not built: queries sent as a `POST`
body, and JSONPath beyond the subset (no recursive descent, slices or other
expressions). A report that comes as one answer, rather than in pages, is held in memory
while it is parsed.

### HR services: Workday, SuccessFactors, UKG Pro

The three presets are the REST reader with their service's paths, paging, delta filter
and token endpoint filled in; anything the configuration sets wins, so each assumption
below can be overridden.

| Type | Connection | Objects | Preset |
|---|---|---|---|
| `workday` | `url` (the tenant's services host), `tenant`; `auth.oauth2` with `grant: refresh_token` (an API client for integrations, `client_auth: basic`) or `jwt_bearer` (an x509 API client; audience `wd2`, subject the integration system user) | `rest.report: <owner>/<report>` (a RaaS custom report, the recommended path), or `rest.resource: workers` (the staffing REST API, full reads only) | Token endpoint `<url>/ccx/oauth2/<tenant>/token`; a report at `/ccx/service/customreport2/<tenant>/<owner>/<report>?format=json`, records `$.Report_Entry`, `mode: delta` by an `Updated_From` prompt; workers at `/ccx/api/staffing/v6/<tenant>/workers`, 100 a page |
| `successfactors` | `url` (the data center's API server), `company_id`; `auth.basic` (sent as `<user>@<company id>`) or `auth.oauth2` with `grant: saml2_bearer` (an assertion from the instance's `/oauth/idp`, or one made elsewhere) | `rest.entity`: one OData v2 entity per object (`PerPerson`, `PerPersonal`, `EmpEmployment`, `EmpJob`, `PerEmail`, ...), joined by the view | `/odata/v2/<entity>`, `$format=json`, records `$.d.results`, OData paging, `mode: delta` by `lastModifiedDateTime` |
| `ukg` | `url` (the tenant's service host); `auth.basic` (a web service account) **and** `auth.api_key` (the customer API key, sent as `US-Customer-Api-Key`) | `rest.resource`: `person-details`, `employment-details`, ..., joined by the view on `employeeId` | `/personnel/v1/<resource>`, `page` and `per_Page` paging (100 a page), `mode: delta` by `changedSince` |

```yaml
- name: workday
  type: workday
  connection:
    url: https://wd2-impl-services1.workday.com
    tenant: acme
    auth:
      oauth2:
        client_id: <API client id>
        grant: refresh_token
        client_auth: basic
        client_secret: { env: WORKDAY_CLIENT_SECRET }
        refresh_token: { env: WORKDAY_REFRESH_TOKEN }
  objects:
    - type: worker
      anchor: Employee_ID
      mode: delta
      interval_secs: 300
      full_interval_secs: 86400
      rest:
        report: ISU_syncd/Workers_for_syncd
        fields:
          Employee_ID: Employee_ID
          givenName: Legal_Name_First_Name
          hired: { path: Hire_Date, type: timestamp }
          leaves: { path: Termination_Date, type: timestamp }
        delta:
          modified: Last_Updated
```

- **Effective dates.** Hire and termination dates are fields of the report (or of
  SuccessFactors' `EmpEmployment`), typed as timestamps, and rules follow them with
  `effective()`, which the engine evaluates again at the instant it changes, whether a
  read happens then or not. `examples/workday-to-openldap.yaml` in the source
  repository has an account appear three days before the hire date and go through a
  staged leaver policy after the termination day, with golden tests at three instants.
  See [Effective dates](rules.md#effective-dates).
- **Not built:** Workday's SOAP `Get_Workers` (a RaaS report covers effective dating and
  incremental reads); SuccessFactors `$expand` (the view joins the entities instead),
  signing a SAML assertion locally and SAP's X.509 grant, and future-dated `EmpJob` rows
  (one record per anchor is kept, the last read); OAuth against UKG's own endpoints (it
  is a setting, never tried, even against a fake).
- **Assumed, and settings:** the report's field names and its `Updated_From` prompt are
  the report author's; SuccessFactors' paging by `__next` on every entity (some need
  `paging=snapshot` or `customPageSize` in `rest.query`); UKG's `changedSince`
  parameter, its `per_Page` spelling and the field names. The syncd repository's
  `docs/progress/phase6/hr-saas-sources.md` lists every assumption. SuccessFactors and
  UKG Pro have no tombstones here: deletes are found by full reads.

Setting up the tenant side (Workday's integration system user and API client,
SuccessFactors' OAuth client, UKG's web service account) is described in the syncd
repository's `docs/connectors/workday.md`, `successfactors.md` and `ukg.md`.

## Binary values and dates from sources

- **Binary data** passes through rules as bytes. Connectors recognise binary columns by
  type (`bytea`, `BLOB`, `varbinary`, BSON and JDBC binary). LDAP and Active Directory use
  a built-in list (`objectGUID`, `objectSid`, `sIDHistory`, `mS-DS-ConsistencyGuid`,
  `thumbnailPhoto`, `jpegPhoto`, `photo`, `userCertificate`, `userSMIMECertificate`, the
  CA and revocation list attributes, and others), any `;binary` attribute, and the
  object's `binary` list for schema extensions. Debezium columns need `binary`. Anchors
  stay text.
- **Dates** arrive as text by default, because typing them for everyone would change
  values flows copy to targets as they are. Rules read the text with `timestamp()`, and a
  comparison with a timestamp reads it automatically. An object's `timestamps` list types
  the listed attributes or columns when a record arrives, so rules get a timestamp and
  LDAP targets get GeneralizedTime. Turning it on for an object already synced makes each
  of its records read as changed once. A REST connector's fields typed `timestamp` arrive
  typed the same way.

See [Dates and times](rules.md#dates-and-times) and [Binary values](rules.md#binary-values).

## LDAP and Active Directory as targets

A publication writes a view's entities to an `ldap` or `active_directory` connector. The
target needs no `objects` unless it is also read. SCIM applications and Entra ID are
targets too; see [SCIM targets](#scim-targets) and
[Microsoft Entra ID](#microsoft-entra-id).

### How the writer works

- **Desired state, minimal operations.** For each entity the engine builds the target entry
  (DN, object classes, attributes) and compares it with what it last exported to that
  target. It sends only the difference: an add, a modify (replace for single-valued
  attributes, add and delete of values for those in `attributes.multi_valued`), a modify
  DN for a rename or move, or a delete.
- **Order.** Parents are written before children. With `create_containers`, missing
  parents are created on demand, as many levels as are missing. With
  `remove_empty_containers` as well, the containers syncd created are deleted once the
  batch has left them empty; see
  [DN template](configuration.md#dn-template).
- **Concurrency.** Up to `max_inflight` entities (32 by default) are written at once over
  a single multiplexed connection, under an adaptive limit. From 0.10.0 that limit, the
  publication's **export window**, starts at 8 writes in flight and grows by one after each
  window's worth of writes the directory took without saying it was loaded, while their average
  time stays within one and a half times the directory's usual; it is halved when the directory
  answers that it is busy, unavailable or at an administrative limit, and never exceeds
  `max_inflight`. A loaded directory then gets fewer writes at once and the queue slows, instead
  of writes being refused into the dead-letter queue. A write the directory refused as loaded is
  sent once more after a pause of 125 to 250 ms (spread, so that writes refused together are not
  sent together); only a second refusal is a dead letter.
- **Converging.** An entry that already exists is updated in place, a delete of a missing
  entry succeeds, and a value-level modify that no longer fits the live entry is retried
  as a replace.
- **The entry's id is checked first, from 0.11.0.** Before a write to an entry it exported, the
  engine checks that the entry at the DN has the id it recorded (see [Entries moved or
  renamed](#entries-moved-or-renamed-in-the-target)): in the write itself where the directory
  supports the assertion control (RFC 4528, as OpenLDAP does), else by reading the id just before.
  Up to 0.10.2, when someone had moved an exported entry and created another at its old DN, the
  next modify or delete was written to that other entry.
- **Failures.** Exports that keep failing go to the dead-letter queue (`syncd dlq`, and
  the console), from where they are retried or discarded. From 0.11.0 a write the target gave no
  result for is a dead letter whose error begins `outcome unknown:`, for an operator to look at. Since 0.5.5 a batch whose writes
  all failed because the connection closed while idle is written again on a new
  connection.
- **Large changes, since 0.5.5.** A change of more than 1,000 values of an attribute goes
  in modifies of 1,000, and a leaver is taken out of a group too large to list its members
  (Active Directory's ranged `member`) by its DN. **From 0.10.0 a group written in full** (a
  replace of more than 1,000 values: a drift revert, `syncd push`, a startup check) is sent as
  the difference from the values the entry holds, read from the directory: the adds, then the
  deletes, each in chunks, so no value that stays is ever removed, whichever modify fails. Up
  to 0.9.4 it was a replace of the first 1,000 members followed by adds of the rest: until the
  last add the group held 1,000 members, and a failure part way left it cut short. Values are
  compared as DNs when they are DNs (`CN=Bob,OU=X` holds `cn=bob,ou=x`); from 0.11.0 only for attributes that hold DNs, so that a
  change of case in any other value is written. From 0.10.0 a leaver
  leaves its groups without the engine reading every member of each. DNs compare unescaped (`\,` and `\2C`
  are the same; a multi-valued RDN's values in any order), so a member the server spells in
  hex is no longer taken for a manual member and removed by the group drift check.
- **A target that is down at start.** Since 0.5.1 an LDAP or Active Directory target that
  cannot be reached when the engine starts or reloads (refused, unanswered, a name that does
  not resolve) is reported down (`the directory cannot be reached; starting with it down`) and
  connected later, as one lost while running is, with a wait that doubles from one second up
  to a minute; its exports wait meanwhile. 0.5.0 failed the start, so a publish during a
  target's outage rolled the configuration back. A refused bind or an untrusted certificate
  still fails the start, and `syncd run --once` still fails at once.
- **Reconciliation.** Every `engine.reconcile_interval_secs` the engine plans every entity
  of every publication against what it exported, and `syncd reconcile` does it on
  demand. With `drift` set, entries are also read back from the target; see
  [Drift detection](configuration.md#drift-detection-drift).
- **Entries nobody manages.** Since 0.5.0, after each scheduled drift check (and with
  `syncd unmanaged`), the engine lists the target's entries of the publication's object
  classes under its base with a read-only paged search, and reports those no publication
  exported, and members of privileged groups no rule accounts for (through nested groups
  in Active Directory). Nothing is written; `syncd adopt` takes an entry over. See
  [Unmanaged entries](configuration.md#unmanaged-entries-unmanaged).

The bind account needs the rights to add, modify, rename and delete entries under the
publication's DNs (and to create containers, with `create_containers`, and delete them,
with `remove_empty_containers`), and read access there for adoption and drift checks,
and to the entries' ids (below).

### A target that lost its data

From 0.9.2. A reconciliation and a full sync plan against what syncd recorded as exported,
not against the target, so a directory whose database was deleted and created again gets
nothing back from them. Two things put it back:

- **A write that meets a missing entry adds it again.** A modify already did; from 0.9.2 a
  rename and an enable or disable do too (a leaver's entry deleted by hand is not added back).
  A missing parent that the publication does not create is named in the error, with how to
  have syncd create it, rather than a bare `rc=32`; a change to a large group missing from the
  target is written in full at the next attempt.
  From 0.12.0 an account added again this way also goes back into its computed groups and into the
  groups access grants gave it, where the target tells by its id that it is another entry (LDAP,
  Active Directory, SCIM and Entra ID; not a SQL table). Up to 0.11.0 it stayed without them while
  syncd showed it as a member, so check the groups once after the upgrade: `syncd check-drift
  --publication <name>` for computed groups, `syncd push <publication>` for granted memberships
  too. What other entries say about the account, such as their `manager`, needs `syncd push`.
- **`syncd push <publication>...`** (or `--all`; **Push** and **Push all** on the console's
  engine page) reconciles the publication, so the changes it owes go through their usual
  gates, then writes every entry it exported that is still in scope as its whole entry, and
  its computed groups in full: what the target lacks is added, what differs is overwritten.
  It shows what it will write and asks first (`--yes` without a terminal), and
  `--create-containers` creates the missing parents whatever the publication's
  `create_containers` says. Entries it adds get the publication's initial password (on Active
  Directory an account is added disabled and enabled once it has one), and the memberships the
  governance layer delivered are written with the entry. A group is written without the
  members the push did not write (quarantined, held, failed); the next group pass adds them.
  A write that fails goes to the dead-letter queue, marked, and `syncd retry`, the next
  reconciliation and a restart write it whole again until it succeeds. A target that is held
  or unreachable refuses the push; one that goes down part way stops it. A push does not count
  against the modification or addition threshold, a canary or the change window, and leavers
  and quarantined entities are not pushed.

Which targets take a push: LDAP and Active Directory (an entry is found by its recorded id
and put back, or converged where it is: the exported attributes replaced, missing object
classes added); SQL tables (a row there is updated, see [SQL tables as targets](#sql-tables-as-targets));
SCIM and Entra ID (the resource the recorded id names is converged, renamed at the target or
not, and created only once it is gone); external connectors (the protocol's add takes over an
entry already there with the key); REST targets only with `rest.find`; and not DSML files,
where an add fails on the far side for an entry the directory there has (use
`full_snapshots` and a reconciliation instead). On LDAP, Active Directory and SQL, attributes
the publication maps that have no value are cleared on an entry that is there.

### Entries moved or renamed in the target

The engine finds an exported entry by the DN it last wrote it at. When someone else (an
administrator, another tool) moves or renames the entry in the target, that DN no longer
exists. So the writer also records the target's own id of each entry it exports:

| Directory | Id |
|---|---|
| Active Directory | `objectGUID` |
| 389 Directory Server, Red Hat Directory Server | `nsUniqueId` |
| OpenLDAP, Ping, UnboundID and any other | `entryUUID` (RFC 4530) |

The directory is the one the target's `profile` names, or the one detected when it
connects. The id is read after an entry is added, or after the first write of an entry
exported before 0.3.0. It is kept in the exported state, never written to the target or
shown as an exported attribute. Reading it is best effort: a target that does not give it,
or does not let the account read it, works as without it.

An entry not at its DN is then looked for by its id: on Active Directory with a base search
for `<GUID=...>`, elsewhere with a subtree search for `(entryUUID=...)` or
`(nsUniqueId=...)` in the entry's naming context.

| Operation | With the entry found elsewhere |
|---|---|
| Modify, enable, disable | The entry is moved back to the DN the publication places it at (containers created with `create_containers`) and changed there. |
| Rename | The entry is renamed from where it was found. |
| Delete | The entry is deleted where it was found. |
| Add, with a known id (drift reverting a missing entry) | The entry is moved back and converged, not added a second time. |

**Another entry at the DN, from 0.11.0.** When the entry at the DN has another id than the one
recorded, nothing is written to it. A delete or a disable acts where the id finds the exported
entry, or is skipped when it is gone. A modify or a rename that cannot tell which entry is meant
fails with `<dn> is held by another entry (...)`, as a dead letter. Decide which entry should have
the DN: change the publication's DN or the source data, or move the other entry away, then
`syncd retry`. When the target had lost its entries, the entry at the DN can be one syncd added
again itself, just before it stopped: the exported entry is then `not found by its id`, for many
entries at once. Check a few, delete those entries in the target, then `syncd retry`. Up to 0.11.0
this could also happen when the new entry's id could not be read; from 0.12.0 the lost id is then
forgotten.

An entry found nowhere is added again. Each case is logged as a warning naming both DNs.
Two entries with the same id fail the export with both DNs, into the dead-letter queue.
Adoption compares DNs as DNs, so a DN spelt differently (spaces after commas, escapes) is
not taken for one elsewhere.

- An entry exported before 0.3.0 and not written since has no id yet, so a move made
  before its next write is handled as before: a second entry is added, or the export is
  dead-lettered.
- A drift check still reports an entry moved by hand as missing. With `revert`, the revert
  puts it back as above.

### Renames into a DN that is taken

- **Swaps and chains.** When an entry's new DN is held by another entry that the same
  batch renames away (two people swapping names, or A renamed into B's DN while B moves
  on), the writer parks the entry under an RDN of its own, its RDN with `~` and the
  entity's number appended (`CN=Jon Smith~1a`), in its own container. Once the batch's
  other entries are written, it renames the parked ones to their DNs, in rounds while any
  succeeds, so chains complete one link a round. One that still cannot move (the other
  entry's export failed) is renamed back and fails as before. Parking is logged:
  `rename blocked by an entry this batch renames away; parked until it has moved`.
- **Moves aside.** `move_to` and `disable_and_move_to` keep the entry's RDN. When a leaver's
  RDN is already taken in that container (a second `CN=Bob Ray`, a reused `uid`), the
  entry gets an RDN of its own (`uid=jdoe~1a,ou=Disabled`), logged as a warning. The engine
  records it there, so it is not moved again while out of scope; coming back into scope
  renames it to its own RDN again. Since 0.9.2 a move aside replayed after its answer was lost
  no longer loops, or records the leaver at another leaver's DN.
- **Anything else** renamed into a taken DN still fails: an entry the batch does not move
  away is a real conflict, such as two entities computing one DN, or an entry nobody
  manages.
- **A replayed rename** counts as already done only when the entry at the new DN has the
  entry's id.
- **A new hire at a leaver's DN.** Since 0.5.1, when a batch moves a leaver away from a DN
  (`move_to`, a rename) and adds a new entry at that DN, the add waits until the leaver has
  moved; added first, it would have found the leaver's entry there and taken it over. If the
  leaver's move fails, the add is tried again with the next batch.

The halves of a swap that reach the writer in different batches still fail the first
time; `syncd retry` puts the dead letters in one batch, which resolves them. A crash while
an entry is parked leaves it at its parked DN, where the replay finds it by its id; without
an id, the export fails with "no such object". While parked, the entry's RDN attribute
holds the parked value.

### Changes of case

A change of case in the attribute an RDN is built from (`jdoe` to `JDoe`) is a rename: the
entry's DN and its RDN attribute both take the new case, and groups naming the entry
follow. OpenLDAP, 389 Directory Server and Active Directory all take it, from a source
modify DN or from a database change. A change of case in a parent only (`ou=Research` to
`ou=research`) renames nothing: parents compare as DNs, case-insensitively, so the entry
stays under the container as it is spelt in the target.

### Renames in groups that grants write to

In a directory whose groups do not follow a rename, and in groups that list logins (`memberUid`),
the engine replaces the old name in the groups that access grants gave. From 0.12.0 the new name is
added first, and an old name that cannot be removed (the group would lose its last member, say)
stays on record: the grant reads `failed`, and the removal is tried again each time the person is
exported. The bind account must be allowed to read the groups' members. Up to 0.11.0 the grant read
`applied` and nothing removed the old name, not even the end of the grant: whoever is given that
name later has the access. After the upgrade, look for members of such groups that name no account,
or an old login, and remove them by hand.

### Target profiles

LDAP leaves some things to each server, such as how an account is disabled. An `ldap`
connector's `connection.profile` names the server; `active_directory` connectors have
their own type.

| Profile | Server | `deprovision: disable` sets |
|---|---|---|
| `generic` (default) | Standard LDAP only | Not available |
| `openldap` | OpenLDAP with the ppolicy overlay | A permanent `pwdAccountLockedTime` (`000001010000Z`) |
| `389ds` (alias `rhds`) | 389 Directory Server, Red Hat Directory Server | `nsAccountLock: TRUE` |
| `unboundid` (aliases `ping`, `pingdirectory`) | Ping Identity Directory Server, UnboundID | `ds-pwp-account-disabled: true` |
| *(type `active_directory`)* | Active Directory | The ACCOUNTDISABLE bit of `userAccountControl`, read first so the other flags stay |
| *(type `scim`)* | A SCIM application | `active: false` |
| *(type `entra`)* | Entra ID | `accountEnabled: false` |

With `deprovision: disable` (or `{ disable_and_move_to: <container> }`), an entity that
leaves scope or is deleted has its account disabled and the entry kept and managed. Changes
while it is out of scope are not written. An entity that comes back is moved back,
updated and enabled again. A marker in the exported state, never written to the target,
records that the entry is disabled.

```yaml
- name: openldap
  type: ldap
  connection:
    url: ldaps://ldap.example.com
    bind_dn: cn=syncd,ou=Services,dc=example,dc=com
    password: { env: TARGET_LDAP_PASSWORD }
    profile: openldap
```

A staged leaver policy (`disable_after`, `strip_groups_after`, `move_to`,
`delete_after`) disables, strips the groups syncd manages, moves and deletes at set times
after the entity left; see [Change safety and lifecycle](change-safety.md#staged-leaver-policy).
Since 0.5.0, `strip_unmanaged_groups` takes the leaver out of groups syncd does not
manage too, except `keep_groups` (LDAP and Active Directory targets; tested on OpenLDAP
only), and an entity added at the DN of a leaver's disabled entry takes the entry over
and enables it (a leaver moved aside is not taken over).

### Active Directory targets

- `create_containers` can create `cn=` parents as `container`, as well as `ou=`, `o=`,
  `l=`, `dc=` and `c=` parents.
- Groups are ordinary publications of a group view with `member` as a reference, or
  computed groups with `object_classes: [group]` and `when_empty: keep`.
- Accounts can be created with a password (below), and captured password changes are
  delivered as `unicodePwd`; see
  [How a change travels](password-sync.md#how-a-change-travels). Both need
  `ldaps://` or `starttls`; a domain whose certificate comes from its own CA needs that
  CA in the connection's `ca_file` (since 0.5.0) or the system trust store.
- Since 0.9.2 whether a connection is encrypted is taken from the URL actually connected,
  failover URLs included: a publication that sets passwords (`passwords.initial`, a password
  sync) refuses a plain-LDAP URL among its `failover_urls` unless it uses `starttls`. Before,
  the writer judged by the first URL, and sent passwords in clear after a failover to a
  plain-LDAP server.
- Disabling and enabling read the `userAccountControl` the directory holds and set or
  clear ACCOUNTDISABLE on it, so the other flags stay, whether mapped or set by hand.
- Since 0.9.2 a large group is added or converged in chunks: Active Directory refuses more
  than 5,000 values in one request. An account added again (by a push, or a write that met it
  missing) is added disabled and enabled once it has its password, as a new one is; before, it
  was added enabled with no password, or refused when the publication maps
  `userAccountControl`. The search for a leaver's groups is paged, so a leaver in more groups
  than one answer holds (1,000 on Active Directory) is taken out of them; it failed before.
- Since 0.5.1 drift checks read every member of a large group, which Active Directory sends a
  range at a time (`member;range=0-1499`); 0.5.0 took such a group for one without
  members. A drift read that loses its connection marks the target down, as an export does.
- `writeback` is refused for Active Directory targets, which have no change log syncd can
  read.

```yaml
- name: people_to_ad
  view: people
  target: ad
  filter: e.status != "terminated"
  dn: CN={cn},OU={department},OU=Synced,DC=corp,DC=example,DC=com
  create_containers: true
  object_classes: [user]
  attributes:
    cn: e.displayName
    department: e.department
    sAMAccountName: e.login
    userPrincipalName: e.login + "@corp.example.com"
    givenName: e.givenName
    sn: e.sn
    userAccountControl: e.accountControl
  references:
    manager: manager
  deprovision: { disable_and_move_to: "OU=Disabled,OU=Synced,DC=corp,DC=example,DC=com" }
```

### Active Directory conveniences

Publishing to Active Directory means writing the same attributes the same way every time.
A publication to an `active_directory` target can say what it means instead, and the
engine writes the attributes (keys in
[Configuration](configuration.md#active-directory-conveniences)):

```yaml
- name: people_to_ad
  view: people
  target: ad
  dn: CN={displayName},OU=Staff,DC=corp,DC=example,DC=com
  object_classes: [user]
  attributes:
    cn: e.displayName
    givenName: e.givenName
    sn: e.sn
    displayName: e.displayName
  sam_account_name: { from: e.login, max_length: 20 }
  user_principal_name: { from: e.login, suffix: corp.example.com }
  exchange:
    proxy_addresses: { primary: e.mail, aliases: e.aliases, keep_existing: true }
    mail_nickname: e.login
    target_address: '"SMTP:" + e.login + "@example.mail.onmicrosoft.com"'
  account_control:
    flags: [NORMAL_ACCOUNT]
    password_never_expires: e.status == "leave"
    must_change_password: "false"
  home:
    directory: '"\\\\files.corp.example.com\\home\\" + e.login'
    drive: "H:"
  drift:
    attributes: { proxyAddresses: revert, pwdLastSet: accept }
```

| Block | Writes |
|---|---|
| `exchange.proxy_addresses` | `proxyAddresses`: one upper-case `SMTP:` primary, then the lower-case `smtp:` aliases sorted, duplicates and the primary itself left out. With `keep_existing` (the default) the attribute is diffed as a set, so `x500:`, `X400:`, `SIP:` and addresses other tools put there stay, and only syncd's own are added and removed. `false` replaces the whole attribute. |
| `exchange.mail_nickname`, `target_address` | `mailNickname`, `targetAddress`, as given. |
| `account_control` | `userAccountControl` from flag names (or an int expression), `NORMAL_ACCOUNT` when unset; `password_never_expires` sets or clears `DONT_EXPIRE_PASSWORD`; `must_change_password` writes `pwdLastSet` `0` (change at next logon) or `-1`. Once the person changes their password the directory keeps its own clock in `pwdLastSet`, so a drift policy of `accept` suits it. |
| `home` | `homeDirectory`, `homeDrive` (a letter and a colon), `profilePath`, `scriptPath`: plain attributes. No share is created. |
| `user_principal_name` | `userPrincipalName` as `<from>@<suffix>`. |
| `sam_account_name` | `sAMAccountName`, cut to `max_length` characters (20, the directory's limit, at most). With `on_conflict: unique` (since 0.5.0), a second holder of a name gets a counter. |

Each block is sugar for the attributes it writes. The planner, drift checks, adoption,
the object explorer and previews see plain attributes, so a drift policy or an `adopt`
match may name them. Drift on `proxyAddresses` compares the address without case and the
prefix with it, so `SMTP:` (the primary) and `smtp:` (an alias) differ. The same
functions are available in rules: `uac()`, `uac_has()`, `uac_set()`, `uac_flags()`,
`proxyAddresses()` and `truncate()`; see [Active Directory values](rules.md#active-directory-values).

The blocks are refused on any other target, and so is mapping an attribute both in
`attributes` and through a block.

!!! note "`sAMAccountName` must be unique"
    The directory enforces it, and by default a duplicate fails the export into the
    dead-letter queue. Since 0.5.0, `on_conflict: unique` lets the publication resolve
    it: the second holder of a name gets a counter from 2 in place of the name's last
    characters (`jsmith`, `jsmith2`), the name is kept in the engine's store, and a
    leaver's name stays taken while the account is in the directory. Turning it on renames
    nobody who has a name already. Uniqueness is among the names syncd claims: accounts it
    does not manage are not searched.

    ```yaml
    sam_account_name: { from: e.login, max_length: 20, on_conflict: unique }
    ```

    Or mint the login once as a computed attribute with `unique()` and
    `mode: assign_once`, then write it with `sam_account_name`:

    ```yaml
    - name: login
      mode: assign_once
      output: >-
        unique("sAMAccountName", [
          truncate(lower(ascii(e.givenName.substring(0, 1) + e.sn)), 20),
          truncate(lower(ascii(e.givenName.substring(0, 1) + e.sn)), 18) + "{n}"
        ])
    ```

### Initial passwords

A publication can give each entry it creates a password, read from the entity or
generated (`passwords.initial`; keys in
[Configuration](configuration.md#publication-passwords), the whole story in
[Password synchronisation](password-sync.md#initial-passwords)). It is set right after a
**fresh** add, and only then: an entry that was already there (adopted, put back after a
move) keeps the password it has. Since 0.5.1 an add replayed after its answer was lost
finishes its own initial password (see below).

On Active Directory, syncd sets `unicodePwd` as it creates the account:

1. The entry is added with ACCOUNTDISABLE set in its `userAccountControl` (the exported
   value with bit 2, or `514` when none is exported), because Active Directory refuses an
   enabled account without a password.
2. `unicodePwd` is set.
3. `pwdLastSet` is set to `0` when `must_change` is on.
4. `userAccountControl` is set to the exported value, which enables the account when it
   says so. An entry exported disabled stays disabled.

Other directories get the password with RFC 3062 Password Modify, or a `userPassword`
replace with `write: replace`, after the add.

- **TLS is required.** Active Directory takes passwords only over LDAPS or StartTLS. A
  `passwords` block on an Active Directory target whose connection is `ldap://` without
  `starttls` is refused when the configuration is validated, and the writer refuses again
  before anything is sent. Since 0.5.0 other directories on another host are held to the
  same rule unless `passwords.allow_cleartext` is set (see
  [above](#ldap-directories)).
- **A refused password** (the directory's password policy) does not fail the add. The
  entry stays without the password, disabled on Active Directory. It is counted
  (`initial passwords: N set, N refused` in `syncd status`) and logged by DN and
  publication, never by value. Since 0.5.0 it is **tried again**, up to three attempts in
  all (the next one at the entity's next change or reconciliation, or at the latest a
  minute times the refusals so far), and then the entry is
  **held in the dead-letter queue**, where it shows in `syncd dlq`, the console,
  `syncd_publication_dead_letters` and the `SyncdDeadLetters` alert, and `syncd retry`
  tries once more; 0.4.1 only logged it. Entries refused before the upgrade are not
  retried. The number of attempts and the wait are fixed.
- **A replayed add.** An add whose answer was lost (the connection dropped, or the engine
  stopped before it recorded the add) finds its own entry at the DN when it is tried again.
  Since 0.5.1 the writer recognises that entry as its own earlier attempt, when everything says
  so (created within the last day and never modified since, without a password, disabled with
  `pwdLastSet` 0 on Active Directory, and holding exactly the values the add writes), and
  finishes the initial password and the enabling steps; 0.5.0 took it over without a password.
- **A change captured later** replaces the initial password.
- An entry a drift check puts back gets an initial password since 0.5.0 (it was re-added
  without one before).
- Telling the person their password is out of scope: the log and the status say that one
  was set, never what it is.

### Write-back after a target outage

When the engine cannot reach an LDAP target, applications may still write to it directly.
A publication's `writeback` writes those changes back to its LDAP source once the target
answers again (keys in [Configuration](configuration.md#write-back-writeback)):

1. The outage begins when an export or a drift read fails for lack of a connection. The
   engine records the time of its last successful operation on the target.
2. Exports to the target are held from then on, in the dead-letter queue, so they do not
   hide the conflicts the write-back looks for.
3. The engine tries a new connection every few seconds, no more often than its reconnect
   wait, which doubles up to a minute.
4. When the target answers, the engine reads the target's change log for the outage: the
   OpenLDAP access log by `reqStart`, or `cn=changelog` by change number.
5. A modify of a listed attribute, on an entry the publication manages, is written to the
   source entry that target entry came from. If the engine has a change of its own pending
   for that attribute, the source's value is kept and reported as a conflict. Adds,
   deletes, renames and unmanaged entries are reported, not replayed; the engine's own
   changes (made as the target's bind DN) are ignored.
6. The hold is lifted and the held exports are retried at once.

Each entity's history records what happened as `written_back`. Keep the engine host and the
directory on NTP: the window is bounded by the engine's clock and filtered by the
directory's timestamps. An outage the engine never noticed (nothing was exported or read
while it lasted) is not replayed; drift detection covers those changes.

The target's bind account needs read access to its change log, and the source connector's
account write access to the mapped attributes.

From 0.12.0, on an HA pair, an outage whose changes are not all written back stays on record when
the engine loses the lease, and exports to that target stay held until whichever engine holds the
lease next has written everything back. Before, those changes could be overwritten.

## SCIM targets

SaaS applications take their users and groups through SCIM 2.0 (RFC 7643, RFC 7644). A
`scim` connector is a publication target like a directory, with the same planner, leaver
stages, drift checks and password delivery, against `/Users` and `/Groups` (keys in
[Configuration](configuration.md#scim-scim)):

```yaml
connectors:
  - name: saas-app
    type: scim
    connection:
      base_url: https://app.example.com/scim/v2
      auth: { token: { file: /run/secrets/scim-token } }
      # or basic: { username: syncd, password: { env: SCIM_PASSWORD } }
      # or oauth2: { token_url: https://login.example.com/oauth2/token, client_id: syncd,
      #              client_secret: { file: /run/secrets/scim-client-secret }, scope: scim }
      # (or, in place of client_secret, a signed assertion:
      #  private_key_jwt: { private_key: { file: /etc/syncd-keys/scim-client.key }, key_id: key-1 })
      rate_limit: 20
publications:
  - name: people_to_saas
    view: people
    target: saas-app
    resource: User
    external_id: e.employeeId
    attributes:
      userName: e.login
      name.givenName: e.givenName
      'emails[type eq "work"].value': e.mail
      active: e.status == "active"
      urn:ietf:params:scim:schemas:extension:enterprise:2.0:User:department: e.department
    deprovision: disable
    groups:
      - { name: engineering, filter: e.department == "Engineering", dn: displayName=Engineering, member_attribute: members }
```

- **Resources, not DNs.** `external_id` gives the resource's `externalId`, by which syncd
  finds it again (`GET /Users?filter=externalId eq "..."`); its id is then remembered.
  There is no `dn`, `object_classes`, container, move, `writeback` or `adopt`. A computed
  group is named `displayName=<name>`, with `members` as its member attribute. A changed
  `external_id` renames the resource.
- **Attribute names are SCIM paths:** `userName`, `name.givenName`, a filtered element of
  a multi-valued attribute (`emails[type eq "work"].value`: created when missing, replaced
  in place, dropped when its value goes), or an extension attribute by its URN. Names
  ignore case. The provider's `/Schemas`, read at connect, type the values: `active`
  becomes a JSON boolean, an integer an integer, a multi-valued attribute an array.
- **Writes.** An add is a `POST`; a change is a `PATCH` when the provider supports it,
  else a read, a merge and a `PUT` with `If-Match` when it supports ETags; a delete is a
  `DELETE`. Disabling is `active: false`. An initial password goes into the `POST`.
- **Resources that already exist.** A `409` on create looks the resource up by
  `externalId`, then `userName`, adopts it and brings it up to date. Since 0.9.2 it takes over
  only a resource whose `externalId` is empty or the entity's own: one that holds another
  identity's key fails the export as a naming collision, where 0.9.1 handed that account to
  the new identity. A resource exported before is looked up by its recorded id first, so a
  push converges one renamed in the provider instead of creating a second.
- **Throttling.** Requests are paced to `rate_limit` per second. Since 0.5.5 a `429`
  waits out a `Retry-After` of up to 5 s; a longer one stops requests to the provider
  until it ends, and the exports meanwhile fail and are retried (0.5.4 waited up to a
  minute, three times). A `412` reads again and retries once. A lost connection marks the
  target down until a probe of `/ServiceProviderConfig` finds it again. After a transport
  failure or a long throttle part way through a batch, the rest of the batch fails at once
  instead of each export waiting its own timeout.
- **Since 0.5.5.** A body that cannot be read whole, or a success that is not JSON, fails
  the request; 0.5.4 took it for an empty list, which removed members and created
  resources twice. A group an earlier try created, whose answer was lost, is found and
  adopted. A resource deleted in the provider is found again by its name, or added again,
  by the next change. A `401` with an OAuth token fetches a new token once. Uncached
  members are looked up 50 a request.
- **Group members, from 0.12.0.**
    - Only the named members are taken out of a group. Up to 0.11.0, when the person to be taken
      out no longer had an account at the provider under the name syncd used (the usual case with
      `deprovision: delete`), the request removed **every** member and counted as done.
    - A full write of a group none of whose wanted members is at the provider yet fails and is
      tried again; before, it emptied the group. A group whose wanted members are all gone for
      good keeps failing until its membership changes.
    - Somebody who gets a new `externalId` and leaves a group by the same change is taken out of
      it. A member whose name changes only in case or spacing writes nothing.
    - A `404` for a member who is gone is no longer taken for the group being gone, which could
      make a second copy of the group. A provider that answers `400` there still needs a restart
      of the engine before the member is looked up again.
    - An account deleted by hand at the provider is left out of its groups, with a warning in the
      log, until a drift check or a push.
    - A grant for a person whose account is not there fails and is tried again; before, it counted
      as done.

    Check the computed groups of every SCIM target once after the upgrade, since syncd's own
    record says that their members are there: `syncd check-drift --publication <name>`, or
    `syncd push <publication>` for a publication without `drift` and for memberships that access
    grants gave.
- **A provider that is down at a start, from 0.12.0.** The engine starts with the target down
  (`UNREACHABLE` in `syncd status`, alert `SyncdTargetDown`) when the provider does not answer, or
  answers `429` or `5xx`, and writes the other targets. It connects with the first export after
  the provider answers again; what failed meanwhile goes out at the next reconciliation or with
  `syncd retry`. Before, a start, a takeover or a publish failed. A refused credential, an untrusted
  certificate or a missing file still stops the start, and `syncd run --once` still needs every
  target. A wrong host name in a new target now shows as down too, where the publish used to be
  rolled back: look at `syncd status` after publishing one.
- **A provider that stops answering, from 0.12.0.** A token service that does not answer marks the
  target down at the first failure. A drift check ends after the first timeout, rather than waiting
  one timeout per entry, and gives the sources a turn every 25 entries. Password changes for the
  target are tried once in a pass.
- **Authentication** is a bearer token, basic credentials, or an OAuth 2.0
  client-credentials token fetched from `token_url` and renewed before it expires.
  Since 0.5.0 the client can prove itself with `private_key_jwt` (RFC 7523: an assertion
  signed with an RSA or P-256 key, `PS256`, `RS256` or `ES256`) in place of a client
  secret. The secret or the key is read where its reference says with every token
  request, so a rotated one is used from the next token; a bearer token or a basic
  password is not read again after a `401`. `base_url` and `token_url` must be
  `https://` unless on loopback.
- **Passwords.** A captured password replaces `password` (see
  [What is built](password-sync.md#what-is-built)). A provider that does not
  announce `changePassword` support is refused at connect when a publication delivers
  passwords to it.
- **Users nobody manages.** Since 0.5.0 the unmanaged-entries pass lists the provider's
  users page by page (`startIndex` and `count`, paced and retried like every request),
  each named by its `userName`, and reports those syncd did not export. There are no
  privileged groups for SCIM.

The changes of 0.12.0 were tested against a simulated provider only.

`syncd test-connection` reports what the provider supports (patch, change password,
ETags, filter) and its resource types. `syncd discover` lists the resource types, and for
one, the attribute paths its schemas declare, with a few resources as records.

## Microsoft Entra ID

An `entra` connector reaches a tenant through Microsoft Graph. It is a target for users,
groups, licences and app roles, and a source of users and groups through delta queries
(keys in [Configuration](configuration.md#entra-id-entra)):

```yaml
connectors:
  - name: entra
    type: entra
    connection:
      tenant: contoso.onmicrosoft.com
      auth: { client_id: 00000000-0000-0000-0000-000000000000, client_secret: { file: /run/secrets/entra-client-secret } }
      cloud: global               # usgov, usgovdod, china
    objects:                      # as a source
      - type: user
        anchor: id
        mode: stream
        poll_interval_secs: 60
        attributes: [id, userPrincipalName, displayName, mail, accountEnabled, onPremisesSyncEnabled, department]
publications:
  - name: people_to_entra
    view: people
    target: entra
    external_id: e.upn            # names the user by userPrincipalName (key: employeeId for the other way)
    attributes:
      displayName: e.displayName
      givenName: e.givenName
      surname: e.sn
      usageLocation: e.country    # needed for a licence to be assignable
      accountEnabled: e.status == "active"
    licenses:
      assign: e.skus              # SKU part numbers, such as ["ENTERPRISEPACK"]
      disabled_plans: [YAMMER_ENTERPRISE]
    passwords:
      initial: { generate: { length: 16 } }
    deprovision: disable
    groups:
      - { name: engineering, filter: e.department == "Engineering", dn: displayName=Engineering, member_attribute: members }
```

**Authentication** is OAuth 2.0 against the cloud's sign-in host; the token is renewed a
minute before it expires. `auth` takes exactly one way of signing in (keys in
[Configuration](configuration.md#entra-id-entra)):

| Method | What the engine sends | Notes |
|---|---|---|
| `client_secret` | The secret, with each token request | Read where its reference says every time, so a rotated secret is used with the next token. |
| `certificate_file` with `private_key_file` or `private_key` (since 0.5.0) | A client assertion, a JWT valid ten minutes, signed with the certificate's key | RSA keys; `PS256` with the SHA-256 thumbprint by default, `assertion_algorithm: RS256` with the SHA-1 thumbprint. Upload the certificate (not the key) to the app registration. The files are read when the connector starts. No EC keys, `x5c` or PFX. |
| `federated_token_file`, or `workload_identity: true` (since 0.5.0) | The token in the file, as the client assertion, accepted through a federated credential of the application | The file is read for every token request. `workload_identity` takes it from `AZURE_FEDERATED_TOKEN_FILE`, and the client id from `AZURE_CLIENT_ID` when `client_id` is unset: what AKS workload identity sets. |
| `managed_identity` (since 0.5.0) | Nothing: the token comes from the Azure VM's instance metadata service | `{ client_id: ... }` picks a user-assigned identity. Grant the identity's service principal the Graph application permissions (with PowerShell or the Graph API, not the portal's app registration pages). |

```yaml
      auth: { client_id: <application id>, certificate_file: /etc/syncd-keys/entra-app.crt, private_key_file: /etc/syncd-keys/entra-app.key }
      # auth: { workload_identity: true }      # AKS workload identity
      # auth: { managed_identity: {} }         # the Azure VM's managed identity
```

**Only the client secret has run against a real tenant.** The certificate, the federated
token and the managed identity are tested against syncd's fake Microsoft Graph, whose
token endpoint checks an assertion as Entra ID documents it. A nightly test signs in to a
real tenant with a certificate once the syncd repository has the credentials for it,
which it did not at release; a federated token and a managed identity cannot be tested
from its CI at all. The console has no form fields for the new methods: write them in the
YAML tab.

The application needs Graph application permissions for what the publications do:
`User.ReadWrite.All`, `Group.ReadWrite.All`, `Directory.ReadWrite.All` for licences,
`AppRoleAssignment.ReadWrite.All` for app roles.

**National clouds.** `cloud` picks the Graph and sign-in hosts:

| `cloud` | Graph | Sign-in |
|---|---|---|
| `global` (default) | `graph.microsoft.com` | `login.microsoftonline.com` |
| `usgov` | `graph.microsoft.us` | `login.microsoftonline.us` |
| `usgovdod` | `dod-graph.microsoft.us` | `login.microsoftonline.us` |
| `china` | `microsoftgraph.chinacloudapi.cn` | `login.chinacloudapi.cn` |

### As a target

- **Users and groups** are named as for SCIM: `external_id` gives the user's
  `userPrincipalName` (or `employeeId` with `key: employeeId`), and a group is
  `displayName=<name>`. Attribute names are Graph property names, typed where Graph is
  strict (`accountEnabled` a boolean, `businessPhones` and `otherMails` arrays).
- **Creating a user** needs `userPrincipalName`, `displayName`, a `mailNickname` (taken
  from the UPN when not mapped) and a password: the publication's `passwords.initial`, or
  a random one nobody keeps, which the person must change. A user or group that already
  exists is adopted by its name and brought up to date. Since 0.9.2 a user found by its UPN
  is taken over only when the publication's key it holds is empty or the entity's own; one
  that holds another identity's fails the export as a naming collision, where 0.9.1 took it
  over. A user or group exported before is looked up by its recorded id first, so a push
  converges one renamed in the tenant instead of creating a second.
  From 0.12.0 the random password comes from the engine's validated random source, like its
  other secrets; when that source fails, the user is not created and the write is reported as
  failed.
- **Licences.** `licenses` writes `assignedLicenses` from SKU part numbers
  (`ENTERPRISEPACK`), with `disabled_plans` turned off in each. They are matched with the
  tenant's `/subscribedSkus` and sent as one `assignLicense` with what to add and remove.
  A user needs `usageLocation` for a licence to be assignable.
  **From 0.12.0** a licence the publication gives is assigned to the user directly, also when a
  group gives it already; before, it counted as given, and the user lost it on leaving that
  group. A drift check reports users who have such a licence only through a group, and
  `drift: { default: revert }` assigns it to them. Other licences that come through a group are
  left alone and are no drift; before, the engine tried to remove them, which Microsoft Graph
  refuses together with the rest of the change.
- **App roles.** `appRoleAssignments` takes `<servicePrincipalId>:<appRoleId>` values,
  compared with the user's assignments and added or removed.
- **Members** are added and removed in `$batch` calls of twenty; `manager` takes a user's
  resource name. Since 0.9.2 the parts of a `$batch` that Graph throttles (`429`) are sent
  again once their `Retry-After` has passed, and members the engine does not know yet are
  looked up in `$batch` calls of twenty rather than one request each. Since 0.9.4 a `$batch`
  reply that answers one request twice and another not at all is an error, not a panic.
- **Groups, from 0.12.0.** A full write of a group none of whose wanted members is in the tenant yet
  fails and is tried again; before, it emptied the group, also one syncd was taking over. Taking
  over a group for which no members are planned still empties it. Somebody who gets a new user
  principal name and leaves a group by the same change is taken out of it. A `404` for a member
  who is gone is no longer taken for the group being gone. Check the groups of every Entra ID
  target once after the upgrade, as for [SCIM](#scim-targets).
- **Managers, from 0.12.0.** When the account of a user's manager was deleted in the tenant, it is
  looked up again and set when it is there, for example made again by hand. When it is not, the
  change fails and is tried again; the next try clears the user's manager and says so in the log.
  Before, the change was reported as done. With `key: employeeId` a drift check compares the
  manager under the right name; before, it reported every manager as changed.
- **Leavers.** Disabling is `accountEnabled: false`; a delete is a `DELETE`. Resources
  have no containers, so the leaver policy cannot move them.
- **Users synced from on-premises.** Before every write to a user's properties (a change,
  `accountEnabled`, a password, a delete), syncd reads `onPremisesSyncEnabled`. A user
  that Entra Connect (or Cloud Sync) syncs from Active Directory is left alone: the write
  is skipped with a warning and counted, and the export still succeeds. Its group
  memberships, licences and app roles, which live in the cloud, are written. A password
  for such a user is refused. The count shows in `syncd status`, on the console's engine
  page and in the metric `syncd_entra_skipped_synced_users{target}`.
- **Throttling.** Since 0.5.5 a `429` waits out a `Retry-After` of up to 5 s; a longer
  one stops requests to Graph until it ends, and the exports meanwhile fail and are
  retried (0.5.4 waited up to a minute, three times). A lost connection marks the target
  down until a probe finds it again. From 0.12.0 a tenant that does not answer when the engine
  starts no longer keeps it from starting, and a drift check ends after the first timeout, both as
  for [SCIM](#scim-targets).
- **Since 0.5.5.** An answer that cannot be read whole fails the request instead of
  reading as an empty list, members are listed 999 a page, and a `404` on a member add
  fails the export.
- **Users nobody manages.** Since 0.5.0 the unmanaged-entries pass lists the tenant's
  users and reports those syncd did not export (tested against the fake Graph only).
  There are no privileged groups for Entra ID.
- **Since 0.9.4** an answer from Graph larger than 64 MiB is an error rather than a body held
  whole in memory, as a source and as a target.

### As a source

An object `{ type: user | group, anchor: id, mode: stream, attributes: [...] }` is read
with `/users/delta` (or `/groups/delta`), selecting the listed properties. The first pass
reads everything, as a full read; the delta link is then the checkpoint, polled every
`poll_interval_secs` (30 by default). Changed users and groups come back whole, removed
ones as deletes. Arrays become several values, objects are flattened to `name.field`, and
a group's members are read whole as `members`. `onPremisesSyncEnabled` is a property like
any other, so a view can tell synced users from cloud-only ones.

- **A group whose members cannot be read** fails the poll, which starts again from the last
  committed delta link (since 0.5.1). 0.5.0 staged the group without members, and the
  publications then took every member out of it in the targets.
- **An expired delta link.** Graph keeps a delta link's state for about a week. Since 0.5.1 a
  link it refuses as expired (`410 Gone`, or `syncStateNotFound`, `syncStateInvalid`,
  `resyncRequired`) starts a full read, after which the engine deletes what the read did not
  find, and the log says `the delta link has expired; reading everything again`. 0.5.0 failed
  on it at every restart.
- **Members of changed groups.** Since 0.9.4 the members of the groups of a delta page are
  read for up to eight groups at once; they were read one group after the other.
- **Membership changes, from 0.12.0.** The engine always asks for a group's `members`, so somebody
  joining or leaving is followed also when the object does not map `members`. Before, such a
  change was missed until something else about the group changed. Graph's delta position holds only
  for the attributes it was made for, so a group object that did not map `members` is read in full
  once at the first start after the upgrade, and any Entra ID object whenever its `attributes`
  change.
- **Failed requests, from 0.12.0.** A request that gets no answer or a server error is made again up
  to five times, with growing waits; before, one failed page threw away the whole read. A failed
  request for a token is not repeated in this way.

The changes of 0.12.0 were tested against a simulated Graph only, not on a real tenant.

`syncd test-connection` gets a token, lists the tenant's licence SKUs and repeats the
guard on synced users. `syncd discover` lists `users` and `groups`, and for one, a few
records as the engine reads them (up to 0.11.0, `syncd discover` of one object and the console's
preview of its rules failed for every Entra ID object).

## DSML files (air gap)

New in 0.6.0. A `dsml` connector moves identities between networks that are not
connected, through files of LDAP changes in [DSML v2](https://www.oasis-open.org/committees/dsml/)
(OASIS, `urn:oasis:names:tc:DSML:2:0:core`). On the connected side it is a **target**:
what a publication would write to a directory is gathered into a file every 15 minutes,
with a SHA-256 checksum, for whatever carries files across (a data diode, a transfer
appliance, removable media). On the far side it is a **source**: it reads the files in
the order they were written, and the engine there publishes them to its own directories.
The far side can also be any tool that applies DSML to a directory, and the connected side
any tool that writes it: syncd writes nothing a DSML gateway would not take.

This section is the connector reference. Setting up both sides, the transfer between
them, monitoring and recovery are in [Air-gapped synchronisation](air-gap.md), and every
key with its default is in [Configuration](configuration.md#connectors-connectors). The
source repository's examples are `examples/airgap-export.yaml` and
`examples/airgap-import.yaml`. It is in the Core pack.

The files are in a directory on the engine's host (a mounted transfer volume, an
appliance's share) or on an SFTP server.

### The files

A target writes one file per interval in which it exported something, named
`<prefix>-<sequence>-<UTC time>.dsml.xml`:

```
hq-people-000000000041-20261119T101503Z.dsml.xml
hq-people-000000000041-20261119T101503Z.dsml.xml.sha256
hq-people-000000000041-20261119T101503Z.dsml.xml.done      (done_files: true)
hq-people-000000000042-20261119T110002Z.full.dsml.xml      (a snapshot)
```

- The **sequence** (twelve digits) counts the files the target has written, so names sort
  in the order they were written whatever the clocks say, and the reader can tell when
  one is missing. It is kept in the engine's store, and in its backups.
- The **`.sha256`** is written first, as `sha256sum` prints it (`sha256sum -c` checks it).
- The file is written under a temporary name (`.<name>.part`) and renamed into place when
  complete, so nothing sees half a file; a local write is flushed to disk before it
  counts. With `done_files: true` an empty `.done` follows, for transfers that wait for
  one.
- **From 0.11.0**, with a `transfer` section on the connector, a signed manifest
  (`<file>.manifest.json`) is written after the file and before its `.done`, and the reader applies
  a file only once its manifest verifies: see [Signed
  packages](air-gap.md#signed-packages).
- A file of changes is a `batchRequest` with `processing="sequential"` and
  `onError="exit"`, holding `addRequest`, `modifyRequest`, `modDNRequest` and
  `delRequest`. Values that are not plain text (binary attributes, control characters) are
  base64 (`xsi:type="xsd:base64Binary"`). An interval larger than `max_bytes` is split
  over several files.
- A **snapshot** is a `searchResponse` (alone, or in a `batchResponse` as a DSML gateway
  answers a search) ending in its `searchResultDone`, named `.full.dsml.xml`. The reader
  takes it as a full read of everything there is. A gateway, a directory's export or
  `ldapsearch` output turned into DSML can make one too.
- Every file a target writes is valid against the OASIS schema `DSMLv2.xsd`; CI validates
  every kind with `xmllint`.

### As a target

```yaml
connectors:
  - name: outbox
    type: dsml
    connection:
      location: /var/lib/syncd/airgap/out       # must exist
      prefix: hq-people
      batch_secs: 900                            # one file per 15 minutes (the default)
      done_files: true
      max_bytes: 104857600                       # 100 MiB (the default is 1 GiB)
      full_snapshots: true                       # a snapshot at each full reconciliation
      profile: openldap                          # how the far directory disables accounts
```

- **One file per interval.** Exports are gathered for `batch_secs` (900 by default;
  intervals are counted from midnight UTC, so 15-minute files come at :00, :15, :30 and
  :45) and written when the interval ends. Until then each export is kept in the engine's
  store, in order, and counts as exported once it is there: a stop or a crash loses none,
  and the next run writes them at the end of its first interval. They leave the store in
  the same commit that records the file's sequence number. An interval with no changes
  writes nothing. A file is written sooner when `max_bytes` of exports is waiting, and
  every full reconciliation writes out what is waiting at once. `batch_secs: 0` writes
  each batch as the engine makes it (a file per source transaction, which can be a file
  per change).
- A publication writes what it would write to a directory: adds, modifications, renames
  and moves, deletes.
- **Disabling** (`deprovision: disable`, staged `disable_after`) is a modification of the
  attribute the `profile` names: `pwdAccountLockedTime` (`openldap`, ppolicy),
  `nsAccountLock` (`389ds`) or `ds-pwp-account-disabled` (`unboundid`); enabling removes
  it. Without a profile, validation refuses publications that disable.
- **A file is not a directory**: nothing is read back. On a publication to a `dsml`
  target, validation refuses `drift`, `unmanaged`, `writeback`, `adopt`,
  `create_containers`, `remove_empty_containers`, `strip_unmanaged_groups` and
  `passwords` (password delivery does not go into files; nor map `userPassword` as an attribute, which would be written in clear). The far side creates containers with its own
  publication.
- **A write that fails** (the directory gone or unmounted, a full disk, the SFTP server
  down) leaves the exports in the store and uses no sequence number. It is tried again
  within a minute (or at the next interval, if sooner), and the target shows as down
  (`target outbox UNREACHABLE` in `syncd status`, `syncd_target_up` 0) until a write
  succeeds. Nothing goes to the dead-letter queue. With `batch_secs: 0` a batch that cannot
  be written fails its exports instead, and the engine tries them again.
- **Snapshots** (`full_snapshots: true`): once every publication to the target has been
  reconciled in full since the last snapshot, the target writes one, holding every entry
  the publications exported (disabled ones with the profile's attribute), taken from the
  exported state the store keeps. It takes the next sequence number like any file. Full
  reconciliations happen at the end of the first start's initial load, after a
  configuration change's full sync, at `syncd reconcile`, and on the engine's schedule
  (`engine.reconcile_interval_secs`, by default `engine.scrape_interval_secs`: an hour).
  So with the defaults a snapshot crosses every hour; set `reconcile_interval_secs` to
  how often one should (see [Air-gapped synchronisation](air-gap.md#how-often-snapshots-cross)).
  A snapshot larger than `max_bytes` is not written, with a warning.
- **A far side that lost its data.** From 0.9.2 `syncd push` refuses a DSML target: it writes
  every entry again as an add, and an add request fails on the far side for an entry the
  directory there has. With `full_snapshots`, `syncd reconcile` writes a snapshot the far side
  reads in full instead.
- **At least once.** An engine stopped between writing a file and recording its number
  writes the next file with the same number (and a later time) and the same changes; the
  reader takes it as the same position, not a gap. An export kept but not yet recorded is
  planned again and may be in two files; it applies the same the second time.

### As a source

```yaml
connectors:
  - name: inbox
    type: dsml
    connection:
      location: /var/lib/syncd/airgap/in
      pattern: "*.dsml.xml"       # default *.xml
      done_files: true            # read a file once its .done is there
      require_checksums: true     # every file needs its .sha256, and must match it
      on_gap: wait                # or continue
      after_read: move            # keep (default), delete, or move into processed/
      poll_secs: 30
      # allow_empty: true         # from 0.12.0: a new inbox that may rightly be empty
    deletion_threshold: { percent: 5, count: 500 }
    objects:
      - type: person
        anchor: employeeNumber    # an attribute the files carry that never changes, or dn
        mode: stream              # required
        base: ou=People,dc=example,dc=com
        scope: sub
        filter: (objectClass=inetOrgPerson)
```

- Each writer's files are read **in the order of their names**, one at a time, each committed with
  its name as the checkpoint; a restart goes on from the next. From 0.12.0 the source keeps a place
  for each writer whose files are in the directory; files without a number in their names are read
  in the order of their names, as one more sequence. Up to 0.11.0 there was one place for the whole
  directory (below). Names starting with `.` and `.sha256`, `.done` and `.part` files are never
  read as data, nor, with [signed packages](air-gap.md#signed-packages), are manifests.
- A file is read once it is **complete**: its `.done` is there (`done_files: true`), or it
  has not changed for three seconds and is the size it was listed at. With a `.sha256`
  beside it, it must match; `require_checksums: true` waits for one. A file that does not
  match stops the source with an error naming it, and the source tries again on its
  restart schedule until the file is replaced or removed. From 0.12.0 a file whose `.done` does
  not come is named on the source's status after about ten looks: check that it is whole, then
  create an empty `<file>.done` beside it. A target writes a marker it could not write (a stop
  just before, a full disk) at its next start or next attempt, and shows as down meanwhile;
  before, nothing wrote it later and the reader waited for good.
- A **gap** in a writer's sequence (file 41, then 43) holds file 43 and everything after
  it until 42 arrives (`on_gap: wait`, the default), since changes applied without the
  ones before them leave entries wrong. `syncd status` shows it on the source's line:
  `warning: file 42 of hq-people not arrived: ... wait for it (a snapshot of hq-people
  after it, or on_gap: continue, goes on without)`. A **snapshot of the same writer**
  that arrives after the gap supersedes the missing file: the source goes on from the
  snapshot, with a warning in the log. `on_gap: continue` goes on at once, with a warning.
  Files not named by a syncd target have no sequence and are read in name order. From 0.12.0 a
  gap, or a missing `.done`, holds only the writer it belongs to.
- A **file of changes** is read whole before anything is sent (a file that fails half way
  changes nothing), then applied to the entries the source holds: adds, modifications
  (add, delete, replace, as a directory applies them), renames and moves (the entries
  under a moved container move with it), deletes. Each file is one transaction. From 0.12.0 a file
  that adds an entry under a new DN and then deletes the old one is a move; before, it deleted the
  entry's record.
- A **snapshot** is a full read: entries it does not hold are deleted, within the
  connector's `deletion_threshold`. A snapshot with no entries for an object deletes
  nothing, with a warning (`allow_empty: true` lets it empty the source), and nor does one
  whose search failed (`resultCode` other than 0). From 0.12.0 nor does one with a search that has
  no `searchResultDone`, which may hold only the first part of the answer: syncd's own target
  always writes it, so check the files of any other tool. An entry a snapshot shows without its
  anchor keeps the record it had and counts as skipped; before, it was deleted.
- **A new inbox**, from 0.12.0, [holds every export](change-safety.md#exports-wait) until no file
  that can be read is left in it and the source has an entry. Set `allow_empty: true` on one that
  may rightly be empty, and on one of two engines that read each other's files (take it out once
  that side has read its first file).
- An object reads what its search would have found in the directory the files describe:
  entries under `base`, in `scope`, matching `filter`. The filter is matched without the
  directory's schema: values compare without case, and `>=` and `<=` compare numbers as
  numbers. Extensible matches (`:dn:`, matching rules) are refused. Objects must be
  `mode: stream`.
- A file of changes can only change what the source holds. An entry a modification
  brings into an object's filter, whose other attributes the source never held, is
  skipped with a warning until a snapshot carries it whole. **Select the entries on the
  connected side and read everything here** (`filter: (objectClass=*)`, or the object
  classes alone).
- Each object reads every file on its own (people and groups both read every file), and
  `after_read: delete` or `move` clears a file away, with its `.sha256` and `.done`, once
  every object has read it. `processed/` is made when missing.
- A **damaged file** (checksum, XML cut short), a document type declaration, an `anyURI`
  value, a request a file cannot carry (a search) or a file over `max_bytes` stops the
  source with an error naming the file, until it is replaced.
- `syncd run --once` reads the files that are ready and stops.

!!! warning "Several writers in one inbox, and numbers that only go forward"
    **Up to 0.11.0** the reader kept one place for the whole directory: a file whose name sorted
    before the last one read was never read, without a warning, and `after_read: delete` or
    `move` cleared it away unread. Give each writer its own inbox and its own `dsml` source
    connector there. **From 0.12.0** writers may share an inbox, each with a place of its own. A
    snapshot still stands for the whole object, whichever writer sent it: give each writer an
    object of its own (`base`, `filter`), or a location of its own.

    A file that arrives after a later one of the **same** writer is still not read. From 0.12.0 it is
    left in place and named on the source's status: have what it holds sent again under a later
    name or in a snapshot, then remove it. Only a running engine can tell such a file: at the next
    start, or at any `syncd run --once`, `after_read: delete` or `move` still clears it away.

    Restoring the connected side's engine from a backup, or an HA takeover there, can number
    files from an earlier point, and the far side passes over those. Start a new generation after
    either: `syncd transfer new-generation` with [signed packages](air-gap.md#signed-packages),
    otherwise a `prefix` that sorts after the old one and a snapshot. See
    [Air-gapped synchronisation](air-gap.md#recovery).

### SFTP

```yaml
    connection:
      location: sftp://syncd@transfer.example.com/~/outbox    # /~/ is the login directory
      sftp:
        host_keys:
          - ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAA...
          # or SHA256:... as `ssh-keygen -lf` prints it
        private_key: { file: /etc/syncd/airgap_ed25519 }
        # private_key_passphrase: { env: AIRGAP_KEY_PASSPHRASE }
        # password: { env: AIRGAP_SFTP_PASSWORD }               # instead of a key
        timeout_secs: 30
```

- `location` is `sftp://user@host[:port]/path`; a path under the login directory is
  written `/~/path`, anything else is absolute. IPv6 hosts go in brackets.
- The server is trusted by its **pinned host key** only: `host_keys` lists keys (as
  `ssh-keyscan`, a `known_hosts` line or a `.pub` file gives them) or their SHA-256
  fingerprints. There is no trusting a key on first use. A server presenting another key
  is refused, and the error names the key it presented, to compare with the server's own
  (`ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` there).
- Sign-in is a password or an OpenSSH private key, **Ed25519 or ECDSA** (the client is
  built without RSA), exactly one of the two. Every secret is a
  [secret reference](configuration.md#secret-references).
- One connection is kept and opened again after a failure. SFTP's rename does not
  replace a file, so a target removes a file of the same name first (which happens only
  when a file is written again).
- **Not in FIPS mode**: the SSH transport's ciphers are not the validated module's, so an
  `sftp://` location is refused there. Use a mounted directory (NFS, SMB, the appliance's
  share).

### Checking it

`syncd test-connection outbox` lists the directory, signing in to an SFTP server, and
prints `signed in to <host>:<port> as <user>, host key <key>` and how many files are
there. In the console, **Browse the files** lists the files, newest first, and shows the
entries one carries; an object's sample shows its entries as the newest files carry them.

## SQL tables as targets

*Since 0.7.0; Enterprise Database pack (the feature `sql-targets`), whichever database.*

A publication to a `postgres`, `mysql` or `sql_server` connector, or to a `jdbc` connector
(Oracle, Db2 and other databases, through the [JDBC bridge](#jdbc-bridge)), writes each
entity as one row of a table, found by its key column: for applications that keep their
users in their own tables and have no LDAP, SCIM or API to provision through.

```yaml
publications:
  - name: people_to_app
    view: people
    target: app_db
    table: app.app_users          # table, or schema.table
    key: login                    # the column naming the row
    external_id: e.login          # its value
    attributes:                   # column <- CEL over e, one value each
      employee_no: e.employee_id
      email: e.mail
      full_name: e.display_name
    account_state: { column: active, enabled: "true", disabled: "false" }
    deprovision: disable
    drift: { default: revert }
    grants:
      memberships: { table: app.user_roles, entity_column: login, group_column: role_name }
```

| The engine | The statement |
|---|---|
| adds an entity | `SELECT` by key; a row already there is updated and counted as adopted, else `INSERT` with the enabled value |
| pushes an entity (`syncd push`, from 0.9.2) | As an add of the whole entry: the row there is updated, the publication's columns without a value set to NULL; a row missing is inserted without them (their defaults apply) |
| changes attributes | `UPDATE` of the changed columns; a row deleted by hand is inserted again |
| a new key value | `UPDATE` of the key, and of the membership rows |
| disables or enables | `UPDATE` of the `account_state` column |
| deletes | `DELETE` of the membership rows, then of the row |
| grants a membership (governance) | `INSERT` of (key, group) unless it is there; ending the grant deletes that row only |

- Table and column names are identifiers (letters, digits and `_`), quoted as written in
  every statement. PostgreSQL folds unquoted names to lower case: write them as the
  database stores them. No SQL text from the configuration or the data is executed; every
  value is a parameter.
- Values travel as text and the database converts them to the column's type (`true` or
  `1` for a boolean or bit, digits for an integer); for PostgreSQL syncd reads each
  column's type from the catalog and casts to the type without its length, so a value too
  long for a `varchar(8)` is refused by the database, not cut short. A column takes one
  value: an attribute giving a list of more than one fails the export, none writes NULL.
  From 0.9.2 SQL Server is cast too: it takes every text parameter as `nvarchar`, which
  compared with a `varchar` key kept its index from being used, so syncd reads the columns'
  types there as well and converts each parameter to its column's type (any length, so a
  value too long is refused rather than cut short).
- **`char(n)` columns of PostgreSQL.** Up to 0.11.0 only the first character of a value was written
  to a `char(n)` column, keys included, without an error, so two people could share one row; in a
  column of a domain type over `char(n)` or `varchar(n)` a value was cut to the domain's length.
  From 0.12.0 values are written whole, and one that is too long is refused. Run
  `syncd push <publication>` after the upgrade, then remove the rows written under a one-letter
  key by hand, in the table and in its membership table (`WHERE length(<key column>) = 1`):
  nothing else removes them. If several publications write the table, move the membership rows
  first (below).
- **Dates in SQL Server's `datetime` and `smalldatetime` columns.** From 0.12.0 they are converted
  through `datetime2`, so `2026-03-04` is the 4th of March whatever the login's language. Up to
  0.11.0 a login whose language puts the day first (German, French, British) stored the 3rd of
  April, and a day after the 12th failed. A wrong date stays until its row is written again: with
  such a login, run `syncd push <publication>` once after the upgrade. Tested on the statement
  syncd sends, not on a SQL Server.
- **Binary columns, from 0.9.2.** A binary column (`bytea`, `binary`, `varbinary`, `image`, a
  `blob`, Oracle's `raw`, Db2's `for bit data`) is written the value's bytes, sent as hex text
  the statement decodes. A value that is not UTF-8 text, for any other column, fails the
  export, as does one for a binary column of another database through the JDBC bridge; before,
  both were written with the invalid bytes replaced.
- **Transactions** (0.7.0's fixes after review). On PostgreSQL and MySQL the exports of a
  batch share transactions, up to 50 entities each, each entity behind a savepoint of its
  own: an entity that fails is rolled back alone, and the others commit together; should the
  transaction itself be lost (the connection drops, a deadlock, the commit fails), every
  entity in it fails. SQL Server, which ends the whole transaction on some errors, and the JDBC
  bridge commit each entity on its own. An entity's membership grants run after it, each
  on its own, with an outcome each. A statement that does not answer within 60 seconds
  fails and the connection is opened again.
- The account needs `SELECT`, `INSERT`, `UPDATE` and `DELETE` on the tables and read
  access to the catalog. `syncd test-connection` and the engine's start check that the
  tables and columns exist.
- **Several publications to one table.** Two publications may write one table, each its own entities
  (employees and contractors, say). From 0.12.0 each uses its own `account_state` and
  `grants.memberships`; one that has none uses those of the first publication to the table.
  `syncd validate` warns when they differ in `key` or `account_state`, because the unmanaged pass
  and the inventory list the table once, by the first one's.

    Up to 0.11.0 every publication used the first one's settings: a leaver of another publication
    could keep an enabled account, and memberships went to the first one's table. The upgrade does
    not correct what was written. After it, and **before any `syncd push`**, look for leavers whose
    accounts are still enabled, and move the membership rows of the other publications from the
    first one's table to their own by hand. `syncd push` adds the rows to the right table but
    leaves the old ones, which a later revoke then does not take back.
- Drift checks read rows back by key, up to 200 at a time; the unmanaged pass and the
  governance inventory list the table by key, 500 rows a page, and the groups as the
  membership table's distinct group names.
- From 0.12.0 a drift check compares values as the column's type holds them: `12.5` is the `12.50` of
  a `decimal(10,2)`, `false` the `0` of a `bit`, `007` the `7` of an integer. Before, such values
  stayed on the drift report and `revert` wrote them again at each check. SQL Server gives a
  `float` or `real` back with six digits, so map a number with more to a `decimal` column. In the
  inventory, a row whose `account_state` column holds neither of its two values is listed without
  a state, not as enabled, and a membership row whose group is NULL no longer ends the listing
  of a MySQL or SQL Server target.
- Refused on such a publication: `dn`, `object_classes`, containers, moves, `writeback`,
  `adopt`, `passwords`, computed `groups`, `references`, `strip_unmanaged_groups`.

### Through the JDBC bridge (Oracle, Db2)

A `jdbc` connector as the target writes through the JDBC bridge, version 0.2.0 or later,
with the database's driver in its `drivers/` directory. The connection is the one a `jdbc`
source takes:

```yaml
connectors:
  - name: app_db
    type: jdbc
    connection:
      bridge: http://127.0.0.1:50071
      token: { file: /etc/syncd/bridge-token }
      url: "jdbc:oracle:thin:@//app-db.example.com:1521/APPPDB"   # or jdbc:db2://...
      user: syncd_writer
      password: { env: APP_DB_PASSWORD }
```

- Each entity's statements are one transaction over one connection of the bridge: committed
  when the last succeeds, rolled back when one fails or when syncd or the bridge stops
  first.
- For `jdbc:oracle:` and `jdbc:db2:` URLs, table and column names are quoted in **upper
  case**, as those databases store unquoted names: `app.app_users` is `"APP"."APP_USERS"`,
  and a column named `group` works. A table created with a quoted lower-case name is not
  found. Other databases' names are written unquoted and fold as the database folds them.
- Each value is bound by its column's type: numbers, timestamps (Oracle's `DATE` holds a
  time, so it is one; `2026-10-25T10:13:51Z` and a date alone are taken), dates, booleans
  (`true`, `1`, `yes`). A value the column cannot take fails that entity's export.
- The account needs `SELECT`, `INSERT`, `UPDATE` and `DELETE` on the tables and to read
  their columns' descriptions.

Tested end to end against PostgreSQL 16, MySQL 8.0 and SQL Server 2022, and through the
bridge against Oracle Database 23ai Free, Db2 12.1 Community Edition and Apache Derby
(`tests/e2e/sql-target.sh`); CI also runs it against MariaDB and SQL Server 2019. The shared
transactions, the refusal of values too long for their column, and MySQL's reading of an
update that changed nothing have tests of their own against PostgreSQL and MySQL. Not run
against a production application's tables.

## REST services as targets

*Since 0.7.0; Cloud and SaaS pack, with the REST source.*

A publication to a `rest` connector writes one resource of a JSON API per entity through
request templates in its `rest` block. Sign-in, API keys, client certificates, the rate
limit and retries are the connection's, as for the [REST source](#rest-and-odata-services).

```yaml
publications:
  - name: people_to_app
    view: people
    target: app_api
    external_id: e.login                # names the resource for good
    attributes:                         # body field <- CEL over e
      name.givenName: e.first           # a dotted name is a nested field
      email: e.mail
    deprovision: disable
    rest:
      name: users                       # entries are userName=<key>,resource=users
      key: userName                     # the body field holding the key
      id: $.id                          # the service's id in its answers: {id}
      create: { path: /users, body: { active: true } }
      update: { method: PATCH, path: "/users/{id}" }
      delete: { path: "/users/{id}" }
      disable: { path: "/users/{id}", body: { active: false } }
      enable: { path: "/users/{id}", body: { active: true } }
      find: { path: /users, query: { userName: "{key}" }, records: $.items }
      read: { path: "/users/{id}" }
      list: { path: /users, records: $.items, paging: { style: offset, page_size: 100 } }
      members:
        add: { path: "/groups/{group}/members", body: { userId: "{id}" } }
        remove: { path: "/groups/{group}/members/{id}" }
```

- Templates take `{id}`, `{key}` and `{group}` (percent-encoded in paths). The attributes
  are merged into a call's body; `types` makes a field a number, a boolean or a list.
- An add finds the key first (`find`): a resource already there, or one a `409` says
  exists, is taken over and enabled rather than duplicated. An update sends what changed
  with `PATCH` (each changed field with its whole new value, a multi-valued one included,
  and a removed one as `null`), or everything with `PUT`; a `404` creates the resource
  again. The service's id is recorded with the entry.
- Entities are written side by side, up to the connection's `max_concurrency` (2 by
  default) at once; the exports of one entity, or of one key (a new key taking an old one),
  are written one after another, in order. `rate_limit` paces them all.
- Only reads are retried after a lost connection or a `5xx`. A `429`, or a `503` with
  `Retry-After`, is waited out for every method, from 0.12.0 for at most five seconds a request,
  retries included. Told to come back later than that, the target takes no request until then (ten
  minutes at most); its exports fail at once and are tried again, and `syncd status` shows it down,
  so `SyncdTargetDown` can fire for a service that only throttles. Up to 0.11.0 the engine waited
  out up to five minutes, five times a request, before it wrote to any other target.
- **A create whose answer is lost** (no answer, a `5xx`, an answer without the id) can have made the
  resource. With `find` the next try looks it up and takes it over. Without, from 0.11.0 the
  engine keeps it as a dead letter that begins `outcome unknown:` and sends neither it nor any later write of that
  entity on its own: look in the service, then `syncd retry --publication <p> --entity <id>`, or
  `syncd discard`. Give `find` wherever the service can look a resource up by its key.
- `syncd push` (from 0.9.2) needs `find`: a push writes each entry as an add, and without
  `find` a create would make a second resource beside the one the service has.
- Drift checks need `find` and `read`; the governance inventory and the unmanaged pass page
  through `list` (and `members.groups`, `members.list`) with the source's paging styles. From
  0.12.0 a listing that ends short of the service's `total` fails, and the pass with it; before,
  what was missing was taken for gone. Leave `total` out of that listing's `paging` when the
  service's count is not exact.
- From 0.12.0 a drift check ends after the first timeout, and gives the sources a turn every 25
  entries.
- Validation refuses unknown placeholders and methods, attributes without `update`, a
  deprovision policy without its call, and what a service cannot take (`dn`, containers,
  `writeback`, `adopt`, `passwords`, computed groups, `references`).

Tested against syncd's fake REST service only (`tests/e2e/rest-target.sh`), not against a
real application.

## Checking a connector

Before publishing, check a connector against the real system. Nothing here writes.

```sh
sudo syncd test-connection hr_db         # connect (and bind), report what answered
sudo syncd discover hr_db                # list tables, collections or directory entries
sudo syncd discover hr_db public.people  # a container's fields and a few records
```

`test-connection` reports a directory's change log and change numbers when its root DSE
publishes them, for a Debezium connector checks that the address can be listened on, and
for a REST connector signs in and reads the first page of the first object. Since 0.5.1 the
checks the console asks the engine for (a test, a discovery, a preview) fill in the
configuration's `{{ env.* }}` placeholders from the engine's own environment (its `--env`
file) first.
The console's configuration editor runs the same checks, with a schema browser and sample
records read as the engine would read them, for designers; each check is audited and
sensitive values stay hidden unless revealed.

**Which files a check may read.** From 0.12.0 a check asked for through the console or the control
API (a connection test, a discovery, a preview, a first-load dry run, a rehearsal) reads a CSV or
DSML connector's files only where the running configuration reads files already, or in the
directories listed in [`api.probe_paths`](configuration.md#probe-paths); the rest is refused (`403`
in the console). Up to 0.11.0 a designer could read any file the engine's account can read. On the
engine's host `syncd test-connection` and `syncd discover` have no such limit. Publishing is not
affected.

**What a check shows, from 0.12.0.** With `attributes.sensitive` set, values are left out, with a
note, wherever the names cannot tell what is sensitive: the columns of a new query, newly mapped
REST fields, a CSV file read with other columns or another delimiter. Designers see no values of a
new query until it is published, unless they hold a role in `CONSOLE_REVEAL_ROLES`. A check that
would have to sign in with a secret value the engine does not use for that server yet is refused:
try such a connector with `syncd --env <file> test-connection <connector>` on the engine's host, or
publish it first.

## Tested servers

The continuous integration suite runs each connector end to end against real servers, or
the stand-ins named below, on Ubuntu 24.04 runners (`tests/e2e` and
`.github/workflows/ci.yml` in the source repository; `docs/TESTED.md` there says which
rows are the real product and which are stand-ins). From 0.11.0 `docs/CONNECTOR-MATRIX.md` there names,
for each connector and system, the test that shows each operation (read, write, rename, leaver,
recovery and others), and which cells no test covers. 0.5.0's CI had not run in GitHub
Actions before the release's own pull request:

| Connector | Tested against | What is covered |
|---|---|---|
| PostgreSQL | PostgreSQL 16 | Logical replication of tables and a query with watched tables, a publication completed with a watched table it lacked, delta reads; since 0.5.0 a `TRUNCATE` whose transaction puts rows back, an emptying `TRUNCATE` held by the deletion threshold and approved, a resumed idle stream showing `streaming` |
| MySQL / MariaDB | The MySQL 8 and MariaDB packages of Ubuntu 24.04 | Binary log streaming and delta reads |
| SQL Server | SQL Server 2019 and 2022 (Microsoft's container images) | Change data capture, change tracking, delta reads, lost history; from 0.9.0 registry resolvers: the master user record's end-to-end test (`tests/e2e/master-record.sh`, 112 checks, with OpenLDAP as the target); from 0.9.1 also a registry added to two change data capture sources already loaded (`tests/e2e/master-record-existing.sh`, with single calls and with a bulk procedure), and to sources loaded from other streams with the registry in SQL Server (`tests/e2e/master-record-streams.sh`: OpenLDAP's access log and syncrepl and PostgreSQL's logical replication in CI; 389 Directory Server's Retro Changelog, MySQL's binary log and Active Directory's DirSync only where the script is run by hand) |
| MongoDB | MongoDB 8.0 | Change streams and delta reads |
| LDAP source | OpenLDAP 2.6 | Full reads, delta reads, syncrepl, failover to a second URL, the access log, a container renamed under the base, case-only renames |
| LDAP source | 389 Directory Server 2.4 | Retro Changelog (`cn=changelog`), anchored on `nsUniqueId` |
| Active Directory source | Samba AD DC (4.19 in the benchmarks) | DirSync streaming |
| LDAP target | OpenLDAP 2.6, with and without ppolicy | Adds, renames, moves, case-only renames, containers created and removed when empty, groups, references, since 0.5.4 a computed `memberOf` following the source's groups (added, renamed, losing a member, deleted), adoption, drift, write-back, entries moved by hand put back (`entryUUID`), permanent values, `openldap` profile; since 0.5.0 unmanaged entries and privileged members (`tests/e2e/unmanaged.sh`), a leaver taken out of groups made by hand except `keep_groups`, a rehired person taking over their locked entry; since 0.9.2 a target whose database was deleted and created again (`tests/e2e/target-lost.sh`): a modify and a rename add their entries back, `syncd push` writes the rest back and overwrites a value changed by hand, a missing parent is named and then created with `--create-containers`, a leaver deleted by hand is not added back |
| LDAP target | 389 Directory Server 2.4 | `389ds` profile: disable and re-enable, case-only renames, entries moved by hand put back (`nsUniqueId`), a move aside into a taken RDN |
| Active Directory target | Samba AD DC | Users and groups, containers, disable and move, group membership following moves, entries moved by hand put back (`objectGUID`), two users swapping names, a move aside into a taken RDN; since 0.5.0 unmanaged entries with a nested privileged group, `sam_account_name.on_conflict: unique` |
| Initial passwords on Active Directory | Samba AD DC over LDAPS and StartTLS, its certificate trusted through `ca_file` (`tests/e2e/ad-passwords.sh`, since 0.5.0) | Users created enabled with the password HR chose (they bind with it) or a generated one they must change; a connector with another CA, or none, refused the connection. The syncd repository's `docs/TESTED.md` still says the Samba row does not cover `unicodePwd`; its CI workflow runs this scenario |
| Debezium | Debezium Server 3.0, with PostgreSQL standing in for Oracle and Db2 | Snapshot, changes, tokens, either side stopping |
| JDBC bridge | PostgreSQL and Apache Derby through their JDBC drivers | Scrape and delta reads, tokens, TLS, the bridge stopping |
| CSV | Files written by the test | A glob, a done file, `watch`, a byte order mark, a sniffed delimiter, quoted and multi-valued cells; a replaced file applying its changes and deletes; skipped rows in the metrics and the status; a partial file not read until its done file appears; the probes |
| SCIM target | Two instances of syncd's fake SCIM provider (`syncd-fakes scim`): one with every feature, one without `PATCH` and with strict ETags | Users with e-mail addresses and booleans, a group with members, a changed row patched, a leaver disabled on one and deleted on the other, a resource that already existed adopted, drift reverted, the probes |
| Entra ID | syncd's fake Microsoft Graph (`syncd-fakes graph`), seeded with SKUs, a synced and a cloud-only user | Users with licences and a group; the synced user's properties skipped and counted (no dead letter) while its group and licence are written; the tenant read back as a source into OpenLDAP, and a change in the tenant following through the delta query; since 0.5.0 signing in with a certificate, and an assertion signed with another key refused |
| SCIM `private_key_jwt` | The fake Graph's token endpoint, standing in for the provider's authorization server | An assertion signed with the registered key buys a token; one signed with another key, or about another client, buys nothing |
| REST source | syncd's fake HR service (`syncd-fakes rest`), whose clock runs an hour behind (`tests/e2e/rest-source.sh`) | A full read in pages, delta reads by the service's own time, a delete by tombstone, `429` and `503` with `Retry-After`, a full read that breaks off and deletes nothing, a restart resuming from the checkpoint |
| Workday, SuccessFactors, UKG Pro | Fakes built from the vendors' published API shapes (`tests/e2e/hr-saas.sh`) | Workday's RaaS report with a refresh token and effective dates; SuccessFactors' OData entities joined into one person; UKG's personnel resources joined the same way |
| DSML files, both sides (since 0.6.0) | Two engines (`tests/e2e/dsml-airgap.sh`): the connected side writing over SFTP to OpenSSH 9.6's `internal-sftp` (host key pinned, an Ed25519 key), the far side publishing to OpenLDAP 2.6 under another suffix. **The transfer is the test script copying files** (checksum, file, done marker), as a diode would: no DSML gateway or data diode product is tested | The first start (changes, then a snapshot); a modification, a rename, a leaver and group membership; two batches in one interval written as one file; a lost file holding the files after it until a reconciliation's snapshot supersedes it; a damaged file refused until a good copy arrives; a file without its done marker; the SFTP server down, the exports kept (none in the dead-letter queue) and written once it is back, with no gap in the numbering; the far side rebuilt from nothing, with an entry changed by hand put right from a snapshot; every file that crossed validated against `DSMLv2.xsd` |
| Governance grants and inventory (since 0.7.0) | OpenLDAP 2.6 (`tests/e2e/grants.sh`, `inventory.sh`); tables, REST and SDK targets in their own scripts (see above) | Memberships, values and scopes granted and ended, a revoke, a one-member `groupOfNames` giving way to the placeholder member, the inventory's accounts, groups and members. Against Active Directory and Entra ID only in nightly jobs that need credentials, and have not run against a real domain or tenant; a nightly job runs the SCIM scenario against `scim2-server`. Not run against a hosted SCIM application |
| Secrets from a vault | A double of HashiCorp Vault (`syncd-fakes vault`), with AppRole (`tests/e2e/secrets-vault.sh`) | Two OpenLDAP connections bound with passwords read from it, both passwords rotated, the connections cut and remade with the new ones without a restart, only references in the configuration, status and logs |
| Active Directory conveniences | `syncd preview` against the running engine | The attributes computed from CSV records; `syncd validate` refusing the blocks on an LDAP target |
| Initial passwords | OpenLDAP with PostgreSQL streaming (`tests/e2e/passwords.sh`) | A person provisioned with an initial password binds with it; a change captured later replaces it; `generate` creates every entry with a password; the counts in `syncd status`; no password in the engine's log; since 0.5.0 a directory on another host over `ldap://` refused unless `allow_cleartext` |

What a connector does when its server fails is also tested without real servers, against
servers the tests run themselves (in the `test` job): one that accepts connections and
never answers, a port nothing listens on, and a scripted LDAP server that answers,
returns a result code, goes silent or drops the connection per request. They cover:

- **LDAP:** a refused connection or rejected bind failing over to the next URL; a silent
  server timing out a connection, a search or a full read; a write that times out or
  loses its connection marking the target down, so the rest of the batch fails at once;
  a result code failing only its own export; reconnecting at most once per wait; a held
  target writing nothing; a probe clearing a target marked down.
- **PostgreSQL, MySQL, SQL Server:** a silent server failing the connect at the 10-second
  limit, naming the server; a refused one failing at once.
- **MongoDB:** a silent server failing the first operation at the limit.

Since 0.5.0 a nightly workflow (`nightly-real.yml`) has jobs against real systems:
Microsoft Active Directory on Windows Server, a test Entra ID tenant, hosted SCIM
applications, PingDirectory, and Workday, SuccessFactors and UKG Pro tenants. Each runs
only once its credentials (or, for Active Directory, a self-hosted runner) are configured
in the syncd repository, and **at release none of them was**: those jobs have never run.
The one real-system job that runs every night needs nothing: the open-source SCIM server
`scim2-server`.

Not tested against a real server:

- **Ping Identity / UnboundID** (`unboundid` profile): only the mapping is unit-tested
  (a PingDirectory job is in the nightly workflow, not yet run).
- **Microsoft Active Directory** itself: Active Directory is tested through Samba AD DC.
- **SQL Server with Windows authentication** (from 0.9.3): no test signs in to a domain; the
  configuration, its validation and a failed sign-in's explanation are unit-tested.
- **Microsoft Entra ID** and **real SCIM applications**: the end-to-end tests use syncd's
  fake Graph and fake SCIM provider, which implement the subset syncd uses. Entra ID's
  certificate, federated-token and managed-identity sign-in are tested against the fake
  only.
- **REST services, Workday, SAP SuccessFactors and UKG Pro**: fakes only.
- **Vault, AWS Secrets Manager and Azure Key Vault**: doubles only.
- **Oracle and Db2 as sources**: PostgreSQL (Debezium) and Apache Derby (JDBC) stand in.
  Debezium's change events have the same shape for every database it captures. (As
  targets, Oracle Database 23ai Free and Db2 12.1 are tested in Docker.)
- **Red Hat Directory Server, ForgeRock / OpenDJ, Oracle DSEE and Oracle Unified
  Directory**: supported through the same standards (`389ds` profile, `cn=changelog`) but
  not in the suite.
- **Unmanaged entries on 389 Directory Server and Ping**: unit-tested only.

## Not supported

- **Other source families**: Kafka and inbound SCIM are not planned until a customer
  needs them. HR and SaaS services are read through the REST reader since 0.5.0; Workday
  SOAP and SuccessFactors `$expand` are not built.
- **Other targets**: files other than DSML, and APIs that take bodies other than
  JSON (since 0.7.0 REST services with JSON bodies are targets).
- **DSML over anything but a directory or SFTP**: a DSML gateway's SOAP or HTTP endpoint
  is not called; files go through a directory or an SFTP server. Not tested against a
  commercial DSML gateway or a data diode's transfer software.
- **eDirectory's change cache** as a stream.
- **NTLM** for SQL Server: Windows authentication is Kerberos only (from 0.9.3); the library
  that provides NTLM conflicts with the SSH library behind SFTP.
- **Entra ID with EC keys, an `x5c` header or a PFX file**: a certificate's key must be
  RSA, in PEM.
- **Password capture**: since 0.5.0 the OpenLDAP overlay and the 389 Directory Server
  plugin capture changes (built from source on the directory's host, tested on Ubuntu
  24.04 only), and the Windows password filter is compile-checked only, never loaded on a
  domain controller; see [Password synchronisation](password-sync.md).
