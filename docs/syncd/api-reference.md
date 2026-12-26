# API reference

syncd has these programmable interfaces. This page describes syncd 0.8.1 (tag `v0.8.1`, commit
`f102341`), 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`), 0.9.1 (tag `v0.9.1`, commit `7919791`),
0.9.2 (tag `v0.9.2`, commit `fb61cab`), 0.9.3 (tag `v0.9.3`, commit `5379f8b`), 0.9.4 (tag
`v0.9.4`, commit `d124a62`), 0.10.0 (tag `v0.10.0`, commit `987581d`), 0.10.2 (tag `v0.10.2`,
commit `021e3bd`), 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest release published) and
0.12.0 (commit `aab2c74`, not yet tagged or published at the time of writing, 26 December 2026).

| | 0.10.0 to 0.10.2 | 0.11.0 | 0.12.0 |
|---|---|---|---|
| Operations in the console's OpenAPI document | 335 | 389 | 404 |
| Console database schema | 66 | 75 | 112 |
| Engine control API | 0.10.1 adds fields | 22 calls added, one moved to another tier | Fields added, no call |

**0.12.0** adds 15 operations: the [assistant](#assistant)'s, in the console and for its settings,
and `GET /api/v1/governance/freshness`. More of the existing calls refuse a change made on stale
data (`409` with `updated_at_was` or `was`), say that a list was cut (`x-syncd-truncated`), or
answer `503` instead of waiting ([Conventions](#conventions)); dry runs, previews and connector
checks no longer use a secret value of the environment that the engine does not already use the
same way ([Configuration versions](#configuration-versions)). On the control API nine requests
gain `secret_values`, and the capability `candidate-secrets-v1` says so. There are four new engine
metrics, the assistant's metrics on the console, and seven alert rules
([Prometheus metrics](#prometheus-metrics)).
**0.11.0** adds 54 operations: [assessments](#assessments), [parity](#parity-with-another-system),
[replay and explain](#replay-and-explain), the [identity registry](#identity-registry), who looks
after a waiting record and rejected suggestions ([Correlation](#correlation)), the comparison of
join rules ([Configuration versions](#configuration-versions)), and the emergency hold, emergency
actions and relationships ([Governance](#governance)). On the control API it adds 22 calls, and
**moves `SimulateConfig` from the `read` tier to `operate`**: a client that simulates with a
read-only certificate is refused (`PERMISSION_DENIED`) from 0.11.0.
**0.10.2** adds no operation: `PATCH /api/v1/users/{id}` takes `assignments_were`, and a second
identical access request answers `409`. **0.10.1**, whose release has no files, adds fields to
`ExplainRecord`'s answer.
**0.10.0** adds one operation to the console's API (334 to 335):
`POST /api/v1/engines/{id}/configs/{version}/rules/preview`, which previews a rule with the
version's own packages ([Configuration versions](#configuration-versions)); `POST
/api/v1/rules/preview` is unchanged. The governance identities and entitlements lists take
`sort` and `order`, and a cursor from another order is refused (`400`); `POST
/api/v1/governance/owner` answers `403` to a governance administrator on a scope who names a
workgroup; accounts gain `self_service_confirmed` and `person` (`GET`, `PATCH
/api/v1/users/{id}`), and `GET /api/v1/my/password` gains `confirmed`; an entry of entity
history gains `partial` on each attribute change ([Governance](#governance),
[Sign-in and accounts](#sign-in-and-accounts), [Object explorer and lineage](#object-explorer-and-lineage)).
More requests can answer `503`: a password check that waits more than 2 seconds for its turn,
a statement past `CONSOLE_DB_STATEMENT_TIMEOUT_SECONDS`, a third governance report at once
([Conventions](#conventions)). Every response carries `x-request-id`. On the engine's control
API, `EngineStatus` gains fields 34 to 36 (`loop_turn_micros`, `source_queue`,
`source_queue_capacity`) and `AttributeChange` gains `partial` (5); an older client works as
before. The engine adds 15 metrics and five alert rules, and the console metrics of its own
([Prometheus metrics](#prometheus-metrics)). The console's database goes from schema 62 to 66.
**0.9.4** adds no operation to the console's API (334, as 0.9.3):
`GET /api/v1/engines/{id}/quality/entities` takes `after` and answers `next`, to page through
the failing entities ([Data quality](#data-quality)). On the engine's control API,
`ListQualityRequest` gains `after` and `QualityPage` `next`, and `ListQuality` reads a bounded
number of entities per call; the gRPC servers send HTTP/2 keepalives and limit the TLS
handshakes under way ([Engine control API](#engine-control-api-grpc)). An older client works as
before. **0.9.3** adds one operation (333 to 334): `POST /api/v1/engines/{id}/views/{view}/rebuild`,
which rebuilds a view's correlation ([Correlation](#correlation)); and
`POST /api/v1/engines/{id}/dead-letters/discard` takes `all` and `error_contains`, to discard
many dead letters at once ([Engines](#engines)). On the control API it adds `RebuildView`, in
the `configure` tier, and the fields `all` and `error_contains` of `DiscardDeadLetterRequest`.
**0.9.2** adds no operation (333): `POST /api/v1/engines/{id}/runs` takes the kind `push` and
`create_containers` ([Engines](#engines)). On the control API it adds the run kind
`RUN_KIND_PUSH`, `StartRunRequest.create_containers` and `PublicationStatus.exported`. None of
the three adds a Prometheus metric or changes the console's database schema (62), and each
release's additions are marked "from 0.9.2", "from 0.9.3", "from 0.9.4", "from 0.10.0",
"from 0.10.2", "from 0.11.0" or "from 0.12.0" below.
**0.9.1** adds nothing to the console's API (333 operations, as
0.9.0: the console compiles against the new engine API and exposes none of it) and, on the
engine's control API, three RPCs (`ResolverAsk`, `ExplainRecord`, `ExistingDryRun`), status
fields and seven metrics, marked "from 0.9.1" under
[Engine control API](#engine-control-api-grpc) and [Prometheus metrics](#prometheus-metrics).
**0.9.0** adds 23 operations to the console's API (310 to 333), all for the
[master user record](master-user-record.md): correlation proposals and their approval, CSVs of
decisions, splits, new identities, confirmations of reused identity keys, escalation routes and tickets, identities by key, the source
mismatch report, duplicates and the first-load dry run (see [Correlation](#correlation),
[Escalation routes](#escalation-routes), [Object explorer and lineage](#object-explorer-and-lineage)
and [Configuration versions](#configuration-versions)), and the governance setting
`external_id_attribute`. On the engine's control API it adds 11 RPCs and fields (see
[Engine control API](#engine-control-api-grpc)). Two answers change: an engine's
`FAILED_PRECONDITION` is now `409` (it was `503`), and more requests answer `503` "busy" (a
database deadlock or serialization failure, which was `500`, among them; see
[Conventions](#conventions)). **0.8.1** adds no operation: `GET /api/v1/users` takes `limit`,
`after`, `q` and `scope`, `GET /api/v1/governance/inventory-runs` takes `last=true`, and more
requests answer `503` "busy" instead of waiting; the engine's control API answers some commands
between a long operation's pages. Since 0.7.0 the console's API grew from 301 to 310 operations, all under
`/api/v1/governance`: 0.7.1 adds two (the engine's schema and the settings' check), and 0.8.0
seven (the engines by name, the identity source's status, the violations' summary, the people
without an identity source, their relink and its preview, and marking one gone); 0.8.0 also
adds fields and filters, and changes some answers, listed under [Governance](#governance), and
makes removing an engine that governance has records for need `force` ([Engines](#engines)).
Nothing else changes, and the engine's control API changes in one way: `ApplyGrants` answers
every removal of a grant. 0.7.0 adds 179 operations to the console's API: the [governance](governance.md)
API (126 under `/api/v1/governance`, 32 under `/api/v1/my`; see [Governance](#governance)),
a read-only [SCIM 2.0 server](#scim-20-read-only) (15), the public password reset page's two
calls and four for capture agents under `/api/v1/engines/{id}`. It also adds the roles
`governance_admin` and `participant` and the scopes `governance:*`, and on the engine's
control API `ApplyGrants`, `ListGrantStates`, `ListInventory`, `GetPasswordPolicy`,
`ResetPassword` and `UnlockAccount`, and the connector protocol of the
[connector SDK](connector-sdk.md). Of the routes 0.6.1 had, only two change: the single
sign-on starts take `fresh`, and publishing (or promoting) a version that changes password
settings needs `manage_passwords`. 0.7.0 adds no Prometheus metric. 0.5.5 adds `GET /livez`,
makes `GET /healthz` answer 503 naming a background task that cannot work, pages the
configuration versions (`limit`, `before`), holds the rule preview to designers, revokes an account's API tokens when its password is reset, and on the engine's control
API refuses more commands while the engine is busy, caps listings at 10,000 entries and leaves
secret values out of what callers below the configure tier read. 0.6.0 and 0.6.1 change no
interface: 0.6.0's `dsml` connector is configured like any other.

| Interface | Served by | Used by | Authentication |
|---|---|---|---|
| [Console REST API](#console-rest-api) (`/api/v1`) | `syncd-console` | The console UI, scripts, pipelines | The console's session cookie, or an [API token](#api-tokens) |
| [Audit pull API](#audit-trail) (`GET /api/audit/events`) | `syncd-console` | A SIEM collector | An API token with `audit:read`, or an admin's or auditor's session |
| [Engine control API](#engine-control-api-grpc) (gRPC, `syncd.v1.EngineControl`) | `syncd` | The console, the `syncd` command line, the other engine of an HA pair | Mutual TLS, or the loopback listener and the control socket; from 0.5.0 each caller has an [access tier](#access-tiers) |
| [Password ingest API](#password-ingest-api-grpc) (gRPC, `syncd.v1.PasswordIngest`) | `syncd`, on `passwords.ingest.listen` | Password capture agents | Mutual TLS with the engine's agent CA, or a one-time token to enroll |
| [Prometheus metrics](#prometheus-metrics) (`GET /metrics`) | `syncd` | Prometheus | None (plain HTTP) |

The console also sends [webhooks](webhooks.md) to other systems.

## Console REST API

### The OpenAPI document

The console serves an OpenAPI 3 document, generated from the server's code, at
`GET /api/openapi.json`, without signing in. It describes every route below with its request and
response schemas, and two security schemes: `session` (the cookie) and `api_token` (a bearer
token). Each operation an API token may call names the scope it needs under `api_token`;
operations without it take a session only. The UI's TypeScript types are generated from the
document, and a console test fails when the committed copy (`console/web/openapi.json` in the
source) no longer matches the server. Load it into your API client or code generator rather than
copying paths from this page.

### Authentication

From 0.4.0 the API takes either of:

- **An API token** (`Authorization: Bearer sdt_…`), for scripts, pipelines and SIEM collectors.
  See [API tokens](#api-tokens).
- **The `syncd_session` cookie** that signing in sets, for the browser.

A request with `Authorization: Bearer` is checked as a token request only: it never reads or sets
the session cookie. From 0.5.1 a request made with the session cookie that changes something
(`POST`, `PUT`, `PATCH`, `DELETE`) is refused (`403 forbidden`) when the browser says it comes from
another site: a `Sec-Fetch-Site` other than `same-origin` or `none`, or, without that header, an
`Origin` that is not the console's (`Host`, `X-Forwarded-Host` or `CONSOLE_PUBLIC_URL`). A script
that sends neither header is not affected (see
[Security](security.md#csrf-and-browser-security-headers)). Some endpoints stay with people (accounts, settings, tokens, webhooks,
changes to environments, approvals of versions and of WebAssembly modules, simulations, previews,
connector checks, the object explorer, scheduled reports, the license, the support bundle, and
from 0.11.0 parity, assessment drafts and registry decisions, from 0.12.0 the assistant): a
valid token there gets `403 insufficient_scope`.

### Role assignments and scopes

From 0.5.0 an account holds role assignments, each a role on everything, on one environment or on
named engines (see [Security](security.md#authorization)). Every operation of the API is held to
one rule, checked before its handler runs and before its body is read:

| The operation is about | Needs | Examples |
|---|---|---|
| An engine (`/api/v1/engines/{id}/...`) | The permission through an assignment that reaches the engine: on everything, on its environment, or on the engine | Status, runs, approvals, configuration versions, publishing, the explorer, WebAssembly modules |
| An environment (`/api/v1/environments/{name}`) | The permission on everything, or on that environment | Reading its values (admin, auditor), changing them (admin) |
| The whole console | The permission on everything | Accounts, settings, the license, the support bundle, webhooks, Git sync, registering, moving and removing engines, verifying, pulling and exporting the audit trail |
| No engine in particular | The permission in any scope; the handler then checks the engines the request names, or answers with what the caller reaches | The engine list, environment names, scheduled reports, API tokens, the audit page, promotion, validating a text |
| An identity registry (from 0.11.0) | `operator` on everything, or on the registry (`operator@registry:<authority>`, the authority 1 to 64 letters, digits, `-` or `_`). An operator of an engine or an environment is not enough: other engines share the registry | Proposing, approving, rejecting and withdrawing registry decisions |

An engine outside every assignment answers `404`, in the same words as an id never used, and is in
no list; what the caller's roles could not do on any engine is `403`. In the tables below, a role
means that role in a scope that reaches what the call is about, and "admin" on a console-wide
call means `admin` on everything.

## API tokens

Other systems call the console's API with a token instead of a session: a SIEM pulling the audit
trail, a pipeline promoting configuration between environments, a monitoring script reading
status. Administrators create and revoke tokens on **Integrations** (`/integrations`); auditors
see the list.

### Calling the API with a token

```sh
# The pull API for the audit trail (audit:read)
curl -H "Authorization: Bearer sdt_…" "https://syncd.example.com/api/audit/events?after=0&limit=1000"

# Engines and one engine's status (engines:read)
curl -H "Authorization: Bearer sdt_…" https://syncd.example.com/api/v1/engines
curl -H "Authorization: Bearer sdt_…" https://syncd.example.com/api/v1/engines/1/status

# Start a reconciliation (runs:run); returns when it is done
curl -X POST -H "Authorization: Bearer sdt_…" -H 'Content-Type: application/json' \
  --data '{"kind":"reconcile"}' https://syncd.example.com/api/v1/engines/1/runs

# Promote a published version to another environment (configs:publish)
curl -X POST -H "Authorization: Bearer sdt_…" -H 'Content-Type: application/json' \
  --data '{"engine":"dev","version":7,"to":"prod","ticket":"CHG-12345"}' \
  https://syncd.example.com/api/v1/configs/promote
```

`syncd config promote dev/v7 --to prod --console https://syncd.example.com --token-file FILE`
makes the last call from the command line (see [Configuration as code](config-as-code.md)).

### How tokens work

- **Created with** a name, one or more scopes and, optionally, an expiry. The token (`sdt_` and 43
  characters: 32 random bytes, base64url) is shown **once**, in the response that creates it. The
  console keeps only its SHA-256 and its first four characters (for the list); the token is never
  written to a log, the audit trail or the session.
- **Limited, if wanted, to an environment or to engines** (from 0.5.0): `"environment": "test"`
  (its engines, and its values) or `"engines": ["hr-1", "hr-2"]` (those engines, by name). A
  limited token does nothing on the console as a whole (no audit pull or export, no Git sync), and
  an engine outside its limit does not exist for it (`404`). The limit follows an engine's rename.
- **Never more than its creator, now.** The creator must be an administrator of all the token
  reaches (everything, for a token without a limit), and each scope needs a role of the creator
  there (below), both to be granted and, at every use, to work. On **every use** the creator's
  account is read: an account that is gone or disabled refuses the token (`401`). Otherwise the
  token does no more than the creator's role assignments allow today, within its limit, so a
  demoted creator's token keeps its reads and loses its writes, and one whose creator was moved to
  another environment reaches nothing. A good answer is reused for a minute (and dropped when the
  account changes); a refusal never is.
- **A year at most.** `CONSOLE_API_MAX_TOKEN_LIFETIME` (`365d`) is the expiry of a token created
  without one, the most that may be asked for, and the age at which any token stops working; `0`
  removes the limit.
