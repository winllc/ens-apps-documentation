# Architecture

CertAlert is a single Spring Boot application (Java 21) that indexes an LDAP directory's
certificates into a relational database and serves a server-rendered UI and a JSON API over it.

## Source layout

```text
src/main/java/com/winllc/certalert/
├── alert/          AlertNotifier SPI, AlertDispatcher, log / email / notification channels
├── api/            API tokens, scopes and the filter chain for bearer tokens, the OpenAPI document
├── audit/          the ens-audit/1 trail: store, outputs (stdout, file, Splunk, syslog), pull API, audit page
├── cluster/        job locks in the database (ShedLock) and jobs started by hand (job_run)
├── config/         properties classes, clock, DataTables repository factory, email templates
├── demo/           the read-only demo mode
├── domain/         JPA entities and enums
├── export/         CSV and Excel exports, the PDF writer (from 0.0.8), scheduled reports
├── inventory/      the certificate inventory API, saved views, bulk point-of-contact assignment
├── ldap/           attribute mapping, paged streaming directory client, changelog client
├── license/        the ENS license check and the license screen's wiring
├── mailtemplate/   the email templates: where each comes from, the browser editor's history,
│                   and the sandbox they are rendered in (from 0.0.7)
├── net/            address ranges matched within their own family; from 0.0.9 the outbound
│                   address policy every outbound connection shares
├── observability/  ens_* Prometheus metrics, management-port endpoints
├── pqc/            post-quantum readiness (from 0.0.7): the standards file, the classifier, the
│                   policy, the report and exports, and (tls/) the post-quantum TLS test
├── repository/     Spring Data / DataTables repositories and filter specifications
├── revocation/     CRL store, OCSP/CRL checker, issuer certificates, fetch policy, revocation at sign-in
├── scheduling/     DirectoryJobScheduler (all cron jobs, on a shared pool of scheduler threads)
├── security/       X.509 (servlet and header mode) and LDAP-bind authentication, single sign-on
│                   (sso/: OIDC and SAML), consent banner, session limits, security headers, roles
│                   and groups, the auditor's read-only filter, ServerAccessPolicy
├── service/        parsing, status evaluation, sync, notifications, mail outbox, probe, projects…
├── session/        sessions in the database (Spring Session JDBC), attribute allow-list, expiry sweep
├── web/            page controllers, REST API, DataTables endpoints, error handling
└── webhook/        webhook endpoints, the delivery outbox, address guard, signing and secret encryption
src/main/java/db/migration/   Java migrations V42, V43, V46 and V49 (from 0.0.8), which build
                              indexes CONCURRENTLY on PostgreSQL
src/main/resources/
├── db/migration/   Flyway migrations V1–V32, V37, V39–V41, V44, V45, V47 and V48
├── pqc/            standards.yml: the post-quantum frameworks, algorithms, OIDs and TLS codepoints
├── static/         css, js (table wiring), img (logo, favicons)
├── templates/      Thymeleaf pages, email templates, layout fragments, icon sprite
└── dev-directory.ldif   sample directory used by the developers' tests (from 0.0.9 left out
                         of the jar and the image, with application-dev.yml)
```

## Component view

```mermaid
flowchart TB
    subgraph Web
        VC[ViewController<br/>pages]
        API[REST controllers<br/>/api/v1/**]
        DT[DirectoryDataTablesController<br/>/api/v1/datatables/**]
        GEH[GlobalExceptionHandler<br/>RFC 7807 / error pages]
    end
    subgraph Security
        SC[SecurityConfig]
        X5[X509DirectoryUserDetailsService]
        LB[LDAP BindAuthenticator]
        SAP[ServerAccessPolicy]
    end
    subgraph Jobs
        SCH[DirectoryJobScheduler]
        CLC[ChangelogConnector]
    end
    subgraph Services
        DSS[DirectorySyncService]
        DPS[DirectoryPersistenceService]
        CP[CertificateParser]
        CSE[CertificateStatusEvaluator]
        CRS[CertificateRefreshService]
        RS[RevocationService]
        NS[NotificationService]
        PRB[ServerProbeService]
        CCS[CertificateCleanupService]
        DPR[DirectoryPruneService]
        AS[AuditService]
    end
    subgraph Alerts
        AD[AlertDispatcher]
        LOG[LoggingAlertNotifier]
        EM[EmailAlertNotifier]
        NAN[NotificationAlertNotifier]
    end
    SCH --> DSS & CRS & RS & NS & CCS & DPR
    CLC --> DSS
    API --> DSS & RS & NS & PRB & CCS & DPR
    DSS --> DPS --> CP & CSE
    DPS --> AD
    CRS --> AD
    AD --> LOG & EM & NAN
    NAN --> NS
    DPS & NS & PRB & CCS & DPR --> AS
```

