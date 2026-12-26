# syncd

**syncd** is an identity synchronisation engine. It reads people, accounts and groups from
databases, CSV files, Active Directory, Entra ID and other LDAP directories, merges the records
that describe the same person or object into one **view**, computes attributes from them with
rules, and publishes the result to existing LDAP directories, Active Directory, Entra ID and
SCIM applications, keeping them in step as the sources change. It is in the same category as Microsoft Identity Manager (MIM) and
RadiantLogic RadiantOne, without the virtual directory: syncd writes to directories you
already run, it does not serve LDAP itself.

It has two parts:

- **The engine** (`syncd`): a Rust daemon that ingests, stores, correlates, merges and exports.
  It runs on its own; it never needs the console to be up.
- **The web console** (`syncd-console`): the control plane and browser UI used to design
  configurations, publish them to engines, watch them run, browse what they hold and audit
  who did what.

!!! info "Source of truth"
    Everything in this section comes from the `ldap-sync-merge-view` source repository: the
    engine and console code, the packaging under `deploy/packaging/`, the container images and
    Helm chart under `deploy/container/` and `deploy/helm/`, and the repository's `docs/`. The
    latest release published is **0.11.0** (the tag `v0.11.0` at commit `feca3d6`). **0.12.0** is
    described here from commit `aab2c74`: at the time of writing, 26 December 2026, it is not yet
    tagged or published. Before 0.11.0 come 0.10.2 (`v0.10.2`, `021e3bd`), 0.10.1 (`v0.10.1`,
    `1775244`, a tag without files), 0.10.0 (`v0.10.0`, `987581d`), 0.9.4
    (`v0.9.4`, `d124a62`), 0.9.3 (`v0.9.3`, `5379f8b`), 0.9.2 (`v0.9.2`, `fb61cab`), 0.9.1
    (`v0.9.1`, `7919791`) and 0.9.0 (`v0.9.0`, `4a9a6ab`). What is new in 0.9.0 is marked as
    such, and the [Master user record](master-user-record.md) is from 0.9.0. What 0.9.1, 0.9.2,
    0.9.3, 0.9.4, 0.10.0, 0.10.2, 0.11.0 and 0.12.0 change is marked "from 0.9.1", "from 0.9.2" and so on. Where the
    code and a README disagree, these pages follow the code and say so. Each page names the
    release it describes. A few long pages (sizing and availability, reports) were not read
    through again for 0.8.0 or later: the changes of 0.8.0 to 0.12.0 are noted where they
    apply.

