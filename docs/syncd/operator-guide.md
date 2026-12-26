# Operator guide

This guide covers running syncd day to day: the services, starting and stopping them, checking
health, reading logs, the `syncd` and `syncdctl` commands, who may use the control API, held
changes, unmanaged entries, backups, the support bundle, an active/passive pair, the files of an
air gap, monitoring, certificates, the master key and the password keys. It describes syncd 0.8.1
(tag `v0.8.1`, commit `f102341`), 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`), marked "from 0.9.0",
0.9.1 (tag `v0.9.1`, commit `7919791`), marked "from 0.9.1", 0.9.2 (tag `v0.9.2`, commit
`fb61cab`), marked "from 0.9.2", 0.9.3 (tag `v0.9.3`, commit `5379f8b`), marked "from 0.9.3",
0.9.4 (tag `v0.9.4`, commit `d124a62`), marked "from 0.9.4", 0.10.0 (tag `v0.10.0`, commit
`987581d`), marked "from 0.10.0", 0.10.2 (tag `v0.10.2`, commit `021e3bd`), 0.11.0 (tag
`v0.11.0`, commit `feca3d6`, the latest release published), marked "from 0.11.0", and 0.12.0
(commit `aab2c74`, not yet tagged or published at the time of writing, 26 December 2026), marked
"from 0.12.0".
[Running on Kubernetes](#running-on-kubernetes) covers the same for the Helm chart.
Installing and upgrading are in [Installation](install.md); the license is in
[Licensing](licensing.md); what to do when something goes wrong is in
[Troubleshooting](troubleshooting.md).

0.5.5 changes how some things behave day to day: control commands are refused, rather than
queued, while the engine exports after its initial load, releases held changes, writes back
after an outage or delivers queued passwords ([Commands](#commands)); systemd waits longer
between restarts ([Start, stop and status](#start-stop-and-status)); `syncdctl backup --to
--keep` prunes only once the new backup is whole ([Off-host backups](#off-host-backups)); and
the console's `/healthz` names a background task that keeps failing, with `/livez` for probes
([Health checks](#health-checks)). It also brings `syncdctl register`, which finishes an
installation that did not finish. 0.6.0 adds the `dsml` connector for air gaps
([DSML files across an air gap](#dsml-files-across-an-air-gap)). 0.6.1 fixes the installer:
`openssl`'s errors are shown, and finishing an installation issues the certificates and installs
the units a first run did not.

0.7.0 adds [governance](governance.md) to the console, and to the engine what governance asks of
it: grants the console sends and the engine enforces, inventories of its targets for the
entitlement catalog, and password reset and unlock. For an operator that means new commands
(`syncd grants`, `syncd inventory`, `syncd password reset`, `unlock` and `policy`, and
`syncd connector-test`; see [Commands](#commands)), new control API calls with their tiers
([Control API access](#control-api-access)), the console's database at schema 52 (33 before),
and the evaluation's `license:` line in `syncd status` ending with the pack `governance`
([Upgrading from 0.6.1 to 0.7.0](install.md#upgrading-from-061-to-070)). The
engine's store keeps its format (2) and gains a **generation**: after a restore or an HA
takeover the console sees it change and sends the engine every grant again by itself
([Backups](#the-console-and-the-engine-at-different-points), [Failover](#failover)). On
Kubernetes the 0.7.0 images are published, but not chart 0.7.0 ([Upgrades](#upgrades)). The
engine's governance work was tested end to end against OpenLDAP 2.6, Samba Active Directory (reset
and unlock) and the project's stand-ins, not yet against a real Active Directory, Entra tenant,
hosted SCIM application, ServiceNow or Jira.

0.7.1 changes nothing for operators. 0.8.0 fixes the defects a review of governance found and
reworks the governance pages ([Upgrading from 0.7.1 to 0.8.0](install.md#upgrading-from-071-to-080)).
For an operator: the console's database goes from schema 52 to 58; the engine answers every
removal of a grant, so upgrade the console and the engines together; `syncd-console governance
redeliver` and a redelivery after a new store generation send a revocation the engine has
already carried out as a remove, not again ([The console and the engine at different
points](#the-console-and-the-engine-at-different-points)); the governance clock logs a step
that fails and goes on with the others ([Logs](#logs)); and removing an engine that governance
has records for is refused unless forced, which leaves the engine's grants in its store (see
[Governance](governance.md#removing-an-engine)).

0.8.1 fixes lock-ups and slowdowns under load ([Upgrading from 0.8.0 to
0.8.1](install.md#upgrading-from-080-to-081)). For an operator: the console's database goes from
schema 58 to 60 (indexes only); the console answers `503` "busy" rather than waiting without
end (scripts should retry it); saving a configuration starts a full sync only when the rules
compute something different; a full sync or a reconciliation answers saving a configuration,
applying grants and inventory reads between its pages ([Commands](#commands)); a source that
stops sending rows fails after 10 minutes; and `syncd status` and the metrics taken from it can
be up to a second late.

0.9.0 adds the [master user record](master-user-record.md) ([Upgrading from 0.8.1 to
0.9.0](install.md#upgrading-from-081-to-090)): registry resolvers and their health in
`syncd status`, waiting reasons, the identity ledger, survivorship, four-eyes decisions,
escalation tickets, ID checks, in-source duplicates, hashed keys and a first-load dry run. For an
operator that means new commands ([Commands](#commands)), new control API calls with their tiers,
new metrics and eight alert rules ([Monitoring](#monitoring)), the console's database at schema
62, and a rollback that must restore the store once a view uses `most_recent`
([Rolling back 0.9.0 to 0.8.1](install.md#rolling-back-090-to-081)).

0.9.1 fixes faults of the master user record and gives an operator what was missing
while they happened ([Upgrading from 0.9.0 to 0.9.1](install.md#upgrading-from-090-to-091)).
For an operator: `syncd status` shows a line per source under `resolvers:`, and when a scheduled
scrape reads next ([Health checks](#health-checks)); three new commands, `syncd resolver ask`,
`syncd correlation explain` and the rehearsal `syncd dry-run existing` ([Commands](#commands)),
with their control API calls and tiers; seven metrics and one alert rule,
`SyncdRegistryHeldNotAsked` ([Monitoring](#monitoring)); and a restart with an edited
`engine.yaml` may now run a full sync before the sources start
([Start, stop and status](#start-stop-and-status)). The store's format, the console's database
schema (62) and the configuration are unchanged, and the console shows nothing new.

0.9.2 is for a target that lost its data, and fixes what a review of the whole engine found
([Upgrading from 0.9.1 to 0.9.2](install.md#upgrading-from-091-to-092)). For an operator: a
write that meets an entry missing from the target adds it again, and `syncd push` writes a
publication's entries to its target again, in full, from the command line or the console
([Commands](#commands)); `syncd validate` refuses connector, view, publication and computed
group names that are empty or hold `/` or NUL, and an Active Directory publication that sets
passwords over a plain-LDAP URL, failover URLs included, without `starttls`; and a long pass
(a push, a reconciliation, a full sync, a drift check) stops at its next page once the engine
lost the lease of its pair ([Failover](#failover)). The store's format (2) and the console's
database schema (62) are unchanged; the control API gains fields and the run kind `push`.

0.9.3 is a security update with three additions
([Upgrading from 0.9.2 to 0.9.3](install.md#upgrading-from-092-to-093)). For an operator: the
thresholds carry their count across a restart ([Start, stop and status](#start-stop-and-status));
`syncd correlation rebuild` rebuilds a view's correlation and `syncd discard --all` clears dead
letters in bulk ([Commands](#commands)), with the control API call `RebuildView` at the
`configure` tier ([Control API access](#control-api-access)); a SQL Server connection can sign in
with Kerberos; and the engine links the system's Kerberos library (`libgssapi_krb5.so.2`): the
`.deb` depends on `libgssapi-krb5-2`, the `.rpm` on `krb5-libs`, the image carries it, and
`syncdctl upgrade` refuses a host installed from the bundle that lacks it, naming the package.
The store's format, the console's database schema (62) and the configuration are unchanged.

0.9.4 is a stability and throughput release
([Upgrading from 0.9.3 to 0.9.4](install.md#upgrading-from-093-to-094)). For an operator: a MySQL
or SQL Server stream whose table changed shape reads again with the new columns ([Logs](#logs));
`syncd quality --list` reads a bounded number of entities per call and ends a listing cut short
with the position to go on from ([Commands](#commands)); a reload that changes the Kerberos
keytab is refused ([Start, stop and status](#start-stop-and-status)); the passive engine of a
pair reloads the CA and secrets only when a new snapshot arrives, and a takeover no longer waits
for a snapshot pull in flight ([High availability](#high-availability)); and the control API's
gRPC servers send HTTP/2 keepalives and allow at most 256 TLS handshakes in progress. The store's
format, the console's database schema (62) and the configuration are unchanged.

0.10.0 brings the fixes of a full-stack audit
([Upgrading from 0.9.4 to 0.10.0](install.md#upgrading-from-094-to-0100)). For an operator: new
engine metrics and alerts for the run loop, the data directory's space and the store's health,
and metrics of the console's own ([Monitoring](#monitoring)); `syncd lineage` and `syncd identity
history` show a large group's change as "removed X, added Y" ([Commands](#commands)); a failing
rule is logged a few times a minute rather than for every entity ([Logs](#logs)); the console's
packaged unit sets `LimitNOFILE=8192`, `MemoryMax=2G` and `OOMScoreAdjust=500`
([What runs where](#what-runs-where)); and on Kubernetes the engine requests the memory it is
limited to ([Running on Kubernetes](#running-on-kubernetes)). The store keeps format 2, but going
back to 0.9.4 takes the upgrade's backup; the console's database goes from schema 62 to 66.

0.10.2 is a correction release
([Upgrading from 0.10.0 to 0.10.2](install.md#upgrading-from-0100-to-0102)); 0.10.1, which it
contains, has no files to install. For an operator: deletes held on a streaming source stay held
until they are approved ([Change safety](change-safety.md#deletes-held-on-a-streaming-source)),
and `syncd correlation explain` says more about a record that waits. The console's schema stays
at 66.

0.11.0 ([Upgrading from 0.10.2 to 0.11.0](install.md#upgrading-from-0102-to-0110)) brings, for an
operator: the engine's health in one word at the top of `syncd status`
([Health checks](#health-checks)); [replay and explanation](replay.md) of the past; the
[read-only assessment](assessment.md); [unusual changes held for a decision](change-safety.md#holding-unusual-changes),
with `syncd reject`; a guard on
[every full read](change-safety.md#every-full-read-has-a-guard); a list of the sources that must
send their data again after a takeover or a restore ([Failover](#failover)); `syncd approve
"reread ..."`, which reads one source in full again, and more commands ([Commands](#commands));
and simulations at the `operate` tier ([Control API access](#control-api-access)). The console's
database goes from schema 66 to 75.

0.12.0 ([Upgrading from 0.11.0 to 0.12.0](install.md#upgrading-from-0110-to-0120)) brings, for an
operator: no export until a new source was read once
([Change safety](change-safety.md#exports-wait)); seven new alerts, two of them for the console,
and rules that keep several installs apart ([Monitoring](#monitoring)); a longer wait of
`syncdctl` for a new release ([syncdctl commands](#syncdctl-commands)); and many repairs of S3
backups and restores ([Backups](#backups)). The console's database goes from schema 75 to 112.
The store keeps format 2 in all of these.

## What runs where

| Process | systemd unit | Runs as | Listens on |
|---|---|---|---|
| Engine (`syncd run`) | `syncd.service` | `syncd` | Control API (gRPC, mutual TLS): `127.0.0.1:7443`. The control socket `/run/syncd/control.sock`, when `api.control_socket` is set. Prometheus metrics, when `api.metrics_listen` is set (for example `127.0.0.1:9464`). The password agents' ingest listener, when `passwords.ingest` is set (for example `0.0.0.0:7445`; from 0.5.0 on both engines of a pair, the passive one forwarding to the active one). The listeners of any `debezium` connectors |
| Console (`syncd-console serve`) | `syncd-console.service` | `syncd-console` | `127.0.0.1:8080` (`CONSOLE_LISTEN`): plain HTTP, or HTTPS when given `CONSOLE_TLS_CERT` and `CONSOLE_TLS_KEY`; from 0.10.0 its metrics on `CONSOLE_METRICS_LISTEN`, when set. From 0.10.0 the unit sets `LimitNOFILE=8192` (the console serves at most `CONSOLE_MAX_CONNECTIONS`, 512, connections), `MemoryMax=2G` and `OOMScoreAdjust=500`: past 2G the kernel ends the console and systemd starts it again, and when memory is short anyway the kernel ends the console before the engine. From 0.12.0 the unit gives a stop 45 seconds (`TimeoutStopSec`, 30 before): requests under way get 15, versions just saved 10 to reach Git, the rest 5 |
| nginx *(optional, you install it)* | `nginx.service` | nginx | 443 (HTTPS) and 80 (redirect), in front of the console |
| PostgreSQL | your PostgreSQL service | postgres | The console's database, and the lease of an HA pair. On this host or elsewhere |
| JDBC bridge, Debezium Server *(optional)* | yours | yours | See [Installation](install.md#the-jdbc-bridge) |

There is one engine per host, and it is the only writer of its store, `/var/lib/syncd/engine`. The
console reaches it only through the control API. The console's unit starts after `syncd.service`
and `postgresql.service`. From 0.4.0 two engines on two hosts can form an
[active/passive pair](#high-availability); each still has a store of its own.

The console reaches out too, when you set it up to: the audit outputs (Splunk, syslog), webhook
receivers and the pre-publish hook, a mail relay for scheduled reports and group reviews, a Git
server for Git sync, a SAML identity provider's metadata (when given as a URL) and the OCSP responders and CRLs of
certificate sign-in, and a KMS when its master key is wrapped by one; from 0.7.0, with
governance, also the ticket systems of manual systems (ServiceNow, Jira or a webhook receiver)
and connected products (the RSA operations portal, CertAlert). The engine reaches S3 or a
backup directory for [off-host backups](#off-host-backups), and from 0.5.0 a Vault, AWS Secrets
Manager or Azure Key Vault when its configuration refers to secrets there (`vault`,
`aws_secret`, `azure_keyvault`), or a KMS that wraps its password-key passphrase; from 0.6.0 also
the SFTP server of a [`dsml` connector](connectors.md#dsml-files-air-gap). Nothing calls a
licensing service: a license is a file checked offline (see [Licensing](licensing.md)).

Both units run with systemd's sandboxing: `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`,
`NoNewPrivileges`, no capabilities, a system-call filter, and write access only to their own
directories (`/var/lib/syncd/engine` and `/etc/syncd/engine` for the engine, and `/run/syncd`,
which its unit creates and removes when it stops; `/var/lib/syncd/console` for the console, and
from 0.5.1 `/var/log/syncd`, which its unit creates for an `ENS_AUDIT_FILE`, owned by
`syncd-console`, mode 0750). The engine may use 80% of the host's memory (`MemoryMax=80%`) and
65 536 open files.

Any other directory a service must write needs a drop-in that names it: a directory for scheduled
backups (`engine.backup.to`), from 0.6.0 the directory of a `dsml` connector on this host (a
target writes there, and a source with `after_read: delete` or `move` too), an audit file
outside `/var/log/syncd`, or `CONSOLE_REPORTS_SHARE_DIR`. Without one the writes fail with
`Read-only file system`. `sudo systemctl edit syncd` (or `syncd-console`) opens one; put in it

```ini
[Service]
ReadWritePaths=/srv/syncd-reports
# for a network file system, also: [Unit] RequiresMountsFor=/srv/syncd-reports
```

then restart the service. The directory must exist, or the service does not start. From 0.5.1
`syncdctl ha init --lease-path` and `ha join` write the one a lease file needs
(`/etc/systemd/system/syncd.service.d/ha-lease.conf`).

## Start, stop and status

```bash
sudo systemctl start syncd syncd-console
sudo systemctl stop syncd-console syncd
sudo systemctl restart syncd               # after editing engine.env or engine.yaml by hand
sudo systemctl restart syncd-console       # after editing console.env
systemctl status syncd syncd-console
sudo syncdctl status                       # releases, services, health, store format, certificates, backups
sudo syncd status                          # what the engine is doing
```

- **Restarts.** Both units restart on failure (`Restart=on-failure`). From 0.5.5 the first restart
  comes after 10 seconds, and the wait grows over six failures in a row to 5 minutes
  (`RestartSec=10`, `RestartSteps=6`, `RestartMaxDelaySec=300`), instead of every 5 seconds for
  ever. The last two need systemd 254 or newer: older systemd (RHEL 8 and 9, Debian 12,
  Ubuntu 22.04) logs that it does not know them and waits 10 seconds each time. The units have
  no start limit (`StartLimitIntervalSec=0`), so a service whose database or directory is down
  starts again once it is back. `syncdctl` still clears a failed state (`systemctl
  reset-failed`) before its own starts and restarts; upgrades install the new units.
- **Stopping the engine is safe.** It stops between pages, within seconds; systemd waits up to 90
  seconds (`TimeoutStopSec=90`). A full sync in progress resumes where it stopped at the next
  start, and each source carries on from its last committed checkpoint. A backup under way
  finishes first; from 0.5.5 a stop waits at most 30 seconds for a backup or a snapshot. From 0.12.0
  a backup under way has 25 seconds to end, then gives up and removes what it wrote; the next
  one is taken a minute after the start. Also from
  0.5.5 a drift check, an unmanaged-entries pass, a dead-letter retry and a history prune stop
  between pages, and the export after an initial load that a stop cuts short is still owed at the
  next start. The active engine of a pair gives its lease up, so the passive one takes over
  at once.
- **A source's first read** (a new source, or the first read after a view is added) is the
  slowest thing the engine does with a source: each record is matched against the view's join
  index on one core, and from 0.5.2 the entities it joins or projects are recomputed in batches
  on every core. On 4 vCPU a joining source loads at about 50,000-75,000 records a second; one
  whose records each find a few dozen people (a join on a surname alone) at about 12,000. Load the
  projecting source first, join on unique keys, and leave records that can never match out at
  the source (see [Joins and first reads](availability-and-sizing.md#joins-and-first-reads) and
  [Troubleshooting](troubleshooting.md#the-engine-at-work)). A later full read with nothing changed
  is quick: from 0.5.2 a record waiting for review is matched again only when the entities its
  keys find, or its source's joins, changed.
- **What needs a restart.** Changes to `console.env` and `engine.env`, and hand edits to
  `engine.yaml`. A configuration published from the console needs none: the engine reloads with it
  (see [Admin guide](admin-guide.md)). `engine.cache_mb` takes effect only when syncd restarts.
  So does the Kerberos keytab SQL Server connections sign in with (from 0.9.3): the engine sets
  it for the process when it starts. From 0.9.4 a published configuration or reload that
  changes it (another keytab, the first one, or going back to the system's credentials) is
  refused, `the Kerberos keytab can only be changed with a restart`; 0.9.3 took it and could
  not use it.
- **Thresholds across a restart** (from 0.9.3). The deletion, modification and add thresholds
  judge everything that changes between two moments when the sources are quiet as one change.
  Each commit that counts a delete, a modification or an add stores the counts, and a start
  carries on with them when they changed less than an hour before: the log says `thresholds:
  carrying on with the last run's window (an approval given in it is not kept)`, with each
  publication's counts. So a mass change streamed across a restart (an upgrade, a crash, a
  reload) is judged whole; before 0.9.3 each half was judged alone. An approval is not carried
  on: what the same change still brings after the restart is held again and needs `syncd
  approve` again. A window older than an hour and a single pass (`syncd run --once`) start from
  zero; so does one after an HA takeover up to 0.10.2, and from 0.11.0 the engine that takes over
  carries on with the counts in the snapshot. See
  [Change safety](change-safety.md#modification-and-add-thresholds).
- **A restart with an edited `engine.yaml` may run a full sync** (from 0.9.1). Up to
  0.9.0 a file edited on the host and loaded by a restart is never recomputed: an entity keeps
  what the old rules made of it until its records change, or `syncd full-sync` is run by hand.
  From 0.9.1 the engine compares what the file computes with what it last ran with, and when
  they differ runs a full sync before it starts the sources. The log says `the configuration
  file computes differently from the one the engine last ran with: running a full sync`.
    - **How long.** As any full sync: about 9 s at a million entities on 4 vCPU, growing
      linearly with the store, longer with rules that read many other entities; the
      reconciliation that follows takes about 6 s at that size. The sources start when it is
      done, so changes at the sources wait that long; with resolvers, the registry is asked
      meanwhile.
    - **How to watch it.** `syncd status` always answers and shows `busy: <activity> (for ...)`;
      `SyncdEngineBusy` fires after an hour. Stopping the engine is safe: the full sync goes on
      at the next start.
    - **What starts none.** The same file; comments and layout; the `api` and `passwords`
      sections; the engine's own settings (intervals, history, cache, backup, HA, signing keys,
      the license file); a connector's `deletion_threshold`; when a source object is read
      (`interval_secs`, `full_interval_secs`, `poll_interval_secs`, `schedule`,
      `schedule_zone`); a source's connection and a target's credentials; a resolver's tuning.
      Anything else may: rules, mappings, objects (an object's `mode` included), views,
      publications and their thresholds, a target's address.
    - **When it does not compare.** The restart of an upgrade (the first start of 0.9.1
      included) records what the configuration computes and recomputes nothing, whatever the
      file says. An engine of an HA pair starts no full sync for this (every start of one is a
      takeover; it warns in the log). A single pass (`syncd run --once`) compares nothing. In
      these cases run `syncd full-sync` after editing the file, or publish the configuration.

`syncdctl status` prints:

```text
release:   0.7.0
previous:  0.6.1
engine:    active, control API answers
store:     format 2 (syncd 0.7.0 reads up to 2)
console:   active, http://127.0.0.1:8080 answers
certificates: valid until Nov  4 10:15:00 2036 GMT (ca.crt expires first)
users:     https://syncd.example.com
backups:
  /var/lib/syncd/backups/20261127T101500Z-upgrade-0.6.1-to-0.7.0
```

From 0.5.5, on a host whose installation did not finish (installed with `--no-start`, or a first
start or run that failed), a line follows `release:`: `install:   NOT FINISHED (the engine is not
registered in the console): syncdctl register`. See
[Finishing an installation](#finishing-an-installation). A backup directory without its `info`
file, left by a backup that did not finish, is listed as `(incomplete: not a backup; remove it)`.

The `backups:` it lists are the host-local ones. Off-host and scheduled backups show in
`syncd status` (`backups:` line, below). `syncdctl status` says nothing of the license or of
control API access: `sudo syncdctl license status` and `sudo syncdctl api-access status` do (see
[syncdctl commands](#syncdctl-commands)).

## Health checks

| Check | Answers |
|---|---|
| `curl -s http://127.0.0.1:8080/healthz` | `ok` while the console runs and its background tasks work. No sign-in needed. From 0.5.5 it answers 503 with `unwell` and a line per background task (`mail outbox`, `webhook sender`, `engine status watcher`, `scheduled reports`, `git sync`, the audit outputs, ...) that is waiting to start again, has stopped three times in 10 minutes, or says it cannot work (`webhook sender: its TLS configuration does not load: ...`): point monitoring at it. It does not check the database or the engine themselves. With the console's own HTTPS, `curl -sk https://127.0.0.1:8443/healthz` (its address), as `syncdctl` does from 0.5.1 |
| `curl -s http://127.0.0.1:8080/livez` | New in 0.5.5: `ok` while the console serves requests, whatever its background tasks do. For probes and load balancers, so that a setting the console cannot use (a mail server, a webhook CA file) does not take its pages out of service. The Helm chart's probes use it |
| `sudo syncd status` | The engine answers on its control API, with the state of each source and publication. It always answers, even while the engine is busy (in strict mode, to the control socket and to a certificate listed under any tier of `api.access`) |
| `sudo syncdctl status` | Both of the above, as `syncdctl` checks them during installs and upgrades |
| `GET /metrics` | The engine answers scrapes, when `api.metrics_listen` is set. `up{job="syncd"}` in Prometheus |
| The console's engine page | The same status as `syncd status`, live |

`certificates:` names the control API certificate that expires first, and from 60 days before
says `EXPIRES WITHIN 60 DAYS, renew with syncdctl renew-certs` (see [Certificates](#certificates)).

`syncd status` shows, for each source, its mode, state (`starting`, `reading`, `streaming`, `idle`,
`RETRYING`, `FAILED`; from 0.9.1, `scheduled`), the changes received, its checkpoint,
restarts, the next try and the last error (and, for a REST source, `throttled=`; for a PostgreSQL stream whose table was truncated,
`warning: truncated at the source ...; read in full, N rows remain`). For each publication it
shows its target and dead letters, the last drift check and the last unmanaged-entries pass. Then
any unreachable target, deletes held back by a threshold, what the engine is busy with, and
running totals. From 0.5.5 the engine publishes its status at most every 250 ms while source
events keep coming, and at once when they stop: what `syncd status` and the console show may be
that much behind. It also shows:

| Line | What it says |
|---|---|
| `engine 0.7.0  up 3d2h  fips off`, `configuration version ...` | The version, uptime, FIPS mode and the configuration running |
| `health: healthy`, `catching up`, `held: waits for an approval` or `needs an operator`, then a reason per line | From 0.11.0, at the top: the engine as a whole. The worst state wins, and every reason is listed. See [The engine's health](#the-engines-health) |
| `recovery required: cdc/person since 1h30m ago: ... (once it was sent again: syncd approve "recovery cdc/person")` | From 0.11.0. A source that does not send again by itself what the engine lost in a takeover or a restore (Debezium). See [Failover](#failover) |
| `writes: stopped: this engine is passive: the active engine writes` | From 0.11.0. Why this engine may not write now: it is passive, or its lease was not renewed |
| `exports wait for the first full read of <connector/object>; every publication is reconciled once it ends` | From 0.12.0. Nothing is written to any target until a source this engine never read has been read in full. See [Exports wait for a new source's first read](change-safety.md#exports-wait) |
| `dead_letters=3 (of which 1 of unknown outcome: check the target, then syncd retry --publication people_out --entity <id>)` | From 0.11.0, on a publication's line. An add the target may or may not have made: see [Troubleshooting](troubleshooting.md#the-engine-at-work) |
| ``baselines: enforce, holding what `hold` names: 9 normal, 1 unusual, 0 planned, 2 learning``, then a `decision` | From 0.11.0, with `anomaly`: how the publications' changes compare with their usual, and the decisions that wait. See [Holding unusual changes](change-safety.md#holding-unusual-changes) |
| `target <name> UNREACHABLE (since ... ago); failed exports wait in the dead-letter queue (a DSML target keeps its exports for the next file it writes)` | A target the engine cannot reach. The last part, in brackets, is new in 0.6.0; a script matching `target <name> UNREACHABLE` is unaffected. A `dsml` target that cannot write its file keeps the exports in its store and tries again within a minute: nothing goes to the dead-letter queue (see [DSML files across an air gap](#dsml-files-across-an-air-gap)) |
| `configuration applied by CN=syncd console at 10.0.0.5:41234, 2h ago (signed by key ..., sha256 ...)`, or `configuration from the file on this host, not applied through the control API (...)` | Who applied the running configuration, when, and whether the console signed it (new in 0.5.0; see [Control API access](#control-api-access)) |
| `control API access: strict (...)`, or `control API access: COMPATIBLE: every client certificate from the CA may apply configurations and approve changes; ...` | Who may use the control API (new in 0.5.0). `configurations: applied only when the console signed them` follows with `engine.require_signed_config` |
| `license: GRACE (L-0001 for ..., 5000 managed identities, expires ...; packs ...)`, `license: N managed identities on this engine ...`, `license: installation ...` | The license's state, the managed identities counted and the installation id, then any message (new in 0.5.0; see [Licensing](licensing.md)). Absent on the passive engine of a pair. During the evaluation (`license: EVALUATION (no license; packs ...)`) it names every pack, and from 0.7.0 the list ends with `governance`: a script that matches the whole line needs the new list |
| `environment prod` | The environment the configuration was rendered for (see [Configuration as code](config-as-code.md)) |
| `package gov-naming 1.2.0 (...)` | The rule packages in use |
| `ha: pair idm, this engine idm1 is ACTIVE (lease postgres, held until in 12s)`, `ha: last snapshot taken 20s ago (1.5 MiB; 64.0 KiB new, 9 of 12 files held already), every 1m0s`, `ha: the passive engine follows the password queue` | An [active/passive pair](#high-availability): this engine's role, the lease, the snapshots and (from 0.5.0) whether the passive engine follows the queued password changes |
| `process: memory ...  cpu ...` | The engine process: memory now, its peak and the limit, CPU time, threads and open files |
| `passwords: N delivered, N failed, N waiting, N dropped (report mode); initial passwords: N set, N refused; last failure: ...` | Password deliveries (see [Password synchronisation](password-sync.md)). `dropped` (new in 0.4.1, shown when not 0): changes not delivered because the publication is in report mode. Never a password |
| `password keys: sealed with the passphrase`, or `password keys: stored in the clear (file mode only; set SYNCD_PASSWORD_KEY_PASSPHRASE_FILE to seal them)` | How the password key and the agents' CA key are stored (see [The password keys](#the-password-keys)). New in 0.4.1 |
| `password key: <id>, made 3d0h ago; still opening for <id> (replaced ..., N queued; ...)`, `password agent CA: expires in ...`, `password agents: the next certificate to expire is dc01's, in ...` | The current password key and any it replaced, the agent CA, and the first agent certificate to expire (new in 0.5.0) |
| `password agents: WARNING: dc01, dc02 bound to no source ...`, `passwords: WARNING: sent in the CLEAR to dir_b (...)` | Agents enrolled before 0.5.0 that are not bound yet, and directories passwords go to over plain LDAP because `passwords.allow_cleartext` allows it (new in 0.5.0) |
| `hr/person   scrape scheduled events=0 last=never  next read at 2026-12-10T02:00:00Z` | From 0.9.1. A scheduled scrape (an object with `schedule`) that waits for its time says when it reads next; between its reads it shows `idle` with the same `next read at`. In 0.9.0 it shows `starting` until its time comes, with nothing to say why. Also from 0.9.1, an object switched from `mode: stream` or `delta` to a scheduled scrape reads in full at the start, then at its scheduled times (0.9.0 waits for the scheduled time); and a SQL Server change data capture stream, a MySQL binary log stream and an OpenLDAP syncrepl session resumed with nothing to read show `streaming` at once (0.9.0: `starting`, or `reading` for syncrepl, until the first change) |
| `resolvers: 300 records waiting (oldest since 2m10s ago), 64 requests in flight, 500 unknown to the registry`, then a line per resolver | From 0.9.0. The [registry's resolvers](master-user-record.md#health-and-what-to-do-when-it-fails): records waiting for an answer, requests in flight, records the registry does not know, and each resolver's calls, failures, call times and last error (`FAILING: ...`). From 0.9.1 the lines are there from the start (0.9.0 shows them only after the engine's first event), and a resolver's line counts `N single calls timed out while others were answered (asked again shortly)` apart from its record errors |
| `source hr_a/person   staged=120000 known=119000 unknown=500 waiting=300; 200 records have nothing to ask the registry with (every argument is empty)` | From 0.9.1. Under `resolvers:`, one line per source object with a `resolve`. A record counts once: `waiting` (no answer for its current values), else `unknown` (the registry answered none), else with nothing to ask, else `known`. `known` is left out, and the line ends `; its staged records are being looked through for ones to ask about (N read)`, while a look through the source's staged records is under way or due; `; its answered records are being asked about again` while a `syncd resolver ask --unknown` or `--all` is under way. The console's Resolvers card does not show these lines |
| `timers: N pending, next due in 4h` | Persisted timers: effective dates, leaver stages, change windows, canaries, group expiry |
| `history: N entries, oldest 30d ago, pruned 12m ago, N pruned since start` | Entity history kept (see [Entity history](#entity-history)) |
| `backups: to s3://... every 1d0h, last syncd-idm1-... 2h3m ago (4.0 MiB), next in 21h57m` | Scheduled backups, with `FAILED <ago>: <why>` when the last attempt failed; from 0.12.0 `OLDER ONES NOT REMOVED: <why>` when the newest backup is good and only the removal of older ones failed |
| `quality people mail-format: 12 entities fail (error)` | Failing data-quality checks |
| `view people: 3 quarantined (exports held back by a failing rule)` | Quarantined entities, followed by up to 20 of them with the rule and its error (see [Quarantined entities](#quarantined-entities)) |
| `view people: unmatched: N records waiting to join (...)` | Records that joined no entity, and how many are older than the view's alert age |
| `leavers: N to disable, N to strip of groups, N to move, N to delete` | Under a publication: leavers by the stage ahead of them |
| `unmanaged: N of M entries (K ignored); privileged: N members of N groups no rule accounts for (K ignored); checked 3h ago` | Under a publication: the last [unmanaged-entries pass](#unmanaged-entries), with `(stopped: ...)` when it could not finish. New in 0.5.0 |
| `held: N changes (...): N window, N modifications; oldest ...` | Under a publication: [held changes](#held-changes) by reason, when the change window opens, a canary soaking, and `release with syncd approve "publication <name>"` when an approval is needed; from 0.11.0 `N held as unusual: approve or reject their decision`, which a plain approval does not release |
| `report mode: N adds, N modifies, N moves, N deletes would be sent` | Under a publication in report mode |

From 0.12.0 a DN built from a sensitive attribute reads `<hidden>` in the status, the lists and
the reports, with the entity's id beside it. A source line's `warning: N entries have no <anchor>
(the anchor): they were not read, and nothing unseen is deleted until they have one` is new in
0.11.0 (see [Troubleshooting](troubleshooting.md#the-engine-at-work)).

### The engine's health

From 0.11.0 the engine gives its health in one word, first in `syncd status`, on the console's
engine page (a banner above the sources) and as a badge on the dashboard's card. From 0.12.0 the
metric `syncd_health_state` has it too, and `SyncdNeedsOperator` fires after ten minutes of
`needs an operator`. An older engine sends none, and the console then shows none.

```text
health: catching up
  publication people_out: 3 dead letters to retry
  target ldap is down
```

| Health | Means | Do |
|---|---|---|
| `healthy` | Nothing waits for anyone | Nothing |
| `catching up` | The engine is behind and gets back by itself: a source starting or retrying, exports waiting for a first read, dead letters it retries, a closed change window, a target down, a passive engine's late snapshot, a full source queue | Watch it get shorter. A reason that stays has its entry in [Troubleshooting](troubleshooting.md) |
| `held: waits for an approval` | Changes a threshold or `anomaly` holds | Look at them, then approve or reject ([Held changes](#held-changes)) |
| `needs an operator` | Something the engine does not clear by itself: a source that failed for good, a source that needs recovery, a write of unknown outcome | The reason names it |

On a pair each engine has a health of its own. A passive engine is `healthy` while its snapshots
are current: it learns that the active engine died only when the lease runs out.

## Logs

Both services log to the journal:

```bash
journalctl -u syncd -u syncd-console -f
journalctl -u syncd -e                         # the engine's log, newest last
journalctl -u syncd -g "did not start" -A 3    # why a published configuration rolled back
journalctl -k -g oom                           # the kernel stopped syncd for memory
journalctl -u syncd-console -o cat | grep '"schema":"ens-audit/1"'   # the console's audit events
```

The level is `info`. To change it, set `RUST_LOG` in the unit (`systemctl edit syncd`, then
`Environment=RUST_LOG=debug` under `[Service]`) and restart. The console leaves out PostgreSQL's
notices below warnings.

**Audit events on standard output.** From 0.4.0 the console writes every audit event as one raw
JSON line (`ens-audit/1`) on standard output, so to the journal, or the pod log on Kubernetes. The
console's own log lines never start with `{`: filter on `"schema":"ens-audit/1"` to pick the
events out for your log collector or SIEM. `ENS_AUDIT_STDOUT=false` in `console.env` turns this
off. The trail is also in the console's database, and can go to an audit file, Splunk or syslog
(`ENS_AUDIT_*`); see [Security](security.md) and [Audit logging](../audit-logging.md).

Useful engine log messages:

| Message | Meaning |
|---|---|
| `store opened` (with `format`) | The engine opened its store at startup |
| `migrating the store`, `store migrated` | An upgrade migrates the store to a newer format |
| `metrics listening` | The metrics listener is up |
| `control request` (with `rpc` and `caller`) | A command through the control API, and who sent it |
| `refused a control request` (with `rpc`, `caller`, `needed`, `granted`), `refused a client certificate that api.access does not list`, `refused a password request: the caller is not listed under api.access.passwords` | Strict control API access refused a call (new in 0.5.0; see [Control API access](#control-api-access)). From 0.5.1 the last one also covers backups, snapshots and the password queue of an engine that holds password keys |
| `revealing sensitive values` / `refused a request to reveal sensitive values` | A caller asked for sensitive attribute values |
| `source failed; restarting it from its checkpoint` | A source failed and will be retried |
| `export target is unreachable; failed exports wait in the dead-letter queue` | A target directory went away. From 0.6.0 the message ends `(a DSML target keeps its exports for the next file it writes)` |
| `the directory cannot be reached; starting with it down` | An LDAP or Active Directory target did not answer when the engine started or reloaded; it starts anyway and connects later (new in 0.5.1) |
| `connected to the directory again` | It came back |
| `exceeds the deletion threshold` | A deletion threshold holds deletes back |
| `an operator asked for the source to be read in full again` | New in 0.11.0: `syncd approve "reread <connector>/<object>"`, or **Read in full again** in the console |
| `cannot record the result of an export to ...`, `cannot record the held changes`, `cannot record what was held and written`, `cannot plan what follows a change` | The store did not take what the engine had to write down (a full disk, usually), and the engine stopped rather than go on without it (from 0.11.0, the last two from 0.12.0). See [Troubleshooting](troubleshooting.md#the-engine-at-work) |
| A rule's failure (`export mapping failed; the exported value is kept`, `publication filter failed; the entry is left as it is`, `DN value failed`, a computed attribute's or a join rule's) | The entity keeps its previous values, and `syncd_rule_errors_total` counts it. From 0.10.0 each rule's first 10 failures a minute are warned of, and the next warning after those carries `not_logged`, how many were not; `RUST_LOG=info,syncd_engine=debug` logs every one. Up to 0.9.4 every failure was logged |
| `thresholds: carrying on with the last run's window (an approval given in it is not kept)` (with `publication`, `deletes`, `modifications`, `adds`) | New in 0.9.3: a start carried on with the thresholds' counts of the last run, which changed less than an hour before (see [Start, stop and status](#start-stop-and-status)) |
| `an entry missing from the target was added again` | New in 0.9.2: on an LDAP or Active Directory target, a modify, rename, enable or disable met an entry the target lost, and added it again whole. `a leaver's entry is not in the target; it is not added again` is the same for a leaver's entry deleted by hand |
| `view rebuild: its correlation, identity ledger and registry answers are forgotten; ...` (with the counts), `view rebuild finished: every record was correlated again`, `view rebuild done: the engine opens again to start the view's identity ledger`, `the rebuild's deletion hold is let go of` | New in 0.9.3: `syncd correlation rebuild` (see [Rebuilding a view's correlation](master-user-record.md#rebuilding-a-views-correlation)) |
| `the object's columns changed since its query was prepared (it had ...): reading again with the new ones` | New in 0.9.4: a column was added to, dropped from or moved in a table a MySQL or SQL Server stream follows; the source reads again with the new columns. 0.9.3 and earlier panicked, or shifted values by one column (see [Troubleshooting](troubleshooting.md#the-engine-at-work)) |
| `a canary went first; the rest of the change waits for it to soak`, `the canary passed; releasing the rest of the change`, `the canary failed: ...` | Canary publishing (see [Held changes](#held-changes)) |
| `in report mode: changes are planned and recorded, nothing is written to ...` | A publication in report mode |
| `approved: held changes are released, ...` | `syncd approve` released a publication's held changes |
| `the new configuration did not start; restoring the previous one` | A published configuration rolled back |
| `the previous configuration did not start either; trying it again` | The restored configuration did not start either; the engine tries it every 5 seconds, doubling up to a minute, until it starts or is stopped (new in 0.5.1; 0.5.0 exited) |
| `engine.cache_mb takes effect when syncd restarts` | A published configuration changed `cache_mb` |
| `pruned entity history` | The hourly history prune ran |
| `backup written`, `backup failed` | A scheduled backup |
| `this engine took the lease; taking over`, `reconciling the targets after taking the pair over` | This engine of a pair became the active one |
| `the pair's lease is lost: stopping the sources and the exports; this engine is now the passive one` | This engine could not renew the lease and stepped down |
| `the lease is held under this engine's name (...) by another process: ...; waiting for it to expire` | Another engine of the pair has the same member name, or this engine restarted after a crash while it held the lease (new in 0.5.1) |
| `the store is still in use by calls the passive engine was answering: stopping, so that a restart takes the pair over with the received snapshot ...` | A promotion could not release the store within 30 seconds; the engine exits, and its restart swaps the received snapshot in (new in 0.5.1) |
| `not writing: this engine no longer holds the pair's lease` | The fence stopped an export batch |
| `stopped writing: this engine's lease runs out` | New in 0.5.5: a chunk of exports still being written at the lease's margin was abandoned; the engine taking over reconciles it (see [Fencing](#fencing)) |
| `taking the pair over: changes the other engine took from Debezium after its last snapshot are not sent again; ...` | New in 0.5.5: this engine took a pair over with `debezium` sources, which it names. Have Debezium send the tables again (see [Failover](#failover)) |
| `store snapshot received from the active engine`, `pulling a store snapshot failed`, `taking a store snapshot failed` | Snapshots of a pair |
| `password delivered`, `password change not delivered` | Password deliveries, by account and DN, never the password |
| `the target refused the initial password; the entry is there without it (tried again with a new one, a limited number of times)`, then `the target refused the initial password as often as it is tried; the entry stays without one, held in the dead-letter queue (syncd retry tries again)` | An initial password refused (from 0.5.0 tried three times, then a dead letter; see [Troubleshooting](troubleshooting.md#passwords)) |
| `password agents enrolled before 0.5.0 are bound to no source and may submit changes for any: bind each with ...` | A warning at start until every agent is bound (new in 0.5.0) |
| `the password keys are stored in the clear, protected by file mode only: ...` | A warning at start: no passphrase seals the password keys (see [The password keys](#the-password-keys)). New in 0.4.1 |
| `the password key was stored in the clear and is now sealed with the passphrase`, `the password agent CA key was stored in the clear ...` | The first start with a passphrase sealed the key files in place. New in 0.4.1 |
| `an entry moved or renamed in the target was put back where the publication places it`, `... was found by its id` | Someone moved or renamed a managed entry in the target; the engine found it by the target's id and put it back |
| `rename blocked by an entry this batch renames away; parked until it has moved` | Two entries swap names, or a chain of renames, in one batch |
| `the entry's RDN is taken where it is moved aside; it was given one of its own` | A leaver moved aside into a container where its RDN was taken |
| `container renamed in the source; its entries were read again` | An LDAP source's container was renamed (`container_check_secs`) |
| `removed empty container` / `could not remove an empty container` | `remove_empty_containers` removed a container syncd created |
| `the publication lacked tables the object follows; added them` | A PostgreSQL source completed its publication with `ALTER PUBLICATION ... ADD TABLE` |
| `the publication does not publish truncates: ...` | A PostgreSQL publication made by hand without `truncate` in its `publish` list: a `TRUNCATE` would not reach syncd (new in 0.5.0) |
| `a leaver's disabled entry is taken over by the entity added at its DN, and enabled` | New in 0.5.0: see [Staged leaver policy](change-safety.md#staged-leaver-policy) |
| `computed group review is due: review it (syncd group review <publication> <group>)` | A group's `review_every` fell due (new in 0.5.0; again at a start while it stays due) |
| `password queue: what the old active engine wrote after the snapshot was applied` | After a takeover, the new active engine had the password changes queued since the last snapshot (new in 0.5.0) |
| `configuration file created from the initial one` | A container's first start copied `--initial-config` to the data volume |
| `the store has a new generation` (with `generation`) | New in 0.7.0: a new store, a store restored from a backup, a takeover of a pair, or a snapshot swapped in. The console, seeing it, sends every grant again (see [The console and the engine at different points](#the-console-and-the-engine-at-different-points)) |
| `forgot grants that ended a while ago` (with `grants`) | New in 0.7.0: grants that ended more than seven days ago, and whose end the console has read, are removed from the store |
| `the group's last granted member is gone; its placeholder member holds its place`, `the group's placeholder member made way for a granted member` | New in 0.7.0: an LDAP group's last member granted by the console was removed, and the publication's `group_policy.placeholder_member` took its place, or left it for a new member |
| `password reset; delivering it`, `password reset refused by the directory`, `account unlock` | New in 0.7.0: a reset or an unlock from the console's **My password** page, a reset link, or `syncd password reset` and `unlock`, with who proved it (`proof`), never the password |

Useful console log messages:

| Message | Meaning |
|---|---|
| `console listening` (with `https`) | The console is up, over HTTPS when `https=true` |
| `created a new master key for stored secrets; back it up` | The first start created `master.key` |
| `the master key does not open the stored secrets: engines registered with mTLS must be registered again, webhooks need their URL and secret again, secret environment values must be entered again, and the configuration signing key rotated` | `CONSOLE_NEW_MASTER_KEY=true` started the console with a key that does not open the stored secrets (0.4.0 named the engines only; 0.5.0 adds the signing key) |
| `audit log head` (with `id`, `at`, `hash`) | The newest audit event, logged at start and every hour when it moved. Keep these lines outside the database (the journal, a SIEM): they let **Verify chain** find events removed from the end of the trail |
| `audit log upgraded to ...: the earlier entries keep their chain` | The first start on 0.4.0 continued the trail in the ENS format |
| `audit delivery failed; retrying`, `audit delivery has been failing for N s`, `audit delivery recovered` | An audit output (Splunk, syslog, the file) is down, and is back |
| `webhook pass failed`, `webhooks are off (CONSOLE_WEBHOOKS_ENABLED=false)` | Webhook deliveries (see [Webhooks](webhooks.md)) |
| `mail not sent; will retry`, `mail given up after N tries`, `e-mail is off (CONSOLE_SMTP_HOST is not set); ...` | The mail outbox of scheduled reports |
| `config.git-synced`, `config.git-failed`, `configuration pushed to Git` | Git sync (see [Configuration as code](config-as-code.md)) |
| `TLS certificate loaded again` / `the changed TLS certificate does not load; keeping the previous one` | The console's own HTTPS certificate changed on disk |
| `the console listens on ... over plain HTTP: browsers on other machines will not keep its session cookie` | It listens beyond loopback over plain HTTP, without an HTTPS `CONSOLE_PUBLIC_URL` |
| `development mode: do not use this console in production` | `SYNC_DEV_MODE=true` |
| `single sign-on could not start` | The identity provider could not be reached or is misconfigured |
| `a background task stopped; starting it again in N s` (with `task` and `why`) | New in 0.5.5: a background task (the mail outbox, the webhook sender, the engine status watcher, an audit output, ...) ended or panicked; it starts again after a wait that doubles from a second to a minute. `/healthz` names it while it keeps stopping |
| `webhooks cannot be sent: their TLS configuration does not load; trying again in a minute` | `CONSOLE_WEBHOOKS_CA_FILE` does not load. Events queue meanwhile (new in 0.5.5; before, webhooks stopped until a restart) |
| `governance delivery pass failed` | New in 0.7.0: sending grants to the engines, or reading back their states, failed; it is tried again within 10 seconds, and nothing is skipped |
| `the engine's store was replaced; its grants are sent again` (with `engine`, `upserts`, `removes`) | New in 0.7.0: an engine reported a new store generation (a restore, a takeover), and every grant the console holds for it was queued again. Audited as `governance.delivery.redelivered` |
| `a governance clock step failed` (with `step`), then `governance clock pass failed` | New in 0.8.0: one step of the governance clock's pass (campaigns, approvals' timeouts, end dates, tickets, and the rest) failed; the later steps still ran, and the pass is tried again. Before 0.8.0 one failing step stopped the rest of the pass |
| `a campaign could not be closed` (with `campaign`) | New in 0.8.0: one campaign due to close could not be; the others still close |
| `a ticket adapter could not be loaded` (with `adapter`) | New in 0.8.0: a ticket system's credentials do not open (the master key changed, say); its own tasks keep the error, and the other ticket systems go on |

**The console's own limits** (from 0.5.5). A page's request is given up after ten minutes: the page
says `The console did not answer within 10 minutes. What was asked may still be under way: look
again before trying it once more.` Downloads (exports, reports) are the browser's own and have no
such limit. A PDF report holds at most 20,000 rows: a download of a larger one is refused (`a PDF
holds at most 20000 rows, and this report has N: download it as CSV or Excel, or one publication
at a time`), and a scheduled PDF report is cut there, with its mail saying so. CSV and Excel files
have no such limit. From 0.12.0 governance reports have the same PDF limit, and every scheduled
file ends at 15 MB ([Scheduled reports](reports-and-data-quality.md#scheduled-reports)). Also from
0.12.0, validating, saving and publishing a configuration wait at most 45 seconds for other checks
to end, a preview of a rule at most 30, and then answer `503`: try again.

## The syncd command line

`syncd` on the host works without flags. Run it as root, or as a member of the `syncd` group.

- **Configuration.** Without `-c` (or `SYNCD_CONFIG`), `syncd` uses `./syncd.yaml` if there is
  one, else `/etc/syncd/engine/engine.yaml`.
- **Secrets.** With the packaged configuration, it reads `/etc/syncd/engine.env` as the service
  does, so `test-connection`, `discover` and `backup` find the passwords and S3 keys the
  configuration refers to. Variables already set win, and `--env-file` names another file.
  `SYNCD_FIPS_MODE=true` in that file turns on `--fips`.
- **Control API.** Commands that talk to the running engine use the control socket when the
  configuration sets `api.control_socket` and the socket exists. Otherwise they use mutual TLS
  with the command line's client certificate, `/etc/syncd/pki/cli.crt` and `cli.key`. Install and
  upgrade issue it, `syncdctl renew-certs` renews it, and `sudo syncdctl cli-cert` issues it on a
  host that lacks one. What each may do depends on [control API access](#control-api-access): on
  a host installed with 0.5.0 they read and operate, and `syncd apply-config` is refused.
- **A pair.** Commands sent to the passive engine of a pair are refused with the active
  engine's name, except `status` and a new configuration. Run them on the active one.

### Commands

Running the engine:

| Command | What it does | Needs the running engine |
|---|---|---|
| `syncd status` | The running engine's status (see [Health checks](#health-checks)) | Yes |
| `syncd quarantine` | Lists the entities whose exports a failing rule (`on_error: quarantine`) or a data-quality check holds back, one per line: view, entity id, `since=` (microseconds since the epoch), the attribute or check and its error. `no quarantined entities` when there are none. Reads the store directly, read-only | No (works while it runs) |
| `syncd dlq` | Lists failed exports waiting to be retried: publication, entity id, attempts, last failure, DN, error. Reads the store directly, read-only | No (works while it runs) |
| `syncd retry [--publication P] [--entity ID]` | Exports dead-lettered entities again now: all, one publication's, or one entity (as `syncd dlq` lists it) | Yes |
| `syncd discard --publication P --entity ID` | Removes a dead letter without retrying it | Yes |
| `syncd discard --all [--publication P] [--error TEXT] [--yes]` | From 0.9.3. Removes dead letters in bulk without retrying them: every publication's, or one's, and with `--error` only those whose last error contains the text (`noSuchObject`, `rc=32`). It shows how many each publication has and asks first; without a terminal it needs `--yes`. Nothing is written to the target: the next reconciliation or push plans those entities again. It keeps, and counts, two kinds nothing else would write once discarded: those a failed push still owes in full, and those waiting for their initial password (discard each with `--entity`). For after a target was restored; see [Troubleshooting](troubleshooting.md#the-engine-at-work). The console's **Discard all** on the Dead letters page does the same | Yes |
| `syncd reconcile [--publication P]` | Reconciles a publication (or all) with its target now. From 0.6.0, for a `dsml` target, it also writes out the exports waiting for the end of the interval and, with `full_snapshots: true`, a snapshot (see [DSML files across an air gap](#dsml-files-across-an-air-gap)) | Yes |
| `syncd full-sync` | Recomputes every entity from its sources (after a rule change), then exports. From 0.9.1 it also looks through the staged records of every source with a `resolve` and asks the registry about those with no answer for their current values (none, on a store with nothing missing) | Yes |
| `syncd push PUBLICATION... [--create-containers] [--yes]`, `syncd push --all [--create-containers] [--yes]` | From 0.9.2. Writes every entry a publication exported to its target again, in full, for a target that lost its data (its database deleted and created again, or restored from an old backup), which `reconcile` and `full-sync` do not rewrite: they plan against the export state syncd recorded, not the target. It reconciles the publication first, so the changes it owes go through their usual gates, then writes each exported entity still in scope as its whole entry (an entry the target lacks is added, one there is overwritten) and its computed groups in full. Quarantined entities, entities with a change still held, and leavers are not pushed. It does not count against the modification or addition threshold or a canary, and does not wait for the change window. `--create-containers` creates missing parent containers, whatever the publication's `create_containers` says. It shows the publications and how many entries each exported and asks first; without a terminal it needs `--yes`. It waits for the push to end, prints per publication `<p>: N entries pushed (G groups): A added again, R rewritten, F failed`, and exits with a failure when an entry failed or a push was refused. Refused for a held or unreachable target, a DSML target, a REST target without `rest.find` and a publication in report mode (with `--all` those are named and left out). The console's **Push** on a publication's row of an engine's page, and **Push all** in its Run card, do the same (audited as `engine.run` with kind `push`). See [Troubleshooting](troubleshooting.md#the-engine-at-work) | Yes |
| `syncd check-drift [--publication P]` | Reads a publication's entries (or every checked publication's) back from the target now, and acts on drift by its `drift` policy | Yes |
| `syncd unmanaged [--publication P] [--last]` | Looks in a publication's target (or every one's) for [unmanaged entries](#unmanaged-entries) and for members of privileged groups no rule accounts for, and prints them; `--last` prints the last pass's result without reading the target. Writes nothing to the target. New in 0.5.0 | Yes |
| `syncd adopt --publication P --dn DN --entity ID` | Makes an entry already in the target the entry of an entity that has none in the publication yet: moved to the entity's DN when it is elsewhere, given the exported attributes, and managed from then on. LDAP and Active Directory targets. New in 0.5.0 | Yes |
| `syncd held PUBLICATION [--kind K] [--reason R] [--limit N]` | Lists a publication's [held changes](#held-changes), one per line: entity id, reason, kinds of change, `since=`, DN and a summary without values. `--kind`: `add`, `modify`, `move`, `delete`, `disable`, `strip_groups`, `password`. `--reason`: `window`, `overdue`, `modifications`, `additions`, `deletions`, `canary`, `canary_failed`, `report`, `expired`, and from 0.11.0 `unusual` (the command's help does not list it). 100 by default. New in 0.4.0 | Yes |
| `syncd approve "<scope>" [--decision ID]` | Releases what waits for an approval, with the scope exactly as `syncd status` shows it. `syncd approve "publication people_out"` plans every held change of the publication again from the entity's current state and applies it once: changes held by a threshold, an overdue window or a failed canary, and deletes over the deletion threshold. Before 0.4.0 it let deletes through only. From 0.11.0 `--decision ID` approves [unusual changes](change-safety.md#a-decision), which a plain approval leaves held, and the scope `"recovery <connector>/<object>"` says that a source sent its data again ([Failover](#failover)), and `"reread <connector>/<object>"` reads a source in full again (below). From 0.12.0 an approval is refused while [exports wait](change-safety.md#exports-wait). See [Approving](change-safety.md#approving) | Yes |
| `syncd approve "reread <connector>/<object>"` | From 0.11.0. Forgets the source's position and reads it in full once, at once. The deletion thresholds judge what the read finds gone, so a large difference waits for an approval. For a stream or a delta source that may have missed changes. Refused for `mode: scrape`, which reads in full anyway, for Debezium, for a source that is being reread or was not read yet, and for one that receives signed packages (`syncd reconcile` on the sending side writes a snapshot, with `full_snapshots: true`). The console's **Read in full again** on the source's row does the same. Audited as `engine.approve_deletions` | Yes |
| `syncd reject "<scope>" --decision ID [--reason R] [--withdraw]` | From 0.11.0. Rejects held unusual changes: they stay held until the source or the rules change them. `--withdraw` takes the rejection back. See [A decision](change-safety.md#a-decision) | Yes |
| `syncd replay coverage\|start\|show\|list\|cancel\|expire\|explain` | From 0.11.0. What the engine did over a past interval, what another configuration would have done, and why a person was in or out of scope. See [Replaying and explaining the past](replay.md) | Yes |
| `syncd assess FILE [--format F] [--as-of T] [--people V] [--scratch-dir DIR] [--min-free-mb MIB]` | From 0.11.0. A [read-only assessment](assessment.md#with-syncd-assess) of the sources a file names, in this process. Writes nothing to any system | No |
| `syncd assessment start\|show\|list\|findings\|cancel\|expire` | From 0.11.0. The same [on a running engine](assessment.md#on-a-running-engine), whose configuration has an `assessment` section | Yes |
| `syncd transfer new-generation --connector C --reason R` | From 0.11.0. Starts a new generation of a signed DSML target's packages, after a restore, a takeover or a lost package. See [Signed packages](air-gap.md#signed-packages) | No: with the engine stopped |
| `syncd transfer report --side outbound\|inbound [--connector C] [--json]` | From 0.11.0. One side's acceptance report of the signed transfers. Exits 0 when the side is verified, 1 when it is not, 2 when there is no report | Yes |
| `syncd report [--publication P] [--format text\|csv\|json] [--out FILE]` | The reconciliation report: per publication, a summary (entities, exported, the last drift check, held changes by reason, dead letters, leavers, would-dos, groups), then one row per entry with a difference. Reads nothing from the targets. New in 0.4.0. See [syncd report](reports-and-data-quality.md#syncd-report) | Yes |
| `syncd lineage VIEW ENTITY [--format text\|json] [--reveal] [--out FILE]` | From 0.9.0 also `syncd lineage VIEW --key KEY`, the entity of an identity key (a MUID), and each value's survivorship strategy. Everything the engine knows about one entity: each attribute with the source record and rule that produced it, its source records and joins, what each publication exported for it over time, its password events (times and outcomes) and its history. The entity id is 32 hex characters, as `syncd report` and the console's explorer show it. Sensitive values only with `--reveal`. New in 0.4.0. From 0.10.0 a history change recorded by its values (a large group's members) reads `member: removed <values>, added <values>`, and has `"partial": true` in the JSON. See [Lineage export](reports-and-data-quality.md#lineage-export) | Yes |
| `syncd history prune --now` | Prunes entity history now, as the engine does every hour (see [Entity history](#entity-history)). New in 0.4.0 | Yes |
| `syncd quality [VIEW] [--check C] [--list] [--limit N] [--after POSITION]` | Each data-quality check with how many entities fail it; with `--list`, the failing entities (ids and messages, never values), 1,000 by default. Exits 1 while a check of severity `error` fails. New in 0.4.0. From 0.9.4 a listing reads at most 20,000 entities per call, and one cut short ends `... more: --after <view>/<entity>`: run it again with that `--after` for the next page. See [Data-quality checks](reports-and-data-quality.md#data-quality-checks) | Yes |
| `syncd group review PUBLICATION GROUP` | Reviews a computed group: its expiry and review clocks start again now, and an expired group comes back. New in 0.4.0. See [Group lifecycle](change-safety.md#group-lifecycle) | Yes |
| `syncd correlation suggest --view V [--source S] [--above X] [--limit N] [--json]` | Scored suggestions for a view's records that joined no entity. New in 0.4.0. See [Correlation assistance](reports-and-data-quality.md#correlation-assistance) | Yes |
| `syncd correlation accept --view V [--source S] [--above X \| --from FILE] [--limit N] [--yes] [--reason R]` | Joins the records whose best suggestion scores at least `--above` (the view's `correlation.accept_at` by default), or the decisions in a file `suggest --json` wrote. A dry run unless `--yes`. From 0.9.0 `--reason`, needed where the view requires one; refused on a view with `correlation.four_eyes` (propose in the console) | Yes |
| `syncd correlation waiting --view V [--source S] [--reason R] [--limit N]` | From 0.9.0. The records waiting to join, with why each waits: `no-match`, `ambiguous`, `conflict`, `registry`, `reused`, `duplicate` or `require:<name>` (`--reason require` for any requirement). 100 by default | Yes |
| `syncd correlation explain --view V --source C/O --anchor A [--anchor-key HEX] [--reveal] [--json]` | From 0.9.1. Explains one record, changing nothing: whether it is staged, which arguments of each `resolve` are NULL, whether it has an answer for its current values (its age, known or unknown), where it is in the resolvers' queue, and in the view the entity it is joined to or why it waits, with how many entities each join rule finds now. From 0.10.1 it also names a candidate that already holds a record of this source, and the `must_agree` attributes on which record and entity differ. `--anchor-key` in place of `--anchor` for an anchor that is not text. Values only with `--reveal`. The `read` tier (`operate` to reveal). See [Master user record](master-user-record.md#health-and-what-to-do-when-it-fails) | Yes |
| `syncd correlation profile --view V [--observed-at A] [--stale-after-days N] [--as-of T] [--exclude ...] [--weak ...] [--max-fields N] [--max-values N] [--refresh]` | From 0.11.0. Measures which attributes of the view's sources could serve as join keys: how often each is filled, unique and shared. Changes nothing. Needs the `operate` tier. See the [correlation workbench](master-user-record.md#correlation-workbench) | Yes |
| `syncd correlation compare FILE --view V [--distinct-on A] [--labels FILE] [--observed-at A] [--samples N]` | From 0.11.0. Compares the join rules of a file with the running ones over the records the engine holds, and against pairs you labelled. Changes nothing. Needs the `operate` tier | Yes |
| `syncd correlation rebuild --view V [--yes]` | From 0.9.3. Rebuilds a view's correlation from scratch, after its `join`, `require` or `resolve` rules or its registry changed: the engine restarts and, before its views load, forgets the view's entities, links, joins and unjoins made by hand, waiting records, quarantine and quality findings, `unique()` claims and identity ledger, and the registry's answers for its sources; a full sync with the sources stopped then correlates every record again. An entity keeps its id when the record that made it projects again. Every publication of the view holds its deletes until approved (`syncd approve "publication <name>"`) or a reconciliation finds none. It says what it does and asks first; without a terminal it needs `--yes`. Cannot be undone: take a backup first. Refused while a rebuild of the view is under way, and for a view whose source with `resolve` another view reads too. Needs the `configure` tier. The console's **Rebuild view** on the Correlation page does the same, for configuration editors. See [Rebuilding a view's correlation](master-user-record.md#rebuilding-a-views-correlation) | Yes |
| `syncd correlation new-identity --view V --source C/O --anchor-key HEX [--reason R]` | From 0.9.0. Gives an ambiguous or conflicting record of a projecting source an entity of its own (not one held for its resolver or a requirement). Refused under four-eyes | Yes |
| `syncd correlation unjoin --view V --source C/O --anchor-key HEX [--new-identity] [--reason R]` | From 0.9.0. Takes a record off its entity: it correlates anew, or with `--new-identity` is split off as an entity of its own, pinned. Refused under four-eyes | Yes |
| `syncd correlation duplicates --view V [--source S] [--limit N] [--after P]` | From 0.9.0. Records of a source (with `duplicates` set) sharing a join key with another record of it, by group: the attributes the key joins on (never the values) and each record with its entity or why it waits. 100 groups by default; `--after` the next page | Yes |
| `syncd identity show\|history\|at\|confirm\|erase VIEW KEY [...]` | From 0.9.0. The [identity ledger](master-user-record.md#syncd-identity): an identity's state, records and events (`show`), its story across rehires and merges (`history [--limit N]`), the identity at an instant (`at --time T`), letting records waiting as `reused` go on (`confirm [--reason R]`, audited; the reason is needed under `correlation.require_reason`; refused under four-eyes, where the console's **Confirm key** proposes it), and erasing a retired or merged identity now (`erase`, audited). `--format text\|json` and `--reveal` on the reads | Yes |
| `syncd resolver call [--bulk] CONNECTOR/NAME ARG...` | From 0.9.0. Calls a resolver's stored procedure from this host, with the engine's configuration and credentials, and prints the answer or the error (`NULL` passes NULL; with `--bulk`, one group of arguments per request, in one bulk call) | No |
| `syncd resolver ask CONNECTOR/OBJECT [--unknown \| --all]` | From 0.9.1. Has the registry asked again about one source's records, with no restart, full sync or change of the source's mode: its staged records are looked through and those with no answer for their current values are asked about; `--unknown` also asks now about the records the registry did not know, `--all` about every record (one call per record). A record keeps its answer meanwhile. Returns at once; `syncd status` shows the progress. Needs the `operate` tier. See [syncd resolver ask](master-user-record.md#syncd-resolver-ask) | Yes |
| `syncd resolver drift CONNECTOR/NAME [--view V] [--limit N] [--format text\|json\|csv]` | From 0.9.0. Asks the registry again about every answer the engine keeps and lists those that differ now; changes nothing. One at a time; fails when calls failed. Needs the `operate` tier | Yes |
| `syncd registry init\|create\|proposals\|decide\|backfill\|show\|reviews\|gaps\|retention\|steward\|compare\|activate\|suspend\|reconcile\|status --resolver CONNECTOR/NAME` | From 0.11.0. Sets up and looks after syncd's own identity registry, in your PostgreSQL. See [syncd's own registry](master-user-record.md#own-registry) | No |
| `syncd mismatches VIEW [--attribute A] [--entity ID] [--limit N] [--format text\|json] [--reveal]` | From 0.9.0. The source mismatch report: entities whose records give an attribute different values, with the value kept and the strategy that chose it. 1,000 entities by default. From 0.11.0 `--entity ID` (not with `--limit`) lists everything one entity's records give, with each record's rank and why the value was kept | Yes |
| `syncd dry-run first-load FILE [--format text\|json] [--sample N] [--skip-targets] [--engine] [--scratch-dir DIR] [--max-records N] [--min-free-mb MIB] [--registry-connections N]` | From 0.9.0. What the first load of a configuration would do, read-only: every source read, the registry asked once per record, the joins, what would wait and why, and the entries adopted or created. Runs in this process, or with `--engine` in the running engine. Exits non-zero when it stopped early. See [The first-load dry run](master-user-record.md#the-first-load-dry-run) | No (`--engine`: yes) |
| `syncd dry-run existing [FILE] [--engine] [--json \| --format text\|json] [--sample N] [--no-registry] [--max-seconds N] [--registry-connections N] [--scratch-dir DIR] [--max-records N] [--min-free-mb MIB]` | From 0.9.1. The rehearsal: what a configuration would do to the records already loaded, on a copy of the store (hard links), changing nothing. For a `resolve` added to loaded sources or changed, and before the first start of a new version. It asks the registry about the staged records with no answer (read-only; `--no-registry` only counts them), applies the answers on the copy, and reports the entities merged, what newly waits and what each publication would add, modify, rename and remove, beside its thresholds. Without `--engine` it runs in this process on a stopped engine's store or a restored backup, and refuses while an engine runs on the store; with it, the running engine rehearses (`operate`; `configure` for a `FILE`). Exits non-zero when the report is not complete. See [The rehearsal](master-user-record.md#the-rehearsal-for-sources-already-loaded) | No (`--engine`: yes) |
| `syncd backup --to DIR\|s3://... [--keep N] [...]` | An [off-host backup](#off-host-backups) of the running engine, without stopping it, with the password keys as they are on disk (sealed or not). From 0.5.1, in strict access on an engine that holds password keys, only through the control socket or a certificate listed under `api.access.passwords`. New in 0.4.0 | Yes |
| `syncd backup-prune --to DIR\|s3://... --keep N [...]` | Removes the oldest backups there beyond `N`, each with every file of its set. `syncdctl backup --to --keep` runs it once every part of the new backup is stored. Takes the S3 options of `syncd backup`. New in 0.5.5 | No |
| `syncd restore --from DIR\|s3://... [--name NAME] [--replace]` | Restores a backup into the data directory, with the engine stopped (see [Restore](#restoring-an-off-host-backup)). Run it as the engine's user (`sudo -u syncd`): from 0.5.1 the files it puts in place are mode 0600. New in 0.4.0 | No: refused while it runs |
| `syncd support-bundle [--out FILE\|-]` | Writes the engine's [support bundle](#support-bundle); `--out -` streams it to standard output (from 0.4.1). New in 0.4.0 | Yes (collects less without it) |
| `syncd password set`, `password change`, `password queue [--limit N]`, `password agent add NAME --source C\|bind NAME --source C\|list\|revoke\|enroll\|renew` | Submit a password change, change a person's own password, list the changes waiting (who submitted each, never a password; new in 0.5.0), and manage the capture agents. From 0.5.0 a new agent needs `--source`, and `bind` binds an agent enrolled before 0.5.0. See [Password synchronisation](password-sync.md) | Yes (`agent enroll` and `agent renew --dir DIR` run on the agent's host) |
| `syncd password reset --login L`, `password unlock --login L`, `password policy` | New in 0.7.0. `reset` sets a person's password without their current one, as the console does after a fresh sign-in or a reset link: it reads the new password, one line, from standard input, and the engine sets it as its service account in the self-service source (`passwords.self_service`) and delivers it to the other directories. `unlock` clears the person's lockout in that source and the directories their passwords go to, and prints `directory: DN: outcome` for each. `policy` prints the rules a new password must meet, the engine's and each directory's. The log and the audit name the caller (`syncd password reset by <user>`), never the password. See [Password synchronisation](password-sync.md) | Yes |
| `syncd grants [--publication P] [--since T]`, `syncd grants --apply FILE` | New in 0.7.0. The grants the console gave, one per line (id, publication, entity, state and detail), or those whose state changed since `T` (RFC 3339); `no grants` when there are none. With `--apply`, submits grants from a JSON file (`{"upserts": [...], "removes": [...]}`), for tests and recovery: the console sends grants itself. Listing needs the `read` tier, `--apply` the `configure` tier. Ended grants are forgotten seven days after they ended, once the console has read that they did. See [Governance](governance.md#setting-a-publication-up-for-grants) | Yes |
| `syncd inventory --publication P [--kind accounts\|groups\|members] [--group G]` | New in 0.7.0. What a publication's target holds for the entitlement catalog (`grants.inventory`): its accounts with the entity each was exported for, its groups, or one group's members (`--kind members` needs `--group`, a DN or a SCIM or Entra ID id). Reads the target, never writes it; `nothing listed` when it is empty. Needs the `operate` tier | Yes |
| `syncd password rekey --passphrase-file FILE`, `rekey --forget-previous`; `password rotate-key [--retire [--key ID] [--force]]`; `password rotate-agent-ca [--retire]` | Change the password keys' passphrase, rotate the password key, rotate the agents' CA. New in 0.5.0. See [The password keys](#the-password-keys) | `rekey`: no (it works with the engine running or stopped); the rotations: yes |
| `syncd secrets wrap --kms URI [--in FILE] --out FILE` | Wraps a passphrase with a KMS key (`awskms:...`, `azurekv:...`, `vaulttransit:<mount>/<key>`), for `SYNCD_PASSWORD_KEY_PASSPHRASE_KMS`. New in 0.5.0 | No |
| `syncd license show`, `syncd license verify FILE [--installation ID]` | The license as the running engine sees it (state, usage, installation id); a license file checked with this build's keys, without the engine. New in 0.5.0. See [Licensing](licensing.md) | `show`: yes; `verify`: no |
| `syncd version` | The version, the build's FIPS support and the license keys it accepts. New in 0.5.0 | No |
| `syncd store-format [--supported] [--features]` | Prints the store's format (`none` without a store); `--supported`, the newest format this `syncd` reads. From 0.9.0 `--features` prints, one a line, what the store holds beside its format that a release reading the format may not read (`record-stamps`, once a view used `most_recent`), and `--supported --features` what this `syncd` reads; `syncdctl rollback --keep-data` compares the two. Works while the engine runs | No |
| `syncd run [--once]` | Runs the engine. This is what the service runs; `--once` does one full pass (read every source, export, reconcile) and exits. From 0.9.0 `--once` refuses to run after a hash key was rekeyed until the daemon has run the rekey's full sync. From 0.9.1 a single pass waits until the registry has answered for what its sources sent before it exports (a failed call is left to the next pass); in 0.9.0 it exports the records of the source that finished last without their identifier. From 0.9.3 `--once` refuses to run while a view's rebuild is asked for or under way (run the daemon until `syncd status` no longer lists it), and its thresholds count its own pass only | Not with the service running: it holds the store |

Configuring and testing (mostly for designers):

| Command | What it does | Needs the running engine |
|---|---|---|
| `syncd validate` | Checks the configuration, compiles every expression, and runs the rule packages' tests, against a throwaway store | No |
| `syncd test [--golden DIR] [--update] [--junit FILE]` | Runs the computed attributes' test cases, the rule packages' tests and the golden-file tests of whole publications (`*.yaml` in `tests/golden` next to the configuration by default, and from 0.4.1 in its subdirectories one level down). The one command for CI. See [Configuration as code](config-as-code.md) | No |
| `syncd config diff A [B] [--running] [--format text\|json\|markdown]` | What changed between two configurations, by meaning, secrets redacted. Exits 0 when they are the same, 1 when they differ, 2 on an error. `--running` compares the running engine's configuration (before) with the file. New in 0.4.0. See [Configuration as code](config-as-code.md) | Only with `--running` |
| `syncd config render FILE --env ENV.yaml` | Prints a configuration rendered for an environment. New in 0.4.0 | No |
| `syncd config promote ENGINE/vN --to ENV --console URL --token-file FILE [--ticket T] [--note N] [--ca FILE]` | Publishes a version to every engine of another environment, through the console's API with an API token that has `configs:publish`, and from 0.4.1 prints each engine's diff summary (`changes: ...`). The golden tests in Git gate it, as any publish. New in 0.4.0. See [Configuration as code](config-as-code.md) | No (needs the console) |
| `syncd apply-config FILE [--version LABEL]` | Sends a new configuration to the engine, which validates it, saves it over its file and reloads, then runs a full sync. The label is shown by `syncd status` (default: the time). Refused in strict [control API access](#control-api-access) (`ApplyConfig needs the configure tier ...`) unless the certificate is listed under `configure`, and with `engine.require_signed_config` whoever sends it: configurations then go through the console | Yes |
| `syncd migrate mim inventory\|translate`, `migrate compare`, `migrate cutover check` | From 0.11.0. Reads an export of Microsoft Identity Manager's configuration, drafts what can be translated, compares the two systems' results and checks a cutover plan. Works on files; `cutover check` exits 0 when nothing stands in the way, 1 when something does, 2 on an error. See [Migrating from MIM](migrating-from-mim.md) | No |
| `syncd simulate FILE [--samples N] [--reveal]` | From 0.11.0 this needs the `operate` tier (`read` before). What applying a configuration would send each target, without applying it: the engine dry-runs it on a copy of its state. Lists `N` operations per publication (default 20) | Yes |
| `syncd preview FILE [--view V] [--samples N] [--random] [--live] [--reveal]` | Runs a configuration over a sample of source records (default 10, at most 100, of each view's first source) in a scratch store, and shows the entities and what each publication would write. `--live` reads the sources now instead of the engine's copies | Yes |
| `syncd test-connection CONNECTOR` | Connects with a connector (and binds, for a directory) and shows what answered. From 0.6.0, for a `dsml` connector, signs in to the SFTP server and lists the directory, with how many files are there. Writes nothing | No |
| `syncd discover CONNECTOR [CONTAINER] [--object O] [--samples N] [--random] [--reveal]` | Lists what a connector holds (tables, collections, directory entries); with a container (`schema.table`, a collection, a DN), its fields and a few records (default 5, at most 100). `--object` reads a configured object's records as the engine reads them. Writes nothing | No |
| `syncd connector-test --endpoint URL [--token-file F] [--ca-file F] [--client-cert F --client-key F] [--object-type T] [--group G] [--timeout-secs N]` | New in 0.7.0. Runs the connector SDK's conformance sequence against a connector written with the SDK (`type: external`): Info, DiscoverSchema, add, read, modify, list, disable, enable, memberships, rename and delete, reporting each step. It writes a test entry (of `--object-type`, `User` by default) and deletes it, so point it at a test system. Needs no configuration. See [Connector SDK](connector-sdk.md) | No |

`--reveal` shows the values of sensitive attributes. It needs mutual TLS (the default on an
installed host).

A command that changes something waits up to 10 seconds while the engine is busy with a long
operation (a full sync, a reconciliation, a reload), then is refused: `the engine is busy
(<activity>); try again when it is done`. Scripts should retry on that message. From 0.8.1 a
full sync or a reconciliation takes a few commands between its pages instead: applying a
configuration (the console's Save and publish), applying grants and inventory reads; from 0.9.0
also the correlation listings (`waiting`, `duplicates`, `suggest`), the mismatch report and,
outside a full sync's recompute, correlation decisions and `syncd identity confirm|erase`; from
0.9.1 also `syncd resolver ask` and `syncd correlation explain`, and the full sync
or reconciliation gives the resolvers a turn between its pages too, so the registry is asked
while one runs. From 0.5.5 the
same holds while the engine is `exporting after the initial load`, `firing timers and releasing
held changes`, `writing back a target's changes after its outage` or `delivering password
changes`: before, commands queued behind these, with their callers waiting. The activity in the
message says which it is. A command whose caller stopped waiting (Ctrl-C, a timeout) is not run
when the engine gets to it.

From 0.5.5 the control API's listings of dead letters, quarantined entities and quality failures
return at most 10,000 entries, whatever limit is asked for (`syncd quality --list --limit`, the
console's pages). `syncd dlq` and `syncd quarantine` read the store and list everything. From
0.9.4 a quality listing also reads at most 20,000 entities per call, so a check that few
entities fail no longer scans the whole view in one call: it ends with the position to go on
from (`--after`; `next` in the control API's `QualityPage`), and the console's Data quality page
has **More**.

A rebuild (`syncd correlation rebuild`, from 0.9.3) restarts the engine, so it is refused while
a long operation runs: `a rebuild restarts the engine: ask again once the operation under way
has finished`.

### Global options

| Option | Variable | Meaning |
|---|---|---|
| `-c`, `--config FILE` | `SYNCD_CONFIG` | The configuration file. Default `./syncd.yaml`, else `/etc/syncd/engine/engine.yaml` |
| `--env-file FILE` | `SYNCD_ENV_FILE` | Environment file with the secrets the configuration refers to. Default `/etc/syncd/engine.env` with the packaged configuration |
| `--env FILE` | `SYNCD_ENVIRONMENT` | An environment file (`environment: prod`, `values: {...}`) that fills the configuration's `{{ env.<name> }}` placeholders: the engine renders its configuration with it at every start, and `validate`, `simulate`, `apply-config` and `config diff` render what they read. New in 0.4.0 |
| `--data-dir DIR` | `SYNCD_DATA_DIR` | Overrides `engine.data_dir`. The service passes `--data-dir /var/lib/syncd/engine`. `syncd restore` restores into it |
| `--initial-config FILE` | `SYNCD_INITIAL_CONFIG` | When the configuration file does not exist yet, creates it as a copy of this one; an existing file is never replaced. The container image uses it to start `/var/lib/syncd/engine.yaml` on the data volume from the image's `/etc/syncd/engine.yaml` |
| `--fips` | `SYNCD_FIPS_MODE` | Uses the FIPS 140-3 crypto provider. Needs a FIPS build |
| `--fips-allow-wasm-functions` | `SYNCD_FIPS_ALLOW_WASM_FUNCTIONS` | In FIPS mode, loads rule packages' custom functions in WebAssembly anyway; they are refused there by default. New in 0.5.0 |
| `--version`, `--help` | | |

`SYNCD_HA_NAME`, `SYNCD_HA_LEASE_URL`, `SYNCD_HA_LEASE_PATH`, `SYNCD_HA_LEASE_TTL_SECS`,
`SYNCD_HA_SNAPSHOT_EVERY_SECS`, `SYNCD_HA_MEMBER` and `SYNCD_HA_ADVERTISE` set up a pair from the
environment (see [High availability](#high-availability)); from 0.4.1 the last two override the
file's `member` and `advertise` when set. 0.5.0 adds `SYNCD_HA_LEASE_KIND`, `SYNCD_HA_LEASE_NAME`
and `SYNCD_HA_LEASE_NAMESPACE` (a Kubernetes Lease) and `SYNCD_HA_PASSWORD_REPLICATION_WAIT_MS`
(2000). `syncdctl ha init` and `ha join` write these into `/etc/syncd/engine.env`.
`SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` (or `SYNCD_PASSWORD_KEY_PASSPHRASE`) seals the password keys,
and from 0.5.0 `SYNCD_PASSWORD_KEY_PASSPHRASE_KMS` says the file holds the passphrase wrapped by a
KMS key (see [The password keys](#the-password-keys)). The engine's environment also takes
`VAULT_ADDR`, `VAULT_CACERT`, `SYNCD_VAULT_*`, and the `AWS_*` and `AZURE_*` variables for
secrets kept in a vault (see [Configuration](configuration.md)).

### Control API options

For every command that needs the running engine (`status`, `reconcile`, `full-sync`, `approve`,
`held`, `report`, `lineage`, `history prune`, `quality`, `group review`, `correlation`,
`check-drift`, `unmanaged`, `adopt`, `retry`, `discard`, `apply-config`, `simulate`, `preview`,
`backup`, `support-bundle`, `license show`, `password set`, `password change`, `password queue`,
`password rotate-key`, `password rotate-agent-ca`, `password agent add`, `bind`, `list` and
`revoke`, and `config diff --running`; from 0.7.0 also `grants`, `inventory`, `password reset`,
`password unlock` and `password policy`; from 0.11.0 `reject`, `replay`, `assessment` and `transfer
report`):

| Option | Variable | Meaning |
|---|---|---|
| `--api ADDR` | `SYNCD_API` | The API's address: `host:port`, or `unix:/path` for a control socket. Default `api.control_socket` when it exists, else `api.listen` (an unspecified address becomes loopback) |
| `--api-ca FILE` | `SYNCD_API_CA` | The CA that signed the API's certificate. Default `ca.crt` next to `api.tls.client_ca_file` |
| `--api-cert FILE` | `SYNCD_API_CERT` | The client certificate. Default `cli.crt`, else `client.crt`, next to `api.tls.client_ca_file` |
| `--api-key FILE` | `SYNCD_API_KEY` | The client certificate's private key file (a PEM file, not a token). Goes with `--api-cert` |

### The control socket

`api.control_socket` is a Unix socket, mode 0600, that serves the whole control API to the
engine's own user and root, without certificates. The installed configuration has it commented
out, and uses mutual TLS instead. To use it on a host, uncomment it in the `api` section of
`/etc/syncd/engine/engine.yaml` and restart the engine:

```yaml
api:
  control_socket: /run/syncd/control.sock
```

The engine's unit creates `/run/syncd` (`RuntimeDirectory=syncd`, mode 0750) and removes it when
the engine stops. `syncd` commands run as root then use the socket. A host installed before 0.3.0
keeps its `engine.yaml`, without the commented line: add it. The container image sets it, for
`kubectl exec`.

In strict [control API access](#control-api-access) the socket reads and operates and applies no
configuration; it may still set passwords and rotate the password keys, since it is the engine's
own user, and, from 0.5.1, take the backups of an engine that holds password keys. On such an
engine, `syncd backup` and `syncdctl backup --to` need the socket: the command line's certificate
is refused them.

### Control API access

New in 0.5.0. Every call of the control API has a tier, each including the one before:

| Tier | What it allows |
|---|---|
| `read` | The status, the lists (dead letters, held changes, quarantine, data quality, unjoined records, queued passwords, agents), the running configuration, the reconciliation report; up to 0.10.2 also simulations |
| `operate` | Runs (`reconcile`, `full-sync`, `check-drift`, `unmanaged`), `approve`, `retry`, `discard`, joins, `adopt`, group reviews, a person's own password change, revoking an agent, backups and HA snapshots of an engine that holds no password keys, connector checks and discovery, previews, and `--reveal`; from 0.11.0 also simulations, rejecting a decision, replays, assessments and the correlation workbench |
| `operate` and `passwords` | Setting passwords and deciding who else can: `syncd password set`, `password agent add` and `bind`, `password rotate-key` and `rotate-agent-ca`, and the passive engine of a pair forwarding what agents sent it. From 0.5.1, on an engine that holds password keys (a password key or the agents' CA on disk), also what hands them out: backups, HA snapshots and following the password queue (`Backup`, `PullSnapshot`, `PullSnapshotFiles`, `FollowPasswordQueue`; `SnapshotManifest`, a list of files, stays at `operate`) |
| `configure` | Applying a configuration (`ApplyConfig`: the console's publish, `syncd apply-config`) and installing a license on an engine; from 0.7.0 also the console's grants (`ApplyGrants`, `syncd grants --apply`) |

0.7.0 adds calls to these tiers, and certificates keep the tiers they had: `ListGrantStates` and
`GetPasswordPolicy` are `read`; `ListInventory` is `operate`; `ResetPassword` and
`UnlockAccount` are `operate` and `passwords`, as the other calls that set passwords; and
`ApplyGrants` is `configure`, so the console, whose certificate is listed under `configure`, sends
grants, and the command line's certificate lists them but cannot apply them. The console's
pages new in 0.7.0 that set passwords go through the same check: for **My password** and reset
links (`ResetPassword`, `UnlockAccount`, to the engine `CONSOLE_SELF_SERVICE_ENGINE` names) and
the **Password agents** page (`AddPasswordAgent`, `BindPasswordAgent`), the console's
certificate (`syncd console`) must be listed under `api.access.passwords` on the engine's host,
or the engine refuses (`ResetPassword sets passwords: in strict mode it needs a client
certificate listed under api.access.passwords ...`).

0.9.1 adds three calls: `ExplainRecord` (`syncd correlation explain`) is `read`,
with `operate` to reveal values; `ResolverAsk` (`syncd resolver ask`) is `operate`; and
`ExistingDryRun` (`syncd dry-run existing --engine`) is `operate` for the running
configuration and `configure` for a file sent as a candidate, like `FirstLoadDryRun`. So on a
strict host the command line can have the engine rehearse the configuration it runs, not a new
file: that is refused (`a rehearsal of another configuration than the running one needs the
configure tier`), and a new file is rehearsed with the engine stopped, on a restored backup,
or with a certificate listed under `configure`.

0.9.2 adds the run kind `push` to `StartRun` (`operate`, as the other runs). 0.9.3 adds
`RebuildView` (`syncd correlation rebuild`, the console's **Rebuild view**) at the `configure`
tier: on a strict host the command line's certificate cannot rebuild a view unless it is listed
under `configure`; the console's can. Its `DiscardDeadLetterRequest` gains `all` and
`error_contains` (`syncd discard --all`), still `operate`. 0.9.4's `ListQualityRequest` gains
`after` and `QualityPage` gains `next`, at `read`. An older client works as before with each.

0.11.0 moves `SimulateConfig` from `read` to `operate`: a simulation reads the files, environment
variables and secrets a candidate names. A monitoring certificate listed under `read` only can no
longer simulate; the console's and the command line's can. Its new calls are at `read`
(`GetReplayCoverage`, `ExplainEntity`, `GetAssessment`, `ListAssessments`, `ListAssessmentFindings`,
`GetRegistryRecord`, `ListRegistryReviews`, `ListRelationships`, `PreviewRelationshipEnd`), at `operate` (`RejectDecision`, `StartReplay`,
`GetReplay`, `ListReplays`, `CancelReplay`, `ExpireReplay`, `StartAssessment`, `CancelAssessment`,
`ExpireAssessment`, `ProfileKeys`, `CompareJoinRules`, `ApplyRegistryDecision`) and at `configure`
(`EndRelationship`).

Two settings narrow what a caller at `operate` can do. `api.access.approvers` names the
certificates whose approvals count toward a decision's two
([Approvers](configuration.md#approvers)). From 0.12.0 a connector check, a discovery, a live
preview or a dry run of a configuration that is not applied yet reads files only in the directories
the running configuration reads from, and in those `api.probe_paths` lists
([Probe paths](configuration.md#probe-paths)). And from 0.11.0 such a configuration sends a secret
the engine holds only where the running one sends it.

`api.access` in the host's `engine.yaml` says which client certificate (by common name, or
`uri:` and a URI subject alternative name, or `*`) has which tier:

```yaml
api:
  access:
    mode: strict
    configure: [syncd console]         # console-client.crt
    operate: [syncd command line]      # cli.crt, which the syncd group can read
    read: []                           # a monitoring system's certificate, say
    passwords: []                      # who may set passwords, besides the control socket
```

- **A host installed with 0.5.0 or later is strict**, and so is the container image's initial
  configuration (with `syncd engine`, the chart's engine certificate, under `operate` and
  `passwords`). `sudo syncd apply-config` is refused there: configurations go through the console,
  with its approvals, tests, ticket and pre-publish hook.
- **A host upgraded from 0.4.x stays compatible** (no `access` section: every certificate of the
  CA may do everything) and says so at every start, in `syncd status` (`control API access:
  COMPATIBLE: ...`) and on the console's engine page. Opt in with
  `sudo syncdctl api-access strict` (`--dry-run` first), on both hosts of a pair; it validates the
  file, restarts the engine, checks the status and puts the previous file back if anything fails,
  keeping a copy in `/etc/syncd/engine/before-api-access-<time>/`. Then import the running
  configuration in the console, so that the next publish carries the same `api` section. The
  command does not edit an `api` section written on one line, and there is no command back to
  compatible: restore the saved copy.
- **Signed configurations.** `sudo syncdctl api-access signing-key --from-console` installs the
  console's public key as `/etc/syncd/pki/console-signing.pub` and names it in
  `engine.config_signing_keys`; with `--require` it also sets `engine.require_signed_config`, and
  the engine then applies only what that console signed for it. With the console on another
  host, write its key with `syncd-console admin config-signing-key --out FILE` there and pass the
  file instead. `syncd status` shows `signed by key <id>` for what runs.
- **A configuration the console did not publish** (`syncd apply-config` in compatible mode, or the
  file edited on the host) is shown in `syncd status`, and the console records
  `config.unpublished-running` in its audit trail, raises the webhook event of that name, and
  warns on the engine's page.
- **An engine that holds password keys** (from 0.5.1). Its backups, HA snapshots and password
  queue carry the keys or are sealed to them, so in strict mode only the control socket and a
  certificate listed under `api.access.passwords` get them. On a host, uncomment
  `api.control_socket` for `syncd backup` and `syncdctl backup --to`; in a pair that delivers
  passwords, list the certificate the passive engine pulls snapshots with under `passwords` on
  both hosts (`syncdctl ha` and `api-access` say so). The plain-text loopback listener serves
  them only with both `api.local_control` and `api.local_reveal`.
- `sudo syncdctl api-access status` prints the engine's lines on access and on who applied the
  running configuration. Refusals are logged as `refused a control request`.

The engine refuses a published configuration that changes `api`, `engine.require_signed_config`,
`engine.config_signing_keys` or, from 0.5.1, `passwords.key_file`: those are changed on the host. See [Security](security.md) for
the reasoning, and [Troubleshooting](troubleshooting.md#the-command-line) for the refusals.

## syncdctl commands

`syncdctl` installs, upgrades, backs up and rolls back syncd. Run it as root.

| Command | Options | What it does |
|---|---|---|
| `install` | `--local-database`, `--database-url-file FILE` or `--database-url URL`; `--listen ADDR`, `--fips`, `--no-start` | First installation ([Installation](install.md#syncdctl-install-options)). From 0.5.5 `--database-url-file` reads the database's URL from the first line of a file: a URL with a password on the command line can be read by every account on the host (`ps`) and stays in the shell's history. Run on a host whose installation did not finish, it finishes it (see [Finishing an installation](#finishing-an-installation)) |
| `register` | | New in 0.5.5: finishes an installation made with `--no-start`, or one that stopped. From 0.6.1 it issues the control API's certificates that are missing and installs the units before it starts the services and registers the engine in the console (see [Finishing an installation](#finishing-an-installation)) |
| `upgrade RELEASE` | `--yes`, `--no-rollback`, `--skip-db-backup`, `--reinstall` | Upgrades a bundle install to a `.tar.gz` or unpacked release ([Upgrade](install.md#upgrade)). From 0.5.1 it checks that `pg_dump` can dump the console's database before it stops anything, and `--skip-db-backup` always leaves the database out. From 0.5.5, without that dump a schema change of the new release cannot be undone: the upgrade says so before it starts, its own rollback leaves the new release in place when the database's schema changed, and `syncdctl rollback` refuses until the database is back at its old schema (restore it from a backup of your own first) |
| `rollback` | `--keep-data`, `--skip-schema-check`, `--yes` | Back to the previous release, restoring the backup taken before the upgrade ([Rollback](install.md#rollback)). From 0.5.1 `--keep-data` is also refused when the console's schema changed, and a full rollback checks first that there is room to restore. From 0.5.5 `--keep-data` is refused too when the schema cannot be checked (no backup records it, or the database does not answer), unless `--skip-schema-check` is added; the database is restored when its schema is not known, as when it changed |
| `backup` | `--skip-db-backup`, `--leave-stopped` | A [host-local backup](#host-local-backups): stops syncd briefly to take a consistent copy; prints its directory. `--leave-stopped` leaves the services stopped afterwards. From 0.5.1 it checks the room and `pg_dump` before it stops anything |
| `backup --to DIR\|s3://bucket/prefix` | `--keep N`, `--skip-db-backup`; from 0.4.1 `--sse`, `--endpoint`, `--region`, `--s3-ca` | An [off-host backup](#off-host-backups) of the running engine, with the console's database, `/etc/syncd` and (from 0.4.1) the console's master key beside it. Nothing is stopped. From 0.5.0 a password-key passphrase file inside `/etc/syncd` is left out, with a warning. From 0.5.5 `--keep` removes older backups only once every part of the new one is stored. New in 0.4.0 |
| `restore DIR` | `--yes` | Restores a host-local backup: engine store, console files and database, `/etc/syncd`. From 0.5.1 it checks first that `/var/lib/syncd` has room for the copy it makes beside the live data, and changes nothing when it has not. From 0.5.5 a backup taken with `--skip-db-backup` keeps the database as it is, and says so before it starts |
| `restore --from DIR\|s3://...` | `--name syncd-<host>-<time>`, `--yes`; from 0.4.1 `--sse`, `--endpoint`, `--region`, `--s3-ca` | Restores an off-host backup, the newest or the named one ([Restoring an off-host backup](#restoring-an-off-host-backup)). New in 0.4.0 |
| `support-bundle [FILE]` | | Writes a [support bundle](#support-bundle). New in 0.4.0 |
| `status` | | Releases, services, health, store format, when the control API's certificates expire, public URL, host-local backups. From 0.5.5 it says when the installation is not finished |
| `renew-certs` | `--new-ca`, `--yes` | Renews the control API's certificates, restarts the engine with them and gives the console its new credentials (see [Certificates](#certificates)) |
| `cli-cert` | | Issues the command line's client certificate, if it is missing |
| `api-access strict` | `--dry-run`, `--yes` | Opts a host upgraded from 0.4.x in to strict [control API access](#control-api-access). New in 0.5.0 |
| `api-access signing-key FILE\|--from-console` | `--add`, `--require`, `--dry-run`, `--yes` | Installs the console's configuration signing key; `--require` makes the engine apply only signed configurations; `--add` keeps the keys already there (a rotation). New in 0.5.0 |
| `api-access status` | | The engine's lines on access and on who applied the running configuration. New in 0.5.0 |
| `ha init` | `--name PAIR`, `--lease-url-file FILE` (from 0.5.5: the lease database's URL on the file's first line, kept off the command line), `--lease-url URL` or `--lease-path FILE`, `--advertise HOST[:PORT]`, `--member NAME`, `--ttl SECS`, `--snapshot-every SECS`, `--join-file FILE`, `--dry-run`, `--yes` | Makes this host the first engine of an [active/passive pair](#high-availability) and writes a join file for the second. New in 0.5.0. From 0.5.1, with `--lease-path`, it (and `ha join`) writes the engine's drop-in for the lease file's directory, and on a first host whose engine does not see the lease it puts the previous settings back |
| `ha join FILE` | `--advertise`, `--member`, `--dry-run`, `--yes` | On the second host, with that file. New in 0.5.0 |
| `ha register NAME HOST:PORT` | `--update` | Registers the pair's other engine in this host's console. New in 0.5.0 |
| `ha status` | | The engine's line on the pair. New in 0.5.0 |
| `license install FILE` | | Checks a license file with the release's keys, installs it as `/etc/syncd/license.lic`, sets `CONSOLE_LICENSE_FILE` and restarts the console. A renewal is the same command. New in 0.5.0 (see [Licensing](licensing.md)) |
| `license status` | | The license's state, the managed identities and the installation id (`syncd-console admin license` prints the same where there is no `syncdctl`, and `syncd license show` on an engine without a console). New in 0.5.0 |
| `uninstall` | `--purge`, `--yes` | Removes syncd ([Uninstall](install.md#uninstall)) |
| `version`, `help` | | |

Environment variables it reads:

| Variable | Default | |
|---|---|---|
| `SYNCD_HEALTH_TIMEOUT` | 120; from 0.12.0, 600 for a new release and 120 for a service that stopped or is only restarted | Seconds to wait for both services to be healthy. Raise it for an upgrade that migrates a very large store or console database (`sudo SYNCD_HEALTH_TIMEOUT=3600 syncdctl upgrade <bundle>`, or before `apt` or `dnf`); a value sets both. The new release's `syncdctl` does the waiting, so an upgrade to 0.12.0 already has the longer one. After 30 seconds it says `still waiting for the ...` and which log to follow |
| `SYNCD_KEEP_BACKUPS` | 3 | Host-local backups kept after an upgrade. From 0.5.5 the newest, taken by the upgrade itself, is always kept (0 counts as 1) |
| `SYNCD_SKIP_DB_BACKUP` | | `1` in the package manager's environment (`sudo SYNCD_SKIP_DB_BACKUP=1 apt install ...`) leaves the console's database out of the backup a package upgrade takes. New in 0.5.1 |
| `SYNCD_PG_SOCKET`, `SYNCD_PG_PORT` | `/var/run/postgresql`, 5432 | Where `--local-database` reaches PostgreSQL |

`upgrade`, `rollback` and `uninstall` refuse to run on a host installed from a package; use the
package manager there. Only one `syncdctl` that changes something runs at a time
(`/run/syncdctl.lock`). From 0.5.5 a run that stopped the services and is interrupted (Ctrl-C, an
error) before it changed anything starts them again, and leaves no half backup. `upgrade`,
`backup`, `restore`, `rollback` and the package upgrades start again, and check, only the services
that were running before: a console stopped on purpose stays stopped (`syncd was not running
before: it is left stopped`). Removing the package disables and stops the services; installing it
again enables and starts those that were enabled and running when it was removed. From 0.5.0
`syncdctl ha init` and `ha join` set up an HA pair on two hosts
(see [An active/passive pair on hosts](install.md#an-activepassive-pair-on-hosts)); they open no
firewall ports. The join file holds the CA's private key, the lease database's URL and, when the
keys are sealed, the password-key passphrase: copy it as a secret and delete it on both hosts
afterwards. `syncdctl license` was not run on a packaged host before the release.

From 0.12.0:

- **A background task that does not work no longer undoes an upgrade.** `syncdctl` asks the
  console's `/livez` rather than `/healthz`, and names tasks that do not work in a warning, before
  the upgrade and after it (`the console serves, but not all of its background tasks work: ...`).
- **A restore whose database part fails says where things stand**: what is restored already, that
  the services are stopped, and `To try again: syncdctl restore <dir>`. Before, it ended with only
  the message of PostgreSQL's tool.

### Finishing an installation

New in 0.5.5. An installation has not finished when it was made with `--no-start`, or when its run
stopped before the engine was registered in the console: the services did not start, the
registration failed, or (with 0.6.0) `openssl` failed while it issued the control API's
certificates. `syncdctl status` then says `install:   NOT FINISHED (the engine is not registered in
the console): syncdctl register`. Once the cause is fixed:

```bash
sudo syncdctl register                                 # or run the installer again:
sudo ./syncd-0.7.0-linux-x86_64/install.sh
```

From 0.6.1 either one issues the control API's certificates that are missing (under the CA
`syncdctl` made; a `ca.crt` you put there without its `ca.key` is left as it is), installs the
systemd units, then starts the services, waits for them and registers the engine in the console
as `local`. The installer finishes with its own release, which may be newer than the one the
stopped run installed (`the installation of syncd <old> did not finish: finishing it with syncd
<new> and the configuration it wrote (the options given now are not used)`); an installation for
FIPS mode is finished with a FIPS build only. On a package install, installing the package again
says `the installation did not finish: syncdctl register finishes it`.

**A 0.6.0 install that stopped after `==> installing syncd 0.6.0`** (no `/etc/syncd/pki/ca.key`
or `engine.key`, no `syncd.service`): 0.6.0's `openssl` failed, and what it said was not shown.
0.6.0's own installer run again, or its `syncdctl register`, only starts the services, which
cannot start without their keys and units. Run the installer of 0.6.1 or later (`install.sh`
from the bundle), or install that release's package and run `sudo syncdctl register`. If `openssl` fails again, its
errors are shown, followed by `openssl could not make <what> (above)`. See
[Troubleshooting](troubleshooting.md#installation-and-upgrade).

## Held changes

New in 0.4.0. A publication can hold changes rather than apply them at once: outside its change
window, over a modification, add or deletion threshold, while a canary soaks or after it failed,
in report mode, for an expired group, or, from 0.11.0 with `anomaly`, because it is far more than
usual. A held change is never replayed: when its hold ends, the
entity is planned again from its current state. How each guard rail works is in
[Change safety and lifecycle](change-safety.md#held-changes).

| Where | Shows |
|---|---|
| `syncd status` | Under each publication, `held:` with the counts by reason, when the change window opens, a soaking canary, and the approval needed |
| `syncd held <publication>` | Each held change, with `--kind` and `--reason` filters |
| The console's engine page | The **Held changes** card, with **Approve and apply** |
| `syncd_held_changes{publication,reason}` | The count per reason (0 for a reason with none) |
| `SyncdChangesNeedApproval`, `SyncdCanaryFailed` | Alerts for the reasons that need someone |

The reasons `window` and `canary` clear by themselves, and `report` until the publication is
switched to `mode: apply`. `overdue`, `modifications`, `additions`, `deletions` and
`canary_failed` need an approval: find out why first (a source read that changed a column for
everyone, a rule with wider effect than meant), then `syncd approve "publication <name>"`, or
**Approve and apply** in the console. `expired` clears with `syncd group review`. `unusual` (from
0.11.0) waits for a decision of its own, `syncd approve "<scope>" --decision <id>` or `syncd
reject`, which `syncd status` lists under `baselines:`; a plain approval does not release it (see
[Holding unusual changes](change-safety.md#holding-unusual-changes)). See
[Troubleshooting](troubleshooting.md#held-changes-and-change-safety).

From 0.5.0 held changes are kept in the store and only counted in memory, and a reconciliation or
reload no longer drops a hold written for an entity after the pass went by it: such a change stays
in `syncd held` until it is applied. Approving is not blocked by the license: see
[What publishing is blocked blocks](licensing.md#what-publishing-is-blocked-blocks).

## Unmanaged entries

New in 0.5.0. An **unmanaged entry** is an entry of the kind a publication manages that its target
holds and no publication exported: an account made by hand in a managed OU, one that predates
syncd, a service account. syncd also lists **members of privileged groups that no rule accounts
for** (`unmanaged.privileged_groups`, and every computed group with `manual_members: report`).
These are not the `orphans` of `syncd status`, which are source records that joined no entity.
syncd reads the target for this and writes nothing there.

```yaml
publications:
  - name: people_to_ad
    unmanaged:
      # scheduled: false                     # keep it out of the drift check's schedule
      bases: ["OU=Staff,DC=corp,DC=example,DC=com"]   # where to look, if not where dn says
      ignore:
        - "*,OU=Service Accounts,DC=corp,DC=example,DC=com"
        - "(description=break-glass*)"
      privileged_groups: ["CN=Domain Admins,CN=Users,DC=corp,DC=example,DC=com"]
```

- **When it runs.** After each scheduled drift check of a publication that has `drift` (a
  read-only paged search; `scheduled: false` turns that off), and on demand with
  `syncd unmanaged [--publication P]` or **Check now** on the console's **Unmanaged entries**
  page. `syncd unmanaged --last` prints the last result.
- **What it lists.** Each entry with its creation time, its last sign-in where the directory keeps
  one (the attribute is named: `lastLogonTimestamp` is a sign-in, `pwdChangedTime` only a password
  change) and whether it is enabled; each unaccounted member with its group (nested groups are
  resolved in Active Directory). The list stops at 200 entries and 200 members (`and N more`);
  the counts are whole. From 0.12.0 a member whom a grant of the console in effect accounts for
  is not listed. Entries `ignore` matches (a DN pattern with `*`, or an LDAP filter in
  parentheses) are counted as ignored, not listed. A result marked `stopped` could not finish,
  and its counts are of what was read. An Entra ID target skips users synchronised from
  on-premises AD and counts them.
- **Adopting.** For an entry that belongs to a person syncd knows but has not exported yet,
  `syncd adopt --publication P --dn '<dn>' --entity <id>` (or **Adopt** on the page, an operator
  action) moves it where the publication places it, updates it and manages it from then on. The
  report counts adopted entries. For anything else: fix the source or join the record, add the
  entry to `ignore`, or remove it in the directory yourself; syncd never removes what it does not
  manage.
- **Targets.** LDAP and Active Directory; SCIM and Entra ID for users only (no privileged groups;
  `ignore` patterns match the user's name). 389 Directory Server and PingDirectory were
  unit-tested only, and no real Entra tenant or SCIM provider was used.

| Where | Shows |
|---|---|
| `syncd status` | `unmanaged: N of M entries (K ignored); privileged: ...; checked ... ago` under the publication |
| `syncd unmanaged`, `syncd report` | The entries and members; the report as rows of kind `unmanaged` and `unmanaged_privileged` (see [Reports](reports-and-data-quality.md#reconciliation-reports)) |
| The console | The **Unmanaged entries** page, with **Check now** and **Adopt** |
| Metrics | `syncd_target_unmanaged`, `syncd_target_unmanaged_ignored`, `syncd_target_unmanaged_privileged`, `syncd_target_unmanaged_checked_timestamp_seconds`, `syncd_target_unmanaged_failed` (all by `publication`) |
| Alerts | `SyncdUnmanagedEntriesGrew`, `SyncdUnmanagedPrivilegedMembersGrew` |

## Entity history

The engine keeps a history entry per change of each entity, which lineage and the console's
explorer show. It prunes it an hour after it starts and every hour after that:

- entries older than `engine.history.keep_days` (30) go, except the newest
  `engine.history.min_per_entity` (10, new in 0.4.0) of each entity;
- then each entity keeps at most `engine.history.keep_per_entity` (100);
- from 0.10.0 a multi-valued attribute that keeps more than 16 of its values (a large group's
  members) is recorded by the values that went and came, not both whole lists: `syncd lineage`,
  `syncd identity history` and the console show it as "removed X, added Y" (`partial` in their
  JSON), and 0.9.4 cannot read such an entry;
- an entity with an open held change or a dead letter keeps every entry, past both, until it
  clears. Before 0.4.1, `keep_per_entity` applied to those entities too.

`syncd history prune --now` prunes at once. What is kept shows in `syncd status` (`history:`), the
console's engine page, and the `syncd_history_*` metrics. The arithmetic for disk is in
[Entity history](availability-and-sizing.md#entity-history), and the settings in
[History retention](reports-and-data-quality.md#history-retention).

## Backups

Two kinds, from 0.4.0:

| | [Off-host backups](#off-host-backups) | [Host-local backups](#host-local-backups) |
|---|---|---|
| Command | `syncdctl backup --to <dir \| s3://...>`, `syncd backup --to ...`, or on a schedule (`engine.backup`) | `syncdctl backup`; every upgrade takes one |
| The engine | Keeps running: a consistent checkpoint of its store | Stopped while its store is copied |
| Where | A directory (a mounted share) or S3 | `/var/lib/syncd/backups` on the host |
| Holds | The store, the configuration file, the password key and agent CA (sealed or not, as on disk); with `syncdctl`, the console's database, `/etc/syncd` and, from 0.4.1, the console's master key | The store, the console's files with the master key, the console's database, `/etc/syncd` |
| Restore | `syncdctl restore --from ...`, or `syncd restore --from ...` | `syncdctl restore <dir>`, `syncdctl rollback` |

### Off-host backups

```bash
sudo syncdctl backup --to s3://backups/syncd/prod --keep 14 --sse AES256   # or --to /mnt/backups
sudo syncdctl backup --to /mnt/backups/syncd                                # a mounted share
```

Nothing is stopped. The engine takes a consistent checkpoint of its store while it runs, and
streams it with its configuration file, its password key and the password agents' CA as one
`syncd-<host>-<time>.tar.zst`, with a manifest beside it (`syncd-<host>-<time>.manifest.json`:
sizes and SHA-256 per file, the syncd version and the store format). `syncdctl` runs `syncd
backup` as the engine's user, and adds beside it, named after it:

- `<name>.console.dump`: the console's database (`pg_dump --format=custom`), dumped as the
  console's user;
- `<name>.etc.tar.gz`: `/etc/syncd`, with the service settings, the PKI and `engine.env` and its
  secrets. From 0.5.0 a password-key passphrase file inside `/etc/syncd` (and its `.previous`) is
  left out, with a warning, since it would travel with the sealed keys it opens: move it to
  `/etc/syncd-keys/` and back it up apart. A passphrase written into `engine.env` itself
  (`SYNCD_PASSWORD_KEY_PASSPHRASE`) cannot be left out, and the backup warns;
- `<name>.console-master.key`: the console's master key (`/var/lib/syncd/console/master.key`),
  without which the restored database's sealed secrets do not open. New in 0.4.1. When
  `CONSOLE_MASTER_KEY` is set in `console.env` instead, the key is in `/etc/syncd`'s archive, and
  `syncdctl` says so.

It ends by listing what the backup holds. `--keep N` removes the oldest backups there beyond `N`,
ordered from 0.5.1 by when they were taken (0.5.0 ordered them by name, so by host first). From
0.5.5 the database dump and `/etc/syncd`'s archive are made first, before anything is written to
the destination: when either fails, nothing is written there and no backup is removed. The oldest
backups are removed last, by `syncd backup-prune`, once every part of the new one is stored, so a
backup that fails part way never costs an older, whole one. When adding a part beside the engine's
archive fails, `syncdctl` says the backup is `INCOMPLETE`: delete its files (`<name>.*`) there and
take another.
`--skip-db-backup` leaves the database out. `--sse`, `--endpoint`, `--region` and `--s3-ca`, as for
`syncd backup` below, are passed on to every command that writes a part of the backup (new in
0.4.1; 0.4.0 refused them). Other options are refused.

- **A directory destination** must be writable by the `syncd` user, which writes the archive:
  `sudo install -d -o syncd -g syncd -m 0700 /mnt/backups/syncd`. `syncdctl` writes the other
  files there as root, mode 0600.
- **An engine that holds password keys**, in strict access: `syncdctl backup --to` runs `syncd
  backup` as the engine's user, which from 0.5.1 is served only through the control socket.
  Uncomment `api.control_socket` in `/etc/syncd/engine/engine.yaml` and restart the engine first;
  without it the backup fails, and `syncdctl` says so (see
  [Control API access](#control-api-access)).
- **A failed backup leaves nothing** from 0.5.1: no archive without its manifest. Such an archive,
  left by a failed backup of an earlier release, is not a backup: listings, restores and `--keep`
  pass over it, so delete `syncd-<host>-<time>.tar.zst` by hand where it has no
  `.manifest.json` beside it.
- **Fixed in 0.4.1.** With 0.4.0, the upload of `/etc/syncd` to S3 failed on file permissions, and
  so did the console database's dump with `--local-database`; 0.4.0's backups also lack the master
  key. Take a new off-host backup after upgrading.

!!! warning "A backup is as sensitive as the store"
    The archive holds the entity data, and the password key and the agents' CA key as they are on
    disk: sealed when the engine has a passphrase, otherwise in the clear (see
    [The password keys](#the-password-keys)). `syncdctl`'s copy of `/etc/syncd` holds the engine's
    secrets and the control API's CA key, and the master key beside it opens every secret the
    console stores. In a directory these files are root's, mode 0600; in S3 only the bucket's
    access policy and encryption protect them. Protect the destination, and ask S3 for
    server-side encryption (`--sse`). The 0.4.0 documentation said the password key was already
    encrypted on disk; it was not.

**`syncd backup`**, the command underneath, for an engine without `syncdctl` (a container, a
pair):

| Option | Meaning |
|---|---|
| `--to DIR\|s3://bucket/prefix` | Where to write |
| `--keep N` | Remove the oldest backups there beyond `N` |
| `--include-console-db URL` | Also dump the console's database (`pg_dump`) beside the archive |
| `--endpoint URL` | An S3-compatible store (MinIO): `https://minio.example.gov:9000`. Path-style addressing is used with an endpoint. Default `AWS_ENDPOINT_URL_S3`, else AWS by region |
| `--region R` | The bucket's region. Default `AWS_REGION`, else `us-east-1` |
| `--sse MODE` | Server-side encryption: `AES256`, `aws:kms` or `aws:kms:<key id>` |
| `--s3-ca FILE` | PEM CA certificates for an endpoint with a private certificate |

`syncd backup` needs the control socket or mutual TLS, since the whole store leaves the engine;
on a plain-text loopback listener, both `api.local_control` and `api.local_reveal` (from 0.5.1;
0.5.0 took `local_reveal` alone). In strict access on an engine that holds password keys, the
certificate must also be listed under `api.access.passwords`, or the call go through the socket. Without the options,
`AWS_ENDPOINT_URL_S3` (else `AWS_ENDPOINT_URL`) and `AWS_REGION` (else `AWS_DEFAULT_REGION`) in
`/etc/syncd/engine.env` give the endpoint and the region. `syncdctl backup --to` passes the four
S3 options on (it makes a relative `--s3-ca` absolute; the file must be readable by `syncd`).

**S3 credentials** come from the engine's environment, `/etc/syncd/engine.env` on a host, in this
order:

1. `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` (with `AWS_SESSION_TOKEN` for temporary ones);
2. a web identity token, `AWS_WEB_IDENTITY_TOKEN_FILE` with `AWS_ROLE_ARN`, exchanged with STS
   (what IRSA, an IAM role for the service account, sets on a pod);
3. the shared credentials file (`AWS_SHARED_CREDENTIALS_FILE` or `~/.aws/credentials`, profile
   `AWS_PROFILE` or `default`);
4. from 0.5.0, the role of the EC2 instance it runs on (the instance metadata service, version
   2), unless `AWS_EC2_METADATA_DISABLED=true`.

Off EC2 with none of the first three, the `no AWS credentials` error now comes after a short wait
for the metadata service: set `AWS_EC2_METADATA_DISABLED=true` in `engine.env` to skip it.
Requests are signed with SigV4, with the FIPS provider in FIPS mode. A large archive goes up as a
multipart upload.

**EKS Pod Identity does not work**, though this page said it did up to 0.11.0: with only a Pod
Identity association the engine finds no credentials of its own and goes on to the node's role. Use
IRSA. From 0.12.0 the engine asks the metadata service directly even with `HTTP_PROXY` set; before,
it asked the proxy unless `NO_PROXY` named `169.254.169.254`.

From 0.12.0 a request to S3 that fails for a passing reason is made up to five times, and a role's
credentials are looked up again when they expire during an upload. An archive may be about 250 GiB
(156 before). No upload of that size, and none to a real S3 service, was tried.

**Give the bucket a lifecycle rule for incomplete multipart uploads**
(`AbortIncompleteMultipartUpload`, a few days). Backups that a release before 0.12.0 cut off left
uploads that S3 still stores and bills, and an engine that is killed can still leave one. In a
directory there is nothing to do: from 0.12.0 the next backup of the same host removes leftovers
older than a day.

### Scheduled backups

```yaml
engine:
  backup:
    to: s3://backups/syncd/prod   # or a directory, which needs a drop-in (What runs where)
    every_secs: 86400             # a day (the default); at least 60
    keep: 14                      # the default; older ones are removed after each success
    # endpoint: https://minio.example.gov:9000
    # region: eu-west-1
    # sse: aws:kms                # AES256, aws:kms or aws:kms:<key id>
    # ca_file: /etc/syncd/minio-ca.pem
```

The engine takes one `every_secs` after the last success, which it records in its store, so a
restart does not take one at once; the first after a start waits a minute unless one is overdue.
A scheduled backup holds the engine's part only: the console's database and `/etc/syncd` are not
in it. Back those up with `syncdctl backup --to`, or your database's own backups.

From 0.12.0 a scheduled backup that failed is taken again after 10 minutes, then after 20, 40 and so
on, up to the interval; each failed try raises `backup.failed`. When the backup is good and only the
removal of older ones fails, it counts as taken: the status says `OLDER ONES NOT REMOVED`, and
`SyncdBackupPruneFailed` fires. Before, such a backup counted as failed. A backup does not go on
across a reload, so frequent publishing can keep a long one from ending.

| Where | Shows |
|---|---|
| `syncd status`, the console's engine page | `backups: to ... every ..., last ... ago (...), next in ...`, with `FAILED <ago>: <why>` after a failure |
| Metrics | `syncd_backup_last_success_timestamp_seconds`, `syncd_backup_interval_seconds`, `syncd_backup_last_bytes`, `syncd_backup_last_failure_timestamp_seconds`, `syncd_backup_pruned_total`; from 0.12.0 `syncd_backup_prune_failed` |
| Alert `SyncdBackupStale` | No scheduled backup has succeeded for two intervals |
| Alert `SyncdBackupPruneFailed` | From 0.12.0. Backups are taken, but older ones beyond `keep` could not be removed for 30 minutes |
| Webhook `backup.failed` | An attempt failed |
| The log | `backup written`, `backup failed` |

### Restoring an off-host backup

```bash
sudo syncdctl restore --from s3://backups/syncd/prod             # the newest
sudo syncdctl restore --from s3://backups/syncd/prod --name syncd-idm1-20261108T020000Z
```

`syncdctl restore --from` asks first (`--yes` asks nothing), stops the services, then:

1. restores the engine store with `syncd restore --replace`: the store already there is moved to
   `/var/lib/syncd/engine/replaced-<time>`;
2. restores the console's database from the dump, dropping first the tables the dump does not
   have;
3. restores `/etc/syncd` from its archive, keeping the current `/etc/syncd/pki`, which the
   console's stored credentials match (the previous `/etc/syncd` is kept as
   `/etc/syncd.previous`). A password-key passphrase file inside `/etc/syncd`, which backups leave
   out from 0.5.0, is kept as the host has it; when the host has none, it says to put it back;
4. restores the console's master key from `<name>.console-master.key` (owner `syncd-console`,
   mode 0600); a different key it replaces is kept as `master.key.previous`. A backup taken before
   0.4.1 has none: the console keeps the key it has, which opens the restored database's secrets
   only if it is the same key. New in 0.4.1;
5. starts the services and checks them.

Give it the S3 options the backup was taken with (`--endpoint`, `--region`, `--s3-ca`; `--sse` is
not needed to read). In 0.4.0 every fetch of the dump and of `/etc/syncd`'s archive failed on file
permissions, silently. From 0.5.5:

- it checks first that `/var/lib/syncd` has room for the restored store beside the current one;
- when the engine's restore fails before it has touched the store (a wrong name, prefix or
  credentials, a backup that cannot be fetched whole), nothing is changed and syncd is started
  again; after that, the services stay stopped, and the output says where the previous store went;
- a part of the backup that cannot be fetched stops the restore there (`fetching <name>.<part>
  from ... failed: ...`), with the command to run again; a part the backup does not have (no dump
  after `--skip-db-backup`) is named, and the restore goes on, keeping what the host has;
- delete `/var/lib/syncd/engine/replaced-<time>` once the restored engine is good.

Before 0.5.5 a part it could not fetch was named (`<name>.<part> was not fetched: ...`), and the
restore went on without it.

For the engine alone, run `syncd restore` as the engine's user with the engine stopped, as
`syncdctl restore --from` does. From 0.5.1 every file it puts in place, the store's included, is
mode 0600, so a restore run as root leaves files the engine cannot read:

```bash
sudo systemctl stop syncd
sudo -u syncd syncd restore --from s3://backups/syncd/prod --replace
```

| Option | Meaning |
|---|---|
| `--from DIR\|s3://...` | Where the backups are |
| `--name syncd-<host>-<time>` | The backup to restore; the newest when left out |
| `--replace` | Move a store already in the data directory to `<data_dir>/replaced-<time>/` instead of refusing |
| `--data-dir DIR` (global) | Restore into another directory |
| `--endpoint`, `--region`, `--sse`, `--s3-ca` | As for `syncd backup` |

- **Checked.** It refuses while the engine's control API answers, refuses a backup whose store
  format the installed release cannot read (install that release first), and checks every file
  against the manifest before it puts anything in place. An archive without a manifest is not
  listed or restored (from 0.5.1). From 0.5.5 `--replace` fetches and checks the backup before it
  moves the store in place aside. From 0.12.0 it also refuses while a process has the store open,
  whether or not its control API answers, and names the process.
- **Large backups in S3.** From 0.12.0 the download may take as long as data keeps coming, and goes
  on where it broke off. Up to 0.11.0 it ends after ten minutes, however often it is tried: fetch
  the backup's files (`syncd-<host>-<time>.*`) into a directory with another S3 client, and restore
  `--from` that directory.
- **The console's settings come back too.** `syncdctl restore` puts `/etc/syncd` back, with
  `console.env` in it: what was changed there since the backup is as it was. An
  [assistant](assistant.md) that was stopped since is allowed again: stop it again at once.
- **After the restore** (from 0.5.5), the snapshots an engine of a pair received or took of the
  old store are dropped, so the next start does not swap one in over the restored store, and that
  start reads PostgreSQL replication streams in full, since their slots have moved past the
  backup. From 0.7.0 that start also gives the store a new generation, and the console sends the
  engine every grant again (see
  [The console and the engine at different points](#the-console-and-the-engine-at-different-points)).
- **Sealed keys.** The password keys come back as they were backed up. When they are sealed, the
  engine needs the passphrase of the engine they came from; `syncd restore` says so when the
  passphrase it has is missing or does not open them (`the restored password key is sealed:
  ...`). See [The password keys](#the-password-keys).
- **The configuration** in the backup goes beside the live one, as
  `/var/lib/syncd/engine/engine.restored.yaml`, never over it: the host's `api` and `data_dir`
  may differ. `syncd config diff engine.restored.yaml /etc/syncd/engine/engine.yaml` says what
  changed since; publish the one you want.
- **Catching up.** The restored engine resumes its sources from the checkpoints in the backup, so
  changes since are read again where the source still has them, and its next reconciliation brings
  the targets in line (`syncd reconcile` runs one now). Password changes delivered after the backup
  are not sent again. Debezium does not send again what it sent after the backup: from 0.11.0 such a
  source is listed as `recovery required` (see [Failover](#failover)). A `dsml` target's file numbers go back with the store, and the far side
  passes over numbers it has read: see [When the connected side's numbers go back](air-gap.md#when-the-connected-sides-numbers-go-back).

On Kubernetes, see [Backups on Kubernetes](availability-and-sizing.md#backups-on-kubernetes).

### Host-local backups

```bash
sudo syncdctl backup                  # stops syncd briefly; prints the backup's directory
sudo syncdctl restore /var/lib/syncd/backups/20261127T101500Z-manual-0.7.0
```

A backup is a directory under `/var/lib/syncd/backups`, readable by root only, named
`<UTC time>-manual-<version>` or `<UTC time>-upgrade-<from>-to-<to>`. It holds:

| Part | From |
|---|---|
| `engine/` | The engine store, `/var/lib/syncd/engine`, with the password key and agent CA. From 0.5.5 its table files (`*.sst`, almost all of it) are hard-linked when the backups are on the store's file system (the default), and everything else is copied; on another file system the whole store is copied (with reflinks where the file system supports them) |
| `console/` | `/var/lib/syncd/console`, with the master key |
| `etc/` | `/etc/syncd`: configuration, secrets and the control API's certificates and CA key |
| `console.dump` | The console's database, `pg_dump --format=custom` |
| `info` | The version, the console's schema version, the store format and the reason |

- **Consistency.** Both services are stopped while the store is copied, so the copy is consistent.
  They start again afterwards if they were running. Plan for a short outage: dumping the console's
  database and copying its files and `/etc/syncd`, which is quick for a database of configuration
  versions and an audit log, and the store. From 0.5.5 the store's table files are hard-linked
  rather than copied when the backups are on the store's file system, so a large store adds little
  to the stop; with the backups on another file system the whole store is copied, and the stop
  grows with it, about as long as a copy of `/var/lib/syncd/engine` to that file system. The same
  holds for the backup an upgrade takes. From 0.5.1 room and a working `pg_dump` are checked before
  anything is stopped, every step is checked, a backup that fails part way is removed, and two
  backups in one second no longer go into the same directory.
- **Room.** A backup's linked table files are the store's own until the engine compacts them away,
  after which the backup keeps them: in time a backup takes as much room as the store. From 0.5.5
  the check before a backup counts the store's whole size and the console's files, a tenth more,
  and 100 MiB for the engine to go on writing.
- **Certificates kept by a rollback.** `syncdctl rollback` restores the console's database only
  when the schema changed (from 0.5.5, or is not known). When it keeps the database, it keeps `/etc/syncd/pki` too, since the
  console's stored credentials for the engine match the current certificates (after a
  `renew-certs`, say).
- **Restore** stops the services, puts every part back, always restores the console's database
  (dropping first the tables the dump does not have, then `pg_restore --clean
  --single-transaction`), and starts and checks the services. It warns when the backup was taken
  with another version, and refuses a backup whose store format the installed release cannot read.
  From 0.5.1 it copies the engine store and the console's files in beside the live ones and
  replaces them only once the copy is complete, after checking that `/var/lib/syncd` has room for
  it. The copies are its own, never links, so the restored store shares nothing with the backup.
  From 0.5.5 a backup taken with `--skip-db-backup` has no dump: the restore keeps the database as
  it is, and says so before it starts; the console starts on it only if it knows its schema.
- **Protect copies.** A backup holds the console's master key and the secrets in `/etc/syncd`.
- **Retention.** Upgrades keep the newest three backups (`SYNCD_KEEP_BACKUPS`), manual ones
  included. They stay on the host: use off-host backups for disaster recovery.

What else to keep, and how to recover on a new host, is in
[Sizing, availability and recovery](availability-and-sizing.md#disaster-recovery).

### The console and the engine at different points

New in 0.7.0, with governance. The console's database and each engine's store hold two halves of
one record: the console what it decided (assignments, the grants made of them, and which of them
each engine has been sent), the engine the grants it holds and enforces. Restore them **to the
same point**: a host-local backup does (`syncdctl restore` always restores the database with the
store), and so does an upgrade's rollback. An off-host engine backup (`syncd backup`,
`engine.backup`) and a database backup of your own are taken at different moments.

- **The engine restored to an earlier point** with `syncd restore` (or `syncdctl restore
  --from`), the usual case: the restored engine's first start gives its store a new generation,
  the console sees it at its next read of the grants' states (within about 10 seconds), and
  sends that engine every grant it holds for it again, each standing one as an upsert and each
  ended one as a remove; from 0.8.0 a revocation the engine has already carried out is sent as a
  remove, so it is not carried out a second time. The engine takes what it holds already as no
  change. The console logs
  `the engine's store was replaced; its grants are sent again` and audits
  `governance.delivery.redelivered`. Nothing needs doing.
- **The engine's files put back another way** (a copy of the data directory, a volume snapshot)
  keep the generation they had, so the console does not know; **the console's database restored
  alone** is the same. Send everything again by hand:

    ```bash
    sudo runuser -u syncd-console -- env -C / \
      $(sudo grep -E '^[A-Za-z_][A-Za-z0-9_]*=' /etc/syncd/console.env) \
      CONSOLE_DATA_DIR=/var/lib/syncd/console \
      /opt/syncd/current/bin/syncd-console governance redeliver --engine <name>
    ```

    with the console's settings, as for the
    [`syncd-console admin`](admin-guide.md#command-line-administration-syncd-console-admin)
    commands. It prints `queued for <name>: N grants standing, N ended; a running console
    delivers them`: every grant the console holds for that engine is queued again, the same way.
    Also audited as `governance.delivery.redelivered`.
- **The database restored to an earlier point than the engine**: the engine may hold grants the
  console has no record of, and sending everything again does not remove them. List them with
  `sudo syncd grants` and end them with `syncd grants --apply` (a file of `removes`), or restore
  the engine to match.

The console and the engine restored to different points, and redelivery after it, are tested
(`redelivery_after_restores_to_different_points`, and a new store generation having every grant
sent again).

## Support bundle

New in 0.4.0. What support asks for first, in one file, with no entity data and no secrets:

```bash
sudo syncdctl support-bundle                 # syncd-support-<host>-<time>.tar.gz here, mode 0600
sudo syncdctl support-bundle /tmp/case-1234.tar.gz
sudo syncd support-bundle --out bundle.tar   # the engine's part alone; .tar is left uncompressed
sudo syncd support-bundle --out - > bundle.tar.zst   # to standard output (new in 0.4.1)
```

With `--out -` the engine streams the `.tar.zst` to standard output and lists what it holds on
standard error, for `kubectl exec` (see [The command line](#the-command-line) on Kubernetes).

| Part | Holds |
|---|---|
| The engine's (`syncd support-bundle`, `syncd-support-<host>-<time>.tar.zst` by default) | Versions, the full `syncd status`, the running configuration with every secret and every path to one replaced by `<redacted>`, held changes and dead letters as counts and error texts (no DN, no entity id), a metrics scrape, the store's own statistics, the data directory's file sizes, the host's and the engine process's limits, the `SYNCD_*`, `AWS_*` and `RUST_LOG` variables with their values redacted, and the newest 10 000 lines of the engine's journal |
| What `syncdctl` adds | The console's version, the installed and previous releases, the console's schema and migration state, `console.env` with every value that may hold a secret redacted, the console's journal, `systemctl status` of both services, and the certificates' expiry |
| The console's (`GET /api/v1/admin/support-bundle`; from 0.4.1 the **Download support bundle** link on the **Users** page) | For a console you reach but whose host you don't: its version and settings (secrets redacted), migrations, and each registered engine's address, environment, certificate expiry and whether it answers. Administrators with a session only (API tokens are refused), recorded as `support.bundle-exported` |

From 0.11.0 error texts and reasons have `<dn>` and `<value>` in place of names and values, and from
0.12.0 the assistant's endpoint and model are redacted too. No attribute values, DNs, anchors, certificates or keys are collected. The one part that may name
an entry is the journal, when the log did (a failed export names its DN): `journalctl -u syncd -n
10000` shows what goes in. Look inside before sending it if that matters.

## High availability

New in 0.4.0. Two engines with the same configuration form an **active/passive pair** (setup on
hosts, from 0.5.0 with `syncdctl ha init` and `ha join`:
[Installation](install.md#an-activepassive-pair-on-hosts); on Kubernetes:
[An active/passive pair](install.md#an-active-passive-pair)). How it works and what it cannot do
are in [High availability](availability-and-sizing.md#high-availability).

### Status

```text
ha: pair idm, this engine idm1 is ACTIVE (lease postgres, held until in 12s)
ha: last snapshot taken 20s ago (1.5 MiB; 64.0 KiB new, 9 of 12 files held already), every 1m0s
ha: the passive engine follows the password queue
```

On the passive engine: `ha: pair idm, this engine idm2 is passive; idm1 at idm1.example.gov:7443
is active (lease postgres, expires in 9s)` and `ha: last snapshot received ...`. `NO ENGINE HOLDS
THE LEASE` means neither does, and `LEASE ERROR: ...` follows when the lease cannot be read or
renewed, or (from 0.5.1) when it is held under this engine's own name by another process: another
engine of the pair with the same member name, or this engine before a crash, whose lease it waits
out. Give each engine its own name (`SYNCD_HA_MEMBER` or `engine.ha.member`). On the active engine, `ha: THE PASSIVE ENGINE IS NOT FOLLOWING THE PASSWORD QUEUE; N
password changes were accepted without its acknowledgement ...` means a queued password change
would be lost with this engine until the next snapshot (new in 0.5.0).

| Where | Shows |
|---|---|
| `syncd status` on either engine | The `ha:` lines above |
| The console | The two engines as one card with the active one's status and each one's role; the engine page's role line, or an alert when nobody holds the lease |
| Metrics | `syncd_ha_active{pair,name}` (1 on the active engine), `syncd_ha_snapshot_age_seconds`, `syncd_ha_snapshot_interval_seconds`, `syncd_ha_lease_expires_timestamp_seconds`; from 0.5.0 `syncd_ha_snapshot_size_bytes`, `syncd_ha_snapshot_shipped_bytes`, `syncd_ha_snapshot_files`, `syncd_ha_snapshot_files_reused`, and on the active engine `syncd_ha_password_follower_connected` and `syncd_ha_password_changes_unreplicated_total` |
| Alerts | `SyncdHaNoActive`, `SyncdHaSnapshotStale` |
| Webhook | `ha.failover`, told once, by the engine that took over |

The passive engine serves its control API and its metrics, runs no source and writes nothing.
From 0.5.0 it also listens on the password agents' ingest port and forwards what agents send to
the active engine (in strict [control API access](#control-api-access) the certificate it uses
must be listed under `api.access.passwords` on both hosts, and from 0.5.1 whenever the pair
delivers passwords: its snapshot pulls and its following of the queue need it too), and it follows the active engine's
queue of password changes between snapshots (`<data_dir>/ha/password-queue.replica`). A submitted
change waits up to `engine.ha.password_replication_wait_ms` (2000) for the passive engine to have
it; with the passive engine down it is accepted at once and counted in
`syncd_ha_password_changes_unreplicated_total`. From 0.4.1, when `CONSOLE_SELF_SERVICE_ENGINE`
names one engine of a pair, the console sends each self-service change to the member that holds
the lease. Both engines need the same password-key passphrase when the keys are sealed. See
[Password synchronisation](password-sync.md#high-availability).
`syncd status` works on it, and so do `syncd dlq` and `syncd quarantine`, which read its store;
commands are refused with `this engine is the passive one of the pair idm; idm1 (...) is active:
send the command there`. A configuration published to it is saved and loaded like on the active
one.

### The lease

- **`postgres`**: a row per pair in the table `syncd_lease`, taken and renewed in one statement
  that succeeds only for its holder or over an expired row, judged by the database's clock. The
  console's database works (its migrations create the table); in any other, the engine creates
  the table if its role may. Each lease call times out after five seconds.
- **`file`**: the lease in a file on a file system both hosts share, judged by the hosts' clocks:
  keep them in NTP sync. It suits tests and simple setups. The engine writes the lease file's
  directory, which its unit allows only with a drop-in: `syncdctl ha` writes it from 0.5.1 (see
  [What runs where](#what-runs-where)).
- **`kubernetes`** (new in 0.5.0): a `coordination.k8s.io/v1` Lease object (`lease.name`, the
  pair's name by default; `lease.namespace`, the pod's own), reached with the pod's service
  account, which needs get, create and update on leases. The chart sets it with
  `engine.ha.lease.kind: kubernetes`; changing a pair's lease kind needs both engine pods stopped
  first. A pod that has just started waits one lease duration before it takes over a lease whose
  holder is gone; from 0.5.1 it measures that on a clock NTP cannot step. It was tested in kind
  (the release's CI), not on a cloud cluster.
- **From 0.12.0** a renewal of a `file` lease that stalled storage held up does nothing when it runs
  late. Before, it could shorten the lease or take it again after an orderly stop. Tested without a
  real stalled network mount.
- **Renewal.** The holder renews every third of `ttl_secs` (15 by default). An engine with
  `role: passive` never takes it. An engine that starts to a free lease waits a third of the TTL
  before it takes it (from 0.5.0), so that after a clean handover the other engine takes it first;
  an engine on its own becomes active that much after it starts. From 0.5.1 a crash-restarted
  engine waits for its own earlier lease to expire, and two engines with the same member name no
  longer both hold it.

### Fencing

Every export batch, of every target kind, and every password delivery checks first that this
engine holds the lease and that it is not within a second of expiring; from 0.5.1 a batch asks
again before every 64 exports, and the fence measures time on a clock NTP cannot step. An engine that cannot renew
(cut off from the lease's database) stops writing before the other may take over, logs `the
pair's lease is lost`, and steps down to passive. A batch it refused is neither written nor
recorded as written, so the engine that takes over plans it again. From 0.5.5 a chunk of exports
still being written when the lease reaches that margin is abandoned (`stopped writing: this
engine's lease runs out`) rather than written on beside the engine taking over: a write the target
had already taken stays, and the engine taking over reconciles it. Writing back a target's changes
after an outage checks the fence before each write.

### Snapshots

The active engine takes a snapshot of its store, with its key material and configuration file,
five seconds after it starts and every `snapshot_every_secs` after: 60 by default from 0.5.0 (300
before; a value that is set is kept, so a pair set up before keeps its 300). The passive engine
pulls the newest over the control API (mutual TLS, as the console's calls) every half interval, at
most every 30 seconds, and checks every file. From 0.5.0 a snapshot is a manifest with each
file's SHA-256, and only the files the passive engine lacks are sent; the first is sent whole. The
active engine keeps the newest two as hard links to the store's files in
`<data_dir>/ha/snapshots/`. A snapshot that could not be received whole changes nothing: the
passive engine keeps the one before. On a takeover the newest received snapshot is swapped in for
the passive engine's store, in recorded steps (`ha/swap.json`) that a crash recovers from at the
next start. An agent enrolled or a key rotated after the last snapshot is lost with the active
engine, and so is a WebAssembly module kept next to a hand-written configuration (it is not in
snapshots). From 0.9.4 the passive engine reloads the CA and the secrets only when a new
snapshot arrives; before, it did so every five seconds, each time two key derivations of
600,000 iterations and, with a KMS configured, a call to it.

### Failover

When the active engine stops renewing the lease (it died, its host or network went away), the
lease expires after `ttl_secs` and the passive engine takes it: it swaps the newest snapshot in,
reconciles every publication with its target, and starts the sources from the snapshot's
checkpoints. A clean stop gives the lease up at once. From 0.5.1 the takeover's reconciliation,
and the full read of PostgreSQL streams that goes with it, happen after a promotion or a restart
only, not again at every reload of the active engine. If a promotion cannot release the store within 30 seconds while a received snapshot
waits, the engine exits (`the store is still in use by calls the passive engine was answering`):
its restart, by systemd or Kubernetes, swaps the snapshot in. From 0.9.4 a takeover no longer
waits for a snapshot pull in flight to finish. From 0.9.2 an engine that lost the lease stops a
long pass (a push, a reconciliation, a full sync, a drift check) at its next page; before, the
pass went on, and its sources acknowledged positions the new active engine then missed. The
thresholds' counts (from 0.9.3 kept across a restart) are not carried over a takeover up to
0.10.2: the engine that takes over counts from zero. From 0.11.0 it carries on with the counts in
the snapshot. After a failover:

1. Find out why the old active engine stopped: its host, its log, or `the pair's lease is lost`
   (it was cut off from the lease for longer than the TTL).
2. On the new active engine, `syncd status`: the sources streaming, the targets up, the dead
   letters where they were. A PostgreSQL replication stream reads its tables in full first after
   a takeover. `syncd reconcile` runs another reconciliation if in doubt. The log says `password
   queue: what the old active engine wrote after the snapshot was applied`, or warns that its
   copy had a gap.
   **`debezium` sources** are the exception to the failover window: Debezium keeps its own
   position and moves on once an engine answered, so what the old engine took in after its last
   snapshot is not sent again. The log names them (`taking the pair over: changes the other engine
   took from Debezium after its last snapshot are not sent again; ...`, from 0.5.5). Have Debezium
   send the tables again with an incremental snapshot (`execute-snapshot` through its signal
   table); the engine skips what it already has. **From 0.11.0** the engine keeps a list of these
   sources, after a restore as well: `syncd status` says `needs an operator` and `recovery required:
   <connector>/<object>`, and the engine's page shows them. Once the incremental snapshot is
   through, run `syncd approve "recovery <connector>/<object>"`, or press **Mark recovered**, then
   look at the deletes the publications hold. From 0.12.0 `syncd_source_recovery_required{source}`
   is 1 meanwhile. A `dsml` target goes back to the snapshot's
   sequence number too: see [When the connected side's numbers go back](air-gap.md#when-the-connected-sides-numbers-go-back).
3. Bring the old engine back. It starts passive, pulls a snapshot, and is ready to take over
   again.

**Moving the active role on purpose** (maintenance on its host): stop the active engine cleanly,
`sudo systemctl stop syncd` (or delete its pod). The passive one takes over at its next try, within
a third of the TTL; the stopped engine, started again, finds the lease held and starts passive.

**Configurations.** The engine that takes over adopts the configuration file in the snapshot when
its host settings (`engine.data_dir`, `api`, `engine.ha`) are the same as its own, so publishing to
the active engine is enough. Hosts whose host settings differ (another `api.listen`) keep their
own: publish to both.

**Grants** (from 0.7.0). The grants the console sent are in the store, so the snapshots carry
them: after a failover the engine that took over applies a grant the old one took before its last
snapshot, even one it had not exported yet. A grant taken in the last `snapshot_every_secs` before
the old engine was lost is not in the snapshot; the engine that takes over starts with a new store
generation, and the console, seeing it, sends it every grant again by itself (the log line `the
engine's store was replaced; its grants are sent again`, audited as
`governance.delivery.redelivered`). Nothing needs doing after a failover: the earlier advice to
run `syncd-console governance redeliver` after one no longer applies, though the command still
works for a restore by hand (see
[The console and the engine at different points](#the-console-and-the-engine-at-different-points)).
A grant carried over a failover is tested in `tests/e2e/ha-backup.sh` (OpenLDAP 2.6,
PostgreSQL 16), and the console sending everything again on a new generation in its integration
tests.

## Monitoring

### Prometheus metrics

The engine serves Prometheus metrics when the host's engine configuration sets
`api.metrics_listen`. It is in the `api` section, so it can't be set from the console: edit
`/etc/syncd/engine/engine.yaml` and restart syncd.

```yaml
api:
  metrics_listen: 127.0.0.1:9464   # GET /metrics, plain HTTP
```

Metrics carry counters and states only, no attribute values. They're plain HTTP, so keep the
address on loopback or a management network, or put a TLS proxy in front. A port already in use
stops the engine from starting. The passive engine of a pair serves its metrics too.

| Metric | Meaning |
|---|---|
| `syncd_health_state{state}` | From 0.12.0. 1 for [the engine's health](#the-engines-health): `healthy`, `catching_up`, `held` or `manual` (`needs an operator`) |
| `syncd_source_up{source,mode}` | 1 while a source reads, streams or waits for its next read |
| `syncd_source_state{source,state}` | 1 for the source's current state (`retrying` after a failure) |
| `syncd_source_restarts_total{source,mode}` | Restarts after failures |
| `syncd_source_events_total{source,mode}` | Changes received |
| `syncd_source_last_event_timestamp_seconds{source,mode}` | When it last sent a change |
| `syncd_source_last_checkpoint_timestamp_seconds{source,mode}` | When its position was last committed |
| `syncd_source_rows_skipped_total{source,mode}` | Rows a full read skipped as bad (CSV sources with `on_error: skip`). New in 0.4.0 |
| `syncd_source_failures_total` | Source failures |
| `syncd_source_recovery_required{source}` | From 0.12.0. 1 while a source has to send its data again after a takeover or a restore |
| `syncd_source_throttled_total{source,mode}` | Requests a REST source's service throttled (429, 503), each waited for and tried again. New in 0.5.0 |
| `syncd_target_up{target}` | 0 from an export that failed for lack of a connection until the target answers again |
| `syncd_target_down_since_timestamp_seconds{target}` | When an unreachable target went down |
| `syncd_publication_dead_letters{publication,target}` | Failed exports waiting |
| `syncd_target_unmanaged{publication}`, `syncd_target_unmanaged_ignored`, `syncd_target_unmanaged_privileged`, `syncd_target_unmanaged_checked_timestamp_seconds`, `syncd_target_unmanaged_failed` | The last [unmanaged-entries pass](#unmanaged-entries): entries no publication exported, those `ignore` hides, members of privileged groups no rule accounts for, when it ended, and 1 when it could not finish. New in 0.5.0 |
| `syncd_deletes_held{scope}` | Deletes held back by a threshold, waiting for approval |
| `syncd_threshold_blocks_total` | Threshold holds started (a hold still in place is not counted again) |
| `syncd_held_changes{publication,reason}` | Changes planned but not applied, by reason (`window`, `overdue`, `modifications`, `additions`, `deletions`, `canary`, `canary_failed`, `expired`, and from 0.11.0 `unusual`). New in 0.4.0 |
| `syncd_window_opens_timestamp_seconds{publication}` | When a closed change window next opens. New in 0.4.0 |
| `syncd_canary_failed{publication}` | 1 while a canary failed and the rest of its change waits. New in 0.4.0 |
| `syncd_shadow_planned{publication,kind}` | What a publication in report mode would send, by kind. New in 0.4.0 |
| `syncd_deprovision_pending{publication,stage}` | Leavers waiting for a stage of the staged leaver policy (`disable`, `strip_groups`, `move`, `delete`). New in 0.4.0 |
| `syncd_timers_pending`, `syncd_timers_next_due_timestamp_seconds` | Persisted timers armed, and when the earliest fires. New in 0.4.0 |
| `syncd_groups{publication}`, `syncd_groups_manual_members`, `syncd_groups_expired`, `syncd_groups_review_due` | Computed groups: all, with members added by hand, expired, reviews due. New in 0.4.0 |
| `syncd_unmatched_records{view,source}`, `syncd_unmatched_oldest_seconds{view}`, `syncd_unmatched_ageing{view}` | Records waiting to join an entity, the longest wait, and those older than `correlation.unmatched_alert_after`. New in 0.4.0 |
| `syncd_quality_failing{view,check,severity}` | Entities failing a data-quality check. New in 0.4.0 |
| `syncd_unmatched_by_reason{view,reason}`, `syncd_unmatched_oldest_by_reason_seconds{view,reason}` | Records waiting to join, per reason (`no-match`, `ambiguous`, `conflict`, `registry`, `reused`, `duplicate`, `require:<name>`), and the oldest per reason. From 0.9.0 |
| `syncd_resolver_waiting`, `syncd_resolver_waiting_oldest_seconds`, `syncd_resolver_in_flight`, `syncd_resolver_unknown`, `syncd_resolver_unknown_ageing` | Records waiting for a registry's answer and the oldest wait, requests in flight, records the registry does not know and those past `unknown_alert_after`. From 0.9.0 |
| `syncd_resolver_calls_total{resolver}`, `_failures_total`, `_request_errors_total`, `_unknown_answers_total`, `_seconds_total`, `_forgotten_total`, `_bulk_calls_total`, `_bulk_requests_total`; `syncd_resolver_bulk_batch_size`, `syncd_resolver_bulk_disabled`, `syncd_resolver_failing`, `syncd_resolver_last_success_timestamp_seconds`, `syncd_resolver_records_waiting`, `syncd_resolver_records_waiting_oldest_seconds`; `syncd_resolver_call_duration_seconds{resolver,kind}` | Each resolver's calls, failures, record errors, unknown answers, time, known answers that came back unknown, bulk calls, the reduced batch size, a bulk procedure turned off, whether it is failing, its last success, the records waiting for it, and its call times (`single`, `bulk`). From 0.9.0; see [Master user record](master-user-record.md#metrics-and-alerts) |
| `syncd_resolver_source_staged{source}`, `syncd_resolver_source_known`, `syncd_resolver_source_unknown`, `syncd_resolver_source_waiting`, `syncd_resolver_source_nothing_to_ask`, `syncd_resolver_source_looking`; `syncd_resolver_slow_calls_total{resolver}` | From 0.9.1. Per source object with a `resolve`, the counts of its line in `syncd status`: records staged, with a known answer (absent while the source's staged records are looked through), unknown to the registry, waiting, with nothing to ask the registry with, and 1 while a look is under way or due. Per resolver, single calls that timed out while others were answered |
| `syncd_identity_keys{view}`, `syncd_identity_held`, `syncd_identity_fingerprint_unknown`, `syncd_identity_other_key` | The identity ledger: keys, entities held for an operator, retired identities whose fingerprint is not compared, records of an earlier key attribute. From 0.9.0 |
| `syncd_source_duplicates{view,source,action}`, `syncd_source_duplicate_groups` | Records of one source sharing a join key with another, and their groups. From 0.9.0 |
| `syncd_history_entries`, `syncd_history_pruned_total`, `syncd_history_oldest_timestamp_seconds`, `syncd_history_last_prune_timestamp_seconds` | Entity history kept, pruned, its oldest entry and the last prune. New in 0.4.0 |
| `syncd_backup_interval_seconds`, `syncd_backup_last_success_timestamp_seconds`, `syncd_backup_last_bytes`, `syncd_backup_last_failure_timestamp_seconds`, `syncd_backup_pruned_total` | Scheduled backups. New in 0.4.0. From 0.12.0 `syncd_backup_prune_failed` is 1 while backups are taken but older ones cannot be removed |
| `syncd_ha_active{pair,name}`, `syncd_ha_snapshot_age_seconds`, `syncd_ha_snapshot_interval_seconds`, `syncd_ha_lease_expires_timestamp_seconds` | An HA pair. New in 0.4.0 |
| `syncd_ha_snapshot_size_bytes`, `syncd_ha_snapshot_shipped_bytes`, `syncd_ha_snapshot_files`, `syncd_ha_snapshot_files_reused`; `syncd_ha_password_follower_connected`, `syncd_ha_password_changes_unreplicated_total` | The newest snapshot's size, what was sent of it, its files and those not sent again; on the active engine, whether the passive one follows the password queue, and the changes accepted without its acknowledgement. New in 0.5.0 |
| `syncd_password_deliveries_total{publication,outcome}` | Captured password changes since the engine started, per publication: `delivered`, `failed` (refused by the target, or expired), `dropped` (the publication is in report mode). A failure no publication can be named for (a change that does not open) has an empty `publication`. New in 0.4.1 |
| `syncd_password_waiting{publication}` | Password changes waiting for the publication's account to be exported or its target to answer, as of the last delivery pass. New in 0.4.1 |
| `syncd_password_key_age_seconds`, `syncd_password_previous_keys`, `syncd_password_agent_ca_expiry_seconds`, `syncd_password_agent_cert_expiry_seconds` | The current password key's age, keys a rotation replaced that still open, and seconds until the agent CA and the first agent certificate expire. New in 0.5.0 |
| `syncd_password_changes_refused_total`, `syncd_password_agents_unbound` | Changes an agent submitted for a source it is not bound to (refused, never queued), and agents bound to no source (enrolled before 0.5.0). New in 0.5.0 |
| `syncd_license_state{state,source}`, `syncd_license_managed_identities`, `syncd_license_managed_identities_limit`, `syncd_license_expiry_seconds`, `syncd_license_development_key` | The license: 0 licensed or evaluating, 1 warning, 2 grace period, 3 publishing blocked; the managed identities and the tier; seconds to expiry (negative after); 1 for a development key. New in 0.5.0. See [Licensing](licensing.md) |
| `syncd_entra_skipped_synced_users{target}` | Exports to an Entra ID target refused because the user is synchronised from on-premises AD. New in 0.4.0 |
| `syncd_engine_busy`, `syncd_engine_busy_seconds` | A long operation runs (full sync, reconciliation, reload), and for how long; commands are refused meanwhile |
| `syncd_loop_last_turn_timestamp_seconds` | From 0.10.0. When the run loop last went round: at least every second while it waits for work; old while `syncd_engine_busy` is 0 means a stuck turn (alert `SyncdLoopStalled`). Absent from a passive engine |
| `syncd_source_queue_events`, `syncd_source_queue_capacity` | From 0.10.0. The sources' changes read and waiting for the run loop, and how many fit (10,000); full means the loop does not keep up and the sources wait |
| `syncd_data_dir_free_bytes`, `syncd_data_dir_size_bytes` | From 0.10.0. Space free for the engine, and in all, on the file system of `engine.data_dir`; sampled every 15 seconds |
| `syncd_store_sst_bytes`, `syncd_store_live_data_bytes`, `syncd_store_pending_compaction_bytes`, `syncd_store_memtable_bytes` | From 0.10.0. The store's files, what of them is current, what compaction has yet to rewrite, and writes not yet flushed |
| `syncd_store_background_errors`, `syncd_store_write_stopped`, `syncd_store_delayed_write_rate_bytes` | From 0.10.0. Failed flushes and compactions (after one RocksDB may refuse writes), and whether RocksDB stops or slows writes |
| `syncd_store_block_cache_usage_bytes`, `syncd_store_block_cache_pinned_bytes`, `syncd_store_block_cache_capacity_bytes` | From 0.10.0. The block cache (`engine.cache_mb`) and the index and filter blocks pinned in it |
| `syncd_view_quarantined{view}` | Entities whose exports a failing rule holds back, per view (0 for a view with none) |
| `process_resident_memory_bytes`, `syncd_memory_limit_bytes` | Resident memory, and the cgroup's limit (`MemoryMax`, or a container's memory limit) when one is set |
| `process_cpu_seconds_total`, `process_threads`, `process_open_fds` | CPU time used, user and system (its rate is the CPUs in use), threads and open files. From 0.12.0 `process_max_fds` is how many files the engine may have open |
| `syncd_export_operations_total`, `syncd_export_failures_total` | Export results |
| `syncd_entities_changed_total`, `syncd_entities_deleted_total`, `syncd_records_joined_total`, `syncd_records_projected_total`, `syncd_records_unchanged_total`, `syncd_ambiguous_joins_total`, `syncd_rule_errors_total`, `syncd_orphans` | Pipeline counters. `syncd_ambiguous_joins_total` counts evaluations of joins (or references) that match several entities; from 0.5.2 a full read evaluates a record waiting for review again only when what its keys find changed, so it grows more slowly than in 0.5.1 |
| `syncd_build_info`, `syncd_config_info`, `syncd_start_time_seconds` | The version, the configuration version, and when the engine started |

A scrape job:

```yaml
scrape_configs:
  - job_name: syncd
    static_configs:
      - targets: ["127.0.0.1:9464"]
```

Up to 0.9.4 the console had no metrics endpoint; watch it with `/healthz`, which from 0.5.5
answers 503 naming a background task that cannot work. **From 0.10.0**, with
`CONSOLE_METRICS_LISTEN` (an address of its own, not the engine's `api.metrics_listen` when both
run on one host), the console serves `/metrics` there, in plain HTTP and Prometheus' text format:
`syncd_console_http_request_duration_seconds` (requests by route template, method and status, and
their time to the response's headers), `syncd_console_db_connections{state}` and
`syncd_console_db_max_connections` (the database pool, `CONSOLE_DB_MAX_CONNECTIONS`; requests the
pool cannot serve wait 15 s and are answered 503, so `in_use` at the maximum is the sign), and
`syncd_console_task_up` and `syncd_console_task_restarts_total` (the background tasks `/healthz`
reports). From 0.12.0 the metrics of the [assistant](assistant.md) are there too
(`syncd_console_assistant_*`). Every response carries `x-request-id`, which each log line of the request names, and
`CONSOLE_ACCESS_LOG=true` logs every request. The console shows the engine's CPU and
memory live, from the engine's status: on each engine's card on the engines dashboard, with a
sparkline of the last minute (amber at 90% of the CPUs the engine may use, or of its memory
limit), and in the **Engine process** section of the live metrics page, charted over 1, 5 or 15
minutes. That history lasts while the page is open; for longer, scrape `/metrics`. Its webhooks
send the same state changes to chat and paging tools (see [Webhooks](webhooks.md)).

### Alert rules

Release bundles and packages ship Prometheus alerting rules in
`/opt/syncd/current/share/monitoring/syncd-alerts.yaml`. Load the file from your Prometheus
configuration's `rule_files`, and check it with `promtool check rules syncd-alerts.yaml`. Only
`SyncdEngineDown`, and from 0.12.0 `SyncdEngineMissing`, assume the scrape job is called `syncd`
(`up{job="syncd"}`); change it there if yours is not. Before 0.4.0, `SyncdMemoryNearLimit` selected the job too; it no longer does. The
other rules select on the engine's own metrics.

**The rules changed in 0.12.0: load the new file.** Where your Prometheus reads a copy, copy it
again.

- `SyncdChangesNeedApproval`, `SyncdPasswordDeliveryFailures` and `SyncdPasswordChangesDropped` fire
  for each engine, and also carry `job`, `instance` and, where the scrape has it, `namespace`;
  `SyncdHaNoActive` also carries `namespace`. Check inhibition rules, grouping, message templates
  and silences that name the old labels.
- **Load the rules only where an engine is scraped.** A Prometheus with no target of the job `syncd`
  raises the critical `SyncdEngineMissing` after five minutes. It is silent while the job has any
  target left: with several installs under one job name, or a pair, watch the StatefulSets' ready
  replicas too.
- **Several installs in one Prometheus** no longer hide each other's alerts. Two pairs scraped
  without a `namespace` label need different pair names (`engine.ha.name`, `syncdctl ha init
  --name`).
- **The console's two alerts** need its metrics to be on (`CONSOLE_METRICS_LISTEN`) and scraped by a
  job called `syncd-console`. Without them neither can fire.

| Alert | Severity | Fires when |
|---|---|---|
| `SyncdEngineDown` | critical | The engine has not answered scrapes for 5 minutes |
| `SyncdEngineMissing` | critical | Prometheus has had no engine to scrape for 5 minutes: none runs, a pod is `Pending`, or the scrape configuration no longer finds it (new in 0.12.0) |
| `SyncdNeedsOperator` | warning | [The engine's health](#the-engines-health) has been `needs an operator` for 10 minutes. `syncd status` starts with the reason (new in 0.12.0) |
| `SyncdSourceDown` | critical | A source has not been running for 10 minutes |
| `SyncdSourceFlapping` | warning | A source restarted more than 3 times in an hour |
| `SyncdSourceStalled` | critical | A source sent changes, but nothing has been committed for 15 minutes (full reads aside) |
| `SyncdTargetDown` | critical | An export target has been unreachable for 5 minutes. From 0.12.0 also a REST, SCIM or Entra ID service that throttles, or whose token service does not answer: see [Troubleshooting](troubleshooting.md#the-engine-at-work) |
| `SyncdDeadLetters` | warning | Failed exports have been waiting for 30 minutes |
| `SyncdDeletesHeld` | warning | A deletion threshold holds deletes back |
| `SyncdChangesNeedApproval` | warning | A publication's changes wait for `syncd approve`: a modification or add threshold was crossed, a canary failed, or changes outlived the change window's `max_delay` (new in 0.4.0). From 0.12.0 also changes held as unusual, which wait for a decision; with 0.11.0's rules nothing tells of them |
| `SyncdCanaryFailed` | critical | The entries a canary sent first ended in the dead-letter queue or drifted; the rest of the change is held (new in 0.4.0) |
| `SyncdGroupsExpired` | warning | A publication's computed groups passed their expiry (new in 0.4.0) |
| `SyncdGroupReviewsDue` | warning | A computed group's review (`review_every`) has been due for a day (new in 0.5.0) |
| `SyncdUnmatchedRecordsAgeing` | warning | Records of a view have waited to join an entity longer than its `correlation.unmatched_alert_after`, for an hour (new in 0.4.0) |
| `SyncdUnmatchedConflict` | warning | Records of a view match only entities holding another value of a `must_agree` attribute (a registry identifier), for an hour (new in 0.9.0) |
| `SyncdEscalationAgeing` | warning | A record has waited for a decision longer than its reason's threshold, for 30 minutes: `conflict` and `reused` 1 day, `ambiguous` and `require:` 3 days, `no-match` 7 days (new in 0.9.0) |
| `SyncdIdentityKeyReused` | warning | Records bring an identity key the ledger has with another fingerprint, for 15 minutes: they wait as `reused` (new in 0.9.0) |
| `SyncdSourceDuplicates` | warning | Records of one source have shared a join key with another record of it for an hour (new in 0.9.0) |
| `SyncdResolverFailing` | warning | A resolver's calls to the registry have failed for 15 minutes (new in 0.9.0) |
| `SyncdResolverNoRecentSuccess` | warning | No call of a resolver has succeeded for 15 minutes while records have waited as long; silent while nothing waits (new in 0.9.0) |
| `SyncdResolverWaitingAgeing` | warning | A record has waited over an hour for a resolver's answer, for 15 minutes: the resolver fails or cannot keep up (new in 0.9.0) |
| `SyncdResolverUnknownAgeing` | warning | Records have been unknown to the registry longer than their resolver's `unknown_alert_after`, for an hour (new in 0.9.0) |
| `SyncdRegistryHeldNotAsked` | warning | A view has had records waiting with the reason `registry` for 15 minutes while no record waits for a resolver, no resolver is failing and no source's staged records are being looked through, for 5 minutes: nothing asks the registry about them. `syncd resolver ask <connector/object>` (new in 0.9.1) |
| `SyncdQualityErrors` | warning | A data-quality check of severity `error` has failed for an hour (new in 0.4.0) |
| `SyncdQuarantined` | warning | A view has had quarantined entities for 30 minutes |
| `SyncdRuleErrors` | warning | Rules failed in the last 30 minutes. From 0.10.0 the log names a rule's first 10 failures a minute, then how many more there were |
| `SyncdEngineBusy` | warning | One long operation has run for over an hour |
| `SyncdLoopStalled` | warning | The run loop has not gone round for 10 minutes while no long operation is under way, for 5 minutes: it is stuck in one turn, or one turn's exports are very slow (new in 0.10.0; see [Troubleshooting](troubleshooting.md#the-engine-at-work)) |
| `SyncdDiskSpaceLow`, `SyncdDiskSpaceCritical` | warning, critical | The file system of `engine.data_dir` has had less than 15 % free for 15 minutes, or less than 5 % for 5 (new in 0.10.0) |
| `SyncdStoreBackgroundErrors` | critical | A flush or compaction of the store failed (a full disk, usually); RocksDB may refuse writes until the engine restarts (new in 0.10.0) |
| `SyncdStoreWritesSlowed` | warning | RocksDB has slowed or stopped writes for 15 minutes: compaction is behind (new in 0.10.0) |
| `SyncdBackupStale` | warning | No scheduled backup (`engine.backup`) has succeeded for two intervals, or none yet, for 30 minutes (new in 0.4.0) |
| `SyncdBackupPruneFailed` | warning | Backups are taken, but the ones beyond `engine.backup.keep` could not be removed for 30 minutes: let the credentials delete at the destination, or remove them another way (new in 0.12.0) |
| `SyncdHaNoActive` | critical | Neither engine of an HA pair has held the lease for 2 minutes: nothing is exported (new in 0.4.0) |
| `SyncdHaSnapshotStale` | warning | An HA engine's newest store snapshot (taken when active, received when passive) is older than three intervals, for 15 minutes (new in 0.4.0) |
| `SyncdPasswordDeliveryFailures` | warning | Captured password changes failed for a publication in the last 15 minutes: a target refused them, they expired before their account existed, or they could not be opened (new in 0.4.1) |
| `SyncdPasswordChangesUnreplicated` | warning | The active engine of a pair took password changes in the last 15 minutes that the passive one has not confirmed: they are delivered, but one still queued would be lost with this engine. Bring the passive engine back (new in 0.12.0) |
| `SyncdPasswordChangesDropped` | warning | Captured password changes were thrown away in the last hour because the publication that delivers them is in report mode (new in 0.4.1) |
| `SyncdUnmanagedEntriesGrew` | warning | A publication's target holds more [unmanaged entries](#unmanaged-entries) than a day earlier (no `for:`; it clears by itself after a day, or once the entries are adopted, removed or ignored) (new in 0.5.0) |
| `SyncdUnmanagedPrivilegedMembersGrew` | critical | More members of privileged groups that no rule accounts for than a day earlier (new in 0.5.0) |
| `SyncdPasswordAgentCertExpiring` | warning | A capture agent's certificate expires within 14 days, for an hour: the agent is down, cannot reach the engine, or does not renew by itself (new in 0.5.0) |
| `SyncdPasswordKeyOld` | warning | The password key is more than a year old, for an hour (new in 0.5.0) |
| `SyncdMemoryNearLimit` | warning | Resident memory has been above 90% of the cgroup's limit for 10 minutes |
| `SyncdOpenFilesNearLimit` | warning | More than 80% of the files the engine may open have been in use for 10 minutes. The store keeps its files open, about 16 for each gigabyte; at the limit it cannot write, and the next start fails. The systemd unit allows 65,536; a container often 1,024: raise it in the nodes' container runtime. The engine warns at its start when the limit is below 8,192 (new in 0.12.0) |
| `SyncdConsoleDown` | warning | The console has not answered scrapes for 5 minutes. The engine goes on without it (new in 0.12.0) |
| `SyncdConsoleTaskDown` | warning | A background task of the console (mail, webhooks, reports, audit outputs) has been stopped, or has kept stopping, for 10 minutes: `/healthz` says why (new in 0.12.0) |
| `SyncdLicenseWarning` | warning | The license expires within 30 days, the managed identities are near its tier, or the evaluation is ending, for an hour (new in 0.5.0) |
| `SyncdLicenseGracePeriod` | warning | The license is in its 30-day grace period, for 10 minutes (new in 0.5.0) |
| `SyncdLicensePublishingBlocked` | critical | Publishing configuration changes is blocked by the license, for 10 minutes; sync keeps running (new in 0.5.0) |
| `SyncdLicenseDevelopmentKey` | warning | The build accepts the development license key, or the license was signed with it, for an hour (new in 0.5.0) |

The file holds 30 rules up to 0.8.1, and 38 from 0.9.0, which adds the eight marked
0.9.0 for the [master user record](master-user-record.md#metrics-and-alerts); 0.9.1's file holds 39, with `SyncdRegistryHeldNotAsked`; 0.9.2, 0.9.3 and 0.9.4 change no rule; 0.10.0's holds 44, with the five marked 0.10.0; 0.10.2 and 0.11.0 change no rule; 0.12.0's holds 51, with the seven marked 0.12.0. 0.4.0 added the
eight rules marked 0.4.0 (its release notes said seven; 0.4.1's correct it), 0.4.1 the two
password rules, and 0.5.0 the nine marked 0.5.0: copy the file again after upgrading, or upgrade
the chart with the PrometheusRule on. The file and the chart's
PrometheusRule hold the same rules. The release notes say the two unmanaged-entries rules were not
run through `promtool` before the release: check the file with `promtool check rules` when you
load it.

The thresholds are starting points: tune `for:` and the ages to how often your sources change and
how long your full syncs take. A quiet source commits rarely (syncrepl only sends a new position
with a change), so `SyncdSourceStalled` looks for changes received since the last commit rather
than for an old commit alone. PostgreSQL replication slot retention isn't an engine metric; watch
it with `postgres_exporter` (`pg_replication_slots`). What to do about each alert is in
[Troubleshooting](troubleshooting.md).

## Quarantined entities

A computed attribute with `on_error: quarantine` holds an entity's exports back when it fails for
that entity, rather than writing a wrong value (see [Rules](rules.md)). So does a data-quality
check with `on_error: quarantine` (see
[Data-quality checks](reports-and-data-quality.md#data-quality-checks)). The hold is kept in the store, with the attribute or check, its error and since when, so a restart
keeps it. It ends by itself once the rule evaluates again, or the check passes, for the entity.

| Where | Shows |
|---|---|
| `syncd status` | A count per view, and up to 20 entities with the attribute and the error |
| `syncd quarantine` | All of them, read from the store (works while the engine runs) |
| The console's engine page | **Held back by a failing rule**, with up to 100 of them (`GET /api/v1/engines/{id}/quarantine`) |
| `syncd_view_quarantined{view}`, alert `SyncdQuarantined` | The count per view; the alert fires after 30 minutes |

To release them, fix the source data the rule reads (the next change to the entity releases it),
or fix the rule and publish it (the full sync that follows releases the entities). See
[Troubleshooting](troubleshooting.md).

## DSML files across an air gap

New in 0.6.0. A `dsml` connector carries changes between networks that are not connected, as
DSML v2 files in a directory or on an SFTP server. On the connected side a target gathers what it
exports into a file every `batch_secs` (900 by default, on the quarter hour), with a `.sha256`
beside it; on the far side a source reads the files in order. Setting it up, and what to do when
a file is lost on the way, are in [Air-gapped synchronisation](air-gap.md); the settings are in
[Connectors](connectors.md#dsml-files-air-gap). Day to day:

| Where | Shows |
|---|---|
| The outbox (connected side) | `<prefix>-<sequence>-<UTC time>.dsml.xml` with its `.sha256` (and its `.done` with `done_files`), one per interval in which something was exported, and `.full.dsml.xml` for a snapshot. The twelve-digit sequence has no gaps. `.<name>.part` is a file being written |
| `syncd status` (connected side) | `target <name> UNREACHABLE ... (a DSML target keeps its exports for the next file it writes)` while a file cannot be written: the directory gone or not mounted, a full disk, the SFTP server down. The exports wait in the store, none goes to the dead-letter queue, no sequence number is used, and the write is tried again within a minute. `SyncdTargetDown` fires after 5 minutes |
| The inbox (far side) | The files not read yet; with `after_read: move`, the read ones in `processed/` |
| `syncd status` (far side) | Under the source, `warning: file N of <prefix> not arrived: ...` while a missing file holds the ones after it, `warning: <file> has no <file>.sha256 (require_checksums): waiting for it`, or `warning: <file>: N changes to entries the source does not hold were skipped (a snapshot carries them whole)`. A damaged file (a checksum that does not match, XML cut short, a file over `max_bytes`) fails the source with an error naming it, until it is replaced |
| `syncd test-connection <connector>` | Signs in to the SFTP server and lists the directory, with how many files are there |
| The console | *Browse the files* on the connector's page lists them, newest first, and shows the entries one carries |

- **Sending what is waiting now.** Until its interval ends, each export waits in the engine's store,
  where a stop or a crash loses none. `sudo syncd reconcile` on the connected side writes them out
  at once and, with `full_snapshots: true`, a snapshot of everything exported after them: before a
  transfer window, and to put the far side right after a file was lost (the far side goes on from
  a snapshot past a missing file).
- **Written at least once.** After a stop between writing a file and recording its number, the
  next file has the same number and the same changes; the far side takes it as the same position.
  An export may be in two files; it applies the same the second time.
- **The engine's sandbox.** A directory on the host needs a drop-in that lets the engine write it
  (see [What runs where](#what-runs-where)). An `sftp://` location is refused in FIPS mode.

What to do when something goes wrong is in [Troubleshooting](troubleshooting.md#dsml-files-across-an-air-gap),
and in [Monitoring](air-gap.md#monitoring) and [Recovery](air-gap.md#recovery) in the air-gap
guide.

## Certificates

The engine and the console talk over mutual TLS, even on loopback. At installation `syncdctl`
creates a CA of the host's own and issues the certificates from it, into `/etc/syncd/pki`.
Nothing outside the host trusts this CA.

| File | What | Readable by |
|---|---|---|
| `ca.crt`, `ca.key` | The CA (`syncd control API CA (<hostname>)`) | Certificate: all. Key: root only |
| `engine.crt`, `engine.key` | The engine's control API certificate: `CN=localhost`, for `localhost`, `127.0.0.1` and `::1` | Key: root and the `syncd` group |
| `console-client.crt`, `console-client.key` | The console's client certificate (`CN=syncd console`) | Key: root and the `syncd-console` group |
| `cli.crt`, `cli.key` | The command line's client certificate (`CN=syncd command line`). The passive engine of a pair pulls snapshots with it | Key: root and the `syncd` group |

All are ECDSA P-256 and valid for **10 years** from installation. The engine's configuration names
`engine.crt`, `engine.key` and `ca.crt` (as the client CA) in its `api.tls` section. Upgrades do
not reissue certificates that exist.

**Expiry.** `sudo syncdctl status` shows when the first of them expires, and warns within 60 days.
The console's engine page warns too, when its client certificate for the engine has less than 60
days left, and once it has expired (then the console cannot reach the engine).

**Renewal:**

```bash
sudo syncdctl renew-certs            # new certificates from the same CA
sudo syncdctl renew-certs --new-ca   # a new CA too, when the CA itself expires
```

It asks before it starts (`--yes` asks nothing), then:

1. copies the current certificates and keys to `/etc/syncd/pki/before-renewal-<UTC time>`;
2. issues the engine's certificate and the console's and the command line's client certificates
   (and, with `--new-ca`, the CA first);
3. restarts the engine with them, and waits for it (`SYNCD_HEALTH_TIMEOUT`). If it does not
   start, it puts the previous certificates back, restarts the engine and stops with
   `certificates not renewed`;
4. gives the console its new credentials for the engine:
   `syncd-console admin register-engine --name local --address 127.0.0.1:7443 ... --update`,
   which the audit trail records as `engine.update`;
5. restarts the console and checks both services, then prints when the new certificates expire.

The services are down for a few seconds. Without `--new-ca`, it warns when the CA itself expires
within 400 days, since certificates from it cannot outlive it. It needs the CA's key
(`/etc/syncd/pki/ca.key`): certificates syncdctl did not issue are refused. It renews the
installed `local` engine only: an engine registered in another console, or under another name,
must be registered there again with `--update`.

**A pair on hosts.** `renew-certs` issues a `localhost` engine certificate again: replace it with
one that names the host afterwards, on each host (see
[An active/passive pair on hosts](install.md#an-activepassive-pair-on-hosts)).

The certificate browsers see is yours to renew: nginx's (`/etc/nginx/tls/`), or the console's own
(`CONSOLE_TLS_CERT`), which it picks up within a minute.

## The master key

The console encrypts the secrets it stores with envelope encryption: AES-256-GCM, a data key per
secret, wrapped by a master key. From 0.4.0 that is the client keys of registered engines, the
webhooks' addresses and signing secrets, and the secret values of environments; from 0.5.0 also
the private half of the configuration signing key. API tokens are not among them: the console
keeps only their hashes. The master key is `CONSOLE_MASTER_KEY`
(base64, 32 bytes) if set, else `/var/lib/syncd/console/master.key`, created (mode 0600) at the
first start, which logs `created a new master key for stored secrets; back it up`.

- **Back it up** apart from the database: a database dump without the key cannot be decrypted.
  `syncdctl backup` includes it, and from 0.4.1 so does `syncdctl backup --to`
  (`<name>.console-master.key`), so treat both kinds of backup as secrets, and keep a copy of the
  key apart from them too. Scheduled backups (`engine.backup`) and `syncd backup` hold the
  engine's part only.
- **The console checks it at every start** against the secrets its database holds, from 0.5.0
  one of each kind: an engine's client key, a webhook's URL and its signing secret, a secret
  environment value and the configuration signing key. 0.4.1 opened the first one it found
  (before that, engine client keys only), so a database with secrets sealed under two keys that
  0.4.1 started may now refuse to start, naming what the key does not open (`the master key does
  not open the secrets the database holds (webhook alerts's signing secret)`). It refuses to
  start, and says to restore the key, when:
    - `master.key` is missing while the database holds sealed secrets (a restore that missed it,
      a new data directory);
    - the key, from the file or `CONSOLE_MASTER_KEY`, does not open them.
- **If it is lost for good**, start the console with a new key on purpose:
  `CONSOLE_NEW_MASTER_KEY=true` in `/etc/syncd/console.env` (or `--new-master-key`), then restart.
  The stored secrets are lost, and the console logs that engines registered with mTLS must be
  registered again: register each one again with `syncd-console admin register-engine --update`,
  audited as `engine.re-registered` (for the installed engine, `sudo syncdctl renew-certs` does
  it). Webhooks are listed with their URL marked undecryptable: save each URL again and press
  **New secret**. Enter secret environment values again. Make a new configuration signing key
  (`syncd-console admin config-signing-key --replace`) and install it on the engines that require
  signed configurations. Then remove the setting, so that a later lost key is refused again.
- **Wrapped by a KMS** (new in 0.5.0): stop the console, run `syncd-console admin
  wrap-master-key` with the KMS key (`awskms:...`, `azurekv:...` or `vaulttransit:<mount>/<key>`),
  which wraps `master.key` in place, and start the console with `CONSOLE_MASTER_KEY_KMS` set to the
  same key. The console then cannot start without asking the KMS: there is no fallback. Keep a
  copy of the plain key with your recovery secrets, or rely on the KMS key alone. None of this
  was run against a real AWS account, Azure tenant or Vault before the release, only against
  stand-ins.
- There is no key rotation command.
- **On Kubernetes** the key is in the `syncd-console` Secret (see
  [The master key Secret](#the-master-key-secret)).

## The password keys

With [password synchronisation](password-sync.md) on, the engine keeps two private keys in its
data directory: the password key (`password.key`, or `passwords.key_file`), which opens every
captured password in transit, and the capture agents' CA key (`password-agent-ca.key`, beside it,
with `password-agent-ca.crt`), when `passwords.ingest` is set. Both are mode 0600, owned by the
engine's user. From 0.5.0 a rotation adds files beside them: `password.key.<id>` for keys a
rotation replaced, and the previous agent CA during its overlap. Backups and HA snapshots carry
every key that is live when they are taken, as it is on disk.

**Seal them with a passphrase** (new in 0.4.1; recommended). Without one they are plain files,
protected by their mode only, and anyone who can read a backup can read them. With
`SYNCD_PASSWORD_KEY_PASSPHRASE_FILE`, both files are sealed: PBKDF2-HMAC-SHA256 (600,000
iterations) derives an AES-256-GCM key from the passphrase (FIPS-approved algorithms, through
aws-lc). The 0.4.0 documentation said these files were already encrypted; they were not.

1. Write a long random passphrase to a file the `syncd` user can read, outside `/etc/syncd` and
   outside the data directory (both go into backups: see below; from 0.5.0
   `syncdctl backup --to` leaves a passphrase file inside `/etc/syncd` out, with a warning), and
   keep a copy where you keep other recovery secrets, apart from the backups:

    ```bash
    sudo install -d -m 0750 -o root -g syncd /etc/syncd-keys
    sudo install -m 0640 -o root -g syncd /dev/null /etc/syncd-keys/password-key.passphrase
    head -c 32 /dev/urandom | base64 | sudo tee /etc/syncd-keys/password-key.passphrase >/dev/null
    ```

2. Name it in `/etc/syncd/engine.env`, on a line of its own:
   `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE=/etc/syncd-keys/password-key.passphrase`. On Kubernetes,
   `engine.passwordKeyPassphrase.existingSecret` does this (see
   [Password synchronisation](install.md#password-synchronisation)).
   `SYNCD_PASSWORD_KEY_PASSPHRASE`, the passphrase itself, is read when the file variable is not
   set, for tests and containers that cannot mount a file. From 0.5.0 the file may hold the
   passphrase wrapped by a KMS key instead: write it with `syncd secrets wrap --kms <key> --out
   <file>` and set `SYNCD_PASSWORD_KEY_PASSPHRASE_KMS` to the same key. The engine then cannot
   start without asking the KMS (no fallback); this was tested against stand-ins only.
3. `sudo systemctl restart syncd`. The engine seals both files in place, with the same keys, so
   nothing queued is lost and agents keep their certificates. The log says `the password key was
   stored in the clear and is now sealed with the passphrase`, and `syncd status` says
   `password keys: sealed with the passphrase`.

| Where | Shows |
|---|---|
| `syncd status` | `password keys: sealed with the passphrase`, or `password keys: stored in the clear (...)` |
| The engine's log at start | `the password keys are stored in the clear, protected by file mode only: ...` while they are not sealed |
| The console's engine page | The **Passwords** card: `keys sealed`, or `password keys stored in the clear`, with the deliveries per publication |
| The status API | `PasswordStatus.keys_sealed` |

- **The passphrase travels with the keys.** A sealed key file without the passphrase, or with
  another one, stops the engine at start, naming the variable: `the key is sealed with a
  passphrase, and none is set: set SYNCD_PASSWORD_KEY_PASSPHRASE_FILE ...`, or `the passphrase
  (SYNCD_PASSWORD_KEY_PASSPHRASE_FILE) does not open the sealed key ...`. The files are left as
  they are. Both engines of an HA pair, and a restore, need the passphrase of the engine the keys
  came from.
- **Where to keep it.** Not under `/etc/syncd`, nor under the data directory: `/etc/syncd` is in
  every host-local backup, beside the sealed keys, so a passphrase there would undo the sealing
  for anyone who can read the backups. From 0.5.0 `syncdctl backup --to` leaves such a file out of
  `<name>.etc.tar.gz` and warns; host-local backups (`syncdctl backup`, the upgrade's) still copy
  all of `/etc/syncd`. The source repository's RUNBOOK.md now uses `/etc/syncd-keys/`, as here.
  Back the passphrase up separately: a restore, on this host or a new one, needs it.
- **Backups taken before** sealing still hold the keys in the clear: protect or remove them.
- **A lost passphrase** cannot be recovered: move both key files aside and start the engine, which
  creates new keys. Queued changes are reported failed, and the agents enroll again. There is no
  command to unseal the files.
- **Rolling back to 0.4.0**, which cannot open sealed keys, needs the plain files from before they
  were sealed: see [Rolling back 0.4.1 to 0.4.0](install.md#rolling-back-041-to-040). A 0.4.1
  engine refuses the store 0.5.0 migrated (format 2), so a rollback to 0.4.1 restores the store
  backed up before the upgrade, with the keys and agents it held then: agents enrolled and keys
  rotated since are lost with it (see
  [Rolling back 0.5.0 to 0.4.1](install.md#rolling-back-050-to-041)).

### Changing the passphrase and rotating the keys

New in 0.5.0. Run these on the engine's host with `sudo`: they use the control socket (over mutual
TLS in strict mode they need `api.access.passwords`). None changes a password or loses a queued
change, except a forced retirement.

| Command | What it does |
|---|---|
| `sudo syncd password rekey --passphrase-file /etc/syncd-keys/password-key.passphrase.new` | Seals every key file again with the new passphrase; the keys stay the same. The engine may be running or stopped. It keeps the current passphrase as `<passphrase file>.previous`, writes the new one to the passphrase file, then seals each file; the engine still opens with the previous one, so an interrupted run leaves an engine that starts, and running it again finishes it. `--no-install` seals the files only |
| `sudo syncd password rekey --forget-previous` | Removes the `.previous` file, once every engine has started, or received a snapshot, since the change. Until then the engine reminds you at every start |
| `sudo syncd password rotate-key` | Makes a new password key. Capture points seal to it as they learn of it (`syncd-capture` within the hour); the old key keeps opening what was sealed to it, and is retired once `passwords.rotation_overlap_days` (7) have passed and nothing queued needs it. `--retire [--key ID]` retires now; it refuses while queued changes need the key unless `--force`, which loses them |
| `sudo syncd password rotate-agent-ca` | Makes a new agent CA. The previous one stays trusted for the overlap, and agents renew with their next exchange; `syncd password agent list` shows who has not (`of the previous agent CA: not renewed yet`). An agent enrolled with `syncd password agent enroll` renews only with `syncd password agent renew --dir DIR` on its host. `--retire` retires the previous CA now: an agent that did not renew must enroll again |

- **A pair.** Run `rekey` with the same new passphrase on the other host right away. Keys rotated
  after the last snapshot are lost with the active engine.
- **Kubernetes.** The passphrase is a Secret mounted as a file the engine cannot write: `rekey`
  cannot replace it. Change the Secret (the chart's `engine.passwordKeyPassphrase.previousKey`
  keeps the previous passphrase) as the source repository's KUBERNETES.md describes.
- **Keep the overlap** longer than a change can wait: an agent's `spool_ttl_secs` plus
  `passwords.ttl_secs`. After a retirement nothing sealed to the old key opens anywhere.
- **Nothing rotates on a schedule.** `SyncdPasswordKeyOld` fires after a year, and
  `SyncdPasswordAgentCertExpiring` 14 days before an agent's certificate (365 days,
  `passwords.ingest.agent_cert_days`) expires. A renewal keeps the agent's key.
- A backup from before a rotation restores the old key as the current one; agents fetch it again
  by themselves.

## Running on Kubernetes

With the [Helm chart](install.md#install-with-helm), the engine runs in the pod `syncd-engine-0`
(for a release named `syncd`), or the pods `syncd-engine-0` and `-1` as a pair, and the console in
the Deployment `syncd-console`. There is no systemd and no `syncdctl`: Kubernetes restarts the
pods, and Helm installs, upgrades and removes them.

| | Engine | Console |
|---|---|---|
| Kind | StatefulSet, one replica (two with `engine.ha.enabled`) | Deployment (`console.replicas`, 1) |
| Ports | 7443 control API (mutual TLS), 9464 metrics (plain HTTP); Service `syncd-engine`, and the headless `syncd-engine-peers` for a pair. With `engine.passwordIngest.enabled` (0.4.1), the ingest port (7445) on the Service `syncd-engine-ingest`; from 0.5.0 both pods of a pair answer on it | 8080, HTTP or HTTPS with `console.tls`; Service `syncd-console` |
| Probes | Startup: the control API accepts connections (every 5 s, up to 10 minutes, for opening a large store; from chart 0.5.5 `engine.startupProbe.periodSeconds` and `failureThreshold`, 5 and 120). Readiness: the same. Liveness: `GET /metrics` on 9464. From chart 0.5.5 `engine.minReadySeconds` (0) makes a new engine pod stay ready that long before it counts as available | `GET /livez`, readiness and liveness (from chart 0.5.5; `/healthz` before, which now answers 503 while a background task cannot work) |
| Volumes | `data` (the PersistentVolumeClaim) at `/var/lib/syncd`; the `syncd-pki` Secret at `/etc/syncd/pki`; `/run/syncd` (memory) for the control socket; `/tmp`; with `engine.passwordKeyPassphrase`, its Secret at `/run/secrets/syncd-password-key`; `engine.extraVolumes` | `/var/lib/syncd/console` and `/tmp`, both `emptyDir`; `console.extraVolumes` |
| Stopping | 90 s to finish its batch (`engine.terminationGracePeriodSeconds`) | From chart 0.12.0, 45 s (`console.terminationGracePeriodSeconds`) |

### The command line

The image has no shell, but `syncd` is its entry point and finds its configuration
(`SYNCD_CONFIG`) and store by itself. Commands reach the running engine through its control
socket, without certificates:

```bash
kubectl -n syncd exec syncd-engine-0 -- syncd status
kubectl -n syncd exec syncd-engine-0 -- syncd held people_out
kubectl -n syncd exec syncd-engine-0 -- syncd dlq
kubectl -n syncd exec syncd-engine-0 -- syncd retry --publication people_out
kubectl -n syncd exec syncd-engine-0 -- syncd backup --to s3://backups/syncd/prod --keep 14
```

Every command in [The syncd command line](#the-syncd-command-line) works this way, with the
secrets from `engine.envFromSecret` in the pod's environment, except `syncd apply-config` on a
release installed with 0.5.0 or later, whose strict [control API access](#control-api-access) lets
the socket read and operate but not apply a configuration (nor, from 0.7.0, `syncd grants
--apply`, which needs the same tier). Through the socket `syncd backup` keeps
working on an engine that holds password keys. To restore into the volume, run `syncd restore` as
the image's user (65532), as the pods do: the files it puts in place are mode 0600 (see
[Backups on Kubernetes](availability-and-sizing.md#backups-on-kubernetes)). A release first installed before 0.5.0
keeps its engine file, without `api.access`, and stays compatible until you add the section to
`/var/lib/syncd/engine.yaml` on the data volume: the chart cannot set it. With a pair, run
commands on the active pod (`syncd status` says which). The console's own commands run in
its pod: `kubectl -n syncd exec deploy/syncd-console -- syncd-console admin reset-password --user
admin`.

The images have no `tar`, so `kubectl cp` cannot copy a file out of a pod. From 0.4.1 the engine
streams its [support bundle](#support-bundle) to standard output instead. A pod has no journal, so
the bundle leaves the journal out (its `manifest.json` says why): add the pods' logs.

```bash
kubectl -n syncd exec syncd-engine-0 -- syncd support-bundle --out - > syncd-support.tar.zst
kubectl -n syncd logs syncd-engine-0 --timestamps > engine.log     # and syncd-engine-1 for a pair
kubectl -n syncd logs deploy/syncd-console --timestamps > console.log
kubectl -n syncd logs job/syncd-register --all-containers --timestamps > register.log
```

The registration Job is deleted once it succeeds, so its log is there while it runs or after it
failed. The console's part comes from `GET /api/v1/admin/support-bundle`, or the **Users** page.

Logs go to the containers' standard output: `kubectl -n syncd logs syncd-engine-0`,
`kubectl -n syncd logs deploy/syncd-console`. The console's audit events are JSON lines in its
pod log, for the cluster's log collector (filter on `"schema":"ens-audit/1"`). Set `RUST_LOG` in
`engine.env` or `console.env`.

### The engine's configuration file

The engine's configuration is on its volume, `/var/lib/syncd/engine.yaml`. At the first start it is
a copy of the image's `/etc/syncd/engine.yaml` (`SYNCD_INITIAL_CONFIG`), which has no sources;
after that the console replaces it when it publishes a configuration. The `engine` and `api`
sections stay as the image sets them, and the engine refuses a published configuration that
changes them (and `engine.ha`, which a pair takes from the environment):

| Setting | In the image |
|---|---|
| `engine.data_dir` | `/var/lib/syncd/engine` |
| `api.listen` | `0.0.0.0:7443`, with `api.tls` from `/etc/syncd/pki` (`engine.crt`, `engine.key`, `ca.crt` as the client CA) |
| `api.control_socket` | `/run/syncd/control.sock` |
| `api.metrics_listen` | `0.0.0.0:9464` |
| `api.access` | From 0.5.0: `mode: strict`, `configure: [syncd console]`, `operate: [syncd engine]`, `passwords: [syncd engine]` |

`engine.backup` is not a host setting: publish it from the console like the rest. Nor is
`engine.require_signed_config` one the console can change: the chart's `engine.configSigning`
mounts the console's signing key (new in 0.5.0).

### Monitoring on Kubernetes

Metrics are always on, on port 9464 (`/metrics`, Service port `metrics`). With the Prometheus
Operator:

```yaml
engine:
  metrics:
    serviceMonitor: { enabled: true, labels: { release: kube-prometheus-stack } }
    prometheusRule: { enabled: true, labels: { release: kube-prometheus-stack } }
```

- **The ServiceMonitor** scrapes every 30 seconds (`interval`), and from 0.4.0 sets its targets'
  `job` label to `engine.metrics.job` (`syncd`). Before, the operator named the job after the
  Service (`syncd-engine`); change queries and dashboards that used that.
- **The PrometheusRule** (`engine.metrics.prometheusRule.enabled`, new in 0.4.0) holds the shipped
  alert rules, rendered with the same job, so every rule fires on Kubernetes as on a host. Before
  0.4.0, `SyncdEngineDown` and `SyncdMemoryNearLimit` could never fire with the ServiceMonitor.
  The labels are what your Prometheus's `ruleSelector` looks for. With several releases scraped by
  one Prometheus, enable it on one release only; `SyncdEngineDown` and `SyncdEngineMissing` then
  watch all of them only when they have the same `engine.metrics.job`. From chart 0.12.0 turn it on
  only together with the ServiceMonitor: without an engine to scrape, `SyncdEngineMissing` fires.

The pod's memory limit (`engine.resources.limits.memory`, 4Gi by default) is the engine's
`syncd_memory_limit_bytes`, so `SyncdMemoryNearLimit` works as on a host, and a CPU limit, if you
set one, caps the CPUs the console shows the engine may use. From chart 0.10.0 the engine also
requests that memory (512Mi before), so it is scheduled only where the memory is; `values.yaml`
sizes it by entity count (see [Sizing on Kubernetes](availability-and-sizing.md#sizing-on-kubernetes)).
The console's own metrics (from 0.10.0) are off in the chart unless `console.env` sets
`CONSOLE_METRICS_LISTEN` (`0.0.0.0:9464` in the pod, scraped by a job of your own); the chart
makes no ServiceMonitor for them. Call that job `syncd-console`, the name `SyncdConsoleDown` looks
for, and with `networkPolicy.enabled` set `networkPolicy.console.metricsPort` (from chart 0.12.0) to
admit the scrape.

### Upgrades

`helm upgrade` with the new chart version (see [Upgrade with Helm](install.md#helm-upgrade)).
Charts 0.7.1 and 0.8.0 have the same templates and values as chart 0.6.0; what 0.8.0's release
run published is in [Getting the release](install.md#getting-the-release). Where 0.7.0 stands:

- **The images are published**, signed with cosign, each with its SBOM attestations:
  `ghcr.io/winllc/syncd:0.7.0`, `ghcr.io/winllc/syncd-console:0.7.0` and their `-fips` tags,
  for amd64 and arm64. The image SBOMs were not attached to the GitHub release this time: the
  attestations are the copies there are.
- **Chart 0.7.0 is not published.** The job that pushes and signs ran into GitHub's Actions
  storage quota just before the chart step (0.6.1 published no images or chart: its Container
  workflow failed building the amd64 binaries). Chart 0.7.1 is published, and runs 0.7.0 with
  the image tags set to `0.7.0`.
  Chart 0.7.0 differs from 0.6.0 only in its `version` and `appVersion`: their templates and
  values are the same. Until it is published, either install the chart from the source
  repository at tag `v0.7.0` (`deploy/helm/syncd`), whose images default to 0.7.0, or upgrade
  with chart 0.6.0 and the 0.7.0 images named:

    ```bash
    helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version 0.6.0 -n syncd -f syncd-values.yaml \
      --set image.engine.tag=0.7.0 --set image.console.tag=0.7.0     # 0.7.0-fips for FIPS
    ```

    It renders the same resources as chart 0.7.0, except that the `app.kubernetes.io/version`
    label and the chart's notes say 0.6.0; what runs is 0.7.0 (`syncd status` says `engine
    0.7.0`). CI has not run that combination: its kind tests install the chart from the checkout.

Back up first: the chart takes no backup. The engine migrates its store when it starts, if the new
release changed its format (0.7.0 to 0.12.0 do not), and the console migrates its database (0.7.0:
schema 33 to 52; 0.8.0: 52 to 58; 0.10.0: 62 to 66; 0.11.0: 66 to 75; 0.12.0: 75 to 112), which an older console refuses. From chart
0.10.0 the console has a startup probe (`console.startupProbe`, an hour), since it listens only
once its database is migrated. `helm rollback` restores no data
(see [Rollback](install.md#on-kubernetes)).

Always name the chart's version, also when you change only a setting: `helm upgrade` without
`--version` takes the newest chart, and with it the newest engine and console. For an upgrade use
`--reset-then-reuse-values` (Helm 3.14 or newer) rather than `--reuse-values`: it keeps your values
and takes the new chart's defaults for the rest.

### Certificates on Kubernetes

The chart issues the control API's certificates into the `syncd-pki` Secret, from a CA of its own
(`syncd control API CA`), valid for `pki.days` (3650, ten years). They are ECDSA P-256; an install
made with chart 0.3.0 keeps its RSA ones until the Secret is deleted. The engine's certificate
names the engine's Service (`syncd-engine`, `syncd-engine.<namespace>`, `.svc`,
`.svc.cluster.local`), `localhost`, and with a pair each pod's name. Their common names are
`syncd console` and `syncd engine`, the names `api.access` lists. There is no command-line
certificate: `kubectl exec` uses the control socket.

The console's engine page warns 60 days before the console's client certificate expires. To issue
new ones, delete the Secret and upgrade:

```bash
kubectl -n syncd delete secret syncd-pki
helm upgrade syncd oci://ghcr.io/winllc/charts/syncd --version X.Y.Z -n syncd -f syncd-values.yaml
```

The upgrade issues a new CA and new certificates. The engine pods restart with them (their
template carries a checksum of the Secrets), and the registration Job gives the console its new
credentials (`register-engine --update`). From 0.4.0 the Secret is kept by `helm uninstall`, so a
reinstall keeps the certificates the console already has. `syncdctl renew-certs` does not apply
here.

### The master key Secret

The `syncd-console` Secret holds the console's master key (`master-key`), which seals the
engine's client key and the console's other stored secrets, with the initial admin password. It
is generated at install, kept by upgrades, and kept by `helm uninstall`
(`helm.sh/resource-policy: keep`). From 0.5.1 the key can come from a Secret of your own instead
(`console.masterKey.existingSecret`), as it must with Argo CD and other tools that render the
chart without Helm's `lookup` (see [GitOps](install.md#gitops)); back that Secret up the same
way. `console.newMasterKey` below is for the chart's own Secret.

- **Back it up** with the database: `kubectl -n syncd get secret syncd-console -o yaml`, stored as
  a secret.
- **If it is deleted**, the next `helm upgrade` generates a new key, and the console refuses to
  start, saying the master key does not open the secrets the database holds; the registration Job
  refuses too, and `helm upgrade --wait` fails on it. Put the old Secret back (`kubectl apply` the
  backup) and run `helm upgrade` again.
- **If it is lost for good**, upgrade twice:

    ```bash
    helm upgrade syncd ... --reuse-values --set console.newMasterKey=true --wait
    helm upgrade syncd ... --reuse-values --set console.newMasterKey=false
    ```

    The first upgrade sets `CONSOLE_NEW_MASTER_KEY=true` on the console and the registration Job:
    both start with the new key, the secrets sealed with the old one are discarded, and the Job
    registers the engine again with the chart's certificates (`register-engine --update`, audited
    as `engine.re-registered`), keeping its id and configuration versions. Engines registered by
    hand with mTLS must be registered again, and webhooks and secret environment values entered
    again. The second upgrade turns the override off; `helm status` warns while it is on. Before
    0.4.0 the Job did not get `console.env` and failed here, and the engine had to be removed from
    the console first; that is no longer needed.

## Files and paths

| Path | What |
|---|---|
| `/opt/syncd/releases/<version>/` | One directory per installed release. Never edited |
| `/opt/syncd/current`, `previous` | Symlinks to the running release and the one before it |
| `/etc/syncd/console.env` | The console's settings: database URL, listen address, proxy, single sign-on (OIDC, and from 0.5.0 SAML and client certificates), the sign-in policy and consent banner, audit outputs, webhooks, mail, Git sync, `CONSOLE_LICENSE_FILE`. Readable by root and `syncd-console` only |
| `/etc/syncd/engine.env` | Secrets that engine configurations refer to (`password: { env: NAME }`), S3 credentials for backups, `SYNCD_HA_*`, `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` (and `_KMS`), the Vault, AWS and Azure settings for secrets in a vault, and `SYNCD_FIPS_MODE`. Readable by root and `syncd` only |
| `/etc/syncd/engine/engine.yaml` | The engine's configuration. Publishing a configuration in the console replaces it |
| `/etc/syncd/pki/` | The control API's CA and certificates (see [Certificates](#certificates)), and from 0.5.0 `console-signing.pub`, the console's configuration signing key, when installed |
| `/etc/syncd/engine/before-api-access-<time>/` | The engine's configuration as it was before `syncdctl api-access` changed it. New in 0.5.0 |
| `/etc/syncd/license.lic` | The license `syncdctl license install` installed (root, readable by the `syncd-console` group). New in 0.5.0 |
| `/etc/syncd-keys/` | Where this guide and the source repository's runbook keep the password keys' passphrase, outside the backups of `/etc/syncd`. You create it |
| `/etc/syncd.previous/` | `/etc/syncd` as it was before `syncdctl restore --from` |
| `/var/lib/syncd/engine/` | The engine's store, with `password.key`, `password-agent-ca.key` and `password-agent-ca.crt` when passwords are on (the keys sealed with a passphrase, or in the clear: see [The password keys](#the-password-keys)); from 0.5.0 `password.key.<id>` for keys a rotation replaced, and the previous agent CA during a rotation |
| `/var/lib/syncd/engine/replay/bases/` | With `engine.replay`, copies of the store that a [replay](replay.md#recording) starts from (the journal of changes is in the store). Not in backups. New in 0.11.0 |
| `/var/lib/syncd/engine/registry/` | The highest identifiers this engine was given by syncd's [own registry](master-user-record.md#own-registry), so that none is given twice. Not in the engine's backup. New in 0.11.0 |
| `/var/lib/syncd/engine/backups/` | A store checkpoint, only while a backup is taken |
| `/var/lib/syncd/engine/restore/`, `replaced-<time>/`, `engine.restored.yaml` | Left by `syncd restore`: the download, the store it moved aside, and the backed-up configuration |
| `/var/lib/syncd/engine/ha/` | `swap.json` and `old-store`, only while an engine of a pair swaps a snapshot in; the received snapshot. From 0.5.0, on the active engine, `snapshots/` (the newest two snapshots as hard links to the store's files; `snapshot.tar.zst` only for a whole pull), and on the passive one `password-queue.replica` |
| `/var/lib/syncd/console/` | The console's master key (`master.key`; `master.key.previous` when `syncdctl restore --from` replaced a different one), until first used `initial-admin-password`, and the Git sync clone (`git/`) |
| `/var/lib/syncd/backups/` | Host-local backups, taken before every upgrade and on request. Root only |
| `/var/lib/syncd/.install-unfinished` | Written by `syncdctl install` before it writes the configuration, and removed once the engine is registered in the console: while it is there, `syncdctl status` says the installation is not finished. New in 0.5.5 |
| `/etc/syncd/pki/before-renewal-<time>/` | The certificates replaced by `syncdctl renew-certs`. Root only |
| `/run/syncd/control.sock` | The engine's control socket, when `api.control_socket` is set. `/run/syncd` exists while the engine runs |
| `/opt/syncd/current/share/config/console.env`, `engine.env` | The release's templates, with every setting commented (from 0.4.1, notes on lines of their own). Upgrades don't change yours |
| `/opt/syncd/current/share/nginx/syncd.conf` | An nginx configuration for HTTPS in front of the console |
| `/opt/syncd/current/share/monitoring/syncd-alerts.yaml` | Prometheus alerting rules |
| `/opt/syncd/current/share/doc/INSTALL.md` | The installation notes shipped with the release. From 0.12.0 `RUNBOOK.md`, which the alerts refer to, `SUPPORT.md` and `LICENSING.md` are beside it |
| `/opt/syncd/current/share/demo/`, `share/examples/` | The [demonstration](assessment.md#the-demonstration) and its sample files. New in 0.11.0 |
| `/etc/systemd/system/syncd*.service` (bundle), `/usr/lib/systemd/system/syncd*.service` (package) | The units. Change them with `systemctl edit`, not in place |
| `/etc/systemd/system/syncd.service.d/ha-lease.conf` | The drop-in that lets the engine write a pair's lease file's directory, written by `syncdctl ha init --lease-path` and `ha join`. New in 0.5.1 |
| `/var/log/syncd/` | The console's log directory, for an audit file (`ENS_AUDIT_FILE=/var/log/syncd/audit.jsonl`): created by its unit, owner `syncd-console`, mode 0750. New in 0.5.1 |
| `/usr/local/bin/` (bundle), `/usr/bin/` (package) | Links to `syncd`, `syncd-console` and `syncdctl` |

`engine.data_dir`, the `api` section, `engine.ha`, from 0.5.0 `engine.require_signed_config`,
`engine.config_signing_keys` and `engine.license_file`, and from 0.5.1 `passwords.key_file` of
`engine.yaml` can only be changed on the host: the engine refuses a configuration published from the console that changes them. Start a
configuration in the console by importing the running one, which copies them.

## Routine checklist

- **Daily:** `sudo syncd status`, or the console's engine page: from 0.11.0 `health: healthy` first;
  no source `RETRYING` or `FAILED`,
  no unreachable target, no deletes or changes held for approval, no failed canary, no entities
  quarantined, dead letters not growing, no password failures or drops, `backups:` not `FAILED`,
  `password keys: sealed with the passphrase`, no agent bound to no source, `license:` not in
  `WARNING`, `GRACE` or `BLOCKED`, and for a pair one engine `ACTIVE` with a recent snapshot and
  the passive engine following the password queue. Alerts quiet. With a `dsml` connector, files
  arriving in the outbox or inbox as expected, and no source `warning:` of a file not arrived.
- **After publishing a configuration:** `syncd status` shows the new `configuration version`, and
  the log has no `did not start`. `syncd_rule_errors_total` is not climbing. A publication in
  report mode: `syncd held <publication> --reason report` lists what it would do.
- **Weekly:** `sudo syncd dlq`, and fix or discard dead letters that keep failing. Look at expired
  groups and reviews due, ageing unmatched records, failing quality checks, and new unmanaged
  entries and privileged members (`sudo syncd unmanaged --last`). Check disk use of `/var/lib/syncd`
  and of PostgreSQL. Verify the console's audit chain (**Audit log** → **Verify chain**), against
  an `audit log head` line kept from the console's log.
- **Monthly:** `sudo syncdctl status` shows the certificates are not near expiry, and
  `sudo syncdctl license status` the license (the License page shows the managed identities
  against the tier). For a pair, move the active role once (stop the active engine cleanly) so a
  failover is known to work.
- **Once, after upgrading from 0.4.x:** install a license within the 60 days (see
  [Licensing](licensing.md)), opt in to strict control API access (`sudo syncdctl api-access
  strict`), and bind every capture agent to its source (`syncd password agent bind`).
- **Once, after upgrading from 0.5.0:** with password synchronisation in strict mode, enable the
  control socket for off-host backups, and list the passive engine's certificate under
  `api.access.passwords` on both hosts of a pair; delete archives without a manifest left in the
  backup destination by failed backups.
- **Once, after upgrading from 0.5.4:** point the console's monitoring at `/healthz`, and probes
  or load balancers of your own at `/livez`; make sure scripts that send control commands retry on
  `the engine is busy`, which they now meet more often.
- **Once, after upgrading to 0.8.1:** make sure scripts that call the console's API retry a `503`
  "busy"; reset `enable_nestloop` on the console's database if you turned it off for 0.8.0.
- **Once, after upgrading to 0.9.0:** load the new alert rules; before a view uses
  `correlation.four_eyes`, have the engine trust the console's configuration signing key; keep
  `hash_keys` and `identity.fingerprint_key` outside `/etc/syncd` and back them up apart; and
  until you are sure you will not roll back, keep the store's pre-upgrade backup (a view using
  `most_recent` makes 0.8.1 unable to read the store).
- **Once, when upgrading to 0.9.1:** rehearse its first start
  with `syncd dry-run existing` and the 0.9.1 binary, offline, first with `--no-registry`
  ([Upgrading from 0.9.0 to 0.9.1](install.md#upgrading-from-090-to-091)); load the new alert
  rules; do not edit `engine.yaml` in the same restart as the upgrade (or run `syncd full-sync`
  afterwards); and allow for a full sync at later restarts that load an edited file.
- **Once, when upgrading to 0.9.2:** check the configuration with the 0.9.2 binary first
  (`syncd validate`): rename connectors, views, publications and computed groups whose names
  hold `/` (a renamed publication is a new one to the engine, with nothing exported: have it
  [adopt](configuration.md#adopting-existing-entries-adopt) its entries, so they are not added a
  second time), and give an Active Directory publication that sets passwords `starttls` or `ldaps://`
  failover URLs ([Upgrading from 0.9.1 to 0.9.2](install.md#upgrading-from-091-to-092)).
- **Once, when upgrading to 0.9.3:** on a host installed from the bundle, install the Kerberos
  library first (`libgssapi-krb5-2` or `krb5-libs`; `syncdctl upgrade` refuses the host without
  it), and expect an approval given just before a restart not to cover what the same change
  brings after it ([Upgrading from 0.9.2 to 0.9.3](install.md#upgrading-from-092-to-093)).
- **Once, when upgrading to 0.9.4:** change scripts that read `syncd quality --list` to follow
  `... more: --after <position>`; change a SQL Server keytab with a restart, not a publish
  ([Upgrading from 0.9.3 to 0.9.4](install.md#upgrading-from-093-to-094)).
- **Once, when upgrading to 0.10.0:** give each streamed PostgreSQL object its own `cdc.slot`;
  load the new alert rules (44 in all); on Kubernetes, make room for the engine's 4Gi memory
  request; confirm single sign-on accounts for self-service and link extra accounts to their
  person on **Users**; change SIEM rules for `governance.system.created` to
  `governance.system.updated`; update scripts that read entity history's `before` and `after` to
  honour `partial`; and keep the store's pre-upgrade backup until you are sure you will not go
  back to 0.9.4 ([Upgrading from 0.9.4 to 0.10.0](install.md#upgrading-from-094-to-0100)).
- **Once, when upgrading to 0.10.2:** look at the streaming sources that have a `deletion_threshold`:
  their held deletes now wait for an approval
  ([Upgrading from 0.10.0 to 0.10.2](install.md#upgrading-from-0100-to-0102)).
- **Once, when upgrading to 0.11.0:** give the `operate` tier to certificates listed under `read`
  that simulate; set `deletion_threshold: { percent: 100 }` where a source empties on purpose,
  since 50% is now the default for full reads
  ([Every full read has a guard](change-safety.md#every-full-read-has-a-guard)); run `syncd
  check-drift` before the upgrade where groups keep members added by hand; and run `syncd reconcile`
  afterwards, which finds deletes that 0.10.0 and 0.10.1 stopped and forgot
  ([Upgrading from 0.10.2 to 0.11.0](install.md#upgrading-from-0102-to-0110)).
- **Once, when upgrading to 0.12.0:** load the new alert rules, and give the console's metrics a
  scrape job called `syncd-console`; look for sources that never had a full read, whose exports
  would wait ([Change safety](change-safety.md#exports-wait)); give an S3 bucket
  for backups a lifecycle rule for incomplete uploads; and upgrade `syncd-capture` on the directory
  servers before the next `syncd password rotate-key`
  ([Upgrading from 0.11.0 to 0.12.0](install.md#upgrading-from-0110-to-0120)).
- **Before going back** from 0.11.0 or later to 0.10.2 or earlier with the store kept, approve
  the changes held as unusual, or put their source right until `syncd held` lists none: the earlier
  release refuses a store that holds one. A rejected change stays held.
- **Once, after upgrading from 0.6.1:** change scripts that match the evaluation's whole
  `license:` line (it now ends with `governance`); before using **My password** or reset links,
  list the console's certificate under `api.access.passwords` on the self-service engine's host
  ([Control API access](#control-api-access)). With governance in use, add to the daily check
  that the console's log has no `governance delivery pass failed`.
- **Before an upgrade:** read the release notes (store format changes, `SYNCD_HEALTH_TIMEOUT`,
  what the new release refuses) and the notes for your versions in [Upgrade](install.md#upgrade),
  check the room in `/var/lib/syncd/backups` (about the store's size again), and take an off-host
  backup.
- **Regularly:** keep the master key and the password-key passphrase off the host, apart from the
  backups; practise a restore (`syncdctl restore --from`) on a test host. Rotate the password key
  before `SyncdPasswordKeyOld` asks (`syncd password rotate-key`): nothing rotates it on a
  schedule.
