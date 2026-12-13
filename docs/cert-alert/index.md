# CertAlert

![CertAlert](img/logo.png){ width="220" }

**CertAlert** (artifact and configuration prefix `cert-alert`) scrapes an LDAP directory for the
certificates its entries publish, caches the details that matter in a relational database, and
puts them behind searchable tables. It tells the people responsible for a certificate when it is
about to expire, checks whether issuing authorities have revoked it, and can compare what a
server is actually serving with what the directory says it should be serving. From 0.0.7 it also
reports how far every certificate has got towards post-quantum cryptography.

The directory is the source of truth; CertAlert is the index over it. It reads people and
servers out of the tree, parses every certificate they publish, stores the parsed detail so
nothing has to re-read DER or go back to LDAP to answer a question, and alerts when a cached
certificate crosses into expiry.

!!! info "Directory schema"
    CertAlert is built against the **IC IdAM Full Service Directory, FSD v2021-NOV**. It reads
    two object classes, and every attribute name is configurable:

    | Object class  | OID                     | What it is                                |
    |---------------|-------------------------|-------------------------------------------|
    | `icOrgPerson` | 2.16.840.1.101.2.2.3.73 | An IC Person (derives from inetOrgPerson) |
    | `icOrgServer` | 2.16.840.1.101.2.2.3.74 | An IC Non-Person Entity (a server)        |

## Key features

| Area | What CertAlert does |
|---|---|
| **Directory scrape** | Paged, streamed LDAP sweeps of people and servers, built for 100,000+ entries. Certificates are reconciled by SHA-256 fingerprint, so re-syncing an unchanged directory writes nothing. A sweep the directory cuts short at its size limit fails rather than passing for a complete one (from 0.0.4). |
| **Changelog connector** | Optionally follows the directory's `cn=changelog` so a change reaches the cache within seconds rather than at the next nightly sweep. |
| **Search tables** | *People* and *Servers* tables with status roll-ups, expiry filters, point-of-contact search, risky-name and project filters, and expandable rows. From 0.0.7 the filters fold behind a **Filters** button, those applied show as chips, and a **Columns** menu chooses the columns shown. |
| **Expiry status** | Every certificate is `VALID`, `EXPIRING_SOON` (within 30 days by default) or `EXPIRED`; an hourly job re-evaluates status as time passes and, from 0.0.4, raises a second, `CRITICAL` alert when an expiring certificate comes within 7 days (by default). |
| **Notifications** | Per-person in-app notifications when a certificate crosses into a bad state, plus a daily *expiry round-up* by email to every point of contact. From 0.0.7 the round-up reads in batches, and its dry run runs in the background. From 0.0.8 they are sent only about people and servers under an **allowed base DN**, and nothing is sent until an administrator adds one. |
| **Email templates** | From 0.0.7, administrators edit the round-up's wording in the browser, with a preview against real entries, a history of every version, and a sandbox every template is rendered in. See [Admin guide → Email templates](admin-guide.md#email-templates). |
| **Alert channels** | Operator-facing channels (application log, email to a fixed list) receive every alert as it happens. |
| **Revocation** | A nightly job checks CRLs (and OCSP where no CRL exists) for the certificates each entry currently holds. |
| **Endpoint probe** | From a server's page, opens a TLS connection and compares the presented certificate with the one the directory publishes. From 0.0.7 a post-quantum TLS test there also checks whether the server negotiates post-quantum key exchange. |
| **Post-quantum** | From 0.0.7, classifies every certificate against NIST IR 8547 (or its high-impact deadlines, or CNSA 2.0), with a *migrate by* date and a reason for each; a page, readiness cards on every details page, an M-23-02-style inventory export, and an API. From 0.0.8 the whole report also downloads as a PDF. See [Post-quantum compliance](post-quantum.md). |
| **Credentials** | Understands that a person holds a *pair* (signing + encryption) and flags half-renewed pairs. |
| **Risky names** | Flags wildcards, broad wildcards, certificates with many names or domains, and bare hostnames. The same licensed feature (`risky-names`) covers post-quantum readiness from 0.0.7. |
| **Points of contact** | Contacts from the directory's `serverPOC` plus contacts and addresses added in CertAlert, which a sweep never overwrites. |
| **Projects** | Group people and servers into projects; project administrators manage contacts for the project's servers. |
| **Editable attributes** | Administrators can make selected server-entry attributes editable; edits are written back to the directory. |
| **Certificate clean-up** | An optional, off-by-default job that deletes expired and revoked certificates from the directory. |
| **Audit trail** | Every sign-in, refusal, setting, job run and change to an entry is recorded in the hash-chained `ens-audit/1` trail, searchable and verifiable at `/admin/audit` and sent on to a SIEM. See [Audit logging](../audit-logging.md). |
| **Metrics** | Directory-wide reporting: states, falling-due counts, algorithms, issuance, revocation, organization breakdowns. |
| **Classification banner** | Optional fixed top/bottom banners for accredited networks. |
| **Sign-in** | X.509 client certificate (matched by fingerprint against the directory, optionally checked for revocation at sign-in, or forwarded by a TLS-terminating proxy), directory password (LDAP bind), or single sign-on by OpenID Connect or SAML 2.0. From 0.0.9 a certificate or single sign-on is refused for an entry the directory has deleted, disabled or locked. See [Single sign-on and roles](single-sign-on.md). |
| **Roles** | Reader, a read-only **auditor**, and administrator, from configuration, directory groups or an identity provider's groups. |
| **Certificate inventory** | A *Certificates* page with crypto filters (key algorithm and size, hash, issuer), an **Export** menu (CSV and Excel), saved views, bulk point-of-contact assignment and scheduled e-mailed reports. See [Exports, saved views and scheduled reports](exports-and-reports.md). |
| **Public API and webhooks** | A versioned REST API (`/api/v1`, OpenAPI document) for scoped, expiring API tokens, and HMAC-signed webhooks (JSON, Slack, Microsoft Teams) for expiry alerts and job results. See [API reference](api-reference.md) and [Webhooks](webhooks.md). |
| **Platform baseline** | The ENS security headers, notice-and-consent banner and session limits; Prometheus metrics on a separate management port, liveness and readiness, JSON logs; a hash-chained `ens-audit/1` audit trail for a SIEM. |

