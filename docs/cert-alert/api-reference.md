# API reference

Everything under `/api/v1` is both the API CertAlert's own pages use and its **public API** for
other systems. A script or integration calls the same endpoints with an **API token**; a browser
calls them with its session. The SIEM pull API for the audit trail (`/api/audit/events`) is separate
and has tokens of its own (see [Audit logging](../audit-logging.md#the-pull-api)).

## Public API

### The OpenAPI document

Every installation serves an OpenAPI 3.1 document at **`/api/v1/openapi.yaml`**, without signing in
(it describes the product, not your data). It lists every endpoint a token may call and the scope the
server enforces for it; a test in CertAlert's build holds the document to the code. Load it into
your API client or code generator rather than copying paths from this page.

### Calling the API with a token

```bash
curl -H "Authorization: Bearer cat_…" \
  "https://certalert.example.gov/api/v1/certificates?status=EXPIRING_SOON&expiresWithinDays=30&size=500"

curl -H "Authorization: Bearer cat_…" \
  "https://certalert.example.gov/api/v1/summary/expiry?ownerType=SERVER"

# Start a directory sync (needs jobs:run) and poll the run it returns
curl -X POST -H "Authorization: Bearer cat_…" https://certalert.example.gov/api/v1/sync
curl -H "Authorization: Bearer cat_…" https://certalert.example.gov/api/v1/jobs/<id>

# Download the filtered inventory as Excel (a POST, because every export is audited)
curl -X POST -H "Authorization: Bearer cat_…" -o inventory.xlsx \
  "https://certalert.example.gov/api/v1/certificates/export?format=xlsx&status=EXPIRED"
```

The read paths an integration usually wants:

| Method | Path | Scope | What |
|---|---|---|---|
| `GET` | `/api/v1/certificates` | `certificates:read` | Every certificate with its owner, filtered and paged (`?status=EXPIRING_SOON&expiresWithinDays=30&issuer=DigiCert&keyAlgorithm=RSA&keySizeMax=2047&hashAlgorithm=SHA-1&ownerType=SERVER&q=web&page=0&size=100&sort=notAfter,asc`) |
| `GET` | `/api/v1/certificates/{id}` | `certificates:read` | One certificate |
| `POST` | `/api/v1/certificates/export?format=csv\|xlsx` | `certificates:read` | The same, as a file; see [Exports](exports-and-reports.md) |
| `GET` | `/api/v1/summary/expiry` | `certificates:read` | Counts by state, expiring within 7/30/60/90 days, revoked, by owner type; takes the same filters |
| `GET` | `/api/v1/servers`, `/api/v1/servers/{id}` | `certificates:read` | Servers, `?q=&certificateStatus=`; `?pocUserId=` (a person's id: the servers they are point of contact for) or `?pocEmail=` (an address, case aside) |
| `GET` | `/api/v1/people`, `/api/v1/people/{id}` | `people:read` | People, `?q=&certificateStatus=` |
| `GET` | `/api/v1/pqc/summary`, `/api/v1/pqc/entities` | `certificates:read` | Post-quantum readiness, overall and per server, person, project and organization (from 0.0.7; from 0.0.9 the entities a page at a time); see [Post-quantum](#post-quantum) |
| `POST` | `/api/v1/pqc/export/certificates?format=csv\|xlsx` | `certificates:read` | The post-quantum cryptographic inventory, as a file (from 0.0.7) |
| `POST` | `/api/v1/pqc/export/report` | `certificates:read` | The post-quantum report as a PDF (from 0.0.8) |
| `GET` | `/api/v1/jobs`, `/api/v1/jobs/{id}` | `jobs:read` | Job runs |
| `POST` | `/api/v1/sync`, `/api/v1/revocation/check`, `/api/v1/notifications/digest`, ... | `jobs:run` | Start a job: `202` and a run to poll (see [Sync and jobs](#sync-and-jobs)) |

Lists answer `{"content":[...],"page":0,"size":100,"totalElements":…,"totalPages":…}`. `size` is
capped at `cert-alert.api.max-page-size` (500). From 0.0.9 a page whose first row would not fit an
offset, or a malformed parameter or body (a date that is not a date, a negative start), is
answered `400` rather than `500`.

From 0.0.9 each replica writes at most `cert-alert.exports.max-concurrent` (2) downloads at once:
the certificate export and the post-quantum CSV, Excel and PDF files together. One more is
answered **`429 Too Many Requests`** with `Retry-After: 30`, before anything is exported or audited;
a script that starts several side by side waits and retries.

From 0.0.7 `GET /api/v1/certificates` (and its export) also filters by post-quantum readiness, where
risk analysis is licensed: `pqc` (`NON_COMPLIANT`, `VULNERABLE`, `UNKNOWN`, `HYBRID`,
`QUANTUM_SAFE`; repeat it or separate with commas), `pqcKey` (`RSA 2048`, `ML-DSA-65`, exact, case
aside; repeatable) and `pqcDueBy` (an ISO date: due to migrate on or before it). Its rows carry
`pqcReadiness`, `pqcKey`, `pqcSignature`, `pqcMigrateBy` and `pqcReason`, left out where risk
analysis is not licensed or the certificate is not yet classified.

### API tokens

Administrators create (**New API token**) and revoke tokens on **Administration › Integrations**
(`/admin/integrations`); auditors can see the list.

- **Created with** a name, one or more scopes and, optionally, an expiry date. The token (`cat_`
  and 43 characters) is shown **once**, in the response that creates it. CertAlert keeps only its
  SHA-256; the token is never written to a log, the audit trail or the session.
- **Never more than its creator, now.** Each scope needs a role: reads need a signed-in user,
  `jobs:read` an auditor or administrator, the rest an administrator. Only the roles **the
  directory** gives the creator count (`admin-identifiers`, `auditor-identifiers` or a directory
  group in `security.groups`), never an identity provider's groups, so an administrator by IdP
  group alone can create read-only tokens only. On **every use** the creator's entry is read from
  the live directory: an entry that is gone, disabled or locked, or a directory that cannot be read,
  refuses the token (`401`); otherwise the token does no more than the creator's roles allow today.
  A good answer is reused for at most `cert-alert.api.creator-roles-cache-for` (a minute); a refusal
  never is. From 0.0.4 a directory that cannot be read is asked again after 10 seconds rather than
  on every request, with one read per entry at a time and no database connection held while it
  waits. The creator's next sign-in narrows their tokens too, never widens them: from 0.0.4 to
  the roles the live directory gives them then, and never because that sign-in could not read
  their groups.
- **Disabled or locked** means `nsAccountLock: true`; Active Directory's ACCOUNTDISABLE flag in
  `userAccountControl`; or a lockout (AD `msDS-User-Account-Control-Computed` or `lockoutTime`,
  password-policy `pwdAccountLockedTime`, 389 `accountUnlockTime`). Lockouts **fail closed**: a lockout
  counts as lapsed only where a known, non-zero lockout length shows it has. Where the length cannot
  be found (for example OpenLDAP with `olcPPolicyDefault` and no `pwdPolicySubentry`), the account is
  locked unless `cert-alert.ldap.lockout.assumed-duration` is set to the real lockout length.
- **The service account must be able to read** people's entries and the lock attributes
  (`nsAccountLock`, `userAccountControl`, `msDS-User-Account-Control-Computed`, `lockoutTime`,
  `pwdAccountLockedTime`, `pwdPolicySubentry`, `accountUnlockTime`, and `memberOf` where groups grant
  roles) and the lockout policy (`pwdLockoutDuration`, AD's domain `lockoutDuration`). A refused read
  refuses the token.
- **A year at most.** `cert-alert.api.max-lifetime` (`365d`) is the expiry of a token created without
  one, the most that may be asked for, and the age at which any token stops working; `0` removes it.
- **Refused** (`401`, `WWW-Authenticate: Bearer error="invalid_token"`) when unknown, revoked, past
  its expiry, out-ranked, or when `cert-alert.api.tokens-enabled` is `false`. From 0.0.9 the token
  list gives each token's `state` by the same tests: `revoked`; `expired` (past its own expiry, or
  older than `max-lifetime`); `out-ranked` (its creator's roles, as their sign-ins have narrowed
  them, allow none of its scopes); otherwise `active`. The live directory is read only when a
  token is used.
- **Out of scope** (`403`, `error="insufficient_scope"`) for an endpoint its scopes do not cover. No
  token, whatever its scopes, can create or revoke tokens, configure webhooks, read a person's
  notifications or use the DataTables endpoints: those stay with people.
- **Rate-limited** per token, **per replica**: `cert-alert.api.requests-per-minute` (300); beyond it,
  `429` with `Retry-After`. From 0.0.4 the limit applies before the creator's entry is read, so a
  client over it costs the directory nothing.
- **No session, no CSRF.** A request with `Authorization: Bearer` on `/api/v1/**` goes through a
  filter chain of its own that keeps and reads no session, and has no CSRF check. The same endpoints
  called with a session cookie still need the CSRF token. A proxy or WAF that strips
  `Authorization` must let it through for the API to work.
- **Audited**: `api.token-created`, `api.token-revoked`, `api.token-refused` (at most once a minute
  per token, or per client address for a value that is no token at all), `api.request` for every
  request that changes something, and `api.token-used` once per token per
  `cert-alert.api.use-audit-interval` (an hour) for its reads. The actor is `api-token:<id>`. From
  0.0.4 a write refused for scope is recorded as `api.request` with outcome `denied` and status
  `403`, and its `access.denied` event names the token; earlier releases recorded it as a success.
  The client address is the one described in
  [Security → The client's address behind a proxy](security.md#the-clients-address-behind-a-proxy).

### Scopes

| Scope | Needs the creator to be | Allows |
|---|---|---|
| `certificates:read` | signed in | The certificate inventory and its export, expiry summaries, servers and their certificates, contacts and attributes, projects, revocation counts, server stats; from 0.0.7 the post-quantum report, its exports and the post-quantum TLS results |
| `people:read` | signed in | People, their certificates and addresses, people stats; from 0.0.7 a person's post-quantum readiness |
| `jobs:read` | auditor or administrator | Job runs, sync history, changelog status |
| `jobs:run` | administrator | Start the sweeps, refresh, changelog poll, revocation check and round-up (implies `jobs:read`) |
| `inventory:write` | administrator | Points of contact, projects and their members, server attribute values |
| `admin` | administrator | Everything above, plus pruning, certificate clean-up, project administrators, the endpoint probe, the audit trail and its export, attribute definitions and the license; from 0.0.7 the post-quantum TLS test, the post-quantum policy and the email templates |

The full list of which method and path needs which scope is in the OpenAPI document.

### Token settings

| Property (`cert-alert.api.`) | Env var | Helm | Default | Description |
|---|---|---|---|---|
| `tokens-enabled` | `CERT_ALERT_API_TOKENS_ENABLED` | `api.tokensEnabled` | `true` | `false` refuses every token (`401`) without deleting any |
| `requests-per-minute` | `CERT_ALERT_API_REQUESTS_PER_MINUTE` | `api.requestsPerMinute` | `300` | Per token, per replica; `0` turns the limit off |
| `max-lifetime` | `CERT_ALERT_API_MAX_LIFETIME` | `api.maxLifetime` | `365d` | The longest a token lives; `0` removes the limit |
| `use-audit-interval` | | | `1h` | A token's reads are audited once per interval |
| `max-page-size` | | | `500` | The largest `size` a list returns, and from 0.0.4 the largest page of a [DataTables endpoint](#datatables-endpoints) |
| `creator-roles-cache-for` | | | `1m` | How long a creator's directory check is reused |

### Token administration

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/admin/api-tokens` | admin, auditor | The tokens, without their values |
| `GET` | `/api/v1/admin/api-tokens/scopes` | admin, auditor | The scopes, what each allows and the role it needs |
| `POST` | `/api/v1/admin/api-tokens` | admin (session only) | Create: `{"name", "scopes": [...], "expiresAt"}`; the answer holds the token, once |
| `DELETE` | `/api/v1/admin/api-tokens/{id}` | admin (session only) | Revoke |

## Conventions

- **Authentication**: an API token (above), or a session established by a client certificate,
  the `/login` form or [single sign-on](single-sign-on.md). There is no HTTP Basic. With the consent
  banner on, a session that has not agreed to it gets `401` from `/api/**`.
- **Sessions** end after the idle or absolute limit; a call in an ended session gets `401`.
- **CSRF**: with a session, `POST`, `PUT` and `DELETE` require Spring Security's CSRF token in the
  header named by the page's `_csrf_header` meta tag (value in `_csrf`). Token calls need none.
- **Auditors**: a session with `ROLE_AUDITOR` is refused (`403`) on every `POST`, `PUT` and `DELETE`
  except the DataTables queries, audit-chain verification and their own saved views (and, from
  0.0.3, the inventory export; from 0.0.7, the email template preview; from 0.0.8, the
  post-quantum exports and PDF report; from 0.0.9, the audit export, now a `POST`). In 0.0.7 an
  auditor's session was refused the two post-quantum exports. See
  [Single sign-on and roles](single-sign-on.md#the-auditor-changes-nothing).
- **Unauthenticated** API calls get `401`; **forbidden** ones get `403`.
- **Errors** are RFC 7807 problem details (`application/problem+json`) with a `detail` message.
  From 0.0.9 a write that would make a duplicate (a project name or attribute that differs from
  another only in case, two creates at the same moment) is `409`.
- **Null fields are omitted** from JSON responses.
- **Access** column: *user* = anyone signed in; *admin* = `ROLE_ADMIN`; *auditor* =
  `ROLE_AUDITOR`; *editors* = `cert-alert.security.contact-editors` (admins by default, or anyone
  signed in); *server* = a point of contact for that server, a project administrator of a project
  containing it, or an admin (or anyone when `contact-editors: AUTHENTICATED`).

## Certificate inventory, saved views and reports

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/certificates`, `/api/v1/certificates/{id}` | user | The inventory, filtered and paged, or one certificate |
| `POST` | `/api/v1/certificates/export?format=csv\|xlsx` | user (auditors from 0.0.3) | Download the filtered inventory; audited as `inventory.exported`. From 0.0.9 `429` with `Retry-After` while the replica is writing `cert-alert.exports.max-concurrent` exports already |
| `GET` | `/api/v1/summary/expiry` | user | Counts over the same filters |
| `GET` | `/api/v1/servers`, `/api/v1/servers/{id}` | user | Servers with their certificate state; `?pocUserId=` or `?pocEmail=` for one person's servers |
| `GET` | `/api/v1/people`, `/api/v1/people/{id}` | user | People with their certificate state |
| `GET`, `POST` | `/api/v1/saved-views` | user (auditors too) | Your saved views; save one (`{"page", "name", "query"}`, the query string of the filters; the same name replaces it) |
| `DELETE` | `/api/v1/saved-views/{id}` | user (auditors too) | Delete one of yours |
| `POST` | `/api/v1/servers/contacts/bulk` | user, checked per server | `{"serverIds": [...], "userId": 42}` or `{"serverIds": [...], "email": "..."}`: add one point of contact to many servers. Answers `added`, `alreadyContact`, `refused` and `notFound`. From 0.0.9 a `userId` that is not in the directory is one `404` |
| `GET` | `/api/v1/admin/reports` | admin, auditor | Scheduled reports |
| `POST` | `/api/v1/admin/reports` | admin | Create one. From 0.0.9 each recipient is at most 254 characters and all of them together at most 2,000, or `400` |
| `PUT` | `/api/v1/admin/reports/{id}/enabled` | admin | `{"enabled": false}` pauses, `true` resumes |
| `POST` | `/api/v1/admin/reports/{id}/send` | admin (session only) | Send now. From 0.0.8 it answers `202` with a run to poll at `/api/v1/jobs/{id}` (it answered the report, `200`, before), which fails with the reason where the send did, or is `SKIPPED` where the report is being sent already |
| `DELETE` | `/api/v1/admin/reports/{id}` | admin | Delete |

See [Exports, saved views and scheduled reports](exports-and-reports.md).

## Webhooks

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/admin/webhooks` | admin, auditor | Webhooks (auditors see each URL's scheme and host only) |
| `GET` | `/api/v1/admin/webhooks/events` | admin, auditor | The events a webhook can subscribe to |
| `POST` | `/api/v1/admin/webhooks` | admin (session only) | Add one; the answer holds its signing secret, once |
| `PUT` | `/api/v1/admin/webhooks/{id}` | admin (session only) | Change one, or disable or enable it (`"enabled"`). From 0.0.4 a save that keeps the URL does not resolve the host again; a changed URL is checked as a new one |
| `POST` | `/api/v1/admin/webhooks/{id}/secret` | admin (session only) | New signing secret, shown once |
| `POST` | `/api/v1/admin/webhooks/{id}/test` | admin (session only) | Queue a `webhook.test` event |
| `DELETE` | `/api/v1/admin/webhooks/{id}` | admin (session only) | Delete |
| `GET` | `/api/v1/admin/webhooks/{id}/deliveries` | admin, auditor | The delivery log |

See [Webhooks](webhooks.md) for events, signatures and the address rules.

## Sync and jobs

| Method | Path | Access | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/sync` | admin | Run both sweeps (users, then servers); the run's `result` is a list of results |
| `POST` | `/api/v1/sync/users` | admin | Sweep IC Persons |
| `POST` | `/api/v1/sync/servers` | admin | Sweep IC Non-Person Entities |
| `POST` | `/api/v1/sync/refresh` | admin | Re-evaluate cached expiry (no LDAP) |
| `POST` | `/api/v1/sync/prune` | admin | Remove entries unseen past `prune.after` (**not** gated by `prune.enabled`). From 0.0.4 a kind of entry is left in place unless a clean sweep has missed its unseen entries and they are at most `prune.max-share` of it; see [Operator guide](operator-guide.md#what-a-prune-will-not-delete) |
| `GET` | `/api/v1/sync/prune/preview` | admin, auditor (user before 0.0.4) | `{"prunable": N}`: entries unseen past `prune.after`, whether or not a prune would delete them now |
| `POST` | `/api/v1/sync/certificate-cleanup` | admin | Delete finished certificates from the directory (no-op unless enabled) |
| `GET` | `/api/v1/sync/certificate-cleanup/preview` | admin, auditor (user before 0.0.4) | What that would delete |
| `GET` | `/api/v1/sync/runs?limit=20` | admin, auditor (user before 0.0.4) | Run log, newest first (`limit` 1–100). A run's `message` can carry the directory's own error text |
| `GET` | `/api/v1/changelog` | user | Connector status. From 0.0.4 `lastError` is left out unless the caller is an administrator or auditor |
| `POST` | `/api/v1/changelog/poll` | admin | Read one changelog batch now; the run's `result` is the status |
| `GET` | `/api/v1/jobs/{id}` | admin, auditor | A job started by hand: `state` and, once finished, `result` or `error` |
| `GET` | `/api/v1/jobs` | admin, auditor | Recent runs started by hand |

The `POST` job endpoints (and `POST /api/v1/notifications/digest` without `dryRun`) answer
**202 Accepted** at once with a run, and the job runs in the background:

```json
{"id":"7c0e…","job":"directory sync","state":"QUEUED","finished":false,
 "requestedAt":"…","statusUrl":"/api/v1/jobs/7c0e…"}
```

`GET /api/v1/jobs/{id}` (also in the `Location` header) gives `state`: `QUEUED`, `RUNNING`,
`SUCCEEDED` with `result` (what the endpoint answered before this release), `FAILED` with
`error`, or `SKIPPED` when the same job was already running, scheduled or by hand, on this replica
or another. Runs are kept in `job_run` for `cert-alert.cluster.run-retention` (7 days), so any
replica can answer; a run whose replica stops is marked `FAILED` within
`cert-alert.cluster.stale-run-after` (5 minutes). A script that read the counts from the `POST`
response must now poll `statusUrl` and read `result`.

Sync result (`SyncResponse`, a run's `result`):

```json
{
  "job": "USERS",
  "entriesSeen": 104, "entriesCreated": 3,
  "certificatesCached": 7, "certificatesRemoved": 1,
  "alertsRaised": 2, "entriesPruned": 0,
  "errors": 0, "durationMillis": 1840
}
```

Run log rows add `id`, `status` (`RUNNING`, `COMPLETED`, `COMPLETED_WITH_ERRORS`, `FAILED`),
`startedAt`, `finishedAt` and `message`. `job` is one of `USERS`, `SERVERS`, `REFRESH`, `PRUNE`,
`REVOCATION`, `CERTIFICATE_CLEANUP`.

From 0.0.4, a sweep's `errors` counts the entries that could not be written (batches before); a
sweep the directory cut short at its size limit is `FAILED`; and a `PRUNE` run has one error, and
so reads `COMPLETED_WITH_ERRORS`, for each kind of entry (people, servers) it left in place.

With an API token, the run log needs `jobs:read` and the two previews `admin`. From 0.0.9 a `HEAD`
request on the run log or the previews is held to the same rule as a `GET`; before, any signed-in
user's `HEAD` got the answer.

Changelog status fields: `enabled`, `running`, `lastChangeNumber`, `firstAvailableNumber`,
`lastAvailableNumber`, `lag`, `changesApplied`, `changesIgnored`, `gapsDetected`, `errors`,
`startedAt`, `lastPolledAt`, `lastChangeAt`, `lastError`.

## Directory data

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/stats/users` | user | `{"total": N, "byStatus": {"NONE":…, "VALID":…, "EXPIRING_SOON":…, "EXPIRED":…}}` |
| `GET` | `/api/v1/stats/servers` | user | Same, for servers |
| `GET` | `/api/v1/users/{id}/certificates` | user | Cached certificate detail for a person |
| `GET` | `/api/v1/servers/{id}/certificates` | user | Cached certificate detail for a server |
| `GET` | `/api/v1/users/search?q=` | user | People matching, for pickers |
| `GET` | `/api/v1/servers/search?q=` | user | Servers matching, for pickers |
| `GET` | `/api/v1/metrics` | user | Everything the Metrics page shows |

### DataTables endpoints

`POST /api/v1/datatables/users` and `POST /api/v1/datatables/servers` take a DataTables request
body (paging, ordering, global and column search) and the query parameters below. They are for the
pages' own tables and take a session, not an API token.

From 0.0.4 (this applies to `/api/v1/datatables/audit` as well):

- `length` must be at least 1 and is cut to `cert-alert.api.max-page-size` (500). `length=-1`,
  DataTables' "all rows", is refused with `400`, as is a request that uses SearchPanes;
- a query that cannot be run (a search on an unknown column, a database fault) answers a plain
  `500` and is logged. Earlier releases answered `200` with the failure's text in `error`.

From 0.0.8 each table searches and orders by its own columns only: a column the table does not
have is neither searched nor ordered by. From 0.0.9 a request holds at most 64 columns, each
searched once, and 8 sorts; a sort names a column and `asc` or `desc`; a search term is at most 256
characters; a negative `start` is refused; an expiry window beyond 100 years reads as the widest
one; and each draw runs read-only, with a time limit of
`cert-alert.api.table-query-timeout-seconds` (30). A malformed request is `400`. The total
(*recordsTotal*) is kept for `cert-alert.api.table-total-kept-for` (a minute).

| Parameter | Users | Servers | Meaning |
|---|:-:|:-:|---|
| `certificateStatus` | ✓ | ✓ | One or more of `NONE`, `VALID`, `EXPIRING_SOON`, `EXPIRED` |
| `expired` | ✓ | ✓ | Has (`true`) / has no (`false`) expired certificate |
| `hideExpired` | ✓ | ✓ | Hide entries whose certificates have all lapsed |
| `hasCertificates` | ✓ | ✓ | Publishes any certificate |
| `expiringWithinDays` | ✓ | ✓ | Next certificate expires within N days |
| `latestExpiryFrom`, `latestExpiryTo` | ✓ | ✓ | ISO dates bounding the last certificate's expiry |
| `poc` | ✓ | ✓ | Point-of-contact text (partial match) |
| `pocEmail` | | ✓ | Literal point-of-contact value |
| `pocUserId` | | ✓ | Servers this person is a point of contact for |
| `risk` | ✓ | ✓ | `any`, or `WILDCARD`, `BROAD_WILDCARD`, `MANY_NAMES`, `MANY_DOMAINS`, `BARE_HOSTNAME` |
| `projectId` | ✓ | ✓ | Members of a project |

## Endpoint probe

| Method | Path | Access | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/servers/{id}/probe?port=` | server | TLS-connect to the server's host and compare certificates |

Response fields: `host`, `port`, `reachable`, `error`, `protocol`, `cipherSuite`, `elapsedMillis`,
`presented`, `chain`, `expected`, `findings[]` (`name`, `label`, `severity`, `problem`),
`problem`, `checkedAt`. Refused when `cert-alert.probe.enabled` is `false`. `port` is optional
(1–65535): the entry's URL's port, or `cert-alert.probe.default-port`.

From 0.0.8 a host that resolves to an address in `cert-alert.probe.refused-networks` (loopback,
link-local and cloud metadata, unspecified, multicast and broadcast by default) is answered as
refused, without a connection. From 0.0.9 the same server probed again within
`cert-alert.probe.cooldown` (10 seconds) is `409`, and a probe while `cert-alert.probe.concurrent`
(4) are running on the replica is `503`.

From 0.0.7 the post-quantum TLS test is `POST /api/v1/servers/{id}/pqc-test?port=`: see
[Post-quantum](#post-quantum).

## Post-quantum

From 0.0.7. Everything here needs the `risky-names` licensed feature, and the TLS test and its
results `endpoint-checks`. What it reports is described in
[Post-quantum compliance](post-quantum.md).

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/pqc/summary` | user | The whole report: counts by class (`UNCLASSIFIED` for any not yet classified), by key and by signature, the milestones, the trend, the ten worst of each kind of entity, the latest TLS tests and the policy |
| `GET` | `/api/v1/pqc/policy` | user | The policy in force, each value with its source, checked date and status (`Verified`, `Draft`, `Unverified`) |
| `GET` | `/api/v1/pqc/entities?type=&page=&size=` | user | Entities' counts by class, worst first. `type` is `server`, `person`, `project`, `organization` or `sub-organization`; all of them when left out. From 0.0.9 a page of each kind (`size` 100 by default, at most `cert-alert.api.max-page-size`), still as one array, with a `Link: <...>; rel="next"` header while any kind has more; before, every entity in one answer |
| `GET` | `/api/v1/pqc/servers/{id}` | user | One server's certificates and TLS tests |
| `GET` | `/api/v1/pqc/people/{id}` | user (`people:read`) | One person's certificates |
| `GET` | `/api/v1/pqc/endpoint-tests?limit=` | user | The newest TLS tests across all servers (`limit` 1–500, default 50) |
| `GET` | `/api/v1/servers/{id}/pqc-tests` | user | One server's TLS tests, newest first (up to 50) |
| `POST` | `/api/v1/servers/{id}/pqc-test?port=` | server (token: `admin`) | Run the TLS test now. `409` when probing is off, the entry names no address, or the server was tested within `cert-alert.pqc.endpoint-test.cooldown` or (from 0.0.8) is being tested now on any replica; from 0.0.8 `503` while `endpoint-test.concurrent` (4) tests run on the replica. From 0.0.8 a test takes at most `endpoint-test.time-limit` (60 seconds) and one connection's timeouts more. A refused address is a result of `ERROR`. Audited as `endpoint.probed` |
| `POST` | `/api/v1/pqc/export/certificates?format=csv\|xlsx` | user (auditors from 0.0.8) | The inventory, one row per certificate, with the certificate filters and `pqc`, `pqcKey`, `pqcDueBy`, `ownerType`, `serverId`, `userId`, `projectId`; capped at `cert-alert.exports.max-rows` (`X-CertAlert-Truncated: true` when cut). Audited as `inventory.exported`. From 0.0.9 `429` while the replica writes `exports.max-concurrent` exports |
| `POST` | `/api/v1/pqc/export/entities?format=csv\|xlsx` | user (auditors from 0.0.8) | The entity summary. Audited as `inventory.exported`. From 0.0.9 it stops at `exports.max-rows`, saying so in `X-CertAlert-Truncated`, and `429` as above |
| `POST` | `/api/v1/pqc/export/report` | user (auditors too) | From 0.0.8: the whole report as a PDF (`application/pdf`), with the same filters as the inventory, which apply to its table of certificates. Audited as `inventory.exported`; `429` as above. See [Post-quantum compliance → Exports](post-quantum.md#exports) |
| `GET` | `/api/v1/admin/pqc/policy` | admin, auditor | The policy, for changing it |
| `PUT` | `/api/v1/admin/pqc/policy` | admin | `{"framework": "nist-ir-8547", "overrides": {"deprecated": "2029-12-31"}}`: choose the framework and move milestones (keyed by milestone id; dates 2020-01-01 to 2060-12-31). Answers `{"policy", "reclassification"}`, the background run to poll at `/api/v1/jobs/{id}`. Audited as `settings.changed` |
| `DELETE` | `/api/v1/admin/pqc/policy` | admin | Back to `cert-alert.pqc.framework` and its published dates; answers the same |

`POST /api/v1/datatables/pqc/certificates` is the Post-quantum page's own table (a session, not a
token), with the same filters.

A TLS test carries `serverId`, `serverName`, `host`, `port`, `testedAt`, `testedBy`, `framework`,
`outcome` (`PASS`, `PARTIAL`, `FAIL`, `ERROR`) and `outcomeLabel`, `summary`, `tls13`,
`classicalAccepted`, `tls12Accepted`, `preferredGroup`, `groupsSupported`, `groupsRefused`,
`certificateKey`, `certificateSignature`, `certificateReadiness`, `chain`, and `checks` (each
`id`, `label`, `outcome` `PASS`, `WARN`, `FAIL` or `INFO`, and `explanation`). The `POST` answers
the test it ran.

## Email templates

From 0.0.7. The templates behind **Administration › Email templates**; needs the `notifications`
licensed feature. `{template}` is `expiring-user`, `expiring-server` or `fragments`. See
[Admin guide → Email templates](admin-guide.md#email-templates).

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/admin/email-templates` | admin, auditor | Every template, and where each half comes from |
| `GET` | `/api/v1/admin/email-templates/{template}` | admin, auditor | One template: its `html` and `text` halves and the packaged `defaultHtml` and `defaultText`, each `{content, source, sourceLabel}` (`source` is `UI`, `DIRECTORY` or `PACKAGED`), with `version`, `updatedBy`, `updatedAt` and the `subject`; from 0.0.9 also `latestVersion`, the newest version of any kind (0 for none) |
| `PUT` | `/api/v1/admin/email-templates/{template}` | admin | Save `{"html": "...", "text": "...", "note": "...", "baseVersion": N}`. `html` is required; `text` left out keeps the plain text as it is; `note` at most 500 characters. A template the sandbox refuses answers `400` (`application/problem+json`, title *Template refused*) with every reason in `problems`, and nothing is saved. From 0.0.9 `baseVersion` (optional) is the `latestVersion` the text was loaded at: where another version has been saved since, the answer is `409` and nothing is saved. The version and its audit record are written together |
| `DELETE` | `/api/v1/admin/email-templates/{template}` | admin | Reset: take this page's edit away (written as a version) |
| `GET` | `/api/v1/admin/email-templates/{template}/versions` | admin, auditor | The history, newest first, without the text. `action` is `EDITED`, `REVERTED` or `RESET` |
| `GET` | `/api/v1/admin/email-templates/{template}/versions/{version}` | admin, auditor | One version with its text (a reset has none) |
| `POST` | `/api/v1/admin/email-templates/{template}/versions/{version}/revert` | admin | Save that version again as a new one, checked again |
| `POST` | `/api/v1/admin/email-templates/{template}/preview` | admin, auditor | Render `{"html", "text", "message", "entryId", "named"}` (any of them left out: what is saved, against the named sample) and save and send nothing. Answers `message`, `to`, `about`, `subject`, `html`, `text`, `note` and `sample`. From 0.0.9 two previews or saves render at once per replica and a third is `429`; a rendering that does too much is refused (see [Admin guide → The sandbox](admin-guide.md#the-sandbox)) |
| `POST` | `/api/v1/admin/email-templates/{template}/test` | admin (session only) | Send the preview to the signed-in administrator's own directory address. `409` where no mail server is configured |

With an API token, everything here but the test needs the `admin` scope. Saves, reverts, resets
and tests are audited as `email-template.changed`, `.reverted`, `.reset` and `.test-sent`.

## Revocation

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/revocation` | user | Counts and whether OCSP is possible here |
| `POST` | `/api/v1/revocation/check` | admin | Run the revocation check now |

## Points of contact and addresses

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/servers/{id}/contacts` | user | Directory `serverPOC` values and contacts added here, plus whether the caller may edit |
| `POST` | `/api/v1/servers/{id}/contacts` | server | Add `{"userId": 42}` **or** `{"email": "team@example.gov"}` (exactly one) |
| `DELETE` | `/api/v1/servers/{id}/contacts/{contactId}` | server | Remove an added contact |
| `GET` | `/api/v1/users/{id}/addresses` | user | Directory addresses and addresses added here |
| `POST` | `/api/v1/users/{id}/addresses` | editors | Add `{"address": "...", "kind": "PERSONAL"|"GROUP", "label": "..."}` (`kind` defaults to `PERSONAL`). `400` when the address is named in `cert-alert.security.admin-identifiers` |
| `DELETE` | `/api/v1/users/{id}/addresses/{aliasId}` | editors | Remove one |

## Projects

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/projects` | user | Every project with people/server counts |
| `POST` | `/api/v1/projects` | editors | Create: `{"name": "...", "description": "..."}` (name ≤ 255, description ≤ 2000). From 0.0.9 a name that differs from another only in case is `409` |
| `PUT` | `/api/v1/projects/{id}` | editors | Rename / redescribe. From 0.0.9 it answers with the project's real member, administrator and server counts (it answered zeros before) |
| `DELETE` | `/api/v1/projects/{id}` | editors | Delete the grouping only |
| `POST` / `DELETE` | `/api/v1/projects/{id}/users/{userId}` | editors | Add / remove a person |
| `POST` / `DELETE` | `/api/v1/projects/{id}/servers/{serverId}` | editors | Add / remove a server |
| `POST` / `DELETE` | `/api/v1/projects/{id}/admins/{userId}` | admin | Grant / revoke project administrator |

The six member, server and administrator calls answer `204` with no body (the OpenAPI document
said `200` before 0.0.9).

## Editable server attributes

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/admin/server-attributes` | admin | Definitions |
| `POST` | `/api/v1/admin/server-attributes` | admin | Define one (201). From 0.0.9 `400` for an attribute that holds certificates, contacts, identity or access control, for a field longer than it can be kept or no `type`, and `409` for a name or attribute already defined in another case |
| `PUT` | `/api/v1/admin/server-attributes/{id}` | admin | Change a definition |
| `DELETE` | `/api/v1/admin/server-attributes/{id}` | admin | Stop offering it (204); directory values untouched |
| `GET` | `/api/v1/servers/{id}/attributes` | user | Values this entry holds, read from the directory |
| `PUT` | `/api/v1/servers/{id}/attributes/{definitionId}` | admin | Write values to the directory entry |

Definition body:

```json
{
  "ldapAttribute": "ATOStatus",
  "name": "ATO status",
  "description": "shown under the control",
  "type": "CHOICE",
  "multiValued": false,
  "options": ["Production", "Staging", "Development"],
  "displayOrder": 1
}
```

`type` is `TEXT`, `CHOICE` or `BOOLEAN`.

## Notifications

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/notifications?page=&size=` | user | Your notifications. From 0.0.8 a page that would start 10,000 or more in is `400` |
| `GET` | `/api/v1/notifications/unread-count` | user | What the bell shows |
| `POST` | `/api/v1/notifications/{id}/read` | user | Mark one read |
| `POST` | `/api/v1/notifications/read-all` | user | Mark all read |
| `POST` | `/api/v1/notifications/digest[?dryRun=true[&background=true]]` | admin | Run the round-up now, or rehearse it. From 0.0.7 `background=true` with `dryRun=true` answers `202` with a run to poll at `/api/v1/jobs/{id}`, whose `result` is the rehearsal |
| `GET` | `/api/v1/notifications/settings` | user | Lead days and who set them |
| `PUT` | `/api/v1/notifications/settings` | admin | `{"leadDays": 45}` (1–365) |
| `GET` | `/api/v1/notifications/allowed-dns` | user | From 0.0.8: the [allowed base DNs](admin-guide.md#allowed-base-dns), who added each and when, whether the list is empty (with the warning), how many servers and people are outside it, and whether the caller may edit it |
| `POST` | `/api/v1/notifications/allowed-dns` | admin (session only) | From 0.0.8: add one, `{"dn": "ou=servers,dc=example,dc=gov"}`. `201`; `400` for something that is not a DN, saying what is wrong with it; `409` for a base already on the list, however spelled. Audited as `allowed-base-dn.added` |
| `DELETE` | `/api/v1/notifications/allowed-dns/{id}` | admin (session only) | From 0.0.8: remove one (`204`, `404` for one that is not on the list). Audited as `allowed-base-dn.removed` |

Settings response: `leadDays`, `configuredLeadDays`, `fromConfiguration`, `minimumLeadDays`,
`maximumLeadDays`, `updatedAt`, `updatedBy`, `emailEnabled`, `editable`.

A dry run in the background (from 0.0.7; what the Notifications page uses) runs one at a time,
under a lock of its own, so it never holds up the real round-up, and is not recorded as a run of
the round-up: no `job.completed` record, metric or webhook. It leaves the run and the
`job.requested` audit record of who asked. Without `background` a dry run answers `200` at once,
as before; from 0.0.8 it takes the same lock, so a rehearsal asked for while another is running,
either way and on any replica, is `409 Conflict`. With an API token it needs `jobs:run`.

The round-up (real or dry run) returns `certificates`, `peopleTold`, `emailsSent`, `dryRun`,
`emailEnabled`, `note` (why nothing would be sent, where that applies), `failures` (messages that
could not be built) and `messages` (rendered messages, up to 25 on a dry run). From 0.0.4 it also
returns `notMailed`: the messages held back because the run reached
`cert-alert.notifications.email.max-per-run`. When that is above `0`, `note` says so even though
other messages were sent. From 0.0.8 `note` also says how many entries were left out for being
outside the allowed base DNs, or that nothing was sent because the list is empty. From 0.0.9 it
also returns `deferred`: messages queued for another replica's outbox pass, which `emailsSent` no
longer counts (*N message(s) queued; another replica is sending*).

## Audit

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/users/{id}/audit?page=&size=` | user | A person's history (`size` at most 100). From 0.0.8 a page that would start 10,000 records or more in is `400`: use the table below or the exports for the rest |
| `GET` | `/api/v1/servers/{id}/audit?page=&size=` | user | A server's history, the same way |
| `POST` | `/api/v1/datatables/audit?subjectType=&subjectId=` | user | One entry's history as a DataTables table (`subjectType` is `USER` or `SERVER`) |
| `POST` | `/api/v1/datatables/audit` (no subject) | admin | The whole trail |
| `GET` | `/api/v1/audit/summary` | admin, auditor | Counts (total, last day, last week, distinct actors) and span |

DataTables audit filters: `action` (one or more audit kinds), `actor`, `subject` (name or DN),
`from`, `to` (ISO dates). From 0.0.9 `_` and `%` in `actor` and `subject` are literal characters.

The `ens-audit/1` trail, behind the **Audit log** page:

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/admin/audit/events` | admin, auditor | Search the trail, newest first (`page`, `size`, and the filters). From 0.0.9 `before=<seq>` (the `seq` the previous page ended on) reads the next page by `seq` rather than by skipping the rows ahead of it; `totalElements` is counted at most once a minute per filter and `last` says whether anything follows; a text search (`q`) needs `from`, at most 92 days before `to` (or today), or is `400` |
| `GET` | `/api/v1/admin/audit/events/{seq}` | admin, auditor | One event in full |
| `POST` | `/api/v1/admin/audit/export` | admin, auditor | The current filter as CSV or NDJSON, up to 100,000 events; recorded as `audit.exported`. **A `POST` from 0.0.9** (with the CSRF token from a browser; a `GET` is now `405`); the filter fields are the same, as query or form fields. From 0.0.9 its CSV follows the inventory exports' formula-injection rule, text after a `;` or a tab included |
| `POST` | `/api/v1/admin/audit/verify` | admin, auditor | Recompute the hash chain. From 0.0.4 it also checks that the first retained event is the one right after the last event retention pruned, and that the walk ends at the chain head, so events deleted from either end by other means are reported. From 0.0.8 one runs at a time across every replica, and a request while one runs is `503`; its result is recorded as `audit.verified` |
| `GET` | `/api/v1/admin/audit/delivery` | admin, auditor | Each output's delivery position, backlog and last error. From 0.0.9 `backlog` is `null` for stdout and the file, which each replica writes as its events commit |
| `GET`, `POST`, `DELETE` | `/api/v1/admin/audit/tokens`, `/api/v1/admin/audit/tokens/{id}` | admin (auditors may list) | List, create and revoke SIEM pull-API tokens (`ensat_`), which are separate from API tokens |
| `GET` | `/api/audit/events?after=<seq>&limit=<1-1000>` | bearer token | The SIEM pull API: NDJSON, or `{"events":[…],"next":<seq>}` with `Accept: application/json`. Works while unlicensed. From 0.0.4 a wrong or revoked token (`401`) is recorded as a failed `auth.login` with `details.method` `api-token`, collapsed per client address. From 0.0.9 the JSON adds `prunedThrough` and the NDJSON an `X-Audit-Pruned-Through` header: the last `seq` retention has deleted. Retention waits for HEC and syslog, not for this API, so where it is above your `after`, the events up to it that did not come back are gone. From 0.0.9 a token revoked while a pull is being answered stays revoked. See [Audit logging](../audit-logging.md#the-pull-api) |

## Sign-in, consent and health

| Path | Access |
|---|---|
| `/login` (`GET`, `POST`) | public: the password form |
| `/oauth2/authorization/oidc`, `/login/oauth2/code/oidc` | public, when OIDC is on: start a single sign-on and its redirect URI |
| `/saml2/authenticate/saml`, `/login/saml2/sso/saml`, `/saml2/service-provider-metadata/saml` | public, when SAML is on: start a single sign-on, the assertion consumer and the service provider's metadata |
| `/logout/saml2/slo` (from 0.0.3) | when SAML single logout is on: the identity provider's `LogoutResponse` and `LogoutRequest` (HTTP-Redirect), checked as in [SAML single logout](single-sign-on.md#saml-single-logout) |
| `/api/v1/openapi.yaml` | public: the OpenAPI document |
| `/consent` (`GET`, `POST`) | public: the notice-and-consent banner and **I agree**, when it is on. From 0.0.4 the `POST` answers `429` after 10 agreements in a minute from one client address (from 0.0.8 `ENS_CONSENT_BANNER_PER_ADDRESS`) |
| `/livez`, `/readyz` | public, always on the application's port |
| `/actuator/health`, `/actuator/health/liveness`, `/actuator/health/readiness`, `/actuator/info` | public (health details only for admins; before 0.0.9, for anybody signed in) |
| `/actuator/metrics`, `/actuator/loggers` | admin |
| `/actuator/prometheus` | public, on the management port (`MANAGEMENT_SERVER_PORT`) only |

With `MANAGEMENT_SERVER_PORT` set, the `/actuator/**` paths move to that port.
