# Licensing

From 0.5.0, syncd checks a license. It is licensed by **managed identities** (how many people
it manages) and **packs** (connectors and features beyond Core), in one signed file that it
verifies offline, so licensing works the same on an air-gapped network. Licenses come from the
**ENS licensing portal**, as for the rest of the suite (see [Licensing](../licensing.md)), but
syncd's file, its states and what it enforces are its own, and are described here.

!!! tip "Running sync never stops because of a license"
    No source, export, scheduled run or restart consults the license. An expired license, too
    many identities or no license at all only ever block **publishing configuration changes**,
    and only after warnings and a 30-day grace period. A configuration that was published keeps
    running, across restarts and failovers, whatever the license says.

## Upgrading from 0.4.1: the clock starts

An installation upgraded from 0.4.1 has no license. Nothing changes at the upgrade; what starts
is a clock, from the first start of 0.5.0:

| From the first start of 0.5.0 | What happens |
|---|---|
| Days 0 to 30 | **Evaluation**: everything enabled. The License page and `syncd status` say "no license". A warning from day 23. |
| Days 30 to 60 | **Grace period**: a banner in the console, the `SyncdLicenseGracePeriod` alert and the `license.state-changed` webhook event. Publishing still works. |
| From day 60 | **Publishing configuration changes is blocked** (see [below](#what-publishing-is-blocked-blocks)). Sync keeps running. |

Install a license before day 60. Removing a license does not start a new evaluation.

**Upgrading from 0.7.0 or later to 0.12.0 needs no new license.** The file format, the signing key
and the packs have not changed since 0.7.0, and the installation id stays the same. A license issued
before 0.7.0 may lack the [Governance pack](#the-governance-pack), which only governance needs.

## Getting a license

1. **Find the installation id.** On the console's **License** page, with
   `syncd-console admin license` (or `sudo syncdctl license status`) on the console's host, or,
   for an engine without a console, in `syncd status` and `syncd license show`. It looks like
   `3f9c2a41-7be05d12-a8c4e6f0-19d2b377`.
2. **Request it from the ENS licensing portal.** An evaluation is one click on your portal
   account; a license you buy is issued into the same account. Enter the installation id to bind
   the license to this installation, or leave it out for a license that moves freely (an HA pair
   of engines without a console has an id per engine: use an unbound license there).
3. **Download the `.lic` file** from **Account → Licenses**. **Check a file** on the portal
   confirms a syncd file is genuine before you install it.

A syncd license is not the ENS license file the other applications read: it is a JSON file in
syncd's own format, signed with ECDSA P-256. The portal writes that format for every syncd
license, and only syncd 0.5.0 or later reads it.

| Portal edition | In the syncd file |
|---|---|
| Evaluation | 30 days, 50,000 managed identities, every pack, shown as "Evaluation license" |
| Pilot | 90 days, your size, every pack |
| Subscription | Your order's term and size; the packs on the order |
| Perpetual | Never expires (the file carries a far expiry date); the packs on the order |

Every change on the portal (a renewal, a binding, a bigger tier) is a new file with a new license
id: install the newest one.

## Installing a license

### With a console (the usual case)

- **Upload** it on the console's **License** page. Administrators with a role on everything can
  open it. The file must verify with the release's keys, be valid now, and be bound to this
  installation or to none. Uploading, replacing and removing are audited (`license.upload`,
  `license.replace`, `license.remove`).
- **Or a file:** set `CONSOLE_LICENSE_FILE` (for example `/etc/syncd/license.lic`). On a host,
  `sudo syncdctl license install FILE` checks the file with this release's keys, installs it as
  `/etc/syncd/license.lic`, sets `CONSOLE_LICENSE_FILE` in `console.env` and restarts the
  console; on Kubernetes, put it in a Secret and name it in
  `console.license.existingSecret` (see [the license on Kubernetes](install.md#the-license-on-kubernetes)).
  The install guide's [The license](install.md#the-license) is the step by step. The console reads the file every status round; the License
  page then shows it and takes no uploads.

The console gives every engine it manages the license and its assessment, after an upload,
before each publish, and whenever an engine shows something else. Each engine verifies the
signature itself and keeps the license in its store, so it starts and runs without the console.
From 0.12.0 the console gives it to up to eight engines at a time, so one engine that does not
answer no longer holds up the others.
An engine's own `engine.license_file` is ignored once a console manages it.

Since 0.5.1, that holds only while the console has a license to give. When the console has none,
each engine it manages judges a published configuration by **its own** evaluation period, as an
engine without a console does, and blocks publishing changes once that period and its grace
period are over. (0.5.0 let a console without a license switch the engines' enforcement off.)

### Without a console

Set `engine.license_file` in the engine's configuration (a path relative to the configuration's
directory, read every minute; it can't be changed through `ApplyConfig`). `syncd license show`
gives the state, and `syncd license verify FILE [--installation ID]` checks a file offline with
the binary's keys.

### Across an air gap

From 0.6.0 the `dsml` connector carries identities between networks that are not connected, in
files (see [Air-gapped synchronisation](air-gap.md)). It is in the Core pack. Licensing is offline
and nothing about it crosses the gap, so **each side is licensed on its own, with its own file**:

- The connected side and the far side are separate installations, each with its own installation
  id, managed-identity count and state. A publication of people to a `dsml` target exports them,
  so a person published on both sides counts on each.
- A far side with a console of its own takes its license there, as above, bound to that console's
  installation id or to none.
- A far-side engine without a console takes its file in `engine.license_file`. It has an
  installation id of its own (`syncd status`, `syncd license show`), but **a license bound to no
  installation** suits it better: binding needs that id brought out to the portal, against the
  way a data diode carries files, and an HA pair there has an id per engine, which needs an
  unbound license anyway. Carry the `.lic` file across like any other file, and check it on the
  far side with `syncd license verify FILE` before you install it.

## The states

| State | When | Effect |
|---|---|---|
| `licensed` | A license, within its validity period, at most its tier | None |
| `evaluation` | No license, within 30 days of the installation's first start | Everything enabled |
| `warning` | The license expires within 30 days, usage is at 90 % of the tier or more, or the evaluation ends within 7 days | Banner, metric, alert, webhook event |
| `grace` | For 30 days from the earliest of: the expiry, the moment usage went over the tier, the end of the evaluation | As `warning` |
| `blocked` | The grace period is over and the problem remains | Publishing configuration changes is refused |

A new license (a renewal, a bigger tier) ends the problem at once. Usage that drops back under
the tier ends that problem; going over again starts a new grace period. The grace period is
syncd's own 30 days for every edition, whatever the portal shows for the edition.

The console, and an engine on its own, remember the latest time they have seen, so turning the
clock back does not undo an expiry.

### What publishing is blocked blocks

Blocked:

- publishing a version that was never published to that engine (the console's publish,
  promotions, Git auto-publish);
- for an engine without a console, `syncd apply-config` with a text that differs from the
  running one;
- saving or publishing a configuration that uses a connector or feature outside the license's
  packs (at any time, see [Packs](#packs)).

Never blocked:

- sync itself: sources, exports, scheduled runs, restarts, HA failover;
- pausing and resuming, approving or rejecting held changes, dead-letter retries and discards,
  joins and unjoins, password operations, backups;
- **a rollback**: publishing again a version that was published to that engine before. It is
  recorded in the audit trail as "published again as a rollback" (see
  [Configuration as code](config-as-code.md#the-license));
- the configuration file an engine starts with.

## Managed identities

A managed identity is a person syncd manages: an entity **exported to at least one target**,
counted **once** however many targets it reaches. Not counted: groups (group publications and
computed groups), devices and computers, source records that never joined or projected an entity,
and entities no publication exports.

Each engine counts every ten minutes. The console adds up its engines, counting an HA pair once,
and keeps the **high-water mark** and each day's highest count. Export them for true-up from the
License page (CSV or JSON) or `GET /api/v1/license/usage?format=csv|json`; each export is audited
(`license.usage-export`).

## Packs

Core is in every license; the others are named in it. Which connector or feature belongs to which
pack is decided by the syncd release, and may move between releases. [Connectors](connectors.md#at-a-glance) shows
each connector's pack.

| Pack | Connectors | Features |
|---|---|---|
| Core | Active Directory, LDAP (OpenLDAP, 389 DS, Ping), PostgreSQL, MySQL and MariaDB, CSV files, DSML files (air gap; from 0.6.0) | The rule engine and the console, rule packages, data-quality checks, unmanaged-entry reports, secrets from Vault, AWS or Azure, SAML and X.509 sign-in, scoped roles, drift checks |
| Enterprise Database | SQL Server, MongoDB, Debezium (Oracle, Db2 and others), the JDBC bridge | [SQL tables as targets](connectors.md#sql-tables-as-targets) (`sql-targets`, from 0.7.0: a publication to a `postgres`, `mysql`, `sql_server` or `jdbc` connector, also for PostgreSQL and MySQL, which are Core as sources) |
| Cloud and SaaS | Microsoft Entra ID, SCIM 2.0, REST and OData, Workday, SAP SuccessFactors, UKG Pro | Entra ID certificate, federated and managed-identity sign-in |
| Password Sync | | Capture agents, self-service, password delivery, initial passwords, password key and agent CA rotation |
| High Availability | | Active/passive pairs, with the PostgreSQL, file and Kubernetes Lease backends |
| Extensibility | [External connectors](connector-sdk.md) (`external`, from 0.7.0) | [Custom functions in WebAssembly](rules.md#custom-functions-in-webassembly) |
| Governance (`governance`, from 0.7.0) | | [Grants from the governance layer](governance.md) (`grants` on a publication) and the console's governance: the entitlement catalog, access requests and workflows, access reviews, roles, separation-of-duties policies, lifecycle rules and emergency termination, fulfilment and ticket systems, connected products, delegated administration and the IdentityIQ migration tools |

REST targets need no pack of their own: the `rest` connector is in Cloud and SaaS, as a source
and as a target.

0.8.1 (tag `v0.8.1`, commit `f102341`) changes no pack, and neither do 0.9.1 (tag `v0.9.1`,
commit `7919791`), 0.9.2 (tag `v0.9.2`, commit `fb61cab`), 0.9.3 (tag `v0.9.3`, commit
`5379f8b`), 0.9.4 (tag `v0.9.4`, commit `d124a62`), 0.10.0 (tag `v0.10.0`, commit `987581d`),
0.10.2 (tag `v0.10.2`, commit `021e3bd`), 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest
release published) and 0.12.0 (commit `aab2c74`, not yet tagged or published at the time of
writing, 26 December 2026); what the last two add is
[below](#what-0110-and-0120-add). 0.9.2's `syncd push`
is in no pack of its own: it writes to targets the license already allows. 0.9.3's Windows
authentication (`auth: kerberos`) is a setting of a `sql_server` connector, so it is in
**Enterprise Database** with the connector. **0.9.0** (tag `v0.9.0`, commit `4a9a6ab`)
adds no pack either: the [master user record](master-user-record.md) is in the packs that hold
its parts. Its registry **resolvers** are settings of a `sql_server` connector, which is in
**Enterprise Database**, whatever the sources are (a configuration with a SQL Server connector is
locked without the pack, as before). The identity ledger, survivorship, waiting reasons,
four-eyes decisions, CSVs of decisions, the identifier functions, hash keys, in-source
duplicates, the first-load dry run and `adopt.key` are in **Core**. **Escalation tickets** go
through a ticket adapter of governance's ticket systems, which only a license with the
**Governance** pack can add (the escalation routes themselves are not refused without it), and
the **SCIM externalId** setting is a governance setting.

What the license does not include is **locked**: the console's editor marks the connector type
and won't add one, the Studio marks WebAssembly functions, validation names the setting and its
pack, and saving and publishing such a configuration are refused. Without a usable license (the
evaluation and its grace period) nothing is locked. A configuration that already runs keeps
running when a new license leaves a pack out, and may be published again as a rollback; a change
to it needs the pack, or the locked parts removed.

### What 0.11.0 and 0.12.0 add

Neither release adds a pack or moves anything between packs. What is new needs:

| New | Pack |
|---|---|
| [Read-only assessments](assessment.md), [replays and explanations](replay.md), [holding unusual changes](change-safety.md#holding-unusual-changes), the [correlation workbench](master-user-record.md#correlation-workbench), [migration from Microsoft Identity Manager](migrating-from-mim.md) (0.11.0) | Core |
| [Signed DSML packages](air-gap.md#signed-packages) (0.11.0) | Core, as the `dsml` connector |
| [Identity registries](master-user-record.md#own-registry) (0.11.0) | The pack of the connector that holds the resolvers: Core for `postgres`, which syncd's own registry uses, Cloud and SaaS for `rest`, Enterprise Database for `sql_server` |
| [Relationships](relationships.md) (0.11.0) | Core in the engine's configuration; **Governance** to see and end them in the console |
| [The assistant](assistant.md) (0.12.0) on configurations | None of its own. A change that it prepares is checked against the license like any other version |
| The assistant on governance's pages and on a person's own access (0.12.0) | **Governance** |

A configuration still needs the packs of the connectors that it uses, whichever of these it turns on.

### The Governance pack

New in 0.7.0, a seventh pack, id `governance`. The ENS licensing portal issues it with
enterprise licenses, evaluations and pilots, as it does syncd's other packs. It covers the entitlement
catalog, access requests and workflows, access reviews, roles, separation-of-duties policies,
lifecycle rules and emergency termination, fulfilment and ticket systems, connected products,
delegated administration and the IdentityIQ migration tools, from 0.11.0 people's
[relationships](relationships.md) in the console, and from 0.12.0 the [assistant](assistant.md) on
governance's pages and on a person's own access. It works in two places:

- **On the engine,** `grants` on a publication. A configuration with a `grants` section is locked
  without the pack like any other feature (above), and an engine refuses every grant for a
  publication without `grants`, so the console cannot deliver access to it either.
- **In the console,** governance changes (all of the above): without the pack the console
  refuses them, with `409` and a message naming the pack (`not done: this needs the Governance
  pack, which the license does not include`), and likewise once the license blocks changes (its
  grace period over). **What governance recorded stays readable**, its reports included, whatever
  the license says. A person's relationships are the exception: the console reads them from the
  engine, and refuses that too without the pack or while the license blocks changes.

Granted access already delivered keeps being enforced, and ends on time, when a new license
leaves the pack out: the engine runs its published configuration, grants included, whatever the
license says. During the evaluation every pack is enabled, Governance included, and nothing is
locked during the grace period. `syncd status` during the evaluation names the packs it enables,
and from 0.7.0 the list ends with `governance`.

## Watching it

| Where | What |
|---|---|
| Console | The License page; a banner on every page in `warning`, `grace` and `blocked`; usage against the tier on the Engines page |
| `syncd status`, `syncd license show` | State, license, usage and high-water mark, installation id, source, messages |
| Metrics | `syncd_license_state` (0 licensed or evaluating, 1 warning, 2 grace, 3 blocked), `syncd_license_managed_identities`, `syncd_license_managed_identities_limit`, `syncd_license_expiry_seconds`, `syncd_license_development_key` |
| Alerts | `SyncdLicenseWarning`, `SyncdLicenseGracePeriod`, `SyncdLicensePublishingBlocked` (critical), `SyncdLicenseDevelopmentKey` |
| Webhook | `license.state-changed` (see [Webhooks](webhooks.md)) |
| API | `GET /api/v1/license`, the upload and the usage export (see [API reference](api-reference.md#license)) |
| Audit | `license.upload`, `license.replace`, `license.remove`, `license.state`, `license.usage-export` |

## Release builds and the development key

The keys a binary accepts license signatures from are compiled in. Release builds carry the ENS
licensing portal's ECDSA P-256 key. A build from source without it accepts only a
**development key**, whose private half is public in the repository for tests: it says
"DEVELOPMENT LICENSE KEY" in `syncd version`, `syncd status`, the License page and the Engines
page, and raises `SyncdLicenseDevelopmentKey`. Never run such a build in production. `syncd
version` lists the key ids a binary accepts.

In FIPS mode the signature is checked through AWS-LC like any other P-256 signature, so licensing
works the same (see [FIPS 140-3 and DISA STIG](fips-and-stig.md)).

For what to do when the license warns or blocks, see [Troubleshooting](troubleshooting.md#the-license).

## Known limitations

- syncd's own tests use development licenses. Files issued by the ENS licensing portal were
  checked with syncd's verifier, not installed on a running release.
- An engine without a console that is edited on its host and restarted runs the edited file.
- There is no command to hand licensing back from the console to an engine.
- `syncdctl license` was not run on a packaged host before 0.5.0 was released.
