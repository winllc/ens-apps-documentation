# API reference

The portal has two HTTP APIs, both behind the web tier on the portal's own origin
(`https://portal.example.com/api/...`):

- the **integration API** under **`/api/v1`**, for other systems: versioned, described by an OpenAPI
  document, and called with an **API token**;
- the **portal API** under the rest of `/api`, which the web client uses with a signed-in session.
  Scripts can call it too, but it is not versioned.

The audit trail's pull API (`/api/audit/events`) has tokens of its own; see [Audit log](#audit-log).

## Integration API (`/api/v1`)

Other systems search and read directories, change entries and manage group members through it. Every
call goes through the same permission checks, namespace confinement, form validation and audit trail
as the portal's pages.

### The OpenAPI document

Served at **`/api/v1/openapi`** (JSON), or `/api/v1/openapi.yaml` for YAML, without signing in. Its
server is `PORTAL_PUBLIC_URL`. CI generates it with the tests and keeps a copy in the source
repository (`backend/openapi/dsp-api-v1.json`).

### Endpoints and scopes

| Call | Scope |
|---|---|
| `GET /api/v1/directories`, `GET /api/v1/directories/{id}` (the fields of its form) | `entries:read` or `groups:read` |
| `GET /api/v1/directories/{id}/entries?q=&page=&pageSize=`, `GET /api/v1/directories/{id}/entry?dn=` | `entries:read` |
| `POST /api/v1/directories/{id}/entries` `{"parentDn", "values"}`, `PATCH /api/v1/directories/{id}/entry?dn=` `{"values"}` | `entries:write` |
| `DELETE /api/v1/directories/{id}/entry?dn=` | `entries:delete` |
| `GET /api/v1/directories/{id}/members?dn=[&attribute=]` | `groups:read` |
| `POST /api/v1/directories/{id}/members?dn=` `{"add": [], "remove": []}` | `groups:write` |

```bash
curl -H "Authorization: Bearer $DSP_TOKEN" \
  "https://portal.example.com/api/v1/directories/staff/entries?q=smith"

curl -X POST -H "Authorization: Bearer $DSP_TOKEN" -H "Content-Type: application/json" \
  -d '{"add": ["uid=jdoe,ou=people,dc=example,dc=com"], "remove": []}' \
  "https://portal.example.com/api/v1/directories/groups/members?dn=cn=staff,ou=groups,dc=example,dc=com"
```

