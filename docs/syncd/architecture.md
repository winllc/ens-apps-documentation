# Architecture

syncd has two programs. They are installed together on one Linux host as systemd services,
or run on Kubernetes from their container images with the Helm chart (see
[Running on Kubernetes](#running-on-kubernetes)):

- **`syncd`**, the engine: it reads sources (from 0.9.0, asking a registry's SQL
  Server stored procedures for each record's identifier on worker tasks beside its run loop),
  merges their records into views, and writes
  the results to LDAP directories, SCIM 2.0 applications and Entra ID, from 0.6.0 to DSML
  files that another engine reads across an air gap, and from 0.7.0 to SQL tables, REST services
  and connectors written with the SDK. It keeps its state in
  an embedded RocksDB store. It also delivers password changes, enforces the access the console's
  governance layer grants (from 0.7.0), backs itself up, and can run
  as one of an [active/passive pair](#high-availability).
- **`syncd-console`**, the web console: accounts and their scoped roles, sign-in (local,
  OpenID Connect, and from 0.5.0 SAML 2.0 and client certificates), the audit trail,
  configuration versions, API tokens, webhooks, reports, Git sync, the license, from 0.7.0 the
  [governance layer](#governance-and-grants), from 0.12.0 the optional
  [assistant](#the-assistant), and the REST API
  and UI. It keeps its own data in PostgreSQL and drives the engine through the engine's gRPC
  control API.

The engine runs without the console. The `syncd` command line talks to the same control API.
From 0.5.0 a third program, **`syncd-capture`**, runs on the directory servers' hosts: the
password capture agent, packaged on its own (see [Password synchronisation](#password-synchronisation)).

## Components

```mermaid
flowchart LR
    subgraph Sources
        DB[("PostgreSQL · MySQL / MariaDB<br/>SQL Server · MongoDB")]
        DIR[("LDAP directories<br/>Active Directory")]
        CSV[("CSV / flat files<br/>(an inbox)")]
        DIN[("DSML files<br/>(an inbox, or SFTP)")]
        ENS[("Entra ID<br/>(delta queries)")]
        HR[("HR and REST services<br/>Workday · SuccessFactors · UKG Pro")]
        DBZ["Debezium Server sidecar<br/>(HTTP sink)"]
        JDBC["JDBC bridge<br/>(Java, gRPC)"]
    end
    subgraph Engine["syncd (engine host)"]
        ING["Source tasks<br/>scrape · stream · delta"]
        LOOP["Run loop<br/>batches, commits, timers,<br/>long operations"]
        PIPE["Pipeline<br/>staging → correlation → merge →<br/>computed attributes → quality →<br/>export planning → change safety"]
        WR["Target writers<br/>LDAP · SCIM · Entra (Graph) · DSML<br/>SQL · REST · external"]
        PW["Password delivery<br/>(HPKE envelopes)"]
        STORE[("RocksDB store<br/>data_dir")]
        API["Control API<br/>gRPC, mTLS or loopback,<br/>access tiers"]
        PIN["Password ingest<br/>gRPC, agent mTLS"]
        MET["/metrics<br/>Prometheus, plain HTTP"]
    end
    subgraph Console["syncd-console"]
        SRV["Axum server<br/>REST /api/v1 · SSE · OpenAPI"]
        BG["Background tasks<br/>status watcher · webhooks ·<br/>audit outputs · Git sync · reports ·<br/>governance (projection, delivery,<br/>inventory, clock)"]
        UI["React UI<br/>(static files)"]
        PG[("PostgreSQL<br/>accounts, versions, audit trail,<br/>tokens, webhooks, HA lease,<br/>governance records")]
    end
    TGT[("Targets<br/>AD · OpenLDAP · 389 DS · Ping/UnboundID<br/>SCIM 2.0 apps · Entra ID<br/>SQL tables · REST services")]
    EXT["SDK connectors<br/>(gRPC, from 0.7.0)"]
    DOUT[("DSML files<br/>(an outbox, or SFTP)")]
    GAP["Across the air gap<br/>(diode, appliance, media)<br/>to another engine's inbox"]
    AG["syncd-capture agents<br/>(OpenLDAP, 389 DS hooks)"]
    VLT[("Secret stores<br/>Vault · AWS · Azure")]
    NGX["nginx or an ingress (TLS)"]
    BR["Browser"]
    CLI["syncd CLI"]
    OIDC["Identity provider<br/>OpenID Connect · SAML 2.0"]
    OUT["Webhook receivers ·<br/>Splunk HEC · syslog · SMTP"]
    GIT[("Git repository")]
    BK[("Backups<br/>directory or S3")]

    DB --> ING
    DIR --> ING
    CSV --> ING
    DIN --> ING
    ENS --> ING
    HR -->|HTTPS| ING
    DBZ -->|"HTTP POST"| ING
    JDBC -->|gRPC| ING
    ING --> LOOP --> PIPE --> WR -->|"LDAPS / StartTLS · HTTPS"| TGT
    WR -->|"a file per interval"| DOUT -.-> GAP
    WR -->|gRPC| EXT
    WR -.->|"table writes (Oracle, Db2), from 0.7.0"| JDBC
    PW -->|"password writes"| TGT
    LOOP <--> STORE
    PIPE <--> STORE
    PW <--> STORE
    API --> LOOP
    API -.read-only lookups.-> STORE
    AG -->|"sealed changes"| PIN --> STORE
    STORE -.->|"syncd backup"| BK
    ING -.->|"secret references"| VLT
    BR -->|HTTPS| NGX -->|"HTTP"| SRV
    BR -.->|"HTTPS, the console's own certificate"| SRV
    SRV --> UI
    SRV --> PG
    BG --> PG
    SRV -->|"gRPC, mTLS, signed configurations"| API
    BG -->|"status, every 10 s"| API
    BG -->|"grants, inventory"| API
    BG --> OUT
    BG <--> GIT
    SRV -.->|"HTTPS, only when configured, from 0.12.0"| AI["The assistant's model endpoint"]
    CLI -->|"gRPC, mTLS or control socket"| API
    SRV -->|"OIDC code + PKCE, SAML"| OIDC
```

| Component | Responsibility | Source |
|---|---|---|
| Source connectors | Read objects from a source in full (`scrape`), as a stream of changes (`stream`: PostgreSQL logical replication, MySQL binlog, SQL Server change data capture, MongoDB change streams, LDAP syncrepl, AD DirSync, LDAP changelogs), or by a watermark (`delta`). Full reads run on an interval or a cron `schedule`. A CSV file is read in full, on a schedule or when it changes; Entra ID users and groups are read through Graph delta queries. From 0.5.0 a `rest` source reads a JSON or OData API page by page, with presets for Workday, SAP SuccessFactors and UKG Pro (tested against fakes of those services only). From 0.6.0 a `dsml` source reads DSML v2 files from a directory or an SFTP server, in the order they were written, each file one transaction checkpointed at its name; a file of changes is applied to the entries the source holds, and a snapshot is a full read. Streaming sources send a checkpoint at each transaction boundary. A database connect (TCP, TLS and login) fails after 10 seconds without an answer, so a hung server restarts the source rather than stalling it | `engine/crates/connectors` |
| Wire decoders | Decoders of what sources send (`pgoutput`, DirSync, syncrepl), fuzzed in CI | `engine/crates/wire` |
| Run loop | One loop owns the engine. It batches changes from every source, plans and applies exports, fires the persisted timers, and commits each batch with its source checkpoints. It also runs the long operations and the commands that come from the control API | `engine/bin/syncd/src/run.rs` |
| Pipeline | Staging, correlation, precedence merge, computed attributes and rule packages, data-quality checks, groups and their lifecycle, export planning, change safety (windows, thresholds, canaries, report mode), leaver stages, drift decisions | `engine/crates/engine` |
| Rules | The CEL rule compiler, function library, rule packages and computed-attribute transforms. From 0.5.0, custom functions in WebAssembly carried in rule packages, run by the wasmi interpreter with fuel and memory limits and no host functions. The console's previews link the same crate | `engine/crates/rules` (`wasm.rs`); the value encoding in `engine/crates/wasm-abi` |
| Store | RocksDB column families for staging, entities, links, exported state, checkpoints, the dead-letter queue, history, held changes, timers, the password queue and the rest (see [The store](#the-store)) | `engine/crates/store` |
| Target writers | Apply planned operations to a target: LDAP (parent entries first, a bounded number of entities in flight per connection), SCIM 2.0 (`POST`, `PATCH` or `PUT` with ETags, paced and waiting out `429`) and Entra ID (Microsoft Graph, members in `$batch`, licences, app roles); from 0.6.0 DSML files (the operations kept in the store, then written as one DSML v2 `batchRequest` per interval, with a `.sha256`, for another engine across an air gap). Every batch checks the HA lease first. From 0.7.0: SQL tables (`postgres`, `mysql`, `sql_server` with their own drivers, and `jdbc` through the bridge's transactions; one row per entity found by its key column, membership rows, an enabled column; PostgreSQL and MySQL write up to 50 entities per transaction, each behind a savepoint, SQL Server and the bridge commit per entity), REST services (`rest`, request templates per call, entities written side by side up to the connection's `max_concurrency`, in order per entity), and `external` connectors written with the SDK (`Apply` per batch over gRPC). Each also writes membership grants and lists its accounts and groups for the inventory | `engine/crates/connectors` (`ldap.rs`, `scim.rs`, `entra.rs`, `target.rs`, `dsml/`, `sql_target.rs`, `rest_target.rs`, `external.rs`) |
| Password synchronisation | The engine's password keys (from 0.5.0 a ring, rotated with an overlap), HPKE envelopes, the agent CA, enrollment and agents' bindings to sources, the self-service policy, and delivery of captured changes and initial passwords to targets; from 0.7.0 resetting a password without the current one and unlocking an account, for the console | `engine/crates/password`, `engine/bin/syncd` |
| Grants | From 0.7.0: the grants the console's governance layer sends (a group membership, a value of an attribute, a scope a publication's filter tests, or a revoke), each with a start and an end, kept in the store and planned with the entity's export; their states read back by the console. See [Governance and grants](#governance-and-grants) | `engine/crates/engine/src/grants.rs`, `engine/crates/store` |
| Replay | From 0.11.0: the journal of what each source sent and what the registry answered, the base copies, and the replay of an interval in scratch storage. Off until `engine.replay` is configured. See [Replay](replay.md) | `engine/crates/store/src/journal.rs`, `engine/bin/syncd` |
| Assessment | From 0.11.0: detectors over the merged people and their accounts, run by hand (`syncd assess`) or on the running engine, on a copy of the store. Writes to no target. See [Assessment](assessment.md) | `engine/bin/syncd` |
| Migration | From 0.11.0: `syncd migrate`, which reads another system's export, drafts a configuration and compares what the two would write. See [Migrating from MIM](migrating-from-mim.md) | `engine/crates/migrate` |
| Capture agent | From 0.5.0, `syncd-capture`: takes changes from a directory server's hook, seals each at once, spools it, and submits it over mutual TLS; the OpenLDAP overlay, the 389 Directory Server plugin and the Windows password filter as source | `engine/bin/syncd-capture`, `capture/` |
| Control API | gRPC service `syncd.v1.EngineControl`: status, the status stream, runs, approvals, held changes, dead letters, quarantine, data quality, configuration, previews, the object explorer, lineage, reports, correlation, passwords, unmanaged entries, the license, backups and HA snapshots; from 0.7.0 grants (`ApplyGrants`, `ListGrantStates`), inventories (`ListInventory`), and password reset and unlock (`ResetPassword`, `UnlockAccount`, `GetPasswordPolicy`). From 0.5.0 every call has an access tier, checked in one place before its handler, and a configuration can be required to carry the console's signature | `engine/crates/api` (`access.rs`, `signing.rs`), `proto/syncd/v1/engine.proto` |
| Password ingest | gRPC service `syncd.v1.PasswordIngest` on a listener of its own, for capture agents; on the passive engine of a pair (from 0.5.0), forwarded to the active one | `engine/crates/api/src/ingest.rs`, `replication.rs` |
| High availability | The lease (PostgreSQL, a file, or from 0.5.0 a Kubernetes Lease), the fence, the lease controller, incremental store snapshots and the swap; the password queue's replication | `engine/crates/ha`, `engine/crates/api/src/replication.rs` |
| Secrets | From 0.5.0, secret references to HashiCorp Vault, AWS Secrets Manager and Azure Key Vault, read with a cache and read again after a failed connection; keys wrapped by a KMS (AWS KMS, Azure Key Vault keys, Vault transit). Small HTTPS clients of syncd's own, no vendor SDK; tested against doubles only | `engine/crates/secrets` |
| Licensing | From 0.5.0, the signed license file (ECDSA P-256, verified offline with keys compiled in), packs, the managed-identity count and the license states. Consulted only by what publishes a configuration, never by sources or exports. See [syncd licensing](licensing.md) | `engine/crates/licensing`, `engine/crates/api/src/license.rs` |
| Backups | Backup archives with a manifest, to a directory or S3 (SigV4), restore, and the support bundle | `engine/crates/backup` |
| Metrics | Prometheus text format at `GET /metrics` on `api.metrics_listen`, off unless set | `engine/crates/api/src/metrics.rs` |
| Process statistics | The engine's own CPU time, the CPUs it may use, resident and peak memory, its cgroup's memory limit, threads and open files, read from `/proc` and the cgroup with each status (Linux only). The console's dashboard and metrics page chart them live | `engine/crates/api/src/process.rs` |
| Crypto | Installs the process-wide TLS crypto provider: aws-lc-rs, or its FIPS module | `engine/crates/crypto` |
| Console server | Accounts, sessions, scoped role assignments, single sign-on (OpenID Connect, and from 0.5.0 SAML 2.0 with the console's own XML reader, and X.509 client certificates with OCSP and CRL checks), the sign-in policy and consent banner, API tokens, the audit trail and its outputs, configuration versions and their signing, environments, promotion, the pre-publish hook, the license, the WebAssembly module store, the proxy to each engine's control API, the REST API and its OpenAPI document; from 0.7.0 the governance layer (below) and a read-only SCIM interface | `console/server` (`saml`, `x509`, `rbac.rs`, `signing.rs`, `license.rs`, `governance/`) |
| Console background tasks | The status watcher and webhook sender, the audit outputs and retention, Git sync, scheduled reports and the mail outbox, the data-quality daily rollup; from 0.7.0 governance's projection, delivery, inventory, lifecycle, clock, connected products and risk tasks | `console/server/src/webhooks`, `audit`, `gitsync.rs`, `reports`, `mail.rs`, `governance/` |
| Console UI | The single-page application, served by the console server from `CONSOLE_UI_DIR` | `console/web` |
| Assistant | From 0.12.0, off by default: part of the console server, which sends a request to one HTTPS endpoint the administrator names. The engine has no part in it and makes no such call | `console/server/src/assistant`, `engine/crates/agent` (linked by the console only) |
| `syncdctl` | Install, upgrade with rollback, backup (local or off-host), restore, the support bundle, status, renewing the control API certificates, uninstall; from 0.5.0 setting up an HA pair (`ha`), opting in to strict control API access and signed configurations (`api-access`), and installing a license (`license`) | `deploy/packaging/syncdctl` |
| Container images and Helm chart | The engine and console images (multi-arch, and a FIPS variant), and the chart that runs them on Kubernetes | `deploy/container`, `deploy/helm/syncd` |

## The pipeline

```mermaid
flowchart LR
    E["Source event<br/>(record or delete)"] --> S["Staging<br/>staging/&lt;source&gt;"]
    S --> C{"Correlation"}
    C -->|"linked already"| M
    C -->|"join rule matches one entity"| M
    C -->|"projects"| N["New entity"] --> M
    C -->|"no match, or several"| O["Unjoined<br/>(correlation review,<br/>suggestions)"]
    M["Merge<br/>inbound flows, precedence"] --> CA["Computed attributes<br/>dependency order"]
    CA --> Q["Data-quality checks<br/>quality/&lt;view&gt;"]
    Q --> P["Export planning<br/>diff against exported/&lt;publication&gt;"]
    P --> G{"Change safety"}
    G -->|"now"| W["Target writer"]
    G -->|"window, threshold,<br/>canary, report mode"| H["Held<br/>held/&lt;publication&gt;"]
    H -.->|"timer or approval:<br/>planned again"| P
    W -->|success| X["Record exported state"]
    W -->|failure| D["Dead-letter queue<br/>dlq/&lt;publication&gt;"]
```

1. **Ingest.** Each source object runs in its own task and sends events to the run loop
   over a bounded channel (up to 10 000 changes). When the loop is busy, the channel fills
   and streaming sources stop reading rather than buffering without limit.
2. **Staging.** A record is stored by its anchor (the immutable key the object names) in
   the source's staging space. A full read is diffed against what is staged, so records
   that are gone become deletes.
3. **Correlation.** A staged record that already has a link in the view keeps its entity there.
   Otherwise the view's join rules are tried in order. A record that matches one entity joins it; a source
   that projects creates a new entity; a record that matches none (or several) waits
   unjoined, and when it became unjoined is kept (`unjoined/<view>`) so the queue's age can be
   reported. Operators can join or unjoin records by hand, or accept scored suggestions, and
   those decisions are kept in the store (`pinned_joins/<view>`, `exclusions`). From 0.5.0 each
   view keeps its own links and joins made by hand, so one connector object can feed several
   views. From 0.5.2:
    - a join rule's candidates come from the join index by its rarest condition, the others
      checked for those candidates only, and the index keeps short keys (up to 24 bytes) and
      single entities inline;
    - a record waiting unjoined is tried again at a full read only once the entities its keys
      find, or its source's joins, changed since it was last evaluated;
    - a joined record is checked against its entity again only when its join rules read an
      attribute that changed;
    - records woken for one entity are correlated in order of source and record, so of two that
      wait for the same entity the first joins it, the same way every time.
4. **Merge.** Any change recomputes the entity from all its contributors: inbound attribute
   flows, then per-attribute precedence between sources.
5. **Computed attributes.** Rules compiled from CEL run in dependency order. Calls to rule
   package functions are expanded by the compiler. Rules that read other entities
   (references, `referrers()`, groups) are re-evaluated across entities, up to 16 rounds per
   change. From 0.12.0 a change that goes from entity to entity (down a tree of managers or
   departments) takes no round and reaches every level, where it stopped after about 15 before;
   a chain of more than about 130 levels loaded at one go can still stop early (a calculated
   figure). The rounds are left for rules that feed each other in a circle. From 0.5.4, when only the key such a rule found another entity by changes (a group's
   `member`, a manager's employee id), only the entities of the values gained or lost are
   evaluated again, and the other entity is read without that key (a group without its member
   list); several related entities come in the order of their ids. When a rule with `on_error: quarantine` fails, the entity's exports are held back.
   The hold is recorded in the store (`quarantine/<view>`), so it lasts across restarts, and
   ends once the rule evaluates again for the entity. All rules of one pass share one `now()`.
6. **Data-quality checks.** A view's `quality` checks run as the entity is computed, so they
   run again exactly when its inputs change. Failures are kept per entity
   (`quality/<view>`). A check can only record the failure, hold the entity's exports back, or
   keep it out of some publications. See
   [Reports, lineage and data quality](reports-and-data-quality.md).
7. **Export planning.** For each publication, the entity is projected into a target entry
   (DN template, object classes, attribute mapping; for SCIM and Entra ID, a resource name)
   and diffed against the last exported entry. The result is the smallest set of operations:
   add, modify, rename or delete, and the leaver stages that are due.
8. **Change safety.** Report mode, the modification, add and deletion thresholds, a canary
   and the change window decide whether each plan is written now or **held**. See
   [Timers and held changes](#timers-and-held-changes).
9. **Target writer.** Each entity's operations are applied in order. An LDAP target takes
   parent entries first, and up to `max_inflight` entities (32 by default) at once over one
   multiplexed connection. A successful export updates the exported state; a failed one goes
   to the dead-letter queue. A `dsml` target (from 0.6.0) writes no entry: each export is kept
   in the store, in order, and counts as exported once it is there; at the end of the interval
   (`batch_secs`, 15 minutes by default) the waiting exports are written as one file, and taken
   out of the store in the commit that records the file's sequence number. On the far side of
   the air gap, another engine's `dsml` source reads the files and that engine publishes what
   they carry. From 0.11.0 the two sides can sign and verify each file
   ([signed packages](air-gap.md#signed-packages)): the writer reserves each package in its store
   before it writes the file, and after a stop finishes it with the same bytes; the reader keeps in
   its store the generation and number it last applied, and applies packages in that order whatever
   order they arrive in. After a restore or a takeover the writer holds its packages until `syncd
   transfer new-generation`. See [Air-gapped synchronisation](air-gap.md) and
   [Connectors](connectors.md#dsml-files-air-gap).

The CPU-bound, read-only stages (recomputing entities, planning exports) run on
`engine.shards` worker threads (one per CPU by default). The run loop's own thread applies
their results, so writes to the store stay single-threaded and ordered. The run loop applies the
changes it has received in batches, and an entity a batch changes several times is recomputed once.
From 0.5.2 this includes a source's first read: each record no entity has yet is correlated at once, on the
run loop's thread, and the entity it joins or projects waits for the batch's recompute on the
workers. A record waits for that recompute, and is correlated alone, when it could change what the
record finds (a key the record joins by, a join on a computed attribute, a candidate among the
waiting entities); a join that wakes unjoined records, may move joined ones or hands on a
permanent key has the batch recomputed before the next record. The result is the same as one
record at a time, which a property test checks. A transaction writes each entity to the store
once, at its commit. The figures are in
[Joins and first reads](availability-and-sizing.md#joins-and-first-reads).

**Where identifiers come from.** From 0.9.0 a registry's stored procedures answer who a record is.
From 0.11.0 the registry can be [syncd's own](master-user-record.md#own-registry): tables in a
PostgreSQL database, which several engines may share, reached by the same resolvers on worker tasks
beside the run loop. A decision about its people is taken by two stewards in the console, signed by
the console and carried out by an engine; the console keeps the proposals, not the people.

## Timers and held changes

Since 0.4.0 the engine can act at a set time, not only when something changes.

- **Persisted timers.** Due times are kept in the store (`timers`, ordered by due time, and
  `timer_keys`, so arming the same entity again replaces its timer). The run loop looks every
  second for timers that are due and acts on them, whether the engine ran throughout or was
  restarted in between: a timer fires at its due time, not after an uptime. Each fires once,
  removed in the same commit as what it did. Timers are not fired before the initial export.
- **What arms them.** A rule's effective date (`effective()`, `effective_until()`), the next
  stage of a leaver (`deprovision: { disable_after, strip_groups_after, move_to,
  delete_after }`), a change window's next opening or a held change's `max_delay`, a canary's
  soak, a group's expiry and, from 0.5.0, a group's review falling due. A recompute timer
  recomputes the entity with the rules' `now()` at the firing time and plans it again for every
  publication of its view; a window or canary timer releases held changes; an expiry timer acts on
  the group; a review timer marks the group due, which the console reports to its `reviewers`
  by mail and as the `group.review-due` webhook event (and `SyncdGroupReviewsDue` after a day).
- **Leaver clocks** live with the exported entry in the store (`syncd-left-at`,
  `syncd-stripped`, beside `syncd-disabled`) and are never written to the target. A stage falls
  due at the time it left plus the stage's delay, by the engine's clock, so a timer and a full
  recompute at the same instant agree.
- **Held changes.** A planned export that is not applied now is written to `held/<publication>`:
  one entry per entity, keyed by entity id and replaced as the plan changes, with the reason
  (`window`, `overdue`, `modifications`, `additions`, `deletions`, `canary`, `canary_failed`,
  `report` or, from 0.11.0, `unusual`), the kinds of change, the DN, a summary of the operations without values, and when
  it was first held. The engine also counts them in memory per publication; from 0.5.0 it keeps no
  other copy in memory.
- **A held change is never replayed.** When its hold ends (the window opens, the canary has
  soaked, an operator approves) the entity is planned again from its current state, and what
  that plan says is applied. An entity that no longer needs a change loses its hold.
- `overdue`, the thresholds and `canary_failed` need an approval (`syncd approve`, or the
  console's **Approve and apply**), and `unusual` one that names its decision, on the command line
  (see [Holding unusual changes](change-safety.md#holding-unusual-changes)); the others clear by
  themselves. Report mode records every
  plan as a would-do and writes nothing.

`syncd status`, `syncd held`, the console's Held changes card, `ListHeld` and the
`syncd_held_changes`, `syncd_timers_*` and `syncd_deprovision_pending` metrics show them. See
[Change safety and lifecycle](change-safety.md) for the settings.

## Password synchronisation

From 0.4.0 the engine delivers password changes to the accounts it manages. A password is
never in the clear outside memory: it is sealed where it is captured and opened only by the
engine, just before it is written to a target.

```mermaid
sequenceDiagram
    participant A as syncd-capture agent<br/>(or the console's self-service page)
    participant I as Ingest listener<br/>(or control API)
    participant Q as Store<br/>password_queue
    participant D as Delivery
    participant T as Targets

    A->>I: GetPublicKey (agent certificate)
    I-->>A: P-256 public key and its id
    A->>A: seal with HPKE: source, object, anchor,<br/>sequence, capture time, password
    A->>I: Submit(sealed changes)
    I->>Q: queue as received, still sealed
    I-->>A: queued
    D->>Q: due changes (at once, then every 30 s)
    D->>D: open in memory, route: anchor → entity →<br/>publications taking that source → DN
    D->>T: Password Modify, userPassword or unicodePwd
    D->>Q: record where it went, or drop it
```

- **The engine's password key** is a P-256 key pair, created on first start in the data
  directory (`password.key`, `passwords.key_file`), mode 0600. From 0.4.1, with
  `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE`, it and the agent CA's key are sealed at rest
  (PBKDF2-HMAC-SHA256, 600,000 iterations, AES-256-GCM, on aws-lc-rs); without it they are in the
  clear, protected by the file mode only, and the engine warns at start. From 0.5.0 the passphrase
  file can hold the passphrase wrapped by a KMS key (`SYNCD_PASSWORD_KEY_PASSPHRASE_KMS`). Capture
  points fetch the public half (`GetPasswordKey`); they can seal, never open. See
  [Security](security.md#cryptography).
- **Key lifecycle** (from 0.5.0). `syncd password rekey` changes the passphrase (the previous one
  still opens files until they are sealed again). `syncd password rotate-key` makes a new key and
  keeps the old ones as `password.key.<id>` beside it until they are retired after
  `passwords.rotation_overlap_days` (7). `syncd password rotate-agent-ca` makes a new agent CA with
  the same overlap (`password-agent-ca.previous.*` meanwhile), and agents renew their certificates
  by themselves. Nothing rotates on a schedule; `SyncdPasswordKeyOld` and
  `SyncdPasswordAgentCertExpiring` say when to.
- **The envelope** is HPKE (RFC 9180, base mode): DHKEM(P-256, HKDF-SHA256), HKDF-SHA256,
  AES-256-GCM, on aws-lc-rs, with the key's id as additional data. A self-service request is
  sealed with a different HPKE `info`, so it can never be taken for a captured change.
- **Capture points:**
    - **Agents** enroll on the ingest listener (`passwords.ingest.listen`) with a one-time token
      and get a client certificate from the engine's **agent CA** (`password-agent-ca.key` and
      `.crt` beside the password key, created on first start, ten years). They submit with
      `Submit`. See [API reference](api-reference.md#password-ingest-api-grpc). From 0.5.0 the
      agent is `syncd-capture`, fed by a hook in the directory server: the OpenLDAP overlay
      `syncd_capture` and the 389 Directory Server plugin (both tested end to end, on Ubuntu 24.04
      only), and a Windows password filter that is **compile-checked only** (never loaded by LSASS
      or run on a domain controller). The agent seals each change at once and spools it until the
      engine has it. An agent is bound to the sources it speaks for (`--source`), and the engine
      refuses a change for any other; an agent enrolled before 0.5.0 is bound to none and still
      accepted, with a warning.
    - **The console's self-service page** seals the person's request to the password key and
      sends it with `ChangeOwnPassword` (from 0.4.1, to the member of an HA pair that holds the
      lease). The engine checks its policy, binds as the person to
      prove the current password, changes it in the source directory as the person, then queues
      it for the other targets.
    - **`syncd password set`** stands in for a capture point in scripts and tests.
    - **Initial passwords** (`passwords.initial`) are generated or read from the entity and set
      as an entry is created.
- **The queue** (`password_queue`) keeps changes sealed, as they came, until they are delivered
  or reach `passwords.ttl_secs` (a day by default): a change for an account not provisioned yet,
  or a target that is down, waits. From 0.5.0 each queued change records who submitted it (the
  agent, the person and caller of a self-service change, or the control API's caller), shown by
  `syncd password queue` and the lineage, and on an HA pair the passive engine follows the queue
  (see [High availability](#high-availability)). Per account only the newest change is delivered; one no newer
  than the last delivered (`password_sequences`) is dropped. syncd's own write coming back from
  a directory is recognised for 10 minutes by a keyed hash and dropped.
- **A refusal** by a target (its password policy, access rights) is reported and not retried.
  `syncd status` and the status API count deliveries, failures, dropped (report mode) and
  waiting changes, never with password material; from 0.4.1 also per publication, and as the
  metrics `syncd_password_deliveries_total` and `syncd_password_waiting`.
- **Agents** are kept in `password_agents`: the token's SHA-256, the certificate's fingerprint,
  revocation, when last seen and how many changes each submitted. Revocation checks the
  fingerprint, not a CRL.

From 0.5.0, a configuration that would send passwords in the clear to an LDAP directory on
another host (`ldap://` without `starttls`) does not validate unless `passwords.allow_cleartext`
says so, and setting passwords through the control API is a permission of its own
(`api.access.passwords`). The threat model of password synchronisation is a draft, not signed
off, and no penetration test has been done. See [Password synchronisation](password-sync.md) and
[Security](security.md#password-synchronisation).

## Renames and moves

Since 0.3.0, the engine follows entries that move, whoever moves them.

- **Target ids.** The writer reads each entry's id in the target after it adds the entry, or
  at its first write if it was exported before ids were kept: `objectGUID` on Active
  Directory, `nsUniqueId` on 389 Directory Server, `entryUUID` elsewhere. The id is kept in
  the exported state (as `syncd-target-id`) and never written to the target. Reading it is
  best effort: a target that does not give it works as before.
- **Entries moved or renamed in the target by someone else.** When an entry is not at the DN
  last written, the writer looks for it by its id. On Active Directory that is a base search
  for `<GUID=…>`; elsewhere a subtree search of the entry's naming context. A modify moves the
  entry back to the DN the publication places it at and changes it there; a rename or delete
  acts where the entry was found. Each is logged as a warning naming both DNs. Only an entry
  found nowhere is added again. Two entries with the same id fail the export (dead letter).
- **Renames into a DN that is taken.** When two entries of one batch swap DNs, or rename in a
  chain, the writer parks a blocked entry under an RDN of its own (its RDN with `~` and the
  entity's number, for example `CN=Jon Smith~1a`). Once the rest of the batch is written, it
  renames the parked entries to their DNs, in rounds. An entry moved aside (`move_to`,
  `disable_and_move_to`) into a container where its RDN is taken gets such an RDN for good,
  and the engine records it there. Any other rename into a taken DN fails, as a real
  conflict.
- **Containers renamed in an LDAP source.** A directory reports only the container, not the
  entries under it. So an LDAP object read with `mode: stream` or `mode: delta` and subtree
  scope has its containers checked every `container_check_secs` (60 by default; 0 turns it
  off). The entries under a container renamed since the last check are read again, as
  updates. The last check's DNs are kept as a checkpoint of their own
  (`<connector>/<object>#containers`), so a rename made while the engine was stopped is found
  at the next start.
- **Case-only renames** (`jdoe` to `JDoe`) are renames, tested on OpenLDAP and 389.
- **Containers left empty.** The writer records each container it creates
  (`containers/<target>` in the store). With a publication's `remove_empty_containers` (off
  by default, needs `create_containers`), a plan that moves or deletes an entry lists the
  containers it leaves, and the writer deletes those that are empty once the batch is
  written, deepest first. A container syncd did not create, or that holds anything, stays. A
  failure to delete one is logged and fails no export.

See [Configuration](configuration.md) for the settings, and
[Troubleshooting](troubleshooting.md) for the log messages.

## The store

The store is a RocksDB database in `engine.data_dir` (`/var/lib/syncd/engine` on a packaged
install), with LZ4 compression and a shared block cache of `engine.cache_mb`. From 0.10.0 the
block cache is RocksDB's hyper clock cache, which a full sync's many threads read without taking a
lock, and the filter and index blocks of the store's files are pinned in it for as long as their
files exist (about 24 MiB per million entities; if they outgrow `cache_mb`, the cache grows past
it by the difference). A transaction resolves its column families once rather than for every
key. From 0.10.0 an entity's history records a multi-valued attribute that keeps more than 16 of
its values (a large group's members) by the values that went and came, listed in the entry's
`partial` list, which 0.9.4 and older cannot read (see
[Store format](install.md#store-format)); every other entry is byte for byte as before.

| Column family | Key | Value |
|---|---|---|
| `meta` | `attr/<id>`, `source/<id>`, settings | Attribute and source registries, the store format, the running configuration version, full-sync progress, when the last scheduled backup succeeded; from 0.5.0 also the installation id and the license ledger, each publication's unmanaged-entries result and adopted entries, the password queue's position (for an HA pair's follower), and the data-quality 24-hour trend; from 0.6.0 each `dsml` target's last file sequence number and the exports waiting for its next file (`setting/dsml/<connector>/sequence` and `.../spool/`); from 0.7.0 the store's **generation** (`generation`, below); from 0.9.2 the whole-entry writes a failed `syncd push` (or drift revert of a missing entry) still owes (`push_owed/<publication>/<entity id>`); from 0.9.3 each publication's thresholds' window as of the last commit that changed it (`threshold_window`, read back at the next start; see [The run loop](#the-run-loop-and-long-operations)) and the state of a view's correlation rebuild (`rebuild_view/<view>`, `rebuilding/<view>`, `rebuild_ids_recorded/<view>`, `rebuild_hold/<publication>`). None of these changes the store's format (2), and an older release ignores them; from 0.11.0 what [holding unusual changes](change-safety.md#holding-unusual-changes) keeps: the publications' baselines, the key of its digests (`anomaly-digest-key`), and per scope the decision that waits and those made (`anomaly-hold/`, `anomaly-decided/`, `anomaly-approved/`) |
| `staging/<source id>` | anchor | Staged record |
| `entities/<view>` | entity id | Merged entity |
| `links/<view>` | source id and anchor | The entity of the view the source record belongs to. From 0.5.0 (format 2), one per view |
| `links` | source id and anchor | The format-1 layout, one link for every view; empty from format 2 on |
| `resolver_answers`, `resolver_waiting` | source id and anchor | From 0.9.0: each record's [registry answers](master-user-record.md#the-registry), by the hash of the arguments they were given for, and the queue of records waiting for one, ordered by when each is due. 0.9.1 adds no column family, only three settings in `meta`: `resolve_spec/<source>` (the `resolve` a source's staged records were last looked through with), `last_full_read_mode/<source>` and `config_computed` (a digest of what the configuration computes, with the syncd version) |
| `unjoined_reasons/<view>` | source id and anchor | From 0.9.0: why each waiting record waits, and since when |
| `identity/<view>`, `identity_feed` | identity key; event number | From 0.9.0: the [identity ledger](master-user-record.md#the-identity-ledger) (per key its state, spans, aliases, fingerprint hash and events) and its event feed. The ledger's descriptor and the hash keys' identifiers are settings in `meta`, and so is `feature/record-stamps`, written with the first staged record that carries the change instants of `most_recent` (a section 0.8.1 cannot read; `syncd store-format --features`) |
| `exported/<publication>` | entity id | Last exported entry, with the entry's target id (`syncd-target-id`) when known, and the leaver clocks (`syncd-left-at`, `syncd-stripped`, `syncd-disabled`); from 0.11.0 a second fingerprint beside the first, which also covers attributes that trade values. The first stays as earlier releases compute it, so they still read the entry |
| `checkpoints` | source name | Opaque source position; for an LDAP object whose containers are checked, also the containers' DNs (`<connector>/<object>#containers`) |
| `unique/<scope>` | claimed value | Entity id |
| `unique_values/<view>` | entity id | The values the entity's computed attributes claimed through `unique()`, where they are not the attributes' own values. New in 0.5.1 |
| `permanent/<view>/<attribute>` | normalized key | The entity that has (or last had) the key of a `permanent` computed attribute, and its values. Kept when the entity is deleted, so an entity that comes back with the key gets them again |
| `quarantine/<view>` | entity id | The rule with `on_error: quarantine` that failed, its error, and since when |
| `quality/<view>` | entity id | The data-quality checks the entity fails, their messages (never a value), and since when |
| `held/<publication>` | entity id | A planned change not applied: held by a window, a threshold or a canary, or what a report-mode publication would do; from 0.11.0 also an unusual change that waits for a decision |
| `timers` | due time, kind and key | Nothing: a persisted timer, in due order |
| `timer_keys` | kind and key | The timer's due time, so arming it again replaces it |
| `group_lifecycle/<publication>` | group id | When the engine created the computed group, last reviewed it, and when it expired |
| `group_manual/<publication>/<group>` | member DN | A member of a computed group kept although its filter does not produce it: when first and last seen |
| `unjoined/<view>` | source id and anchor | When the record became unjoined, for the age of the unmatched queue |
| `containers/<target>` | normalized DN | A container the writer created, for `remove_empty_containers` |
| `dlq/<publication>` | entity id | Last failed export of that entity |
| `pinned_joins/<view>` | source and anchor | The entity of the view an operator joined the record to (from 0.5.0; one `pinned_joins` for all views before) |
| `exclusions` | link key and entity id | A record an operator kept from joining that entity; from 0.5.1 it applies only in the view whose entity it names |
| `history` | entity id, time, sequence | The entity's change history (`engine.history`) |
| `replay_journal` | sequence number | From 0.11.0, with `engine.replay`: what a source sent, an answer of the registry or a configuration applied, and when it took effect. Written in the same atomic write as the change it records; values of sensitive attributes are kept as digests |
| `replay_index` | source, anchor and sequence number; or a kind and sequence number | From 0.11.0: where in the journal the entries about a record are, and the gaps, configurations and erasures |
| `password_queue` | received time and a random suffix | A sealed password change waiting for delivery, the publications it was delivered to, and (from 0.5.0) who submitted it |
| `password_sequences` | source, object type and anchor | The sequence of the last password change delivered for the account |
| `password_agents` | agent name | The agent's enrollment token (its SHA-256), certificate fingerprint, revocation and activity; from 0.5.0 the sources it is bound to, its renewed certificate's fingerprint, and the changes refused for other sources |
| `grants/<publication>` | entity id and grant id | From 0.7.0: a grant from the console (its kind, effect, start and end) and its status (`applied`, `pending`, `failed`, `refused`, `ended`) |
| `granted/<publication>` | entity id and group | From 0.7.0: a membership a grant had the engine write: the grant, the group, the member value, since when |
| `grant_index` | grant id | From 0.7.0: the publication and entity a grant is stored under, so it can be ended by its id alone |
| `grant_changes` | instant and grant id | From 0.7.0: the grants whose state changed at that instant, and the ended ones, so the console reads the changes since an instant without reading every grant |

Every write goes through one batch that commits atomically, together with any attribute
names first seen in it. A crash cannot leave a record that refers to an unknown attribute,
or a checkpoint ahead of the data it covers.

The layout has a version, the **store format**. A newer release that changes it migrates the
store when it first starts, before anything else (each migration is idempotent, so one a crash
interrupts runs again at the next start); an older release refuses a store written by a newer
one. Neither 0.4.0 nor 0.4.1 changes the format (1). 0.4.0 adds the column families above that
0.3.0 did not have, on first start. 0.3.0 opens a store that has them, but ignores what they hold
(timers, held changes, quality results, group lifecycles). **0.5.0 changes the format to 2**: a
link and a pin for each view a source record belongs to (`links/<view>`, `pinned_joins/<view>`),
rebuilt in one pass over every entity from the records each lists (300,000 entities in 1.4 s in
the release notes' measurement). 0.4.1 refuses a format-2 store. 0.5.1 keeps format 2 and adds
`unique_values/<view>`, which 0.5.0 opens and ignores. 0.5.2, 0.5.4 and 0.5.5 keep format 2 and
add nothing. 0.6.0 and 0.6.1 keep format 2 too: a `dsml` target keeps its sequence number and its
waiting exports as settings in `meta`, beside the data, which 0.5.5 ignores (run `syncd reconcile`
before rolling such an engine back, to write out what waits). **0.7.0 keeps format 2** and adds
the four grant column families, created when first written (`grant_changes` is built from the
grants once when a store written before it opens), which 0.6.1 opens and leaves alone: rolled
back with its store, an engine no longer enforces or reports granted access. **0.11.0 and 0.12.0
keep format 2** as well, as every release between did. 0.11.0 adds the two replay column families
and the `unusual` reason: 0.10.2 and earlier do not open a store that holds such a change, so
decide every one before a rollback. See
[Installation](install.md#store-format) for upgrades and rollbacks.

From 0.7.0 the store also has a **generation**: a random value written when the store is
created (or first opened by 0.7.0), and written anew when the engine runs on a store that
replaced its own: one restored from a backup, or the snapshot an HA pair's engine swaps in when
it takes over. `ApplyGrants` and `ListGrantStates` answer it, and the console sends every grant
again to an engine whose generation is not the one it recorded, since such a store may lack
grants the one before had taken.

The store keeps all of its files open, about 16 for each gigabyte. At the limit on open files the
engine stops writing and cannot start again, and in a container that limit is often 1,024. From
0.12.0 the engine logs a warning at its start when the limit is below 8,192, and
`process_max_fds` and the alert `SyncdOpenFilesNearLimit` watch it.

History keeps at most `engine.history.keep_per_entity` entries per entity (100 by default) for
`keep_days` (30 by default). Since 0.4.0 the newest `min_per_entity` entries of each entity (10 by
default) stay past `keep_days`. Every entry of an entity with an open held change or a dead letter
stays until it clears: past `keep_days`, and from 0.4.1 past `keep_per_entity` too (0.4.0 still
cut such an entity's entries to `keep_per_entity`). The prune runs every hour, or at once
with `syncd history prune --now`.

The data directory also holds the password key and the agent CA (`password.key`,
`password-agent-ca.key`, `password-agent-ca.crt`; the keys sealed when a passphrase is set), from
0.5.0 previous password keys (`password.key.<id>`) until they are retired and, during a rotation,
the previous agent CA (`password-agent-ca.previous.key`, `.crt`), and, while they are in use,
`backups/` (a store checkpoint while a backup is taken), `restore/` and `replaced-<time>/` (left
by `syncd restore`), from 0.11.0 with `engine.replay` the base copies in `replay/bases/` (each
shares the store's files at first and keeps the old ones as the engine rewrites its own; see
[Disk use](replay.md#disk-use)), from 0.11.0 `registry/` (the highest identifiers it
was given by syncd's own registry; not in the engine's backup), and `ha/`: the swap's progress; on the active engine of a pair, from 0.5.0,
`ha/snapshots/` (the newest two snapshots, hard links to the store's files; `ha/snapshot.tar.zst`
only while a whole snapshot is pulled); on the passive one, the snapshot it received and, from
0.5.0, `ha/password-queue.replica`.

## Checkpoints and the commit protocol

```mermaid
sequenceDiagram
    participant S as Source
    participant L as Run loop
    participant T as LDAP target
    participant R as RocksDB

    S->>L: changes, then Checkpoint(position)
    L->>L: stage, correlate, merge, compute, plan
    L->>T: apply planned operations
    T-->>L: results
    L->>R: one batch: staged records, entities, exported state,<br/>dead letters, checkpoint
    R-->>L: committed
    L-->>S: acknowledge position
    S->>S: confirm upstream (e.g. PostgreSQL LSN)
```

- A streaming source acknowledges a position upstream only after the batch holding it has
  committed, and a checkpoint is committed only with the changes before it. (0.5.1 fixed a case
  where a stream's checkpoint could be saved and acknowledged before the changes it covered,
  which could lose them.) After a crash the engine resumes from the last committed checkpoint and
  replays what followed. Exports are applied before the commit that records them, so a
  replayed batch exports again rather than losing anything.
- Commits are grouped: a batch is flushed at 5 000 pending writes or 2 000 entity changes,
  and a checkpoint waits at most 50 ms for a group commit while events keep arriving.
- Exports go out only while the engine may write: the engine of an HA pair checks its lease
  before every export batch, and from 0.5.1 again before every 64 exports within it (see
  [High availability](#high-availability)).
- A restart does not re-read the sources. The engine rebuilds its in-memory indexes from the
  store (in parallel) and continues from its checkpoints. From 0.9.4 the hot index is sharded by
  source rather than held under one lock, a commit applies its changes to it before the HA
  follower sees them, and a join index is sized at start from the entities that have its
  attribute. From 0.10.0 the join index's keys are made in place, without an intermediate
  string (a restart at 3 million people took 9.77 to 9.92 s rather than 10.17 to 10.48 s in the
  audit's measurement), and a change moves only the keys that changed.

## The run loop and long operations

The run loop handles source changes, timers and commands one at a time. These are **long
operations** that keep it busy:

| Operation | When |
|---|---|
| Full sync | `syncd full-sync`, the console's run of that kind, and every configuration reload. It recomputes every entity a page at a time (8 192 entities), then reconciles |
| Reconciliation | Every `engine.reconcile_interval_secs` (by default `engine.scrape_interval_secs`, one hour), and on demand. It plans every entity of every publication against what was exported |
| A full read's deletes | When a scrape or delta full read finds records gone, applied a page at a time. From 0.10.0 the read's checkpoint is committed only with the last page: up to 0.9.4 a stop (or an HA lease loss) in the middle left the remaining deletes in memory only while the checkpoint was committed, so a streaming source never read them again and those records stayed until the next full read. From 0.11.0 every source has a guard here: a full read that finds more than half of its records gone holds the deletes until they are approved (see [Every full read has a guard](change-safety.md#every-full-read-has-a-guard)) |
| Configuration reload | `ApplyConfig` (publishing from the console, or `syncd apply-config`) |
| Push (from 0.9.2) | `syncd push`, and **Push** or **Push all** in the console. It reconciles the publication, so the changes it owes go through their usual gates, then writes every entry it exported that is still in scope as its whole entry, and its computed groups in full: what the target lacks is added, what differs is overwritten. A write that fails is marked in the store and written whole again by the next reconciliation, `syncd retry` or a restart |
| Correlation rebuild (from 0.9.3) | `syncd correlation rebuild --view <view>` (`RebuildView`). The engine restarts; before the views load it forgets the view's entities, links, manual joins and unjoins, waiting records, quarantine and quality findings, `unique()` claims and identity ledger, and the registry's answers for its sources; then a full sync with the sources stopped correlates every record again, a page at a time. Each publication of the view holds its deletes until they are approved or a reconciliation finds none |

While one runs, a command waits up to 10 seconds and is then refused as busy, naming what the
engine is doing. From 0.8.1 a full sync or a reconciliation answers some commands between its
pages instead, as it takes the sources' changes: applying a configuration, applying grants and
inventory reads; from 0.9.0 also the correlation listings, the mismatch report and,
outside a full sync's recompute, correlation decisions and identity confirmations and erasures.
From 0.8.1 a configuration that computes nothing differently (comments, the engine's intervals, the `api` or
`passwords` sections, a connector's deletion threshold, source connections, target connections' secrets;
from 0.9.1, also a resolver's tuning)
reloads without a full sync, and a full sync already pending resumes where it was. From 0.9.1 the same comparison is made at a start, for a configuration file edited while the engine
was stopped: a single engine then runs the full sync before it starts its sources (see
[Changing the configuration](configuration.md#changing-the-configuration)); and a full sync, a
reconciliation and a check for unmanaged entries give the registry's resolvers a turn between
their pages, as they give the sources one. From 0.9.2 a long pass (a push, a reconciliation, a
full sync, a drift check) stops at its next page once the engine of an HA pair has lost the lease,
so its sources' turns no longer acknowledge positions the new active engine then misses; and a
full sync asked for by command and cut short is resumed at the next start (one that fails still
reconciles). From 0.9.4 the run loop yields after each page of its long sweeps and prunes, which
could before use up the runtime's cooperative budget and starve it; and a source that finishes its
own full read during one of the sources' turns in a full sync's last, paged phase no longer
replaces the queue the sync is working through (the two are merged; before, records not yet
correlated, and those to be read again, were left until the next full sync or restart). From
0.10.0 a source's turn during a full sync is committed before the next page begins, so two
transactions no longer write the same entities; and the run loop records when it last went round
(at least every second while it waits for work), which the metric
`syncd_loop_last_turn_timestamp_seconds` and the alert `SyncdLoopStalled` watch, with the source
queue's depth beside it (`syncd_source_queue_events`). Status always answers. A stop request is checked between pages, so the engine
stops within a page of work. A full sync that is interrupted records how far it got and resumes
at the next start.

From 0.5.0 the sources take turns with a reconciliation, a full sync's recompute and a reload,
between pages: their changes are applied, committed and acknowledged there, and delivered queued
password changes too. During a reconciliation they are exported at once; while a full sync
recomputes they are committed, and the reconciliation that follows exports them. A pass no longer
drops a hold written for an entity after the pass went by it. Still without turns, so source
changes wait for them (they are not lost): a full read's deletes, the first export after an
initial load, drift checks (from 0.9.2 they give the sources turns between their pages), the release of held changes, `syncd approve`'s reconciliation,
dead-letter retries, write-back, and the end-of-pass pages for thresholds and canaries. See
[Sizing](availability-and-sizing.md#sizing) for the measured lag.

From 0.4.1 the status also counts the runs that end (`runs`: full syncs, reconciliations,
reloads, drift checks, approvals and dead-letter retries), with the last one's activity, start,
end and the source reads that failed meanwhile; the console's `run.*` webhooks come from it.

**Exports wait for a first full read** (from 0.12.0). When a view uses a source that has never been
read in full, the run loop reads and stores what every source sends but writes nothing to any
target until that read has ended, and then reconciles every publication. Terminations, revoked
grants, ended relationships and password changes still go out. After a start, a source that was
read in full before holds the exports 30 minutes at most. Up to 0.11.0 the engine went on without
the source, and could clear or delete what only it gives. See
[Exports wait](change-safety.md#exports-wait).

**After a failed read or write of the store** the engine starts again from the store, from 0.12.0
after a command or a run too, as it did before for streamed changes. Up to 0.11.0 it could go on
with numbers in memory that the store did not hold.

**Thresholds across a restart** (from 0.9.3). A publication's deletion, modification and add
thresholds judge everything that changes between two moments when the sources are quiet as one
change. Each commit that counts into that window stores the counts (`threshold_window`; from
0.9.4 written once per commit, not for every exported change), and the next start carries on with
them if they changed less than an hour before, logging `thresholds: carrying on with the last
run's window`. Not carried on: an older window, one after an HA takeover (the other engine's
counts are dropped), and an approval, so what the same change still brings after a restart is held
again. `syncd run --once` starts its own count. Up to 0.9.2 the window was kept in memory only,
and a mass change streamed across a restart was judged in two parts.

The metrics `syncd_engine_busy` and `syncd_engine_busy_seconds` show a long operation. See
[Operator guide](operator-guide.md) and [Troubleshooting](troubleshooting.md).

### Reloading a configuration

`ApplyConfig` compiles the new YAML, saves it over the configuration file (so the engine needs
write access to it), reloads the engine in-process, and runs a full sync. If the new
configuration does not start, the previous file is put back; from 0.5.1, if the previous one does
not start either, the engine tries it again every 5 seconds, doubling up to a minute, rather than
exit. An LDAP or Active Directory target that does not answer no longer stops a start or a
reload: from 0.5.1 the engine starts with it down and connects later (exports to it wait in the
dead-letter queue), so such a publish no longer rolls back. `engine.data_dir`, `engine.ha`, the
`api` section, from 0.5.0 `engine.require_signed_config`, `engine.config_signing_keys` and
`engine.license_file`, and from 0.5.1 `passwords.key_file` can only be changed on the engine
host; a published configuration that changes them is refused. From 0.9.4 so is one that changes
the keytab the SQL Server connections with `auth: kerberos` sign in with: the engine sets it for
the process when it starts (`KRB5_CLIENT_KTNAME`), so a reload could not use it (`the Kerberos
keytab can only be changed with a restart`). After `ApplyConfig` the log shows `starting sources` before the full
sync's summary.

From 0.5.0:

- **Who may apply.** `ApplyConfig` needs the `configure` tier. In strict mode (new installs) only
  the console's certificate has it; the control socket and the loopback listener stop at
  `operate`. In compatible mode (installs upgraded from 0.4.1 until they opt in), every
  certificate of the client CA may.
- **Signed configurations.** With `engine.require_signed_config`, the engine applies a
  configuration only with the console's ECDSA P-256 signature over its SHA-256, its version label
  and a challenge the engine issues anew at every start and reload, checked against the keys in
  `engine.config_signing_keys` (read at each apply).
- **Who applied it.** The engine records who applied its configuration (the caller, when, the
  text's SHA-256, and whether it was signed), or that it runs the file on its host; the console
  compares that with what it last published.
- **The license.** An engine without a console checks its own license at `ApplyConfig` and
  refuses a changed configuration once publishing is blocked; for an engine a console manages,
  the console checks at validate, save and publish. The configuration an engine starts with is
  never refused.

## The dead-letter queue

- An export that fails is recorded in `dlq/<publication>` with the error, one entry per
  entity (the latest failure), and is not recorded as exported.
- The next change to the entity, or the next reconciliation, exports it again. Operators
  can retry dead letters now, or discard one (a later change or reconciliation still exports
  the entity).
- When a target is unreachable, every export to it fails at once into the queue rather than
  waiting on a dead connection. The engine tries a new connection on a backoff (one second,
  doubling to a minute). `syncd_target_up` and `syncd_publication_dead_letters` show this.
- The writer converges on the common drift cases instead of failing: an entry that already
  exists is updated in place, a delete of a missing entry succeeds, and a value-level modify
  that no longer fits the live entry is retried as a replace. From 0.9.2 a write that meets an
  entry missing from the target (a modify, a rename, an enable or disable) adds it again, as the
  whole entry; a leaver's entry deleted by hand is not added back. A full sync still plans from
  what was exported, not from the target: `syncd push` writes a publication's entries again in
  full (see [The run loop](#the-run-loop-and-long-operations)).
- From 0.9.3 `syncd discard --all` (optionally for one publication, or only the dead letters
  whose error contains a text) removes dead letters in bulk without retrying them. It keeps those
  a failed push still owes in full and those waiting for their initial password, which nothing
  else would write once discarded.
- From 0.10.0 an LDAP write the directory refused as loaded (busy, unavailable, or an
  administrative limit reached) is sent once more after a short pause; only a second refusal is
  a dead letter. The publication's writes in flight at once then follow an **export window**:
  it starts at 8, grows by one after each window's worth of writes the directory took without
  saying it was loaded, while their average time stays within one and a half times the
  directory's usual, is halved when it says it is loaded, and never exceeds `max_inflight`.
- **A large group written in full** (from 0.10.0): a replace of more than 1,000 values (a group's
  members written whole, by a drift revert, `syncd push` or a startup check) is sent as the
  difference from what the entry holds, read from the directory: the adds, then the deletes,
  each in chunks, comparing DNs as DNs. Up to 0.9.4 it was a replace of the first 1,000
  members followed by adds of the rest, so the group held 1,000 members until the last add,
  and kept only those if a later chunk failed. A leaver leaves its groups without the engine
  reading every member of each.
- A `dsml` target (from 0.6.0) that writes a file per interval sends nothing to the queue: a
  file that cannot be written (the directory gone, a full disk, the SFTP server down) leaves its
  exports in the store, is tried again within a minute, and the target shows as down meanwhile.
  No sequence number is used by a failed write. With `batch_secs: 0` (a file per batch), a batch
  that cannot be written fails its exports, as on other targets.

## Reconciliation and drift

- **Reconciliation** compares every entity with its exported state and fixes the target
  where they differ. It works from the store's record of what was exported, not from the
  target. A full reconciliation also writes out what waits for a `dsml` target and, with
  `full_snapshots: true`, a snapshot of everything exported to it, which the far side reads as a
  full read (from 0.6.0). A `dsml` target is never read back: drift checks, unmanaged entries,
  writeback and adoption are refused on its publications.
- **Drift detection** (a publication's `drift` section, every `interval_secs` or with
  `syncd check-drift`) reads each exported entry back from the target and compares the
  attributes the engine manages with what it last wrote. Per attribute, the policy is `flag`
  (report it), `revert` (write the engine's value back) or `accept` (keep the target's value
  until the engine computes a different one). Missing entries are flagged or reverted. An
  entry moved by hand is reported as missing; reverting it moves it back by its target id
  rather than adding a second one.
- **Adoption** (`adopt`) takes over entries the target already has instead of adding
  duplicates. It compares DNs as DNs, not as text.
- **Unmanaged entries** (from 0.5.0). After each scheduled drift check of a publication with
  `drift`, and with `syncd unmanaged`, the engine runs a read-only paged search of the target for
  entries of the kind the publication manages that no publication exported, with their creation
  time, last sign-in and state, and for members of the publication's privileged groups that no
  rule accounts for (nested groups resolved in Active Directory). The result is kept in the store,
  in the status, the report and the metrics. `syncd adopt` (the console's **Adopt**) takes one
  over for an entity. LDAP and Active Directory, SCIM and Entra ID users (no privileged groups
  there); 389 DS and Ping are unit-tested only. It never writes to the target.

## Writeback

A publication's `writeback` covers an outage of an LDAP target. While the engine cannot reach
the target, exports to it are held (they go to the dead-letter queue). When it answers again,
the engine reads the target's change log (OpenLDAP access log, or `cn=changelog`) for exactly
the outage, and writes modifications of the listed attributes back to the LDAP source the
entry came from. An attribute the source also changed meanwhile keeps the source's value and
is reported as a conflict. Then the hold is lifted and the dead letters are retried. The
outage's start is kept in the store, so a restart part way through still writes the changes
back. See [Connectors](connectors.md).

## Simulations and previews

- **Simulate** (`SimulateConfig`) dry-runs a candidate configuration on a hard-linked copy of
  the store, through a reload's own steps, with recorders in place of the targets. It reports
  what each target would receive. One runs at a time. From 0.11.0 it needs the `operate` tier.
- **On the same one slot**: the [first-load dry run](master-user-record.md#the-first-load-dry-run)
  and the rehearsal, and from 0.11.0 the comparison of join rules, the key profile and
  [assessments](assessment.md), each on a copy or a scratch store. A second is refused, not
  queued. They need free disk space: below `SYNCD_DRY_RUN_MIN_FREE_MB` (1,024) one is refused.
- **Replay** (from 0.11.0, `StartReplay`) runs a recorded interval again from a base copy in
  scratch storage, checks the result against what was recorded, and can compare a candidate's
  rules with it. One at a time. See [Replay](replay.md).
- **Preview** (`PreviewConfig`) runs a candidate over a sample of source records in a scratch
  store, and returns the entities it makes and what each publication would write. Two run at a
  time; another waits for its turn.
- **Connector checks** (`TestConnector`, `DiscoverSchema`) connect with one connector of a
  candidate configuration and list what it holds. They write nothing.

None of these writes to a target or to the engine's state. A candidate comes from a designer, who
need not be trusted with the engine's host: from 0.12.0 it can use a secret value of the environment,
or a file of the host, only as the running configuration does already (see
[Security](security.md#what-a-designer-can-reach)).

## High availability

From 0.4.0, two engines with the same configuration can run as an **active/passive pair**
(`engine.ha`, or the `SYNCD_HA_*` variables; from 0.4.1 `SYNCD_HA_MEMBER` and `SYNCD_HA_ADVERTISE`
override `engine.ha.member` and `advertise` when set, where 0.4.0 used the configuration first). Without it, an engine runs on its own as before:
one engine per store.

```mermaid
flowchart LR
    subgraph A["Engine idm1 (active)"]
        A1["Sources and exports"]
        A2[("Store")]
        A3["Snapshot every<br/>snapshot_every_secs"]
    end
    subgraph B["Engine idm2 (passive)"]
        B1["Control API and metrics<br/>no sources, no exports"]
        B2[("Store<br/>(swapped in at takeover)")]
    end
    L[("Lease<br/>syncd_lease row in PostgreSQL,<br/>a file, or a Kubernetes Lease")]
    T[("Sources and targets")]
    A1 <--> T
    A1 -->|"renew every TTL/3"| L
    B1 -.->|"read: who is active?"| L
    B1 -->|"snapshot manifest and new files, mTLS"| A3
    B1 -->|"FollowPasswordQueue"| A1
    A3 --- A2
    B1 --> B2
```

- **The lease.** The engine that holds it is active and runs the sources and exports. In
  PostgreSQL it is one row per pair in `syncd_lease`, taken or renewed by a single statement
  that succeeds only for its holder or over an expired row, with expiry judged by the database's
  clock (the console's database works; its migration creates the table). The `file` backend
  keeps it in a file on a shared file system, under a lock, judged by the hosts' clocks. From
  0.5.0 the `kubernetes` backend keeps it in a `coordination.k8s.io/v1` Lease object, which the
  engine reads and writes itself over HTTPS with its pod's service account token (no Kubernetes
  client library): every write names the `resourceVersion` it read, and an engine takes the lease
  only once the object has stood unchanged for its whole duration on its own clock, as client-go's
  leader election does. The holder renews every third of `ttl_secs` (15 by default) and gives the
  lease up on a clean stop. An engine that starts to a free lease waits a third of the TTL before
  taking it, so that the other engine takes it first after a clean handover. From 0.5.1 an engine
  that finds the lease held under its own name by another process (an engine of the same member
  name, or itself before a crash) waits it out rather than take it.
- **The passive engine** serves its control API and metrics on its own store, runs no source,
  writes nothing, and refuses commands with the active engine's name. It keeps a warm copy: it
  pulls the active engine's newest **snapshot** every half interval (`snapshot_every_secs`, 60 by
  default from 0.5.0, 300 before). A snapshot is a checkpoint of the store with the key material
  and the configuration file. From 0.5.0 it has a manifest of every file's size and SHA-256
  (`SnapshotManifest`); since the store's table files never change once written, the passive
  engine asks only for the files it lacks (`PullSnapshotFiles`), checks each against the manifest,
  and switches to the new snapshot only once all of it is there. Up to 0.11.0 the first snapshot,
  one the incremental way fails for, and any from or to an engine before 0.5.0 came whole as one
  archive (`PullSnapshot`), and with a large store the first could fail each time, so that the
  passive engine had nothing to take over with. From 0.12.0 the first comes file by file too, once
  both engines run 0.12.0. Sealed password keys travel sealed, so both engines need the same passphrase.
  From 0.9.4 the passive engine loads the CA and the secrets again only when a new snapshot
  arrives; before, it did every five seconds, two key derivations of 600,000 iterations each, and
  a KMS call when the passphrase is wrapped by one, each time.
- **Password changes between snapshots** (from 0.5.0). The passive engine follows the active
  one's password queue write by write (`FollowPasswordQueue`: a change queued, delivered,
  dropped, and the last sequence delivered per account) into `ha/password-queue.replica` (from
  0.9.4 its position moves only once a write is synced: before, an I/O error such as a full disk
  skipped changes for good). A
  submission is answered once the passive engine has it, or after
  `engine.ha.password_replication_wait_ms` (2000) without it. The passive engine also listens on
  the password ingest port, once it has its first snapshot (which carries the agent CA), and hands
  each call to the active engine (`ForwardPasswordIngest`), which checks the agent as its own
  listener would. From 0.12.0 these calls no longer wait for each other, and one without an answer
  ends after 25 seconds.
- **Fencing.** Every export batch of every target kind (from 0.5.1, every 64 exports of it) and
  every password delivery asks first whether this engine holds the lease with more than a second
  to go. The lease's time is counted from when the renewal was sent, so a slow answer cannot
  stretch it, and from 0.5.1 on a clock NTP cannot step (`CLOCK_BOOTTIME` on Linux), as is the
  Kubernetes lease's. An engine that cannot renew
  stops writing before the other may take over, and steps down to passive when it finds the
  lease gone. A refused batch is neither written nor recorded, so the engine that takes over
  plans it again. From 0.9.2 a long pass stops at its next page once the lease is lost. From
  0.9.4 the `file` lease's lock and `fsync` run on the blocking pool, so the lease's timeout
  fires on a file system that hangs.
- **Takeover.** When the lease expires, the passive engine takes it, swaps the newest snapshot
  in for its store (in recorded steps under `ha/`, so a crash part way is rolled back or
  finished at the next start), applies the password queue it followed since that snapshot,
  reconciles every publication, and starts the sources from the snapshot's checkpoints. From
  0.5.1 this happens after a promotion or a restart only, not again at a reload. To swap the
  snapshot in, the engine waits up to 30 seconds for calls it was answering as the passive engine
  to let go of its store; if they do not, it exits, and its restart swaps the snapshot in before
  anything opens the store (with no snapshot received, it takes over with its own store). From
  0.9.4 a takeover no longer waits for a snapshot pull in flight to finish. The sources re-read
  what the old engine read after the snapshot; a
  PostgreSQL logical replication stream, which cannot go back past what its slot confirmed,
  reads its tables in full first. The reconciliation finds what the old engine already exported
  (an LDAP entry already there is updated in place, a SCIM or Entra ID resource adopted).
- **Configuration at a takeover.** The engine that takes over adopts the configuration file in
  the snapshot when its host settings are the same as its own; from 0.9.4 the Kerberos keytab
  counts among them. It does not carry on the other engine's thresholds' window (0.9.3).
- **The console** shows the two engines of a pair as one card, with the active one's status,
  and sends the `ha.failover` webhook once, from the engine that took over.

There is no etcd backend. The Kubernetes Lease backend is tested in kind (the release's CI) and
against a fake API server, not on a cloud cluster; incremental snapshots were measured at 3,000
people only, and a pair of mixed versions was not run. In strict access, from 0.5.1, an active
engine that holds password keys gives its snapshots and its password queue only to a certificate
listed under `api.access.passwords`. A capture agent enrolled, or a password key rotated, after the last
snapshot is lost with the active engine. From 0.7.0 grants are in the store, so the snapshots
carry them; a grant the active engine took after the last snapshot is not in the passive
engine's copy, but the engine taking over starts with a new store generation, and the console,
seeing it, sends every grant again (the engine takes the ones it holds as no change). See
[Availability and sizing](availability-and-sizing.md#high-availability) and
[Installation](install.md#an-activepassive-pair-on-hosts).

## Backups

`syncd backup --to <directory | s3://bucket/prefix>` asks the running engine for a backup
(`Backup`: mutual TLS or the control socket, or on the plain-text loopback listener both
`api.local_control` and `api.local_reveal` from 0.5.1; in strict access on an engine that holds
password keys, also `api.access.passwords` or the socket): a RocksDB checkpoint of the store (hard-linked, so
consistent at one instant while the engine goes on writing), the configuration file, the
password key and the agent CA (as they are on disk: sealed when a passphrase is set), streamed as
one `tar.zst` with a manifest of every file's size and
SHA-256. Nothing is staged on the engine's disk but the checkpoint. From 0.5.1 the manifest is
written, and the archive put in place, only once the archive is complete, so a failed backup
leaves nothing (a failed S3 multipart upload is aborted); archives without a manifest are not
listed, restored or pruned, and backups are ordered by the time they were taken. `engine.backup`
takes one on a schedule (`every_secs`, `keep`). S3 is reached with syncd's own SigV4 client on the process's
crypto provider, with optional server-side encryption (`AES256`, `aws:kms`).
From 0.12.0 an S3 request that fails for a passing reason is made up to five times, a scheduled
backup that fails is taken again after 10, 20, 40 minutes and so on (a whole interval later
before), the keys are taken together with the copy of the store, and a failure to remove older
backups is reported apart from the backup itself (`syncd_backup_prune_failed`).

`syncd restore` (with the engine stopped) verifies every file against the manifest, refuses a
store format newer than it reads, and puts the backed-up configuration beside the live one as
`engine.restored.yaml`, never over it. From 0.5.1 every file it puts in place, and every file an
HA snapshot brings, is mode 0600, so it runs as the engine's user. A restored engine with sealed keys needs the passphrase
they were sealed with. From 0.5.0 backups carry previous password keys and a previous agent CA
too; a WebAssembly module next to a configuration written by hand on the host is in neither
backups nor HA snapshots. `syncdctl backup --to ...` adds the console's database, `/etc/syncd` and,
from 0.4.1, the console's master key, which `syncdctl restore --from` puts back. See [Installation](install.md) and [Security](security.md#backups).

## Governance and grants

From 0.7.0 the console has a governance layer: it decides who should hold what, and the engine
carries the decision out and keeps it, so granted access is enforced, and ends on time, while
the console is down. The user's view is in [Governance](governance.md); what follows is how the
parts fit.

```mermaid
flowchart LR
    subgraph Console["syncd-console"]
        PROJ["Projection<br/>people from one view"]
        DEC["Assignments, requests,<br/>certifications, roles,<br/>policies, lifecycle"]
        OUTB[("gov_grant_outbox")]
        DEL["Delivery task<br/>(a lease per engine)"]
        INV["Inventory task<br/>(a lease per system)"]
        CAT[("Catalog<br/>gov_account, gov_entitlement")]
    end
    subgraph Engine["syncd"]
        V[("entities/&lt;view&gt;")]
        G[("grants/&lt;publication&gt;")]
        PLAN["Planner<br/>grants with the entity's plan"]
        WR["Target writers"]
    end
    T[("Targets")]
    PROJ -->|"SearchEntities (read)"| V
    DEC --> OUTB --> DEL
    DEL -->|"ApplyGrants (configure)"| G
    DEL -->|"ListGrantStates (read)"| G
    G --> PLAN --> WR --> T
    INV -->|"ListInventory (operate)"| WR
    INV --> CAT
```

- **People.** The projection task pages one view of one engine (`SearchEntities`, never asking
  for sensitive values) and keeps a copy of a few attributes of each person in `gov_identity`. A
  pass that would mark more than `max_gone_percent` (10 % by default) of them gone stops and
  changes nothing (`governance.projection.halted`).
- **Decisions to grants.** An assignment (made by hand, by an approved request, by a role, by a
  lifecycle rule, or ended by a certification decision or a policy remediation) is written with
  its grant and a row of `gov_grant_outbox` in one transaction, with its audit event. A
  delivery task per engine, under a lease, sends the rows not yet delivered with `ApplyGrants`
  (at most 2,000 a call), lowest first, marking each delivered in the transaction that stores the
  states the engine answered: delivery is at least once, and the engine takes a grant it holds
  as no change. It then reads the states that changed since its last read (`ListGrantStates`),
  and an assignment's state follows its grant's. Assignments and role assignments end in the
  console at their end date, with their removal queued.
- **The engine** stores each grant under its publication and entity (see [The store](#the-store))
  and plans it with the entity's export: a membership grant adds or removes the entity's entry in
  a group the publication does not compute, a value grant is one of the values `grants(name)`
  returns in the publication's attributes, and a scope grant makes `granted(key)` true in its
  filter. Each grant's start and end arm the engine's own timer, so access ends on time with no
  call. A grant beyond the publication's settings is refused, with the reason: no `grants`, a
  group outside `grants.memberships.bases`, a computed group, more than `max_per_entity`
  standing memberships, a `dsml` target. Ended grants are forgotten seven days after they ended
  and after the console has read that they ended.
- **What the targets hold.** The inventory task runs each system's `ListInventory` when it is
  due (daily by default), under a lease per system: accounts with the entity each was exported
  for, groups, members and entitlement attributes. The console links accounts to people and says
  for each holding what explains it; access found that nothing explains is shown, never revoked
  on its own. A run that would mark more than `max_gone_percent` of a system's accounts gone is
  suspect and sweeps nothing.
- **Restores and takeovers.** The [store generation](#the-store) lets the console notice an
  engine whose store went back, and send it every grant again
  (`governance.delivery.redelivered`); `syncd-console governance redeliver --engine <name>` does
  the same by hand, after the console's database alone was restored.
- **Emergency holds** (from 0.11.0). A termination also reaches the other engines that exported an
  account of the person, and the console then reads each target back and keeps the evidence,
  system by system (`gov_hold_target`). What no engine can do becomes a task.
- **Relationships** (from 0.11.0) are the engine's: a person's affiliations with their start and
  end, which rules turn into access. The console lists them from the engine and asks it to end one
  (`EndRelationship`); it keeps none of its own. See [Relationships](relationships.md).
- **Licensing.** `grants` on a publication is the Governance pack's feature, and the console
  refuses governance changes (`409`) when the license leaves the pack out; nothing is locked
  during the evaluation or the grace period, and reads are never refused.
- **The other tasks** (`console/server/src/governance/`): the clock, every minute (scheduled
  campaigns started, and a campaign's items prepared in the background while it is `draft`, a
  stopped preparation resumed; reminders and escalation; overdue campaigns closed; tickets
  opened and read back for manual systems' tasks; roles' membership rules; assignments and role
  assignments ended at their end date), lifecycle rules, the connected products (the RSA
  operations portal, CertAlert), risk scores, and the policy scan, after each complete inventory
  and nightly. Each runs under a lease in the `leases` table, so several consoles on one
  database share the work.

Tested against OpenLDAP 2.6 (grants, inventory, termination), SQL databases, a fake REST
service and the SDK's reference connector in CI, and with two console replicas on one database,
the delivering one killed mid batch. Not run against a real Active Directory, Entra tenant or
hosted SCIM application: the nightly jobs for them skip without credentials.

## The console

```mermaid
sequenceDiagram
    participant B as Browser or pipeline
    participant N as nginx
    participant C as syncd-console
    participant P as PostgreSQL
    participant H as Change hook
    participant E as syncd

    B->>N: POST /api/v1/engines/1/configs/7/publish<br/>{ticket, note}, cookie or bearer token
    N->>C: proxy (X-Forwarded-For)
    C->>P: session or token, role assignments (and token scope)
    C->>C: ticket pattern? approved by someone else, if required?<br/>test cases and golden tests pass?<br/>license and packs allow it?
    C->>C: render the version for the engine's environment
    C->>H: config.publish-requested, signed (when a hook is set)
    H-->>C: allow, or deny with a reason
    C->>P: audit config.publish.start (must be written)
    C->>E: GetStatus: the engine's signing challenge
    C->>C: sign SHA-256, label and challenge (P-256)
    C->>E: ApplyConfig(yaml, "v7", signature) over mTLS
    E->>E: configure tier? signature? compile, save, reload, full sync
    C->>E: GetStatus until config_version = v7
    C->>P: mark v7 published, audit config.publish,<br/>queue config.published webhooks
    C-->>B: 200
```

The console server is one process. It listens on `CONSOLE_LISTEN` (`127.0.0.1:8080`; `0.0.0.0:8080`
in the container image):

- **over plain HTTP** by default, with nginx (or a Kubernetes ingress) in front of it to
  terminate TLS, as in the diagram above;
- **over HTTPS itself** when `CONSOLE_TLS_CERT` and `CONSOLE_TLS_KEY` name a PEM certificate
  (with its chain) and key. TLS is rustls on the process crypto provider, TLS 1.2 and 1.3,
  HTTP/1.1. Each handshake runs in a task of its own with a 10-second limit, so a client
  that stalls holds up no other. The files are checked every minute and loaded again when
  they change, so a renewal (certbot, cert-manager) needs no restart; a renewal that does
  not load is logged and the previous certificate kept. A certificate that does not load at
  startup stops the console. See [Security](security.md#https-for-the-console).

It serves:

- the REST API at `/api/v1`, the audit pull API at `/api/audit/events`, and the OpenAPI
  document at `/api/openapi.json` (see [API reference](api-reference.md));
- `GET /healthz`, which answers `ok`, and from 0.5.5 `503` naming a background task that keeps
  stopping or cannot do its work; and from 0.5.5 `GET /livez`, which answers `ok` while the
  console serves (the Helm chart's probes use it);
- the UI's static files, with `index.html` for the UI's own routes, including the public
  self-service password page (`/password`).

### The assistant

From 0.12.0 the console can answer questions about a configuration, about governance and about a
person's own access, and prepare changes for a person to review ([Assistant](assistant.md)). It is
part of the console's process (`console/server/src/assistant`, with the crate `syncd-agent`):

- **It calls out only when configured.** Without its settings the console sends nothing, and the
  pages do not offer it. With them, the console makes HTTPS requests to the one endpoint named,
  from its own process; the browser and the engine never do.
- **It has the rights of the person who asks**, checked at each step by the routes the pages use.
  What it prepares waits as a proposal, sealed with the master key, until that person confirms it;
  approval by somebody else applies as to any other change.
- **Its limits are shared by the consoles of a database**: a switch, what runs now and the day's
  tokens are kept in PostgreSQL.

What leaves the console, and what never does, is in
[Security](security.md#the-assistant) and
[Assistant](assistant.md#what-is-sent-and-what-never-is).

### Background tasks
### Background tasks

The console process also runs these tasks. Each keeps its state in the database, so a restart
resumes where it was, and several consoles on one database share the work without doing it twice
(rows claimed with `FOR UPDATE SKIP LOCKED`, an advisory lock, or from 0.5.5 a lease in the
`leases` table, which holds no database connection). From 0.5.5 a task that ends or panics is
started again, after a wait doubling from a second to a minute, and `/healthz` names it meanwhile:

| Task | Does | See |
|---|---|---|
| Status watcher | Reads every engine's status every 10 seconds; raises webhook events on each change (from 0.4.1 it tells runs by the engine's count of runs ended, so none is missed between two reads); keeps the data-quality daily rollup (`quality_daily`). From 0.5.0 it also compares the configuration an engine runs with the one last published (`config.unpublished-running`), gives engines the license and its assessment, adds up the managed identities, and raises `license.state-changed`, `group.review-due` (and the reviewers' mail) and `quality.errors`. From 0.12.0 it also settles a publish whose answer never came, from what the engine reports running | [Webhooks](webhooks.md), [syncd licensing](licensing.md) |
| Webhook sender | Posts queued deliveries, signed, with retries for a day | [Webhooks](webhooks.md) |
| Audit outputs | One sender per output (stdout, file, Splunk HEC, syslog), each from its own cursor; from 0.5.5 one console at a time sends each output, holding its lease. The daily retention prune | [Audit trail](#the-audit-trail) |
| Git sync | Polls the repository, turns new commits into configuration versions, pushes console versions back | [Configuration as code](#configuration-as-code) |
| Scheduled reports and mail | Runs reports that are due, writes them to a share or queues them in the mail outbox, and sends the mail over SMTP with STARTTLS | [Reports, lineage and data quality](reports-and-data-quality.md) |
| Housekeeping | Deletes ended sessions and old single sign-on requests every ten minutes; logs the audit chain's head every hour; from 0.11.0 deletes parity comparisons after 30 days | |
| Governance | From 0.7.0: the projection, the delivery of grants (a lease per engine), the inventory (a lease per system), lifecycle rules, the clock, connected products and risk scores, each under a lease of its own. Idle until governance is set up | [Governance and grants](#governance-and-grants) |

### The console database

PostgreSQL 13 or newer. The console applies its migrations (`console/server/migrations`) every
time it starts. 0.4.0 takes the schema from 8 to 17; 0.4.1 keeps it at 17, so a rollback to
0.4.0 keeps the database. 0.5.0 takes it from 17 to 29 (migrations 0018 to 0029), 0.5.1 to 30
(`0030_review_fixes`), and 0.5.5 to 33 (`0031_leases`, `0032_engine_configs_published`,
`0033_one_time_password_expiry`), so a rollback to the previous release restores the database
backed up before the upgrade: a console does not start on a database with migrations it does not
know. 0.6.0 and 0.6.1 keep it at 33. **0.7.0 takes it from 33 to 52** (`0034_governance_roles` to
`0052_governance_store_generation`), so a rollback to 0.6.1 restores the database, governance's
records with it. 0.7.1 keeps it at 52. **0.8.0 takes it from 52 to 58** (`0053_review_roles` to
`0058_review_decisions_d2`, from the governance review whose notes are 0.7.2's), so a rollback
to 0.7.1 restores the database too. **0.8.1 takes it to 60** (`0059_identity_entity_index`,
`0060_workgroup_owner_indexes`: indexes only), and **0.9.0 to 62**
(`0061_scim_external_id`: SCIM's `externalId` attribute and value; `0062_escalation`: the
correlation proposals and their records, CSVs of decisions, dismissals, escalation routes,
tickets, episodes and scan positions, and the installation's key for ticket references).
0.9.1, 0.9.2, 0.9.3 and 0.9.4 keep it at 62, so a rollback among them keeps the database.
**0.10.0 takes it from 62 to 66**: `0063_self_service_confirmation` (when and by whom an account
was confirmed for self-service), `0064_scim_page_keys` (an unlogged table of SCIM page keys,
shared by every console replica), `0065_account_person` (the person an account belongs to, for
four eyes) and `0066_leave_events` (an index for the leavers report, built `CONCURRENTLY`); a
rollback to 0.9.4 restores the database. 0.10.1 and 0.10.2 keep it at 66. **0.11.0 takes it from
66 to 75** (`0067_assessment_drafts` to `0075_registry_stewards`: the tables marked 0.11.0 below),
and **0.12.0 from 75 to 112** (`0076_assistant_proposals` to `0112_config_git_commit_error`): the
assistant's tables, when a governance projection began (`0081`), why Git sync could not take in a
commit (`0112`), a key to compare names by (`0077`), and otherwise indexes, most of them for
removing engines, systems and people quickly (`0083` to `0109`). Many of the indexes are
built `CONCURRENTLY`, outside a transaction, and the console answers only once all migrations are
done: allow for that on a large database. No row is rewritten. A rollback to 0.11.0, or from it to
0.10.2, restores the database backed up before the upgrade.

| Table | Holds | Migration |
|---|---|---|
| `users` | Accounts: username, display name, password hash (PHC string, or none for single sign-on accounts), forced change, disabled, failed sign-ins, lock time, OIDC subject, break-glass flag; from 0.5.0 the last sign-in (when, how, from where) and the sign-in attempts refused since; from 0.5.5 until when a one-time password an administrator issued is good (`one_time_until`; from 0.10.0 also the generated first `admin` password's); from 0.10.0 when and by whom the account was confirmed for self-service (`self_service_confirmed_at`, `_by`) and the person it belongs to (`person`, `person_linked_at`, `person_linked_by`). Its `role` column is dropped in 0.5.0 | `0001_init`, `0004_oidc`, `0005_local_sign_in`, `0019_sign_in_policy`, `0021_role_assignments`, `0029_motd_last_sign_in`, `0033_one_time_password_expiry`, `0063_self_service_confirmation`, `0065_account_person` |
| `scim_page_key` | From 0.10.0: the last row of each SCIM page served, by listing and the next page's `startIndex`, so that the next page reads on through an index whichever console replica serves it (before, each replica kept its own and the others paged with `OFFSET`). Unlogged, kept ten minutes | `0064_scim_page_keys` |
| `role_assignments` | From 0.5.0: each account's roles, each on everything, one environment or one engine (by name). The upgrade gives every account its former role on everything. From 0.11.0 also on an identity registry, by its authority | `0021_role_assignments` |
| `sessions` | The SHA-256 of each session token, its account, last activity and end; from 0.5.0 its sign-in method, when the notice was accepted, and the sign-in before the one that started it (the dashboard's "previous sign-in") | `0001_init`, `0019_sign_in_policy`, `0029_motd_last_sign_in` |
| `password_history`, `sign_in_consents` | From 0.5.0: earlier password hashes, for the sign-in policy's history rule; the notice-and-consent acceptances | `0019_sign_in_policy` |
| `saml_logins`, `saml_assertions` | From 0.5.0: SAML sign-ins in flight, and the assertions already used (replay) | `0020_saml` |
| `audit_log` | The append-only, hash-chained audit trail in `ens-audit/1`: `seq`, the event's fields, `prev_hash` and `hash`; from 0.5.0 the environment and engine an event concerns, and indexes for the audit page's filters. Triggers refuse `UPDATE`, `DELETE` and `TRUNCATE`, except the retention prune | `0001_init`, `0009_audit_ens`, `0022_audit_scope`, `0026_audit_filters` |
| `audit_output_cursor` | How far each audit output has delivered, and its last error | `0009_audit_ens` |
| `engines` | Registered engines: name, `host:port` or `unix:<socket path>`, the server CA and client certificate, the client key sealed with the master key, and the environment | `0002_engines`, `0013_environments` |
| `engine_configs` | Configuration versions per engine: YAML, comment, author, source (`console`, `git`, `promotion`), publication, approval, pending publish, ticket, note and the hook's decision; from 0.5.0 the SHA-256 of the text last sent, and the Git commit the version came from; from 0.5.1 the person accountable for a version saved through an API token or from Git (the token's creator, or the commit author's account). A trigger refuses changes to a saved version; constraints refuse an approval by the author and, from 0.5.1, by the accountable person; another trigger makes an approval final. From 0.5.5 an index finds each engine's latest published version without reading its history | `0003_engine_configs`, `0006_config_approval`, `0007_publish_pending`, `0012_publish_hook`, `0013_environments`, `0018_config_signing`, `0028_config_git_commit`, `0030_review_fixes`, `0032_engine_configs_published` |
| `engine_sent_secrets` | From 0.5.1: the secret environment values sent to each engine with its publishes, sealed with the master key, so the console masks them in what the engine reports running | `0030_review_fixes` |
| `config_git_pushes` | From 0.5.1: the commits Git push-back made, which a later sync does not take in again for their engine, nor publish automatically | `0030_review_fixes` |
| `leases` | From 0.5.5: work one console of several does at a time (a publish to an engine, sending an audit output), claimed until a time and given back, without holding a database connection; a claim not given back expires | `0031_leases` |
| `config_signing_keys` | From 0.5.0: the console's configuration signing key (ECDSA P-256), the private half sealed with the master key, and a key staged for a rotation | `0018_config_signing` |
| `oidc_logins` | Single sign-on requests in flight: state, nonce, PKCE verifier, where to go next | `0004_oidc` |
| `settings` | One row: who may sign in locally, configuration approval, the banners, the installation id of the audit trail, and from 0.5.0 the message of the day (its text, who set it and when) | `0005_local_sign_in`, `0006_config_approval`, `0008_banners`, `0009_audit_ens`, `0029_motd_last_sign_in` |
| `api_tokens` | API tokens: the SHA-256, a display prefix, scopes, creator, expiry, last use, revocation; from 0.5.0 a limit to an environment or to engines | `0010_api_tokens`, `0023_token_limits` |
| `webhook_endpoint`, `webhook_delivery`, `webhook_engine_state` | Webhooks (the URL and signing secret sealed with the master key), their deliveries, and what the status watcher last saw of each engine | `0011_webhooks` |
| `environments` | Each environment's values; secret ones sealed with the master key | `0013_environments` |
| `config_git_state` | Git sync's last commit, sync time and error | `0014_config_git` |
| `scheduled_reports`, `mail_outbox` | Scheduled reports (from 0.5.0 also as xlsx), and mail waiting to be sent | `0015_reports`, `0027_report_xlsx` |
| `syncd_lease` | The HA lease of each engine pair, when the console's database holds it | `0016_syncd_lease` |
| `quality_daily` | Per engine, view and check, the day's count of failing entities | `0017_quality_daily` |
| `wasm_modules` | From 0.5.0: WebAssembly modules uploaded for an engine, by SHA-256, with their manifest; approved by someone other than the uploader (from 0.5.1, other than the person accountable for an upload through a token; the database refuses otherwise) | `0024_wasm_modules`, `0030_review_fixes` |
| `license_install`, `licenses`, `license_usage_daily` | From 0.5.0: the installation id and what the license state machine remembers; the licenses installed, kept after removal; each day's highest managed-identity count | `0025_license` |
| `gov_*` | From 0.7.0: governance's records: its settings, the projected people and their events, systems, entitlements, accounts and inventory runs, assignments, grants, the outbox and each engine's delivery position and store generation (`gov_delivery`), campaigns and review items, requests and approvals, policies and violations, roles and their versions, lifecycle rules, fulfilment tasks and tickets, reports, workgroups, delegations and scopes, the IdentityIQ import, connected products, risk scores | `0034_governance_roles` to `0042_governance_roles`, `0044_governance_reporting` to `0047_governance_products`, `0049_governance_delivery_and_time` to `0052_governance_store_generation` |
| `gov_emergency_action`, `gov_hold_target` | From 0.11.0: the actions every emergency hold gives to their owners, and each hold's evidence, system by system | `0071_emergency_hold` |
| `correlation_rejection`, `correlation_assignment` | From 0.11.0: rejected suggestions with the evidence they were rejected on, and who looks after a waiting record | `0072_correlation_rejection`, `0073_correlation_assignment` |
| `engine_registry`, `registry_proposal` | From 0.11.0: the registries each engine last reported, and the proposed decisions on their people. The registry itself is a PostgreSQL database of its own (see [Master user record](master-user-record.md#own-registry)) | `0069_registry_proposals`, `0070_registry_proposal_authority`, `0075_registry_stewards` |
| `assessment_drafts` | From 0.11.0: each designer's guided assessment setups. The runs and their findings are on the engine | `0067_assessment_drafts`, `0074_assessment_draft_starting` |
| `parity_comparisons`, `parity_rows` | From 0.11.0: comparisons with another system's export, 20 per engine, kept 30 days | `0068_parity` |
| `assistant_proposals`, `assistant_control`, `assistant_running`, `assistant_usage`, `assistant_lost_run` | From 0.12.0: what the assistant prepared (sealed with the master key), its switch and limits, what runs now, the tokens used per day (kept 40 days), and runs that ended with their console | `0076_assistant_proposals`, `0082_assistant_control`, `0110_assistant_lost_run` |
| `password_reset_links` | From 0.7.0: the SHA-256 of each reset link's token, who sent it, where it went, when it was used; the sessions' time of a fresh sign-in (`sessions.reauthenticated_at`) | `0043_password_reset`, `0048_fresh_sign_in` |

At startup, and then every hour when it has changed, the console writes the head of the audit
chain (the newest entry's id, time and hash) to its own log, as `audit log head`. That copy
lives outside the database, so a verification against it finds entries removed from the end
of the log. See [Security](security.md#audit-trail).

Also at startup, the console checks its master key against the secrets the database holds: from
0.5.0 one sealed secret of each kind (an engine's client key, a webhook's URL and signing secret,
a secret environment value, the configuration signing key); 0.4.1 tried the first one it found,
and 0.4.0 engines' client keys only. A database with secrets sealed under two keys, which 0.4.1
started, may now refuse to start, naming what the key does not open. From 0.5.0 the key file can
hold the master key wrapped by a KMS key (`CONSOLE_MASTER_KEY_KMS`), unwrapped at every start. A missing key file is not replaced by a new key while such
secrets exist, and a key that does not open them is refused: the console does not start
unless `CONSOLE_NEW_MASTER_KEY=true`. See
[Security](security.md#console-secrets-and-the-master-key).

### The engine control API

The console holds one gRPC client per registered engine. An engine off loopback must be
registered with mTLS (the engine's CA, and a client certificate and key); plain text is
allowed only to a loopback address, or to the engine's control socket (`unix:/run/syncd/control.sock`)
when the console runs on the engine's host as a user that may open it. The installer registers
the local engine at `127.0.0.1:7443` with mTLS, using certificates from a CA of the host's own;
`syncdctl renew-certs` issues new ones and updates the registration
(`syncd-console admin register-engine --update`). On Kubernetes the Helm chart issues the
certificates and a Job registers the engine (both engines of an HA pair). See
[Security](security.md#the-engine-control-api).

The console reads each mTLS client certificate's expiry and returns it with the engine
(`certificate_expires_at`); the engine's page warns from 60 days before it.

From 0.5.0 the engine checks every call's tier (`read`, `operate`, `configure`, and `passwords`
on top of `operate`) against `api.access`, by the client certificate's common name or URI SAN, in
one place before the handler; an RPC missing from the table is refused to everyone. New installs
are strict, and the console's certificate (`syncd console`) is the one that applies
configurations; installs upgraded from 0.4.1 stay compatible (every certificate may do
everything) until they opt in. From 0.5.1, on an engine that holds password keys, the calls that
hand them out (`Backup`, `PullSnapshot`, `PullSnapshotFiles`, `FollowPasswordQueue`: `KEY_RPCS` in
`access.rs`) need `passwords` too in strict mode, and the plain-text loopback listener serves them
only with both `api.local_control` and `api.local_reveal`. See [Control API access](install.md#control-api-access).
From 0.7.0 the console sends grants with `ApplyGrants` (`configure`, which its certificate has),
reads them back with `ListGrantStates` (`read`) and reads inventories with `ListInventory`
(`operate`); `ResetPassword` and `UnlockAccount` need `passwords` too in strict mode, which the
console's certificate does not have by default. 0.9.2 adds the run kind `push` to `StartRun`;
0.9.3 adds `RebuildView` (`configure`) and the fields `all` and `error_contains` of
`DiscardDeadLetterRequest`; 0.9.4 adds `after` to `ListQualityRequest` and `next` to
`QualityPage`, so a listing of failing entities reads a bounded number of entities per call;
0.10.0 adds `EngineStatus` fields 34 to 36 (`loop_turn_micros`, `source_queue`,
`source_queue_capacity`) and `AttributeChange.partial` (5). An older client works as before.
0.11.0 adds 22 calls and moves `SimulateConfig` from `read` to `operate`; 0.12.0 adds fields only.
An engine and a console one release apart work together for what the earlier one has (see
[Installation](install.md#upgrading-from-0110-to-0120)); what is new needs both. The calls are in the
[API reference](api-reference.md#access-tiers). From 0.11.0 the console also signs the approvals of
registry decisions, which the engine checks (`ApplyRegistryDecision`).
From 0.10.0 the console delivers grants to its engines in parallel, in a bounded pass. From 0.9.4 the engine's gRPC servers send HTTP/2 keepalives and
limit TLS handshakes in progress to 256, and `GetEntity`, `GetLineage` and the key-rotation
listings run on the blocking pool, as `GetEntityHistory` does. The console remembers for 10
seconds a connection to an engine that took a second or more to fail, so requests do not each
wait out the connect timeout; one refused at once, as while the engine restarts, is tried again
by the next request.

Each operation the console proxies (runs, approvals, drift checks, dead-letter actions, joins
and unjoins, group reviews, publishes) is checked against the caller's role assignments (and an
API token's scope and limits) and recorded in the audit trail with its outcome, from 0.5.0 with
the assignment that allowed it. Every API operation is declared once with its rule, so none can
exist without one; an engine outside the caller's assignments answers 404.

### The live status stream

`GET /api/v1/engines/{id}/status/stream` is a server-sent events stream. The console opens the
engine's `WatchStatus` gRPC stream at one-second intervals and passes each snapshot on as a
`status` event; an engine that goes away ends it with one `error` event. From 0.8.1 the engine
publishes its status once a second at most (every 15 s when idle), and the console's pages close
the stream while their tab is hidden. Every 30 seconds the
console checks that the session is still valid (not signed out, expired, idle, or disabled)
and ends the stream otherwise. The shipped nginx configuration turns off proxy buffering and
keeps the stream open for up to an hour.

Each status also carries the engine process's CPU and memory (`process`, on Linux). The console
computes CPU in use from the CPU time over the last five statuses, as a share of the CPUs the
engine may use, and shows it with memory (against the cgroup's limit, when there is one) on the
engines dashboard and each engine's metrics page.

### Configuration as code

- **Rendering.** A configuration may hold `{{ env.<name> }}` placeholders (with an optional
  `| default`). A value that is one placeholder takes the environment value's type. The engine
  renders them from an environment file (`--env`, `SYNCD_ENVIRONMENT`); the console renders a
  version for each engine's environment (its **Environments**, with secret values sealed with
  the master key) when it publishes it, and with secret values masked everywhere it shows one.
  A value the environment lacks refuses the publish, naming it.
- **Semantic diff.** `syncd config diff` and the console's Compare tab tell what changed by
  meaning (per connector, view, rule and publication field), with secrets redacted.
- **Git sync.** The console clones the repository under its data directory (`git/`) with the
  `git` binary and polls it. Each new commit that touches the configuration file or the
  environment files becomes a version on each engine the repository is for, then is left as a
  draft, validated, or published through the usual gates (`CONSOLE_CONFIG_GIT_AUTO_PUBLISH`).
  Secret values in environment files are refused. With push-back on, versions saved in the
  console are committed back. Credentials (an SSH deploy key, or a token sent as an HTTP header)
  are given to git through its own configuration, never on the command line.
- **Promotion** publishes a version proven in one environment to every engine of another,
  rendered for each, through each engine's gates.

See [Configuration as code](config-as-code.md).

### The audit trail

Every event is one row of `audit_log` and one JSON object in the ENS family's format,
`ens-audit/1`, hash-chained with a gapless `seq`. It is stored first; then one sender per
output delivers it from its own cursor, at least once and in order, so an output that is down
holds up nothing and loses nothing. From 0.5.5 one console at a time sends each output, and an
event an output cannot take at all is passed over with an alert rather than holding it up.

```mermaid
flowchart LR
    REQ["A request or a task<br/>(sign-in, publish, export, ...)"] --> AL[("audit_log<br/>ens-audit/1, hash chain")]
    AL --> SO["stdout<br/>(journal, pod log)"]
    AL --> FI["Rotated file"]
    AL --> SP["Splunk HEC"]
    AL --> SY["syslog<br/>RFC 5424, UDP, TCP or TLS"]
    AL --> PULL["Pull API<br/>GET /api/audit/events"]
    AL --> EXP["NDJSON export"]
```

Events from before 0.4.0 keep their earlier chain; the first new event continues its head.
`ENS_AUDIT_RETENTION_DAYS` prunes only what every enabled output has delivered, and from 0.5.5
only a prefix of the chain. See
[Security](security.md#audit-trail) and [Audit logging](../audit-logging.md).

## Running on Kubernetes

The `Container` workflow publishes two container images and a Helm chart when a release is
tagged (`v*`), once its kind tests have passed. The newest published images and chart are
0.11.0's. From 0.7.1 every release published both but 0.10.1, whose release runs were cancelled (take
0.10.2), and there are none of 0.12.0 yet (see
[Installation](install.md#getting-the-release)). From 0.9.3 the engine image carries the system's
Kerberos library, for SQL Server's Windows authentication. Before 0.7.1: 0.6.1's were not
published (the tag's Container workflow failed
building the amd64 binaries, so the job that pushes and signs was skipped (0.6.1 changes only the
host installer), and 0.7.0's job pushed and signed the images, then failed on GitHub's Actions
storage quota before the chart. Chart 0.7.0's templates and values are chart 0.6.0's, so to run
0.7.0 itself, run the chart from `deploy/helm/syncd` at the tag `v0.7.0`, or chart 0.6.0 with the
image tags set to `0.7.0` (see [Installation](install.md#1-install-the-chart)). You can also build the
images from the source (`docker build -f deploy/container/Dockerfile --target engine`, or
`--target console`; `--build-arg FEATURES=syncd/fips,syncd-console/fips` for the FIPS variant)
and install the chart from `deploy/helm/syncd`.

| Artifact | Where a tagged release publishes it |
|---|---|
| Engine image | `ghcr.io/winllc/syncd:<version>`, and `ghcr.io/winllc/syncd:<version>-fips` |
| Console image | `ghcr.io/winllc/syncd-console:<version>`, and `ghcr.io/winllc/syncd-console:<version>-fips` |
| Helm chart | `oci://ghcr.io/winllc/charts/syncd`, the same version as the images |

Both images are built from one Dockerfile (`deploy/container/Dockerfile`) on
`gcr.io/distroless/cc-debian12:nonroot`, pinned by digest: no shell, no package manager, running
as uid and gid 65532. The console's image also carries `git` and `ssh` for Git sync, and from
0.10.0 runs the console under `tini`, which reaps what Git sync's `git` leaves behind. A tag's
images, and from 0.5.0 its `-fips` images too, are built for `linux/amd64` and `linux/arm64`
(unless the repository's `ARM64_RUNNERS` is set to `false`). All of them, and the chart, are
signed with cosign; see [Security](security.md#supply-chain).

```mermaid
flowchart LR
    BR["Browser"] -->|HTTPS| ING["Ingress<br/>(your controller, TLS)"]
    ING -->|"HTTP, or HTTPS with console.tls"| CON["Console Deployment<br/>syncd-console, port 8080"]
    CON --> PG[("PostgreSQL<br/>(yours)")]
    CON -->|"gRPC, mTLS, port 7443"| ENG["Engine StatefulSet<br/>1 replica, or 2 with engine.ha"]
    ENG <--> PVC[("Volume per pod<br/>/var/lib/syncd")]
    ENG -.->|"HA lease (postgres)"| PG
    ENG -.->|"HA lease (kubernetes, from 0.5.0)"| KAPI["Kubernetes API<br/>Lease object"]
    JOB["Registration Job<br/>(post-install, post-upgrade)"] --> PG
    PROM["Prometheus"] -->|"/metrics, port 9464"| ENG
    ENG --> SRC[("Sources and targets")]
```

Resource names below are for a release named `syncd`. The chart names them `<release>-syncd-…`,
or `<release>-…` when the release name contains `syncd`.

| Part | What the chart makes |
|---|---|
| Engine | A StatefulSet with one replica: one engine per store. Its volume (`data-syncd-engine-0`) holds the store (`/var/lib/syncd/engine`) and the configuration file it runs (`/var/lib/syncd/engine.yaml`). The file starts as a copy of the image's (`SYNCD_INITIAL_CONFIG`), and the console replaces it when it publishes. The image fixes the `engine` and `api` sections: the control API on `0.0.0.0:7443` with mTLS, the control socket at `/run/syncd/control.sock` (an in-memory volume), metrics on `0.0.0.0:9464`, and from 0.5.0 strict control API access (`syncd console` configures; `syncd engine` operates and may set passwords). A volume first written before 0.5.0 keeps its own file, without that access section. Secrets the configuration refers to come from a Secret you name (`engine.envFromSecret`), files, or from 0.5.0 a vault the engine asks itself |
| HA pair | With `engine.ha.enabled`: two replicas started in parallel, a headless Service naming each pod, engine certificates naming them, the lease in the console's database or (from 0.5.0, `engine.ha.lease.kind: kubernetes`) a Lease object with a Role limited to it, a soft or hard anti-affinity, a PodDisruptionBudget, and the registration of both pods |
| Service accounts | From 0.5.0, `engine.serviceAccount` and `console.serviceAccount` (the registration Job runs as the console's): none by default, the namespace's `default` account. No pod mounts an API token, except the engine's with a Kubernetes lease |
| Console | A Deployment (`console.replicas`, 1 by default) on port 8080, plain HTTP, or HTTPS with `console.tls.existingSecret`, with an optional Ingress. Its data directory is an `emptyDir`: the master key comes from a Secret |
| Certificates | The `syncd-pki` Secret: a CA of the chart's own, the engine's server certificate (named for its Service, and for each pod of an HA pair) and the console's client certificate, ECDSA P-256, issued by Helm at install (`pki.days`, ten years by default), kept across upgrades and when the release is uninstalled |
| Console secrets | The `syncd-console` Secret: the master key (32 random bytes) and the initial admin password, generated at install, kept across upgrades, and kept when the release is uninstalled. From 0.5.1 the master key, the admin password and the certificates can come from Secrets of your own instead (`console.masterKey.existingSecret`, `console.adminPasswordExistingSecret`, `pki.existingSecret`), for Argo CD and other tools that render the chart without Helm's `lookup` |
| Registration | A Job after each install and upgrade runs `syncd-console admin register-engine --update` with the chart's certificates, and with `console.env`. From chart 0.4.1 a registered engine keeps its environment unless `engine.environment` names one, and with `engine.ha.enabled` an init container first renames an earlier `<name>` registration to `<name>-0` (`syncd-console admin rename-engine`), keeping its configuration versions, reports and history |
| Password ingest | From chart 0.4.1, `engine.passwordIngest.enabled`: the ingest port (7445 by default) on a Service of its own (`syncd-engine-ingest`), let in from `networkPolicy.passwordIngestFrom`; from 0.5.0 both pods of a pair answer on it. `engine.passwordKeyPassphrase.existingSecret` seals the password keys with a passphrase from a Secret of your own (`previousKey`, from 0.5.0, while it is changed) |
| Signing key, CA certificates, license | From 0.5.0: `engine.configSigning` mounts the console's public signing key at `/etc/syncd/config-signing`; `engine.extraCaCertificates` mounts CA certificates at `/etc/syncd/ca`; `console.license.existingSecret` mounts the license at `/etc/syncd/license` and sets `CONSOLE_LICENSE_FILE` |
| Single sign-on | `console.oidc.*` and `console.publicUrl`; see [Single sign-on](single-sign-on.md#on-kubernetes) |
| Monitoring | An optional `ServiceMonitor` (its targets' job label is `engine.metrics.job`, `syncd`) and an optional PrometheusRule with the shipped alert rules (`engine.metrics.prometheusRule.enabled`) |
| NetworkPolicies | Optional (`networkPolicy.enabled`): 7443 from the console and the registration Job only, 9464 from your monitoring namespace, 8080 from your ingress controller; egress open unless `networkPolicy.egress.enabled` |
| Extra volumes | `engine.extraVolumes` and `console.extraVolumes` with their mounts: a CSV inbox, a CA bundle |

Probes: the engine's startup and readiness probes connect to the control API port, and its
liveness probe fetches `/metrics`; the console's probes fetch `/livez` from chart 0.5.5
(`/healthz` before), so a background task that stops does not restart the pod. The PostgreSQL server
for the console is yours; the chart does not bundle one. Upgrades and rollbacks are `helm
upgrade` and `helm rollback`; a store or database that the newer release migrated must be
restored from backups before rolling back. From 0.5.0 a `kind-ha` CI job installs a pair and
fails it over, once with the PostgreSQL lease and once with a Kubernetes Lease; with the chart's
install and upgrade in kind and the rendering checks of its values, it passed in the runs that
published 0.5.4, 0.5.5 and 0.6.0, and in the `v0.7.0` tag's run, which then pushed the images
but not the chart (in 0.6.1's run it did not run, the build having failed before it). No cloud cluster was used. See
[Installation](install.md#install-with-helm) and
[Security](security.md#container-images-and-the-helm-chart).

## Tech stack

| Layer | Technology |
|---|---|
| Engine | Rust 1.97 (edition 2024), Tokio, mimalloc |
| Engine store | RocksDB (`rocksdb` crate 0.25, LZ4), embedded; no external broker |
| Rules | CEL syntax (parsed by the `cel` crate), compiled into closures by syncd's own compiler; from 0.5.0 custom functions in WebAssembly on `wasmi` 2, an interpreter (Wasmtime's JIT cannot run under the units' `MemoryDenyWriteExecute=yes`), with no host functions |
| Database sources | `tokio-postgres` and `pgwire-replication` (PostgreSQL, with syncd's own `pgoutput` decoder), `mysql_async` (MySQL and MariaDB binlog), `tiberius` (SQL Server), the MongoDB Rust driver; Debezium Server over HTTP; a JDBC bridge in Java 17 over gRPC for other databases |
| Database targets | From 0.7.0, the same drivers for PostgreSQL, MySQL and MariaDB and SQL Server tables, with statements built per dialect from quoted identifiers and every value a parameter; Oracle, Db2 and other databases through the JDBC bridge's transactions (bridge 0.2.0) |
| REST targets and SDK connectors | From 0.7.0, syncd's own REST client on `reqwest` (request templates, waiting out `429` and `503`); the connector protocol `syncd.connector.v1` over gRPC (`tonic`), with TLS through rustls on the process provider |
| File sources | The `csv` crate, with syncd's own delimiter sniffing and encodings (UTF-8, Latin-1, UTF-16) |
| DSML files | From 0.6.0, `quick-xml` 0.42 (a streaming reader, so a snapshot of a large directory is never held as a tree) with syncd's own DSML v2 reader and writer, and `russh` 0.65 with `russh-sftp` for SFTP (built without RSA) |
| Directory sources and targets | `ldap3` 0.12 with syncd's DirSync and syncrepl controls; target profiles for Active Directory, OpenLDAP, 389 Directory Server and Ping/UnboundID |
| SaaS targets and sources | SCIM 2.0 and Microsoft Graph (Entra ID) clients of syncd's own on `reqwest`, with bearer, basic or OAuth 2.0 client-credentials authentication; from 0.5.0 also `private_key_jwt` for SCIM, a certificate, a federated token or a managed identity for Entra ID, and a REST/OData source reader (Workday, SuccessFactors, UKG Pro) |
| Secrets | From 0.5.0, HashiCorp Vault, AWS Secrets Manager and Azure Key Vault, and AWS KMS, Azure Key Vault keys and Vault transit, through small HTTPS clients of syncd's own (no vendor SDK) |
| Licensing | From 0.5.0, ECDSA P-256 signatures verified offline on aws-lc-rs, with the portal's public keys compiled into release builds |
| Password synchronisation | HPKE (RFC 9180) implemented by syncd on aws-lc-rs primitives; agent certificates with `rcgen` on aws-lc-rs |
| Backups | `tar` over zstd; S3 through syncd's own SigV4 client (no AWS SDK) |
| Control API | gRPC (`tonic` 0.14, `prost`), mTLS through rustls |
| TLS and cryptography | rustls 0.23 with aws-lc-rs; optional FIPS build with the AWS-LC FIPS module |
| Metrics | Prometheus text format from the engine's own HTTP listener; alert rules shipped |
| Console server | Rust, Axum 0.8, `sqlx` 0.8 on PostgreSQL 13+, `tokio-rustls` (its own HTTPS), `utoipa` (OpenAPI), `jsonwebtoken` and `reqwest` (OpenID Connect, webhooks, Splunk), `argon2`; its own SMTP client (from 0.5.0 also SMTPS and AUTH LOGIN); the `git` binary for Git sync. From 0.5.0, SAML 2.0 with its own XML reader and exclusive canonicalization (no XML library; aws-lc for the signatures), and X.509 path validation with OCSP and CRLs |
| Console UI | React 19, TypeScript, Vite, TanStack Router and Query, Tailwind CSS 4, Monaco editor, React Flow (`@xyflow/react`), `openapi-fetch` with types generated from the OpenAPI document |
| Packaging | systemd units; `.tar.gz` bundle (x86_64 and aarch64, and FIPS bundles for both from 0.5.0), `.deb` and `.rpm` (nfpm), RHEL 8 `.rpm`, and from 0.5.0 the `syncd-capture` packages and signed apt and dnf repositories on GitHub Pages (not published yet: every release so far, 0.7.0 included, was built without the signing key); the files are delivered through the ENS licensing portal's **Downloads** page; `syncdctl` (bash) |
| Containers | Images on `gcr.io/distroless/cc-debian12:nonroot` pinned by digest (`linux/amd64`, `linux/arm64`, and from 0.5.0 FIPS for both), built from `rust:1.97.0-bookworm` and `node:22-bookworm-slim`; a Helm 3 chart (`deploy/helm/syncd`), published to GHCR as an OCI chart |
| Front proxy | Optional: the console serves HTTPS itself, or behind the shipped nginx configuration or a Kubernetes ingress |
| CI | GitHub Actions: fmt and clippy, tests, the console UI with a Playwright smoke test and a Keycloak sign-in, end-to-end suites per source and target (with fake SCIM, Graph and S3 services), password synchronisation, HA and backup, golden-file tests, benchmarks, fuzzing, the FIPS build, `cargo-deny`, `cargo-audit` (from 0.5.5 the advisory checks in a workflow of their own, daily and on dependency changes), CycloneDX SBOMs, package lifecycle tests, Trivy scans of the images, and the chart installed, upgraded and uninstalled in a kind cluster. A release signs `SHA256SUMS` with GPG when the signing key is set (it has not been for any release yet; from 0.5.5 the release job refuses to publish without it unless `ALLOW_UNSIGNED_RELEASE` is set) and the images and chart with cosign. From 0.6.0 the DSML files the writer makes are validated against the OASIS `DSMLv2.xsd`, and an end-to-end test runs two engines across SFTP (OpenSSH 9.6) and OpenLDAP 2.6. From 0.5.0: axe-core accessibility checks in the browser tests, an HA pair in kind (`kind-ha`), and nightly jobs against real systems (Entra ID, hosted SCIM applications, PingDirectory, Windows Server AD, the HR services), each skipped until its credentials are configured (none is yet: only the open-source SCIM server runs every night). From 0.7.0: end-to-end scripts for grants, inventory and termination, password reset and unlock (OpenLDAP with the password policy overlay, Samba AD), SQL targets (PostgreSQL, MySQL, MariaDB, SQL Server, and Oracle 23ai Free and Db2 12.1 through the bridge), REST targets and SDK connectors; the Windows password filter built with MSVC and WiX; and nightly jobs for governance against Active Directory, Entra ID and a SCIM application and for the ServiceNow and Jira ticket adapters, skipped without their secrets. Release builds compile one crate at a time (`CARGO_BUILD_JOBS: 1`), so that the console and the engine, about 4 GB each to compile, do not run the runners out of memory |

## Code layout

This section describes the source code, for engineers reviewing the product. You do not need
the source to install or run syncd: install it from a release, as described in
[Installation](install.md).

| Path | Contents |
|---|---|
| `engine/bin/syncd` | The daemon and command line (`run`, `status`, `reconcile`, `full-sync`, `dlq`, `held`, `quarantine`, `quality`, `approve`, `retry`, `discard`, `apply-config`, `check-drift`, `test-connection`, `discover`, `simulate`, `config diff`, `config render`, `config promote`, `test`, `report`, `lineage`, `history`, `group`, `correlation`, `password`, `backup`, `restore`, `support-bundle`, from 0.5.0 `unmanaged`, `adopt`, `license`, `secrets`, and from 0.7.0 `grants`, `inventory`, `connector-test`, from 0.11.0 `assess`, `assessment`, `replay`, `registry`, `transfer`, `migrate`, `reject`, ...), the run loop, HA and scheduled backups |
| `engine/bin/syncd-capture` | The password capture agent (new in 0.5.0) |
| `engine/bin/syncd-fakes` | Fake SCIM, Graph and S3 services for the tests |
| `engine/crates/api` | The control API server and client, its access tiers and configuration signatures, the password ingest service and its replication between an HA pair's engines, the license on the engine, the status board, the explorer, reports, the metrics listener, process statistics |
| `engine/crates/backup` | Backup archives, destinations (directory, S3 with SigV4), restore |
| `engine/crates/config` | The YAML configuration model, its validation, rendering for an environment, the semantic diff and secret redaction |
| `engine/crates/core` | Values, records, attribute maps, attribute-level diffs |
| `engine/crates/rules` | The CEL compiler, function library, rule packages, computed-attribute transforms and, from 0.5.0, the WebAssembly runtime |
| `engine/crates/wasm-abi` | From 0.5.0, the value encoding between the engine and WebAssembly functions (ABI version 1) |
| `engine/crates/licensing` | From 0.5.0, the license file's format and keys, packs, the managed-identity count and the license states |
| `engine/crates/secrets` | From 0.5.0, the Vault, AWS and Azure secret references and KMS-wrapped keys, and doubles of those services for the tests |
| `engine/crates/store` | The RocksDB store and its format migrations |
| `engine/crates/engine` | Correlation and suggestions, merge, computed attributes, data quality, groups and their lifecycle, export planning, change safety, timers, leaver stages, drift, writeback; from 0.7.0 grants (`grants.rs`) |
| `engine/crates/connectors` | Source connectors (CSV, Entra ID and, from 0.5.0, REST and the HR presets included), the LDAP, SCIM and Entra ID targets, from 0.6.0 the `dsml` source and target and their file access (`dsml/`, local and SFTP), from 0.7.0 the SQL, REST and `external` targets (`sql_target.rs`, `rest_target.rs`, `external.rs`) and the inventory listings, connector probes, the unmanaged-entries search |
| `engine/crates/ha` | The HA lease (PostgreSQL, file, and from 0.5.0 Kubernetes), the fence, the controller, snapshots (incremental from 0.5.0) |
| `engine/crates/migrate` | From 0.11.0, `syncd migrate`: reading another system's export, drafting a configuration, comparing results |
| `engine/crates/agent` | From 0.12.0, the assistant's conversation with a model endpoint and its limits (crate `syncd-agent`); only the console links it |
| `engine/crates/password` | The password keys (from 0.5.0 a ring), HPKE, envelopes, the agent CA and tokens, self-service requests and policy, generated passwords |
| `engine/crates/wire` | Decoders of `pgoutput`, DirSync and syncrepl (with fuzz targets) |
| `engine/crates/crypto` | The crypto provider and FIPS mode |
| `console/server` | The console server and its migrations; from 0.7.0 the governance layer (`src/governance/`, with the IdentityIQ import in `iiq/`), from 0.12.0 the assistant (`src/assistant/`) |
| `console/web` | The console UI, its OpenAPI types and its browser tests |
| `proto/syncd` | gRPC definitions: `v1/engine.proto` (the control API and the password ingest service), `bridge/v1/jdbc.proto` (the JDBC bridge) and, from 0.7.0, `connector/v1/connector.proto` (the connector SDK's protocol) |
| `sdk/connector-example` | From 0.7.0, the connector SDK's reference connector (entries in a JSON file) |
| `bridge/jdbc` | The JDBC bridge (Java, Gradle) |
| `capture` | From 0.5.0, the capture hooks as source: the OpenLDAP overlay, the 389 Directory Server plugin and the Windows password filter, and the agent's settings and unit |
| `deploy/packaging` | The release build, systemd units, `syncdctl`, nginx configuration, alert rules, package tests; from 0.5.0 the `syncd-capture` package and the apt and dnf repositories (`repo.sh`) |
| `deploy/container` | The Dockerfile of both images, and the engine's initial configuration in its image |
| `deploy/helm/syncd` | The Helm chart |
| `tests/helm` | The chart's test in a kind cluster, and a values file with every production option |
| `tools/audit` | `verify_chain.py`, the ENS family's audit chain checker |
| `docs/adr` | Architecture decision records |