!!! info "Releases"
    The latest release published is **0.11.0** (tag `v0.11.0`, commit `feca3d6`, 24 December 2026;
    see [Getting the release](install.md#getting-the-release)). The store's format stays 2 and
    the console's database schema goes from 66 to 75, so an earlier console needs the backup the
    upgrade made; see
    [Upgrading from 0.10.2 to 0.11.0](install.md#upgrading-from-0102-to-0110).
    **0.12.0** (commit `aab2c74`) is **not yet tagged or published**: there is no bundle, package,
    image or chart of it to install yet. It takes the console's database schema to 112; read
    [Upgrading from 0.11.0 to 0.12.0](install.md#upgrading-from-0110-to-0120) before you plan it,
    since several sources and targets need a look before or after.
    0.10.2 (tag `v0.10.2`, commit `021e3bd`, 19 December 2026) fixes what a review of 0.10.1 found;
    the store's format and the console's schema (66) are unchanged; see
    [Upgrading from 0.10.0 to 0.10.2](install.md#upgrading-from-0100-to-0102). 0.10.1
    (17 December 2026) is a tag with notes and no files: its fixes are in 0.10.2.
    0.10.0 (tag `v0.10.0`, commit `987581d`, 13 December 2026) brings the fixes of a
    full-stack audit of the engine, the console and its web UI, and of a follow-up review of the
    console's governance scopes (below); the store's format stays 2, but going back to 0.9.4
    takes the backup the upgrade made, and the console's database schema goes from 62 to 66;
    see [Upgrading from 0.9.4 to 0.10.0](install.md#upgrading-from-094-to-0100). Its bundles,
    packages, SBOMs (the images' SPDX files included), images and chart 0.10.0 are published,
    the images and chart signed with cosign.
    0.9.4 (11 December 2026) is a stability and throughput release, from a production-readiness
    review of the engine, its connectors and the console; the store's format (2), the console's
    database schema (62) and the configuration are unchanged; see
    [Upgrading from 0.9.3 to 0.9.4](install.md#upgrading-from-093-to-094).
    0.9.3 (11 December 2026) is a security update, keeps the thresholds' count across a
    restart, and adds `syncd correlation rebuild`, `syncd discard --all` and Windows
    authentication (Kerberos) for SQL Server; the engine now links the system's Kerberos
    library, and the store's format and the console's schema are unchanged (see
    [Upgrading from 0.9.2 to 0.9.3](install.md#upgrading-from-092-to-093)). 0.9.2
    (10 December 2026) adds `syncd push`, for a target that lost its data, and per-attribute
    precedence in the console's view editor, and fixes what a review of the whole engine found;
    its `syncd validate` refuses two things 0.9.1 accepted, and the store's format and the
    console's schema are unchanged (see
    [Upgrading from 0.9.1 to 0.9.2](install.md#upgrading-from-091-to-092)). The bundles,
    packages, SBOMs (the images' SPDX files included), images and chart of 0.9.2, 0.9.3 and 0.9.4 are
    published, the images and chart signed with cosign.
    0.9.1 (9 December 2026) fixes faults of 0.9.0's
    [master user record](master-user-record.md) found in production and in a review, and adds
    tools for an operator (below); the store's format, the console's database schema (62) and
    the configuration are unchanged; its bundles, packages, SBOMs, images and chart 0.9.1 are
    published, the images and chart signed with cosign; see
    [Upgrading from 0.9.0 to 0.9.1](install.md#upgrading-from-090-to-091).
    0.9.0 (8 December 2026) adds the master user record, and the console's database schema goes
    from 60 to 62 (see [Upgrading from 0.8.1 to 0.9.0](install.md#upgrading-from-081-to-090));
    its bundles, packages, SBOMs (the images' SPDX files included), images and chart 0.9.0 are
    published, the images and chart signed with cosign.
    0.8.1 (6 December 2026) fixes lock-ups and slowdowns under load: the console no longer waits
    without end (more requests answer `503` "busy"), saving a configuration starts a full sync
    only when the rules compute something different, and the console's database schema goes
    from 58 to 60 (indexes only); its bundles, packages, SBOMs (the images' SPDX files
    included), images and chart 0.8.1 are published, the images and chart signed with cosign.
    0.8.0 (3 December 2026) brings the fixes of a review of the governance layer, whose notes are those of 0.7.2 (never tagged or published:
    its changes are in 0.8.0), and reworks the governance pages; its bundles, packages, SBOMs,
    images and chart 0.8.0 are published. 0.7.1 (1 December 2026) set governance up against what the engine runs; its bundles,
    packages, images and chart 0.7.1 are published. 0.7.0's images are published but not its
    chart: chart 0.7.1, whose templates and values are the same, runs it with the 0.7.0 image
    tags. 0.6.1's images and chart were not published either (0.6.1 changed only the host
    installer). 0.6.0 and 0.5.5 are published in full, images and charts included, signed with
    cosign. 0.5.2 was published as images and a chart only, and nothing was published as 0.5.3.
    No release so far has been GPG-signed (no `SHA256SUMS.asc`), so the signed apt and dnf
    repositories are not published yet: install from the files. See
    [Getting the release](install.md#getting-the-release).

!!! tip "New in 0.12.0: an assistant, and the repairs of a review of the whole code"
    0.12.0 (not yet published) adds an [assistant](assistant.md) to the console, **off** until an
    administrator configures a model provider. It explains a configuration or what governance
    recorded, tries a change out with the engine's own simulations and prepares one change for a
    person to look through and save; it cannot approve, publish, grant or revoke. It was tested
    against scripts that speak a provider's protocol, and against no real provider.
    The rest is repairs: accounts and group members that could be lost or left behind, backups
    that could not be restored, access reviews that nobody could decide. What an earlier release
    missed or wrote wrongly is not always put right by the upgrade alone, so several sources and
    targets need one command afterwards. Before upgrading, look for **a source that was never
    read**: it now [holds every export](change-safety.md#exports-wait) until it has been read once.
    An `identity` ledger with `retain_for` can erase overdue history about an hour after the start.
    Up to 0.11.0, people who may only edit configurations could read files on the engine's host
    and an environment's secret values: change those that they should not have known. See
    [Upgrading from 0.11.0 to 0.12.0](install.md#upgrading-from-0110-to-0120).

!!! tip "New in 0.11.0: look before you write, and look back afterwards"
    0.11.0, the latest release published (24 December 2026), adds a
    [read-only assessment](assessment.md) of who holds what, [syncd's own
    registry](master-user-record.md#own-registry) of permanent identifiers with
    [stewards](master-user-record.md#stewards), [relationships](relationships.md) with their own
    dates and accounts, a [correlation workbench](master-user-record.md#correlation-workbench),
    [holds for unusual changes](change-safety.md#holding-unusual-changes),
    [replays and explanations of the past](replay.md), [signed DSML
    packages](air-gap.md#signed-packages) and a
    [migration from Microsoft Identity Manager](migrating-from-mim.md), tested against synthetic
    exports only. Each is off, or changes nothing, until it is configured or used. Simulations now
    need the `operate` tier of the engine's control API, where they needed `read`. See
    [Upgrading from 0.10.2 to 0.11.0](install.md#upgrading-from-0102-to-0110).

!!! tip "New in 0.10.2: held deletes that were lost"
    0.10.2 (19 December 2026) fixes deletes that a deletion threshold held on a **streaming source**
    and a restart then forgot, deletes that were applied when a source stopped and never
    exported, and buttons inside the console's forms that submitted them. An Active Directory
    source in `mode: delta` resumes from its checkpoint again instead of reading in full at every
    start, and calls to the engine made one at a time no longer wait 40 ms each. See
    [Upgrading from 0.10.0 to 0.10.2](install.md#upgrading-from-0100-to-0102).

!!! tip "New in 0.10.0: the audit's fixes"
    0.10.0 (13 December 2026) comes from a full-stack audit of the engine,
    the console and its web UI, and a follow-up review of the governance scopes. Fixes that
    protect data: a stop during a full read's deletes no longer commits its checkpoint with
    deletes still to do, and a **group of over 1,000 members written in full** (a drift revert,
    `syncd push`) is written by its changes, read from the directory, instead of a replace that
    left it with its first 1,000 members until the last add. Fixes that protect access:
    **single sign-on** names a console account only by a claim the identity provider vouches for
    (`email` only when verified, no fallback to `sub`) and refuses a sign-in whose name changed;
    **self-service password reset and unlock** need an administrator to confirm each account;
    **four-eyes rules** compare people once an account is linked to its person; a governance
    administrator on a scope can no longer name a workgroup owner; sign-ins, connections and slow
    clients are bounded. Large groups are cheap to plan and record, full syncs and restarts are
    faster, the web UI's first page is 0.28 MB compressed instead of 5.3 MB, and the engine and
    the console gain metrics and alerts. Before upgrading: on Kubernetes the engine requests the
    4Gi it is limited to; two streamed PostgreSQL objects may no longer share a replication slot;
    single sign-on accounts may need an administrator. See
    [Upgrading from 0.9.4 to 0.10.0](install.md#upgrading-from-094-to-0100).

!!! tip "New in 0.9.4: stability and throughput"
    0.9.4 (11 December 2026) fixes two faults that corrupted or dropped
    data. A column added to, dropped from or moved in a table a **MySQL or SQL Server stream**
    follows made the source panic, or shifted every value by one column so that anchors took
    another column's values; the stream now checks each result's columns by name and, when they
    changed, reads again with the new ones (`the object's columns changed since its query was
    prepared`). A **full sync** of 0.9.3 could drop the records it had queued again when a
    source finished its own full read during one of its pages; the two queues are now merged.
    The rest keeps the engine's run loop, the control API and the console responsive under load
    and cuts the work done per record. For an operator: `syncd quality --list` and the console's
    **Data quality** page list failing entities a page at a time (`--after`, **More**); a reload
    that changes the Kerberos keytab is refused (restart instead); the passive engine of a pair
    reloads its CA and secrets only when a new snapshot arrives. See
    [Upgrading from 0.9.3 to 0.9.4](install.md#upgrading-from-093-to-094).

!!! tip "New in 0.9.3: rebuilding a view's correlation, clearing dead letters, Kerberos"
    0.9.3 (11 December 2026) ships `p521` 0.14.1 (RUSTSEC-2026-0662, in the SSH library behind
    SFTP sources and targets). The deletion, modification and add thresholds carry their count
    across a restart, so a mass change streamed across one is judged whole
    ([Change safety](change-safety.md#modification-and-add-thresholds)).
    `syncd correlation rebuild --view <view>` (**Rebuild view** on the console's Correlation
    page) correlates every record of a view again under its rules as they are, after `join`,
    `require` or `resolve` changed ([Master user record](master-user-record.md#rebuilding-a-views-correlation)).
    `syncd discard --all` (**Discard all** on the Dead letters page) clears dead letters in bulk,
    after a target was restored. A SQL Server connection can sign in with Kerberos
    (`auth: kerberos` and a keytab). The engine now needs the system's Kerberos library
    (`libgssapi-krb5-2`, `krb5-libs`): see
    [Upgrading from 0.9.2 to 0.9.3](install.md#upgrading-from-092-to-093).

!!! tip "New in 0.9.2: a target that lost its data"
    0.9.2 (10 December 2026) writes back what a target lost when its database was deleted and
    created again: a write that meets a missing entry adds it again, and `syncd push` (**Push** and
    **Push all** on an engine's page) writes a publication's entries to its target again, in
    full ([Operator guide](operator-guide.md#commands)). Attribute precedence between a view's
    sources can be set per attribute in the console's view editor. It also fixes what a review of
    the whole engine found, among them a SCIM or Entra create that took over another person's
    account on a name collision, Active Directory passwords sent over plain LDAP after a
    failover, and entity history unmasked for a caller naming another view. Check the
    configuration with the new `syncd validate` first: names with `/` and Active Directory
    password publications with a plain-LDAP failover URL are refused. See
    [Upgrading from 0.9.1 to 0.9.2](install.md#upgrading-from-091-to-092).

!!! tip "New in 0.9.0: the master user record"
    One identity per person from several authoritative sources, keyed by a master identifier
    (MUID) for life that an external registry holds. A SQL Server connector's **resolvers** ask
    the registry's stored procedures for each record's MUID, one at a time or in bulk, and a
    record waits until the registry has answered; syncd never creates or writes back a MUID.
    Every record that has not joined says **why** (`registry`, `ambiguous`, `conflict`,
    `reused`, `duplicate`, `no-match`, `require:<name>`). An **identity ledger** keeps each MUID's
    life (rehires, merges in the registry, retention and erasure) and never gives a MUID to
    someone else. **Survivorship** chooses each attribute's value (`most_recent`,
    `first_non_empty`, `most_common`) and says where it came from. **Escalation**: four-eyes
    decisions signed by the console, tickets, an ageing alert per reason, decisions from a CSV,
    splits, and suggestions scored on a person's name and date of birth. **Go-live**: national
    ID checks, in-source duplicates, join keys kept as keyed hashes, a first-load dry run, and
    adoption of existing entries by MUID. Correlation also wakes fewer waiting records, for every
    installation. See [Master user record](master-user-record.md), and read
    [Upgrading from 0.8.1 to 0.9.0](install.md#upgrading-from-081-to-090) first: the console's
    schema goes from 60 to 62, and once a view uses `most_recent`, 0.8.1 cannot run on the
    store.

!!! tip "New in 0.9.1: fixes to the master user record on sources already loaded"
    0.9.1 (9 December 2026) fixes faults of 0.9.0's master user record
    found in production and in a review: a registry added to sources that were **already
    loaded** asked about nothing; two entities of one person
    stayed two; a single pass exported before its answers; entries were deprovisioned before
    the registry had answered; and the registry was not asked while a full sync or a
    reconciliation ran. It gives an operator what was missing meanwhile: counts per source in
    `syncd status`, `syncd resolver ask` to have the registry asked again, `syncd correlation
    explain` for one record, the rehearsal `syncd dry-run existing` against the store already
    loaded, and the alert `SyncdRegistryHeldNotAsked`. It also recomputes a configuration file
    edited while the engine was stopped (a restart may now run a full sync), warns about
    settings that load and cannot work, and holds an entity where an identity ledger took a
    joined record off it. The store's format, the console's schema and the configuration are
    unchanged. See [Master user record](master-user-record.md#adding-a-registry-to-sources-already-loaded)
    and [Upgrading from 0.9.0 to 0.9.1](install.md#upgrading-from-090-to-091).

!!! warning "0.8.1 fixes lock-ups under load in 0.8.0"
    On a large estate 0.8.0 could stop answering: the governance pages did not load, Save on an
    engine's configuration spun without end, and the console and PostgreSQL used most of the
    CPU. 0.8.1 fixes the cause (a first projection pass quadratic in the people, and saves
    waiting on it until every database connection was taken) and bounds every wait in the
    console: a request that cannot get the audit log's lock, a person's or an engine's row, or a
    database connection in time answers `503` "busy", to try again. Saving a configuration
    starts a full sync only when the rules compute something different, and a full sync or a
    reconciliation answers the console between its pages. The **Users** page is paged and
    searched. See [Upgrading from 0.8.0 to 0.8.1](install.md#upgrading-from-080-to-081).

!!! tip "New in 0.8.0: governance reviewed and reworked"
    A review of the governance layer fixed about 130 defects. The most serious: a revocation of
    access revoked once before is no longer dropped; the leaver rule no longer undoes an
    emergency termination; nobody approves their own request after a team hand-over; a blocking
    separation-of-duties policy can no longer be bypassed by splitting the conflict across
    requests or dates; and removing an engine no longer erases its governance records without
    saying so. The governance pages were reworked: a section navigation, one set of status
    words and colours, a setup checklist, a page for each person, an entitlement's workflow and
    limits in the Catalog, and settings that needed the API. The engine changes in one way: it
    answers every removal of a grant. See [Governance](governance.md), and read
    [Upgrading from 0.7.1 to 0.8.0](install.md#upgrading-from-071-to-080) first: the console's
    schema goes from 52 to 58, and a rollback loses what was done in the console since.

!!! tip "New in 0.7.0: identity governance"
    The console gains a governance layer, made to replace an IdentityIQ deployment: who holds
    what in each target (the entitlement catalog), access requests with approval workflows,
    certification campaigns, separation-of-duties and rule policies, roles, joiner, mover and
    leaver rules, manual systems with tickets, risk scores and reports, delegated
    administration, and an import from IdentityIQ. What it decides reaches the targets as
    **grants** the engine enforces, and ends on time, while the console is down. The engine also
    writes to new targets (SQL tables, REST services, Oracle and Db2 tables through the JDBC
    bridge, connectors written with the SDK), and resets forgotten passwords and unlocks
    accounts. Governance is in a new license pack, **Governance**. Not yet run against a real
    Active Directory, Entra tenant, hosted SCIM application, ServiceNow or Jira (the tests exist
    and skip without credentials); its threat model is not signed off and no penetration test
    has been done. See [Governance](governance.md), and read
    [Upgrading from 0.6.1 to 0.7.0](install.md#upgrading-from-061-to-070) first: the console's
    schema goes from 33 to 52, and a rollback loses what governance recorded since.

!!! tip "New in 0.6.0: synchronising across an air gap"
    A new connector type, `dsml`, moves identities between networks that are not connected,
    through DSML v2 files in a directory or on an SFTP server. On the connected side the changes
    the engine exports are gathered into a file of LDAP changes every 15 minutes, with a
    checksum, for whatever carries files across (a data diode, a transfer appliance, removable
    media); on the far side the files are read in the order they were written, held back when one
    is missing, and published to the directories there. Snapshots put the far side right after a
    lost file. Tested end to end in CI over SFTP to OpenLDAP, but not yet with a commercial data
    diode or DSML gateway. See [Air-gapped synchronisation](air-gap.md) and
    [DSML files](connectors.md#dsml-files-air-gap).

!!! warning "0.5.5 fixes three critical issues in 0.5.4"
    An in-depth review of the engine, the console and the packaging found 3 critical, 34 high, 73
    medium and 45 low issues, most fixed in 0.5.5: a gone entity's exported record could delete the
    live entry another entity had taken over; an answer from a SCIM provider or Microsoft Graph
    that could not be read whole was taken for an empty list, removing members and creating
    resources twice; and a password agent's submission could undo a revocation made while it ran.
    0.5.5 also changes behaviour (safety gates count disables, errors keep state, CSV files with no
    rows delete nothing, control commands are refused while the engine is busy) and the console's
    database schema (30 to 33). Read
    [Upgrading from 0.5.4 to 0.6.1](install.md#upgrading-from-054-to-061) first. 0.6.1 fixes an
    installer that could stop without saying why on a first install.

!!! tip "New in 0.5.2 and 0.5.4"
    Faster joins (0.5.2): a source's first read recomputes entities in batches on every core,
    join rules start from their rarest condition, and records waiting for review are not
    evaluated again when nothing they found changed. Computed `memberOf` (0.5.4): a person's
    groups from the groups that name them, tested end to end and cheap on large groups; see
    [Computing memberOf from groups](rules.md#computing-memberof-from-groups). Upgrading is in
    [Upgrading from 0.5.1 or 0.5.2 to 0.5.4](install.md#upgrading-from-051-or-052-to-054).

!!! warning "0.5.1 fixes data loss and exposure in 0.5.0"
    A full review of 0.5.0 found three critical issues, fixed in 0.5.1: a stream's checkpoint could
    be saved before the changes it covered (losing them); the Entra ID source emptied a group when
    its members could not be read; and the console showed the engine's environment secrets in the
    running configuration to every reader ([Security](security.md#authorization)). Upgrade from 0.5.0, and read the
    [upgrade notes](install.md#upgrading-from-050-to-051) first: 0.5.1 refuses some configurations
    and access that 0.5.0 allowed. Going back is in
    [Rolling back 0.5.1 to 0.5.0](install.md#rolling-back-051-to-050).

!!! note "New in 0.5.0, and what is still unproven"
    0.5.0 adds a license check ([Licensing](licensing.md)), [SAML 2.0](single-sign-on.md#saml-20) and
    [X.509 (CAC/PIV)](single-sign-on.md#certificate-sign-in-cacpiv) sign-in, roles scoped to an
    environment or an engine, [access tiers](security.md#access-tiers) on the engine's control API
    and signed configurations, [password capture](password-sync.md#capturing-changes-in-the-directories)
    on OpenLDAP and 389 Directory Server, secrets from
    Vault, AWS or Azure, a REST/OData source with Workday, SuccessFactors and UKG Pro presets,
    custom functions in WebAssembly, reports of target entries nobody manages, and a WCAG 2.1
    self-audit with a draft VPAT. **Upgrading from 0.4.1 changes behaviour**: read the
    [upgrade notes](install.md#upgrading-from-041-to-050) first.

    Much of 0.5.0 was tested against stand-ins only: the HR services, Vault, AWS and Azure, the
    Entra ID certificate and workload-identity sign-in, and the Kubernetes Lease were run against
    fakes; SAML only against Keycloak; X.509 only with test PKIs, not a real CAC or PIV card. The
    Windows password filter is compile-checked only, the password-sync threat model is a draft,
    and no penetration test has been done. The pages below say what was tested where it matters.

## Key features

| Area | What syncd does |
|---|---|
| **Sources** | PostgreSQL, MySQL and MariaDB, Microsoft SQL Server (from 0.9.3 also with Windows authentication, Kerberos), MongoDB, CSV and flat files, OpenLDAP and other LDAP directories, Active Directory, Entra ID, REST and OData services with presets for Workday, SAP SuccessFactors and UKG Pro, plus Oracle, Db2 and other databases through a Debezium Server sidecar or the JDBC bridge. See [Connectors](connectors.md). |
| **Targets** | OpenLDAP, 389 Directory Server / Red Hat Directory Server, Ping / UnboundID and other LDAP directories, Active Directory (with Exchange addresses, account control, home paths, UPN and `sAMAccountName` helpers), Entra ID through Microsoft Graph (users, groups, licences, app roles), and SaaS applications through SCIM 2.0. From 0.7.0 also the tables of PostgreSQL, MySQL and MariaDB, SQL Server, and Oracle, Db2 and other databases through the JDBC bridge ([SQL tables as targets](connectors.md#sql-tables-as-targets)), JSON REST services ([REST services as targets](connectors.md#rest-services-as-targets)), and connectors written with the [connector SDK](connector-sdk.md). |
| **Air gaps** | Since 0.6.0, DSML v2 files carry the changes across a gap between networks: written on the connected side in order, numbered and checksummed, read on the far side in order with gaps held and snapshots to resynchronise, in a directory or over SFTP with pinned host keys. From 0.11.0 the files can travel as [signed packages](air-gap.md#signed-packages). See [Air-gapped synchronisation](air-gap.md). |
| **Full reads and live streams** | Each source object is read in full on a schedule (scrape), read incrementally (delta), or streamed from the source's change log: PostgreSQL logical replication, the MySQL binlog, SQL Server change data capture or change tracking, MongoDB change streams, LDAP syncrepl or a changelog, Active Directory DirSync, Entra ID delta queries. A stream resumes from its checkpoint after a restart. |
| **Correlation and merge** | Join rules link the records from each source that describe one entity. Attribute precedence decides which source wins for each attribute, and the console's correlation review shows the links and the records left unjoined. From 0.9.0, a [master user record](master-user-record.md): identifiers looked up in a registry's SQL Server stored procedures, why each waiting record waits, an identity ledger per lifetime identifier, survivorship strategies per attribute with each value's provenance, four-eyes decisions, tickets for the records that wait, and a first-load dry run; from 0.9.1 a registry can be added to sources already loaded, with a rehearsal first; from 0.9.3 a view's correlation can be rebuilt from scratch after its join rules or resolvers changed; from 0.11.0 [syncd's own registry](master-user-record.md#own-registry) can issue the identifiers, and a [workbench](master-user-record.md#correlation-workbench) shows what a field would do as a join key. |
| **Relationships** | From 0.11.0: a person's affiliations, each with its own dates, source of authority and account. When one ends, the access the others justify stays. See [Relationships](relationships.md). |
| **Computed attributes** | Rules written in CEL, compiled to native code, with a function library, multi-step transforms, lookup tables, cross-entity references and computed groups. Effective dates, versioned rule packages shared between configurations, custom functions in WebAssembly, and data-quality checks. Each rule carries its own test cases, golden-file tests cover whole publications, and a configuration whose tests fail cannot be published. See [Computed attributes and rules](rules.md). |
| **Publishing** | Publications write a view's entities to a target: DN templates, attribute mapping, renames and moves (including entries someone else moved or renamed in the target, found again by its own id), group membership with referential integrity, a staged leaver policy (disable, strip groups, move, delete, each after its own delay) with rehires restored, group lifecycle (manual members, owners, expiry), drift detection, reconciliation and write-back of changes made in the target, and from 0.9.2 a push that writes a publication's entries again to a target that lost its data. Target profiles for Active Directory, OpenLDAP, 389 Directory Server / Red Hat Directory Server and Ping / UnboundID. |
| **Passwords** | Initial passwords set as accounts are created (on Active Directory with `unicodePwd`), people changing their own password on the console's self-service page, and password changes captured on OpenLDAP and 389 Directory Server by the `syncd-capture` agent and delivered to every linked target, encrypted end to end, with the engine's keys sealed at rest and rotated on demand. From 0.7.0 a forgotten password is reset, and a locked account unlocked, after a fresh single sign-on or with a link the person's manager sends; from 0.10.0 only for a console account an administrator has confirmed as the person's directory login. See [Password synchronisation](password-sync.md). |
| **Governance** | From 0.7.0: the entitlement catalog (accounts, groups and members read from each target, linked to people), assignments, access requests with approval workflows, certification campaigns, separation-of-duties and rule policies, roles with versions a second person approves, joiner, mover and leaver rules, manual systems with CSV imports and tickets (ServiceNow, Jira, a webhook), access history, risk scores and ten reports, delegated administration, a read-only SCIM interface, governance webhooks, and an import from IdentityIQ. Assignments reach the targets as grants the engine enforces and reports back. See [Governance](governance.md). |
| **Change safety** | Per publication: change windows, deletion, modification and add thresholds, canary publishing, and a report mode that writes nothing. Changes that wait are held and re-planned, never replayed. From 0.11.0 [unusual changes](change-safety.md#holding-unusual-changes) can be reported or held for a decision. See [Change safety and lifecycle](change-safety.md). |
| **Safe configuration changes** | Every configuration is a version: compiled by the engine as you type, compared with any other version or with what the engine runs, previewed on sample records, simulated against a copy of the engine's store to show what each target would receive, optionally approved by a second person (four eyes), then published, optionally only with a change ticket or a change-management system's approval. Configuration as code: semantic diff, environments, Git sync and promotion between environments. A configuration that does not start rolls back by itself. See [Configuration as code](config-as-code.md). |
| **Assistant** | From 0.12.0, optional and off by default: explains configurations and governance's records, simulates a change and prepares it for a person to save, through a model provider you choose. See [Assistant](assistant.md). |
| **Looking first, looking back** | From 0.11.0: a [read-only assessment](assessment.md) of accounts nobody accounts for, privilege without a reason and leavers' enabled accounts, and, where recording is on, a [replay](replay.md) of a past interval and an explanation of one person's state at a past time. |
| **Evidence** | Reconciliation reports (CSV, Excel, PDF, scheduled by e-mail or to a share), one person's lineage (JSON, PDF), [target entries no publication manages and privileged-group members syncd does not account for](reports-and-data-quality.md#unmanaged-entries-and-unaccounted-privileged-members), history retention, and the ENS audit trail with Splunk, syslog and file outputs. See [Reports, lineage and data quality](reports-and-data-quality.md) and [Audit logging](../audit-logging.md). |
| **Licensing** | Managed identities and packs, in a signed file from the ENS licensing portal, checked offline. Running sync never stops because of a license: only publishing configuration changes can be blocked, after warnings and a grace period. See [Licensing](licensing.md). |
| **Operations** | Live status of every source and publication, the engine's CPU and memory, entities held back by a failing rule (quarantine), a dead-letter queue for failed exports with retry and discard (from 0.9.3 also in bulk), threshold approvals, Prometheus metrics with shipped alert rules, signed webhooks (JSON, Slack, Teams, PagerDuty), scoped API tokens, off-host and scheduled backups to a directory or S3, a support bundle, and a command line (`syncd`, `syncdctl`) for everything the console does. |
| **Object explorer** | Search a view, then see an entity's source records, merged attributes and where each value came from, and what each target received. Sensitive attributes are hidden unless a permitted role reveals them, and every look is audited. |
| **Console security** | Local accounts, OpenID Connect and SAML 2.0 single sign-on and X.509 client certificates (CAC/PIV), with roles from the provider's groups; five roles, each held on everything, one environment or named engines, and from 0.7.0 two governance roles; a notice-and-consent banner, session, lockout and password policies, break-glass local sign-in, the ENS hash-chained audit trail, classification banners, and an optional FIPS 140-3 mode. On the engine, access tiers for the control API and configurations signed by the console. |
| **Installation** | One Linux host with systemd: an offline bundle, a `.deb`, or an `.rpm` (RHEL 8 and RHEL 9+ builds), also from signed apt and dnf repositories; `syncdctl` installs, upgrades with automatic rollback, sets up an active/passive pair, installs the license, renews certificates, backs up and restores. Or Kubernetes: container images and a Helm chart with production settings (single sign-on, HTTPS, NetworkPolicies, alert rules). Either way, two engines can run as an active/passive pair. |

## Architecture at a glance

```mermaid
flowchart LR
    subgraph Sources
        DB[(Databases<br/>PostgreSQL, MySQL,<br/>SQL Server, MongoDB)]
        LD[(LDAP directories)]
        AD[(Active Directory)]
        DBZ["Debezium Server<br/>or JDBC bridge<br/>(Oracle, Db2, ...)"]
        CSV[(CSV files)]
        ENS[(Entra ID)]
        IN[/DSML inbox<br/>from an air gap/]
    end

    subgraph Host["syncd host (systemd) or Kubernetes"]
        E["syncd engine<br/>Rust, RocksDB store<br/>(optional standby)"]
        C["syncd-console<br/>Rust (Axum) + React UI<br/>127.0.0.1:8080"]
        N[HTTPS<br/>console's own, or nginx]
    end

    PG[(PostgreSQL<br/>console database)]
    T[(Targets<br/>LDAP, Active Directory,<br/>Entra ID, SCIM apps,<br/>SQL tables, REST services)]
    OUT[/DSML outbox<br/>to an air gap/]
    P[Prometheus]
    W[SIEM, chat,<br/>paging, S3]
    B[Browser]

    DB -->|scrape / CDC| E
    LD -->|scrape / syncrepl / changelog| E
    AD -->|scrape / DirSync| E
    DBZ --> E
    CSV -->|inbox| E
    ENS -->|Graph delta| E
    E -->|LDAP, Graph, SCIM, SQL, REST writes| T
    IN -->|files in order| E
    E -->|DSML files| OUT
    C -->|"gRPC control API, mTLS:<br/>configurations, grants"| E
    C --> PG
    B -->|HTTPS| N --> C
    P -->|/metrics| E
    C -->|audit, webhooks| W
    E -->|backups| W
```

- **The engine** pulls or streams each source into a staging area, links records into entities,
  merges and computes their attributes, plans the changes each target needs and writes them.
  Its state (staged records, entities, links, what each target received, checkpoints and
  history) lives in an embedded RocksDB store under `/var/lib/syncd/engine`. There is no
  external broker or database on the engine side.
- **The console** keeps its accounts, configuration versions, settings and audit log in
  PostgreSQL, and talks to each registered engine over the engine's gRPC control API with
  mutual TLS.
- **HTTPS** for users on other machines: the console serves it itself with a certificate
  (`CONSOLE_TLS_CERT`, `CONSOLE_TLS_KEY`), or nginx goes in front (the release ships its
  configuration). On Kubernetes, an Ingress.

[Architecture](architecture.md) describes the components in detail.

## Tech stack

| Layer | Technology |
|---|---|
| Engine | Rust (2024 edition), Tokio, an embedded RocksDB store, rules in CEL syntax compiled to native closures, custom functions in WebAssembly run by the wasmi interpreter, `ldap3` with DirSync and syncrepl controls, its own `pgoutput`, DirSync and syncrepl decoders |
| Control API | gRPC (`tonic`), mutual TLS; Prometheus metrics over plain HTTP |
| Console server | Rust, Axum, PostgreSQL 13+ (`sqlx`), OpenAPI document generated from the code |
| Console UI | React 19, TypeScript, Vite, TanStack Router and Query, Tailwind CSS, Monaco editor |
| Cryptography | rustls with aws-lc-rs; the AWS-LC FIPS module in a FIPS build |
| JDBC bridge (optional) | Java 17+, run separately, with your databases' JDBC drivers |
| Delivery | Bundles for x86_64 and aarch64, each also as a FIPS bundle, `.deb` and `.rpm` packages (RHEL 8 and 9+) and, once releases are signed, apt and dnf repositories, the `syncd-capture` agent package for directory servers, CycloneDX SBOMs, and `SHA256SUMS` (GPG-signed once the release key is set); systemd units `syncd` and `syncd-console`. arm64 builds need the release workflow's arm64 runners, on by default. Container images `ghcr.io/winllc/syncd` and `ghcr.io/winllc/syncd-console` (amd64 and arm64, with `-fips` variants; distroless, Trivy-scanned, cosign-signed with SPDX attestations) and the Helm chart `oci://ghcr.io/winllc/charts/syncd`. Published on a release tag: the files to the ENS licensing portal's release bucket, the images and chart to `ghcr.io`. From 0.5.4 the GitHub release carries the same files. The GPG signature and the apt and dnf repositories need the release key, which every release published so far (0.5.0 to 0.11.0) was built without. 0.7.0's chart was not published (above) |

## Roles

An account holds one or more **role assignments**, each a role on everything, on one environment
(`operator@prod`) or on named engines (`designer@engine:hr-1`). Assignments add up, and an
engine outside every assignment does not exist for that account.

| Role | Can |
|---|---|
| **admin** | Everything, including users, engine registration, sign-in policy, configuration approval, banners, API tokens, webhooks, environments and Git sync |
| **designer** | What a viewer can, plus edit, check, preview, simulate, approve and publish configurations, run connector checks, and upload and approve custom-function modules |
| **operator** | What a viewer can, plus run and control engines: full syncs, reconciliations, drift checks, approving held changes, dead-letter retry and discard, group reviews, joins, unjoins and accepted suggestions in correlation review, and scheduled reports |
| **viewer** | Read engines, status, configurations, environment names and the object explorer |
| **auditor** | What a viewer can, plus the audit log, the lists of API tokens and webhooks with their delivery logs, and environment values |
| **governance_admin** | From 0.7.0: governance (the catalog, assignments, campaigns, policies, roles), on every person or, held as `governance_admin@governance:<scope>`, on part of them; no engine and no configuration |
| **participant** | From 0.7.0: their own access, requests, approvals and review tasks (`/my`), and nothing else |

A role does not include another: a designer cannot run engines, and an operator cannot publish,
unless the account holds both roles. Accounts, settings, webhooks, Git sync, engine registration
and the audit trail as a whole stay global. The [Admin guide](admin-guide.md) gives each role's
exact permissions.

## Documentation map

| Page | Audience | Contents |
|---|---|---|
| [Install guide](install.md) | Whoever deploys it | Requirements, the bundle and packages, the Helm chart, HTTPS for the console, first sign-in, upgrade, rollback |
| [Configuration guide](configuration.md) | Designers, whoever deploys it | The engine's YAML configuration, secrets, and every console environment variable |
| [Operator guide](operator-guide.md) | Whoever keeps it running | Services, health, logs, the `syncd` and `syncdctl` commands, backups, monitoring, certificates |
| [Admin guide](admin-guide.md) | Console administrators | Users and roles, local and break-glass sign-in, configuration approval, the pre-publish hook, API tokens, webhooks, environments, Git sync, banners, engines, the audit log |
| [User guide](user-guide.md) | Designers and operators, everyone who uses My access | Every console screen: engines, the configuration editor, the Computed Attribute Studio, the object explorer, and the self-service pages under My access |
| [Connectors](connectors.md) | Designers | Each source and target type, what it needs on the other side, and its settings |
| [Computed attributes and rules](rules.md) | Designers | The rule language, the function library, transforms, lookups, references, computing memberOf from groups, effective dates, rule packages, test cases |
| [Master user record](master-user-record.md) | Designers, operators | From 0.9.0: registry resolvers, waiting reasons, the identity ledger, survivorship and provenance, four-eyes decisions and tickets, ID checks, duplicates, hashed keys, the first-load dry run and the go-live checklist; from 0.9.1: adding a registry to sources already loaded, the rehearsal, `syncd resolver ask` and `syncd correlation explain`; from 0.9.3: rebuilding a view's correlation; from 0.11.0: syncd's own registry, stewards, the correlation workbench |
| [Relationships](relationships.md) | Designers, governance administrators | From 0.11.0: affiliations with their own dates and accounts, and what happens when one ends |
| [Password synchronisation](password-sync.md) | Designers, security reviewers | Initial passwords, self-service changes, capture on directory servers, password agents, key rotation, delivery |
| [Governance](governance.md) | Governance administrators, designers | From 0.7.0: grants, the entitlement catalog, certifications, requests, roles, policies, lifecycle, manual systems, reports, delegated administration; from 0.8.0 the setup checklist, people's pages, identity source changes and removing an engine |
| [Service-desk integration](service-desk.md) | Integrators | From 0.7.0: access requests taken by a service-desk tool and handed to syncd |
| [Migrating from IdentityIQ](migrating-from-iiq.md) | Whoever moves from IdentityIQ | From 0.7.0: the import, its report and a parallel run |
| [Migrating from Microsoft Identity Manager](migrating-from-mim.md) | Whoever moves from MIM | From 0.11.0: the inventory, the draft in report mode, the parity comparison and the cutover |
| [Connector SDK](connector-sdk.md) | Integrators | From 0.7.0: writing a connector for a system syncd has none for |
| [Change safety and lifecycle](change-safety.md) | Designers, operators | Change windows, thresholds, canaries, report mode, held changes, timers, leaver stages, group lifecycle |
| [Read-only assessment](assessment.md) | Evaluators, auditors, operators | From 0.11.0: what it finds, configuring and running it, its reports |
| [Replaying and explaining the past](replay.md) | Operators, auditors | From 0.11.0: recording, `syncd replay`, the Explain page |
| [Assistant](assistant.md) | Console administrators, designers, governance administrators | From 0.12.0: turning it on, what is sent and what never is, limits, what it can and cannot do |
| [Configuration as code](config-as-code.md) | Designers, platform teams | Semantic diff, environments, Git sync, promotion, golden-file tests in CI |
| [Reports, lineage and data quality](reports-and-data-quality.md) | Operators, auditors | Reconciliation and scheduled reports, lineage export, history retention, data-quality checks, correlation suggestions |
| [Single sign-on](single-sign-on.md) | Whoever deploys it, security reviewers | OpenID Connect, SAML 2.0 and X.509 (CAC/PIV) sign-in, and role mapping |
| [Licensing](licensing.md) | Whoever deploys it, buyers | Getting and installing a license, the states, managed identities, packs |
| [API reference](api-reference.md) | Integrators | API tokens, the console's REST API, the audit pull API, the engine's gRPC control API, metrics |
| [Webhooks](webhooks.md) | Integrators | Events, formats, signatures, delivery and retries |
| [Architecture](architecture.md) | Engineers | The pipeline, the store, the console, the control API |
| [Security](security.md) | Security reviewers | Authentication, sessions, roles, secrets, mTLS, sensitive attributes, the audit log, hardening |
| [FIPS 140-3 and DISA STIG](fips-and-stig.md) | Security reviewers | The FIPS build and mode, and the settings a STIG deployment needs |
| [Accessibility](accessibility.md) | Buyers, accessibility reviewers | What the console does for accessibility, the WCAG 2.1 self-audit and draft VPAT, and what is not yet checked |
| [Sizing, availability and recovery](availability-and-sizing.md) | Whoever deploys it | Memory, disk and CPU, high availability, backups, disaster recovery, rollback |
| [Troubleshooting](troubleshooting.md) | Whoever keeps it running | Symptom → cause → fix |
