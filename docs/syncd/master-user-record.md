# Master user record

A **master user record** is one identity per person, built from several authoritative
sources and keyed by a **master user identifier (MUID)** that the person keeps for life. The
MUID is not syncd's: an external **registry** holds it, and syncd asks the registry for each
record's MUID, joins on it, keeps a ledger of each identity over its life, chooses each
attribute's value by a rule of its own, and hands the records it cannot join to an operator,
or to two.

This page describes **syncd 0.9.0** (tag `v0.9.0`, commit `4a9a6ab`), the latest release (see
[Releases](index.md)). Everything on it is new in 0.9.0: 0.8.1, the release before it, has none
of it. It follows the source repository's
operator guide, `docs/connectors/registry-resolvers.md`, its worked example,
`examples/master-record.yaml`, the runbook (`docs/RUNBOOK.md`), the release notes
(`docs/releases/0.9.0.md`) and the code where they are unclear. Upgrading to 0.9.0 is in
[Upgrading from 0.8.1 to 0.9.0](install.md#upgrading-from-081-to-090).

!!! info "Licensing"
    The master user record needs no pack of its own: resolvers, the identity ledger,
    survivorship, four-eyes decisions and the data-quality functions are part of the engine.
    A resolver is a setting of a **SQL Server** connector, which is in the **Enterprise
    Database** pack. Escalation tickets go through a ticket adapter, and adding one, like the
    SCIM `externalId` setting, is part of governance (the **Governance** pack). See
    [Licensing](licensing.md#packs).

## The scenario

A customer builds one master user record from two authoritative HR sources:

- **Source A** (`hr_a`) is keyed by **employee number**. Its employee types are codes
  (`FT`, `PT`, `PERM`, `CTR`, `CONS`, `INT`) that a lookup table translates to the **three
  valid employee types**: `EMPLOYEE`, `CONTRACTOR` and `INTERN`.
- **Source B** (`hr_b`) is keyed by its own person id and carries a **national ID** and an
  employee type that is already one of the three.
- Both sources create identities (`project: true`). One person in both becomes one identity:
  the two join on national ID and employee type (A's translated first).
- Every person has a **MUID for life**, kept in a SQL Server database and returned by a
  **stored procedure**: A's records are looked up by employee number, B's by national ID and
  employee type. syncd never creates, changes or writes back a MUID.
- What syncd cannot decide (several identities match, the registry's MUID disagrees with the
  identity found, an employee type the table does not translate) **waits for an
  administrator**, with the reason.
- The record is published to LDAP as `uid=<MUID>`, so an entry's name never changes.

The source repository runs this scenario end to end (`tests/e2e/master-record.sh`, in CI against
SQL Server 2019 and 2022 as the registry, with a login that may only execute the procedures, and
OpenLDAP): joins through the registry, translated codes, conflicts, an ambiguous record joined
by hand, a registry outage and its recovery, people the registry learns later, a restart,
rehires, merges and a changed MUID, bulk calls and a drift report, a refused record,
survivorship, mismatches and lookups by MUID, a split, four-eyes refusing the command line and
made-up approvals, the first-load dry run, adoption by key, hashed national IDs and held
duplicates: 112 checks.

```mermaid
flowchart LR
    A[(HR A<br/>employee number)] --> E
    B[(HR B<br/>national ID + type)] --> E
    R[(Registry<br/>SQL Server<br/>stored procedures)] -- "MUID for each record" --> E
    E["syncd engine<br/>join on MUID, then on<br/>national ID + type"] -->|uid=MUID| L[(LDAP)]
    E -- "records that wait:<br/>ambiguous, conflict, ..." --> C["Console<br/>Correlation page,<br/>tickets"]
```

## Configuration walkthrough

The pieces, in the order a record meets them. The complete example is in the source repository,
`examples/master-record.yaml`, which checks national IDs (a quality check) and carries, commented
out, four-eyes with `engine.config_signing_keys`, hash keys, held duplicates, survivorship, an ID
requirement and adoption by key; `tests/e2e/master-record-config.yaml` turns most of those on. Every new setting is optional:
a configuration without them runs as 0.8.1 ran it, and its `version` stays `1`.

| Setting | Where | What it does |
|---|---|---|
| `resolvers` | a `sql_server` connector | The registry's stored procedures: [The registry](#the-registry) |
| `resolve` | an object of any source connector | Which resolver gives the object's records which attribute, from which arguments |
| `require` | a view source | Checks a record passes before it joins or creates an identity |
| `must_agree` | a view | Attributes the records of one identity never disagree on (the MUID) |
| `duplicates` | a view source | Records of one source that share a join key: `report` or `hold` |
| `identity` | a view | The identity ledger: [The identity ledger](#the-identity-ledger) |
| `precedence.survivorship` | a view | How each attribute's value is chosen: [The golden record](#the-golden-record) |
| `correlation.four_eyes`, `require_reason`, `proposals_expire_after`, `person` | a view | Decisions by two operators, their reasons, and suggestions scored on a person's name and date of birth: [Escalation](#escalation) |
| `hash_keys` | top level | Keys of `hmac_sha256()`, for national IDs kept and joined as keyed hashes: [Hashed join keys](#hashed-join-keys) |
| `adopt.key` | a publication | Existing directory entries are adopted only when they do not hold another identity's MUID: [Adopting existing entries by key](#adopting-existing-entries-by-key) |

### The registry's resolver

A SQL Server connector lists the registry's procedures as **resolvers**; an object of any
source connector names one in **`resolve`**:

```yaml
connectors:
  - name: registry
    type: sql_server
    connection:
      host: registry-db.example.com
      user: syncd_registry                 # needs only EXECUTE on the procedures
      password: { env: REGISTRY_DB_PASSWORD }
      dbname: IdentityRegistry
      tls: verify_full
      ca_file: /etc/syncd/registry-db-ca.pem
    resolvers:
      - name: muid
        procedure: dbo.usp_GetMasterId     # schema.procedure
        params: ["@EmployeeNumber", "@NationalId", "@EmployeeType"]
        result: MasterId                   # the column of the first result set
        timeout_secs: 10
        concurrency: 8
        retry_unknown_after: 15m           # ask again about a person it did not know
        unknown_alert_after: 1d            # SyncdResolverUnknownAgeing after this
        refresh_after: 1d                  # ask again about known people: merges reach syncd
        bulk:                              # many records in one call (see The registry)
          procedure: dbo.usp_GetMasterIds
          param: "@Requests"
          batch_size: 500
          min_batch: 50

  - name: hr_a
    type: sql_server
    connection: { ... }
    objects:
      - type: person
        anchor: employee_number
        table: dbo.employees
        mode: delta
        watermark: row_version
        resolve:
          - attribute: muid                # the record attribute the answer becomes
            resolver: registry/muid        # connector/name
            args: [source.employee_number, null, null]   # CEL, one per parameter; null passes NULL

  - name: hr_b
    type: postgres
    connection: { ... }
    objects:
      - type: person
        anchor: person_id
        table: public.personnel
        mode: delta
        watermark: updated_at
        resolve:
          - attribute: muid
            resolver: registry/muid
            args: [null, source.national_id, source.employee_type]
```

| Resolver key | Default | What |
|---|---|---|
| `name` | required | Unique within the connector; objects name it as `connector/name` |
| `procedure` | required | `schema.procedure`, or `procedure` in the login's default schema |
| `params` | required | The procedure's parameters, in order, as `@Name`. Each is passed as `nvarchar`, by name |
| `result` | required | The column of the first result set that holds the answer (found ignoring case) |
| `timeout_secs` | `10` | Seconds a call may take before it fails and is tried again; 1 to 300 |
| `concurrency` | `4` | Calls at once, each worker on its own connection; 1 to 64 |
| `retry_unknown_after` | `15m` | How long after the registry said it does not know a record it is asked again; at least `1m` |
| `unknown_alert_after` | `1d` | Records unknown for longer count as ageing (status, metric, the alert `SyncdResolverUnknownAgeing`) |
| `refresh_after` | unset (never) | How long after a known answer it is asked again, so that a merge in the registry reaches syncd; at least `1m` |
| `bulk` | unset | A set-based procedure for many records at once: `procedure`, `param` (its one parameter), `batch_size` (default 500, 2 to 5,000) and `min_batch` (default 50, or `batch_size` when smaller; 1 to `batch_size`) |

| `resolve` key | What |
|---|---|
| `attribute` | The record attribute the answer becomes (`source.muid` in flows and join rules). It replaces an attribute of the same name the source sends |
| `resolver` | `connector/name` |
| `args` | CEL over `source`, one per parameter of the resolver, in order. `null`, an absent attribute or an expression that fails passes NULL. `lookup()` reads the tables of the views that read the object (below) |

**Lookup tables in the arguments.** An argument may translate a value with `lookup()`, as a
flow does: `lookup("employee_type", source.employee_type, "")` asks the registry with A's code
translated. The arguments are evaluated once per record, whatever view reads it, so the tables
are taken from the views that read the object: a table two of those views have with different
entries is refused by `syncd validate`, and one that none of them has is a warning (`lookup()`
then gives its default). A change to the table changes the arguments of the records it
translates, so they are asked about again. (Builds of 0.9.0 from before commit `e756b12`
gave `lookup()` there no table, so it always gave its default: a configuration that used it
gets new arguments on a later build, and its records are asked about again.)

`syncd validate` checks the resolver's name and parameters (`@Name`, no injection through
`schema.proc`), that `resolve` names an existing resolver with one argument per parameter, that
the arguments compile, and the bulk procedure's name, parameter, `batch_size`, `min_batch` and
that `result` is not `id`. The console's configuration editor edits resolvers (with `bulk` and
`refresh_after`) and `resolve`, keeping the arguments' positions.

### Joins that wait: `require` and `must_agree`

The view joins on the MUID first, then on national ID and employee type:

```yaml
views:
  - name: identities
    lookups:
      employee_type: { FT: EMPLOYEE, PT: EMPLOYEE, PERM: EMPLOYEE,
                       CTR: CONTRACTOR, CONS: CONTRACTOR, INT: INTERN }
    must_agree: [muid]
    sources:
      - connector: hr_a
        object: person
        project: true
        require:
          - name: unmapped-employee-type
            check: lookup("employee_type", source.employee_type, "") != ""
        flows:
          muid: source.muid
          employeeNumber: source.employee_number
          nationalId: source.national_id
          employeeType: lookup("employee_type", source.employee_type, "")
          givenName: source.first_name
          sn: source.last_name
        join:
          - { entity: muid, source: source.muid }
          - all:
              - { entity: nationalId, source: source.national_id, normalize: true }
              - { entity: employeeType, source: 'lookup("employee_type", source.employee_type, "")' }
      - connector: hr_b
        object: person
        project: true
        flows: { muid: source.muid, nationalId: source.national_id,
                 employeeType: source.employee_type, givenName: source.given_name,
                 sn: source.family_name }
        join:
          - { entity: muid, source: source.muid }
          - all:
              - { entity: nationalId, source: source.national_id, normalize: true }
              - { entity: employeeType, source: source.employee_type }
    precedence:
      default: [hr_a, hr_b]
    correlation:
      unmatched_alert_after: 1d
    quality:
      - name: one-identity-per-muid
        unique: e.muid
        severity: error

attributes:
  sensitive: [nationalId]
```

- **`require`** (a list of `name` and `check`, CEL over `source`) checks a record before it
  joins or creates an identity. A record that fails one, or whose check fails to evaluate,
  waits with the reason `require:<name>`. A record already joined stays. Here, an A record
  whose employee type the table does not translate waits as `require:unmapped-employee-type`
  until the source or the table is fixed.
- **`must_agree`** names the attributes the records of one identity never disagree on. A
  record does not join an entity holding another value; if those are the only entities its
  join rules find, it waits as `conflict`. An entity whose records come to disagree later
  (the registry changed its answer) is **quarantined**: its entries are not changed until an
  operator unjoins the wrong record. The quarantine names the attribute, never the values.
- **Publish only identities with a MUID**: the example's publication has
  `filter: has(e.muid)` and `dn: uid={uid},ou=People,dc=example,dc=com` with `uid: e.muid`.
- **National IDs are personal data.** `attributes.sensitive: [nationalId]` masks them, and
  the source fields that flow into them, in the explorer, the Correlation page and the
  reports, except for roles allowed to reveal them (each reveal is audited); see
  [Security](security.md#sensitive-attributes-and-reveal).

### Why a record waits

Every record that has not joined says why, in `syncd status`, `syncd correlation waiting`, the
metrics and the console's Correlation page:

| Reason | The record | What to do |
|---|---|---|
| `registry` | Has no answer from its resolver for its current arguments yet (the registry is down, the call failed, or it has not been asked yet) | Nothing, if the registry answers; see [Health](#health-and-what-to-do-when-it-fails) |
| `no-match` | Found no entity, and its source does not create entities | Fix the data, or join it by hand |
| `ambiguous` | Found several entities | Join it to the right one, or give it a new identity |
| `conflict` | Found only entities holding another value of a `must_agree` attribute | Correct the registry or the source, unjoin the wrong record, or give it a new identity |
| `reused` | Brings an identity key the ledger has with another fingerprint | [Keys are never reused](#keys-are-never-reused) |
| `duplicate` | Shares a join key with another record of its source, under `duplicates: hold` | [Duplicates within one source](#duplicates-within-one-source) |
| `require:<name>` | Fails the source's requirement `<name>` | Fix the data, or the rule |

An answer of "unknown" from the registry is an answer: the record is not held for it, and joins
(or waits) on its other join rules without a MUID. It is asked again every
`retry_unknown_after`, and the identity is published once it has a MUID (the example's
publication filter).

## The registry

### The procedures

```sql
CREATE PROCEDURE dbo.usp_GetMasterId
  @EmployeeNumber nvarchar(32) = NULL,
  @NationalId nvarchar(32) = NULL,
  @EmployeeType nvarchar(32) = NULL
AS SELECT MasterId FROM dbo.Identities
   WHERE (@EmployeeNumber IS NOT NULL AND EmployeeNumber = @EmployeeNumber)
      OR (@EmployeeNumber IS NULL AND NationalId = @NationalId AND EmployeeType = @EmployeeType);
GRANT EXECUTE ON dbo.usp_GetMasterId TO syncd_registry;
```

- syncd runs `EXEC [schema].[proc] @P = @P1, ...`, every parameter as `nvarchar`, in the order
  `params` lists them. SQL Server 2016 or later, and Azure SQL.
- The answer is the `result` column of the first result set. No row, or NULL, means the
  registry does not know the person yet. Several rows with different values are an error: the
  record is asked about again after 5 minutes (a record error), so fix the registry's data.
- syncd's login needs only `EXECUTE` on the procedures, not `SELECT` on their tables.

**Bulk.** A first read asks about every record, and a pass of `refresh_after` about every known
one. A second, set-based procedure answers many in one call. syncd passes it one `nvarchar(max)`
parameter, a JSON array with one object per record,
`[{"id":"0","EmployeeNumber":"E1","NationalId":null,"EmployeeType":null}, ...]` (`id` is
syncd's own; the other members are the resolver's `params` without `@`), and the procedure
returns one result set of the columns `id` and the `result` column. An id with no row, or only
NULL, is unknown; an id with two different values is an error for that record only. No
parameter may be named `@id`. The source repository's guide has the procedure written with
`OPENJSON` (database compatibility level 130 or more) as two joins joined by `UNION ALL`, one
for each way of looking up, with an index on `EmployeeNumber` and one on
`(NationalId, EmployeeType)`, both including `MasterId`.

How the engine uses it:

- It hands requests out every 100 ms, at most 2,000 a pass and never more than the workers'
  queues hold. While at least `min_batch` requests wait, a worker takes up to `batch_size` of
  them and calls the bulk procedure once; otherwise it calls the single procedure. A first
  load and a refresh pass go in bulk; the trickle of daily changes goes one by one.
- A bulk call that **times out** makes the resolver's bulk calls half as large; below
  `min_batch`, single calls are made. The size grows back by an eighth after every 10 calls
  answered in a row (`syncd status`: "at most 125 a call after timeouts"; the metric
  `syncd_resolver_bulk_batch_size`).
- A bulk call **refused for something one record's values can cause** (a conversion or
  truncation error, an overflow, an error the procedure raises) is asked again in halves, down
  to single calls: the record that causes it becomes a record error, and the others are
  answered. One hand-out makes at most 72 calls for 500 requests (never more than 128).
- A bulk procedure that refuses records the single procedure answers is **turned off**
  ("bulk procedure disabled" in `syncd status`, the metric `syncd_resolver_bulk_disabled`):
  the single procedure is used, and one bulk call is tried again every 5 minutes. It is not
  counted as the registry failing.
- Opening a connection has its own limit of 15 seconds: a registry that cannot be reached is
  the registry failing, not a batch too big.

### How records go through

1. A record arrives. Its arguments are evaluated and hashed, and it waits with the reason
   `registry` until the resolver has answered for those values.
2. The answer is stored with the record, and the record joins as usual. An answer of none
   (unknown) is stored too: the record goes on without the MUID and is asked again every
   `retry_unknown_after`.
3. A change that changes the arguments asks again; other changes do not. **A record already
   joined keeps its last answer** while the new one is asked for, so a registry outage holds
   back only new people and changed identifying values.
4. A failed call (the registry down, the login refused, a timeout) backs off from 5 seconds,
   doubling to 5 minutes, per resolver; the resolver is then **failing**, and is handed
   nothing while it backs off. A worker that dies is restarted and its requests handed out
   again; requests counted as handed out that no worker holds are handed out again within
   about 10 seconds.
5. A record the registry answers with an error of its own (two different identifiers, values
   it refuses, a single call timing out while others are answered) is a **record error**:
   asked again after 5 minutes, waiting meanwhile. The resolver goes on and is not failing.

Answers are kept in the store, so a restart asks only about what was waiting. Error messages
never carry the values the registry was asked with: SQL Server's error number, severity, state,
procedure and line are kept, the message of an error that quotes values (245, 2628, an
overflow, a duplicate key) is dropped, and argument values are replaced with `[value]`
elsewhere. The SQL Server driver's own log is off unless `RUST_LOG` names `tiberius`.

**Asking again.** With `refresh_after`, the engine goes through the stored answers 512 at a
time between source changes, and asks about those that old. Each pass finds when the next answer
falls due, and the next starts no sooner, nor within a minute of the last (an answer written
meanwhile brings it forward): while no answer can be due, the stored answers are not read. A new
answer is applied like any other: the record's MUID changes. **An answer of none never
takes a known MUID away**: the engine keeps it, logs a warning and counts it (`syncd status`:
"known identifiers came back unknown"; `syncd_resolver_forgotten_total`). Without
`refresh_after`, a known answer is kept until the record's arguments change, so a merge in the
registry never reaches syncd.

### Drift

`syncd resolver drift <connector/name> [--view <view>] [--limit N] [--format text|json|csv]`
asks the registry again about every answer the engine keeps, and lists those it would answer
differently now. It changes nothing: a difference reaches the records when `refresh_after` asks
again or the record's values change.

- It shows the counts (asked again, the same, changed, now unknown, now known, failed, not
  asked because the record changed since) and each difference: the kind, the source, the
  anchor, the attribute, the stored answer and the registry's answer now. `--limit` caps the
  list (100 by default); every difference is counted. `--format csv` gives one line per
  difference (`source,anchor,attribute,kind,stored,fresh`).
- The running engine makes it, with the resolver's `concurrency` and bulk procedure, beside
  its own calls: plan for one first read's worth of calls. It reads the stored answers 2,000 at
  a time, each page from a fresh snapshot, and never shows the arguments (national IDs).
- One runs at a time (another is answered busy). It stops early after 3 failed calls in a row,
  is cancelled when its caller gives up or the engine stops, reloads or loses an HA lease, and
  its list stops at 32 MiB. The command fails when calls failed or it stopped early.
- It needs the `operate` [access tier](security.md#access-tiers) (`ResolverDrift`).

### Health and what to do when it fails

`syncd status` shows a `resolvers:` line (records waiting, requests in flight, records unknown
and those unknown too long) and, per resolver, its calls, failures, unknown answers, seconds
spent, why it is failing (`FAILING:`), when a call last succeeded, the average and 95th
percentile call time over its last 200 calls, its bulk calls, the records waiting for it and its
record errors with the last one. Under each view it gives the waiting records by reason, with
the oldest. The console's engine page has the same in a **Resolvers** card.

- `syncd resolver call <connector/name> <arg>...` (`NULL` for NULL) makes one call from this
  host with the engine's configuration and credentials, and prints the answer or the error.
  `--bulk` reads the arguments in groups, one per request, and calls the bulk procedure once.
- Failing: the database down or unreachable, the login refused or without `EXECUTE`, calls
  longer than `timeout_secs`. Nothing needs restarting once the registry answers.
- Cannot keep up (records wait, nothing fails): raise `concurrency` (each worker holds a
  connection), index what the procedure looks up by, or give the resolver `bulk`.
- Unknown: the registry has no MUID for these people. The answer of none is stored, so they
  do not wait: they join on the view's other rules without the MUID, and are asked again every
  `retry_unknown_after`. `syncd status` counts them ("N unknown to the registry", and how many
  for too long), as do `syncd_resolver_unknown` and `syncd_resolver_unknown_ageing`. Have the
  registry create them, or correct the values it is asked with.

The alerts and metrics are in [Metrics and alerts](#metrics-and-alerts); the runbook entry is
"A resolver is failing or records wait for the registry".

### Sizing the registry

Each record is asked about once, then again when its arguments change; an unchanged full read
asks the registry nothing. Measured on SQL Server 2022 in Docker with 100,000 rows and the two
indexes, client and server sharing one 4 vCPU machine:

| Calls | Concurrency | Average call | 95th percentile | Requests a second |
|---|---|---|---|---|
| single | 1 | 0.37 ms | 0.61 ms | 2,680 |
| single | 4 | 0.74 ms | 1.34 ms | 5,387 |
| single | 8 | 1.04 ms | 2.03 ms | 7,661 |
| bulk, 500 a call | 4 | 18.2 ms | 27.6 ms | 109,933 |
| bulk, 500 a call | 8 | 30.2 ms | 43.2 ms | 132,247 |

A first load of two sources of 100,000 records each, with the identity ledger, is **estimated**
(from `syncd-bench --master-record --people 100000`, a debug build on 4 vCPU; the daemon itself
was not timed end to end against a registry) at 91 s with single calls at `concurrency: 4`,
73 s at `concurrency: 8`, and 67 s with bulk calls of 500 at `concurrency: 4`. With bulk calls
the engine's own work, about 3,500 answers a second, is the limit, and a registry 20 ms further
away hardly matters (70 s). With single calls a slower registry matters a lot: at 5 ms a call,
267 s at `concurrency: 4` and 139 s at 8. Single calls hand each worker at most 65 requests
every 100 ms. The sources are read at about 16,000 to 21,000 records a second, an unchanged full
read at about 70,000. The bench's peak memory (RSS) was 634 to 698 MiB across these runs. See
[Sizing, availability and recovery](availability-and-sizing.md#the-master-user-record) for the
engine's memory.

## The identity ledger

A view whose key is for life keeps an **identity ledger**:

```yaml
views:
  - name: identities
    must_agree: [muid]
    identity:
      key: muid                 # the view attribute that is the identifier for life
      fingerprint: [nationalId] # never changes under one key; kept only as a keyed hash
      fingerprint_key: { file: /etc/syncd-keys/identity-fingerprint.key }  # needed with fingerprint
      aliases: previousMuids    # filled with the keys merged into this one; optional
      retain_for: 7y            # erase a retired identity's history after this; optional
```

| Key | Default | What |
|---|---|---|
| `key` | required | The view attribute that is the identity's key for life. A source must flow it, or a computed attribute write it |
| `fingerprint` | empty | View attributes that never change under one key (a national ID). Kept only as an HMAC-SHA256 (16 bytes kept) of their normalized values. Not the key itself |
| `fingerprint_key` | required with `fingerprint` | A [secret reference](configuration.md#secret-references) (file, environment variable, Vault, AWS Secrets Manager, Azure Key Vault) to a key of at least 32 bytes (`openssl rand -hex 32`). The engine does not start without it |
| `aliases` | unset | A view attribute the engine fills with the keys merged into this one. No source may flow it and no computed attribute write it |
| `retain_for` | unset (for ever) | How long a retired or merged identity's records and history are kept; at least `1d` |

Per key, the ledger keeps the current entity, when the key was first seen and last changed, its
state (`active`, `retired` or `merged`), its entities and source records over time (each with
since and until), the fingerprint hash, and its events: `created`, `joined`, `left`,
`retired`, `rehired`, `merged-into`, `absorbed`, `key-confirmed`, `key-reused`,
`fingerprint-changed`, `erased` and `baseline`. An identity keeps its newest 500 events and 500
closed spans (open ones always), with counts of what was dropped. The ledger is in the store and
in its backups. Values over time are not in the ledger: they come from the entity history
(`engine.history`), and go with it.

**The fingerprint key.** A national ID has few enough values that its plain hash is turned back
into it in minutes; a keyed hash is not, without the key. So keep the key **out of `/etc/syncd`,
which `syncdctl backup` archives with the store**: in `/etc/syncd-keys/`, readable by the
`syncd` user only, or in a vault, and back it up apart. Both engines of an HA pair need the same
key. The key does not protect against someone who can read the engine's memory or its
configuration's secrets, and the store still holds the source records as the sources give them,
national IDs included.

**Changing the ledger's configuration.** The ledger remembers the key attribute, the fingerprint
attributes and the fingerprint key (by an identifier, never the key). When they differ at start,
or the view had no ledger, the engine brings the ledger up to the view's entities once, before
anything else, 1,000 at a time, with one `baseline` event per identity and nothing in the event
feed (so no webhooks). About 6 seconds for 100,000 entities (a debug build on 4 vCPU). A new
fingerprint (attributes or key) leaves the retired and merged identities' fingerprints unknown:
they are not compared, so whoever brings such a key gets it (the engine logs how many;
`syncd status` and `syncd_identity_fingerprint_unknown` count them). Choose the fingerprint and
its key once.

### `syncd identity`

| Command | What |
|---|---|
| `syncd identity show <view> <key> [--format] [--reveal]` | The state, entities, records, events and current values; how many events and spans were dropped, whether the fingerprint was made under another configuration, and whether it is of an earlier key attribute |
| `syncd identity history <view> <key> [--limit N] [--format] [--reveal]` | Newest first (200 by default), across every entity of the key, the keys merged into it and its rehires |
| `syncd identity at <view> <key> --time 2026-03-01T09:00:00Z [--format] [--reveal]` | The records and values at that instant (**point in time**), rebuilt from the entity history. It says so when history was pruned before then, when the identity's events before then were erased or dropped, or when the key did not exist yet |
| `syncd identity confirm <view> <key> [--reason R]` | Lets records waiting as `reused` with this key go on (audited). `--reason` is needed under `correlation.require_reason`; refused under `correlation.four_eyes`. The console's **Confirm key** does the same |
| `syncd identity erase <view> <key>` | Erases a retired or merged identity now, as `retain_for` does; refused for an active one (audited) |

Sensitive attributes are masked unless `--reveal`, under the usual reveal rules. The control
API's `GetIdentity`, `GetIdentityHistory` and `GetIdentityAt` answer the same, and
`syncd lineage <view> --key <MUID>` opens the identity's entity.

### Leavers and rehires

When every record of a key is gone, the key is **retired** and kept, and its entry is
deprovisioned as the publication's leaver policy says. When a record with the key comes back,
the key is **rehired**: its new entity publishes to the same entry (`uid=M123`), and with
`deprovision: disable` or a staged policy, the disabled entry is enabled again.

### Keys are never reused

A record that brings a known key with **another fingerprint** waits as `reused`: it does not
join the key's identity and does not get one of its own. This holds for a retired key too, and
after its history was erased. The alert `SyncdIdentityKeyReused` fires, and the console's
webhooks send `identity.key-reused`.

- Another person: correct the registry (or the source's mistyped value). The record is asked
  again and joins as its new answer says.
- The same person (a corrected national ID): confirm the key, with **Confirm key** on the
  waiting record on the console's Correlation page (operators; it asks for the identity key,
  and takes the reason given above the records), or `syncd identity confirm <view> <key>
  [--reason <why>]`. A reason is needed when the view has `correlation.require_reason`. The
  key takes the waiting records' fingerprint (`key-confirmed`), and they join or create its
  identity. All records waiting with the key must agree among themselves. Audited as
  `correlation.confirm_key` (`POST /api/v1/engines/{id}/views/{view}/identities/{key}/confirm`,
  with a session).
- On a view with `correlation.four_eyes`, a confirmation is a decision like the others: the
  command line and the direct route are refused (409), and **Confirm key** proposes it instead
  (a `confirm_key` proposal, with its reason), for another operator to approve on the same
  page.

### Merges in the registry

When **all** records of an entity come to hold another key M2 (the registry merged M5 into M2):

- if M2 has a live entity, the records move to it and M5's entity goes away;
- otherwise the entity is re-keyed to M2 and its entry is renamed (`uid=M5` to `uid=M2`).

M5's ledger records `merged-into`, M2's `absorbed`, and M2 keeps M5 in the `aliases` attribute.
No standard LDAP attribute holds former identifiers, so publish it only if your schema has one.
While the records of one entity disagree on the key, the ledger waits; with `must_agree` they
are also quarantined.

**A merge never overrides an operator.** When a record to move was joined or projected by hand,
unjoined by hand from the entity it would move to, or its join rules do not match that entity,
nothing moves: the entity is **held** (quarantined, "held for the identity key M2: ...",
counted by `syncd status` and `syncd_identity_held`). Join or unjoin the records as they should
be; the hold is lifted when the entity is looked at again and the reason is gone. A merge where
both entities have a record of the same source leaves the moved record waiting as `ambiguous`.

### Retention and erasure

`retain_for` erases a retired or merged identity once it has been so that long: its entity
history and its records list go; **the key, its dates, the fingerprint hash and the state
stay**, so the key is still never given to someone else. The engine checks once an hour and
erases 1,000 identities at a time, between its other work; an identity whose erasure fails is
logged ("a retired identity could not be erased") and skipped until the next start.
`syncd identity erase` does it on demand. Set `retain_for` and `engine.history` to what your
records policy says.

### Events for other systems

The engine keeps a feed of ledger events (`created`, `retired`, `rehired`, `merged-into`,
`absorbed`, `key-confirmed`, `key-reused` and `erased`), served as `ListIdentityEvents` and
pruned with the entity history's `keep_days` (30 days without history). The console turns
`created`, `retired`, `rehired`, `merged-into` and `key-reused` into the webhook events
`identity.created`, `identity.retired`, `identity.rehired`, `identity.merged` and
`identity.key-reused`, reading the feed only while an endpoint subscribes to one of them (see
[Webhooks](webhooks.md)). The feed has no event for a change of an identity's values.

## The golden record

An identity's entity is its **golden record**: one value of each attribute, chosen among the
records joined to it.

### Survivorship

By default an attribute takes the value of the first source in its precedence order that gives
one. `precedence.survivorship` chooses another strategy per attribute:

```yaml
precedence:
  default: [hr_a, hr_b]
  survivorship:
    givenName: most_recent      # the value changed last
    mail: first_non_empty       # the first source, in order, with a non-empty value
    employeeType: most_common   # the value most records give
    # every other attribute: precedence
```

| Strategy | The entity takes |
|---|---|
| `precedence` (default) | The value of the first source in the attribute's precedence order that gives one, empty or not |
| `most_recent` | The value that changed last: of this attribute, not of the record |
| `first_non_empty` | The first value in precedence order that is not empty |
| `most_common` | The value (as a set of values) that most records give |

- A value is empty when it has no values, or only empty or blank text. The strategies other
  than `precedence` pass over empty values; when every value is empty they take the first in
  precedence order. Ties go to the first in precedence order.
- **`most_recent`** goes by the instant syncd first saw the value its flow makes of the record
  change: a change read from the source, or a new registry answer. A change to another column,
  another attribute, or a change the flow makes the same value of keeps the instant, and so do
  reading the record again unchanged, a full read and a restart. **Values staged before 0.9.0
  have no instant** until they change: they lose to values that have one, and among themselves
  go by precedence. It is the engine's instant, not a time the source gives.
- `syncd validate` refuses an attribute listed twice, a computed attribute and an attribute no
  source of the view flows. The configuration editor has a **Survivorship** list under the
  view's precedence.
- `most_recent` stores the instants in the store, in a way 0.8.1 cannot read. The store records
  that it holds them (the `record-stamps` feature, `syncd store-format --features`), and
  `syncdctl rollback --keep-data` then refuses to go back to 0.8.1: see
  [Rolling back 0.9.0 to 0.8.1](install.md#rolling-back-090-to-081).

### Provenance: where each value came from

Each merged attribute says which source and record it came from and by which strategy:

- `syncd lineage <view> <entity>` (or `--key <MUID>`) prints `from <source> <anchor> by <rule>
  (<strategy>)`; `--format json` has `strategy`.
- The explorer's entity page shows `from <connector/object> by <strategy>` under each value,
  with the record's anchor on hover; so does the identity page.
- The control API has `strategy` and `anchor` in `GetEntity`, `GetIdentity`, `GetIdentityAt`,
  search results, candidates and suggestions, and `strategy` in `GetLineage`.
- **Anchors can be sensitive** (an employee number, a national ID): when a source's anchor field
  is in `attributes.sensitive`, or flows into a sensitive attribute, its records' anchors are
  left out of these, and of the mismatch report, unless revealed.

### Mismatches: where the records disagree

The **source mismatch report** lists the entities whose records give an attribute different
non-empty values, with each record's value, the value kept and the strategy that chose it:

```text
$ syncd mismatches identities --attribute givenName
view identities, attribute givenName: 1 entities whose records disagree (of 9 examined)
entity 3f0c...e1 key M1
  givenName = Anna (from hr_a/person E1 by most_recent)
    hr_a/person E1: Anna  (winner)
    hr_b/person P1: Annie
```

- `syncd mismatches <view> [--attribute <name>] [--limit <n>] [--format text|json] [--reveal]`;
  `--limit` is the number of entities listed (1,000 by default).
- Values are compared exactly, as sets: `111-11-1111` and `111111111` disagree even when a join
  normalizes them. Computed attributes and entities with one record are left out. Sensitive
  attributes are listed without values unless revealed.
- The running engine answers it from a snapshot, off its run loop, at most two pages at once and
  5,000 entities a page (a reply stops at 32 MiB); the command follows the pages. It is
  computed on request: **there is no metric or alert for it**.
- In the console, **Source mismatches** (from the engine page or the explorer) lists it by view,
  filters by attribute and downloads it as CSV: one row per record's value, at most 100,000
  entities, streamed, with the reports' formula guard, record anchors only when it reveals. The
  download is audited as `data.exported` before it starts; at most four run at once.

### Finding the record by its MUID

- `syncd lineage <view> --key <MUID>`: the entity of an active identity. A key the ledger does not
  have is refused, and so is a retired or merged identity, which has no entity (the message
  says which, or where it was merged).
- The control API's `GetEntity` takes `key` in place of `id`; a retired or merged identity
  answers `FAILED_PRECONDITION` with its state.
- The explorer's search has **Search by: Identity key (MUID)**, which opens the entity.
- The **identity page** (`/engines/{id}/identities`, **Identities** from the engine page or the
  explorer) finds an identity by its MUID and shows its state, its record now with where each
  value came from, its ledger (source records, keys merged in), a **Timeline** of ledger events
  and value changes across merged keys, the identity **At a point in time** you pick, and links
  to the explorer and the lineage export. Revealing follows the explorer's roles; each look is
  audited as `explore.identity`. Confirming a reused key and erasing an identity are not on the
  page: a reused key is confirmed from its waiting record on the Correlation page (**Confirm
  key**), and an identity is erased with `syncd identity erase`.
- **SCIM**: the governance setting **SCIM externalId** (`external_id_attribute`) names the MUID
  attribute, which must be one of the attributes governance keeps. A SCIM User's `externalId`
  is then the person's MUID, and `GET /api/v1/scim/v2/Users?filter=externalId eq "M1042"`
  finds them. A person without one keeps the entity id; unset, `externalId` is the entity id as
  before. See [Governance](governance.md).

## Escalation

Records that cannot join by themselves wait for an operator. 0.9.0 adds a second operator when
a view asks for one, reasons, tickets, an ageing alert per reason, decisions from a CSV, a split,
and suggestions scored on a person's name and date of birth.

### Deciding a record

| Decision | Command line | Console |
|---|---|---|
| Join to an entity | `syncd correlation accept --view <v> ... [--reason]` | **Join** or **Accept** on the Correlation page |
| A new identity of its own (an ambiguous or conflicting record of a projecting source, not one held for the registry or a requirement) | `syncd correlation new-identity --view <v> --source <connector/object> --anchor-key <hex> [--reason]` | **New identity** on the Correlation page; audited as `correlation.new_entity` |
| Take a record off its entity, to correlate anew | `syncd correlation unjoin --view <v> --source <s> --anchor-key <hex> [--reason]` | **Unjoin** on the explorer's entity page, **Wait for correlation** |
| **Split**: take it off and give it an identity of its own at once | the same with `--new-identity` | **Unjoin**, **New identity (split)**, which shows what becomes of the identities before anything changes; audited as `correlation.split` |
| List the waiting records | `syncd correlation waiting --view <v> [--source] [--reason ambiguous\|conflict\|registry\|reused\|duplicate\|require\|no-match] [--limit]` | The Correlation page, with a filter by reason (counts and the oldest age) |

A split record leaves its entity at once, is **pinned** to its new one like a record joined by
hand, and is held back from the targets until its identity is settled; the ledger ends its span
under the old key and, once the registry answers with its own key, begins one under it. A record
projected by hand (New identity) is pinned too.

### Four-eyes, reasons and signed approvals

```yaml
views:
  - name: identities
    correlation:
      require_reason: true          # each decision says why (kept in the history)
      four_eyes: true               # one operator proposes, another approves
      proposals_expire_after: 7d    # 1h to 90d; 7d when not set
```

- **`require_reason`**: each decision needs a reason (`--reason`, or the console's reason
  field), at most 1,000 characters, kept in the entity's history. Implied by `four_eyes`.
- **`four_eyes`**: joins, new identities, unjoins and splits, bulk accepts and confirmations
  of identity keys are **proposed** in the console and applied when **another** operator
  approves them. The engine refuses a decision on a four-eyes view that does not carry an
  approval the console signed, so **the command line is refused** ("view X requires four-eyes
  for correlation decisions: propose the decision in the console"), and so is the console's
  direct route (409). Turn `four_eyes` off only through a configuration change, which goes
  through the configuration's own approval.
- **`four_eyes` needs `engine.config_signing_keys`** with the console's public key: validation
  refuses `four_eyes` without it. Trust the console's key first
  ([Signed configurations](security.md#signed-configurations)).

**Signed approvals.** On approval, the console reads the engine's challenge from its status and
signs, with its configuration signing key (ECDSA P-256), a versioned message naming the
challenge, the view, the action (`join`, `new-identity`, `unjoin`, `unjoin-new-identity`,
`accept-batch`, `confirm-key`), the record, the target entity or key, a SHA-256 over a batch's
decisions, the proposal, the proposer, the approver, the reason's SHA-256, an expiry and a
nonce. The engine checks it against `engine.config_signing_keys` and refuses
(`PERMISSION_DENIED`, "the decision's approval is refused: ...") an approval that is unsigned
or signed by another key, for another record, action, entity, batch, reason or engine run,
expired (10 minutes; at most 15 ahead), approved by its proposer, or whose nonce it took before.
Nonces are kept in memory until they expire (at most 10,000) and go with a reload, which also
changes the challenge. The entity's history records who proposed, who approved and the key
("approved by B, signed by key K"). There is no way to sign an approval outside the console.

**Proposals** are kept in the console's database, so they survive engine restarts, failovers
and reloads:

- **Propose**: an operator; checked first by the engine with a dry run (a refused decision is
  not stored). A record is in one waiting proposal at most, single or in a batch (409).
- **Approve**: a signed-in operator (not an API token) who is not the proposer. The proposal
  ends `applied`; `failed` when the engine refused it (the record changed, or the engine does
  not trust the console's key) or refused every decision of a batch; back to `pending` when the
  engine was unreachable, busy or stopping and nothing was sent; `unknown` when the console lost
  the engine's answer (no answer in 5 minutes, or left `applying` for 10 minutes): look at the
  record's history before proposing again.
- **Reject**: another operator, with a note. **Withdraw**: the proposer. **Expire**: past
  `proposals_expire_after`.
- The database keeps the decider different from the proposer, and forbids changing what was
  proposed. Each step is audited (`correlation.proposal.proposed`, `.approved`, `.rejected`,
  `.withdrawn`, `.expired`, `.unknown`).

**Engine version.** The console and the engine must both be 0.9.0: the console asks the engine
for the `correlation-decisions-v1` capability and, without it, refuses dry runs, proposals,
approvals, CSVs of decisions, reasons, splits and bulk actions other than `join` (409, "needs an
engine of 0.9.0 or later"), which an older engine would ignore and apply.

### Decisions from a CSV

The Correlation page's **Decisions from a CSV** card takes a file or pasted text (RFC 4180, at
most 1 MiB and 1,000 rows): a header row, then one record a row, with `source` and `anchor_key`
(or `record` as `source:anchor_key`), `decision` (`join <entity id or identity key>`, `new` or
`dismiss`) and `reason`. Header names ignore case.

1. **Check** reads every row, looks its identity key up, and has the engine check the whole as a
   dry run. A table shows each row's error (a record named twice, an unknown decision, a missing
   reason where the view requires one, an identity key unknown, retired or merged) or its record
   and entity keys. The upload is kept with its SHA-256 (`correlation.csv.checked`).
2. **Apply** (or **Propose**, under four-eyes, as one batch proposal) is refused while a row has
   an error, for an upload already applied or proposed, and after a day. The rows are checked
   again first; a row that fails now stops the whole (409) and goes into the report.
3. **Outcome as CSV** downloads the rows with their outcome, with the console's formula guard.

A **dismissal** records that a record waits on purpose: it closes the record's ticket and opens
none until the record waits again. It is the console's: the engine still counts the record as
waiting (in the metric and the alert), and the Correlation page shows it with a badge.

### Tickets

**Escalation routes** send the records that have waited long enough to a ticket system, through
a ticket adapter already set up for governance (ServiceNow, Jira or a webhook; see
[Ticket systems](governance.md#ticket-systems)). There is **no page for routes yet**: an
administrator of everything sets them through the API, **with a session**: the routes take no
API token. For example, signed in with a local administrator's account:

```bash
curl -s -c jar -X POST https://syncd.example.com/api/v1/auth/login \
  -H 'Content-Type: application/json' -d '{"username": "admin", "password": "..."}'
curl -s -b jar -X POST https://syncd.example.com/api/v1/escalation-routes \
  -H 'Content-Type: application/json' \
  -d '{"reason": "ambiguous", "adapter_id": "<ticket adapter id>", "engine_id": 1,
       "view": "identities", "min_age_seconds": 86400, "max_per_hour": 30,
       "include_anchor": false}'
```

The session cookie is `Secure`: call the console over HTTPS, or on localhost. With the
notice-and-consent banner on, acknowledge it first (`POST /api/v1/auth/consent` with the same
cookie jar). `GET /api/v1/escalation-routes` lists the routes and `DELETE
/api/v1/escalation-routes/<id>` removes one.

| Field | What |
|---|---|
| `reason` | One of `no-match`, `ambiguous`, `conflict`, `registry`, `reused` and `require` (every `require:<name>`) |
| `adapter_id` | An existing ticket adapter |
| `engine_id`, `view` | Optional: the most specific route for a record wins |
| `min_age_seconds` | How long a record waits before it gets a ticket; 0 to 90 days |
| `max_per_hour` | Tickets a route opens an hour at most: 1 to 1,000, 30 by default |
| `include_anchor` | Whether the ticket names the record's anchor; off by default (turn it on only for anchors that are opaque numbers) |

- The console's escalation loop runs every minute on one console (a lease). It reads the waiting
  records of each routed reason (at most 2,000 per view and reason a pass, going on from where
  the last pass stopped), and opens **one ticket per record, reason and episode**, at most 50 a
  pass. A record that waits again after its ticket was closed starts a new episode.
- **A ticket carries no personal data**: it names the engine, the view, the source, the reason,
  how long the record has waited and a reference, `REC-` and 16 hex digits of an HMAC under a
  key of the installation; the anchor only when the route asks. No attribute value.
- A ticket is **closed** once a whole scan no longer finds its record waiting for that reason
  (joined, decided, gone) or it is dismissed: ServiceNow gets a `PATCH` with the resolve state
  and notes, Jira a comment and the adapter's `close_transition`, a webhook adapter a signed
  `correlation.escalation-resolved` event (it was opened with `correlation.escalation`).
  Deleting a route closes its tickets; the tickets of a view or an engine that is gone close
  after an hour.
- A ticket system that fails is retried after 1 minute, doubling to 6 hours, and holds back only
  its own tickets. A pass stops after `CONSOLE_ESCALATION_PASS_SECONDS` (300). Audited as
  `escalation.ticket.opened` and `escalation.ticket.resolved`.
- `GET /api/v1/engines/{id}/correlation/escalations` lists the ticket rows (state, attempts,
  last error).
- **Retention**, once an hour (0 keeps for ever; set in `/etc/syncd/console.env`):
  `CONSOLE_ESCALATION_KEEP_RESOLVED_DAYS` (180) for resolved tickets,
  `CONSOLE_CORRELATION_CSV_KEEP_DAYS` (30) for CSVs of decisions, and
  `CONSOLE_CORRELATION_DISMISSAL_GRACE_DAYS` (7) for dismissals whose record no escalation scan
  has seen waiting (only in views a route scans). The audit trail keeps every decision,
  dismissal and ticket event whatever these say.

### Ageing alerts

The engine keeps the oldest waiting time per view and reason
(`syncd_unmatched_oldest_by_reason_seconds`; `waiting: 1 registry (oldest since 3m)` in
`syncd status`; the Correlation page's reason filter). `SyncdEscalationAgeing` fires after 30
minutes over the reason's threshold:

| Reason | Threshold |
|---|---|
| `conflict`, `reused` | 1 day |
| `ambiguous`, `require:<name>` | 3 days |
| `no-match` | 7 days |
| `registry` | left to the resolver alerts |

Change a threshold by editing its line in `syncd-alerts.yaml`.

### Person scoring

`correlation.person` scores suggestions on a person's name and date of birth:

```yaml
correlation:
  person:
    given_name: { entity: givenName, source: source.first_name }
    surname: { entity: sn, source: source.last_name }
    birth_date: { entity: birthDate, source: source.birth_date }
    name_weight: 1                # above 0, at most 10; default 1
    birth_date_weight: 1          # the same
    name_similar_at: 0.85         # Jaro-Winkler, 0.5 to 1; default 0.85
```

- Each field names an entity attribute, and a source expression when it is not the source's
  flow of that attribute. A surname or a date of birth is needed; a given name needs a surname.
- **Names** are normalized, then compared: equal is a match; given name and surname swapped is
  `transposed` (0.9); otherwise the Jaro-Winkler similarity counts as `similar` from
  `name_similar_at`. A surname alone counts at 0.6 of its similarity.
- **Dates of birth** are read as `YYYY-MM-DD` (or with `/` or `.`), `YYYYMMDD`, `DD.MM.YYYY`,
  LDAP GeneralizedTime or a time value. The same day is a match; day and month swapped is
  `swapped` (0.5). Month-first dates (`MM/DD/YYYY`) are not read.
- The entities compared come from blocking keys (the surname, and the date of birth with its
  swapped day), at most 200 read a record, never every entity; a page of suggestions stops after
  40 ms on the run loop and says there is more. With 100,000 people and 1,000 accounts (a
  release build), 0.14 ms a record and a page of 100 in 15 ms at p95.
- The Correlation page's breakdown names `person name` and `person birth date`, with
  `transposed` and `swapped`. Person scoring does not apply to `correlation.other_views`.

## Data quality and privacy

### Checking identifiers

A mistyped national ID joins the wrong people, or no one. Four functions in the rules'
`identifier` category check identifiers (see [Computed attributes and rules](rules.md#identifiers)):
`digits(s)`, `luhn(s)`, `mod11(s, weights)` and `valid_national_id(s, "us_ssn" | "uk_nino" |
"nl_bsn")`. They check the format and check digits only: typing errors and placeholders
(`000-00-0000`), not numbers never issued. Use one in two places:

```yaml
# A source's requirement: a record with an invalid ID waits (require:valid-ssn)
require:
  - name: valid-ssn
    check: '!has(source.national_id) || valid_national_id(source.national_id, "us_ssn")'

# A view's quality check: entities with an invalid ID are counted and listed, nothing is held
quality:
  - name: valid-national-id
    check: '!has(e.nationalId) || valid_national_id(e.nationalId, "us_ssn")'
    severity: warning
```

### Duplicates within one source

Two rows of one person in one source (a rehire entered as a new employee, a contract beside the
employment) compete for one identity. A view source finds them with `duplicates`:

```yaml
sources:
  - connector: hr_b
    object: person
    duplicates: hold        # or report
```

- Records of the source that share a join key, as the source's join rules give it, are
  duplicates. Each record is indexed as it changes (a new registry answer included), so the
  work is per change, not a scan; the index is rebuilt when the engine starts.
- **`report`** counts and lists them; they correlate as any record (the first joins, the next
  waits as `ambiguous`). **`hold`** also holds each that has not joined: it waits as
  `duplicate`, and neither joins nor projects on the key it shares, until the source is fixed.
  A record that had joined before its duplicate arrived stays joined.
- `syncd correlation duplicates --view <view> [--source <s>] [--limit N] [--after P]` lists each
  group: the attributes the shared key joins on (never the values), and each record with the
  entity it joined or why it waits (the first 100 records of a group, with its total). So does
  the **Duplicates** card of the console's Data quality page (audited as `explore.duplicates`),
  and the control API's `ListDuplicates`.
- `syncd status` has a `duplicates:` line per view; the metrics `syncd_source_duplicates` and
  `syncd_source_duplicate_groups` {view, source, action}; the alert `SyncdSourceDuplicates`
  fires after an hour.

### Hashed join keys

A national ID can be joined on, and kept, as a keyed hash instead of the ID itself:

```yaml
hash_keys:
  national_id: { file: /etc/syncd-keys/national-id.key }   # or { env: .. }, { vault: .. }, ..

views:
  - name: identities
    sources:
      - connector: hr_a
        object: person
        flows:
          nationalIdHash: hmac_sha256(digits(source.national_id), "national_id")
        join:
          - { entity: nationalIdHash, source: 'hmac_sha256(digits(source.national_id), "national_id")' }
```

- `hmac_sha256(value, "<name>")` gives the HMAC-SHA256 of the value as 64 lowercase hex digits,
  keyed with the secret `hash_keys` names. The name is a literal; a name `hash_keys` does not
  have does not compile, and `syncd validate` says which call names it.
- The key is a secret reference to at least 32 bytes (`openssl rand -hex 32 > national-id.key`);
  an inline value does not parse, and a short or missing key stops the engine's start. Keep it
  out of `/etc/syncd`, which `syncdctl backup` archives, and keep a copy apart from the backups:
  without it the hashes cannot be checked again.
- Normalize before hashing (`digits()`, `lower()`): the hash of `123-45-6789` is not that of
  `123456789`. Two engines, or a dry run and an engine, give the same hash only with the same
  key.
- The key is never shown: `syncd status` and the console show an **identifier** for each key
  (`hash key national_id: key 3f9c01ab`), an HMAC of a fixed label, which tells keys apart. The
  configuration diff, a support bundle and the console's catalog show only that a key's
  reference changed. The console's configuration check reads no hash key: it compiles
  `hmac_sha256` by name only.

### Changing a hash key (rekeying)

A new key changes every value made with it: join keys, stored attributes, and what
publications export from them. Plan it as a change of every entity:

1. Store the new key where the old one is read from, or change the reference. The configuration
   diff warns ("hash key national_id: its secret reference changed"); the Compare tab, the
   approval view and the Publish dialog show it. The engine reads keys at start.
2. Before the start, run a [first-load dry run](#the-first-load-dry-run) with the new key: with
   the same sources it should join as before.
3. If a publication exports a hashed value, give it a `modification_threshold` below its entry
   count, so the changed values wait for approval.
4. Restart the engine (the daemon). It sees a key with a new identifier, logs "a hash key is
   another key than when the engine last ran", and runs a **full sync that recomputes every
   entity**; the sources stay stopped until it is done (a stop part way finishes it at the next
   start). `syncd run --once` refuses to run until the daemon has finished it.
5. Watch the full sync finish, then `syncd correlation waiting` for records that wait.
6. Approve the held changes (`syncd held`, `syncd approve`).
7. Remove the old key once no engine (an HA pair's other member, a restored backup) needs it.

An identity ledger whose fingerprint reads a hashed value is brought up to the new key (a
baseline, without events), so a leaver who comes back is rehired, not taken for key reuse. A
resolver whose arguments call `hmac_sha256` sends hashes to the registry: a new key sends every
record of that source to the registry again (`syncd validate` warns about such an argument).

## Going live

### The first-load dry run

```bash
syncd dry-run first-load /etc/syncd/engine/engine.yaml [--format text|json] [--sample 20] [--skip-targets]
    [--scratch-dir DIR] [--max-records N] [--min-free-mb MIB] [--registry-connections N] [--engine]
```

It reads every source in full, asks the registry about every record, correlates them in a
scratch store, plans the publications and lists the LDAP targets, and reports: the records read
per source; per resolver, records asked, answered, unknown, errors, calls and bulk calls; per
view, identities created, records joined per source, records that would wait by reason (with
samples), duplicates and identity keys; per publication, the entries to add and, for an LDAP
target, how many are at their DN already, would be adopted, would conflict or would be created.

- **Read-only**: nothing is written to a source, the registry, a target or the engine's store.
  The registry is only called through its procedures; the targets are only searched.
- **Each record is asked once**; a resolver that fails three times in a row is left, its
  remaining records reported as not asked. It opens half the resolver's `concurrency` in
  connections (at least one), beside the engine's own (`--registry-connections`,
  `SYNCD_DRY_RUN_REGISTRY_CONNECTIONS`). **The registry gets the first load's calls twice**:
  once for the dry run, once for the real load.
- **Bounded**: it stops, incomplete, past `--max-records` (`SYNCD_DRY_RUN_MAX_RECORDS`,
  2,000,000 by default, 0 for no limit; it keeps every record's indexes in memory, as the engine
  does) and when the scratch disk has less than `--min-free-mb` free (`SYNCD_DRY_RUN_MIN_FREE_MB`,
  1,024; checked before and every 50,000 records).
- **Where**: from the command line, the scratch store is made in the system's temporary
  directory, or `--scratch-dir` (`SYNCD_DRY_RUN_DIR`), never in the data directory unless named.
  With `--engine`, the running engine runs it with the file as a candidate configuration (the
  control API's `FirstLoadDryRun`, tier `operate`, and `configure` for a candidate), in its data
  directory or its `SYNCD_DRY_RUN_DIR`. One at a time per directory (`.first-load.lock`).
- It reads the file it is given, whatever `-c` or `SYNCD_CONFIG` say. Ctrl-C stops it (the report
  says "stopped early" and the command exits non-zero).
- **In the console**: a configuration version's Simulate tab has **First-load dry run**
  (designers), with **Leave the targets alone** to skip the targets. Audited as
  `config.first_load.started` before the engine is asked and `config.first_load` with the
  outcome. The console waits nine minutes (503 past 540 s): run a longer one with the CLI.
- Only LDAP targets are listed; for other targets the adds are counted, not told apart.

### Adopting existing entries by key

A directory that existed before syncd holds entries for many of the people the first load would
create. [`adopt`](configuration.md#adopting-existing-entries-adopt) takes them over; 0.9.0's
`adopt.key` keeps it from taking over another identity's entry:

```yaml
publications:
  - name: identities_out
    dn: uid={uid},ou=People,dc=example,dc=com
    adopt:
      match: [employeeNumber]                 # exported attributes that identify an entry
      base: ou=Legacy,dc=example,dc=com
      filter: (objectClass=inetOrgPerson)
      key: uid                                # the attribute holding the identity's key
```

An entry found that holds **another** value of the `key` attribute than the export's (another
identity's MUID, a retired person's entry) is not adopted: the add becomes a dead letter, "...
holds another identity's uid ...; it is not adopted: resolve it in the directory (or adopt it by
hand with `syncd adopt` if it is this person's)". An entry without the attribute is adopted; an
export without a value of the key is not adopted by an entry that holds one. The first-load dry
run reports adoptions and conflicts exactly as the LDAP connector decides them.

### The go-live checklist

1. **Validate.** `syncd validate` on the production configuration and host. Add identifier
   checks: `valid_national_id()` as a `require` on the sources whose IDs join, and as a quality
   check.
2. **Keys.** If national IDs are joined on or kept as hashes, and for the ledger's fingerprint,
   make the keys (`openssl rand -hex 32`), store them as secrets outside `/etc/syncd`, back them
   up apart from the engine's backups, check that `syncd status` shows each hash key's
   identifier, and decide who may change them, and how.
3. **Duplicates.** `duplicates: report` (or `hold`) on each source whose rows should be one per
   person.
4. **Adopt.** For each LDAP publication into a directory that has entries already, `adopt` with
   `match` on an attribute the old entries hold and `key` on the attribute holding the MUID.
5. **First-load dry run** with the production configuration. Check every source read in full,
   the registry's unknown and errors, the records that would wait and why, the duplicates, the
   adoptions and conflicts. Fix and run again until the report is what you expect; keep the JSON
   report with the change.
6. **First load.** Start the engine. A publication's `add_threshold` holds the first load's adds
   for approval (`syncd held`, `syncd approve`) until the joins look right. Watch `syncd status`
   until nothing waits for the registry.
7. **Alerts.** Load the 0.9.0 alert rules, and watch `SyncdResolverFailing`,
   `SyncdResolverUnknownAgeing`, `SyncdUnmatchedConflict`, `SyncdIdentityKeyReused`,
   `SyncdSourceDuplicates`, the data-quality alerts and the dead letters (adopt conflicts are
   dead letters).
8. **Retention.** Set `identity.retain_for` and `engine.history` to your records policy, and
   the console's escalation retention if the defaults do not suit.

## Metrics and alerts

| Metric | What |
|---|---|
| `syncd_resolver_waiting`, `syncd_resolver_waiting_oldest_seconds`, `syncd_resolver_in_flight` | Records with no answer for their current values, the oldest wait, and requests in flight (one per attribute a record waits on) |
| `syncd_resolver_unknown`, `syncd_resolver_unknown_ageing` | Records the registry does not know, and those past `unknown_alert_after` |
| `syncd_resolver_calls_total`, `_failures_total`, `_request_errors_total`, `_unknown_answers_total`, `_seconds_total`, `_forgotten_total` {resolver} | Single calls, failed calls, record errors, answers of none, time spent, known MUIDs that came back unknown |
| `syncd_resolver_bulk_calls_total`, `_bulk_requests_total`, `syncd_resolver_bulk_batch_size`, `syncd_resolver_bulk_disabled` {resolver} | Bulk calls and their requests, the batch size while reduced, and 1 while the bulk procedure is turned off |
| `syncd_resolver_failing`, `syncd_resolver_last_success_timestamp_seconds` {resolver} | 1 while the registry fails (not a record error, not bulk turned off); the last success (the start time until the first) |
| `syncd_resolver_records_waiting`, `syncd_resolver_records_waiting_oldest_seconds` {resolver} | Per resolver |
| `syncd_resolver_call_duration_seconds` {resolver, kind} | Histogram of call times, `single` or `bulk` |
| `syncd_unmatched_by_reason`, `syncd_unmatched_oldest_by_reason_seconds` {view, reason} | Waiting records per reason, and the oldest |
| `syncd_identity_keys`, `syncd_identity_held`, `syncd_identity_fingerprint_unknown`, `syncd_identity_other_key` {view} | The ledger: keys, entities held for an operator, retired identities whose fingerprint is not compared, records of an earlier key attribute |
| `syncd_source_duplicates`, `syncd_source_duplicate_groups` {view, source, action} | Records of one source sharing a join key, and their groups |

| Alert | Fires when |
|---|---|
| `SyncdResolverFailing` | A resolver's calls have failed for 15 minutes |
| `SyncdResolverNoRecentSuccess` | No call has succeeded for 15 minutes while records have waited as long; silent while nothing waits |
| `SyncdResolverWaitingAgeing` | A record has waited over an hour for an answer |
| `SyncdResolverUnknownAgeing` | Records have been unknown to the registry longer than `unknown_alert_after`, for an hour |
| `SyncdUnmatchedConflict` | Records have waited as `conflict` for an hour |
| `SyncdEscalationAgeing` | A record has waited longer than its reason's threshold, for 30 minutes |
| `SyncdIdentityKeyReused` | Records have waited as `reused` for 15 minutes |
| `SyncdSourceDuplicates` | Records of one source have shared a join key for an hour |

The eight are in `syncd-alerts.yaml` (the packaging copy and the Helm chart's are the same
file); load them on upgrade. There is no alert on record errors
(`syncd_resolver_request_errors_total`) and no metric for mismatches. The runbook
(`docs/RUNBOOK.md`) has an entry for each situation: a resolver failing, a reused identity key,
escalations ageing, duplicates in one source, a hash key changed, an entry not adopted, the
first-load dry run, and source records that disagree. See also
[Troubleshooting](troubleshooting.md#the-master-user-record).

## Known limitations

From 0.9.0's notes and the code at the tag `v0.9.0`:

- **Resolvers**: only SQL Server stored procedures, single or bulk; not other databases,
  functions or views. The first-load times are estimates from debug-build benches; the daemon
  was not timed end to end against a 100,000-row registry. After a restart, a record waiting on
  two resolvers is counted under all of its source's resolvers until it is looked at again.
- **Drift and mismatch reports** need the running daemon.
- **Correlation**: a record waiting under a join key that more than 256 waiting records share
  is not woken when an entity gains that key; it is tried again at the next full read of its
  source.
- **The ledger**: a merge where both entities have a record of the same source leaves the moved
  record waiting as `ambiguous`; the aliases attribute is not mapped to LDAP by itself; a console
  away longer than the feed's retention misses webhook events (the ledger keeps them);
  `syncd identity at` knows values only as far back as the entity history; a corrected
  fingerprint value brought by the same records is recorded silently; retired identities whose
  fingerprint is unknown can be given to anyone who brings their key, and no command lists them;
  a hold is lifted only when its entity is settled again; `syncdctl backup` does not leave out a
  fingerprint key kept in `/etc/syncd`.
- **The golden record**: no metric for mismatches, no webhook for a change of an identity's
  values; `most_recent` uses the engine's instant, not the source's; the mismatch report compares
  exact values.
- **Escalation**: no console page for routes and tickets; the ticket scan reads at most 2,000
  records per view and reason a pass; a dismissal does not stop the engine counting the record;
  person scoring does not apply to `correlation.other_views` and does not read month-first dates;
  four-eyes covers correlation decisions and confirmations of identity keys, not identity
  merges and erasures; only the console can sign an approval.
- **Data quality and go-live**: under `duplicates: hold`, a record that has joined stays joined
  when its duplicate arrives; the first-load dry run tells adds apart for LDAP targets only, asks
  the registry about every record, takes its limits from environment variables and flags, and
  checks free space every 50,000 records rather than reserving it; a run longer than nine
  minutes needs the CLI; rekeying is a full sync; three national ID schemes (US, UK,
  Netherlands), others through `luhn()`, `mod11()` or a custom function.