## The sync pipeline

```text
DirectoryJobScheduler  (crons on eight shared threads, each guarded against overlap by a database lock)
        |
DirectorySyncService        streams LDAP pages, outside any transaction
        |
DirectoryPersistenceService one transaction per batch of entries
        |-- CertificateParser           DER -> cached detail + SHA-256 identity
        |-- CertificateStatusEvaluator  expiry -> status + severity
        `-- AlertDispatcher --> AlertNotifier beans (log, email, notifications)
```

```mermaid
sequenceDiagram
    participant S as Scheduler / API
    participant Sync as DirectorySyncService
    participant L as LDAP
    participant P as DirectoryPersistenceService
    participant DB as Database
    participant A as AlertDispatcher
    S->>Sync: syncUsers() / syncServers()
    loop each page (page-size, default 500)
        Sync->>L: paged search (search-base, search-filter)
        L-->>Sync: entries
        loop each batch (batch-size, default 200)
            Sync->>P: persist batch
            P->>DB: load existing rows (one query)
            P->>P: parse certs, reconcile by SHA-256
            P->>DB: flush inserts/updates, clear context
            P->>A: transitions into EXPIRING_SOON / EXPIRED
        end
    end
    Sync->>DB: record sync_run
```

Design points, all for directories of 100,000+ entries:

| Concern | Handling |
|---|---|
| Directory size limits | Paged searches; an unpaged search silently truncates at the server's limit. From 0.0.4 a search the server still cuts short (some count the limit across all pages) fails the sweep rather than ending early, unless `count-limit` set the limit on purpose |
| Memory | Entries are streamed a page at a time and never collected |
| Round trips | Batches: one query to load what is held, one flush |
| Insert batching | Sequence-generated ids (identity columns would defeat JDBC batching) |
| Session growth | Persistence context cleared after every batch |
| Failure isolation | From 0.0.4 a failed batch is written again one entry per transaction, so only the entry that cannot be written is skipped; it is named in the log and the run counts it. Values are cut to their column lengths, and a batch keeps the first of a repeated DN. Earlier releases skipped the whole batch |
| Scheduling | From 0.0.4 every scheduled job, the mail and webhook outboxes, the audit flush and the session sweep share `spring.task.scheduling.pool.size` threads (`CERT_ALERT_SCHEDULER_THREADS`, 8), so a long sweep does not hold up the rest. Jobs started by hand report progress from a thread of their own |

**Reconciliation** matches certificates by the SHA-256 fingerprint of their DER: already-cached
certificates are left alone, ones no longer published are dropped, new ones are parsed and stored.
Re-syncing an unchanged directory writes nothing.

**Alerting fires on transitions, not on discovery.** A certificate seen for the first time is not
an alert, so the first sync of a large directory does not flood anyone. A cached certificate
moving into `EXPIRING_SOON` or `EXPIRED` (noticed by a sweep, the changelog or the hourly refresh)
is. From 0.0.4:

- a certificate its entry has already replaced (a newer certificate with the same subject and
  use) raises no alert when it lapses; the status change is still recorded in the entry's history;
- the hourly refresh **escalates**: each cached certificate keeps the severity of the last alert
  raised about it (`last_alert_severity`), and one alerted on as a `WARNING` is alerted on once
  more, as `CRITICAL`, when it is still `EXPIRING_SOON` and inside `critical-threshold-days`. A
  certificate first found already inside the threshold is not alerted on.

**Pruning** works on how long an entry has gone unseen, not on a diff of one sweep's results. From
0.0.4 each kind of entry is pruned only when a sweep of that kind has completed with no errors
since the newest of the unseen entries was last seen, and only when they are at most
`prune.max-share` (10%) of that kind.

## Status roll-up

Each entry carries `certificate_count`, `certificate_status`, `earliest_expiry` and
`latest_expiry`, refreshed on every sync, so the tables filter on indexed columns.

- Expired certificates are passed over while the entry still holds one that has not expired.
- **People**: the *worst* of the remaining certificates (both halves of the signing/encryption pair
  must work).
- **Servers**: the *best* remaining certificate (healthiest state, then longest-lived), and both
  expiry dates come from it.
- When all have expired, all count again, so the entry reads `EXPIRED`.

## Credentials

Key usage determines a certificate's **use**: Signing (`digitalSignature`, `nonRepudiation`),
Encryption (`keyEncipherment`, `dataEncipherment`, `keyAgreement`), Signing and encryption (both),
Other (`keyCertSign`, `cRLSign`) or Unspecified (no extension). An entry's *current credentials*
are the newest unexpired certificate of each use. Two certificates form one credential when they
share a subject, one signs and one encrypts, and they were issued within
`cert-alert.credentials.pair-window` (7 days) of each other.

## The changelog connector

```mermaid
stateDiagram-v2
    [*] --> NoCursor
    NoCursor --> FullSweep: full-sync-on-first-run
    FullSweep --> Following: write cursor
    NoCursor --> Following: full-sync-on-first-run=false
    Following --> Following: poll batch, re-read each target DN, advance cursor
    Following --> FullSweep: gap detected (full-sync-on-gap)
    Following --> Backoff: directory error
    Backoff --> Following: retry (≤ max-backoff)
