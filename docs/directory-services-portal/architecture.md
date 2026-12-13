# Architecture

## Components

```mermaid
flowchart TB
    subgraph Browser
        UI["React 19 single-page app<br/>React Router · TanStack Query<br/>shared/ validation + DN helpers"]
    end
    subgraph web["web container (nginx, UBI 9, uid 1001)"]
        NG["Static files /usr/share/nginx/html<br/>SPA fallback to index.html<br/>/api/ reverse proxy"]
    end
    subgraph api["api container (Spring Boot 4, Java 21, uid 185)"]
        SEC["Spring Security<br/>session · CSRF header filter · ROLE_ADMIN"]
        CTRL["REST controllers /api/**"]
        SVC["Services<br/>Auth · X509Auth · Entry · Permission · FormValidator<br/>Schema · DirectoryOptions"]
        MET["Metrics engine<br/>Analysis service"]
        JOBS["JobService<br/>metrics pool · analysis pool"]
        STORE["ConfigStore<br/>AnalysisResultStore · AuditLog"]
        DIRS["Directories<br/>one gateway per LDAP directory"]
        LDAPGW["LdapDirectory gateway<br/>UnboundID connection pool<br/>failover or round-robin server set"]
        EMB["EmbeddedDirectory<br/>(memory mode only)"]
    end
    LDAP[("LDAP servers<br/>(one or more directories,<br/>each with replicas)")]
    FS[("DATA_DIR")]

    UI -->|"same origin, DSP_SESSION cookie,<br/>X-DSP-Request: 1"| NG
    NG -->|"API_URL"| SEC --> CTRL --> SVC
    CTRL --> MET --> JOBS
    SVC --> DIRS
    MET --> DIRS
    DIRS --> LDAPGW
    SVC --> STORE
    MET --> STORE
    STORE --> FS
    LDAPGW -->|"ldap:// ldaps:// StartTLS"| LDAP
    LDAPGW -.->|loopback| EMB
```