Member changes are value-level adds and deletes, never a replace of the list (see
[Import and export → Bulk membership](import-export.md#bulk-membership)). From v0.0.9
`GET .../members` returns every member of a group the directory answers in ranges (Active Directory,
over 1,500 members).

From v0.0.14 `GET .../entries` sorts and pages the whole search, no longer only its first 1,000
matches: a directory that offers server-side sort and the virtual list view sorts it, and `total`
counts every match; otherwise the portal sorts the first `LIST_SORT_MAX_ENTRIES` matches (10,000)
itself, and `truncated` is `true` when more matched (`total` is then how many were sorted). `sort`
is an attribute the list shows or the form holds, or `dn`; any other sorts by the title attribute.
See [Configuration → Sorting and paging the list view](configuration.md#list-view).

**Versions** (v0.0.14). `GET .../entry` answers with an `ETag`, the entry's version (also its
`version` field). A `PATCH .../entry` with `If-Match: "<version>"` is refused with `412` and
`"code": "entry_changed"` when the entry has changed since; without `If-Match` it is made as before.
Either way, where the directory supports the LDAP assertion control (RFC 4528: its root DSE lists
`1.3.6.1.1.12` under `supportedControl`), a change that lands on values changed between the
portal's read and its write is refused with `409` and `"code": "CHANGED"` rather than overwriting
them. The header and the `version` field are additive; integrations that update entries should
handle 409 and 412 by reading the entry again.

From v0.0.9 two answers of `POST .../entries` and `PATCH .../entry` are new (they are the same on
the portal API's `POST` and `PUT`):

- **400, the entry would leave the directory.** A create or change after which the entry would no
  longer match the definition's filter is refused before anything is written; the message ends
  *(it would not match the directory's filter ...)*.
- **`"code": "partially_saved"`.** A `PATCH` that changes the naming attribute makes the other
  changes first and renames the entry last. If the directory refuses the rename, the other changes
  stay: the answer has the directory's error status (usually 400), `"code": "partially_saved"`,
  and a message that ends with the entry's DN as it now is (*The entry is now ...*). Don't repeat
  the whole request; read the entry and decide about the rename. The audit trail records what was
  done (`entry.update`, success, with `details.partial`), and `entry.changed` is sent for it.

From v0.0.6 each directory in `GET /api/v1/directories` (and in `directory` of
`GET /api/v1/directories/{id}`) also has `directory`: the id of the LDAP directory its entries are in
(`default` with one directory; see [Configuration → Several directories](configuration.md#several-directories)).
A token acts as its creator in the directory the creator signed in to. Additive: clients that ignore
unknown fields need no change.

### API tokens

*Administration → Integrations → API tokens*

- **Created by an administrator** with a name, scopes, an expiry (at most `API_TOKEN_MAX_DAYS`,
  default 365), optionally a list of directories, and optionally its own rate limit. The value
  (`dspat_…`) is shown **once**; only its SHA-256 is kept. Tokens can be revoked at once; the list
  shows each token's last use.
- **Never more than its creator.** A token acts as the administrator who created it, with their
  rights *as the directory has them at the time of the call* (read again at most once a minute),
  narrowed by its scopes and directories. If they lose a permission or their entry, so does the
  token. A creator whose account the directory marks disabled or locked (`nsAccountLock: true`,
  Active Directory's ACCOUNTDISABLE flag in `userAccountControl`, or `pwdAccountLockedTime`) makes
  every call fail with `401 token_owner_disabled` until the account is enabled again. Rights a
  single sign-on provider asserted at their sign-in don't carry over.
- **Only for `/api/v1`.** A token opens nothing else, and `/api/v1` accepts nothing but a token (no
  session cookie), which is why it needs no `X-DSP-Request` header. No session is created; the token
  is never logged.
- **Refused**: missing, unknown, expired or revoked tokens get `401` (and an `access.denied` audit
  event); a missing scope gets `403 insufficient_scope`.
- **Rate limit**: `API_RATE_LIMIT_PER_MINUTE` (120) per token unless the token sets its own; over it,
  `429` with `Retry-After`. The count is kept in each API replica's memory, so with several replicas
  a token can make up to the limit on each (also from v0.0.4). An address that presents
  more than `API_FAILED_TOKEN_LIMIT_PER_MINUTE` (30) unknown, expired or revoked tokens a minute gets
  `429` instead of `401` for further bad ones; a request with a valid token is never refused by it.
  From v0.0.4, with the shared database, that per-address count is kept in the database
  (`dsp_rate_limit`, Flyway V4), so it holds across replicas; should the database fail, a replica
  counts in its own memory meanwhile (a warning at most once a minute).
- **Audited**: `api.token-created`, `api.token-revoked`; a token's changes name it
  (`details.apiClientId`, `authMethod: api-token`). From v0.0.14 a token is not created while the
  audit trail can't be written, and one whose `api.token-created` event fails is revoked (by
  `system`) before the error is returned.
- **Storage**: `DATA_DIR/api-tokens.json`, or the shared database.

| Variable | Default | Helm | Description |
|---|---|---|---|
| `API_TOKEN_MAX_DAYS` | `365` | `integrations.api.maxTokenDays` | The longest lifetime an administrator may give a token |
| `API_RATE_LIMIT_PER_MINUTE` | `120` | `integrations.api.rateLimitPerMinute` | Requests per minute per token, unless the token sets its own (per replica) |
| `API_FAILED_TOKEN_LIMIT_PER_MINUTE` | `30` | | Bad tokens one address may present a minute before `429` (from v0.0.4, across replicas with the shared database) |

Token administration (session, administrator, `X-DSP-Request: 1`):

| Method | Path | Description |
|---|---|---|
| GET | `/api/admin/api-tokens` | The tokens (never their values), with last use |
| GET | `/api/admin/api-tokens/settings` | Scopes and limits |
| POST | `/api/admin/api-tokens` | Create; the answer holds the token, once |
| DELETE | `/api/admin/api-tokens/{id}` | Revoke |

### Webhooks

The portal also posts signed events (`entry.changed`, `group.membership_changed`, `form.submitted`)
to HTTPS receivers. See [Webhooks](webhooks.md).

## Portal API conventions

| Topic | Rule |
|---|---|
| Format | JSON request and response bodies |
| Authentication | Session cookie `DSP_SESSION`, obtained from `POST /api/auth/login`, `POST /api/auth/x509` or [single sign-on](single-sign-on.md) |
| CSRF | Every POST, PUT and DELETE must send `X-DSP-Request: 1` (otherwise 403). Not needed on `/api/v1`, which takes only API tokens. From v0.0.14 the web client sends it on every request, GETs included, and certificate auto sign-in through `GET /api/auth/me` needs it (or `Sec-Fetch-Site: same-origin`) |
| Admin | `/api/admin/**` requires an administrator (otherwise 403 *Administrator access required*) |
| Errors | `{"error": "message"}`, with field details (`details`) for validation errors (400 *Invalid request*) and, for some errors, a machine-readable `code` (`session_expired`, the license codes below, `ranged_values`, `partially_saved`, `license_refused`; from v0.0.14 also `entry_changed`, `CHANGED`, `configuration_newer`, `rate_limited`, `license_clock_not_ahead`) |
| Status codes | 200, 201 (created), 202 (background job), 204 (deleted), 400, 401 (*Authentication required*, or `"code": "session_expired"`), 403, 404, 405, 409 (conflict, e.g. form in use), 412 (v0.0.14: the entry changed since it was read), 413 (v0.0.14: a license upload over 64 KB), 415, 429 (throttled / too many tasks), 500, 503 (the audit store can't be written) |
| Framework errors (v0.0.14) | A request with an unsupported content type, a wrong method or a parameter of the wrong type (`?page=abc`) gets the matching 4xx status (for example 415, 405, or 400 naming the parameter) instead of 500 |
| Configuration in a newer format (v0.0.14) | With the shared database, during a rolling upgrade, a change of the configuration on an instance still on the older release answers 409 with `"code": "configuration_newer"` once a newer release has stored it in a format the older one doesn't know |
| License errors | 403 with `"code"` `license_required` (unlicensed), `license_read_only` (a write while read-only) or `feature_not_licensed` (with `"feature": "<id>"`) |
| Background polling | Requests that should not count as user activity send `X-DSP-Background: 1`; they don't extend the session's idle time |
| Background work | `202 {"pending": true, "job": {...}}`; follow it with `/api/jobs/{id}` and `/api/jobs/{id}/result` |
| DN parameters | Entries are addressed with a `dn` query parameter (URL-encoded) |

```bash
# Sign in and list the directories (curl example)
curl -c jar -H 'Content-Type: application/json' -H 'X-DSP-Request: 1' \
     -d '{"username":"alice","password":"password"}' https://portal.example.com/api/auth/login
curl -b jar https://portal.example.com/api/definitions
```

## Public

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Liveness, kept for existing monitoring: `{"ok": true}` |
| GET | `/api/v1/openapi`, `/api/v1/openapi.yaml` | The integration API's OpenAPI document |
| GET | `/api/info` | `mode`, `connected` (whether the directory answers), `version`, `auth` (`password`, `x509`, `x509AutoLogin`, and `sso`: a list of `{id, label, url}` for each single sign-on button; from v0.0.6 `directories`, a list of `{id, name}` when more than one directory is enabled, else absent), `loginHint`, `banner`, and `consent` (the consent banner's `title` and `text`, or null). `baseDn` (of the user's directory) only for signed-in users; `ldapUrl` (the first directory's first server) and `error` only for administrators. With several directories `connected` is the first directory's. From v0.0.9 the directory is asked at most every 10 seconds; calls in between get the last answer |
| GET | `/livez`, `/readyz` | Liveness and readiness probes on the API's own port. Not published by the web tier |
| GET | `/actuator/health`, `/actuator/health/liveness`, `/actuator/health/readiness` | Spring Boot's probes (on the management port when `MANAGEMENT_SERVER_PORT` is set). Details only for administrators. Not published by the web tier |
| GET | `/actuator/prometheus` | Prometheus metrics, on the management port only |

## Authentication

| Method | Path | Body / params | Description |
|---|---|---|---|
| POST | `/api/auth/consent` | — | Acknowledge the notice-and-consent banner for this browser session. Returns `{"consentRequired": false}`. Reachable without signing in |
| POST | `/api/auth/login` | `{"username", "password"}`; v0.0.6: optional `"directory"` (an id from `/api/info`; none: the first directory; an unknown or disabled one: 400) | Password sign-in. Returns `{"user": SessionUser}`. 401 for bad credentials, 429 when throttled, 403 when password sign-in is disabled, 403 `consent_required` when the consent banner has not been acknowledged. From v0.0.14 also 429 with `"code": "rate_limited"` and `Retry-After` over `LOGIN_RATE_LIMIT_PER_MINUTE` (from the web tier, over `WEB_SIGN_IN_LIMIT_PER_MINUTE`). Every sign-in starts a new session |
| POST | `/api/auth/x509` | — | Sign in with the presented client certificate. 403 `consent_required` as above; from v0.0.14 429 `rate_limited` as above |
| POST | `/api/auth/logout` | — | Sign out and invalidate the session. Returns `{"ok": true, "consentRequired": ...}`: whether the banner must be acknowledged again before the next sign-in. From v0.0.4, when signing out at the identity provider applies (`SSO_OIDC_PROVIDER_LOGOUT`, `SSO_SAML_SINGLE_LOGOUT`), also `redirect`: the address the web client goes to next. See [Single sign-on → Signing out](single-sign-on.md#signing-out) |
| GET | `/api/auth/me` | — | `{"user": SessionUser or null, "consentRequired": ...}`. With X.509 auto-login enabled, it may sign the user in (only once the banner, if enabled, has been acknowledged), or return `certificateError`. From v0.0.14 it signs in only a request that carries `X-DSP-Request` or `Sec-Fetch-Site: same-origin` |

| GET | `/api/auth/sso/authorize/oidc` | — | Start an OpenID Connect sign-on (a browser redirect); the provider returns to `/api/auth/sso/callback/oidc` |
| GET | `/api/auth/sso/saml/authenticate/saml` | — | Start a SAML sign-on; the provider posts to `/api/auth/sso/saml/acs/saml` |
| GET | `/api/auth/sso/saml/metadata` | — | This service provider's SAML metadata, for the identity provider |

`SessionUser` contains `username`, `dn`, `displayName`, `mail`, `groups`, `isAdmin`, `authMethod`
(`password`, `x509`, `oidc` or `saml`) and `certificateSubject` (certificate sign-ins only). From
v0.0.6 also `directory`: the id of the LDAP directory the user signed in to. See
[Single sign-on](single-sign-on.md).

## Directories and entries

| Method | Path | Params / body | Description |
|---|---|---|---|
| GET | `/api/definitions` | — | Definitions the user can access, with effective access |
| GET | `/api/definitions/{id}` | — | `{"definition", "form"}`; 403 without access |
| GET | `/api/directories/{id}/entries` | `q` (≤ 256 characters), `page` (1–10000), `pageSize` (1–200), `sort` (attribute), `order` (`asc`/`desc`) | List and search entries. From v0.0.14 the whole search is sorted and paged, as for the integration API above (`total`, `truncated`) |
| GET | `/api/directories/{id}/entry` | `dn` | One entry. From v0.0.14 with its `version`, also as the `ETag` |
| POST | `/api/directories/{id}/entries` | `{"parentDn", "values": {attr: value or [values]}}` | Create; returns 201. From v0.0.9: 400 when the entry would not match the definition's filter |
| PUT | `/api/directories/{id}/entry` | `dn`; `{"values": {...}}`; v0.0.14: optional `"expected"` and `If-Match` | Update (and rename when the naming value changes). From v0.0.9 the rename is made last: if the directory refuses it after the other changes were made, the answer has `"code": "partially_saved"` and names the entry's current DN. 400 when the entry would no longer match the definition's filter. From v0.0.14: `expected` gives, for attributes in `values`, the values they held when the form was opened; a field changed since by someone else is refused with 412 `entry_changed`, naming it in `details`, while the others save as before. `If-Match` with the entry's version refuses the save (412 `entry_changed`) if anything changed. 409 `CHANGED` when the directory reports a change between the read and the write |
| DELETE | `/api/directories/{id}/entry` | `dn` | Delete; returns 204 |
| GET | `/api/directories/{id}/options/{fieldId}` | `q` (typed text) or repeated `value` (labels for stored values, ≤ 200) | Drop-down options. From v0.0.9, a user without read access to the definition gets them only when the definition finds an entry of their own (403 otherwise): searching and listing only for fields they may edit in self service, and for other fields only the labels of values their own entry holds. From v0.0.14 listing and searching (`q`, or no `value`) need write access to the directory with the field editable when creating or updating, or the field editable on the user's own profile with their own entry found (403 otherwise); labels by `value` stay available to readers |
| GET | `/api/me/entries` | — | **My profile**: per self-matching definition, the user's entries and self-editable attributes |
| PUT | `/api/me/{id}/entry` | `dn`; `{"values": {...}}`; v0.0.14: `expected`, `If-Match` as above | Self-service update of the user's own entry |
| POST | `/api/directories/{id}/export` | `q`, `format` (`csv` or `ldif`) | Export the entries matching the search (up to `EXPORT_MAX_ENTRIES`). Audited as `data.exported` |
| GET | `/api/directories/{id}/members` | `dn`, `attribute` | A group's members; from v0.0.9 all of them, also when the directory returns them in ranges |
| POST | `/api/directories/{id}/members/export` | `dn`, `attribute`, `format` | Export a group's members |
| POST | `/api/directories/{id}/members` | `dn`; `{"add": [], "remove": []}` | Bulk membership change (up to `BULK_MAX_MEMBERS`) |
| POST | `/api/directories/{id}/import` | `format` (`csv`/`ldif`), `mode` (`create`, `update` or `upsert`, the default), `dryRun`; the file as the body | Import, or check the file with `dryRun=true`. Long imports answer 202 as a background job |

See [Import and export](import-export.md).

## Group access

From v0.0.7. Licensed by `directory-editor` **or** `self-service-profile` (either one; without both,
403 `feature_not_licensed`). Any signed-in user; who may decide or manage members is checked per
group (its owners, and editors of the definition). See
[Admin guide → Group access](admin-guide.md#group-access).

| Method | Path | Params / body | Description |
|---|---|---|---|
| GET | `/api/groups/directories` | — | The group directories the user can look groups up in |
| GET | `/api/groups` | `q` (≤ 256 characters), `definition` | Search groups, each with the user's membership, ownership and request |
| GET | `/api/groups/mine` | — | The user's groups |
| GET | `/api/groups/{definitionId}/group` | `dn` | One group |
| POST | `/api/groups/{definitionId}/requests` | `dn`; `{"reason", "until"}` | Ask to join; returns 201. 409 when already a member, 403 when the group doesn't take requests. v0.0.11: optional `until`, the last day of the access asked for; 409 when the group is open (join it instead) |
| POST | `/api/groups/{definitionId}/join` | `dn` | v0.0.11. Join an open group at once. 403 when the group is not open, 409 when already a member |
| POST | `/api/groups/{definitionId}/leave` | `dn` | Leave the group (when the directory allows it) |
| GET | `/api/groups/{definitionId}/members` | `dn`, `q`, `page` | Owners: a page of members (25); v0.0.11: each with `until` when the membership has an end date |
| POST | `/api/groups/{definitionId}/members` | `dn`; `{"add": [], "remove": [], "until"}` | Owners: add and remove members. v0.0.11: optional `until`, the last day of the members added. From v0.0.14 an owner without write access to the definition adds only people: 400 (*"..." is not a person of this directory*) otherwise |
| POST | `/api/groups/{definitionId}/members/until` | `dn`; `{"member", "until"}` | v0.0.11. Owners: set or change a member's end date; without `until`, remove it (400 where the directory sets a longest membership). 404 when `member` is not in the group |
| POST | `/api/groups/{definitionId}/members/export` | `dn` | v0.0.11. Owners: the members as a CSV file (`name`, `login`, `mail`, `dn`, `until`), at most `EXPORT_MAX_ENTRIES`. Needs `directory-editor`; works while the license is read-only. Audited as `data.exported` |
| GET | `/api/groups/{definitionId}/people` | `dn`, `q` | Owners: find people to add |
| POST | `/api/groups/{definitionId}/people/resolve` | `dn`; `{"lines": []}` (≤ 200) | v0.0.11. Owners: look up a pasted list of logins, e-mail addresses or DNs. Returns `{"found": [{line, value, dn, name, member}], "notFound": [], "ambiguous": [{line, matches}]}`; `value` is what to send in `add`. Changes nothing |
| POST | `/api/groups/{definitionId}/owners` | `dn`; `{"add": [], "remove": []}` (≤ 20 each) | v0.0.11. Owners: add people as owners and remove owners. 403 unless the definition lets owners change owners; 400 when the group would be left without an owner, or a value to add is not a person of the directory |
| GET | `/api/groups/{definitionId}/group/requests` | `dn` | Owners: the group's open requests |
| GET | `/api/groups/{definitionId}/group/history` | `dn`, `page` | v0.0.11. Owners: the group's closed requests, most recently closed first: `{"items", "total", "page", "pageSize"}` (20 a page) |
| GET | `/api/groups/requests` | `scope`: `mine` (default), `review` or `decided` | Requests |
| GET | `/api/groups/requests/summary` | — | Counts for the menu: open requests to review, and the user's own |
| POST | `/api/groups/requests/{id}/cancel` | — | Withdraw one's own open request |
| POST | `/api/groups/requests/{id}/approve` | `{"note", "until"}` | Approve: adds the requester to the member field. v0.0.11: optional `until`, an end date no later than the day asked for (400 otherwise). 409 when the request was decided, withdrawn or expired meanwhile, or asked for access until a day that has passed |
| POST | `/api/groups/requests/{id}/reject` | `{"note"}` | Reject |
| POST | `/api/groups/requests/decide` | `{"ids": [], "approve": true or false, "note"}` (1 to 50 ids) | v0.0.11. Decide several requests with one note, each on its own. Always 200 with `{"results": [{id, ok, status, error, code}], "decided", "failed"}`: for a request that was not decided, `error` and the status `code` deciding it alone would have answered |
| GET | `/api/groups/containers` | — | v0.0.12. The organizational units the user owns, where they may create groups: `[{definitionId, definitionName, dn, name}]` (none without **Owner attribute of organizational units**) |
| GET | `/api/groups/{definitionId}/group/form` | — | v0.0.12. The form of a new group, for an owner of a unit: `{"form", "prefill"}` (the creator as owner and, where a member is required, first member) |
| GET | `/api/groups/{definitionId}/group/options/{fieldId}` | `q`, or repeated `value` (≤ 200) | v0.0.12. A drop-down's options in that form |
| POST | `/api/groups/{definitionId}/group` | `{"container", "values": {attr: value or [values]}}` | v0.0.12. Create a group directly in a unit the user owns; returns 201 with `{definitionId, dn, name}`. The form's validation and the definition's filter apply, and any other parent is refused |
| DELETE | `/api/groups/{definitionId}/group` | `dn` | v0.0.12. Delete a group directly in a unit the user owns; returns 204. Its open requests are closed as rejected (*The group was deleted.*) and its end dates dropped |

The five calls above need the `directory-editor` license feature (403 `feature_not_licensed`
otherwise); creating and deleting also need a license that isn't read-only.

From v0.0.14:

- **Administrators' groups.** On a group whose members are portal administrators (a directory's
  `ADMIN_GROUPS`, or an `SSO_*_ADMIN_GROUPS` entry given as a DN), approving, adding members or
  owners, setting an end date, and deleting or creating it as an owner of its unit answer 403 to
  anyone but an administrator or someone who may edit the definition.
- **A group deleted outside group access.** Approving a request for it answers 409 (*The group no
  longer exists, so this request was closed*) and closes the request.
- **Already a member.** Approving the request of someone who is already a member leaves their
  membership and end date as they are.
- `GET .../members` with a page past the end answers an empty page (200), also for very large page
  numbers (a 500 before).

Fields added in v0.0.11 (all additive):

| Where | Field | Meaning |
|---|---|---|
| A group, in lists and in `group` | `open` | It can be joined at once, without approval |
| | `memberUntil` | The last day of the user's own membership, when the portal granted it for a limited time |
| `GET .../group` | `canManageOwners` | The viewer may add and remove the group's owners |
| `GET .../group`, `GET /api/groups/directories` | `maxMembershipDays` | The longest membership the directory grants, or null |
| A request | `status` | Also `expired`, next to `pending`, `approved`, `rejected` and `cancelled` |
| | `expiredAfterDays` | For an expired request, the days it waited |
| | `until`, `grantedUntil` | The last day asked for, and the end date the approval gave |

Fields added in v0.0.12 and v0.0.13 (all additive):

| Where | Field | Meaning |
|---|---|---|
| `GET .../group` | `canDelete` | v0.0.12. The viewer owns the organizational unit the group is directly in, and may delete it |
| A request | `governanceId`, `governanceState` | v0.0.13, [governed mode](configuration.md#governed-mode): the request's id in the governance console, and its state there as last read |
| A request in `GET /api/groups/requests` | `governanceUrl` | v0.0.13: where the request is followed in the governance portal |

## Sponsored entries

From v0.0.13. Any signed-in user; see [Configuration → Entry expiry](configuration.md#entry-expiry).

| Method | Path | Body | Description |
|---|---|---|---|
| GET | `/api/sponsored` | — | The entries with an end date that name the user as sponsor: `[{definitionId, definitionName, dn, name, endDate, daysLeft, latestDate}]`, soonest first. `latestDate` is the latest date the sponsor may set |
| POST | `/api/sponsored/renew` | `{"definitionId", "dn", "date"}` | Move the entry's end date to `date` (`yyyy-mm-dd`). 403 unless the user is its sponsor; 400 for a date not after today or past the longest extension; 409 when the entry already ends on or after it. Audited as `entry.update` with `details.via` `sponsor-renewal` |

Dates are whole days in UTC, written `yyyy-MM-dd`: the member belongs to the group through that
day. An end date must be today or later, and no later than the directory's longest membership
allows (3650 days where it sets none); otherwise 400 with `details.until`. Where the definition
sets a longest membership, a request, a join or members added without `until` get that long.

## Metrics

| Method | Path | Params / body | Description |
|---|---|---|---|
| GET | `/api/metrics/sources` | — | Readable definitions and the attributes the user may chart |
| GET | `/api/metrics/summary` | `refresh` | Entry count per readable directory (may return 202) |
| GET | `/api/metrics/overview/{id}` | `refresh` | Generated overview for a definition (may return 202) |
| POST | `/api/metrics/evaluate` | `{"widgets": [MetricWidget, ≤ 48], "refresh", "returnTo"}` | Evaluate ad-hoc widgets (explorer, dashboard editor); may return 202 |
| GET | `/api/metrics/dashboards` | — | Dashboards visible to the user |
| GET | `/api/metrics/dashboards/{id}` | — | One dashboard |
| GET | `/api/metrics/dashboards/{id}/results` | `refresh` | Computed results (may return 202) |

`MetricWidget` fields: `title`, `description`, `definitionId`, `filter`, `kind`
(`count|distribution|completeness|timeline|numeric`), `attribute`, `transform`
(`none|lowercase|uppercase|emailDomain|dnRdn|dnParent|prefix|regex|year|quarter|month|week|day`),
`transformArg`, `splitBy`, `splitTransform`, `attributes`, `limit` (1–100), `includeMissing`, `sort`
(`count|label`), `bucket` (`day|week|month|quarter|year`), `cumulative`, `measure`
(`values|valueCount`), `bins` (2–50), `chart` (`stat|bar|column|stacked|donut|line|area|table`),
`width` (`third|half|two-thirds|full`).

## Background jobs

| Method | Path | Description |
|---|---|---|
| GET | `/api/jobs` | The user's recent jobs |
| GET | `/api/jobs/{id}` | One job (status, progress). From v0.0.9, with the shared database, a job whose API instance stopped becomes `failed` about 30 seconds later, with the error *The server running it stopped before it finished* |
| GET | `/api/jobs/{id}/result` | `{"job", "result"}`. From v0.0.14 a metrics job records the directories it read (`reads`), and its result is refused (403) once its owner can no longer read one of them; an analysis result here needs the administrator role. A status read (`/api/jobs/{id}`) no longer carries the result |
| POST | `/api/jobs/{id}/cancel` | Cancel a queued or running job |
| POST | `/api/jobs/seen` | `{"ids": [...]}`: mark notifications as seen |
| DELETE | `/api/jobs/{id}` | Remove a job from the list (a job of an instance that stopped is removed at once) |

## Administration (`ROLE_ADMIN`)

### Schema

| Method | Path | Description |
|---|---|---|
| GET | `/api/admin/schema` | Merged schema (server + custom). v0.0.6: `directory` (an id; none: the first directory) chooses whose server schema |
| POST | `/api/admin/schema/refresh` | Pull the schema from the directory (v0.0.6: `directory` as above) |
| POST | `/api/admin/schema/import` | `{"text"}` (≤ 2,000,000 characters): import schema definitions |
| GET | `/api/admin/schema/export` | Custom definitions as a `.schema` file |
| PUT | `/api/admin/schema/attribute-types` | `{"definition", "originalOid"}`: save a custom attribute type |
| DELETE | `/api/admin/schema/attribute-types/{oid}` | Delete a custom attribute type |
| PUT | `/api/admin/schema/object-classes` | `{"definition", "originalOid"}`: save a custom object class |
| DELETE | `/api/admin/schema/object-classes/{oid}` | Delete a custom object class |

### Forms

| Method | Path | Description |
|---|---|---|
| GET | `/api/admin/forms` | List forms |
| GET | `/api/admin/forms/{id}` | One form |
| POST | `/api/admin/forms` | Create; returns `{"form", "warnings"}` |
| PUT | `/api/admin/forms/{id}` | Update; returns `{"form", "warnings"}` |
| DELETE | `/api/admin/forms/{id}` | Delete (409 while a definition uses it) |
| POST | `/api/admin/forms/lint` | Check a form without saving: `{"errors", "warnings"}` |
| POST | `/api/admin/forms/preview-options` | `{"source", "q"}` (v0.0.6: and `"directory"`): **Test search** for a directory-search drop-down (options, truncated, filter, duration, error) |

### Directory definitions and directory tools

| Method | Path | Description |
|---|---|---|
| GET | `/api/admin/definitions` | List definitions (v0.0.6: each with `directory`) |
| POST | `/api/admin/definitions` | Create. v0.0.6: optional `directory` (none: the first directory; unknown: 400; not enabled by the license: 403) |
| PUT | `/api/admin/definitions/{id}` | Update. From v0.0.12 `groups.containerOwnerAttribute` (the owner attribute of organizational units), from v0.0.13 `expiry` (`dateAttribute`, `sponsorAttribute`, `warnDays` 1–365, `maxExtensionDays` 1–3650). From v0.0.14, here and on create, 400 when a list, search or title attribute is a password attribute |
| DELETE | `/api/admin/definitions/{id}` | Delete (also removes its grants) |
| POST | `/api/admin/preview` | `{"baseDn", "scope": "base|one|sub", "filter", "attributes"}` (v0.0.6: and `"directory"`): **Test namespace**. From v0.0.9 password attributes are never returned, and a filter that tests one is refused (400) |
| GET | `/api/admin/browse` | `base` (v0.0.6: and `directory`): child entries for the DN browser |
| GET | `/api/admin/directories` | v0.0.6. The configured LDAP directories: `{"directories": [{id, name, primary, servers, serverSelection, currentServer, reachable, error, enabled, baseDn, x509, sso}], "multiDirectoryLicensed", "notice"}`. `health=false` skips asking each directory whether it answers. Never a password |

### Permissions

| Method | Path | Description |
|---|---|---|
| GET | `/api/admin/grants` | `definitionId` (optional): list grants. From v0.0.14 the definition may also be named by its slug, here and when creating a grant; grants are stored under its id |
| POST | `/api/admin/grants` | `{"definitionId", "subjectType": "user|group", "subject", "subjectLabel", "access": "read|write"}` (v0.0.6: and `"directory"`, the subject's; none: the definition's): create or replace |
| DELETE | `/api/admin/grants/{id}` | Revoke |
| GET | `/api/admin/subjects` | `q`, `type` (`user`/`group`), v0.0.6 `directory`: search users and groups (up to 25 users) |

### Dashboards

| Method | Path | Description |
|---|---|---|
| POST | `/api/admin/dashboards` | `{"name", "description", "shared", "widgets"}` (≤ 48 widgets) |
| PUT | `/api/admin/dashboards/{id}` | Update |
| DELETE | `/api/admin/dashboards/{id}` | Delete |

### Data analysis

| Method | Path | Description |
|---|---|---|
| GET | `/api/admin/analysis` | List analyses |
| GET | `/api/admin/analysis/{id}` | One analysis |
| POST | `/api/admin/analysis` | Create |
| PUT | `/api/admin/analysis/{id}` | Update |
| DELETE | `/api/admin/analysis/{id}` | Delete |
| POST | `/api/admin/analysis/run` | Run an unsaved draft (202 + job) |
| POST | `/api/admin/analysis/{id}/run` | Run a saved analysis (202 + job; joins a running one) |
| GET | `/api/admin/analysis/{id}/result` | Latest stored result: `{"result", "ranBy", "stale"}` |
| GET | `/api/admin/analysis/{id}/findings` | `q`, `rule`, `severity`, `source`, `status`, `page`, `pageSize`: paged findings |
| GET | `/api/admin/analysis/{id}/findings.csv` | Same filters, every match as CSV (audited) |
| GET | `/api/admin/analysis/results/{jobId}/findings` | Findings of a draft run |
| GET | `/api/admin/analysis/results/{jobId}/findings.csv` | CSV of a draft run (audited) |

Analysis body: `name`, `description`, `type` (`compare` or `quality`), `sources` (1–6 entries of
`{definitionId, filter, label, keyAttribute}`), `compare` (`attributes` [`{label, attributes}`],
`ignoreCase`, `normalizeWhitespace`, `ignoreOrder`, `keyIgnoreCase`), and `quality` (`formRules`,
`rules` [`{attribute, type, pattern, format, values, min, max, scope, ignoreCase, severity,
description}`]).

### License

| Method | Path | Description |
|---|---|---|
| GET | `/api/license` | Any signed-in user: the mode, state, message, evaluation flag and every feature with whether it is enabled. Administrators also get `details` (licensee, edition, dates, size, this installation's id) and the renewal warning. From v0.0.14 `details.clock` (`recorded`, `checkedAs`) while licenses are checked as of a later time than the server's clock |
| POST | `/api/admin/license` | Install a license: the file as the request body (`text/plain`), or the multipart field `file`. Says why a file is refused: 400 with `"code": "license_refused"` and `"state"` (for example `WRONG_PRODUCT`, `WRONG_INSTALLATION`, `SUPERSEDED`, or from v0.0.9 `NOT_IN_EFFECT`: not yet valid or already expired while the installed license is in full effect, which stays in force). From v0.0.14 an upload over 64 KB is refused with 413 (`license_refused`) without being read |
| POST | `/api/admin/license/clock-reset` | v0.0.14. Lower the latest time the installation recorded to the clock's time, once the clocks are right (see [Configuration → License checks](configuration.md#license-checks)). Works while the license is read-only. Returns `{reset, recorded, now, message, license}`; 409 `license_clock_not_ahead` when the recorded time is not more than a day ahead of the clock. Audited as `license.clock-reset` |

### Audit log

These work whatever the license says.

| Method | Path | Params | Description |
|---|---|---|---|
| GET | `/api/admin/audit` | `q`, `category`, `action`, `outcome`, `severity`, `actor`, `target`, `ip`, `definitionId`, `from`, `to` (`YYYY-MM-DD` or ISO instant), `page`, `pageSize` (1–200, default 50); v0.0.14: `exactTotal` | Search all retained history, newest first. A search reads at most `ENS_AUDIT_QUERY_MAX_SCAN` events (from v0.0.14 also at most 20 seconds) and says when it stopped. From v0.0.14, with `exactTotal=false` counting stops ten pages past the page asked for, and the answer has `totalExact: false` (`total` is then a lower bound); without it the count is exact, as before. Two searches or exports run at once per instance; a third waits up to 5 seconds, then gets 429 |
| GET | `/api/admin/audit/actions` | — | The filter choices: categories, outcomes, severities and known actions |
| GET | `/api/admin/audit/export` | `format` (`csv` or `ndjson`) plus the search filters | The current filter's events (up to 100,000), oldest first. Audited as `audit.exported` |
| POST | `/api/admin/audit/verify` | — | Recompute the hash chain. Audited as `audit.verified`. From v0.0.9 the oldest retained event must follow the last event retention deleted; otherwise the answer names the missing events. From v0.0.14 one check runs at a time (409 while one runs), up to the newest event when it started |
| GET | `/api/admin/audit/status` | — | Each output's delivery state, the retention setting and the chain's extent |
| GET, POST | `/api/admin/audit/tokens` | `{"name"}` to create; v0.0.14: `"expiresInDays"` | List or create pull-API tokens. A new token's value is shown once. From v0.0.14 a token expires after `expiresInDays` (1 to `API_TOKEN_MAX_DAYS`; 90, or that maximum if lower, when absent), and each has `expiresAt` and `status` (`active`, `expired`, `revoked`). Only an administrator by the directory can create one (not one whose rights come only from a single sign-on provider's groups); a token is not created while the audit trail can't be written |
| GET | `/api/admin/audit/tokens/settings` | — | v0.0.14. `{"maxTokenDays"}`: the longest a new token may last |
| DELETE | `/api/admin/audit/tokens/{id}` | — | Revoke a token |
| GET | `/api/audit/events` | `after` (seq), `limit` (1–1000, default 500) | The pull API: `Authorization: Bearer <token>`, no session or CSRF header. NDJSON in seq order, or `{"events": [...], "next": <seq>}` with `Accept: application/json`. From v0.0.9 a wrong or revoked token (401) is recorded as a failed `auth.login` with `method` `api-token`. See [Audit logging](../audit-logging.md#the-pull-api) |

The pull API from v0.0.14:

- **Expired tokens and their creators.** An expired token gets 401. Each pull checks, at most once a
  minute per token, that its creator still exists, is enabled and is an administrator by the
  directory: if not, 401 (and an `access.denied` event); while the directory can't be read, 503:
  keep the cursor and retry.
- **Events pruned before they were read.** When retention removed events after `after` before the
  client read them, the answer carries `X-Audit-Pruned-Through: <seq>`: the events after `after`
  through that sequence number are gone. The body is as usual, and the API logs a warning naming the
  token. Before, such events were skipped without a word.
- **Only the pull API is open there.** Under `/api/audit/`, only `GET` (and `HEAD`)
  `/api/audit/events` is served on a token; anything else is refused (403).