- **A creator who signs in through single sign-on must keep doing so** (from 0.5.1). Such a
  creator's token stops working (`401`) once they have not signed in for
  `CONSOLE_API_SSO_CREATOR_MAX_IDLE` (`35d`, counted from the token's creation at the earliest),
  and works again after their next sign-in. The identity provider decides who may use the console,
  and the console hears it only at a sign-in.
- **Refused** (`401`, `WWW-Authenticate: Bearer error="invalid_token"`) when unknown, revoked,
  past its expiry, when its creator is gone or disabled, from 0.5.1 when its single sign-on creator
  has not signed in for too long, or when `CONSOLE_API_TOKENS_ENABLED` is `false`.
- **Out of scope** (`403`, `WWW-Authenticate: Bearer error="insufficient_scope"`) for an endpoint
  its scopes do not cover, one its creator's role no longer allows, or one that stays with people.
  No token, whatever its scopes, can create or revoke tokens, manage accounts, settings, webhooks,
  environments, the license or scheduled reports, sign in by any method, approve a configuration or
  a WebAssembly module, simulate or preview a configuration, test connectors, use the object
  explorer, or download the support bundle. What a token saves or uploads is its creator's for
  four eyes (`accountable`): from 0.5.1 the creator cannot approve it.
- **Rate-limited** per token: `CONSOLE_API_REQUESTS_PER_MINUTE` (300). Beyond it, `429
  rate_limited` with `Retry-After` (seconds). The count is kept in each console process, so with
  several console replicas each allows that many.
- **Audited**: `api.token-created`, `api.token-revoked`, `api.token-refused` (at most once a
  minute per token, or per client address for a value that is no token at all), `api.request` for
  every request that changes something, and `api.token-used` once per token per hour for its
  reads. The actor is `api-token:<id>`, of type `service`.

### Scopes

| Scope | Needs the creator to be | Allows |
|---|---|---|
| `engines:read` | any role | The engines, their status, dead letters, quarantine, held changes, data quality, correlation suggestions, and the reconciliation report export. From 0.11.0 also assessments with their findings and masked reports, replays (their counts) and what the engine recorded, who looks after a waiting record, rejected suggestions, and registry proposals |
| `configs:read` | any role | Configuration versions, the running configuration, diffs, exports, packages, the environments' names, the Git sync status, and from 0.5.0 the engine's WebAssembly modules (list, review, download) |
| `configs:write` | designer or admin | Validate and save a configuration version, import one, start a Git sync, and from 0.5.0 upload a WebAssembly module (not publish, not approve). From 0.11.0 it is also needed, beside `runs:run`, to start a replay with a saved version |
| `configs:publish` | designer or admin | Publish a version, and promote one. Approval, when required, stays with people |
| `runs:run` | operator or admin | Start runs and drift checks, approve held deletions and changes, review groups, accept correlation suggestions, retry and discard dead letters, and from 0.5.0 check for unmanaged entries and adopt one. From 0.11.0 also start, cancel and expire assessments and replays, reject a suggestion and take that back, release a waiting record, and propose or withdraw a registry decision (approving stays with people; a token limited to engines or an environment decides on no registry) |
| `audit:read` | auditor or admin | The audit log, its verification, the pull API, the export and the outputs' status |
| `environments:read` | auditor or admin | From 0.4.1: the environments with their plain values, the names of their secret ones, and their engines. Before 0.4.1 `configs:read` read them; a script that reads values with a `configs:read` token needs this scope now |
| `governance:read` | governance administrator, auditor or admin | From 0.7.0. Governance: identities, systems, entitlements, assignments and their states, reports, the access search, and the [SCIM server](#scim-20-read-only). From 0.11.0 also a person's emergency hold and relationships and the emergency actions, from 0.12.0 how recent the readings are |
| `governance:write` | governance administrator or admin | From 0.7.0. Change governance: systems, entitlements, assignments, campaigns. From 0.11.0 also emergency actions, tasks of a hold, and ending a relationship |
| `governance:delegate` | governance administrator or admin | From 0.7.0. The Directory Services Portal: ask on a person's behalf, look entitlements up; everything `governance:request` allows |
| `governance:request` | governance administrator or admin | From 0.7.0. A service-desk tool: `GET /api/v1/governance/catalog`, `POST /api/v1/governance/requests` with `on_behalf_of` and a ticket, and `GET /api/v1/governance/requests/{id}` for the requests it made (see [Service-desk integration](service-desk.md)). From 0.8.0 the ticket is required (`400` without one), and `source: "dsp"` is refused (`400`) to any token but a `governance:delegate` one |
| `admin` | admin | Everything above |

The tables below give each endpoint's scope in the **Token** column; `—` means session only.

### Token settings

| Variable | Default | Meaning |
|---|---|---|
| `CONSOLE_API_TOKENS_ENABLED` | `true` | `false` refuses every token (`401`) without deleting any |
| `CONSOLE_API_MAX_TOKEN_LIFETIME` | `365d` | The longest a token lives (`<n>d`, `<n>h`); `0` removes the limit |
| `CONSOLE_API_SSO_CREATOR_MAX_IDLE` | `35d` | From 0.5.1: how long a token of an account that signs in through single sign-on works after the account's last sign-in (`<n>d`, `<n>h`); `0` for as long as the token lives |
| `CONSOLE_API_REQUESTS_PER_MINUTE` | `300` | Per token; `0` turns the limit off |

### Token administration

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/v1/admin/api-tokens` | admin, auditor | The tokens, newest first, without their values: name, prefix, scopes, limit (`environment` or `engines`), creator, created, expiry, last use, revoked. With the role on everything, all of them; else those limited to within what the role reaches |
| GET | `/api/v1/admin/api-tokens/scopes` | admin, auditor | The scopes, what each allows and the role it needs |
| POST | `/api/v1/admin/api-tokens` | admin of all the token reaches (session only) | Create: `{"name", "scopes": [...], "expires_at", "environment" or "engines": [...]}`; the answer holds the token, once |
| DELETE | `/api/v1/admin/api-tokens/{id}` | admin of all the token reaches (session only) | Revoke; the next use is refused. `404` for a token that reaches more than the caller administers |

## Signing in with a session

A browser, or a script that has no token, signs in as a console account and keeps the cookie:

```sh
curl -sS -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"username":"ops-bot","password":"..."}' \
  https://syncd.example.com/api/v1/auth/login
curl -sS -b cookies.txt https://syncd.example.com/api/v1/engines/1/status
curl -sS -b cookies.txt -X POST https://syncd.example.com/api/v1/auth/logout
```

- The cookie is `Secure` outside development mode, so call the API over HTTPS.
- With the consent banner on (`ENS_CONSENT_BANNER_ENABLED`, from 0.5.0), a script must first
  `POST /api/v1/auth/consent` and send the cookie it sets with the sign-in: every sign-in is
  refused (`403`) without an acknowledgement from the same client in the last 15 minutes. API
  tokens are not affected.
- Sessions end after 30 idle minutes and 12 hours (`CONSOLE_SESSION_IDLE_MINUTES`,
  `CONSOLE_SESSION_MAX_HOURS`). From 0.5.0 `ENS_SESSION_MAX_PER_USER` can limit an account's
  sessions, so a script's sign-in may end a person's oldest session. The per-address limit (20
  sign-ins in 5 minutes; from 0.5.1 an IPv6 client counts by its /64) and the account lockout
  (`ENS_LOCKOUT_*`) apply to scripts too.
- From 0.5.1 a request with `X-Syncd-Background: 1` (or `?background=1` on the status stream) is
  answered but does not count as activity: the web UI marks its own polls this way. A script that
  sends it lets its session reach the idle limit.
- A new account must change its one-time password before anything else works: sign in once and
  call `POST /api/v1/auth/password`.
- Prefer an API token for automation. With local sign-in limited to break-glass accounts, only
  those can sign in with a password, so a script then has no account to sign in as.

## Conventions

- Requests and responses are JSON (`Content-Type: application/json` on requests with a body). The
  largest body is 2 MB (a manual system's CSV import, 64 MiB;
  from 0.11.0 a parity comparison, 32 MiB; from 0.12.0 a request to the assistant, 24 KiB); a configuration may be at most 1 MiB.
  From 0.10.0 a request's headers must arrive within 30 seconds, and each part of its body within
  30 seconds of the one before (`CONSOLE_CLIENT_TIMEOUT_SECONDS`), and every response carries
  `x-request-id` (the one a proxy sent, when it is a plain token, else a new one), which the
  console's log lines for the request name. Exports and the pull API answer
  CSV, PDF, NDJSON or `tar.zst` as each says.
- Errors are `{"error": "<code>", "message": "<text>"}`:

| Status | `error` | When |
|---|---|---|
| 400 | `bad_request` | The request is not valid, the engine refused it as invalid, or a publish lacks a ticket matching `CONSOLE_PUBLISH_TICKET_PATTERN`. From 0.10.2 also a search or filter text with a NUL character (it was `500`), from 0.12.0 a NUL in an environment's value (it was `500`), a value the engine's environment lacks for a preview or connector check (the answer names it), a governance report as PDF of more than 20,000 rows, and a policy naming an entitlement that does not exist |
| 401 | `unauthenticated` | No session, or it has ended |
| 401 | `sign_in_failed` | Any failed sign-in, whatever the reason |
| 401 | `invalid_token` | An API token that is unknown, revoked, expired, turned off, or whose creator is gone or disabled. With `WWW-Authenticate: Bearer error="invalid_token"` |
| 401 | `wrong_credentials` | A self-service password change with a wrong user name or current password (the same answer for both). A terminated person gets it too, from 0.12.0 |
| 403 | `forbidden` | The caller's roles cannot do this on any engine (from 0.5.1 recorded as `access.denied` for a signed-in account, at most once a minute per session), the engine refused the call (its listener, or from 0.5.0 its [access tier](#access-tiers)), with the consent banner on a sign-in without an acknowledgement, a password change with a wrong current password (from 0.5.1 also any on a locked account), or from 0.5.1 a change made with the session cookie from another site. From 0.12.0 also a dry run, preview or connector check that would use a secret value of the environment, or read a file of the engine's host, that the running configuration does not already use the same way (see [Security](security.md#what-a-designer-can-reach)) |
| 403 | `insufficient_scope` | An API token outside its scopes, beyond its creator's role now, or on an endpoint for people. With `WWW-Authenticate: Bearer error="insufficient_scope"` |
| 403 | `password_change_required` | The account must set a new password first |
| 404 | `not_found` | No such engine, version, entity, webhook, report or endpoint; from 0.5.0 also an engine outside every assignment of the caller, or outside a token's limit; from 0.7.0 a person, account, entitlement, system or request outside a scoped governance administrator's scope (see [Governance](#governance)). From 0.12.0 also a malformed scheduled report id (it was `500`) |
| 409 | `conflict` | A name in use, a newer version saved meanwhile, the last admin or break-glass account, a simulation already running, a publish the pre-publish hook or the golden tests refused (with the reason), a promotion of a version never published, from 0.5.0 a publish the license does not allow (publishing blocked, or a pack the license lacks), and from 0.5.1 a publish that waited 150 seconds for another publish to the same engine, or an import of a running configuration that holds a secret value and does not parse. From 0.8.0 also the removal of an engine governance has records for, and the governance answers listed under [Governance](#governance). From 0.9.0 also an engine's `FAILED_PRECONDITION` (it was `503`), a direct correlation decision on a view with `correlation.four_eyes` (propose it instead), a record already in a waiting proposal, a CSV of decisions whose rows fail when checked again, and a correlation feature an engine before 0.9.0 lacks ("needs an engine of 0.9.0 or later"). From 0.10.2 also roles that changed since `assignments_were`, and an access request identical to one being submitted. From 0.11.0 also a termination or an end of a relationship whose previewed `revision` no longer holds. From 0.12.0 also what `updated_at_was` or `was` finds changed, a password changed or reset while the call ran |
| 410 | `gone` | From 0.7.0: a password reset link used already, or expired. From 0.11.0 also evidence of a replay whose result has expired, from 0.12.0 a reset link mailed before the person was terminated |
| 429 | `too_many_requests` | Over the sign-in or self-service limit (from 0.5.1 also the password change, which is held to the sign-in limit) |
| 429 | `assistant_busy` | From 0.12.0: the assistant's limits: one of the caller's requests already runs, as many run as may, or the day's tokens are used up. With `Retry-After` |
| 429 | `rate_limited` | An API token over its requests per minute, with `Retry-After` |
| 503 | `engine_unavailable` | The engine cannot be reached, failed, or is busy with a long operation |
| 503 | `busy` | From 0.8.1: the console did not get what the request needs in time, and nothing was changed; try again. An audited change that waits more than 10 s for the audit log's lock, a request that waits more than 10 s for a person's or an engine's row, and any request without a free database connection for 15 s. From 0.9.0 also a database deadlock or serialization failure (they were `500`), a fifth mismatch CSV export at once, deleting an escalation route whose tickets a pass holds for more than 5 s, a CSV check that cannot look its identity keys up within 2 minutes, and a first-load dry run with no answer within 540 s. From 0.10.0 also a password check (a sign-in, a password change) that waits more than 2 s for one of the four at a time ("too many passwords are being checked at once"; the lockout does not count it), a database statement past `CONSOLE_DB_STATEMENT_TIMEOUT_SECONDS` (60 s; "the console database could not answer in time"), and a third governance report built at once |
| 503 | `assistant_unavailable` | From 0.12.0: the assistant is off, stopped, or cannot be used now |
| 503 | `hook_unavailable` | The pre-publish hook did not answer, or from 0.5.1 answered with neither an allow nor a deny, and `CONSOLE_PUBLISH_HOOK_ON_ERROR` is `refuse` |
| 500 | `internal` | Anything else; details go to the console's log only |

- Lists are paged with a cursor: `before` / `next_before` (audit log, entity history), `after` /
  `next_after` (entities), or `after` / `next` (held changes, correlation suggestions, the pull
  API), with `limit`. From 0.7.0 the governance lists page with `after` / `next_after` too;
  their cursors are opaque strings: pass `next_after` back as received, and do not build or
  keep one (the format changed before the release, and may again).
- **Whether a list goes on, in a header.** From 0.11.0 `GET /api/v1/my/team` answers at most 500
  people, and `x-syncd-next-after` when more follow: pass it as `after`. From 0.12.0
  `x-syncd-truncated: true` marks a list that was cut and has no next page: the request catalog
  (200 roles, 500 entitlements: use `q`), an entitlement's members (10,000) and a role's members
  (5,000). Up to 0.11.0 such a list was cut without saying so.
- **A change made on what was read.** To have a change refused (`409`) when somebody else changed
  the same thing meanwhile, send back what was read: from 0.10.2 `assignments_were` on
  `PATCH /api/v1/users/{id}`; from 0.12.0 `updated_at_was` on
  `PUT /api/v1/environments/{name}`, and `was` on `PUT` of a governance policy, lifecycle rule,
  workgroup or governance scope. All are optional: without them the last write wins, as before.
- **Starting work twice.** Starting an assessment (from 0.11.0) and confirming a proposal of the
  assistant (from 0.12.0) need an `Idempotency-Key` header (for the assistant 1 to 200 visible ASCII
  characters): the same request with the same key gets the first one's answer.
- **A client that goes away.** From 0.12.0 a publish, a promotion, a password change and a
  password reset run to their end when the caller disconnects; read the state back before
  sending one again.
- `reveal=true` (or `"reveal": true` in a body) asks for sensitive attribute values. It needs a role
  in `CONSOLE_REVEAL_ROLES` (default `admin`) through an assignment that reaches the engine (from
  0.5.0 an entry there can carry a scope, `auditor@prod`), is audited, and is refused (and
  audited) otherwise. See [Security](security.md#sensitive-attributes-and-reveal).
- Calls that act on an engine go through to its control API; they wait for it, and are refused as
  busy while it runs a long operation. From 0.8.1 a full sync or a reconciliation takes saving a
  configuration, applying grants and inventory reads between its pages instead (from 0.9.0 also
  the correlation listings and, outside a full sync's recompute, correlation decisions and
  identity confirmations and erasures). The passive engine of an HA pair refuses commands,
  naming the active one.

**Roles** in the tables below: *any* is every signed-in role. Admins can do everything their
assignments reach.

### Public

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/system` | Version, development and FIPS mode, the single sign-on label, who may sign in locally, whether configuration approval is required, the banners, and the publish policy (the ticket pattern, whether a pre-publish hook is asked). From 0.5.0 also the SAML and certificate sign-in labels when configured, the consent banner's text when it is on, and the password policy for a new local password |
| GET | `/api/v1/self-service` | Whether the self-service password page is on, and from 0.4.1 the engine's policy for a new password (`min_length`, `min_classes`; absent when the engine cannot be asked; read at most once a minute) |
| POST | `/api/v1/self-service/password` | A person changes their own directory password: `{"login", "current_password", "new_password"}`. See [Self-service password change](#self-service-password-change) |
| POST | `/api/v1/password-reset/check`, `/api/v1/password-reset` | From 0.7.0: the public reset page, for a person with a link their manager (or a holder of `reset_passwords`) had mailed: the link's token in the body, never the URL. A link is good for 15 minutes and once (`410` used or expired, `404` unknown); limited per address. See [Password synchronisation](password-sync.md#forgotten-passwords-and-locked-accounts) |
| GET | `/api/openapi.json` | The OpenAPI document |
| GET | `/healthz` | `ok` while the console runs and its background tasks work. From 0.5.5, `503` with a plain-text body, `unwell` and a line per background task that is not working: `<task>: waiting to start again (<why>)`, `<task>: stopped N times in 10 minutes (<why>)`, or `<task>: <what keeps it from working>` (for example `webhook sender: its TLS configuration does not load: ...`). The tasks include `mail outbox`, `webhook sender`, `engine status watcher`, `scheduled reports`, `git sync`, `session purge`, `audit head log`, `audit retention` and `audit output <name>`. For monitoring |
| GET | `/livez` | New in 0.5.5: `ok` while the console serves requests, whatever its background tasks do. For liveness and readiness probes and load balancers; the Helm chart's probes use it |

### Sign-in and accounts

Session only.

| Method | Path | Role | Purpose |
|---|---|---|---|
| POST | `/api/v1/auth/consent` | none | From 0.5.0: acknowledge the notice-and-consent banner; every sign-in method refuses until this was called from the same browser in the last 15 minutes. Audited as `auth.consent`. 404 when no banner is configured |
| POST | `/api/v1/auth/login` | none | Sign in with a local account (`username`, `password`); sets the cookie, returns the account |
| POST | `/api/v1/auth/logout` | signed in | End the session |
| GET | `/api/v1/auth/me` | signed in | The account: from 0.5.0 its `assignments`, what it may do on the whole console (`global`) and somewhere (`anywhere`), pending password change, whether it may reveal somewhere |
| GET | `/api/v1/auth/session` | signed in | From 0.5.0: the current session (`started_at`, `method`: `password`, `oidc`, `saml` or `x509`), the account's sign-in before it (`previous_sign_in`: `at`, `method`, `ip`; absent on the first) and `failed_attempts`, the password sign-in attempts refused in between. From 0.5.1 refused (`password_change_required`) until a forced password change is done |
| GET | `/api/v1/auth/message-of-the-day` | signed in | From 0.5.0: `{"message": {"text", "set_by", "set_at"}}`, or `{"message": null}`. From 0.5.1 refused until a forced password change is done |
| POST | `/api/v1/auth/password` | signed in | Change the password (`current_password`, `new_password`); the one call open during a forced change. Signs out the account's other sessions. From 0.5.1 held to the sign-in limit per address (`429`), and a wrong current password counts toward the lockout (`403`, the account locked once it reaches it). From 0.12.0 `409` when the password was changed or reset while the call ran: that one stands |
| POST | `/api/v1/auth/password/skip` | signed in | Development mode only: keep the current password |
| GET | `/api/v1/auth/oidc/login` | none | Start single sign-on (`next`: where to go after); 404 when it is not configured. From 0.7.0 `fresh=true` asks the provider to have the person sign in again (`max_age=0`, `prompt=login`), and the callback then requires the ID token's `auth_time`: the proof a password reset needs (see [Single sign-on](single-sign-on.md#a-fresh-sign-in-for-a-password-reset)) |
| GET | `/api/v1/auth/oidc/callback` | none | Where the identity provider sends the browser back. See [Single sign-on](single-sign-on.md) |
| GET | `/api/v1/auth/saml/metadata` | none | From 0.5.0: the console's SAML metadata, to register it at the provider; 404 when SAML is not configured |
| GET | `/api/v1/auth/saml/login` | none | From 0.5.0: start a SAML sign-in (a redirect to the provider); 404 when it is not configured. From 0.7.0 `fresh=true` sends `ForceAuthn="true"`, and the assertion's `AuthnInstant` is then required |
| POST | `/api/v1/auth/saml/acs` | none | From 0.5.0: the assertion consumer service the provider posts back to; sets the cookie |
| POST | `/api/v1/auth/x509/login` | none | From 0.5.0: sign in with this connection's client certificate, or the one a trusted proxy passes on; 404 when certificate sign-in is not configured, 403 with the reason when the certificate is missing or refused |
| GET | `/api/v1/users` | admin | List accounts, each with its `assignments`, whether it is locked, and from 0.5.0 its last sign-in (`last_sign_in_at`, `last_sign_in_method`); from 0.10.0 `self_service_confirmed` and `person` (the directory login it is linked to, or `null`). From 0.8.1 paged by username: `limit` (1 to 1,000), `after` (the last username of the page before), `q` (in the username or display name, any case) and `scope` (accounts holding a role on a scope of this kind: `all`, `environment`, `engine`, `governance`); without them, every account, as before. From 0.11.0 `scope` also takes `registry` |
| POST | `/api/v1/users` | admin | Create a local account (`username`, `display_name`, and `assignments` (from 0.5.0: `[{"role": "operator", "scope": "environment", "name": "prod"}, ...]`) or `role`, short for one role on everything); returns its one-time password, shown once |
| PATCH | `/api/v1/users/{id}` | admin | Change the display name, assignments (or `role`), disabled flag or break-glass flag, or from 0.5.0 `"unlock": true` to lift a lock from failed sign-ins. For an account that signs in through single sign-on or a certificate, assignments set here last until its next sign-in. From 0.5.1 taking break-glass off a local account while local sign-in is limited ends its sessions. From 0.10.0 `self_service_confirmed` (`true` confirms that the username is the person's directory login, which self-service reset and unlock need; `false` withdraws it) and `person` (the directory login of the person the account belongs to, for four-eyes and "not your own" rules, at most 256 characters; `""` removes the link); both are audited in `user.update`. From 0.10.2 `assignments_were` (the assignments as read): `409`, and nothing changed, when the account's roles are others by now. From 0.11.0 an assignment may be `{"role": "operator", "scope": "registry", "name": "<authority>"}` |
| POST | `/api/v1/users/{id}/reset-password` | admin | Issue a new one-time password (local accounts only), unlock the account and end its sessions. From 0.5.5 the password is good for 7 days (as is the one `POST /api/v1/users` answers with), and the API tokens the account created are revoked |

### Settings

Session only.

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/api/v1/settings/sign-in` | admin | Who may sign in locally, whether single sign-on or certificate sign-in is configured, the break-glass accounts, and from 0.5.0 the sign-in policy in effect (read-only: the `ENS_*` settings decide it) |
| PUT | `/api/v1/settings/sign-in` | admin | `local_sign_in`: `everyone` or `break_glass` |
| PUT | `/api/v1/settings/config-approval` | admin | Configuration approval: `off` or `required` |
| PUT | `/api/v1/settings/banners` | admin | The top and bottom banners: text (up to 200 characters), background and text colours (at least 4.5:1 contrast) |
| PUT | `/api/v1/settings/message-of-the-day` | admin | From 0.5.0: `{"text": "…"}` sets the message of the day shown on the dashboard (plain text, up to 2,000 characters, no control characters but line breaks and tabs); no text, or only spaces, removes it. Audited as `settings.message_of_the_day`, with the text before and after |
| GET | `/api/v1/settings/config-signing-keys` | admin | From 0.5.0: the public halves of the console's configuration signing keys, for `engine.config_signing_keys` (see [Security](security.md#signed-configurations)). Rotation is done on the console's host |
| GET | `/api/v1/admin/notices` | admin | From 0.5.0: settings that name an engine that is not registered (`CONSOLE_SELF_SERVICE_ENGINE`, `CONSOLE_CONFIG_GIT_ENGINES`) |
| GET | `/api/v1/settings/assistant` | admin | From 0.12.0: the assistant's switch, limits and use today |
| PUT | `/api/v1/settings/assistant` | admin | From 0.12.0: the most the assistant may do on every console of this database. It never allows more than a console's own settings. `409` when changed since the `revision` given. See [Assistant](assistant.md#stopping-it) |

### Engines

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/engines` | any | `engines:read` | The registered engines the caller's assignments reach, with their environment, `certificate_expires_at` (when the console's client certificate for the engine expires; mTLS only), and from 0.5.0 `permissions` (what the caller may do on each) and `can_reveal` |
| POST | `/api/v1/engines` | admin | — | Register an engine: `name`, `address` (`host:port` of `api.listen`, or `unix:` and the absolute path of the engine's `api.control_socket`), `environment` (`default` for a new engine; from 0.4.1, with `replace`, the engine keeps its environment unless one is given), and for mTLS `server_ca_pem`, `client_cert_pem`, `client_key_pem` (the key is stored encrypted and never returned). Checks that it answers unless `verify` is false. `replace: true` replaces the address and credentials of an engine with that name, keeping its id and versions. A name whose stored client key the master key no longer opens is refused with that reason unless `replace` is set (audited as `engine.re-registered`) |
| PATCH | `/api/v1/engines/{id}` | admin | — | Move an engine to another environment (`{"environment": "prod"}`). What it runs is not touched: the next publish renders for the new environment |
| DELETE | `/api/v1/engines/{id}` | admin | — | Remove the registration (the engine keeps running); `204`. From 0.8.0 an engine governance acts through or keeps records for is refused (`409`, naming what is in the way and how to force it). `force=true` with `confirm=<the engine's name>` removes it all the same, with a session only, erasing those records: `200` with what was erased, counted, and one `engine.remove` audit event with `forced: true`; a missing or wrong name is `400`. The grants already at the engine stay there. See [Governance](governance.md#removing-an-engine) |
| GET | `/api/v1/engines/{id}/status` | any | `engines:read` | The engine's status: sources, publications (with held changes, report mode, leavers by stage, groups), targets, counters, timers, history, backups, HA role, password delivery (from 0.4.1 also per publication, and `keys_sealed`), quarantined entities, unmatched records per view, rule packages, the environment, the process's CPU and memory (Linux only), and from 0.4.1 `runs` (runs ended since the engine started, and the last one) and `self_service` (the self-service password policy). From 0.5.0 also who applied the running configuration and whether it was signed (`config_applied`), the control API's access mode (`access`), the license, each publication's unmanaged entries, the password keys and agents, and the HA pair's snapshot and password-queue figures. From 0.11.0 also the engine's `health` (`healthy`, `catching_up`, `held` or `manual`), `recovery`, `writes` and `registries`, per source `failing_since_micros`, `rereadable` and `transfer`, per target `transfer`, and per publication `view` and `unknown_outcomes` |
| GET | `/api/v1/engines/{id}/status/stream` | any | — | Server-sent events: a `status` event every second, an `error` event if the engine goes away. Ends when the session does. From 0.5.1 `background=1` (what the web UI sends) keeps opening it from counting as activity |
| GET | `/api/v1/engines/{id}/dead-letters` | any | `engines:read` | Failed exports waiting (`publication`, `limit`) |
| GET | `/api/v1/engines/{id}/quarantine` | any | `engines:read` | Entities whose exports a failing rule (`on_error: quarantine`) holds back (`view`, `limit` up to 500) |
| GET | `/api/v1/engines/{id}/held` | any | `engines:read` | A publication's held changes: what a change window, a threshold or a canary holds, or what report mode would write (`publication`, `kind`, `reason`, `after`, `limit`). See [Change safety and lifecycle](change-safety.md) |
| POST | `/api/v1/engines/{id}/runs` | operator | `runs:run` | `{"kind": "reconcile" \| "full_sync", "publication": ...}`; returns when done. From 0.9.2 also `"kind": "push"`, with `create_containers` (create the missing parents of the entries, whatever the publication says): the publication (or every one) is reconciled, then every entry it exported is written to its target again in full (`syncd push`; see [User guide](user-guide.md#run-operators)). Audited as `engine.run` with the kind |
| POST | `/api/v1/engines/{id}/approvals` | operator | `runs:run` | `{"scope": ...}`, as the status lists it. Lets deletes over a deletion threshold through once; with `publication <name>`, also the changes its change window (overdue), its modification or add threshold, or a failed canary holds. It takes no decision id: unusual changes held for a [decision](change-safety.md#holding-unusual-changes) (from 0.11.0) are approved or rejected with `syncd approve` and `syncd reject` on the command line |
| POST | `/api/v1/engines/{id}/groups/review` | operator | `runs:run` | `{"publication", "group"}`: a computed group's expiry and review clocks start again, and an expired group comes back |
| POST | `/api/v1/engines/{id}/drift-check` | operator | `runs:run` | Read a publication's entries (or every checking publication's) back from the target now |
| POST | `/api/v1/engines/{id}/unmanaged/check` | operator | `runs:run` | From 0.5.0: look in a publication's target (`{"publication"}`, or every one's) for entries the engine does not manage and members of privileged groups no rule accounts for. Reads the target and writes nothing there; the result is in the status |
| POST | `/api/v1/engines/{id}/unmanaged/adopt` | operator | `runs:run` | From 0.5.0: `{"publication", "dn", "entity_id"}`: make an entry already in the target the entry of an entity that has none in the publication yet (moved to the entity's DN when it is elsewhere, given the exported attributes, managed from then on) |
| POST | `/api/v1/engines/{id}/dead-letters/retry` | operator | `runs:run` | Export dead letters again now (all, a publication's, or one entity's) |
| POST | `/api/v1/engines/{id}/dead-letters/discard` | operator | `runs:run` | Remove one dead letter without retrying it (`publication`, `entity_id`). From 0.9.3 `"all": true` removes every dead letter of `publication` (of every publication when it is left out), or with `error_contains` those whose last error contains that text; nothing is written to the target, and those a failed push still owes in full and those waiting for their initial password are kept and counted |
| GET | `/api/v1/engines/{id}/password-agents` | admin (`manage_passwords`) | — | From 0.7.0: the engine's capture agents, with their sources, enrollment, certificate expiry, last seen and counts |
| POST | `/api/v1/engines/{id}/password-agents` | admin (`manage_passwords`) | — | From 0.7.0: add a capture agent, or a new enrollment token for one: the token is in the answer, once, with the agent CA's certificate. Audited as `password.agent.added` |
| POST | `/api/v1/engines/{id}/password-agents/{name}/bind` | admin (`manage_passwords`) | — | From 0.7.0: the sources the agent may submit changes for (`password.agent.bound`) |
| POST | `/api/v1/engines/{id}/password-agents/{name}/revoke` | admin (`manage_passwords`) | — | From 0.7.0: revoke the agent; its certificate is refused from then on (`password.agent.revoked`) |

Registrations are audited as `engine.register`, replacements and environment moves as
`engine.update`, and a replacement over a client key the master key no longer opens as
`engine.re-registered`. From 0.4.1, `syncd-console admin rename-engine` (which the Helm chart runs
when HA is turned on) renames a registration, keeping its id, and is audited as `engine.renamed`
(see [Admin guide](admin-guide.md#syncd-console-admin-rename-engine)). Operator calls are
audited with their request and outcome (`engine.run`, `engine.approve_deletions`,
`engine.check_drift`, `engine.check_unmanaged`, `engine.adopt_entry`, `engine.dead_letters.retry`,
`engine.dead_letters.discard`, and the group review), from 0.5.0 with the assignment the call was
allowed under (`details.assignment`).

### Correlation

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/engines/{id}/views/{view}/unjoined` | any | — | Correlation review: records that joined no entity, with the entities their join keys match |
| GET | `/api/v1/engines/{id}/correlation/suggestions` | any | `engines:read` | Correlation assistance: a view's unjoined records, each with scored candidate entities (`view`, `source`, `after`, `limit`, `reveal`). Nothing is joined |
| POST | `/api/v1/engines/{id}/correlation/accept` | operator | `runs:run` | `{"view", "decisions": [...]}`: join several records as decided, in one transaction on the engine, with an outcome per decision. Audited as `correlation.accepted` |
| GET | `/api/v1/engines/{id}/correlation/assignments` | any | `engines:read` | From 0.11.0. The waiting records of a view that somebody looks after (`view`, `owner`, `after`, `limit` up to 500; `next_after`) |
| POST | `/api/v1/engines/{id}/correlation/assignments` | operator, signed in | — | From 0.11.0. Look after a waiting record. `409` when somebody else does, unless `take_over`. Audited as `correlation.assignment.assigned` |
| POST | `/api/v1/engines/{id}/correlation/assignments/remove` | operator | `runs:run` | From 0.11.0. Nobody looks after the record any more; `204`. Audited as `correlation.assignment.released` |
| GET | `/api/v1/engines/{id}/correlation/rejections` | any | `engines:read` | From 0.11.0. A view's rejected suggestions, newest first (`view`, `source`, `after`, `limit`) |
| POST | `/api/v1/engines/{id}/correlation/rejections` | operator | `runs:run` | From 0.11.0. Reject a suggestion: the console no longer makes it while the evidence is the same. Nothing changes on the engine, so it needs no four-eyes; to keep a record off an entity for good, unjoin it. Audited as `correlation.suggestion.rejected` |
| POST | `/api/v1/engines/{id}/correlation/rejections/remove` | operator | `runs:run` | From 0.11.0. Take a rejection back; `204`. Audited as `correlation.suggestion.restored` |
| POST | `/api/v1/engines/{id}/views/{view}/key-profile` | designer | — | From 0.11.0. How well each source field would do as a join key: records with a value, distinct, shared and stale values, and why each is proposed or not. Never shows a compared value. It reads the whole store and takes the engine's one slot for simulations and dry runs |
| POST | `/api/v1/engines/{id}/views/{view}/joins` | operator, signed in | — | Join a source record to an entity, whatever the join rules say. From 0.9.0 with `reason` (required where the view requires one); 409 under `correlation.four_eyes` |
| POST | `/api/v1/engines/{id}/views/{view}/unjoins` | operator, signed in | — | Take a record off its entity and keep it from joining that entity again. From 0.9.0 with `reason`, and `new_identity` (a split: an entity of its own at once, pinned; audited as `correlation.split`); 409 under `correlation.four_eyes` |
| POST | `/api/v1/engines/{id}/views/{view}/unjoins/preview` | operator | `runs:run` | From 0.9.0. What unjoining or splitting a record would do to the identities, checked by the engine; changes nothing |
| POST | `/api/v1/engines/{id}/views/{view}/projections` | operator, signed in | — | From 0.9.0. Give a waiting record (ambiguous, conflict) of a projecting source an entity of its own; refused for a record held for its resolver or a requirement, and (409) under `correlation.four_eyes`. Audited as `correlation.new_entity` |
| POST | `/api/v1/engines/{id}/views/{view}/identities/{key}/confirm` | operator, signed in | — | From 0.9.0. Confirm an identity key that records wait on as `reused` (`{"reason"}`, required where the view requires one): they are its person after all, the key takes their fingerprint and they go on. 409 under `correlation.four_eyes` (propose `confirm_key` instead), 400 for a view that keeps no identity keys. Audited as `correlation.confirm_key` |
| GET | `/api/v1/engines/{id}/correlation/proposals` | any | `engines:read` | From 0.9.0. Proposed decisions, newest first, with their state (`pending`, `applying`, `applied`, `failed`, `unknown`, `rejected`, `withdrawn`, `expired`); expired ones are marked first |
| POST | `/api/v1/engines/{id}/correlation/proposals` | operator | `runs:run` | From 0.9.0. Propose a decision under four-eyes: `view`, `kind` (`join`, `new_identity`, `unjoin`, `split`, `batch` or `confirm_key`), the record (`source`, `anchor_key`), `entity_id`, a batch's `decisions` (at most 1,000), a confirmation's `key`, and `reason` (required). Checked by the engine first (a dry run); 409 for a record already in a waiting proposal or an engine before 0.9.0. Audited as `correlation.proposal.proposed` |
| POST | `/api/v1/engines/{id}/correlation/proposals/{pid}/approve` | operator, signed in | — | From 0.9.0. Approve as someone other than the proposer: the console signs the approval with its configuration signing key and the engine applies it. Audited as `correlation.proposal.approved` |
| POST | `/api/v1/engines/{id}/correlation/proposals/{pid}/reject` | operator, signed in | — | From 0.9.0. Reject, as someone other than the proposer, with a note. Audited as `correlation.proposal.rejected` |
| POST | `/api/v1/engines/{id}/correlation/proposals/{pid}/withdraw` | the proposer | `runs:run` | From 0.9.0. Audited as `correlation.proposal.withdrawn` |
| POST | `/api/v1/engines/{id}/correlation/csv` | operator | `runs:run` | From 0.9.0. Check a CSV of decisions (`view`, `csv`; at most 1 MiB and 1,000 rows): each row read, its identity key looked up, the whole checked by the engine as a dry run. Nothing is applied. Audited as `correlation.csv.checked` |
| POST | `/api/v1/engines/{id}/correlation/csv/{upload}/apply` | operator | `runs:run` | From 0.9.0. Apply a checked CSV with no errors (`reason`), checked again first; under four-eyes it becomes one batch proposal. Refused for an upload applied or proposed already, and after a day. Audited as `correlation.csv.applied` |
| GET | `/api/v1/engines/{id}/correlation/csv/{upload}/report` | any | `engines:read` | From 0.9.0. The checked rows and their outcome, as CSV, with the formula guard |
| GET | `/api/v1/engines/{id}/correlation/escalations` | any | `engines:read` | From 0.9.0. The tickets of the engine's waiting records, newest first (at most 500): state, attempts, last error |
| POST | `/api/v1/engines/{id}/views/{view}/rebuild` | designer | — | From 0.9.3. Rebuild the view's correlation from scratch: the engine forgets the view's entities, joins and unjoins made by hand, waiting records, identity ledger and the registry's answers for its sources, restarts, and correlates every record again under the rules as they are. An entity keeps its id when the record that projected it projects again; the view's publications hold their deletes until approved. Answers with the engine's `RunResult` once the rebuild is under way. Audited as `engine.view.rebuild` |

0.9.3 adds the rebuild, for configuration editors with a session (as publishing is), not
an API token: it is the console's form of `syncd correlation rebuild --view <view>`; see
[User guide](user-guide.md#correlation-review-enginesidcorrelation). 0.9.2, 0.9.4 and 0.10.0 add
no route here. 0.9.1 adds no route here. The engine's new commands for the registry and for one
record (`syncd resolver ask`, `syncd correlation explain`, the rehearsal `syncd dry-run
existing`) are **not exposed by the console**: they are the command line's (the control API's
`ResolverAsk`, `ExplainRecord` and `ExistingDryRun`), and the engine page's Resolvers card
shows the totals and each resolver, not the lines per source.

From 0.11.0 a suggestion also carries who looks after the record (`assignment`), its waiting
`proposal` and `ticket`, and the entities `rejected` for it; a suggested entity carries its
`evidence`. How the workbench uses them is in
[Master user record](master-user-record.md#correlation-workbench).

From 0.9.0 the unjoined records and the suggestions carry each record's reason
(`registry`, `no-match`, `ambiguous`, `conflict`, `reused`, `duplicate`, `require:<name>`), are
filtered by it, and give when the record began to wait. The four-eyes decisions, the CSV of
decisions and their limits are in [Master user record](master-user-record.md#escalation). See
[Reports, lineage and data quality](reports-and-data-quality.md) for the suggestions.

### Escalation routes

From 0.9.0. Administrators of everything, with a session only: no API token. A route sends the
records waiting for a reason to a ticket adapter, one ticket per record and episode, closed once
the record no longer waits (see [Tickets](master-user-record.md#tickets)).

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/api/v1/escalation-routes` | admin | The routes |
| POST | `/api/v1/escalation-routes` | admin | `{"reason", "adapter_id", "engine_id", "view", "min_age_seconds", "max_per_hour", "include_anchor"}`: `reason` one of `no-match`, `ambiguous`, `conflict`, `registry`, `reused`, `require`; `min_age_seconds` 0 to 90 days; `max_per_hour` 1 to 1,000 (30). Audited as `escalation.route.created` |
| DELETE | `/api/v1/escalation-routes/{rid}` | admin | Remove a route and close its tickets in the same transaction; 503 when a pass holds them for more than 5 s. Audited as `escalation.route.deleted` |

### Configuration versions

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| POST | `/api/v1/configs/validate` | designer | `configs:write` | Compile a configuration (`yaml`, optional `environment` to render it for) with the engine's compiler and run its test cases, without saving. From 0.12.0 the test cases are stopped after 30 seconds, and a check that waits more than 45 seconds for its turn answers `503`; so do saving and publishing |
| GET | `/api/v1/engines/{id}/configs` | any | `configs:read` | The engine's versions, newest first (from 0.5.5 a page of them with `limit`, 1 to 1000, and `before`, the last version of the page before; every one without `limit`), with their status (`draft`, `publishing`, `published`, `superseded`), source (`console`, `git`, `promotion`), ticket, note and hook decision, the environments that run the same text, and from 0.5.1 `accountable`: the person four eyes compares the approver with (who saved it, the creator of the API token that saved it, or the account of the Git commit's author; absent when no account has the commit's address) |
| POST | `/api/v1/engines/{id}/configs` | designer | `configs:write` | Save a new version (`yaml`, `comment`, `latest_seen`). It must compile; 409 if a newer version was saved since `latest_seen` |
| GET | `/api/v1/engines/{id}/configs/running` | any | `configs:read` | What the engine runs now, from 0.5.1 with its environment's secret values masked (`<secret name>`): those it has now, and those sent with the engine's publishes. **0.5.0 returned them in clear** |
| POST | `/api/v1/engines/{id}/configs/import` | designer | `configs:write` | Save what the engine runs as a new version. From 0.5.1 its secret values go back to being placeholders (`{{ env.name }}`) and modules' bytes are left out (their pins stay); `409` when it holds a secret value but does not parse |
| GET | `/api/v1/engines/{id}/configs/{version}` | any | `configs:read` | One version, with its YAML |
| GET | `/api/v1/engines/{id}/configs/{version}/diff` | any | `configs:read` | Against `against` (a version number, or `running`; default the previous version): the unified diff and the semantic diff (`semantic`, `summary`), rendered for the engine's environment, or `environment=<name>`, or `environment=` for the texts as saved. Secret values are masked; from 0.5.1 against `running` too, whatever the environment asked for |
| GET | `/api/v1/engines/{id}/configs/{version}/packages` | any | `configs:read` | The version's rule packages, with their functions |
| POST | `/api/v1/engines/{id}/configs/{version}/rules/preview` | designer | — | From 0.10.0. A computed attribute previewed as `POST /api/v1/rules/preview` does, with the version's own rule packages, which the console reads itself (their WebAssembly modules included) and keeps a minute for the next preview: the body is the rule, its `inputs`, `lookups` and `multi_valued`, without packages. The Studio uses it. From 0.12.0 previews run one at a time and are stopped after 5 seconds; one that waits more than 30 seconds answers `503` |
| POST | `/api/v1/engines/{id}/configs/{version}/packages/check` | any | `configs:read` | Compare each package read from a file with the file at the Git branch head now |
| POST | `/api/v1/engines/{id}/configs/{version}/simulate` | designer | — | Dry-run the version on the engine: what each target would receive (`samples`, `reveal`). Nothing is applied. On the engine it needs the `operate` tier from 0.11.0 (`read` before). From 0.12.0 a secret value of the environment reads `<secret name>` wherever the engine does not run it already, and a note says so |
| POST | `/api/v1/engines/{id}/configs/{version}/first-load` | designer | — | From 0.9.0. The [first-load dry run](master-user-record.md#the-first-load-dry-run) of the version on the engine (`samples`, `skip_targets`): every source read and the registry asked, read-only. One at a time per engine; 503 after nine minutes. Audited as `config.first_load.started` and `config.first_load`. From 0.12.0 `403` when a connector would use a secret value on a server the engine does not already use it with |
| POST | `/api/v1/engines/{id}/configs/{version}/compare-rules` | designer | — | From 0.11.0. Compare the version's join rules with the running ones on a scratch copy of the store: what each joins, merges and splits, merges of people known to be different, precision and recall when labelled pairs are given, and what would change at each target. Writes and approves nothing |
| POST | `/api/v1/engines/{id}/configs/{version}/approve` | designer | — | Approve a version for publishing, as someone other than its author: from 0.5.1 not its `accountable` person either (`403`) |
| POST | `/api/v1/engines/{id}/configs/{version}/publish` | designer | `configs:publish` | Publish, with an optional body `{"ticket", "note"}`: rendered for the engine's environment, checked against the ticket pattern, approval, test cases, the license (from 0.5.0) and the pre-publish hook, then signed by the console (from 0.5.0) and sent; the engine validates, saves, reloads and runs a full sync. Returns once the engine runs it (up to 60 seconds). With Git sync, the golden-file tests in the repository (`tests/golden` beside the configuration) run too, and a failure refuses the publish (409). From 0.5.0 they are read at the **version's own Git commit**, not the branch head; a version saved before 0.5.0 is checked at the branch head, with a note. From 0.5.1 tests that cannot be read from Git count as failing. This covers Git auto-publish and promotion as well. From 0.5.1 one publish to an engine runs at a time, across consoles sharing the database; one that waits more than 150 seconds for another is refused (409). From 0.7.0 a version whose password settings (the `passwords` block, or a publication's) differ from the version published before needs `manage_passwords` on the engine (an admin) with a session: a designer or a token is refused (`403`); promotion is held to the same. From 0.12.0, after a console died in the middle of a publish, others to the same engine are held back 2 minutes at most (10 before) |
| POST | `/api/v1/configs/promote` | designer | `configs:publish` | `{"engine", "version", "to", "ticket", "note", "dry_run"}`: publish a version published on one engine to every engine of another environment, each through its own gates. The caller's roles must let it read the source engine and publish to every engine of the target environment: a promotion is not carried out in part (from 0.5.1 the refusal counts the engines the caller cannot see, rather than naming them). From 0.5.0 `"dry_run": true` only shows what would happen (the same checks of the caller's roles, each target engine's diff summary), saving, publishing and recording nothing: the console's **Promote** button shows it before the caller confirms. The answer lists each engine's outcome; 409 when the version was never published or no engine runs in that environment |
| GET | `/api/v1/engines/{id}/configs/{version}/export` | any | `configs:read` | An export file of the version (without the `engine` and `api` sections), with a SHA-256 of the configuration. From 0.5.1 a version with `{{ env.* }}` placeholders can be exported, the placeholders kept |
| POST | `/api/v1/engines/{id}/configs/import-file` | designer | `configs:write` | Import an export file as a new draft, keeping this engine's `engine` and `api` sections (from 0.5.1 with their secret values put back as placeholders); returns what the host must provide. From 0.5.1 checked as a save is: rendered for the engine's environment, packages and modules read (a module written into the file is refused), the license and the size limit |
| POST | `/api/v1/engines/{id}/connectors/test` | designer | — | Connect with one connector of a candidate configuration (`yaml`, `connector`). From 0.12.0 rendered for the engine's environment first: `400` for a value it lacks, `403` for a secret value or a file the running configuration does not use the same way |
| POST | `/api/v1/engines/{id}/connectors/discover` | designer | — | List what a connector holds, a container's fields, or sample records (`reveal` for sensitive values; from 0.5.1 refused when its audit record cannot be written). From 0.12.0 refused as a connection test is |
| POST | `/api/v1/engines/{id}/preview` | designer | — | Run a candidate configuration over a sample of source records: the entities it makes and what each publication would write. From 0.12.0 rendered and masked as a simulation is |

Saves, imports, exports, approvals, simulations, previews, connector checks, publishes and
promotions are audited (`config.*`, `connector.*`). See [Configuration as code](config-as-code.md)
for environments, promotion and Git sync, and [Security](security.md#the-pre-publish-hook) for the
pre-publish hook.

### WebAssembly modules

From 0.5.0 rule packages can carry custom functions compiled to WebAssembly (see
[Computed attributes and rules](rules.md)). The console keeps a store of modules per engine; a
package names a module by its SHA-256 and the console fills the approved module in when it checks
and publishes the configuration.

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/engines/{id}/wasm-modules` | any | `configs:read` | The modules uploaded for the engine, newest first; from 0.5.1 each with `accountable` (the uploader, or the creator of the API token that uploaded it) |
| POST | `/api/v1/engines/{id}/wasm-modules` | designer | `configs:write` | Upload a module (`{"name", "module"` (the bytes, base64, at most 1 MiB)`, "comment"}`): checked as the engine checks it (no imports, the ABI's exports, a manifest of its functions, the FIPS policy), kept by its SHA-256, audited as `wasm_module.upload`. Used only once someone else approves it |
| GET | `/api/v1/engines/{id}/wasm-modules/{sha256}` | any | `configs:read` | The review: name, size, hash, the functions and their signatures, and how it differs from the previous upload of the same name |
| GET | `/api/v1/engines/{id}/wasm-modules/{sha256}/download` | any | `configs:read` | The module itself, for review |
| POST | `/api/v1/engines/{id}/wasm-modules/{sha256}/approve` | designer | — | Approve a module, as someone other than its uploader, and from 0.5.1 than the creator of the API token that uploaded it (the database refuses an approval by either, and an approval cannot be changed). Audited as `wasm_module.approve` |

In FIPS mode the console refuses modules unless `SYNCD_FIPS_ALLOW_WASM_FUNCTIONS=true` (see
[FIPS 140-3 and DISA STIG](fips-and-stig.md#what-changes-in-fips-mode)).

### Environments and Git sync

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/environment-names` | any | `configs:read` | From 0.4.1: the environments' names (those with saved values, and those an engine runs in), for the Compare tab and the publish dialog; from 0.5.0 only those the caller's assignments name or whose engines it reaches |
| GET | `/api/v1/environments` | admin, auditor | `environments:read` | The environments with their values, and the engines that run in each. Before 0.4.1 any role, or `configs:read`, could read them |
| GET | `/api/v1/environments/{name}` | admin, auditor | `environments:read` | One environment. A secret value shows as `{"secret": true}`, never its value |
| PUT | `/api/v1/environments/{name}` | admin | — | Replace its values: `{"values": {"hr_host": {"value": "..."}, "hr_password_file": {"value": "...", "secret": true}}}`. A secret value is sealed with the master key; a `PUT` that leaves its value out keeps it. Audited as `environment.changed` (the keys, never the values). From 0.12.0 `updated_at_was` (its `updated_at` as read): `409` when it was changed since |
| DELETE | `/api/v1/environments/{name}` | admin | — | Remove its values; refused while an engine runs in it |
| GET | `/api/v1/config-git` | any, on everything | `configs:read` | What the console last saw of the Git repository: last commit, sync time, last error |
| POST | `/api/v1/config-git/sync` | designer, on everything | `configs:write` | Fetch and take in new commits now; 409 when Git sync is not configured |

### Object explorer and lineage

Session only.

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/api/v1/engines/{id}/views/{view}/entities` | any | Search a view's entities (`text`, `attribute`, `after`, `limit`, `random`, `reveal`) |
| GET | `/api/v1/engines/{id}/views/{view}/entities/{entity}` | any | One entity: merged attributes and where each came from, its source records, what each target received |
| GET | `/api/v1/engines/{id}/views/{view}/entities/{entity}/history` | any | The entity's history, newest first |
| POST | `/api/v1/engines/{id}/entities/{entity}/lineage/export` | any | `?view=&format=json\|pdf[&reveal=true]`: everything the engine knows about the entity, as a file. Audited as `data.exported` (and `explore.reveal` with `reveal`) |
| GET | `/api/v1/engines/{id}/views/{view}/identities/{key}` | any | From 0.9.0. One identity of the view's ledger by its key (a MUID): state, entities, records, events, and its entity's values now with the provenance of each (`reveal`) |
| GET | `/api/v1/engines/{id}/views/{view}/identities/{key}/history` | any | From 0.9.0. The identity's timeline, newest first, across the keys merged into it |
| GET | `/api/v1/engines/{id}/views/{view}/identities/{key}/at` | any | From 0.9.0. The identity at an instant, rebuilt from the entity history |
| GET | `/api/v1/engines/{id}/views/{view}/identities/{key}/entity` | any | From 0.9.0. The entity of an active identity, as the entity route gives it; 404 for a key the ledger does not have, 409 for one retired or merged |
| GET | `/api/v1/engines/{id}/views/{view}/mismatches` | any | From 0.9.0. A page of the view's source mismatch report (`attribute`, `after`, `limit`, `reveal`). From 0.11.0 `entity` gives one entity's mismatches; each carries `reason` and `reason_text`: why the entity holds the value it does |
| POST | `/api/v1/engines/{id}/views/{view}/mismatches/export` | any | From 0.9.0. The report as CSV, at most 100,000 entities, streamed; anchors only with `reveal`. At most four at once (503). Audited as `data.exported` before a byte is sent. From 0.12.0 a file cut at 100,000 entities ends with a row that says so |
| GET | `/api/v1/engines/{id}/views/{view}/duplicates` | any | From 0.9.0. Records of the view's sources (those with `duplicates`) sharing a join key with another record of the same source, a page at a time (`after`, `next`) |

Every search and entity view is audited (`explore.search`, `explore.entity`, `explore.history`,
`explore.unjoined`, `explore.reveal`, `correlation.join`, `correlation.unjoin`; from 0.9.0
`explore.identity`, `explore.mismatches` and `explore.duplicates`). From 0.9.0 an entity's merged
attributes carry the survivorship `strategy` that chose each value and the `anchor` of the record
it came from (left out when the anchor is sensitive and not revealed), and the search takes an
identity key. From 0.10.0 each attribute change of an entity's or an identity's history, and of
a lineage export, carries `partial`: when true, `before` holds only the values that went and
`after` only those that came (a large group's members), not both whole lists.

### Replay and explain

From 0.11.0. What the engine records and how to use it is in [Replay](replay.md).

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/engines/{id}/views/{view}/entities/{entity}/explain` | any | — | Why an entity is as it is over an interval (`from`, `to`, `reveal`). Audited as `explore.explain` |
| POST | `/api/v1/engines/{id}/views/{view}/entities/{entity}/evidence` | any | — | The evidence for one entity over an interval as a file (`from`, `to`, `replay`, `reveal`). `410` when the replay's result has expired. Audited as `data.exported` |
| GET | `/api/v1/engines/{id}/replay-coverage` | any | `engines:read` | What was recorded of an interval (`from`, `to`), and the base copy a replay would start from |
| GET | `/api/v1/engines/{id}/replays` | any | `engines:read` | The replays, newest first, without their differences |
| POST | `/api/v1/engines/{id}/replays` | operator | `runs:run` | Start a replay; `202`. With a candidate version the caller must also be a designer, a token also hold `configs:write`. `409` when the record cannot replay the interval, it changed since the fingerprint, or another replay runs. After a `503` list the replays before starting another: the engine may have started it. Audited as `engine.replay.start` |
| GET | `/api/v1/engines/{id}/replays/{replay}` | any | `engines:read` | One replay, its progress or result (`view`, `entity`). A token gets the counts, not the differences; `hidden_for_caller` says when a revealed result is kept from a reader who may not reveal. Audited as `engine.replay.read` |
| POST | `/api/v1/engines/{id}/replays/{replay}/cancel` | operator | `runs:run` | Audited as `engine.replay.cancel` |
| POST | `/api/v1/engines/{id}/replays/{replay}/expire` | operator | `runs:run` | Delete an ended replay's result now; `409` while it runs. Audited as `engine.replay.expire` |

### Identity registry

From 0.11.0, for engines that use syncd's own registry (see
[Master user record](master-user-record.md#own-registry)). Every decision takes two people: one
proposes, another operator of the registry approves, and the console signs the approval for the
engine (see [Stewards](master-user-record.md#stewards)).

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/registries` | admin | — | The registries the engines use, as each engine last reported them, to give somebody a role on one |
| GET | `/api/v1/engines/{id}/registry/person` | any | — | A person by identifier or alias (`resolver`, `identifier`): anchors, aliases, merges, reviews, events, decisions, and what holds the identifier now |
| GET | `/api/v1/engines/{id}/registry/reviews` | any | — | The registry's reviews, oldest first (`resolver`, `all`, `after`, `limit`) |
| GET | `/api/v1/engines/{id}/registry/proposals` | any | `engines:read` | Proposals, newest first (`resolver`, `identifier`, `state`, `limit`) |
| POST | `/api/v1/engines/{id}/registry/proposals` | operator of the registry | `runs:run` | Propose a decision. `409` for a person in a waiting proposal already. It expires after 7 days. Audited as `registry.proposal.proposed` |
| POST | `/api/v1/engines/{id}/registry/proposals/{pid}/approve` | operator of the registry, not the proposer | — | Audited as `registry.proposal.approved` |
| POST | `/api/v1/engines/{id}/registry/proposals/{pid}/reject` | operator of the registry, not the proposer | — | Audited as `registry.proposal.rejected` |
| POST | `/api/v1/engines/{id}/registry/proposals/{pid}/withdraw` | the proposer | `runs:run` | Audited as `registry.proposal.withdrawn` |

### Assessments

From 0.11.0. What an assessment finds and reads is in [Assessment](assessment.md).

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/engines/{id}/assessments` | any | `engines:read` | The runs, newest first (`limit`) |
| POST | `/api/v1/engines/{id}/assessments` | operator | `runs:run` | Start the engine's own assessment; needs `Idempotency-Key`; `202` |
| GET | `/api/v1/engines/{id}/assessments/{run}` | any | `engines:read` | One run: its state, the inputs it read, each detector's coverage |
| GET | `/api/v1/engines/{id}/assessments/{run}/findings` | any | `engines:read` | A page of findings (`rule`, `person`, `cursor`, `limit`). Audited as `engine.assessment.findings` |
| GET | `/api/v1/engines/{id}/assessments/{run}/report` | any | `engines:read` | The findings or the summary as CSV or PDF (`part`, `rule`, `person`, `format`, `detail`), masked unless detail is asked for and allowed. The PDF has the first 500 findings. At most two findings downloads at once (`503`, `busy`). Audited as `data.exported` |
| POST | `/api/v1/engines/{id}/assessments/{run}/cancel` | operator | `runs:run` | Cancel a queued or running run |
| POST | `/api/v1/engines/{id}/assessments/{run}/expire` | operator | `runs:run` | Delete an ended run's findings now; its record stays |
| GET | `/api/v1/engines/{id}/assessment-drafts` | designer | — | The caller's own drafts |
| POST | `/api/v1/engines/{id}/assessment-drafts` | designer | — | Save a draft; `201` |
| GET | `/api/v1/engines/{id}/assessment-drafts/{draft}` | designer | — | One of the caller's drafts, with what it reads |
| PUT | `/api/v1/engines/{id}/assessment-drafts/{draft}` | designer | — | Save the next revision; `409` when the revision given is not the last |
| DELETE | `/api/v1/engines/{id}/assessment-drafts/{draft}` | designer | — | Delete a draft; `204` |
| POST | `/api/v1/engines/{id}/assessment-drafts/{draft}/start` | designer who is also an operator | — | Start a run of the draft; needs `Idempotency-Key`; `202` |

### Parity with another system

From 0.11.0, session only: a baseline export of the system syncd replaces, compared with what syncd
would write (see [Migrating from MIM](migrating-from-mim.md#the-parity-page)). Nothing is read from
or written to an engine or a directory.

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/api/v1/engines/{id}/parity` | designer | The engine's comparisons, newest first |
| POST | `/api/v1/engines/{id}/parity` | designer | Compare and keep the result; `201`. `400` says where an export cannot be read, `409` when the engine keeps 20 already, `413` over 32 MiB in all, `503` at once while another comparison runs |
| GET | `/api/v1/engines/{id}/parity/{cmp}` | designer | Counts, blockers and recommendation (`detail=full` shows values, to a role that may reveal) |
| GET | `/api/v1/engines/{id}/parity/{cmp}/rows` | designer | A page of rows, most consequential first (`detail`, `status`, `impact`, `disposition`, `category`, `object`, `cursor`, `limit`) |
| GET | `/api/v1/engines/{id}/parity/{cmp}/remediation` | designer | The open differences as masked CSV; audited as an export |
| DELETE | `/api/v1/engines/{id}/parity/{cmp}` | designer | Delete a comparison and its rows; `204` |

### Assistant

From 0.12.0, session only: an API token is refused, whatever its scope. What the assistant does, who
is offered what and what leaves the console is in [Assistant](assistant.md). It is off until it is
configured; the capabilities then say so, and a request answers `503`.

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/api/v1/engines/{id}/assistant/capabilities` | designer | What it can do with this engine's configuration |
| POST | `/api/v1/engines/{id}/assistant/runs` | designer | Ask about the configuration. `409` when the version is not the latest saved one or does not compile |
| GET | `/api/v1/engines/{id}/assistant/proposals/{proposal}` | designer, the one who asked | A change it prepared |
| POST | `/api/v1/engines/{id}/assistant/proposals/{proposal}/confirm` | the same | Save it as a new version; needs `Idempotency-Key`. `409` when it was confirmed, dropped, replaced or is out of date (`error` says which) |
| POST | `/api/v1/engines/{id}/assistant/proposals/{proposal}/discard` | the same | Drop it; nothing is saved |
| GET | `/api/v1/governance/assistant/capabilities` | governance readers | What it can do with governance |
| POST | `/api/v1/governance/assistant/runs` | governance readers | Ask about governance, within the caller's scopes |
| GET | `/api/v1/governance/assistant/roles/{rid}/proposals/{proposal}` | the one who asked | A membership rule it prepared for a role |
| POST | `/api/v1/governance/assistant/roles/{rid}/proposals/{proposal}/confirm` | the same | Propose it as a role version, which still waits for somebody else's approval; needs `Idempotency-Key` |
| POST | `/api/v1/governance/assistant/roles/{rid}/proposals/{proposal}/discard` | the same | Drop it |
| GET | `/api/v1/my/assistant/capabilities` | signed in | What it can do with the caller's own access |
| POST | `/api/v1/my/assistant/runs` | signed in | Ask about one's own access; nobody else can be named. `403` for an account governance does not know, or a terminated person |

A run answers once, when it is done or has reached a limit, and asking again is a new, counted
request. The largest body is 24 KiB (8 KiB for a confirmation); past it the answer is `413`. The
settings (`/api/v1/settings/assistant`) are under [Settings](#settings).

### Data quality

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/engines/{id}/quality` | any | `engines:read` | Per view, each check's failing entities now and its trend over the last seven days |
| GET | `/api/v1/engines/{id}/quality/entities` | any | `engines:read` | The entities failing a view's checks, or one check (`view`, `check`, `limit`): ids, check, severity and message, never values. From 0.9.4 a page cut short (`truncated`) gives `next`, which `after` takes to list the next page |
| POST | `/api/v1/engines/{id}/quality/try` | any | — | Try a check (`view`, `expr` or `unique`, `sample`) on a random sample of entities. Sensitive attributes are not read |

### Reports and exports

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| POST | `/api/v1/engines/{id}/reports/reconciliation/export` | any | `engines:read` | `?format=csv\|xlsx\|pdf[&publication=]` (`xlsx` from 0.5.0): the reconciliation report as a file, at most `CONSOLE_EXPORTS_MAX_ROWS` rows (`X-Syncd-Truncated: true` when capped). From 0.5.0 the summary includes adopted and unmanaged entries. Audited as `data.exported` first. From 0.12.0 at most four are read from an engine at once: a fifth waits 30 seconds, then answers `503` |
| GET | `/api/v1/reports` | admin, operator, auditor | — | The scheduled reports with their next and last run |
| GET | `/api/v1/reports/settings` | admin, operator, auditor | — | Whether mail is configured, the recipient domains, whether a share is set |
| POST | `/api/v1/reports` | admin, operator | — | Add a scheduled report |
| PUT | `/api/v1/reports/{id}` | its owner, admin | — | Replace its definition |
| DELETE | `/api/v1/reports/{id}` | its owner, admin | — | Delete it |
| POST | `/api/v1/reports/{id}/send` | its owner, admin | — | Run it now, with the same checks as a scheduled run |

See [Reports, lineage and data quality](reports-and-data-quality.md).

### Rules

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| POST | `/api/v1/rules/preview` | designer | — | Run a computed attribute's steps on given input, with the engine's own rules crate, and its test cases. Unchanged in 0.10.0, whose Studio uses `POST /api/v1/engines/{id}/configs/{version}/rules/preview` instead ([Configuration versions](#configuration-versions)). From 0.5.5 designers only (any role before): the rule and its packages, custom functions in WebAssembly included, are the caller's, and run; it takes its turn with the console's compilations. Since 0.5.4 a rule that reads other entities (`ref()`, `refs()`, `reports()`, `referrers()`) is not run: the reply has `reads_other_entities: true` and nothing else set (before 0.5.4, a compile `error`); the configuration's check compiles such a rule |
| GET | `/api/v1/rules/functions` | any | — | The function catalogue for the CEL editor, with the configuration's package functions |

See [Computed attributes and rules](rules.md).

### Audit trail

The console's trail is in the ENS format, `ens-audit/1` (see [Audit logging](../audit-logging.md)).

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/audit` | auditor | `audit:read` | The audit log for the Audit log page, newest first (`before`, `limit` up to 500), including entries from before 0.4.0. From 0.5.0 filtered server-side by `from`, `to` (RFC 3339), `category`, `action`, `actor` and `outcome` (`success`, `failure`, `denied`); an auditor of an environment or engines gets the entries recorded about those (not sign-ins or account changes, and nothing recorded before 0.5.0) |
| GET | `/api/v1/audit/csv` | auditor | `audit:read` | From 0.5.0: what the page lists, with the same filters and scope, as CSV (UTF-8 with a byte-order mark, RFC 4180, the formula-injection guard), newest first, at most 100,000 rows (`X-Syncd-Truncated: true` when cut). Recorded as `data.exported` first, with the filters. For a check of the chain, use the NDJSON export |
| GET | `/api/v1/audit/actions` | auditor | `audit:read` | From 0.5.0: every action the console records, with its category |
| GET | `/api/v1/audit/verify` | auditor | `audit:read` | Recompute the hash chain (the entries from before 0.4.0, then the `ens-audit/1` chain): `entries`, `first_broken`, `head`, `legacy_entries`, `first_seq`. With `anchor_id` and `anchor_hash` (a head recorded earlier), also `anchor`: `found` and `matches`. A broken chain is recorded as `audit.verified` (alert) |
| GET | `/api/audit/events` | auditor | `audit:read` | **The pull API**, at the path every ENS product serves it on: `?after=<seq>&limit=<1-1000>` (default 100). Events with `seq` above `after`, oldest first, as NDJSON (`application/x-ndjson`); with `Accept: application/json` as `{"events":[...],"next":<seq>}`. Start at `after=0`, then pass the last `seq` received. It needs only the database, so it works while the console is otherwise degraded |
| GET | `/api/v1/audit/events` | auditor | `audit:read` | The same, under `/api/v1` |
| GET | `/api/v1/audit/export` | auditor | `audit:read` | `?from=&to=` (RFC 3339, both optional): the trail as an NDJSON download, newest first, for `tools/audit/verify_chain.py`. Recorded as `data.exported` first, and refused when it cannot be |
| GET | `/api/v1/audit/outputs` | auditor | `audit:read` | Each output's delivery position, backlog, last delivery, `failing_since` and last error |

The verification, the pull API, the NDJSON export and the outputs' status need the auditor (or
admin) role on everything, and a token without a limit. Events from before 0.4.0 are in
`/api/v1/audit` but not in the pull API or the export. From 0.5.0 sign-in events carry `roles` (a
list of assignments) instead of `role`, and events written for a request carry
`details.assignment`. From 0.5.1 a request refused to a signed-in account is recorded as
`access.denied`, retention records `audit.pruned` in the same transaction as the delete, and
`verify` reports a chain whose start is missing without an `audit.pruned` accounting for it as
broken. The family's Splunk add-on (`TA-ens-audit`, scripted input
`ens_audit_pull.py`) pulls from `/api/audit/events`. See [Security](security.md#audit-trail).

### License

From 0.5.0 (see [Licensing](licensing.md)). Session only.

| Method | Path | Role | Purpose |
|---|---|---|---|
| GET | `/api/v1/license` | admin | The license, its state and usage, and the packs |
| PUT | `/api/v1/license` | admin | Install a license, or replace the one installed: `{"license": "<the file's text>"}`. It must verify with this build's keys, be valid now, and be bound to this installation or to none. The engines get it at once |
| DELETE | `/api/v1/license` | admin | Remove the installed license. The installation is unlicensed again; its evaluation period, counted from its first start, does not start again |
| GET | `/api/v1/license/usage` | admin | `?format=json\|csv`: the managed identities per day and the high-water mark, for true-up (CSV columns `day,managed_identities,limit,engines`). Audited (`license.usage-export`) |
| GET | `/api/v1/license/entitlements` | any | What the license leaves locked, and its state, for the editors and the banner |

Here "admin" is `admin` on everything. Installing, replacing and removing are audited
(`license.upload`, `license.replace`, `license.remove`), and each change of state as
`license.state` and the webhook event `license.state-changed`.

### Governance

From 0.7.0. The governance layer's routes, `/api/v1/governance/...` for administrators and
readers and `/api/v1/my/...` for every signed-in person, are listed with who may call each in
[Governance](governance.md#api); the OpenAPI document has each with its schemas. Writes need
the Governance pack; reads never do. What a client needs to know beyond the list:

- **Roles.** `governance_admin` (on everything, or on a governance scope:
  `governance_admin@governance:<scope>`) administers governance; auditors and admins read it;
  `participant`, and every other role, reaches its own `/api/v1/my/...` pages and no engine.
  Tokens take the `governance:*` scopes above.
- **A scoped governance administrator** gets `404`, in the same words as an id never used, for
  a person, account, entitlement, system or request outside the scope, on every route, and
  finds none of them in lists. What has no scope of its own is `403` (`… needs a governance
  role on everything, not on a scope`): campaigns and their definitions, reads included; the
  administrators' tasks; changes to roles, policies, workflows and lifecycle rules, role
  mining, policy simulations and scans; the governance reports; the risk score's settings
  and scoring everyone; registering a system, importing accounts or the entitlement catalog;
  connected products, ticket adapters, workgroups, governance scopes and owners of roles and
  policies.
- **`GET /api/v1/governance/entitlements` answers a page**, `{"entitlements": [...],
  "next_after": "..."}`, with `system`, `q` (part of the name, native id or value), `ids`
  (up to 500, comma-separated), `requestable`, `after` and `limit` (1 to 500, 100 by
  default). A client that reads the answer as an array needs the change.
- **Starting a campaign** (`POST /api/v1/governance/campaigns`) answers `202` with the
  campaign in the state `draft` while its items are prepared in the background, reviewer by
  reviewer; it turns `active` when ready, and each reviewer is told then, or `cancelled`
  (with `prepare_error`) when there is nothing to review or nobody to review it. A
  preparation that stopped (a restart) is resumed by the console's clock. Poll
  `GET .../campaigns/{cid}` for the state.
- **Searches** in the identity and account lists (`q` on `/governance/identities` and
  `/governance/accounts`) match the **start** of a login, name or mail address, or of an
  account's name or its DN's first value (`jdoe` finds `uid=jdoe,ou=People,...`), using
  indexes; with `identity` (one person's accounts) `q` matches any part of the name.
- **The dashboard** (`GET /api/v1/governance/dashboard`) gives the counts of the last
  measurement, made every few minutes, with its time (`measured_at`).
- **A campaign's report** (`GET .../campaigns/{cid}/report`) downloads as CSV at any size;
  `xlsx` is refused above 200,000 items and `pdf` above 20,000.
- **Assignments and role assignments end in the console at their end date**, and their
  removal is queued to the engine.
- **Delivery to the engines** is at least once: each grant is sent with `ApplyGrants` and its
  state read back with `ListGrantStates`. When an engine reports a new store generation (a
  failover, a restore, a new store), the console sends it every grant again by itself;
  `syncd-console governance redeliver --engine <name>` does the same by hand.
- **Approvals and claims**: the person who proposed a role version cannot approve it, and
  a member of a workgroup who asked for the access, or whom it is for, cannot claim or decide
  its approval (`403`).
- **Password reset** (`/api/v1/my/password`, `/my/password/reset`, `/my/account/unlock`)
  needs a session started less than five minutes before by single sign-on in which the
  provider had the person sign in again (`fresh`, above), or by a client certificate; a
  session started with a password is refused (`403`). From 0.10.0 it also needs an
  administrator's confirmation of the account (`self_service_confirmed` on
  `PATCH /api/v1/users/{id}`): until then reset and unlock answer `403`, and
  `GET /api/v1/my/password` says `"confirmed": false`. See
  [Single sign-on](single-sign-on.md#a-fresh-sign-in-for-a-password-reset).

**Changes in 0.12.0:**

- **`GET /api/v1/governance/freshness`** (`governance:read`): when the people and each system's
  accounts were last read, and whether the engine got another configuration since (`behind`).
- **`was`** (optional) on `PUT` of `/governance/policies/{pid}`, `/lifecycle-rules/{lid}`,
  `/workgroups/{wid}` and `/scopes/{sid}`: `409` when it is no longer what was read.
- **`x-syncd-truncated: true`** on `GET /api/v1/governance/catalog`,
  `.../entitlements/{eid}/members` and `.../roles/{rid}/members` when the list was cut
  ([Conventions](#conventions)).
- **A terminated person**: `POST .../identities/{gid}/password-reset-link` answers `409`, a link
  mailed before answers `410`, and their own reset and unlock `403` (see
  [Security](security.md#terminated-people-and-passwords)). Reassigning a review item to one is
  refused (`400`).
- **Approving a role version that removes many grants**: the removal limit (`409` until the
  approval carries `confirm_removals`) now also counts the grants of people whom the new version's
  membership rule no longer matches. Up to 0.11.0 it counted only what the version itself drops.
- **New fields**: an import that swept nothing says why (`reason`); an ingest's answer counts the
  members `refused` because their person comes from another engine than the system; a drift
  finding carries `entity_id`.
- **Refused with `400`**: a policy that names an entitlement that does not exist, and a report as
  PDF above 20,000 rows (take CSV or XLSX).

**Changes in 0.11.0:**

- **New routes:**

    | Method | Path | Who | What |
    |---|---|---|---|
    | GET | `/api/v1/governance/identities/{gid}/terminate/preview` | governance administrators on everything, `governance:write` | What a termination would reach now; its `revision` can go with the termination, which is then refused (`409`) if anything changed |
    | GET | `/api/v1/governance/identities/{gid}/hold` | governance readers, `governance:read` | A person's emergency hold, system by system, as read back from the targets |
    | POST | `/api/v1/governance/identities/{gid}/hold/{tid}/done` | role on everything; `governance:write` | Mark a task of the hold done |
    | GET, POST | `/api/v1/governance/emergency-actions` | governance readers, `governance:read`; to add one a role on everything, `governance:write` | The actions every hold gives to their owners; add one |
    | DELETE | `/api/v1/governance/emergency-actions/{aid}` | role on everything; `governance:write` | Later holds no longer give it; `204` |
    | GET | `/api/v1/governance/identities/{gid}/relationships` | governance readers, `governance:read` | A person's [relationships](relationships.md), from their engine |
    | POST | `/api/v1/governance/identities/{gid}/relationships/{rid}/preview` | `governance:write` | What ending one would take away. Changes nothing |
    | POST | `/api/v1/governance/identities/{gid}/relationships/{rid}/end` | `governance:write` | End it early; carries the preview's `revision` (`409` when it no longer holds) |
    | GET | `/api/v1/my/hold-tasks` | signed in | The caller's open tasks of emergency holds |
    | POST | `/api/v1/my/hold-tasks/{tid}/done` | signed in | Mark one done |

- **A termination reaches other engines.** Its answer gains `other_engines`, `actions` and
  `incomplete`; `skipped_systems` now names accounts no engine can act on. Up to 0.10.2 nothing
  was done at another engine's system. No field of the answer says that the hold worked: read
  `.../hold`. A reinstatement's answer gains `hold_incomplete`.
- **`GET /api/v1/my/team` is paged**: `limit` (at most 500, the default), `after`, `member`, and
  the header `x-syncd-next-after`. A client of a manager with more than 500 reports has to follow
  it.

**Changes in 0.10.2:** a second identical access request while the first is being submitted
answers `409`, and the cursor of `GET /api/v1/governance/identities` carries its order (`400` with
another; a cursor from 0.10.1 still works).

**Changes in 0.10.0**, from a review of the governance scope filters (SEC-008 to SEC-013) and
the audit:

- **`sort` and `order`** on `GET /api/v1/governance/identities` (`login`, the default, `name`,
  `manager`, `risk`) and `GET /api/v1/governance/entitlements` (`system`, the default, `name`,
  `owner`, `requests`, `risk`), with `order` `asc` (the default) or `desc`: the whole list is in
  that order, page after page. `after` must come from a request with the same `sort` and
  `order`: another is refused (`400`, "after: not a cursor this API gave").
- **`POST /api/v1/governance/owner`** answers `403` to a governance administrator on a scope
  who names a workgroup (`owner_workgroup_id`); naming a person was already held to the scope.
- **`on_behalf_of`** naming a requester outside the caller's scope is answered as a login nobody
  has, also when the beneficiary is named by id; a remediation refused for an entitlement
  outside the scope does not name it.
- **`POST /api/v1/governance/systems/{sid}/import`** reads the file a record at a time and
  refuses (`400`, naming the line) a file past 1,000 columns, a row with more fields than the
  header, or 4,000,000 attribute values and entitlements in all.
- **Reports**: a third governance report built at once for a request answers `503`.
- **Audit**: `PATCH /api/v1/governance/systems/{sid}` is recorded as
  `governance.system.updated` (it was `governance.system.created`), and
  `POST /api/v1/governance/systems/{sid}/inventory` records `governance.inventory.requested`
  with the caller.
- **Four eyes between people**: the checks that refuse one's own approval (role versions,
  request overrides, "not your own" rules) treat accounts linked to the same person as one.

**Changes in 0.8.0.** 0.8.0 brings the fixes of a review of governance (its notes are
`docs/releases/0.7.2.md` in the source repository; 0.7.2 was never released on its own) and the
reworked pages (`docs/releases/0.8.0.md`). For API clients they are additions, apart from the
answers listed last.

- **New routes:**

    | Method | Path | Who | What |
    |---|---|---|---|
    | GET | `/api/v1/governance/engines` | governance administrators on everything, `governance:write` | The registered engines, ids and names only, to register a system or an identity source for |
    | GET | `/api/v1/governance/settings/status` | governance readers | Whether the identity source is set up, the people read (active, gone), the last pass, and a pass held back by the gone limit |
    | GET | `/api/v1/governance/violations/summary` | governance readers | The violations counted by state and by policy, of the people the caller governs, the last scan and the policies switched on |
    | GET | `/api/v1/governance/unsourced` | governance readers on everything | The people no enabled identity source reads any more, and the changes that left them so |
    | POST | `/api/v1/governance/identity-sources/{isid}/relink-preview` | governance writers on everything | Who of them would be relinked to this source (the same login, one on each side, the same engine), and who would not and why. Changes nothing |
    | POST | `/api/v1/governance/identity-sources/{isid}/relink` | governance writers on everything | Relink the `identity_ids` previewed: each keeps its id, history, assignments and requests and takes the source's engine, view and entity; its grants are sent for the new entity. `409` for someone who no longer matches, or who comes from another engine |
    | POST | `/api/v1/governance/identities/{gid}/mark-gone` | governance writers | Mark a person without a source gone, with a reason: the leaver rules act. `409` for a person a source reads |

- **New filters:** `GET /api/v1/governance/entitlements` takes `workflow` and `privileged`;
  `GET /api/v1/governance/assignments` takes `entitlement`.
- **New fields:**
    - entitlements: `owner` (a person's or a workgroup's name), `owner_workgroup_id`; roles:
      `owner_workgroup_id`;
    - assignments: `ended_at`, `ended_by`, `end_reason`, `origin_name`;
    - systems: `owner_name`, `workflow_id`; workflows: `used_by`; workgroups: `owner_name`,
      `owns`;
    - role members: `excluded` (what was taken from that holder and is not given back); role
      versions: `contributors` (reviewers whose decisions narrowed a proposal);
    - violations: `resolution`, `exception_reason`, `exception_by`;
    - the dashboard: `scoped`;
    - approval tasks (`/api/v1/my/approvals`): `decision`, `decided_by`, `decided_at`,
      `comment`, `item_state`, `item_step`, `risk_cap`; an approval's answer: `detail`;
    - request views: `requester_name`, `beneficiary_name`; their approvals: `approver_name`,
      `workgroup`, `due_at`;
    - review tasks: `apply_revocations`, `campaign_due_at`; reviewer progress: `reviewer_name`;
    - team members (`/api/v1/my/team`): `assignments`;
    - a termination's answer: `skipped_systems`, `tasks_moved`, `sessions_ended`.
- **Answers that changed (409):**
    - `POST .../assignments/{aid}/end` of an emergency termination's own assignment ("Reinstate
      the person instead"), and a new assignment for a terminated person;
    - `POST .../tasks/{tid}/done` of a task settled elsewhere (a review task with undecided
      items, an approval, a violation), saying where;
    - `DELETE .../workflows/{wid}` of the default workflow, and `PUT` that makes it an ordinary
      one;
    - `DELETE .../workgroups/{wid}` while approvals wait for the workgroup and there is no
      fallback approver;
    - a cancellation or an override that comes during an item's last approval, and the second
      of two approvers deciding one step at once;
    - approving a role version other than the newest proposal, or one that would make people
      newly violate a blocking policy; giving a role to someone gone or terminated.
- **Answers that changed (403):** `POST .../ingest-sources` by a governance administrator on a
  scope; a decision on one's own item of a review, whatever task holds it; a remediation that
  names access the violation is not about; reinstating oneself; a terminated person on their own
  pages (`/api/v1/my/...`).
- **Answers that changed (400):** a `governance:request` token without a `ticket`, or anyone but
  a `governance:delegate` token sending `source: "dsp"`; a change of a ticket adapter's or a
  connected product's address or kind that does not give the credentials again.
- **An approval that fails its item** (an end date passed, the person gone, a policy that now
  refuses it) answers `200` with `item_state: "failed"` and a `detail`.
- **0.8.0's four answers:** a proposed role version that changes nothing is refused (`409`);
  role mining asked to group by an attribute nobody has answers `400` and names the attributes
  people do have; the dashboard of a governance administrator on a scope counts that scope
  only; and an empty `status_attribute` in the identity source settings is accepted, and means
  that everyone in the view is active.
- **Scopes:** a governance administrator holding two scopes needs the person and the system in
  the same scope, on every route (see [Governance](governance.md#delegated-administration)).

### SCIM 2.0, read-only

From 0.7.0. Governance's people and roles, for systems that read
identities over SCIM 2.0 (RFC 7643 and 7644), under `/api/v1/scim/v2`, with a `governance:read`
token as a bearer token (or a governance reader's session). Answers are
`application/scim+json`.

| Method | Path | Answers |
|---|---|---|
| GET | `/Users` | People not gone: `userName` (the login), `externalId` (the engine's entity id; from 0.9.0, the attribute the governance setting **SCIM externalId** names, such as a registry's MUID, when it is set and the person has one), `displayName`, `emails`, `active`, and the enterprise extension's `manager` |
| GET | `/Users/{id}` | One person (404 when gone or unknown) |
| GET | `/Groups` | Active roles (`displayName`, the role's name), with `members`: who holds each now |
| GET | `/Groups/{id}` | One role |
| GET | `/ServiceProviderConfig`, `/ResourceTypes`, `/Schemas` | Discovery |
| POST, PUT, PATCH, DELETE | `/Users...`, `/Groups...` | 501: the server is read-only; people come from the identity source |

- **Filters:** `userName eq "…"`, `externalId eq "…"`, `displayName co "…"`; on groups,
  `displayName eq` and `co`. Anything else is refused with 400 and `scimType: invalidFilter`.
- **Paging:** `startIndex` (from 1) and `count` (100 by default, at most 1,000); the answer
  has `totalResults`, `startIndex` and `itemsPerPage`. `totalResults` is counted once per
  filter every 30 seconds, so a client reading page after page gets the same total. Sorting
  and ETags are not supported.
- **`meta.lastModified`** of a person is when the person's data last changed (`meta.created`
  when governance first saw them).
- **A group's members** come at most 10,000 to a response: a `/Groups` page (or one group)
  whose groups have more is refused with 400 and `scimType: tooMany`.
  `excludedAttributes=members`, or `attributes` without `members`, leaves the members out;
  `attributes` decides nothing else, every other attribute is always returned.

### Webhooks

The webhook administration endpoints (`/api/v1/admin/webhooks`, session only) are listed in
[Webhooks](webhooks.md#administration-endpoints).

### Administration

| Method | Path | Role | Token | Purpose |
|---|---|---|---|---|
| GET | `/api/v1/admin/support-bundle` | admin | — | The console's part of a support bundle, as `tar.zst`: `console.json` (version, modes, settings), `migrations.txt`, `environment.txt` (the console's variables, secret values redacted), `engines.json` (each engine, its address, environment, certificate expiry and whether it answers). No credentials, no entity data. Recorded as `support.bundle-exported` |

### Self-service password change

With `CONSOLE_SELF_SERVICE_ENGINE` naming a registered engine that has `passwords.self_service`,
the public page `/password` lets people change their own directory password without a console
account. `POST /api/v1/self-service/password` takes `{"login", "current_password",
"new_password"}`:

| Answer | When |
|---|---|
| 200 | Changed in the directory people sign in to, and queued for delivery to the others |
| 400 | The new password does not meet the engine's policy (the reason, in words) or the directory refused it; from 0.5.1 also a user name holding control characters, refused before anything is asked |
| 401 `wrong_credentials` | A wrong user name or current password: the same answer for both; from 0.12.0 also for a terminated person |
| 404 | Self-service is off |
| 429 | Over the per-address limit, or the user name is held off after 5 failures in 15 minutes |
| 503 | The engine cannot be reached or could not change it now |

The console seals the request to the engine's password key and keeps nothing of it; each attempt is
audited as `password.self_service` with its outcome. From 0.4.1, when the named engine is one of an
HA pair, the request goes to the member that holds the lease. See
[Password synchronisation](password-sync.md) and [Security](security.md#password-synchronisation).

## Engine control API (gRPC)

The engine serves the gRPC service `syncd.v1.EngineControl`, defined in `proto/syncd/v1/engine.proto`
(shipped in the source; there is no server reflection). The console, the `syncd` command line and
the other engine of an HA pair are its clients. It listens on `api.listen` (default
`127.0.0.1:7443`), and optionally on a Unix socket (`api.control_socket`).

### Access tiers

From 0.5.0 every RPC has a tier, and each caller is granted at most one, which includes the tiers
before it (`RPC_TIERS` in `engine/crates/api/src/access.rs`; an RPC missing there is refused to
everyone). Who gets which tier is `api.access` in the engine's configuration, in strict or
compatible mode; see [Security](security.md#access-tiers).

| Tier | Calls |
|---|---|
| `read` | `GetStatus`, `WatchStatus`, `ListDeadLetters`, `ListQuarantined`, `ListQuality`, `ListHeld`, `GetConfig`, `SimulateConfig` (up to 0.10.2 only), `SearchEntities`, `GetEntity`, `GetEntityHistory`, `GetLineage`, `ListUnjoined`, `SuggestJoins`, `ReconciliationReport`, `GetPasswordKey`, `ListPasswordAgents`, `ListQueuedPasswords`; from 0.7.0 `ListGrantStates`, `GetPasswordPolicy`; from 0.9.0 `ListDuplicates`, `GetIdentity`, `GetIdentityHistory`, `GetIdentityAt`, `ListIdentityEvents`, `ListMismatches`; from 0.9.1 `ExplainRecord` (`operate` to reveal values); from 0.11.0 `ExplainEntity`, `GetReplayCoverage`, `GetAssessment`, `ListAssessments`, `ListAssessmentFindings`, `ListRelationships`, `PreviewRelationshipEnd`, `GetRegistryRecord`, `ListRegistryReviews` |
| `operate` | `StartRun`, `ApproveDeletions`, `CheckDrift`, `CheckUnmanaged`, `AdoptEntry`, `RetryDeadLetters`, `DiscardDeadLetter`, `JoinRecord`, `UnjoinRecord`, `AcceptJoins`, `ReviewGroup`, `PruneHistory`, `ChangeOwnPassword`, `RevokePasswordAgent`, `Backup`, `PullSnapshot`, `SnapshotManifest`, `PullSnapshotFiles`, `FollowPasswordQueue`, `TestConnector`, `DiscoverSchema`, `PreviewConfig`; from 0.7.0 `ListInventory`; from 0.9.0 `ProjectRecord`, `ConfirmIdentityKey`, `EraseIdentity`, `ResolverDrift` (it calls the registry) and `FirstLoadDryRun` (`configure` too for a candidate configuration); from 0.9.1 `ResolverAsk` and `ExistingDryRun` (`configure` too for a candidate configuration: `PERMISSION_DENIED`, "a rehearsal of another configuration than the running one needs the configure tier", below it); from 0.11.0 **`SimulateConfig`** (`read` before), `RejectDecision`, `ProfileKeys`, `CompareJoinRules`, `StartAssessment`, `CancelAssessment`, `ExpireAssessment`, `StartReplay`, `GetReplay`, `ListReplays`, `CancelReplay`, `ExpireReplay`, and `ApplyRegistryDecision` (only with an approval the console signed); and `reveal` on any call that takes it |
| `operate`, and in strict mode `api.access.passwords` (or the control socket) | `SubmitPasswords`, `AddPasswordAgent`, `BindPasswordAgent`, `RotatePasswordKey`, `RotatePasswordAgentCa`, `ForwardPasswordIngest`; from 0.5.1, on an engine that holds password key material, also `Backup`, `PullSnapshot`, `PullSnapshotFiles` and `FollowPasswordQueue` (`KEY_RPCS`), which hand the keys out; from 0.7.0 `ResetPassword` and `UnlockAccount` |
| `configure` | `ApplyConfig`, `SetLicense`; from 0.7.0 `ApplyGrants` (only the console grants access); from 0.9.3 `RebuildView`; from 0.11.0 `EndRelationship` |

On top of the tier, each listener keeps its own limits:

- **The plain-text loopback listener** (no `api.tls`) is read-only unless `api.local_control: true`,
  and gives no sensitive values unless `api.local_reveal: true`. In strict mode it stops at
  `operate` and may not set passwords.
- **The control socket** reaches `configure` in compatible mode and stops at `operate` in strict
  mode; it may set passwords.
- **Sensitive values** (`reveal`) need mTLS, the control socket or `api.local_reveal: true`, and
  the `operate` tier. **The whole store** (`Backup`, `PullSnapshot`, `SnapshotManifest`,
  `PullSnapshotFiles`, `FollowPasswordQueue`) needs a listener that both reveals and takes
  commands: from 0.5.1, on the loopback listener, `api.local_control` **and** `api.local_reveal`
  (0.5.0 took `api.local_reveal` alone).
- In compatible mode (an install upgraded from 0.4.1 that has not opted in) every certificate the
  client CA signed has every tier, as before 0.5.0.

0.12.0 adds no call. In strict mode, give a client that simulates with a `read` certificate the
`operate` tier before the engine is upgraded to 0.11.0. The console and the command line need
`operate` for their other work already.

| RPC | Purpose |
|---|---|
| `GetStatus` | A snapshot: version, FIPS mode, start time, counters, sources, publications (held changes, report mode, leavers by stage, groups), targets, orphans, held deletes, configuration version and environment, views (unmatched records), timers, history, backups, HA, password delivery, rule packages, what the engine is busy with, quarantined entities per view, and the process's CPU and memory (Linux only). From 0.4.1 also `runs` (`RunsStatus`: runs ended since the engine started, and the last one's activity, start, end and source failures), `self_service` (the self-service policy, when it is on), and in `passwords` (`PasswordStatus`) `keys_sealed` and per-publication counts (`publications`: delivered, failed, dropped, waiting) |
| `WatchStatus` | Snapshots every `interval_ms` (at least 100 ms; 0 means one second) until the client disconnects. From 0.5.5 the engine updates its status at most every 250 ms while source events keep coming, and at once when they stop; from 0.8.1 it publishes it once a second at most, and every 15 s when idle, so a change can show up to a second late |
| `ListDeadLetters` | Failed exports waiting to be retried. From 0.5.5 at most 10,000 in one answer, whatever `limit` asks for (1,000 without one) |
| `ListQuarantined` | Entities whose exports a failing rule (`on_error: quarantine`) holds back. From 0.5.5 at most 10,000 |
| `ListQuality` | Entities failing a view's data-quality checks (`quality`), with the check's message. From 0.5.5 at most 10,000. From 0.9.4 a call reads at most 20,000 entities, so a check few entities fail no longer has the whole view scanned in one call: a page cut short ends with `next`, which `after` takes to go on from there |
| `ListHeld` | Changes planned but not applied: held by a change window, a threshold or a canary, or what a report-mode publication would write (filters: kind, reason; cursor: the last entity id) |
| `StartRun` | Run a reconciliation (`RUN_KIND_RECONCILE`, optionally one publication) or a full sync (`RUN_KIND_FULL_SYNC`) now; returns when done. From 0.9.2 also a push (`RUN_KIND_PUSH`, one publication or every one, with `create_containers`): a reconciliation, then every entry the publication exported, and its computed groups, written to the target again in full, not counted by the modification and addition thresholds or a canary |
| `ApproveDeletions` | For a scope as the status lists it: let deletes held by a deletion threshold through once, and for `publication <name>` release its held changes that need approval. From 0.11.0 `decision` names the [decision](change-safety.md#holding-unusual-changes) a publication's unusual held changes wait for; only that decision's changes are released, and only while it is the one waiting |
| `RejectDecision` | From 0.11.0: reject the waiting decision of a publication (`scope`, `decision`, `reason`, `requested_by`), or take a rejection back (`withdraw`). The changes stay held |
| `CheckDrift` | Read a publication's entries (or every checked publication's) back from the target and act by policy |
| `RetryDeadLetters`, `DiscardDeadLetter` | Export dead letters again now; remove one without retrying. From 0.9.3 `DiscardDeadLetter` takes `all` (every dead letter of `publication`, or of every publication when it is empty) and `error_contains` (only those whose last error contains the text); nothing is written to the targets, and the next reconciliation or push plans each entity again |
| `GetConfig` | The running configuration (YAML) and its version label. Secrets the configuration reads from the host appear only as references. Values the console rendered into it from its environments (`{{ env.* }}`) are there as sent to a caller with the `configure` tier; from 0.5.5 a caller below it gets the configuration without the values its environment marks secret (before, every caller got them: give `read` only to whom may see them). The console masks them too (from 0.5.1) |
| `ApplyConfig` | Validate, save and reload with a new configuration, then run a full sync. The answer comes before the reload. From 0.5.0 it carries the console's `signature`, which an engine with `engine.require_signed_config` requires (see [Security](security.md#signed-configurations)), and the engine records who applied it. From 0.5.1 a configuration that changes `passwords.key_file` is refused ("can only be changed on the engine host") |
| `SetLicense` | From 0.5.0: the console gives the engine its license; the engine verifies and keeps it, and leaves enforcement to the console from then on. From 0.5.1 only while the console gave a usable license: told there is none, the engine judges a publish by its own evaluation period (see [Licensing](licensing.md#with-a-console-the-usual-case)) |
| `SimulateConfig` | Dry-run a configuration on a copy of the store: what each target would receive. One at a time. From 0.5.5 a caller below the `configure` tier simulates without the running configuration's secret values. From 0.11.0 in the `operate` tier |
| `TestConnector`, `DiscoverSchema` | Connect with one connector of a candidate configuration; list what it holds. Write nothing |
| `PreviewConfig` | Run a candidate over a sample of records in a scratch store |
| `SearchEntities`, `GetEntity`, `GetEntityHistory` | The read-only object explorer |
| `GetLineage` | Everything the engine knows about one entity: each attribute with its source record and rule, the source records, joins, what each publication exported and when, password events (times and outcomes only) and history |
| `PruneHistory` | Prune entity history now, as the hourly prune does |
| `ReconciliationReport` | The reconciliation picture as a stream of rows: a summary per publication, then one row per entry with a difference. Nothing is read from the targets |
| `ListUnjoined`, `JoinRecord`, `UnjoinRecord` | Correlation review and decisions by hand |
| `SuggestJoins`, `AcceptJoins` | Correlation assistance: scored candidates for unjoined records (never joins); several joins in one transaction, with an outcome per decision |
| `ReviewGroup` | Review a computed group: its clocks start again, and an expired group comes back |
| `CheckUnmanaged`, `AdoptEntry` | From 0.5.0: look in a publication's target for entries the engine does not manage and for unaccounted members of privileged groups (reads only); make such an entry the entry of an entity that has none in the publication yet |
| `GetPasswordKey` | The engine's public password key (an uncompressed P-256 point), its id and suite, which capture points seal changes to |
| `SubmitPasswords` | Queue sealed password changes for delivery |
| `AddPasswordAgent`, `ListPasswordAgents`, `RevokePasswordAgent` | A one-time enrollment token (and the agent CA's certificate) for a capture agent, from 0.5.0 with the sources it is bound to; the agents; revoking one |
| `BindPasswordAgent` | From 0.5.0: set the sources an agent may submit for, without enrolling it again |
| `ListQueuedPasswords` | From 0.5.0: the password changes waiting for delivery: when each arrived, who submitted it and where it still has to go. Never a password, and not the account |
| `RotatePasswordKey`, `RotatePasswordAgentCa` | From 0.5.0: a new password key, or a new agent CA; the one replaced keeps working until it is retired (`retire`, or by the engine after `passwords.rotation_overlap_days`) |
| `ForwardPasswordIngest` | From 0.5.0: the passive engine of a pair hands on what a capture agent sent to its ingest listener, with the fingerprint of the agent's certificate |
| `ChangeOwnPassword` | A person's own password change, sealed to the password key (the console's self-service page). `UNAUTHENTICATED` for a wrong user name or password, `FAILED_PRECONDITION` for the policy, `RESOURCE_EXHAUSTED` after too many failures |
| `ResetPassword` | From 0.7.0: a new password for a person who proved who they are to the console another way (a fresh single sign-on, a reset link), sealed to the password key. The engine sets it in the `passwords.self_service` source as its own account and delivers it like a change. `NOT_FOUND` for an unknown login, `FAILED_PRECONDITION` when the policy or the directory refuses the password |
| `UnlockAccount` | From 0.7.0: clears a person's failed-sign-in lockout in the self-service source and in each directory a publication delivers its passwords to (Active Directory's `lockoutTime`, the ppolicy overlay's `pwdAccountLockedTime`, 389 Directory Server's `accountUnlockTime`), with an answer per directory (`unlocked`, `not locked`, `not supported` or the error). An account disabled on purpose stays disabled |
| `GetPasswordPolicy` | From 0.7.0: the policy a new password must meet: the engine's (`passwords.self_service`), each directory's own (history, lockout), and the strictest of them |
| `ApplyGrants` | From 0.7.0: grants from the console's governance layer (memberships, values, scopes, each with a start and an end) and the ids of grants to end; the entities they touch are planned and exported at once. Answers where each stands (`pending`, `applied`, `failed`, `refused`, `ended`). The same grant sent again changes nothing: delivery is at least once |
| `ListGrantStates` | From 0.7.0: the grants whose state changed at or after a time, a page at a time (`limit` 1,000 by default, at most 10,000; `after` the previous page's `next_after`), with the engine's **store generation**, which changes whenever the store is replaced (a fresh store, a restore, an HA takeover, a snapshot swapped in): the console then sends every grant again |
| `ListInventory` | From 0.7.0: a page of a publication's target for the entitlement catalog (`grants.inventory`): its accounts (each with the entity it was exported for, and its state), its groups, or one group's members. Reads the target, never writes it |
| `Backup` | A consistent backup of the running engine (store checkpoint, configuration file, password key and agent CA, as they are on disk: sealed when a passphrase is set) as a streamed `tar.zst`, its manifest last |
| `PullSnapshot` | The active engine's newest store snapshot, whole, for the passive engine of an HA pair |
| `SnapshotManifest`, `PullSnapshotFiles` | From 0.5.0: the newest snapshot's manifest (every file with its size and SHA-256), and the files of it the passive engine lacks |
| `FollowPasswordQueue` | From 0.5.0: the active engine's password queue, write by write, for the passive engine to keep between snapshots; a submission is answered once the passive engine has it |
| `ProjectRecord` | From 0.9.0: give an ambiguous or conflicting record of a projecting source an entity of its own (`reason`, `approval`, `dry_run`) |
| `GetIdentity`, `GetIdentityHistory`, `GetIdentityAt` | From 0.9.0: one identity of a view's ledger by its key, its history across merged keys, and the identity at an instant |
| `ListIdentityEvents` | From 0.9.0: the ledger's event feed (view, a cursor, a limit), which the console turns into `identity.*` webhooks |
| `ConfirmIdentityKey` | From 0.9.0: let the records waiting as `reused` with a key go on (`reason`, `approval`) |
| `EraseIdentity` | From 0.9.0: erase a retired or merged identity now; refused for an active one |
| `ResolverDrift` | From 0.9.0: ask the registry again about the stored answers and report the differences; changes nothing. One at a time |
| `ResolverAsk` | From 0.9.1: have the registry asked again about the records of one source object with a `resolve` (`source` as `connector/object`; `unknown`, `all`). The source's staged records are looked through and those with no answer for their current values are asked about; `unknown` also asks now about the records the registry did not know, `all` about every record. Answers at once with what was queued (a `RunResult`); refused for a source not in the configuration or without `resolve`. Answered between the pages of a full sync or a reconciliation |
| `ExplainRecord` | From 0.9.1: explain one source record, read-only (`view`, `source`, `anchor` or `anchor_key`, `reveal`): whether it is staged, each `resolve`'s arguments (which are NULL), whether it has an answer for its current values, its age and whether the registry knew the record, where it is in the resolvers' queue, and in the view the entity it is joined to or why it waits, with how many entities each join rule finds. Argument values and the answer's value only with `reveal` |
| `ListMismatches` | From 0.9.0: a page of a view's source mismatch report, off the run loop, at most two pages at once and 5,000 entities a page |
| `ListDuplicates` | From 0.9.0: records of one source sharing a join key, by group (`after`; `next` and each group's `total`) |
| `FirstLoadDryRun` | From 0.9.0: the first-load dry run of the running or a candidate configuration, read-only, one at a time with the simulations |
| `RebuildView` | From 0.9.3: rebuild a view's correlation from scratch (`view`). The engine restarts and, before its views load, forgets the view's entities, links, joins and unjoins made by hand, waiting records, identity ledger, and the registry's answers for its sources; a full sync with the sources stopped then correlates every staged record again under the rules as they are. An entity keeps its id when the record that projected it projects again; each publication of the view holds its deletes until approved, or until a reconciliation after the rebuild finds none. Refused for a view whose source with `resolve` another view reads too |
| `ExistingDryRun` | From 0.9.1: the [rehearsal](master-user-record.md#the-rehearsal-for-sources-already-loaded) of the running or a candidate configuration (`yaml`) against the records already loaded, on a checkpoint of the engine's store, off its run loop (`sample_limit`, `no_registry`, `max_seconds`). The report gives, per source, the records staged, to ask about, known, unknown, in error, with nothing to ask with and not asked; per resolver the calls and their times; per view the entities before and after, merged, and what newly waits; per publication the adds, modifications, renames, removals, removals held back and each threshold; and `complete` with why not. Nothing is written to the store, a source, the registry or a target. One at a time with the first-load dry runs and the simulations |
| `ProfileKeys`, `CompareJoinRules` | From 0.11.0: how well each source field would do as a join key; a candidate's join rules against the running ones on a scratch copy |
| `StartAssessment`, `GetAssessment`, `ListAssessments`, `ListAssessmentFindings`, `CancelAssessment`, `ExpireAssessment` | From 0.11.0: [assessments](assessment.md) on the engine |
| `GetReplayCoverage`, `StartReplay`, `GetReplay`, `ListReplays`, `CancelReplay`, `ExpireReplay`, `ExplainEntity` | From 0.11.0: what was recorded of an interval, [replays](replay.md) of it, and why an entity is as it is |
| `ListRelationships`, `PreviewRelationshipEnd`, `EndRelationship` | From 0.11.0: a person's [relationships](relationships.md), what ending one would take away, and ending it. `ABORTED` when the previewed revision no longer holds |
| `GetRegistryRecord`, `ListRegistryReviews`, `ApplyRegistryDecision` | From 0.11.0: a person of syncd's own registry, its reviews, and a decision the console signed the approval of. `FAILED_PRECONDITION` when a person changed since the proposal |

**0.12.0** changes messages by additions only:

- **`secret_values`** (repeated string) on `SimulateConfigRequest` (4), `FirstLoadDryRunRequest`
  (4), `ExistingDryRunRequest` (5), `TestConnectorRequest` (3), `DiscoverSchemaRequest` (8),
  `PreviewConfigRequest` (7), `StartAssessmentRequest` (8), `CompareJoinRulesRequest` (7) and
  `StartReplayRequest` (7): the secret values the caller rendered into a candidate configuration,
  which the engine uses only as its running configuration does and masks in what it answers. The
  console does not send it: it leaves such values out before it calls. An engine that takes it has
  the capability `candidate-secrets-v1`.
- `BackupStatus.prune_error` (10): why older backups could not be removed after the last good one.
- A drift finding's `entity_id` (7), and `<hidden>` in place of a DN made from a sensitive
  attribute (see [Security](security.md#sensitive-attributes-and-reveal)).

**0.11.0** adds to `EngineStatus` `recovery` (37), `writes` (38), `health` (39: `healthy`,
`catching_up`, `held` or `manual`), `catching_up` (40), `registries` (41) and `anomalies` (42: the
decisions that wait), to the held reasons `unusual`, and to `RunResult` `decided`. The capabilities
are now `correlation-decisions-v1` (0.9.0), `anomaly-decisions-v1` and `interval-evidence-v1`
(0.11.0) and `candidate-secrets-v1` (0.12.0): test for one in `EngineStatus.capabilities` rather
than for a version. Simulations, dry runs, key profiles, rule comparisons and assessments share
the engine's one slot: a second answers `RESOURCE_EXHAUSTED`.

**0.10.1** adds to `ExplainRecord`'s join rules (`JoinRuleFound`, 4 to 10) `disagreeing`,
`disagrees_on`, `disagrees_in_form_only`, `occupied`, `occupied_entity_id`, `occupied_by` and
`occupied_by_key`: which records a rule found and could not join, and why. `syncd correlation
explain` shows them; the console does not.

From 0.10.0 the status gains `EngineStatus.loop_turn_micros` (34: when the run loop last went
round; 0 from a passive engine of a pair), `source_queue` (35) and `source_queue_capacity` (36:
the sources' changes waiting for the run loop, and how many fit), which the metrics
`syncd_loop_last_turn_timestamp_seconds` and `syncd_source_queue_*` carry; and an entity's
history gains `AttributeChange.partial` (5): the attribute is given by its changes, `before`
holding only the values that went and `after` only those that came, as 0.10.0 records a
multi-valued attribute that kept more than 16 of its values (a large group's members). A client
that shows `before` and `after` as whole lists needs to read it ("removed X, added Y").

From 0.9.2 the status gains `PublicationStatus.exported`: the entries the publication has
exported to its target, as recorded. From 0.9.4 the gRPC servers send HTTP/2 keepalives (every
30 seconds, dropping a connection that does not answer within 10, such as a `WatchStatus` client
gone half-open) and let at most 256 TLS handshakes be under way at once on a listener; the
connections past that wait their turn.

From 0.9.1 the status gains, by additions only: `ResolversStatus.sources`, one
`ResolverSourceStatus` per source object with a `resolve` (`source`, `staged`, `known` with
`known_valid`, `unknown`, `waiting`, `nothing_to_ask`, `looking` with `looked`, and
`asking_again`); `ResolverStatus.slow_calls` (single calls that timed out while others were
answered, no longer counted in its record errors); and `SourceStatus.next_read_micros` (when a
scheduled scrape reads next). `ResolversStatus` is there from the engine's start, not only
after its first event.

From 0.9.0 the existing calls also change by additions only: `ListUnjoined` and
`SuggestJoins` give each record's reason and filter by it (`ListUnjoined` also gives
`since_micros`); the status gains `EngineStatus.capabilities` (`correlation-decisions-v1`),
`resolvers` and `hash_keys`, `ViewStatus.identity`, `correlation` (the view's decision policy)
and `duplicates`, and `unmatched.by_reason`; `Attribute.strategy` and `anchor`,
`LineageAttribute.strategy` and `GetEntityRequest.key` (an identity key in place of an id); and
`reason`, `approval` and `dry_run` on the correlation requests, with `UnjoinRecordRequest.new_identity`.
On a view with `correlation.four_eyes`, a decision without an approval the console signed for it
is refused (`PERMISSION_DENIED` for an approval that does not check out; see
[Signed approvals](master-user-record.md#four-eyes-reasons-and-signed-approvals)).

Errors are gRPC statuses: `PERMISSION_DENIED` for a call above the caller's tier, a password call
(or, from 0.5.1, a key-carrying call on an engine with password keys) without
`api.access.passwords`, or a command or reveal on a listener that does not allow it, `UNAVAILABLE` when the engine is busy with a long operation (a command waits up to 10
seconds first; from 0.5.5 also while it exports after the initial load, releases held changes,
writes back a target's changes after an outage or delivers queued passwords, which used to queue
commands behind them; the message names the activity; from 0.8.1 a full sync or a
reconciliation answers `ApplyConfig`, `ApplyGrants` and `ListInventory` between its pages, and
from 0.9.0 also the correlation listings, `ListMismatches`, and, outside a full sync's recompute,
the correlation decisions, `ConfirmIdentityKey` and `EraseIdentity`; from 0.9.1, also
`ResolverAsk` and `ExplainRecord`), has too many commands
waiting, is stopping, or is the passive engine of a pair,
`FAILED_PRECONDITION` for password calls when no publication delivers passwords, `INVALID_ARGUMENT`,
`NOT_FOUND`, and `INTERNAL` for a command that failed.

The `syncd` command line wraps these calls (`syncd status`, `dlq`, `held`, `reconcile`,
`full-sync`, `approve`, `retry`, `discard`, `check-drift`, `apply-config`, `group review`,
`correlation suggest`, `lineage`, `report`, `unmanaged`, `adopt`, `password ...`, `backup`, ...;
from 0.7.0 `grants` (and `grants --apply FILE`, which needs the configure tier), `inventory`,
and `password reset`, `unlock` and `policy`; from 0.9.0 `correlation waiting`, `new-identity`,
`unjoin` and `duplicates`, `identity show|history|at|confirm|erase`, `resolver drift`,
`mismatches` and `dry-run first-load --engine`; from 0.9.1, `resolver ask`,
`correlation explain` and `dry-run existing --engine`; from 0.9.2 `push`; from 0.9.3
`correlation rebuild` and `discard --all`; from 0.9.4 `quality --list --after`; from 0.11.0
`approve --decision`, `reject`, `replay`, `assessment`, `correlation profile` and `compare`).
Also from 0.11.0, `assess`, `registry`, `transfer` and `migrate` work on files, a registry's
database or a transfer directory.
From 0.5.0 `syncd apply-config` is refused on an engine in strict mode (`ApplyConfig needs the
configure tier`), and on one that requires signed configurations. `syncd quarantine`
reads the store directly (read-only), not through the API. On the engine's host the command line
uses the control socket when it is configured, without a certificate (in strict mode it reads,
operates and sets passwords there, and applies no configuration); on Kubernetes,
`kubectl exec syncd-engine-0 -- syncd status` (for a release named `syncd`) does the same. See
[Operator guide](operator-guide.md). For its certificates, see
[Security](security.md#the-engine-control-api).

The source also defines `syncd.bridge.v1.JdbcBridge` (`proto/syncd/bridge/v1/jdbc.proto`), the
protocol between the engine and the JDBC bridge. It is internal to that connector; see
[Connectors](connectors.md). From 0.7.0 it also writes, for tables as targets (a `Transaction`
call; bridge 0.2.0 or later).

From 0.7.0 the source defines `syncd.connector.v1` (`proto/syncd/connector/v1/connector.proto`),
the protocol a connector written with the SDK serves and the engine calls (`Info`,
`DiscoverSchema`, `List`, `Read`, `Apply`, `Members`, `ChangeMembers`). Unlike the bridge's,
it is meant for others to implement; see [Connector SDK](connector-sdk.md).

## Password ingest API (gRPC)

Password capture agents use a listener of their own, not the control API. It is on when the engine
configuration sets `passwords.ingest.listen` (for example `0.0.0.0:7445`), which needs at least one
publication delivering passwords. The service is `syncd.v1.PasswordIngest`, in the same proto file.

| RPC | Who may call | Purpose |
|---|---|---|
| `Enroll` | Anyone with a one-time token | `{"name", "token", "csr_pem"}`: the agent sends a PKCS#10 request for its own key with the token `syncd password agent add` printed. The answer is a client certificate (subject: the agent's name, client authentication only, valid `passwords.ingest.agent_cert_days`), the agent CA's certificate and the expiry. The token is spent, and a certificate from an earlier enrollment of the same agent stops working |
| `GetPublicKey` | Enrolled agents | The engine's current password key, as `GetPasswordKey` |
| `Submit` | Enrolled agents | Queue sealed password changes; the answer counts those queued. From 0.5.0 the engine opens each change in memory and refuses one for a source the agent is not bound to, before anything is queued |
| `Renew` | Enrolled agents | From 0.5.0: a new certificate for the key of the request, for an agent that presents its current one, before it expires or after the agent CA was rotated. The earlier certificate works until the new one is first used. `syncd-capture` renews on its own |

- TLS is mutual with the engine's **agent CA**, which also issues the listener's own certificate
  (for the names in `passwords.ingest.names`). A client certificate is asked for, not required, so
  enrolling works without one. Every other call needs a certificate whose fingerprint the engine
  recorded at enrollment and has not revoked; the handshake already refuses a certificate the
  agent CA did not issue.
- A change is sealed with HPKE (RFC 9180, base mode: DHKEM(P-256, HKDF-SHA256), HKDF-SHA256,
  AES-256-GCM) to the engine's key, with the key's id as additional data. A change sealed to
  another key is refused, so the agent fetches the key again.
- The sealed plaintext's layout is internal to syncd. Rather than writing an agent of your own,
  use the `syncd-capture` agent (from 0.5.0), or run `syncd password agent enroll` once and
  `syncd password set --agent-dir DIR ...` from a script.
- From 0.5.0 both engines of an HA pair answer on the ingest listener: the passive one hands each
  call to the active one (`ForwardPasswordIngest`), which checks the agent as its own listener
  would. The passive engine's listener starts once it has its first snapshot.

See [Password synchronisation](password-sync.md) for the agents and the commands, and
[Security](security.md#password-synchronisation) for the cryptography.

## Prometheus metrics

When the engine's host configuration sets `api.metrics_listen` (for example `127.0.0.1:9464`), the
engine serves `GET /metrics` there in the Prometheus text format, over plain HTTP, without
authentication. It carries counters and states only, no attribute values or configuration. It cannot
be set from the console. The engine's container image sets it to `0.0.0.0:9464`, and the Helm
chart's `engine.metrics.serviceMonitor.enabled` adds a `ServiceMonitor` for it, whose targets get
the job label `engine.metrics.job` (`syncd`).

Added in 0.3.0:

| Metric | Type | Meaning |
|---|---|---|
| `syncd_view_quarantined{view}` | gauge | Entities whose exports a failing rule (`on_error: quarantine`) holds back; 0 for views with none |
| `process_cpu_seconds_total` | counter | User and system CPU time of the engine process; its rate is the CPUs in use |
| `process_threads` | gauge | Threads of the engine process |
| `process_open_fds` | gauge | Open file descriptors of the engine process |

Added in 0.4.0:

| Metric | Type | Meaning |
|---|---|---|
| `syncd_held_changes{publication,reason}` | gauge | Changes planned but not applied, by why they wait (`window`, `overdue`, `modifications`, `additions`, `deletions`, `canary`, `canary_failed`, `report`) |
| `syncd_window_opens_timestamp_seconds{publication}` | gauge | When the publication's change window next opens, while it is closed |
| `syncd_canary_failed{publication}` | gauge | 1 while a canary failed and the rest of its change waits for approval |
| `syncd_shadow_planned{publication,kind}` | gauge | Operations a report-mode publication would send |
| `syncd_deprovision_pending{publication,stage}` | gauge | Leavers waiting for this stage of a staged leaver policy |
| `syncd_timers_pending` | gauge | Persisted timers armed (effective dates, leaver stages, windows, canaries) |
| `syncd_timers_next_due_timestamp_seconds` | gauge | When the earliest timer fires |
| `syncd_groups{publication}` | gauge | Computed groups of the publication |
| `syncd_groups_manual_members{publication}` | gauge | Computed groups holding members their filter does not produce |
| `syncd_groups_expired{publication}` | gauge | Computed groups past their expiry and not reviewed since |
| `syncd_groups_review_due{publication}` | gauge | Computed groups whose review is due |
| `syncd_unmatched_records{view,source}` | gauge | Source records waiting to join an entity |
| `syncd_unmatched_oldest_seconds{view}` | gauge | How long the longest-waiting unjoined record has waited |
| `syncd_unmatched_ageing{view}` | gauge | Unjoined records older than `correlation.unmatched_alert_after` |
| `syncd_quality_failing{view,check,severity}` | gauge | Entities failing a data-quality check |
| `syncd_history_entries` | gauge | Entity history entries kept, as of the last prune |
| `syncd_history_oldest_timestamp_seconds` | gauge | When the oldest history entry kept was written |
| `syncd_history_last_prune_timestamp_seconds` | gauge | When history was last pruned |
| `syncd_history_pruned_total` | counter | History entries pruned since the engine started |
| `syncd_backup_interval_seconds` | gauge | Seconds between scheduled backups |
| `syncd_backup_last_success_timestamp_seconds` | gauge | When the last scheduled backup succeeded |
| `syncd_backup_last_failure_timestamp_seconds` | gauge | When a scheduled backup last failed |
| `syncd_backup_last_bytes` | gauge | The compressed size of the last successful backup |
| `syncd_backup_pruned_total` | counter | Backups removed by `engine.backup.keep` since the engine started |
| `syncd_ha_active{pair,name}` | gauge | 1 when this engine holds its pair's lease, 0 when passive |
| `syncd_ha_lease_expires_timestamp_seconds{pair,name}` | gauge | When the lease expires unless its holder renews it |
| `syncd_ha_snapshot_age_seconds{pair,name}` | gauge | Age of the newest store snapshot, taken (active) or received (passive) |
| `syncd_ha_snapshot_interval_seconds{pair,name}` | gauge | Seconds between snapshots |
| `syncd_source_rows_skipped_total{source,mode}` | counter | Rows a full read skipped as bad (CSV sources with `on_error: skip`) |
| `syncd_entra_skipped_synced_users{target}` | gauge | Exports to an Entra ID target refused because the user is synced from on-premises |

Added in 0.4.1:

| Metric | Type | Meaning |
|---|---|---|
| `syncd_password_deliveries_total{publication,outcome}` | counter | Captured password changes since the engine started, per publication: `delivered`, `failed` (refused by the target, or expired) or `dropped` (the publication is in report mode). Every outcome of every publication delivering passwords is served, 0 until it moves. Failures no publication can be named for (a change that does not open, or from a source no publication delivers from) have an empty `publication` |
| `syncd_password_waiting{publication}` | gauge | Changes waiting for the publication's target (the account not there yet, or the target unreachable), as of the last delivery pass |

0.4.1 adds two alert rules, in both rule files and the chart's PrometheusRule:
`SyncdPasswordDeliveryFailures` (a publication's failed deliveries rose in 15 minutes) and
`SyncdPasswordChangesDropped` (changes were dropped in the last hour because the publication is
in report mode), both `warning`.

Added in 0.5.0:

| Metric | Type | Meaning |
|---|---|---|
| `syncd_source_throttled_total{source}` | counter | Requests a REST source's service throttled (429, 503), each waited for and tried again |
| `syncd_target_unmanaged{publication}` | gauge | Entries of the kind the publication manages that its target holds and no publication exported, as of the last unmanaged-entries pass (ignored ones left out) |
| `syncd_target_unmanaged_ignored{publication}` | gauge | Unmanaged entries an `unmanaged.ignore` pattern hides |
| `syncd_target_unmanaged_privileged{publication}` | gauge | Members of privileged groups that no rule accounts for |
| `syncd_target_unmanaged_checked_timestamp_seconds{publication}` | gauge | When the last unmanaged-entries pass ended |
| `syncd_target_unmanaged_failed{publication}` | gauge | 1 when the last pass could not finish (the counts are then partial) |
| `syncd_ha_snapshot_size_bytes`, `syncd_ha_snapshot_shipped_bytes`, `syncd_ha_snapshot_files`, `syncd_ha_snapshot_files_reused` (`{pair,name}`) | gauge | The newest snapshot's size, the bytes of it that were new, its files, and the files the passive engine held already |
| `syncd_ha_password_follower_connected{pair,name}` | gauge | On the active engine: 1 while the passive engine follows the password queue |
| `syncd_ha_password_changes_unreplicated_total{pair,name}` | counter | On the active engine: password changes accepted without the passive engine's acknowledgement |
| `syncd_password_key_age_seconds` | gauge | Age of the current password key |
| `syncd_password_previous_keys` | gauge | Rotated password keys still opening what was sealed to them |
| `syncd_password_agent_ca_expiry_seconds` | gauge | Seconds until the agent CA's certificate expires |
| `syncd_password_agent_cert_expiry_seconds` | gauge | Seconds until the first enrolled agent's certificate expires; negative once one has |
| `syncd_password_changes_refused_total` | counter | Changes an agent submitted for a source it is not bound to |
| `syncd_password_agents_unbound` | gauge | Enrolled agents bound to no source (enrolled before 0.5.0) |
| `syncd_license_state{state,source}` | gauge | 0 licensed or evaluating, 1 a warning, 2 the grace period, 3 publishing blocked |
| `syncd_license_managed_identities`, `syncd_license_managed_identities_limit` | gauge | People the engine exports to at least one target, each counted once; the license's limit |
| `syncd_license_expiry_seconds` | gauge | Seconds until the license expires |
| `syncd_license_development_key` | gauge | 1 when the build accepts the development license key, or the license was signed with it |

0.5.0 adds nine alert rules: `SyncdGroupReviewsDue`, `SyncdLicenseWarning`,
`SyncdLicenseGracePeriod`, `SyncdLicensePublishingBlocked`, `SyncdLicenseDevelopmentKey`,
`SyncdPasswordAgentCertExpiring` (14 days before an agent's certificate expires),
`SyncdPasswordKeyOld` (a password key older than a year), `SyncdUnmanagedEntriesGrew` and
`SyncdUnmanagedPrivilegedMembersGrew`. Copy the rule file again, or upgrade the chart with
`prometheusRule.enabled`; the unmanaged-entries expressions were not run through `promtool`.

Added in 0.9.0, for the [master user record](master-user-record.md#metrics-and-alerts):

| Metric | Type | Meaning |
|---|---|---|
| `syncd_resolver_waiting`, `syncd_resolver_in_flight`, `syncd_resolver_unknown`, `syncd_resolver_unknown_ageing` | gauge | Records with no resolver answer for their current values; requests in flight (one per attribute a record waits on); records the registry does not know, and those past `unknown_alert_after` |
| `syncd_resolver_waiting_oldest_seconds` | gauge | How long the longest-waiting record has waited for a resolver |
| `syncd_resolver_calls_total`, `syncd_resolver_failures_total`, `syncd_resolver_request_errors_total`, `syncd_resolver_unknown_answers_total`, `syncd_resolver_seconds_total`, `syncd_resolver_forgotten_total` (`{resolver}`) | counter | Single calls, failed calls, record errors, answers of none, seconds spent, and known answers that came back unknown (kept) |
| `syncd_resolver_bulk_calls_total`, `syncd_resolver_bulk_requests_total` (`{resolver}`) | counter | Bulk calls and the requests they carried |
| `syncd_resolver_bulk_batch_size{resolver}` | gauge | The bulk batch size, served only while timeouts have reduced it |
| `syncd_resolver_bulk_disabled{resolver}` | gauge | 1 while the bulk procedure is turned off |
| `syncd_resolver_failing{resolver}` | gauge | 1 while the registry fails (not a record error, not a bulk procedure turned off) |
| `syncd_resolver_last_success_timestamp_seconds{resolver}` | gauge | When a call last succeeded; the engine's start until the first |
| `syncd_resolver_records_waiting`, `syncd_resolver_records_waiting_oldest_seconds` (`{resolver}`) | gauge | Records waiting for this resolver, and the oldest wait |
| `syncd_resolver_call_duration_seconds{resolver,kind}` | histogram | Call times, `single` or `bulk` |
| `syncd_unmatched_by_reason{view,reason}`, `syncd_unmatched_oldest_by_reason_seconds{view,reason}` | gauge | Records waiting to join, per reason, and the oldest per reason |
| `syncd_identity_keys`, `syncd_identity_held`, `syncd_identity_fingerprint_unknown`, `syncd_identity_other_key` (`{view}`) | gauge | The identity ledger's keys; entities held for an operator; retired identities whose fingerprint is not compared; records kept from an earlier `identity.key` |
| `syncd_source_duplicates`, `syncd_source_duplicate_groups` (`{view,source,action}`) | gauge | Records of one source sharing a join key with another, and their groups |

Added in 0.9.1:

| Metric | Type | Meaning |
|---|---|---|
| `syncd_resolver_source_staged{source}` | gauge | Records staged of a source object with a `resolve`, as of the last commit |
| `syncd_resolver_source_known{source}` | gauge | Its records with an answer of a value for their current values; absent while the source's staged records are looked through |
| `syncd_resolver_source_unknown{source}`, `syncd_resolver_source_waiting{source}` | gauge | Its records the registry answered none for; its records with no answer for their current values |
| `syncd_resolver_source_nothing_to_ask{source}` | gauge | Its records with nothing to ask the registry with (every argument is NULL): not asked about |
| `syncd_resolver_source_looking{source}` | gauge | 1 while the source's staged records are looked through for ones to ask about, or a look is due |
| `syncd_resolver_slow_calls_total{resolver}` | counter | Single calls that timed out while other calls of the resolver were answered (0.9.0 counts them in `syncd_resolver_request_errors_total`) |

Added in 0.10.0:

| Metric | Type | Meaning |
|---|---|---|
| `syncd_loop_last_turn_timestamp_seconds` | gauge | When the run loop last went round: at least every second while it waits for work, not during one long operation or slow export. Old while `syncd_engine_busy` is 0: the loop is stuck. Absent from a passive engine of a pair, and until the loop first goes round |
| `syncd_source_queue_events`, `syncd_source_queue_capacity` | gauge | The sources' changes read and waiting for the run loop, and how many fit; a source waits while the queue is full |
| `syncd_data_dir_free_bytes`, `syncd_data_dir_size_bytes` | gauge | Space free for the engine, and in all, on the file system of `engine.data_dir`; sampled every 15 seconds |
| `syncd_store_sst_bytes`, `syncd_store_live_data_bytes`, `syncd_store_pending_compaction_bytes`, `syncd_store_memtable_bytes` | gauge | The store's files, RocksDB's estimate of what of them is current and of what compaction has yet to rewrite (writes are slowed past 64 GiB, stopped past 256 GiB), and writes not yet flushed |
| `syncd_store_block_cache_usage_bytes`, `syncd_store_block_cache_pinned_bytes`, `syncd_store_block_cache_capacity_bytes` | gauge | The block cache (`engine.cache_mb`): what it holds, the index and filter blocks pinned in it, and its capacity |
| `syncd_store_background_errors` | gauge | Errors of the store's flushes and compactions since the engine started (a full disk, for one); after one RocksDB may refuse every write |
| `syncd_store_write_stopped`, `syncd_store_delayed_write_rate_bytes` | gauge | 1 while RocksDB stops writes; the rate it holds writes to while it slows them (0 when it does not) |

0.10.0 adds five alert rules: `SyncdLoopStalled`, `SyncdDiskSpaceLow`, `SyncdDiskSpaceCritical`,
`SyncdStoreBackgroundErrors` and `SyncdStoreWritesSlowed`, and `SyncdRuleErrors` says the log
names a rule's first 10 failures a minute. The console serves metrics of its own from 0.10.0,
on an address of their own (`CONSOLE_METRICS_LISTEN`, off unless set):
`syncd_console_http_request_duration_seconds` (a histogram of requests by route template,
method and status), `syncd_console_db_connections{state}`, `syncd_console_db_max_connections`,
`syncd_console_task_up` and `syncd_console_task_restarts_total` (see
[Operator guide](operator-guide.md#monitoring)).

0.10.2 and 0.11.0 add no metric and no alert rule; from 0.11.0 `syncd_held_changes` has the reason
`unusual`.

Added in 0.12.0, on the engine:

| Metric | Type | Meaning |
|---|---|---|
| `syncd_health_state{state}` | gauge | The engine's health as `syncd status` gives it: 1 for the current state of `healthy`, `catching_up`, `held` (changes wait for approval) and `manual` (it needs an operator) |
| `syncd_source_recovery_required{source}` | gauge | 1 while the source must send its data again: a takeover or a restore lost changes it does not repeat |
| `syncd_backup_prune_failed` | gauge | 1 when older backups could not be removed after the last successful one |
| `process_max_fds` | gauge | The open files the process may have (the soft limit); Linux only |

`syncd_source_rows_skipped_total` also counts LDAP entries without the anchor attribute, from
0.12.0.

Added in 0.12.0, on the console's metrics address, for the [assistant](assistant.md):

| Metric | Type | Meaning |
|---|---|---|
| `syncd_console_assistant_state{state}` | gauge | 1 for how it stood when this console last looked: `off`, `stopped` (by the switch in the settings), `unavailable` or `ready` |
| `syncd_console_assistant_running` | gauge | Requests under way in this process |
| `syncd_console_assistant_runs_total{domain,outcome}` | counter | Requests that ended. `domain`: `sync`, `governance` or `self`; `outcome`: `answer`, `review_required`, `clarification`, `blocked`, `failed` or `withheld` |
| `syncd_console_assistant_run_failures_total{reason}` | counter | Requests that failed or were withheld, by why |
| `syncd_console_assistant_run_duration_seconds{domain}` | histogram | How long requests took |
| `syncd_console_assistant_model_request_duration_seconds{answer}` | histogram | Requests sent to the model, by what came back |
| `syncd_console_assistant_tools_total{family,result}` | counter | Tools it ran: `read`, `draft`, `simulate` or `store` |
| `syncd_console_assistant_tokens_total{kind}` | counter | `input` and `output` as the provider counted them, and `allowance`: the most that requests without a count can have taken |
| `syncd_console_assistant_uncounted_requests_total` | counter | Requests to the model whose tokens are not known |
| `syncd_console_assistant_refused_total{reason}` | counter | Requests answered `429`, by the limit met: `account`, `console`, `deployment`, `account_day`, `deployment_day` or `confirming` |
| `syncd_console_assistant_proposals_total{kind,event}` | counter | What became of its proposals: `created`, `discarded`, `confirmed`, `repeated`, `refused`, `expired` or `switched_off` |

0.12.0 adds seven alert rules, 52 in all: `SyncdEngineMissing`, `SyncdNeedsOperator`,
`SyncdPasswordChangesUnreplicated`, `SyncdBackupPruneFailed`, `SyncdOpenFilesNearLimit`,
`SyncdConsoleDown` and `SyncdConsoleTaskDown`. `SyncdChangesNeedApproval` also counts `unusual`
changes, and `SyncdPasswordDeliveryFailures` and `SyncdPasswordChangesDropped` are raised per
engine, with `job` and `instance`: check the routes and silences that match on their labels.

0.9.2, 0.9.3 and 0.9.4 add no metric and no alert rule. From 0.9.4 the endpoint gives up
on a client that does not take its answer within 10 seconds.
0.9.1 adds one alert rule, `SyncdRegistryHeldNotAsked`.
0.9.0 adds eight alert rules: `SyncdResolverFailing`, `SyncdResolverNoRecentSuccess`,
`SyncdResolverWaitingAgeing`, `SyncdResolverUnknownAgeing`, `SyncdUnmatchedConflict`,
`SyncdEscalationAgeing`, `SyncdIdentityKeyReused` and `SyncdSourceDuplicates`. 0.8.1 adds no
metric; from 0.8.1 the metrics taken from the engine's status can be up to a second late.

In 0.4.0 the shipped alert rules gained eight (the 0.4.0 release notes said seven): `SyncdChangesNeedApproval`, `SyncdCanaryFailed`,
`SyncdGroupsExpired`, `SyncdUnmatchedRecordsAgeing`, `SyncdQualityErrors`, `SyncdBackupStale`,
`SyncdHaNoActive` and `SyncdHaSnapshotStale`. `SyncdMemoryNearLimit` no longer selects
`job="syncd"`; up to 0.11.0 only `SyncdEngineDown` needs the scrape job's name. From 0.12.0
`SyncdEngineMissing` needs it too, and `SyncdConsoleDown` expects the console's job to be called
`syncd-console`. On Kubernetes,
`engine.metrics.prometheusRule.enabled` installs them as a PrometheusRule. The process metrics,
like `process_resident_memory_bytes` and `syncd_memory_limit_bytes`, are served on Linux only.
All the metrics, the alert rules and how to scrape them are in the
[Operator guide](operator-guide.md).
