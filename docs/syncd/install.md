# Installation

## At a glance

| Method | Use it for | You run |
|---|---|---|
| [Offline bundle](#install-from-the-bundle) | Any Linux distribution with systemd (glibc 2.34 or newer), x86_64 or aarch64, including hosts with no internet access | `install.sh`, then `syncdctl` |
| [Package](#install-from-a-package) | Debian and Ubuntu (`.deb`); RHEL, Rocky, Alma 9 and newer and Fedora (`.rpm`); RHEL, Rocky, Alma 8 (`.el8.rpm`). Downloaded from the ENS licensing portal; the signed apt and dnf repositories are not published yet | `apt` or `dnf`, then `syncdctl install` |
| [Helm chart](#install-with-helm) | Kubernetes, from the container images (amd64 and arm64, and FIPS images for both), with the release's chart from ghcr.io | `helm install` |

syncd has two parts:

- **The engine** (`syncd`). It reads the sources, merges identities into views and exports them
  to the target directories. It keeps its state in a store of its own on local disk.
- **The web console** (`syncd-console`), with its PostgreSQL database.

On a host, they run as two systemd services. Every form of a release installs the same files,
and `syncdctl` does the rest: service accounts, configuration, the control API's certificates,
the services, and registering the engine in the console.

On Kubernetes, the engine is a StatefulSet with one replica, or two as an
[active/passive pair](#an-active-passive-pair), and the console a Deployment. The chart issues
the certificates and registers the engine.

From 0.4.0 two engines can also run as an active/passive pair on two hosts, which from 0.5.0
`syncdctl ha` sets up (see [An active/passive pair on hosts](#an-activepassive-pair-on-hosts)).
How the pair works is in [High availability](availability-and-sizing.md#high-availability).

The password capture agent, for the hosts of the directory servers people change passwords in,
is a package of its own from 0.5.0, `syncd-capture` (see
[The capture agent's package](#the-capture-agents-package)). It is not needed on the engine's
host.

!!! note "A license, within 60 days"
    From 0.5.0 syncd checks a license from the ENS licensing portal. A new or upgraded
    installation runs a 30-day evaluation with everything enabled, then a 30-day grace period;
    after that, publishing configuration changes is refused until a license is installed. Sync
    itself never stops. Install it as in [The license](#the-license); the states, packs and
    managed identities are in [syncd licensing](licensing.md).

For the settings referred to here, see [Configuration](configuration.md). Day-to-day running is in
the [Operator guide](operator-guide.md).

## Prerequisites

The requirements for the [Helm chart](#install-with-helm) are listed with it.

| Requirement | Notes |
|---|---|
| **Linux with systemd** | x86_64 or aarch64. Releases are built for both, and from 0.5.0 the FIPS bundle too; the aarch64 files are missing only when the release was built with the arm64 jobs switched off (see [Getting the release](#getting-the-release)) |
| **glibc 2.34 or newer** | Releases are built on Rocky Linux 9, so they run on RHEL 9, Ubuntu 22.04, Debian 12 and anything newer. A release built elsewhere needs at least the build host's glibc. |
| **RHEL, Rocky or Alma 8** | Use the `.el8.rpm` (x86_64 only). It is built on Rocky Linux 8, and its build checks that the binaries need nothing newer than RHEL 8 has. RHEL 8's default PostgreSQL is 10, too old for the console: `sudo dnf module enable postgresql:16` first. |
| **PostgreSQL 13 or newer** | For the console. On the same host, or elsewhere. |
| **`openssl`** | Issues the control API's certificates at install time. The packages depend on it. |
| **PostgreSQL client tools** | `pg_dump`, `pg_restore` and `psql`, for backups. Upgrades refuse to run without them unless you pass `--skip-db-backup`; from 0.5.1 they check, before stopping anything, that `pg_dump` can dump the server (a `pg_dump` older than the server's major version cannot). The `.deb` recommends `postgresql-client`; the `.rpm` recommends `postgresql`. |
| **`curl`** *(recommended)* | For the health checks. Without it, `syncdctl` falls back to a bash TCP check. |
| **The Kerberos library** | From 0.9.3, `libgssapi_krb5.so.2` (`libgssapi-krb5-2` on Debian and Ubuntu, `krb5-libs` on RHEL), which the engine links for SQL Server's [Windows authentication](#sql-server-with-windows-authentication-kerberos), whether that is used or not. Most hosts have it. The packages depend on it; on a bundle install, `syncdctl install` and `syncdctl upgrade` refuse a host without it and name the package. |
| **`git`** *(recommended)* | For the console's Git sync (see [Configuration as code](config-as-code.md)). From 0.4.0 the packages recommend it. Not needed otherwise |
| **Disk** | Room for the engine store, its history, and backups: see [Sizing](availability-and-sizing.md#sizing). An upgrade checks that `/var/lib/syncd/backups` has room for a backup before it stops anything. |
| **Java 17 or newer** *(only for the JDBC bridge)* | To read databases syncd has no driver of its own for (Db2, Informix, Oracle, ...). See [The JDBC bridge](#the-jdbc-bridge). |
| **The source and target systems** | Network access from the engine's host to the databases and directories it reads and writes, and the accounts it uses. See [Connectors](connectors.md). |

**Supported platforms.** The source repository's `docs/SUPPORT.md` ("Supported platforms at
0.12.0", and "at 0.9.0" at the tag `v0.9.0`) gives, for each platform, the release file,
where it is built and what CI tests; 0.8.1 and 0.8.0 change none of it from 0.7.1, nor 0.7.1 from
0.7.0, nor 0.7.0 from 0.6.1, 0.9.0 adds only that SQL Server 2019 and 2022 are tested as the
registry of the [master user record](master-user-record.md) (stored procedures), and 0.9.1, 0.9.2,
0.9.3, 0.9.4 and 0.10.0 to 0.12.0 change none of it from 0.9.0 (0.9.3 adds the Kerberos library to the
prerequisites above). Tested: the bundle and the `.deb` on Ubuntu 24.04 x86_64 (install,
and the upgrade from the previous release, under systemd), the `.rpm` on Rocky Linux 9 x86_64 and
aarch64 and the `.el8.rpm` on Rocky Linux 8 (the package's install, upgrade and removal, in a
container without systemd), and PostgreSQL 16 and 13 for the console. Ubuntu 22.04, Debian 12,
Ubuntu 24.04 on aarch64, Fedora and RHEL 10 take the same files but are not tested, and the FIPS
bundle is checked by starting its engine in FIPS mode only. The targets new in 0.7.0 were tested
against PostgreSQL 16, MySQL 8.0, MariaDB, SQL Server 2019 and 2022, and, through the JDBC
bridge, Oracle Database 23ai Free and Db2 12.1; REST targets and SDK connectors against stand-ins
only (a fake REST service, the SDK's reference connector). The release's `TESTED-<version>.md` lists
every row.

## Getting the release

Download the bundles and packages from the **Downloads** page of the ENS licensing portal, like
the other ENS products (see [Releases and downloads](../releases.md#downloading)): any account
that holds a syncd license, an evaluation included, can download them. The images and the Helm
chart come from the GitHub container registry
([below](#container-images-and-the-helm-chart)).

The release build (the `Package` workflow of the syncd source repository,
`winllc/ldap-sync-merge-view`) runs on every `v*` tag: it builds the bundles and the packages on
Rocky Linux 9 and Rocky Linux 8, runs the install, upgrade, rollback, backup and uninstall
lifecycle on each, checks the tag against the version in the source, and only then uploads the
files, with `SHA256SUMS`, to the portal's release bucket (`syncd/<version>/`), from which the
**Downloads** page serves them. With the release signing key set, it also signs `SHA256SUMS` and
the `.rpm` files and publishes the apt and dnf repositories.

!!! note "0.8.0"
    **0.8.0** (tag `v0.8.0`, commit `5fc0d9f`) brings the fixes of a review of the governance
    layer and reworks the governance pages; the console's database goes from schema 52 to 58
    (see [Upgrading from 0.7.1 to 0.8.0](#upgrading-from-071-to-080)). Its notes,
    `docs/releases/0.8.0.md`, go with those of **0.7.2** (`docs/releases/0.7.2.md`), which was
    never tagged or published: its changes are in 0.8.0. It was tagged on 3 December 2026 and
    published from `main`'s builds of the commit, without building again. Like the releases
    before it, it is not GPG-signed (see below); its images and chart are signed with cosign.
    The source repository's `docs/RELEASE-KEY.md` publishes no fingerprint at 0.8.0.

!!! note "0.8.1"
    **0.8.1** (tag `v0.8.1`, commit `f102341`) fixes lock-ups and slowdowns under load; the
    console's database goes from schema 58 to 60, with indexes only (see
    [Upgrading from 0.8.0 to 0.8.1](#upgrading-from-080-to-081)). Its notes are
    `docs/releases/0.8.1.md`. It was tagged and published on 6 December 2026, and its release
    run built and tested it itself, rather than taking `main`'s build. Like the releases before
    it, it is not GPG-signed (see below); its images and chart are signed with cosign. The
    source repository's `docs/RELEASE-KEY.md` publishes no fingerprint at 0.8.1.

!!! note "0.9.0"
    **0.9.0** (tag `v0.9.0`, commit `4a9a6ab`) adds the [master user record](master-user-record.md);
    the console's database goes from schema 60 to 62 (see
    [Upgrading from 0.8.1 to 0.9.0](#upgrading-from-081-to-090)). Its notes are
    `docs/releases/0.9.0.md`. It was tagged and published on 8 December 2026, from `main`'s
    builds of the commit, without building again, like 0.8.0. Like the releases before it, it
    is not GPG-signed (see below); its images and chart are signed with cosign. The source
    repository's `docs/RELEASE-KEY.md` publishes no fingerprint at 0.9.0.

!!! note "0.9.1"
    **0.9.1** (tag `v0.9.1`, commit `7919791`) fixes faults of 0.9.0's
    [master user record](master-user-record.md), found in production and in a review, and adds
    the commands an operator lacked while they happened; the store's format (2), the console's
    database schema (62) and the configuration are unchanged (see
    [Upgrading from 0.9.0 to 0.9.1](#upgrading-from-090-to-091)). Its notes are
    `docs/releases/0.9.1.md`. It was tagged and published on 9 December 2026. The tag was
    pushed before `main`'s builds of the commit had finished, so its release runs built the
    binaries themselves, as 0.8.1's did. Like the releases before it, it is not GPG-signed (see
    below); its images and chart are signed with cosign. The source repository's
    `docs/RELEASE-KEY.md` publishes no fingerprint at 0.9.1.

!!! note "0.9.2"
    **0.9.2** (tag `v0.9.2`, commit `fb61cab`) puts right a target that lost its data (writes
    that meet a missing entry add it again, and the new `syncd push` writes a publication's
    entries to its target again in full), sets attribute precedence per attribute in the
    console's view editor, and brings the fixes of a review of the whole engine; the store's
    format (2) and the console's database schema (62) are unchanged, and `syncd validate`
    refuses two things it accepted (see
    [Upgrading from 0.9.1 to 0.9.2](#upgrading-from-091-to-092)). Its notes are
    `docs/releases/0.9.2.md`. It was published on 10 December 2026. Like the releases before
    it, it is not GPG-signed (see below); its images and chart are signed with cosign. The
    source repository's `docs/RELEASE-KEY.md` publishes no fingerprint at 0.9.2.

!!! note "0.9.3"
    **0.9.3** (tag `v0.9.3`, commit `5379f8b`) is a security update (`p521` 0.14.1, for
    RUSTSEC-2026-0662), keeps the thresholds' window across a restart, and adds
    `syncd correlation rebuild`, `syncd discard --all` and
    [Windows authentication for SQL Server](#sql-server-with-windows-authentication-kerberos);
    the store's format (2), the console's database schema (62) and the configuration are
    unchanged, but the engine now needs the system's Kerberos library (see
    [Upgrading from 0.9.2 to 0.9.3](#upgrading-from-092-to-093)). Its notes are
    `docs/releases/0.9.3.md`. It was published on 11 December 2026. Like the releases before
    it, it is not GPG-signed (see below); its images and chart are signed with cosign. The
    source repository's `docs/RELEASE-KEY.md` publishes no fingerprint at 0.9.3.

!!! note "0.9.4"
    **0.9.4** (tag `v0.9.4`, commit `d124a62`) brings the fixes of a production-readiness
    review of the engine, its connectors and the console: two of them protect data (a MySQL or
    SQL Server stream whose table changed shape, and a full sync that could drop records it had
    queued again), the rest keep the engine's run loop, the control API and the console
    responsive under load; the store's format (2), the console's database schema (62) and the
    configuration are unchanged (see
    [Upgrading from 0.9.3 to 0.9.4](#upgrading-from-093-to-094)). Its notes are
    `docs/releases/0.9.4.md`. It was tagged on 11 December 2026. Like the releases before it, it
    is not GPG-signed (see below); its images and chart are signed with cosign. The source
    repository's `docs/RELEASE-KEY.md` publishes no fingerprint at 0.9.4.

!!! note "0.10.0"
    **0.10.0** (tag `v0.10.0`, commit `987581d`) brings the fixes of a full-stack audit of the
    engine, the console and its web UI, and of a follow-up review of the console's governance
    scopes: some protect data (a stop during a full read's deletes, a large group written in
    full), some protect access (single sign-on account names, self-service password reset,
    four-eyes rules between people, scoped governance administrators, bounds on clients that
    never sign in), and the rest speed up large groups, full syncs, restarts and the web UI and
    add metrics and alerts. The store's format stays 2, but a history entry can now hold a list
    0.9.4 cannot read, so going back takes the backup the upgrade made; the console's database
    goes from schema 62 to 66; the configuration's `version` is unchanged, and `syncd validate`
    refuses two streamed PostgreSQL objects that share a replication slot (see
    [Upgrading from 0.9.4 to 0.10.0](#upgrading-from-094-to-0100)). Its notes are
    `docs/releases/0.10.0.md`. It was published on 13 December 2026. Like the releases before
    it, it is not GPG-signed (see below); its images and chart are signed with cosign. The
    source repository's `docs/RELEASE-KEY.md` publishes no fingerprint at 0.10.0.

!!! note "0.10.1 and 0.10.2"
    **0.10.2** (tag `v0.10.2`, commit `021e3bd`) keeps deletes that a deletion threshold holds on
    a streaming source across a restart, exports the deletes applied when a source stops, resumes
    Active Directory delta reads from their checkpoint, and answers single calls to the engine
    without a 40 ms wait. **0.10.1** (tag `v0.10.1`, commit `1775244`, 17 December 2026) adds to
    `syncd correlation explain` what keeps a record from joining; its release runs were cancelled,
    so it has notes and no files: take 0.10.2. Neither changes the store's format, the console's
    database schema or the configuration (see
    [Upgrading from 0.10.0 to 0.10.2](#upgrading-from-0100-to-0102)). 0.10.2 was published on 19
    December 2026, not GPG-signed; its images and chart are signed with cosign.

!!! note "0.11.0, the latest release published"
    **0.11.0** (tag `v0.11.0`, commit `feca3d6`) holds a full read that finds more than half of a
    source gone, learns what is normal for each source and target and can hold what is not
    ([Change safety](change-safety.md#holding-unusual-changes)), and adds
    [replay](replay.md), the source [assessment](assessment.md),
    [relationships](relationships.md), [signed DSML packages](air-gap.md#signed-packages) and
    syncd's [own registry](master-user-record.md#own-registry) of people with its stewards. The
    store's format stays 2; the console's database goes from schema 66 to 75; settings are only
    added. Read [Upgrading from 0.10.2 to 0.11.0](#upgrading-from-0102-to-0110) first:
    simulations need the `operate` tier. Its notes are `docs/releases/0.11.0.md`. It was
    published on 24 December 2026. Like the releases before it, it is not GPG-signed (see below);
    its images and chart are signed with cosign. The source repository's `docs/RELEASE-KEY.md`
    publishes no fingerprint at 0.11.0. The examples on this page name 0.11.0's files, the newest
    that can be downloaded.

!!! note "0.12.0, documented here and not published yet"
    **0.12.0** (commit `aab2c74`) is not tagged or published at the time of writing, 26 December
    2026: there is no bundle, package, image or chart of it, and a command that names its files
    fails. These pages describe it with "from 0.12.0". It adds the [assistant](assistant.md),
    holds every export until each source has been read once, takes the console's database from
    schema 75 to 112, and fixes many faults, some of which need work after the upgrade: read
    [Upgrading from 0.11.0 to 0.12.0](#upgrading-from-0110-to-0120) well before you upgrade. Its
    notes are `docs/releases/0.12.0.md`.

!!! warning "0.5.0 to 0.11.0: unsigned, and no package repositories yet"
    0.5.0, 0.5.1, 0.5.4, 0.5.5, 0.6.0, 0.6.1, 0.7.0, 0.7.1, 0.8.0, 0.8.1, 0.9.0, 0.9.1, 0.9.2,
    0.9.3, 0.9.4, 0.10.0, 0.10.2 and 0.11.0 are tagged (14, 15, 18, 19, 20, 20 and 26 November,
    and 1, 3, 6, 8, 9, 10, 11, 11, 13, 19 and 24 December 2026), and
    their files are on the portal's **Downloads** page and on the source
    repository's GitHub releases. They were built without the release signing key: there is no
    `SHA256SUMS.asc`, the `.rpm` files are not signed, and the apt and dnf repositories were not
    published (`https://winllc.github.io/ldap-sync-merge-view` has none). Install and upgrade
    from the downloaded files, and check them against `SHA256SUMS` (see
    [Verifying a release](#verifying-a-release)), which shows that a file is complete, not who
    built it. From 0.5.5 the release job refuses to publish without the signing key unless the
    maintainers set the repository variable `ALLOW_UNSIGNED_RELEASE`; they did, for 0.5.5, 0.6.0,
    0.6.1, 0.7.0, 0.7.1, 0.8.0, 0.8.1, 0.9.0, 0.9.1, 0.9.2, 0.9.3, 0.9.4, 0.10.0, 0.10.2 and
    0.11.0.

    - **0.11.0** (24 December, tag `v0.11.0`, commit `feca3d6`) adds unusual-change baselines,
      replay, the source assessment, relationships, signed DSML packages and syncd's own
      registry; the store's format stays 2 and the console's database schema goes from 66 to 75.
      Its GitHub release holds 31 files with its notes, and the images
      `0.11.0` and `0.11.0-fips` for amd64 and arm64 and chart 0.11.0 are pushed and signed.

    - **0.10.2** (19 December, tag `v0.10.2`, commit `021e3bd`) brings fixes to streaming
      sources, held deletes and the console's forms; the store's format, the console's database
      schema (66) and the configuration are unchanged. Its GitHub release holds 31 files with its
      notes, and the images `0.10.2` and `0.10.2-fips` for amd64 and
      arm64 and chart 0.10.2 are pushed and signed.

    - **0.10.1** (17 December, tag `v0.10.1`, commit `1775244`) has a tag and a GitHub release
      with its notes, and **no files**: its release runs were cancelled. Take 0.10.2 instead.

    - **0.10.0** (13 December, tag `v0.10.0`, commit `987581d`) brings the fixes of a full-stack
      audit and of a review of the governance scopes; the store's format stays 2 and the
      console's database schema goes from 62 to 66. It is published as 0.9.4 was, by its own
      `Package` and `Container` runs, which built the binaries themselves: its GitHub release
      holds 31 files with its notes, the same set as 0.9.4's (the bundles, packages, SBOMs,
      `SHA256SUMS`, `TESTED-0.10.0.md` and the images' eight SPDX SBOMs), and the images
      `0.10.0` and `0.10.0-fips` for amd64 and arm64 and chart 0.10.0 are pushed and signed. The
      apt and dnf repositories job was skipped (no signing key).

    - **0.9.4** (11 December, tag `v0.9.4`, commit `d124a62`) brings the fixes of a
      production-readiness review; the store's format, the console's database schema (62) and
      the configuration are unchanged. It is published as 0.9.3 was, by its own `Package` and
      `Container` runs: the bundles, packages, SBOMs, `SHA256SUMS` and `TESTED-0.9.4.md`, the
      images `0.9.4` and `0.9.4-fips` for amd64 and arm64, and chart 0.9.4. Its RHEL 8 build
      starts from a clean Rust toolchain, the fault that stopped 0.9.3's first run.

    - **0.9.3** (11 December, tag `v0.9.3`, commit `5379f8b`) is a security update
      (RUSTSEC-2026-0662) and adds Windows authentication for SQL Server; the store's format,
      the console's database schema (62) and the configuration are unchanged. Its GitHub release
      holds 31 files with its notes, the same set as 0.9.2's. Its release run built the
      binaries itself; its first attempt stopped when the RHEL 8 build failed (`'rustc' is not
      installed`, a Rust toolchain a cancelled run had left half installed on the self-hosted
      runner), before its files were published, and the re-run of the failed jobs built the RHEL 8
      `.rpm`, uploaded the files to the portal's release bucket and pointed its `latest.txt` at
      0.9.3; the apt and dnf repositories job was skipped (no signing key). Its `Container` run
      built the binaries itself too, pushed and signed the images, `0.9.3` and `0.9.3-fips` for
      amd64 and arm64, with their SPDX attestations, and chart 0.9.3, and attached the images'
      SPDX SBOMs to the GitHub release.

    - **0.9.2** (10 December, tag `v0.9.2`, commit `fb61cab`) writes back what a target lost,
      adds `syncd push` and brings the fixes of a review of the whole engine; the store's format
      and the console's database schema (62) are unchanged. Its GitHub release holds 31 files
      with its notes, the same set as 0.9.1's. Its release run built and tested the binaries
      itself, uploaded the files to the portal's release bucket and pointed its `latest.txt` at
      0.9.2; the apt and dnf repositories job was skipped (no signing key). Its `Container` run
      took `main`'s builds of the commit, as 0.9.0's did, pushed and signed the images, `0.9.2`
      and `0.9.2-fips` for amd64 and arm64, and chart 0.9.2, and attached the images' SPDX SBOMs
      to the GitHub release.

    - **0.9.1** (9 December, tag `v0.9.1`, commit `7919791`) fixes faults of 0.9.0's master
      user record and adds commands for an operator; the store's format, the console's
      database schema (62) and the configuration are unchanged. Its GitHub release holds 31
      files with its notes, the same set as 0.9.0's: the bundles (standard and FIPS, x86_64 and
      aarch64), the packages (the RHEL 8 `.rpm` included), the `syncd-capture` packages, the
      CycloneDX SBOMs, `SHA256SUMS`, `TESTED-0.9.1.md`, and the images' eight SPDX SBOMs (engine
      and console, standard and FIPS, amd64 and arm64). The tag was pushed before `main`'s
      builds of the commit had finished, so its release run built the binaries itself, as
      0.8.1's did, uploaded the files to the portal's release bucket and pointed its
      `latest.txt` at 0.9.1; the apt and dnf repositories job was skipped (no signing key). Its
      `Container` run built the binaries itself too, pushed and signed the images, `0.9.1` and
      `0.9.1-fips` for amd64 and arm64, with their SPDX attestations, and chart 0.9.1, and
      attached the images' SPDX SBOMs to the GitHub release.

    - **0.9.0** (8 December, tag `v0.9.0`, commit `4a9a6ab`) adds the master user record; the
      console's database goes from schema 60 to 62. Its GitHub release holds 31 files with its
      notes: the bundles (standard and FIPS, x86_64 and aarch64), the packages (the RHEL 8
      `.rpm` included), the `syncd-capture` packages, the CycloneDX SBOMs, `SHA256SUMS`,
      `TESTED-0.9.0.md`, and **the images' eight SPDX SBOMs** (engine and console, standard and
      FIPS, amd64 and arm64). Its release run took `main`'s builds of the commit, as 0.8.0's
      did, uploaded the files to the portal's release bucket and pointed its `latest.txt` at
      0.9.0; the apt and dnf repositories job was skipped (no signing key). Its `Container` run
      pushed and signed the images, `0.9.0` and `0.9.0-fips` for amd64 and arm64, and chart
      0.9.0, and this time also attached the images' SPDX SBOMs to the GitHub release.

    - **0.8.1** (6 December, tag `v0.8.1`, commit `f102341`) fixes lock-ups and slowdowns under
      load; the console's database goes from schema 58 to 60 (indexes only). Its GitHub release
      holds 31 files with its notes: the bundles (standard and FIPS, x86_64 and aarch64), the
      packages (the RHEL 8 `.rpm` included), the `syncd-capture` packages, the CycloneDX SBOMs,
      `SHA256SUMS`, `TESTED-0.8.1.md`, and, unlike 0.8.0's, **the images' eight SPDX SBOMs**
      (engine and console, standard and FIPS, amd64 and arm64). Its release run built and
      tested everything itself, uploaded the files to the portal's release bucket and pointed
      its `latest.txt` at 0.8.1; the apt and dnf repositories job was skipped (no signing key).
      Its `Container` run pushed and signed the images, `0.8.1` and `0.8.1-fips` for amd64 and
      arm64, with their SPDX attestations, and chart 0.8.1. Not checked here: the images and
      chart on ghcr.io themselves (`docker buildx imagetools inspect`, `cosign verify`), and the
      **Downloads** page.

    - **0.8.0** (3 December, tag `v0.8.0`, commit `5fc0d9f`) brings the fixes of the governance
      review and reworks the governance pages; the console's database goes from schema 52 to 58.
      Its bundles (standard and FIPS, x86_64 and aarch64), packages (the RHEL 8 `.rpm`
      included), the `syncd-capture` packages, the CycloneDX SBOMs, `SHA256SUMS` and
      `TESTED-0.8.0.md` are published, with its notes on the GitHub release. Its container
      images, `0.8.0` and `0.8.0-fips` for amd64 and arm64, and its Helm chart, 0.8.0, are on
      ghcr.io, signed with cosign, the images with their SPDX SBOM attestations per platform.
      **The images' SPDX SBOM files were not attached to the GitHub release**: the job that
      attaches them was skipped when the release reused `main`'s build. The same SBOMs are
      attached to each image as signed attestations (`cosign download attestation`).

    - **0.7.1** (1 December, tag `v0.7.1`, commit `89aed0e`) sets governance up against what the
      engine runs, and changes nothing in the engine, its configuration or the console's
      database. Its bundles, packages (the RHEL 8 `.rpm` included), the `syncd-capture`
      packages, SBOMs, `SHA256SUMS` and `TESTED-0.7.1.md` are published, with its notes on the
      GitHub release. Its container images, `0.7.1` and `0.7.1-fips` for amd64 and arm64, and
      **its Helm chart, 0.7.1**, are on ghcr.io, signed with cosign, the images with their SBOM
      attestations, and the images' SPDX SBOMs are attached to the GitHub release: the first
      chart published since 0.6.0.
    - **0.7.0** (26 November, tag `v0.7.0`, commit `6de2fa1`) adds identity governance and new
      targets. Its bundles, packages (the RHEL 8 `.rpm` included), the `syncd-capture`
      packages, SBOMs, `SHA256SUMS` and `TESTED-0.7.0.md` are published, with its notes on the
      GitHub release. Its container images, `0.7.0` and `0.7.0-fips` for amd64 and arm64, are on
      ghcr.io, signed with cosign, with their SBOM attestations. **Its Helm chart was not
      published**: the tag's `Container` run pushed and signed the images, then stopped when an
      upload ran into GitHub's Actions storage quota, before the chart; the images' SPDX SBOMs
      were not attached to the GitHub release either. On Kubernetes, install chart 0.7.1, whose
      templates and values are the same; for 0.7.0 itself, the chart from the source repository
      at the tag, or chart 0.6.0 with the 0.7.0 images.
    - **0.6.1** (20 November) fixes the installer only. Its bundles, packages, SBOMs,
      `SHA256SUMS` and `TESTED-0.6.1.md` are published, with its notes on the GitHub release.
      **Its container images and Helm chart were not published**: the tag's `Container` run
      failed building the amd64 binaries, so it pushed and signed nothing. On Kubernetes, stay
      on chart and images 0.6.0, which lose nothing (0.6.1 changes only the host installer).
    - **0.6.0** (20 November) and **0.5.5** (19 November) are complete: bundles, packages,
      SBOMs, notes on the GitHub release, and images and charts on ghcr.io.
    - **0.5.4** is the first release with packages since 0.5.1. Its GitHub release was marked
      pre-release and carries no notes text: the notes are in the source repository.
    - **0.5.2** (17 November) was published as container images and a Helm chart only: its
      bundles and packages failed to build, so the portal has no files for it.
    - **There is no 0.5.3.** Its tag was made on a commit still at version 0.5.2, and nothing was
      published under it.
    - **0.5.0 and 0.5.1.** Their GitHub releases, marked pre-release, were made by hand; 0.5.1's
      holds only the images' SPDX SBOMs, not the bundles or the packages.

    The 0.11.0, 0.10.2, 0.10.0, 0.9.4, 0.9.3, 0.9.2, 0.9.1, 0.9.0, 0.8.1, 0.8.0, 0.7.1, 0.6.0,
    0.5.5, 0.5.4, 0.5.2 and 0.5.1 images and charts, and the 0.7.0 images, are on ghcr.io,
    signed with cosign.

| File | For |
|---|---|
| `syncd-<version>-linux-x86_64.tar.gz`, `syncd-<version>-linux-aarch64.tar.gz` | The offline bundle, for x86_64 and aarch64 (arm64): any distribution with systemd and glibc 2.34+, including hosts without internet access. Each with its `.sha256` |
| `syncd-<version>-linux-x86_64-fips.tar.gz`, `syncd-<version>-linux-aarch64-fips.tar.gz` | The FIPS bundle: the same release built with the FIPS 140-3 validated module, for `syncdctl install --fips`. Each with its `.sha256`; the aarch64 one is new in 0.5.0 |
| `syncd_<version>_amd64.deb`, `syncd_<version>_arm64.deb` | Debian and Ubuntu, through apt |
| `syncd-<version>-1.x86_64.rpm`, `syncd-<version>-1.aarch64.rpm` | RHEL, Rocky and Alma 9 and newer, and Fedora, through dnf |
| `syncd-<version>-1.el8.x86_64.rpm` | RHEL, Rocky and Alma 8, through dnf (x86_64 only) |
| `syncd-capture_<version>_amd64.deb`, `syncd-capture_<version>_arm64.deb`, `syncd-capture-<version>-1.x86_64.rpm`, `syncd-capture-<version>-1.aarch64.rpm`, `syncd-capture-<version>-1.el8.x86_64.rpm` | The password capture agent alone, for the directory servers' hosts (see [The capture agent's package](#the-capture-agents-package)). New in 0.5.0 |
| `syncd-<version>.cdx.json`, `syncd-console-<version>.cdx.json`, `syncd-capture-<version>.cdx.json` | The software bill of materials of the engine, of the console and of the capture agent (CycloneDX JSON) |
| `SHA256SUMS` | The checksums of every file above |
| `SHA256SUMS.asc` | The release signing key's GPG signature over `SHA256SUMS`. Not in 0.5.0 to 0.11.0, which are unsigned |
| `sbom-syncd-<version>[-fips]-<arch>.spdx.json`, `sbom-syncd-console-<version>[-fips]-<arch>.spdx.json` | The SPDX bill of materials of each container image and platform, attached to the source repository's GitHub release (not on the **Downloads** page). Not in `SHA256SUMS`: each is also a signed attestation on its image. New in 0.5.0; none for 0.6.1, whose images were not published, and none on 0.7.0's or 0.8.0's GitHub release (their images carry them as attestations only); from 0.8.1 each release has all eight |
| `TESTED-<version>.md` | What CI ran the release against, row by row with the results. On the source repository's GitHub release only, not in `SHA256SUMS` |

- **aarch64.** From 0.5.0 the aarch64 bundles and packages, and the arm64 images, are built by
  default. A release built with the source repository's variable `ARM64_RUNNERS` set to `false`
  is x86_64 only, and the release workflow's summary says so.
- **FIPS.** From 0.5.0 the FIPS bundle and the FIPS images are built for both architectures.
  There are no FIPS `.deb` or `.rpm` packages. See [FIPS 140-3 and DISA STIG](fips-and-stig.md).
- **Package repositories.** From 0.5.0 a release built with the signing key also publishes the
  `.deb` and `.rpm` files in signed apt and dnf repositories (see
  [From the package repositories](#from-the-package-repositories)). None has been published so
  far.
- The release notes are in the source repository, `docs/releases/<version>.md`, and from 0.5.5
  on the GitHub release too (those of 0.5.1, 0.5.2 and 0.5.4 carry none; 0.5.4's notes also
  cover 0.5.2). Which versions
  get fixes (the latest minor version only) and what a version number promises are in the source
  repository's `docs/SUPPORT.md`.

### Verifying a release

New in 0.4.0. Check what you downloaded before you install it. For 0.5.0 to 0.11.0, which
are unsigned, only step 2 applies: it shows that each file is complete and matches the `SHA256SUMS`
you downloaded with it, and the **Downloads** page shows each file's SHA-256 as well.

```bash
# 1. The signature: SHA256SUMS came from the release signing key (import the key once)
gpg --import syncd-release.asc
gpg --verify SHA256SUMS.asc SHA256SUMS

# 2. The checksums: each file you downloaded matches what was signed
sha256sum -c SHA256SUMS --ignore-missing
```

- **Both must succeed.** `gpg` reports a good signature from the syncd release key. Check the
  key's fingerprint against the one published in the source repository's
  `docs/RELEASE-KEY.md` (or one you were given separately), never against anything in the
  download itself. From 0.5.0 the public key (`syncd-release.asc`) is to be served with the
  package repositories, at `https://winllc.github.io/ldap-sync-merge-view/syncd-release.asc`; it
  is not one of the release's files. As no release has been signed yet, `RELEASE-KEY.md`
  publishes no fingerprint so far, and there is no key to import.
- **`.rpm` signatures.** From 0.5.0 the `.rpm` files of a signed release carry the same key's
  signature, which `dnf` checks when it installs from the repository. To check a downloaded
  file: `sudo rpm --import syncd-release.asc && rpm -K syncd-*.rpm` (`digests signatures OK`).
  The `.rpm` files of 0.5.0 to 0.11.0 carry no signature.
- **A release without `SHA256SUMS.asc`** was published without the signing key (the release
  workflow's summary says so), as 0.5.0 to 0.11.0 were. Its checksums still show that a file is
  complete, not who built it.
- **The bundle alone:** `sha256sum -c syncd-0.11.0-linux-x86_64.tar.gz.sha256`. Inside the bundle,
  every file is listed in `MANIFEST.sha256`, and the installer checks the release against it
  before it copies anything, so a damaged archive is refused even without these steps.
- **SBOMs.** The two CycloneDX files list the crates and the web console's packages each
  binary was built from, for your vulnerability scanner. They are covered by `SHA256SUMS`. The
  images carry SPDX SBOMs of their own as signed attestations (below); from 0.5.0 the same
  SBOMs are also release files, for tools that read a file (the attestation is the signed copy).

### Container images and the Helm chart

A second workflow (`Container`) builds the images and the Helm chart on every push, scans the
images, installs them in a kind cluster (one release, and an HA pair failed over on each lease
kind), and, on a `v*` tag only and once those have passed, pushes them to the GitHub container
registry and signs them. Its runs for the `v0.6.0`, `v0.5.5`, `v0.5.4`, `v0.5.2` and `v0.5.1`
tags pushed and signed those releases' images, their FIPS variants and the chart. Its run for
`v0.6.1` failed building the amd64 binaries and published nothing (0.6.1 changes only the host
installer). Its run for `v0.7.0` pushed and signed the 0.7.0 images and their FIPS variants, with
their SBOM attestations, but stopped on GitHub's Actions storage quota before the chart. Its run
for `v0.7.1` pushed and signed the 0.7.1 images, their FIPS variants and the chart, taking the
binaries that the run for the same commit on `main` had built and tested, and so did its run for
`v0.8.0` (0.8.0's images and chart). Its run for `v0.8.1` built the binaries itself, then pushed
and signed the 0.8.1 images, their FIPS variants and the chart, and attached the images' SPDX
SBOMs to the GitHub release. Its run for `v0.9.0` pushed and signed the 0.9.0 images, their FIPS
variants and the chart, and attached the images' SPDX SBOMs too. Its run for `v0.9.1` built the
binaries itself, as its run for `v0.8.1` did (the tag was pushed before `main`'s builds of the
commit had finished), then pushed and signed the 0.9.1 images, their FIPS variants and the
chart, and attached the images' SPDX SBOMs. Its run for `v0.9.2` took `main`'s builds, as its run
for `v0.9.0` did, and its run for `v0.9.3` built the binaries itself; each pushed and signed its
release's images, their FIPS variants and the chart, and attached the images' SPDX SBOMs. Its
runs for `v0.9.4` and `v0.10.0` do the same for 0.9.4 and 0.10.0, building the binaries
themselves. The images and charts of 0.10.2 and 0.11.0 are published and signed as well; 0.10.1
has none. The newest are 0.11.0's (see the notes in [Getting the
release](#getting-the-release)). From 0.9.3 the engine's image also carries the system's
Kerberos library, for SQL Server's [Windows
authentication](#sql-server-with-windows-authentication-kerberos).

| What | Where |
|---|---|
| The engine's image | `ghcr.io/winllc/syncd:<version>`, and `ghcr.io/winllc/syncd:<version>-fips` |
| The console's image | `ghcr.io/winllc/syncd-console:<version>` (with the web UI, `git` and `ssh`), and `<version>-fips` |
| The Helm chart | `oci://ghcr.io/winllc/charts/syncd`, version `<version>` |

- **Tags.** Each release is tagged with its version, for example `0.11.0`, and its FIPS variant
  `0.11.0-fips`. There is no `latest`. The chart's version and `appVersion` are the release's.
- **Platforms.** A tag holds `linux/amd64` and `linux/arm64`, unless the release was built with
  `ARM64_RUNNERS` set to `false`. `docker buildx imagetools inspect
  ghcr.io/winllc/syncd:<version>` lists a tag's platforms. From 0.5.0 the `-fips` tags are built
  for the same platforms (0.4.1's were amd64 only).
- **FIPS images** are the same release built with the FIPS 140-3 module. Set
  `SYNCD_FIPS_MODE=true` in both containers to turn the mode on (see
  [FIPS images](#fips-images)). The standard images refuse `SYNCD_FIPS_MODE` at startup (`not a
  FIPS build`), so the mode is never a silent downgrade.
- **Base.** Distroless (`gcr.io/distroless/cc-debian12:nonroot`), pinned by digest in the
  Dockerfile: no shell and no package manager. Both images run as uid and gid 65532, and work on
  a read-only root file system. From 0.10.0 the console's image starts the console under
  `tini`, which reaps an `ssh` or `git-remote-https` that Git sync's `git` leaves behind when it
  is ended at its timeout, and the binaries in both images keep their symbols (only debug
  information is stripped), so a backtrace or a profile taken in a pod names its functions.
- **Scanned.** Every build scans the images with Trivy, and a fixable HIGH or CRITICAL finding
  fails it. Accepted findings are listed, each with its reason and an end date, in the source
  repository's `.trivyignore`.
- **Signed.** On a release tag, each image and the chart are signed with cosign: keyless
  signatures (Sigstore), made with the release workflow's GitHub identity, always by digest. Each
  image also carries its SPDX SBOM (one per platform) as a signed attestation. The chart is not
  attached to the GitHub release.

### Verifying the images and the chart

```bash
# A tag's digest (the image index: every platform)
docker buildx imagetools inspect ghcr.io/winllc/syncd:0.11.0

# The image's signature, and its SBOM attestations
cosign verify ghcr.io/winllc/syncd@<digest> \
  --certificate-identity-regexp 'https://github.com/winllc/ldap-sync-merge-view/.github/workflows/.*' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
cosign verify-attestation --type spdxjson ghcr.io/winllc/syncd@<digest> \
  --certificate-identity-regexp 'https://github.com/winllc/ldap-sync-merge-view/.github/workflows/.*' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com

# The chart (its digest is the one `helm pull` prints)
cosign verify ghcr.io/winllc/charts/syncd@<digest> \
  --certificate-identity-regexp 'https://github.com/winllc/ldap-sync-merge-view/.github/workflows/.*' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Do the same for `ghcr.io/winllc/syncd-console` and the `-fips` tags. The release workflow's
summary lists every digest it signed. cosign contacts Sigstore's public services to verify a
keyless signature, so on an air-gapped network, verify on a connected machine before you mirror
the images (see [Air-gapped clusters](#air-gapped-clusters)).

**Images you build yourself**, from the source repository:

```bash
docker build -f deploy/container/Dockerfile --target engine -t registry.example.com/syncd:0.11.0 .
docker build -f deploy/container/Dockerfile --target console -t registry.example.com/syncd-console:0.11.0 .
# The FIPS variant
docker build -f deploy/container/Dockerfile --target engine -t registry.example.com/syncd:0.11.0-fips \
  --build-arg FEATURES=syncd/fips,syncd-console/fips .
```

The build is for the host's platform. Push the images to a registry your cluster can pull from,
then set `image.engine.repository`, `image.console.repository` and their `tag` in the chart's
values, and install the chart from the checkout: `helm install syncd ./deploy/helm/syncd ...` in
place of the `oci://` address below.

!!! note "The ENS licensing portal"
    From 0.5.0 syncd's files are on the portal's **Downloads** page, as the other ENS
    applications' are, but its bundles and packages are its own (no `<product>-<version>.tgz`
    chart file: the chart is on ghcr.io), and a signed release's `SHA256SUMS` is signed with
    syncd's own release key, not the ENS release key. [Releases and downloads](../releases.md)
    describes the portal and the signatures for the other products. syncd's **license** comes
    from the portal too (see [The license](#the-license)).

**Builds you make yourself.** `scripts/package.sh` in the source repository builds the bundle, the
`.deb` and the `.rpm` into `dist/`, for the host's architecture (on an aarch64 host,
`syncd-<version>-linux-aarch64.tar.gz`, `syncd_<version>_arm64.deb` and
`syncd-<version>-1.aarch64.rpm`), and `scripts/package-el8.sh` the RHEL 8 `.rpm`. From 0.5.0
each also builds the `syncd-capture` package from the same build. A FIPS build
(`deploy/packaging/build.sh --fips --packages`) has `-fips` in its name and a `FIPS` marker file.
See [FIPS 140-3 and DISA STIG](fips-and-stig.md). A build from source without the release's
license key accepts only development licenses and says `DEVELOPMENT LICENSE KEY` (see
[syncd licensing](licensing.md#release-builds-and-the-development-key)): don't run one in
production.

## Install from the bundle

```bash
sha256sum -c syncd-0.11.0-linux-x86_64.tar.gz.sha256
tar -xzf syncd-0.11.0-linux-x86_64.tar.gz
sudo ./syncd-0.11.0-linux-x86_64/install.sh --local-database
```

On aarch64, use `syncd-0.11.0-linux-aarch64.tar.gz`. For FIPS mode, use
`syncd-0.11.0-linux-x86_64-fips.tar.gz` (or, from 0.5.0, `syncd-0.11.0-linux-aarch64-fips.tar.gz`)
and add `--fips`.

`install.sh` runs `bin/syncdctl install` with the options you give it. On a host where syncd is
already installed (`/etc/syncd/console.env` exists), it runs `syncdctl upgrade` instead (see
[Upgrade](#upgrade)).

### The console's database

Choose one:

- **`--local-database`** sets the database up on this host's PostgreSQL server:
    - it creates a role named `syncd-console` and a database named `syncd_console`;
    - the console signs in through the local socket with peer authentication, so no password is
      stored;
    - it runs `psql` as the `postgres` system account against `/var/run/postgresql`, port 5432.
      Set `SYNCD_PG_SOCKET` and `SYNCD_PG_PORT` for another socket directory or port.
- **`--database-url-file FILE`** (since 0.5.5) uses a database server elsewhere. Create the
  database and its account first, then pass its URL in a file, on its first line. A URL with
  a password does not belong on the command line: every account on the host can read a
  running command's arguments (`ps`), and the shell's history keeps them.

    ```bash
    sudo sh -c 'umask 077 && cat >/root/syncd-database.url'    # paste the URL, then Ctrl-D:
    # postgres://syncd:secret@db.example.com/syncd_console?sslmode=require
    sudo ./install.sh --database-url-file /root/syncd-database.url
    sudo rm /root/syncd-database.url
    ```

- **`--database-url URL`** takes the URL itself, for one without a password. syncdctl gives
  PostgreSQL's tools (`pg_dump` for backups, `psql`) the URL without its password, and the
  password in their environment.

The URL is written to `CONSOLE_DATABASE_URL` in `/etc/syncd/console.env`, which only root and the
`syncd-console` account can read.

### syncdctl install options

| Option | Effect |
|---|---|
| `--local-database` | Creates the console's role and database on this host's PostgreSQL (above) |
| `--database-url-file FILE` | Uses the PostgreSQL database whose URL is on the file's first line (since 0.5.5; keeps a password off the command line) |
| `--database-url URL` | Uses this PostgreSQL database for the console; for a URL without a password |
| `--listen ADDR` | The console's address. Default `127.0.0.1:8080`. For other machines, give the console a certificate or put nginx in front (see [HTTPS in front of the console](#https-in-front-of-the-console)) |
| `--fips` | Runs both services with the FIPS 140-3 module (`SYNCD_FIPS_MODE=true` in both environment files). Refused unless the release is a FIPS build (the FIPS bundle) |
| `--no-start` | Installs everything but starts nothing. `syncdctl register` then starts the services and registers the engine in the console (running the installer again does the same) |

One of `--local-database`, `--database-url-file` and `--database-url` is required. `install` is refused on a host that
already has syncd; use `syncdctl upgrade` there.

### What the installer does

1. Checks the release against its `MANIFEST.sha256`.
2. Creates the `syncd` and `syncd-console` system accounts (no login shell, home
   `/var/lib/syncd`).
3. Copies the release to `/opt/syncd/releases/<version>` and points `/opt/syncd/current` at it.
   Links `syncd`, `syncd-console` and `syncdctl` into `/usr/local/bin`.
4. With `--local-database`, creates the role and database.
5. Writes the configuration to `/etc/syncd`: `console.env`, `engine.env` and
   `engine/engine.yaml`. Files that already exist are kept. From 0.5.0 the new `engine.yaml`
   gives the control API strict access: the console's certificate applies configurations, the
   command line's reads and operates (see [Control API access](#control-api-access)).
6. Issues the control API's certificates from a CA of the host's own, in `/etc/syncd/pki`. The
   engine and the console talk to each other over mutual TLS, even on loopback.
7. Installs the systemd units, enables and starts both services, and waits for both to be
   healthy (120 seconds, and from 0.12.0 10 minutes; `SYNCD_HEALTH_TIMEOUT` changes it).
8. Registers the engine in the console, as `local` at `127.0.0.1:7443`.

At the end it prints the console's address and the `admin` account's one-time password (see
[First sign-in](#first-sign-in)).

**An installation that did not finish.** When the services do not start, the installer stops
there and says so: once the cause is fixed, `sudo syncdctl register` (or the installer run
again) finishes steps 7 and 8. Until then `syncdctl status` says the installation is not
finished. From 0.6.1 an installation that stopped earlier, at step 6 (`openssl` failing while
it issued the certificates), is finished the same way: that run issues the certificates that
are missing and installs the systemd units the first run did not, with the configuration the
first run wrote. `openssl`'s error is now shown, naming which certificate it was making;
0.6.0 and 0.5.5 sent it to `/dev/null` and ended with nothing but `==> installing syncd
<version>`, and running the installer again only tried to start services that had no keys or
units. The installer finishes an installation with its own release, a newer one's included
(syncd never ran there, so there is nothing to upgrade), and a FIPS installation with a FIPS
build only. Under the CA `syncdctl` made (`/etc/syncd/pki/ca.key`) only missing certificates
are issued; certificates you put there yourself (a `ca.crt` without `syncdctl`'s `ca.key`) are
left as they are.

## Install from a package

```bash
sudo apt install ./syncd_0.11.0_amd64.deb            # Debian, Ubuntu (arm64: syncd_0.11.0_arm64.deb)
sudo dnf install ./syncd-0.11.0-1.x86_64.rpm         # RHEL, Rocky, Alma 9+, Fedora (aarch64: syncd-0.11.0-1.aarch64.rpm)
sudo dnf install ./syncd-0.11.0-1.el8.x86_64.rpm     # RHEL, Rocky, Alma 8
sudo syncdctl install --local-database              # or --database-url ...
```

The package unpacks the release to `/opt/syncd/releases/<version>`, installs the units in
`/usr/lib/systemd/system`, links the commands into `/usr/bin`, creates the service accounts, and
says how to finish. `syncdctl install`, with the [same options](#syncdctl-install-options), then
does the rest as with the bundle. From 0.4.0 the packages recommend `git`, which the console's Git
sync needs; apt installs recommended packages by default, dnf when its `install_weak_deps` is on.

A host installed from a package is upgraded and removed with the package manager. `syncdctl
upgrade`, `rollback` and `uninstall` refuse to run there and say so; `backup`, `restore` and
`status` work the same as on a bundle install. There are no FIPS packages: use the FIPS bundle for
FIPS mode.

### From the package repositories

New in 0.5.0. The same packages are in apt and dnf repositories, so that an upgrade is `apt
upgrade` or `dnf upgrade` rather than a download. They are served by GitHub Pages at
`https://winllc.github.io/ldap-sync-merge-view`, hold the newest three releases (never
pre-releases), and are signed with the release key: check its fingerprint against
`docs/RELEASE-KEY.md` in the source repository before you trust it. They exist from the first
release published with the signing key and with GitHub Pages set up; until then the address
answers 404 (see [Getting the release](#getting-the-release)).

!!! warning "Not published yet"
    0.5.0 to 0.11.0 were released without the signing key, so no repository has been published
    and the commands below do not work yet. Install and upgrade from the files on the portal's
    **Downloads** page, as in [Install from a package](#install-from-a-package).

=== "Debian, Ubuntu (amd64, arm64)"

    ```bash
    curl -fsSL https://winllc.github.io/ldap-sync-merge-view/syncd-release.gpg |
      sudo tee /usr/share/keyrings/syncd-release.gpg >/dev/null
    gpg --show-keys --fingerprint /usr/share/keyrings/syncd-release.gpg   # compare with RELEASE-KEY.md
    sudo curl -fsSL -o /etc/apt/sources.list.d/syncd.sources \
      https://winllc.github.io/ldap-sync-merge-view/syncd.sources
    sudo apt update && sudo apt install syncd
    sudo syncdctl install --local-database        # or --database-url ...
    ```

=== "RHEL, Rocky, Alma 9+, Fedora (x86_64, aarch64)"

    ```bash
    sudo curl -fsSL -o /etc/yum.repos.d/syncd.repo \
      https://winllc.github.io/ldap-sync-merge-view/syncd.repo
    sudo dnf install syncd        # dnf shows the key's fingerprint and asks: compare with RELEASE-KEY.md
    sudo syncdctl install --local-database
    ```

    On RHEL, Rocky and Alma 8 (x86_64), use `syncd-el8.repo`. RHEL 8's `rpm` checks RSA
    signatures only: if the release key is of another kind, the published `syncd-el8.repo` says
    `gpgcheck=0`, and the packages are still covered by the signed repository metadata, which
    holds their checksums.

`syncd.repo` sets `gpgcheck=1` (each package's signature) and `repo_gpgcheck=1` (the repository's
metadata). On a host without internet access, mirror the repository's directory tree (static
files), or keep installing from the downloaded package or the bundle. The repositories were
tested in CI with stand-in packages and a throwaway key only; the published ones have not been
installed from yet.

### The capture agent's package

New in 0.5.0. `syncd-capture` is the password capture agent alone, for the hosts of the directory
servers people change their passwords in (OpenLDAP, 389 Directory Server). It is not needed on the
engine's host, and the bundle's `install.sh` is not for a directory server:

```bash
sudo apt install ./syncd-capture_0.11.0_amd64.deb       # from the repositories, once published: apt install syncd-capture
sudo dnf install ./syncd-capture-0.11.0-1.x86_64.rpm    # from the repositories, once published: dnf install syncd-capture
                                                       # RHEL 8: ./syncd-capture-0.11.0-1.el8.x86_64.rpm
```

It installs the agent (`/usr/bin/syncd-capture`), a sample `/etc/syncd-capture/capture.conf`
(kept across upgrades), its systemd unit, a `syncd-capture` account with its state directory
`/var/lib/syncd-capture` (mode 0700: the enrollment and the spool of sealed changes), and, under
`/usr/share/syncd-capture`, the README and the directory hooks' source. It starts nothing: enroll
the agent with the engine first, then enable it. An upgrade of the package restarts a running
agent; removing it keeps the enrollment and the settings (`apt purge` removes them). The hooks are not shipped compiled: build the
OpenLDAP overlay against the installed slapd's source, or the 389 plugin against the server's
headers, on that host, and again when the directory server is upgraded. Nothing for Active
Directory is packaged: the Windows password filter is source only, and compile-checked only. The
steps are in [Password synchronisation](password-sync.md#capture-agents). The packaged agent has
not been started under systemd in the project's tests.

## HTTPS in front of the console

The console serves plain HTTP on `127.0.0.1:8080`. Its session cookie is `Secure`, so browsers
keep it only over HTTPS, or on `localhost`. Opened at `http://<server>:8080` from another machine,
sign-in cannot stick, and the sign-in page says so. To use the console from other machines, give
it HTTPS, in one of two ways:

| | [The console's own HTTPS](#the-consoles-own-https) | [nginx in front](#nginx-in-front-of-the-console) |
|---|---|---|
| Port | 1024 or above (for example 8443): the console doesn't run as root | 443 |
| Certificate | PEM files the console reads, picked up again within a minute when renewed | nginx's |
| HTTP/2, a certificate shared with other sites | No (HTTP/1.1 only) | Yes |
| Extra software | None | nginx |

### The console's own HTTPS

The console serves HTTPS itself when it is given a certificate. In `/etc/syncd/console.env`:

```bash
CONSOLE_LISTEN=0.0.0.0:8443
# The certificate, followed by its chain
CONSOLE_TLS_CERT=/etc/syncd/console-tls/fullchain.pem
CONSOLE_TLS_KEY=/etc/syncd/console-tls/privkey.pem
# For single sign-on
CONSOLE_PUBLIC_URL=https://syncd.example.com:8443
```

!!! warning "Comments in `console.env` go on lines of their own"
    systemd reads `console.env` as an `EnvironmentFile`, which takes everything after the `=` as
    the value, a `# ...` at the end of the line included. From 0.4.1 the release's templates
    (`/opt/syncd/current/share/config/console.env` and `engine.env`) keep every note on a line
    of its own. Your `/etc/syncd/console.env` is written at install only, so a host installed
    with 0.4.0 or earlier may still have commented lines that end with a note, for example
    `#CONSOLE_PUBLISH_HOOK_ON_ERROR=refuse   # or allow`. Uncommenting one as it is sets a wrong
    value, and the console refuses it or fails to start; from 0.4.1 its error then adds
    `` <setting> holds ` #` (a comment at the end of the line becomes part of the value) ``. Move
    the note to a line of its own when you uncomment a line. The same holds for `engine.env`,
    though the engine gives no such hint.

```bash
sudo chown root:syncd-console /etc/syncd/console-tls/*
sudo chmod 0640 /etc/syncd/console-tls/privkey.pem
sudo firewall-cmd --permanent --add-port=8443/tcp && sudo firewall-cmd --reload   # RHEL
sudo systemctl restart syncd-console
```

- **Both or neither.** `CONSOLE_TLS_CERT` and `CONSOLE_TLS_KEY` go together; the console refuses
  to start with one alone. It also refuses a file it cannot read, a certificate file with no
  certificate in it, and a key that does not go with the certificate, and names the file.
- **Renewals** (certbot's deploy hook copying the new files there, say) are picked up within a
  minute, without a restart, and logged as `TLS certificate loaded again`. A renewal that does
  not load is logged (`the changed TLS certificate does not load; keeping the previous one`), and
  the previous certificate stays in use.
- **Connections.** Each TLS handshake has 10 seconds, and a client that stalls holds up no other.
  The console offers HTTP/1.1 only. From 0.10.0, over HTTP or HTTPS, a request's headers must
  arrive within 30 seconds, and each part of a body within 30 seconds of the one before
  (`CONSOLE_CLIENT_TIMEOUT_SECONDS`); the console serves at most `CONSOLE_MAX_CONNECTIONS`
  (512) connections at once, and accepts the next when one closes. Keep it below the unit's
  open-file limit, `LimitNOFILE=8192` from 0.10.0. While that many clients hold connections
  without finishing their requests, connections already open are answered, but a new one can
  wait up to the client timeout or fail: a connection limit per address in a proxy in front
  (nginx `limit_conn`) stops many slow clients from one place.
- **`syncdctl`'s health check.** From 0.5.1, with `CONSOLE_TLS_CERT` set, `syncdctl` checks the
  console's health over HTTPS on this host (`https://127.0.0.1:8443/healthz` here; from 0.12.0
  `/livez`, so a background task that has stopped is a warning and does not roll an upgrade
  back) when an upgrade, a rollback, a restore or another command restarts it. It does not check the
  certificate, which names the public address: the check sends nothing but the request, to this
  host. 0.5.0's `syncdctl` asked over plain HTTP, which a console serving HTTPS does not answer.
- **Health.** Since 0.5.5 `/healthz` answers `ok`, or 503 naming each background task (the mail
  sender, the webhook sender, the audit outputs, the engine watcher, ...) that keeps stopping,
  waits to start again or says it cannot work: point monitoring at it. `/livez` answers `ok`
  while the console serves requests, whatever its tasks do; the Helm chart's probes use it, so
  a setting the console cannot use does not take its pages out of service.
- **Metrics.** From 0.10.0, with `CONSOLE_METRICS_LISTEN` (an address of its own, not the
  engine's `api.metrics_listen` on the same host), the console serves `/metrics` there, in plain HTTP and Prometheus' text format: its requests by route,
  method and status with their time, its database pool and its background tasks (see
  [Operator guide](operator-guide.md#monitoring)). From 0.12.0 the shipped alert rules watch it
  too: have Prometheus scrape it in a job called `syncd-console`.
- **Request ids.** From 0.10.0 every response carries `x-request-id` (the one nginx or another
  proxy sent, when it is a plain token, else a new one), and every line logged while a request
  is served names it (`request{id=...}`). `CONSOLE_ACCESS_LOG=true` adds one line per request.
- **`CONSOLE_TRUSTED_PROXIES`** is not needed: clients connect to the console directly, and the
  audit trail records their addresses.
- **HSTS.** From 0.5.0 the console sends `Strict-Transport-Security` when it serves HTTPS
  itself: `ENS_HSTS_MAX_AGE` seconds, a year by default (`0` sends none), and
  `ENS_HSTS_INCLUDE_SUBDOMAINS`. Behind nginx, nginx sends it.
- **Client certificates (CAC/PIV).** From 0.5.0 the console can sign people in with a client
  certificate, directly on its own HTTPS, or behind nginx through a header (the shipped nginx
  file has the lines to uncomment, with `ENS_X509_MODE=proxy`). See
  [Single sign-on](single-sign-on.md).
- **Older hosts.** A host installed before 0.3.0 keeps its `console.env`, so the commented
  `CONSOLE_TLS_CERT` and `CONSOLE_TLS_KEY` lines of a new install's file are not in it. Add the
  settings yourself.

### nginx in front of the console

For port 443, a certificate shared with other sites, or HTTP/2, put nginx with TLS in front of the
console. The release ships an nginx configuration in `/opt/syncd/current/share/nginx/syncd.conf`.

Below, replace `syncd.example.com` and `192.0.2.10` with the server's name and address.

**1. Install nginx** and open HTTPS in the firewall.

=== "RHEL, Rocky, Alma 8 and 9"

    ```bash
    sudo dnf install -y nginx
    sudo setsebool -P httpd_can_network_connect 1     # SELinux: let nginx reach the console
    sudo firewall-cmd --permanent --add-service=https --add-service=http
    sudo firewall-cmd --reload
    ```

=== "Ubuntu, Debian"

    ```bash
    sudo apt-get install -y nginx
    sudo rm -f /etc/nginx/sites-enabled/default
    sudo ufw allow 'Nginx Full'                        # if ufw is enabled
    ```

**2. Create a certificate.** With a certificate from your CA, copy it and its key to
`/etc/nginx/tls/syncd.crt` and `/etc/nginx/tls/syncd.key`. For a self-signed one, list every name
and address people will type (browsers check `subjectAltName`):

```bash
sudo install -d -m 0750 /etc/nginx/tls
sudo openssl req -x509 -newkey rsa:2048 -nodes -days 825 \
  -subj "/CN=syncd.example.com" \
  -addext "subjectAltName=DNS:syncd.example.com,IP:192.0.2.10" \
  -keyout /etc/nginx/tls/syncd.key -out /etc/nginx/tls/syncd.crt
sudo chmod 600 /etc/nginx/tls/syncd.key
```

**3. Install the nginx configuration**, with your names in `server_name`:

```bash
sudo cp /opt/syncd/current/share/nginx/syncd.conf /etc/nginx/conf.d/syncd.conf
sudo sed -i 's/server_name syncd.example.com;/server_name syncd.example.com 192.0.2.10;/' \
  /etc/nginx/conf.d/syncd.conf
sudo nginx -t && sudo systemctl enable --now nginx && sudo systemctl reload nginx
```

The shipped configuration redirects port 80 to HTTPS, allows TLS 1.2 and 1.3, accepts request
bodies up to 2 MB (configuration imports), sets `X-Forwarded-For` to the client's address
(replacing whatever the client sent), and turns buffering off with a one-hour read timeout, for the
live status stream (server-sent events). From 0.5.0 it also sends HSTS (`max-age` a year), and
has commented lines for certificate sign-in through the proxy. From 0.10.0 it has a location of
its own for a manual system's CSV import (`/api/v1/governance/systems/<id>/import`), which takes
bodies up to 64 MiB, passes them on as they come rather than holding them in a file first, and
waits up to 10 minutes for the answer. From 0.12.0 it has one more, for the comparison on an
engine's **Parity** page (`/api/v1/engines/<id>/parity`): bodies up to 32 MiB, which the console
accepts, and 10 minutes for the answer; with certificate sign-in through nginx, uncomment its
`X-SSL-Client-Cert` line too. An upgrade does not change the file a host copied: copy the new one,
or add the locations by hand, for requests over 2 MB.

**4. Tell the console about the proxy** in `/etc/syncd/console.env`, then restart it:

```bash
# Reachable through nginx only
CONSOLE_LISTEN=127.0.0.1:8080
# Also the base of the single sign-on redirect URI
CONSOLE_PUBLIC_URL=https://syncd.example.com
# Believe nginx's X-Forwarded-For
CONSOLE_TRUSTED_PROXIES=127.0.0.1
```

```bash
sudo systemctl restart syncd-console
```

`CONSOLE_TRUSTED_PROXIES` lists the proxies (addresses or CIDR ranges, comma-separated) whose
`X-Forwarded-For` header names the client. With it, the audit trail records users' own addresses,
and the sign-in limit (20 attempts per address in 5 minutes) applies to each user. Without it,
every request seems to come from nginx: the audit trail shows `127.0.0.1`, and all users share one
sign-in budget. List only proxies you run; a request from anywhere else is taken at its own
address, whatever header it sends. From 0.10.0, once the limiter's table is full, a new address
shares an entry with the others of its network (an IPv4 /24, an IPv6 /48) rather than one with
every client, so a flood from many addresses uses up its own networks' budget.

**5. Check it:**

```bash
curl -k -o /dev/null -w '%{http_code}\n' https://syncd.example.com/   # 200
sudo syncdctl status                                                   # users: https://...
```

Then open `https://syncd.example.com`. With a self-signed certificate the browser warns once;
accept it, or import `/etc/nginx/tls/syncd.crt` into the clients' trusted certificates (Windows:
`certmgr.msc`, Trusted Root Certification Authorities; macOS: Keychain Access, Always Trust; Linux:
copy it to `/usr/local/share/ca-certificates/` and run `update-ca-certificates`).

!!! warning "Listening beyond loopback without HTTPS"
    If `CONSOLE_LISTEN` is not a loopback address, the console has no certificate of its own, and
    `CONSOLE_PUBLIC_URL` is not an `https://` address, the console logs a warning at startup:
    browsers on other machines will not keep its session cookie. It still starts.

## First sign-in

1. Open the console (through nginx, or `http://127.0.0.1:8080` on the host itself).
2. Sign in as `admin` with the one-time password the installer printed. It is also in
   `/var/lib/syncd/console/initial-admin-password` (mode 0600, readable by `syncd-console` only)
   until it has been used. From 0.10.0 the console's start-up banner in its log names only that
   file, not the password, and a generated password not changed within 7 days is refused.
3. Set a new password. Nothing else works until you do. A password needs at least 12 characters,
   and may not be the username or `admin` (from 0.5.0 the sign-in policy's `ENS_PASSWORD_*`
   settings can ask for more). Once it is changed, the file is deleted.

An installer can supply the first password instead, with `CONSOLE_ADMIN_PASSWORD` or
`CONSOLE_ADMIN_PASSWORD_FILE` in `console.env` before the first start. `admin` and empty passwords
are refused, and so is one that breaks the password rule: the console does not start.

If the account locked, or the password is lost, issue a new one-time password on the host:

```bash
sudo systemd-run --wait --pipe --collect \
  -p User=syncd-console -p Group=syncd-console -p EnvironmentFile=/etc/syncd/console.env \
  -E CONSOLE_DATA_DIR=/var/lib/syncd/console \
  /opt/syncd/current/bin/syncd-console admin reset-password --user admin
```

It prints the password, unlocks the account, signs out its sessions and records
`user.password_reset` in the audit trail. It refuses an account that signs in through single
sign-on, as the **Users** page does: a password would let it sign in without the identity
provider and its MFA. To give one anyway, while the provider is unavailable say, add
`--allow-single-sign-on`; the audit record then notes `single_sign_on: true`. On Kubernetes, run
the same command in the console's pod (see [Install with Helm](#install-with-helm)). Next steps:
add accounts and roles, and set up [single sign-on](single-sign-on.md) if you use it
([Admin guide](admin-guide.md)).

## The license

New in 0.5.0. syncd needs a license file from the ENS licensing portal; a new installation
evaluates with everything enabled for 30 days from its first start, then has a 30-day grace
period, after which publishing configuration changes is refused. Sync never stops. Request the
license with the **installation id**, which the console's **License** page shows (or
`sudo syncdctl license status` on the console's host), then install it one of these ways:

| Where | How |
|---|---|
| The console, by hand | Upload it on the **License** page (administrators with a role on everything) |
| The console's host, as a file | `sudo syncdctl license install L-0001.lic`: checks the file with this release's keys, installs it as `/etc/syncd/license.lic` (root, readable by `syncd-console`), sets `CONSOLE_LICENSE_FILE` in `/etc/syncd/console.env` and restarts the console. A renewal is the same command again. Suits air-gapped hosts |
| Kubernetes | A Secret named in `console.license.existingSecret` (see [The license on Kubernetes](#the-license-on-kubernetes)) |
| An engine without a console | `engine.license_file` in its `engine.yaml` (relative to that file, readable by `syncd`, read every minute). `syncd license show` gives the state and the installation id; `syncd license verify FILE` checks a file first |

The console gives its engines the license. What the states, packs and managed identities mean,
and what a block does and does not stop, are in [syncd licensing](licensing.md). `syncdctl
license` was not run on a packaged host before 0.5.0 was released.

## Registering engines

The installer registers the engine on the same host as `local`. A console can manage more engines:
an administrator registers each one under **Engines** → **Register engine**, with:

| Field | |
|---|---|
| Name | 1 to 64 letters, digits, `.`, `_` or `-` |
| Control API address | `host:port`, as in the engine's `api.listen`; or `unix:` and the absolute path of its control socket (`unix:/run/syncd/control.sock`, as in `api.control_socket`) |
| Engine CA certificate, console client certificate and key (PEM) | For mutual TLS. Required unless the address is on loopback or a `unix:` socket, and refused with a `unix:` address. The key is stored encrypted with the console's master key and never shown again |

The console checks that the engine answers before it saves it, and records `engine.register` in
the audit trail. On the host, `syncd-console admin register-engine --name N --address HOST:PORT
--server-ca FILE --client-cert FILE --client-key FILE` does the same. With an engine of that name
registered already:

- **Without `--update`** it does nothing (`engine N is registered already`). From 0.4.0 it fails
  instead when the stored client key no longer opens with the console's master key (the key was
  replaced), and says why: `engine N is registered, but this console's master key cannot open its
  stored client key`. `POST /api/v1/engines` answers the same, with `400`.
- **With `--update`** (`replace: true` through the API) it replaces that engine's address and
  credentials, keeping its id, configuration versions and environment, and records
  `engine.update`. When the stored key could not be opened, it seals the new one over it and
  records `engine.re-registered`. `syncdctl renew-certs` and the Helm chart's registration Job
  use it.
- **`--environment ENV`** sets the environment the engine runs in (see
  [Configuration as code](config-as-code.md)): `default` for a new engine unless given. With
  `--update`, the engine keeps the environment it has unless `--environment` is given. In 0.4.0,
  `--update` without it moved the engine back to `default`, so a `renew-certs` or a
  `helm upgrade` did.

`syncd-console admin rename-engine --from A --to B` renames a registered engine, keeping its id,
configuration versions, reports and history; it does nothing when no engine is called `A`, or
one is called `B` already, and records `engine.renamed`. New in 0.4.1; the Helm chart runs it when
HA is turned on (see [An active/passive pair](#an-active-passive-pair)). It does not change engine
names in the console's settings (`CONSOLE_SELF_SERVICE_ENGINE`, `CONSOLE_CONFIG_GIT_ENGINES`):
change those by hand. From 0.5.0 the console warns about such a setting that names no registered
engine, at start, at `rename-engine` and on the **Engines** page, and a running console picks up
a `register-engine --update` or `rename-engine` made by another process without a restart (0.4.1
kept the old address and certificates until it was restarted). From 0.5.0 an engine's name is
also what scoped roles name (`operator@engine:hr-1`), and a rename renames those assignments
too.

A `unix:` address only works for a console on the engine's host, running as a user that may open
the socket. The socket is mode 0600, owned by the engine's user, so the packaged
`syncd-console` account cannot open it: the installer keeps registering the engine at
`127.0.0.1:7443` with mutual TLS.

The engine's page in the console warns when the console's client certificate for the engine has
less than 60 days left, and when it has expired. See
[Certificates](operator-guide.md#certificates) for renewing them.

!!! note "Engines on other hosts"
    The installed engine's control API listens on `127.0.0.1:7443`, and its certificate (from the
    host's own CA) names only `localhost`, `127.0.0.1` and `::1`. For a console on another host to
    manage it, the engine needs an `api.listen` that host can reach, and a certificate for the name
    the console uses. `api` can only be changed in the engine's file on its host (see
    [Configuration](configuration.md)). syncdctl issues such certificates only for the engines
    of a pair (`syncdctl ha`, below), and otherwise `syncdctl renew-certs` renews them for
    `localhost` only.

## Control API access

New in 0.5.0. Every call to the engine's control API belongs to a tier, each including the one
before: `read` (status, lists, reports; up to 0.10.2 simulations too), `operate` (runs, approvals,
dead-letter actions, joins, backups and HA snapshots, revealing values, and from 0.11.0
simulations, comparisons of join rules and replays), and `configure` (applying a
configuration). Setting passwords through the API (`syncd password set`, adding or binding a
capture agent) needs `passwords` on top of `operate`, which no certificate has by default; on the
engine's host, `sudo syncd password ...` goes through the control socket, which may. From 0.7.0
so do `ResetPassword` and `UnlockAccount`: for the console's **My password** page and the reset
links to reset passwords and unlock accounts on an engine in strict mode, list the console's
certificate (`syncd console`) under `api.access.passwords`. The new governance calls need no
change: `ApplyGrants` is `configure`, which the console's certificate has, `ListGrantStates` is
`read` and `ListInventory` is `operate`.

From 0.5.1, on an engine that holds password keys (a password key or the agents' CA on disk),
what hands them out needs `passwords` too: backups, HA snapshots and following the password
queue (`Backup`, `PullSnapshot`, `PullSnapshotFiles`, `FollowPasswordQueue`). In strict mode
`syncd backup` and `syncdctl backup --to` on such an engine are then served only through the
control socket: uncomment `api.control_socket` in `/etc/syncd/engine/engine.yaml` and restart the
engine (`syncdctl backup --to` runs `syncd backup` as the engine's user, which opens it). The
plain-text loopback listener, without `api.tls`, serves backups, snapshots and the password
queue only with both `api.local_control` and `api.local_reveal`; `local_reveal` alone no longer
does.
`api.access` in `engine.yaml` names which
client certificate (by common name, or a `uri:` subject alternative name) has which tier; the
settings are in [Configuration](configuration.md#control-api-api), and the reasons in
[Security](security.md#the-engine-control-api). Two more settings of the `api` section belong
beside it: from 0.11.0 `api.access.approvers`, who may approve a decision that needs
[two approvers](configuration.md#approvers), and from 0.12.0 `api.probe_paths`, the directories
from which a configuration that is not applied yet
[may be tried](configuration.md#probe-paths).

| Install | Access | What it means |
|---|---|---|
| New in 0.5.0 (the installer's `engine.yaml`, the container image's) | `mode: strict` | The console's certificate (`syncd console`) applies configurations; the command line's (`cli.crt`, `syncd command line`, readable by the `syncd` group) and the control socket read and operate. `sudo syncd apply-config` is refused (`ApplyConfig needs the configure tier`): configurations go through the console, its approvals and its gates |
| Upgraded from 0.4.1 or earlier | No `access` section: compatible | Every certificate the client CA signed may do everything, as before, including `cli.crt`. The engine warns at every start, `syncd status` says `control API access: COMPATIBLE`, and the console warns on the engine's page |

**Opting an upgraded host in:**

```bash
sudo syncdctl api-access strict --dry-run      # what it would change
sudo syncdctl api-access strict
```

It adds the new-install `access` section to the `api` section of
`/etc/syncd/engine/engine.yaml`, checks it with `syncd validate`, restarts the engine, and checks
that `syncd status` says `control API access: strict`; otherwise it puts the previous file back
(a copy stays in `/etc/syncd/engine/before-api-access-<time>/`). A second run changes nothing.
Then, in the console, **import the running configuration** on the engine's **Configuration**
page before the next publish: the engine refuses a published configuration that changes its
`api` section. With an HA pair, do it on both hosts. The command does not edit an `api` section
written on one line (it says so); there is no command back to compatible mode other than the
saved copy. `sudo syncdctl api-access status` shows the engine's lines on access.

**Signed configurations.** With `engine.require_signed_config`, the engine applies only a
configuration the console signed for it (ECDSA P-256, bound to a value the engine issues anew at
every start and reload), whoever sends it. On a host whose console is local:

```bash
sudo syncdctl api-access signing-key --from-console             # trust the console's key
sudo syncdctl api-access signing-key --from-console --require   # and apply nothing unsigned
```

The first installs the key as `/etc/syncd/pki/console-signing.pub` and names it in
`engine.config_signing_keys`; signed publishes then show as `signed by key <id>` in `syncd
status`. Publish once from the console in between, then add `--require`, and import the running
configuration in the console again. For a console on another host, write its key with
`syncd-console admin config-signing-key --out FILE` there and give the file to `syncdctl
api-access signing-key FILE`. On Kubernetes, see
[Control API access on Kubernetes](#control-api-access-on-kubernetes).

`engine.data_dir`, `engine.ha`, `engine.require_signed_config` with `engine.config_signing_keys`,
`engine.license_file` and the `api` section can only be changed on the engine's host. Neither
tiers nor signatures protect against root on the engine's host, who can edit the configuration
file. The console reports a running configuration it did not publish (`config.unpublished-running`
in the audit trail and as a webhook event).

## An active/passive pair on hosts

New in 0.4.0. Two engines on two hosts, with the same configuration, share a lease in PostgreSQL
(the console's database works) or in a file on a shared file system (or, on Kubernetes, from
0.5.0, a Lease object). The one holding it runs the sources and the exports; the other keeps a
warm copy of the store from snapshots, follows the queued password changes, and takes over when
the lease expires. How it works, its failover window and its limits are in
[High availability](availability-and-sizing.md#high-availability); running it is in the
[Operator guide](operator-guide.md#high-availability).

### Setting up a pair with syncdctl

New in 0.5.0. On two hosts installed as usual (`syncdctl install` on each, from the bundle or the
packages):

```bash
# On the first host: the lease is a PostgreSQL database both hosts reach (the console's works
# when both reach it), or --lease-path FILE on a file system both share.
sudo syncdctl ha init --name idm \
  --lease-url 'postgres://syncd:secret@db.example.gov/syncd_console?sslmode=require' \
  --advertise idm1.example.gov

# Copy /root/syncd-ha-idm.join to the second host over a channel you trust, then there:
sudo syncdctl ha join syncd-ha-idm.join --advertise idm2.example.gov

# Delete the join file on both hosts. On the host whose console manages the pair, register
# the other host's engine (the console shows the two as one pair):
sudo syncdctl ha register idm2 idm2.example.gov:7443
```

- **What they do.** `ha init` keeps the first host's CA and writes it, with its key, into the join
  file; `ha join` puts it in place of the second host's, issues the console's and the command
  line's certificates from it, and gives the second host's console its new credentials. Each
  issues an engine certificate for `localhost` and the `--advertise` name (which `renew-certs`
  keeps from then on, reading `SYNCD_HA_ADVERTISE`), sets `api.listen: 0.0.0.0:7443`, writes the
  pair's `SYNCD_HA_*` settings to `/etc/syncd/engine.env` (`engine.yaml` says nothing of the pair,
  so one published configuration suits both), restarts the engine and waits for `syncd status`
  to show the lease held. If the engine does not start, the previous certificates, `engine.yaml`
  and `engine.env` are put back (kept in `/etc/syncd/pki/before-ha-<time>`); from 0.5.1, on the
  first host, also when the engine does not see the lease, so that it goes on running alone as
  before.
- **Options.** `--advertise` is the name the other engine reaches this host's API by (the host's
  fully qualified name by default); `--member` this engine's name in the pair (the host name):
  give each engine its own. `--ttl` (15) and `--snapshot-every` (60) go to `ha init` and are
  carried to the second host. `--dry-run` shows what would change; both ask before changing
  anything (`--yes` skips it) and can be run again. `sudo syncdctl ha status` prints the engine's
  line on the pair.
- **A lease file** (`--lease-path`). The file's directory must exist on both hosts (the shared
  file system mounted there), and must be an absolute path without blanks, `%` or `\`. From
  0.5.1 each command writes a systemd drop-in that lets the engine write there,
  `/etc/systemd/system/syncd.service.d/ha-lease.conf` (`ReadWritePaths=` and
  `RequiresMountsFor=` for the directory): the engine's unit otherwise lets it write only its own
  directories. With 0.5.0, add such a drop-in by hand. `syncdctl uninstall --purge` removes it.
- **Sealed password keys.** When the first host seals its password keys, the join file carries
  the passphrase and `ha join` installs it at the same path. A second host that seals its keys
  with another passphrase, or seals them when the first does not, is refused.
- **The join file** holds the CA's private key, the lease database's URL with its password and,
  when the keys are sealed, their passphrase: copy it as a secret and delete it afterwards.
- **Left to you:** open the control API's port (7443) between the two hosts (`syncdctl ha` opens
  no firewall port), and import the running configuration in the console before the next
  publish (the `api` section changed on the host). In strict control API access, when the pair
  delivers passwords, list the certificate the passive engine pulls snapshots with (`cli.crt`,
  `syncd command line`, unless `engine.ha.peer` names another) under `api.access.passwords` on
  both hosts (see [Passwords and the pair](#passwords-and-the-pair)); from 0.5.1 the commands say
  so. `ha init` and `ha join` refuse a host whose `engine.yaml` has an `engine.ha` section of its
  own, and `syncdctl renew-certs --new-ca` on one host breaks the pair until both commands are
  run again.

### Setting up a pair by hand

The same, step by step, for hosts whose certificates syncdctl did not issue:

1. **One CA for both hosts.** Copy `/etc/syncd/pki/ca.crt` and `ca.key` from the first host over
   the second's, and run `sudo syncdctl renew-certs` there. On each host, replace
   `/etc/syncd/pki/engine.crt` and `engine.key` with a certificate from that CA that names the
   host (your PKI, or `openssl` with `subjectAltName=DNS:idm1.example.gov` and
   `extendedKeyUsage=serverAuth`). The command line's `cli.crt` is what a passive engine pulls
   snapshots with.
2. **Configure both engines**: `api.listen: 0.0.0.0:7443` with `api.tls` in
   `/etc/syncd/engine/engine.yaml`, and the pair either in `engine.ha` or in `/etc/syncd/engine.env`
   (`SYNCD_HA_NAME`, `SYNCD_HA_LEASE_URL` or `SYNCD_HA_LEASE_PATH`, `SYNCD_HA_LEASE_TTL_SECS`,
   `SYNCD_HA_SNAPSHOT_EVERY_SECS`, and this host's `SYNCD_HA_MEMBER` and `SYNCD_HA_ADVERTISE`):

    ```yaml
    engine:
      data_dir: /var/lib/syncd/engine
      ha:
        name: idm                          # the pair: both engines use the same name
        lease:
          backend: postgres                # or file, with path: on a file system both hosts share
          url: { env: SYNCD_HA_LEASE_URL } # postgres://user:password@db.example.gov/syncd_console
          # tls_verify: true               # check the database's certificate (ca_file: ...)
          ttl_secs: 15                     # at least 3
        snapshot_every_secs: 60            # the default from 0.5.0 (300 before); at least 10
        # password_replication_wait_ms: 2000  # how long a submitted password change waits for
        #                                  # the passive engine to have it; 0: not at all
        # role: passive                    # a standby that never takes the lease
        # member: idm1                     # this engine's name in the pair; the host name by default
        # advertise: idm1.example.gov:7443 # where the other engine reaches this one's API
    ```

3. **Open 7443 between the two hosts**, so each engine reaches the other's control API.
4. **Start the first engine, then the second.** The first takes the lease; the second starts
   passive and pulls a snapshot.
5. **Register both engines in the console**, each at its host's address with mutual TLS (see
   [Registering engines](#registering-engines)). The console shows them as one pair.

`SYNCD_HA_MEMBER` and `SYNCD_HA_ADVERTISE`, when set and not empty, override `member` and
`advertise` (from 0.4.1). A file with an `engine.ha` of its own keeps it. `engine.ha` can only
be changed on the host: the engine refuses a configuration published from the console that
changes it. On Kubernetes, `engine.ha.enabled` does all of this (see
[An active/passive pair](#an-active-passive-pair)).

### Passwords and the pair

- **Keys.** The snapshots carry the engine's password keys and the agents' CA, so the engine that
  takes over opens the password changes queued in the store. When the keys are sealed (see
  [The password keys](operator-guide.md#the-password-keys)), both engines need the same
  `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` passphrase: an engine with another one, or none, refuses
  to start on a snapshot's keys.
- **Queued changes** (from 0.5.0) are followed by the passive engine write by write between
  snapshots, so they survive a failover. A submitted change waits up to
  `password_replication_wait_ms` (2000) for the passive engine to have it, and is accepted
  either way.
- **Capture agents reach either engine** (from 0.5.0): with `passwords.ingest`, the passive
  engine listens on the ingest port too and hands every call to the active one. Give agents one
  name that reaches both hosts (DNS with both addresses, a load balancer, a virtual address) and
  list it in `passwords.ingest.names` on both. In strict mode, the active engine takes these
  calls only from a certificate listed under `api.access.passwords`.
- **Strict access** (from 0.5.1). Whenever the pair delivers passwords, with agents or not, the
  active engine holds password keys, and gives its snapshots and its password queue, which carry
  the keys or are sealed to them, only to a certificate listed under `api.access.passwords` (or
  the control socket). List the one the passive engine uses, on both hosts: by default `cli.crt`
  (`syncd command line`), which the `syncd` group can read; a certificate of its own for the pair
  (`engine.ha.peer.cert_file` and `key_file`, its common name under `operate` and `passwords`)
  keeps that power from the group. Without it the passive engine's pulls are refused
  (`pulling a store snapshot failed`, with `... hands out the password keys: in strict mode it
  needs a client certificate listed under api.access.passwords ...`).

## Install with Helm

The chart (`deploy/helm/syncd` in the source repository, published as
`oci://ghcr.io/winllc/charts/syncd`, under the release's version; 0.6.1's and 0.7.0's were
not published) runs the two
[container images](#container-images-and-the-helm-chart):

- **The engine** is a StatefulSet with **one replica**, or two with `engine.ha.enabled` (an
  [active/passive pair](#an-active-passive-pair)). Its store and its configuration file are on a
  volume, one per engine.
- **The console** is a Deployment. It keeps its data in a PostgreSQL that you provide.
- **The chart issues the control API's certificates** (mutual TLS between the console and the
  engine) from a CA of its own, and generates the console's master key and the initial `admin`
  password. All of them are kept across upgrades and uninstalls, or, from 0.5.1, come from
  Secrets of your own ([GitOps](#gitops)).
- **A Job registers the engine in the console** after each install and upgrade.

| Requirement | Notes |
|---|---|
| **Kubernetes on amd64 or arm64 nodes** | Both platforms, and from 0.5.0 the FIPS images too, unless the release was built without arm64 (see [Container images](#container-images-and-the-helm-chart)). The CI tests run on kind; EKS, AKS, GKE and OpenShift are not tested |
| **Helm 3.8 or newer** | For OCI charts. CI uses Helm 3.16 |
| **PostgreSQL 13 or newer** | For the console, outside the chart: the chart has no bundled database. An HA pair keeps its lease there too |
| **A StorageClass** | The cluster's default, or one you name, for the engine's volume (`ReadWriteOnce`, 10 GiB by default) |
| **An Ingress controller** *(recommended)* | To reach the console from outside the cluster, with TLS |
| **Prometheus Operator** *(optional)* | For the ServiceMonitor and the PrometheusRule |
| **A CNI that enforces NetworkPolicies** *(optional)* | For `networkPolicy.enabled` |
| **Network access from the engine's pod** | To the databases and directories it reads and writes |

### 1. Install the chart

Create the console's database, as for a host install:

```sql
CREATE ROLE syncd_console LOGIN PASSWORD '...';
CREATE DATABASE syncd_console OWNER syncd_console;
```

Create the namespace, and a Secret with the secrets the engine's configuration will refer to
(`password: { env: HR_DB_PASSWORD }`). Its keys become the engine's environment variables. It can
be added later too.

```bash
kubectl create namespace syncd
kubectl -n syncd create secret generic syncd-engine-env \
  --from-literal=HR_DB_PASSWORD='...' --from-literal=TARGET_LDAP_PASSWORD='...'
kubectl -n syncd create secret generic syncd-console-db \
  --from-literal=url='postgres://syncd_console:...@db.example.com:5432/syncd_console?sslmode=require'
```

Write your values to a file, for example `syncd-values.yaml`:

```yaml
engine:
  envFromSecret: syncd-engine-env
console:
  database:
    existingSecret: syncd-console-db       # key url
  trustedProxies: 10.0.0.0/8               # the ingress controller's pods
  ingress:
    enabled: true
    className: nginx
    host: syncd.example.com
    tls:
      - secretName: syncd-tls
        hosts: [syncd.example.com]
```

Then install:

```bash
helm install syncd oci://ghcr.io/winllc/charts/syncd --version 0.11.0 \
  --namespace syncd -f syncd-values.yaml --wait
```

Charts 0.10.2 and 0.11.0 change nothing in chart 0.10.0 but their version, their `appVersion` and
comments in `values.yaml`; chart 0.10.1 was not published. Chart 0.12.0, not published yet, adds
the values marked so below, new alert rules, and a longer deadline for the
registration Job (see [Upgrading from 0.11.0 to 0.12.0](#upgrading-from-0110-to-0120)).
Chart 0.10.0 changes values and templates (`git diff v0.9.4 v0.10.0 -- deploy/helm`): the
engine requests the 4Gi of memory it is limited to (512Mi before), the console's memory limit is
1Gi (512Mi before), the console gets a startup probe (`console.startupProbe`), and the alert rules
gain five (see [Upgrading from 0.9.4 to 0.10.0](#upgrading-from-094-to-0100)).
Charts 0.9.4, 0.9.3 and 0.9.2 change nothing in chart 0.9.1 but their version and `appVersion`
(`git diff v0.9.1 v0.9.4 -- deploy/helm`); chart 0.9.1 changes nothing in chart 0.9.0 but its
version, its `appVersion` and the alert rules it ships (`files/syncd-alerts.yaml` gains `SyncdRegistryHeldNotAsked`); chart 0.9.0 changes
nothing in chart 0.8.1 but its version, its `appVersion` and the alert rules (the eight alerts
of the [master user record](master-user-record.md#metrics-and-alerts)); charts 0.8.1, 0.8.0 and 0.7.1
change nothing in chart 0.6.0 but their version and `appVersion`: the templates and values are
the same (`git diff v0.6.0 v0.8.1 -- deploy/helm`). The image tags default to the `appVersion`,
so a chart runs its own release's images. Chart 0.7.0 was not published: to run 0.7.0
itself, install the chart from a checkout of the source repository at the tag `v0.7.0`, or chart
0.6.0 with `--set image.engine.tag=0.7.0 --set image.console.tag=0.7.0`, which renders the
same resources except for their `app.kubernetes.io/version` label.

Or install from a checkout of the source repository, with images you built and pushed:

```bash
helm install syncd ./deploy/helm/syncd --namespace syncd -f syncd-values.yaml --wait \
  --set image.engine.repository=registry.example.com/syncd \
  --set image.console.repository=registry.example.com/syncd-console
```

`console.database.url` or `console.database.existingSecret` is required. The chart stops with
`console.database.url or console.database.existingSecret is required` if both are missing.

The resources are named after the release: `<release>-syncd-...`, or `<release>-...` when the
release's name contains `syncd`. For a release named `syncd`, as here, they are the StatefulSet
`syncd-engine` (pod `syncd-engine-0`), the Deployment and Service `syncd-console`, the Service
`syncd-engine`, the Secrets `syncd-console` and `syncd-pki`, and the Job `syncd-register`. The
examples on these pages use those names. [Production values](#production-values) covers single
sign-on, the console's own HTTPS, extra volumes, NetworkPolicies, the alert rules, password
synchronisation and an HA pair.

### 2. First sign-in

`helm status syncd -n syncd` prints how to read the initial `admin` password:

```bash
kubectl -n syncd get secret syncd-console -o jsonpath='{.data.admin-password}' | base64 -d; echo
```

Sign in with it; it must be changed then, as on a host (see [First sign-in](#first-sign-in)).
Without an Ingress, use a port-forward:

```bash
kubectl -n syncd port-forward svc/syncd-console 8080:8080     # then http://127.0.0.1:8080
```

(With `console.tls.existingSecret`, open `https://127.0.0.1:8080` instead.)

The engine starts with no sources and waits for the console to publish a configuration. It is
registered in the console under the release's name (`syncd` here), not `local`. Configure it in
the console as on any other install.

To issue a new one-time password (a locked or lost `admin` account), run the console's own command
in its pod. The image has no shell, but the pod has the console's settings:

```bash
kubectl -n syncd exec deploy/syncd-console -- syncd-console admin reset-password --user admin
```

### 3. Key values

| Value | Default | What it sets |
|---|---|---|
| `image.engine.repository`, `.tag`, `.pullPolicy` | `ghcr.io/winllc/syncd`, the chart's `appVersion`, `IfNotPresent` | The engine's image. `<version>-fips` for the FIPS image |
| `image.console.repository`, `.tag`, `.pullPolicy` | `ghcr.io/winllc/syncd-console`, the chart's `appVersion`, `IfNotPresent` | The console's image, also used by the registration Job |
| `imagePullSecrets` | `[]` | For a private registry or mirror |
| `podSecurityContext`, `securityContext` | uid and gid 65532, `fsGroup` 65532, `runAsNonRoot`, seccomp `RuntimeDefault`; no privilege escalation, read-only root file system, every capability dropped | Both components and the Job |
| `engine.name` | The release's name | The name the console knows the engine by |
| `engine.environment` | | The console environment the engine runs in, passed to each registration (`--environment`). Empty: a new engine runs in `default`, and a registered one keeps the one it has. New in 0.4.1 |
| `engine.envFromSecret` | | A Secret whose keys become the engine's environment variables: the secrets its configuration refers to, and S3 keys for backups |
| `engine.env` | `[]` | More environment variables, for example `RUST_LOG` or `SYNCD_FIPS_MODE` |
| `engine.extraVolumes`, `.extraVolumeMounts` | `[]` | More volumes on the engine's pod: a Kerberos keytab, a CSV inbox, secrets from a vault (see [Extra volumes](#extra-volumes)) |
| `engine.extraCaCertificates.configMap`, `.secret` | | A ConfigMap or a Secret (one of the two) of CA certificates, every key a file under `/etc/syncd/ca`, for connectors' `ca_file` (see [CA certificates](#ca-certificates)). New in 0.5.0 |
| `engine.serviceAccount.create`, `.name`, `.annotations` | `false`, , `{}` | The engine pods' service account (see [Service accounts](#service-accounts)). New in 0.5.0 |
| `engine.configSigning.publicKey`, `.existingConfigMap`, `.existingSecret`, `.key` | , , , `console-signing.pub` | The console's configuration signing key, mounted at `/etc/syncd/config-signing/<key>` (see [Control API access on Kubernetes](#control-api-access-on-kubernetes)). New in 0.5.0 |
| `engine.passwordKeyPassphrase.existingSecret`, `.key`, `.previousKey` | , `passphrase`, | A Secret of yours holding the passphrase that seals the password keys; `previousKey` (new in 0.5.0) names the key holding the passphrase before a change (see [Password synchronisation](#password-synchronisation)). New in 0.4.1 |
| `engine.persistence.size`, `.storageClass`, `.accessModes` | `10Gi`, the default class, `[ReadWriteOnce]` | The engine's volume, one per engine (see [Sizing](availability-and-sizing.md#sizing)) |
| `engine.resources` | Requests 250m CPU and 4Gi; memory limit 4Gi | The engine's pod. The memory limit is the engine's `syncd_memory_limit_bytes`. From chart 0.10.0 the memory request equals the limit (512Mi before), and `values.yaml` sizes both by the entities the engine holds: 3Gi for 1 million, 4Gi for 1.4 million, 8Gi for 3 million, 25Gi for 10 million (see [Sizing](availability-and-sizing.md#sizing)) |
| `engine.terminationGracePeriodSeconds` | `90` | Time the engine has to finish its batch and stop, as `TimeoutStopSec` on a host |
| `engine.nodeSelector`, `.tolerations`, `.affinity`, `.podAnnotations` | | Scheduling, annotations. `affinity` replaces the HA pair's anti-affinity |
| `engine.service.type` | `ClusterIP` | The Service with the control API (`api`, 7443) and metrics (`metrics`, 9464) |
| `engine.passwordIngest.enabled`, `.port`, `.service.type`, `.service.annotations` | `false`, `7445`, `ClusterIP`, `{}` | The password agents' ingest listener on a Service of its own, `<release>-syncd-engine-ingest` (see [Password synchronisation](#password-synchronisation)). New in 0.4.1 |
| `engine.ha.enabled` | `false` | Two engine pods as an [active/passive pair](#an-active-passive-pair) |
| `engine.ha.lease.kind` | `postgres` | Where the pair's lease is: a row in the console's database, or (`kubernetes`, new in 0.5.0) a Lease object. Changing it on a running pair needs both engine pods stopped first (see [The lease on Kubernetes](#the-lease-on-kubernetes)) |
| `engine.ha.leaseTtlSeconds`, `.snapshotEverySeconds` | `15`, `60` | The lease's TTL and the snapshot interval. The interval's default was 300 before 0.5.0; a release that sets it, or is upgraded with `--reuse-values`, keeps its own |
| `engine.ha.antiAffinity` | `soft` | `soft` prefers two nodes for the pair; `hard` requires them |
| `engine.ha.podDisruptionBudget.enabled` | `true` | A drain evicts one engine of the pair at a time |
| `engine.metrics.job` | `syncd` | The `job` label the ServiceMonitor gives the engine's metrics, and the job the PrometheusRule selects |
| `engine.metrics.serviceMonitor.enabled`, `.interval`, `.labels` | `false`, `30s`, `{}` | A Prometheus Operator ServiceMonitor scraping `/metrics` (see [Monitoring on Kubernetes](operator-guide.md#monitoring-on-kubernetes)) |
| `engine.metrics.prometheusRule.enabled`, `.labels` | `false`, `{}` | The shipped alert rules as a PrometheusRule (see [Alert rules](#alert-rules-as-a-prometheusrule)) |
| `console.replicas` | `1` | The console's pods |
| `console.serviceAccount.create`, `.name`, `.annotations` | `false`, , `{}` | The service account of the console's pods and of the registration Job. New in 0.5.0 |
| `console.license.existingSecret`, `.key` | , `license.lic` | A Secret holding the license file (see [The license on Kubernetes](#the-license-on-kubernetes)). New in 0.5.0 |
| `console.database.url` | | The console's PostgreSQL URL, kept in the chart's `syncd-console` Secret |
| `console.database.existingSecret`, `.existingSecretKey` | , `url` | Or a Secret of your own holding the URL, which keeps it out of Helm's values |
| `console.adminPassword` | Generated (24 characters) | The initial `admin` password, which must be changed at the first sign-in |
| `console.adminPasswordExistingSecret`, `console.adminPasswordExistingSecretKey` | , `admin-password` | Or the initial password from a Secret of your own, which the console reads at its first start only (see [GitOps](#gitops)). New in 0.5.1 |
| `console.masterKey.existingSecret`, `.existingSecretKey` | , `master-key` | The console's master key from a Secret of your own (32 random bytes, base64: `openssl rand -base64 32`) instead of the one the chart generates (see [GitOps](#gitops)). New in 0.5.1 |
| `console.trustedProxies` | | `CONSOLE_TRUSTED_PROXIES`: the ingress controller's addresses or CIDR ranges, comma-separated, whose `X-Forwarded-For` names the client |
| `console.publicUrl` | `https://<console.ingress.host>` when the Ingress is enabled | `CONSOLE_PUBLIC_URL`: the console's address as users reach it, the base of the single sign-on redirect URI |
| `console.oidc.*` | Off | [Single sign-on](#single-sign-on) |
| `console.tls.existingSecret` | | A `kubernetes.io/tls` Secret: the console serves HTTPS itself (see [The console's own HTTPS on Kubernetes](#the-consoles-own-https-on-kubernetes)) |
| `console.extraVolumes`, `.extraVolumeMounts` | `[]` | More volumes on the console's pod: a Git deploy key, a HEC token, a CA |
| `console.env` | `[]` | Any other console setting, as its environment variable (below). The registration Job gets them too |
| `console.newMasterKey` | `false` | Starts the console and the registration Job with a new master key when the old one is lost (see [The master key Secret](operator-guide.md#the-master-key-secret)). For one upgrade only |
| `console.resources` | Requests 100m CPU and 128Mi; memory limit 1Gi | The console's pods. The limit is 1Gi from chart 0.10.0 (512Mi before): a governance import of the largest file accepted takes about 700 MiB above the console's idle size while it is read |
| `console.startupProbe.periodSeconds`, `.failureThreshold` | `10`, `360` | New in chart 0.10.0: how long the console may take to start (an hour by default) before Kubernetes restarts it. The console listens once its database is migrated, and a pod restarted during a migration starts it again |
| `console.terminationGracePeriodSeconds` | `45` | New in chart 0.12.0: how long a stopping console has to answer the requests under way, push the versions just saved to Git and end |
| `console.assistant.*` | Off | New in chart 0.12.0: the [assistant](assistant.md)'s provider, key, mode and limits (see [Helm chart values](configuration.md#helm-chart-values)). `console.env` takes its other `SYNCD_ASSISTANT_*` settings |
| `console.nodeSelector`, `.tolerations`, `.affinity`, `.podAnnotations` | | Scheduling, annotations |
| `console.service.type`, `.port` | `ClusterIP`, `8080` | The console's Service: HTTP, or HTTPS with `console.tls` |
| `console.ingress.enabled`, `.className`, `.annotations`, `.host`, `.tls` | `false`, , `{}`, `syncd.example.com`, `[]` | An Ingress for one host, path `/` |
| `networkPolicy.*` | Off | [NetworkPolicies](#networkpolicies). `networkPolicy.passwordIngestFrom` (new in 0.4.1): who may reach the ingest port. New in chart 0.12.0: `networkPolicy.console.metricsPort` (empty) and `networkPolicy.console.extraEgress` (`[]`) |
| `pki.days` | `3650` | How long the CA and the certificates the chart issues are valid |
| `pki.existingSecret` | | The control API's certificates from a Secret of your own instead of the chart's (`ca.crt`, `engine.crt`, `engine.key`, `console.crt`, `console.key`; see [GitOps](#gitops)). New in 0.5.1 |

`values.yaml` in the chart lists them all, and the source repository's
`tests/helm/all-options.yaml` turns every production option on at once (CI renders it). There is
no value for the engine's configuration: it comes from the console, as on a host. Nor is there one
for its host settings (`api.access`, `engine.require_signed_config`, `engine.config_signing_keys`),
which live in the engine's own file on its volume (see
[Control API access on Kubernetes](#control-api-access-on-kubernetes)), or for the KMS settings
(`SYNCD_PASSWORD_KEY_PASSPHRASE_KMS` can go in `engine.env`; `CONSOLE_MASTER_KEY_KMS` cannot be
set up through the chart).

CI renders the values new in 0.5.0 and 0.5.1 and checks which pods use what
(`tests/helm/check-values.py`: the service accounts, the signing key, CA certificates and the
Secrets of your own), and installs, upgrades and restarts a release in a kind cluster; the
Kubernetes Lease and its RBAC are installed by the `kind-ha` job. All of these passed in the
`Container` workflow's run for the `v0.6.0` tag, which publishes nothing otherwise. The license
Secret and `previousKey` are not in those checks. No cloud cluster was used: try the values you
need on a test cluster first.

**Other console settings**, such as session lengths, the audit outputs, webhooks or Git sync, go in
`console.env` as the variables in [Configuration](configuration.md). Take secrets from a Secret of
your own, mounted as a file with `console.extraVolumes`, never from Helm's values:

```yaml
console:
  env:
    - { name: CONSOLE_SESSION_IDLE_MINUTES, value: "30" }
    - { name: ENS_AUDIT_SPLUNK_URL, value: https://splunk.example.com:8088 }
    - { name: ENS_AUDIT_SPLUNK_TOKEN_FILE, value: /etc/syncd/secrets/splunk-hec-token }
```

The sign-in settings new in 0.5.0 (SAML, `CONSOLE_SAML_*`; certificate sign-in, `ENS_X509_*`; the
notice-and-consent banner and the sign-in policy, `ENS_CONSENT_BANNER_*`, `ENS_SESSION_*`,
`ENS_LOCKOUT_*`, `ENS_PASSWORD_*`, `ENS_HSTS_*`) have no values of their own either: set them in
`console.env`, with their files (the provider's metadata, the allowed issuers, the notice's text)
mounted with `console.extraVolumes`. See [Single sign-on](single-sign-on.md).

Before 0.4.0 single sign-on went in `console.env` too. It now has values of its own
(`console.oidc.*`, `console.publicUrl`); don't set the same variables both ways.

### 4. What the chart keeps

| Secret or volume | Holds | Kept |
|---|---|---|
| `syncd-console` | `master-key` (the console's master key, which seals the engine's client key, webhook addresses and secrets, and secret environment values in the console's database), `admin-password`, and `database-url` when given inline | Generated at install. Kept by every upgrade, and by `helm uninstall` (`helm.sh/resource-policy: keep`). A reinstall reuses it. From 0.5.1, with `console.masterKey.existingSecret` the master key comes from your Secret instead, and with `console.adminPasswordExistingSecret` the password; the chart then makes this Secret only for what it still generates or holds |
| `syncd-pki` | `ca.crt`, `ca.key`, `engine.crt`, `engine.key`, `console.crt`, `console.key` | Issued at install, kept by upgrades while it holds `ca.crt` and `ca.key`. From 0.4.0 also kept by `helm uninstall`, so a reinstall reuses the certificates the console has. New certificates are ECDSA P-256; an install made with chart 0.3.0 keeps its RSA ones until the Secret is deleted. From 0.5.1, `pki.existingSecret` names a Secret of your own instead, and the chart makes none |
| `data-syncd-engine-0` (and `data-syncd-engine-1` for a pair) (PersistentVolumeClaim) | The engine's store (`/var/lib/syncd/engine`) and its configuration file (`/var/lib/syncd/engine.yaml`) | Kept by `helm uninstall`, as a StatefulSet's volumes are |

The console's pods keep nothing of their own: their data directory is an `emptyDir` (the Git sync
clone is made again after a restart), and the master key comes from the Secret as
`CONSOLE_MASTER_KEY`.

!!! warning "Back up the `syncd-console` Secret"
    Its master key opens the engine's client key and the other sealed secrets in the console's
    database. If the Secret is lost and the chart generates a new one, the console refuses to
    start over the sealed secrets (see [The master key](operator-guide.md#the-master-key)).

!!! note "Render the chart with Helm, against the cluster, or bring your own Secrets"
    The chart reads the existing Secrets with `lookup` to keep the master key, the initial
    password and the certificates. `helm template`, and tools that render the chart that way (Argo
    CD), cannot see the cluster and generate new ones each time. Install and upgrade with
    `helm install` and `helm upgrade` (Flux's helm-controller runs Helm itself), or, from 0.5.1,
    keep all three in Secrets of your own (see [GitOps](#gitops)).

### 5. Reaching the console

The console's Service is plain HTTP on 8080, unless the console has its own certificate
([below](#the-consoles-own-https-on-kubernetes)). Users reach it through an Ingress with TLS
(`console.ingress.*`, as in step 1).

- **`console.trustedProxies`.** Set it to the ingress controller's pod range, so that the audit
  trail and the sign-in limit see each user's address rather than the controller's.
- **`console.publicUrl`.** `https://<console.ingress.host>` when the Ingress is enabled; set it
  otherwise, for single sign-on.
- **The controller's settings.** The nginx configuration shipped for hosts turns buffering off
  with a one-hour read timeout, for the live status stream (server-sent events), and accepts
  bodies up to 2 MB, for configuration imports, and from 0.10.0 up to 64 MiB on a manual
  system's CSV import (`/api/v1/governance/systems/<id>/import`). ingress-nginx refuses bodies
  over 1 MB unless told otherwise. The chart sets no Ingress annotations; with ingress-nginx,
  the equivalents are:

    ```yaml
    console:
      ingress:
        annotations:
          nginx.ingress.kubernetes.io/proxy-buffering: "off"
          nginx.ingress.kubernetes.io/proxy-read-timeout: "3600"
          nginx.ingress.kubernetes.io/proxy-body-size: 64m
    ```

    They also cover what 0.12.0 adds: parity comparisons of up to 32 MiB, and the
    [assistant](assistant.md), one of whose answers can take 90 seconds.

    These are a suggestion that mirrors the shipped nginx configuration; the chart's CI test does
    not use an Ingress.

The engine's Service is `ClusterIP`. Its metrics port (9464) is plain HTTP, and its control API
(7443) needs a client certificate from the chart's CA. To limit who may connect to either, turn on
the chart's [NetworkPolicies](#networkpolicies).

### Production values

New in 0.4.0, all off by default.

#### Single sign-on

The console's OpenID Connect settings are under `console.oidc`. The client secret comes from a
Secret of your own, mounted as a file (`CONSOLE_OIDC_CLIENT_SECRET_FILE`), never from Helm's
values:

```bash
kubectl -n syncd create secret generic syncd-oidc --from-literal=client-secret='...'
```

```yaml
console:
  oidc:
    issuer: https://login.example.com/realms/corp
    clientId: syncd-console
    existingSecret: syncd-oidc               # key client-secret (existingSecretKey)
    roleClaim: groups
    roleMap: syncd-admins=admin,syncd-ops=operator
    defaultRole: viewer
    # ca: { configMap: corp-ca }             # or secret: ...; key ca.crt by default
```

- Register the console with the provider with the redirect URI
  `<console.publicUrl>/api/v1/auth/oidc/callback`.
- For a provider whose certificate is not public, put its CA (PEM) in a ConfigMap or a Secret and
  name it in `console.oidc.ca.configMap` or `console.oidc.ca.secret` (key `console.oidc.ca.key`,
  `ca.crt` by default). The console gets it as `CONSOLE_OIDC_CA_FILE`.
- Other `CONSOLE_OIDC_*` settings (scopes, username claim, the button's label) go in
  `console.env`.
- The chart refuses an `issuer` without `clientId`, without `existingSecret`, or without a public
  URL, and a CA from both a ConfigMap and a Secret.

See [Single sign-on](single-sign-on.md) for the settings themselves.

#### The console's own HTTPS on Kubernetes

By default the console speaks plain HTTP on 8080 and the ingress controller terminates TLS. To
encrypt that hop too, or without an Ingress, give the console a `kubernetes.io/tls` Secret
(`tls.crt`, `tls.key`; a cert-manager `Certificate` makes one):

```yaml
console:
  tls:
    existingSecret: syncd-console-tls
  ingress:
    annotations:
      nginx.ingress.kubernetes.io/backend-protocol: HTTPS
```

- The console then serves HTTPS on 8080 (`CONSOLE_TLS_CERT`, `CONSOLE_TLS_KEY`), and reloads
  the files when cert-manager renews them.
- The probes use `scheme: HTTPS`, and the container's, the Service's and the Ingress backend's
  port is called `https` instead of `http`.
- The ingress controller must be told to speak HTTPS to the backend, which is
  controller-specific: with ingress-nginx the annotation above; with Traefik a `ServersTransport`
  or the `traefik.ingress.kubernetes.io/service.serversscheme: https` annotation; with HAProxy
  `haproxy.org/server-ssl: "true"`.
- `kubectl port-forward` then needs `https://` too.

#### CA certificates

New in 0.5.0. For directories and other systems whose certificates come from a CA of your own,
`engine.extraCaCertificates` mounts a ConfigMap or a Secret (one of the two) read-only at
`/etc/syncd/ca`, every key a file, and a connector names its file:

```bash
kubectl -n syncd create configmap corp-ca --from-file=corp-ca.pem
```

```yaml
engine:
  extraCaCertificates:
    configMap: corp-ca        # or secret: corp-ca
```

In the configuration published from the console, `connection: { url: ldaps://dc1.corp.example.com,
ca_file: /etc/syncd/ca/corp-ca.pem, ... }` on an LDAP or Active Directory connector (new in 0.5.0;
see [Connectors](connectors.md)). Those connectors read the file at each connection, and the
kubelet updates a mounted ConfigMap within about a minute, so a renewed CA needs no restart. The
same directory serves a `scim` connector's `connection.tls.ca_file` and `engine.backup`'s
`ca_file`.

#### Service accounts

New in 0.5.0. By default the chart names no service account, and the engine, the console and the
registration Job run as the namespace's `default` account, as before. Give them their own when a
workload identity is bound to one (an IAM role through IRSA, a vault role, a Google service
account). EKS Pod Identity is not supported: the engine does not read what it sets, and would go
on to the node's role.

```yaml
engine:
  serviceAccount:
    create: true             # <release>-syncd-engine (or `name`)
    annotations:
      eks.amazonaws.com/role-arn: arn:aws:iam::111122223333:role/syncd-engine
console:
  serviceAccount:
    create: false            # an account that exists, by name
    name: syncd-console
```

The registration Job runs as the console's account. The pods mount no API server token
(`automountServiceAccountToken: false`), except the engine's with a Kubernetes lease. Azure
workload identity's pod label (`azure.workload.identity/use`) has no chart value. No workload
identity was exercised on a cloud.

#### Extra volumes

`engine.extraVolumes` and `engine.extraVolumeMounts`, and the `console.*` pair, add volumes and
mounts to the pods for what the chart has no value of its own for: a Kerberos keytab, an ODBC
configuration, secrets from a vault, a Git deploy key, a Splunk HEC token. The root file systems
are read-only, so anything the processes must find on disk comes in this way:

```yaml
engine:
  extraVolumes:
    - name: krb5
      secret: { secretName: syncd-krb5, defaultMode: 0440 }
  extraVolumeMounts:
    - name: krb5
      mountPath: /etc/syncd/krb5
      readOnly: true
```

From 0.5.0 the chart's own volume names on the engine are taken: `data`, `pki`, `run`, `tmp`,
`password-key-passphrase`, `config-signing` and `extra-ca-certificates`. From 0.5.0 the engine can
also read secrets from HashiCorp Vault, AWS Secrets Manager or Azure Key Vault itself, signing in
as its pod (the settings in `engine.env`; see
[Configuration](configuration.md#secret-references)); the External Secrets Operator or the
Secrets Store CSI driver, which bring a secret to the pod as a file, work through these volumes.

The inbox of a `csv` connector comes in the same way: a PersistentVolumeClaim (or an NFS share)
the exporting system writes to, mounted where the connector's `path` points. The engine only reads
it, and deletes a `done_file` once a file is read, so the mount is read-write only when done files
are used:

```yaml
engine:
  extraVolumes:
    - name: inbox
      persistentVolumeClaim: { claimName: syncd-inbox }
  extraVolumeMounts:
    - name: inbox
      mountPath: /var/lib/syncd/in
      readOnly: false
```

The connector itself is in [Connectors](connectors.md).

From 0.9.3 a SQL Server connector with Windows authentication (`auth: kerberos`; see
[SQL Server with Windows authentication](#sql-server-with-windows-authentication-kerberos)) takes
its keytab and `krb5.conf` this way, from one Secret; the engine image has the Kerberos library,
not a `krb5.conf`:

```bash
kubectl create secret generic syncd-krb5 -n syncd \
  --from-file=syncd.keytab --from-file=krb5.conf
```

```yaml
engine:
  extraVolumes:
    - name: krb5
      secret: { secretName: syncd-krb5, defaultMode: 0440 }
  extraVolumeMounts:
    - name: krb5
      mountPath: /etc/syncd/krb5
      readOnly: true
  env:
    - { name: KRB5_CONFIG, value: /etc/syncd/krb5/krb5.conf }
```

and in the engine's configuration `keytab: /etc/syncd/krb5/syncd.keytab`. The engine keeps its
tickets in memory, so the read-only root file system is no obstacle. A keytab replaced in the
Secret is read again when tickets are next needed; a different keytab path takes effect when the
pod restarts. Do not also set `KRB5_CLIENT_KTNAME` in the engine's environment: it wins over
`keytab`. The `-fips` images in FIPS mode refuse `auth: kerberos` at start.

The console's Git sync takes its deploy
key and `known_hosts` the same way, through `console.extraVolumes`, with the
`CONSOLE_CONFIG_GIT_*` settings in `console.env` (see [Configuration as code](config-as-code.md)).
`file://` repositories do not work in the image, which has no shell.

#### NetworkPolicies

`networkPolicy.enabled=true` adds one NetworkPolicy per component. Your CNI must enforce them;
kind's does not, so the chart's CI test checks the objects, not the isolation.

- **The engine** accepts its control API (7443) from the console's and the registration Job's
  pods only (and, in a pair, from the other engine), and its metrics (9464) from
  `networkPolicy.monitoringNamespaceSelector` and `monitoringPodSelector` (both in one `from`
  entry; from anywhere while both are empty). With `engine.passwordIngest.enabled`, it also
  accepts the ingest port from `networkPolicy.passwordIngestFrom` (`from` entries, such as an
  `ipBlock` for the domain controllers; from anywhere while it is empty). New in 0.4.1.
- **The console** accepts its port (8080) from `networkPolicy.ingressNamespaceSelector` and
  `ingressControllerSelector`, plus `networkPolicy.console.extraIngressFrom` (more `from`
  entries, an `ipBlock` for instance); from anywhere while all are empty. From chart 0.12.0
  `networkPolicy.console.metricsPort` (9464, say, for `CONSOLE_METRICS_LISTEN=0.0.0.0:9464` in
  `console.env`) also admits its metrics from the monitoring selectors above.
- **The registration Job** accepts nothing.

```yaml
networkPolicy:
  enabled: true
  monitoringNamespaceSelector: { matchLabels: { kubernetes.io/metadata.name: monitoring } }
  ingressNamespaceSelector: { matchLabels: { kubernetes.io/metadata.name: ingress-nginx } }
```

Kubelet probes are not subject to NetworkPolicies on the common CNIs (Calico, Cilium), so the
engine's liveness probe on 9464 keeps working with a narrow monitoring selector.

**Egress stays open** by default, on purpose: the engine's sources and targets, and the console's
PostgreSQL and identity provider, are wherever you run them. `networkPolicy.egress.enabled=true`
closes it: every pod may then reach DNS (53), the console and the Job may reach the engine's
control API, the engines of a pair each other's, and nothing else until you add the rest in
`networkPolicy.egress.extra`, a list of NetworkPolicy egress rules applied to all three
components:

```yaml
networkPolicy:
  enabled: true
  egress:
    enabled: true
    extra:
      - to: [{ ipBlock: { cidr: 10.1.0.0/16 } }]        # the database, the directories
        ports: [{ port: 5432, protocol: TCP }, { port: 636, protocol: TCP }]
      - to: [{ ipBlock: { cidr: 0.0.0.0/0, except: [10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16] } }]
        ports: [{ port: 443, protocol: TCP }]           # the identity provider, webhooks, SCIM, Entra, S3
```

From chart 0.12.0, `networkPolicy.console.extraEgress` takes the same rules for the console's pods
alone: its identity provider, or the assistant's model.

With egress closed, also allow:

- the console's database, for the console, the Job, and the engines of a pair (their lease);
- the receivers of the console's webhooks and pre-publish hook, which connect directly, without
  a proxy, and its Git server and mail relay;
- for the engine: a `scim` target and its OAuth token endpoint; for an `entra` connector, the
  cloud's Graph and login hosts on 443 (`graph.microsoft.com` and `login.microsoftonline.com`
  for the global cloud; `graph.microsoft.us`, `dod-graph.microsoft.us` and
  `login.microsoftonline.us` for the US Government clouds; `microsoftgraph.chinacloudapi.cn` and
  `login.chinacloudapi.cn` for China); an S3 or MinIO backup destination.

A source the engine cannot reach shows as `SyncdSourceDown`; a database the console cannot reach
keeps it from starting; a webhook receiver it cannot reach shows as a retried delivery
(`connection failed`) on the Integrations page; a pre-publish hook it cannot reach refuses the
publish. Check `kubectl describe networkpolicy` first when one of these appears after turning
egress off.

#### Alert rules as a PrometheusRule

```yaml
engine:
  metrics:
    serviceMonitor: { enabled: true, labels: { release: kube-prometheus-stack } }
    prometheusRule: { enabled: true, labels: { release: kube-prometheus-stack } }
```

`engine.metrics.prometheusRule.enabled` renders the shipped alert rules (the same file the
packages ship) as a PrometheusRule. The labels are whatever your Prometheus's
`serviceMonitorSelector` and `ruleSelector` look for. The ServiceMonitor sets its targets' `job`
label to `engine.metrics.job` (`syncd`), and the rules are rendered with that job, so
`SyncdEngineDown` fires for the engine the ServiceMonitor scrapes. Change `engine.metrics.job` if
`syncd` is taken; the rules follow. With several releases scraped by one Prometheus, enable the
PrometheusRule on one of them: its rules match every engine. From chart 0.12.0 give those releases
the same `engine.metrics.job`, since `SyncdEngineDown` and the new `SyncdEngineMissing` watch that
one name, and enable the PrometheusRule only together with the ServiceMonitor: without an engine
to scrape, `SyncdEngineMissing` fires. The ServiceMonitor does not cover the console's metrics:
scrape those with a PodMonitor or a job of your own called `syncd-console`. See
[Monitoring on Kubernetes](operator-guide.md#monitoring-on-kubernetes).

#### Control API access on Kubernetes { #control-api-access-on-kubernetes }

New in 0.5.0 (see [Control API access](#control-api-access) for the tiers). The chart issues two
client certificates: `syncd console` (the console's) and `syncd engine` (the engine's own, which
the passive engine of a pair pulls snapshots with).

- **A new release is strict.** The image's initial configuration has `api.access` with `mode:
  strict`: `syncd console` applies configurations, `syncd engine` and the control socket
  (`kubectl exec ... -- syncd status`, `reconcile`, `approve`) read and operate, and `syncd engine`
  is listed under `passwords` too (`passwords: [syncd engine]`): for a pair's ingest forwarding
  and, from 0.5.1, for the passive engine's snapshot pulls and its following of the password
  queue once the engine holds password keys. `kubectl exec ... -- syncd apply-config` is refused;
  `kubectl exec ... -- syncd backup` goes through the control socket, which may.
- **A release first installed before 0.5.0 stays compatible.** The engine's configuration file
  is on its data volume and an upgrade never rewrites it. To opt in, add to the `api` section of
  `/var/lib/syncd/engine.yaml` on the volume:

    ```yaml
    api:
      access:
        mode: strict
        configure: [syncd console]
        operate: [syncd engine]
        passwords: [syncd engine]      # a pair that delivers passwords: snapshot pulls, agents
    ```

    The image has no shell or editor: use an ephemeral debug container, or a pod that mounts the
    volume while the engine is scaled down. Restart the engine's pod (both pods of a pair), then
    import the running configuration in the console. This procedure has not been rehearsed on a
    cluster, and the chart has no value for the access mode.
- **Signed configurations.** `engine.configSigning` mounts the console's public key in the engine's
  pods, at `/etc/syncd/config-signing/console-signing.pub`:

    ```bash
    kubectl -n syncd exec deploy/syncd-console -- syncd-console admin config-signing-key |
      sed -n '/BEGIN PUBLIC KEY/,/END PUBLIC KEY/p' > console-signing.pub
    helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version <version> -n syncd --reuse-values \
      --set-file engine.configSigning.publicKey=console-signing.pub
    ```

    The chart keeps it in a ConfigMap (`syncd-config-signing`); `existingConfigMap` or
    `existingSecret` (with `key`) name one of your own instead, one of the three. Mounting it
    changes nothing by itself: add `config_signing_keys:
    [/etc/syncd/config-signing/console-signing.pub]`, then `require_signed_config: true`, to the
    `engine` section of the file on the volume, as for `api.access`. For a rotation, put both keys
    in the value; the engine reads the file at each apply.

#### The license on Kubernetes { #the-license-on-kubernetes }

New in 0.5.0. Install the license on the console's **License** page, or keep it in a Secret, which
suits GitOps:

```bash
kubectl -n syncd create secret generic syncd-license --from-file=license.lic=L-0001.lic
helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version <version> -n syncd --reuse-values \
  --set console.license.existingSecret=syncd-license
```

The chart mounts the Secret at `/etc/syncd/license` and sets `CONSOLE_LICENSE_FILE`. A renewal is
a changed Secret, which the console reads within minutes without a restart; with the Secret, the
License page shows the license and takes no uploads. The installation id the portal may ask for is
on the License page, or `kubectl -n syncd exec deploy/syncd-console -- syncd-console admin
license`. See [syncd licensing](licensing.md).

#### GitOps: Argo CD and other tools that render the chart { #gitops }

New in 0.5.1. The chart generates the console's master key, its initial `admin` password and the
control API's certificates at install, and keeps them by reading the Secrets it made (Helm's
`lookup`). A tool that renders the chart with `helm template` and applies the result itself, as
Argo CD does, cannot read them, so every render would make new ones: the console then refuses to
start on a master key that does not open its secrets, and new certificates restart the engine at
every sync. Flux's helm-controller runs Helm itself, and keeps them. With such a tool, make the
three Secrets once (by hand, or with the External Secrets Operator from a vault) and name them:

```bash
kubectl -n syncd create secret generic syncd-master-key --from-literal=master-key="$(openssl rand -base64 32)"
kubectl -n syncd create secret generic syncd-admin-password --from-literal=admin-password="$(openssl rand -base64 18)"
kubectl -n syncd create secret generic syncd-api-certs --from-file=ca.crt --from-file=engine.crt \
  --from-file=engine.key --from-file=console.crt --from-file=console.key
```

```yaml
console:
  database:
    existingSecret: syncd-database
  masterKey:
    existingSecret: syncd-master-key                  # existingSecretKey: master-key
  adminPasswordExistingSecret: syncd-admin-password   # adminPasswordExistingSecretKey: admin-password
pki:
  existingSecret: syncd-api-certs
```

- **The certificates**, all from the CA in `ca.crt` (its key stays with you): `engine.crt` and
  `engine.key` with the common name `syncd engine`, for server and client use, naming
  `<fullname>-engine`, `<fullname>-engine.<namespace>`, `<fullname>-engine.<namespace>.svc`,
  `<fullname>-engine.<namespace>.svc.cluster.local` and `localhost`, and with `engine.ha` also
  `*.<fullname>-engine-peers.<namespace>.svc` and its `.svc.cluster.local` form; `console.crt`
  and `console.key` with the common name `syncd console`, for client use. `<fullname>` is
  `syncd` for a release called `syncd`. The common names are what a strict engine tells its
  callers apart by. The chart's own are ECDSA P-256.
- **A release that runs already.** Copy what the chart made, so nothing changes: `master-key`
  from the `syncd-console` Secret and the five files of `syncd-pki`, for example
  `kubectl -n syncd get secret syncd-pki -o jsonpath='{.data.engine\.crt}' | base64 -d >engine.crt`.
  The chart's own Secrets are left in place; delete them once the release runs with yours (the
  chart keeps `syncd-console` while it still holds a generated password or the database URL).
- **Rotation.** The pods do not restart when a Secret of your own changes: `kubectl rollout
  restart` them after rotating one.

With these, and the database URL in a Secret, a render is the same every time. CI renders these
values (`tests/helm/check-values.py`); no GitOps tool was run against the chart.

#### Password synchronisation

New in 0.4.1. Two values serve [password synchronisation](password-sync.md): a passphrase that
seals the password keys, and a Service for the capture agents' ingest listener.

**Seal the password keys.** Without a passphrase, the engine's password key and the agents' CA
key are plain files on the data volume, and backups and HA snapshots carry them as they are (see
[The password keys](operator-guide.md#the-password-keys)). Create a Secret with a passphrase and
name it:

```bash
kubectl -n syncd create secret generic syncd-password-key \
  --from-literal=passphrase="$(head -c 32 /dev/urandom | base64)"
```

```yaml
engine:
  passwordKeyPassphrase:
    existingSecret: syncd-password-key
    key: passphrase          # the default
```

The chart mounts the key read-only at `/run/secrets/syncd-password-key/passphrase` and sets
`SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` to it. At its next start the engine seals both files in place,
with the same keys, and `syncd status` says `password keys: sealed with the passphrase`. Both
engines of a pair use the same Secret. The chart neither creates nor keeps this Secret: keep a copy
of the passphrase with your other recovery secrets, since a restore needs it.

**Changing the passphrase** (new in 0.5.0). The engine cannot write a mounted Secret, so the
change is made in the Secret: keep the current passphrase under another key, put the new one
under `passphrase`, and name the old key in `engine.passwordKeyPassphrase.previousKey` (mounted
as `passphrase.previous`). At `helm upgrade` each engine pod opens the key files with the
previous passphrase and seals them again with the new one. Once every pod has started since (and,
for a pair, the passive one has received a snapshot taken after the change), remove `previousKey`
and the old key. Rotating the keys themselves (`syncd password rotate-key`, `rotate-agent-ca`) is
done with `kubectl exec`, as on a host. The procedure has not been rehearsed on a cluster.

**The ingest listener.** Capture agents enroll and send changes on the listener the configuration
sets in `passwords.ingest`. `engine.passwordIngest.enabled` gives the engine's pods an `ingest` port
and a Service of its own, `syncd-engine-ingest`, so a load balancer for the agents exposes neither
the control API nor the metrics:

```yaml
engine:
  passwordIngest:
    enabled: true
    port: 7445               # the port of passwords.ingest.listen
    service:
      type: LoadBalancer     # for agents outside the cluster; ClusterIP by default
networkPolicy:
  passwordIngestFrom:        # with networkPolicy.enabled; from anywhere when empty
    - ipBlock: { cidr: 10.20.0.0/24 }
```

The configuration the console publishes must listen on that port, with `names` the address the
agents use (`passwords: { ingest: { listen: 0.0.0.0:7445, names: [...] } }`). With
`engine.ha.enabled` the Service routes to both pods, and from 0.5.0 both answer: the passive
engine hands every call (enrollment, renewal, submissions) to the active one, once it has received
its first snapshot (in 0.4.1 the passive pod refused the agent, which retried). While neither pod
holds the lease, agents are told `unavailable` and keep their changes. This forwarding is tested
with two engine processes on one host, not on a cluster.

#### An active/passive pair { #an-active-passive-pair }

```bash
helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version <version> -n syncd --reuse-values \
  --set engine.ha.enabled=true
```

`engine.ha.enabled` runs two engine pods, `syncd-engine-0` and `syncd-engine-1`, each with its own
data volume, as an active/passive pair:

- **The lease** is, by default, a row in the console's PostgreSQL database (table
  `syncd_lease`, created by the console's migrations), reached with the console's database URL.
  From 0.5.0 it can be a Kubernetes Lease object instead (see
  [The lease on Kubernetes](#the-lease-on-kubernetes)). Either way the pair is set from the
  environment (`SYNCD_HA_*`), so the configuration the console publishes is the same for both
  pods.
- **Each pod by name.** A headless Service, `syncd-engine-peers`, gives each pod a name
  (`syncd-engine-0.syncd-engine-peers.<namespace>.svc`). The lease records the active one's; the
  passive one pulls snapshots from it with the chart's engine certificate, which names both pods.
- **Registration.** The Job registers both pods in the console, as `<engine name>-0` and `-1`. The
  console shows them as one pair, with the active one's status. From 0.4.1, an engine registered
  before under `<engine name>` alone is renamed `<engine name>-0` first, keeping its configuration
  versions, reports and history: an init container of the Job runs
  `syncd-console admin rename-engine` (it does nothing when there is no such engine, or `-0`
  exists already). With chart 0.4.0 it stayed registered beside the pair until removed under
  **Engines**. Engine names in `CONSOLE_SELF_SERVICE_ENGINE` or `CONSOLE_CONFIG_GIT_ENGINES` are
  not renamed: change them in `console.env`; from 0.5.0 the Job's log, the console's log and a
  notice on its Engines page name such a setting.
- **Password synchronisation.** From 0.5.0 both engines answer on the ingest port, and the passive
  one follows the queued password changes (see
  [Password synchronisation](#password-synchronisation)). With sealed keys, both pods use the same
  passphrase Secret.
- **Scheduling.** A PodAntiAffinity on the host name keeps the two pods apart:
  `engine.ha.antiAffinity: soft` (the default) prefers two nodes, `hard` requires them (a
  one-node cluster then runs one). `engine.affinity`, when set, replaces it. A
  PodDisruptionBudget lets a drain evict one engine at a time.
- **Timing.** `engine.ha.leaseTtlSeconds` (15) and `engine.ha.snapshotEverySeconds` (60 from 0.5.0;
  300 before, and kept by a release that sets it or is upgraded with `--reuse-values`). After the
  first, a snapshot sends only the files the passive pod does not hold. A pod stopped by a rollout
  or a drain gives the lease up at once, for the other pod to take. An engine that starts to a
  free lease waits a third of the TTL first, so that the recreated pod does not take the lease
  back before the other engine's next try; an engine on its own becomes active that much after it
  starts (5 s with the default TTL).

**On an existing release**, the StatefulSet's `serviceName` and `podManagementPolicy` change with
`engine.ha.enabled`, and Kubernetes does not update them in place. Before the upgrade:

```bash
kubectl -n syncd delete statefulset syncd-engine --cascade=orphan   # the pods and the volume stay
kubectl -n syncd delete secret syncd-pki    # certificates from an older chart don't name the pods
```

Then upgrade. The chart issues new certificates, and the registration Job gives the console the
new ones. The same applies when turning HA off again; nothing is renamed back then: the Job
registers `<engine name>` anew, and `-0` and `-1` stay registered until you remove them.

##### The lease on Kubernetes { #the-lease-on-kubernetes }

New in 0.5.0. `engine.ha.lease.kind: kubernetes` keeps the pair's lease in a
`coordination.k8s.io/v1` Lease object named after the release, in its namespace, so the engines'
availability no longer depends on the console's database:

```bash
helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version <version> -n syncd --reuse-values \
  --set engine.ha.enabled=true --set engine.ha.lease.kind=kubernetes
kubectl -n syncd get lease syncd -o yaml     # holderIdentity, renewTime, leaseTransitions
```

- **What the chart makes:** the Lease object; a Role that may `get` and `update` that one Lease;
  a RoleBinding to the engine's service account; and that account, when `engine.serviceAccount`
  names none. The engine's pods then mount their account's token.
- **How it decides.** An engine takes the lease once the Lease object has stood unchanged for its
  whole duration as that engine saw it, so the nodes' clocks need not agree; every write names the
  `resourceVersion` it read. A pod that has just started waits one lease duration before it takes
  over a lease whose holder is gone. From 0.5.1 the engine measures that duration, and its fence,
  on a clock NTP cannot step.
- **With `networkPolicy.egress.enabled`,** let the engine pods reach the cluster's API server.
- **Changing the kind of a running pair** (either way): the two kinds don't know of each other,
  so stop both engine pods first (`kubectl -n syncd scale statefulset syncd-engine
  --replicas=0`), upgrade with the new kind, and let the chart scale the pair back up. A release
  installed before 0.5.0 keeps `postgres`.

!!! warning "Tested in kind only"
    New in 0.5.0, a `kind-ha` CI job installs a pair in kind, turns HA on for an existing
    release, and fails it over by lease expiry and by deleting the active pod, once with the
    PostgreSQL lease and once with the Kubernetes lease. It passed in the `Container` workflow's
    runs for the `v0.6.0` and `v0.7.0` tags, and for 0.7.1's commit on `main`, whose binaries the
    `v0.7.1` run published, and publishing waits for it, so the Kubernetes Lease backend has
    met a real API server (kind's). No cloud cluster (EKS, AKS, GKE, OpenShift) was used. The
    pair itself is tested end to end on hosts. Try a failover on a test cluster before you rely on
    it.

#### FIPS images

```yaml
image:
  engine: { tag: 0.11.0-fips }
  console: { tag: 0.11.0-fips }
engine:
  env:
    - { name: SYNCD_FIPS_MODE, value: "true" }
console:
  env:
    - { name: SYNCD_FIPS_MODE, value: "true" }
```

`kubectl -n syncd exec syncd-engine-0 -- syncd status` then shows `fips on`. From 0.5.0 the FIPS
images are built for amd64 and arm64. The registration Job gets `console.env` too, so it runs in
FIPS mode with the console. Custom functions in WebAssembly are refused in FIPS mode unless
`SYNCD_FIPS_ALLOW_WASM_FUNCTIONS=true` is in both containers' `env`. See
[FIPS 140-3 and DISA STIG](fips-and-stig.md).

### 6. Upgrade { #helm-upgrade }

```bash
helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version X.Y.Z \
  --namespace syncd -f syncd-values.yaml --wait
```

- **Always give `--version`,** also to change a single setting: then it is the version you run
  (`helm list -n syncd` shows it after `syncd-`), as the commands on this page with `<version>`
  mean. Without it Helm takes the newest chart of the registry, and with it a newer engine and a
  console that migrates its database, which `helm rollback` does not undo. `--reuse-values` keeps
  the values, not the chart's version.
- **Without a values file,** upgrade with `--reset-then-reuse-values` (Helm 3.14 or newer): it
  keeps your values and takes the new chart's defaults for the rest. `--reuse-values` keeps the
  old chart's defaults, without the settings the new chart brings: use it for a change of setting
  on the same version.
- **`--timeout 70m`** where the new release migrates the console's database, as 0.11.0 and 0.12.0
  do. Helm waits for the registration Job, which waits for the console, and gives up after 5
  minutes by default. The upgrade goes on by itself then. Up to chart 0.11.0 the Job has 15
  minutes; from chart 0.12.0 as long as `console.startupProbe` allows and 5 minutes more. What to
  do when Helm gave up is in
  [Upgrading from 0.11.0 to 0.12.0](#upgrade-0120-run).
- **Open files.** The engine keeps all of its store's files open, some 16 per gigabyte. A
  container has the limit its runtime gives it, often 1024, and at the limit the engine stops
  writing and cannot start again. For a store over about 40 GB, raise the container runtime's
  limit on the nodes (`LimitNOFILE=` of the containerd or CRI-O service): Kubernetes has no
  setting for it. From 0.12.0 the engine warns at its start below 8192, and
  `SyncdOpenFilesNearLimit` fires at 80 %.

Unlike `syncdctl upgrade`, the chart takes no backup and does not roll back by itself. Back up
first (see [Backups on Kubernetes](availability-and-sizing.md#backups-on-kubernetes)):

- the engine: `kubectl -n syncd exec syncd-engine-0 -- syncd backup --to s3://...`, or a volume
  snapshot of its volume;
- the console's database, with `pg_dump`;
- the `syncd-console` Secret (and the `syncd-pki` Secret, the password-key passphrase Secret and
  the license Secret if you use them), or the Secrets of your own that replace them
  ([GitOps](#gitops)).

On an engine that holds password keys in strict mode, `kubectl exec ... -- syncd backup` goes
through the control socket, as every `kubectl exec` command does, so it keeps working from 0.5.1.

On upgrade, the engine migrates its store if the new release changed its format (see
[Store format](#store-format)), the console migrates its database, and the registration Job runs
again. The engine pod has 10 minutes to open its store and listen (its startup probe) before
Kubernetes restarts it (from 0.5.5 `engine.startupProbe` sets this: raise `failureThreshold` for
a large store and a release whose notes say it migrates the store; `engine.minReadySeconds` makes
a new engine pod stay ready that long before it counts as available). From chart 0.10.0 the
console has a startup probe too (`console.startupProbe`, an hour by default), since it listens
only once its database is migrated. `helm rollback` and its limits are in [Rollback](#rollback). What changes
from chart 0.11.0 to chart 0.12.0 is in
[Upgrading from 0.11.0 to 0.12.0](#upgrading-from-0110-to-0120), from chart 0.10.2 to chart 0.11.0
in [Upgrading from 0.10.2 to 0.11.0](#upgrading-from-0102-to-0110), from chart 0.10.0 to chart
0.10.2 in [Upgrading from 0.10.0 to 0.10.2](#upgrading-from-0100-to-0102), from chart 0.9.4 to
chart 0.10.0 in
[Upgrading from 0.9.4 to 0.10.0](#upgrading-from-094-to-0100), from chart 0.9.3 to chart 0.9.4 in
[Upgrading from 0.9.3 to 0.9.4](#upgrading-from-093-to-094), from chart 0.9.2 to chart 0.9.3 in
[Upgrading from 0.9.2 to 0.9.3](#upgrading-from-092-to-093), from chart 0.9.1 to chart 0.9.2 in
[Upgrading from 0.9.1 to 0.9.2](#upgrading-from-091-to-092), from chart 0.9.0 to chart 0.9.1 in
[Upgrading from 0.9.0 to 0.9.1](#upgrading-from-090-to-091), from chart 0.8.1 to chart 0.9.0 in
[Upgrading from 0.8.1 to 0.9.0](#upgrading-from-081-to-090), from chart 0.8.0 to chart 0.8.1 in
[Upgrading from 0.8.0 to 0.8.1](#upgrading-from-080-to-081), from chart 0.7.1 to chart 0.8.0 in
[Upgrading from 0.7.1 to 0.8.0](#upgrading-from-071-to-080), from 0.7.0 (the chart from the tag, or chart 0.6.0 with the 0.7.0 images) to chart 0.7.1 in
[Upgrading from 0.7.0 to 0.7.1](#upgrading-from-070-to-071), from chart 0.6.0 to 0.7.0 or 0.7.1
in [Upgrading from 0.6.1 to 0.7.0](#upgrading-from-061-to-070), from
chart 0.5.4 to 0.6.0 (0.6.1's chart was not published) in
[Upgrading from 0.5.4 to 0.6.1](#upgrading-from-054-to-061), from chart 0.5.1 or 0.5.2 to 0.5.4 in
[Upgrading from 0.5.1 or 0.5.2 to 0.5.4](#upgrading-from-051-or-052-to-054), from 0.5.0 to 0.5.1 in
[Upgrading from 0.5.0 to 0.5.1](#upgrading-from-050-to-051), from
0.4.1 to 0.5.0 in [Upgrading from 0.4.1 to 0.5.0](#upgrading-from-041-to-050), from
0.4.0 to 0.4.1 in [Upgrading from 0.4.0 to 0.4.1](#upgrading-from-040-to-041), and from 0.3.0 to
0.4.0 in [Upgrading from 0.3.0 to 0.4.0](#upgrading-from-030-to-040).

A host install does not move to Kubernetes by itself: see
[Moving from a host to Kubernetes](availability-and-sizing.md#moving-from-a-host-to-kubernetes).

### 7. Uninstall { #helm-uninstall }

```bash
helm uninstall syncd -n syncd
```

This removes the pods, Services, Ingress, NetworkPolicies and the Job. It keeps the
`syncd-console` Secret (the master key), the `syncd-pki` Secret (the certificates, from 0.4.0) and
the engine's volume, so a later `helm install` with the same release name carries on where it
was: the console's database still holds the engine registered with the client certificate from
that Secret. To start over, delete them too, and drop the console's database:

```bash
kubectl -n syncd delete secret syncd-console syncd-pki
kubectl -n syncd delete pvc data-syncd-engine-0          # and data-syncd-engine-1 for a pair
```

Deleting the PKI Secret alone makes the next install or upgrade issue new certificates; deleting
the console Secret alone loses the master key (see
[The master key Secret](operator-guide.md#the-master-key-secret)).

### Air-gapped clusters

1. On a connected host, get the chart: `helm pull oci://ghcr.io/winllc/charts/syncd --version
   0.11.0` gives `syncd-0.11.0.tgz`. Verify it and the images with cosign there (see
   [Verifying the images and the chart](#verifying-the-images-and-the-chart)).
2. Copy `ghcr.io/winllc/syncd:0.11.0` and `ghcr.io/winllc/syncd-console:0.11.0` (or the `-fips`
   tags) into your registry, for example with `skopeo copy --all` (every platform) or `docker
   pull`, `docker tag` and `docker push`. The chart uses no other image.
3. Install from the file, with your registry:

```bash
helm install syncd ./syncd-0.11.0.tgz --namespace syncd -f syncd-values.yaml \
  --set image.engine.repository=registry.example.gov/winllc/syncd \
  --set image.console.repository=registry.example.gov/winllc/syncd-console
```

Add `imagePullSecrets` if your registry needs them.

This is installing syncd on a disconnected cluster. Synchronising identities *between* two
networks that are not connected (DSML files carried across a data diode or on media) is
[Air-gapped synchronisation](air-gap.md).

### What the chart does not do yet

- **A bundled PostgreSQL.**
- **The engine's host settings.** `api.access` and the signing settings live in the engine's own
  file on its volume: the chart mounts the signing key and cannot set them (see
  [Control API access on Kubernetes](#control-api-access-on-kubernetes)).
- **KMS-wrapped keys.** The chart has no values for `SYNCD_PASSWORD_KEY_PASSPHRASE_KMS` or
  `CONSOLE_MASTER_KEY_KMS`; the console's needs the chart's `CONSOLE_MASTER_KEY` gone, which it
  does not offer.
- **Pod labels**, such as Azure workload identity's `azure.workload.identity/use`.
- **An etcd lease backend**, and a `values.schema.json`.
- **A pair tested on a cloud cluster** (above): the kind jobs are the only tests.

## The JDBC bridge

syncd reads PostgreSQL, MySQL, SQL Server and MongoDB with drivers of its own. For any other
database with a JDBC driver (Db2, Informix, Oracle, ...), a `jdbc` connector reads through the
JDBC bridge, a separate Java program that runs the SQL syncd builds and streams the rows back over
gRPC. It is not part of the release bundle or the packages: it is built from `bridge/jdbc` in the
source repository and run separately.

1. **Build** it with Java 17+ and Gradle 8: `gradle installDist` (or `gradle distTar` for a
   `.tar`).
2. **Add the drivers**: put the databases' JDBC jars (`db2jcc4.jar`, `ojdbc11.jar`, ...) in its
   `drivers/` directory, or point `SYNCD_JDBC_DRIVERS` at the directory holding them.
3. **Run** it as a service next to syncd, with a restart policy. syncd retries its reads while the
   bridge is away.

    ```bash
    bin/syncd-jdbc-bridge --listen 127.0.0.1:50071 --token-file /etc/syncd/bridge-token
    ```

| Option | |
|---|---|
| `--listen HOST:PORT` | Where to listen. `127.0.0.1:50071` by default |
| `--token-file FILE` | A shared secret every call must carry (`SYNCD_BRIDGE_TOKEN` also works). Required to listen beyond loopback |
| `--tls-cert FILE`, `--tls-key FILE` | Serve TLS. The key is PKCS#8 PEM |

`JAVA` picks the Java runtime and `JAVA_OPTS` adds JVM options. The bridge logs to standard error
and holds no configuration of its own: each request names its database. Every request carries the
database's password, so a bridge on another machine must serve TLS and require a token; syncd
refuses a `jdbc` connector whose bridge is beyond loopback otherwise. The connector's settings are
in [Connectors](connectors.md).

## The Debezium sidecar

To stream changes from Oracle or Db2 as they happen, a `debezium` connector receives change events
from [Debezium Server](https://debezium.io/documentation/reference/stable/operations/debezium-server.html),
run beside syncd. Debezium Server is not shipped with syncd; you install and run it. The source
repository has a starting `application.properties` in `deploy/debezium/`:

- the sink is HTTP, to the address the `debezium` connector listens on (for example
  `http://127.0.0.1:8085/<token>`; the token goes in the path, as the HTTP sink sends no other
  credentials);
- it retries for ever (`debezium.sink.http.retries=2147483647`, every second), because syncd
  answers an event only once it has committed it;
- events are plain JSON, decimals as text, with no tombstones;
- Debezium keeps its own position in `offsets.dat` and `schema-history.dat`.

Run it with a restart policy (systemd `Restart=always`, or a container with
`--restart unless-stopped`). See [Connectors](connectors.md) for the connector.

## SQL Server with Windows authentication (Kerberos)

New in 0.9.3. A SQL Server connector (a source, a SQL target or a registry with resolvers)
signs in with a SQL Server login, `user` and `password`, unless its connection says
`auth: kerberos`. Then it signs in as a Windows account, with a Kerberos ticket, and holds no
password (the settings are in [Configuration](configuration.md#database-connections-postgres-mysql-sql_server)):

```yaml
connectors:
  - name: hr
    type: sql_server
    connection:
      host: sql01.corp.example.com          # the name the server's SPN is registered with
      dbname: hr
      auth: kerberos
      keytab: /etc/syncd/syncd.keytab
      tls: verify_full
```

It goes through the system's Kerberos library (MIT krb5's `libgssapi_krb5.so.2`), which the
engine links from 0.9.3 whether Kerberos is used or not: the `.deb` depends on
`libgssapi-krb5-2` and the `.rpm` on `krb5-libs`, the engine image carries it, and
`syncdctl install` and `syncdctl upgrade` refuse a host installed from the bundle that lacks it,
naming the package (see [Prerequisites](#prerequisites)). NTLM is not supported.

What it takes:

1. **An account for syncd** in Active Directory, say `svc-syncd`, with a password that does not
   expire (or that you renew the keytab with), and AES enabled for it ("This account supports
   Kerberos AES 256 bit encryption").
2. **A keytab** holding that account's key, readable by the engine only:

    ```bash
    # on a Windows host, as a domain administrator (this sets the account's password)
    ktpass /princ svc-syncd@CORP.EXAMPLE.COM /mapuser CORP\svc-syncd /pass * ^
      /crypto AES256-SHA1 /ptype KRB5_NT_PRINCIPAL /out syncd.keytab
    # or on the engine's host, with the account's password (ktutil asks for it; -f takes
    # the salt from the domain controller, with krb5 1.19 or newer: not on RHEL 8)
    ktutil
      addent -password -p svc-syncd@CORP.EXAMPLE.COM -k 1 -e aes256-cts-hmac-sha1-96 -f
      wkt /etc/syncd/syncd.keytab
      quit
    sudo chown root:syncd /etc/syncd/syncd.keytab && sudo chmod 0640 /etc/syncd/syncd.keytab
    ```

    The keytab must be made again when the account's password changes. `klist -kte
    /etc/syncd/syncd.keytab` shows what it holds; the first principal in it is the one syncd
    signs in as.
3. **`/etc/krb5.conf`** naming the realm. Where DNS has the domain's SRV records this is enough:

    ```ini
    [libdefaults]
      default_realm = CORP.EXAMPLE.COM
      dns_lookup_kdc = true
      rdns = false
    ```

    Otherwise list the domain controllers under `[realms]`. Another file can be named with
    `KRB5_CONFIG=` in `/etc/syncd/engine.env`. The host's clock must be within five minutes of
    the domain controllers'.
4. **The server's SPN.** Kerberos asks a ticket for `MSSQLSvc/<host>:<port>` (port 1433 unless
   `port` says otherwise), so `host` must be the name that SPN is registered with, usually the
   server's fully qualified name; an IP address does not work, and `syncd validate` warns about
   one. SQL Server registers its SPN itself when it runs as a domain account allowed to;
   otherwise a domain administrator does, for the account SQL Server runs as:
   `setspn -S MSSQLSvc/sql01.corp.example.com:1433 CORP\svc-sql`.
   `setspn -Q MSSQLSvc/sql01.corp.example.com:1433` shows which account has it (exactly one
   may).
5. **A login on SQL Server** for the account, with the permissions the connector needs (see
   [Connectors](connectors.md)):

    ```sql
    CREATE LOGIN [CORP\svc-syncd] FROM WINDOWS;
    USE hr;
    CREATE USER [CORP\svc-syncd] FOR LOGIN [CORP\svc-syncd];
    ```

To check the keytab, the SPN and the domain controllers from the engine's host before syncd uses
them (`kinit` and `kvno` are in `krb5-user` on Debian and Ubuntu, `krb5-workstation` on RHEL):

```bash
sudo -u syncd sh -c 'export KRB5CCNAME=$(mktemp) &&
  kinit -kt /etc/syncd/syncd.keytab svc-syncd@CORP.EXAMPLE.COM &&
  kvno MSSQLSvc/sql01.corp.example.com:1433; kdestroy'
```

- **One identity for the process.** Kerberos credentials belong to the process, not to a
  connection: every connection that names a keytab names the same one (validation refuses two),
  and syncd takes it when it starts. It sets `KRB5_CLIENT_KTNAME` to the keytab and keeps its
  tickets in memory (`KRB5CCNAME=MEMORY:syncd`), unless `/etc/syncd/engine.env` (or the
  service's environment) sets those itself; the library renews the tickets from the keytab as
  they expire. A `KRB5_CLIENT_KTNAME` set outside syncd wins over `keytab`: if it names another
  file, every sign-in fails and the connector says so; remove the variable, or make the two
  agree. A connection without `keytab` uses the system's default credentials: a ticket cache
  that `KRB5CCNAME` in `engine.env` names, kept by `k5start` or a similar service, or a keytab
  `KRB5_CLIENT_KTNAME` names there.
- **A new keytab needs a restart.** A keytab named in a configuration published later takes
  effect at the next restart (in 0.9.3 the connector says so until then); from 0.9.4 a
  configuration that changes the keytab is refused when it is published, with a message to
  restart: change it in `engine.yaml` on the host and restart the engine.
- **Keep TLS.** The Kerberos login is mutually authenticated, but SQL Server neither encrypts nor
  signs the session after it: without TLS its statements and rows cross the network in the
  clear, and could be changed there. Keep `tls: verify_full` (or `require`); `syncd validate`
  warns about a Kerberos connection with `tls: disable`, the default.
- **Not with FIPS.** Kerberos encrypts and checksums its tickets in the system's Kerberos
  library (`libk5crypto`), not in the FIPS 140-3 module the rest of syncd's cryptography runs
  in. An engine started with `--fips` refuses a configuration with `auth: kerberos` at start
  ("auth: kerberos is not available with --fips"); sign in with a SQL Server login there, over
  `tls: verify_full`. See [FIPS 140-3 and DISA STIG](fips-and-stig.md).
- **When signing in fails**, the connector's error says what is wrong: no ticket (no keytab, or
  one syncd cannot read), an SPN the domain does not know, a domain controller that does not
  answer, the clock, or a login SQL Server does not have. `user` and `password` are refused with
  `auth: kerberos`, as is `auth: kerberos` on a `postgres` or `mysql` connector.

On Kubernetes, the keytab and a `krb5.conf` come in from one Secret, through
[Extra volumes](#extra-volumes); the image has the Kerberos library, not a `krb5.conf`.

## Upgrade

On Kubernetes, upgrade with `helm upgrade` (see [Upgrade with Helm](#helm-upgrade)). On a host,
upgrade as in [Bundle installs](#bundle-installs) or [Package installs](#package-installs). Read
what changes first.

### Upgrading from 0.11.0 to 0.12.0

!!! note "Not published yet"
    0.12.0 (commit `aab2c74`) is not tagged or published at the time of writing, 26 December
    2026: there is no bundle, package, image or chart to download. This section is for reading
    ahead, and for the day it is published.

Work through the lists below in their order. They follow `docs/releases/0.12.0.md`
("Upgrading"). **From 0.10.x you can go to 0.12.0 directly, without installing 0.11.0**: do what
[Upgrading from 0.10.2 to 0.11.0](#upgrading-from-0102-to-0110) says too, with one backup and one
restart for both (from 0.10.0 or 0.10.1, also
[Upgrading from 0.10.0 to 0.10.2](#upgrading-from-0100-to-0102)). The step from 0.10.0 and the
step from 0.11.0 are both tested on an engine and a console with data in them, back and up again.

- **Formats.** The store's format stays 2, and the engine starts on what 0.10.0 left. The
  console's database goes from **schema 75 (66 in 0.10.x) to 112**. The 37 migrations add tables
  and columns and build indexes: 19 on small tables, and 30 on tables that grow with the number
  of people or events, those without blocking writes. No existing row is rewritten. The console
  answers only once they are done, and how long that takes on a large database **was not
  measured**. A console stopped meanwhile goes on with the work at its next start.
- **Settings are only added:** `api.probe_paths` in the engine's configuration, the
  `SYNCD_ASSISTANT_*` settings of the console, and the chart values listed under
  [Helm chart values](configuration.md#helm-chart-values).

What concerns you:

| You use | Read, besides the lists for everybody |
|---|---|
| Kubernetes, your own copy of the alert rules or of the nginx file, S3 backups | [The upgrade itself](#upgrade-0120-run) and [Deployment files](#upgrade-0120-files) |
| Active Directory or another LDAP directory, SCIM, Entra ID, REST | [Sources](#upgrade-0120-sources), [Targets, groups and grants](#upgrade-0120-targets) |
| DSML or CSV files, SQL databases, MongoDB, Debezium | [Sources](#upgrade-0120-sources), [Targets, groups and grants](#upgrade-0120-targets) |
| Computed groups, access grants, an `identity` ledger, sensitive attributes, golden tests | [Before the upgrade](#upgrade-0120-before), [Targets, groups and grants](#upgrade-0120-targets) |
| `syncd-capture` on directory servers | [Secrets and passwords](#upgrade-0120-secrets) |
| The console's Git sync, governance, tickets, webhooks, reports | [Before the upgrade](#upgrade-0120-before), [Console and governance](#upgrade-0120-console) |

#### Before the upgrade { #upgrade-0120-before }

- [ ] **Take a backup.** `syncdctl` and the packages take one by themselves. **Helm takes none**:
      back up the engine's store and the console's database yourself first (see
      [Backups on Kubernetes](availability-and-sizing.md#backups-on-kubernetes)), because the
      console's migration cannot be undone without its dump.
- [ ] **Look for a source that was never read.** Up to 0.11.0 the engine exported without it.
      From 0.12.0 nothing is exported to any target until every source a view uses has been read
      in full once (see [Exports wait for the first full read](change-safety.md#exports-wait)).
      People who leave another source, and time-limited access that runs out, wait too; only
      terminations, grants revoked or ended by a command, ended relationships and password
      changes still go out. On the old release, run `sudo syncd status` and look under
      `sources:` for one that is `FAILED` or `RETRYING` with `last=never`, or that warns `the
      file has no rows` (`last` counts from the engine's last start: a source that delivered
      records before it holds nothing), and for a Debezium table from which nothing has come yet.
      Repair it, take it out of the configuration, or set `allow_empty: true` on the connection
      of a CSV file that rightly has no rows (it still needs its header line).
- [ ] **Raise `identity.retain_for` if you still need old history.** The period counts from an
      identity's retirement. Up to 0.11.0 a record that arrived with the retired key could make
      it begin again; 0.12.0 counts from the retirement, also for what an earlier release
      recorded, and erases what is overdue at its first hourly check. That cannot be undone, and
      a [replay](replay.md) no longer reaches back before the erasure.
- [ ] **Look through each DSML directory that several writers share.** Up to 0.11.0 a file whose
      name sorted before the last one read was passed over. With `after_read: keep` such files
      are still there and are read after the upgrade, each writer's in its own order. Remove what
      is out of date: an old snapshot, or one with only its own writer's entries, deletes the
      entries it does not have, as far as the deletion thresholds let it.
- [ ] **Bring the Git repository up to date**, when the console reads its configurations from
      one. Up to 0.11.0 a console that had kept its clone stayed on the old repository after
      `CONSOLE_CONFIG_GIT_URL` was changed. The first pass of 0.12.0 follows the setting. It goes
      on after the last commit the console saw, or, where the repository does not have that one,
      starts with the last commit that changed the configuration or the environment files, and
      sets the environment files' plain values again, over changes made to them in the console.
      With `CONSOLE_CONFIG_GIT_AUTO_PUBLISH=publish` it publishes what it takes in, as far as
      your approval rules allow. If you changed an `https://` address **and** the token on such a
      console, the old host was sent the new token: replace it.
- [ ] **Make the receiver of a ticket adapter look at `type`.** A task cancelled after it was
      sent now sends the webhook adapter's receiver a signed `POST` with the `type`
      `governance.fulfilment-task-withdrawn`; a new task has `governance.fulfilment-task`, as
      before. A receiver that takes every message for a new task would open another one.
- [ ] **Disable a webhook whose receiver cannot take a backlog.** Events that wait go out at
      once: a JSON endpoint gets them as fast as it answers, Slack, Teams and PagerDuty about one
      a second. Up to 0.11.0 it was about ten every 30 seconds. A disabled webhook keeps what is
      waiting for 14 days, but events raised meanwhile are not queued for it.
- [ ] **Time large golden tests** with `syncd test`. The console now stops rules that go through
      lists after 30 seconds and counts the test cases as failed, so a configuration whose own
      cases take longer cannot be published from it. There is no setting for this; `syncd test`
      and the engine have no such limit.
- [ ] **Look at which consoles run.** Stop every console of **0.10.x** before the first new one
      starts: one that starts beside an index build can make the build fail. Consoles of 0.11.0
      can be replaced one after the other.

#### The upgrade itself { #upgrade-0120-run }

=== "Bundle or package"

    - [ ] Upgrade as in [Bundle installs](#bundle-installs) or
          [Package installs](#package-installs); in a pair, the passive engine's host first, then
          the active one's.
    - [ ] **For a very large console database, give the health check more time.** The new
          release's `syncdctl` waits up to 10 minutes for the services (up to 0.11.0, 2 minutes),
          an estimate rather than a measurement, and rolls a bundle upgrade back when it ends.
          The time is in seconds: `sudo SYNCD_HEALTH_TIMEOUT=3600 syncdctl upgrade <bundle>`, or
          the same variable before `apt` or `dnf`. A service that has stopped again is given up
          after 2 minutes; the variable sets both.

=== "Kubernetes"

    - [ ] Coming from 0.10.x, stop the consoles right before the upgrade: `kubectl scale
          deployment -n syncd syncd-console --replicas=0`. Look at the number of replicas
          afterwards.
    - [ ] Upgrade with `--version` and **`--timeout 70m`**:

        ```bash
        helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version 0.12.0 -n syncd \
          --reset-then-reuse-values --timeout 70m
        ```

        Helm waits for the registration Job, the Job for the console, and the console for its
        migrations. The Job may take 65 minutes by default (`console.startupProbe` and 5 minutes
        more; 15 minutes in earlier charts). Helm itself gives up after 5 minutes without
        `--timeout`.
    - [ ] **If Helm gives up first,** the upgrade goes on by itself. Wait until `kubectl get job
          -n syncd syncd-register` shows the Job as completed, then run the same `helm upgrade`
          again, which records the release as deployed. Run earlier, it deletes the Job, which
          may be the one that is migrating the database. This was not tried on a cluster with a
          large database.
    - [ ] The engines of an HA pair are both replaced by `helm upgrade`.

#### After the upgrade, in this order { #upgrade-0120-after }

1. **Wait until `sudo syncd status` no longer says that exports wait.** `exports wait for the
   first full read of <connector>/<object>` names a source that was missed above. Until then the
   engine refuses `reconcile`, `full-sync`, `push`, `retry`, `check-drift` and approvals. A
   source that an earlier release has read holds exports for at most 30 minutes after a start,
   and not at all once it fails. No alert tells of the wait itself; `SyncdSourceDown` fires for a
   source that fails, not for a CSV file without rows.
2. **Move the membership rows** of publications that share one SQL table
   ([below](#upgrade-0120-targets)), before any `syncd push`.
3. **Read the sources again that need it** ([Sources](#upgrade-0120-sources)): `sudo syncd
   approve "reread <connector>/<object>"`, or **Read in full again** on the engine's page. The
   deletion thresholds judge what the read finds gone, so a large difference waits for your
   approval.
4. **Run `sudo syncd push <publication>`** once for each publication an item below asks it for:
   one push serves all of them.
5. **Check the computed groups**, and remove by hand what the items name.

#### Deployment files { #upgrade-0120-files }

- [ ] **Load the new alert rules**, `/opt/syncd/current/share/monitoring/syncd-alerts.yaml`, if
      your Prometheus reads a copy; the chart's PrometheusRule changes with the upgrade.
      `SyncdChangesNeedApproval`, `SyncdPasswordDeliveryFailures` and
      `SyncdPasswordChangesDropped` now fire for each engine and carry `job`, `instance` and,
      where the scrape has it, `namespace`; `SyncdHaNoActive` carries `namespace` too. Check
      inhibition rules, grouping, message templates and silences that name the old labels. The
      new alerts are in the [Operator guide](operator-guide.md#monitoring).
- [ ] **Load the rules only where an engine is scraped.** The new, critical `SyncdEngineMissing`
      fires after 5 minutes without any target of the scrape job `syncd`. If your job has another
      name, change it in `SyncdEngineDown` and in `SyncdEngineMissing`. In the chart,
      `engine.metrics.job` sets both; enable the PrometheusRule only together with the
      ServiceMonitor.
- [ ] **Add `--version` to every `helm upgrade` in your scripts**, also to those that only change
      a setting: without it Helm takes the registry's newest chart, and with it a new engine and
      a console whose migration cannot be undone without a backup (see
      [Upgrade with Helm](#helm-upgrade)).
- [ ] **Take over the new `location` in your nginx file.** The console takes up to 32 MiB on an
      engine's **Parity** page; the nginx file shipped up to 0.11.0 refuses more than 2 MB with
      a 413. The upgrade does not change your copy: compare it with
      `/opt/syncd/current/share/nginx/syncd.conf`, take over the block for
      `/api/v1/engines/<id>/parity`, and with certificate sign-in through nginx uncomment its
      `X-SSL-Client-Cert` line (see [nginx in front of the console](#nginx-in-front-of-the-console)).
- [ ] **Give the bucket of your S3 backups a lifecycle rule** for incomplete multipart uploads
      (`AbortIncompleteMultipartUpload`, a few days): backups that an earlier release cut off left
      uploads that S3 still stores and bills (see
      [Disaster recovery](availability-and-sizing.md#disaster-recovery)). A backup directory
      needs nothing.
- [ ] **On Kubernetes, check the open-file limit** of a store over about 40 GB (see
      [Upgrade with Helm](#helm-upgrade)).

#### Sources { #upgrade-0120-sources }

Read again in full, once (step 3 above):

- [ ] **Every Active Directory object with `mode: stream`.** Up to 0.11.0 the stream did not hear
      of an account whose only change was in something the object does not map: one that was
      disabled, moved to another unit, or left the object's filter through another attribute.
      Such people may still have accounts in your targets, and the stream finds only new cases by
      itself.
- [ ] **LDAP streams of an engine that ran 0.11.0** whose log has the line `a full read found
      entries without the anchor: nothing unseen is deleted` (syncrepl, a changelog or DirSync).
      People who had left before that read are still in syncd and in the targets. Give the
      entries their anchor or narrow the object's filter first. An engine that comes straight
      from 0.10.x is not affected.
- [ ] **Sources that may have missed changes:** a MongoDB stream with another `readPreference`
      than `primary` in its URL; a MySQL stream that caught up over an `ALTER TABLE`; a SQL
      Server stream whose database was restored or failed over, or whose keys changed only in
      letter case or trailing spaces; a SQL Server delta read by a `float`, `real`, `money` or
      `smallmoney` column; and a PostgreSQL stream of a table whose replica identity leaves out
      the anchor and whose rows were deleted and inserted again in one transaction.
- [ ] **Debezium cannot be read again this way.** Where rows had their anchor cleared or changed,
      look for records in syncd whose anchor the table no longer has. Removing the account alone
      does not help, since the next push adds it again; the record goes when Debezium sends a
      delete for that anchor. (This follows from the code and was not tried.)

Then, by connector:

- [ ] **Changelog and accesslog sources: index the anchor.** Before the engine deletes somebody
      whose entry is no longer where the log says, it now looks for the anchor in the object's
      base, up to 50 entries in one search. Give the attribute an equality index, and the
      engine's account the right to search by it.
- [ ] **REST:** a target's listing that ends before the service's `total` is now an error, where
      what was missing was taken for gone. Leave `total` out of `paging` when the service's is
      not exact. With `cursor` paging, 100 empty pages in a row, each with a new cursor, end the
      read as incomplete: a service that does that at its end never completes a read, and no
      delete from it is applied.
- [ ] **DSML files cleared away unread.** With `after_read: delete` or `move`, a shared inbox may
      wait for files that an earlier release removed; the source's status names what is missing.
      Have that writer send a snapshot (`syncd reconcile` on its side, with `full_snapshots:
      true`).
- [ ] **DSML with `done_files`:** the reading side goes on waiting at a file from before the
      upgrade that has no `.done`, and names it in its status after about ten polls. Check that
      the file is whole, then create an empty `<file>.done` beside it.
- [ ] **DSML snapshots from another tool** must end every search with a `searchResultDone` whose
      result code is 0. Without it the snapshot no longer deletes anything: people who left stay,
      and the source's status shows a warning.
- [ ] **Entra ID groups that did not map `members`** are read in full once at the first start,
      which takes a while in a large tenant. From now on an object is also read in full once
      whenever its `attributes` change.
- [ ] **Run `sudo syncd full-sync` once** if your rules build values through more than 15 levels
      with `ref()` (a path, an inherited owner), read the attribute of `identity.aliases` in a
      computed attribute, or use `must_agree`: an earlier release could leave old values there,
      or records waiting as `ambiguous` with one person left to join.

#### Targets, groups and grants { #upgrade-0120-targets }

- [ ] **Several publications to one SQL table.** Up to 0.11.0 the second and later ones were
      written with the first one's settings. **Before any `syncd push`,** look for leavers whose
      accounts are still enabled, and move the membership rows from the first publication's table
      to the right one: a push adds a row to the right table and leaves the old one, which a
      later revoke does not take back.
- [ ] **PostgreSQL targets with a `char(n)` column.** Only the first character of a value was
      written, keys included, without an error, so two people could share a row. Run `syncd push
      <publication>`, then find the old rows in the table and its membership table (`WHERE
      length(<key column>) = 1`) and remove them, those of leavers too: nothing else does. Where
      several publications share the table, move the membership rows first and leave out those
      under a one-letter key. A value too long for a domain over `char(n)` or `varchar(n)` is now
      refused, where it was cut.
- [ ] **SQL Server targets with `datetime` or `smalldatetime` columns**, when the engine's login
      has a language that puts the day first (German, French, British): `2026-03-04` was stored
      as the 3rd of April, and a day after the 12th failed. Run `syncd push <publication>` once.
      (Tested on the statement syncd sends, not on a SQL Server.)
- [ ] **Computed groups of every target.** An earlier release could take a person out when their
      source record got a new key, empty a group of a SCIM or Entra ID target and count it as
      written, and leave an account made again without its groups; `syncd reconcile` does not
      find that. For a publication with `drift`, run `sudo syncd check-drift --publication
      <name>`: `syncd status` lists the members that are missing, and `drift: { default: revert }`
      puts them back. For one without `drift`, and for memberships that access grants gave, run
      `sudo syncd push <publication>`. Both take members added by hand out of a computed group
      unless its `manual_members` is `keep` or `report`; a push also takes out those no drift
      check has seen yet.
- [ ] **Old names of renamed people** in the groups that grants write to, on LDAP directories
      whose groups do not follow a rename and in groups that list logins (`memberUid`). A name
      that could not be taken out stayed there unrecorded, and whoever gets it later has the
      access. Look for members that name no account, or an old login, and remove them by hand.
- [ ] **Grants of a publication without `grants.memberships`** can turn from `applied` to
      `failed`: such memberships stay in the target when their grants end, and the engine now
      says so, with a warning at every start and the webhook event `governance.grant-failed`. Put
      the section back, and the engine removes the memberships of ended grants, or remove them by
      hand.
- [ ] **Expect new entries in `syncd dlq`** (and `SyncdDeadLetters`) for writes to SCIM and Entra
      ID targets that were counted as done and were not: a grant for a person whose account is
      not there, a full write of a group none of whose wanted members is there yet, and a manager
      in Entra ID whose account was deleted.
- [ ] **Golden files with sensitive values.** With `attributes.sensitive`, more counts as
      sensitive: references matched on a sensitive attribute, target attributes that hold DNs
      built from one, and values computed from another entity's. Run `syncd test` with the new
      release before you publish. `syncd test --update` writes the files again; the difference
      should only turn values into `<masked>`.

#### Secrets and passwords { #upgrade-0120-secrets }

- [ ] **Change the engine's passwords** if people may edit configurations whom you would not give
      them. Up to 0.11.0 a connector check, schema discovery, a preview or a dry run of a
      configuration that was not applied could read any file on the engine's host that the
      engine's account can read, and the audit log does not name every such file. Change the
      passwords and keys the engine uses.
- [ ] **List the directories your designers try files from.** From 0.12.0 those checks read only
      the files the running configuration reads and others in the same directories; the rest is
      refused (`403` in the console). Add further directories to the engine's own file, as in
      `api: { probe_paths: [/srv/exports] }`, in a pair on both hosts, and restart. Then import
      the running configuration in the console, or add the same lines to the file in Git. See
      [Files a check may read](configuration.md#probe-paths). Publishing is not affected.
- [ ] **Replace the secret values of environments** that your designers must not know. Up to
      0.11.0 somebody with the designer role, to whom the console does not show them, could get
      them through a dry run of a configuration. Designers may also publish, and a publish still
      gives the engine every value: have publishing need somebody else's approval first (on
      **Users**, **Configuration approval**).
- [ ] **Upgrade `syncd-capture` on the directory servers before the next `syncd password
      rotate-key`**: the agent dropped a password change that it captured while it fetched the
      new key. Once it is upgraded, rotate the key if the first item concerns you.

#### Console and governance { #upgrade-0120-console }

- [ ] **Check the identity sources of governance right after the upgrade** (**Check and preview**
      on the governance settings page). When the engine withholds the attribute a source gives as
      login, manager, manager key or status, because it is in `attributes.sensitive` or made from
      what is, reading people from that source now stops and the page names the attribute. Up to
      0.11.0 it was read as missing: people lost their manager, or counted as active whatever
      their status said. Name another attribute, or change what makes it sensitive.
- [ ] **Inventories may be held as `suspect`** that used to pass. The check now counts the known
      accounts that are missing (20 % by default), and holds a run that finds no membership where
      20 or more were known. After a real mass change, raise the system's limit for one run: the
      column `max_gone_percent` of its row in the table `gov_system` (100 lets every run through),
      which no page or API call sets; put it back afterwards. In a system of four accounts or
      fewer, one leaver holds the run. See [Governance](governance.md).
- [ ] **Give the ServiceNow and Jira accounts of the ticket adapters more rights.** The console
      now also changes the ServiceNow record (`PATCH`), comments on the Jira issue, and moves it
      when `mapping.close_transition` is set. Without the rights the task still ends in the
      console, the error shows on the **Fulfilment** page, and the console tries again every ten
      minutes for 30 days.
- [ ] **Close the tickets of tasks cancelled before the upgrade**: the help desk can still give
      that access. To have the console tell one ticket, set `ticket_checked_at` of its row in
      `gov_task` to `NULL` within 30 days after the task ended.
- [ ] **Look for work left with somebody who cannot act.** On **Fulfilment** and among the waiting
      requests, complete or override those of a manager who has left, and requests that wait in a
      step with the mode `all` for an approver whose time ran out. In a running access review,
      use **Reassign** for the items of a terminated reviewer. Check that a running transfer
      review is not also about another person with the same login.
- [ ] **Look for commits from Git that were never published**: up to 0.11.0 the Git card forgot
      why at its next look. Search the audit log for `config.git-failed` and `config.git-refused`
      and the versions list for drafts from Git, and publish what is missing.
- [ ] **Scripts that fetch a governance report as PDF:** over 20,000 rows the console answers
      `400` and asks for CSV or Excel.
- [ ] **Enable the webhooks again** that you disabled, once their receivers are ready.

**What else behaves differently:** while exports wait, `syncd adopt` and group reviews are
refused as well; a stopping console takes up to 30 seconds and the packaged unit allows 45
(`TimeoutStopSec`; 30 before); a backup whose older copies could not be removed says `OLDER ONES
NOT REMOVED` and raises `SyncdBackupPruneFailed`; an Entra ID source's `licenses` lists the
licences assigned directly; a new SQL Server source reads a whole decimal as `12345`,
where one that already holds records keeps `12345.0`; a new, empty DSML inbox needs
`allow_empty: true` to count as read; dry runs from the console show `<hidden>` for what the
caller may not see and stand in for environment secrets; and four reconciliation reports are
built at a time, a fifth being answered `503` after 30 seconds. The owning pages describe each.

**Rolling back** to 0.11.0 restores the console's database from the backup taken before the
upgrade: see [Rolling back 0.12.0 to 0.11.0](#rolling-back-0120-to-0110).

### Upgrading from 0.10.2 to 0.11.0

Upgrade as usual: replace the binaries and restart. **From 0.10.0 or 0.10.1 you can go to 0.11.0
directly**: read [Upgrading from 0.10.0 to 0.10.2](#upgrading-from-0100-to-0102) too. The step
from 0.10.0 is tested on an engine and a console with held deletes, waiting records, a dead
letter and an identity ledger in them. The release's notes are `docs/releases/0.11.0.md`.

- **Formats.** The store's format stays 2: what is new is kept beside what is there. The console's
  database goes from **schema 66 to 75**. Nine migrations add tables for assessment drafts,
  comparisons, registry proposals and engines' registries, emergency actions, rejected
  suggestions and assigned records, an index on `gov_grant`, built while the console starts, and
  the constraint on roles' scopes. No existing row is rewritten. The configuration's `version`
  stays 1, and settings are only added.
- **Before upgrading:**
    - [ ] **A source that rightly loses more than half of its records** (a list emptied and filled
          again) needs `deletion_threshold: { percent: 100 }` on its connector. From 0.11.0 a full
          read that finds more than half of the records gone is held for approval on **every**
          connector, also on one without a threshold, which deleted whatever a full read did not
          find before (see [Change safety](change-safety.md)).
    - [ ] **Certificates that run simulations** need the `operate` tier. `syncd simulate` and a
          version's **Simulate** tab needed `read` up to 0.10.2. Only a certificate listed under
          `api.access.read` in strict mode is affected, a monitoring system's for example (see
          [Control API](configuration.md#control-api-api)).
    - [ ] **Members added to computed groups by hand** (`manual_members: keep` or `report`): if a
          publication's deletes are held back when you upgrade, run `sudo syncd check-drift
          --publication <name>` first, so that no member added since the last check is lost.
    - [ ] **Free disk for simulations.** One is refused when the data directory's disk has less
          than `SYNCD_DRY_RUN_MIN_FREE_MB` free (1,024 MiB by default), since it copies the store,
          and stopped when it runs low meanwhile.
- **After upgrading:**
    - [ ] **From 0.10.0 or 0.10.1, run `sudo syncd reconcile` once.** Those releases could forget
          the deletes a streaming source sent and a publication's `deletion_threshold` stopped:
          the entries stay in the directory and nothing lists them. The reconciliation finds them
          and holds them for your approval.
    - [ ] **Look at `sudo syncd status` for unusual changes.** The engine now learns what is
          normal for each source and publication and reports what is not. Nothing is held for it
          unless you set `anomaly: { mode: enforce, hold: [...] }` (see
          [Holding unusual changes](change-safety.md#holding-unusual-changes)).
- **Behaviour that changes on its own:**
    - **A `resolve` argument that calls `now()`, `uuid()` or `ulid()`** is refused in a new
      configuration: such a record never resolved. An engine whose configuration already has one
      starts and logs an error naming it. `effective()` and `effective_until()` there give a
      warning.
    - **A write the target gave no result for** is a dead letter whose error begins `outcome
      unknown:`, held for an operator, and so is a REST create without `rest.find` that an engine
      of a pair abandons at its lease's margin. Before, the source's position moved on without it,
      or the create was sent again.
    - **Another entry at a DN syncd manages** is not written over: the write fails with `held by
      another entry`.
    - **A takeover keeps the thresholds' window**, which began at zero on the new active engine;
      and an entry disabled or moved aside counts in the `deletion_threshold`'s window, as a
      delete does.
    - **A Debezium source after a takeover or a restore** says `recovery required` until its data
      has been sent again (see [What happens on failover](availability-and-sizing.md#what-happens-on-failover)).
    - **A PostgreSQL stream whose replica identity lacks the anchor** keeps about 155 bytes a row
      in memory and reads its table in full after a restart.
    - **Previews run two at a time**; a third waits.
    - **The packaged engine unit starts after `time-sync.target`.**
- **New, and off until you turn it on:** enforcing baselines ([Change
  safety](change-safety.md#holding-unusual-changes)); [replay](replay.md) recording, about 3 µs
  and 280 bytes more per change, and copies of the store on the data disk; [signed DSML
  packages](air-gap.md#signed-packages); [registry stewards](master-user-record.md#stewards),
  syncd's [own registry](master-user-record.md#own-registry) and `changed_hint`; join rules with
  `normalize: [trim, nfc]`; [relationships](relationships.md); and the source
  [assessment](assessment.md). Their settings are in [Configuration](configuration.md).
- **Helm.** Chart 0.11.0 changes only its version, `appVersion` and comments in `values.yaml`.
- **Files.** The example custom-functions module's SHA-256 is `732b8651…` again: a package file of
  your own that pins it needs that value.

**Rolling back** to 0.10.x restores the console's database: see
[Rolling back 0.11.0 to 0.10.2](#rolling-back-0110-to-0102).

### Upgrading from 0.10.0 to 0.10.2

Take 0.10.2 and pass over **0.10.1** (tag `v0.10.1`, commit `1775244`, 17 December 2026): its
release runs were cancelled, so its GitHub release has notes and no files. Replace the binaries and
restart. Neither release changes the store's format (2), the console's schema (66) or the
configuration.

- **0.10.1** adds to `syncd correlation explain` what keeps a record from joining: which record of
  its source the entity already has, or which `must_agree` attribute differs, and whether only in
  letter case.
- **0.10.2, behaviour that changes on its own:**
    - **Deletes of a streaming source that a `deletion_threshold` holds** survive a restart. Up to
      0.10.1 the next restart lost the hold and the records stayed. Now the stream's position is
      not stored while its deletes are held, so a restart reads the source in full.
    - **Deletes applied when a source stops** are exported; they were applied to the store and
      never sent.
    - **An Active Directory source in `mode: delta`** resumes from its checkpoint at a start,
      where it read the directory in full since 0.7.0.
    - **Console forms:** "New identity" on the **Correlation** page and "Copy" in the product
      dialog no longer submit the form around them. Up to 0.10.1 the first joined the record to an
      entity id typed beside it.
    - **API clients** see three new refusals: `409` for a second identical access request while the
      first is being submitted, `400` for a search or filter with a NUL character, and `400` for an
      identities cursor sent with another sort or direction. `PATCH /api/v1/users/{id}` takes an
      optional `assignments_were` and answers `409` when the roles changed meanwhile.
    - **Calls to the engine made one at a time** no longer wait about 40 ms each.
- **Helm.** The charts change only their version and `appVersion`.
- **Files.** The example custom-functions module's SHA-256 is `66671f41…` at 0.10.2.

**Rolling back** needs nothing: see [Rolling back 0.10.2 to 0.10.0](#rolling-back-0102-to-0100).

### Upgrading from 0.9.4 to 0.10.0

Upgrade as usual: replace the binaries and restart (`syncdctl upgrade`, `apt` or `dnf` with the
downloaded files, or `helm upgrade` with chart 0.10.0), after the checks below. 0.10.0 brings the
fixes of a full-stack audit of the engine, the console and its web UI, and of a follow-up review
of the console's governance scopes. Its notes are `docs/releases/0.10.0.md` ("Upgrading from
0.9.4"); the audit's reports, by finding id (COR-001, SEC-008, ...), are in the source
repository's `docs/audit/`.

- **Formats.** The store's format stays 2, but a history entry can now carry a list that 0.9.4
  cannot read (below): go back to 0.9.4 with the backup the upgrade took, never by installing
  0.9.4 over this store. The console's database goes from **schema 62 to 66**, in four
  migrations applied when the console starts:
    - `0063_self_service_confirmation`: two columns of `users`, when and by whom an account was
      confirmed for self-service. Existing accounts start unconfirmed.
    - `0064_scim_page_keys`: an unlogged table, `scim_page_key`, that keeps the SCIM listings'
      page keys for every console replica, ten minutes each.
    - `0065_account_person`: three columns of `users` (`person`, and when and by whom it was
      linked) and an index on `lower(person)`.
    - `0066_leave_events`: an index on `gov_identity_event` for the leavers report, built
      `CONCURRENTLY`, outside a transaction, so the projection's inserts go on meanwhile. An
      interrupted build leaves an invalid index that the migration then skips:
      `DROP INDEX CONCURRENTLY gov_identity_event_left` and a restart build it again.

  The configuration's `version` stays 1, with no new setting. The control API's `EngineStatus`
  gains fields 34 to 36 (the run loop's last turn, the source queue and its capacity) and
  `AttributeChange` gains `partial`; an older client works as before.
- **Before upgrading:**
    - **Two streamed PostgreSQL objects that name one replication slot on one database** now
      fail validation: `connector <a>: object <o>: cdc.slot <slot> is also connector <b>'s
      object <p>'s, on the same database: each streamed object needs a replication slot of its
      own`. The database is told apart by its host, port and name. Give each its own `cdc.slot`
      first; the engine does not start on a configuration it refuses. Such a pair could not
      stream both objects correctly before either. `syncdctl upgrade` checks the configuration
      with the new engine before it stops anything; a package upgrade does not.
    - **On Kubernetes, the engine requests the memory it is limited to**: 4Gi, up from a 512Mi
      request with the same limit. A node without 4Gi free leaves the pod pending. Give it a node
      with the memory, or set `engine.resources.requests.memory` lower, knowing the engine may
      then be the first evicted under memory pressure. `values.yaml` sizes it by entity count
      (see [Sizing](availability-and-sizing.md#sizing)). The console gets a startup probe, since
      it migrates its database before it listens (`console.startupProbe`, an hour), and its
      memory limit goes from 512Mi to 1Gi.
    - **Single sign-on accounts:** read the first two items below. An administrator may have
      accounts to remove, accounts to confirm for self-service, and accounts to link to their
      person.
- **Behaviour that changes on its own:**
    - **Single sign-on names an account only by a claim the provider vouches for.** The
      username claim (`CONSOLE_OIDC_USERNAME_CLAIM`, `preferred_username` by default) falls back
      to `email` only when the token's `email_verified` is true and the new
      `CONSOLE_OIDC_EMAIL_FALLBACK` is on (off by default); there is no fallback to `sub`, and a
      token without the claim is refused. A sign-in whose claim no longer matches the account's
      username (other than in letter case) is refused, naming both, until an administrator
      removes the account, and so is a first sign-in whose name another account holds in any
      letter case. Up to 0.9.4 the name fell back to an unverified `email`, then to `sub`, and
      the first name was kept whatever later tokens said. The console has no page, API call or
      command that removes an account at 0.10.0 (the **Users** page disables one). See
      [Single sign-on](single-sign-on.md).
    - **Self-service password reset and unlock need an administrator to confirm each account**
      (on **Users**, the account's **Self-service** box): that its username is the person's
      directory login. Existing accounts start unconfirmed, and **My password** says so. See
      [Password synchronisation](password-sync.md#forgotten-passwords-and-locked-accounts).
    - **Four-eyes rules compare people, not accounts**, once an administrator links an account
      to its person (the **Users** page's **Person** column). Nothing changes until then: an
      account without a link is a person of its own.
    - **Sign-in.** At most four password checks run at once; one that waits more than 2
      seconds is answered 503 (busy) before the lockout counts it. Once full, the sign-in
      limiter shares entries by network rather than with every client, and an RSA event is taken
      once by what it signs.
    - **The generated administrator password is one-time** and expires after 7 days; the
      start-up banner names only the file that holds it.
    - **Connections.** The console serves at most `CONSOLE_MAX_CONNECTIONS` (512) connections; a
      request's headers must arrive within `CONSOLE_CLIENT_TIMEOUT_SECONDS` (30), and each part
      of a body within that time of the one before. The packaged unit sets `LimitNOFILE=8192`,
      `MemoryMax=2G` and `OOMScoreAdjust=500`.
    - **Database statements are limited to 60 seconds** (`CONSOLE_DB_STATEMENT_TIMEOUT_SECONDS`;
      0 means no limit); a request whose statement runs longer is answered 503, and the long
      passes raise the limit for their own transaction. At most two interactive governance
      reports are built at once; a third is answered 503.
    - **A manual system's CSV import** is read a record at a time, and a file over 1,000
      columns, or over 4,000,000 attribute values and entitlements, is refused with the line
      that went over. Such files were accepted before. The shipped nginx file takes such an
      import up to 64 MiB (see [nginx in front of the console](#nginx-in-front-of-the-console)).
    - **A governance administrator on a scope** cannot name a workgroup owner (403), is told a
      requester login outside the scope does not exist, and sees no out-of-scope entitlement
      named in a refused remediation. See [Governance](governance.md).
    - **Audit.** A system's settings change is recorded as `governance.system.updated`, not
      `governance.system.created`: SIEM rules or saved filters for it need the new action. A
      manual inventory run records `governance.inventory.requested` with who asked.
    - **The API.** The governance identities and entitlements lists take `sort` and `order`, and
      a cursor from another order is refused (400). `POST
      /api/v1/engines/{id}/configs/{version}/rules/preview` previews a rule with the version's
      packages; `POST /api/v1/rules/preview` is unchanged. See
      [API reference](api-reference.md).
    - **LDAP export** sizes its window to the directory: it narrows when the directory slows or
      refuses, and widens again when it keeps up, up to `max_inflight`. A write the directory
      refused as busy or unavailable is sent once more after a short pause; only a second
      refusal is a dead letter.
    - **A large group written in full** (over 1,000 members: a drift revert, `syncd push`, a
      startup check) is written by its changes, read from the directory, never by a replace of
      its first 1,000 members followed by adds of the rest.
    - **A stop ends the console's event streams** and drains for at most 15 seconds. One replica
      at a time takes Git commits in, grants are delivered to engines in parallel in a bounded
      pass, and a Git transfer gives up on a silent server.
    - **The web UI is served precompressed** (brotli or gzip), and the code editor loads only on
      the pages that use it.
    - **History.** A multi-valued attribute that keeps more than 16 of its values (a large
      group's members) is recorded by the values that went and came, and shows as "removed X,
      added Y" in the Explorer and Identity pages, `syncd lineage` and `syncd identity history`
      (`partial` in their JSON).
    - **Rule errors** are logged for a rule's first 10 failures a minute; the next warning says
      how many were not logged (`not_logged`). `RUST_LOG=info,syncd_engine=debug` logs every one.
- **New settings, all optional**, in `console.env` (the packaged file lists them):
  `CONSOLE_MAX_CONNECTIONS`, `CONSOLE_CLIENT_TIMEOUT_SECONDS`,
  `CONSOLE_DB_STATEMENT_TIMEOUT_SECONDS`, `CONSOLE_DB_MAX_CONNECTIONS` (16),
  `CONSOLE_METRICS_LISTEN`, `CONSOLE_ACCESS_LOG` and `CONSOLE_OIDC_EMAIL_FALLBACK`. See
  [Configuration](configuration.md).
- **Monitoring.** The engine adds metrics for its run loop (`syncd_loop_last_turn_timestamp_seconds`),
  the source queue, the data directory's space and the store's health, and the shipped rules
  gain `SyncdLoopStalled`, `SyncdDiskSpaceLow`, `SyncdDiskSpaceCritical`,
  `SyncdStoreBackgroundErrors` and `SyncdStoreWritesSlowed`: load the new rules file on upgrade.
  With `CONSOLE_METRICS_LISTEN`, the console serves metrics of its own. See
  [Operator guide](operator-guide.md#monitoring).
- **Memory.** The store's block cache is RocksDB's hyper clock cache, with the filter and index
  blocks of its files pinned in it: about 24 MiB per million entities, counted in
  `engine.cache_mb`, which the cache outgrows by the difference if they do not fit.
- **Helm.** Chart 0.10.0 changes values and templates: `engine.resources.requests.memory` 4Gi,
  `console.resources.limits.memory` 1Gi, the new `console.startupProbe`, and the five new alert
  rules (with `engine.metrics.prometheusRule.enabled` they are rendered for you). Set
  `image.engine.tag` and `image.console.tag` to `0.10.0-fips` for the [FIPS images](#fips-images).
  The chart takes no backup: dump the console's database first. ingress-nginx takes bodies up to
  1 MB unless told otherwise; set `nginx.ingress.kubernetes.io/proxy-body-size: 64m` for a manual
  system's import (see [Reaching the console](#5-reaching-the-console)).
- **Builds.** The console image runs under `tini`, which reaps an `ssh` left behind by Git
  sync; binaries keep their symbols, only debug information is stripped. Each accepted
  vulnerability risk carries a date, and CI fails once one has passed: the libssl3 acceptance
  (CVE-2026-84782) runs until 2027-01-13 and the `lru` advisory until 2027-03-31. rustix is
  1.1.6 and monaco-editor 0.58.0. See [Security](security.md#supply-chain).
- **Files.** The example custom-functions module's bytes follow the workspace version, and
  changed: its SHA-256 is `732b8651…` (0.9.4's was `66671f41…`). A package file of your own that
  pins the example module needs the new value.
- **Known limitations:** while all `CONSOLE_MAX_CONNECTIONS` slots are held by clients that do
  not finish their requests, a new connection can wait up to the client timeout; the largest
  import the caps accept still takes about 700 MiB while it is read; `npm audit` reports two
  DOMPurify advisories for a mode the code editor does not use; and 0.9.4's still apply (a full
  sync does not read the target, DirSync and moved containers, SQL watermark reads, `lookup()`
  per call).

**Rolling back** to 0.9.4 restores the store and the console's database from the upgrade's
backup: see [Rolling back 0.10.0 to 0.9.4](#rolling-back-0100-to-094). **From 0.9.3 or
earlier**, upgrade straight to 0.10.0: the sections below apply as well, from the release you run.

### Upgrading from 0.9.3 to 0.9.4

Upgrade as usual: replace the binaries and restart (`syncdctl upgrade`, `apt` or `dnf` with the
downloaded files, or `helm upgrade` with chart 0.9.4). 0.9.4 brings the fixes of a
production-readiness review of the engine, its connectors and the console. Its notes are
`docs/releases/0.9.4.md` ("Upgrading from 0.9.3").

- **Formats are unchanged.** The store's format stays 2, with no new setting or feature; the
  console's database schema stays 62 (no migration); the configuration is unchanged, with no new
  setting. The control API's `ListQualityRequest` gains `after` and `QualityPage` gains `next`;
  an older client works as before.
- **Two fixes protect data**, and need nothing done:
    - **A MySQL or SQL Server stream whose table changed shape** mapped result columns by the
      positions it saw when it started: a column added made the source panic and restart, and a
      column dropped, or added `FIRST` or `AFTER` another, shifted every value by one column, so
      anchors became another column's values and the next re-read upserted bogus records and
      deleted the real ones, for the life of the stream. From 0.9.4 the stream checks each
      result's columns by name and, when they changed, reads again with the new ones, logging
      `the object's columns changed since its query was prepared`.
    - **A full sync could drop records it had queued again**: a source that finished its own full
      read during one of the sources' turns in a full sync's last, paged phase replaced the queue
      the sync was still working through, so records not yet correlated, and those to be read
      again, were left until the next full sync or restart. The two queues are now merged.
- **A reload that changes the Kerberos keytab is refused.** A configuration that changes the
  keytab the SQL Server connections with `auth: kerberos` sign in with (another keytab, the first
  one, or going back to the system's credentials) is refused with a message to restart: the
  keytab is set for the process when it starts. Change it in `engine.yaml` on the host and
  restart the engine. See
  [SQL Server with Windows authentication](#sql-server-with-windows-authentication-kerberos).
- **`syncd quality --list` and `ListQuality` read a bounded number of entities per call.** A
  listing cut short ends with the position to go on from (`--after <position>`); the console's
  Data quality page lists failing entities a page at a time (**More**), and its REST call takes
  `after` and returns `next`. A script that read the whole list in one call reads it in pages.
- **An HA pair.** The passive engine loads the CA and the secrets again only when a new snapshot
  arrives, instead of every five seconds; a takeover no longer waits for a snapshot pull in
  flight; the passive copy of the password queue moves its position only once a write is synced;
  the `file` lease's lock and `fsync` no longer run on the async workers, so its timeout fires on
  a hung file system. See [High availability](availability-and-sizing.md#high-availability).
- **The control API's gRPC servers send HTTP/2 keepalives**, so a `WatchStatus` client gone
  half-open is dropped, and limit TLS handshakes in progress to 256.
- **Bounds that can now refuse.** REST and Entra ID response bodies are capped at 64 MiB; CSV
  discovery reads at most the first 1 MiB of a file; database calls in a stream (MySQL, SQL
  Server, MongoDB, PostgreSQL re-reads and lookups) have a timeout, so a hung server no longer
  stalls the stream for good; the metrics endpoint's writes time out after 10 seconds.
- **Secrets from a store that is down** are tried again after 30 seconds, and concurrent reads of
  one key share one request, instead of every read waiting out the network timeout.
- **The console.** A CSV download whose client stops reading gives up after 60 seconds without
  progress; the audit CSV export is streamed in pages, byte for byte the same file; audit
  retention deletes 50,000 rows at a time, each chunk recorded with its own `audit.pruned` event
  (a reader of the audit trail sees several such events where there was one); a role losing
  entitlements ends its holders' assignments in one statement, with the same removals, tasks,
  events and exclusions.
- **Other fixes**, with nothing to do: the MySQL binary log decodes `UNSIGNED` keys as unsigned
  (updates to rows with large keys were missed); a syncrepl refresh the server asks for is read
  in pages, not buffered whole; MySQL and SQL Server re-read changed keys up to 100 at a time; the
  run loop yields between the pages of its long sweeps and prunes.
- **Helm.** Chart 0.9.4 changes nothing in chart 0.9.3 but its version and `appVersion`. No new
  values.
- **Builds.** The RHEL 8 package build starts from a clean Rust toolchain, as the Rocky Linux 9
  builds have since 0.9.1.
- **Files.** The example custom-functions module is byte for byte 0.9.2's (`66671f41…`).
- **Known limitations:** a full sync does not read the target (entries missing from it are
  written back by a change to them, a drift check that reverts missing entries, or `syncd push`);
  DirSync does not notice the entries of a container moved out of its base until its next full
  read; SQL watermark reads (`mode: delta`) can miss a row committed late with an earlier value;
  `lookup()` in expressions still looks its map up per call.

**Rolling back** to 0.9.3 restores nothing: see
[Rolling back 0.9.4 to 0.9.3](#rolling-back-094-to-093). **From 0.9.2 or earlier**, upgrade
straight to 0.9.4 or 0.10.0: the sections below apply as well, from the release you run.

### Upgrading from 0.9.2 to 0.9.3

Upgrade as usual: replace the binaries and restart (`syncdctl upgrade`, `apt` or `dnf` with the
downloaded files, or `helm upgrade` with chart 0.9.3), once the host has the Kerberos library
(below). 0.9.3 is a security update, keeps the thresholds' window across a restart, and adds a
correlation rebuild, a bulk discard of dead letters and Windows authentication for SQL Server.
Its notes are `docs/releases/0.9.3.md` ("Upgrading from 0.9.2").

- **A new system library.** The engine now links the system's Kerberos library
  (`libgssapi_krb5.so.2`), present on nearly every host, whether or not a connector uses
  Kerberos. The `.deb` depends on `libgssapi-krb5-2` and the `.rpm` on `krb5-libs`, so the
  package manager installs it; the container image carries it. **On a host installed from the
  bundle**, install it before the upgrade (`sudo apt-get install libgssapi-krb5-2`, or
  `sudo dnf install krb5-libs`): `syncdctl upgrade` (and the bundle's `install.sh`) refuses a host
  that lacks it and names the package, before it stops anything. The FIPS bundle needs it too.
- **Formats are unchanged.** The store's format stays 2 and holds no new feature, and the
  console's database schema stays 62 (no migration). The configuration is unchanged; it gains two
  optional settings of a database connection, `auth` and `keytab`
  ([Configuration](configuration.md#database-connections-postgres-mysql-sql_server)). The
  control API gains `RebuildView` (`configure` tier) and two fields of
  `DiscardDeadLetterRequest` (`all`, `error_contains`); an older client works as before. The
  engine keeps new settings in its store, which 0.9.2 ignores: `threshold_window`, and while a
  view is rebuilt, `rebuild_view/<view>`, `rebuilding/<view>`, `rebuild_ids_recorded/<view>` and
  `rebuild_hold/<publication>`.
- **A mass change streamed across a restart is judged whole.** Each commit that counts a delete,
  a modification or an add into a publication's thresholds stores the counts; the next start
  carries on with them if they changed less than an hour before, and logs `thresholds: carrying
  on with the last run's window` with each publication's counts. Not carried on: a window older
  than an hour, one after an HA takeover (the other engine's counts are dropped), and an
  approval: what was approved went through, but what the same change still brings after a
  restart is held again and needs `syncd approve` again. `syncd run --once` starts its own count.
  See [Change safety](change-safety.md). The first start of 0.9.3 finds no stored window, so it
  counts from zero, as before.
- **Security.** `p521` 0.14.0, which the SSH library behind the `dsml` connector's SFTP uses,
  could leak private keys through its digest and prehash signing APIs (RUSTSEC-2026-0662);
  0.9.3 ships 0.14.1. See [Security](security.md#supply-chain).
- **New, with nothing to do until used:** `syncd correlation rebuild --view <view>` (the
  console's **Rebuild view**), which forgets how a view correlated its records and correlates
  every record again under the rules as they are; `syncd discard --all` (the console's
  **Discard all**), which removes dead letters in bulk; and
  [Windows authentication for SQL Server](#sql-server-with-windows-authentication-kerberos)
  (`auth: kerberos`), which an engine in FIPS mode refuses.
- **Helm.** Chart 0.9.3 changes nothing in chart 0.9.2 but its version and `appVersion`. No new
  values; the engine image now carries the Kerberos library. A keytab comes in through
  [Extra volumes](#extra-volumes).
- **Building from source** needs the Kerberos headers (`libkrb5-dev` on Debian and Ubuntu,
  `krb5-devel` on RHEL); `scripts/package.sh` says when they are missing. The release builds
  take 70 to 75 minutes each instead of up to 117.
- **Files.** The example custom-functions module is byte for byte 0.9.2's (`66671f41…`).
- **Known limitations:** 0.9.2's still apply, except that threshold windows are no longer kept in
  memory only.

**Rolling back** to 0.9.2 needs a configuration without `auth` and `keytab`: see
[Rolling back 0.9.3 to 0.9.2](#rolling-back-093-to-092). **From 0.9.1 or earlier**, upgrade
straight to 0.9.3 or later: everything in
[Upgrading from 0.9.1 to 0.9.2](#upgrading-from-091-to-092) applies, and this section on top.

### Upgrading from 0.9.1 to 0.9.2

Upgrade as usual: replace the binaries and restart (`syncdctl upgrade`, `apt` or `dnf` with the
downloaded files, or `helm upgrade` with chart 0.9.2), after checking the configuration with the
0.9.2 binary (below). 0.9.2 puts right a target that lost its data, sets attribute precedence
per attribute in the console's view editor, and brings the fixes of a review of the whole engine.
Its notes are `docs/releases/0.9.2.md` ("Upgrading from 0.9.1").

- **Formats are unchanged.** The store's format stays 2 and holds no new feature, and the
  console's database schema stays 62 (no migration). The control API only gains fields and a run
  kind (`push`). The engine keeps a new setting in its store, which 0.9.1 ignores:
  `push_owed/<publication>/<entity id>`, for each whole-entry write a failed push still owes.
- **Check the configuration with the 0.9.2 binary's `syncd validate` first.** Two things it
  accepted are refused, and the engine does not start on a configuration it refuses:
    - **Names may not be empty or hold `/` or NUL**: connectors, views, publications and
      computed groups. They name the store's keys, where `/` separates parts, so two names could
      share a key (publication `hr` with group `x/admins`, and publication `hr/x` with group
      `admins`). Rename them before upgrading. To the engine a renamed publication is a new one,
      with nothing exported yet: adopt its entries ([`adopt`](configuration.md#adopting-existing-entries-adopt))
      so they are not added a second time.
    - **An Active Directory publication that sets passwords** (`passwords.initial`, a password
      sync) refuses a plain-LDAP URL, failover URLs included, unless it uses `starttls`. The
      writer already refused passwords over plain LDAP, but it judged by the first URL, so after
      a failover to a plain-LDAP server it sent them.
- **A target that lost its data is put right.** A write that meets an entry missing from the
  target (a modify, a rename, an enable or disable) adds it again; a leaver's entry deleted by
  hand is not added back. A missing parent that the publication does not create is named, with
  how to have syncd create it, instead of a bare `rc=32`. The new `syncd push` writes a
  publication's entries to its target again, in full (the console's **Push** on a publication's
  row of an engine's page, or **Push all** in its Run card, for operators, audited as
  `engine.run` with kind `push`). See the [Operator guide](operator-guide.md).
- **Behaviour that changes on its own:**
    - A Debezium delete whose row has no anchor is answered with an error instead of "skipped":
      the sink retries it, or stops, instead of moving past a delete that is then lost. Give the
      table a replica identity (or supplemental logging) that carries the anchor.
    - A REST source read with page numbers ends without deleting anything when records moved
      between its pages (the total changed, a record came back on two pages, or fewer came than
      the first total said). The next read takes them.
    - The SQL target writes binary columns as bytes, and refuses a value that is not text for a
      text column; before, both were written with invalid bytes replaced. On SQL Server each
      parameter is cast to its column's type.
    - SCIM and Entra ID take over an existing account on a user name or UPN collision only when
      its key is empty or syncd's; the others fail as a naming collision (a dead letter), where
      0.9.1 took the account over whatever identity it belonged to.
    - Entity history shows only the entries of the view the caller names, masked as that view
      masks.
    - A long pass (a push, a reconciliation, a full sync, a drift check) stops at its next page
      once an engine of an HA pair has lost the lease, and a full sync asked for by command and
      cut short is resumed at the next start.
- **The example custom-functions module's bytes follow the workspace version, and changed**: its
  SHA-256 is `66671f41…` (0.9.1's was `732b8651…`). A package file of your own that pins the
  example module needs the new value.
- **Helm.** Chart 0.9.2 changes nothing in chart 0.9.1 but its version and `appVersion`. No new
  values.
- **Known limitations:** a full sync does not read the target; threshold windows are kept in
  memory, so a mass change streamed across a restart is judged in two parts (fixed in 0.9.3);
  DirSync does not notice the entries of a container moved out of its base until its next full
  read; SQL watermark reads (`mode: delta`) can miss a row committed late with an earlier value.

**Rolling back** to 0.9.1 restores nothing: see
[Rolling back 0.9.2 to 0.9.1](#rolling-back-092-to-091). **From 0.9.0 or earlier**, upgrade
straight to 0.9.2 or later: everything in
[Upgrading from 0.9.0 to 0.9.1](#upgrading-from-090-to-091) applies, and this section on top.

### Upgrading from 0.9.0 to 0.9.1

Upgrade as usual: replace the binaries and restart (`syncdctl upgrade`, `apt` or `dnf` with the
downloaded files, or `helm upgrade` with chart 0.9.1). 0.9.1 fixes faults of the
[master user record](master-user-record.md); an installation that uses no `resolve` and no
identity ledger sees only the changes to a restart with an edited file, to `syncd validate` and
to `syncd status` below. Its notes are `docs/releases/0.9.1.md` ("Upgrading from 0.9.0").

- **Formats are unchanged.** The store's format stays 2 and holds no new feature, the
  console's database schema stays 62 (no migration), and the configuration's `version` stays
  `1` with no new setting. The console compiles against the new engine API and shows nothing
  new. The engine keeps three new settings in its store, which 0.9.0 ignores:
  `resolve_spec/<source>` (the `resolve` a source's staged records were last looked through
  with), `last_full_read_mode/<source>` and `config_computed`.
- **The first start looks through the staged records of every source with a `resolve`.** The
  store has no record yet of a look made with the current `resolve`, so each such source is
  looked through once, about 500 records a turn of the loop between its other work, and the
  registry is asked about the records that have no answer for their current values. On an
  engine where everything was asked already it makes no call. Where records were never asked
  about (a `resolve` added to sources loaded from a stream or by delta reads, which 0.9.0
  never asks about), expect **one call per such record**: check the registry can take it, as
  for a first load (see [Sizing the registry](master-user-record.md#sizing-the-registry)).
- **Rehearse that start before production**, with
  [`syncd dry-run existing`](master-user-record.md#the-rehearsal-for-sources-already-loaded),
  new in 0.9.1. It goes through the start on a copy of the store and changes nothing: the
  records the registry will be asked about, its answers, the entities that merge, and what
  each publication will then add, modify and remove, beside its thresholds. It has to be made
  by the 0.9.1 binary, and the running engine is 0.9.0, so use the **offline form** (no
  `--engine`, no file: the configuration the engine runs), one of two ways:
    - **with the engine stopped for the upgrade**, before the first 0.9.1 start: run
      `syncd dry-run existing --no-registry` with the 0.9.1 binary and the engine's
      configuration, as the engine's user, for the number of calls; then the same without
      `--no-registry`. The store's files are read, none is written;
    - **without a stop**: restore a backup on another host (`syncd restore`), install 0.9.1
      there and run the same against the restored store. That host needs to reach the
      registry, and no source or target.
- **Where the rehearsal fits in an upgrade.** `syncdctl upgrade` and the packages stop the
  engine, replace the programs and start the new engine in one go, with no pause for a
  rehearsal. So for the first way, make the rehearsal before the upgrade, with the 0.9.1
  `syncd` run from the unpacked bundle while the engine is stopped (the source repository's
  install guide, "Rehearsing an upgrade's first start"):

    ```sh
    # 1. Unpack the new release where the engine's account can read it. Nothing is installed.
    sudo install -d -m 0755 /opt/syncd-rehearsal
    sudo tar -xzf syncd-0.9.1-linux-x86_64.tar.gz -C /opt/syncd-rehearsal --no-same-owner

    # 2. Stop the engine: the rehearsal refuses while one runs on the store.
    sudo systemctl stop syncd

    # 3. Rehearse as the engine's account, with its environment file. First the number of
    #    calls (--no-registry), then the same without it.
    sudo systemd-run --wait --pipe --collect \
      -p User=syncd -p Group=syncd -p EnvironmentFile=-/etc/syncd/engine.env \
      /opt/syncd-rehearsal/syncd-0.9.1-linux-x86_64/bin/syncd \
      -c /etc/syncd/engine/engine.yaml --data-dir /var/lib/syncd/engine \
      dry-run existing --no-registry

    # 4. Start the installed release again, or go on to the upgrade.
    sudo systemctl start syncd          # or: sudo syncdctl upgrade syncd-0.9.1-linux-x86_64.tar.gz
    sudo rm -rf /opt/syncd-rehearsal
    ```

    The engine is down for as long as the rehearsal takes, and catches up from its checkpoints
    afterwards. On a package install the same works: the bundle is only unpacked for its
    `bin/syncd`. The offline rehearsal itself is covered by the release's tests; this wrapper
    around it (the bundle unpacked beside an installation, `systemd-run` as the engine's
    account) was not tried against a packaged install.
- **The registry gets the calls twice**: the rehearsal's and the real start's.
- **Entities may merge at that start.** Where two entities hold one identifier (each with one
  source's records), the record that got it second joins the other entity and its own is
  deleted. A publication's deletion threshold holds many such deletes for approval
  (`syncd held`, `syncd approve`): the rehearsal says how many beside each threshold.
- **The first start records what the configuration computes, and recomputes nothing.** The
  engine now keeps a digest of what its configuration computes in the store, to find a file
  edited while it was stopped. The store has none yet, so the first start only records it: no
  full sync, whatever the file says. **If you edit `engine.yaml` in the same restart as the
  upgrade, run `syncd full-sync` afterwards.** The same holds for every later upgrade.
- **A later restart with an edited file may run a full sync.** From the second start on, a
  file that computes differently from the one the engine last ran with is recomputed at the
  start, before the sources start: allow for it where a restart was used to load a new file.
  How long one takes, how to watch it and what starts none are in
  [Start, stop and status](operator-guide.md#start-stop-and-status) and
  [Changing the configuration](configuration.md#changing-the-configuration). An engine of an
  HA pair, and one run only by single passes, start none: publish the configuration or run
  `syncd full-sync`.
- **`syncd validate` refuses more.** A `resolve` whose arguments are all `null`, and one whose
  argument reads the attribute a resolver's answer is given as, no longer load. Check the
  configuration with the 0.9.1 binary's `syncd validate` before the upgrade: the engine does
  not start on a configuration it refuses.
- **`syncd validate` warns about more, and refuses nothing more for it**: an argument that
  reads an attribute an LDAP object does not list in `attributes`, a `refresh_after` shorter
  than `1h`, an `unknown_alert_after` shorter than `retry_unknown_after`, a `bulk.batch_size`
  above 2,000, a source with `project: true` that joins on an attribute it has no flow for,
  and sources that join only on the registry's identifier in a view with no `identity`
  ledger. The engine logs the same warnings at every start, and an applied configuration's
  answer lists them. See [The registry's resolver](master-user-record.md#the-registrys-resolver).
- **An identity ledger holds an entity where it took a record off it.** With
  `identity.fingerprint`, a joined record that came to bring another live identity's key with
  another fingerprint left its entity and waited as `reused`. It now stays, and its entity is
  held (`syncd quarantine`, `SyncdQuarantined`) instead of counted under
  `syncd_unmatched_by_reason{reason="reused"}`. See
  [Keys are never reused](master-user-record.md#keys-are-never-reused).
- **A registry's answers are trimmed.** `M1   ` (a `char(n)` column) is `M1` from now on, and
  an empty string is "unknown". An answer stored padded before stays as it is until its record
  is asked about again: when its arguments change, or after the resolver's `refresh_after`.
  Set `refresh_after` for a while if the registry answers from a `char` column.
- **Thresholds count a load's answers together**, and **an approval covers the answers still
  on their way.** The adds, modifications and deletes the answers bring count as one change
  while records are being asked about, ten minutes at most; a load whose every commit of
  answers stayed under a threshold may now cross it, and wait for `syncd approve`. An approval
  given meanwhile also lets through what those answers bring, for ten minutes at most. With no
  record being asked about and the sources quiescent, it releases what is held, as before. See
  [Approving](change-safety.md#approving).
- **An entry may stay longer.** An entity that leaves its publication's `filter` keeps its
  entry while the registry is asked about one of its records, also while the registry is
  down. That includes a leaver the filter takes out.
- **Records with nothing to ask are no longer asked about.** A record every argument of whose
  `resolve` is NULL was asked about with nothing, answered unknown, and asked again every
  `retry_unknown_after`. From 0.9.1 no call is made for it. At the first start the answers of
  none kept for such records are counted as "nothing to ask" per source, no longer as unknown:
  `syncd_resolver_unknown` and `syncd_resolver_unknown_ageing` drop by that many, and the
  registry sees fewer calls. The records join as they did.
- **A single slow call is not a record error.** A single call that timed out while others
  were answered is asked about again after 1 second, doubling to 5 minutes, and counted apart
  (`syncd_resolver_slow_calls_total`); `syncd_resolver_request_errors_total` no longer counts
  it.
- **A scheduled scrape that was a stream reads at the start.** An object with `schedule` whose
  last full read was made as `mode: stream` or `delta` reads in full at the start, then at its
  scheduled times. This holds at the first start after the upgrade too, for a scheduled scrape
  whose source still has a committed position from when it streamed: one full read, once.
- **`syncd status` changes.** Lines per source under `resolvers:`, which are there from the
  start; `scheduled` and `next read at` for a scheduled scrape that waits for its time;
  `streaming` at once for a resumed SQL Server change data capture, MySQL binary log or
  OpenLDAP syncrepl stream with nothing to read. A script that reads the status text may need
  the new lines. See [Health checks](operator-guide.md#health-checks).
- **Load the new alert rules.** `syncd-alerts.yaml` gains one, `SyncdRegistryHeldNotAsked` (39
  rules): install the rules file of the release (`share/monitoring/syncd-alerts.yaml`, or the
  Helm chart's, which is the same file). See [Alert rules](operator-guide.md#alert-rules).
- **API clients.** Additions only on the engine's control API: three RPCs (`ResolverAsk`,
  `ExplainRecord`, `ExistingDryRun`) and status fields (see
  [API reference](api-reference.md#engine-control-api-grpc)). The console's REST API is
  unchanged: it does not expose them.
- **Tuning a resolver through the console no longer starts a full sync**: `concurrency`,
  `timeout_secs`, `bulk`, `retry_unknown_after`, `refresh_after` and `unknown_alert_after`.
- **Helm.** Chart 0.9.1 changes nothing in chart 0.9.0 but its version, its `appVersion` and
  the alert rules file. No new values. The engine pod's first start does the look described
  above. The chart replaces the pod in one step, so for the rehearsal the second way applies
  (a backup restored where the 0.9.1 `syncd` can run against it and reach the registry).
- **Files.** The example custom-functions module is byte for byte 0.9.0's (`732b8651…`).
- **Known limitations:** 0.9.0's still apply where 0.9.1 does not fix them; 0.9.1's are in
  [Master user record](master-user-record.md#known-limitations).

**Rolling back** to 0.9.0 needs nothing: see
[Rolling back 0.9.1 to 0.9.0](#rolling-back-091-to-090). **From 0.8.1 or earlier**, upgrade
straight to 0.9.1: everything in
[Upgrading from 0.8.1 to 0.9.0](#upgrading-from-081-to-090) applies, and this section on top.

### Upgrading from 0.8.1 to 0.9.0

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf` (with the downloaded files: the
repositories are not published), or `helm upgrade` with chart 0.9.0. 0.9.0 adds the
[master user record](master-user-record.md); every new setting is optional, and a configuration
without them runs as before. Its notes are `docs/releases/0.9.0.md`.

**On Kubernetes**, upgrade from chart 0.8.1 to chart 0.9.0: the templates and values are the
same, and the chart's alert rules gain the eight below (with
`engine.metrics.prometheusRule.enabled` they are rendered for you). Set `image.engine.tag` and
`image.console.tag` to `0.9.0-fips` for the [FIPS images](#fips-images). The chart takes no
backup: dump the console's database first.

- **The console's database: schema 60 to 62.** Two migrations, applied when the console starts:
    - `0061_scim_external_id`: a column `gov_settings.external_id_attribute` (one row, with a
      constant default), a nullable column `gov_identity.external_id`, a partial index on it and
      a trigger. Nothing is rewritten. Adding the column takes a brief exclusive lock on
      `gov_identity`; building the index reads the table once and blocks writes to it meanwhile.
      Setting **SCIM externalId** in the governance settings later fills the column for every
      person in one statement.
    - `0062_escalation`: new tables only (proposals, CSV uploads, dismissals, escalation routes,
      tickets and their scan positions).

  Both run on PostgreSQL 13, still the oldest version supported. A rollback to 0.8.1 restores
  the database backup taken before the upgrade (see
  [Rolling back 0.9.0 to 0.8.1](#rolling-back-090-to-081)).
- **The store's format stays 2.** 0.9.0 adds data beside what is there: the column families
  `resolver_answers`, `resolver_waiting`, `unjoined_reasons/<view>`, `identity/<view>` (the
  ledger) and `identity_feed`; settings in `meta` (`identity_descriptor/<view>`,
  `identity_feed_last` and the hash keys' identifiers); and an optional section at the end of a
  staged record, the instants its values changed, written only for the attributes of a view
  whose `precedence.survivorship` uses `most_recent`. **0.8.1 cannot read a record carrying that
  section**: once a view has used `most_recent`, 0.8.1 cannot run on the store. The store
  records this the first time it writes such a record (the meta key `feature/record-stamps`),
  and keeps the record even once the records change: `syncd store-format --features` lists
  `record-stamps`, `syncd store-format --supported --features` what a release reads (0.8.1 and
  older list nothing), and `syncdctl rollback --keep-data` compares the two (see
  [Rolling back 0.9.0 to 0.8.1](#rolling-back-090-to-081)).
- **The configuration's `version: 1` does not change.** New, all optional: a SQL Server
  connector's `resolvers` (with `bulk` and `refresh_after`) and an object's `resolve`; a view's
  `must_agree` and `identity`; a view source's `require` and `duplicates`;
  `precedence.survivorship`; `correlation.four_eyes`, `require_reason`,
  `proposals_expire_after` and `person`; the top-level `hash_keys`; a publication's
  `adopt.key`. See [Configuration](configuration.md) and [Master user record](master-user-record.md).
- **What an operator must do to use them:**
    - **`correlation.four_eyes` needs `engine.config_signing_keys`**: the engine checks the
      console's signature on every approval, and validation refuses `four_eyes` without the key.
      Trust the console's key first ([Signed configurations](security.md#signed-configurations);
      `sudo syncdctl api-access signing-key` on a package host).
    - `identity.fingerprint_key` and each of `hash_keys` are secret references (a file, an
      environment variable, Vault, AWS Secrets Manager or Azure Key Vault) to keys of at least 32
      bytes; an inline value does not parse, and a short or missing key stops the engine's start.
      Keep them out of `/etc/syncd`, which `syncdctl backup` archives, and keep a copy apart from
      the backups: without the key the hashes cannot be checked again.
    - **Load the new alert rules**: `syncd-alerts.yaml` gains eight (`SyncdResolverFailing`,
      `SyncdResolverNoRecentSuccess`, `SyncdResolverWaitingAgeing`,
      `SyncdResolverUnknownAgeing`, `SyncdUnmatchedConflict`, `SyncdEscalationAgeing`,
      `SyncdIdentityKeyReused`, `SyncdSourceDuplicates`); the packaging copy and the Helm chart's
      are the same file. See [Operator guide](operator-guide.md#alert-rules).
- **The console and the engine must both be 0.9.0 for correlation decisions.** The console asks
  the engine for its `correlation-decisions-v1` capability and, without it, refuses (409, "needs
  an engine of 0.9.0 or later") dry runs, proposals, approvals, CSVs of decisions, reasons,
  splits and bulk actions other than `join`: a 0.8.1 engine would ignore what it does not know
  and apply them. Upgrade the console and its engines together, as always.
- **Behaviour changes:**
    - the console maps an engine's `FAILED_PRECONDITION` to `409`, not `503`; no 0.8.1 endpoint
      relied on `503` for it;
    - more `503` "busy" answers: a database deadlock or serialization failure (they were `500`);
      a mismatch CSV export while four run; deleting an escalation route whose tickets a pass
      holds for more than 5 s; a CSV check that cannot look its identity keys up within 2
      minutes; a first-load dry run that has not answered within 540 s. The engine answers busy
      to a second drift report while one runs, and to a mismatch page while two are being read;
    - `ResolverStatus.in_flight` counts requests, one per attribute a record waits on;
    - a record projected by hand is pinned to its entity, as a record joined by hand already
      was;
    - **correlation wakes fewer records, for every installation**: a record waiting to join now
      waits under the combinations of its join rule's values, and one tried before with nothing
      changed for it is not correlated again (2,000 hires against 4,000 waiting records of the
      same kind: 259 s before, 0.47 s now). A record waiting under a join key that more than 256
      waiting records share is not woken when an entity gains that key; it is tried again at the
      next full read of its source. A full read retries waiting records only when what their
      rules would find has changed (always for a `require` hold), a page at a time.
- **API clients:** the changes are additions: 23 operations on the console's REST API (310 to
  333) and 11 RPCs on the engine's control API (see [API reference](api-reference.md)), apart
  from the `409` and `503` answers above.
- **New environment variables**, all optional: the console's retention, in days, 0 keeping for
  ever, `CONSOLE_ESCALATION_KEEP_RESOLVED_DAYS` (180), `CONSOLE_CORRELATION_CSV_KEEP_DAYS` (30)
  and `CONSOLE_CORRELATION_DISMISSAL_GRACE_DAYS` (7), and `CONSOLE_ESCALATION_PASS_SECONDS`
  (300), an escalation pass's time budget; the engine's first-load dry run, `SYNCD_DRY_RUN_DIR`
  (the data directory), `SYNCD_DRY_RUN_MAX_RECORDS` (2,000,000), `SYNCD_DRY_RUN_MIN_FREE_MB`
  (1,024) and `SYNCD_DRY_RUN_REGISTRY_CONNECTIONS` (half the resolver's `concurrency`). See
  [Configuration](configuration.md#console-settings).
- **Resolver arguments may use `lookup()`**, with the tables of the views that read the
  object (a table two of them have differently is refused; one none has is a warning). In
  builds of 0.9.0 from before commit `e756b12`, `lookup()` there always gave its default: a
  configuration that used it gets new arguments, and its records are asked about again.
- **Helm.** No new values.
- **Files.** The custom-functions example module's bytes follow the release's version: 0.9.0
  pins `732b8651…` (0.8.1 and 0.8.0 pinned `66671f41…`), so a package file of your own that pins
  the example module needs the new SHA-256.
- **Known limitations:** 0.8.1's still apply; 0.9.0's are in
  [Master user record](master-user-record.md#known-limitations).

**From 0.8.0**, upgrade straight to 0.9.0: everything in
[Upgrading from 0.8.0 to 0.8.1](#upgrading-from-080-to-081) applies, and this section on top;
the schema then goes from 58 to 62. **From 0.7.1 or earlier**, read the sections below as well.

### Upgrading from 0.8.0 to 0.8.1

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf` (with the downloaded files: the
repositories are not published), or `helm upgrade` with chart 0.8.1. 0.8.1 fixes lock-ups and
slowdowns under load that a sweep of the engine, the console server and the console's pages found
at the scale governance is sold for. 0.8.0 could stop answering on a large estate: the governance
pages did not load, Save on an engine's configuration spun without end, and the console and
PostgreSQL used most of the CPU. Its notes are `docs/releases/0.8.1.md`.

**On Kubernetes**, upgrade from chart 0.8.0 to chart 0.8.1: the templates and values are the
same, and the image tags follow the chart's `appVersion` (`0.8.1-fips` for the
[FIPS images](#fips-images)). The chart takes no backup: dump the console's database first.

- **The console's database: schema 58 to 60.** Two migrations add indexes only: on
  `gov_identity (entity_id)`, and on the owner workgroup of systems, entitlements, roles and
  policies. A rollback to 0.8.0 restores the database backup taken before the upgrade (see
  [Rolling back 0.8.1 to 0.8.0](#rolling-back-081-to-080)).
- **The store's format (2) and the configuration do not change.**
- **If 0.8.0 is stuck on its first projection pass**, 0.8.1 replaces that pass; nothing needs
  undoing. If you set `enable_nestloop = off` on the console's database to get past it, reset it:
  `ALTER DATABASE <console db> RESET enable_nestloop`.
- **Nothing in the console waits without end.** It waits a bounded time, then answers `503`
  "busy", to try again: at most 10 s for the audit log's lock (every audited change takes it
  until it commits; its events are now written last, just before the commit), at most 10 s for
  the row of a person (termination, reinstatement, password actions) or of an engine (removal,
  rename; the `syncd-console admin rename-engine` command retries for 30 s), and at most 15 s for
  a database connection. Transactions left idle end after 10 minutes. API clients should retry a
  `503`.
- **Saving an engine's configuration starts a full sync only when the rules compute something
  different.** A change to comments or the schedule, the `api` or `passwords` sections, deletion
  thresholds, source connections or the secrets of target connections no longer needs one. A full
  sync that was already pending stays pending, and resumes from where it was.
- **The engine answers the console during long operations.** A full sync or a reconciliation
  takes saving a configuration, applying grants and inventory reads between its pages; it used to
  refuse them as busy after 10 s. Other commands (a reconciliation, an approval) wait for it as
  before.
- **Sources that stop answering fail.** PostgreSQL, MySQL, SQL Server and MongoDB reads fail when
  no row arrives for 10 minutes, and SQL sources wait at most 60 s for a lock. The first export
  after a start waits at most 30 minutes for the sources it has read before, then exports with a
  warning.
- **The status is published once a second at most** (every 15 s when idle): `syncd status` and
  the metrics taken from it (held changes, groups, unmatched records and the like) can be up to a
  second late. At most two explorer searches run at once.
- **HA with a PostgreSQL lease**: the lease's calls have statement and lock timeouts, a failed
  renewal is retried after 1 s, and an engine that takes the lease back with nobody having held
  it in between resumes without a takeover.
- **The console's HTTPS listener offers HTTP/2** as well as HTTP/1.1; the nginx example
  (`deploy/packaging/nginx/syncd.conf`) now listens with `listen 443 ssl http2;` (from nginx
  1.25.1, `listen 443 ssl;` with `http2 on;`), so that a few tabs' live status streams no longer
  take all of a browser's connections.
- **The pages**: a page's reads time out after 60 s (publishing, inventory runs, imports and other
  long actions keep 10 minutes), and leaving a page cancels them; the live status stream closes
  while its tab is hidden; a save that runs past 2 minutes says the version may already be saved;
  timeouts and busy answers are not retried. The **Users** page shows 200 accounts at a time and
  searches them ([The Users page](admin-guide.md#the-users-page-users)); the people holding an
  entitlement or a role show 200 at a time; deciding a large selection of approvals can be
  stopped.
- **Fixed**: ServiceNow's done states (the ticket-system form no longer overrides a table's own
  done states unless they are set, so a task closed as skipped no longer completes its
  fulfilment task), accounts inventoried before their people were known, and a system read long
  ago shown as "never read".
- **API clients:** `GET /api/v1/users` takes `limit` (1 to 1,000), `after`, `q` and `scope` and
  pages by username (without them it returns every account, as before);
  `GET /api/v1/governance/inventory-runs?last=true` returns each system's newest finished run;
  and the `503` answers above. Nothing else changes.
- **Helm.** No new values. **Files.** Nothing new on the host.
- **Known limitations:** 0.8.0's still apply. Adopting everything still runs in one
  transaction, an access search with no filter is unbounded, a policy scan holds its inputs in
  memory, mail opens a connection per message (password-reset mail waits behind campaign mail),
  and the engine reads inventory on its run loop. The load test ran a stand-in engine with
  100,000 people; most engine fixes are covered by their own tests rather than by it.

**From 0.7.1**, upgrade straight to 0.8.1: everything in
[Upgrading from 0.7.1 to 0.8.0](#upgrading-from-071-to-080) applies, and this section on top;
the schema then goes from 52 to 60.

### Upgrading from 0.7.1 to 0.8.0

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf` (with the downloaded files: the
repositories are not published), or `helm upgrade` with chart 0.8.0. 0.8.0 brings the fixes of
a review of the governance layer, about 130 defects, with some behaviour changed on purpose,
and reworks the governance pages. Its notes are `docs/releases/0.8.0.md` and
`docs/releases/0.7.2.md` in the source repository: 0.7.2 was never tagged or published, and
its changes are in 0.8.0. Read [Governance](governance.md) for what changes there.

**On Kubernetes**, upgrade from chart 0.7.1 to chart 0.8.0: the templates and values are the
same, and the image tags follow the chart's `appVersion` (set `image.engine.tag` and
`image.console.tag` to `0.8.0-fips` for the [FIPS images](#fips-images)). The chart takes no
backup: dump the console's database first.

- **The console's database: schema 52 to 58.** The console applies migrations 53 to 58 when it
  first starts. They are safe on a populated database, and some also correct data left by the
  defects 0.8.0 fixes: revoke assignments the engine carried out are ended; open fulfilment
  tasks assigned to the person they are about move to the governance administrators;
  violations of disabled policies are closed; access removed from one holder of a role is
  recorded as excluded for that holder; people already left without an enabled identity
  source are marked, with one task. A rollback to 0.7.1 restores the database backup taken
  before the upgrade, and what was done in the console since is lost (see
  [Rolling back 0.8.0 to 0.7.1](#rolling-back-080-to-071)).
- **The store's format stays 2**, and the configuration does not change: nothing is added,
  renamed or removed.
- **The engine changes in one way:** it answers every removal of a grant, with `failed` and
  what stays in the target when it cannot carry one out. Upgrade the console and the engines
  together, as always; while an engine is still at 0.7.1, the console marks a removal it
  leaves unanswered `failed`, with the reason.
- **Behaviour changes** in governance, each described in [Governance](governance.md):
    - removing an engine that governance has records for is refused (409) unless forced with
      its name typed out ([Removing an engine](governance.md#removing-an-engine));
    - an emergency termination is ended only by **Reinstate**, ends the person's console
      sessions, moves their tasks and reaches every publication of their engine; sign-in and
      API tokens are still revoked at the identity provider or directory, and the connected
      products' offboarding still starts when the person leaves
      ([Emergency termination](governance.md#emergency-termination));
    - the administrator who submitted a request on someone's behalf never approves it, and an
      approval for someone who has gone, after the end date, or that a blocking policy now
      refuses fails the item ([Access requests](governance.md#access-requests));
    - the preventive policy check counts what other requests ask for and what is assigned but
      has not started, and runs again at the last approval; disabling a policy closes its
      violations ([Policies](governance.md#policies));
    - access taken from one holder of a role is not given back by its next version; a version
      that would make holders violate a blocking policy is refused; a role's rule skips a
      person a blocking policy would refuse, with a task ([Roles](governance.md#roles));
    - an identity source that changes, is disabled or is deleted leaves its people marked
      unsourced, to relink or mark gone
      ([When an identity source changes](governance.md#when-an-identity-source-changes));
    - a governance administrator on two scopes needs the person and the system in the same
      scope; a scoped one cannot add a portal that reports changes (403)
      ([Delegated administration](governance.md#delegated-administration));
    - a `governance:request` token must name its ticket (400), and only the portal's token may
      say `source: "dsp"` ([Service-desk integration](service-desk.md));
    - ServiceNow's done and not-done states depend on the table, and a ticket closed without
      the work done no longer completes its task; a ticket system or connected product whose
      address changes needs its credentials again
      ([Ticket systems](governance.md#ticket-systems));
    - a revocation on a manual system whose removal task was done, but which a later import
      still lists, fails with a task instead of holding up the sign-off
      ([Access certifications](governance.md#access-certifications)).
- **API clients:** the changes are additions (new routes and fields; see the
  [API reference](api-reference.md#governance)), apart from the answers above and four from
  0.8.0's pages: a proposed role version that changes nothing is refused (409); role mining
  asked to group by an attribute nobody has answers 400 and names the attributes people have;
  the dashboard of a governance administrator on a scope counts that scope only; an empty
  status attribute in the identity source is accepted, and means that everyone in the view is
  active.
- **The pages:** one section navigation for `/governance` and `/my`, one set of status words
  and colours, a setup checklist on the Overview, a page per person, an entitlement's workflow
  and limits in the Catalog, workflow approvers chosen from a list, and four settings that
  needed the API (see [Getting around](governance.md#getting-around)). The header names the
  account's roles in words, in an account menu.
- **Helm.** No new values.
- **Files.** Nothing new on the host. The custom-functions example module's bytes follow the
  release's version: 0.8.0 pins `66671f41…` again, as 0.7.0 did (0.7.1 pinned `732b8651…`), so
  a package file of your own that pins the example module needs that SHA-256.
- **Known limitations:** 0.7.1's still apply. An emergency termination does not start the
  connected products' offboarding; leaving does. A relink moves grants to the person's new
  entry, and the account links the inventory made by the old entry follow at the next
  inventory. The assignments list has no cursor and no state filter, and an entitlement's
  members stop at 10,000. See [Governance](governance.md#tested-and-not-yet).

**From 0.7.0**, upgrade straight to 0.8.0: everything in
[Upgrading from 0.7.0 to 0.7.1](#upgrading-from-070-to-071) applies, and this section on top.
**From 0.6.1 or 0.6.0**, read [Upgrading from 0.6.1 to 0.7.0](#upgrading-from-061-to-070) as
well: the schema then goes from 33 to 58.

### Upgrading from 0.7.0 to 0.7.1

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf` (with the downloaded files: the
repositories are not published), or `helm upgrade` with chart 0.7.1. 0.7.1 sets
[governance](governance.md) up against what the engine runs, and changes nothing in the engine,
its configuration or the console's database: a rollback to 0.7.0 loses nothing.

**On Kubernetes**, upgrade to chart 0.7.1 from the 0.7.0 chart of the tag, or from chart 0.6.0
with the 0.7.0 image tags: chart 0.7.1's templates and values are the same, so remove the
`image.engine.tag` and `image.console.tag` you set for 0.7.0 (or set them to `0.7.1`, or
`0.7.1-fips` for the [FIPS images](#fips-images)).

- **The console's database: schema 52, unchanged.** No migration runs.
- **The store's format stays 2**, and the configuration does not change: nothing is added,
  renamed or removed.
- **Governance settings** (`/governance/settings`) read the engine's running configuration: the
  identity source's view and attributes are picked from the engine's and explained, **Check and
  preview** checks them and shows five people as governance would keep them, **Add a system**
  picks the publication and reports its `grants`, and every field has help and examples. When
  the engine's configuration cannot be read, the fields take names as typed, as in 0.7.0.
- **Behaviour changes:** none for engines, configurations or API clients. Two API routes are new:
  `GET /api/v1/governance/engines/{id}/schema` and `POST /api/v1/governance/settings/check` (see
  the [Admin guide](admin-guide.md#governance-permissions)).
- **Fixed:** a running configuration the console could not read was reported by its first line
  only (`invalid config:`); the whole reason is given now.
- **Helm.** No new values.
- **Files.** Nothing new on the host. The custom-functions example module's bytes follow the
  release's version and changed: a package file of your own that pins the example module needs
  its new SHA-256 (`732b8651…`).
- **Dependencies:** `curve25519-dalek` 5.1.0 (RUSTSEC-2026-0620), used by the SSH connectors.
  syncd's builds do not select the affected AVX-512 backend, so 0.7.0 was not affected. See
  [Security, supply chain](security.md#supply-chain).
- **Known limitations:** 0.7.0's still apply.

**From 0.6.1 or 0.6.0**, upgrade straight to 0.7.1: everything in
[Upgrading from 0.6.1 to 0.7.0](#upgrading-from-061-to-070) applies, and this section on top.

### Upgrading from 0.6.1 to 0.7.0

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf` (with the downloaded files: the
repositories are not published). 0.7.0 adds identity governance (see [Governance](governance.md)),
SQL tables, REST services, JDBC databases and SDK connectors as targets, and password reset and
unlock. Nothing of it runs until it is set up, but the console's database schema changes, so a
rollback loses what was done in the console since the upgrade. The release build installed 0.6.1,
upgraded it to 0.7.0 and rolled it back, on the bundle, the `.deb`, the Rocky Linux 9 `.rpm`
(x86_64 and aarch64) and the RHEL 8 `.rpm`.

**On Kubernetes**, upgrade from chart 0.6.0 (0.6.1's was not published) to chart 0.7.1, which
runs 0.7.1 ([Upgrading from 0.7.0 to 0.7.1](#upgrading-from-070-to-071)). Chart 0.7.0 was not
published: for 0.7.0 itself, use the chart from the source repository at the tag `v0.7.0`, or
chart 0.6.0 with `image.engine.tag` and `image.console.tag` set to `0.7.0` (or `0.7.0-fips`),
which renders the same resources. The chart takes no backup: dump
the console's database first.

- **The console's database: schema 33 to 52.** The console applies migrations 34 to 52 when it
  first starts: the `gov_*` tables of governance, the tables of the integration API, roles,
  delegation, the IdentityIQ import and the connected products, and what the review before the
  release changed (fresh sign-ins, delivery by row, end dates, counters, indexes). A rollback to
  0.6.1 restores the database backup the upgrade took, and with it the governance records as
  they were: what was requested, approved, reviewed or assigned since is gone. 0.6.1's console
  refuses a database 0.7.0 migrated (`migration 34 was previously applied but is missing`) and
  changes nothing in it (see [Rolling back once governance is in use](#rolling-back-once-governance-is-in-use)).
- **The store's format stays 2.** Grants are kept in column families of their own
  (`grants/<publication>`, `granted/<publication>`, `grant_index`, `grant_changes`), created when
  first written, which 0.6.1 opens and leaves alone: after a rollback with the store kept, granted
  access is no longer enforced or reported, and holds again back on 0.7.0. The store also gets a
  **generation**, a random value written at its first start on 0.7.0 and again whenever the
  engine runs on a store that replaced its own (a restore, an HA takeover).
- **The configuration** gains, and nothing is renamed or removed:
    - `grants` on a publication (`memberships`, `inventory`), and the rule functions
      `grants(name)` and `granted(key)`, which only a publication's filter and attributes see;
    - `passwords.self_service.policy_dn`, and password reset and unlock through the
      `passwords.self_service` source;
    - publications to `postgres`, `mysql`, `sql_server` and `jdbc` connectors (`table`, with
      `key`, `external_id` and `account_state`; membership rows in `grants.memberships.table`),
      to `rest` connectors (the `rest` block on the publication), and the `external` connector
      type (a connector written with the [SDK](connector-sdk.md), over gRPC).

    0.6.1 refuses a configuration that uses any of them: before rolling back with the store kept,
    publish a configuration without them.
- **Licensing.** The governance features are in a new pack, **Governance** (`governance`): a
  configuration with `grants`, and the console's governance changes, need it. SQL tables as
  targets are in Enterprise Database, external connectors in Extensibility, REST targets in
  Cloud and SaaS. Without a license (the evaluation) every pack is enabled, as before, and
  nothing is locked during the grace period (see [syncd licensing](licensing.md#packs)).
- **Grants are sent again on their own after a store change.** When an engine reports a store
  generation other than the one the console recorded (a restore of its store, an HA takeover),
  the console queues every grant for that engine again (audited as
  `governance.delivery.redelivered`). The first generation an engine reports, after the
  upgrade, queues nothing. `syncd-console governance redeliver --engine <name>` still does the
  same by hand, for the console's database restored alone (see
  [Rolling back once governance is in use](#rolling-back-once-governance-is-in-use)).
- **Behaviour changes:**
    - `syncd status` during the evaluation names the packs it enables, and the list now ends
      with `governance`: a script matching the whole line needs the new list.
    - **The engine's control API** has new calls: `ApplyGrants` (the `configure` tier),
      `ListGrantStates` and `GetPasswordPolicy` (`read`), `ListInventory` (`operate`), and
      `ResetPassword` and `UnlockAccount` (`operate`, and `api.access.passwords` in strict mode,
      as the other password calls). Certificates keep the tiers they had: in strict mode, list
      the console's certificate under `api.access.passwords` only if the console is to reset
      passwords and unlock accounts (see [Control API access](#control-api-access)).
    - **Publishing a version that changes a `passwords` block** (the top-level one or a
      publication's) needs the new `manage_passwords` permission on the engine, which admins
      hold, with a session: a designer, or an API token, is refused (`403`). Before, whoever
      could publish could change password synchronisation's settings.
    - **Two new roles**, `governance_admin` and `participant`, and new API token scopes
      (`governance:read`, `governance:write`, `governance:delegate`, `governance:request`).
      Existing accounts and tokens keep what they had.
- **Helm.** No new values: chart 0.7.0's templates and values are chart 0.6.0's.
- **Files.** Nothing new on the host; `/etc/syncd` stays as you left it. The custom-functions
  example module is byte for byte 0.6.1's (`66671f41…`).
- **Dependencies:** `url` 2.5.9 (RUSTSEC-2026-0592) and `wasmi` 2.0.3 (2.0.2 was yanked
  upstream). See [Security, supply chain](security.md#supply-chain).
- **Known limitations:** governance has not been run against a real Active Directory, Entra
  tenant, hosted SCIM application, ServiceNow or Jira (the nightly jobs exist and skip without
  credentials); the benchmark's figures at 1,000,000 people were measured before the fixes made
  after the pre-release review and not measured again; the governance threat model is not
  signed off, no penetration test has been done, and the screen-reader pass of the reviewer's
  and requester's pages has not been done. 0.6.1's limitations still apply.

**From 0.6.0**, the same applies: 0.6.1 changed only the host installer. **From 0.5.5 or
older**, upgrade to 0.6.1 first ([Upgrading from 0.5.4 to 0.6.1](#upgrading-from-054-to-061)): the
source repository's `docs/SUPPORT.md` supports one minor version at a time, and an upgrade across
several in one step is not tested.

### Upgrading from 0.5.4 to 0.6.1

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf` (with the downloaded files: the
repositories are not published). Three releases since 0.5.4, and one step: upgrade straight to
0.6.1.

- **0.5.5** (19 November) is a release of fixes from an in-depth review of the engine, the
  console and the packaging: 3 critical, 34 high, 73 medium and 45 low findings, most fixed.
  The critical ones: a gone entity's exported record could delete the live entry another
  entity had taken over; an answer from a SCIM provider or Microsoft Graph that could not be
  read whole was taken for an empty list (members removed, resources created twice); and a
  password agent's submission could undo a revocation made while it ran.
- **0.6.0** (20 November) adds synchronisation across an air gap: the `dsml` connector type
  (see [Air-gapped synchronisation](air-gap.md)).
- **0.6.1** (20 November) fixes the installer: a first install whose `openssl` failed stopped
  without saying why, and could not be finished (see [What the installer does](#what-the-installer-does)).
  Upgrades were not affected.

**On Kubernetes**, upgrade with chart **0.6.0**: 0.6.1's images and chart were not published
(see [Getting the release](#getting-the-release)), and 0.6.1 changes nothing that runs in them.

- **The console's database: schema 30 to 33** (0.5.5: publish leases, the published flag of
  engine configurations, the expiry of one-time passwords; 0.6.0 and 0.6.1 add nothing). A
  rollback to 0.5.4 restores the database backup taken before the upgrade: what was done in
  the console since is lost.
- **The store's format stays 2.** A DSML target keeps its files' sequence number, and the
  exports waiting for the end of their interval, as settings beside the data, which 0.5.5 and
  older ignore.
- **The configuration** gains the `dsml` connector type and its settings, and a CSV
  connection's `allow_empty`; nothing is renamed or removed. 0.5.5 adds checks: group filters
  are checked for attributes no flow sets, an attribute listed twice in precedence is refused,
  and `attributes.multi_valued` no longer counts as setting an attribute. Run the new
  release's `syncd validate` on your configuration before upgrading.
- **Behaviour changes (0.5.5):**
    - **Safety gates.** Disables and moves aside of leavers count under a publication's
      deletion threshold, as deletes do. Drift reverts pass through the thresholds, the change
      window and the canary. A publication over its threshold holds only its own deprovisions,
      not the batch's other publications'. A change window's overdue release lets through only
      the overdue changes. See [Change safety](change-safety.md).
    - **Errors keep state.** A publication filter that fails on an entity leaves its entry as
      it is (it used to deprovision it); a mapping that fails keeps the exported value (it
      cleared it); a group filter that fails keeps the membership.
    - **Groups follow their members' writes.** A member leaves or joins a group when its own
      export is written: a held delete, a change waiting for a window or a canary, a failed
      export or a quarantined entity no longer moves it meanwhile.
    - **CSV.** A file with a header and no rows deletes nothing unless the connection sets
      `allow_empty: true`. Without a done file, a file is read once its modification time is
      3 s old. The done file is deleted once the read is committed.
    - **REST sources** without a total count ask for one more page after a short one, and
      stop at an empty page.
    - **DirSync** reads each changed object again in the base with the object's filter, so an
      object that stops matching is deleted. **Active Directory delta reads** keep their
      position per domain controller: each reads in full once after the upgrade.
    - **SCIM and Entra ID targets** wait out a `Retry-After` of up to 5 s; a longer one stops
      requests to the provider until it ends (the exports fail and are retried).
    - **Precedence** naming a connector ranks every object of it the view reads; a
      `connector/object` names one.
    - **Read-only API callers** (below the configure tier) get the running configuration
      without the values its environment marks secret, and their simulations run without them.
    - **Control commands** are refused while the engine exports after the initial load,
      releases held changes, writes back a target's changes after an outage, or delivers queued
      passwords, saying what it is busy with; they used to queue behind it. A command whose
      caller stopped waiting is not run.
    - **The status** is published at most every 250 ms while source events keep coming.
    - **Listings** of dead letters, quarantined entities and quality failures return at most
      10,000 entries.
    - **The console.** A password reset revokes the API tokens the account created, and a
      one-time password an administrator issues is refused after 7 days. `/healthz` answers 503
      naming a background task that keeps stopping or cannot work; the new `/livez` answers
      `ok` while the console serves, and the Helm chart's probes use it. A UI request is given
      up after ten minutes, with a message. A PDF report has at most 20,000 rows (CSV and
      Excel have no limit).
    - **systemd.** A failing service is restarted after 10 s, growing to 5 minutes, instead
      of every 5 s for ever.
    - **Backups.** `syncdctl backup --to ... --keep N` removes the oldest backups only once
      every part of the new one is stored (`syncd backup-prune`, new, does it).
- **`syncd status`** (0.6.0): the line of an unreachable target goes on to say that a DSML
  target keeps its exports for the next file it writes. A script matching
  `target <name> UNREACHABLE` is unaffected.
- **Helm** (0.5.5): `engine.startupProbe` (`periodSeconds` 5, `failureThreshold` 120: ten
  minutes to open the store) and `engine.minReadySeconds` (0) are values. A StatefulSet's
  volume size cannot be changed by `helm upgrade`; see
  [Growing the engine's volume](availability-and-sizing.md).
- **Files.** Nothing new on the host; `/etc/syncd` stays as you left it. The custom-functions
  example module's bytes follow the version: 0.6.1 pins `66671f41…`, the same as 0.5.4, so a
  package of your own that pins the example module needs a change only if you updated it to
  0.5.5's or 0.6.0's `732b8651…`.
- **Known limitations** (0.5.5 and 0.6.0): a throttling SCIM or Entra target still holds the
  engine for up to 5 s per request; after an HA takeover, Debezium sources resume from
  Debezium's own position, so have Debezium send the tables again with an incremental
  snapshot; MySQL and SQL Server sources look up changed keys one at a time; DSML's are in
  [Air-gapped synchronisation](air-gap.md#limitations-as-of-070).

**From 0.5.1 or 0.5.2**, read [Upgrading from 0.5.1 or 0.5.2 to 0.5.4](#upgrading-from-051-or-052-to-054)
too; **from 0.5.0**, also [Upgrading from 0.5.0 to 0.5.1](#upgrading-from-050-to-051).

### Upgrading from 0.5.1 or 0.5.2 to 0.5.4

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf` (with the downloaded files: the
repositories are not published), or `helm upgrade` with chart 0.5.4. 0.5.2 was published as images
and a chart only, so a host install comes from 0.5.1; a Helm release from 0.5.1 or 0.5.2. 0.5.4
brings 0.5.2's faster joins (see
[Joins and first reads](availability-and-sizing.md#joins-and-first-reads)), and makes rules that
compute each person's groups from the groups naming them cheaper on large groups (see
[Computing memberOf from groups](rules.md#computing-memberof-from-groups)). The release build of
0.5.4 upgraded a bundle built from the `v0.5.3` tag (version 0.5.2) to it, rolled it back and
upgraded it again; it did not test the upgrade from 0.5.1.

- **The console's database: schema 30, unchanged.** A rollback to 0.5.2 or 0.5.1 keeps it, and
  `syncdctl rollback --keep-data` is allowed (see
  [Rolling back 0.5.4 to 0.5.2 or 0.5.1](#rolling-back-054-to-052-or-051)).
- **The store's format stays 2.** Nothing new is written to it.
- **Behaviour changes:**
    - **Related entities in a fixed order.** A rule that makes one value of several related
      entities (`referrers(e, "member").map(g, g.cn).join(", ")`) sees them in the order of their
      ids. Before, the order depended on what had happened since the engine started, so it
      could change after a restart. Such a value may change once after the upgrade, and the
      targets get the change. A list stored as it is (`memberOf`) was sorted already and does
      not change.
    - **From 0.5.1 only:** when two records of one source wait for the same entity and it
      appears, the first in order of source and record joins it, and the other waits for review.
      In 0.5.1 either could, differently from run to run.
    - **From 0.5.1 only:** the `ambiguous` count (`syncd status`'s totals, the summary of
      `syncd run --once`, the metric `syncd_ambiguous_joins_total`) counts evaluations of
      ambiguous joins. A full read now evaluates a record waiting for review again only when the
      entities its keys find, or its source's joins, changed, so the count grows more slowly:
      dashboards on its rate show less.
- **Two new warnings.** `syncd validate` and the console's check warn about a reference
  attribute no flow or computed attribute sets, and about an attribute a rule reads of another
  view's entities that no flow or computed attribute of that view sets (see
  [Validation rules](configuration.md#validation-rules)). They are warnings: the upgrade's
  configuration check does not stop on them, but each points at a rule that is empty today.
- **Console.** A computed attribute that reads other entities (`ref()`, `refs()`, `reports()`,
  `referrers()`) no longer shows "Does not compile" in the visual editor and the Studio (see
  [Rules that read other entities](user-guide.md#rules-that-read-other-entities)).
- **Helm.** No new values. Chart and images move to 0.5.4 together.
- **Known limitations:**
    - in one batch of changes, a record that moves because its own join keys changed, and
      records that move because their entity's join attribute changed, are checked in another
      order than one change at a time would check them: when both find the same entity, they can
      end differently placed. This needs keys that change in the same batch, and was so in
      0.5.1;
    - a projection with almost nothing to recompute pays a few percent for the batching's
      bookkeeping.
- **Files.** Nothing new on the host; `/etc/syncd` stays as you left it.

**From 0.5.0 straight to 0.5.4**, read [Upgrading from 0.5.0 to 0.5.1](#upgrading-from-050-to-051)
too: the console's schema goes from 29 to 30, so a rollback to 0.5.0 restores the database.

### Upgrading from 0.5.0 to 0.5.1

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf` (with the downloaded files: the
repositories are not published), or `helm upgrade` with chart 0.5.1. The upgrade takes its local
backup first, as before. 0.5.1 fixes what a full review of 0.5.0 found, three of them critical: a
stream's checkpoint could be committed before the changes it covered, the Entra ID source staged
a group as empty when its members could not be read (and the publications then removed every
member), and the console's view of the running configuration showed the engine's environment
secrets to every reader. The release build of 0.5.1 upgraded a 0.5.0 bundle to it, rolled it back
and upgraded it again. Several fixes refuse something 0.5.0 allowed, so read this first:

- **The console's database: schema 29 to 30** (migration `0030_review_fixes`). **A rollback to
  0.5.0 therefore restores the database** backed up before the upgrade, and `syncdctl rollback
  --keep-data` is refused (see [Rolling back 0.5.1 to 0.5.0](#rolling-back-051-to-050)).
- **The store's format stays 2.** A new column family, `unique_values/<view>`, holds the values
  `unique()` claimed where they differ from the attribute's own; 0.5.0 opens a store that has it
  and ignores it.
- **The first full sync after the upgrade does more than usual** (the full sync a published
  configuration runs, or `syncd full-sync`):
    - it claims the current value of every computed attribute that has a `unique()` scope. Where
      two entities already share a value, the one with the lower entity id keeps it and the
      other gets a new candidate. Values duplicated before the upgrade in an attribute that uses
      `let` with `assign_once` are not split up;
    - it releases the claims of scopes no attribute uses any more;
    - orphans that the current join rules match are joined or projected;
    - a view added on a source another view projects gets entities for every record, not only
      those that changed since;
    - entities lose the records of sources taken out of their view, and an entity with no
      projecting source left is deleted, under the deletion thresholds.

    Try the first publish after the upgrade with **Simulate**, or in report mode, where renamed
    `unique()` values or deletes would matter.
- **Configurations that no longer validate.** The upgrade checks the running configuration with
  the new engine first (`syncd validate`) and stops, changing nothing, when it is refused:
    - `unique()` anywhere but a computed attribute (publication attributes, DN attributes and
      filters, group filters and `owner_from`, `passwords.initial.from`, correlation hints);
    - a `deletion_threshold` that is empty or out of range, on a connector or a publication;
    - two computed attributes, two flows of one source, or two publication attributes whose names
      differ only in case;
    - a rule nested deeper than 200 levels, an operator chain longer than 400 terms, or more than
      100,000 nodes once package functions are inlined;
    - a WASM module written into the YAML (`packages[].wasm.module`) instead of uploaded and
      approved in the console's module store;
    - a published configuration that changes `passwords.key_file`, which is now a host setting
      like `api`.
- **Control API access that 0.5.0 allowed and 0.5.1 refuses** (see
  [Control API access](#control-api-access)):
    - a plain-text loopback listener with `api.local_reveal` alone no longer serves backups, HA
      snapshots or the password queue: they need `api.local_control` too;
    - in strict mode, on an engine that holds password keys, `Backup`, `PullSnapshot`,
      `PullSnapshotFiles` and `FollowPasswordQueue` need a certificate listed under
      `api.access.passwords`, or the control socket. Before the upgrade, list the passive engine's
      certificate under `passwords` on both hosts of a pair that delivers passwords (see
      [Passwords and the pair](#passwords-and-the-pair)), and uncomment `api.control_socket` for
      `syncdctl backup --to` and `syncd backup`;
    - an engine managed by a console that holds no license is judged by its own evaluation period
      again, and blocks publishing once it ends (0.5.0 let such a console switch enforcement off).
      See [syncd licensing](licensing.md).
- **The console refuses more:** cookie-authenticated changes from another site (`Origin` or
  `Sec-Fetch-Site`); API tokens of single sign-on accounts that have not signed in for
  `CONSOLE_API_SSO_CREATOR_MAX_IDLE` (35 days by default, `0` turns it off); the author of a
  version approving it through a token or a Git commit; and, for an account with a temporary
  password, anything but the password change.
- **Behaviour changes** (the release notes list them all):
    - **A target that is down when the engine starts or reloads** (LDAP and Active Directory) is
      reported down and connected later, instead of failing the start or rolling a published
      configuration back. `syncd run --once` still fails at once. If a restored previous
      configuration does not start either, the engine tries it again every 5 seconds, doubling up
      to a minute, instead of exiting.
    - **HA:** a takeover's reconciliation, and the full read of PostgreSQL streams whose positions
      it forgets, happen only after a promotion or a restart, not again at every reload. A crash-restarted active engine
      waits for its own lease to expire before taking it again, and two engines with the same
      member name no longer both hold the lease. When a promotion cannot release the store within
      30 seconds and a received snapshot exists, the engine exits, so that its restart swaps the
      snapshot in. The fence and the Kubernetes lease measure time on a clock NTP cannot step.
    - **Restored and received files are mode 0600**, the store's included: run `syncd restore` as
      the engine's user (`sudo -u syncd`), as `syncdctl` does.
    - **Backups:** a failed backup leaves nothing behind, and backups are ordered by when they
      were taken, not by host name. An archive without its manifest, left by a failed backup of an
      earlier release, is no longer listed, restored or pruned: delete it by hand.
    - **Environment rendering** keeps the configuration as written (only the scalars holding
      `{{ }}` change), and environment files are read strictly: only `true`/`false`, `null` and
      plain decimal numbers are typed, so `NO`, `on`, `0100` and `+33` are text.
    - **`syncdctl` and the packages:** the console's health check uses HTTPS when the console
      serves it ([The console's own HTTPS](#the-consoles-own-https)); upgrades and backups check
      that `pg_dump` can dump the console's database before stopping anything; `ha init
      --lease-path` writes the engine's drop-in for the lease's directory; the packages create
      `/var/log/syncd` for the console (owner `syncd-console`, mode 0750), for an
      `ENS_AUDIT_FILE` there.
- **Package upgrades from 0.5.0.** The installed release's `syncdctl` takes the backup before the
  new files are unpacked, so this once it is 0.5.0's: it does not check `pg_dump` or the disk space
  before it stops syncd, and leaves the database out (`SYNCD_SKIP_DB_BACKUP=1`) only when
  `pg_dump` is not installed. When its backup fails, 0.5.1's package script starts syncd again and
  the upgrade stops there. See [Package installs](#package-installs).
- **Helm.** New values: `console.masterKey.existingSecret`, `console.adminPasswordExistingSecret`
  and `pki.existingSecret`, for Argo CD and other tools that render the chart (see
  [GitOps](#gitops)). The image's initial configuration is unchanged in what it grants: a release
  first installed with 0.5.0 already lists `syncd engine` under `passwords`. A release first
  installed before 0.5.0 that opted in to strict mode by hand needs `passwords: [syncd engine]`
  beside `operate` for a pair that delivers passwords (see
  [Control API access on Kubernetes](#control-api-access-on-kubernetes)). Chart and images move
  to 0.5.1 together.
- **Known limitations** (the release notes have the full list):
    - a Debezium truncate held by the deletion threshold cannot be released by approving it (a
      Debezium object never reads in full): the deletes wait for the next truncate;
    - page-number paging in the REST source (UKG's default) can still miss a record that moves
      between pages during a read;
    - engine state held in memory can still drift from the store when a batch fails to commit:
      restarting the engine reloads it;
    - `unique()` claims are released when an entity is deleted, even if its entry stays in the
      target (`deprovision: disable`): use `permanent` for values that must outlive the entity;
    - the Windows password filter's new check and the OpenLDAP overlay's change compile, but
      have not run on Windows or against a live slapd.
- **Files.** `/etc/syncd/engine/engine.yaml`, `console.env` and `engine.env` stay as you left
  them. New: `/var/log/syncd` (above) and, for a pair on a lease file set up with `syncdctl ha`,
  `/etc/systemd/system/syncd.service.d/ha-lease.conf`. The services can write only their own
  directories: a directory for scheduled backups, an audit file outside `/var/log/syncd` or
  `CONSOLE_REPORTS_SHARE_DIR` needs a drop-in (see
  [What runs where](operator-guide.md#what-runs-where)).

**From 0.4.1 straight to 0.5.1**, read [Upgrading from 0.4.1 to 0.5.0](#upgrading-from-041-to-050)
too: the store is migrated to format 2 and the console's schema goes from 17 to 30. The release
build of 0.5.1 tested the upgrade from 0.5.0 only.

### Upgrading from 0.4.1 to 0.5.0

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf`, or `helm upgrade` with chart 0.5.0. The
upgrade takes its local backup first, as before. A good part of 0.5.0 was tested against stand-ins
only (the release notes' "Known limitations"); the release build of 0.5.0 upgraded a 0.4.1 bundle
to it, rolled it back and upgraded it again. Try the upgrade on a test installation first, and
upgrade to 0.5.1, which fixes what a review of 0.5.0 found ([above](#upgrading-from-050-to-051)).
What to know:

- **Request a license as part of the upgrade.** Nothing changes at the upgrade itself. The 30-day
  evaluation starts at the first start of 0.5.0, a warning shows from day 23, a 30-day grace period
  follows, and then publishing a changed configuration is refused: **about 60 days after the
  upgrade**. Runs, approvals, dead-letter actions, password changes and publishing again a version
  published before (a rollback) go on. Find the installation id on the License page and install the
  license as in [The license](#the-license); the clock is in
  [syncd licensing](licensing.md#upgrading-from-041-the-clock-starts).
- **The control API stays compatible until you opt in.** An upgrade never rewrites
  `/etc/syncd/engine/engine.yaml`, so an upgraded engine has no `access` section and lets every
  certificate of its CA do everything, with a warning at every start, in `syncd status` and on
  the console's engine page. Opt in with `sudo syncdctl api-access strict` (on Kubernetes, an edit
  on the volume), then import the running configuration in the console (see
  [Control API access](#control-api-access)).
- **Configurations that no longer validate.** Delivering passwords, initial passwords or
  self-service changes to an LDAP directory on another host over `ldap://` without `starttls` is
  refused: add TLS, or `passwords: { allow_cleartext: true }` (loopback and `ldapi://` are
  exempt). The upgrade's configuration check (`syncd validate` with the new binary) tells you
  first.
- **Capture agents.** `syncd password agent add` needs `--source <connector>` for a new agent. An
  agent enrolled before 0.5.0 is bound to no source: it keeps working, with a warning at every
  start, in `syncd status` and in `syncd password agent list`. Bind each with `sudo syncd password
  agent bind <name> --source <connector>`.
- **Role maps add up.** In `CONSOLE_OIDC_ROLE_MAP` (and the new SAML and certificate role maps)
  every entry that matches adds its role; in 0.4.1 the first match won. Review maps that relied on
  their order. Sign-in audit records carry `roles` (a list) instead of `role`: update SIEM
  parsers. With the consent banner on, scripts that sign in with a password must first
  `POST /api/v1/auth/consent`.
- **Other behaviour changes** (the release notes list them all):
    - A `TRUNCATE` of a followed PostgreSQL table now deletes the table's entries in the targets,
      subject to the deletion thresholds (0.4.1 ignored it).
    - An initial password the directory refuses is retried three times, then put in the
      dead-letter queue.
    - Source changes that arrive during a reconciliation, a full sync or a reload are applied
      during it (see [Sizing](availability-and-sizing.md#sizing)).
    - A publication with `drift` also lists its target's unmanaged entries after each scheduled
      drift check (a read-only paged search; `unmanaged: { scheduled: false }` turns it off).
    - The HA snapshot interval's default is 60 s (was 300 s). A value that is set is kept, such
      as the `snapshot_every_secs: 300` of a pair set up from the 0.4.1 instructions: remove it
      to take the new default.
    - The console's master key is checked at start against one sealed secret of each kind. A
      database with secrets sealed under two keys, which 0.4.1 started, may now refuse to start,
      naming what the key does not open.
    - A passphrase file inside `/etc/syncd` is left out of `syncdctl backup --to` archives, with a
      warning: move it to `/etc/syncd-keys/` and back it up apart.
- **The console's database gains migrations 0018 to 0029** (schema 17 to 29): the configuration
  signing key, the sign-in policy, SAML, role assignments (`users.role` is dropped: every account
  keeps its former role, on everything), audit scope columns, API token limits, WebAssembly
  modules, the license, audit filter indexes, the xlsx report format, each version's Git commit,
  and the message of the day with each account's last sign-in. **A rollback to 0.4.1 therefore
  needs the console database backup taken before the upgrade** (see
  [Rolling back 0.5.0 to 0.4.1](#rolling-back-050-to-041)).
- **The store's format changes from 1 to 2.** Each view keeps its own links from a source record
  to its entity, and its own joins made by hand, so that one connector object can feed several
  views (in 0.4.1 such a configuration validated, then stopped the engine with `entity
  EntityId(...) is referenced but missing from the store`). The engine migrates the store at its
  first start, before anything else (`migrating the store`, then `store migrated`): one pass over
  every entity. The release notes measured 300,000 entities with one record each in 1.4 s
  (release build, 4 vCPU); entities with many attributes take longer. Only a store of many
  millions comes near the upgrade's health wait: then raise `SYNCD_HEALTH_TIMEOUT` (see
  [Store format](#store-format)). **A 0.4.1 engine refuses the migrated store**: a rollback
  restores the store backed up before the upgrade, and `syncdctl rollback --keep-data` is refused
  (see [Rolling back 0.5.0 to 0.4.1](#rolling-back-050-to-041)).
- **An HA pair** works mixed during the upgrade: snapshots fall back to whole archives, and the
  password queue is not followed until both engines run 0.5.0. A mixed pair was not run in the
  project's tests. A console and an engine of different minor versions are still not tested.
- **Helm.** New values: `engine.serviceAccount`, `console.serviceAccount`, `engine.configSigning`,
  `engine.extraCaCertificates`, `engine.passwordKeyPassphrase.previousKey`, `engine.ha.lease.kind`
  (`postgres` by default; changing it needs both engine pods stopped first) and
  `console.license` (see [Key values](#3-key-values)). `engine.ha.snapshotEverySeconds` defaults to
  60; `--reuse-values` keeps the old 300. Chart and images move to 0.5.0 together.
- **New alert rules** (21 to 30): `SyncdGroupReviewsDue`, the four `SyncdLicense*` rules,
  `SyncdPasswordAgentCertExpiring`, `SyncdPasswordKeyOld`, `SyncdUnmanagedEntriesGrew` and
  `SyncdUnmanagedPrivilegedMembersGrew` (see [Alert rules](operator-guide.md#alert-rules)). Load
  the new rule file into Prometheus, or upgrade the chart with `prometheusRule.enabled`. New
  webhook events (`config.unpublished-running`, `group.review-due`, `license.state-changed`,
  `quality.errors`) reach an endpoint once they are added to its list.
- **Files kept.** `/etc/syncd/engine/engine.yaml`, `console.env` and `engine.env` stay as you left
  them. The release's templates (`/opt/syncd/current/share/config/`) list the new settings.
- **New files.** On the active engine of a pair, `<data_dir>/ha/snapshots/` (the newest two
  snapshots, hard links to the store's files); on the passive one, `ha/password-queue.replica`.
  Previous password keys (`password.key.<id>`) and a previous agent CA during a rotation. With a
  license installed by `syncdctl`, `/etc/syncd/license.lic`; with signed configurations,
  `/etc/syncd/pki/console-signing.pub`.
- **New package:** `syncd-capture`, for the directory servers' hosts (see
  [The capture agent's package](#the-capture-agents-package)).

### Upgrading from 0.4.0 to 0.4.1

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf`, or `helm upgrade` with chart 0.4.1. The
upgrade takes its local backup first, as before. 0.4.1 fixes what documenting 0.4.0 found. What to
know:

- **Nothing changes format.** The store stays format 1, and the console's schema stays 17, so a
  rollback to 0.4.0 keeps the console's database.
- **Seal the password keys (recommended).** Without a passphrase they stay plain files, as in
  0.4.0, and the engine now says so: a warning at start and `password keys: stored in the clear`
  in `syncd status`. Set `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` in `/etc/syncd/engine.env` (or
  `engine.passwordKeyPassphrase.existingSecret` in the chart) and restart: both key files are
  sealed in place, with the same keys. See [The password keys](operator-guide.md#the-password-keys).
  Backups taken before still hold them in the clear. **A rollback to 0.4.0 cannot open sealed
  keys** (see [Rolling back 0.4.1 to 0.4.0](#rolling-back-041-to-040)).
- **Off-host backups hold the console's master key.** `syncdctl backup --to` writes it as
  `<name>.console-master.key`, and `syncdctl restore --from` puts it back. `--sse`, `--endpoint`,
  `--region` and `--s3-ca` are now accepted by both. In 0.4.0 the upload of `/etc/syncd` to S3 and
  every fetch of `restore --from` failed on file permissions (silently for the fetches), and the
  database dump failed with `--local-database`: take a new off-host backup after the upgrade. See
  [Off-host backups](operator-guide.md#off-host-backups).
- **Behaviour changes:**
    - `SYNCD_HA_MEMBER` and `SYNCD_HA_ADVERTISE` now override `engine.ha.member` and `advertise`
      when set (0.4.0 used the configuration first).
    - `syncd test` finds golden files one directory level down too (`tests/golden/<name>/*.yaml`),
      as the console does.
    - An entity with an open hold or a dead letter keeps all its history until that clears,
      beyond `keep_per_entity` as well as `keep_days` (see
      [Entity history](availability-and-sizing.md#entity-history)).
    - **Environment values** (`GET /api/v1/environments[/{name}]`) need the admin or auditor
      role, or an API token with the new `environments:read` scope (or `admin`); every role still
      reads the names (`GET /api/v1/environment-names`). Scripts that read values with a
      `configs:read` token need the new scope.
    - **Golden tests gate every publish:** a publish through the API, Git auto-publish and
      promotion run the golden tests from Git, like the editor's check, and refuse when they fail.
    - **`register-engine --update` keeps the engine's environment** unless `--environment` is
      given, so `syncdctl renew-certs` and `helm upgrade` no longer move an engine back to
      `default`. The chart's new `engine.environment` passes one.
    - **The console's master key check at start** now tests the key against any kind of sealed
      secret: an engine's client key, else a webhook's URL, else a secret environment value (0.4.0
      tried engine client keys only). A console with a wrong key and only webhooks or secret
      environment values now refuses to start.
- **Helm.** New values: `engine.environment`, `engine.passwordKeyPassphrase`,
  `engine.passwordIngest` and `networkPolicy.passwordIngestFrom` (see [Key values](#3-key-values)).
  Turning on `engine.ha.enabled` now renames the existing `<name>` registration to `<name>-0`
  (see [An active/passive pair](#an-active-passive-pair)). Chart and images move to 0.4.1
  together.
- **New alert rules.** `SyncdPasswordDeliveryFailures` and `SyncdPasswordChangesDropped`, on the
  new metrics `syncd_password_deliveries_total` and `syncd_password_waiting` (see
  [Alert rules](operator-guide.md#alert-rules)). Load the new rule file into Prometheus; the
  chart's PrometheusRule has them.
- **Files kept.** `/etc/syncd/console.env` and `engine.env` are written at install only. The new
  templates (`/opt/syncd/current/share/config/*.env`) have every explanation on its own line; in
  your own files, a comment after a value is still part of the value (see
  [Comments in `console.env`](#the-consoles-own-https)).
- **No new ports by default.** With `engine.passwordIngest.enabled`, the chart adds the ingest
  Service.

### Upgrading from 0.3.0 to 0.4.0

Upgrade as usual, with `syncdctl upgrade`, `apt` or `dnf`, or `helm upgrade` with chart 0.4.0. The
upgrade takes its local backup first, as before. What to know:

- **The store's format does not change** (format 1). 0.4.0 adds column families to the store on
  its first start (persisted timers, held changes, data-quality results and others). That is not
  a format change: 0.3.0 opens whatever column families exist. See [Rollback](#rollback) for what
  0.3.0 then ignores.
- **The console's database gains tables** (schema 8 to 17, migrations 0009 to 0017): the audit
  trail's new format, API tokens, webhooks, the pre-publish hook, environments, Git sync,
  scheduled reports and their mail outbox, the HA lease, and the data-quality daily rollup. A
  rollback to 0.3.0 therefore restores the console's database.
- **The audit trail continues in the ENS format** (`ens-audit/1`). Entries written before the
  upgrade keep their chain. At the first start the console records `audit.format-upgraded`, and
  the first new event continues the old chain's head, so **Verify chain** checks both. See
  [Security](security.md).
- **Audit events on standard output.** The console writes every audit event as one JSON line on
  standard output, so to the journal (`journalctl -u syncd-console`) or the pod log.
  `ENS_AUDIT_STDOUT=false` in `console.env` turns that off.
- **`syncd-console admin register-engine` refuses to register a name again** when the stored
  client key no longer opens with the master key, and says why, instead of answering `registered
  already`. `--update` seals a new key over it, audited as `engine.re-registered` (see
  [Registering engines](#registering-engines)). `POST /api/v1/engines` behaves the same, with
  `replace: true`.
- **Active Directory passwords over plain LDAP are refused at validation.** A publication with a
  `passwords` block whose Active Directory target is reached over `ldap://` without `starttls`
  now fails `syncd validate` and the upgrade's configuration check. Before, it failed when a
  password was written. Switch the target to `ldaps://` or `starttls: true` first (see
  [Password synchronisation](password-sync.md)).
- **Entity history keeps more.** Past `keep_days`, the newest `min_per_entity` entries of each
  entity (default 10) stay, and so does every entry of an entity with an open held change or a
  dead letter. Allow for it on disk: see [Entity history](availability-and-sizing.md#entity-history).
- **The shipped alert rules.** `SyncdMemoryNearLimit` no longer selects `job="syncd"`; only
  `SyncdEngineDown` needs the scrape job's name. Eight rules are new (see
  [Alert rules](operator-guide.md#alert-rules)). Load the new file into Prometheus.
- **Helm: the ServiceMonitor's job label.** The ServiceMonitor now sets its targets' `job` label
  to `engine.metrics.job` (`syncd`). Before, the operator named the job after the Service
  (`<release>-syncd-engine`). Change queries and dashboards that use the old label.
- **Helm: the PKI Secret is kept on `helm uninstall`**, as the console's Secret already was. To
  start over, delete both Secrets and the engine's volume (see [Uninstall](#helm-uninstall)).
  New certificates are ECDSA P-256; an existing install keeps its RSA ones until its PKI Secret
  is deleted.
- **Helm: the registration Job gets `console.env`** too. A `SYNCD_FIPS_MODE` or a database
  option set there now applies to it.
- **Helm: turning on `engine.ha.enabled`** in an existing release needs the StatefulSet deleted
  without its pods, and the PKI Secret deleted, first (see
  [An active/passive pair](#an-active-passive-pair)). The same applies when turning HA off.
- **Files kept.** `/etc/syncd/console.env` stays as you left it. The release's template,
  `/opt/syncd/current/share/config/console.env`, has commented lines for the new settings:
  `ENS_AUDIT_*`, `CONSOLE_API_*`, `CONSOLE_WEBHOOKS_*`, `CONSOLE_REPORTS_*`, `CONSOLE_SMTP_*`,
  `CONSOLE_PUBLISH_*` and `CONSOLE_CONFIG_GIT_*`. None is needed. When you copy one into your
  file, leave out any `# ...` note at the end of the line (see
  [Comments in `console.env`](#the-consoles-own-https)).
- **New files.** The engine's data directory may hold `backups/` (a store checkpoint while a
  backup is taken), `restore/` and `replaced-<time>/` (left by `syncd restore`), and
  `ha/swap.json` and `ha/old-store` (only while an HA engine swaps a snapshot in). `syncd restore`
  puts the backed-up configuration beside the live one as `engine.restored.yaml`. With Git sync
  on, the console keeps its clone under its data directory (`git/`).
- **Packages** now recommend `git`, which Git sync needs. The console's image includes `git` and
  `ssh`.
- **No new ports by default.** The engines of an HA pair reach each other's control API (7443).
- **New in 0.4.0, nothing to do:** change windows, thresholds, canaries and report mode;
  persisted timers and effective dates; API tokens, webhooks, reports and the pre-publish hook;
  configuration as code; off-host and scheduled backups; the support bundle; new connectors. All
  are off until configured.

### Upgrading from 0.2.1 to 0.3.0

Upgrade as below, with `syncdctl upgrade`, `apt` or `dnf`. What to know first:

- **The store's format does not change** (format 1). `syncd store-format` prints it, and from
  0.3.0 `syncdctl` refuses a rollback or restore that the release it would run could not read.
- **The console's database gains a table** (schema 7 to 8, for banners). A rollback to 0.2.1
  therefore restores the console database backed up before the upgrade, and changes made in the
  console since (configuration versions, accounts, audit entries) are lost.
- **Back up the master key, and check it is in place.** The 0.3.0 console refuses to start when
  `/var/lib/syncd/console/master.key` is missing, or does not open the secrets in its database,
  instead of creating a new key (see [The master key](operator-guide.md#the-master-key)).
- **`syncd-console admin reset-password` refuses single sign-on accounts** unless given
  `--allow-single-sign-on` (see [First sign-in](#first-sign-in)).
- **Database connects time out.** Connecting to PostgreSQL, MySQL or SQL Server now fails after
  10 seconds when the server accepts the connection and never answers, and the source is
  retried. Before, it waited forever.
- **Entries moved or renamed in a target by someone else are put back** where the publication
  places them, found by the target's own id (`objectGUID`, `nsUniqueId` or `entryUUID`). Before,
  a second copy was added, or the export was dead-lettered. If people move managed entries by
  hand on purpose, change the publication's DN template instead, or the engine moves them back.
- **LDAP sources read with `stream` or `delta` check their containers** for renames every 60
  seconds (`container_check_secs`; 0 turns it off). See [Connectors](connectors.md).
- **`/run/syncd`.** The engine's unit now creates it (`RuntimeDirectory`), for the optional
  control socket. `syncdctl` and the packages reload the units.
- **Files kept.** `console.env` and `engine.yaml` are kept as they are, so the new commented
  settings of a fresh install (`CONSOLE_TLS_CERT`, `CONSOLE_TLS_KEY`, `api.control_socket`) are
  not added to them. Add the ones you want by hand.
- **New in 0.3.0, nothing to do:** `syncdctl renew-certs` and certificate expiry in
  `syncdctl status`; the console's own HTTPS; quarantined entities kept across restarts
  (`syncd quarantine`); live engine CPU and memory in the console; the audit log's head recorded
  hourly; password synchronisation (off until configured). `syncdctl` also clears systemd's
  start limit before its own restarts, so an upgrade followed at once by `renew-certs` no longer
  fails with `Start request repeated too quickly`.

### Bundle installs

Either command upgrades:

```bash
sudo syncdctl upgrade syncd-0.11.0-linux-x86_64.tar.gz
sudo ./syncd-0.11.0-linux-x86_64/install.sh        # on a host that runs syncd
```

The new release's own `syncdctl` runs the upgrade:

1. It checks the archive against its `.sha256` (when it is next to it), the release against its
   manifest, and that it is newer than the installed one. From 0.9.3 it also checks that the host
   has the system libraries the new engine loads, and refuses a host without the Kerberos library,
   naming the package to install (`libgssapi-krb5-2` or `krb5-libs`).
2. It checks that the new programs run on this host and that the new engine accepts the current
   configuration (`syncd validate`).
3. It checks there is enough disk space for a backup and, from 0.5.1, that `pg_dump` can dump the
   console's database (a `pg_dump` older than the server's major version refuses).
4. It stops both services and backs up the engine store, the console's files, the console's
   database (with `pg_dump`) and `/etc/syncd`.
5. It switches `/opt/syncd/current` to the new release and starts the services. The console
   updates its database schema when it starts, and the engine migrates its store if the format
   changed (see [Store format](#store-format)).
6. It waits for both services to be healthy: up to 120 seconds with a release up to 0.11.0, up to
   10 minutes with 0.12.0, since a first start migrates the data before it answers. From 0.12.0 a
   service that has stopped again is given up after 2 minutes. `SYNCD_HEALTH_TIMEOUT`, in
   seconds, sets both: `sudo SYNCD_HEALTH_TIMEOUT=3600 syncdctl upgrade <bundle>`.
   If they are not, it rolls back to the previous release and restores the backup by itself. From
   0.5.1 it removes the failed release's store first, so this needs no more room than the backup
   took; if the restore still fails, the failed release stays current and
   `syncdctl rollback` finishes the job once the cause is fixed.

The services are down from step 4 until the health checks pass. Since 0.5.5 the engine store's
table files (`*.sst`, almost all of it) are hard-linked into the backup rather than copied when
the backups are on the store's file system (the default, `/var/lib/syncd/backups`), so a large
store adds little; with the backups on another file system the whole store is copied, and the
stop grows with the store. Then the new release starts, and migrates the store first when its
format changed. Afterwards, the engine catches up with its sources from its checkpoints. Since
0.5.5 only the services that were running before are started again and checked: a console
stopped on purpose stays stopped (the same holds for `backup`, `restore`, `rollback` and the
package upgrades).

A backup's linked table files are the store's own until the engine compacts them away, after
which the backup keeps them: in time a backup takes as much room as the store. The upgrade's
check counts on that much room in `/var/lib/syncd/backups`, and a tenth more.

| Option | Effect |
|---|---|
| `--no-rollback` | Leaves a failed upgrade in place for investigation |
| `--skip-db-backup` | Leaves the console's database out of the backup: when `pg_dump` is not installed, or cannot dump the server. From 0.5.1 it always leaves it out (0.5.0 only when `pg_dump` was missing). Without the dump, a schema change by the new release cannot be undone: since 0.5.5 the upgrade says so before it starts, its own rollback then leaves the new release in place, and `syncdctl rollback` refuses until the database is back at its old schema (restore it from a backup of your own first). Upgrading from 0.5.4 changes the schema (30 to 33), and so do upgrading from 0.6.1 (33 to 52), to 0.10.0 (62 to 66), to 0.11.0 (66 to 75) and to 0.12.0 (75 to 112) |
| `--reinstall` | Installs the same version again |
| `--yes` | Asks no questions |

Only one `syncdctl` runs at a time; since 0.5.5 an interrupted run starts syncd again and leaves
no half backup. The last three backups are kept (`SYNCD_KEEP_BACKUPS` changes this; the newest,
taken by the upgrade itself, is always kept, so 0 counts as 1), and so are the current and the
previous release; older releases are removed.

**A pair on hosts.** Upgrade the passive engine's host first, then the active one's: stopping the
active engine hands the lease to the upgraded one at once. Both engines should run the same
release. Between 0.4.1 and 0.5.0 a mixed pair works while you upgrade: snapshots are sent whole,
and the passive engine follows the password queue only once both run 0.5.0. Before upgrading a
strict pair that delivers passwords to 0.5.1, list the passive engine's certificate under
`api.access.passwords` on both hosts (see [Passwords and the pair](#passwords-and-the-pair)).

### Package installs

Upgrade with the package manager:

```bash
sudo apt install ./syncd_0.11.0_amd64.deb
sudo dnf upgrade ./syncd-0.11.0-1.x86_64.rpm          # RHEL 8: ./syncd-0.11.0-1.el8.x86_64.rpm
# From the package repositories, once they are published:
sudo apt update && sudo apt install syncd
sudo dnf upgrade syncd
```

Before the new files are unpacked, the installed release stops syncd and takes the same backup.
Afterwards the new release starts the services and checks they are healthy. Unlike a bundle
upgrade, a package upgrade does not check the configuration first, and does not roll back by
itself: a failed health check fails the package's configuration step and names the backup. For a
large console database, set `SYNCD_HEALTH_TIMEOUT` (seconds) in the package manager's environment.

- **Checks before anything stops** (from 0.5.1, when the installed release is 0.5.1 or newer):
  room for the backup, and a `pg_dump` that can dump the console's database. When the backup
  fails, the upgrade stops there and syncd is started again as it was (from 0.5.1 the new
  package's script does this, whatever the installed release).
- **Without a working `pg_dump`**, leave the database out of the backup with
  `SYNCD_SKIP_DB_BACKUP=1` in the package manager's environment:
  `sudo SYNCD_SKIP_DB_BACKUP=1 apt install ./syncd_0.11.0_amd64.deb`, or the same with `dnf`.
  0.5.0's `syncdctl`, which takes the backup when you upgrade from 0.5.0, honours it only when
  `pg_dump` is not installed at all.
- **To go back,** install the previous package version (`sudo apt install syncd=<version>`,
  `sudo dnf downgrade syncd-<version>`, or the downloaded file), then run
  `sudo syncdctl restore <backup>` with the backup taken when that version was upgraded,
  `<time>-upgrade-<old>-to-<new>`. Back on the older package, its health check fails while the
  data is still the newer release's (0.5.0's console does not start on 0.5.1's database); 0.5.1
  and newer then name the right backup, but 0.5.0 may name another: restore the
  `*-upgrade-0.5.0-to-0.5.1` one.

With the repositories configured, an upgrade comes whenever the package manager runs, and it stops
both services for its backup. Choose when: hold the package between maintenance windows (`sudo
apt-mark hold syncd`; `exclude=syncd` in `/etc/yum.repos.d/syncd.repo`, lifted with
`--disableexcludes=syncd`), in particular on hosts with unattended upgrades.

## Rollback

```bash
sudo syncdctl rollback
```

This goes back to the previous release (bundle installs only):

- The engine store and `/etc/syncd` are restored from the backup taken before the upgrade. The
  engine picks up changes made since then when it next reads its sources.
- The console's database is restored only if the newer release changed its schema, or (since
  0.5.5) the schema is not known because the database did not answer when the backup was taken,
  or does not answer now. Otherwise its contents are kept: configuration versions, accounts and the audit trail written since the
  upgrade, and so are the control API's certificates in `/etc/syncd/pki`, which the console's
  stored credentials for the engine match. From 0.4.0, a restore first drops the tables the newer
  release added, so the database comes back as it was when it was dumped.
- `--keep-data` switches the programs back and restores nothing. It is refused when the previous
  release cannot read the engine store, because the newer release migrated it to a newer format
  or (from 0.9.0) because the store holds a feature added beside its format that the previous
  release does not read (`record-stamps`, see [Store format](#store-format)), and from 0.5.1 also when the console's database schema is not the one the previous release's
  console had (recorded in the backup taken before the upgrade): that console would not start on
  it. Since 0.5.5, when that cannot be checked (no backup records the schema, or the database does
  not answer), it is refused too, unless `--skip-schema-check` is added; that flag does not get past a schema known to differ, or past the store.
- **A backup without the database** (taken with `--skip-db-backup` or `SYNCD_SKIP_DB_BACKUP=1`):
  since 0.5.5 the rollback keeps the database when its schema is the one the previous release
  had, and is refused, before anything is stopped, when it is not or is not known. Restore the
  database from a backup of your own first.
- **Room.** A restore copies the backup's engine store and console files in beside the live ones
  before replacing them. From 0.5.1 `rollback` and `restore` check first that `/var/lib/syncd`
  has room for that copy, and change nothing when it has not. The data is restored before the
  programs are switched back, so a rollback whose restore fails can be run again.
- `--yes` asks no questions.

After a rollback there is no previous release to go back to again. On a package install, rollback
is refused: install the older package, then `syncdctl restore` the backup named
`<time>-upgrade-<old>-to-<new>`. More on recovery is in
[Sizing, availability and recovery](availability-and-sizing.md#rolling-back-an-upgrade).

### Rolling back once governance is in use

From 0.7.0 governance keeps its records in the console's database (`gov_*` tables), and a
release that adds governance tables changes the schema, so a rollback restores the database
dumped before the upgrade, and with it the governance records as they were then: requests,
approvals, review decisions and assignments made since the upgrade are gone, as are the grants
the console sent since. An older console refuses a database a newer one migrated and changes
nothing in it (it stops at start with `migration <n> was previously applied but is missing`):
there is no partial rollback. Restore the backup, or stay on the newer release.

The engine store comes back from the same backup, so the two agree. When only one of them is
restored:

- **The engine's store alone** (an off-host engine backup, `syncd restore`): the engine starts
  with a new store generation, and the console sends it every grant again on its own (audited
  as `governance.delivery.redelivered`); the engine takes what it holds already as no change.
- **The console's database alone, to the same point as the engine or later:** queue every grant
  again by hand, `sudo -u syncd syncd-console governance redeliver --engine <name>`, which a
  running console delivers.
- **The console's database to an earlier point than the engine:** the engine may hold grants
  the console has no record of. List them with `syncd grants` on the engine and end them there,
  or restore the engine to match.

See [Security, backups](security.md#backups).

### Rolling back 0.12.0 to 0.11.0

- **While exports wait for a new source, do not go back.** 0.11.0 stops waiting as soon as that
  source fails and then exports without it: attributes are cleared, and accounts disabled or
  deleted as far as the deletion thresholds let it. Publish a configuration without the source
  first. (This follows from the code and was not tried.)
- **The console's database is restored**, since 0.12.0 changed its schema (75, or 66, to 112):
  `sudo syncdctl rollback` puts back the database, the engine's store and `/etc/syncd` as they
  were before the upgrade, and what was done since is lost, governance's records among it (see
  [Rolling back once governance is in use](#rolling-back-once-governance-is-in-use)).
  `--keep-data` is refused.
- **On a package install**, install the older package, then `sudo syncdctl restore` the backup
  whose name ends in `-upgrade-<old version>-to-0.12.0`.
- **On Kubernetes**, scale the console to 0, restore its database from your own backup, then
  `helm rollback`, which starts the earlier console again (see [On Kubernetes](#on-kubernetes)).
- **The engine alone.** 0.11.0 opens the store again. Take `api.probe_paths` out of its
  configuration first if you added it: 0.11.0 refuses it.
- **Three kinds of connector are affected when the store is kept** (this follows from the code;
  going back was not tried with them):
    - a SQL Server source first read by 0.12.0 holds whole decimals as `12345`, which 0.11.0 reads
      as `12345.0`: with such a column as the anchor, every record is deleted and added again;
    - a DSML source goes by the last file name of the whole inbox again, and passes over or clears
      away other writers' files it has not read: let it read what is waiting first;
    - memberships that 0.12.0 wrote to a second publication's own SQL table are not revoked there
      by 0.11.0.
- **To be rid of the assistant alone**, turn it off (see [The assistant](assistant.md)).
- **What comes back:** the faults 0.12.0 fixed, among them a connector check that reads any file
  the engine's account can read, dry runs that show a designer an environment's secret values, and
  exports without a source that was never read. Prefer fixing forward.

### Rolling back 0.11.0 to 0.10.2

- **The console's database is restored**, since 0.11.0 changed its schema (66 to 75): `sudo
  syncdctl rollback` does this from the backup taken before the upgrade, and what was done in the
  console since is lost. `--keep-data` is refused.
- **The engine's store** needs no restore. 0.10.2, 0.10.1 and 0.10.0 open it again and go on from
  it, on two conditions:
    - **no unusual change is held:** they refuse a hold reason they do not know. Approve or wait
      out every decision first, until `sudo syncd held` lists no `unusual`;
    - **the configuration has none of 0.11.0's settings:** `anomaly`, `assessment`,
      `engine.replay`, `api.assessment_drafts`, `api.access.approvers`, a DSML `transfer`, a
      resolver's `registry` or `path`, a `relationship` or `affiliation` on a view, `justified_by`,
      `provisional`, or `normalize` as a list. Publish one without them first.
- **On a package install**, install the older package, then `sudo syncdctl restore` the backup
  named `<time>-upgrade-<old>-to-0.11.0`.
- **While you change over**, a 0.11.0 engine works with a 0.10.0 console and a 0.11.0 console with
  a 0.10.0 engine, for status, held changes and publishing. What is new needs both.
- **What comes back:** a connector without a `deletion_threshold` deletes whatever a full read
  does not find. Prefer fixing forward.

### Rolling back 0.10.2 to 0.10.0

Going back to 0.10.0 needs nothing:

- **Nothing is restored for the format's sake.** Neither 0.10.1 nor 0.10.2 changes the store's
  format, the console's schema or the configuration, so `syncdctl rollback --keep-data` is not
  refused for them, and a package downgrade or `helm rollback` to chart 0.10.0 works on the data
  as it is.
- **Approve or settle held deletes of streaming sources first**: a restart of 0.10.0 or 0.10.1
  loses the hold, and the records stay. Prefer fixing forward.

### Rolling back 0.10.0 to 0.9.4

- **The console's database is restored**, since 0.10.0 changed its schema (62 to 66):
  `syncdctl rollback` does this from the backup taken before the upgrade, and what was done in
  the console since is lost: among it the accounts confirmed for self-service and linked to
  their person, and governance's records (see
  [Rolling back once governance is in use](#rolling-back-once-governance-is-in-use)).
  `syncdctl rollback --keep-data` is refused, since 0.9.4's console knows schema 62, and
  `--skip-schema-check` does not get past a schema known to differ.
- **The engine store comes back from the same backup.** The store's format is still 2, but a
  history entry 0.10.0 wrote for a multi-valued attribute that kept more than 16 of its values
  (a large group's members) carries a list that 0.9.4 refuses when it reads the entry
  ("trailing bytes"). The store records no feature for it, so nothing checks for it: never run
  0.9.4 on a store that 0.10.0 has written, by a package downgrade with the store kept or by
  installing 0.9.4 over it. **On a package install**, install the 0.9.4 package, then
  `sudo syncdctl restore` the backup named `<time>-upgrade-0.9.4-to-0.10.0`.
- **The configuration** has no setting 0.9.4 would refuse.
- **What 0.9.4 does again:** single sign-on names accounts by an unverified `email` or by `sub`
  and keeps the first name whatever later tokens say; self-service reset and unlock need no
  confirmation; four-eyes rules compare accounts; a scoped governance administrator can make any
  workgroup an owner; a stop during a full read's deletes can lose the rest of them; a large
  group written in full holds its first 1,000 members until the last add; sign-ins, connections
  and slow clients are not bounded; and the audit records a system's settings change as
  `governance.system.created` again. Prefer fixing forward.
- **On Kubernetes**, restore the console's database dump taken before the upgrade into an empty
  database (drop and create it first), and the engine's volume from the same time, then
  `helm rollback` to chart 0.9.4 (see [On Kubernetes](#on-kubernetes)).

### Rolling back 0.9.4 to 0.9.3

Going back to 0.9.3 needs nothing:

- **Nothing is restored for the format's sake.** 0.9.4 changes neither the store's format nor
  the console's schema, and adds nothing to the store, so `syncdctl rollback --keep-data` is not
  refused for them, and a package downgrade or `helm rollback` to chart 0.9.3 works on the data
  as it is. The configuration has no setting 0.9.3 would refuse.
- **What 0.9.3 does again:** a MySQL or SQL Server stream whose table changes shape panics or
  shifts values; a source that finishes a full read during a full sync's last phase can drop
  what the sync had queued again; a reload accepts a changed Kerberos keytab, which takes effect
  at the next restart; quality listings read the whole view in one call; and the other faults
  0.9.4 fixed come back. Prefer fixing forward.

### Rolling back 0.9.3 to 0.9.2

- **Nothing is restored for the format's sake.** 0.9.3 changes neither the store's format nor
  the console's schema, so `syncdctl rollback --keep-data` is not refused for them, and a
  package downgrade or `helm rollback` to chart 0.9.2 works on the data as it is.
- **The configuration first.** 0.9.2 refuses `auth` and `keytab` on a database connection. Before
  rolling back with the store kept (`--keep-data`, a package downgrade or `helm rollback`),
  publish a configuration without them, with SQL Server logins in their place. A full
  `syncdctl rollback` restores `/etc/syncd` from the backup taken before the upgrade, which had
  none.
- **0.9.2 ignores the new settings** in the store: the thresholds' window (`threshold_window`),
  so the first start of 0.9.2 counts from zero; and a correlation rebuild's state, so a rebuild
  under way is not finished and the hold on its publications' deletes lapses. Let a rebuild end
  before rolling back.
- **What comes back:** `p521` 0.14.0 (RUSTSEC-2026-0662) in the SFTP client of the `dsml`
  connector, and threshold windows kept in memory only. Prefer fixing forward. The Kerberos
  library installed for 0.9.3 can stay.

### Rolling back 0.9.2 to 0.9.1

- **Nothing is restored for the format's sake.** 0.9.2 changes neither the store's format nor
  the console's schema, so `syncdctl rollback --keep-data` is not refused for them, and a
  package downgrade or `helm rollback` to chart 0.9.1 works on the data as it is. A
  configuration 0.9.2 accepts works on 0.9.1.
- **0.9.1 ignores the marks** of whole-entry writes a failed push still owes
  (`push_owed/<publication>/<entity id>`), so it does not write such an entry whole again.
- **What comes back:** the faults 0.9.2 fixed, among them Active Directory passwords sent in
  clear after a failover to a plain-LDAP server, entity history unmasked for a caller naming
  another view, and SCIM and Entra ID creates that take over another person's account on a name
  collision. Prefer fixing forward.
- **Files.** A package file of your own that pins the example custom-functions module needs
  0.9.1's value again (`732b8651…`).

### Rolling back 0.9.1 to 0.9.0

Going back to 0.9.0 needs nothing:

- **Nothing is restored for the format's sake.** 0.9.1 changes neither the store's format nor
  the console's schema, so `syncdctl rollback --keep-data` is not refused for them, and a
  package downgrade or `helm rollback` to chart 0.9.0 works on the data as it is.
- **0.9.0 ignores the new settings** in the store (`resolve_spec/<source>`,
  `last_full_read_mode/<source>`, `config_computed`), and the configuration has none it would
  refuse.
- **What 0.9.0 does again:** it asks about the records with nothing to ask the registry with,
  every `retry_unknown_after`, as it did; it no longer looks through staged records, holds
  removals back or joins two entities of one person; and an entity 0.9.1 holds for a key's
  fingerprint is treated as 0.9.0 treats it when it next changes: its record leaves it and
  waits as `reused` (alone on it, the entity is deleted and its entry deprovisioned). Sort
  such holds out before going back.
- Entities that merged and entries that were removed under 0.9.1 stay as they are, unless the
  store's backup from before the upgrade is restored (`syncdctl rollback` without
  `--keep-data`).

### Rolling back 0.9.0 to 0.8.1

- **The console's database is restored**, since 0.9.0 changed its schema (60 to 62):
  `syncdctl rollback` does this from the backup taken before the upgrade, and everything done in
  the console since is lost: proposals, CSVs of decisions, dismissals, escalation routes and
  tickets, the SCIM `externalId` setting, and governance's records (see
  [Rolling back once governance is in use](#rolling-back-once-governance-is-in-use)). Tickets
  already opened in a ticket system stay open there: close them by hand.
- **The engine store comes back from the same backup.** Use `syncdctl rollback`, not
  `--keep-data`. 0.8.1 opens a 0.9.0 store and passes over the new column families and settings,
  but **once a view has used `precedence.survivorship` with `most_recent`, 0.8.1 cannot read the
  staged records 0.9.0 stamped** ("trailing bytes"). The store's format number does not change
  for it, so the store records it as a feature instead (`record-stamps`: `syncd store-format
  --features`), from the first stamped record on, even once those records change or
  `most_recent` is taken out of the configuration.
- **`syncdctl rollback --keep-data` is refused for 0.8.1**, for two reasons: the console's
  database is at schema 62 and 0.8.1's console knows 60; and, once a view has used
  `most_recent`, the store holds `record-stamps`, which 0.8.1 does not read (0.9.0's `syncdctl`
  compares `syncd store-format --features` with what 0.8.1's `syncd store-format --supported
  --features` lists, and says so). `--skip-schema-check` gets past neither: it applies only when
  the schema cannot be checked (no backup of 0.8.1 records it, or the database does not
  answer).
- **Running 0.8.1 on the current store by other means** (a package downgrade, the store kept):
  only if no view ever used `most_recent`; first publish a configuration without 0.9.0's settings
  (resolvers, `resolve`, `must_agree`, `identity`, `require`, `duplicates`, `survivorship`, the
  new `correlation` settings, `hash_keys`, `adopt.key`), since 0.8.1 refuses settings it does not
  know, and restore the console's database backup.
- **On Kubernetes**, restore the console's database dump taken before the upgrade and the
  engine's volume from the same time, then `helm rollback` to chart 0.8.1 (see
  [On Kubernetes](#on-kubernetes)).

### Rolling back 0.8.1 to 0.8.0

- **The console's database is restored**, since 0.8.1 changed its schema (58 to 60, indexes
  only): `syncdctl rollback` does this from the backup taken before the upgrade, and what was
  done in the console since is lost. `syncdctl rollback --keep-data` is refused, and 0.8.0's
  console does not start on the newer database.
- **The engine store** comes back from the same backup. Its format (2) and the configuration did
  not change: there is nothing to take out of it first.
- 0.8.0's lock-ups come back with it: on a large estate, stay on 0.8.1.
- **On Kubernetes**, restore the console's database dump taken before the upgrade and the
  engine's volume from the same time, then `helm rollback` to chart 0.8.0.

### Rolling back 0.8.0 to 0.7.1

- **The console's database is restored**, since 0.8.0 changed its schema (52 to 58): `syncdctl
  rollback` does this from the backup taken before the upgrade, and everything done in the
  console since is lost, governance's records included (see
  [Rolling back once governance is in use](#rolling-back-once-governance-is-in-use)).
  `syncdctl rollback --keep-data` is refused, and 0.7.1's console does not start on the newer
  database, so a package downgrade needs `syncdctl restore` of that backup too.
- **The engine store** comes back from the same backup, so the store and the database agree.
  Its format is the same (2), and the configuration did not change: there is nothing to take
  out of it first.
- **On Kubernetes**, restore the console's database dump taken before the upgrade and the
  engine's volume from the same time, then `helm rollback` to chart 0.7.1 (see
  [On Kubernetes](#on-kubernetes)).

### Rolling back 0.7.1 to 0.7.0

Neither the console's schema (52) nor the store's format (2) nor the configuration changed, so
nothing is lost:

- **`syncdctl rollback --keep-data`** switches the programs back and keeps everything: the
  engine store, `/etc/syncd` and the console's database, governance's records included.
  `syncdctl rollback` keeps the database too (its schema is the one 0.7.0 had) and restores the
  engine store and `/etc/syncd` from the backup taken before the upgrade.
- **A package install:** install the 0.7.0 package (see [Package installs](#package-installs));
  no restore is needed, since 0.7.0 reads the database and the store as 0.7.1 left them.
- **On Kubernetes**, `helm rollback` is enough (see [On Kubernetes](#on-kubernetes)).

### Rolling back 0.7.0 to 0.6.1

- **The console's database is restored**, since 0.7.0 changed its schema (33 to 52): `syncdctl
  rollback` does this from the backup taken before the upgrade, and everything done in the
  console since is lost, governance's records included. `syncdctl rollback --keep-data` is
  refused, and 0.6.1's console does not start on the newer database, so a package downgrade
  needs `syncdctl restore` of that backup too.
- **The engine store** comes back from the same backup. Its format is the same (2): 0.6.1 would
  open 0.7.0's store and leave the grants alone, but granted access is then no longer enforced,
  and the database cannot stay, so keep both from the backup.
- **0.6.1 refuses 0.7.0's settings.** Where the configuration file is kept (on Kubernetes, the
  file on the engine's volume), publish a configuration without `grants`, `policy_dn`, the
  publications to SQL, JDBC and REST targets and the `external` connectors first.
- **On Kubernetes** there are no 0.6.1 images: `helm rollback` goes back to chart and images
  0.6.0, which have 0.6.1's schema (33) and store format, after the console's database is
  restored (see [On Kubernetes](#on-kubernetes)).

### Rolling back 0.6.1, 0.6.0 or 0.5.5

- **0.6.1 to 0.6.0**: nothing to restore. The schema (33), the store's format (2) and the
  configuration are the same; `syncdctl rollback --keep-data` keeps everything.
- **0.6.0 to 0.5.5**: the schema and the store's format are the same, but 0.5.5 has no `dsml`
  connector. Before rolling back with the store kept, run `syncd reconcile` on an engine with a
  DSML target, which writes out the exports waiting for the end of their interval (0.5.5 ignores
  them), then publish a configuration without the `dsml` connector: 0.5.5 refuses one with it.
- **To 0.5.4**: the console's schema went from 30 to 33, so `syncdctl rollback` restores the
  database backup taken before the upgrade, and what was done in the console since is lost;
  `--keep-data` is refused. The store's format is the same, so a package downgrade followed by
  `syncdctl restore` of that backup, or `helm rollback` after restoring the database, works the
  same way. 0.5.5's fixes go with it.

### Rolling back 0.5.4 to 0.5.2 or 0.5.1

- **The console's database is kept**: 0.5.4 did not change its schema (30).
- **The engine store** is restored from the backup taken before the upgrade by a full `syncdctl
  rollback`. Its format is the same (2) and 0.5.4 adds nothing to it, so `syncdctl rollback
  --keep-data`, a package downgrade and `helm rollback` can keep it.
- **The configuration stays valid**: 0.5.4 adds no settings, only the two warnings.
- **What 0.5.4 changed comes back**: values made of several related entities take their order
  from what happened since the engine started again, and a group's member changes evaluate the
  rules of all its members. Back on 0.5.1, 0.5.2's faster joins and its behaviour changes go too
  ([Upgrading from 0.5.1 or 0.5.2 to 0.5.4](#upgrading-from-051-or-052-to-054)).

### Rolling back 0.5.1 to 0.5.0

- **The console's database is restored**, since 0.5.1 changed its schema (29 to 30). `syncdctl
  rollback` does this from the backup taken before the upgrade; everything done in the console
  since is lost. `syncdctl rollback --keep-data` is refused, and 0.5.0's console does not start
  on the newer database, so a package downgrade or `helm rollback` needs the database restored
  too.
- **The engine store** comes back from the same backup. Its format is the same (2): 0.5.0 would
  open 0.5.1's store and ignore `unique_values/<view>`, but the database cannot stay, so keep
  both from the backup.
- **What 0.5.1 fixed comes back**, the critical fixes included, and so do the configurations and
  the access 0.5.0 allowed ([Upgrading from 0.5.0 to 0.5.1](#upgrading-from-050-to-051)).
  Prefer fixing forward.

### Rolling back 0.5.0 to 0.4.1

- **The console's database is restored**, since 0.5.0 changed its schema (17 to 29). `syncdctl
  rollback` and the upgrade's own backup do this; everything done in the console since the upgrade
  is lost (configuration versions, role assignments, licenses, audit entries). From 0.5.0 the
  restore also drops the database functions a newer release added, so upgrading again after the
  rollback works (before, it failed at migration 0024).
- **The engine store is restored too**: 0.5.0 migrated it to format 2, which **a 0.4.1 engine
  refuses** (`the store has format 2, written by a newer syncd`). `syncdctl rollback` restores
  the backup taken before the upgrade; `syncdctl rollback --keep-data` is refused. With a package
  downgrade or `helm rollback`, restore the store from the backup taken before the upgrade
  first. What happened since is read again from the sources; what 0.5.0 kept in the store
  (password agents and queued changes, previous password keys, group-review timers, the license
  ledger) goes with it: agents enrolled since enroll again.
- **0.4.1 refuses settings it doesn't know.** The configuration file is restored with the store
  on a host. Where it is kept (on Kubernetes, the file on the engine's volume, unless you restore
  the volume), publish a configuration without the settings new in 0.5.0 (`api.access`, `engine.require_signed_config`,
  `engine.license_file`, `engine.wasm_functions`, the `kubernetes` lease, `connection.ca_file`,
  `passwords.allow_cleartext`, `vault`, `aws_secret` and `azure_keyvault` references, the new Entra
  `auth` methods, the `rest` and HR connectors, `unmanaged`, `reviewers`, `placeholder_member`,
  ...). The host settings among them must be removed from the engine's file on its host.
- **A pair.** A pair on the Kubernetes lease goes back to the PostgreSQL lease with chart 0.4.1:
  stop both engine pods first, as for any change of lease kind.

### Rolling back 0.4.1 to 0.4.0

- **The console's database is kept**: 0.4.1 did not change its schema.
- **0.4.0 cannot open sealed password keys.** A full `syncdctl rollback` restores the engine
  store, with the plain key files, from the backup taken before the upgrade. With the store kept
  (`syncdctl rollback --keep-data`, `helm rollback`, or a package downgrade), put the plain files
  back first: copy `password.key` and `password-agent-ca.key` from the upgrade's backup
  (`/var/lib/syncd/backups/<time>-upgrade-0.4.0-to-0.4.1/engine/`) into `/var/lib/syncd/engine/`,
  owner `syncd`, mode 0600; on Kubernetes, from a backup taken before
  the keys were sealed. The keys are the same, so nothing queued is lost. Otherwise the 0.4.0
  engine does not start while password synchronisation is configured.
- **What 0.4.1 fixed comes back**, as described in [Upgrading from 0.4.0 to
  0.4.1](#upgrading-from-040-to-041): among others, `--update` moves an engine back to `default`,
  and `syncdctl backup --to` leaves out the master key and refuses the S3 options.

### Rolling back 0.4.0 to 0.3.0

- **The console's database is restored**, since 0.4.0 changed its schema. Everything recorded in
  the console since the upgrade is lost: configuration versions, accounts, API tokens, webhooks,
  environments, scheduled reports and audit entries. Export what you need first.
- **A full rollback restores the engine store** taken before the upgrade, so what 0.4.0 kept in
  it is gone, and the engine catches up from its checkpoints.
- **With the store kept** (`syncdctl rollback --keep-data`, or `helm rollback`), 0.3.0 opens it,
  but does not act on what 0.4.0 keeps there: staged leaver steps, effective dates, change
  windows, canaries and group expiry wait on timers it ignores, and it knows nothing of held
  changes. A change held by 0.4.0 is applied, or not, by 0.3.0's own rules.
- **0.3.0 refuses settings it doesn't know.** Before rolling back with the store kept, publish a
  configuration without the settings new in 0.4.0 (change windows, thresholds, canaries,
  `mode`, `deprovision`, `passwords.initial`, `group_policy`, `quality`, `packages`,
  `correlation`, `engine.backup`, `engine.ha`, `min_per_entity`, the new connectors, ...).
  Otherwise 0.3.0 refuses to start with it.
- **Take the pair apart first.** 0.3.0 has no HA: stop the passive engine (or turn
  `engine.ha.enabled` off on Kubernetes, as in
  [An active/passive pair](#an-active-passive-pair)) and remove `engine.ha` before rolling back.
- **Audit outputs.** Events sent to Splunk, syslog or the audit file since the upgrade stay
  there, but are gone from the restored database.

### On Kubernetes

```bash
helm rollback syncd -n syncd          # the previous revision
```

`helm rollback` goes back to the previous images and values. It restores no data: the engine's
volume, the console's database and the Secrets stay as the newer release left them, and the
registration Job does not run (it runs after installs and upgrades only). That is enough when the
newer release changed neither the store's format nor the console's schema. Otherwise, restore the
backups taken before the upgrade first: the older engine refuses a store format it cannot read.
See [Backups on Kubernetes](availability-and-sizing.md#backups-on-kubernetes).

From chart 0.12.0 to 0.11.0, and from chart 0.11.0 to 0.10.2, the console's schema changed (75 to
112, and 66 to 75), and an earlier console does not start on the newer database. Stop the console
(`kubectl scale deployment -n syncd syncd-console --replicas=0`), restore its database dump taken
before the upgrade into an empty database (drop and create it first), then `helm rollback`, which
starts the earlier console again. The engine's volume can stay, on the conditions in
[Rolling back 0.12.0 to 0.11.0](#rolling-back-0120-to-0110) and
[Rolling back 0.11.0 to 0.10.2](#rolling-back-0110-to-0102). From chart 0.10.2 to 0.10.0 neither
changed: `helm rollback` is enough.

From chart 0.10.0 to 0.9.4, the console's schema changed (62 to 66), and the store may hold
history entries 0.9.4 cannot read: restore the console's database dump taken before the upgrade
into an empty database (drop and create it first), and the engine's volume from the same time,
then `helm rollback` (see [Rolling back 0.10.0 to 0.9.4](#rolling-back-0100-to-094)).

From chart 0.9.4 to 0.9.3, 0.9.3 to 0.9.2, 0.9.2 to 0.9.1 and 0.9.1 to 0.9.0, neither the
store's format nor the console's schema changed: `helm rollback` is enough. Before going back to
chart 0.9.2 or earlier, publish a configuration without `auth: kerberos` (see
[Rolling back 0.9.3 to 0.9.2](#rolling-back-093-to-092)).

From chart 0.9.0 to 0.8.1, and from chart 0.8.1 to 0.8.0, the console's schema changed (60 to
62, and 58 to 60): restore the console's database dump taken before the upgrade into an empty
database (drop and create it first), and the engine's volume from the same time, then `helm
rollback` (see [Rolling back 0.9.0 to 0.8.1](#rolling-back-090-to-081), which a store kept
after a view used `most_recent` makes necessary, and
[Rolling back 0.8.1 to 0.8.0](#rolling-back-081-to-080)).

From chart 0.8.0 to 0.7.1, the console's schema changed (52 to 58): restore the console's
database dump taken before the upgrade into an empty database (drop and create it first), and
the engine's volume from the same time, then `helm rollback` (see
[Rolling back 0.8.0 to 0.7.1](#rolling-back-080-to-071)).

From chart 0.7.1 to 0.7.0 (the chart from the tag, or chart 0.6.0 with the 0.7.0 images),
neither changed: `helm rollback` is enough (see
[Rolling back 0.7.1 to 0.7.0](#rolling-back-071-to-070)).

From 0.7.0 (the chart from the tag, or chart 0.6.0 with the 0.7.0 images) to chart 0.6.0, the
console's schema changed (33 to 52): restore the console's database dump taken before the upgrade
into an empty database (drop and create it first), and the engine's volume from the same time,
so that the store and the database agree. The store's format is the same (2): where the volume
is kept, publish a configuration without 0.7.0's settings first, since 0.6.0 refuses them (see
[Rolling back 0.7.0 to 0.6.1](#rolling-back-070-to-061)).

From chart 0.5.4 to 0.5.2 or 0.5.1, neither changed: `helm rollback` is enough (see
[Rolling back 0.5.4 to 0.5.2 or 0.5.1](#rolling-back-054-to-052-or-051)).

From chart 0.5.1 to 0.5.0, the console's schema changed (29 to 30): restore the console's
database dump taken before the upgrade into an empty database (drop and create it first). The
store's format is the same (2); restore the engine's volume from the same time too, so that the
store and the database agree (see [Rolling back 0.5.1 to 0.5.0](#rolling-back-051-to-050)).

From chart 0.5.0 to 0.4.1, both changed: restore the console's database dump taken before the
upgrade into an empty database (drop and create it first), and the engine's store from a backup
taken before the upgrade (`syncd restore --from ... --replace` with the engine scaled to 0, or a
volume snapshot), since 0.4.1 refuses the format-2 store. A store restored with `syncd restore`
leaves the configuration file on the volume as it is: publish a configuration without 0.5.0's
settings first (see [Rolling back 0.5.0 to 0.4.1](#rolling-back-050-to-041)).

From chart 0.4.1 to 0.4.0, neither changed, but put the plain password key files back on the
engine's volume first if the keys were sealed (see
[Rolling back 0.4.1 to 0.4.0](#rolling-back-041-to-040)).

From chart 0.4.0 to 0.3.0, the console's schema changed: restore the console's database dump
into an empty database (drop and create it first). `pg_restore --clean` alone leaves the tables
0.4.0 added. Publish a configuration without 0.4.0's settings first, as above, since the
configuration file on the engine's volume is kept.

## Store format

The engine store has a format: a number for the layout of its data. `syncdctl status` shows it,
and `syncd store-format` prints it (`--supported`: the newest format this `syncd` reads).

- A release that changes the format says so in its release notes. When its engine first starts on
  an older store, it migrates the store before anything else, and logs each step
  (`migrating the store`, then `store migrated`).
- A migration that stops part way (a crash, a power cut) starts again at the next start; the store
  keeps its old format until the migration completes.
- A store migrated by a newer release cannot be read by an older one. The older engine refuses to
  start: `the store has format N, written by a newer syncd`. `syncdctl rollback` restores the
  backup taken before the upgrade; `syncdctl restore` and `syncd restore` refuse a backup whose
  store the installed release cannot read.
- A large store can take longer to migrate than the upgrade waits for the engine to be healthy.
  For such an upgrade, set `SYNCD_HEALTH_TIMEOUT` (seconds; 120 by default up to 0.11.0, 600 from
  0.12.0) as the release notes suggest.

Stores written by 0.2.1 and older record no format: they are format 1. 0.3.0 started recording
it. **0.5.0 moved it to format 2**, which keeps a link from each source record to its entity for
every view that reads it, where format 1 kept one for all views; 0.5.0 and newer migrate a
format-1 store at their first start, and 0.4.1 and older refuse a format-2 one. 0.5.1 to 0.9.0
keep format 2, and so do 0.9.1 to 0.9.4, which add settings only (0.9.2 the marks of
whole-entry writes a push owes, 0.9.3 the thresholds' window and a correlation rebuild's state)
and no feature. 0.10.0 keeps format 2 too, but **adds, without changing the format or recording
a feature,** a list at the end of a history entry for a multi-valued attribute that kept more than 16 of its
values (the values that went and came, not both whole lists), which 0.9.4 and older refuse
("trailing bytes"): go back from 0.10.0 with the backup the upgrade took (see
[Rolling back 0.10.0 to 0.9.4](#rolling-back-0100-to-094)). 0.10.1, 0.10.2, 0.11.0 and 0.12.0 keep
format 2, and 0.10.x opens the store of 0.11.0 or 0.12.0 again, on one condition: 0.11.0 adds a
hold reason, `unusual`, which 0.10.x refuses while a change is held for it (see
[Rolling back 0.11.0 to 0.10.2](#rolling-back-0110-to-0102)). New column families, such as those
0.4.0 adds, 0.5.1's `unique_values/<view>`, 0.7.0's grants, 0.9.0's resolver answers and
identity ledger and 0.11.0's two for replay, are not a format change: an older release passes
over them. 0.9.0 also adds, without changing the format, an optional section at the end of a
staged record (the instants its values changed, written once a view uses
`precedence.survivorship: most_recent`), which 0.8.1 cannot read ("trailing bytes"). The store
records such an addition as a **feature** when it first writes it, and keeps that record: `syncd
store-format --features` lists those a store holds (`record-stamps`), `syncd store-format
--supported --features` those a release reads (0.8.1 and older list none), and from 0.9.0
`syncdctl rollback --keep-data` refuses a store holding one the older release does not read (see
[Rolling back 0.9.0 to 0.8.1](#rolling-back-090-to-081)).

## Uninstall

```bash
sudo syncdctl uninstall               # keeps /etc/syncd and /var/lib/syncd
sudo syncdctl uninstall --purge       # removes them, the backups and the service accounts too
```

Both stop and disable the services, remove the units, the command links and `/opt/syncd`. `--yes`
asks no questions. Neither drops the console's database (nor the `syncd_lease` table of a pair):
drop it yourself (`DROP DATABASE syncd_console`) if you no longer need it. Off-host backups stay
where they were written.

On Kubernetes, see [Uninstall with Helm](#helm-uninstall).

Package installs are removed with the package manager (`apt remove syncd`, `dnf remove syncd`).
That stops and disables the services; `/etc/syncd` and `/var/lib/syncd` stay.

## First start checklist

- [ ] You verified the download: `sha256sum -c SHA256SUMS --ignore-missing`, and for a signed
      release `gpg --verify SHA256SUMS.asc SHA256SUMS` against the release key's fingerprint
      (0.5.0 to 0.11.0 are unsigned).
- [ ] `sudo syncdctl status` shows the engine `active, control API answers` and the console
      `active, http://127.0.0.1:8080 answers`.
- [ ] The console is served over HTTPS (its own certificate, or nginx with
      `CONSOLE_TRUSTED_PROXIES`), and `console.env` sets `CONSOLE_PUBLIC_URL`.
- [ ] `sudo syncdctl status` shows when the control API's certificates expire.
- [ ] You signed in as `admin` and changed the one-time password.
- [ ] A license is installed, or requested with the installation id from the **License** page
      before the evaluation and grace period run out (see [The license](#the-license)).
- [ ] `sudo syncd status` says `control API access: strict` (an upgraded host: `sudo syncdctl
      api-access strict`, then import the running configuration in the console).
- [ ] `/var/lib/syncd/console/master.key` is backed up somewhere safe (see
      [Operator guide](operator-guide.md#the-master-key)).
- [ ] `sudo syncd status` does not say that [exports wait](change-safety.md#exports-wait) for a
      source's first full read (from 0.12.0).
- [ ] The secrets your configuration refers to are in `/etc/syncd/engine.env`, and
      `sudo syncd test-connection <connector>` connects for each connector.
- [ ] Monitoring is set up: `api.metrics_listen` and the shipped alert rules (see
      [Operator guide](operator-guide.md#monitoring)).
- [ ] The audit trail reaches your SIEM, through the journal or the `ENS_AUDIT_*` outputs.
- [ ] With password synchronisation, the keys are sealed: `sudo syncd status` says `password
      keys: sealed with the passphrase`, and the passphrase is kept apart (see
      [The password keys](operator-guide.md#the-password-keys)).
- [ ] Backups leave the host: `engine.backup` on a schedule, or `sudo syncdctl backup --to
      <dir or s3://...>`, and you have taken a first one.

On Kubernetes: the images and the chart are verified with cosign; the engine pod `syncd-engine-0`
is ready and `kubectl -n syncd exec syncd-engine-0 -- syncd status` answers; the registration Job
finished (`syncd-register` is deleted once it succeeds; a failed one stays, for `kubectl logs`);
you signed in through the Ingress and changed the password; a license is installed (the License
page, or `console.license.existingSecret`); the `syncd-console` Secret is backed up; the engine Secret holds the configuration's secrets; with password synchronisation, the
passphrase Secret is set (`engine.passwordKeyPassphrase`) and kept apart; the ServiceMonitor (or a scrape job of
your own) reads port 9464 and the PrometheusRule is loaded; `engine.backup` writes to S3.