```

| Change type | Action |
|---|---|
| `add`, `modify` | Re-read the entry and upsert it |
| `delete` | Remove from the cache |
| `modrdn` | Remove the old name, read the new one |
| other | Counted and skipped |

A changed DN is applied only if it matches the sweep's **search filter** and lies under the
sweep's **search base** (resolved under `spring.ldap.base`); otherwise it is ignored (and removed
if previously cached). The position lives in `changelog_cursor` and advances one change at a time.

From 0.0.8 a poll reads a bounded window of change numbers, re-reads by number any the window
missed, and caches an entry under the name a sweep gives it (`spring.ldap.base` as configured, then
the directory's own spelling), so a changelog that keeps a client's `UID=Alice, OU=People` no
longer caches the same person twice. The full sweeps it starts take the sweep locks. From 0.0.9 a
gap's or a reset's sweep runs before the position moves; a position past the directory's
`lastChangeNumber` is treated as a reset; and every row it deletes is recorded as `entry.removed`.
From 0.0.9 entries are read and written by `LdapName`, so a DN holding `/` or `\` (which JNDI reads
as a composite-name separator and an escape) is found, and a modrdn's new DN keeps multi-valued
RDNs whole.

## Notifications vs alert channels

```mermaid
flowchart LR
    T[Status transition<br/>sweep / changelog / refresh] --> AD[AlertDispatcher]
    AD --> LOG[Log channel<br/>operators]
    AD --> EM[Email channel<br/>fixed operator list]
    AD --> NAN[Notification channel]
    NAN --> PN[Per-person notification<br/>CERTIFICATE_STATUS]
    CRON[Daily round-up cron] --> NS[NotificationService.digest]
    NS --> DIG[One EXPIRY_DIGEST per person]
    NS --> MAIL[Round-up email, one per address<br/>expiring-user / expiring-server]
    REV[Revocation job] --> RV[CERTIFICATE_REVOKED notification]