| Component | Responsibility | Source |
|---|---|---|
| Web client | Pages for directories, entries, profile, metrics and admin. Client-side validation mirrors the server; from v0.0.14 a shared fixture of patterns and values is run by both sides' tests, so they judge alike. From v0.0.14 the administration and metrics pages are separate files fetched when first opened, and the libraries one `vendor` file that changes only when they are upgraded | `web/src`, `shared/src` |
| nginx | Serves the build, falls back to `index.html` for client routes, proxies `/api/`, and sets `X-Forwarded-*`, `X-DSP-Proxy-Secret` and (mTLS) `X-SSL-Client-Cert` | `web/nginx` |
| Security | Session-based authentication, custom CSRF header filter, admin role on `/api/admin/**`, JSON 401/403 errors | `config/SecurityConfig`, `config/RequestHeaderCsrfFilter` |
| Auth | Finds the user with the service account, verifies the password with an LDAP bind, resolves groups and admin status, throttles failures; from v0.0.14 limits sign-in attempts per client address, and makes an unknown user name cost the same directory work as a wrong password | `service/AuthService`, `service/LoginThrottle`, `service/SignInLimiter` |
| X.509 auth | Extracts the certificate (servlet, or a header from the authenticated proxy), validates it, and maps it to one user | `x509/*` |
| Entries | List, search, sort, page, CRUD, rename (made last, after an update's other changes), namespace enforcement for reads and, from v0.0.9, for what a write would leave behind, self-service. From v0.0.14: sorting and paging by the directory (server-side sort and virtual list view) or by the portal over up to `LIST_SORT_MAX_ENTRIES` matches, kept 60 s per user and search; entry versions and checks of what a save was computed from (`If-Match`, `expected`, the RFC 4528 assertion control) | `service/EntryService`, `service/EntryListCache`, `service/FormValidator` |
| Group access | Looking groups up, requests and decisions, owners managing members and owners, open groups, membership end dates, and the two scheduled jobs that close expired requests and remove members after their end date (v0.0.11); owners of organizational units creating and deleting groups (v0.0.12); governed mode and its console client (v0.0.13), with the job that follows governed requests (v0.0.14) | `groups/GroupService`, `groups/AccessRequests`, `groups/MembershipExpiries`, `groups/GroupAccessJobs`, `groups/GovernanceClient` |
| Entry expiry (v0.0.13) | The daily notices to sponsors (mail, webhook, audit) and sponsors' renewals | `expiry/EntryExpiryService`, `expiry/SponsorController`, `service/Mailer` |
| Permissions | Effective access per definition | `service/PermissionService` |
| Schema | Pull `subschemaSubentry`, parse imports, merge custom definitions, lint forms | `schema/*`, `ldap/SchemaMapper` |
| Metrics | Widget evaluation, paged scans shared between charts that read the same directory, transforms, caching, overviews. From v0.0.14 user regular expressions are checked before they run (`util/RegexCheck`) and run with a time budget; identical charts, and the same chart asked for at once, are computed once; the cache is keyed on the configuration's changes too | `metrics/*`, `service/DataSources`, `util/SafeRegex` |
| Analysis | Comparisons and quality checks, findings paging, stored latest results | `analysis/*` |
| Jobs | Background execution, progress, cancellation, deduplication, retention; with the shared database a heartbeat per unfinished job, so that the jobs of an instance that stopped are failed (v0.0.9). From v0.0.14: a time limit for metrics jobs, a per-user queue that keeps one user to half of the metrics threads, removal of a cancelled queued job, a bounded analysis queue, and no database call under the job service's lock | `jobs/*` |
| Config store | Single JSON document with atomic writes (from v0.0.14 forced to disk, with the previous version kept as `portal-config.json.bak`); with a shared database, a versioned document in `dsp_document`. From v0.0.14 an older release keeps the fields of a newer one when it writes, and refuses to change a configuration in a newer format | `store/ConfigStore`, `store/DemoConfigSeeder`, `cluster/UnknownFields`, `util/DurableFiles` |
| Audit | The `ens-audit/1` store (hash-chained monthly JSON Lines files with a single synchronized writer, or `dsp_audit_event` with a shared database), the `ens.audit` logger, delivery to Splunk HEC and syslog, retention, and searches over the files. From v0.0.14 file-mode writes share their syncs to disk (an event is acknowledged once synced); stdout and `ENS_AUDIT_FILE` are written on their own thread from a queue of 10,000 lines; a job's events carry the origin of the request that started it | `audit/*` |
| LDAP gateway | Pooled service-account connections (UnboundID SDK), TLS options, timeouts. Server certificates are checked with the JVM's default trust manager, which honours `javax.net.ssl.trustStore` (v0.0.10). A failed attempt to connect is remembered for 5 seconds, during which calls fail at once (v0.0.9). Ranged attribute values (Active Directory's `member;range=`) are read to the end (v0.0.9). v0.0.6: several servers per directory (`FailoverServerSet` in order, or `RoundRobinServerSet`), and the server in use. From v0.0.14: the pool never grows past `LDAP_POOL_SIZE` (callers wait up to `LDAP_TIMEOUT_MS`), long reads use at most all but two connections, connections are health-checked every minute and replaced after 10 minutes; DNs are read in batches (one search per parent and 100 DNs); reachability for the probes is checked in parallel | `ldap/LdapDirectory`, `ldap/DirectoryReachability` |
| Directories (v0.0.6) | The configured LDAP directories (`PORTAL_DIRECTORIES_*`, or one, `default`, from `LDAP_*`), each with its settings and gateway; which the license enables (`multi-directory`; the first always); the directory of a definition or a user. Startup validation | `ldap/Directories`, `config/DirectoryConfig`, `config/DirectoryProperties` |
| Shared database | Only with `DSP_DATABASE_URL`: the connection pool (Flyway migrations; from v0.0.14 each connection with a statement timeout and TCP keepalives), Spring Session JDBC with an allow-list for session attributes, cluster locks (ShedLock on `dsp_shedlock`), the versioned shared documents (from v0.0.14 read from a copy in memory, checked for other instances' changes at most every `DSP_CONFIG_REFRESH`), and the election of the one instance that runs the audit forwarders | `cluster/*`, `audit/JdbcAuditStore` |
| Embedded directory | UnboundID in-memory server on a loopback port with demo schema and data | `ldap/EmbeddedDirectory`, `resources/demo/*` |

## Request flow: editing an entry

```mermaid
sequenceDiagram
    participant B as Browser
    participant N as nginx (web)
    participant A as API
    participant L as LDAP server
    participant F as DATA_DIR

    B->>N: PUT /api/directories/{id}/entry?dn=...<br/>Cookie DSP_SESSION, X-DSP-Request: 1
    N->>A: proxy (X-Forwarded-For = client address)
    A->>A: CSRF header check, session → SessionUser
    A->>A: effective access ≥ write? definition not read-only?
    A->>L: read current entry (service account)
    A->>A: DN inside namespace (base DN, scope, filter)?
    A->>A: FormValidator: writable fields, required, formats, options
    A->>A: would the entry still match the definition's filter? (400 if not)
    A->>L: modify (only changed attributes)
    A->>L: modDN last, if the naming value changed
    A->>F: append audit event (before/after), fsync
    A-->>B: 200 updated entry
```

If the directory refuses the rename after the other changes were made (v0.0.9), the audit event
records what was done (success, with `details.partial`), the `entry.changed` webhook is sent for
it, and the answer carries `"code": "partially_saved"` and the entry's current DN.

From v0.0.14 the save also carries what it was computed from: the web form sends, for each field
it changes, the values it opened with (`expected`), and an API client may send the entry's version
(`If-Match`). A field changed since by someone else refuses the save with 412 before anything is
written. Where the directory's root DSE lists the assertion control (RFC 4528, `1.3.6.1.1.12`), the
modify carries the definition's filter and the values it was computed from, so a change made
between the read and the write is refused by the directory (409 `CHANGED`) rather than overwritten.

## Several directories (v0.0.6)

```mermaid
flowchart LR
    U["SessionUser<br/>(directory, DN)"] -->|signs in to| D1
    DEF1["Definition A<br/>directory: corp"] --> D1[(corp<br/>dc1, dc2)]
    DEF2["Definition B<br/>directory: lab"] --> D2[(lab<br/>ldap1)]
    G["Grant on B<br/>subject alice @ corp"] -.matches only corp users.-> U
```

- Every **definition** names one directory; every operation through it (entries, search,
  drop-downs, import and export, metrics, analyses, webhooks, the integration API) uses that
  directory's gateway, and its server schema (cached per directory, merged with the shared custom
  schema).
