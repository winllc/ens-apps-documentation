# Master user record

A **master user record** is one identity per person, built from several authoritative
sources and keyed by a **master user identifier (MUID)** that the person keeps for life. The
MUID comes from a **registry**: usually one outside syncd, or from 0.11.0
[syncd's own](#own-registry). syncd asks the registry for each
record's MUID, joins on it, keeps a ledger of each identity over its life, chooses each
attribute's value by a rule of its own, and hands the records it cannot join to an operator,
or to two.

This page describes **syncd 0.9.0** (tag `v0.9.0`, commit `4a9a6ab`), **syncd 0.9.1** (tag
`v0.9.1`, commit `7919791`), **0.9.2** (tag `v0.9.2`, commit `fb61cab`), **0.9.3** (tag
`v0.9.3`, commit `5379f8b`), **0.9.4** (tag `v0.9.4`, commit `d124a62`), **0.10.0** (tag
`v0.10.0`, commit `987581d`), **0.10.2** (tag `v0.10.2`, commit `021e3bd`), **0.11.0** (tag
`v0.11.0`, commit `feca3d6`, the latest release published) and **0.12.0** (commit `aab2c74`, not yet
tagged or published at the time of writing, 26 December 2026); see [Releases](index.md). Everything on it
is new in 0.9.0: 0.8.1, the release before 0.9.0, has none of it. It follows the source
repository's operator guide, `docs/connectors/registry-resolvers.md`, its worked example,
`examples/master-record.yaml`, the runbook (`docs/RUNBOOK.md`), the release notes
(`docs/releases/0.9.0.md`) and the code where they are unclear. Upgrading to 0.9.0 is in
[Upgrading from 0.8.1 to 0.9.0](install.md#upgrading-from-081-to-090).

**0.9.1** fixes faults of 0.9.0's master user record, found in production and in a review,
and adds commands for an operator. What it changes is marked "from 0.9.1", from its notes
(`docs/releases/0.9.1.md`), the guide and runbook at the tag, and a binary built from the
same source. Upgrading is in
[Upgrading from 0.9.0 to 0.9.1](install.md#upgrading-from-090-to-091).

**0.9.2**, **0.9.3** and **0.9.4** change it in a few places, marked "from 0.9.2" and so on,
from their notes (`docs/releases/0.9.2.md` to `0.9.4.md`), the runbook and
`docs/connectors/registry-resolvers.md` at the tags, and the code. From 0.9.2 a record waiting
as `conflict` joins once its entity comes to agree (see
[Joins that wait](#joins-that-wait-require-and-must_agree)). From 0.9.3
`syncd correlation rebuild` correlates a view's records again from scratch after its join rules
or resolvers changed ([Rebuilding a view's correlation](#rebuilding-a-views-correlation)), and
the registry's SQL Server connector can sign in with Kerberos
([The registry's resolver](#the-registrys-resolver)). 0.9.4 changes nothing on this page that
an operator sees, and neither does 0.10.0, except that an identity's history shows a change of a
multi-valued attribute that kept more than 16 of its values as "removed X, added Y"
(`syncd identity history`, the **Identities** page; `partial` in the JSON), and that
correlation proposals compare people rather than accounts once an administrator links an
account to its person ([Four-eyes, reasons and signed approvals](#four-eyes-reasons-and-signed-approvals)). Going back from 0.10.0 to
0.9.4 restores the store from the upgrade's backup
([Rolling back 0.10.0 to 0.9.4](install.md#rolling-back-0100-to-094)). Upgrading is in
[Upgrading from 0.9.1 to 0.9.2](install.md#upgrading-from-091-to-092),
[Upgrading from 0.9.2 to 0.9.3](install.md#upgrading-from-092-to-093),
[Upgrading from 0.9.3 to 0.9.4](install.md#upgrading-from-093-to-094) and
[Upgrading from 0.9.4 to 0.10.0](install.md#upgrading-from-094-to-0100).

**0.10.2** brings what 0.10.1 added to `syncd correlation explain`: it says what keeps a record from
the entity its rule finds ([Why a record waits](#why-a-record-waits)). **0.11.0** adds
[syncd's own registry](#own-registry) and its [stewards](#stewards), resolvers over
[a PostgreSQL function or a REST endpoint](#a-postgresql-function-or-a-rest-endpoint), the
[correlation workbench](#correlation-workbench) and joins that ignore spaces and the spelling of
accents. **0.12.0** counts `retain_for` from the retirement, which can **erase identities an hour
after the upgrade** ([Retention and erasure](#retention-and-erasure)), and joins a record that waited
between two people once only one is left.

!!! warning "0.9.0: a registry added to sources already loaded asks about nothing"
    In 0.9.0 a record is asked about only when its source sends it. A stream resumed from its
    checkpoint and a delta read send only what changes, so after `resolve` is added to an object
    that is loaded already, its records never get their identifier, and `syncd status` shows
    `0 records waiting`. 0.9.1 fixes this and the faults around it: see
    [Adding a registry to sources already loaded](#adding-a-registry-to-sources-already-loaded),
    which also says what to do on 0.9.0.

!!! info "Licensing"
    The master user record needs no pack of its own: resolvers, the identity ledger,
    survivorship, four-eyes decisions and the data-quality functions are part of the engine.
    A resolver is a setting of its connector: **SQL Server** is in the **Enterprise Database**
    pack, and from 0.11.0 **REST** in the **Cloud and SaaS** pack and **PostgreSQL**, syncd's own
    registry included, in Core. Escalation tickets go through a ticket adapter, and adding one, like the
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

0.9.1 adds two scripts. `tests/e2e/master-record-existing.sh` (in CI, SQL Server
2019 and 2022 and OpenLDAP, with single calls and, with `BULK=1`, a bulk procedure) adds a
registry to two change data capture sources that are loaded already, after rehearsing it, and
goes through what an operator does then: the status lines per source, `syncd resolver ask`,
`syncd correlation explain`, a record with nothing to ask with, an entry kept while the registry
refuses calls, and a flow edited in the file while the engine was stopped. Its registry notes
every request in a table, so the script counts what the registry was asked.
`tests/e2e/master-record-streams.sh` does the same for the other kinds of stream: OpenLDAP's
access log and syncrepl and PostgreSQL's logical replication run in CI; 389 Directory Server's
Retro Changelog, MySQL's binary log and Active Directory's DirSync (a Samba domain controller)
run only where the script is run by hand on a host that has those servers.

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

The registry's connector signs in with a SQL Server login (`user` and `password`), as here.
From 0.9.3 it may sign in with Windows authentication instead: `auth: kerberos` and a `keytab`
in place of `user` and `password`, as the service account the keytab holds (see
[SQL Server with Windows authentication (Kerberos)](install.md#sql-server-with-windows-authentication-kerberos) for the keytab, `krb5.conf` and the server's SPN). The login on SQL
Server is then that Windows account, with the same `EXECUTE` on the procedures. Kerberos is not
available on an engine started in FIPS mode, and the keytab is changed with a restart, not a
publish.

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

**From 0.9.1, `syncd validate` refuses two more `resolve` settings**, which 0.9.0
loads:

| Refused | The message |
|---|---|
| Every argument is `null`: the registry would be asked the same for every record | `connector hr_a: object person: resolve 1: every argument is null: at least one must read the record (source.<attribute>)` |
| An argument reads the attribute a resolver's answer is given as (`source.muid` in the arguments of the `resolve` that sets `muid`, or of another `resolve` of the object) | `... resolve muid: argument 1 reads source.muid, which a resolver's answer is given as: it has no value before the registry answers, and another one after` |

From 0.11.0 it also refuses an argument that calls `now()`, `uuid()` or `ulid()`, whose value is another
one each time, so the registry would be asked again for ever. An engine that runs such a configuration
already still starts, and logs an error. `effective()` and `effective_until()` get a warning.

**And it warns about setups that load and cannot do what was meant.** A warning refuses
nothing: a configuration that loaded before still loads. The engine logs the same warnings at
every start, and the answer to an applied configuration lists them.

| Warning | What follows | What to set |
|---|---|---|
| An argument reads an attribute an LDAP or Active Directory object does not list in `attributes` | The directory never sends it, so the argument is NULL for every record, and a record whose arguments are all NULL is not asked about (see [How records go through](#how-records-go-through)) | Add the attribute to the object's `attributes` |
| `refresh_after` shorter than `1h` | Every record the registry knows is asked about again each time it passes, for as long as the engine runs: for 100,000 records, `1m` is about 6 million calls an hour | `1d` is usual; at least `1h` |
| `unknown_alert_after` shorter than `retry_unknown_after` | A record the registry does not know counts as ageing, and `SyncdResolverUnknownAgeing` fires, before it was asked about a second time | Several times `retry_unknown_after` |
| `bulk.batch_size` above 2,000 | The engine hands the resolvers 2,000 requests at most in one pass, so a bulk call seldom carries more | 2,000 or less |
| A source with `project: true` joins on an attribute it has no flow for | The entities it creates do not hold the key, so another source's record of the same person does not find them by it: whether the two become one entity depends on which arrives first | Add the flow, or take `project: true` off the source |
| Two or more sources with `project: true` join only on the identifier, in a view with no `identity` ledger and no `require` on the identifier | For information: a person the registry does not know yet gets an entity per source, and they become one when the identifier arrives | A second join rule (national ID and type, as below) or a `require`, if the entities should not exist meanwhile |

The source repository's `examples/master-record.yaml` gives none of them. The warning about a
missing flow looks at flows only: an attribute a source sets on some records and not on others
is not seen.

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
  join rules find, it waits as `conflict`; from 0.9.2 it joins as soon as the entity comes to
  agree (0.9.0 and 0.9.1 left it waiting until the record changed or the engine restarted).
  Values are compared exactly, while a join rule ignores letter case unless it has
  `case_insensitive: false`: an identifier that two sources write in different case is found by the
  rule and then refused, for every person in both. Flow it in one case from every source
  (`uid: lower(source.uid)`). An entity whose records come to disagree later
  (the registry changed its answer) is **quarantined**: its entries are not changed until an
  operator unjoins the wrong record. The quarantine names the attribute, never the values.
- **`normalize`** on a join rule says what the comparison leaves out: `true` keeps letters and digits
  only. From 0.11.0 it also takes a list, `normalize: [trim, nfc]`: `trim` ignores spaces around a
  value, and `nfc` takes a letter typed as one character or as a letter and its accent (`é`) as the
  same. Waiting records follow at the full sync the new configuration brings; people already joined,
  or made twice, follow at a [rebuild](#rebuilding-a-views-correlation).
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
| `ambiguous` | Found several entities, or one that already has a record of the same source | Join it to the right one, or give it a new identity; or correct the source that holds the identifier twice |
| `conflict` | Found only entities holding another value of a `must_agree` attribute | Correct the registry or the source, unjoin the wrong record, or give it a new identity |
| `reused` | Brings an identity key the ledger has with another fingerprint | [Keys are never reused](#keys-are-never-reused) |
| `duplicate` | Shares a join key with another record of its source, under `duplicates: hold` | [Duplicates within one source](#duplicates-within-one-source) |
| `require:<name>` | Fails the source's requirement `<name>` | Fix the data, or the rule |

From 0.10.2 `syncd correlation explain` says more under a join rule that finds an entity and does not join
it: that the entity already has a record of the record's source, and which, or that it holds another
value of a `must_agree` attribute, and whether the two differ only in letter case or in what
`normalize` drops. It reads at most 32 entities and names attributes, never values. `--json` has
`occupied`, `occupied_by`, `disagreeing`, `disagrees_on` and `disagrees_in_form_only`.

From 0.12.0 an `ambiguous` record in a view with `must_agree` joins as soon as one of the two entities
stops agreeing. Up to 0.11.0 it went on waiting: run `syncd full-sync` once after the upgrade.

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
- **The procedure must only look up.** Dry runs, rehearsals and drift reports call it too, so one that
  creates an identifier for a person it does not know would create it during a rehearsal.
- Answer an `int`, a `bigint` or text. A `decimal` or `numeric` column without decimals gives
  `12345.0`, and still does in 0.12.0, whose [sources](connectors.md#sql-server) read `12345`: write
  `CAST(MasterId AS varchar(38))`.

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

### A PostgreSQL function or a REST endpoint

From 0.11.0 a resolver may also call a function on a `postgres` connector or a lookup endpoint on a
`rest` connector. Everything else on this page (the queue, retries, bulk calls and their halving,
drift, rehearsals) applies as it is. The console's configuration designer shows resolvers of SQL
Server connectors only: write these in the YAML.

```yaml
connectors:
  - name: registry
    type: postgres
    connection: { host: registry-db.example.com, user: syncd_registry,
                  password: { env: REGISTRY_DB_PASSWORD }, dbname: identity,
                  tls: verify_full }
    resolvers:
      - name: muid
        procedure: registry.master_id       # schema.function
        params: ["@EmployeeNumber", "@NationalId", "@EmployeeType"]
        result: master_id
        bulk:                               # optional
          procedure: registry.master_ids    # takes one jsonb argument; leave param out
          batch_size: 500

  - name: registry_api
    type: rest
    connection:
      url: https://registry.example.com/api
      auth: { token: { env: REGISTRY_TOKEN } }
    resolvers:
      - name: muid
        path: /people/lookup                # beneath url, in place of procedure
        params: ["@EmployeeNumber", "@NationalId", "@EmployeeType"]
        result: master_id
        bulk: { path: /people/lookup-many, batch_size: 500 }   # optional
```

| | PostgreSQL function | REST endpoint |
|---|---|---|
| One record | Each argument as `text`, by position; `RETURNS TABLE` or `SETOF` with the `result` column | `POST` of an object of the parameters without `@`, each a string or null; the answer is a `200` with an array of rows, or one row |
| Bulk | One `jsonb` argument, the array a SQL Server bulk procedure is given; returns `id` and `result` | `POST` of the same array; an array of rows with `id` and `result`, in any order |
| Unknown | No row, or NULL | `[]`, or a `result` of null. A `404`, an empty body or another shape is a failed call, never "unknown" |
| Refused for one record's values | SQLSTATE class 22, or an exception the function raises (P0) | `400` or `422` |
| It must only look up | Each call runs in a read-only transaction that is rolled back: a function that writes fails with `the function tried to write` | The endpoint's own duty |
| Rights | `EXECUTE` on the functions and `USAGE` on their schema | What the connector's `auth` signs in as |

Both answer at most 16 rows for each record asked about; more is an error for that record. The REST
calls share the connector's `max_concurrency` and rate limit with its reads, so keep the resolver's
`concurrency` within `max_concurrency`. The source repository's
`docs/connectors/registry-resolvers.md` has both functions written out.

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
   it refuses) is a **record error**: asked again after 5 minutes, waiting meanwhile. The
   resolver goes on and is not failing. In 0.9.0 a single call that times out while other calls
   of the resolver are answered is a record error too, and its record waits 5 minutes.
6. **From 0.9.1, that single call is a slow call**, not a record error: the
   registry was slow for it, which says nothing of the record. The record is asked about again
   after 1 second, then 2, 4 and so on each time its call times out again, up to 5 minutes.
   Three single calls timing out in a row, with no call answered between them, are the
   registry failing, and it backs off as in 4. `syncd status` counts slow calls apart from
   record errors ("N single calls timed out while others were answered (asked again
   shortly)"), and so does `syncd_resolver_slow_calls_total`.
7. **A record with nothing to ask the registry with.** When every argument of a record's
   `resolve` is NULL (the attributes they read are missing on the record), the registry cannot
   tell it from another. 0.9.0 makes the call all the same, with every argument NULL: it is
   answered unknown, stored, and made again every `retry_unknown_after`, for ever. **From 0.9.1 no call is made**: the engine answers none itself, the record joins as one the
   registry does not know (on the view's other rules, without the MUID), and it is not asked
   about again while its values stay so. When the record gets a value, it is asked about as any
   other. `syncd status` counts these per source ("N records have nothing to ask the registry
   with (every argument is empty)"; `syncd_resolver_source_nothing_to_ask`), and the log says
   so once per source and start, as a warning. `refresh_after`, `syncd resolver drift` and
   `syncd resolver ask` leave such records out too. From 0.11.0 this also holds for a record whose only
   arguments with a value are literals (`args: [source.emp, '"staff"']`); before, it was asked about with
   the literal alone, again and again.

Answers are kept in the store, so a restart asks only about what was waiting; from 0.9.1 a start also looks through the staged records of a source whose `resolve` is new or
changed (see [Adding a registry to sources already loaded](#adding-a-registry-to-sources-already-loaded)).
**From 0.9.1 an answer is taken without the spaces around it** (a `char(n)` column
pads its values: `M1   ` is `M1`), and an empty answer is no identifier: the registry does not
know the person. 0.9.0 takes the answer as sent. An answer stored padded by 0.9.0 stays as it
is until its record is asked about again, when its arguments change or after `refresh_after`:
set `refresh_after` for a while if the registry answers from a `char` column. Error messages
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

### Adding a registry to sources already loaded

A record is asked about when its source sends it. A source read in full every time
(`mode: scrape`) sends every record at its next read. A stream resumed from its checkpoint
(`mode: stream`: change data capture, a directory's changelog, replication) and a delta read
send only what changes.

**In 0.9.0 nothing else asks.** After `resolve` is added to an object that is loaded already,
or its arguments, a lookup table they name or a hash key change, the staged records of a
stream or a delta source are never asked about: `syncd status` shows `0 records waiting` and no
call, the entities never get their identifier, and a publication filtered on it publishes
nothing. A full sync does not ask either. On 0.9.0 the ways out are to switch the source to
`mode: scrape` for one read (which sends every record), or to change each record at the
source.

**From 0.9.1 the engine does not wait for the source:**

- **At a start**, when an object's `resolve` is new or changed (its arguments, a lookup table
  they name, a rekeyed hash key), the engine looks through that source's staged records, 500
  a turn between its other work, and asks the registry about each one that has no answer for
  its current values. The log says so, per source: `staged records looked through for ones to
  ask the registry about source=hr_a/person records=120000 asked=120000`, with `why=`. A
  finished look is recorded in the store, so the next start makes none; one a stop interrupted
  starts over.
- **A full sync** (`syncd full-sync`, or the one a new configuration starts) looks through
  every resolving source the same way. Records that have their answer are not asked about
  again: on a store with nothing missing it makes no call. A `resolve` added in the
  configuration file while the engine was stopped starts one too, on a single engine: the file
  computes differently from the one the engine last ran with (see
  [Changing the configuration](configuration.md#changing-the-configuration)). The sources
  start when it is done; the registry is asked meanwhile.
- **When an operator asks**: [`syncd resolver ask`](#syncd-resolver-ask) looks through one
  source's staged records the same way, now, with no restart, full sync or change of the
  source's mode.

While a look is under way or due, the source's line in `syncd status` says so, with how many
records it has read (see [Health](#health-and-what-to-do-when-it-fails)).

**What happens to the entities while the answers come in:**

- A record that is joined already keeps its entity. Its identifier is set when the answer
  arrives, and the entity is recomputed. Such a record waits for the registry (it counts under
  `resolvers:` in `syncd status`), not to join: `syncd correlation waiting --reason registry`
  does not list it.
- **Two entities of one person become one** (from 0.9.1). Two projecting sources
  that join only on the identifier each projected an entity per person while the records had
  no identifier to join on: sources loaded before the registry was added, or a person the
  registry did not know. When the second of a person's records gets the identifier the first
  one's entity holds, it leaves the entity it projected alone and joins the other, as a first
  load would have placed it; the entity it projected is deleted, and its entry too if it had
  one. It happens only when the record's join rules find exactly one other entity it may join.
  It does not happen to a record an operator gave an identity of its own, to one whose keys
  find several entities, or to one that disagrees on a `must_agree` attribute.
- **In 0.9.0 the two entities stay two** unless the view has an `identity` ledger: two
  entities with one MUID, each holding one source's attributes, both exported to one entry
  (the log warns `two entities are exported to one entry`), so only one source's values show.
- A view with an `identity` ledger moves the records by its key, in both releases.

Merging entities deletes the ones left empty: many at once cross a publication's
`deletion_threshold`, and wait for `syncd approve` (see
[Change safety](change-safety.md#modification-and-add-thresholds)).

**Entries are not removed before the registry has answered** (from 0.9.1). A
publication's `filter` may read the identifier (`filter: has(e.muid)`). In 0.9.0 a
reconciliation or an export that runs before the answers are in deprovisions the entry of
every entity that has no identifier yet, and the answers add them again: an outage in the
target for as long as the registry takes. So does a change to a record's arguments that takes
its entity out of the filter while the registry is asked again. From 0.9.1 an entity that no
longer passes the filter keeps its entry while the registry is asked about one of its records
(one with no answer for its current values, or one of a source whose staged records are still
looked through):

- A reconciliation or an export that would deprovision the entry leaves it as it is, and the
  log says how many a pass left: `removals held back: their entities wait for the registry
  publication=identities_out removals=120000`. They are in the log, not in `syncd status`.
- When the answer comes, the entity is planned again, also when the answer changes nothing of
  it. With an identifier it stays. A person the registry does not know is no longer waited
  for: the entry is deprovisioned then, as the filter says (a deletion threshold holds many of
  those for approval).
- While the registry is down the entry stays, and so does that of a record whose call failed,
  until the call is answered. This holds for any reason the filter has: **a leaver the filter
  takes out keeps the entry while one of their records waits for an answer** (changed values
  not answered yet, a registry that is down). `syncd status` shows how many records wait, and
  for how long.
- Only this removal waits. Modifications and renames go on, an entity that is deleted (its
  records gone) is deprovisioned at once, an emergency termination is not held, and an entry
  already leaving by a staged `deprovision` goes on by its clock.

**Still do it in two steps** when a publication's `dn` or an attribute it writes reads the
identifier (`dn: uid={uid}` with `uid: e.muid`), or a computed group's filter does: only the
removal of an entry waits for the registry, not these.

1. Add `resolvers` and `resolve`, and the flow and join on the identifier. Leave the
   publications as they are. Start, and wait until `syncd status` shows no record waiting and
   the look through each source is logged.
2. Then change the publications. Changed first, an entry whose DN needs the identifier is left
   where it is until the answer (`entity lost a DN attribute; leaving the exported entry as
   is` in the log), an attribute mapped from it is cleared until then, and a computed group
   whose filter reads it loses the member until then.

**Thresholds judge a load's answers together** (from 0.9.1). A publication's add,
modification and deletion thresholds judge together what one change brings, until the sources
are quiescent. A registry's answers arrive after that, a commit each. In 0.9.0 every commit of
answers is a change of its own: an approval releases what is held, and what the next answers
bring a moment later is held again. From 0.9.1 the adds, modifications and deletes of the
commits made while records are being asked about count together, and an approval given
meanwhile releases what is held and covers what the answers still on their way bring. This
lasts ten minutes at most, from when the sources went quiet or from the approval; what comes
later is judged anew, so a load whose answers take longer is judged in windows of ten minutes.
Records the registry is not asked about now keep nothing open: a call that failed and waits
for its retry, a registry that is down, a person it does not know, a known answer asked for
again after `refresh_after`. A load whose every commit of answers stayed under a threshold in
0.9.0 may now cross it, and wait for `syncd approve`. See
[Approving](change-safety.md#approving).

**During long operations** (from 0.9.1) records are handed to the resolvers, and
their answers applied, between the pages of a full sync, of a reconciliation and of a check
for unmanaged entries. In 0.9.0 the registry is not asked, and no answer applied, for as long
as one runs. Still not: during the full sync of a rekeyed hash key (whose sources are stopped
as well), up to 0.11.0 during the export that ends an initial load, and during the reconciliation
an approval runs. The registry is asked again when they end.

**A single pass** (`syncd run --once`) waits, from 0.9.1, until the registry has
answered for what its sources sent before it exports; a call that fails is left to the next
pass. In 0.9.0 it exports the records of the source that finished last without their
identifier, pass after pass. A single pass runs no full sync for a configuration file edited
since the last run, and records nothing of what the file computes: the daemon's next start
finds the change, or run `syncd full-sync` against the running engine.

**Rehearse it first**, with
[`syncd dry-run existing`](#the-rehearsal-for-sources-already-loaded): how many records the
registry will be asked about, what it answers, how many entities merge, and what each
publication will add, modify, rename and remove, beside its thresholds.

### `syncd resolver ask`

From 0.9.1. `syncd resolver ask <connector/object> [--unknown | --all]` has the
registry asked again about one source's records, with no restart, full sync or change of the
source's mode:

```text
$ syncd resolver ask hr_a/person
looking through 120000 staged records of hr_a/person: those with no answer for their current values are asked about (syncd status shows the progress)
```

| Form | What is asked about |
|---|---|
| no flag | The source's staged records are looked through, 500 a turn between the engine's other work, and those with no answer for their current values are asked about: what a start with a new `resolve` does. On a source where everything has its answer it makes no call |
| `--unknown` | Also, now, the records the registry answered none for, without waiting for `retry_unknown_after` |
| `--all` | Also every answered record, known ones included: plan for one call per record, as for a first read |

- `--unknown` and `--all` cannot be given together.
- A record keeps its answer while it is asked again, as with `refresh_after`: nothing is
  dropped, and no record waits. The answered records are gone through 512 at a time, handed
  out as the resolver has room (in bulk when it has a bulk procedure). A known record the
  registry now answers none for keeps its identifier. A record with nothing to ask with is not
  asked about.
- The command returns at once with what was queued. The source's line in `syncd status` shows
  the look and the pass while they go on ("its staged records are being looked through ...",
  "its answered records are being asked about again"). The log says what the look found
  (`staged records looked through for ones to ask the registry about ... why="an operator
  asked"`) and how many requests the pass made (`answered records asked about again, as an
  operator asked`).
- It is refused for a source that is not in the configuration (`no source <name> in the
  configuration (connector/object)`) and for an object without `resolve` (`<source> has no
  resolve: there is nothing to ask a registry about for its records`).
- It needs the `operate` [access tier](security.md#access-tiers) (`ResolverAsk`), and is
  answered between the pages of a full sync or a reconciliation too. There is no page for it
  in the console.
- Asked for again while it runs, the source's look and pass start over. A stop ends them: ask
  again after the start. A call that fails for an answered record is not made again by the
  command: an answer of none is asked for again after `retry_unknown_after`, a known one after
  `refresh_after`.

### Rebuilding a view's correlation

From 0.9.3. A record that is joined stays on its entity while its own data is unchanged and its
keys still find the entity. A full sync after a change to `join`, `require`, `resolve` or the
registry recomputes each entity's values but does not move such a record, and it keeps the
joins and unjoins made by hand, the registry's answers and the identity ledger. That keeps
identities stable from one configuration to the next; after a change meant to correlate
differently, it holds on to what the old rules made: records stay on the entities the old
rules put them on, the old configuration's answers are still used, and the ledger still holds
the old identities.

`syncd correlation rebuild --view <view>` correlates the view again from scratch, under its
rules as they are:

1. Publish the new configuration, and check it with the dry runs:
   [`syncd dry-run first-load`](#the-first-load-dry-run) shows how records join under the new
   rules.
2. Take a backup (`syncd backup`): a rebuild cannot be undone.
3. Rebuild:

   ```sh
   syncd correlation rebuild --view identities
   ```

   It says what it does and asks first; without a terminal it needs `--yes`. It needs the
   `configure` tier, as publishing a configuration does. In the console, **Rebuild view** on
   the Correlation page does the same, for configuration editors, with the view's name typed
   back to confirm; it is audited as `engine.view.rebuild`.
4. The engine restarts at once and, before its views load, forgets for that view: its
   entities, links, joins and unjoins made by hand, waiting records and their reasons,
   quarantine and quality findings, the `unique()` claims of its entities, and its identity
   ledger. It also forgets the registry's answers for the view's sources and takes them off the
   staged records, so every record is asked about again. The log says `view rebuild: its
   correlation, identity ledger and registry answers are forgotten; ...`, with the counts.
5. A full sync then correlates every staged record, a page at a time, with the sources stopped
   until it is done (as for a [rekey](#changing-a-hash-key-rekeying)); `syncd status` shows it
   running, and the log says `a view is being rebuilt: every record of it is correlated again
   by a full sync, with the sources stopped until it is done`. If it fails, the engine does not start the sources on a view only
   part rebuilt: the next start runs it again. Records of sources with `resolve` wait for the
   registry's new answers (`syncd correlation waiting`) and join as they come. The rebuild ends
   once none of the view's records waits for the registry any more (`view rebuild finished:
   every record was correlated again`). With an [identity ledger](#the-identity-ledger), the
   engine then opens once more to bring a new ledger up to the rebuilt entities, without
   events (`view rebuild done: the engine opens again to start the view's identity ledger`).
6. Check `syncd correlation waiting` and the entities, then approve the publications' deletes
   once the registry has answered (below).

What a rebuild keeps:

- **Entity ids.** The record that made an entity (its first record of a projecting source)
  gets that entity's id back when it projects again, so its exported entries, grants and
  history go on as they were, and its target entries are modified rather than deleted and
  added. Another record that was joined to it and now projects an entity of its own gets a new
  id. An entity whose records now join elsewhere is gone. Until the rebuild ends, a record that
  projects still takes its old id back.
- **`unique()` values.** The entities' claims are let go of as their deletes would let go of
  them, so a rebuilt entity claims its value again rather than getting a suffix; permanent
  values (`mode: assign_once`) and Active Directory account names stay taken, as on a delete.
- Staged records, permanent values, entity history, what each publication recorded as
  exported, held changes and dead letters.

**Deletes are held.** Every publication of the view holds its deletes from the rebuild on,
whatever its own `deletion_threshold`; `syncd status` lists `publication <name>` among the
deletes held back. An entry is deleted only for an entity the old rules made and the new ones
do not, which is what the rebuild was for, or for a record still waiting for the registry,
which is not. Once the registry has answered, approve them with `syncd approve "publication
<name>"` if they are intended (later deletes are judged by the publication's own threshold
again); a reconciliation after the rebuild that finds nothing to delete lets the hold go by
itself. See [Change safety](change-safety.md#approving).

**What it refuses.** A rebuild of a view whose rebuild is under way (`view <view> is being
rebuilt already: ...`); a rebuild of a view whose source with `resolve` another view reads too
(the registry's answers belong to the source, so forgetting them would change the other view's
entities as well); and a rebuild asked for while a long operation runs (it restarts the
engine: ask again when it is done). A single pass (`syncd run --once`) refuses to run while a
rebuild is asked for or under way: run the daemon until `syncd status` no longer lists it. A
stop part way through is finished at the next start.

The runbook entry is "Records stay joined after the join rules changed".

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
percentile call time over its last 200 calls, its bulk calls, the records waiting for it, from
0.9.1 its single calls that timed out while others were answered, and its
record errors with the last one. Under each view it gives the waiting records by reason, with
the oldest. The console's engine page has the totals and each resolver in a **Resolvers**
card.

**From 0.9.1, one line per source object with a `resolve`** follows the
`resolvers:` line:

```text
resolvers: 300 records waiting (oldest since 2m10s ago), 64 requests in flight, 500 unknown to the registry
  source hr_a/person       staged=120000 known=119000 unknown=500 waiting=300; 200 records have nothing to ask the registry with (every argument is empty)
  source hr_b/person       staged=80000 unknown=0 waiting=0; its staged records are being looked through for ones to ask about (40000 read)
```

| Part | What it counts |
|---|---|
| `staged` | The source's records in the store, as of the last commit |
| `waiting` | Records with no answer for their current values: asked about, or to be |
| `unknown` | Records the registry answered none for |
| "N records have nothing to ask the registry with (every argument is empty)" | Records every argument of whose `resolve` is NULL: not asked about (shown when not 0) |
| `known` | Records with an answer of a value for their current values. Left out while the source's staged records are still looked through: those not looked at yet would be among them |
| "its staged records are being looked through for ones to ask about (N read)" | A look is under way or due: after a start with a new or changed `resolve`, in a full sync, or after `syncd resolver ask` |
| "its answered records are being asked about again" | A `syncd resolver ask --unknown` or `--all` is under way, or waits for the registry to have room. Not shown for a source with no answer kept: there is nothing to ask about again, and the look asks about all its records |

A record counts once: waiting, else unknown, else with nothing to ask, else known. The counts
are kept as records change, and the staged count with every commit: the status, published
every second, walks nothing for them. In 0.9.0 the `resolvers:` lines are missing from
`syncd status` until the engine's first event; 0.9.1 shows them from the start. The console's
Resolvers card does not show the lines per source: use the command line. A record with
nothing to ask with still counts as waiting for a moment, until the engine has given its own
answer (at the next hand-out, every 100 ms), and for as long as its source's resolver has no
room or backs off. The count of records with nothing to ask is of records the registry was
asked nothing else about: one that another `resolve` of its object got an answer of none for
counts as unknown.

**`syncd correlation explain`** (from 0.9.1) explains one record and changes
nothing:

```text
$ syncd correlation explain --view identities --source hr_b/person --anchor P1
hr_b/person P1 (anchor_key=5031) in view identities
  staged: yes
  resolve muid (registry/muid):
    argument 1 (@EmployeeNumber): NULL
    argument 2 (@NationalId): a value
    argument 3 (@EmployeeType): a value
    answer: none yet
  queue: waiting for an answer since 2m0s ago; handed out (muid): a call is under way, or its answer waits to be applied
  view identities: waits to join: registry (since 2m0s ago)
    join rule 1 (muid): does not apply to the record (a condition has no value to match with, or its `when` does not hold)
    join rule 2 (nationalId, employeeType): finds 1 entity
```

- It says whether the record is staged; for each `resolve` of its object which arguments are
  NULL, whether it has an answer for its current values, how old the answer is and whether the
  registry knew the record; where it is in the resolvers' queue (waiting since, handed out,
  when it is asked next after a failed call, due); and in the view the entity it is joined to,
  or why it waits (as `syncd correlation waiting` says it) and how many entities each of its
  join rules finds now.
- `syncd correlation explain --view <view> --source <connector/object> --anchor <anchor>
  [--reveal] [--json]`. `--anchor-key <hex>` (as `correlation waiting` lists it) names a
  record whose anchor is not text, in place of `--anchor`. A record the engine does not hold
  answers `not staged: the engine holds no such record of <source>`, and the command still
  exits 0.
- **It never shows an argument's value or the answer's value** (national IDs, the MUID)
  unless `--reveal` is given, under the usual reveal rules: the listener must allow reveals,
  and the caller hold the `operate` tier; each reveal is logged. Without it the `read` tier is
  enough. The control API serves it as `ExplainRecord`. There is no page for it in the
  console.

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

Those figures are from **debug builds**: read them as an upper bound. 0.9.1's notes
measure the same bench with **release builds** on the same kind of machine (4 vCPU), 0.9.1
against 0.9.0:

| Registry calls | 0.9.0 | 0.9.1 |
|---|---|---|
| single, `concurrency: 4`, 0.74 ms a call | 78.5 s (2,593 answers a second) | 78.5 s (2,593 answers a second) |
| bulk of 500, `concurrency: 4`, 1.9 ms + 0.032 ms a record | 11.8 s (19,700 answers a second) | 11.6 s (19,800 answers a second) |

Reading (about 160,000 records a second for A, 125,000 for B, 540,000 unchanged) and peak
memory (about 700 MiB) are the same in both. What 0.9.1 adds per record is counters kept as
records change; a debug build of 0.9.1 is about 5% slower than 0.9.0's on the same load. The
registry is still a sleep in the bench, and the daemon was not timed end to end against a
registry.

## syncd's own registry { #own-registry }

From 0.11.0. Without a registry of your own, syncd can keep one in PostgreSQL and issue permanent
identifiers from it. It is off unless a resolver has `registry`; other resolvers go on as they were.

```yaml
connectors:
  - name: registry
    type: postgres
    connection: { host: registry-db.example.com, user: syncd_registry,
                  password: { env: REGISTRY_DB_PASSWORD }, dbname: syncd_registry,
                  tls: verify_full }
    resolvers:
      - name: pid
        params: ["@Namespace", "@Anchor"]   # and optionally "@Hint"
        registry:
          authority: people                 # 1 to 64 of A-Z a-z 0-9 _ -
          allocate: true                    # issue one for a person it does not know; default false
          decision_record: CHG-1234         # needed with allocate
          # hint_key: { env: REGISTRY_HINT_KEY }   # needed with allocate and "@Hint"
          # changed_hint: conflict          # default known

  - name: hr
    type: csv
    objects:
      - type: person
        anchor: employee_number
        resolve:
          - attribute: pid
            resolver: registry/pid
            args: ["'hr'", source.employee_number]
```

- **What it is asked.** A namespace (here the literal `'hr'`) and the record's stable key in it. Without
  `allocate` it only looks up, and a person it does not know waits as unknown. With `allocate` the
  running engine issues an identifier once; a retry gets the same one. Dry runs, rehearsals, drift
  reports, simulations and `syncd resolver call` never issue.
- **The identifiers** are a prefix, a number padded with zeros and a check digit: with prefix `P` and
  width 8, the first is `P000000018`. A number is never used again. A retired person keeps theirs, and
  gets it back when they return.
- **The hint** is optional: a national ID, or a name and date of birth. Two anchors with the same hint
  open a review and stay two people; nothing is merged by it. The engine hashes the hint with
  `hint_key`, a secret of at least 32 bytes, before the registry sees it. Give every engine that issues
  for the authority the same key, and keep it apart from the registry's database and backups.
- **A number given to somebody else.** By default (`changed_hint: known`) a known anchor is answered with
  its person whatever the hint, so a reused employee number gives the new person the old one's
  identity. With `changed_hint: conflict` the record waits for the registry, and a review
  (`reused-anchor`) opens for a [steward](#stewards) to decide. It needs `"@Hint"` and `hint_key`, and is
  not for a hybrid resolver. Set it on every resolver of the authority. Records already joined are
  compared only when they are asked about again (`refresh_after`, or `syncd resolver ask`).
- **One connector issues for an authority.** `syncd validate` refuses two; others may look it up.

### Setting it up

Run `init` as a database login that no engine uses, so that no engine owns the tables, whose triggers
protect the history of decisions. Then grant the engine's login `SELECT`, `INSERT` and `UPDATE` on the
`syncd_registry_*` tables and `USAGE` on their sequences.

```bash
syncd registry init     --resolver registry/pid
syncd registry create   --resolver registry/pid --prefix P --width 8
syncd registry status   --resolver registry/pid        # inactive: it issues nothing yet
# after a restore test of this database, and once the decision is approved:
syncd registry activate --resolver registry/pid \
      --decision-record CHG-1234 --restore-evidence RESTORE-TEST-2027-01-10
```

Until it is activated, and while it is suspended, records of unknown people wait for the registry as
they would for one that is down: nothing is issued and nothing is lost. `syncd registry suspend
--resolver registry/pid --reason "..."` stops issuing at once; lookups go on. Run `init` again after an
upgrade.

### Restores and failovers

A registry database that goes back in time would issue numbers a second time. syncd suspends issuing
when the database is not the one it last knew (restored, copied, or promoted in a failover, even a
clean one), and when it is behind the highest number an engine has used, which each engine keeps in
`<data_dir>/registry/<authority>.seen`. After a restore or a failover:

1. Before any engine reaches the database: `syncd registry suspend --resolver registry/pid --restored
   --reason "..."`.
2. List the identifiers your targets hold in a file, one a line: `identifier`, or
   `identifier,namespace,anchor`.
3. Read the `.seen` file of each engine ("epoch sequence") and take the highest sequence.
4. `syncd registry reconcile --resolver registry/pid --known FILE --at-least SEQUENCE --evidence REF`.
   It reserves again what the registry lacks and raises the sequence. It stays suspended.
5. Check `syncd registry status`, then `activate` again with the restore's evidence.

`syncd registry gaps` counts numbers that nothing holds. They are never reused.

### Hybrid: your registry first

A resolver with `external` asks another resolver (a procedure, a function or an endpoint) first and
remembers each answer. It can also give a person your registry does not know yet a **provisional**
identifier:

```yaml
      - name: person
        # namespace and anchor first, then the external resolver's own parameters
        params: ["@Namespace", "@Anchor", "@EmployeeNumber"]
        registry:
          authority: people-t
          external: mssql/muid
          provisional: { prefix: T, width: 9 }     # optional
          decision_record: CHG-1234                # needed while provisional ones are issued

publications:
  - name: people_to_ldap
    view: people
    provisional: { resolver: registry/person, attribute: pid }
```

- **Provisional identifiers are not published.** Every publication of a view these records reach must
  name the resolver and the attribute under `provisional`. It leaves a person out until the external
  registry knows them, unless `publish: true` is set.
- **An identifier changes only by a decision.** When the external registry knows a person who has a
  provisional identifier, or answers another one than before, a link proposal opens and the record
  keeps what it had. `syncd registry proposals --resolver registry/person` lists them; `syncd registry
  decide --resolver registry/person --proposal N --link --note "..."` (or `--keep`) decides one. After `--link`, run the
  `syncd resolver ask <source> --all` the command prints, or wait for `refresh_after`. A change that was
  linked, undone in your registry and then made again is proposed again from 0.12.0; 0.11.0 ignored it.
  One decided with `--keep` stays closed.
- Create the authority with `--provisional`. `allocate` and `hint_key` are refused here. To stop issuing
  provisional identifiers, set `issue: false` under `provisional` and keep the block while anchors hold
  some.
- **For people already in your targets**, list `namespace,anchor,identifier`, a line each, and run `syncd
  registry compare --resolver registry/person --from FILE`, then `backfill` with `--dry-run`, then
  `backfill` with `--checkpoint FILE`, before you point the sources at the hybrid resolver. An anchor that
  holds another identifier already gets a proposal and is not changed.

### Limits of the registry

- It is asked one record at a time, also the external one behind a hybrid resolver. Measured with the
  database on the same machine, one connection issued about 900 identifiers a second and eight about
  1,100 to 1,270; with 1 ms more a round trip, 76 and 120. Keep the database near the engines.
- The members of an HA pair keep a `.seen` file each.
- Link proposals of a hybrid registry are decided on the command line only.

## Stewards of a registry { #stewards }

From 0.11.0. The people of syncd's own registry belong to every engine that uses it, so a role on one
engine is not enough to decide who is who. Give stewards the role `operator` with the registry as its
scope, `operator@registry:<authority>`, on the **Users** page, and any role on the engine so that they
can open it. `operator` and `admin` on everything may decide too.

The **Identities** page has a **registry** panel for engines that use a registry: the person's identifier,
state, anchors, aliases, merged people, open reviews, decisions and events, and what holds the
identifier now (the entity in each view, the accounts in each target, the grants the console keeps),
which is what a decision would reach. **Two people decide, always**: one proposes with a reason, another
signed-in steward approves or rejects. Accounts linked to the same person count as one. A person is in
one open proposal at a time, and a proposal ends after 7 days.

| Decision | What it does |
|---|---|
| Merge | The second person is the first from then on: their identifier and aliases lead to the first |
| Split | Undoes a wrong merge |
| Keep apart | Closes a review: its two people stay two |
| Same person | Closes a `reused-anchor` review: the hint was corrected |
| New person | Closes a `reused-anchor` review: the number was given to somebody new. The first person keeps their identifier and loses the anchor; the record gets one of its own when it is asked about again |
| Retire | The identifier stays reserved for ever; a returning anchor gets it back |
| Rehire | The person is active again with the same identifier |

- **On approval** the console signs the decision with its configuration signing key, and the engine
  checks it against `engine.config_signing_keys`, as for
  [correlation decisions](#four-eyes-reasons-and-signed-approvals). An engine without that key refuses. If a
  person changed since the proposal, the registry refuses it as stale: propose again.
- **A proposal marked unknown** lost the engine's answer. Look at the person's record before you propose
  again.
- **Targets change** only once the engine asks the registry again: at `refresh_after`, or with
  `syncd resolver ask`.
- **On the engine's host**, `syncd registry show`, `reviews` and `steward` do the same (`syncd registry
  steward merge --resolver registry/pid --person A --person B --revision ...`). The command records the
  proposer and the approver as they are typed, and they must differ. It checks nobody's sign-in, so
  keep access to the registry's database to people who may decide alone.
- **The history of events and decisions cannot be changed**: the database refuses it. `syncd registry
  retention --resolver registry/pid --days N` lets rows older than that be deleted, by the database's
  owner; the default keeps them for ever.
- Looks at a person are audited as `registry.person.read`, and the steps of a proposal as
  `registry.proposal.*`.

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

**A rebuild** (from 0.9.3; see
[Rebuilding a view's correlation](#rebuilding-a-views-correlation)) forgets the view's ledger
with its entities, and once the rebuilt view's records no longer wait for the registry the
engine opens once more and brings a new ledger up to the rebuilt entities as for a view that
had none: nothing goes to the event feed, so no webhooks.

### `syncd identity`

| Command | What |
|---|---|
| `syncd identity show <view> <key> [--format] [--reveal]` | The state, entities, records, events and current values; how many events and spans were dropped, whether the fingerprint was made under another configuration, and whether it is of an earlier key attribute |
| `syncd identity history <view> <key> [--limit N] [--format] [--reveal]` | Newest first (200 by default), across every entity of the key, the keys merged into it and its rehires |
| `syncd identity at <view> <key> --time 2026-03-01T09:00:00Z [--format] [--reveal]` | The records and values at that instant (**point in time**), rebuilt from the entity history. It says so when history was pruned before then, when the identity's events before then were erased or dropped, or when the key did not exist yet |
| `syncd identity confirm <view> <key> [--reason R]` | Lets records waiting as `reused` with this key go on (audited); from 0.9.1 it also confirms the key for the records of an entity held for it (see [Keys are never reused](#keys-are-never-reused)). `--reason` is needed under `correlation.require_reason`; refused under `correlation.four_eyes`. The console's **Confirm key** does the same for a record that waits |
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

**A record that is joined already.** A record whose key changes, while it is joined, to a
**retired** key with another fingerprint leaves its entity and waits as `reused`, in both
releases: that key was another person's for certain, and nothing of it is taken over until it
is confirmed. A joined record that comes to bring the key of another **live** identity with
another fingerprint is treated differently by the two releases:

- **0.9.0** takes the record off its entity to wait as `reused`. Alone on it, the entity is
  deleted and its exported entry deprovisioned.
- **From 0.9.1** the record stays on its entity, and the entity is **held** for an
  operator (quarantined: "held for the identity key M123: its record hr_b/person P1 brings the
  key with another fingerprint than the ledger's; it stays joined, and takes nothing of the
  key. ..."). Its entry stays as it is, and nothing of the key goes over to it. `syncd status`
  counts the entity as held, `syncd quarantine` lists it, the alert is `SyncdQuarantined`
  (not `SyncdIdentityKeyReused`: the record is no longer counted under
  `syncd_unmatched_by_reason{reason="reused"}`), and the key's history records `key-reused`.
  The hold is lifted when the fingerprints agree (the value corrected at a source, or in the
  flows) or the registry gives the record another key. `syncd identity confirm` confirms the
  key for a held entity's record too, which then joins the key's identity. Under
  `correlation.four_eyes` that confirmation cannot be given: the command is refused, and the
  Correlation page proposes a confirmation only on a record that waits. Make the values agree.

**Two sources that write the fingerprint differently.** The fingerprint is made from the
values the sources flow, without spaces, punctuation and case: `123-45-6789` and `123456789`
are one fingerprint. Anything else is another one: a leading zero one source lost
(`012345678` and `12345678`), a prefix (`US-123456789`), a national ID one source flows as a
hash. The key then has the fingerprint of whichever record was settled first, and the other
source's record of the same person brings "another person's" value, for every person both
sources hold:

- a record that was not joined yet waits as `reused` (`syncd correlation waiting --view
  identities --reason reused`; `SyncdIdentityKeyReused` after 15 minutes);
- a record that was joined already (the sources were loaded before the registry answered,
  both answered in one batch; or the registry moved a record to a live key) is taken off its
  entity in 0.9.0, **for every such person**, with the entity deleted and its entry
  deprovisioned; from 0.9.1 it stays, and its entity is held (`syncd quarantine`,
  `SyncdQuarantined`).

Do not confirm them one by one. Make both sources flow the same value, in the flows of the
fingerprint attribute:

```yaml
flows:
  # B lost the leading zero: nine digits from both sources.
  nationalId: 'size(digits(source.national_id)) == 8 ? "0" + digits(source.national_id) : digits(source.national_id)'
```

Or flow the same `hmac_sha256()` of it from both; a source that has only a hash cannot be
compared with one that has the value. Check it first on a copy or with the
[first-load dry run](#the-first-load-dry-run): every person of both sources should join, none
wait as `reused`. Applied, the new flows recompute the entities (a full sync), the fingerprints
agree, and the records waiting or held join their identities. Confirm the key only for the few
people whose values differ for a reason of their own, such as a national ID corrected in one
system.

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

!!! warning "0.12.0 erases what is overdue about an hour after the upgrade"
    `retain_for` counts from the retirement. Up to 0.11.0 a record that arrived with the retired key
    could begin the period again, so some identities were kept longer than configured. 0.12.0 counts
    from the retirement for those too and erases them at its first hourly check. That cannot be undone,
    and where [replay](replay.md) is recorded, the time before the erasure can no longer be replayed. If
    you still need that history, raise `retain_for` before you upgrade.

From 0.12.0 a computed attribute that reads the merged keys (`identity.aliases`) is right as soon as two
identities merge. Run `syncd full-sync` once after the upgrade if you have one: the upgrade computes
nothing again by itself.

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
| Explain one record, read-only (from 0.9.1) | `syncd correlation explain --view <v> --source <connector/object> --anchor <anchor> [--reveal] [--json]`: see [Health](#health-and-what-to-do-when-it-fails) | None: the command line only |
| Correlate the whole view again from scratch, after its join rules or resolvers changed (from 0.9.3; it forgets every decision above) | `syncd correlation rebuild --view <v> [--yes]`: see [Rebuilding a view's correlation](#rebuilding-a-views-correlation) | **Rebuild view** on the Correlation page, for configuration editors; audited as `engine.view.rebuild` |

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

### The correlation workbench { #correlation-workbench }

From 0.11.0 the Correlation page, and the command line, help you choose a join rule before you publish it
and keep the queue of waiting records in order. None of it joins or links anything.

**What would each field do as a join key?** **Join key profile** on the Correlation page, or
`syncd correlation profile --view <view>`, reads the records in the engine's store. For each field of
each source it shows how many records have a value, how many values are distinct, how many are shared by
different people, how many records are stale, and whether it agrees with the other sources, with a
verdict: `proposed`, `collides`, `ambiguous`, `conflicts`, `no evidence`, `empty`, `coverage unknown`,
`display name` or `left out`. No value is shown, and sensitive fields are never profiled. A proposal is
evidence, not a decision.

- 24 fields for each source, up to 64 with `--max-fields`. A source with more than 100,000 records is
  sampled (`--max-values`, at most 1,000,000), and a profile keeps 4,000,000 values at most: it says at
  what rate it sampled. At most 32 pairs of fields are compared.
- Staleness needs `--observed-at <field>`, the field that says when the source saw the record.
- A profile is kept until a record or a link changes (the last four); `--refresh`, or **Make again**,
  makes it anew.

**What would another rule do?** Save the candidate as a version and choose **Compare join rules**, or run
`syncd correlation compare <candidate.yaml> --view <view>`. The view is built from scratch under both rule
sets, on a copy of the store, and the report shows the records joined and waiting under each, the pairs
joined and parted, merges, splits, records that move, and what each publication would add, change,
rename and remove.

- Merges of records known to be different people are **flagged**: those with different values of a
  `--distinct-on <field>`, those a label calls different, and those somebody unjoined by hand.
- `--labels <pairs.csv>` takes `source_a,anchor_a,source_b,anchor_b,same|different` rows (at most
  10,000) and adds precision and recall. Labels are not stored.
- **It asks no registry**: records a changed `resolve` would ask about count as waiting. Use
  [`syncd dry-run existing`](#the-rehearsal-for-sources-already-loaded) for those.
- It needs free disk for the copy and stops when it runs low, under the same settings as the
  [first-load dry run](#the-first-load-dry-run) (`SYNCD_DRY_RUN_DIR`, `SYNCD_DRY_RUN_MIN_FREE_MB`,
  `SYNCD_DRY_RUN_MAX_RECORDS`). The console waits 9 minutes.
- From 0.12.0 anchors and DNs that hold a sensitive value read `<hidden>` in it.

Both need permission to edit the engine's configuration in the console, or the `operate`
[access tier](security.md#access-tiers), and take the engine's one place for simulations and dry runs.

**Rejected suggestions.** **Reject** a suggestion that is wrong, with a reason. It is not suggested again
for that record while its evidence (the score's breakdown) stays the same, and comes back marked as
rejected before when the evidence changes. It stays on the record's card; **Suggest again** takes the
rejection back. **Accept all** leaves out a record whose best candidate is rejected. Rejections are kept
for `CONSOLE_CORRELATION_REJECTION_KEEP_DAYS` (365) and change nothing on the engine.

**Who looks after a waiting record.** **Take** names you, **Give** names another operator, **Take over** moves a
record somebody else has, and **Release** lets it go. The card shows the owner and since when, an open
escalation ticket and a waiting proposal. An owner whose account is disabled, or who may no longer
operate the engine, is marked as no longer active, and their records can be taken. A decision in the
console ends the assignment; one made on the command line leaves it for
`CONSOLE_CORRELATION_ASSIGNMENT_KEEP_DAYS` (90). The API lists both, 500 a page:
`GET /api/v1/engines/{id}/correlation/assignments?view=&owner=` and `.../correlation/rejections?view=`.

From 0.12.0 a correlation proposal can be rejected or withdrawn while the engine cannot be reached. Up
to 0.11.0 that could answer `503`.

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
- **In 0.9.0 the dry run acknowledges what it reads**, which a source takes as "kept": a CSV
  source deletes its done file, so the real load finds nothing to read. From 0.9.1 it acknowledges nothing.

### The rehearsal for sources already loaded

From 0.9.1. The first-load dry run starts from an empty store, so it cannot say
what a configuration does to records that are loaded already. `syncd dry-run existing`
rehearses against the store the engine has, and changes nothing. Use it for a `resolve` added
to loaded sources or changed, and before the first start of 0.9.1 on a store of 0.9.0 (see
[Upgrading from 0.9.0 to 0.9.1](install.md#upgrading-from-090-to-091)).

```bash
syncd dry-run existing [new.yaml] [--engine] [--json | --format text|json] [--sample 20]
    [--no-registry] [--max-seconds N] [--registry-connections N]
    [--scratch-dir DIR] [--max-records N] [--min-free-mb MIB]
```

Without a file it rehearses the configuration of `-c` (`SYNCD_CONFIG`), the one the engine
runs: that is the form for an upgrade. With a file it reads that one. It has two forms:

| Form | Where it runs | When |
|---|---|---|
| With `--engine` | The running engine rehearses, on a checkpoint of its own store, off its run loop: it goes on reading its sources and writing its targets meanwhile. In an HA pair, ask the active engine | A `resolve` added or changed on an engine that already runs 0.9.1. It is the control API's `ExistingDryRun`: the `operate` tier for the running configuration, and the **`configure` tier for a file sent as a candidate** (see the note below) |
| Without `--engine` | The command rehearses in its own process, on the store of a stopped engine or of a restored backup. It refuses while an engine runs on the store (`an engine runs on the store in <dir> (process N): ask it for the rehearsal (--engine), or stop it first`). Run it as the engine's user, with the engine's environment file: it reads the store's files and the secrets the configuration names (the registry's password, hash keys). Without `--engine`, a file named together with another one in `-c` is refused | An upgrade: the rehearsal has to be made by the new version's binary, which the running engine is not yet. Also a host without the memory for a second engine: restore a backup elsewhere (`syncd restore`) and rehearse there |

!!! warning "A candidate file with `--engine` needs the `configure` tier"
    `syncd dry-run existing new.yaml --engine` sends the file to the engine as a candidate
    configuration, which needs the `configure` tier, as `syncd dry-run first-load new.yaml
    --engine` does. On a host in strict
    [control API access](operator-guide.md#control-api-access) (every host installed with
    0.5.0 or later) the command line's certificate and the control socket stop at `operate`,
    and the command is refused: `refused: a rehearsal of another configuration than the
    running one needs the configure tier: it calls the registry with the environment's
    secrets`. The console has no page for the rehearsal.
    On such a host, rehearse a new configuration with the offline form instead (the engine
    stopped, or a backup restored on another host), or with a client certificate listed under
    `configure`. `syncd dry-run existing --engine` without a file (the running configuration)
    needs `operate` only.

What it does, on the copy:

1. It opens an engine of its own on the copy with the configuration, and recomputes every
   entity under its rules, as a reload does.
2. It looks through the staged records of every source with a `resolve`, and finds those with
   no answer for their current values: the records a start will ask about. With an unchanged
   `resolve` on a store where everything was asked, it finds none.
3. It asks the registry about them, and applies the answers: records join, and two entities of
   one person merge, as they will.
4. It plans every publication against a recorder, and counts what each would do.

```text
rehearsal of the existing store in 412.6s: 200000 records staged
source hr_a/person: 120000 records staged; its resolve is new or changed: the next start looks through them
  120000 records to ask about (0 waited already); 200 with nothing to ask with (answered none by the engine, no call)
  119800 asked: 119300 known, 500 unknown to the registry, 0 errors; 0 not asked
source hr_b/person: 80000 records staged; its resolve is new or changed: the next start looks through them
  80000 records to ask about (0 waited already)
  80000 asked: 79700 known, 300 unknown to the registry, 0 errors; 0 not asked
resolver registry/muid: 199800 to ask, 199800 asked, 199000 known, 800 unknown to the registry, 0 errors, 400 calls (400 bulk, 0 failed); a call took 310 ms on average, 720 ms at the 95th percentile
view identities: 200000 entities before, 120300 after: 79700 merged away, 0 created
publication identities_out -> directory: 200000 entries exported; 0 to add, 119300 to modify, 0 to rename, 80700 to remove
  deletion_threshold 10%: 80700 of 200000 entries: CROSSED, the engine would hold them until approved
  uid=10023,ou=People,dc=example,dc=com	modify	employeeNumber
  uid=77120,ou=People,dc=example,dc=com	remove	deleted
complete: yes; nothing was changed
```

The report gives, as text or JSON (`--json`; keep it with the change):

- per source with a `resolve`: records staged, whether the next start looks through them (its
  `resolve` is new or changed), records to ask about, lookups answered (known, unknown to the
  registry, errors), lookups with nothing to ask with, and lookups not made;
- per resolver: lookups to make and made, calls (bulk, failed), a call's mean time and its
  95th percentile, and why it was left if it was;
- per view: entities before and after, entities merged away, entities created, records
  waiting by reason (before, after, and those that did not wait before, with samples),
  entities quarantined;
- per publication: entries exported before, entries to add, modify, rename (a DN change) and
  remove (deleted, or disabled or moved aside as its `deprovision` says), the removals held
  back because the entity still waits for the registry, and each of its thresholds judged on
  those counts, with samples;
- `complete`, and why not when it is not. The command exits non-zero when the report is not
  complete.

A sample names a record by its source and anchor, an entry by its DN, and a modify by the
attributes it changes: never a value.

**What it guarantees:**

- **The engine's store is not written.** Every write of the rehearsal goes to the copy. The
  engine's store keeps no trace of it: the next start still makes its look, and still asks.
  The offline form reads the store's files and writes none of them.
- **No source is read, and none is told anything.** No connector is started; nothing is
  acknowledged to a source.
- **No target is connected to.** The publications are planned against a recorder. What the
  store says is exported is what an entry is compared with: an entry changed in the target
  behind the engine's back is not seen (drift detection finds those).
- **The registry is only called through its procedures**, as the engine calls it.
- **The copy is removed** when the rehearsal ends, fails or is cancelled. One a killed process
  left (a `.rehearsal-*` directory) is removed by the next rehearsal there and at the engine's
  next start.

**How it asks the registry:**

- As the first-load dry run: each record once, with the resolver's own `timeout_secs` and
  `bulk` procedure, over half the resolver's `concurrency` in connections (at least one)
  beside the engine's own; `--registry-connections` (`SYNCD_DRY_RUN_REGISTRY_CONNECTIONS`)
  sets another number. A resolver that fails three times in a row is left: its remaining
  records are not asked about, the report says why, and it is not complete.
- **`--no-registry` makes no call at all.** The report then says how many lookups a start
  would make ("N lookups would be made (none was)"), and plans the publications as they stand
  before any answer. Use it first, to know the load before putting it on the registry.
- `--max-seconds N` stops asking after N seconds. The records left are not asked about, the
  publications are planned with the answers there are, and the report is not complete.
- Answers a record already has that fall due again (`retry_unknown_after`, `refresh_after`)
  are counted and not asked for: the engine asks for them as it runs.
- **The real start asks again: the registry gets these calls twice.** Run it when the registry
  can take that (see [Sizing the registry](#sizing-the-registry)).

**Its limits:**

- **The copy** is a checkpoint: hard links to the store's files, made in the data directory,
  so it costs no space at first. It grows with what the rehearsal's engine writes, to about
  the store's size when every record is asked about. The rehearsal refuses to start unless the
  disk has the store's size free and `--min-free-mb` (`SYNCD_DRY_RUN_MIN_FREE_MB`, 1,024)
  beside it, and stops, incomplete, when less than `--min-free-mb` is left. `--scratch-dir`
  (`SYNCD_DRY_RUN_DIR`) makes the copy elsewhere; on another file system the files are copied,
  and twice the store's size must be free.
- **A second engine in memory.** The rehearsal's engine keeps the indexes of every record, as
  the engine does, beside the running engine's with `--engine`. Above `--max-records` staged
  records (`SYNCD_DRY_RUN_MAX_RECORDS`, 2,000,000 by default, 0 for no limit) it refuses.
  With `--engine` the limits are the engine's: `SYNCD_DRY_RUN_*` in the engine's environment.
  It has not been measured on a large store yet.
- **One at a time.** It holds the same lock as a first-load dry run (`.first-load.lock` in the
  directory of its copy; the file stays): one of either at a time there, and one at a time in
  the engine, beside a simulation too. Ctrl-C stops it; in the engine it stops at its next
  step when its caller goes, and when the engine stops, reloads or steps down in an HA pair.
- **Thresholds.** A publication's deletion, modification and add thresholds are judged on the
  rehearsal's counts together, as the engine judges what a registry's answers bring. A
  crossed threshold is reported, and its changes are counted all the same. Change windows and
  canaries are left out: every change is counted, whenever it would be written. A connector's
  `deletion_threshold` is not judged (no source is read), and a publication in report mode is
  not counted.
- **What is pending already is counted too.** Changes the store holds back or has failed to
  write (held for approval, waiting for a retry) are planned with the rest: rehearse the
  running configuration first (no file) to see them alone.
- **As of the copy.** Records a source sends after the checkpoint are not in it. A source the
  configuration adds has no record in the store: the report says so, and the first-load dry
  run is the one for it.
- **Order.** The engine exports as the answers come, a commit at a time; the rehearsal plans
  once, at the end. The counts are of the same changes; which entity of a merged pair stays
  may differ, and with it which entry is modified and which removed.
- **No page in the console**: use the command line.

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
   report with the change. The dry run models a first load into an empty store. For a registry
   added to sources that are loaded already, a changed `resolve`, or the upgrade to 0.9.1, run
   [the rehearsal](#the-rehearsal-for-sources-already-loaded) instead (from 0.9.1):
   first with `--no-registry` for the number of calls, then without. Check the records asked
   about against what the registry can take, the unknown and the errors, the entities merged,
   the records that newly wait, and each publication's removals beside its deletion threshold.
6. **First load.** Start the engine. A publication's `add_threshold` holds the first load's adds
   for approval (`syncd held`, `syncd approve`) until the joins look right. Watch `syncd status`
   until nothing waits for the registry.
7. **Alerts.** Load the 0.9.0 alert rules, and watch `SyncdResolverFailing`,
   `SyncdResolverUnknownAgeing`, `SyncdUnmatchedConflict`, `SyncdIdentityKeyReused`,
   `SyncdSourceDuplicates`, the data-quality alerts and the dead letters (adopt conflicts are
   dead letters). 0.9.1's rules file adds `SyncdRegistryHeldNotAsked`.
8. **Retention.** Set `identity.retain_for` and `engine.history` to your records policy, and
   the console's escalation retention if the defaults do not suit.

## Metrics and alerts

| Metric | What |
|---|---|
| `syncd_resolver_waiting`, `syncd_resolver_waiting_oldest_seconds`, `syncd_resolver_in_flight` | Records with no answer for their current values, the oldest wait, and requests in flight (one per attribute a record waits on) |
| `syncd_resolver_unknown`, `syncd_resolver_unknown_ageing` | Records the registry does not know, and those past `unknown_alert_after`. At the first start of 0.9.1 both drop by the records with nothing to ask with, which are counted apart from then on |
| `syncd_resolver_source_staged`, `syncd_resolver_source_known`, `syncd_resolver_source_unknown`, `syncd_resolver_source_waiting`, `syncd_resolver_source_nothing_to_ask`, `syncd_resolver_source_looking` {source} | From 0.9.1, per source object with a `resolve`: the counts of its line in `syncd status`. `_known` is absent while the source's staged records are looked through; `_looking` is 1 while a look is under way or due |
| `syncd_resolver_calls_total`, `_failures_total`, `_request_errors_total`, `_unknown_answers_total`, `_seconds_total`, `_forgotten_total` {resolver} | Single calls, failed calls, record errors, answers of none, time spent, known MUIDs that came back unknown |
| `syncd_resolver_slow_calls_total` {resolver} | From 0.9.1: single calls that timed out while others were answered (0.9.0 counts them as record errors) |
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
| `SyncdRegistryHeldNotAsked` | From 0.9.1. A view has had records waiting with the reason `registry` for 15 minutes while no record waits for a resolver, no resolver is failing and no source's staged records are being looked through, for 5 minutes: the records are held, and nothing asks the registry about them. `syncd resolver ask <connector/object>` |

The first eight are in 0.9.0's `syncd-alerts.yaml` (the packaging copy and the Helm chart's are
the same file); 0.9.1's file adds the ninth, and 0.9.2 to 0.10.0 add none (0.10.0's five new
rules are about the engine's run loop, disk and store; see the [Operator guide](operator-guide.md#alert-rules)).
Later releases add none about the master user record. Load them on upgrade. There is no alert
on record errors (`syncd_resolver_request_errors_total`) or slow calls, and no metric for
mismatches. The runbook (`docs/RUNBOOK.md`) has an entry for each situation: a resolver failing,
a reused identity key, escalations ageing, duplicates in one source, a hash key changed, an
entry not adopted, the first-load dry run, and source records that disagree; at 0.9.1 also
"Records are held for the registry but not asked about" and "Before a registry is added to
loaded sources, or an upgrade: the rehearsal"; at 0.9.3 also "Records stay joined after the
join rules changed". See also
[Troubleshooting](troubleshooting.md#the-master-user-record).

## Known limitations

From 0.9.0's notes and the code at the tag `v0.9.0`:

- **Resolvers**: up to 0.10.2 only SQL Server stored procedures, single or bulk; from 0.11.0 also
  [PostgreSQL functions and REST endpoints](#a-postgresql-function-or-a-rest-endpoint). syncd's own
  registry has [limits of its own](#limits-of-the-registry). The first-load times are estimates from debug-build benches; the daemon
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

**0.9.0 only**, fixed in 0.9.1: a `resolve` added to sources already loaded from a
stream or a delta read asks about nothing; two entities of one person stay two without an
`identity` ledger; a single pass exports before its answers; entries are deprovisioned before
the registry has answered; the registry is not asked during a full sync or a reconciliation; a
threshold judges a load's answers a commit at a time; a joined record that brings a live key
with another fingerprint is taken off its entity; a configuration file edited while the engine
was stopped is not recomputed; and a first-load dry run acknowledges what it reads. Each is
described above, with what 0.9.0 does.

From 0.9.1's notes and a binary built from its source:

- **A configuration file** edited in the same restart as an upgrade, on an engine of an HA
  pair, or loaded only by single passes, is not recomputed at the start: run `syncd full-sync`
  (see [Changing the configuration](configuration.md#changing-the-configuration)).
- **The ledger**: an entity held for a key's fingerprint cannot be confirmed under
  `correlation.four_eyes` (the command is refused, and the Correlation page proposes a
  confirmation only on a record that waits): make the values agree.
- **Warnings**: the one about a source that joins on an attribute it has no flow for looks at
  flows only.
- **Removals held back**: the removal waits for as long as the registry gives no answer for
  the record, so a leaver the `filter` takes out keeps the entry meanwhile if one of their
  records waits (changed values not answered yet, a registry that is down). A deleted record
  and an emergency termination are not held. Only the removal waits: a publication whose `dn`
  or attributes read the identifier, or a computed group whose filter does, still sees
  entities without it until the answers are in. The removals held back are in the log, not in
  `syncd status`.
- **Thresholds**: a load whose answers take longer than ten minutes is judged in windows of
  ten minutes; an approval covers the rest of its window, and what arrives after is held
  again.
- **Long operations**: the reconciliation an approval runs, and up to 0.11.0 the export after an
  initial load, give the resolvers no turn; the registry is asked again when they end.
- **The console**: the Resolvers card shows the totals and each resolver, not the lines per
  source, and there is no page for `resolver ask`, `correlation explain` or `dry-run
  existing`. 0.9.1 changes no console page.
- **Dry runs in the console**, from 0.12.0, show `<hidden>` for anchors and DNs that hold a sensitive
  value, and cannot reveal them: run `syncd dry-run` on the engine's host, without `--engine`.
- **The rehearsal** plans the publications once, after the answers, while the engine exports
  as they come: the counts are of the same changes, but which entity of a merged pair stays
  may differ. It compares with what the store says is exported, not with the targets; leaves
  change windows and canaries out; does not count a publication in report mode; counts
  changes that were pending already; and with `--engine` and a candidate file needs the
  `configure` tier.
- **`syncd resolver ask`**: a look or a pass it started does not survive a stop (ask again
  after the start), and a call that fails for an answered record is not made again by the
  command.
- **Records with nothing to ask with** still wait a moment for the engine's own answer, and
  while their source's resolver has no room or backs off; one that another `resolve` of its
  object got an answer of none for counts as unknown.
- **Performance**: the release-build figures are from the bench, whose registry is a sleep;
  the rehearsal has not been measured on a large store.

From 0.9.3's notes and the runbook at its tag:

- **A rebuild** cannot be undone (take a backup first); forgets the joins and unjoins made by
  hand, the identity ledger and the registry's answers along with the old rules' work; is
  refused for a view whose source with `resolve` another view reads too; stops the sources
  until its full sync is done; holds every delete of the view's publications until approved;
  and keeps single passes (`syncd run --once`) from running until it ends.

**0.9.3 only**, fixed in 0.9.4: a source that finished its own full read during one of a full
sync's pages replaced the queue the full sync was still working through, so records it had
not correlated yet, and those it was to read again, were left until the next full sync or
restart, which picks them up. 0.9.4 merges the two queues.
