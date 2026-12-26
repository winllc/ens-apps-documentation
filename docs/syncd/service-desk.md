# Service-desk integration

This page describes syncd 0.8.0 (tag `v0.8.0`, commit `5fc0d9f`). The request API for tools is
new in 0.7.0, with the rest of [Governance](governance.md). The review before 0.7.0 changed
nothing in this flow; it held the same routes to the scope of a scoped governance
administrator who calls them (see
[Delegated administration](governance.md#delegated-administration)). 0.8.0 changes three
things for a tool: the ticket is required, an item can fail at its last approval, and the
request read back names people and approvers (below). 0.8.1 (tag `v0.8.1`, commit `f102341`)
changes nothing in this flow, except that a request can now answer `503`
"busy" when the console cannot get what it needs in time (retry it), and that a ServiceNow ticket
system's done states are the table's own unless set (see
[Ticket systems](governance.md#ticket-systems)). 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`)
adds [escalation tickets](#escalation-tickets-from-090): syncd opening tickets
in the service desk for the records it cannot join. 0.9.1 (tag `v0.9.1`, commit `7919791`),
0.9.2 (tag `v0.9.2`, commit `fb61cab`), 0.9.3 (tag `v0.9.3`, commit `5379f8b`) and 0.9.4 (tag
`v0.9.4`, commit `d124a62`) change nothing here. 0.10.0 (tag `v0.10.0`, commit `987581d`)
changes one answer, for a token whose creator is a governance administrator on a
scope: an `on_behalf_of` login outside that scope is answered as a login nobody has, also when
the beneficiary is named by id (before, the answer showed whether the login existed). Through a
token whose creator governs everything, nothing changes. 0.10.2 (tag `v0.10.2`, commit `021e3bd`)
answers the second of two identical requests sent at the same moment 409 (before, both were
accepted). 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest release published) changes nothing
here. 0.12.0 (commit `aab2c74`, not yet tagged or published at the time of writing, 26 December
2026) refuses to add access for a terminated person, lets nobody approve what they submitted from
another account, tells a ticket when its task is withdrawn
([The tasks a person carries out](#the-tasks-a-person-carries-out-from-0120)), and asks ServiceNow
for an existing record before every ticket it opens.

A service-desk tool can take access requests in its own forms and hand them to syncd, which
runs the approvals, the policy checks and the provisioning, and tells the tool when it is
done. The tool needs one API token with the `governance:request` scope; the approvals still
happen in syncd, by the people its workflows name. No tool approves on anyone's behalf.
Asking needs the Governance pack in the license (the evaluation enables every pack);
reading a request back does not.

## The flow

1. **Find what can be asked for.** `GET /api/v1/governance/catalog?q=<text>&for=<login>`
   lists requestable entitlements and roles (`kind`, `id`, `system_name`, `name`,
   `description`, `privileged`, `max_duration_days`, `requires_end_date`), marking what the
   person already holds (`held`) or waits for (`pending`).
2. **Create the request with the ticket number.**

    ```http
    POST /api/v1/governance/requests
    Authorization: Bearer sdt_…
    Content-Type: application/json

    {
      "on_behalf_of": "jdoe",
      "beneficiary_login": "jdoe",
      "reason": "Needs the finance share for the quarter close",
      "ticket": "RITM0012345",
      "items": [{ "entitlement_id": "6f1c…" , "ends_at": "2027-03-31T00:00:00Z" }]
    }
    ```

    `on_behalf_of` is the person asking, by login: the request is theirs, with their rights
    (a manager may ask for a direct report). It records both the person and the token
    (`via_token`), and the audit trail's `governance.request.created` names the token. The
    answer is the request, with its `id`. From 0.8.0 the `ticket` is required: a request
    without one is refused (400). The request's `source` is recorded from who calls (`api`);
    `source: "dsp"` is refused (400), as only the Directory Services Portal's
    `governance:delegate` token may send it. The person who submits a request on someone's
    behalf is never asked to approve it, from 0.12.0 also not under another account linked to them. A
    request submitted with a token counts as the token's: whoever created the token may still
    approve it. From 0.10.0, when the token's creator is a governance
    administrator on a scope, an `on_behalf_of` login outside the scope is answered as a login
    nobody has. A request for access that the person has or that waits already is answered 409, from
    0.10.2 also when both arrive at the same moment. From 0.12.0 a request to add access for a
    [terminated](governance.md#emergency-termination) person is answered 409 as well.
3. **Follow it.** Either poll `GET /api/v1/governance/requests/{id}` (its `state`; each
   item's `approvals` so far and `policy_hits`; a request token reads only the requests it
   made) or subscribe a [webhook](webhooks.md) to the governance events. From 0.8.0 the
   request has `requester_name` and `beneficiary_name`, and each approval `approver_name`,
   `workgroup` (when a team decides) and `due_at`. An item can fail at its last approval when
   its end date has passed, the person has left, or a policy now refuses it; its `detail`
   says why. Each event carries
   the request id, the ticket reference and logins, so the tool can find its ticket:

    | Event | The tool might |
    |---|---|
    | `governance.request-created` | Note syncd's request id on the ticket |
    | `governance.task-created` | Show who is asked to approve |
    | `governance.request-approved` | Move the ticket to "being fulfilled" |
    | `governance.request-rejected` | Close the ticket as rejected |
    | `governance.request-completed` | Close the ticket (`data.state`: `completed`, `failed` or `cancelled`) |

4. **Close the ticket** on `governance.request-completed`.

The token's rate limit is the console's per-token limit (`CONSOLE_API_REQUESTS_PER_MINUTE` (300)).
Verify each webhook delivery's signature as [Webhooks](webhooks.md#verifying-a-delivery)
describes.

## Example: ServiceNow

This is an outline for a ServiceNow administrator, not code syncd ships.

- **Outbound:** on a catalog item's submission, a Flow Designer action (or a business rule
  on `sc_req_item`) calls `POST /api/v1/governance/requests` through a REST Message with the
  token in a Connection & Credential alias, sends the requester's `user_name` as
  `on_behalf_of`, the item's number (`RITM…`) as `ticket`, and stores the answer's `id` in a
  field of the requested item.
- **Inbound:** a Scripted REST API receives syncd's webhook. It checks the
  `X-Syncd-Signature` header against the endpoint's signing secret, finds the requested item
  by `data.ticket`, and on `governance.request-completed` sets its state to Closed Complete
  (or Closed Incomplete when `data.state` is `failed`), with `governance.request-rejected`
  closing it as rejected.
- **Without inbound access:** a scheduled job polls `GET /api/v1/governance/requests/{id}`
  for open items instead.

## The tasks a person carries out (from 0.12.0)

Access in a system that syncd does not write to becomes a task for somebody, and a
[ticket adapter](governance.md#ticket-systems) can open a ticket for it in the service desk
(from 0.7.0). From 0.12.0:

- **A ticket is told when its task ends first.** When a request is cancelled, a person is terminated,
  or the work is recorded as done in the console, ServiceNow's record is closed, Jira's issue gets a
  comment, and a webhook receiver gets a `governance.fulfilment-task-withdrawn` for a task that was
  cancelled. Up to 0.11.0 such a ticket stayed open, and the help desk could give access that had been
  withdrawn.
- **The adapter's account needs the right** to change ServiceNow records, or to comment on Jira
  issues (and to move them, with `mapping.close_transition`).
- **A webhook receiver must look at `type`**: one that takes every post for a new task would open a
  second ticket. The bodies are under
  [Fulfilment tasks](webhooks.md#fulfilment-tasks-of-a-ticket-adapter).
- **Do not close a withdrawn ServiceNow or Jira ticket as done unless the access was given.** Closed as
  done, the console makes a task to take the access away again.
- **The ticket says when the access starts**: `from YYYY-MM-DD` at the end of the title, "Not before"
  and "Until" in the text, `task.starts_at` and `task.ends_at` for a webhook. Closing the ticket early
  makes the access active early.

[Ticket systems](governance.md#ticket-systems) has the states and settings. It was tested against
simulated ticket systems, not against a real ServiceNow or Jira.

## Escalation tickets (from 0.9.0)

New in 0.9.0. The other way round: syncd opens a ticket
in the service desk for each source record that has waited too long for an operator's decision
(several identities match it, its registry identifier conflicts, its identity key is reused, it
fails a requirement, or the registry has not answered), and closes it once the record no longer
waits. It goes through a ticket adapter set up for governance's
[ticket systems](governance.md#ticket-systems) (ServiceNow, Jira or a webhook), so the adapter
needs the Governance pack; an **escalation route** chooses which records go to which adapter.
Routes are set through the API by an administrator of everything, with a session (an API token
is refused); there is no page for them yet. With a session cookie from `POST /api/v1/auth/login`:

```bash
curl -s -b jar -X POST https://syncd.example.com/api/v1/escalation-routes \
  -H 'Content-Type: application/json' \
  -d '{"reason": "conflict", "adapter_id": "<ticket adapter id>", "min_age_seconds": 3600}'
```

- One ticket per record, reason and episode, at most `max_per_hour` (30 by default) per route,
  after the record has waited `min_age_seconds`. The most specific route wins: one naming the
  engine and the view, then the engine, then the view, then neither.
- **No personal data**: the ticket names the engine, the view, the source, the reason, how long
  the record has waited and a reference (`REC-` and 16 hex digits); the record's anchor only when
  the route sets `include_anchor`. It carries no attribute value: the operator finds the record
  on the console's Correlation page.
- **Closing**: ServiceNow gets a `PATCH` with the resolve state (by default 6 on `incident`, 3 on
  the task tables, or the adapter's `resolve_state`) and the note as close and work notes; Jira a
  comment, then the adapter's `close_transition` when it names one; a webhook adapter a signed
  `correlation.escalation-resolved` (see [Webhooks](webhooks.md#escalation-tickets)).
- A ticket system that fails is retried after a minute, doubling to 6 hours, and holds back only
  its own tickets. From 0.12.0 ServiceNow is asked for a record that an earlier try made before every
  ticket, one more read request each.
  `GET /api/v1/engines/{id}/correlation/escalations` lists each record's ticket,
  attempts and last error.

The whole is described in [Master user record](master-user-record.md#tickets). It was tested
against PostgreSQL with a stand-in engine and ticket adapters, not against a real ServiceNow or
Jira.

## Tested, and not yet

The request API and the events were tested against PostgreSQL with a stand-in engine (a
request made through a token, read back with it, approved, granted, and the events written in
the change's transaction). It was not run against a real ServiceNow instance.
