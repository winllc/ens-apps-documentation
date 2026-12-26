# Webhooks

From 0.4.0, the syncd console can tell other systems what happened by posting signed HTTPS
requests: to an integration of your own, to a Slack channel, to a Microsoft Teams workflow or to
PagerDuty. Webhooks are managed on **Integrations** (`/integrations`): administrators add, change,
test and delete them; auditors can look. Webhooks belong to the whole console: from 0.5.0, when
roles can be limited to an environment or an engine, managing them takes `admin` on everything
and seeing them `auditor` (or `admin`) on everything. They are for people with a session only: no
[API token](api-reference.md#api-tokens) can see or change them. This page describes syncd 0.8.1
(tag `v0.8.1`, commit `f102341`) and 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`).
0.7.1,
0.8.0, 0.8.1, 0.9.1 (tag `v0.9.1`, commit `7919791`), 0.9.2 (tag `v0.9.2`, commit `fb61cab`),
0.9.3 (tag `v0.9.3`, commit `5379f8b`), 0.9.4 (tag `v0.9.4`, commit `d124a62`), 0.10.0 (tag
`v0.10.0`, commit `987581d`), 0.10.2 (tag `v0.10.2`, commit `021e3bd`) and 0.11.0 (tag `v0.11.0`,
commit `feca3d6`, the latest release published) add no event and change no event's data; from 0.9.2 a push (`syncd push`, **Push** on
an engine's page) is a run, which ends with `run.completed` or `run.failed` as a reconciliation
does. 0.9.0 adds five events from the
[identity ledger](master-user-record.md#events-for-other-systems) (`identity.created`,
`identity.retired`, `identity.rehired`, `identity.merged`, `identity.key-reused`), and the
posts a webhook [ticket adapter](governance.md#ticket-systems) receives for the records that wait
to be correlated (`correlation.escalation`, `correlation.escalation-resolved`; see
[Escalation tickets](#escalation-tickets)).
From 0.8.0 a webhook [ticket adapter](governance.md#ticket-systems) with no signing secret
sends nothing, and the post of a task tried again after a failure is marked (`task.retry`).
0.12.0 (commit `aab2c74`, not yet tagged or published at the time of writing, 26 December 2026)
adds no event to subscribe to and changes no event's data either. It changes how fast and in what
order a backlog goes out, and when an event is given up ([Delivery](#delivery)), what a long or
crafted text does in Slack ([Slack and Teams](#slack-and-teams)), and when some events are raised;
and it adds a post to webhook ticket adapters
([Fulfilment tasks](#fulfilment-tasks-of-a-ticket-adapter)).
0.8.0's new governance audit actions are in the [audit trail](governance.md#audit); they are not
webhook events. 0.7.0 adds twelve `governance.*` events, raised by the console's
[governance](governance.md) layer (see the table below), with their PagerDuty severities; a manual system's [ticket adapter](governance.md#ticket-systems) of the webhook
kind posts its tasks (`type` `governance.fulfilment-task`) signed as webhooks are and under
the same address rules, from its own settings, not from **Integrations**. Nothing changes for
the other events. 0.5.5 sends a webhook's events in order across a retry, pins a
host written with a trailing dot as written, refuses reserved address ranges, and has the status
watcher wait for two failed looks before it says an engine is down. 0.6.0 and 0.6.1 change
nothing for webhooks: no event is added.

Nothing is sent until an administrator adds a webhook. The engine sends nothing itself: the
console watches each registered engine and posts on its behalf.

## Adding a webhook

An administrator enters a name, an `https://` URL, the events and a format, and is shown the
endpoint's **signing secret** (`whsec_…`) once; for PagerDuty the page asks for the routing key
instead (see [PagerDuty](#pagerduty)). **New secret** replaces it: from 0.4.1 with a generated one
(shown once) or one the receiver already has (16 to 200 characters without spaces). **Send a
test** posts a `webhook.test` event, whether the webhook subscribes to it or not.
The page shows each webhook's pending and recently failed deliveries, its last error and its
delivery log.

| Event | When |
|---|---|
| `engine.down`, `engine.up` | The console cannot reach an engine's control API; it answers again |
| `source.down`, `source.up` | A source failed to read (and is retrying) or stopped; it reads again |
| `target.down`, `target.up` | A target refused connections, as of its last operation; it takes operations again |
| `run.completed`, `run.failed` | A run ended: a full sync, a reconciliation (scheduled or asked for), a reload, a drift check (scheduled or asked for), an approval, a dead-letter retry or, from 0.9.2, a push; `failed` when a source failed to read meanwhile (see [`run.failed` is a heuristic](#runfailed-is-a-heuristic)) |
| `dead_letters.rising` | A publication's dead letters crossed 1, 10, 100, 1 000, ... |
| `quarantine.rising` | A view's quarantined entities crossed 1, 10, 100, ... |
| `quality.errors` | From 0.5.0: a view's entities failing data-quality checks of severity `error` (summed over its checks) went from none to some, or rose by `CONSOLE_WEBHOOKS_QUALITY_ERRORS_RISE` (10) since last told. A falling count lowers the mark it is measured from (see [Reports, lineage and data quality](reports-and-data-quality.md)) |
| `hold.created` | Changes were held by a change window, a modification, add or deletion threshold, a canary or report mode (see [Change safety and lifecycle](change-safety.md)) |
| `hold.released` | A publication has no held changes any more |
| `password.delivery-failed` | An engine could not deliver a password change (see [Password synchronisation](password-sync.md)) |
| `group.expired` | A publication's computed groups expired: the count of expired groups rose from 0 |
| `group.review-due` | From 0.5.0: a computed group's review fell due (`review_every` after its creation or its last review). Told once each time it falls due. The group's `reviewers` are also mailed (see [Group reviews by mail](#group-reviews-by-mail)) |
| `correlation.unmatched-ageing` | A view's unjoined records older than its `correlation.unmatched_alert_after` rose from 0 |
| `report.failed` | A scheduled report's mail could not be delivered after a day of retries (see [Reports, lineage and data quality](reports-and-data-quality.md)) |
| `backup.failed` | An engine's scheduled backup (`engine.backup`) failed. From 0.12.0 a failed one is tried again after 10 minutes, then 20, 40 and so on, and each failed try is told; one that was taken but whose older ones could not be removed no longer counts as failed (alert on `SyncdBackupPruneFailed`, see the [Operator guide](operator-guide.md)) |
| `ha.failover` | An engine of an HA pair (`engine.ha`) took the pair's lease over from the other engine. Told once, by the engine that took over |
| `config.published` | A configuration version was published to an engine (with its change ticket, when one was given). From 0.12.0 also when the engine confirms it late: up to 0.11.0 a publish that took it more than a minute was never told, and hid `config.unpublished-running` meanwhile |
| `config.approval-requested` | A version was saved while four-eyes approval is required |
| `config.approved` | A version was approved |
| `config.rejected` | A publish was refused by the pre-publish hook (see [Security](security.md#the-pre-publish-hook)) |
| `config.git-refused` | Git sync refused a commit: an environment file in Git holds a secret value (see [Configuration as code](config-as-code.md)) |
| `config.promoted` | A version was promoted to another environment's engines |
| `config.unpublished-running` | From 0.5.0: an engine runs a configuration the console did not publish, applied by another client of its control API or edited on its host. Told once per configuration (see [Security](security.md#what-the-console-reports)) |
| `license.state-changed` | From 0.5.0: the [license](licensing.md)'s state changed: a warning, the grace period, publishing blocked, or licensed again. Not tied to an engine. Told once per change |
| `governance.campaign-started` | From 0.7.0: an [access review](governance.md#access-certifications) campaign started, by hand or on its schedule. Not tied to an engine |
| `governance.identity-terminated` | From 0.7.0: a governance administrator [terminated](governance.md#emergency-termination) a person everywhere at once. Not tied to an engine |
| `governance.violation-opened` | From 0.7.0: a high or critical [policy](governance.md#policies) found a person in violation (new, or again after an exception ran out). Not tied to an engine |
| `governance.review-overdue` | From 0.7.0: a reviewer's access-review task passed its due date with items undecided. Told once per task; their manager is mailed too. Not tied to an engine |
| `governance.request-created` | From 0.7.0: an [access request](governance.md#access-requests) was submitted, by a person, a manager or a tool on someone's behalf |
| `governance.request-approved` | From 0.7.0: every approval step of a request was decided yes: it is being fulfilled |
| `governance.request-rejected` | From 0.7.0: an approver rejected a request, or its approval timed out and was rejected |
| `governance.request-completed` | From 0.7.0: a request is closed: fulfilled, failed or cancelled (`data.state`). A service desk closes its ticket on this one (see [Service-desk integration](service-desk.md)) |
| `governance.task-created` | From 0.7.0: a task was given to someone: an approval, a review, a fulfilment or a violation to handle; no assignee means the governance administrators |
| `governance.assignment-granted` | From 0.7.0: an assignment gave a person an entitlement |
| `governance.assignment-revoked` | From 0.7.0: an assignment ended, or a revoke assignment was made: the person loses the entitlement |
| `governance.grant-failed` | From 0.7.0: an engine refused or failed a grant it was sent. From 0.12.0 also when a grant ends in a publication that no longer has `grants.memberships`, so the membership stays (see [Governance](governance.md#what-the-engine-does-with-a-grant)) |
| `identity.created` | From 0.9.0: a view's identity ledger saw a key (a registry's master identifier) for the first time |
| `identity.retired` | From 0.9.0: every record of an identity is gone; its key is retired, and kept |
| `identity.rehired` | From 0.9.0: a retired key came back with a new entity, which takes the old entry over |
| `identity.merged` | From 0.9.0: all records of an identity came to hold another key (a merge in the registry) |
| `identity.key-reused` | From 0.9.0: a record brought a key the ledger has with another fingerprint; it waits as `reused` |
| `webhook.test` | **Send a test** on the Integrations page |

The governance events are written in the same database transaction as the change they
report, so a receiver hears of a change exactly when it is committed, and never of one that
was rolled back. Their `data` carries ids, logins, entitlement and system names, the
request's ticket reference, and never a person's projected attributes or mail address.

Event ids are stable: an event is never renamed, only added.

### Where the engine events come from

The `engine.*`, `source.*`, `target.*`, `run.*`, `dead_letters.*`, `quarantine.*`, `quality.*`,
`hold.*`, `password.*`, `group.*`, `correlation.*`, `backup.*` and `ha.*` events, and
`config.unpublished-running`, come from the console's **status watcher**. It reads every registered engine's status every ten seconds and raises an event
on each change worth telling (edge-triggered), so one change of state sends one event, not one
per poll. A rising count is told once per order of magnitude it crosses. From 0.5.5 it reads up to
eight engines at once, and an engine is down (`engine.down`) only after two looks in a row could
not reach it, so one lost answer tells nobody.

- What the watcher last saw is kept in the database (`webhook_engine_state`), so a console
  restart fires nothing again.
- The first look at an engine is a baseline: nothing fires for what is already so, except
  `engine.down` for an engine that cannot be reached, a configuration the console did not
  publish, and a group review that is due (something to do, not a change of state).
- Several consoles on one database compare under a row lock, so each change fires once.

The other `config.*` events are raised where they happen (a publish, an approval, a Git sync
pass, a promotion), in the same database transaction. `license.state-changed` is raised when the
console assesses the license and finds its state changed; its first look is a baseline unless the
state is already a problem.

The `identity.*` events (from 0.9.0) come from each engine's identity event feed
(`ListIdentityEvents`), which the watcher reads only while an enabled endpoint subscribes to one
of them. With none, it keeps no position, so a subscription made later starts at the end of each
feed: what happened before it is not told. Each engine's events are raised in one transaction,
and the cursor is kept in `webhook_engine_state`, so a console restart fires nothing again. The
engine keeps its feed for the entity history's `keep_days` (30 days without history): a console
away longer misses events, which the ledger itself keeps. The ledger's `joined`, `left`,
`absorbed` (the other side of a merge), `key-confirmed` and `erased` events are not told, and no
event tells a change of an identity's values.

### Escalation tickets

From 0.9.0, an [escalation route](master-user-record.md#tickets) whose ticket adapter
is a webhook posts, signed as webhooks are (`X-Syncd-Signature`), a `correlation.escalation`
for each record that has waited long enough (`type`, `summary`, `description` and `task`: `id`, the ticket's correlation id
`esc-<reference>-<episode>`, `engine`, `view`, `source`, `reason`, `waiting_since`, `reference`
(`REC-` and 16 hex digits), `anchor_key` (only when the route asks for it), `retry`, `episode`),
and a `correlation.escalation-resolved` (`id`, `note`, `task`) once the record no longer waits
or was dismissed. Neither carries an attribute value. They are not events an endpoint on the
Integrations page subscribes to: they go to the adapter's receiver, as the fulfilment tasks
(`governance.fulfilment-task`) do.

### Fulfilment tasks of a ticket adapter

A manual system's webhook [ticket adapter](governance.md#ticket-systems) gets a post for each task,
signed as webhooks are. These are not events to subscribe to either: **look at `type`**, because
from 0.12.0 there are two.

| `type` | When | Body |
|---|---|---|
| `governance.fulfilment-task` | A person has to give or remove access by hand | `summary`, `description` and `task`: `id`, `assignment`, `action` (`add` or `remove`), `login`, `system`, `entitlement`, `value`, `retry`, and from 0.12.0 `starts_at` and `ends_at` (RFC 3339, or `null`) |
| `governance.fulfilment-task-withdrawn` | From 0.12.0: a task that was sent is not to be done any more | `id` (the ticket the receiver gave when it answered, or the task's id), `summary`, `description` and `task`, without the dates and `retry` |

Do not give the access before `starts_at`: the post comes as soon as the access is approved. On a
withdrawal, close what the first post opened; if the access was given already, take it away again,
because the console does not read a webhook receiver back. Up to 0.11.0 nothing told a receiver of a
withdrawal. A receiver that takes every post for a new task would open a second one: change it
before the upgrade. The withdrawal is posted only when the receiver had answered the first post.

### Group reviews by mail

From 0.5.0 a computed group can name who reviews it (`reviewers` on the group, or
`group_policy.reviewers` for a publication's groups: mail addresses, beside `review_every` in the
engine's configuration). When the review falls due the console mails them, through the mail
settings scheduled reports use and under the same rule: only to addresses in
`CONSOLE_REPORTS_RECIPIENT_DOMAINS` (others are left out and named in the console's log; without
mail settings nothing is sent and the log says so). The mail names the engine, the publication,
the group and its entry, and says how to review it. It is queued in the same transaction that
records the review as told, so it is sent once each time the review falls due, across console
restarts. `group.review-due` is raised whether or not anyone is named.

## Formats

| Format | Body |
|---|---|
| **syncd JSON** (`json`) | `{"id","type","createdAt","summary","engine":{"id","name"},"data":{…}}`, for an integration of your own. `engine` is `null` for events about the console itself |
| **Slack** (`slack`) | An incoming-webhook message with `text` and `blocks` |
| **Microsoft Teams** (`teams`) | An Adaptive Card message, for a Teams workflow's "When a webhook request is received" |
| **PagerDuty** (`pagerduty`) | An Events API v2 event, for `https://events.pagerduty.com/v2/enqueue` |

**The URL is a secret too.** A Slack or Teams webhook URL is its own credential, so only
administrators see a webhook's whole URL. Auditors, and the audit trail, see its scheme and host
(`https://hooks.slack.com/[redacted]`).

### syncd JSON

`id` is random and the same on every retry. `createdAt` is UTC with milliseconds. `summary` is one
sentence. `data` depends on the event:

```json
{"id":"3f0b9c1e-0000-4000-8000-000000000001","type":"target.down",
 "createdAt":"2026-11-07T10:00:00.000Z","summary":"target ad-users is down",
 "engine":{"id":1,"name":"prod"},"data":{"target":"ad-users"}}
```

| Event | `data` |
|---|---|
| `engine.down` | `error` |
| `engine.up` | `configVersion` |
| `source.down`, `source.up` | `source`, and `error` when it is down |
| `target.down`, `target.up` | `target` |
| `run.completed`, `run.failed` | `activity` (what ended), `elapsedMs`, `sourceFailures` (how many source failures were counted while it ran), and from 0.4.1 `runs` (how many runs ended since the watcher's last look; the event is about the last of them) |
| `dead_letters.rising` | `publication`, `count`, `previous` |
| `quarantine.rising` | `view`, `count`, `previous` |
| `quality.errors` | `view`, `count` (entities failing checks of severity `error`), `previous` (the count last told; 0 when it rose from none) |
| `hold.created` | `publication`, `total`, `adds`, `modifies`, `deletes`, `moves`, `reasons` (each reason with its count), `needsApproval`, `detail` |
| `hold.released` | `publication`, `released` |
| `password.delivery-failed` | `failed` (new failures), `totalFailed`, `error` (never any password material) |
| `group.expired` | `publication`, `expired` |
| `group.review-due` | `publication`, `group`, `dn`, `due_micros`, `reviewers` |
| `correlation.unmatched-ageing` | `view`, `count`, `oldestMicros` |
| `report.failed` | `report` (its id), `name`, `owner`, `publication`, `recipients`, `error` |
| `backup.failed` | `error`, `failedAtMicros` |
| `ha.failover` | `pair`, `from`, `to` |
| `config.published` | `version`, `publishedBy`, `ticket`, `note`, ... |
| `config.promoted` | `from`, `to`, `promotedBy`, `ticket`, and `results`: each target engine's outcome |
| `config.unpublished-running` | `runningSha256`, `runningVersion`, `appliedBy`, `appliedAtMicros`, `throughApi` (applied through the control API, or the file on the host), `publishedVersion` (what the console last published) |
| `license.state-changed` | `state`, `previous`, `licenseId`, `managedIdentities`, `limit`, `graceEnds`, `publishingBlocked`, `messages`; `engine` is `null` |
| `governance.campaign-started` | `campaign` (its id), `name`, `items`, `reviewers`; `engine` is `null` |
| `governance.review-overdue` | `campaign`, `name`, `task`, `reviewer`, `undecided`; `engine` is `null` |
| `governance.identity-terminated` | `identity`, `login`, `reason`, `by`; `engine` is `null` |
| `governance.violation-opened` | `violation`, `policy`, `name`, `severity`, `identity`, `login`; `engine` is `null` |
| `governance.request-created`, `-approved`, `-rejected`, `-completed` | `request`, `state`, `beneficiary`, `requester`, `via_token`, `ticket`, `source`, `items`; `engine` is `null` |
| `governance.task-created` | `task`, `kind`, `title`, `assignee` (`null` for the governance administrators), `campaign`, `request_item`, `due_at`; `engine` is `null` |
| `governance.assignment-granted`, `-revoked` | `assignment`, `identity`, `login`, `entitlement_id`, `entitlement`, `system`, `effect`, `origin`, `origin_ref`, `ends_at`, `end_reason`; `engine` is `null` |
| `governance.grant-failed` | `grant`, `assignment`, `login`, `state` (`failed` or `refused`), `detail`, `engine` (its name, as a field of `data`), `publication`, `kind`, `target`, `value`, `effect`; the event's own `engine` is `null` |
| `identity.created`, `identity.retired`, `identity.rehired`, `identity.merged`, `identity.key-reused` | `view`, `key`, `atMicros`, `at` (RFC 3339), `eventId` (the engine's own id of the event, the same on every look: use it to tell repeats), `detail`; `identity.merged` also `into`, the key it was merged into. Never an attribute value |
| `webhook.test` | `webhook`, `sentBy` |

A `hold.created` example:

```json
{"id":"…","type":"hold.created","createdAt":"2026-11-07T18:00:02.511Z",
 "summary":"publication people_ad: 412 changes held (modifications): 412 modifications of 5000 entries exceed the modification threshold (5%); held until approved",
 "engine":{"id":1,"name":"prod"},
 "data":{"adds":0,"deletes":0,"detail":"412 modifications of 5000 entries exceed the modification threshold (5%); held until approved","modifies":412,
         "moves":0,"needsApproval":true,"publication":"people_ad","reasons":{"modifications":412},"total":412}}
```

### Slack and Teams

The heading is `syncd <engine>: <title>` (`syncd: <title>` for console events), followed by the
summary. Slack gets it as `text` (for notifications) and as a header, a section and a context line
naming the engine, the event id and the time:

```json
{"text":"syncd prod: target down: target ad-users is down",
 "blocks":[{"type":"header","text":{"type":"plain_text","text":"syncd prod: target down","emoji":false}},
           {"type":"section","text":{"type":"mrkdwn","text":"target ad-users is down"}},
           {"type":"context","elements":[{"type":"mrkdwn","text":"engine *prod* · `target.down` · 2026-11-07T10:00:00.000Z"}]}]}
```

Teams gets an Adaptive Card (version 1.4) in a `message` with the heading, the summary, and a
fact set of the engine, the event and the time.

From 0.12.0 `&`, `<` and `>` are escaped in a Slack message. Up to 0.11.0 whoever could set a name in
a source system could put a link into an alert or call everybody in the channel. Names in a Teams
card are not escaped.

Texts are cut to what each service takes, with an ellipsis at the end: 150 characters for a Slack
header and 3,000 for its other texts, 5,000 for the summary in a Teams card, 1,024 for a PagerDuty
summary. Before, a longer one made Slack refuse the whole message, which held up the later ones for
a day; a message that a service refuses for another reason still does. The JSON format has the whole
text. The limits were not tried against the services.

### PagerDuty

- **The endpoint's secret is the integration's routing key.** From 0.4.1 the Integrations page
  asks for it as soon as a PagerDuty webhook is added, and its **Routing key** button changes it;
  it is sealed with the master key and never shown again. Through the API it is
  `POST /api/v1/admin/webhooks/{id}/rotate-secret` with `{"secret": "<routing key>"}`. (In 0.4.0
  the page could only generate a random `whsec_` secret, which PagerDuty cannot use.)
- The down, failed, rising, hold, password, expiry, ageing, report, backup and failover events,
  and from 0.5.0 `quality.errors`, `group.review-due`, `config.unpublished-running` and
  `license.state-changed`, **trigger** an incident: `error` for `engine.down`, `source.down`,
  `target.down` and `run.failed`; `warning` for the others.
- The matching up, completed and released events **resolve** it. They are paired on a
  `dedup_key` of the engine and what the event is about (`syncd:<engine>:target:<name>`,
  `syncd:<engine>:hold:<publication>`, `syncd:<engine>:engine`, ...), so `target.up` resolves
  the incident `target.down` opened.
- The other `config.*` events and `webhook.test` trigger an `info` incident of their own, which
  nothing resolves. Nothing resolves the 0.5.0 events either: resolve them in PagerDuty.
- From 0.7.0 `governance.violation-opened` triggers an `error` incident, and
  `governance.review-overdue` and `governance.grant-failed` `warning` ones, one per violation,
  task or grant (`syncd:console:violation:<id>`, `syncd:console:review_overdue:<task>`,
  `syncd:console:grant:<id>`); nothing resolves them. The other governance events trigger an
  `info` incident of their own.

```json
{"routing_key":"<routing key>","event_action":"trigger","dedup_key":"syncd:prod:target:ad-users",
 "payload":{"summary":"syncd prod: target down: target ad-users is down","source":"prod",
            "severity":"error","timestamp":"2026-11-07T10:00:00.000Z","component":"target:ad-users",
            "group":"syncd","class":"target.down","custom_details":{"target":"ad-users"}}}
```

A resolve carries only `routing_key`, `event_action: resolve` and `dedup_key`.

## Verifying a delivery

Each post is `Content-Type: application/json`, with the user agent `syncd-console/<version>`, and
carries:

```text
X-Syncd-Event: target.down
X-Syncd-Delivery: 3f0b9c1e-…        # the event id; the same on every retry: de-duplicate on it
X-Syncd-Timestamp: 1792569600
X-Syncd-Signature: t=1792569600,v1=5f2c…   # hex HMAC-SHA256 of "<t>.<raw body>" under the secret
```

This is the scheme the other ENS products use. Each try is signed afresh, so `t` is the time of the
try, not of the event. Check the HMAC over the **raw bytes** of the body, compare in constant time,
and refuse a timestamp more than five minutes from now:

=== "Python"

    ```python
    import hashlib, hmac, time

    def verify(secret: str, header: str, body: bytes, tolerance: int = 300) -> bool:
        parts = dict(p.split("=", 1) for p in header.split(","))
        t, given = int(parts["t"]), parts["v1"]
        if abs(time.time() - t) > tolerance:
            return False
        expected = hmac.new(secret.encode(), f"{t}.".encode() + body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, given)
    ```

=== "Shell"

    ```sh
    # t and v1 from X-Syncd-Signature, the body saved as received
    printf '%s.' "$t" | cat - body.json | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $NF}'
    # must equal v1
    ```

Answer 2xx quickly and do the work afterwards: a receiver slower than the read timeout is
retried. Delivery is **at least once**, so de-duplicate on `X-Syncd-Delivery`. The source ships a
complete receiver, `tests/e2e/webhook-receiver.py`.

## Delivery

An event is written to `webhook_delivery`, one row per subscribed webhook, in the same transaction
as whatever raised it (the status change, the publish, the test). The sender posts it after the
commit. Rows are claimed in the database (`FOR UPDATE SKIP LOCKED`), so several consoles on one
database post each delivery once.

- A **2xx** answer is delivered. Anything else is retried: a timeout, a 5xx, a redirect (which is
  never followed), or an address the rules below refuse.
- **Retries for a day.** The first retry waits a minute, then the wait doubles up to an hour, until
  the delivery is a day old (`CONSOLE_WEBHOOKS_GIVE_UP_AFTER_SECONDS`); then it is `failed`. From
  0.12.0 one that got that old while it waited behind others is tried twice before it is given up,
  or once when it is twice as old. Up to 0.11.0 it was lost at its first failed try.
- Each try has a 5-second connect and 10-second read timeout, and a watchdog closes the connection
  at 30 seconds, whatever it is waiting on.
- **A dead receiver holds up nobody else.** A pass of the sender starts no try after 40 seconds.
  One webhook gets at most 10 tries and 20 seconds of a pass. A try a webhook does not answer at
  all puts that webhook's other waiting deliveries back to the same retry time, and the webhook is
  left alone for the rest of the pass. What a pass does not reach waits for the next one (every 30
  seconds, or at once when something new is raised).
- **A backlog** (from 0.12.0). While a webhook takes what it is sent, the next pass follows at once,
  so a receiver of the JSON format gets a backlog as fast as it answers. Slack, Teams and PagerDuty
  get about one event a second of it (not tried against them), and the webhooks take turns. Up to
  0.11.0 each got about ten events every 30 seconds, and one webhook's long backlog held up the
  others. **What waits when you upgrade goes out at once**: disable a webhook whose receiver cannot
  take that, and enable it when the receiver is ready. Events raised meanwhile are not queued for a
  disabled one.
- A disabled webhook keeps its queue. Nothing is posted to it until it is enabled again. From
  0.5.5 deliveries waiting for a disabled webhook that were raised more than 14 days ago are
  removed.
- Deliveries are posted in the order they were raised, per webhook. From 0.5.5 that holds across a
  retry too: while one delivery waits to be tried again, the ones raised after it for the same
  webhook wait with it, so a receiver never gets a `resolve` before its `trigger`, or a `.up`
  before its `.down`. A delivery given up (`failed`) no longer holds the ones after it. Other
  webhooks are not held up. Up to 0.11.0 later events could still overtake earlier ones from a few
  hundred waiting ones on, or with several consoles on one database; from 0.12.0 they do not, once
  every console on the database runs it.
- The sender is started again if it stops. A `CONSOLE_WEBHOOKS_CA_FILE` that does not load no
  longer stops webhooks until a restart (before 0.5.5): events queue, the file is read again every
  minute, and the console's `/healthz` says `webhook sender: its TLS configuration does not load:
  ...` meanwhile.

### The delivery log

Each webhook's deliveries are listed on the Integrations page, newest first, and from
`GET /api/v1/admin/webhooks/{id}/deliveries` (admins and auditors): the event id and type, the state
(`pending`, `delivered` or `failed`), the tries, the next and last try, the last HTTP status and
error, and the event itself (in the JSON format). Delivered and failed rows are kept for 14 days.

## Where a webhook may go

The console must not become a way into its own network, so a webhook's address is checked:

- `https://` only, with no credentials in the URL.
- **Before saving, and again at every send**, the host is resolved and every address it resolves
  to is checked. Never allowed:
    - loopback;
    - link-local (169.254.0.0/16 and fe80::/10, so never a cloud metadata service);
    - the other metadata addresses (fd00:ec2::254, 100.100.100.200, 168.63.129.16);
    - unspecified (including 0.0.0.0/8), multicast or broadcast addresses;
    - an IPv6 address carrying one of those (IPv4-compatible, 6to4, the NAT64 prefix);
    - Teredo (2001::/32), the local-use NAT64 prefix (64:ff9b:1::/48), and IPv4-mapped or
      translated (::ffff:0:0/96) addresses;
    - from 0.5.5, reserved addresses: 192.0.0.0/24 (protocol assignments), 198.18.0.0/15
      (benchmarking, often routed inside a network) and 240.0.0.0/4, and an IPv6 address carrying
      one of them (`a reserved address, which webhooks may never go to`).
- The post goes to the address that was checked, with TLS SNI and certificate host-name
  verification against the URL's host. A name that later resolves somewhere internal (DNS
  rebinding) is refused at the send. From 0.5.5 a host written with a trailing dot
  (`relay.example.gov.`) is pinned as written: the post goes to the name without the dot, at the
  address checked for it, where before the name with the dot was resolved again when sent, past
  the addresses that were checked.
- The receiver's certificate must chain to the public roots built into the console (the Mozilla
  set, not the host's trust store), or to a CA in `CONSOLE_WEBHOOKS_CA_FILE`.
- **Private addresses** (10/8, 172.16/12, 192.168/16, 100.64/10, fc00::/7) are governed by
  `CONSOLE_WEBHOOKS_BLOCK_PRIVATE_NETWORKS` and `CONSOLE_WEBHOOKS_ALLOWED_HOSTS`:

    | `CONSOLE_WEBHOOKS_BLOCK_PRIVATE_NETWORKS` | Private addresses |
    |---|---|
    | Unset (the default) | Refused for webhooks saved from now on. A webhook saved while the setting was `false` keeps its address until its URL is changed (`private_networks_allowed` in the list) |
    | `true` | Refused for every webhook |
    | `false` | Allowed for every webhook. A warning is logged at every start |

- **A receiver inside your network**, such as a chat bridge or a ticketing relay, is let in by
  `CONSOLE_WEBHOOKS_ALLOWED_HOSTS`: a host it names, or addresses all inside a CIDR range it
  lists, may be private whatever the setting above says. Loopback, link-local and the metadata
  addresses, and from 0.5.5 reserved ones, stay refused whatever is listed.
- **Narrow it further** with `CONSOLE_WEBHOOKS_ALLOWED_HOSTS` (names, `*.suffix`, CIDR ranges,
  comma-separated): once set, a webhook may go only to the hosts it lists.
- **Webhooks connect directly.** A proxy from the console's environment (`HTTPS_PROXY`,
  `HTTP_PROXY`) is not used, since it would resolve the name again past these rules, and there is
  no egress proxy setting. 0.5.0 did send through such a proxy when one was set; from 0.5.1 a
  console that relied on it must be let reach the receivers directly. With the Helm chart's
  NetworkPolicy egress closed (`networkPolicy.egress.enabled`), add a rule in
  `networkPolicy.egress.extra` that lets the console reach the receivers on 443.

The [pre-publish hook](security.md#the-pre-publish-hook) is held to the same rules, proxy
included. From 0.5.1 its answer is read whole (up to 64 KiB) before it is judged, and only an
explicit `allow` or an empty 2xx lets a publish go: see
[Admin guide](admin-guide.md#the-pre-publish-hook-and-change-tickets).

## Secrets at rest

The signing secret has to be kept to sign with, and the URL to send to. Both are stored sealed
with the console's master key, as the engines' client keys are (AES-256-GCM, a data key per
secret, bound to the webhook's id), and never returned after the secret is shown. See
[Security](security.md#console-secrets-and-the-master-key).

- There is no key of the webhooks' own: protecting and backing up the master key covers them.
- From 0.4.1 a console started with another master key refuses to start when the database holds
  webhooks, as it does for engines' client keys (0.4.0 started, when no engine was registered with
  mTLS). With `CONSOLE_NEW_MASTER_KEY=true` it starts, lists the webhooks with the URL marked as
  one that cannot be decrypted, and their deliveries fail with that reason. Save the URL again and
  set a new secret on each, and give the receivers the new secret.

## Settings

In `/etc/syncd/console.env` (or the Helm chart's `console.env` list), then restart the console.

| Variable | Default | Meaning |
|---|---|---|
| `CONSOLE_WEBHOOKS_ENABLED` | `true` | `false` queues and posts nothing, and starts no status watcher |
| `CONSOLE_WEBHOOKS_ALLOWED_HOSTS` | empty | Hosts a webhook may go to: names, `*.suffix` or CIDR ranges, comma-separated. Empty: any host the address rules allow. A host listed here may be on a private network |
| `CONSOLE_WEBHOOKS_BLOCK_PRIVATE_NETWORKS` | unset | Unset: private addresses refused for webhooks saved from now on, existing ones keep theirs. `true`: refused for all. `false`: allowed for all. See [Where a webhook may go](#where-a-webhook-may-go) |
| `CONSOLE_WEBHOOKS_CA_FILE` | none | PEM CA certificates receivers may use besides the public roots (an internal relay with a private CA) |
| `CONSOLE_WEBHOOKS_QUALITY_ERRORS_RISE` | `10` | From 0.5.0: after `quality.errors` was told for a view, it is told again each time the count rises by this many; `0`: only when it goes from none to some |

The timings above can be changed but rarely need to be: `CONSOLE_WEBHOOKS_POLL_SECONDS` (30),
`_WATCH_SECONDS` (10, the status watcher), `_CONNECT_TIMEOUT_SECONDS` (5),
`_READ_TIMEOUT_SECONDS` (10), `_DELIVERY_TIMEOUT_SECONDS` (30), `_RUN_BUDGET_SECONDS` (40),
`_ENDPOINT_TRIES_PER_RUN` (10), `_ENDPOINT_BUDGET_SECONDS` (20), `_RETRY_INITIAL_SECONDS` (60),
`_RETRY_MAX_SECONDS` (3600), `_GIVE_UP_AFTER_SECONDS` (86400) and `_KEEP_DAYS` (14).
`CONSOLE_WEBHOOKS_ALLOW_LOOPBACK` lets webhooks go to loopback addresses, for test systems only.

The Helm chart has no webhook values of its own: set these in `console.env`.

## Administration endpoints

Session only (API tokens are refused). From 0.5.0, "admin" and "auditor" here mean the role on
everything: an administrator or auditor of one environment or engine gets `403`.

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/admin/webhooks` | admin, auditor | The webhooks (whole URLs for admins, `https://<host>/[redacted]` for auditors) with their pending and recently failed deliveries and last error |
| `GET` | `/api/v1/admin/webhooks/catalog` | admin, auditor | The events, the formats and the settings that apply |
| `POST` | `/api/v1/admin/webhooks` | admin | Add: `{"name", "url", "format", "events": [...], "enabled"}`. The URL is resolved and checked first. The answer holds the secret, once |
| `PUT` | `/api/v1/admin/webhooks/{id}` | admin | Change. Fields left out keep their value; a new URL is checked anew |
| `DELETE` | `/api/v1/admin/webhooks/{id}` | admin | Delete, with the delivery log |
| `POST` | `/api/v1/admin/webhooks/{id}/rotate-secret` | admin | A new secret (`{}`), or one of your own (`{"secret": "..."}`, 16 to 200 characters without spaces: a PagerDuty routing key) |
| `POST` | `/api/v1/admin/webhooks/{id}/test` | admin | Post a `webhook.test` event; `202` with the delivery's id |
| `GET` | `/api/v1/admin/webhooks/{id}/deliveries?limit=` | admin, auditor | The delivery log, newest first (50 by default, at most 500) |

## Audit

Recorded in the [audit trail](../audit-logging.md): `webhook.created`, `webhook.changed`,
`webhook.deleted`, `webhook.secret-rotated` and `webhook.test-sent`, with the URL as scheme and host
only. A delivery given up is logged as a warning in the console's log.

## Known limitations

### `run.failed` is a heuristic

The engine does not report a run's outcome as such. A run is reported as failed when the engine's
source-failure counter rose while it ran. So a source that failed during a reconciliation for a
reason unrelated to it makes the run `failed`, and a run that failed in another way is
`completed`.

From 0.4.1 the engine counts the runs that end (`runs` in its status), and the watcher tells one
event each time it sees the count rise: also for a run that started and ended between two of its
ten-second polls, which 0.4.0 missed. When several runs ended between two polls, one event tells
of the last of them, with how many ended (`runs`, and "(N runs ended since the last look)" in the
summary). Because scheduled reconciliations and drift checks are runs too, expect a
`run.completed` at least every reconciliation interval. An engine from before 0.4.1 has no count:
the watcher then sees a run only when a poll finds the engine busy with it, as in 0.4.0. For
alerting, prefer `source.down`, `target.down` and `dead_letters.rising`, or the engine's
[Prometheus alerts](api-reference.md#prometheus-metrics).

### Other limitations

- Webhooks and the pre-publish hook cannot go through an HTTP proxy (from 0.5.1 they ignore
  `HTTPS_PROXY`).
- Webhooks are global: there is no webhook limited to an environment or an engine, and every
  webhook may subscribe to every engine's events.
- Webhooks are a console feature: an engine run without a console sends none.

## Without webhooks

Other ways to follow the engines, which also work without the console's webhooks:

| Need | Use |
|---|---|
| Alerting on failures | The engine's Prometheus metrics at `GET /metrics` and the shipped alert rules, routed through Alertmanager. See [Operator guide](operator-guide.md) and [API reference](api-reference.md#prometheus-metrics) |
| A live feed of an engine's state | The console's server-sent events stream, `GET /api/v1/engines/{id}/status/stream`, or the engine's gRPC `WatchStatus` stream. See [API reference](api-reference.md) |
| A record of who did what | The audit trail: its outputs (file, Splunk, syslog) or the pull API with an API token. See [Audit logging](../audit-logging.md) |
