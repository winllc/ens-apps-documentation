# API reference

ReadyRoom has three kinds of HTTP endpoints:

- the **public API** under **`/api/v1`**: versioned, read-only, described by an OpenAPI document and
  called with an **API token**, for HR, payroll and workforce systems;
- the **check-in API** under `/api/check`, called by the [Windows client](windows-client.md);
- **JSON endpoints** under the rest of `/api/...`, used by the web pages. These are internal to the
  UI, so their shapes can change between versions: integrate through `/api/v1` instead.

ReadyRoom also sends signed [webhooks](webhooks.md) for absence alerts and status changes, and the
audit trail has its own pull API (see [Audit logging](../audit-logging.md#the-pull-api)).

## Public API (`/api/v1`)

### The OpenAPI document

Served at `/api/v1/openapi` (JSON) and `/api/v1/openapi.yaml` without a token, with the public base
URL (`APPLICATION_BASE_URL`) as its server. The build checks the document against the code. Load it
into your API client or code generator.

### Endpoints

| Endpoint | Scope | What |
|---|---|---|
| `GET /api/v1/people?q=&location=&organization=&page=&size=` | `people:read` | Tracked people and their status today |
| `GET /api/v1/attendance/events?from=&to=&dn=&page=&size=&after=` | `attendance:read` | Check-ins, locks, unlocks and check-outs, oldest first |
| `GET /api/v1/absences?from=&to=&dn=&page=&size=` | `absences:read` | Days with leave, telework, an absence or another status: `status` (the code, for example `TDY` for Temporary Duty or `TRAINING`), `statusName`, `loginByTime` (a Late Arrival's expected arrival) and `leaveAtTime` (an Early Leave's time of leaving, when one was given) |
| `GET /api/v1/absences/requests?from=&to=&dn=&state=&page=&size=` | `absences:read` | Leave requests covering the range, with their decision (no notes), and the time of a Late Arrival (`loginByTime`) or an Early Leave (`leaveAtTime`) |

- Dates are `YYYY-MM-DD`, both ends included, at most `APPLICATION_API_MAXRANGEDAYS` (366) days.
- Pages count from 1 and hold up to `APPLICATION_API_MAXPAGESIZE` (500) items.
- Attendance events can also be read **by cursor**; see [Reading a long range](#reading-a-long-range).
- Times are ISO-8601 with an offset, in each person's [time zone](exports.md#time-zones).
- `from` and `to` are the application's days. Each attendance event's `date` is the person's own
  day: in their time zone, from their site's day start (for a site whose days start at 18:00, a
  check-out at 02:00 on Tuesday is Monday's).
- Attendance events carry `addedByAdministrator`: `true` for a check-in or check-out an
  administrator added (see [Check-in record corrections](#check-in-record-corrections)). Records an
  administrator voided are never listed.
- A person's `checkedOutAt` (`/api/v1/people`) is, from 0.0.11, when they left as the reports read
  it: the screen lock that an automatic check-out, or the logoff of a locked PC, followed, not the
  time that check-out was written. A session left open and closed at the end of the day has status
  `OUT` and no `checkedOutAt`. Attendance events still list every record at its own time, the
  automatic check-outs with `forced` `true`.
- Errors are `{"error": "...", "message": "..."}`.
- The API serves `GET`s only, and answers in the license states the features it reads are licensed
  in (attendance, calendar).

```bash
curl -H "Authorization: Bearer ensapi_..." \
  "https://readyroom.example.com/api/v1/attendance/events?from=2026-10-01&to=2026-10-31&size=500"

curl -H "Authorization: Bearer ensapi_..." \
  "https://readyroom.example.com/api/v1/absences?from=2026-10-01&to=2026-10-31&dn=CN%3DJane%20Doe%2COU%3DUsers%2CDC%3Dexample%2CDC%3Dcom"
```

### Reading a long range

Every page of attendance events but the last carries `next`, an opaque cursor. Pass it back as
`after`, with the same `from`, `to` and `dn` and no `page`, for the page that follows:

```bash
curl -H "Authorization: Bearer ensapi_..." \
  "https://readyroom.example.com/api/v1/attendance/events?from=2026-10-01&to=2026-10-31&size=500"
# then, while the answer has "next":
curl -H "Authorization: Bearer ensapi_..." \
  "https://readyroom.example.com/api/v1/attendance/events?from=2026-10-01&to=2026-10-31&size=500&after=<next>"
```

- A page read with `after` is not counted: it has `items`, `size` and `next` (absent on the last
  page), and no `page`, `totalItems` or `totalPages`. It costs the same however deep it is (an index
  range scan from where the last page ended).
- Numbered pages are unchanged and still counted. Each one counts the whole range and skips the
  pages before it, so over a month of a large organization (millions of events) a deep `page` takes
  seconds and gets slower the deeper it is. Start with page 1 (or no `page`), then follow `next`.
- `page` other than 1 together with `after`, or an `after` the API did not give, is `400`
  (`bad_request`).
- The other lists (`people`, `absences`, `absences/requests`) have no `next` and are unchanged.

### Tokens

Administrators create and revoke tokens on *Administration → Integrations*
(`/app/admin/integrations`).

- **Created with** a name, its scopes (`people:read`, `attendance:read`, `absences:read`), an expiry
  (1 to `APPLICATION_API_MAXTOKENDAYS`, 366, days) and a rate limit (requests a minute, up to
  `APPLICATION_API_MAXRATEPERMINUTE`). The token (`ensapi_...`) is shown **once**, in the page that
  creates it (never through the session); only its SHA-256 is stored, and it is never logged.
- **Never sees more than its creator may see now.** A token acts for the administrator who created
  it; their roles are loaded again on every call, within the token's scopes. A token whose creator is
  no longer an administrator, or has left the directory, is refused. Revoked and expired tokens stop
  at once.
- **Every call checks the owner live in the directory** (not the user cache): their entry must still
  exist and match `application.user-ldap-filter` and `APPLICATION_LDAP_ACCOUNTSTATUS_FILTER`, must not
  be disabled (Active Directory `userAccountControl` bit 0x2, 389/OpenLDAP `nsAccountLock=true`) or
  expired (Active Directory `accountExpires`), and must not be locked out, where any doubt means
  locked (Active Directory `msDS-User-Account-Control-Computed` or `lockoutTime` with the domain's
  `lockoutDuration`; OpenLDAP `pwdAccountLockedTime` with the policy's `pwdLockoutDuration`, or
  `APPLICATION_LDAP_ACCOUNTSTATUS_LOCKOUTDURATION` for the default policy; 389 `accountUnlockTime`).
  The owner must also still be an administrator. When the directory cannot be read for the owner,
  the call is answered `503` with `Retry-After: 5` and `{"error":"directory_unavailable"}` (earlier
  releases refused it with `401`); send it again after the `Retry-After`. A usable account is remembered for at most
  `APPLICATION_LDAP_ACCOUNTSTATUS_CACHESECONDS` (60); refusals are never remembered. The same check
  applies to webhook owners and to scheduled reports' owners and recipients.
- **The bind account (`LDAP_USERNAME`) must be able to read** `userAccountControl`, `lockoutTime`,
  `accountExpires` and `msDS-User-Account-Control-Computed` (Active Directory), `nsAccountLock` and
  `accountUnlockTime` (389), `pwdAccountLockedTime`, `pwdPolicySubentry` and the policies'
  `pwdLockoutDuration` (OpenLDAP), and the domain root's `lockoutDuration` (Active Directory).
- **Bearer tokens only.** The API's security chain accepts bearer tokens and nothing else: it reads
  and creates no session, so it needs no CSRF token, and a browser's session cookie signs nothing in
  on it.
- **Rate limit** per token; past it, `429` with `Retry-After`. From 0.0.3 the counts are
  kept in the database (table `rate_limit_windows`, Flyway `V11`), once for all replicas: with N
  replicas behind the Service a token gets its rate, not N times it, and the one request that goes
  over is audited once. Window times are the database's clock. If the database cannot count for a
  moment, each replica counts in its own memory meanwhile (a WARN at most once a minute) rather than
  refuse requests. The same holds for `application.logoff.refused-per-minute` per client address.
  Before 0.0.3 the counts were in each replica's memory, so a token could make up to N times its
  rate.
- **Audited**: `api.token-created` and `api.token-revoked` (with scopes, expiry and owner); each read
  as `data.exported` (`details.via` `api`, the actor the token); refused tokens as a failed
  `auth.login` (method `public-api-token`, with the reason); and a token's first request over its
  limit in a minute as `access.denied` (`rate_limited`).

### Settings

| Variable | Default | Helm | |
|---|---|---|---|
| `APPLICATION_API_MAXTOKENDAYS` | `366` | `api.maxTokenDays` | The longest a token may be valid for |
| `APPLICATION_API_DEFAULTRATEPERMINUTE` | `120` | `api.defaultRatePerMinute` | The rate a new token is offered |
| `APPLICATION_API_MAXRATEPERMINUTE` | `1200` | `api.maxRatePerMinute` | The most any token may be given |
| `APPLICATION_API_MAXRANGEDAYS` | `366` | | The longest date range one call covers |
| `APPLICATION_API_MAXPAGESIZE` | `500` | | The largest page |
| `APPLICATION_LDAP_ACCOUNTSTATUS_FILTER` | (none) | | An extra LDAP filter a usable account must match |
| `APPLICATION_LDAP_ACCOUNTSTATUS_LOCKOUTDURATION` | (unset) | | The default password policy's lockout length, where the directory does not say |
| `APPLICATION_LDAP_ACCOUNTSTATUS_CACHESECONDS` | `60` | | How long a usable account is remembered (the maximum; `0` turns it off) |
| `APPLICATION_LDAP_ACCOUNTSTATUS_BUILTINCHECKS` | `true` | | `false` turns the built-in attribute checks off (the filters still apply) |
| `APPLICATION_LDAP_ACCOUNTSTATUS_ACTIVEDIRECTORY` | `auto` | | `auto` (an entry with the objectClass `user`), `true` or `false` |

Put `/api/v1` behind the same ingress rules as the rest of the application.

## Check-in API

### `POST /api/check/{action}`

| `action` | Stored as | Authentication |
|---|---|---|
| `in` | `CHECK_IN` | Client certificate, or Kerberos when Windows sign-in is enabled |
| `lock` | `LOCK` | Same as `in` |
| `unlock` | `UNLOCK`, or `CHECK_IN` if the user has no check-in yet that day | Same as `in` |
| `out` | `CHECK_OUT` | **None**: identified by `sessionId`. A signed-in call is accepted too. |

Any other `action` gets `400` (`invalid_action`).

**Request body** (`application/json`):

```json
{
  "sessionId": "8f6c0f3e-5d1b-4b8e-9d7a-3c1e2f4a5b6c",
  "windowsUserId": "jdoe",
  "machine": "PC-0142",
  "eventId": "3b0f6a52-1c4e-4d55-9a7e-0f2b6c8d9e10",
  "occurredAt": "2026-03-04T13:02:11.512Z"
}
```

| Field | Used for |
|---|---|
| `sessionId` | **`out` only.** The `sessionId` from the answer to the check-in being closed: the logon's `in`, or an `unlock` recorded as the day's check-in. An `out` without a sign-in is recorded under the DN of that check-in, provided no logout has used the id yet and the check-in is younger than `application.logoff.session-max-age-hours` (168, 7 days). `in`, `lock` and `unlock` ignore it. |
| `windowsUserId` | Stored with the record for information. With Kerberos sign-in it is replaced by the account name from the verified ticket. |
| `machine` | Optional, from 0.0.11: the workstation's computer name. Stored with the record, trimmed and cut to 255 characters; an event is never refused for it. It keeps one workstation's locks apart from another's for someone signed in on two (see [Operations → Automatic check-out](operator-guide.md#automatic-check-out)). No response or page shows it; it is in the person's data export. |
| `eventId` | Optional, from 0.0.13: the client's id for the event (letters, digits and hyphens, at most 64; a GUID), the same on every copy it sends. A copy whose `eventId` names a record already stored for the same sender (the same DN; for an `out` without a sign-in, a check-out stored with the same `sessionId`) is answered `200` with that record and not stored again. An id that names someone else's record is dropped, and the event stored as new. Anything else is read as no id. |
| `occurredAt` | Optional, from 0.0.13: when the event happened on the workstation, ISO 8601 with an offset (`2026-03-04T13:02:11.512Z`). Recorded as the event's time when it is no later than the event's arrival and at most `application.events.max-client-event-delay` (5 minutes) before it; otherwise, or when it cannot be read, the arrival is recorded. Other fields in the body are ignored. |

**How the DN is chosen:** `in`, `lock`, `unlock` and a signed-in `out` are recorded under the
authenticated principal's DN (certificate subject, or the directory user matched to the Kerberos
account), whatever the body says. A signed-in `out` whose `sessionId` is still usable and belongs to
someone else is refused. An `out` without a sign-in takes the DN of the check-in its `sessionId`
names. No record is ever stored without a DN.

On a signed-in call, the user's organization, employee type, location, branch and duty
sub-organization are copied onto the record.

**Response:** the stored record. Only the answer to an event stored as a check-in carries
`sessionId`: an `in`, or an `unlock` recorded as the day's check-in because the person has none
yet that day (its `action` is then `CHECK_IN`):

```json
{
  "id": 1234,
  "dn": "cn=Jane Doe,ou=Users,dc=example,dc=com",
  "timestamp": "03/04/2026 08:02 AM EST",
  "action": "CHECK_IN",
  "windowsUserId": "jdoe",
  "sessionId": "8f6c0f3e-5d1b-4b8e-9d7a-3c1e2f4a5b6c"
}
```

The Windows client saves `sessionId` from such a response and sends it back on `out`; an answer
without one leaves its saved `sessionId` as it is. No other
response or page shows it. A copy of an event already stored (the same `eventId`, from 0.0.13) is
answered with the stored record, as if it had been stored now, and an `out` sent again after its
first copy used up the `sessionId` is answered the same way instead of `401`.

**Errors** are JSON, `{"error": "...", "message": "..."}`, except the `403`:

| Status | `error` | When |
|---|---|---|
| `400` | `invalid_action` | `action` is not `in`, `lock`, `unlock` or `out`. |
| `401` | `not_signed_in` | `in`, `lock` or `unlock` reached the API without a directory user. |
| `401` | `unknown_session` | An `out` without a sign-in whose `sessionId` is missing, unknown, already used or older than `session-max-age-hours`. Nothing is stored. |
| `403` | – | A signed-in `out` whose `sessionId` is still usable and belongs to another user (access denied). |
| `429` | `rate_limited` | More than `application.logoff.refused-per-minute` (30) logouts without a sign-in were refused from this client address within a minute. `Retry-After: 60`. A logout with a usable `sessionId` is never refused this way. |
| `400` | `bad_request` | From 0.0.11: a body that is not readable JSON. |
| `500` | `internal_error` | From 0.0.11: the event could not be stored (a database error). Nothing was recorded. Up to 0.0.10 this answered `200` with an HTML error page, which a client took for an accepted event. |
| `503` | `database_busy` | From 0.0.13: the database could not take the event for the moment: no free connection within `DB_POOL_TIMEOUT_MS`, a lock or statement timeout, a deadlock or a serialisation failure (up to 0.0.12 a `500`). Nothing was stored. `Retry-After` of 5 to 9 seconds; send the event again. |
| `503` | `directory_unavailable` | The directory did not answer while the server checked who signed in. `Retry-After` of 5 to 9 seconds from 0.0.13 (always 5 before); send the event again. |

=== "curl with a client certificate"

    ```bash
    curl --cert user.crt --key user.key --cacert ca.crt \
      -H 'Content-Type: application/json' \
      -d '{"windowsUserId":"jdoe"}' \
      https://readyroom.example.com:8181/api/check/in
    ```

=== "curl, logout"

    ```bash
    curl --cacert ca.crt -H 'Content-Type: application/json' \
      -d '{"sessionId":"8f6c0f3e-5d1b-4b8e-9d7a-3c1e2f4a5b6c","windowsUserId":"jdoe"}' \
      https://readyroom.example.com:8181/api/check/out
    ```

=== "PowerShell with Windows sign-in"

    ```powershell
    Invoke-RestMethod -Method Post -Uri https://readyroom.example.com:8181/api/check/in `
      -ContentType application/json -Body '{"windowsUserId":"jdoe"}' `
      -UseDefaultCredentials -MaximumRedirection 0
    ```

### `GET /api/check/records`

The records for the day being viewed in the session (today unless the session date was changed),
paged. `ADMIN` only. The day is the application's (its time zone and day start), the same for
everyone. Void records are left out. The records do not include `sessionId`. It is a browser's
call: the consent banner and, from 0.0.11, the session lifetimes and the account re-check apply to
it, unlike the Windows client's four `POST`s.

| Parameter | Default | |
|---|---|---|
| `page` | `0` | Zero-based page |
| `size` | `10` | 1 to 500 |
| `sortField`, `sortDir` | none: newest first | `id`, `dn`, `timestamp` or `action`, with `asc` or `desc`; another field is `400` (`invalid_sort`). From 0.0.13 the records are always in a full order, newest first unless a column is asked for, with the `id` after the column, so the pages share no record and miss none. Up to 0.0.12, without `sortField` they came in whatever order the database read them, which could repeat or skip records between pages |
| `after` | none | From 0.0.13: a record id. The records after it in the newest-first order, by keyset instead of offset, as quick at the end of a long day as at its start. Only with the default order or `timestamp`, `desc`; with another order, or an id that is not one of the viewed day's records, `400` (`invalid_cursor`) |

Response: `{"data": [...records], "last_page": n, "total": n, "page": n}`. From 0.0.13, in the
newest-first order, `next` is the id to pass as `after` for the following page (`null` on the last);
with `after`, `page` is `null`.

## UI endpoints

These serve the web pages and can change between versions; use the [public API](#public-api-apiv1)
for integrations. Every one needs a signed-in session, a client certificate or (where noted) a
Kerberos ticket, except `POST /api/check/out` and `/actuator/health`. A `POST`, `PUT` or `DELETE`
outside `/api/check/**` also needs the CSRF token, in the header named by the page's `_csrf_header`
meta tag (value in `_csrf`). The base URL is `https://<host>:8181` with TLS on (`http://` while it
is off), or your ingress or route host with Helm. Timestamps in JSON records use the pattern
`MM/dd/yyyy HH:mm a z`.

"Signed in" means any authenticated user. `A/M` means the `ADMIN` or `MANAGER` role.

**Errors.** From 0.0.11 a call that fails unexpectedly answers `500`
(`{"error":"internal_error","message":"The request failed; the server log has the details."}`), and
one the framework refuses keeps its own status: `400` (`bad_request`) for a missing or unreadable
parameter or body, `404` (`not_found`) for an unknown path, `405` (`method_not_allowed`, with
`Allow`) for a wrong method. The body is JSON under `/api`, and for a client that asks for JSON;
pages get the error page with the same status. Up to 0.0.10 all of these answered `200` with the
error page.

**A DN as a query parameter.** From 0.0.11 the endpoints and pages that name a person or a group
take the DN as a query parameter, URL-encoded, and the pages call them that way. A DN can hold
characters (`\`, `/`, `#`, `?`, `%`) that a path segment does not carry past the browser and the
request firewall: `CN=Smith\, John,...` in a path answered `404` or `400`. The path forms below
still work, for DNs without such characters and for links made before.

| Path form | Query form (from 0.0.11) |
|---|---|
| `GET /api/users/group/{groupDn}` | `GET /api/users/group?dn=` |
| `GET /api/users/checkinoutrecords/{dn}` | `GET /api/users/checkinoutrecords?dn=` |
| `GET /api/users/managers/{dn}` | `GET /api/users/managers?dn=` |
| `POST /api/users/managers/update/{dn}` | `POST /api/users/managers/update?dn=` |
| `GET /api/groups/managers/{groupDn}` | `GET /api/groups/managers?dn=` |
| `POST /api/groups/managers/update/{groupDn}` | `POST /api/groups/managers/update?dn=` |
| `GET /api/event/group/{groupDn}` | `GET /api/event/group?dn=` |
| `/app/user/details/{dn}` | `/app/user/details?dn=` (with `&day=yyyy-MM-dd` to open a day's records) |
| `/app/users/{groupDn}` | `/app/users?group=` |

Access and license checks are the same for both forms.

**When the directory does not answer.** A call that needs people from the directory (a group's
members, a person's manager or reports, a search, a delegate or group manager being checked) and does
not get an answer, after `application.ldap.read-retries` more tries, is answered `503` with
`Retry-After: 5` and `{"error":"directory_unavailable","message":"..."}`, under `/api/v1` too. Nothing
was changed; send it again after the `Retry-After`. It is never answered as if the people were not
there: earlier releases returned an empty list, *Not in the directory* (`400`), or `403`.

### Users

| Method and path | Access | Description |
|---|---|---|
| `GET /api/users/search?search=&page=1&size=10&sort=id&dir=asc` | Signed in | Directory users whose `cn` contains `search` (everyone when empty), with today's status: the first `application.ldap.search-max-results` (500) of them; when more match, the `X-Results-Limited` header is set to that number. For people whose details the caller may not see, only directory fields and what `application.privacy.coworker-visibility` allows (see [Security](security.md#authorization)). |
| `GET /api/users/usersearch?search=` | Signed in | Directory users whose `cn` contains `search`, for the delegate and group-manager pickers. From 0.0.11: `search` needs at least 3 characters (`400` `search_too_short`), the search stays within `application.user-ldap-filter`, at most `application.ldap.search-max-results` (500) people are returned, and each is `{"dn","cn"}` only. Up to 0.0.10 it returned every match with every attribute. |
| `GET /api/users/group/{groupDn}` | A member or manager of the group, or `ADMIN` | `{"data": [...statuses]}` for the group's members, limited by the coworker visibility setting for people whose details the caller may not see. |
| `GET /api/users/group?dn=&page=1&size=10` | The same | From 0.0.13, as the group page's member table asks for it: one page of the same rows, filtered and sorted on the server, `{"data": [...], "last_page": n, "last_row": n}`. `page` from 1, `size` 1 to 500; `sort[0][field]` and `sort[0][dir]` (`cn`, `dn`, `status`, `checkedInAt`, `lastStatusChangeAt`, `checkedOutAt`, `notes`), and `filter[0][field]`, `filter[0][type]` (`like` or `=`) and `filter[0][value]` on `cn`, `dn`, `status` or `notes`. Anything else is `400`. Without `page`, the whole list as above |
| `GET /api/users/reports` | Signed in | `{"data": [...]}`: the caller's direct reports, with status. |
| `GET /api/users/checkinoutrecords/{dn}?page=1&size=10&sort=timestamp&dir=desc` | Whoever may see the user's details | The user's records, paged. `page` from 1, `size` 1 to 500, `sort` `timestamp` or `action`, `dir` `asc` or `desc`; anything else is `400` (`invalid_page`, `invalid_sort`). |
| `GET /api/users/managers/{dn}` | Whoever may see the user's details | The user's delegates (alternate managers), as a list of objects with a `dn`. |
| `POST /api/users/managers/update/{dn}` | `ADMIN` | Body: a JSON array of DNs, each someone else in the directory. Replaces that person's delegates. `400` (`invalid_delegate`, `invalid_person`) for a bad list; `503` (`directory_unavailable`) when the directory did not answer for one of them. |

`POST /api/users/managers/update`, with which people set their own additional managers, has been
removed: only administrators set delegates.

### Groups

| Method and path | Access | Description |
|---|---|---|
| `POST /api/groups/favoriteGroup` | A/M | Body `{"groupDn": "...", "selected": true}`. Adds or removes a favorite for the caller. |
| `GET /api/groups/managers/{groupDn}` | A/M who may open the group | The group's additional managers. |
| `POST /api/groups/managers/update/{groupDn}` | `ADMIN` | Body: a JSON array of DNs, each someone in the directory. Replaces the group's additional managers, stored without repeats. `400` (`invalid_manager`) for a group or manager that is not a DN, a manager not in the directory, or a list over 255 characters. |
| `GET /api/groups/hierarchy` | A/M | Returns nothing in the current version. |

`POST /api/permissions/update`, which recorded per-user group grants that no access check read, has
been removed; access to a group follows directory membership. See
[Administration](admin-guide.md#groups-and-access). A group's managers no longer set its additional
managers: only administrators do.

### Status calendar and organization calendar

| Method and path | Access | Description |
|---|---|---|
| `GET /api/event/all?dn=&from=&to=` | Whoever may see the user's details | A user's status entries between two ISO instants, as calendar events. For this and the other calendar reads, see [Calendar ranges](#calendar-ranges). |
| `GET /api/event/allWithLogins?dn=&from=&to=` | Whoever may see the user's details | The same, plus "Online: ..." periods and organization calendar events. |
| `GET /api/event/group/{groupDn}?from=&to=&type=` | Whoever may open the group | Every member's statuses, narrowed to the members whose details the caller may see. Optional `type`: a label of `application.calendar.employee-type-filters` (any case) keeps the members of those employee types; none or `All` is everyone; an unknown one is `400` `unknown_type`. |
| `GET /api/event/reports?from=&to=&type=` | Signed in | The same over the caller's own direct reports, `type` as above. |
| `POST /api/event/update` | Signed in | Puts `status` on each day from `fromDate` up to, but not including, `toDate` (ISO zoned date-times, or plain `yyyy-MM-dd`), at most `application.events.max-range-days` (366) days. Body: `{"fromDate","toDate","status","lateArrivalTime","leaveAtTime","note","dn"}`: `lateArrivalTime` (`HH:mm`) goes with `LATE_ARRIVAL`, `leaveAtTime` (`HH:mm`, optional) with `EARLY_LEAVE`; each is ignored for any other status. See below. |
| `GET /api/event/statuses` | Signed in | The statuses the caller may put on their own calendar: `[{"status","name","needsApproval"}]`. |
| `GET /api/settings/calendar/all?from=&to=` | `ADMIN` | Organization calendar events. |
| `POST /api/settings/calendar/update` | `ADMIN` | Body `{"fromDate","toDate","title","holiday"}`. Adds one event per day in the range (end exclusive). |
| `DELETE /api/settings/calendar/delete/{id}` | `ADMIN` | Deletes one calendar event. |

#### Calendar ranges

From 0.0.11 every calendar read (`/api/event/all`, `/allWithLogins`, `/group`, `/reports` and
`/api/settings/calendar/all`) checks `from` and `to` before it reads anything:

- a range longer than `application.events.max-view-days` (400) days is `400` `range_too_long`;
- a `to` before `from` is `400` `invalid_range`.

`from` and `to` are ISO instants with an offset, so URL-encode them: a raw `+` in
`2026-10-25T00:00:00+02:00` reads as a space and is refused with `400`. The pages do this from
0.0.11; before, the profile, person and Settings calendars stayed empty in browsers east of UTC.

**What `POST /api/event/update` does** depends on whose calendar and which status:

| Case | Result |
|---|---|
| The caller's own calendar, a status the person sets (`STANDARD`, `EARLY_LEAVE`, `LATE_ARRIVAL`), from today on | Set at once: `{"status","fromDate","toDate","outcome":"set"}`. On a day an approved request of the caller covers, `409` `approved_request`, naming the request: cancel or change the request instead |
| The caller's own calendar, `EARLY_LEAVE` or `LATE_ARRIVAL` over a range starting before today | One request for the whole range, e-mailed to the approvers as any other: `"outcome":"requested"`, with `requestId` and a `message`. Approval writes it, with its late-arrival time or its early-leave time, on each day. `409` `overlapping_request` as below |
| The caller's own calendar, `STANDARD` over a range starting before today | `400` `past_day`: a past day is the manager's to correct |
| The caller's own calendar, a requested status (by default `OUT_OF_OFFICE`, `WORK_FROM_HOME`, `TDY` (Temporary Duty), `TRAINING`, `SCHEDULED_LEAVE`, `ABSENT_EXCUSED`) | A request is created: `"outcome":"requested"`, with `requestId` and a `message`. `note` (up to 500 characters) goes with it. Over a day a pending or approved request of the caller already covers, `409` `overlapping_request` |
| The caller's own calendar, a status only managers record (`ABSENT`, `ABSENT_UNEXCUSED`, `UNSCHEDULED_LEAVE`) | `403` |
| Someone else's calendar (`dn`) | Set at once, any status, if the caller is the person's directory manager, one of their delegates or `ADMIN`; otherwise `403` |

"Today" is the caller's own today: in their time zone, from their day start (see
[Configuration](configuration.md#time-zone-and-day-start)). The session's System Date does not move
it. Cancelling a request uses the requester's own today the same way.

Bad input is answered with `400` and `{"error","message"}`: `range_too_long`, `invalid_range`,
`invalid_status`, `invalid_time`, `invalid_dn` or `past_day`. A late arrival callers set on their own calendar
is refused with `late_arrival_too_late` after `application.events.late-arrival-latest-time` (12:00)
and with `late_arrival_too_long` over `application.events.late-arrival-max-days` (31) days; one set
on someone else's calendar is not limited. Earlier releases answered these with `500`, and
returned the request body instead of the result.

A request's `message` says who was asked: *your manager or delegate has been asked*, or, for someone
with no directory manager and no delegate, *No manager or delegate is set for you in ReadyRoom: an
administrator has been asked* (the administrators other than the caller are e-mailed), or, when the
directory did not answer for the caller's manager, *The directory did not answer, so nobody was
e-mailed about it: it waits on the Approvals page of whoever decides it* (the request is saved). Refusals over
existing requests are `409` with `{"error","message"}`: `approved_request` and
`overlapping_request`.

### Status requests

All need the `calendar` license feature. Who may do what is checked on every call.

| Method and path | Access | Description |
|---|---|---|
| `POST /api/requests` | Signed in | Ask for a status on one's own days. Body: `status`, `fromDate`, `toDate` (the day after the last), optional `lateArrivalTime` (with `LATE_ARRIVAL`), `leaveAtTime` (with `EARLY_LEAVE`) and `note` (500 characters, shown to approvers). `201` with the request, which carries `loginByTime` and `leaveAtTime`. Takes a requested status, or `LATE_ARRIVAL` or `EARLY_LEAVE` over a range starting before today; `400` `not_a_request_status` for anything else. `409` `overlapping_request` over a day a pending or approved request of the caller already covers. When the caller has no directory manager and no delegate, the request carries `notice` (*No manager or delegate is set for you in ReadyRoom: an administrator has been asked*) and the administrators other than the caller are e-mailed. When the directory did not answer for the caller's manager, it carries *The directory did not answer, so nobody was e-mailed about it: ...* and nobody is e-mailed; otherwise there is no `notice` |
| `GET /api/requests/mine` | Signed in | The caller's requests |
| `GET /api/requests/pending` | Signed in | Pending requests the caller may decide |
| `GET /api/requests/{id}` | The requester, whoever may decide it, `ADMIN` | One request |
| `POST /api/requests/{id}/approve`, `/reject` | The requester's directory manager, a delegate or `ADMIN`; never the requester | Optional body `{"comment": "..."}`. `503` (`directory_unavailable`) when the directory did not answer for who decides it (nothing is decided). `409` (`not_pending`) once decided; approving, `409` `overlapping_request` while another approved request of the person covers one of its days. Approval answers the person's absence alerts on its days |
| `POST /api/requests/{id}/cancel` | The requester or `ADMIN` | A pending request, or an approved one until its last day has passed (`409` `not_cancellable` otherwise). Cancelling an approved one takes its days from today on off the calendar; a freed day another approved request of the person still covers gets that request's status back |

A request's `state` is `REQUESTED`, `APPROVED`, `REJECTED` or `CANCELLED`.

### Notifications, org chart and session

| Method and path | Access | Description |
|---|---|---|
| `GET /api/notifications/my` | Signed in | The caller's absence alerts that await an answer, read or not (`readAt` is null while unread). From 0.0.11 the newest 50 of those raised within `application.events.alert-answer-days` (14) and a day, not every unanswered alert ever sent. |
| `POST /api/notifications/markAllAsRead` | Signed in | Marks the caller's unread alerts read (`readAt`), audited as `absence.alerts-dismissed`. It answers nothing: they stay in `/my` until someone responds. |
| `GET /api/orgnodes/hierarchy` | Signed in | The org chart tree for the viewed day, each person counted as the caller may see them (see [Security → Authorization](security.md#authorization)): per node, the status mix (`statusMix`, `fullTreeStatusMix`), `accountedCount` and `fullTreeAccountedCount`, and the headcounts by employee type; `fullTreePresentPercentage` is accounted over total (headcounts only with coworker visibility `none`, except for `ADMIN` and `MANAGER`). Member DNs are not included; use `/api/orgnodes/users/{orgName}`. |
| `GET /api/orgnodes/users/{orgName}` | Signed in | Directory users whose duty sub-organization attribute equals `orgName`, with status, limited by the coworker visibility setting for people whose details the caller may not see. From 0.0.13, with `page` (and `size`, `sort[...]`, `filter[...]` as for `/api/users/group`), one page of them, filtered and sorted on the server, as the org chart's member tables ask for it. |
| `POST /api/system/updateSystemTime` | A/M | Body `{"date": "YYYY-MM-DD"}`, the day as the browser shows it, or `{"dateTime": "<ISO zoned date-time>"}`; `date` is used when given. Sets the day viewed for the rest of the session: the same date for everyone, each person's from their own day start in their own time zone. |

### Check-in record corrections

A person's day as their records make it, and an administrator's corrections to those records. All
need the `attendance` license feature. See
[Administration → Correcting check-in records](admin-guide.md#correcting-check-in-records).

| Method and path | Access | Description |
|---|---|---|
| `GET /api/records/day?dn=&date=YYYY-MM-DD` | Whoever may see the person's details | The person's own day (their time zone, from their day start; their today without `date`): its status, check-in and check-out as every page computes them (void records left out), every record of the day with its corrections (void ones included and marked), and the day's absence alerts with what became of them |
| `POST /api/records/{id}/void` | `ADMIN` | Body `{"reason": "..."}`, required. The record stays, marked void, and counts nowhere. `409` `already_void` for a record already void |
| `POST /api/records/{id}/note` | `ADMIN` | Body `{"note": "..."}`, required. Replaces an earlier note |
| `POST /api/records/add` | `ADMIN` | Body `{"dn": "...", "action": "CHECK_IN" or "CHECK_OUT", "day": "2026-10-30", "time": "17:30", "reason": "..."}`: a time on the person's own day, in their zone (for a site whose days start at 18:00, `02:00` on Monday's day is 02:00 on Tuesday). Or `"time": "2026-10-30T17:30"`, a time on their clock, without `day`: the record counts for the day it falls on. Not in the future (`400` `future_time`) |

- Administrators cannot correct their own records (`403`).
- A missing reason or note is `400` (`reason_required`, `note_required`); one over 500 characters
  `400` `too_long`. Other bad input is `400` (`invalid_dn`, `invalid_date`, `invalid_action`,
  `invalid_time`); an unknown record or person `404` (`not_found`).
- Anyone else gets `403`, and so does a request without the CSRF token.
- Each correction is audited (`record.voided`, `record.annotated`, `record.added`), with the reason
  or the note as the event's `reason`. The person is e-mailed when a record is voided or added.

### Status values

`UserStatusEnum` values, with who puts them on a person's calendar (with the default
`application.events.request-statuses`) and whether they excuse an absence alert:

| Value | Name shown | Class | Excuses absence |
|---|---|---|:-:|
| `STANDARD` | normal | Set by the person | (clears a status) |
| `OUT_OF_OFFICE` | Out of Office | Requested | ✓ once approved |
| `WORK_FROM_HOME` | Work From Home | Requested | ✓ once approved |
| `TDY` | Temporary Duty (shown as *TDY* before 0.0.7) | Requested | ✓ once approved |
| `TRAINING` | Training | Requested | ✓ once approved |
| `SCHEDULED_LEAVE` | Scheduled Leave | Requested | ✓ once approved |
| `EARLY_LEAVE` | Early Leave | Set by the person | – (an optional time of leaving is shown only) |
| `LATE_ARRIVAL` | Late Arrival | Set by the person | – (sets the expected time) |
| `UNSCHEDULED_LEAVE` | Unscheduled Leave | Recorded by managers | – |
| `ABSENT_EXCUSED` | Absent Excused | Requested | ✓ once approved |
| `ABSENT_UNEXCUSED` | Absent Unexcused | Recorded by managers | – |
| `ABSENT` | Absent | Recorded by managers | – |

A manager, delegate or administrator can record any of them for someone else, at once.

## Web pages

| Path | Access | Page |
|---|---|---|
| `/`, `/app` | – | Redirect to `/app/home` |
| `/login` | Open | Sign-in form (`POST /login` processes it; `POST /logout` signs out). A failed sign-in goes to `/login?error`. From 0.0.11, after too many failed password sign-ins in a minute from the client's address or for the username, `POST /login` goes to `/login?throttled` without asking the directory (see [Security](security.md#ldap-username-and-password)) |
| `/signed-out` (from 0.0.3) | Open | After signing out with `ENS_SSO_OIDC_END_SESSION` or `ENS_SSO_SAML_SINGLE_LOGOUT`: continues to the identity provider (and shows a **Continue** button); also the OIDC post-logout redirect URI. See [Single sign-on → Signing out](single-sign-on.md#signing-out) |
| `/logout/saml2/slo` (from 0.0.3) | Open | SAML single logout service (HTTP-Redirect): the provider's `LogoutResponse` and `LogoutRequest` |
| `/oauth2/authorization/oidc`, `/login/oauth2/code/oidc` | Open, with OIDC on | Start a single sign-on, and its redirect URI. See [Single sign-on](single-sign-on.md) |
| `/saml2/authenticate/saml`, `/login/saml2/sso/saml`, `/saml2/service-provider-metadata/saml` | Open, with SAML on | Start a single sign-on, the assertion consumer service, and this service provider's metadata |
| `/api/v1/openapi`, `/api/v1/openapi.yaml` | Open | The public API's OpenAPI document |
| `/app/home` | Signed in | Home |
| `/app/groups` | Signed in | Group trees |
| `/app/users?group=` (also `/app/users/{groupDn}`) | A member or manager of the group, or `ADMIN` | Group members |
| `POST /app/group/report` | A/M who manages the group (`ADMIN`: any) | Group report (`groupDn`, `fromDate`, `toDate` as `yyyy-MM-dd` days in the application's zone, at most `APPLICATION_REPORTS_MAXRANGEDAYS` (366) days; `400` otherwise). The page shows the own days of the first `APPLICATION_REPORTS_HTMLMAXMEMBERS` (200) members; its day summaries, and the CSV and Excel downloads, have everyone |
| `POST /app/export/group-report` | A/M who manages the group (`ADMIN`: any) | The group report as a file (`groupDn`, `fromDate`, `toDate`, `format` `csv` or `xlsx`, `zones` `person`, the default, or `mine` for the viewer's zone). `503` (`directory_unavailable`, `Retry-After: 5`) when the group's members, or any of them, could not be read: before anything is written, so never a file cut short. See [Reports, exports and time zones](exports.md) |
| `POST /app/export/people` | Signed in | A people list as a file (`search` or `group`, `format`), with each person's status on the session's System Date, else today, and named after that day. `503` (`directory_unavailable`, `Retry-After: 5`) when the directory did not answer for the group, the search or one of the people, before anything is written. A `search` matching more than `application.ldap.search-max-download` (5,000) people is `400` (`too_many_matches`) |
| `/app/reports/schedules` | A/M | Scheduled reports. `POST` creates one; `POST .../{id}/send` sends now; `POST .../{id}/enable` turns a schedule that was turned off back on; `POST .../{id}/delete` deletes |
| `/app/admin/integrations` | ADMIN | API tokens and webhooks. `POST .../tokens`, `.../tokens/{id}/revoke`, `.../webhooks`, `.../webhooks/{id}/disable`, `/enable`, `/delete`, `/ping`, `/rotate` (a new signing secret, shown once) |
| `/app/user/search` | Signed in | User search |
| `/app/user/details?dn=` (also `/app/user/details/{dn}`) | Signed in | A person's details. Times, notes, the audit log and the calendar only for the person themselves, `ADMIN` and the people responsible for them (see [Security](security.md#authorization)); anyone else sees presence and directory fields. |
| `POST /app/user/details/schedule` | The person's directory manager, a delegate or `ADMIN`; never the person | Set a person's working days and start date (`dn`, `days` (one per day worked: `MONDAY` ... `SUNDAY`, at least one), `startDate` (`yyyy-MM-dd`, at most a year ahead, or empty)). Audited as `person.schedule-changed`. Bad input redirects back to the details page with the reason; anyone else gets `403` |
| `POST /app/user/details/time-zone` (from 0.0.13) | The person's directory manager, a delegate or `ADMIN`; never the person | Set a person's time zone (`dn`, `timeZone`: one of the listed region zones, or empty for their site's). For a zone farther from their site's than they may choose on their profile. Audited as `person.updated`. A zone not on the list redirects back to the details page with the reason; anyone else gets `403` |
| `POST /app/user/details` | ADMIN | Change a role (`dn`, `role`). `ADMIN` only to keep it for someone whose stored role it is (`400` `admin_not_grantable` otherwise); taking it from the last administrator is refused with a message on the page |
| `/app/user/reports` | Signed in | My Reports |
| `/app/orgchart` | Signed in | Org chart |
| `/app/orgchart/details/{orgName}` | Signed in | Members of one organization. Not linked from the current UI. |
| `/app/metrics` | A/M | Metrics |
| `/app/profile` (GET, POST) | Signed in | My Profile (`notes`, `loginTime`, `timeZone`). From 0.0.13 a changed `timeZone` must be one of the listed region zones within `application.events.max-self-set-zone-shift` (1 hour) of the person's site's zone; empty sets the site's. Otherwise nothing is saved and the profile page shows why |
| `/app/approvals` | Signed in (`calendar` feature) | Approvals: requests waiting for the caller, the request form, the caller's requests. From 0.0.13 the waiting requests come 50 a page, oldest first (`?page=`, from 1; a page past the end shows the last). `POST /app/approvals/request`, `/app/approvals/{id}/approve`, `/reject`, `/cancel` do the same as the API |
| `/app/privacy`, `GET /app/privacy/export` | Signed in, any license state | My data, and the caller's own data as JSON (`readyroom-personal-data/1`) |
| `/app/admin/delegates` | ADMIN | Delegates review. `POST /app/admin/delegates/keep` and `/clear` keep or remove a person's delegates |
| `/app/admin/privacy?dn=` | ADMIN, any license state | Retention status, the administrators, and a person's data inventory. `GET /app/admin/privacy/export?dn=` downloads it; `POST /app/admin/privacy/erase` erases it (one-time token and typed name) |
| `/app/notifications/id/{id}` | The recipient, or `ADMIN` | One notification |
| `POST /app/notifications/update` | The recipient while they still decide for the person, or `ADMIN` | Respond to a notification (`notificationId`, `response`: `UNSCHEDULED_LEAVE`, `ABSENT_EXCUSED`, `ABSENT_UNEXCUSED` or `ABSENT`). Another response is `400`, an alert that does not exist `404`. An alert that cannot be answered now (`409`: an approved request covers its day, `approved_request`, administrators included; or it is more than `application.events.alert-answer-days` (14) days old and the caller is not `ADMIN`, `too_old`) redirects back to `/app/notifications/id/{id}` with the reason, nothing recorded |
| `/app/settings` | ADMIN | Settings, with the days and time zones in use. `?checkGroups=true` runs the stored group DNs check |
| `POST /app/settings/orgparserules` | ADMIN | Save a parse rule (`id`, `orgName`, `orgParseRegex`) |
| `POST /app/settings/orgparserules/delete/{id}` | ADMIN | Delete a parse rule |
| `POST /app/settings/cache/groups/evict` | ADMIN | Evict a cached group (`dn`), on every replica |
| `POST /app/settings/cache/groups/evictall` | ADMIN | Evict every cached group, on every replica |
| `/actuator/health` (and its groups `/liveness`, `/readiness` and, from 0.0.13, `/deep`) | Open | Spring Boot Actuator health, status only; details for `ADMIN`. Any other Actuator endpoint you expose on the application's port needs `ADMIN`. With `MANAGEMENT_SERVER_PORT` set, the actuator is on that port instead |
| `/actuator/prometheus` | Open, management port only | Prometheus metrics; exposed only when `MANAGEMENT_SERVER_PORT` is set |
| `GET`, `POST /consent` | Open | The notice-and-consent banner and its **I agree**, when `ENS_CONSENT_BANNER_ENABLED` is on |
