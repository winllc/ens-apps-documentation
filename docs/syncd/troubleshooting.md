# Troubleshooting

Symptoms, likely causes and fixes, for syncd 0.7.0 (tag `v0.7.0`, commit `6de2fa1`) and the
releases after it, up to 0.8.1 (tag `v0.8.1`, commit `f102341`), 0.9.0 (tag `v0.9.0`, commit
`4a9a6ab`), 0.9.1 (tag `v0.9.1`, commit `7919791`), 0.9.2 (tag `v0.9.2`, commit `fb61cab`),
0.9.3 (tag `v0.9.3`, commit `5379f8b`), 0.9.4 (tag `v0.9.4`, commit `d124a62`), 0.10.0 (tag
`v0.10.0`, commit `987581d`), 0.10.2 (tag `v0.10.2`, commit `021e3bd`), 0.11.0 (tag `v0.11.0`,
commit `feca3d6`, the latest release published) and 0.12.0 (commit `aab2c74`, not yet tagged or
published at the time of writing, 26 December 2026), each noted where it changes something; the
entries of 0.9.1 and later are marked with their release. Start with
`sudo syncd status`, `sudo syncdctl status` and the journal (`journalctl -u syncd -u syncd-console
-e`). Commands, metrics and alert rules are in the [Operator guide](operator-guide.md); settings
are in [Configuration](configuration.md); the license is in [Licensing](licensing.md). The source
repository's `docs/RUNBOOK.md` has the same entries for each alert, and the support bundle
(`sudo syncdctl support-bundle`) collects what support needs (see
[Support bundle](operator-guide.md#support-bundle)).

!!! tip "Just upgraded from 0.8.0?"
    0.8.1 bounds every wait in the console: a request that cannot get the audit log's lock, a
    person's or an engine's row, or a database connection in time answers `503` "busy", to try
    again ([The console and its engines](#the-console-and-its-engines)). Saving a configuration
    starts a full sync only when the rules compute something different, a full sync or a
    reconciliation answers the console between its pages, a source that sends no row for 10
    minutes fails, and `syncd status` can be up to a second late
    ([The engine at work](#the-engine-at-work)). If you turned `enable_nestloop` off on the
    console's database to get 0.8.0 past its first projection pass, reset it. The full list is in
    [Upgrading from 0.8.0 to 0.8.1](install.md#upgrading-from-080-to-081).

!!! tip "Upgrading to 0.9.0?"
    0.9.0 adds the [master user record](master-user-record.md); its symptoms are in
    [The master user record](#the-master-user-record). It also changes two answers of the console
    (an engine's `FAILED_PRECONDITION` is `409`, a database deadlock `503`), wakes fewer waiting
    records, and refuses correlation decisions an engine before 0.9.0 would ignore. Once a view
    uses `most_recent`, 0.8.1 cannot read the store: roll back with the store's backup (see
    [Rolling back 0.9.0 to 0.8.1](install.md#rolling-back-090-to-081)).

!!! tip "Upgrading to 0.9.1?"
    0.9.1 fixes faults of 0.9.0's master user record: a registry added to sources already loaded
    asked about nothing, two entities of one person stayed two, and entries were deprovisioned
    before the registry had answered ([The master user record](#the-master-user-record)). Its
    first start looks through the staged records of every source with a `resolve`, and may ask
    the registry about many of them: rehearse it with `syncd dry-run existing`. From its second
    start on, a restart with an edited `engine.yaml` may run a full sync
    ([The engine at work](#the-engine-at-work)). The full list is in
    [Upgrading from 0.9.0 to 0.9.1](install.md#upgrading-from-090-to-091).

!!! tip "Upgrading to 0.9.2, 0.9.3 or 0.9.4?"
    **0.9.2**'s `syncd validate` refuses two things 0.9.1 accepted: connector, view, publication
    and computed group names that are empty or hold `/` or NUL, and an Active Directory
    publication that sets passwords over a plain-LDAP URL, failover URLs included, without
    `starttls` ([Installation and upgrade](#installation-and-upgrade)). It also answers a
    Debezium delete whose row has no anchor with an error rather than skipping it, ends a REST
    read with page numbers that saw records move between its pages without deleting anything,
    and has the SQL target write binary columns as bytes and refuse a value that is not text for
    a text column. **0.9.3** needs the system's Kerberos library (`libgssapi-krb5-2`,
    `krb5-libs`) on a host installed from the bundle, carries the thresholds' count across a
    restart, and does not keep an approval across one
    ([Held changes and change safety](#held-changes-and-change-safety)). **0.9.4** has a MySQL or
    SQL Server stream read again when its table changes shape, refuses a reload that changes the
    Kerberos keytab, and ends a `syncd quality --list` cut short with `--after`
    ([The engine at work](#the-engine-at-work)). The store's format (2) and the console's schema
    (62) do not change. See [Upgrading from 0.9.1 to 0.9.2](install.md#upgrading-from-091-to-092),
    [Upgrading from 0.9.2 to 0.9.3](install.md#upgrading-from-092-to-093) and
    [Upgrading from 0.9.3 to 0.9.4](install.md#upgrading-from-093-to-094).

!!! tip "Upgrading to 0.10.0?"
    0.10.0's `syncd validate` refuses two streamed PostgreSQL objects that name one replication
    slot on one database ([Installation and upgrade](#installation-and-upgrade)). Single sign-on
    refuses a token without the username claim (no fallback to an unverified `email` or to `sub`)
    and a sign-in whose name changed, and **My password** needs an administrator's confirmation
    of each account ([Signing in](#signing-in), [Passwords](#passwords)). The console bounds
    password checks, connections, slow clients and database statements, which can answer `503`
    where a request waited before ([The console and its engines](#the-console-and-its-engines)).
    On Kubernetes the engine requests 4Gi of memory and may stay pending
    ([Kubernetes](#kubernetes)). New alerts watch the run loop, the disk and the store
    ([The engine at work](#the-engine-at-work)). Going back to 0.9.4 takes the upgrade's backup:
    0.9.4 cannot read some history entries 0.10.0 writes. See
    [Upgrading from 0.9.4 to 0.10.0](install.md#upgrading-from-094-to-0100).

!!! tip "Upgrading to 0.10.2 or 0.11.0?"
    **0.10.2** keeps the deletes a threshold holds on a streaming source held across a restart,
    where 0.10.0 and 0.10.1 forgot them. **0.11.0** holds a full read that finds more than half of
    an object's records gone, also on a source without a `deletion_threshold`
    ([The engine at work](#the-engine-at-work)); refuses `syncd simulate` to a certificate listed
    under `read` ([The command line](#the-command-line)); starts `syncd status` with the engine's
    health; stops the engine when the outcome of a write could not be recorded; and lists the
    Debezium sources that must send their data again after a takeover or a restore
    ([High availability](#high-availability)). See
    [Upgrading from 0.10.0 to 0.10.2](install.md#upgrading-from-0100-to-0102) and
    [Upgrading from 0.10.2 to 0.11.0](install.md#upgrading-from-0102-to-0110).

!!! tip "Upgrading to 0.12.0?"
    0.12.0 writes nothing to any target while a source that was never read makes its first full
    read, and refuses the commands that would write meanwhile
    ([The engine at work](#the-engine-at-work)). `syncdctl` waits up to 10 minutes for the new
    release, and a background task of the console that does not work no longer rolls an upgrade back
    ([Installation and upgrade](#installation-and-upgrade)). New alerts fire where nothing did:
    `SyncdNeedsOperator` for a state the engine will not leave by itself, `SyncdEngineMissing` for a
    Prometheus that scrapes no engine, and `SyncdChangesNeedApproval` also for changes held as
    unusual. Some answers of REST, SCIM and Entra ID services that passed as success are errors
    now, so dead letters may appear that were hidden before. See
    [Upgrading from 0.11.0 to 0.12.0](install.md#upgrading-from-0110-to-0120).

!!! tip "Just upgraded from 0.4.1?"
    Most surprises after the upgrade are on purpose: role maps that now add up
    ([Signing in](#signing-in)), `syncd apply-config` refused on a newly installed host
    ([The command line](#the-command-line)), clear-text password delivery refused at validation
    ([Installation and upgrade](#installation-and-upgrade)), capture agents that need `--source`
    or a bind, initial passwords that end in the dead-letter queue ([Passwords](#passwords)),
    a `TRUNCATE` that now deletes ([The engine at work](#the-engine-at-work)), and the 30-day
    evaluation that ends in a publishing block about 60 days after the upgrade
    ([The license](#the-license)).

!!! tip "Just upgraded from 0.5.0?"
    Several 0.5.1 fixes close a gap by refusing something 0.5.0 allowed: configurations that no
    longer validate ([Installation and upgrade](#installation-and-upgrade)), backups and HA
    snapshots of an engine that holds password keys refused to the command line's certificate
    or to a passive engine not listed under `api.access.passwords`
    ([Backups and restore](#backups-and-restore), [High availability](#high-availability)), a
    loopback listener with `api.local_reveal` alone ([The command line](#the-command-line)),
    cross-site changes and idle single sign-on accounts' API tokens in the console
    ([Signing in](#signing-in)), and an engine managed by a console without a license judged by
    its own evaluation period again ([The license](#the-license)). `syncd restore` must run as the
    engine's user. The full list is in
    [Upgrading from 0.5.0 to 0.5.1](install.md#upgrading-from-050-to-051).

!!! tip "Just upgraded from 0.5.1 or 0.5.2?"
    0.5.4 refuses nothing new. A value a rule makes of several related entities may change once,
    as they now come in the order of their ids; from 0.5.1, of two records waiting for the same
    entity the first in order of source and record joins it, and the `ambiguous` count grows more
    slowly. `syncd validate` may print two new warnings, each about a rule that reads nothing
    today ([The engine at work](#the-engine-at-work)). The full list is in
    [Upgrading from 0.5.1 or 0.5.2 to 0.5.4](install.md#upgrading-from-051-or-052-to-054).

!!! tip "Just upgraded from 0.5.4?"
    0.5.5 changes some things on purpose: control commands are refused while the engine exports
    after its initial load, releases held changes, writes back after an outage or delivers queued
    passwords, and a CSV file with a header and no rows deletes nothing
    ([The engine at work](#the-engine-at-work)); the console's `/healthz` answers 503 while a
    background task cannot work, which `syncdctl`'s health check sees too
    ([Installation and upgrade](#installation-and-upgrade)); a one-time password an administrator
    issued is refused after 7 days, and a password reset revokes the account's API tokens
    ([Signing in](#signing-in)); reserved addresses are refused for webhooks
    ([Webhooks, reports and Git sync](#webhooks-reports-and-git-sync)); and Debezium sources need
    an incremental snapshot after an HA takeover ([High availability](#high-availability)). 0.6.0
    adds the `dsml` connector ([DSML files across an air gap](#dsml-files-across-an-air-gap)), and
    0.6.1 fixes an install that stopped after `==> installing syncd`. The full list is in
    [Upgrading from 0.5.4 to 0.6.1](install.md#upgrading-from-054-to-061).

!!! tip "Just upgraded from 0.6.1?"
    0.7.0 adds governance, and changes a few things on purpose: the console's database is at
    schema 52, which 0.6.1's console refuses after a rollback without the database restored
    ([Installation and upgrade](#installation-and-upgrade)); the evaluation's `license:` line
    ends with `governance` ([The license](#the-license)); a password reset after single sign-on
    needs the provider's proof of a fresh sign-in, sessions from before the upgrade included, and
    the console's certificate needs `api.access.passwords` for it
    ([Passwords](#passwords)); a version that changes `passwords` is published by an admin only,
    scoped governance administrators get 404 and 403 outside their scope, list searches match
    from the start of a name, and campaigns start as **preparing**
    ([The console and its engines](#the-console-and-its-engines)); grants are sent again by
    themselves after a restore or a failover ([Backups and restore](#backups-and-restore),
    [High availability](#high-availability)). On Kubernetes, chart 0.7.0 is not published
    ([Kubernetes](#kubernetes)). The full list is in
    [Upgrading from 0.6.1 to 0.7.0](install.md#upgrading-from-061-to-070), and going back in
    [Rolling back once governance is in use](install.md#rolling-back-once-governance-is-in-use).

## Installation and upgrade

??? failure "`gpg: BAD signature`, `gpg: Can't check signature: No public key`, or `sha256sum: WARNING: ... computed checksum did NOT match`"
    New in 0.4.0, a signed release's `SHA256SUMS` is signed (`SHA256SUMS.asc`). `No public key`:
    import the syncd release key first (`gpg --import syncd-release.asc`), and check its
    fingerprint against the one you were given separately. `BAD signature`: `SHA256SUMS` is not
    the one that was signed; download both files again. A file whose checksum does not match is
    damaged or not the published one: download it again from the portal's **Downloads** page,
    and do not install it. A release without `SHA256SUMS.asc` was published without the signing
    key, as 0.5.0, 0.5.1, 0.5.4, 0.5.5, 0.6.0, 0.6.1 and 0.7.0 were: there is nothing to `gpg --verify`,
    and `sha256sum -c SHA256SUMS --ignore-missing` is the check. From 0.5.5 the release job
    refuses to publish an unsigned release unless the maintainers allow it
    (`ALLOW_UNSIGNED_RELEASE`), which they did for 0.5.5, 0.6.0, 0.6.1 and 0.7.0. The `.rpm`
    files are not signed either. The container images are verified another way: the 0.7.0 images,
    like 0.6.0's, are signed with cosign (see [Kubernetes](#kubernetes)). See
    [Verifying a release](install.md#verifying-a-release).

??? failure "`apt update` or `dnf` cannot reach `https://winllc.github.io/ldap-sync-merge-view` (404)"
    The signed apt and dnf repositories are not published yet: 0.5.0, 0.5.1, 0.5.4, 0.5.5, 0.6.0,
    0.6.1 and 0.7.0 were released without the signing key. Remove `/etc/apt/sources.list.d/syncd.sources` or
    `/etc/yum.repos.d/syncd.repo`, and install or upgrade from the `.deb` or `.rpm` downloaded
    from the portal's **Downloads** page. See
    [From the package repositories](install.md#from-the-package-repositories).

??? failure "`choose the console database: --local-database, or --database-url-file FILE (a file holding its postgres://... URL)`"
    `syncdctl install` needs to know where the console's database is. Pass `--local-database` to
    create it on this host's PostgreSQL, or `--database-url-file` with a file whose first line is
    the URL of a database you created (`--database-url URL` takes the URL itself, for one without
    a password: the command line is readable by every account on the host). Before 0.5.5 the
    message ended `or --database-url postgres://...`. `<file> is empty: the URL goes on its first
    line` and `cannot read <file>` are about that file. See
    [Installation](install.md#the-consoles-database).

??? failure "`cannot reach PostgreSQL as postgres on /var/run/postgresql (port 5432); is the server running?`"
    `--local-database` runs `psql` as the `postgres` account through the local socket. Start the
    PostgreSQL server (and on a fresh RHEL host, initialise it first), or point `SYNCD_PG_SOCKET`
    and `SYNCD_PG_PORT` at the right socket directory and port. `psql is required` means the
    PostgreSQL server or client is not installed at all. On RHEL 8, enable a PostgreSQL newer than
    the default 10 first (`dnf module enable postgresql:16`).

??? failure "`--fips needs a FIPS build of syncd`"
    The release you ran is not a FIPS build (it has no `FIPS` file, and no `-fips` in its name).
    Use the FIPS bundle, `syncd-<version>-linux-x86_64-fips.tar.gz` (or, from 0.5.0,
    `syncd-<version>-linux-aarch64-fips.tar.gz`; there are no FIPS packages). See [FIPS 140-3 and DISA STIG](fips-and-stig.md).

??? failure "`syncd <version> is installed already; to upgrade: syncdctl upgrade <release>`"
    `/etc/syncd/console.env` exists, so this host already has syncd. Upgrade it, or, to start
    again from nothing, `syncdctl uninstall --purge` first (it removes the configuration and the
    engine store, not the console's database). From 0.5.5 an installation that did not finish is
    finished instead (next entries).

??? failure "The install stops after `==> installing syncd 0.6.0`, with nothing else; running it again says `syncd did not start`"
    0.6.0's installer, on a fresh host: `openssl` failed while it made the control API's
    certificates, and what it said went nowhere. The run stopped after writing `console.env`, but
    before the certificates and the systemd units (no `/etc/syncd/pki/ca.key` or `engine.key`, no
    `syncd.service`). 0.6.0's installer run again, or its `syncdctl register`, only starts the
    services, which cannot start without them. Upgrades were not affected, and 0.5.5's installer
    does the same.

    Fixed in 0.6.1. Run 0.6.1's installer (`sudo ./syncd-0.6.1-linux-x86_64/install.sh` from the
    bundle), or install the 0.6.1 package and run `sudo syncdctl register`. Either finishes the
    installation as 0.6.1, with the configuration the first run wrote: it issues the missing
    certificates, installs the units, starts syncd and registers the engine. If `openssl` fails
    again, what it said is shown, followed by `openssl could not make <what> (above)`: the
    control API's CA, the engine's certificate, the console's or the command line's. See
    [Finishing an installation](operator-guide.md#finishing-an-installation).

??? failure "`syncdctl status`: `install:   NOT FINISHED (the engine is not registered in the console): syncdctl register`"
    New in 0.5.5. The installation did not finish: it was made with `--no-start`, its first start
    failed (`syncd did not start; ... Once that is fixed, finish the installation with: syncdctl
    register`), the engine could not be registered in the console, or the run stopped earlier. The
    same is said by a package installed again (`the installation did not finish: syncdctl register
    finishes it`) and by `syncdctl upgrade` (`syncd <version> is installed already (--reinstall to
    install it again); its installation did not finish: syncdctl register finishes it`). Fix the
    cause the earlier run showed, then run `sudo syncdctl register`, or the installer again: from
    0.6.1 either issues the certificates that are missing and installs the units before it starts
    the services. The installer finishes with its own release, and the options given to it again
    are not used. `this installation is for FIPS mode: finish it with a FIPS build of syncd`: use
    the FIPS bundle. See [Finishing an installation](operator-guide.md#finishing-an-installation).

??? failure "`<dir> is damaged: files do not match MANIFEST.sha256`"
    The unpacked release differs from what was built: a damaged download or a changed file.
    Download it again and check it against `SHA256SUMS` before unpacking.

??? failure "`syncd did not start; see the log above`, or `the engine did not become healthy within 120s` (`within 600s` from 0.12.0)"
    `syncdctl` prints the last 25 lines of the failing service's journal. Common causes: the
    console cannot reach its database (wrong `CONSOLE_DATABASE_URL`, or PostgreSQL's
    `pg_hba.conf` refuses the account), a port already in use (7443, 8080, the metrics port), a
    secret the configuration names missing from `/etc/syncd/engine.env`, or a setting in
    `console.env` with a trailing comment (below). On a slow host or a large store, raise
    `SYNCD_HEALTH_TIMEOUT` (seconds). During an upgrade, the failure makes `syncdctl` roll back to
    the previous release and restore the backup by itself.

    From 0.12.0 `syncdctl` waits 10 minutes for a service that runs, because a new release migrates
    its data before it answers, and says after 30 seconds that it is `still waiting`. A service that
    stopped again is given up after 2 minutes, as before. `SYNCD_HEALTH_TIMEOUT` sets both: give
    more for a very large console database (`sudo SYNCD_HEALTH_TIMEOUT=3600 syncdctl upgrade
    <bundle>`, or the same variable before `apt` or `dnf`).

    `the console did not become healthy`, with the console running: from 0.5.5 to 0.11.0
    `syncdctl` asks the console's `/healthz`, which answers 503 while a background task keeps
    stopping or cannot work, so such a task rolled a good upgrade back. From 0.12.0 it asks only
    whether the console serves (`/livez`), and names the tasks in a warning instead (`the console
    serves, but not all of its background tasks work: ...`), before an upgrade and after it. In
    both, `curl -s http://127.0.0.1:8080/healthz` (or the console's own HTTPS address) names it,
    for example `webhook sender: its TLS configuration does not load: ...` for a
    `CONSOLE_WEBHOOKS_CA_FILE` that does not load: fix that setting in `console.env`.

    From 0.5.5 only the services that were running before are started again and checked: a console
    stopped on purpose stays stopped. An install's first start that fails ends `Once that is
    fixed, finish the installation with: syncdctl register`.

??? failure "`pg_dump is not installed: install the PostgreSQL client tools to back up the console database, or pass --skip-db-backup`"
    Upgrades and backups dump the console's database with `pg_dump`. Install the PostgreSQL client
    tools (`postgresql-client` on Debian and Ubuntu, `postgresql` on RHEL). Use `--skip-db-backup`
    only if you back up the database another way: without the dump, a rollback cannot restore it.
    On a package install the backup runs before the new files are unpacked, so the package
    upgrade fails here and nothing changes; from 0.5.1 the message ends `or set
    SYNCD_SKIP_DB_BACKUP=1 for the package manager (sudo SYNCD_SKIP_DB_BACKUP=1 apt-get install
    syncd, or the same with dnf)`. Upgrading a package from 0.5.0, 0.5.0's `syncdctl` takes that
    backup and honours `SYNCD_SKIP_DB_BACKUP=1` only when `pg_dump` is not installed at all.

??? failure "`pg_dump cannot back up the console database: ... (install the PostgreSQL client tools of the server's version, or pass --skip-db-backup)`"
    New in 0.5.1: an upgrade or a backup checks, before it stops anything, that `pg_dump` can dump
    the console's database. The usual cause is a `pg_dump` older than the server's major version
    (`aborting because of server version mismatch`): install the client tools of the server's
    version (on RHEL, the PostgreSQL module stream the server uses), or a server elsewhere that
    the account cannot reach. `--skip-db-backup` (for a package, `SYNCD_SKIP_DB_BACKUP=1`) leaves
    the database out. Nothing was stopped.

??? failure "A package upgrade: `the backup before the upgrade to <new> failed (above); syncd <old> was started again, and the package was not upgraded`"
    New in 0.5.1. The installed release's backup failed (the reason is above it: room, `pg_dump`,
    a copy that failed), so the package manager stopped before unpacking anything, and the
    services that were running were started again. Fix the cause, or leave the database out with
    `SYNCD_SKIP_DB_BACKUP=1`, and run the upgrade again.

??? failure "`not enough space in /var/lib/syncd/backups for a backup (... KiB needed: the engine store and the console's files, and room for the engine to go on writing; ... KiB free)`"
    An upgrade (and `syncdctl backup`) backs up the engine store and the console's files before it
    changes anything. From 0.5.5 the store's table files are hard-linked into the backup when it is
    on the store's file system, which is quick, but the backup keeps each one the engine later
    compacts away, so in time it takes as much room as the store: the check counts the store's
    whole size and the console's files, a tenth more, and 100 MiB (before 0.5.5, the copy and
    10 MiB). Free space, or remove old backups you have copied elsewhere.

??? failure "`the engine configuration is not valid for syncd <version>`"
    The new release's engine does not accept the running configuration. Nothing was stopped. Run
    the command it prints (`<release>/bin/syncd -c /etc/syncd/engine/engine.yaml validate`) to see
    why, fix the configuration (publish a fixed version from the console), and upgrade again.

    Upgrading to 0.10.0, which refuses what 0.9.4 let through: `connector <a>: object <o>:
    cdc.slot <slot> is also connector <b>'s object <p>'s, on the same database: each streamed
    object needs a replication slot of its own`. Two streamed PostgreSQL objects (of one
    connector or two) name the same `cdc.slot` on one database (the same host, in any case, port
    and database name). The second stream was refused while the first held the slot, or, taking
    turns, each resumed where the other had confirmed and skipped changes. Give each its own
    `cdc.slot` (a slot that does not exist is created).

    Upgrading to 0.9.2, which refuses what 0.9.1 let through:

    - `<what> "<name>": a name may not contain '/' or a NUL character (the store builds names
      into its keys, separated by '/')`, or `a <what> needs a name`: a connector, view,
      publication or computed group whose name is empty or holds `/` or NUL. Such names could
      share a key in the store (publication `hr` with group `x/admins`, and publication `hr/x`
      with group `admins`). Rename it before upgrading. A renamed publication is a new one to the
      engine, with nothing exported yet: have it
      [adopt](configuration.md#adopting-existing-entries-adopt) its entries so they are not added
      a second time;
    - `publication <p>: Active Directory takes passwords only over LDAPS or StartTLS; target <t>
      connects to ldap://... (a failover server) without starttls`: an Active Directory
      publication that sets passwords (`passwords.initial`, a password sync) whose target has a
      plain-LDAP URL among its failover URLs. 0.9.1 judged by the first URL only, so after a
      failover to such a server it sent passwords in clear. Give every URL `ldaps://`, or the
      connection `starttls: true`.

    Upgrading to 0.5.1, which refuses what 0.5.0 let through:

    - `... unique() is only allowed in computed attributes`: `unique()` in a publication
      attribute, a DN attribute or filter, a group filter or `owner_from`,
      `passwords.initial.from` or a correlation hint, where it claimed nothing. Move it into a
      computed attribute and use that;
    - `deletion_threshold needs a percent, a count or both`, or `deletion_threshold: percent must
      be between 0 and 100`, on a connector or a publication;
    - `duplicate ... name ...: attribute names ignore case, so it is the same as ...`: two computed
      attributes, two flows of one source, or two publication attributes whose names differ only
      in case;
    - `the expression nests too deeply: more than 200 levels ...` or `the expression is too large:
      more than 100000 parts once its package functions are expanded` (also an operator chain
      longer than 400 terms): split it into steps (`let`) or computed attributes;
    - a WASM module written into the YAML (`packages[].wasm.module`): upload it in the console's
      module store and have it approved instead.

    Upgrading to 0.4.0, the usual reason is `publication <p>: Active Directory takes passwords only
    over LDAPS or StartTLS; target <t> connects to ldap://... without starttls`: a `passwords`
    block on an Active Directory target over plain LDAP, which 0.3.0 refused only when it wrote a
    password. Give the target an `ldaps://` URL or `starttls: true`, publish, and upgrade again.

    Upgrading to 0.5.0, the usual reason is the same rule for every LDAP directory:
    `publication <p>: passwords would go to target <t> in the clear (ldap://... without
    starttls): use ldaps:// or starttls, or accept it with passwords: { allow_cleartext: true }`
    (or `passwords.self_service: people's passwords would go to <source> in the clear ...`). A
    configuration that delivers passwords, initial passwords or self-service changes to a
    directory on another host over `ldap://` without `starttls` no longer validates. Loopback
    addresses and `ldapi://` are exempt. Add TLS (from 0.5.0 an LDAP connector takes
    `connection.ca_file` for a private CA), or accept it knowingly with `allow_cleartext`, which
    `syncd status` then reports as `passwords: WARNING: sent in the CLEAR to ...`.

??? failure "`syncd needs libraries this host lacks: libgssapi_krb5.so.2; install libgssapi-krb5-2 (Debian, Ubuntu) or krb5-libs (RHEL, Rocky, Alma)`"
    From 0.9.3. The engine links the system's Kerberos library, for SQL Server's Windows
    authentication, whether a connection uses it or not. The `.deb` and `.rpm` depend on it and
    the container image carries it, but a host installed from the bundle may lack it, and
    `syncdctl install` and `syncdctl upgrade` refuse such a host before changing anything. Install
    the package it names (`sudo apt-get install libgssapi-krb5-2`, `sudo dnf install
    krb5-libs`) and run the upgrade again. A `syncd` binary started on a host without it fails
    at once with the dynamic loader's `error while loading shared libraries:
    libgssapi_krb5.so.2`.

??? failure "`<version> is older than the installed <version>`"
    `syncdctl upgrade` only moves forward. To go back, use `syncdctl rollback` or restore a backup;
    to install the same version again, `--reinstall`.

??? failure "`this host uses the syncd package: upgrade with the package manager`"
    The host was installed from a `.deb` or `.rpm`. Upgrade and remove it with `apt` or `dnf`.
    To roll back, install the previous package, then `syncdctl restore` the backup taken before
    the upgrade.

??? failure "`another syncdctl is running`"
    Another upgrade, rollback, install, backup or restore holds `/run/syncdctl.lock`. Wait for it
    to finish.

??? failure "`no backup of <old> was taken before upgrading to <new>`"
    `syncdctl rollback` restores the backup named `*-upgrade-<old>-to-<new>`, and it is gone (only
    the newest three backups are kept). Restore an older backup with `syncdctl restore`, or roll
    back the programs alone with `--keep-data` if the previous release reads the store's format
    and the console's schema did not change.

??? failure "`syncdctl rollback --keep-data`: `the console database is at schema N, and syncd <old>'s console knows schema M: it would not start on it`"
    New in 0.5.1. The newer release migrated the console's database (0.5.1 took it from 29 to 30,
    0.5.5 from 30 to 33, 0.7.0 from 33 to 52), and the older console refuses a database with
    migrations it does not know. Roll back without `--keep-data`, which restores the database from the backup taken
    before the upgrade (what was done in the console since is lost). From 0.5.5, when no backup
    records the database's schema or the database does not answer, `--keep-data` is refused too
    (`... whether syncd <old>'s console can start on the current database cannot be checked`),
    unless `--skip-schema-check` is added; before, those were warnings and the check was skipped.

??? failure "`the backup taken before the upgrade (...) has no console database dump (it was taken with --skip-db-backup), and the database's schema is N now, M under syncd <old>`"
    New in 0.5.5. The upgrade left the console's database out of its backup (`--skip-db-backup`,
    or `SYNCD_SKIP_DB_BACKUP=1` for a package), and the newer release changed the database's
    schema: the backup cannot put it back, and the older console would not start on it.
    `syncdctl rollback` changes nothing. Restore the console's database from a backup of your own
    taken before the upgrade, then run `syncdctl rollback` again, or stay on the newer release.
    The same holds when such an upgrade fails: its own rollback leaves the new release in place
    (`syncd <new> is not healthy, and the upgrade cannot be rolled back by itself: ...`). The
    upgrade warns before it starts (`the console database is not backed up (--skip-db-backup):
    ...`). `syncdctl restore` of a host-local backup without a dump keeps the database as it is,
    and refuses (`... and the database would have to be restored ... Nothing was changed`) when
    it would have to be restored.

??? failure "`not enough space in /var/lib/syncd to restore <backup> (... KiB needed, ... KiB free): nothing was changed`"
    New in 0.5.1. `syncdctl restore` and `rollback` copy the backup's engine store and console
    files in beside the live ones, and replace them only once the copy is complete, so they need
    room for that copy. Free space under `/var/lib/syncd` (old backups you have copied elsewhere,
    `replaced-<time>` directories left by earlier restores), and run the command again.

??? failure "`restoring <backup> failed: copying its <part> files to /var/lib/syncd did not complete (is the disk full?). The services are stopped.`"
    New in 0.5.1. The copy failed part way; the live files were not replaced. The message ends
    with how to try again: `syncdctl restore <backup>`, or, for a rollback, `syncd <new> is still
    the current release: once that is fixed, run syncdctl rollback again`. After an upgrade's own
    automatic rollback, the failed release's store has already been removed: fix the cause (often
    a full disk) and run `syncdctl rollback`, which restores the same backup.

??? failure "`restoring <backup> failed: the console database was not restored (above); ...` (0.12.0)"
    PostgreSQL's tool failed while `syncdctl restore` or `rollback` put the console's database
    back; its own message is above this one. The engine store, the console's files and
    `/etc/syncd` are the backup's already, the services are stopped, and tables that only the
    newer release had may be gone from the database. Fix the cause (the server, the account, the
    disk) and run the command the message ends with. Up to 0.11.0 only the tool's message
    showed, and the services stayed stopped: run the same `syncdctl restore <backup>` again.

??? failure "After a package downgrade, `helm rollback` or a restore of the programs alone to 0.6.1 (or older), the console does not start: `migration 34 was previously applied but is missing`"
    New in 0.7.0. 0.7.0 migrated the console's database from schema 33 to 52 (the governance
    tables and the rest of migrations 34 to 52), and 0.6.1's console stops at start on a
    database with migrations it does not know. It changes nothing in it, so the database is as
    0.7.0 left it, and there is no partial rollback. Either go back to 0.7.0, or restore the
    database taken before the upgrade: `sudo syncdctl restore
    /var/lib/syncd/backups/<time>-upgrade-0.6.1-to-0.7.0` after a package downgrade, `syncdctl
    rollback` on a bundle install (which does this itself), or on Kubernetes the database into an
    empty database before `helm rollback`. The governance records go back to how they were before
    the upgrade: what was requested, approved, reviewed or assigned since is gone. With the store
    kept, 0.6.1 leaves the grants in it alone (access granted by the console is then neither
    enforced nor reported, and holds again on 0.7.0), and refuses a configuration with 0.7.0's
    settings (`grants`, publications to SQL, JDBC and REST targets, `external` connectors): publish
    one without them first. See
    [Rolling back once governance is in use](install.md#rolling-back-once-governance-is-in-use).

    The same goes for every later release that migrates the console's database (0.10.0 to schema
    66, 0.11.0 to 75, 0.12.0 to 112): the console before it does not start on it, and the message
    names the first migration it does not know. See
    [Rolling back 0.12.0 to 0.11.0](install.md#rolling-back-0120-to-0110) and
    [Rolling back 0.11.0 to 0.10.2](install.md#rolling-back-0110-to-0102).

??? failure "After a rollback or a package downgrade to 0.4.1, the engine does not start: `the store has format 2, written by a newer syncd`"
    0.5.0 migrated the store to format 2, which 0.4.1 cannot read. `syncdctl rollback` restores
    the store backed up before the upgrade, and `--keep-data` is refused for this reason; after a
    package downgrade or `helm rollback`, restore that backup yourself (`syncdctl restore
    /var/lib/syncd/backups/<time>-upgrade-0.4.1-to-0.5.0`, or on Kubernetes the volume). 0.4.1
    also refuses settings it doesn't know: where the configuration file is kept, publish one
    without the settings new in 0.5.0 first. The console's database gained migrations 0018 to
    0029, so it is restored from the same backup; what was done in the console since is lost. See
    [Rolling back 0.5.0 to 0.4.1](install.md#rolling-back-050-to-041).

??? failure "After a package downgrade from 0.5.1 to 0.5.0, the console does not start, and the message names the wrong backup"
    0.5.1's console database (schema 30) is newer than 0.5.0's console knows. Restore the backup
    taken before the upgrade, `sudo syncdctl restore
    /var/lib/syncd/backups/<time>-upgrade-0.5.0-to-0.5.1`: 0.5.0's `syncdctl` names the newest
    `*-upgrade-*-to-0.5.0` backup instead, which holds older data. From 0.5.1 a failed health check
    on an older package says `syncd <old> is not healthy on the data syncd <new> left` and names
    the right one. See [Rolling back 0.5.1 to 0.5.0](install.md#rolling-back-051-to-050).

??? failure "After a rollback to 0.3.0 with `--keep-data`, the engine does not start, or leavers, windows and canaries stopped"
    0.3.0 refuses settings it doesn't know: publish a configuration without the settings new in
    0.4.0 before rolling back with the store kept, or put the previous configuration back in
    `/etc/syncd/engine/engine.yaml` and restart. 0.3.0 also ignores the timers and held changes
    0.4.0 kept in the store: staged leaver steps, effective dates, change windows, canaries and
    group expiry wait on timers it does not act on. See
    [Rolling back 0.4.0 to 0.3.0](install.md#rolling-back-040-to-030).

??? failure "`Start request repeated too quickly` (systemd's `start-limit-hit`)"
    Before 0.5.5: systemd refuses to start a unit started more than 5 times in 10 seconds.
    `syncdctl` clears the limit before each of its restarts, so if you see it, the service is in a
    crash loop: read why in `journalctl -u syncd -e` (or `-u syncd-console`), fix it, then
    `sudo systemctl reset-failed syncd` and start it. From 0.5.5 the units have no start limit and
    wait longer between restarts, from 10 seconds to 5 minutes (10 seconds each time before
    systemd 254): a service that keeps failing shows `activating (auto-restart)` in `systemctl
    status`; read why in the journal. Upgrades install the new units.

??? failure "`syncdctl renew-certs`: `no CA key in /etc/syncd/pki: the certificates were not issued by syncdctl`"
    `renew-certs` issues new certificates from the CA's key, which is missing. Certificates you
    placed there yourself are yours to renew; then register the engine again in the console with
    `syncd-console admin register-engine --update`.

??? failure "`syncdctl renew-certs`: `the engine did not start with the new certificates; putting the previous ones back`"
    The engine did not become healthy with the new certificates within `SYNCD_HEALTH_TIMEOUT`.
    `renew-certs` put the previous ones back (they are also in
    `/etc/syncd/pki/before-renewal-<time>`), restarted the engine and stopped with
    `certificates not renewed (journalctl -u syncd)`. Read the engine's log for the reason.

??? failure "`syncdctl renew-certs`: `the console did not take the new credentials`"
    The engine runs with the new certificates, but registering them in the console failed (the
    console's database unreachable, say). Until it is fixed the console cannot reach the engine.
    Register them yourself, as `syncd-console` with the console's settings (the command in
    [First sign-in](install.md#first-sign-in), with `admin register-engine --name local --address
    127.0.0.1:7443 --server-ca /etc/syncd/pki/ca.crt --client-cert
    /etc/syncd/pki/console-client.crt --client-key /etc/syncd/pki/console-client.key --update` in
    place of `admin reset-password ...`), then restart the console.

??? failure "`syncdctl status`: `certificates: ... EXPIRES WITHIN 60 DAYS, renew with syncdctl renew-certs`"
    The first of the control API's certificates expires within 60 days. Run
    `sudo syncdctl renew-certs`, or `renew-certs --new-ca` when it is `ca.crt` that expires. See
    [Certificates](operator-guide.md#certificates). On the hosts of an HA pair, replace the
    `localhost` engine certificate it issues with one naming the host afterwards.

??? failure "After going back from 0.10.0 to 0.9.4 with the store kept, history reads fail: `trailing bytes`"
    New with 0.10.0. 0.10.0 records a multi-valued attribute that keeps more than 16 of its
    values (a large group's members) by the values that went and came, in a list at the end of
    the history entry, which 0.9.4 refuses when it reads the entry: the entity's history, its
    lineage, an identity's history or the identity at an instant. The store's format is still 2
    and no feature records it, so `syncdctl rollback --keep-data` does not check for it (it is
    refused anyway, for the console's schema). Restore the backup taken before the upgrade
    (`syncdctl rollback`, or `syncdctl restore` on a package install), or upgrade to 0.10.0
    again. See [Rolling back 0.10.0 to 0.9.4](install.md#rolling-back-0100-to-094).

??? failure "After going back from 0.11.0 or later to 0.10.2 or earlier with the store kept, the engine refuses the store"
    The store holds changes held as [unusual](change-safety.md#holding-unusual-changes), a reason
    the older release does not know. Go forward again, and approve every decision or put its source
    right until `syncd held` lists no `unusual` (a rejected change stays held), then go back; or
    restore the store's backup. An older release also refuses a configuration with settings that are new since: publish one without them
    first.

??? failure "`the engine store is in format N, which syncd <old> cannot read`"
    The newer release migrated the store. Roll back without `--keep-data`, which restores the
    backup taken before the upgrade. See [Store format](install.md#store-format).

??? failure "`the engine store holds staged records with the instants their values changed (record-stamps: ...), which syncd <old> cannot read`"
    From 0.9.0. A view used `precedence.survivorship: most_recent`, and the store
    recorded the `record-stamps` feature (`syncd store-format --features`), which 0.8.1 does not
    read; taking `most_recent` out of the configuration does not undo it. Roll back without
    `--keep-data`, which restores the store's backup taken before the upgrade. See
    [Rolling back 0.9.0 to 0.8.1](install.md#rolling-back-090-to-081).

## Startup

??? failure "The engine stops at startup: `the store has format N, written by a newer syncd`"
    The store was migrated by a newer release, and this older engine refuses to read it. Run the
    newer release again, or restore the backup taken before upgrading to it (`syncdctl rollback`).

??? failure "`the store has format N and this syncd uses format M: start the engine (syncd run) once to migrate it`"
    A read-only command (`syncd dlq`, `syncd store-format`) found a store from an older release.
    Start the service once; it migrates the store, logging `migrating the store` and
    `store migrated`.

??? failure "`opening the store` fails with a RocksDB lock error"
    Another `syncd` process holds the store: you ran `syncd run` by hand while the service runs,
    or an engine is still stopping. Only one engine can open its store. Use `syncd status` and the
    other control commands against the running service instead. `syncd restore` refuses while
    the engine runs for the same reason.

??? warning "`this process may have only N files open at once, and the store keeps all of its files open ...`, `SyncdOpenFilesNearLimit` (0.12.0)"
    The store keeps every one of its files open, about 16 for each GB. At the limit the engine
    stops writing, and cannot open its store again. From 0.12.0 it warns at its start when the limit
    is below 8192, and the alert fires when more than 80% of it has been in use for 10 minutes.
    Raise the limit and restart the engine: `LimitNOFILE` in a unit of your own (the packaged one
    sets 65536), the container runtime's default on Kubernetes, where 1024 is common.

??? failure "The engine will not start: `the CA key .../password-agent-ca.key is there without its certificate ...` (0.12.0)"
    An engine up to 0.11.0 was stopped while it made the certificate authority of the password
    agents, or the certificate was lost another way. Up to 0.11.0 the start fails without saying
    what to do. Restore the certificate from a backup; or, only if no agent was ever enrolled,
    remove the key file, and the next start makes a new authority. From 0.12.0 a creation that was
    cut short is made again at the next start by itself.

??? failure "After `syncd restore`, the engine cannot open its store or its keys (permission denied)"
    From 0.5.1 every file `syncd restore` puts in place, the store's included, is mode 0600, owned
    by whoever ran it. Run as root, it leaves files the `syncd` account cannot read. Run it as the
    engine's user, `sudo -u syncd syncd restore ...`, as `syncdctl restore --from` does; to repair
    a restore made as root, `sudo chown -R syncd:syncd /var/lib/syncd/engine` and start the
    engine. On Kubernetes, run the restore as the image's user (65532).

??? failure "`starting the metrics listener on <addr>`, or the control API cannot listen"
    The address in `api.metrics_listen` or `api.listen` is in use. A taken port stops startup.
    Find the process (`ss -ltnp`), or change the address in `/etc/syncd/engine/engine.yaml` and
    restart syncd.

??? failure "The console fails to start, or refuses a setting, after uncommenting a line of `console.env`"
    systemd reads `/etc/syncd/console.env` (and `engine.env`) as an `EnvironmentFile`: everything
    after the `=` is the value, including a `# ...` note at the end of the line. The templates of
    0.4.0 and earlier had such notes, for example
    `#CONSOLE_PUBLISH_HOOK_ON_ERROR=refuse   # or allow` or
    `#CONSOLE_CONFIG_GIT_AUTO_PUBLISH=off   # off | validate | publish`, and your file, written at
    install, keeps them; 0.4.1's templates keep notes on lines of their own. Uncommented as it is,
    the value is `refuse   # or allow`, which the console refuses, or takes as a wrong value. From
    0.4.1 the console's error adds `` <setting> holds ` #` (a comment at the end of the line becomes
    part of the value) ``; the engine gives no such hint. Move the note to a line of its own, and
    restart: `systemctl show syncd-console -p Environment` shows the values systemd passes.

??? failure "The console will not start: `refusing to start: the supplied admin password is empty or admin`"
    `CONSOLE_ADMIN_PASSWORD` or `CONSOLE_ADMIN_PASSWORD_FILE` supplies a first password that is
    empty, `admin`, or breaks the password rule (12 characters or more, not the username). Set a
    better one, or remove the setting to have the console generate one.

??? failure "The console will not start: a single sign-on setting"
    The console checks the settings at startup and names the one that is wrong:

    - `CONSOLE_OIDC_CLIENT_ID is required with an issuer`, `CONSOLE_OIDC_CLIENT_SECRET (or _FILE) is required with an issuer`;
    - `CONSOLE_PUBLIC_URL is required for single sign-on`;
    - `... must use https (plain http only for loopback)`: the issuer is `http://` on another host;
    - `role map entry "..." is not value=role`, or `unknown role`: the roles are `admin`,
      `designer`, `operator`, `viewer` and `auditor`; use `;` between entries when values contain
      commas. From 0.5.0 a role may carry a scope (`group=operator@prod`,
      `group=designer@engine:hr-1,hr-2`), and `role map entry "...": ...` names what is wrong with
      it. The same applies to `CONSOLE_SAML_ROLE_MAP` and `ENS_X509_ROLE_MAP`;
    - `CONSOLE_OIDC_DEFAULT_ROLE: unknown role ...`.

    Fix `/etc/syncd/console.env` and `systemctl restart syncd-console`. See
    [Single sign-on](single-sign-on.md).

??? failure "The console will not start: `CONSOLE_REVEAL_ROLES: ... is not a role (or none)`"
    List roles by name (`admin`, `designer`, ...), comma-separated, or `none`.

??? failure "The console will not start: `.../master.key is missing, and the database holds secrets sealed with the master key it held`"
    The key file is gone (a restore that missed it, a new data directory), and the console's
    database holds secrets only that key opens: the client keys of engines registered with mTLS,
    webhook addresses and secrets, secret environment values. Restore
    `/var/lib/syncd/console/master.key` from a backup (owner `syncd-console`, mode 0600), or set
    `CONSOLE_MASTER_KEY` to the old key, and restart. Off-host backups taken with 0.4.1's
    `syncdctl backup --to` hold it (`<name>.console-master.key`), and `syncdctl restore --from`
    puts it back; those taken with 0.4.0 do not. If the key is lost for good, see
    [The master key](operator-guide.md#the-master-key): `CONSOLE_NEW_MASTER_KEY=true` starts the
    console with a new key, and the engines must be registered again.

??? failure "The console will not start: `the master key does not open the secrets the database holds (engine <name>'s client key)`"
    Or `(webhook <name>'s URL)`, `(webhook <name>'s signing secret)`, `(environment <env>'s secret
    value <key>)` or `(the ... configuration signing key <id>)`, several separated by commas. From
    0.5.0 the check at start opens one sealed secret of each kind, not only the first one found as
    in 0.4.1: **a database with secrets sealed under two keys that 0.4.1 started may now refuse to
    start**, naming what the key does not open. Find the key those secrets were sealed with (an
    older backup of `master.key`), or, if it is gone, start once with
    `CONSOLE_NEW_MASTER_KEY=true` and set those secrets again.
    The key, from the file or `CONSOLE_MASTER_KEY`, is not the one the secrets were sealed with:
    often the key of another installation, or a database restored without its own key. Put back
    the key that belongs with this database. Only if it is lost for good, set
    `CONSOLE_NEW_MASTER_KEY=true` (or `--new-master-key`); the console logs that engines
    registered with mTLS must be registered again, webhooks given their URL and secret again,
    secret environment values entered again and the configuration signing key rotated. On
    Kubernetes, this is what a deleted `syncd-console` Secret gives: see [Kubernetes](#kubernetes).
    With `CONSOLE_MASTER_KEY_KMS`, the console must also reach the KMS: there is no fallback.

??? failure "The console will not start: `reading the TLS certificate ...`, `... holds no certificate`, `reading the TLS key ...`, or `the TLS certificate and key do not go together`"
    `CONSOLE_TLS_CERT` or `CONSOLE_TLS_KEY` (the console's own HTTPS) names a file the console
    cannot read, a certificate file without a PEM certificate, or a key for another certificate.
    The files must be readable by `syncd-console`; the certificate file holds the certificate,
    followed by its chain. Setting only one of the two is refused too. See
    [The console's own HTTPS](install.md#the-consoles-own-https).

??? warning "`the changed TLS certificate does not load; keeping the previous one`"
    A renewed certificate or key written to `CONSOLE_TLS_CERT` or `CONSOLE_TLS_KEY` does not load,
    often because the certificate was replaced before its key, or the reverse. The console keeps
    serving the previous certificate and checks again every minute, so writing the matching pair
    is enough (`TLS certificate loaded again`).

??? failure "The console will not start: `master key is not base64`, or `the master key must be 32 bytes`"
    `CONSOLE_MASTER_KEY` is set but is not 32 bytes in base64. Correct it, or remove it to use
    `/var/lib/syncd/console/master.key`. See [The master key](operator-guide.md#the-master-key).

??? failure "The engine refuses its configuration: `engine.ha.lease: ttl_secs must be at least 3`, `engine.ha: snapshot_every_secs must be at least 10`"
    The pair's settings are checked with the rest of the configuration. Raise the values (the
    defaults are 15 and, from 0.5.0, 60; 300 before). See
    [High availability](availability-and-sizing.md#high-availability).

??? warning "`password agents enrolled before 0.5.0 are bound to no source and may submit changes for any`"
    New in 0.5.0. An agent enrolled before the upgrade keeps working, but may submit changes for any
    source; the engine warns at every start, `syncd status` says `password agents: WARNING: ...
    bound to no source`, and `syncd password agent list` marks it. Bind each:
    `sudo syncd password agent bind <name> --source <connector>` (repeat `--source` for an agent
    that serves several). Such agents are also asked to renew their certificate at their first
    exchange; `syncd-capture` does it by itself.

??? failure "The engine will not start: `the key is sealed with a passphrase, and none is set`, or `the passphrase (SYNCD_PASSWORD_KEY_PASSPHRASE_FILE) does not open the sealed key`"
    New in 0.4.1. The password key or the agents' CA key is sealed (see
    [The password keys](operator-guide.md#the-password-keys)), and the engine has no passphrase,
    or another one: the variable is missing from `/etc/syncd/engine.env` (or the pod's
    environment), names another file, or the keys came from another engine (a restored backup,
    the other engine of an HA pair) sealed with its passphrase. The key files are left as they
    are. Set `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` to a file holding the passphrase the keys were
    sealed with, and start again. `cannot read the passphrase file ...` or `the passphrase file
    ... is empty`: the file is missing, not readable by `syncd`, or empty. A lost passphrase
    cannot be recovered: move both key files aside and start with new keys (queued changes are
    reported failed; agents enroll again).

??? failure "After a rollback to 0.4.0, the engine will not start: `loading the password key ...`"
    0.4.0 cannot open password keys sealed by 0.4.1. Put the plain files back from a backup taken
    before they were sealed, such as the upgrade's (see
    [Rolling back 0.4.1 to 0.4.0](install.md#rolling-back-041-to-040)).

## Signing in

??? failure "Sign-in does not stick: `You signed in, but your browser did not keep the session.`"
    The console's session cookie is `Secure`, so browsers keep it only over HTTPS or on
    `localhost`. The console was opened over plain HTTP from another machine
    (`http://<server>:8080`). The sign-in page also shows: *The console's session cookie is only
    kept over HTTPS (or on localhost).* Give the console a certificate (`CONSOLE_TLS_CERT` and
    `CONSOLE_TLS_KEY`), or put nginx with TLS in front of it, and open its `https://` address; see
    [HTTPS in front of the console](install.md#https-in-front-of-the-console). The console logs a
    warning at startup when it listens beyond loopback over plain HTTP without an `https://`
    `CONSOLE_PUBLIC_URL`. On the host itself, `http://127.0.0.1:8080` works.

??? warning "After the upgrade to 0.5.0, someone signed in through single sign-on has more rights than before"
    From 0.5.0 **every role map entry that matches adds its role** (`CONSOLE_OIDC_ROLE_MAP`, and the
    new `CONSOLE_SAML_ROLE_MAP` and `ENS_X509_ROLE_MAP`); in 0.4.1 the first match won. Someone in
    two mapped groups gets both roles at their next sign-in. Review maps that relied on their
    order: remove the entries that should no longer apply, or give a role a scope
    (`operator@test`). The audit trail's sign-in records now carry `roles` (a list) instead of
    `role`, and events carry `details.assignment`: update SIEM parsers.

??? failure "`acknowledge the notice on the sign-in page before signing in` (403)"
    New in 0.5.0. The notice-and-consent banner is on (`ENS_CONSENT_BANNER_ENABLED`), and every
    sign-in method refuses until the banner was acknowledged from the same browser within 15
    minutes. People press the banner's button. A script that signs in with a password must first
    `POST /api/v1/auth/consent` and send the cookie it gets with the sign-in. API tokens are not
    affected.

??? failure "`sign-in failed; after repeated failures an account locks for 15 minutes`"
    Every failed local sign-in gets this same answer, so it reveals nothing about the account.
    The text says 15 minutes whatever the lockout settings are: from 0.5.0 `ENS_LOCKOUT_ATTEMPTS`
    (5), `ENS_LOCKOUT_WINDOW` and `ENS_LOCKOUT_DURATION` (15 minutes; 0 locks until an
    administrator unlocks) change them. The audit trail (**Audit log**, event `auth.login`)
    records the real reason:

    | Reason | Fix |
    |---|---|
    | `wrong password`, `unknown account` | Check the username and password |
    | `locked` | Five wrong passwords (by default) lock the account for 15 minutes. Wait, or have an administrator reset its password (**Users**, the reset button on the account), which also unlocks it |
    | `disabled` | An administrator disabled the account in **Users** |
    | `no local password` | The account signs in through single sign-on; use the single sign-on button |
    | `local sign-in is limited to break-glass accounts` | An administrator limited local sign-in. Use single sign-on, or a break-glass account under "Break-glass sign-in" |

    If every administrator is locked out, issue a new one-time password on the host:
    `syncd-console admin reset-password --user admin`, run as `syncd-console` with the console's
    settings (the full command is in [First sign-in](install.md#first-sign-in)). It unlocks the
    account and signs out its sessions.

??? failure "`admin reset-password`: `<user> signs in through single sign-on and has no console password`"
    The account signs in through the identity provider, and a console password would let it sign
    in without the provider and its MFA, so the command refuses, as the **Users** page does. Sign
    in through single sign-on. If the provider is unavailable and you need the account now, add
    `--allow-single-sign-on`; the audit trail's `user.password_reset` then records
    `single_sign_on: true`. `no account named <user>` means there is no such account.

??? failure "An account locked while sign-in could not stick"
    Repeated attempts over plain HTTP can lock the account before anyone notices the cookie
    problem. Fix the HTTPS access first, then reset the password as above.

??? failure "HTTP 429 at sign-in: too many requests"
    Sign-in is limited to 20 attempts per client address in 5 minutes. Behind nginx without
    `CONSOLE_TRUSTED_PROXIES=127.0.0.1`, every user appears as `127.0.0.1` and shares one budget.
    Set it (see [Installation](install.md#https-in-front-of-the-console)) and restart the console.

??? failure "`change your password first`"
    The account has a one-time password. Set a new one on the page the console shows; nothing else
    works until then. The new password is refused with `a password needs at least 12 characters`,
    `that password is too easy to guess` (it is the username or `admin`), or `choose a password you
    have not used here` (it is the current one). `the current password is wrong` means the one-time
    password was mistyped. From 0.5.1 wrong current passwords count toward the lockout, and an
    account with a temporary password gets an answer on the password change only.

??? failure "`this one-time password has expired: ask an administrator for a new one` (403)"
    New in 0.5.5. A one-time password an administrator issues (a new account, a reset on the
    **Users** page or with `syncd-console admin reset-password`) is good for 7 days. Past that it
    is refused, and recorded as a denied sign-in. An administrator resets the password again. The
    `admin` account's initial password, from the first start, did not expire this way up to
    0.9.4; from 0.10.0 a generated one does, after 7 days (one the installer supplied does not):
    issue a new one on the host with `syncd-console admin reset-password`.

??? failure "Sign-in answers `503`: `too many passwords are being checked at once: try again in a moment` (0.10.0)"
    From 0.10.0 at most four password checks (sign-ins, password changes) run at once, since each
    takes about 19 MiB while it runs; one that waits more than 2 seconds for its turn is refused
    as busy, before anything about the account is looked at, so the lockout does not count it.
    Try again. Many at once from one place is a burst of sign-in attempts: the per-address limit
    and the account lockout still apply. See
    [Password resets and lockouts](admin-guide.md#password-resets-and-lockouts).

??? failure "After a password reset, the account's API tokens are refused (401)"
    New in 0.5.5. A reset, on the **Users** page or with `syncd-console admin reset-password`,
    revokes every API token the account created: a reset is how an account whose password was lost
    or taken is given back, and what was made with the old password goes with it. The audit
    record (`user.password_reset`) lists the tokens revoked. Create new ones once the account has
    signed in again.

??? failure "A change is refused: `refused: a change made with the console's session must come from the console's own pages`"
    New in 0.5.1. A change made with the session cookie (not with an API token) must come from the
    console's own pages: the browser's `Sec-Fetch-Site`, or else its `Origin`, must name the
    console. Behind a proxy that rewrites the `Host` header, the console may not recognise its own
    address: have the proxy pass the original `Host` (or `X-Forwarded-Host`), or set
    `CONSOLE_PUBLIC_URL` to the address people use, which the check accepts too. Scripts should
    use API tokens, which this check does not apply to.

??? failure "An API token stops working: `the account that created the token signs in through single sign-on and has not signed in for 35 days; the token works again once it has`"
    New in 0.5.1. The console cannot ask the identity provider whether such an account is still
    allowed in, so its tokens expire while it does not sign in for `CONSOLE_API_SSO_CREATOR_MAX_IDLE`
    (35 days by default; `0` turns this off). Have the account sign in once, or create the
    token from an account that signs in regularly.

??? failure "Local accounts cannot sign in after turning on FIPS mode"
    In FIPS mode the console hashes passwords with PBKDF2-HMAC-SHA512 and refuses the Argon2id
    hashes written without it. Reset those accounts' passwords (**Users**, or `admin
    reset-password` on the host). See [FIPS 140-3 and DISA STIG](fips-and-stig.md).

??? failure "Single sign-on: `the identity provider refused the sign-in: <error>`"
    The provider sent the browser back with an error, shown with its description. Often the
    redirect URI: register exactly `<CONSOLE_PUBLIC_URL>/api/v1/auth/oidc/callback` with the
    provider. `the identity provider refused the sign-in (<status>)` means the token request was
    refused: check `CONSOLE_OIDC_CLIENT_ID` and the client secret.

??? failure "Single sign-on: `this sign-in was not started from this browser; start again`"
    A cookie ties a sign-in to the browser that started it, and it was missing on the way back.
    Usually the console was opened at one address and `CONSOLE_PUBLIC_URL` names another, or over
    plain HTTP. Open the console at its `CONSOLE_PUBLIC_URL`, over HTTPS.

??? failure "Single sign-on: `this sign-in expired or was already used; start again`"
    A sign-in must finish within 10 minutes, and each one is used once. A page reloaded on the
    callback, or a slow sign-in at the provider, gets this. Start again.

??? failure "Single sign-on: `<user> has no console role: none of their groups matches the role map`"
    (With SAML, the same for its role attribute; with a client certificate, `nothing in the
    certificate matches the role map`.) The ID token's role claim (`CONSOLE_OIDC_ROLE_CLAIM`,
    default `groups`) has no value listed in `CONSOLE_OIDC_ROLE_MAP`. Check that the provider puts the claim in the ID token (some need an
    extra scope in `CONSOLE_OIDC_SCOPES`, or a mapper), that the values match exactly (group names
    or DNs as the provider sends them), or set `CONSOLE_OIDC_DEFAULT_ROLE`.

??? failure "Single sign-on: `a console account named <name> already exists and is not linked to this identity`"
    A local account has the same username. The console never signs an identity in to a local
    account. An administrator renames or removes the local account, or the provider sends another
    username (`CONSOLE_OIDC_USERNAME_CLAIM`). From 0.10.0 a name that differs only in letter case
    counts as the same.

??? failure "Single sign-on: `the identity provider's token has no preferred_username, which the console names accounts by` (0.10.0)"
    From 0.10.0 the username comes only from the claim `CONSOLE_OIDC_USERNAME_CLAIM` names
    (`preferred_username` by default), or, with `CONSOLE_OIDC_EMAIL_FALLBACK=true`, from an
    `email` the provider marks verified (`email_verified`); the message then ends `and no verified
    email`. Up to 0.9.4 the console fell back to `email`, verified or not, then to `sub`. Have the
    provider put the claim in the ID token, name another claim it controls, or turn the fallback
    on where its emails are verified. With `CONSOLE_OIDC_USERNAME_CLAIM=email` the message says
    `verified email`. See [Single sign-on](single-sign-on.md#who-a-sign-in-signs-in).

??? failure "Single sign-on: `the identity provider now names this person <new> instead of <old>: the console does not rename accounts ...` (0.10.0)"
    From 0.10.0 an account keeps the name of its first sign-in, and a later sign-in of the same
    subject (OpenID Connect, SAML or a certificate) with another username, other than in letter
    case, is refused: the name decides whose governance records and directory password the
    account reaches. Up to 0.9.4 the account kept its first name whatever later tokens said. The
    refusal asks an administrator to remove the console account `<old>`, so that the next sign-in
    creates it as `<new>`. The console has no page, API call or command that removes an account
    at 0.10.0 (the **Users** page disables one, which keeps the name); if the change at the
    provider is a mistake, put the old username back there.

??? failure "Single sign-on: `the console account <name> is disabled`"
    An administrator disabled the account in the console. That keeps it out whatever the provider
    says. Enable it in **Users**.

??? failure "Single sign-on: `the identity provider did not answer`"
    The console cannot reach the issuer's discovery document, keys or token endpoint. Check DNS,
    the firewall and any proxy from the console's host. For a provider with a certificate from a
    private CA, set `CONSOLE_OIDC_CA_FILE`.

??? failure "Single sign-on: `the provider says its issuer is <A>, not <B>`"
    `CONSOLE_OIDC_ISSUER` must be the issuer exactly as the provider's discovery document gives
    it (a trailing `/` is ignored). Copy it from `<issuer>/.well-known/openid-configuration`.

??? failure "Single sign-on: `the ID token is not valid: ...`"
    - `HS256 signatures are not accepted`: the console accepts only asymmetric signatures (RSA,
      RSA-PSS, ECDSA, EdDSA). Configure the client to sign ID tokens with one.
    - `signed with a key the provider does not publish`: the provider rotated its keys, or signs
      with a key outside its JWKS. The console fetches the keys again periodically; try again, and
      check the provider's key configuration.
    - `the nonce does not match this sign-in`, or an expiry, audience or issuer error: start
      again, and check the host's clock.

??? failure "The single sign-on button gives `single sign-on is not configured`"
    `CONSOLE_OIDC_ISSUER` is not set in `console.env`, or the console was not restarted after
    setting it.

## The console and its engines

??? failure "The engine page shows `cannot reach <address>: ...` or `<address> did not answer in time`"
    The console cannot connect to the engine's control API (5 s to connect, 30 s per call). Check
    that syncd is running (`systemctl status syncd`) and listening on the registered address, and
    for mutual TLS that the registered CA and client certificate still match `/etc/syncd/pki`.
    A client certificate that has expired fails the handshake; the engine page warns 60 days
    before (`Certificate expires soon`, then `Certificate expired`). On the engine's host,
    `sudo syncdctl renew-certs` renews the certificates and gives the console the new ones. On
    Kubernetes, see [Certificates on Kubernetes](operator-guide.md#certificates-on-kubernetes).

??? failure "Registering an engine: `engine <name> is registered, but this console's master key cannot open its stored client key`"
    New in 0.4.0. The console was started with a new master key (`CONSOLE_NEW_MASTER_KEY`, or a
    restore with another key), and the engine's stored client key no longer opens. A plain
    registration refuses, rather than answer `registered already` and leave a console that cannot
    reach the engine. Register it again replacing the old registration:
    `syncd-console admin register-engine ... --update` (or `replace: true` through
    `POST /api/v1/engines`). The engine keeps its id and configuration versions, and the audit
    trail records `engine.re-registered`. See [Registering engines](install.md#registering-engines).

??? failure "Registering an engine: `an engine off loopback needs mTLS`"
    An engine on another address must be registered with its CA and the console's client
    certificate and key. Plain text is allowed only to a loopback address or a `unix:` control
    socket. Other refusals:

    - `the address must be host:port, or unix: and the path of the engine's control socket`;
    - `a control socket address is unix: and an absolute path (unix:/run/syncd/control.sock)`;
    - `a unix: address is the engine's control socket, which takes no mTLS`: leave the
      certificates out;
    - `an engine named <name> exists`: choose another name, or, from the command line, replace its
      registration with `register-engine --update`;
    - `give all of server_ca_pem, client_cert_pem and client_key_pem, or none`.

    A `unix:` address that does not answer is usually one the console's account may not open: the
    socket is mode 0600, for the engine's own user. See [Registering engines](install.md#registering-engines).

??? failure "`the <role> role cannot do this`, `none of your roles (...) allows this on ...`, or an engine that answers 404"
    The account's role does not allow the action: registering engines and managing accounts need
    `admin`; editing and simulating configuration need `designer`. From 0.5.0 a role may be held on
    one environment or on named engines only: `none of your roles (operator@test) allows this on
    ...` means it does not reach that engine, `this needs a role that covers everything` that the
    action is global (accounts, settings, webhooks, Git sync, registering engines, the whole audit
    trail), and an engine outside the account's roles answers 404 and is left out of lists. An
    API token limited to an environment or engines behaves the same way. Upgraded accounts hold
    their former role on everything. From 0.4.1 an environment's
    values (`GET /api/v1/environments[/{name}]`) need `admin` or `auditor`, or an API token with
    the `environments:read` scope (or `admin`); a script that read them with a `configs:read`
    token needs the new scope. Every role still reads the names (`GET /api/v1/environment-names`).
    See [Admin guide](admin-guide.md).

??? failure "A scoped governance administrator gets 404 for a person, account or system, or 403: `<what> needs a governance role on everything, not on a scope`"
    New in 0.7.0, on purpose. An administrator holding `governance_admin` on a governance scope
    (`governance_admin@governance:<scope>`) reaches only the people and systems of that scope: on
    every route, a person, account, entitlement, system or request outside it answers 404, as one
    that does not exist. From 0.8.0 the person and the system must be in one and the same scope:
    an administrator of two scopes gets 404 for one scope's person in the other scope's system.
    What has no scope of its own answers 403: campaigns and their definitions (reads included),
    changes to roles, policies, workflows and lifecycle rules, the governance reports, the risk
    score's settings, workgroups, scopes, registering systems (and listing the engines for it),
    imports, adding a portal that reports changes, relinking people and connected products. Give
    the work to an administrator on everything, or the role on everything. See
    [Scopes](admin-guide.md#scopes).

    From 0.10.0 naming a workgroup the owner of a system, an entitlement, a role or a policy
    (`POST /api/v1/governance/owner` with `owner_workgroup_id`) answers 403 to an administrator on
    a scope, and the owner forms offer them no workgroup: its members, who could be anyone, would
    then approve and fulfil access in the scope. An administrator on everything names it; naming
    a person stays open to the scoped administrator, within the scope.

??? failure "Publishing is refused: `this version changes password synchronization's settings (a passwords block): publishing it needs manage_passwords on the engine (an admin), with a session`"
    New in 0.7.0. A version whose `passwords` settings differ from the version published before
    (or that cannot be read) is published only by an `admin` whose role reaches the engine,
    signed in to the console with a session: a designer is refused. The capture agents' page
    (**Password agents**, new in 0.7.0) is for the same administrators. Ask an administrator to publish it; versions that do
    not touch `passwords` publish as before.

??? failure "A role version cannot be approved: `a version is approved by someone other than its proposer`, or claiming an approval: `you asked for this access or it is for you: another member of the team takes it` (403)"
    New in 0.7.0 (four eyes on roles, and approvals by a workgroup). The person who proposed a
    role's version, or who created the API token that proposed it, cannot approve it: another
    governance administrator does; from 0.8.0 nor can a reviewer whose decision narrowed it. A
    member of a workgroup cannot claim an approval of a request they made, submitted on
    someone's behalf or that is for them; another member takes it. From 0.10.0 the message ends
    `under any of their accounts`: accounts an administrator linked to the same person on
    **Users** (the **Person** column) are one person, so a second account of the proposer is
    refused too ([Admin guide](admin-guide.md#configuration-approval-four-eyes)).

??? warning "A campaign stays **preparing** (state `draft`)"
    New in 0.7.0. Starting a campaign answers at once (202) with the campaign as a `draft`, while
    its items are made in the background; it turns `active`, and its reviewers are told, once every
    reviewer has their items. On a large catalog that takes a while (about a quarter of an hour
    for a manager campaign over a million people's access, before the release's fixes; see
    [Sizing the console for governance](availability-and-sizing.md#sizing-the-console-for-governance)).
    A preparation that stopped (the console restarted, or another replica took over) is resumed
    by the clock. If an attempt failed, the campaign's page says why and that it is tried again; a
    campaign that could not start is `cancelled`, with the reason. An API client that waited for
    `active` in the answer to `POST /api/v1/governance/campaigns` now polls the campaign.

??? failure "A campaign report is refused: `the XLSX report holds at most 200000 items and this campaign has N: download the CSV, which has every item`"
    New in 0.7.0: a campaign's report downloads as CSV at any size, but as Excel only up to
    200,000 items and as PDF up to 20,000 (`the PDF report holds at most 20000 items ...`).
    Download the CSV.

??? failure "An API client breaks on `GET /api/v1/governance/entitlements`, or a list's `after` cursor is refused"
    New in 0.7.0. The entitlements list answers a page, `{"entitlements": [...], "next_after":
    "..."}`, with `q`, `ids`, `requestable`, `after` and `limit`, instead of a list capped at
    5,000: read `entitlements`, and pass `next_after` as `after` until it is empty. The cursors
    of the identity and account lists are opaque strings whose format changed: do not build them,
    and start again from the first page after the upgrade.

    From 0.10.0 the identities and entitlements lists take `sort` and `order`, and their cursor
    belongs to the order it came from: `after: not a cursor this API gave` (400) is a cursor from
    another `sort` or `order`, or one that was edited. Send the same `sort` and `order` with every
    page, or start again from the first page.

??? warning "A search in the identity or account list no longer finds a name by its middle"
    New in 0.7.0. These searches match from the start of the login, name, mail or account name
    (and of the first RDN's value), using indexes, so they stay fast with a million people:
    `smi` finds `smith`, `ith` does not. Substring search remains among one person's accounts.

??? warning "The governance dashboard's counts are a few minutes old"
    New in 0.7.0: they are served from the last measurement, at most about five minutes old, and
    the page shows its time. From 0.8.0 a governance administrator on a scope sees the counts of
    their scope only, and no trends (0.7.0 counted across every scope).

??? failure "A system's inventory run fails: `error returned from database: unsupported Unicode escape sequence`"
    A value read from the target holds a NUL character, which PostgreSQL stores in neither
    `text` nor `jsonb`: Active Directory's `userParameters` is the usual one, or a string a
    tool ended with a NUL. Up to 0.8.1 that one value fails the whole run, and the catalog
    stays as the last good run left it. From 0.9.0 the console takes the NULs out of what an
    inventory read, a CSV import and the projection give it, keeps the rest of the value,
    and logs `the read held values with a NUL character` with how many there were. On 0.8.1,
    take the attribute holding them out of the publication's `grants.inventory.attributes`
    (or `entitlement_attributes`) and run the inventory again.

??? warning "A request answers `503` \"busy\": `the console is busy: every connection to its database is in use; try again in a moment`, or `not done: what it changes is held by work under way; try again in a moment`"
    From 0.8.1 nothing in the console waits without end. An audited change that cannot take the
    audit log's lock within 10 s, a termination, reinstatement, password action, engine removal
    or rename that cannot lock the person's or engine's row within 10 s, and any request without
    a free database connection for 15 s are refused, and nothing was changed: try again. From
    0.9.0 a database deadlock or serialization failure answers the same (it was `500`). Many of
    them at once point at long work holding the database (a large inventory, a policy scan): see
    the console's log. If the governance pages of 0.8.0 did not load, Save spun without end, or
    the console and PostgreSQL used most of the CPU on a large estate, that is what 0.8.1 fixes:
    upgrade, and reset `enable_nestloop` if you turned it off
    (`ALTER DATABASE <console db> RESET enable_nestloop`).

    From 0.10.0 three more answer `503`: `the console database could not answer in time: narrow
    what is asked, or try again later`, a statement that ran past
    `CONSOLE_DB_STATEMENT_TIMEOUT_SECONDS` (60 s by default; the console logs `a statement of the
    console database ran too long; refused`); `2 governance reports are being built; try again in
    a moment`; and `too many passwords are being checked at once` (see [Signing in](#signing-in)).
    A request that finds every database connection in use waits 15 s, as before; from 0.10.0 the
    pool's size is `CONSOLE_DB_MAX_CONNECTIONS` (16), and with `CONSOLE_METRICS_LISTEN` the
    console's metrics show it (`syncd_console_db_connections`).

    From 0.12.0 validating, saving and publishing a configuration wait up to 45 s for their turn,
    then answer `the console is checking other configurations: try again shortly`; the Studio's
    preview of a rule waits up to 30 s for another one. Scripts should try again. Git sync does so by
    itself for some minutes.

??? warning "New connections to the console hang or time out while others are served (0.10.0)"
    From 0.10.0 the console serves at most `CONSOLE_MAX_CONNECTIONS` (512) connections, and closes
    one whose client does not send a request's headers, or the next part of its body, within
    `CONSOLE_CLIENT_TIMEOUT_SECONDS` (30). While every slot is held by clients that do not finish
    their requests, a new connection can wait up to that timeout, or fail; connections already
    open are answered. A known limitation: limit connections per address in the proxy in front
    (nginx `limit_conn`) so that one place cannot take them all. Keep `CONSOLE_MAX_CONNECTIONS`
    below the open-file limit (`LimitNOFILE=8192` in the packaged unit).

??? failure "A manual system's import is refused: `line N: more than 1000 fields`, or another cap (0.10.0)"
    From 0.10.0 the import (`POST /api/v1/governance/systems/{sid}/import`, **Import CSV**) reads
    the file a record at a time and refuses it (400, naming the line) past 64 MiB, 200,000 rows,
    1,000 columns, a row with more fields than the header, or 4,000,000 attribute values and
    entitlements in all. 0.9.4 accepted such files (a 60 MB file of empty fields took 1,383 MiB
    more of the console's memory, in the audit's measurement). Leave out the columns correlation does not need, or split the system. Behind nginx, a
    file over 2 MB needs the shipped file's import location of 0.10.0 (`413 Request Entity Too
    Large` otherwise), and from 0.12.0 so does a parity comparison, which the console takes up to
    32 MiB: compare your copy with `/opt/syncd/current/share/nginx/syncd.conf` and take over its
    `location` for `/api/v1/engines/<id>/parity`; behind ingress-nginx, `proxy-body-size` (see
    [Reaching the console](install.md#5-reaching-the-console)).

??? warning "An inventory run or a CSV import is `suspect`, and completed no removal task (0.12.0)"
    More than 20% of the accounts known before are missing from what was read, or no membership at
    all was found where 20 or more were known. A `suspect` run marks nothing gone and completes no
    task. Up to 0.11.0 the check only compared the two counts, so another system's file of the same
    size passed. The page says which of the two it was. Check that the file or the query is the
    right one and whole, and import it again. After a real mass change, raise the system's limit for
    one run: there is no page or API call for it, only the column `max_gone_percent` of its row in
    the console's database table `gov_system` (100 lets every run through). Set it back afterwards.
    In a system of four accounts or fewer, one leaver holds the run.

??? failure "Removing an engine is refused (409): governance acts through it or keeps records for it"
    New in 0.8.0, on purpose. An engine whose people, systems, assignments, grants, requests,
    reviews, tasks or violations governance holds is not removed; the message names them. End
    what governance does through it first, or, if its records may go, type the engine's name and
    choose **Remove anyway** (`?force=true&confirm=<name>`, an administrator of everything, with a
    session). The records are erased, the removal is audited first, and the grants already at the
    engine stay there: take them away at the engine (`syncd grants`). See
    [Removing an engine](governance.md#removing-an-engine).

??? warning "People without an identity source"
    New in 0.8.0. An identity source pointed at another engine or view, disabled or deleted
    leaves the people it read marked unsourced, with a task and a notice on the governance
    Overview: nothing is taken from them, and nothing notices when they leave. Relink them to
    their new source, or mark those who left gone, under **People without an identity source**
    on the settings page. A relink to another engine is refused (409): mark them gone instead.
    See [When an identity source changes](governance.md#when-an-identity-source-changes).

??? warning "A terminated person can still sign in"
    On purpose: an emergency termination ends the person's console sessions (from 0.8.0) and
    refuses them on their own pages, but does not revoke their sign-in or API tokens. Disable the
    account at the identity provider or directory, or, for an account kept in the console, on
    **Users**, and revoke its tokens. See [Emergency termination](governance.md#emergency-termination).

??? warning "Time-limited access ended, and its assignment shows ended with a removal queued"
    New in 0.7.0, on purpose: an assignment or role assignment ends in the console at its end
    date, and the removal is queued to the engine. Before, it stayed pending once the engine had
    ended the grant. The engine ends the grant at its end date by itself too, while the console is
    down.

??? failure "A published configuration is refused: `engine.data_dir cannot be changed through the control API`, `the api section can only be changed on the engine host` or `engine.ha can only be changed on the engine host`"
    The version changes settings that stay with the engine host. Start from the running
    configuration (import it in the console), keep its `engine.data_dir`, `api` and `engine.ha`
    as they are, and change those only in `/etc/syncd/engine/engine.yaml` on the host. From 0.5.0
    so are `engine.require_signed_config` with `engine.config_signing_keys`, and
    `engine.license_file`, and from 0.5.1 `passwords.key_file` (`passwords.key_file can only be
    changed on the engine host`). The usual case after the upgrade: `syncdctl api-access strict` added
    `api.access` on the host, and the console's next version still has the old `api` section;
    import the running configuration once.

??? warning "A publish stays **publishing**, or the next one is refused: `not published: another publish to <engine> is still under way; try again once it has finished ...`"
    The engine has not said yet that it runs the version. From 0.12.0 the console settles such a
    publish by itself: as published as soon as the engine runs the version, or as failed after ten
    minutes. A publish that a stopped console left behind keeps others out for two minutes at most.
    Up to 0.11.0 a late publish was settled only when somebody opened the versions page, and one
    left behind kept others out for ten minutes. With `CONSOLE_WEBHOOKS_ENABLED=false` the console
    does not watch its engines, and opening the versions page is still what settles it.

??? failure "A connector check, a discovery, a live preview or a dry run is refused (403): `connector <name>: <path> is not a file the running configuration reads, nor in a directory it reads; ...` (0.12.0)"
    From 0.12.0 a configuration that is not applied yet may read only files in the directories the
    running configuration reads from, and in those the engine's administrator lists in
    `api.probe_paths`. Up to 0.11.0 somebody who may only edit configurations could make the engine
    read other files of its host that way. Put the file into a directory the engine reads already,
    have its directory listed ([Probe paths](configuration.md#probe-paths)), publish the connector
    first, or try it on the engine's host with `syncd test-connection`.

??? failure "The same, for a secret: `connector <name>: its secret (<what>) is used only where the running configuration uses it, with the same servers and the same TLS settings; ...` (0.11.0)"
    A configuration that is not applied yet names a secret the engine holds, but sends it to another
    server, or with other TLS settings, than the running configuration does. The engine refuses, so
    that a secret cannot be sent to a server of somebody's choosing. Publish the connector first, or
    try it on the engine's host with `syncd test-connection`.

??? failure "A publish is refused: `this engine applies only configurations its console signed`, or `the configuration's signature is not valid here: ...`"
    New in 0.5.0. The engine has `engine.require_signed_config`. The first comes from
    `syncd apply-config` or any client other than the console: publish from the console. The
    second means the console signed with a key the engine's `engine.config_signing_keys` file does
    not hold (a key rotated or replaced in the console, `--replace` after a lost master key):
    install the console's current key (`sudo syncdctl api-access signing-key --from-console`, or
    the file `syncd-console admin config-signing-key --out` writes), or finish the rotation with
    `--activate` only after every engine has the new key.

??? warning "The engine page warns that the engine runs a configuration the console did not publish (`config.unpublished-running`)"
    New in 0.5.0. The engine's status says who applied its configuration, and it is not the version
    the console last published: someone ran `syncd apply-config` (in compatible control API
    access) or edited the file on the host. The console records it in its audit trail, raises the
    webhook event of that name, and warns until a version is published from the console again.
    Find out who (`syncd status` names the caller, or `the file on this host`), then import the
    running configuration in the console or publish the version you want. Opt the host in to
    strict access (`sudo syncdctl api-access strict`) so that it cannot happen around the console
    again.

??? failure "A published configuration is refused: `not published: N of M test cases fail`"
    A computed attribute's test cases, a rule package's tests, or (with Git sync) a golden-file
    test fail, and the version cannot be published. The console lets such a version be saved,
    but not published. From 0.4.1 the golden tests in Git gate every publish: the editor's,
    one through the API, Git auto-publish, and `syncd config promote`. From 0.5.0 they are read at
    the version's own Git commit, not the branch head: a version saved while its golden files
    failed stays refused after the files are fixed at the head, so save it again. Versions saved
    before 0.5.0 are checked at the branch head, with a note. Fix the rule or the test case. `golden tests: not run, the configuration rendered for display does not compile: ...`
    means the golden tests could not run on the version as the console renders it for display. From
    0.12.0 the console stops the test cases after 30 seconds and counts them as failed; there is no
    setting for it, and `syncd test` has no such limit. See
    [Rules](rules.md) and [Configuration as code](config-as-code.md).

??? failure "Publishing is refused: `a publish needs a change ticket reference matching ...` or `the ticket reference ... does not match ...` (400)"
    New in 0.4.0. `CONSOLE_PUBLISH_TICKET_PATTERN` is set, so every publish must carry a matching
    change-ticket reference: type it in the publish dialog, or pass `--ticket` to
    `syncd config promote`. With Git sync publishing, put it in the commit message.

??? failure "Publishing is refused: `not published: the change hook refused version N: <reason>` (409)"
    New in 0.4.0. The pre-publish hook (`CONSOLE_PUBLISH_HOOK_URL`) answered `deny`, or a 4xx.
    The reason is the change-management system's: an unapproved ticket, a change freeze. Nothing
    was sent to the engine; the webhook event `config.rejected` was raised. Sort it out in the
    change-management system and publish again.

??? failure "Publishing is refused: `hook_unavailable` (503): `the change hook did not answer: ...` or `the change hook answered 500`"
    The hook timed out (`CONSOLE_PUBLISH_HOOK_TIMEOUT`, 10 s), answered 5xx, or could not be
    reached, and `CONSOLE_PUBLISH_HOOK_ON_ERROR` is `refuse` (the default). Check the hook's
    service, and the path from the console to it (its address must pass the webhook address
    rules, below). Other reasons: `the hook's address is refused by the address rules: ...`, `the
    hook's secret cannot be read: ...` (`CONSOLE_PUBLISH_HOOK_SECRET_FILE`, readable by
    `syncd-console`). `CONSOLE_PUBLISH_HOOK_ON_ERROR=allow` lets publishes go while the hook is
    down, recorded as `error-allowed`; choose it knowingly.

## The license

New in 0.5.0. How licensing works, its states and how to install a license are in
[Licensing](licensing.md); these are the symptoms.

??? failure "Publishing is refused: `not published: publishing configuration changes is blocked by the license (...)` (`SyncdLicensePublishingBlocked`, `license: BLOCKED`)"
    The license expired, the managed identities went over its tier, or there is no license and the
    30-day evaluation ended, and the 30-day grace period after that is over. On an upgraded
    installation with no license, that is about 60 days after the first start of 0.5.0. **Sync keeps
    running** with the published configuration, across restarts and failovers; only changing it is
    refused (an engine without a console answers `not applied: ...` to `syncd apply-config`).

    Still allowed meanwhile: approving or rejecting held changes, dead-letter retries and
    discards, joins, password operations, backups, and **publishing again a version that was
    published to that engine before** (a rollback, audited with a `license` note). See
    [What publishing is blocked blocks](licensing.md#what-publishing-is-blocked-blocks).

    1. Find the cause: the console's **License** page, `syncd license show`, or
       `sudo syncdctl license status`. The first lines say which problem started the grace period.
    2. Get a license that covers it from the licensing portal, with the installation id from the
       same page if the portal asks for it.
    3. Install it: **License** → **Install license**, or `sudo syncdctl license install FILE`
       (see [Installing a license](licensing.md#installing-a-license)). The block ends at once;
       publish again.
    4. Over the tier and cannot wait: taking out what the count includes (a publication of people
       no longer needed, leavers kept exported) lowers it at the engines' next count, every ten
       minutes.

??? warning "`SyncdLicenseWarning` or `SyncdLicenseGracePeriod`, a banner across the console, the webhook `license.state-changed`"
    The license expires within 30 days, the managed identities are near (warning) or over (grace)
    its tier, or the evaluation is ending or over. Nothing is refused yet. `syncd license show` (or
    the License page) gives the reason and the date the block starts. Renew, or extend the tier,
    before then.

??? failure "A version is refused: `not published: connector <name> (<type>) needs the <pack> pack, which the license does not include`"
    Not the block: this happens in any state. The version uses a connector or setting of a pack
    (Cloud and SaaS, Enterprise Database, Password Sync, High Availability, Extensibility, and
    from 0.7.0 Governance) the license does not include. Get the pack, or take the connector or
    setting out of the version. A version with it that ran on the engine before may still be
    published again as a rollback. From 0.7.0 a feature names itself the same way: `access granted
    by governance (grants on a publication) needs the Governance pack, ...`, or `SQL database
    tables as targets (a publication to postgres, mysql or sql_server) needs the Enterprise
    Database pack, ...`. See [Packs](licensing.md#packs).

??? failure "A governance change is refused: `not done: this needs the Governance pack, which the license does not include (License page)` (409)"
    New in 0.7.0. The governance features are in the pack **Governance** (`governance`), which the
    license does not include. Reads are never refused: what was recorded stays visible. During the
    evaluation every pack is enabled, so this starts once a license without the pack is
    installed. Get a license with it from the licensing portal (see [Packs](licensing.md#packs)).

??? warning "A script that reads `syncd status` no longer matches the evaluation's `license:` line"
    New in 0.7.0: during the evaluation the line names every pack it enables, and the list now
    ends with `governance` (`license: EVALUATION (no license; packs core, enterprise-database,
    password-sync, high-availability, extensibility, cloud-saas, governance)`). Match the start of
    the line, or the new list.

??? warning "`SyncdLicenseDevelopmentKey`, or a build that says `DEVELOPMENT LICENSE KEY`"
    The build accepts the development license key from the source repository (a build made
    without the release's key), or the license was signed with it. Production runs release
    builds; `syncd version` names the license keys a build accepts. See
    [Release builds and the development key](licensing.md#release-builds-and-the-development-key).

??? warning "After the upgrade to 0.5.1, an engine managed by a console without a license blocks publishing"
    0.5.0 let a console that holds no license switch the engines' enforcement off. From 0.5.1 such
    an engine is judged by its own evaluation period again, and blocks publishing once that
    ends. Install a license in the console (see [Licensing](licensing.md)).

??? warning "The license stays expired after the clock was corrected"
    The console and the engines keep the latest time they have seen, so a clock that ran ahead
    past the license's expiry keeps it expired. Ask the portal for a license valid past that time.

## Held changes and change safety

??? warning "A publication's changes are held (`held: N changes` in `syncd status`, `SyncdChangesNeedApproval`)"
    New in 0.4.0. The publication planned changes it did not apply. `syncd held <publication>`
    lists each with its reason:

    - `window`: its change window is closed. Nothing to do: they are planned again and applied
      when it opens (`syncd status` says when). `disable` and `password` changes go through by
      default (`immediate`).
    - `overdue`: they waited longer than `max_delay` and the window has `on_overdue: hold`.
      Approve them, or widen the window.
    - `modifications`, `additions`, `deletions`: one pass would change, add or delete more than
      the threshold allows. Find out why first: a source read that changed a column for
      everyone, a rule with wider effect than meant, a bad lookup table, an empty source. Fix it,
      and the next pass under the threshold clears the hold by itself; or, if the change is
      intended, approve it.
    - `unusual` (from 0.11.0, with `anomaly: mode: enforce`): far more changes than is normal for
      the publication, or a change to a protected account. A plain approval does not release them:
      `syncd status` lists the decision and the command for it, `syncd approve "publication
      <name>" --decision <id>`. When the change is wrong, put the source right and the hold ends
      by itself; `syncd reject` records the refusal, and the changes stay held. See
      [Holding unusual changes](change-safety.md#holding-unusual-changes).
    - `canary`: a canary is soaking; the rest follows by itself.
    - `canary_failed`: see below.
    - `report`: the publication is in report mode; see below.
    - `expired`: a computed group expired; see below.

    To approve: `sudo syncd approve "publication <name>"`, or **Approve and apply** on the
    console's Held changes card. Every held change of the publication, except the unusual ones, is
    planned again from the entity's current state and applied once, deletes over the deletion
    threshold included. From 0.12.0 an approval is refused while
    [exports wait for a source's first read](change-safety.md#exports-wait). The
    thresholds and the window stay in force for later changes. See
    [Change safety and lifecycle](change-safety.md#approving).

    **Held again after a restart** (0.9.3). From 0.9.3 the thresholds carry their count across a
    restart (`thresholds: carrying on with the last run's window (an approval given in it is not
    kept)` in the log), but not an approval: what the same change still brings after the
    restart is held again and needs `syncd approve` again. A mass change that 0.9.2 let through
    in two halves across a restart, each under the threshold, is now held whole. A count older
    than an hour starts from zero, and up to 0.10.2 so does one from before an HA takeover. From
    0.11.0 a takeover carries the count too; where it cannot, the log says `the thresholds' window
    is not known`, and whatever a threshold judges is held until it is approved or the sources go
    quiet.

    **Deletes held after a rebuild** (0.9.3). After `syncd correlation rebuild`, every publication
    of the view holds its deletes whatever its threshold, listed as `publication <name>` among
    the deletes held back. Wait until the view's records no longer wait for the registry
    (`syncd correlation waiting --view <view> --reason registry`), look at what would be deleted
    (`syncd held <publication> --reason deletions`), then approve once; or a reconciliation that
    finds nothing to delete lets the hold go by itself. See
    [Rebuilding a view's correlation](master-user-record.md#rebuilding-a-views-correlation).

??? failure "`syncd approve \"publication <name>\" --decision <id>` or `syncd reject` is refused"
    From 0.11.0. The decision was made already, or replaced since: `syncd status` lists the open
    ones, with the exact command. The id changes when the held changes or the publication's
    configuration do. A change to a protected account needs two different approvers, each with a
    client certificate listed under `api.access.approvers`. An engine before 0.11.0 does not take decisions. The rules are in
    [Deciding](change-safety.md#a-decision).

??? warning "A version was taken back, and the target still shows what the later one wrote (`publication <name> no longer writes <attribute>: the values it wrote stay at <target>`)"
    Publishing an earlier version changes what the engine writes from then on. An attribute both
    versions map gets its earlier value back. One that only the later version mapped is no longer
    syncd's: its values stay, and neither a full sync, a push nor a drift check looks at them. The
    entries of a publication the earlier version does not have stay too. From 0.12.0 the version's
    page and `syncd config diff` warn of it.

    1. Before going back, publish a version that still maps the attribute with a rule that gives no
       value (`telephoneNumber: 'null'`): the engine then removes what it wrote. Simulate it first.
       Values that people or other programs had put there before syncd are lost too.
    2. Publish the earlier version.
    3. If you have gone back already, publish the version of step 1 now, push the publication
       (`syncd push <publication>`), then publish the earlier version again. The push is needed for
       the entries the engine has written since.

??? failure "A canary failed (`SyncdCanaryFailed`, `canary_failed`, `the canary failed: ...`)"
    A pass changed more entities than `canary.on`; the first `canary.count` were applied, and
    during the soak one of them went to the dead-letter queue (the target refused it) or, for a
    publication that checks drift, read back different from what was written. The rest of the
    change is held.

    1. `sudo syncd dlq` shows what the target refused and why; the console's drift findings
       show what differed. A schema the target lacks, a value it refuses, an access right: fix
       the rules or the target.
    2. Once the first entries are right (a retry of the dead letters succeeds, a drift check is
       clean), approve the rest: `sudo syncd approve "publication <name>"`.

    A canary's drift check follows the publication's drift policy, reverts included.

??? warning "A publication in report mode writes nothing"
    `mode: report` plans the publication on every pass and writes nothing: `syncd status` shows
    `report mode: N adds, N modifies, ... would be sent`, and `syncd held <publication> --reason
    report` (or `syncd report`) lists them. That is what it is for. When the list looks right,
    publish the configuration with `mode: apply`; the next reconciliation applies them. A very
    large view in report mode holds a would-do per entity in memory: don't leave it there for
    good.

??? warning "Computed groups expired (`SyncdGroupsExpired`, `EXPIRED` in `syncd status`)"
    The group's `expires` date passed, or `expires_after` ran out since it was created or last
    reviewed. By `on_expiry`: `report` (the default) changed nothing and lists it as held with
    reason `expired` (no approval needed; `syncd approve` leaves it alone); `empty` removed its
    members; `delete` deleted the entry.

    - Still wanted: `sudo syncd group review <publication> <group>`, or **Review** in the
      console. The clocks start again, an emptied group gets its members back, a deleted one is
      added again.
    - Not wanted: remove it from the configuration.
    - An `on_expiry: empty` group whose object class needs a member (`groupOfNames`,
      `groupOfUniqueNames`) dead-letters unless it has a `placeholder_member` (new in 0.5.0),
      which the group holds while emptied. From 0.5.0 `syncd validate` and the engine's start
      warn about the combination. Set `placeholder_member`, or use `report` or `delete`, then
      review the group.

??? warning "A group review is due (`SyncdGroupReviewsDue`, `REVIEW DUE` in `syncd status`, `computed group review is due` in the log)"
    The softer version of expiry: `review_every` passed since the creation or the last review, and
    nothing changed in the target. From 0.5.0 the console also raises `group.review-due` and mails
    the group's `reviewers`; the alert fires after a day. Look at the members and review the group
    (`sudo syncd group review <publication> <group>`, or **Review** in the console). Reviewers who
    got no mail: the console's mail settings, and their domains in
    `CONSOLE_REPORTS_RECIPIENT_DOMAINS` (an address outside them is left out and named in the
    console's log). See [Group lifecycle](change-safety.md#group-lifecycle).

??? warning "Records wait to join an entity (`SyncdUnmatchedRecordsAgeing`)"
    Records of a source found no entity by the view's join rules (or several), and some have
    waited longer than `correlation.unmatched_alert_after`. Nothing of theirs reaches the targets.
    `sudo syncd correlation suggest --view <view>` (or the console's Correlation page) scores
    each against the entities; accept the right ones (`syncd correlation accept --view <view>
    --above 0.95`, a dry run until `--yes`). Fix the data for the rest. From 0.5.0 correlation
    finds more (a typo at the start of a value, values one edit apart), so a bulk accept may take
    records 0.4.1 left: read the dry run. An `in view <name>` line points to a look-alike in
    another view (`correlation.other_views`), which cannot be accepted. From 0.11.0 a record's card
    on the Correlation page says who looks after it (**Take**, **Give**, **Take over**,
    **Release**), and a wrong suggestion can be **Reject**ed: it is not suggested for that record
    again while its evidence is the same, and **Accept all** passes over the record. See
    [Correlation assistance](reports-and-data-quality.md#correlation-assistance) and
    [The correlation workbench](master-user-record.md#correlation-workbench).

??? warning "A data-quality check fails (`SyncdQualityErrors`, `quality ...: N entities fail (error)`)"
    A view's `quality` check does not hold for these entities. `sudo syncd quality <view>
    --check <check> --list` lists them with the message (never values); the console's Data
    quality page links each to the explorer. Fix the data in the source, or the check. With
    `on_error: quarantine` their exports wait (they show in `syncd quarantine`); with
    `skip_publication` they are out of those publications' scope, so the publication's leaver
    policy applies to their entries. See
    [Data-quality checks](reports-and-data-quality.md#data-quality-checks).

??? warning "A leaver kept memberships, or a leaver's entry came back enabled"
    The staged leaver policy strips the groups syncd manages. Groups made by hand or by another
    tool keep the leaver unless the policy has `strip_unmanaged_groups: true` (new in 0.5.0, LDAP
    and Active Directory, with `keep_groups` for the ones to leave alone); a `groupOfNames` that
    would lose its last member is left as it is, with a warning.

    From 0.5.0 an entity added at the DN of a leaver's disabled entry takes the entry over and
    enables it (`a leaver's disabled entry is taken over by the entity added at its DN, and
    enabled`); 0.4.1 left it disabled. A leaver moved aside (`move_to`) is not taken over. See [Staged leaver policy](change-safety.md#staged-leaver-policy).

??? warning "Unmanaged entries or privileged members grew (`SyncdUnmanagedEntriesGrew`, `SyncdUnmanagedPrivilegedMembersGrew`)"
    New in 0.5.0. The target holds more entries of the kind a publication manages that syncd never
    exported than a day earlier, or a privileged group has more members no rule put there.
    `sudo syncd unmanaged --last` lists them (`syncd unmanaged` reads the targets again); so does
    the console's **Unmanaged entries** page. For each: adopt it if it belongs to a person syncd
    knows (`syncd adopt --publication <p> --dn '<dn>' --entity <id>`, or **Adopt**); fix the
    source or join the record if the person is known under another key; add a service or
    break-glass account to `unmanaged.ignore`; or disable or remove it in the directory (syncd
    never removes what it does not manage). For a privileged member, remove it in the directory or
    make a rule account for it. From 0.12.0 a member that an access grant accounts for is no longer
    listed; up to 0.11.0 approved members of a privileged group were reported too. The entries alert
    clears by itself a day later. A result marked
    `stopped` could not finish (the target did not answer). See
    [Unmanaged entries](operator-guide.md#unmanaged-entries).

## Passwords

??? failure "`passwords: ... N failed; last failure: ...` in `syncd status`, `SyncdPasswordDeliveryFailures`, or the webhook `password.delivery-failed`"
    A password change was not delivered. The log names the account and DN (`password change not
    delivered`), never the password. `syncd_password_deliveries_total{outcome="failed"}` counts
    failures per publication (new in 0.4.1), and the console's engine page lists them. Usual
    reasons:

    - **The target refused it** (`... refused the password of ...`): its password policy (length,
      history, complexity), or the sync account's access rights. A refused change is reported
      and not retried; the person's next change is delivered.
    - **It waited too long** (`... expired before it could be delivered`): the account was not
      provisioned or exported yet, or the target was unreachable, for longer than
      `passwords.ttl_secs` (a day by default). It is dropped and counted as failed.
      `syncd_password_waiting` climbing before shows which publication was stuck.
    - **It could not be opened** (an empty `publication` label): the change was sealed to another
      password key, such as one from before a restore with new keys, or one retired after a
      rotation (`syncd password rotate-key --retire`). The capture point fetches the current key
      again by itself.
    - **Plain LDAP**: AD takes `unicodePwd` only over LDAPS or StartTLS; from 0.4.0 such a
      configuration is refused at validation, and from 0.5.0 so is one that sends passwords to any
      LDAP directory on another host over `ldap://` without `starttls`, unless
      `passwords.allow_cleartext` (see [Installation and upgrade](#installation-and-upgrade)).

    `sudo syncd password queue` lists what is waiting, with who submitted each change (an agent,
    the self-service page, a control API caller) and the publications it reached; never a
    password (new in 0.5.0).

    See [Password synchronisation](password-sync.md).

??? warning "Password changes are dropped (`SyncdPasswordChangesDropped`, `N dropped (report mode)`)"
    New in 0.4.1. The publication that delivers them is in report mode, which writes nothing,
    passwords included, and they are not kept for later. Put the publication in apply mode, or
    stop delivering passwords through it (`passwords` on the publication).

??? warning "`password keys: stored in the clear` in `syncd status`, or `the password keys are stored in the clear` in the log"
    New in 0.4.1. No passphrase seals the password key and the agents' CA key, so they are plain
    files protected by their mode only, and backups and HA snapshots carry them as they are. Seal
    them: set `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` and restart (see
    [The password keys](operator-guide.md#the-password-keys)). Backups taken before still hold
    them in the clear.

??? warning "`the target refused the initial password; the entry is there without it`, or a dead letter `the initial password was refused 3 times, the last: ...`"
    A `passwords.initial` password (generated or read from the entity) was refused by an LDAP or
    Active Directory target, usually by its password policy. The entry exists without a password,
    and on Active Directory stays disabled. `syncd status` counts it in `initial passwords: N set,
    N refused`.

    From 0.5.0 the engine tries again, a new password each time for `generate` and the entity's
    current value for `from`: at the entity's next change, the next reconciliation, or a minute
    later (two after the second refusal), three attempts in all. After the third the entry is held
    in the dead-letter queue (`syncd dlq`, the console, `syncd_publication_dead_letters`,
    `SyncdDeadLetters`) and tried no more, whatever else is exported for it. 0.4.1 only logged the
    refusal; entries refused before the upgrade are not retried.

    1. Fix the cause: a `generate` shorter, or with fewer character classes, than the target's
       policy asks (`length`, `classes`), or a `from` value the policy refuses.
    2. `sudo syncd retry --publication <p>` makes one more attempt. `syncd discard` gives up: the
       entry stays without a password.

    On SCIM and Entra ID targets the password goes with the create, so a refusal fails the create,
    which is a dead letter retried like any other. From 0.5.0 an entry a drift check adds back gets
    an initial password. `the initial password rule failed; the entry is created without one` means
    the `from` expression failed.

??? warning "Password agents stop delivering after an HA failover"
    From 0.5.0 both engines of a pair answer on the ingest port: the passive one forwards what
    agents send to the active one. In strict control API access that forward needs the certificate
    the passive engine uses listed under `api.access.passwords` on both hosts (the container
    image's file lists `syncd engine`); without it, the active engine logs `refused a password
    request`. An agent enrolled or a key rotated after the last snapshot is lost with the active
    engine: enroll it again. Self-service changes follow the lease from 0.4.1: the console sends
    them to the member that holds it. With sealed keys, an engine with another passphrase does not
    start on the snapshot's keys (above). See
    [Password synchronisation](password-sync.md#high-availability).

??? failure "`syncd password agent add`: `a new agent needs the source it captures passwords for: syncd password agent add <name> --source <connector>`"
    New in 0.5.0. Give the source connector the agent captures for (`--source`, repeated for
    several). The engine takes that agent's changes for those sources only; a change for another
    is refused, never queued, and counted (`password agents: N changes refused for a source their
    agent is not bound to`, `syncd_password_changes_refused_total`). On the agent's host,
    `syncd-capture` says `the engine has this agent bound to no source` for an agent enrolled
    before 0.5.0: bind it with `syncd password agent bind <name> --source <connector>`.

??? failure "`<call> sets passwords: in strict mode it needs a client certificate listed under api.access.passwords on the engine's host, or the control socket`"
    New in 0.5.0. In strict control API access, setting passwords (`syncd password set`, `agent
    add` and `bind`, `rotate-key`, `rotate-agent-ca`, and from 0.7.0 `password reset` and
    `unlock`) is a permission of its own. Run the command with `sudo` on the engine's host, which
    uses the control socket, or list the caller's certificate under `api.access.passwords`.

    From 0.7.0 the console makes such calls too: `ResetPassword` and `UnlockAccount` for **My
    password** and reset links, `AddPasswordAgent` and `BindPasswordAgent` for its **Password
    agents** page. The console shows the refusal; list the console's certificate (`syncd console`)
    under `api.access.passwords` on that engine's host and restart the engine. See
    [Control API access](operator-guide.md#control-api-access).

??? failure "**My password**: `you signed in with a password, which proves nothing here: sign in again with single sign-on or a certificate`"
    New in 0.7.0. A reset or an unlock on **My password** needs proof of who the person is other
    than the password they forgot: a sign-in through single sign-on or with a certificate. Sign
    out, and sign in that way. Without single sign-on or certificates, a manager's reset link is
    the way (**My team**), once `reset_mail_attribute` is set in the governance settings.

??? failure "**My password**: `sign in again first: a reset needs a sign-in less than 5 minutes old in which the identity provider had you sign in again (the page's sign-in link)`"
    The session's proof is more than five minutes old, or the sign-in was not a fresh one. Use the
    page's **Sign in again with single sign-on** (or **with SAML**): it asks the provider to
    authenticate the person again (`prompt=login` and `max_age=0`, or SAML `ForceAuthn`). With a
    certificate, the sign-in itself counts, for five minutes. **Sessions started before the
    upgrade to 0.7.0 never count**: sign in again.

??? failure "Single sign-on, signing in again for **My password**: `the sign-in is not fresh: the identity provider did not say when it authenticated you (auth_time), so this sign-in does not prove who you are: ask its administrator to send auth_time`"
    New in 0.7.0, after the release's review: the console checks the provider's proof that it
    authenticated the person again, the ID token's `auth_time` (OpenID Connect) or the assertion's
    `AuthnInstant` (SAML), and refuses a provider that sends neither. Have the provider's
    administrator send `auth_time` in the ID token (or `AuthnInstant` in the assertion). `the
    identity provider did not have you sign in again (it last authenticated you at <time>): sign in
    again there` means the provider reused its session instead of asking for credentials, and
    the time it gave is older than the console's request (with a minute's leeway for the
    clocks): the provider ignores `prompt=login` or `ForceAuthn`, which it must honour for
    resets. `<auth_time or AuthnInstant> is in the future (check the clocks)`: the provider's
    clock and the console's disagree by more than a minute. See
    [Single sign-on](single-sign-on.md).

??? failure "**My password**: `an administrator has not confirmed that <login> is your directory login: ask them to, on the account's page under Users` (403) (0.10.0)"
    From 0.10.0 a reset or an unlock on **My password** needs an administrator to confirm that
    the console account's username is the person's directory login: the **Self-service** box on
    **Users** (`self_service_confirmed` on `PATCH /api/v1/users/{id}`). Until then the page says
    `An administrator has not yet confirmed that your console account is your own directory
    login`. Accounts from 0.9.4 and earlier start unconfirmed. The username comes from the
    identity provider, so check it is the person's own login before confirming. The manager's
    reset link needs no confirmation. See
    [Password synchronisation](password-sync.md#forgotten-passwords-and-locked-accounts).

??? failure "**My password** says `Password reset is not available here.`, or `password reset is off: no engine takes self-service changes (CONSOLE_SELF_SERVICE_ENGINE)`"
    New in 0.7.0. Reset and unlock go to the engine `CONSOLE_SELF_SERVICE_ENGINE` names, which
    needs `passwords.self_service` (see [Password synchronisation](password-sync.md)). `the engine
    is older than password reset (0.7): upgrade it`: that engine runs a release before 0.7.0.

??? failure "A reset link: `assisted resets are off: set reset_mail_attribute in the governance settings`, `<login> has no <attribute> to mail the link to`, `this link expired: ask for a new one`, or `this link was used already: ask for a new one`"
    New in 0.7.0. A manager (for a direct report, on **My team**) or a holder of `reset_passwords`
    sends a single-use link valid 15 minutes, at most three a person a day, to the address in the
    projected attribute `reset_mail_attribute` names. Set it in the governance settings, make sure
    the person has that attribute, and that mail is set up and allows the address's domain (`the
    link cannot be mailed: ...`); `a reset link needs the console's public address
    (CONSOLE_PUBLIC_URL)`. A link expired or used: send a new one. Nobody sends themselves a
    link (`use My password`).

??? warning "**My password** reports a failure, but the old password no longer works"
    The directory made the change, but its answer was lost (a timeout). Up to 0.11.0 the person was
    told to try again later, and the other targets never got the new password: have the person
    change it again, or reset it. From 0.12.0 the engine signs in once with the new password; if
    that works the change counts as made and is passed on, and if not the person reads that it may
    have been made and what to try. A change that was not made then counts as one failed sign-in in
    the directory. Tested with a simulated directory only.

??? warning "Somebody has different passwords in different systems after `syncd password rotate-key`"
    Up to 0.11.0 `syncd-capture` dropped a change made while it was fetching the new key. The
    person changes the password again. The repair is in the agent: upgrade `syncd-capture` on the
    directory servers to 0.12.0 before the next rotation.

??? warning "`SyncdPasswordKeyOld`, or `SyncdPasswordAgentCertExpiring`"
    New in 0.5.0. The password key is more than a year old: rotate it with
    `sudo syncd password rotate-key` (capture points pick the new key up by themselves; the old one
    is retired after `passwords.rotation_overlap_days`). Or an agent's certificate expires within
    14 days: `syncd-capture` renews in the last third of the certificate's life, so the agent is
    down, cannot reach the engine, or was enrolled with `syncd password agent enroll`, which does
    not renew by itself. Renew it on its host (`syncd password agent renew --dir <dir>`) while the
    certificate is valid; after it expired, enroll the agent again. `syncd password agent list`
    shows each agent's certificate. See
    [Changing the passphrase and rotating the keys](operator-guide.md#changing-the-passphrase-and-rotating-the-keys).

??? failure "`syncd password rekey`: `<file> opens with neither the engine's passphrase nor the new one; nothing was changed`"
    New in 0.5.0. A key file opens with neither the passphrase the engine has (or the previous one
    an interrupted rekey left) nor the new one: the files came from another engine, or the
    engine's passphrase variable names another file. Nothing was changed. An interrupted rekey is finished by running the same command again; the engine still
    opens files sealed with the previous passphrase (`<passphrase file>.previous`) until
    `syncd password rekey --forget-previous`. With the passphrase in
    `SYNCD_PASSWORD_KEY_PASSPHRASE` (a value, not a file) the command cannot change the variable:
    change it and restart the engine. On Kubernetes the Secret is read-only to the engine.

## Backups and restore

??? warning "No recent backup (`SyncdBackupStale`, `backups: ... FAILED <ago>: <why>`)"
    New in 0.4.0. No scheduled backup (`engine.backup`) has succeeded for two intervals, or none
    since it was configured. The reason is in the status line, the log (`backup failed`) and the
    `backup.failed` webhook: a destination that does not answer, credentials that expired
    (`AWS_*` in `/etc/syncd/engine.env`; a web identity token the pod no longer has), a bucket
    policy that refuses the key (`AccessDenied`, `SignatureDoesNotMatch`: a wrong secret or
    session token), a full disk for a directory destination. Fix it, then take one by hand:
    `sudo syncdctl backup --to <the same destination>`. The schedule carries on by itself; from
    0.12.0 a failed backup is taken again after 10 minutes, then 20, 40 and so on, at the latest at
    the next interval, where one failed request to S3 cost a whole interval before.

    On EKS, a Pod Identity association gives syncd no credentials, though earlier documentation
    said so: the engine then goes on to the role of the node. Use an IAM role for the service
    account (IRSA). Up to 0.11.0, with `HTTP_PROXY` set, the engine also asked the proxy for the
    credentials of its cloud role, which usually failed: put 169.254.169.254 into `NO_PROXY` there.

??? warning "`backups: ... OLDER ONES NOT REMOVED`, `SyncdBackupPruneFailed` (0.12.0)"
    The backups are taken, but those beyond `engine.backup.keep` stay at the destination. `syncd
    status` gives the reason: usually credentials that may write but not delete. Give them the right
    to delete, or remove the old backups another way (a lifecycle rule) and leave `keep` out. Up to
    0.11.0 such a backup was reported as failed, although it was there.

??? warning "An S3 backup waits a few seconds before `no AWS credentials: ...`"
    New in 0.5.0. With none of the access key variables, a web identity token or a shared
    credentials file, the engine asks the EC2 instance metadata service for the instance's role,
    last. Off EC2 that answer never comes, and the error follows a short wait. Set
    `AWS_EC2_METADATA_DISABLED=true` in `/etc/syncd/engine.env` to skip it, or give credentials.
    On EC2, give the instance a role that may write the bucket.

??? warning "`syncdctl backup --to`: `the password-key passphrase file ... is inside /etc/syncd: it is LEFT OUT of this backup ...`"
    New in 0.5.0. The passphrase that seals the password keys would otherwise travel in the same
    backup as the keys. Keep a copy apart from the backups (a restore needs it), and move the file
    out of `/etc/syncd`, to `/etc/syncd-keys/` for example, updating
    `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE`. `engine.env sets SYNCD_PASSWORD_KEY_PASSPHRASE, the
    passphrase itself, which is in this backup`: use a file outside `/etc/syncd` instead. On
    restore, `the backup does not hold the password-key passphrase file ...`: put it back from
    where you keep it, or the engine cannot open its keys. See
    [The password keys](operator-guide.md#the-password-keys).

??? failure "`syncd backup`: `a backup carries the whole store: it needs mTLS (api.tls), the control socket, or both api.local_control: true and api.local_reveal: true for the loopback listener`"
    The backup was asked over a plain-text loopback listener that may not take commands or reveal
    values. From 0.5.1 it needs both settings: `api.local_reveal` alone, which 0.5.0 accepted, no
    longer serves backups, HA snapshots or the password queue. Use the installed mutual TLS (the
    default), the control socket, or `sudo syncdctl backup --to`. (0.5.0 said `... or
    api.local_reveal: true for the loopback listener`.)

??? failure "`Backup hands out the password keys: in strict mode it needs a client certificate listed under api.access.passwords on the engine's host, or the control socket`"
    New in 0.5.1. The engine holds password keys (a password key or the agents' CA on disk), so in
    strict access its backups go only to the control socket and to certificates listed under
    `api.access.passwords`. `syncdctl backup --to` then fails with `the engine's backup failed (an
    engine that holds password keys gives its backups, under strict access, only through its
    control socket: uncomment api.control_socket in /etc/syncd/engine/engine.yaml and restart
    syncd)`. Do that: `syncdctl backup --to` runs `syncd backup` as the engine's user, which opens
    the socket. Listing `syncd command line` under `passwords` would work too, but gives the
    `syncd` group the password keys. Scheduled backups (`engine.backup`) are taken by the engine
    itself and are not affected. See [Control API access](operator-guide.md#control-api-access).

??? warning "A backup listing, restore or `--keep` passes over an archive"
    New in 0.5.1: an archive without its manifest (`syncd-<host>-<time>.tar.zst` with no
    `.manifest.json` beside it) is not a backup. A failed backup of an earlier release could leave
    one; 0.5.1's leave none. Delete such archives by hand. Backups are listed, and `keep`
    prunes them, by when they were taken (0.5.0 ordered them by name, so by host first).

??? failure "`syncdctl backup`: `unknown option --sse`, or `--sse, --endpoint, --region and --s3-ca are for an off-host backup (--to)`"
    From 0.4.1, `syncdctl backup --to` and `syncdctl restore --from` take `--sse`, `--endpoint`,
    `--region` and `--s3-ca` and pass them on; 0.4.0's refused them (`unknown option`), and still
    does after a rollback. A host-local `syncdctl backup` (without `--to`) takes none of them.
    Other options are refused. `--to takes a directory or s3://bucket/prefix` means the
    destination is neither.

??? failure "`syncdctl backup --to <dir>`: `the engine's backup failed` (permission denied)"
    The engine's part is written by the `syncd` user, so a directory destination must be writable
    by it: `sudo install -d -o syncd -g syncd -m 0700 /mnt/backups/syncd`. `syncdctl` writes the
    other files there as root. With 0.4.0, the upload of `/etc/syncd` to S3 and the console
    database's dump with `--local-database` failed too; 0.4.1 fixes both.

??? failure "`syncdctl backup --to`: `... failed: backup <name> at <to> is INCOMPLETE (it has the engine's archive, not all of the console's parts): delete its files (<name>.*) there, and take another backup once the cause is fixed`"
    New in 0.5.5. The engine's archive was stored, but adding the console's dump, `/etc/syncd`'s
    archive or the master key beside it failed (a full destination, credentials that lost the
    right to write). No older backup was removed: `--keep` prunes only once every part is stored.
    Fix the cause, delete `<name>.*` at the destination, and back up again. A failure before
    anything was written (`backing up the console database failed (above); nothing was written to
    ...`, `archiving /etc/syncd failed; ...`) leaves the destination as it was.
    `removing the oldest backups at <to> failed (above); backup <name> itself is complete`: the new
    backup is good, and the older ones stay until the next run prunes them.

??? warning "`syncdctl restore --from`: `<name>.<part> was not fetched: ...`, or `the backup has no console master key`"
    Before 0.5.5: a part of the backup (the console's dump, `/etc/syncd`'s archive, the master key)
    could not be fetched; the restore went on without it, and kept what the host had. From 0.5.5 a
    part that cannot be fetched stops the restore there, after the engine store is restored:
    `fetching <name>.<part> from ... failed: ... The engine store is restored; the console
    database, /etc/syncd and the console's master key are not, and the services are stopped. Once
    that is fixed: <the command to run again>`. A part the backup does not have (`<name>.<part> is
    not in the backup: ...`, the dump of a backup taken with `--skip-db-backup`) is a warning, and
    the restore goes on, keeping what the host has. When the engine's own restore fails before it
    touched the store, nothing is changed and syncd is started again; after that, the services
    stay stopped and the output says where the previous store went. Check the S3 options
    (`--endpoint`, `--region`, `--s3-ca`: the ones the backup was taken with) and the destination.
    A backup taken with 0.4.0 has no master key file: the console keeps its own key, which opens
    the restored database's secrets only if it is the same one; copy back the key that belongs
    with the backup if it is not.

??? failure "`syncd restore`: `the engine is running (its control API answers): stop it before restoring`"
    A restore replaces the store, so the engine must be stopped: `sudo systemctl stop syncd`
    (on Kubernetes, scale the engine to 0). `syncdctl restore --from` stops the services itself.

    `the store in <dir> is in use by process N: stop the engine before restoring, ...` (0.12.0) is
    the same for an engine whose control API does not answer: starting, stopping, or run by hand. Up
    to 0.11.0 the restore did not notice such an engine and replaced the store under it. `a process
    in another container or on another host` holds it when no process id can be given.

??? failure "A large backup cannot be restored from S3: the download ends after ten minutes"
    Up to 0.11.0 the whole download had to end within ten minutes. 0.12.0 has no such limit: restore
    with it, or copy the archive to a directory with another S3 client and restore from there.

??? failure "`syncd restore`: `<dir> already holds a store: pass --replace ...`"
    Pass `--replace`, which moves the store there to `<data_dir>/replaced-<time>/`, or restore
    into another `--data-dir`. `syncdctl restore --from` passes it.

??? failure "`syncd restore`: `the backup's store is in format N, which this syncd cannot read`, `no backup found at ...`, or a file that does not match the manifest"
    Install the syncd version the message names (or newer) first. `no backup found`: the
    destination or prefix is wrong, or the credentials see another bucket; `--name` picks one by
    name (`syncd-<host>-<time>`). A file that does not match the manifest is a damaged or
    incomplete backup: nothing was put in place; use another one.

??? warning "`syncd restore`: `the restored password key is sealed: ...`"
    New in 0.4.1. The backup's password key is sealed, and the passphrase this command has is
    missing or does not open it. The engine will not start until `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE`
    names the passphrase of the engine the backup came from. See
    [The password keys](operator-guide.md#the-password-keys).

??? warning "After a restore, the engine runs its old configuration"
    `syncd restore` never writes over the live configuration: the backed-up one is beside it, as
    `/var/lib/syncd/engine/engine.restored.yaml`. `syncd config diff engine.restored.yaml
    /etc/syncd/engine/engine.yaml` says what differs; publish the one you want.

??? warning "After a restore, the console's log says `the engine's store was replaced; its grants are sent again`"
    New in 0.7.0, and expected: the restored engine's store has a new generation, and the console
    sends it every grant again (audited as `governance.delivery.redelivered`); the engine takes
    those it holds as no change. Nothing needs doing. When the engine's files were put back
    another way (a volume snapshot, a copied directory), or only the console's database was
    restored, the console cannot tell: run `syncd-console governance redeliver --engine <name>`,
    and when the database is older than the engine, end the grants it does not know with `syncd
    grants --apply`. See
    [The console and the engine at different points](operator-guide.md#the-console-and-the-engine-at-different-points).

??? warning "After a restore, `recovery required: <connector>/<object> ...`, or the assistant is on again"
    **A Debezium source** (from 0.11.0) does not send again what it sent after the backup. See the
    entry on Debezium under [High availability](#high-availability): the same holds for a restore.

    **The console's database** comes back as it was at the dump, with everything decided then:
    API tokens revoked since work again, and the [assistant](assistant.md) is allowed again if it was
    allowed then. Revoke the tokens again. When the assistant must stay off, set
    `SYNCD_ASSISTANT_ENABLED=false` before the console starts, or stop it right afterwards with
    `syncd-console admin assistant --set off`.

??? failure "The disk or volume with an engine's store is lost, or the store is damaged"
    - **A single engine:** restore its newest backup (`syncd restore --from ... --replace`, or
      `syncdctl restore` for the whole host). Without a backup, make the
      first-load dry run against the targets, then start on an empty data directory: every source is
      read in full and each publication reconciled, and an entry already at a person's DN is updated,
      not added again. The held changes, dead letters and grants are gone; `syncd-console governance
      redeliver --engine <name>` sends the grants again. An entry whose person left meanwhile is not
      removed: `syncd unmanaged` lists it. Have Debezium send its tables again.
    - **One engine of a pair:** give it an empty data directory, the same configuration and the
      same `engine.ha`. It starts as the passive one and pulls a whole snapshot. Do not restore a
      backup onto it while the other is active.
    - **Both:** restore one, or start it empty as above, let it take the lease, then rebuild the
      other.

## High availability

??? failure "Neither engine is active (`SyncdHaNoActive`, `NO ENGINE HOLDS THE LEASE`)"
    New in 0.4.0. Both engines of the pair are up and passive, so nothing is read or exported.
    `syncd status` on either shows the lease's last error (`LEASE ERROR: ...`, and `the lease
    could not be read or renewed` in the log): the lease's database is unreachable or refuses the
    role (the URL, the network, the password, the rights on the `syncd_lease` table), or the
    lease file's file system is not mounted, or the engine may not write the lease file's
    directory (a read-only file system error: the engine's unit lets it write only its own
    directories, and needs the drop-in `syncdctl ha init --lease-path` writes from 0.5.1, or one
    of your own with `ReadWritePaths=`; see
    [What runs where](operator-guide.md#what-runs-where)); or both engines are configured with
    `role: passive`. As soon as one engine can take the lease, it does.

??? warning "`LEASE ERROR: the lease is held under this engine's name (<name>) by another process: ...; waiting for it to expire`"
    New in 0.5.1. Either both engines of the pair have the same member name (`engine.ha.member`,
    or `SYNCD_HA_MEMBER`, the host name by default: two hosts with the same short name, or two
    containers), or this engine restarted after a crash while it held the lease. In the second
    case it takes part again once its old lease expires (`ttl_secs`), and nothing is to be done.
    In the first, give each engine its own name and restart it. 0.5.0 let both such engines hold
    the lease.

??? warning "The snapshots are late (`SyncdHaSnapshotStale`)"
    On the active engine, taking them fails (`taking a store snapshot failed`: a full disk under
    the data directory, say). On the passive one, pulling them does (`pulling a store snapshot
    failed`): the active engine's API unreachable on 7443, a client certificate it does not
    accept, or a name its certificate does not carry. In strict control API access the passive
    engine's certificate must be listed under `operate` on the active host (`cli.crt` on hosts,
    `syncd engine` on Kubernetes, which the shipped files list), and from 0.5.1, when the active
    engine holds password keys, under `passwords` too: the pull then fails with `PullSnapshot
    hands out the password keys: in strict mode it needs a client certificate listed under
    api.access.passwords ...` (or `PullSnapshotFiles`), and the password queue is not followed
    either. List it on both hosts (see
    [Passwords and the pair](install.md#passwords-and-the-pair)). From 0.5.0 the default interval
    is 60 s, so the alert's three intervals pass sooner than with 0.4.1's 300 s. `this engine takes no snapshots: it is not
    the active engine of a pair` means the passive engine reached the wrong one. Until it is
    fixed, a takeover starts from an older store and has more to read and reconcile; nothing is
    lost, except what a Debezium source sent meanwhile (below).

    **A passive engine that never received a first copy.** Up to 0.11.0 the first copy was sent as
    one archive, and with a large store, whose archive takes longer than a few intervals to build,
    it failed every time. From 0.12.0 it comes file by file. Upgrade both engines: a passive engine
    of 0.11.0 still asks for the archive. A first copy that is cut off starts again from the
    beginning.

??? warning "`THE PASSIVE ENGINE IS NOT FOLLOWING THE PASSWORD QUEUE`, or `syncd_ha_password_changes_unreplicated_total` grows"
    New in 0.5.0. On the active engine: the passive engine is down, cannot reach the active one's
    API (the same path as its snapshot pulls), or did not answer within
    `engine.ha.password_replication_wait_ms` (2000). Password changes are still accepted and
    delivered, but one queued and not yet delivered when the active engine is lost, before the
    passive one catches up or the next snapshot, is not delivered by the engine that takes over.
    Bring the passive engine back; it catches up by itself. During an upgrade of the pair, the
    queue is not followed until both engines run 0.5.0. From 0.5.1, in strict access, following
    the queue needs the passive engine's certificate under `api.access.passwords` (above).

??? failure "A Kubernetes lease: `LEASE ERROR` with 403, 404 or a timeout"
    New in 0.5.0, with `engine.ha.lease.kind: kubernetes`. 403: the engine's service account may
    not get or update the Lease (the chart's Role and RoleBinding; check with
    `kubectl auth can-i update lease/<name> --as system:serviceaccount:<namespace>:<account>`). 404
    on a create: the Lease is gone and the account may not create it (`helm upgrade` creates it
    again). A timeout: the pods cannot reach the API server (a NetworkPolicy's egress).
    `kubectl get lease -n <namespace> <name> -o yaml` shows the holder, the last renewal and the
    takeovers. A pod that has just started waits one lease duration before it takes over from a
    holder that is gone. Changing a pair's lease kind needs both engine pods stopped first. This
    backend is tested in kind by the release's CI, not on a cloud cluster.

??? warning "`the pair's lease is lost: stopping the sources and the exports; this engine is now the passive one`"
    This engine could not renew the lease for longer than its TTL (cut off from the lease's
    database, or frozen), and stepped down. Whatever it had left to write was fenced off, not
    written: the other engine plans it again. Check the path to the lease's database. The engine
    carries on as the passive one.

??? warning "Both engines claim to be active (`syncd_ha_active` 1 on both)"
    Only for the moments before the old one notices: an engine checks the lease before every
    export batch (from 0.5.1, every 64 exports) and writes nothing within a second of its expiry.
    From 0.5.5 a chunk still being written at that point is abandoned (`stopped writing: this
    engine's lease runs out`), and writing back after an outage checks the lease before each
    write, so the two do not write together; a write the target had already taken stays, and the
    engine taking over reconciles it.
    If it lasts, the hosts' clocks disagree (the `file` lease is judged by them; keep them in NTP
    sync), or the lease file is not on a file system both hosts share. With 0.5.0, two engines
    with the same member name could both hold the lease; 0.5.1 refuses the second (above).

??? failure "The engine exits while taking a pair over: `taking the pair over: the store could not be released for the received snapshot; restart the engine`"
    New in 0.5.1. The passive engine won the lease, but calls it was still answering held its
    store for more than 30 seconds, so it could not swap the received snapshot in. Rather than
    take over with an older store, it exits (logging `the store is still in use by calls the
    passive engine was answering: stopping ...`). systemd (`Restart=on-failure`) or Kubernetes
    restarts it, and the restart swaps the snapshot in before anything opens the store. Nothing
    is to be done unless it keeps happening: then send the engine's log with a support bundle.

??? failure "A command is refused: `this engine is the passive one of the pair <pair>; <engine> is active: send the command there`"
    Commands go to the active engine. `syncd status` names it. Run the command on its host, or in
    its pod.

??? warning "`the active engine's configuration differs from this engine's and cannot replace it; running this engine's own`"
    After a takeover, the engine kept its own configuration file because its host settings
    (`engine.data_dir`, `api`, `engine.ha`) differ from the active engine's. Publish the
    configuration to both engines of the pair.

??? warning "After a failover, a PostgreSQL source reads its tables in full"
    Expected. A logical replication slot cannot go back past what the old engine confirmed, so the
    new active engine reads the tables in full first (unchanged rows cost nothing), then streams.
    From 0.5.0 password changes queued after the last snapshot survive when the passive engine was
    following the queue (above); the log says `password queue: what the old active engine wrote
    after the snapshot was applied`, or warns that its copy had a gap.

??? warning "After a failover: `taking the pair over: changes the other engine took from Debezium after its last snapshot are not sent again; have Debezium send its tables again (an incremental snapshot through its signal table) to catch up`"
    New in 0.5.5 (the warning; the behaviour is older). Debezium keeps its own position and moves
    on once an engine answered, so the changes the old active engine took in after its last
    snapshot are not sent to the engine that took over, unlike every other source, which reads
    again from the snapshot's checkpoints. The warning names the `debezium` sources. Have Debezium
    send their tables again with an incremental snapshot: insert an `execute-snapshot` signal
    into its signal table (see Debezium's documentation for your connector). The engine skips
    what it already has. Until then, entities changed in that window may be out of date.

    From 0.11.0 the engine also keeps a list of these sources in its store: `syncd status` says
    `needs an operator` and `recovery required: <connector>/<object> since <age> ago: <why>`, the
    console's engine page lists them under **Recovery required**, and from 0.12.0 the alert
    `SyncdNeedsOperator` fires. The same happens after a restore from a backup. The deletion and
    change thresholds of the publications these sources feed hold what they judge meanwhile.

    1. Have Debezium send the tables again, as above, and wait until the snapshot is through.
    2. `sudo syncd approve "recovery <connector>/<object>"`, or **Mark recovered** beside the source.
       The engine does not clear it by itself. Approving without the first step leaves the targets
       without what was sent in the gap.
    3. Check the targets, then approve what the thresholds still hold (`sudo syncd approve
       "publication <name>"`), or let it clear when the sources go quiet.

??? warning "After a failover, grants are sent again: `the engine's store was replaced; its grants are sent again`"
    New in 0.7.0, and expected. The engine that took over has a new store generation, and the
    console sends it every grant again, so that a grant the old engine took after its last
    snapshot is not lost; the engine takes those it already holds as no change. The earlier advice
    to run `syncd-console governance redeliver` after a failover no longer applies. For access
    granted in the console that still has not arrived, `sudo syncd grants` on the active engine
    shows each grant's state and why.

## Webhooks, reports and Git sync

??? warning "Webhook deliveries fail or are retried"
    New in 0.4.0. **Integrations** shows each webhook's delivery log with the error. A delivery
    that gets anything but a 2xx (a timeout, a 5xx, a redirect, which is never followed) is retried
    from a minute, doubling to an hour, for a day, then marked `failed`.

    - `refused by the address rules: <host> resolves to <ip>, a private network address; list
      the host in CONSOLE_WEBHOOKS_ALLOWED_HOSTS to allow it`: a receiver inside your network.
      List it, or set `CONSOLE_WEBHOOKS_BLOCK_PRIVATE_NETWORKS=false`.
    - `<host> is not among the hosts webhooks may go to (CONSOLE_WEBHOOKS_ALLOWED_HOSTS)`: add it
      to the list.
    - `... which webhooks may never go to`: loopback, link-local and metadata addresses are
      refused whatever the settings. From 0.5.5 so are reserved ones (`<host> resolves to <ip>, a
      reserved address, ...`): 192.0.0.0/24, 198.18.0.0/15 (benchmarking, often routed inside a
      network) and 240.0.0.0/4. A webhook saved before 0.5.5 to such an address fails at its next
      send.
    - `the URL must start with https://`, `the URL must not carry credentials`.
    - `connection failed`, a TLS error: the console reaches receivers directly, never through
      `HTTPS_PROXY`. Open the firewall (on Kubernetes, `networkPolicy.egress.extra`), or set
      `CONSOLE_WEBHOOKS_CA_FILE` for a receiver with a private CA.
    - A webhook listed with its URL undecryptable: the console runs with another master key.
      Save the URL again and press **New secret**.

    A receiver that says the signature is wrong must check the HMAC over the raw body, with the
    secret shown when the webhook was created. See [Webhooks](webhooks.md).

    From 0.5.5 a webhook's events go out in order across a retry: while one waits to be tried
    again, the ones raised after it for the same webhook wait too, so a receiver that is down holds
    its own queue back until it answers or the delivery is given up (after a day). Nothing is
    lost; other webhooks are not held up. From 0.12.0 a backlog goes out as fast as a JSON receiver
    answers, and at about one event a second to Slack, Teams and PagerDuty; before, an endpoint got
    about ten events every 30 seconds. A webhook disabled for longer than 14 days loses the
    deliveries waiting for it that are older than that.

??? warning "A scheduled report did not arrive (`report.failed`, **not sent** on the Reports page)"
    The reason is on the Reports page and in the audit trail (`report.sent`, failed):

    - *the owner ... is no longer an administrator or operator* (or disabled, or gone): another
      administrator or operator creates the report again.
    - *outside the allowed recipient domains*, or *needs CONSOLE_REPORTS_RECIPIENT_DOMAINS*: fix
      the setting or the recipients.
    - *e-mail is off (CONSOLE_SMTP_HOST is not set)*.
    - *cannot reach the engine*: the report runs again at its next time, or with **Send now**.
    - *the mail could not be delivered*: the mail server refused or did not answer for a day. See
      the next entry.
    - A share that is missing: the directory must be inside `CONSOLE_REPORTS_SHARE_DIR` and
      writable by `syncd-console`, and the console's unit must let it write there (a drop-in with
      `ReadWritePaths=`).
    - The file is too large for a mail (from 0.12.0): see
      [Reports, lineage and data quality](reports-and-data-quality.md).

    **Send now** runs the report at once with the same checks. See
    [Reports, lineage and data quality](reports-and-data-quality.md).

??? failure "Mail: `<host> does not offer STARTTLS`, `AUTH refused: 535 ...`, `the mail server did not greet`, `the mail server did not answer within 30 s`"
    The console speaks SMTP itself: STARTTLS, or from 0.5.0 TLS from the first byte; AUTH PLAIN,
    or from 0.5.0 AUTH LOGIN.

    - **No STARTTLS offered**: the relay does not support it. Use one that does, SMTPS
      (`CONSOLE_SMTP_IMPLICIT_TLS=true` with `CONSOLE_SMTP_PORT=465`), or, for a relay on this host
      or a private network, `CONSOLE_SMTP_STARTTLS=false`.
    - **Port 465 (SMTPS, implicit TLS)** without `CONSOLE_SMTP_IMPLICIT_TLS=true`: the console
      waits for a greeting that never comes. Set it (0.4.1 did not support SMTPS at all).
    - **`AUTH refused`**: the account or password (`CONSOLE_SMTP_USERNAME`,
      `CONSOLE_SMTP_PASSWORD_FILE`) is wrong, or the mechanism is: `CONSOLE_SMTP_AUTH` is `auto`
      by default; try `login` or `plain`. `the mail server offers neither AUTH PLAIN nor AUTH LOGIN`:
      it needs a mechanism the console does not speak. `CONSOLE_SMTP_PASSWORD_FILE is needed with
      a user name`: set it.
    - **A certificate error**: set `CONSOLE_SMTP_CA_FILE` for a relay with a private CA.

    Queued mail is retried for a day. `SELECT last_error FROM mail_outbox WHERE failed_at IS NOT
    NULL` in the console's database shows what the server said.

??? failure "Git sync: the **Git** card shows an error"
    New in 0.4.0. The card on the configs page shows the last error; **Sync now** tries again.

    - `running git: ...` (no such file): `git` is not installed. The packages only recommend it:
      `apt install git` or `dnf install git`.
    - `git fetch failed (...)`, `git clone failed (...)`: the URL, the deploy key
      (`CONSOLE_CONFIG_GIT_SSH_KEY_FILE`, readable by `syncd-console`), the server's host key
      (`CONSOLE_CONFIG_GIT_KNOWN_HOSTS_FILE`), or for `https://` the token
      (`CONSOLE_CONFIG_GIT_TOKEN_FILE`; `the Git token file ... is empty`). `git ... did not
      finish within 120 s`: the server or the network is slow or blocked.
    - `config.git-refused`: an environment file in Git holds a secret value, or a plain value for
      a key the console keeps secret. Secrets never belong in Git: remove it there, and set it
      under **Integrations** > **Environments**.
    - `<engine> vN not published: ...` (`config.git-failed`): the version did not compile, its
      tests or golden tests failed, or `CONSOLE_PUBLISH_TICKET_PATTERN` is set and the commit
      message carries no ticket. The version stays a draft.
    - `pushing <engine> vN to Git: ... (the branch moved meanwhile? ...)`: with
      `CONSOLE_CONFIG_GIT_PUSH_BACK`, the server rejected the push. Nothing is forced; the next
      pass starts from the branch again.
    - Nothing taken in: an engine named in `CONSOLE_CONFIG_GIT_ENGINES` is not registered yet.
    - **The reason stays on the card** (0.12.0) until a later commit is taken in without an error,
      also when you publish the version by hand meanwhile. The commit is not tried again by itself:
      publish its version from the versions list, or push another commit when there is none. Up to
      0.11.0 the reason was gone at the next look at the repository, a minute later, so look in the
      audit log for `config.git-failed` and `config.git-refused` too.
    - **Nothing more is taken in after the branch was rewritten or the console's clone was lost.** Up
      to 0.11.0 Git sync stopped for good when the last commit it had seen was gone. From 0.12.0 it
      goes on with the last commit that changed the configuration or the environment files
      (`last_commit_gone` in the audit log), and sets the plain values of the environment files
      again, over later changes made in the console.
    - **Commits still come from the old repository after `CONSOLE_CONFIG_GIT_URL` was changed.** Up
      to 0.11.0 the console went on with the clone it had, and sent the old host the new token:
      replace that token. From 0.12.0 it clones the new address (`cloned_anew` in the audit log).
    - `file://` repositories don't work in the container image, which has no shell.

    See [Configuration as code](config-as-code.md).

??? warning "The console's audit outputs are behind (`audit.delivery-failed`, `audit delivery has been failing for N s`)"
    Splunk, the syslog server or the audit file cannot take events. They queue in the database
    and go out in order once the receiver is back; the **Audit log** page's **Delivery** card shows
    each output's backlog and last error. Check the receiver, the token
    (`ENS_AUDIT_SPLUNK_TOKEN_FILE`) and the path to it. `ENS_AUDIT_RETENTION_DAYS` prunes only
    what every output has delivered. See [Security](security.md).

    **Verify chain reports a broken chain.** Up to 0.11.0 it could do so wrongly when the retention
    removed old events while the check ran. Run it again; events missing from the middle are
    reported every time.

## The engine at work

??? warning "`syncd status` starts with `health: needs an operator` (`SyncdNeedsOperator`) (0.11.0)"
    The engine is in a state it will not leave by itself, and the lines below the health say which:
    a source that failed for good, a source that must send its data again (`recovery required`), or
    writes whose outcome is unknown. Each has an entry here. `held: waits for an approval` is an
    entry of [Held changes and change safety](#held-changes-and-change-safety), and `catching up`
    gets back by itself: look into it only when one of its reasons stays. The alert is new in 0.12.0
    and fires after 10 minutes. See [The engine's health](operator-guide.md#the-engines-health).

??? warning "`exports wait for the first full read of <connector/object>; every publication is reconciled once it ends` (0.12.0)"
    A source this engine never read in full (one that a new configuration adds, or any at the first
    start) is still in its first full read, or fails to make it. No target is written until it
    ends, for any publication, and `syncd reconcile`, `full-sync`, `push`, `retry`, `check-drift` and
    approvals of held changes are refused with this message. Up to 0.11.0 the exports did not wait, and could
    clear attributes and delete entries that the new source was to give. What still goes out
    meanwhile is in [Exports wait for a new source's first read](change-safety.md#exports-wait).

    1. Look at the source in `syncd status` and the log: a missing file, a refused credential, a
       database that does not answer. Fix it. A read that fails, or that ends without a record,
       does not count. For a CSV file or a DSML inbox that is empty by right, set `allow_empty:
       true`.
    2. **A DSML inbox** counts once no readable file is left in it and it has brought an entry. When
       its only snapshot failed or was cut short, send another (`syncd reconcile` on the connected
       side, with `full_snapshots: true`). Two engines that read each other's files wait for each
       other: set `allow_empty: true` on one until it has read a file.
    3. **A Debezium table** counts with the last row of Debezium's snapshot, or with the first change
       after it. An incremental snapshot marks no last row: once it is through, change a row of the
       table.
    4. If the source cannot be read soon, publish the configuration without it. Nothing was written
       with the new one.

??? warning "`the engine is busy (<activity>); try again when it is done`"
    A long operation runs: a full sync (after `syncd full-sync`, after a configuration is
    published or, from 0.9.1, at a start with an edited configuration file), a
    reconciliation, or the deletes a full read found. `syncd status` shows
    `busy: <activity> (for ...)`; alert `SyncdEngineBusy` fires after an hour. Commands wait 10 s,
    then are refused rather than queued.

    From 0.8.1 a full sync or a reconciliation answers some commands between its pages instead
    of refusing them: applying a configuration (the console's Save and publish), applying grants
    and inventory reads; from 0.9.0 also the correlation listings, the mismatch report and,
    outside a full sync's recompute, correlation decisions and identity confirmations and
    erasures. Others (a reconciliation, an approval) still wait for it; their message reads
    `the engine is busy (<activity>); <command> waits until it is done: try again then`. From
    0.8.1 saving a configuration that computes nothing differently (comments, the engine's
    intervals, the `api` or `passwords` sections, a connector's deletion threshold, source
    connections, the secrets of target connections; from 0.9.1, also a resolver's
    tuning) starts no full sync. From 0.9.1 a full sync also runs at a start, for
    a configuration file edited while the engine was stopped (see the entries below), and a
    full sync or a reconciliation gives the registry's resolvers a turn between its pages.

    From 0.5.5 the same goes for operations that used to hold commands in a queue behind them,
    with their callers waiting: `exporting after the initial load`, `firing timers and releasing
    held changes`, `writing back a target's changes after its outage` and `delivering password
    changes`. The activity in the message says which. Scripts that send control commands (and the
    console's buttons) meet the refusal more often than with 0.5.4: retry once the operation ends.
    A command whose caller stopped waiting is not run later.

    From 0.5.0 source changes do not wait for a reconciliation, a full sync or a reload: the
    engine takes them in between the operation's pages (queued password changes too). During a
    reconciliation they are exported at once; while a full sync recomputes they are committed and
    exported by the reconciliation that follows. After `syncd apply-config` the log shows `starting
    sources` before the full sync's summary. They still wait for a full read's deletes, the first
    export after an initial load, a drift check, the release of held changes, and the
    reconciliation `syncd approve` runs; they aren't lost in any of these.

    At a million entities on 4 vCPU a full sync takes about 9 s, a reconciliation about 6 s, and
    a reload that changed every entity about 2 minutes; it grows linearly with the store. Wait and
    retry. If it runs far longer, look at the log for errors, at CPU (`top -p $(pgrep -x syncd)`)
    and at disk I/O: rules that read many other entities (`referrers()`, large groups) slow a full
    sync down. Stopping the engine is safe: a full sync resumes where it stopped at the next start.

??? warning "The run loop is stuck (`SyncdLoopStalled`) (0.10.0)"
    From 0.10.0 the engine records when its run loop last went round, at least every second while
    it waits for work (`syncd_loop_last_turn_timestamp_seconds`). The alert fires when it has not
    gone round for 10 minutes while no long operation is under way (`syncd_engine_busy` is 0, and
    `syncd status` shows no `busy:`): the engine answers `syncd status` and its metrics, but one
    turn has not ended. `syncd_source_queue_events` close to `syncd_source_queue_capacity` shows the
    sources' changes piling up behind it.

    1. If the log shows exports still going on, the turn is a large batch for a target that
       answers very slowly: see `target <name> UNREACHABLE` below.
    2. Otherwise the turn is stuck (an export call that never returns, for instance). Collect a
       support bundle (`sudo syncdctl support-bundle`; the log's last lines name the turn's work),
       then restart the engine: each source resumes from its last committed checkpoint.

??? warning "The data directory is filling up (`SyncdDiskSpaceLow`, `SyncdDiskSpaceCritical`, `SyncdStoreBackgroundErrors`, `SyncdStoreWritesSlowed`) (0.10.0)"
    From 0.10.0 the engine reports the space of the file system of `engine.data_dir`
    (`syncd_data_dir_free_bytes`, `syncd_data_dir_size_bytes`) and the store's health. The alerts:
    less than 15 % free for 15 minutes, less than 5 % for 5; a flush or compaction of the store
    failed; RocksDB slowed or stopped writes for 15 minutes. Once the disk is full, RocksDB refuses
    writes: sources stop checkpointing and, 15 minutes later, `SyncdSourceStalled` fires too.

    See what takes the room: the store's files (`syncd_store_sst_bytes`), what compaction has yet
    to rewrite (`syncd_store_pending_compaction_bytes`), and the history's entries in `syncd
    status`. In order:

    1. History, 3 GB to 30 GB per million people: lower `engine.history.keep_days` and run
       `syncd history prune --now`; RocksDB frees the room as it compacts.
    2. A simulation or a rehearsal (`syncd dry-run existing --engine`) writes beside the store
       while it runs, about half the store's size and up to all of it, and removes it when it
       ends: let it finish or cancel it.
    3. Backups to a directory on the same file system: move them elsewhere.
    4. From 0.11.0, the copies of the store that [replay](replay.md#recording) keeps
       (`<data_dir>/replay/bases/`): each can come to the store's size. Lower
       `engine.replay.keep_days`, or raise `base_every_hours`.

    Then grow the volume (see [Growing the engine's volume](availability-and-sizing.md#growing-the-engines-volume))
    or the host's disk. After `SyncdStoreBackgroundErrors`, restart the engine once there is room:
    it carries on from its last commit. `SyncdStoreWritesSlowed` without a full disk means
    compaction cannot keep up with the write rate (a first load on network storage, say); it
    clears when compaction catches up, and if it persists the volume needs more throughput.

??? failure "The engine stops: `cannot record the result of an export to <dn>`, `cannot record the held changes`, `cannot record what was held and written`, or `cannot plan what follows a change` (0.11.0)"
    The store failed a read or a write while the engine recorded what it had just written to a
    target, or what it held back: a full or failing disk, or a stored value that no longer decodes
    (`corrupt stored data`). The message goes on `the run ends without committing it, and the next
    start sends the changes again from the sources' last acknowledged positions`, and the service
    manager starts the engine again. Up to 0.10.2 the engine logged it and went on, and could lose
    track of a write. The last two messages, and the same for reconciliations and commands, are from
    0.12.0: a command that met it answers the error, so run it again after the start.

    Find out why the store failed. For a full disk see the entry above; the text after `corrupt stored
    data` or `rocksdb` says what cannot be read. If the engine stops at the same place again, take a
    support bundle, then restore a backup. A write that was made already is sent once more: an LDAP
    add finds its entry, but a REST service without `rest.find` can have made a resource twice, so
    look there.

??? warning "`SyncdRuleErrors` fires, but the log names fewer failures than the count (0.10.0)"
    From 0.10.0 the engine warns of a rule's first 10 failures a minute, and the next warning
    after those says how many were not logged (`not_logged`); the count
    (`syncd_rule_errors_total`) holds every one. Up to 0.9.4 every failure was logged, one line per
    entity. `RUST_LOG=info,syncd_engine=debug` logs every one.

??? warning "A rule changed in `engine.yaml` did nothing after a restart"
    A flow, a join rule, a view or a publication's `filter` was edited in the file on the host
    while the engine was stopped, and the entities already in the store did not change.

    - **0.9.0 and earlier**: a full sync runs only for a configuration applied through the
      control API (the console's publish, `syncd apply-config`). A file loaded by a restart is
      never recomputed: an entity keeps what the old rules made of it until its records change.
      Run `syncd full-sync`.
    - **From 0.9.1** the engine keeps a digest of what its configuration computes in
      its store, compares at a start, and runs the full sync itself before it starts the sources
      (the next entry). It does not in three cases, where `syncd full-sync` is still needed:
        - **the restart of an upgrade**, the upgrade to 0.9.1 included: the digest is recorded
          with the syncd version, so a new version records it anew (`syncd was upgraded: what
          the configuration computes is recorded anew`) and compares nothing. A store with no
          digest (the first start of 0.9.1) records it and runs nothing;
        - **an engine of an HA pair**: every start of an engine of a pair is a takeover, which
          starts no full sync for this; it warns (`the configuration file computes differently
          from the one this store was last run with; no full sync is started when an engine
          takes a pair over`). Publish the configuration to both engines, or run `syncd
          full-sync`;
        - **single passes**: `syncd run --once` compares and records nothing; the daemon's next
          start finds the change.

??? warning "A restart runs a full sync I did not expect (0.9.1): `the configuration file computes differently from the one the engine last ran with: running a full sync`"
    From 0.9.1, on a single engine, a restart with an `engine.yaml` that computes differently
    from the one the engine last ran with runs a full sync before the sources start: every
    entity is recomputed and every publication reconciled. `syncd status` shows `busy:`, and
    commands are refused or answered between its pages as for any full sync (the first entry of
    this section, which also says how long one takes). Stopping the engine is safe: the full
    sync goes on at the next start.

    What counts is what counts for a configuration applied through the control API: attributes,
    rule packages, objects, views, publications and a target's address. What does not: comments
    and layout, the `api` and `passwords` sections, the engine's own settings (intervals,
    history, cache, backup, HA, signing keys, the license file), a connector's
    `deletion_threshold`, when a source object is read (`interval_secs`, `full_interval_secs`,
    `poll_interval_secs`, `schedule`, `schedule_zone`), the connection of a connector no
    publication writes to, a target's credentials, and a resolver's tuning (`timeout_secs`,
    `concurrency`, `bulk`, `retry_unknown_after`, `unknown_alert_after`, `refresh_after`). A
    publication's thresholds and an object's `mode` do count: a restart used only to load such
    a change now takes a full sync's time.

??? warning "Records stay joined after the join rules changed, and `syncd full-sync` changes nothing (0.9.3)"
    A view's `join` rules, `require` checks, `resolve` entries or registry changed, and records
    are still on the entities the old rules put them on; registry answers the old configuration
    asked for are still used, and the identity ledger still holds the old identities. A full
    sync recomputes each entity's values from its records, but does not take a joined record off
    its entity while that record's own data is unchanged and its keys still find the entity, and
    it keeps joins and unjoins made by hand, the registry's answers and the ledger. That keeps
    identities stable from one configuration to the next.

    When the change is meant to correlate differently, rebuild the view from 0.9.3: publish the
    new configuration (check it with `syncd dry-run first-load`), take a backup (`syncd backup`:
    a rebuild cannot be undone), then `sudo syncd correlation rebuild --view <view>` (or
    **Rebuild view** on the console's Correlation page, for configuration editors). The engine
    restarts, forgets the view's correlation, ledger and registry answers, and correlates every
    record again in a full sync with the sources stopped; entities keep their ids where the
    record that made them projects again. Every publication of the view then holds its deletes
    until approved (see "Deletes held after a rebuild" under
    [Held changes and change safety](#held-changes-and-change-safety)). The whole procedure is in
    [Rebuilding a view's correlation](master-user-record.md#rebuilding-a-views-correlation).

    A rebuild is refused while one of the same view is under way (`view <view> is being rebuilt
    already: its full sync has not finished, or its records still wait for the registry`); for a
    view whose source with `resolve` another view reads too (`source <c>/<o> is asked about
    through a resolver and is read by view <other> too: a rebuild forgets the registry's answers
    for the source, which would change that view's entities as well`); while a long operation
    runs (`a rebuild restarts the engine: ask again once the operation under way has finished`);
    and on a strict host for the command line's certificate (`RebuildView needs the configure
    tier, ...`; see [The command line](#the-command-line)). While a rebuild is asked for or under
    way, `syncd run --once` refuses to run (`view <view> is being rebuilt: a single pass (--once)
    does not run a rebuild; ...`): run the daemon until `syncd status` no longer lists it. If the
    rebuild's full sync fails, the log says `the full sync of a view's rebuild failed; it runs
    again at the next start`, and the engine does not start the sources on a view only part
    rebuilt.

??? warning "A source's first read joins slowly, with the engine on one core for most of it"
    A source's first full read, or the first after a view is added, takes much longer than the
    figures in [Joins and first reads](availability-and-sizing.md#joins-and-first-reads): on
    4 vCPU a joining source loads at about 50,000-75,000 records a second, and one whose records
    each find a few dozen people at about 12,000. Each record is matched against the view's join
    index one at a time, and from 0.5.2 the entities it joins or projects are recomputed in
    batches on every core (`engine.shards`). A record waits for the batch's recomputes, and runs
    alone, when they could change what it finds: a key it joins by arrives with them, it joins by
    a computed attribute, or one of its candidates is among them. A record that finds several
    entities reads each of them and then waits for review.

    1. Join on unique, single-valued keys: an employee id, a GUID. Use an attribute many people
       share (a department, a surname) only next to a unique one in an `all:` rule, never alone:
       alone, each record finds a crowd and waits for review.
    2. Leave out records that can never match at the source: an LDAP object's `filter`, or a
       `query` for a table, without the service and test accounts. A join rule's `when:` keeps
       such a record from being looked up, but it still waits as unmatched.
    3. Load the projecting source before the sources that join it. A record read before its
       entity exists waits, and is joined alone when the entity appears.
    4. Keep `engine.shards` at the number of cores (the default, `0`).
    5. A later full read is quick when nothing changed: records whose staged copy is the same are
       skipped, and from 0.5.2 a record waiting for review is matched again only when the entities
       its keys find, or its source's joins, changed.

    Join rules are in [Sources](configuration.md#sources).

??? warning "The engine uses CPU, and its source database is busy, while nothing changes"
    Idle, the engine uses well under 1% of a core whatever the store's size (0.2% with 500,000
    entities, measured for 0.9.0), and about 3% taking 100 changes a second. More than that with
    nothing changing is often a `delta` object whose `watermark` many rows share. A delta read
    starts from the highest watermark seen before the previous read, inclusive, so that a row
    changed while it ran is not missed (see [Read modes](connectors.md#read-modes)). Every row
    that shares that highest value is read again at every `interval_secs`: a table whose
    `updated_at` was set for all its rows by one bulk update is read in full every time. The
    engine skips those rows as unchanged; the read itself is the cost. In 0.9.0's review, 250,000
    such rows read every 5 seconds cost the engine about 12% of a core, and the database the
    reads.

    1. Use a watermark that rows rarely share: a `rowversion`, a sequence, or a timestamp set
       each time a row changes.
    2. Or give that object a longer `interval_secs`.

??? warning "`syncd validate` warns: `reference R: e.R is not set by any flow or computed attribute`, or `reads X of view W's entities, which no flow or computed attribute of that view sets`"
    New in 0.5.4. Both are warnings: the configuration is accepted, and the engine logs them at
    start and reload (`configuration: ...`). Each names a rule that reads other entities and,
    as configured, finds nothing:

    - `view V: reference R: e.R is not set by any flow or computed attribute of view V; it points
      at no entity`: view V declares R as a reference (a group's `member`), but none of its
      sources flows a value into R, so `ref()`, `refs()` and `referrers(e, "R")` find nothing.
      Add the flow (`member: source.member`).
    - `view V: computed A: reads X of view W's entities, which no flow or computed attribute of
      that view sets; it reads as absent` (or `quality Q:`): the rule reads X of the entities it
      reaches (the groups' `dn` in `referrers(e, "member").map(g, g.dn)`), and view W never sets
      X. Flow it in view W (`dn: source.dn`).

    See [Computing memberOf from groups](rules.md#computing-memberof-from-groups) and
    [Validation rules](configuration.md#validation-rules).

??? warning "`target <name> UNREACHABLE`, alert `SyncdTargetDown`"
    The engine lost its connection to the directory and can't make a new one, or (from 0.5.1) the
    directory did not answer when the engine started or reloaded, and the engine started without
    it (`the directory cannot be reached; starting with it down`). The log says `export target is
    unreachable` and `the directory is still unreachable`. It keeps reading and
    committing its sources; every export to that target fails at once into the dead-letter queue.
    It tries a new connection after waits from 1 s, doubling to a minute.

    1. Fix the directory or the network path. From the engine's host:
       `ldapsearch -H <url> -x -b "" -s base`. A firewall that drops packets looks the same as a
       server that's down.
    2. Once it answers, the engine reconnects within a minute (`connected to the directory
       again`).
    3. Send what failed meanwhile: `sudo syncd retry` (or `--publication <p>`). The next
       reconciliation (`engine.reconcile_interval_secs`, hourly by default) sends the rest anyway.
    4. `syncd dlq` should be empty afterwards. A dead letter that keeps failing has its own error
       (a schema violation, an access right): fix it, or remove it with
       `syncd discard --publication <p> --entity <id>`. From 0.9.3, to remove many at once, see
       "Many dead letters after a target was restored" below.

    With `writeback` on the publication, exports are held instead, failing with `held until the
    changes made in the target during its outage are written back`. When the target is back, the
    engine writes the changes made in it back to the source, then retries the held exports by
    itself. If the write-back keeps failing, the log says why; it is tried again every minute.
    From 0.5.5 commands are refused while it writes back (`the engine is busy (writing back a
    target's changes after its outage)`).

    From 0.12.0 a SCIM or Entra ID target that is down (no answer, `429`, `5xx`) no longer keeps the
    engine from starting: it starts with the target `UNREACHABLE` and writes the others. A refused
    credential or an untrusted certificate still stops the start, and `syncd run --once` needs every
    target. A wrong host name in a new target therefore shows as down too, where the publish used
    to be rolled back. The alert can also fire for a token service that does not answer, and for a
    service that only throttles: the engine then sends nothing until the time the service named,
    ten minutes at most, and other targets go on.

    An add whose [outcome is unknown](#the-engine-at-work) is not sent by a reconciliation or by
    `syncd retry`: see its entry below.

    From 0.6.0 the line ends `(a DSML target keeps its exports for the next file it writes)`: for
    a `dsml` target, see [DSML files across an air gap](#dsml-files-across-an-air-gap) below.

??? warning "A CSV source deletes nothing: `the file has no rows: nothing was deleted (allow_empty: true lets an empty file empty the source)`"
    New in 0.5.5. A file with a header and no rows is far more often a failed export than an
    empty population, so it deletes nothing, with this warning under the source in `syncd status`
    (and `the file has no rows; this read deletes nothing` in the log). If the source really is
    empty, set `allow_empty: true` on the connection. Also from 0.5.5: without a done file, a file
    is read once its modification time is 3 seconds old, and the done file is deleted once the
    read is committed. See [Connectors](connectors.md).

??? failure "A CSV source fails: `line N: a quote (") is opened and not closed before the end of the file (the file was not read)` (0.12.0)"
    A quote in the file is never closed, so the rest of the file reads as one long field. Correct
    the file at the source, from the line named. Nothing was deleted, also with `on_error: skip`.
    Up to 0.11.0 the row could be accepted and everybody in the rest of the file counted as gone.

??? warning "A published configuration rolled back: `the new configuration did not start; restoring the previous one`"
    The engine saved and reloaded the new configuration but could not start with it: an LDAP
    target that refused its bind, or whose certificate it does not trust, a listen address in use,
    a certificate it could not read, or a secret reference (`env:`, `file:`) that doesn't resolve
    on this host. It wrote the previous configuration back and runs that one; nothing was exported
    with the new rules. The console shows the publish as failed and the version stays a draft.
    From 0.5.1 an LDAP or Active Directory directory that is only down does not roll a
    configuration back, nor does, from 0.12.0, a SCIM or Entra ID service: the engine starts with
    it, shows `target <name> UNREACHABLE`, and connects once it answers (`syncd run --once` still
    fails at once).

    If the previous configuration does not start either, 0.5.1 logs `the previous configuration
    did not start either; trying it again` and tries it every 5 seconds, doubling up to a minute,
    until it starts or is stopped (0.5.0 exited). Fix what stops it (the same causes), and it
    starts by itself.

    Read the reason: `journalctl -u syncd -g "did not start" -A 3`. Fix it (often a variable
    missing from `/etc/syncd/engine.env`, then `systemctl restart syncd`), and publish again.

    If the log also says `could not write the previous configuration back`, the engine runs the
    previous configuration from memory while its file still holds the one that didn't start: the
    next restart would fail. Put the previous configuration back in the file first; the console's
    versions list and the backups have it.

    A configuration that starts but then fails mid-run (a rule that errors on every entity) does
    not roll back. Rule errors keep entities' previous values and count in
    `syncd_rule_errors_total` (alert `SyncdRuleErrors`); the log names the rule. Publish a fix or
    the previous version. Before a large change, `syncd simulate new.yaml` (or **Simulate** in the
    console) shows what it would send, without sending anything; `syncd config diff` shows what
    changed by meaning.

??? warning "Deletes are held back: `exceeds the deletion threshold`"
    A source read, or a change of rules or scope, would delete more entries than the threshold
    allows. Nothing was deleted; other changes still flow. `syncd status` lists the scope, the
    count and since when; alert `SyncdDeletesHeld`.

    **A source without a `deletion_threshold`** (0.11.0). From 0.11.0 a full read that finds more than
    half of an object's records gone is held on every source, as if it set `percent: 50`. If a source
    empties in the ordinary course, set `deletion_threshold: { percent: 100 }` on its connector. See
    [Every full read has a guard](change-safety.md#every-full-read-has-a-guard).

    **A streaming source** (syncrepl, a changelog, DirSync, a database stream). From 0.10.2 the hold
    outlives a restart, which reads the source in full and judges again, and `syncd approve "source
    <connector>/<object>"` has the stream read in full and applies what it finds gone. On 0.10.0 and
    0.10.1 the hold vanished at the next restart with the records still in place, and an approval
    applied nothing except on a PostgreSQL stream: after upgrading to 0.11.0 run `syncd reconcile`,
    and see [Deletes held on a streaming source](change-safety.md#deletes-held-on-a-streaming-source).

    **A truncate from Debezium** that is held cannot be released by an approval, because the object
    never reads in full: its deletes wait for the next truncate. Set `percent: 100` on a Debezium
    connector whose truncates should go through.

    **A truncated PostgreSQL table** (new in 0.5.0). A `TRUNCATE` of a table a stream follows is
    read as a full read that finds every row gone, so it lands here when the source connector has
    a `deletion_threshold`, and from 0.11.0 also without one; the source's line in `syncd status`
    also says `warning: truncated at the source ...; read in full, N rows remain`. 0.4.1 ignored a
    `TRUNCATE`. A stream has no next full read coming, so the approval brings one: `syncd approve
    "source <connector>/<object>"` reads the table again at once and applies what that read finds
    gone. Run the same command after repairing the table: the read finds nothing gone and the hold
    clears. Up to 0.10.2, without a `deletion_threshold` on the source, the deletes go through
    (subject to the publications' thresholds): set one before you need it. The publication must
    publish truncates; the engine warns at start (`the publication does not publish truncates`)
    when one made by hand does not.

    Find out why first: a source that came back empty or partial (a wrong filter, a failed view,
    an expired account) is the usual cause, and approving would delete real entries. If the
    source is wrong, fix it; the next full read clears the hold (for a stream or a delta source,
    `syncd approve "reread <connector>/<object>"` from 0.11.0). If the deletes are intended,
    approve them once: `sudo syncd approve "<scope>"`, with the scope exactly as `syncd status`
    shows it. For a publication, that also releases its other held changes (see
    [Held changes and change safety](#held-changes-and-change-safety)).

    **Across a restart** (0.9.3). From 0.9.3 the count is carried across a restart (an upgrade,
    a crash, a configuration reload) when it changed less than an hour before: the log says
    `thresholds: carrying on with the last run's window`, with each publication's counts. A
    mass delete streamed across a restart is held whole, where 0.9.2 judged each half alone. An
    approval given before the restart is not carried on: approve again what the same change
    still brings. After `syncd correlation rebuild`, a publication of the rebuilt view holds
    every delete (see "Deletes held after a rebuild" under
    [Held changes and change safety](#held-changes-and-change-safety)).

??? warning "A source is `RETRYING` or `FAILED`, or keeps restarting (`SyncdSourceDown`, `SyncdSourceFlapping`)"
    The error in `syncd status` and the log (`source failed; restarting it from its checkpoint`)
    says why: credentials, a dropped replication slot, a server that's gone. Restarts back off
    from 1 s to `engine.source_retry_max_secs` (60); a source that ran for a minute starts over at
    1 s. Fix the cause; the next restart picks up from its checkpoint. `sudo syncd test-connection
    <connector>` checks the connection with the same settings and secrets as the service. On the
    passive engine of a pair, sources do not run at all: that is expected.

    A PostgreSQL stream: from 0.5.0 an idle stream is no longer restarted every five minutes. One
    that has heard nothing for a minute asks the server whether it still serves the stream; `no
    message from the server in 60 s, and it has not heard from this stream meanwhile` means the
    connection was dropped on the way (a proxy or firewall idle timeout, a failover). A source
    whose secrets come from a vault (`vault`, `aws_secret`, `azure_keyvault`) reads them again at
    its restart. A REST source the service throttles shows `throttled=` in `syncd status`.

??? warning "A source missed changes, or refuses its position for good"
    A replication slot dropped and made again, a DirSync cookie the domain controller no longer
    takes, a MongoDB server replaced, or a database restored from a backup: restarts do not fix it,
    or the stream goes on without what lies between. From 0.11.0 have it read in full: `sudo syncd
    approve "reread <connector>/<object>"`, or **Read in full again** on the source's row of the
    console's engine page. Unchanged records write nothing, and the deletion thresholds judge what
    is gone. The command answers once the read has started.

    It is refused for a source with `mode: scrape`, which keeps no position; for Debezium, which
    keeps its own (have it send its tables again); for a source being reread already; and for a
    receiver of [signed packages](air-gap.md#signed-packages) (`syncd reconcile` on the sending side,
    with `full_snapshots: true`).

    Sources that may have missed changes under an earlier release, and should be read once after the
    upgrade to 0.12.0, are listed in
    [Upgrading from 0.11.0 to 0.12.0](install.md#upgrading-from-0110-to-0120). A SQL Server stream
    whose database was restored or failed over to an earlier point notices it from 0.12.0 (`the
    checkpoint is past the database's newest change ...; reading everything again`).

??? warning "`warning: N entries have no <anchor> (the anchor): they were not read` (0.11.0)"
    A full read of an LDAP or Active Directory source found entries in scope without the anchor
    attribute. The engine cannot tell them apart, so it skips them, and because one of them may be
    a person it holds already, such a read deletes nothing: a leaver stays until a read that skips
    none. Up to 0.10.2 they were skipped without a word, and then deleted as unseen.

    Find them with the source's base, scope and filter plus `(!(<anchor>=*))`, for example
    `ldapsearch -b ou=People,dc=example,dc=com '(&(objectClass=inetOrgPerson)(!(uid=*)))' dn`. Give
    them the anchor, or narrow the object's filter. A stream reads in full again by itself a day
    later (from 0.12.0) until a read skips none; to have it at once, `syncd approve "reread
    <connector>/<object>"`. On 0.11.0 a stream did not, and could keep leavers for good: read such a
    source once after the upgrade. A database row or a MongoDB document without its anchor is
    different: its record is deleted, as far as the thresholds allow.

??? warning "A source is stalled (`SyncdSourceStalled`)"
    It sent changes, but its checkpoint hasn't moved for 15 minutes. Check whether the engine is
    busy or a target is unreachable (above); neither should hold sources for long. Otherwise the
    engine log around the source's last checkpoint shows what it was doing. A PostgreSQL source's
    replication slot keeps WAL while it is stalled: watch `pg_replication_slots` so the database's
    disk doesn't fill.

??? warning "Memory near the limit, or the kernel killed syncd (`SyncdMemoryNearLimit`, `journalctl -k -g oom`)"
    systemd starts syncd again from its last commit, and it finishes any full sync it was in. The
    usual causes, in order: the store grew past what `MemoryMax` allows (about 1.2 GiB per
    million entities, twice that during the first load); a simulation running beside the engine;
    a large number of held changes, or a very large view in report mode (from 0.5.0 held changes
    are kept in the store and only counted in memory, so this weighs less); a very large
    `engine.cache_mb`. Raise `MemoryMax` (`systemctl edit syncd`) or the host's memory. Don't
    remove the limit. See [Sizing](availability-and-sizing.md#the-memory-limit).

??? warning "The store grew after the upgrade to 0.4.0 or 0.4.1"
    Entity history now keeps the newest `min_per_entity` entries (10) of every entity past
    `keep_days`, and every entry of an entity with a held change or a dead letter (from 0.4.1,
    beyond `keep_per_entity` too). `syncd status`
    shows `history: N entries`. Lower `engine.history.min_per_entity` if the disk is tight, then
    `sudo syncd history prune --now`. See [Entity history](availability-and-sizing.md#entity-history).

??? warning "Entities are quarantined (`SyncdQuarantined`)"
    `syncd status` shows `view people: 3 quarantined (exports held back by a failing rule)`, and
    the console's engine page *Held back by a failing rule*. A computed attribute with
    `on_error: quarantine` (or a data-quality check with `on_error: quarantine`) fails for these
    entities, so the engine holds their exports back rather than write a wrong value. The hold is
    kept in the store, so a restart keeps it; it ends by itself once the rule evaluates again for
    the entity.

    1. List them with the rule and its error: `sudo syncd quarantine` (the engine page shows the
       same).
    2. Fix the source data the rule reads, and the next change to the entity releases it. Or fix
       the rule, publish it, and the full sync that follows releases the entities.

??? warning "`an entry moved or renamed in the target was put back where the publication places it`"
    Or `... was found by its id`, a warning in the log with the DN it was found at. Someone else
    moved or renamed an entry the engine manages. The engine finds it by the target's own id
    (`objectGUID` on Active Directory, `nsUniqueId` on 389, `entryUUID` elsewhere), puts it back at
    the DN the publication computes, and applies the change there. No second entry is added.

    1. Nothing to do, if the move was a mistake.
    2. If the entry belongs somewhere else, change the publication's DN template, or the source
       data it is built from: otherwise the engine puts it back every time.

??? failure "An export fails: `<dn> is held by another entry (its entryUUID is not the one exported there) ...: nothing was written; ...` (0.11.0)"
    The entry syncd manages was moved or renamed in the target, and another entry was then made at
    its old DN. (The id is the target's own: `objectGUID`, `nsUniqueId` or `entryUUID`.) From 0.11.0
    the engine checks the id before it changes an entry it exported, and stops where it cannot tell
    which entry is meant. Up to 0.10.2 the change was written to the other entry. The message says
    where the exported entry is now, or that it is `not found by its id`.

    Decide which entry should have the DN. If the other one should, change the publication's DN
    template or the source data. If the managed one should, move or delete the other. Then `sudo syncd
    retry`. A reconciliation, a full sync or a push does not help: each meets the same entry.

    **Many at once, after the target lost its data.** The entries at the DNs can be ones syncd added
    again itself, when the engine stopped before it had recorded their new ids. Check a few
    (`createTimestamp` and `creatorsName`, or `whenCreated`); if they were made at the time of the
    stop, delete them in the target, then `sudo syncd retry` adds them once more, with their groups.

??? failure "A dead letter begins `outcome unknown: ...`, and `syncd retry` keeps it (`(1 kept: their outcome is unknown; ...)`) (0.11.0)"
    An add to a REST service whose publication has no `rest.find`: the request was sent and the
    answer was lost, or did not carry the id. The service may have made the resource, and a second
    create could make a second account, so the engine sends neither the add nor a later write of
    that entry by itself, not after a restart either. A write that a target gave no result
    for, and a create that an engine of a pair gave up at the end of its lease, are treated the
    same.

    1. Look in the service for the resource, by the key the message names.
    2. If it is there, delete it there, or add `rest.find` to the publication, so that the engine
       can look it up and take it over. If it is not there, there is nothing to change.
    3. Retry that one entity: `sudo syncd retry --publication <p> --entity <id>`, or **Retry** on the
       dead letter in the console. To give up on it: `sudo syncd discard --publication <p> --entity
       <id>`.

    Add a `find` wherever the service can look a resource up by its key: such adds then recover by
    themselves.

??? warning "`the group's members cannot all be told` at the engine's start (0.11.0)"
    The engine rebuilds each computed group's members at a start. Somebody whose person is gone, but
    whose delete, disable or move is held or failed (`gone`), may still be a member in the target,
    and so may somebody the group's filter failed for (`failed`). Until the engine can tell, it
    writes only the members that join and leave, and the owner; it does not replace the member list,
    move the group or delete it. Up to 0.10.2 it wrote the group without those people.

    1. Deletes held: `syncd held <publication>`, then approve them, or put the source right.
    2. Deletes that failed: `syncd dlq`, then `syncd retry`.
    3. A filter that fails: the log says `group filter failed; the membership is left as it is`. Fix
       the expression or the person's data; everybody is evaluated again at `syncd reconcile`.
    4. None of these: `syncd push <publication>` writes the group whole. On 0.11.0 a leaver whose
       entry was disabled or moved aside already kept the group waiting for ever; 0.12.0 does not
       count such a leaver.

??? failure "An export fails: `find <dn> by its id: two entries have it (...)`"
    Two entries in the target share the id the engine looks entries up by: usually an entry
    restored or copied with its id. Remove the one that should not be there, then
    `sudo syncd retry`.

??? warning "A PostgreSQL source fails: `publication <name> lacks <tables>, which <source> follows: changes to them would not stream`"
    The publication exists, from an earlier configuration, and lacks tables added to the object's
    `cdc.watch` since. The engine adds them itself when its role may (the log says `the
    publication lacked tables the object follows; added them`); here it may not. Run the
    statement the error gives (`ALTER PUBLICATION <name> ADD TABLE ...`) as a role that owns the
    publication. The source's next restart picks it up. See [Connectors](connectors.md).

??? warning "A database source fails with `<host>:<port>: no answer within 10s`"
    A PostgreSQL, MySQL or SQL Server server accepted the connection and then did not finish its
    handshake (TLS, login) within 10 seconds: a hung server, or a proxy or load balancer whose
    backend is gone. The source fails and is retried with its usual back-off. MySQL's `no binary
    log stream within 10s` is the same for the binary log request. Check the server, and the path
    to it, from the engine's host. A connection refused at once means nothing listens on the port.
    From 0.9.4 the database calls a stream makes after it connects (MySQL, SQL Server, MongoDB and
    PostgreSQL re-reads and lookups) have a timeout too; before, a server that hung there stalled
    the stream for good.

??? warning "Debezium: `the row has no <anchor> (the anchor) before the delete; capture the table with its old values (supplemental logging, REPLICA IDENTITY FULL)` (0.9.2)"
    A delete event from Debezium carried no value for the object's anchor, so syncd cannot tell
    which record went. From 0.9.2 it answers the event with this error: Debezium's sink retries
    it, or stops, rather than moving past a delete that would then be lost. 0.9.1 skipped it.
    Give the table a replica identity (`REPLICA IDENTITY FULL`, or one that holds the anchor)
    or supplemental logging that carries the anchor in a delete's old values.

??? warning "A REST source read with page numbers: `... (records moved between pages); this read deletes nothing` (0.9.2)"
    A full read paged by page number saw records move while it paged: `the total changed between
    two pages of the read (records came or went)`, `a record was found on two pages of the read
    (records moved between pages)`, or `the read found N records of the M the service counts
    (records moved between pages)`. A record gone from an earlier page moves the later ones back
    by one, onto a page already read, so the read could have missed one and deleted it. From
    0.9.2 the read ends without deleting anything; the next read takes the changes. Without a
    `total`, page-number paging cannot see a record go: give the service's count as `total`, or
    page by `offset` where the service has it.

??? warning "A MySQL or SQL Server source: `the object's columns changed since its query was prepared (it had ...): reading again with the new ones` (0.9.4)"
    A column was added to, dropped from or moved in (`FIRST`, `AFTER`) a table a MySQL or SQL
    Server stream follows. From 0.9.4 the stream checks each result's columns by name and, when
    they changed, fails with this message and reads again with the new columns. Nothing needs
    doing, unless a column the object maps was dropped: then fix the object's mapping.

    **On 0.9.3 and earlier** the stream mapped columns by the positions it saw when it started. A
    column added made the source panic and restart; a column dropped, or added with `FIRST` or
    `AFTER`, shifted every value by one column, so anchors took another column's values and the
    next re-read upserted bogus records and deleted the real ones, for the life of the stream.
    Upgrade before changing the schema of a table a stream follows. Up to 0.11.0 a MySQL stream that
    was behind and caught up over an `ALTER TABLE` could still take another column for the anchor:
    have such a source read in full once after upgrading to 0.12.0. Where it happened, check the
    source's records and entities before approving any deletes held back by a
    `deletion_threshold`.

??? failure "SQL Server with Kerberos: `Kerberos sign-in to MSSQLSvc/<host>:<port>: ...` (0.9.3)"
    A SQL Server connection with `auth: kerberos` (from 0.9.3) could not sign in. The message
    says what failed and what to do; the commonest:

    - `syncd holds no Kerberos ticket: name the service account's keytab in the connection
      (keytab), or keep a ticket in the cache KRB5CCNAME names (kinit, k5start)`;
      `the keytab <path> does not exist`, or `cannot read the keytab <path> (permission denied):
      it must be readable by the account syncd runs as`.
    - `the KDC knows no service principal MSSQLSvc/...`: register the SPN for the account SQL
      Server runs as (`setspn -S`), and name the server in `host` as it is registered (an IP
      address does not work; `syncd validate` warns about one).
    - `no KDC of the realm answered`, or `Kerberos is not configured for the realm`: check
      `/etc/krb5.conf` (or the file `KRB5_CONFIG` names in `/etc/syncd/engine.env`), the realm's
      DNS records, and that port 88 is reachable.
    - `the clocks of this host and the KDC differ by more than Kerberos allows (5 minutes)`:
      synchronize them.
    - `the KDC refused the keytab's key: the account's password has changed since the keytab was
      made; make it again`, or `the keytab holds no current key of the principal`.
    - `SQL Server took the Kerberos ticket, but the principal has no login there, or may not open
      the database`: `CREATE LOGIN [DOMAIN\account] FROM WINDOWS`, and a user in the database.
    - `the environment variable KRB5_CLIENT_KTNAME (set outside syncd ...) names another keytab
      ... and wins over keytab ...`: remove the variable, or make the two agree; a restart does
      not help.

    `kinit -kt <keytab> <principal>` and `kvno MSSQLSvc/<host>:<port>`, run as the `syncd` user,
    check the keytab, the SPN and the domain controllers from the engine's host. `auth: kerberos`
    is refused on an engine started with `--fips` (`auth: kerberos is not available with
    --fips`): sign in with a SQL Server login there, over `tls: verify_full`.

??? failure "A publish or reload is refused: `the Kerberos keytab can only be changed with a restart` (0.9.4)"
    The configuration changes the keytab SQL Server connections sign in with: another keytab,
    the first one, or going back to the system's credentials. Kerberos credentials belong to the
    process and are taken when syncd starts, so a reload could not use the new keytab. Put the
    configuration in the engine's file on the host and restart the engine (`sudo systemctl
    restart syncd`; on Kubernetes, the pod), as for the other settings changed on the host. 0.9.3 took such a configuration, and its connections then said
    `syncd did not start with the keytab <path> ...: Kerberos credentials are taken when syncd
    starts; restart it` until the next restart.

??? warning "A grant from the console is `refused` or `failed` (`syncd grants`, the assignment in the console)"
    New in 0.7.0. `sudo syncd grants` lists each grant with its state (`pending`, `applied`,
    `held`, `failed`, `refused`, `ended`) and why. `refused` grants were not taken, and the detail
    says why: `publication <name> takes no grants` or `takes no membership grants
    (grants.memberships)` (the publication's `grants` settings), `group <dn> is not under
    grants.memberships.bases`, `group <dn> is one of the publication's computed groups: its filter
    decides its members`, or `the entity holds N membership grants already, the most
    grants.memberships.max_per_entity allows` (500 by default; from 0.7.0 ended grants no longer
    count). `failed` is a write the target refused; the entity's next plan tries again. `failed` with
    `publication <name> no longer takes membership grants (grants.memberships): what the grant added
    was not removed` (0.12.0): the grant ended, but its membership is still in the target. Put
    `grants.memberships` back and the engine removes it, or remove the member by hand; up to 0.11.0
    such a grant read `applied`. `held` is an
    export held by a change window, a threshold, a canary or report mode
    ([Held changes](#held-changes-and-change-safety)). See
    [Governance](governance.md#setting-a-publication-up-for-grants).

??? failure "Removing a granted member fails: `...: the group cannot lose its last member (set group_policy.placeholder_member on the publication to hold its place)`"
    New in 0.7.0. The group is a `groupOfNames` (or another class that needs a member), and the
    member the console's grant ended was its last. Set `group_policy.placeholder_member` on the
    publication: the placeholder then takes the last member's place in the same change, and makes
    way again for the next granted member. The grant stays `failed` until then.

??? warning "Dead letters keep growing (`SyncdDeadLetters`)"
    `sudo syncd dlq` lists each failed export with its DN and error. Errors from the target
    (schema, access rights, a missing parent entry) need fixing there or in the publication;
    then `syncd retry`. `syncd discard` removes one you don't want sent, and from 0.9.3
    `syncd discard --all` many at once (see the next entry). On Active Directory, a
    duplicate `sam_account_name` dead-letters; from 0.5.0
    `sam_account_name: { on_conflict: unique }` gives the second holder a counter instead (see
    [Unique sAMAccountName](change-safety.md#unique-samaccountname)). An initial password refused
    three times is a dead letter too (see [Passwords](#passwords)).

    From 0.12.0 some SCIM and Entra ID writes that counted as done fail and are tried again: a grant
    in a SCIM target for a person whose account is not there, a full write of a group while none of
    its members is there yet, and a manager in Entra ID whose account was deleted. They were not done
    before either. A group whose members are all gone for good fails until its membership changes.

    From 0.10.0 an LDAP write the directory refused as loaded (busy, unavailable, or an
    administrative limit reached) is sent once more after a short pause, and only a second refusal
    is a dead letter; the publication's writes in flight at once also narrow while the directory
    says it is loaded, and widen again when it keeps up (up to `max_inflight`). Dead letters with
    such errors on 0.10.0 mean the directory stayed loaded: look at the directory's own load.

??? warning "Entries are missing from a target that lost its data, and `syncd reconcile` or `syncd full-sync` writes nothing back (0.9.2)"
    The target's data was deleted (its database deleted and created again, or restored from an
    old backup). `syncd status` shows nothing wrong, because syncd plans its exports against the
    export state it recorded, not against the live target: every entry is recorded as written,
    so a reconciliation, and a full sync, which recomputes the entities and then reconciles,
    find nothing to do. A drift check (a publication with `drift`) counts the entries as
    missing. From 0.9.2 a change to an entry the target lost adds it again on the way (`an entry
    missing from the target was added again`), except a leaver's; on 0.9.1 such writes failed
    with "no such object". A write whose parent is gone too fails naming it: `re-add <dn>: the
    entry is missing from the target, and so is its parent <parent>; create the parent, or let
    syncd create it (the publication's create_containers, or `syncd push
    --create-containers`)`.

    1. Make the target ready to be written: reachable, with its schema and its suffix.
    2. Push the publication (from 0.9.2). It shows how many entries each publication exported,
       and asks first; without a terminal it needs `--yes`:

        ```sh
        sudo syncd push people_to_ad                       # one publication (or several)
        sudo syncd push people_to_ad --create-containers   # its parent containers created too
        sudo syncd push --all --yes                        # every publication, without asking
        ```

        Or, as an operator of the engine in the console: **Push** on the publication's row of the
        engine's page, or **Push all** in its Run card, each with a **Create missing parent
        containers** choice.
    3. Read the summary per publication, `people_to_ad: 1200 entries pushed (3 groups): 1190
       added again, 10 rewritten, 0 failed`. `syncd push` waits however long the push takes,
       and exits with a failure when an entry failed or a publication's push was refused.
    4. `syncd dlq` lists what the target refused, with the error. Fix the cause and push again:
       `syncd retry` does not write these entries, since their recorded state says the target has
       them. Then clear the dead letters the outage left (next entry).

    A push reconciles first, then writes every exported entry still in scope whole, and the
    computed groups in full; attributes the publication maps that have no value are removed from
    an entry that is there (set to NULL in a SQL row). Not pushed: quarantined entities, entities
    with a change held or pending, and leavers. It does not count against the modification or
    add threshold or a canary, nor wait for the change window. It is refused before anything is
    written for a target that is unreachable or held until a write-back is done, a DSML target
    (with `full_snapshots`, `syncd reconcile` writes a snapshot the far side reads in full), a
    REST target without `rest.find`, and a publication in report mode; with `--all` those are
    named and left out. A target that goes down part way stops the push: what it wrote stays
    written, and the rest waits for a push made again. On Active Directory without LDAPS or
    StartTLS, an entry the push would add is refused (it could not get its password) and goes
    to `syncd dlq`. An entry that names another not written yet (a `manager`) can be refused by
    a directory that checks references: push again once the rest is in.

??? warning "Many dead letters after a target was restored or rebuilt (0.9.3)"
    The dead letters describe writes that failed while the target was down or empty, and no
    longer matter once a restore or a push put the entries back. From 0.9.3 remove them without
    retrying each:

    ```sh
    sudo syncd discard --all                                   # every publication's
    sudo syncd discard --all --publication people              # one publication's
    sudo syncd discard --all --publication people --error noSuchObject   # only those whose last error says so
    ```

    It shows how many dead letters each publication has and asks first; without a terminal it
    needs `--yes`. **Discard all** on the engine's Dead letters page in the console does the
    same, with a publication to choose and an optional error text. Nothing is written to the
    target: an entity whose entry was never written is planned again by the next
    reconciliation (or a push); one whose entry is there and recorded as written has nothing
    more to do. When the target lost data, push first, then discard what is left.

    `--all` keeps, and counts, two kinds that nothing would write again once discarded:
    those **a failed push still owes in full** (or a drift check reverting a missing entry),
    where only the dead letter keeps the write owed: push again once the cause is fixed, or
    discard each with `--entity` if the entry should stay as it is; and those **waiting for
    their initial password**, refused as often as it is tried: set the password, or discard
    each with `--entity`. On 0.9.2 and earlier, dead letters are discarded one at a time
    (`syncd discard --publication <p> --entity <id>`).

## DSML files across an air gap

New in 0.6.0. How the files move is in [Air-gapped synchronisation](air-gap.md), with its
[Monitoring](air-gap.md#monitoring) and [Recovery](air-gap.md#recovery); the settings are in
[Connectors](connectors.md#dsml-files-air-gap).

??? warning "Connected side: `target <name> UNREACHABLE (...) (a DSML target keeps its exports for the next file it writes)`, `SyncdTargetDown`"
    The `dsml` target could not write its file. Its exports stay in the engine's store, in order:
    none goes to the dead-letter queue, no sequence number is used, and the write is tried again
    within a minute (at the next interval, if that is sooner). Once a write succeeds the target is
    up again and nothing is lost; `sudo syncd reconcile` writes what is waiting at once. The log
    says `... could not be written`, with the error:

    - `<dir>: no such directory`: the outbox is gone, or the transfer volume is not mounted. syncd
      never creates the directory, so that an unmounted volume is not filled underneath. Mount it,
      or create it for the engine's user.
    - `<file>: Read-only file system (os error 30)`: the engine's systemd sandbox lets it write only
      its own directories. Add a drop-in with `ReadWritePaths=<the directory>` (and
      `RequiresMountsFor=` for a network file system) with `sudo systemctl edit syncd`, then
      restart (see [What runs where](operator-guide.md#what-runs-where)). `Permission denied`: the
      directory must be writable by the `syncd` user.
    - `<host>:<port> presented ssh-ed25519 SHA256:..., which is not among sftp.host_keys: the server
      is not trusted`: the SFTP server's key is not pinned. There is no trusting a key on first use.
      Compare the key named with the server's own (`ssh-keygen -lf
      /etc/ssh/ssh_host_ed25519_key.pub` there); if it is the server's, add it (or its `SHA256:`
      fingerprint) to `host_keys` and publish. A key that changed without a reason is not to be
      trusted.
    - `sftp.private_key: ... (an OpenSSH Ed25519 or ECDSA key; RSA keys are not taken)`: the
      client is built without RSA. Make an Ed25519 key (`ssh-keygen -t ed25519`) and authorise it
      on the server.
    - `<host>:<port> refused the sign-in of <user> (...)`, `sign-in timed out`, `no answer within
      ...`: the account, the password or key, or the path to the server.
    - `an sftp:// location cannot be used in FIPS mode: the SSH transport's ciphers are not
      FIPS-validated`: use a mounted directory (NFS, SMB, the transfer appliance's share) instead.

    `syncd test-connection <connector>` signs in and lists the directory, to check the fix.

??? warning "Far side: `warning: file N of <prefix> not arrived: <file> and the files after it wait for it (a snapshot of <prefix> after it, or on_gap: continue, goes on without)`"
    A file in the writer's sequence is missing (`files N to M of <prefix>` for several), and
    `on_gap: wait` (the default) holds the ones after it: changes applied without the ones before
    them would leave entries wrong. It goes on by itself when the file arrives. Look for it on
    the way (the outbox on the connected side keeps it unless the transfer removes it, and the
    transfer's own logs). If it is lost for good, run `sudo syncd reconcile` on the connected side,
    whose target has `full_snapshots: true`, and carry the snapshot (`.full.dsml.xml`) across: a
    snapshot of the same writer after the gap holds everything the missing file changed, so the
    source goes on from it, with a warning in the log (`the snapshot after it supersedes them`).
    `on_gap: continue` goes on without waiting, with a warning, and leaves the entries as the
    files say until a snapshot puts them right.

    **An inbox that several writers share.** From 0.12.0 each writer has its own place, so a missing
    file holds up only the writer it belongs to. Up to 0.11.0 there was one place for the whole
    inbox: a file whose name sorted before the last one read was never read, and `after_read: delete`
    or `move` cleared it away. Have that writer send a snapshot.

??? warning "Far side: `<file>: arrived after a file with a later name was read, so not read, and left in place; ...` (0.12.0)"
    Files are read in the order of their names, and this one came too late. Have what it holds sent
    again under a later name or in a snapshot, then remove it. Up to 0.11.0, and still at a start or
    at `syncd run --once`, `after_read: delete` or `move` clears such a file away unread.

??? warning "Far side: the source waits at a file whose `.done` never comes (`done_files: true`)"
    Up to 0.11.0 a marker that could not be written, or that the engine stopped before writing, was
    never written later. From 0.12.0 the connected side writes a missing marker at its next start or
    attempt and shows the target as down while it cannot, and the far side's status names the file
    it waits for. The connected side does not know of files from before the upgrade: check that the
    file is whole, then create an empty `<file>.done` beside it.

??? failure "Far side: `<file> does not match <file>.sha256 (SHA-256 ..., expected ...): the file is damaged or still arriving; replace it to go on`"
    The file is damaged, or the transfer wrote it in place without a temporary name or done
    marker. The source stops at that file, with the error in `syncd status`, until it is replaced
    or removed. Copy it across again from the outbox. The same holds for a file whose XML is cut
    short, a document type declaration, an `anyURI` value or a request a file cannot carry (a
    search): each stops the source with an error naming the file. If the transfer software writes
    files in place, set `done_files: true` on both sides, or `require_checksums: true` here
    (`<file> has no <file>.sha256 (require_checksums): waiting for it` while its checksum is not
    there yet).

??? failure "Far side: `<file> is N bytes, larger than max_bytes (M): raise max_bytes or remove the file`"
    The source reads no file larger than its `max_bytes`. Raise it on the far side's connection
    (at least the connected side's `max_bytes`, which its files and snapshots never exceed), or
    remove the file. On the connected side, a snapshot larger than `max_bytes` is not written (`the
    snapshot is N bytes, more than the connector's max_bytes (M): a snapshot is one file`): raise
    `max_bytes` on both sides.

??? warning "Far side: `warning: <file>: N changes to entries the source does not hold were skipped (a snapshot carries them whole)`"
    A file of changes can only change what the source holds. A modification that brings an entry
    into an object's `filter`, whose other attributes the source never held, is skipped until a
    snapshot carries the entry whole. Select the entries on the connected side and read everything
    on the far side (`filter: (objectClass=*)`, or the object classes alone), and run `sudo syncd
    reconcile` on the connected side to send a snapshot now.

??? warning "Far side: a snapshot deletes nothing: `<file>: the snapshot holds none of the object's entries: nothing was deleted (allow_empty: true lets an empty snapshot empty the source)`"
    A snapshot is read as a full read, but one with no entries for the object, or whose search
    failed (`<file>: the search failed (result code N) ... nothing was deleted`), deletes nothing:
    far more often it is a wrong `base` or `filter`, or a failed export, than an empty population.
    So does, from 0.12.0, a snapshot that ends early (`<file>: the snapshot has no searchResultDone,
    so it may not hold every entry: nothing was deleted`): another tool that writes your snapshots
    must end each search with a `searchResultDone` of result code 0.
    Check the object's `base`, `scope` and `filter` against the DNs the files carry. If the
    population really is empty, `allow_empty: true` lets the snapshot empty the source. Deletes a
    snapshot does make are subject to the deletion thresholds.

## The command line

??? failure "`no configuration file found (looked for syncd.yaml or /etc/syncd/engine/engine.yaml)`"
    `syncd` was run where there is no `./syncd.yaml`, on a host without the packaged
    configuration. Pass `-c FILE` or set `SYNCD_CONFIG`.

??? failure "`cannot read ... (permission denied): run as root (sudo), or as a member of the syncd group`"
    The configuration, `engine.env` and the command line's key are readable by root and the
    `syncd` group only. Use `sudo`, or add the operator to the `syncd` group.

??? failure "`the control API at ... requires a client certificate (mTLS), and there is no cli.crt and cli.key next to ...`"
    The command line's client certificate is missing (for example on a host installed before it
    was issued). `sudo syncdctl cli-cert` issues it; or pass `--api-cert` and `--api-key`, which
    go together (`--api-cert and --api-key go together`).

??? failure "`ApplyConfig needs the configure tier, and this client certificate has operate (api.access on the engine's host)`"
    New in 0.5.0. The host runs strict [control API access](operator-guide.md#control-api-access),
    as every host installed with 0.5.0 does: the command line's certificate reads and operates but
    does not apply configurations, so `syncd apply-config` is refused (on the control socket the
    message ends `which in strict mode only a client certificate listed under api.access.configure
    has`). Publish the configuration from the console. Without a console, and a configuration must
    change now: edit `/etc/syncd/engine/engine.yaml` as root and restart the engine; the status then
    says the engine runs `the file on this host`, and the console reports it. There is no
    break-glass flag. Other commands refused with `... needs the operate tier` come from a
    certificate listed under `read` only.

??? failure "`syncd simulate`: `SimulateConfig needs the operate tier, ...` (0.11.0)"
    From 0.11.0 a simulation needs the `operate` tier of the control API, where `read` was enough. It
    reads the whole store in the one place where dry runs and assessments take turns. Only a client
    certificate listed under `api.access.read` in strict access is affected, such as a monitoring
    system's: list it under `operate` if it should simulate. See
    [Control API access](operator-guide.md#control-api-access).

??? failure "`syncd correlation rebuild`: `RebuildView needs the configure tier, and this client certificate has operate (api.access on the engine's host)` (0.9.3)"
    A rebuild changes how a view correlates, as publishing a configuration does, so it takes
    the `configure` tier, which the command line's certificate does not have on a strict host.
    Use **Rebuild view** on the console's Correlation page (configuration editors), whose
    certificate is listed under `configure`; or list the certificate that runs the command
    under `api.access.configure` on the engine's host.

??? failure "`refused: not asking for a confirmation without a terminal; run again with --yes to push` (or `to discard`, `to rebuild`)"
    `syncd push` (0.9.2), `syncd discard --all` and `syncd correlation rebuild` (0.9.3) show what
    they will do and ask first. Run from a script, a pipe or `kubectl exec` without `-t`, they
    have nobody to ask and refuse. Read what they print, then run again with `--yes`.

??? failure "`syncd grants --apply`: `ApplyGrants needs the configure tier, and this client certificate has operate (api.access on the engine's host)`"
    New in 0.7.0. Applying grants is in the `configure` tier, as applying a configuration is: the
    console's certificate has it, the command line's and the control socket do not in strict
    mode. The console sends grants itself; `--apply` is for tests and recovery. Listing them
    (`syncd grants`) needs only `read`. To end a grant the console does not know (after the
    console's database was restored to an earlier point), list the console's own grants first,
    then apply the `removes` with a certificate listed under `configure`. `grant <id>: ...` names
    a grant of the file the engine could not take (an entity `view:attribute=value` that matches
    no entity, or several), and `<file> is not a grants file` one that does not parse.

??? failure "`syncd inventory`: `--kind members needs --group`"
    New in 0.7.0. A group's members are listed one group at a time: pass its DN (LDAP, Active
    Directory) or its id (SCIM, Entra ID) as `--group`. `publication <name> has no
    grants.inventory: nothing is listed`: set `grants.inventory` on the publication; `the dn of
    <object> has no fixed end: set grants.inventory.account_bases`: say where its accounts are.
    A certificate below the `operate` tier is refused.

??? failure "`this client certificate is not listed in api.access on the engine's host`"
    New in 0.5.0. In strict mode a certificate listed under no tier gets nothing, not even the
    status. Use the command line's own certificate (the default with `sudo`), or list the
    certificate's common name (or `uri:` and a URI SAN) under the tier it needs, then restart the
    engine. The engine logs `refused a client certificate that api.access does not list`. A
    passive engine of a pair that pulls snapshots with its own `engine.ha.peer.cert_file` needs
    that certificate listed under `operate`.

??? failure "`this listener is read-only: commands need mTLS (api.tls), or api.local_control: true`"
    The engine's control API has no `tls` section, and plain-text loopback listeners accept only
    reads. The installed configuration uses mutual TLS; keep it. Similarly,
    `revealing sensitive values needs mTLS (api.tls), or api.local_reveal: true` for `--reveal`.
    In strict mode the loopback listener, like the control socket, stops at `operate`, on top of
    these two settings. From 0.5.1 backups, HA snapshots and the password queue need both
    settings on such a listener (see [Backups and restore](#backups-and-restore)).

??? failure "`the engine has too many commands waiting; try again shortly`, or `the engine is shutting down`"
    The engine's command queue is full, or it is stopping. Retry in a moment; check `systemctl
    status syncd` if it persists.

??? failure "`syncd quality` exits 1"
    By design: it exits 1 while a check of severity `error` fails, so scripts and CI can stop on
    it. `syncd config diff` exits 1 when the two configurations differ, and 2 on an error.

??? warning "`syncd quality --list` ends `... more: --after <view>/<entity>` with fewer entities than `--limit` (0.9.4)"
    From 0.9.4 a quality listing reads at most 20,000 entities per call, so a check that few
    entities fail answers in bounded time; before, such a listing scanned the whole view in one
    call. The last line gives the position to go on from: run the same command with
    `--after <view>/<entity>` for the next page, until no `... more` line comes. A page may hold
    fewer entities than `--limit`, or none. Against an engine older than 0.9.4, which gives no
    position, the line reads `... more (raise --limit)`. Scripts that read the listing should
    follow the position. The
    console's Data quality page does the same with **More**.

??? warning "Prometheus gets nothing from the engine"
    Metrics are off unless `api.metrics_listen` is set in `/etc/syncd/engine/engine.yaml`, and it
    cannot be set from the console. Set it, restart syncd, and check the log for `metrics
    listening`. In the shipped alert rules, `SyncdEngineDown` expects the scrape job to be called
    `syncd`, and from 0.12.0 so does `SyncdEngineMissing`, which fires after 5 minutes without any
    engine to scrape under that name: change it in both when your job has another, and load the rules
    only where an engine is scraped. `SyncdConsoleDown` (0.12.0) expects `syncd-console` for the
    console's metrics. See [Monitoring](operator-guide.md#monitoring).

## The master user record

From 0.9.0. The source repository's `docs/RUNBOOK.md` has an entry for each alert
below; the guide is [Master user record](master-user-record.md). Entries marked 0.9.1 apply
from that release.

??? failure "Records got no identifier after `resolve` was added (0.9.0): `0 records waiting`, no call, nothing published"
    The sources were loaded before `resolve` was added to their object (or its arguments, a
    lookup table they name or a hash key changed), and they are read as a stream or by delta
    reads. In 0.9.0 a record is asked about only when its source sends it, and a stream resumed
    from its checkpoint and a delta read send only what changes: the staged records are never
    asked about. `syncd status` shows `resolvers: 0 records waiting` and no call, the entities
    never get their identifier, and a publication with `filter: has(e.muid)` publishes nothing.
    A full sync does not ask either.

    - **Upgrade to 0.9.1.** Its first start looks through the
      staged records of every source with a `resolve` and asks about those with no answer; later
      a start with a new or changed `resolve`, every full sync and `syncd resolver ask
      <connector/object>` do. See
      [Adding a registry to sources already loaded](master-user-record.md#adding-a-registry-to-sources-already-loaded).
    - **On 0.9.0**, switch the source to `mode: scrape` for one read, which sends every record,
      then switch it back; or change each record at the source, so that the stream sends it.

??? warning "Two entities for one person, both exported to one entry: `two entities are exported to one entry`"
    Two sources with `project: true` join only on the registry's identifier, and each projected
    an entity per person while the records had no identifier to join on: the sources were loaded
    before the registry was added, or the registry did not know the person yet. In 0.9.0, when
    both records then get the same identifier, nothing joins them unless the view has an
    `identity` ledger: two entities with one MUID, each holding one source's attributes, both
    exported to one entry, so only one source's values show. The log warns `two entities are
    exported to one entry: their DNs collide, or one replaced the other at its source`.

    From 0.9.1 a record alone on the entity it projected joins the entity its join
    rules find now, when that is exactly one other entity it may join; the entity left empty is
    deleted, and many such deletes cross a publication's `deletion_threshold` and wait for
    `syncd approve`. A record an operator gave an identity of its own stays. 0.9.0 has nothing
    that joins them afterwards by itself; a view with an `identity` ledger moves the records by
    its key and does not get into this state, in both releases. `syncd validate` of 0.9.1 warns
    about such a view ("... create entities and join only on the registry's answer ..."): give
    the sources a second join rule they share (national ID and type), or a `require` on the
    identifier, if the two entities should not exist meanwhile.

??? warning "`SyncdRegistryHeldNotAsked` (0.9.1): records are held for the registry but not asked about"
    `syncd status` shows, under a view, records waiting with the reason `registry`, while its
    `resolvers:` line says `0 records waiting`, no resolver is `FAILING` and no source line says
    its staged records are being looked through. The records may not join until the registry
    has answered for their current values, and nothing is asking it: they are in no resolver's
    queue. It should not happen.

    1. Find the source: `syncd correlation waiting --view <view> --reason registry`. Its line
       under `resolvers:` shows how its records stand (`staged`, `known`, `unknown`, `waiting`).
    2. Look at one record: `syncd correlation explain --view <view> --source <connector/object>
       --anchor <anchor>`. A record held as `registry` with `queue: not waiting for an answer`
       is the case of this alert.
    3. Have the source's records asked about: `syncd resolver ask <connector/object>`. It
       returns at once; the source's line says `its staged records are being looked through`
       until the look is done, then the records show as `waiting` and are answered. No restart,
       full sync or change of the source's mode is needed.
    4. If the records wait again after that, keep the output of `syncd correlation explain` for
       one of them and the engine's log around the look (`staged records looked through for ones
       to ask the registry about`), and report it: it is a fault in the engine.

    The alert, the two commands and the lines per source are 0.9.1's. A record that is joined
    already and has no answer is not this case: it is not held, and 0.9.0 shows nothing for it
    (the entry above).

??? warning "A whole source shows `unknown`, or \"N records have nothing to ask the registry with (every argument is empty)\""
    The arguments of the object's `resolve` read attributes the records do not have, so the
    registry is asked with NULL: an attribute misspelt, or, for an LDAP or Active Directory
    object, one that is not in the object's `attributes` list, which the directory then never
    sends. In 0.9.0 such a record is asked about with every argument NULL, answered unknown and
    asked again every `retry_unknown_after`, for ever: the whole source counts as `unknown to the
    registry`, and `SyncdResolverUnknownAgeing` fires. From 0.9.1 no call is made
    for it: it joins without the identifier, is counted apart on its source's line, and the log
    warns once per source and start. `syncd correlation explain` (0.9.1) shows which arguments
    are NULL, never their values. Fill in the values at the source or correct the arguments
    (add the attribute to `attributes`): the record is then asked about as any other. 0.9.1's
    `syncd validate` warns about an argument that reads an attribute an LDAP object does not
    list, and refuses a `resolve` whose arguments are all `null`.

??? warning "An entry was not removed although its entity left the publication's `filter` (0.9.1)"
    From 0.9.1 an entity that no longer passes the filter keeps its entry while the registry is
    asked about one of its records: one with no answer for its current values (a call under
    way, a call that failed, a registry that is down), or one of a source whose staged records
    are still looked through. The log says how many a pass left: `removals held back: their
    entities wait for the registry publication=<name> removals=N`; `syncd status` does not show
    them, only how many records wait for the registry and for how long. When the answer comes
    the entity is planned again: it stays, or it is deprovisioned if it is still out of the
    filter. **This holds for leavers too**: a leaver the filter takes out keeps the entry for as
    long as one of their records waits for an answer, so get the registry answering (the next
    entry). A record deleted at its source, an
    emergency termination and an entry already leaving by a staged `deprovision` are not held.
    0.9.0 removes such entries at once, and adds them again when the answers arrive.

??? warning "People in two sources do not become one entity"
    A record joins the one entity its join rule finds, when that has no record of its source yet.
    `syncd correlation explain --view <view> --source <connector/object> --anchor <anchor>` says
    what each rule finds, and from 0.10.1 what keeps the record from it:

    - **`it has a record of this source already (<anchor> on entity <id>)`**, waiting as `ambiguous`:
      two records of the source have the same identifier (a second account, a row twice, a registry
      that gave it twice). Correct the source or the registry; the waiting record joins by itself
      once the other is gone.
    - **`it holds another value of the must_agree attribute <attribute> than the record`**, waiting as
      `conflict`. When it adds that the two differ only in letter case or in what `normalize` drops,
      every person in both sources waits this way: a join rule ignores letter case, `must_agree` does
      not. Flow the attribute in one form from every source (`uid: lower(source.uid)`) and publish.
      Where case tells two people apart, set `case_insensitive: false` on the join rules instead.
    - **Nothing waits, and there are two entities.** Two values that look the same can differ in a
      space or in how an accent is written: add `normalize: [trim, nfc]` to the join rule. Or the
      people were loaded before the view had its join rules. Rebuild the view in both cases
      ([Rebuilding a view's correlation](master-user-record.md#rebuilding-a-views-correlation)).

    Up to 0.11.0 a record that fitted two people went on waiting as `ambiguous` in a view with
    `must_agree` when only one of them was left; from 0.12.0 it joins.

??? failure "syncd's own registry gives no identifier: `issuance is suspended: ...`, or `authority \"...\" is not activated` (0.11.0)"
    New people wait with a record error, and are asked about again every 5 minutes; people the
    registry knows join as before. `sudo syncd registry status --resolver <connector/name>` shows
    the state:

    - **Not activated:** the authority waits for its decision record and a restore test. Once they
      are approved: `syncd registry activate --resolver <connector/name> --decision-record <ref>
      --restore-evidence <ref>`.
    - **Suspended by itself:** its database was restored, copied or failed over, or an engine has
      used identifiers it no longer has (`the registry is behind what an engine saw`). Do not
      activate it straight away. List the identifiers the targets hold, run `syncd registry
      reconcile --resolver <connector/name> --known <file> --evidence <ref>`, check the status, then
      activate: otherwise an identifier could be given twice.
    - **Suspended by hand** (`syncd registry suspend`): activate it again once the reason is dealt
      with.

    See [syncd's own registry](master-user-record.md#own-registry).

??? warning "A person with a provisional identifier is not published: `a link proposal waits for a decision` (0.11.0)"
    With `registry.external`, the external registry now names another identifier for this person than
    the one syncd holds. syncd changes nothing until somebody decides.

    1. `sudo syncd registry proposals --resolver <connector/name>` lists the proposals (`syncd
       registry status` counts them as `pending links`).
    2. Check with the external registry's owner that it is the same person. Then `sudo syncd registry
       decide --resolver <connector/name> --proposal N --link --note "<why>"`, or `--keep` to keep
       the identifier held. A proposal whose record changed since is refused as stale: list again.
    3. After `--link`, `sudo syncd resolver ask <source> --all` has the engine take it at once.

    See [Stewards of a registry](master-user-record.md#stewards).

??? failure "Records wait with the reason `registry`; `SyncdResolverFailing`, `SyncdResolverNoRecentSuccess` or `SyncdResolverWaitingAgeing`"
    The registry's stored procedure has not answered for the records' current values. `syncd
    status` gives each resolver's last error (`FAILING: ...`), last success and call times; `syncd
    resolver call <connector/name> <arg>...` (`NULL` for NULL) tries one call from the engine's
    host. Usual causes: the database is down or unreachable, the login was refused or lacks
    `EXECUTE` on the procedure, calls take longer than `timeout_secs`. Calls back off from 5 s to
    5 minutes; nothing needs restarting once the registry answers. Joined records keep their
    last answer meanwhile. Waiting without failures: the resolver cannot keep up; raise
    `concurrency`, index what the procedure looks up by, or give it `bulk`. `bulk procedure
    disabled (...)` in the last error: the bulk procedure refuses records the single one answers
    (a missing permission or table type, a bug); the single procedure is used and bulk is tried
    again every 5 minutes. Errors name SQL Server's error number, procedure and line, never the
    values (`[value]`).

??? warning "`N record errors (last: ...)` under a resolver"
    The registry answered some records with an error of their own: two different identifiers for
    one record (fix the registry's data), values it refuses, or, in 0.9.0, a single call that
    timed out while others were answered. They are asked again every 5 minutes and wait
    meanwhile; the resolver is not failing. No shipped alert watches them:
    `syncd_resolver_request_errors_total` counts them.

    From 0.9.1 a single call that timed out while others were answered is a slow
    call, counted apart (`N single calls timed out while others were answered (asked again
    shortly)`; `syncd_resolver_slow_calls_total`): its record is asked about again after a
    second, then 2, 4 and so on up to 5 minutes while its call keeps timing out. A few: the
    registry was slow for a moment. Many, or the same records again and again: the procedure is
    slow for some values (look at its plan and its indexes), or `timeout_secs` is too short.
    `syncd correlation explain` says when such a record is asked next.

??? warning "`SyncdResolverUnknownAgeing`: records unknown to the registry"
    The registry answered that it does not know these records for longer than the resolver's
    `unknown_alert_after`. They are not held for it: they joined (or wait) on their other join
    rules, without the identifier, and an identity without one is not published when the
    publication filters on it (`has(e.muid)`). Have the registry create the identifiers, or
    correct the values it is asked with; the records are asked again every `retry_unknown_after`.
    `syncd status` counts them (`N unknown to the registry`, and how many for too long), as do
    the metrics `syncd_resolver_unknown` and `syncd_resolver_unknown_ageing`; no command lists
    them by name (records joined without the identifier are not in `syncd correlation
    waiting`). From 0.9.1 `syncd resolver ask <connector/object> --unknown` asks
    about a source's unknown records now, without waiting for `retry_unknown_after`, the lines
    per source under `resolvers:` say which source they are of, and records with nothing to ask
    the registry with are no longer among them.

??? warning "Records wait as `conflict`; `SyncdUnmatchedConflict`; an entity quarantined for a `must_agree` attribute"
    The record's join rules find only entities holding another value of a `must_agree` attribute
    (a MUID) than the registry gave the record; or an entity's records came to disagree, and it is
    quarantined (the quarantine names the attribute, not the values). Correct the registry or the
    source, unjoin the record that brought the wrong value, or give the record its own identity:
    **New identity** on the Correlation page, or `syncd correlation new-identity --view <view>
    --source <connector/object> --anchor-key <hex>` (a projecting source only).

??? warning "Records wait as `reused`; `SyncdIdentityKeyReused`; webhook `identity.key-reused`"
    The record brings a key the identity ledger has with another fingerprint (national ID). A
    key is never given to another person. `syncd identity show <view> <key>` gives the key's
    story. Another person: correct the registry or the source. The same person, with a corrected
    value: **Confirm key** on the record on the Correlation page, or `syncd identity confirm
    <view> <key> [--reason <why>]` (`--reason` is needed under `correlation.require_reason`:
    without it, `view <view> requires a reason for each correlation decision`). On a view with
    `correlation.four_eyes` the command is refused: **Confirm key** then proposes the
    confirmation, and another operator approves it.

    **Every person both sources hold waits as `reused`** (or, from 0.9.1, is held): the two
    sources write the fingerprint value differently beyond spaces, punctuation and case (a lost
    leading zero, a prefix, a hash in one flow). Do not confirm them one by one: make both
    sources flow the same value in the flows of the fingerprint attribute (see
    [Keys are never reused](master-user-record.md#keys-are-never-reused)).

??? failure "0.9.0: joined records left their entities, and entries were deprovisioned, when the registry's answers arrived"
    The view has `identity.fingerprint`, and a record that was joined already came to bring the
    key of another live identity with another fingerprint: the sources were loaded before the
    registry knew the person and both were answered in one batch, or the registry moved a record
    to a live key. 0.9.0 takes such a record off its entity to wait as `reused`; alone on it,
    the entity is deleted and its exported entry deprovisioned, for every such person when two
    sources write the fingerprint value differently. From 0.9.1 the record stays on
    its entity, which is held for an operator (the next entry), its entry as it was. Make the
    sources flow one form of the value; the records then join their identities. Going back to
    0.9.0, an entity 0.9.1 holds this way is treated as 0.9.0 treats it when it next changes.

??? warning "`syncd quarantine`: `held for the identity key <key>: ...`"
    The registry moved an entity's records to another key (a merge), but an operator decided
    about one of them (joined, projected or unjoined it by hand), or the records' join rules do
    not match the entity they would move to. Nothing is moved over an operator's decision. Join
    or unjoin the records as they should be; the hold is lifted when the entity is looked at
    again. `syncd_identity_held` counts them.

    From 0.9.1 a second reason holds an entity: `its record <source> <anchor> brings
    the key with another fingerprint than the ledger's; it stays joined, and takes nothing of the
    key. ...`. A joined record came to bring the key of another live identity, with another
    fingerprint (0.9.0 took it off its entity). The entry stays as it is. The hold is lifted
    when the fingerprints agree (the value corrected at a source, or in the flows) or the
    registry gives the record another key; `syncd identity confirm <view> <key>` confirms the
    key if it is the same person, except under `correlation.four_eyes`, where it is refused and
    the console proposes a confirmation only on a record that waits.

??? warning "`SyncdEscalationAgeing`: a record has waited too long for a decision"
    `syncd correlation waiting --view <view> --reason <reason>` lists the records (the
    Correlation page filters by reason). Decide them (join, new identity, or dismiss them in a
    CSV of decisions), or fix the data. A dismissed record still counts in the metric and the
    alert until it joins or goes. The thresholds are in `syncd-alerts.yaml`: `conflict` and
    `reused` 1 day, `ambiguous` and `require:` 3 days, `no-match` 7 days.

??? warning "`SyncdSourceDuplicates`; records wait as `duplicate`"
    Two or more records of one source share a join key (two rows of one person, or a mistyped
    national ID). `syncd correlation duplicates --view <view>` or the Duplicates card of the Data
    quality page lists the groups. Fix the source; held records are released at once. A record
    that joined before its duplicate arrived stays joined: check it joined the right identity.
    If the source cannot be fixed soon, set `duplicates: report` and decide on the Correlation
    page.

??? failure "`view <view> requires four-eyes for correlation decisions: propose the decision in the console, where another operator approves it`"
    The view has `correlation.four_eyes`: `syncd correlation accept`, `new-identity`, `unjoin`
    and `syncd identity confirm` are refused, and so are the console's direct joins and key
    confirmations (409).
    Propose the decision on the Correlation page (or the entity page, or a CSV), and have another
    operator approve it.

??? failure "A proposal ends `failed`: `the decision's approval is refused: ...`"
    The engine did not accept the console's signature: it does not trust the console's
    configuration signing key (add it to `engine.config_signing_keys`; see
    [Signed configurations](security.md#signed-configurations)), the approval expired (10
    minutes), or the record, entity or reason changed since it was proposed. Look at the record,
    then propose again. A proposal left `pending` after an approval was not sent (the engine was
    unreachable, busy or stopping): approve it again. One `unknown` lost the engine's answer: the
    entity's history says whether it was applied (`approved by ... signed by key ...`).

??? failure "`... needs an engine of 0.9.0 or later` (409)"
    The console is 0.9.0 and the engine is older: it does not report the
    `correlation-decisions-v1` capability, and would ignore reasons, approvals, dry runs and
    splits. Upgrade the engine.

??? warning "`a hash key is another key than when the engine last ran`; `syncd run --once`: `a hash key was rekeyed ...`"
    A key of `hash_keys` reads differently than at the last start: every value made with it
    changes, and the engine runs a full sync that recomputes every entity, with the sources
    stopped until it is done. If it was not planned (a key file replaced or lost, a secret store
    returning another version), stop the engine, put the right key back and start it again. If
    it was, follow [Changing a hash key](master-user-record.md#changing-a-hash-key-rekeying).
    `syncd run --once` refuses to run until the daemon has finished that full sync.

??? failure "A dead letter: `... holds another identity's <attribute> ...; it is not adopted`"
    The publication's `adopt.key` found an existing entry holding another identity's key (a
    retired person's entry, a reused employee number). Nothing changed in the directory. If the
    entry is another identity's, leave it and correct the `match` attribute on one of them; if it
    is this person's after all, take it over with `syncd adopt --publication <p> --dn '<dn>'
    --entity <id>`, then `syncd retry`. "more than one existing entry matches" means several
    entries match `adopt.match`: remove or correct the extra one.

??? failure "The first-load dry run: `another first-load dry run is running (<dir> is locked)` (0.9.1: `another dry run is running`), or the console answers 503 after nine minutes"
    One dry run runs per directory, and one at a time in the engine (with the simulations). From
    the console it is given nine minutes (`the engine did not answer within 540 s`): run a long
    one with the command line, `syncd dry-run first-load <file>`, which has no such limit. It also
    stops, incomplete and exiting non-zero, past `--max-records` (2,000,000), with less than
    `--min-free-mb` free where its scratch store is, or when a resolver failed three times in a
    row. From 0.9.1 the message reads `another dry run is running (<file> is
    locked): a first-load dry run or a rehearsal, one at a time in a directory`: a rehearsal
    (`syncd dry-run existing`) holds the same lock.

??? failure "The rehearsal (0.9.1): `syncd dry-run existing` refuses to start, or ends `complete: no`"
    - `an engine runs on the store in <dir> (process N): ask it for the rehearsal (--engine), or
      stop it first`: without `--engine` the command rehearses on a stopped engine's store or a
      restored backup.
    - `refused: a rehearsal of another configuration than the running one needs the configure
      tier: it calls the registry with the environment's secrets`: with `--engine`, a file is
      sent as a candidate configuration. On a host in strict control API access the command
      line has `operate` only: rehearse the new file offline (the engine stopped, or a restored
      backup on another host), or with a certificate listed under `configure`.
    - `two configurations given: <file> (-c) and <file>; a dry run reads the one it is given
      (drop -c)`: without `--engine`, name the file or `-c`, not both.
    - `the store holds N records, more than the 2000000 a rehearsal opens a second engine for
      ...`: raise `--max-records` (`SYNCD_DRY_RUN_MAX_RECORDS`; in the engine's environment with
      `--engine`) when the host has the memory for both engines, or rehearse on another host
      against a restored backup.
    - Too little disk: it needs the store's size free where its copy is made (the data
      directory, or `--scratch-dir`), and `--min-free-mb` beside it.
    - `complete: no (resolver <name> was left: failed 3 times in a row: ...)`: the registry did
      not answer (see the entry on records that wait with the reason `registry`, above); also
      when `--max-seconds` ran out, the
      disk got below `--min-free-mb`, or it was interrupted. The command then exits non-zero,
      and the publications are planned with the answers there are.

??? warning "`syncd mismatches` lists values that look the same"
    The report compares exact values: `111-11-1111` and `111111111` disagree even when a join
    normalizes them. Normalize them in the flows if they should agree.

??? failure "After going back to 0.8.1 with the store kept (a package downgrade, a restore of the programs alone), the engine fails reading records: `trailing bytes`"
    A view used `precedence.survivorship` with `most_recent` under 0.9.0, which stamps staged
    records in a way 0.8.1 cannot read. `syncdctl rollback --keep-data` refuses such a store
    (`the engine store holds staged records with the instants their values changed
    (record-stamps ...), which syncd 0.8.1 cannot read`), but a package downgrade does not
    check. Restore the store's backup taken before the upgrade (`syncdctl rollback` without
    `--keep-data`), or go forward to 0.9.0 again.

## Kubernetes

??? failure "`helm install` fails: `console.database.url or console.database.existingSecret is required`"
    The console keeps its data in a PostgreSQL you provide, and the chart has no bundled one. Set
    `console.database.url`, or `console.database.existingSecret` (with `existingSecretKey`, by
    default `url`). See [Install with Helm](install.md#install-with-helm).

??? failure "`helm install` fails: `console.oidc.clientId is required with console.oidc.issuer` (or `existingSecret`, `publicUrl`, `ca`)"
    New in 0.4.0. Single sign-on through `console.oidc.*` needs a client id, a Secret of your own
    with the client secret, and a public URL (`console.publicUrl`, or an enabled Ingress); its CA
    comes from a ConfigMap or a Secret, not both. See [Single sign-on](install.md#single-sign-on).

??? failure "After `helm upgrade` to chart 0.10.0 the engine pod stays `Pending`: `Insufficient memory` (0.10.0)"
    From chart 0.10.0 the engine requests the memory it is limited to, 4Gi by default (512Mi with
    the same limit before), so the scheduler places it only on a node with that much free. Give
    it such a node, or set `engine.resources.requests.memory` lower, knowing the engine may then
    be the first pod evicted under memory pressure. `values.yaml` sizes request and limit by the
    entities the engine holds (see [Sizing on Kubernetes](availability-and-sizing.md#sizing-on-kubernetes)).

??? failure "`SyncdEngineMissing` fires on Kubernetes (0.12.0)"
    Prometheus has had no engine to scrape for 5 minutes. `kubectl -n syncd get pods -l
    app.kubernetes.io/component=engine` shows whether the pod is there: `Pending` (no node with the
    memory it asks for, a volume in another zone; `kubectl describe pod` says which), or absent
    because the StatefulSet was left at zero after a restore. When the engine runs, its metrics are
    off or not scraped: turn `engine.metrics.prometheusRule` on only together with
    `engine.metrics.serviceMonitor`. See
    [Monitoring on Kubernetes](operator-guide.md#monitoring-on-kubernetes).

??? failure "`helm upgrade --reuse-values` fails on a missing `startupProbe` value"
    Values stored from a chart before 0.10.0 have no `console.startupProbe`, and those from before
    0.5.5 no `engine.startupProbe`. Use `--reset-then-reuse-values` (Helm 3.14 or newer), which keeps
    your values and takes the new chart's defaults for the rest. Chart 0.12.0 fills in what is
    missing. See [Upgrade](install.md#helm-upgrade).

??? failure "The console pod restarts during an upgrade, before it listens"
    The console migrates its database before it listens, which after a release's migrations on a
    large database can take minutes, and a pod restarted in the middle starts the migration
    again. From chart 0.10.0 a startup probe (`console.startupProbe`, every 10 s, 360 times: an
    hour) holds the other probes back meanwhile: raise `failureThreshold` for a longer migration.
    Up to chart 0.9.4 the liveness probe (every 30 s, 4 failures) restarted it after about two
    minutes without an answer.

??? failure "A manual system's import through the Ingress fails: `413 Request Entity Too Large`"
    ingress-nginx takes request bodies up to 1 MB unless told otherwise; the console takes a
    manual system's CSV import up to 64 MiB. Set
    `nginx.ingress.kubernetes.io/proxy-body-size: 64m` in `console.ingress.annotations` (see
    [Reaching the console](install.md#5-reaching-the-console)); other controllers have a setting
    of their own.

??? failure "The pods do not start: `ImagePullBackOff`, or `exec format error`"
    `ImagePullBackOff`: the tag is not in the registry the values name. A published release's
    images are on `ghcr.io/winllc` (`syncd:<version>`, `syncd-console:<version>` and their
    `-fips` tags, amd64 and arm64; 0.11.0's are the newest at the time of writing), signed with
    cosign; there is no `latest`. There are none for 0.10.1, whose release was not completed (take
    0.10.2), and none for 0.12.0 yet. **There are no
    0.6.1 images or chart**: that tag's Container workflow failed building the amd64 binaries, so
    the job that pushes and signs was skipped. A chart taken from the source repository at
    `v0.6.1`, or `image.*.tag: 0.6.1`, asks for tags that do not exist: go to 0.7.0 (next entry),
    or stay on 0.6.0. Check `image.engine.tag` and `image.console.tag` (the chart's `appVersion` by
    default), and on a cluster that cannot reach ghcr.io, mirror the images (see
    [Air-gapped clusters](install.md#air-gapped-clusters)) or build them (see
    [Getting the release](install.md#getting-the-release)), with `imagePullSecrets` if your
    registry needs them. `exec format error` means an image for another platform: a release has
    arm64 images only when it was built with the arm64 runners (`docker buildx imagetools
    inspect` lists a tag's platforms), and an image you built is for your build host's platform.
    From 0.5.0 the `-fips` images are built for both platforms too (0.4.1's were amd64 only).
    Schedule the pods on matching nodes (`nodeSelector: {kubernetes.io/arch: amd64}`), or build
    for the nodes' platform.

??? failure "`helm install` or `helm upgrade` with `--version 0.7.0` fails: the chart is not found in `oci://ghcr.io/winllc/charts/syncd`"
    Chart 0.7.0 is not published: the release's job that pushes and signs ran into GitHub's
    Actions storage quota just before the chart step, after it had pushed and signed the images.
    The chart before it, 0.6.0, is published (0.6.1's is not either; later releases' are, see
    [Install with Helm](install.md#install-with-helm)). Chart 0.7.0's templates and values are the same as
    0.6.0's (only `version` and `appVersion` differ), so either use chart 0.6.0 with the 0.7.0
    images, `--version 0.6.0 --set image.engine.tag=0.7.0 --set image.console.tag=0.7.0`
    (`0.7.0-fips` for FIPS), or install the chart from the source repository at tag `v0.7.0`
    (`deploy/helm/syncd`). With chart 0.6.0 the `app.kubernetes.io/version` label and the
    install's notes say 0.6.0; `kubectl -n syncd exec syncd-engine-0 -- syncd status` says
    `engine 0.7.0`. CI has not run that combination (its kind tests use the chart from the
    checkout). See [Upgrades](operator-guide.md#upgrades) and
    [Install with Helm](install.md#install-with-helm).

??? failure "The engine fails at startup with the FIPS image: `not a FIPS build`, or `fips off` in its status"
    `SYNCD_FIPS_MODE=true` is refused by the standard images: use the `<version>-fips` tags for
    both components. With the FIPS image and no `SYNCD_FIPS_MODE`, the mode is off: set it in
    `engine.env` and `console.env`. See [FIPS images](install.md#fips-images).

??? failure "`helm upgrade` fails: `StatefulSet.apps "syncd-engine" is invalid: spec: Forbidden: updates to statefulset spec for fields other than ...`"
    New in 0.4.0. Turning `engine.ha.enabled` on or off changes the StatefulSet's `serviceName`
    and `podManagementPolicy`, which Kubernetes does not update in place. Delete it without its
    pods, `kubectl -n syncd delete statefulset syncd-engine --cascade=orphan` (the volume stays),
    and the `syncd-pki` Secret (certificates from an older chart don't name the pods), then
    upgrade again. See [An active/passive pair](install.md#an-active-passive-pair).

    A changed `engine.persistence.size` is refused the same way: a StatefulSet's volume claims
    cannot change. Grow the claims themselves first; see
    [Growing the engine's volume](availability-and-sizing.md#growing-the-engines-volume).

??? failure "The console pod restarts: the master key does not open the stored secrets"
    The `syncd-console` Secret was deleted, or replaced, and the chart generated a new master key.
    The console refuses to start over the secrets it sealed with the old one, and the registration
    Job fails too. Put the backed-up Secret back and run `helm upgrade` again. If the key is lost
    for good, upgrade once with `console.newMasterKey=true` and once more with it `false`: the
    Job registers the engine again by itself (`engine.re-registered`). Before 0.4.0 the Job did not
    get the setting and kept failing. See
    [The master key Secret](operator-guide.md#the-master-key-secret).

??? failure "With Argo CD (or another tool that renders the chart), the console refuses its master key, or the engine restarts at every sync"
    The chart keeps its generated master key, initial password and certificates by reading its
    own Secrets with Helm's `lookup`, which `helm template` cannot: every render makes new ones.
    From 0.5.1 keep them in Secrets of your own and name them (`console.masterKey.existingSecret`,
    `console.adminPasswordExistingSecret`, `pki.existingSecret`); for a release that runs already,
    copy what the chart made first, so nothing changes. See [GitOps](install.md#gitops). A key
    already replaced: see the master key entry above.

??? failure "The registration Job fails"
    `syncd-register` runs after each install and upgrade, and retries (12 times, for up to 15
    minutes) while the engine or the console's database is not up yet. From chart 0.12.0 it may take
    as long as the console may take to start and 5 minutes more, 65 minutes by default, so give `helm
    upgrade` `--timeout 70m`. When Helm gave up first, the upgrade goes on by itself: wait until
    `kubectl get job -n syncd syncd-register` shows it completed before you run `helm upgrade` again,
    which deletes the Job, perhaps while it migrates. A failed Job stays, for its
    logs, until the next install or upgrade: `kubectl -n syncd logs job/syncd-register
    --all-containers` (with a pair, the containers are `register-0` and `register-1`, after the
    init container `rename`, new in 0.4.1). Usual causes: the console's database URL is
    wrong or unreachable, the engine pod is not ready (`kubectl -n syncd describe pod
    syncd-engine-0`), a NetworkPolicy with egress closed that does not let the Job reach the
    database, or the master key does not open the stored secrets (above). The Job gets
    `console.env` from 0.4.0, so a database option set there applies to it.

??? failure "The engine pod restarts before it is ready"
    The startup probe gives the engine 10 minutes to open its store and listen on 7443. Look at
    `kubectl -n syncd logs syncd-engine-0 --previous`. A store migration or a very large store can
    take longer: from chart 0.5.5 raise `engine.startupProbe.failureThreshold` (120 tries every
    `periodSeconds`, 5) for that upgrade. So can a memory limit the engine keeps hitting
    (`OOMKilled` in `kubectl describe pod`): raise `engine.resources.limits.memory` (see
    [Sizing on Kubernetes](availability-and-sizing.md#sizing-on-kubernetes)).

??? failure "`kubectl cp` fails to copy the support bundle out of the pod"
    The images have no `tar`. From 0.4.1 the engine streams its bundle to standard output:
    `kubectl -n syncd exec syncd-engine-0 -- syncd support-bundle --out - > syncd-support.tar.zst`.
    A pod's bundle has no journal: add `kubectl logs` output. See
    [The command line](operator-guide.md#the-command-line).

??? warning "After turning on `engine.ha.enabled`, the console shows `<name>-0` with the old engine's history"
    New in 0.4.1, and expected: the registration Job renames the existing `<name>` registration to
    `<name>-0` (`syncd-console admin rename-engine`), keeping its configuration versions, reports
    and history, and registers `<name>-1` beside it. Engine names in `CONSOLE_SELF_SERVICE_ENGINE`
    and `CONSOLE_CONFIG_GIT_ENGINES` are not renamed: change them in `console.env`. See
    [An active/passive pair](install.md#an-active-passive-pair).

??? failure "`kubectl exec ... -- syncd status` fails"
    The image has no shell, so run `syncd` itself, as `kubectl -n syncd exec syncd-engine-0 --
    syncd status`, not through `sh -c`. The command reaches the engine through its control socket,
    `/run/syncd/control.sock`, which exists only while the engine runs.

??? failure "`kubectl exec ... -- syncd apply-config` is refused: `ApplyConfig needs the configure tier, which in strict mode only a client certificate listed under api.access.configure has`"
    New in 0.5.0, on a release first installed with 0.5.0: the image's initial configuration is
    strict, and the control socket reads and operates but applies no configuration. Publish from
    the console. A release first installed before 0.5.0 keeps its file on the data volume, stays
    compatible, and warns; the chart cannot set `api.access`, so opting in means editing
    `/var/lib/syncd/engine.yaml` on the volume (see the source repository's KUBERNETES.md,
    "Control API access").

??? warning "Sources, the database or webhook receivers become unreachable after turning on NetworkPolicies"
    With `networkPolicy.egress.enabled`, the pods reach DNS and the engine's control API only,
    until you add the rest in `networkPolicy.egress.extra`: the sources and targets, the console's
    database (for the console, the Job, and a pair's lease), the identity provider, webhook and
    hook receivers, the mail relay, the Git server, S3. Symptoms: `SyncdSourceDown`, a console
    that does not start, deliveries retried with `connection failed`, a publish refused by an
    unreachable hook. Check `kubectl describe networkpolicy`. Your CNI must enforce NetworkPolicies
    at all; kind's does not. See [NetworkPolicies](install.md#networkpolicies).

??? warning "Dashboards or queries lost the engine after upgrading the chart to 0.4.0"
    The ServiceMonitor now sets its targets' `job` label to `engine.metrics.job` (`syncd`);
    before, the operator named the job after the Service (`syncd-engine`). Change queries that use
    `job="syncd-engine"`. This is what lets the shipped rules fire: before 0.4.0,
    `SyncdEngineDown` and `SyncdMemoryNearLimit` could never fire with the ServiceMonitor. Load
    the rules with `engine.metrics.prometheusRule.enabled` (see
    [Monitoring on Kubernetes](operator-guide.md#monitoring-on-kubernetes)).

??? warning "The console cannot reach the engine after a reinstall"
    Fixed in 0.4.0: `helm uninstall` now keeps the `syncd-pki` Secret, so a reinstall reuses the
    certificates the console already has. With chart 0.3.0, a reinstall issued new certificates,
    and the console could not reach the engine until the registration Job ran again: run
    `helm upgrade` once to run it.