```

Recipients are resolved from ownership: a person's own certificates go to them; a server's go to
its `serverPOC` values resolved to people (including group addresses), contacts added here, and
administrators of projects containing it. Unclaimed addresses still receive email. From 0.0.4 the
round-up's mail is folded by lower-cased address (one message per address and kind, each
credential once) and sent most urgent first, up to `email.max-per-run`.

From 0.0.8 every notification (the per-person alerts, the round-up, revocations) is first held to
the **allowed base DNs** (`allowed_base_dn`): only an entry whose DN is one of them, or under one,
compared a component at a time, has anybody told about it, and nobody is told anything while the
list is empty. The alert channels, the log and webhooks are not filtered. From 0.0.8 alerts are
delivered after the page that raised them commits, each channel in a transaction of its own; from
0.0.9 on a small bounded pool of threads (the caller delivers itself when it is full), carrying
the raiser's identity for the audit trail, so the committed page's connection is not held while a
channel opens another.

### Adding an alert channel

Implement `AlertNotifier` as a Spring bean; `AlertDispatcher` picks up every implementation and
isolates failures so one broken channel cannot stop the others. Each delivery (or failure) is
audited with the channel name.

```java
@Component
class SlackAlertNotifier implements AlertNotifier {
    @Override
    public void send(CertificateAlert alert) {
        // POST alert.summary() to a webhook
    }
}
```

## Data model

```mermaid
erDiagram
    DIRECTORY_USER ||--o{ CACHED_CERTIFICATE : publishes
    DIRECTORY_SERVER ||--o{ CACHED_CERTIFICATE : publishes
    DIRECTORY_USER ||--o{ DIRECTORY_USER_IDENTIFIER : "known as"
    DIRECTORY_USER ||--o{ DIRECTORY_USER_EMAIL : "additional addresses"
    DIRECTORY_USER ||--o{ USER_EMAIL_ALIAS : "addresses added here"
    DIRECTORY_SERVER ||--o{ DIRECTORY_SERVER_POC : "serverPOC values"
    DIRECTORY_SERVER ||--o{ SERVER_CONTACT : "contacts added here"
    SERVER_CONTACT }o--o| DIRECTORY_USER : "linked person"
    PROJECT ||--o{ PROJECT_USER : members
    PROJECT ||--o{ PROJECT_SERVER : servers
    PROJECT ||--o{ PROJECT_ADMIN : administrators
    PROJECT_USER }o--|| DIRECTORY_USER : ""
    PROJECT_SERVER }o--|| DIRECTORY_SERVER : ""
    PROJECT_ADMIN }o--|| DIRECTORY_USER : ""
    SERVER_ATTRIBUTE_DEFINITION ||--o{ SERVER_ATTRIBUTE_OPTION : choices
```

| Table | Purpose |
|---|---|
| `directory_user` | Cached IC Person: names, five addresses, organization, IC attributes, roll-up columns |
| `directory_user_identifier` | Every lower-cased value a `serverPOC` could name a person by (the join key) |
| `directory_user_email` | Addresses from `additional-email-attributes` |
| `directory_server` | Cached IC Non-Person Entity and its roll-up |
| `directory_server_poc` | The directory's `serverPOC` values (replaced by every sweep) |
| `cached_certificate` | Parsed certificate detail: subject, issuer, serial, validity, key and signature algorithms, hash, SANs, SHA-256 fingerprint, key usage, risk flags, revocation status and endpoints. From 0.0.4 also when it was first found revoked (`revocation_found_at`), the severity of the last expiry alert (`last_alert_severity`) and when the clean-up last failed to remove it (`cleanup_attempted_at`). From 0.0.7 the key's and signature's OIDs (`key_algorithm_oid`, `signature_algorithm_oid`) and the post-quantum classification: `pqc_readiness`, `pqc_key`, `pqc_signature`, `pqc_reason`, `pqc_migrate_by`, `pqc_milestone`, `pqc_policy` (what it was classified under) and `pqc_classified_at`. Exactly one owner (check constraint). From 0.0.9 a row is written only where something changed, so a sweep of an unchanged directory writes none and cannot put back a column another job committed meanwhile; `cached_at` is when the status last changed. Values chosen by the certificate's publisher (subject, issuer, serial, algorithm names) are clipped to their columns |
| `server_contact` | Contacts added in CertAlert (person or address); survive sweeps |
| `user_email_alias` | Addresses added to a person (`PERSONAL` or `GROUP`) |
| `project`, `project_user`, `project_server`, `project_admin` | Projects. From 0.0.9 (`V47`) `project.name_key`, the lower-cased name under a unique constraint, and a membership is added or removed one row at a time rather than through the project's collections |
| `notification`, `notification_setting` | Notifications (recipient held as a user id and/or address, not a foreign key) and the round-up lead-days override |
| `allowed_base_dn` | From 0.0.8 (`V44`): the base DNs notifications are sent about, as typed and in one canonical spelling (`normalised_dn`, unique), with who added each and when |
| `audit_event` | Audit trail, in the `ens-audit/1` format since `V18`; subject is deliberately **not** a foreign key so records outlive entries |
| `audit_chain_head`, `audit_delivery`, `audit_api_token` | The chain's newest sequence number and hash (locked while an event is added) and, from 0.0.4, the sequence number and hash of the last event retention pruned; each audit output's delivery position; and the pull API's tokens |
| `outbound_email` | The email outbox: messages waiting to be sent, and what became of recent ones |
| `server_attribute_definition`, `server_attribute_option` | Editable-attribute definitions (values live only in the directory; the old `server_attribute_value` table was dropped in `V11`). From 0.0.9 (`V47`) `name_key` and `ldap_attribute_key`, lower-cased under unique constraints |
| `changelog_cursor` | Changelog position and counters |
| `sync_run` | Job run log |
| `shedlock`, `job_run` | Job locks across replicas, and jobs started by hand |
| `spring_session`, `spring_session_attributes` | Sessions in the database |
| `saml_authn_request` | SAML sign-in requests waiting for their answer |
| `ens_license_*` | The license, installation id and revisions, and from 0.0.4 the latest time the installation has seen |
| `api_token` | API tokens (SHA-256 of the token, scopes, expiry, creator) |
| `webhook_endpoint`, `webhook_delivery` | Webhooks (URL and signing secret, AES-GCM encrypted when a key is set) and their delivery outbox and log |
| `saved_view`, `scheduled_report` | Saved views of the Certificates page, and scheduled e-mailed reports |
| `pqc_policy_setting` | From 0.0.7: the post-quantum framework an administrator chose and any milestone dates moved; one row, none while the configured framework stands |
| `pqc_endpoint_test` | From 0.0.7: post-quantum TLS test results, the last 50 per server (deleted with the server). From 0.0.9 (`V48`) `checks` holds up to 100,000 characters |
| `pqc_snapshot` | From 0.0.7: the daily count per post-quantum class, for the Post-quantum page's trend |
| `email_template_version` | From 0.0.7: every save, revert and reset of an email template made in the browser, numbered per template (a reset holds no text); the newest is what is in force |

The schema is created and evolved by Flyway (`V1__create_directory_tables` …
`V49__Index_certificate_walks`; the list is in the
[Operator guide](operator-guide.md#upgrades)); Hibernate only validates it. From 0.0.8 a migration
that indexes a large table is a Java migration that builds the index `CONCURRENTLY` on PostgreSQL,
outside a transaction, with Flyway's lock held for the session
(`spring.flyway.postgresql.transactional-lock: false`). `V18` moved the
audit trail to the `ens-audit/1` format and added `audit_chain_head`, `audit_delivery` and
`audit_api_token`; `V19` added the email outbox, `outbound_email`; `V20` rewrote the check on
`server_attribute_definition.type` so the embedded H2 database keeps enforcing it.

## Front end

Server-rendered Thymeleaf pages on the Tabler 1.6.1 admin template. Tables are DataTables 3
driven by `POST /api/v1/datatables/*`, mapped to JPA queries by spring-data-jpa-datatables; the
app's own filters ride along as query parameters and become an additional JPA `Specification`.
DataTables 3 makes its requests without jQuery, so the tables send the CSRF header with their own
requests (`static/js/directory-table.js`). All assets (Tabler, Bootstrap, DataTables, jQuery 4, a
sprite of the icons used) are served from the jar via webjars, so the UI works on networks with no
CDN access. No page has an inline script, which the Content-Security-Policy requires. The Metrics
chart is inline SVG.

From 0.0.8 the assets are served on a filter chain that never reads the session. From 0.0.9 pages
link scripts, stylesheets and libraries at addresses that name their content
(`/js/sync-<md5>.js`, `/webjars/jquery/4.0.0/jquery.min.js`), which the browser keeps for a year
(`Cache-Control: max-age=31536000, public, immutable`); images, the favicon and plain addresses are
still `no-cache` with an ETag, now weak (`W/"..."`). CSS and JavaScript are gzipped
(`server.compression.enabled`). DataTables, in its minified build, loads only on the pages with a
table. Every address a script builds goes through `CertAlert.url()`, from the `cert-alert-base`
meta tag, so the scripts work under a servlet context path (`server.servlet.context-path`). A
context path is not yet a supported deployment: the Helm chart's probes and ingress have not been
checked under one. A column without a render function
is escaped, so a directory value is always text.

## Error handling

`GlobalExceptionHandler` turns exceptions into RFC 7807 problem details under `/api` and
`/actuator`, and into `error.html` / `not-found.html` pages elsewhere. Messages are chosen by
status (`server.error.include-message: never`), so stack traces and exception text are never
shown.