- A **user** is (directory, DN). Grants name their subject's directory, so a grant matches only
  users and groups of that directory. Administrators come from each directory's own lists. Jobs,
  the session limit and throttles key on the qualified user.
- **Configuration** version 2 stores `directory` on definitions and grants; version 1 is upgraded
  at the first start (everything to `default`, which also stands for the first directory).
- **Licensing**: without `multi-directory` only the first directory is enabled. Its users sign in,
  and the others' definitions answer `feature_not_licensed`.

## Sign-in

1. `POST /api/auth/login` with username and password (v0.0.6: and, with several directories,
   the `directory` chosen on the login page; none means the first).
2. The API checks (from v0.0.14) the per-address sign-in limit (`LOGIN_RATE_LIMIT_PER_MINUTE`),
   that the consent banner, if enabled, has been acknowledged, then the throttle
   (`LOGIN_MAX_FAILURES` per client address and username in `LOGIN_LOCKOUT_WINDOW`) and the
   username's characters.
3. The API searches `LDAP_USER_SEARCH_BASE` with `LDAP_USER_FILTER` as the service account. Exactly
   one entry must match.
4. The API binds as that DN with the password (empty passwords are rejected beforehand). From
   v0.0.14, when no entry matches, it binds with the password to a DN no entry has, so an unknown
   name costs the same directory work as a wrong password and the answer's timing doesn't tell
   which names exist.
5. The API reads `cn`, `displayName`, `mail`, the username attribute and `memberOf`, and runs
   `LDAP_GROUP_FILTER` under `LDAP_GROUP_SEARCH_BASE`.