## What changed in 0.0.9

CertAlert 0.0.9 was tagged on 12 December 2026. It is the result of a full review of 0.0.8, code
and performance, and of fixing what that review found. Read
[Operator guide → Upgrading to 0.0.9](operator-guide.md#upgrading-to-009) before upgrading: a few
defaults change, and five migrations (`V45` to `V49`; from 0.0.7, 0.0.8's `V42` to `V44` too) run
on the first start.

- **Sign-in asks the directory.** A client certificate or a single sign-on is refused when the
  entry it matched has been deleted, disabled or locked in the directory, not only at the next
  prune; while the directory cannot be read, such sign-ins are refused by default. See
  [Security → Client certificate](security.md#client-certificate-x509).
- **Security fixes.** A crafted certificate or email template draft could stop the application;
  directory values could reach the tables as markup; a `HEAD` request got past the administrators'
  rule on three endpoints; the demo's directory accepted writes from the network. These and the rest
  are listed in [Security → Fixed in 0.0.9](security.md#fixed-in-009).
- **One rule for every outbound connection.** The endpoint probe, the post-quantum TLS test,
  revocation fetches and webhooks refuse the same addresses (cloud metadata, link-local and the
  IPv6 forms that carry them), whatever is configured. See
  [Security → Outbound connections](security.md#outbound-connections).
- **Faster on a large directory.** Search tables keep their total for a minute, opt-in trigram
  indexes for the people and servers search, indexes for the contact and algorithm filters, the
  hourly refresh skips expired certificates, a sweep of an unchanged directory writes no
  certificate rows, and scripts and stylesheets are cached by the browser and sent gzipped. See
  [Configuration](configuration.md#database).
- **Exports a few at a time**, two per replica by default; a third is told to retry. See
  [Exports](exports-and-reports.md#export-csv-and-export-excel).
- **Operations.** G1 with the heap at 65% of the memory limit and a heap dump when it runs out;
  the release package's container limited to 2 GB; the audit file capped at 800 MB; readiness no longer
  includes the shared database; the bundled PostgreSQL 17.12, pinned by digest. See
  [Operator guide → Upgrading to 0.0.9](operator-guide.md#upgrading-to-009).

## What changed in 0.0.8

CertAlert 0.0.8 was tagged on 5 December 2026. Its upgrade notes are part of
[Upgrading to 0.0.9](operator-guide.md#upgrading-to-009), since this site goes from 0.0.7 to 0.0.9.

- **Allowed base DNs.** Notifications (the round-up, alerts on the page, email to points of
  contact, revocations) are sent only about people and servers under a base DN an administrator
  has allowed, and **the list starts empty**, on a new installation and an upgraded one alike.
  See [Admin guide → Allowed base DNs](admin-guide.md#allowed-base-dns).
- **The post-quantum report as a PDF**, beside the inventory's CSV and Excel exports, and auditors
  may download the post-quantum exports. See
  [Post-quantum compliance → Exports](post-quantum.md#exports).
- **Bounded work.** The post-quantum TLS test, the audit verification, the metrics and the
  post-quantum report, the revocation run and the changelog's reads each have limits in time or
  in how many run at once, and a request waiting for a database connection fails after 10 seconds
  rather than 30.
- **Sturdier with several replicas.** A job whose lock lapses stops instead of running beside
  another; the changelog connector's sweeps take the sweep locks; a certificate holder's session
  keeps its id, so a page's own requests no longer sign the browser out.

## What changed in 0.0.7

CertAlert 0.0.7 was tagged on 3 December 2026; see [Releases](../releases.md#certalert-007) for
how it was published (its `SHA256SUMS` is not signed).

- **Post-quantum readiness.** Every cached certificate is classified (non-compliant,
  quantum-vulnerable, unknown, hybrid / transitional, quantum-safe) against a framework read from
  a standards file that names its sources, with a *migrate by* date and a reason. A **Post-quantum**
  page, readiness cards on people's, servers' and projects' pages, inventory and entity exports, an
  administrator's policy, and a TLS test of a server's endpoint. The CNSA 2.0 values are marked
  unverified. See [Post-quantum compliance](post-quantum.md).
- **A decluttered UI.** The administration pages are under one **Administration** menu; the
  account details and **Sign out** are in an account menu; the notices are one strip under the
  bar. Tables have a filter bar with chips and a **Columns** menu, details pages lead with a
  summary, and "New ..." forms fold away until asked for. See [User guide](user-guide.md#navigation).
- **A faster round-up.** Batched reads, far fewer database statements, and a dry run that runs in
  the background without holding up the real one. See
  [Admin guide → Notifications](admin-guide.md#notifications-administration).
- **Email templates edited in the browser**, with preview, history, test sends and a sandbox that
  applies to every template, a template directory's included: check yours before upgrading. See
  [Admin guide → Email templates](admin-guide.md#email-templates) and
  [Operator guide → Upgrading to 0.0.7](operator-guide.md#upgrading-to-007).

## Architecture at a glance

```mermaid
flowchart LR
    subgraph Browser
        UI["Thymeleaf + Tabler UI<br/>DataTables"]
    end

    subgraph App["CertAlert (Spring Boot)"]
        SEC["Security<br/>X.509 / LDAP bind"]
        WEB["Page controllers<br/>REST API /api/v1"]
        SCHED["DirectoryJobScheduler<br/>(cron jobs)"]
        CL["Changelog connector"]
        SYNC["DirectorySyncService<br/>DirectoryPersistenceService"]
        NOTIF["NotificationService<br/>(round-up, per-person)"]
        ALERT["AlertDispatcher<br/>log / email / notifications"]
        REV["RevocationService"]
        PROBE["ServerProbeService"]
    end

    LDAP[("LDAP directory<br/>IC FSD")]
    DB[("PostgreSQL<br/>Flyway schema")]
    SMTP[["SMTP server"]]
    CA[["CRL / OCSP<br/>endpoints"]]
    TLS[["Server TLS<br/>endpoints"]]

    UI -->|HTTPS| SEC --> WEB
    WEB --> SYNC
    SCHED --> SYNC
    SCHED --> REV
    SCHED --> NOTIF
    CL --> SYNC
    SYNC -->|paged search| LDAP
    CL -->|cn=changelog| LDAP
    SEC -->|bind| LDAP
    SYNC --> DB
    SYNC --> ALERT
    ALERT --> NOTIF
    NOTIF --> DB
    NOTIF --> SMTP
    ALERT --> SMTP
    REV --> CA
    PROBE --> TLS
    WEB --> PROBE
    WEB --> DB
```

See [Architecture](architecture.md) for components, data model and the sync pipeline in detail.

## Components

| Component | Role |
|---|---|
| **CertAlert application** | A single Spring Boot application, shipped as the container image `ghcr.io/winllc/cert-alert`, that serves the UI and API and runs every scheduled job. |
| **Database** | PostgreSQL (included in the release package; your own with Helm). Flyway owns the schema. |
| **LDAP directory** | The source of truth. Read with a service account; written to only by the optional certificate clean-up job and by editable server attributes. |
| **SMTP server** *(optional)* | For the daily round-up email and the operator email alert channel. Mail goes through an outbox in the database and is retried while the server is down. |
| **CRL / OCSP endpoints** *(optional)* | Queried by the revocation job. |

## Tech stack

| Concern | Choice |
|---|---|
| Language | Java 21 |
| Framework | Spring Boot 4.1 (web, data-jpa, security, data-ldap, mail, actuator, thymeleaf, validation) |
| Build | Gradle 9.8.1 (Kotlin DSL) with wrapper, checked against its published checksum. Running Gradle needs JDK 17 or later; the project builds for Java 21 |
| Directory | Spring LDAP, paged searches; Spring Security LDAP for password sign-in |
| Persistence | Spring Data JPA + Flyway migrations |
| Database | PostgreSQL |
| Tables | spring-data-jpa-datatables |
| Post-quantum | Bouncy Castle 1.86, to read algorithm identifiers and make the TLS test's key shares (from 0.0.7) |
| UI | Tabler 1.6.1 + Thymeleaf + DataTables 3 + jQuery 4, all served from webjars (no CDN) |
| Observability | Spring Boot Actuator, Micrometer with Prometheus (management port only), ECS JSON logs |
| Container | Red Hat UBI 9 OpenJDK 21 (build) / OpenJDK 21 runtime |
| Tests | JUnit 5, in-memory UnboundID directory, MockMvc |

## Documentation map

| Page | For | Contents |
|---|---|---|
| [Installation](install.md) | Operators | Prerequisites, the release package, the Helm chart, first start |
| [Configuration](configuration.md) | Operators | Every property and environment variable, profiles, example files |
| [Operator guide](operator-guide.md) | Operators | Day-to-day running, jobs, health, backups, upgrades, scaling |
| [Sizing, availability and recovery](availability-and-sizing.md) | Operators | Sizing, high availability, disaster recovery, rolling back |
| [Admin guide](admin-guide.md) | Application administrators | In-app administration: sync, revocation, attributes, audit log, integrations, scheduled reports, projects, notifications, email templates, the post-quantum policy |
| [User guide](user-guide.md) | Everyone | Walkthrough of every screen |
| [Architecture](architecture.md) | Engineers | Components, data model, sync pipeline, changelog connector |
| [Single sign-on and roles](single-sign-on.md) | Operators / security | OIDC and SAML setup, Entra ID, Okta and ADFS, administrator and auditor roles from groups |
| [Post-quantum compliance](post-quantum.md) | Everyone | Post-quantum readiness: the classes, the frameworks and their sources, the page, the exports, the TLS test |
| [Security](security.md) | Security / operators | Authentication, roles, permissions matrix, hardening |
| [FIPS 140-3 and DISA STIG](fips-and-stig.md) | Security / operators | What CertAlert relies on for FIPS 140-3, the license check in FIPS mode, STIG settings |
| [API reference](api-reference.md) | Integrators | The public API: tokens, scopes, OpenAPI document, rate limits, every REST endpoint |
| [Webhooks](webhooks.md) | Integrators | Events, formats, verifying signatures, delivery, where webhooks may go |
| [Exports, saved views and scheduled reports](exports-and-reports.md) | Everyone | The Certificates page's downloads, saved views and e-mailed reports |
| [Accessibility](accessibility.md) | Buyers / accessibility reviewers | What is checked, and the conformance documents' status |
| [Troubleshooting](troubleshooting.md) | Operators | Symptoms, causes and fixes |