6. The API sets the admin flag from `ADMIN_USERS` / `ADMIN_GROUPS` (with several directories, the
   chosen directory's lists).
7. The API rotates the session ID and stores the `SessionUser` in the HTTP session. From v0.0.14 it
   ends the old session and starts a new one instead, carrying over only the consent banner's
   acknowledgement.

Certificate sign-in (`POST /api/auth/x509`, or automatically through `GET /api/auth/me`) replaces
steps 1–4 with certificate validation and mapping. See [Security](security.md#x509-client-certificates).
Single sign-on replaces them with the identity provider's answer, mapped to exactly one entry by
`SSO_*_USER_FILTER`; see [Single sign-on](single-sign-on.md). With several directories, certificate
sign-in and single sign-on search every enabled directory that takes them (`X509`, `SSO`) in
configured order: the first directory with a match wins (and must hold exactly one), and later
directories that also match are logged and recorded in `details.alsoMatched`.

A call to the integration API (`/api/v1`) does not sign in: the API token is checked on every call,
and the call runs as the token's creator, with their rights read again from the directory. See
[API reference → API tokens](api-reference.md#api-tokens).

## Persistence

| Data | Store | With a shared database (`DSP_DATABASE_URL`) | Lifetime |
|---|---|---|---|
| Directory entries | LDAP server | LDAP server | Permanent (the embedded demo server is in memory only) |
| Forms, definitions, grants, custom schema, schema cache (per directory), dashboards, analyses | `DATA_DIR/portal-config.json` | `dsp_document`, a versioned document | Permanent |
| Latest analysis results | `DATA_DIR/analysis-results/<id>.json` | `dsp_document` | Until the next run |
| Audit events | `AUDIT_DIR` or `DATA_DIR/audit/audit-YYYY-MM.jsonl` | `dsp_audit_event`, the same hash chain | Append-only; kept until `ENS_AUDIT_RETENTION_DAYS` removes them (default: never) |
| How far audit retention has deleted (v0.0.9) | `audit-pruned`, next to the monthly files | The `dsp_document` row `audit/pruned`, written in the transaction that deletes | Permanent; verification anchors on it |
| License and installation id, and from v0.0.9 the latest time seen | `ENS_LICENSE_STATE_DIR` (the license volume; the time in `latest-time-seen`) | `ens_license_*` (the time in a column Flyway V12 adds) | Permanent |
| Sessions | API memory | `spring_session` (Spring Session JDBC) | `ENS_SESSION_IDLE_TIMEOUT` idle, `ENS_SESSION_ABSOLUTE_TIMEOUT` at most, or (without a shared database) until restart |
| Login throttle | API memory | `dsp_login_failure` | `LOGIN_LOCKOUT_WINDOW` (15 minutes) |
| Background tasks and results | API memory | Progress and results in `dsp_job` (from v0.0.14 only tasks in the background, with indexes for the queries each instance runs every 2 seconds, Flyway V16); the task runs on the instance that started it, and is marked failed about 30 seconds after that instance stops (v0.0.9) | `JOBS_RETAIN_MINUTES`, or until restart |
| Metric cache | API memory | Each instance's memory | `METRICS_CACHE_SECONDS`, or (v0.0.14) until the configuration changes |
| Sorted list view order (v0.0.14) | API memory | Each instance's memory | 60 seconds per user and search, at most 100,000 DNs in all |
| Results of the metrics home page, overviews and dashboards (v0.0.11) | The browser's memory | The browser's memory | Until the user clicks **Refresh** or reloads the page |
| Group access requests | `DATA_DIR/group-access-requests.json` | Up to v0.0.13 a shared document in `dsp_document`; from v0.0.14 one row per request in `dsp_access_request` (Flyway V15, which imports and deletes the document) | Open requests until decided, withdrawn or expired; closed ones a year (at most 5,000) |
| Entry expiry settings (v0.0.13) | In the definitions of `portal-config.json` | In the configuration document | Permanent; the end dates themselves are entry attributes in the directory |
| Group membership end dates (v0.0.11) | `DATA_DIR/group-membership-expiries.json` | `dsp_group_membership_expiry` (Flyway V13; the file is imported once) | Until the member is removed, or the date is |
| Directory-search drop-down cache | API memory | Each instance's memory | per field, 30 s by default |
| API tokens (SHA-256 hashes) | `DATA_DIR/api-tokens.json` | The shared database | Until revoked or expired |
| Webhooks (with signing secrets, encrypted with `DSP_SECRETS_KEY` from v0.0.4) and the delivery outbox and log | `DATA_DIR/webhooks.json`, `webhook-deliveries.json` | `dsp_document` and `dsp_webhook_delivery` | `WEBHOOK_LOG_RETENTION` for finished deliveries |
| Single sign-on requests in flight | API memory | `dsp_sso_request` (from v0.0.14 with the client that started each, Flyway V14) | Ten minutes; five from v0.0.14 |
| Per-address limits: failed API tokens, single sign-on starts (v0.0.4) | API memory | `dsp_rate_limit` (Flyway V4); a replica counts in its own memory while the database fails | A minute |

Without a shared database, sessions, tasks and caches live in memory, and the configuration and
audit stores have a single writer, so run **one** API instance. With one, the API creates its
tables itself (Flyway) and several instances can run. See
[High availability](availability-and-sizing.md#high-availability).

## Background jobs

```mermaid
stateDiagram-v2
    [*] --> Queued: submit (≤ JOBS_MAX_ACTIVE_PER_USER)
    Queued --> Running: worker free (metrics or analysis pool)
    Running --> Succeeded
    Running --> Failed
    Running --> Cancelled: POST /api/jobs/{id}/cancel
    Queued --> Cancelled
    Succeeded --> [*]: after JOBS_RETAIN_MINUTES
    Failed --> [*]
    Cancelled --> [*]
```

- Metric requests wait up to `METRICS_WAIT_MILLIS`. A quick result returns `200`; otherwise the
  API returns `202 {"pending": true, "job": {...}}` and the client follows the job.
- Analyses always return `202` with a job.
- Identical requests (same dashboard version, overview or analysis) join the running job instead of
  starting a new one. A recent result is reused for 15 minutes, or for `METRICS_CACHE_SECONDS` if
  that is longer.
- Jobs belong to the user who started them. Other users get `404` for them.
- With the shared database, an instance touches the rows of its unfinished jobs every 2 seconds.
  Unfinished jobs not touched for 30 seconds belong to an instance that stopped: any instance marks
  them failed, and they no longer count as active (v0.0.9). An instance shutting down fails its own
  unfinished jobs first.

## Code layout

This section and the next describe the source code, for engineers reviewing the product. You do
not need the source to install or run the portal: install it from a release, as described in
[Installation](install.md).

| Path | Contents |
|---|---|
| `backend/` | Spring Boot service, package `com.winllc.dsp`: `ldap/`, `schema/`, `service/`, `web/` (controllers, DTOs, validation), `store/`, `x509/`, `sso/` (single sign-on), `groups/` (group access), `integration/` (the `/api/v1` API and its tokens), `webhooks/`, `transfer/` (import and export), `metrics/`, `analysis/`, `jobs/`, `audit/`, `cluster/`, `license/`, `config/` |
| `backend/src/main/resources` | `application.yml`, `application-mtls.yml`, `demo/` (ACME schema LDIF, demo data, demo `portal-config.json`) |
| `shared/` | TypeScript types, DN utilities, validation and schema helpers used by the client |
| `web/` | React client: `src/pages` (user, metrics, admin), `src/components` (including SVG charts), `nginx/` |
| `deploy/openldap/` | Demo OpenLDAP image (`slapd.conf` template, ACME schema, LDIF) |
| `deploy/package/` | Templates for the docker and native deployment packages |
| `scripts/` | Release packaging, and `generate-dev-certs.sh` (also shipped in the Docker package) |

## Testing

Each release is tested before it is published. In the source tree, `npm test` runs the backend JUnit + MockMvc tests against the embedded LDAP server, then the web
Vitest tests. The backend tests cover sign-in and throttling, CSRF, permission enforcement
(including white pages and namespace confinement), CRUD and renames, form validation,
directory-search drop-downs, schema pull/import/export, the audit log, metrics, jobs, analyses,
banners, X.509 parsing, validation and mapping, group access (requests, expiry, end dates, owners)
and, from v0.0.10, LDAPS directories trusted through a trust store given to the JVM. From v0.0.14
a shared fixture of 47 patterns with their values (`shared/fixtures/validation-parity.json`) is run
through the server's validator and the browser's checks alike, and the tests added with the v0.0.14
fixes were also run, where they could be, against the code before them, to show that they catch
the fault.
