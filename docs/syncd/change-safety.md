# Change safety and lifecycle

A publication can say **when** its changes are applied, **how many** may go at once, and **which
go first**. It can also run in a mode that writes nothing. Changes that wait are **held**. The
engine can also act at a set time: an attribute that applies from a start date, a leaver who is
disabled at once and deleted ninety days later, a group that expires. All of this is new in syncd
0.4.0. This page describes syncd 0.8.1 (tag `v0.8.1`, commit `f102341`), 0.9.0 (tag `v0.9.0`,
commit `4a9a6ab`), 0.9.1 (tag `v0.9.1`, commit `7919791`), 0.9.2 (tag `v0.9.2`, commit
`fb61cab`), 0.9.3 (tag `v0.9.3`, commit `5379f8b`), 0.9.4 (tag `v0.9.4`, commit `d124a62`),
0.10.0 (tag `v0.10.0`, commit `987581d`), 0.10.2 (tag `v0.10.2`, commit `021e3bd`), 0.11.0 (tag
`v0.11.0`, commit `feca3d6`, the latest release published) and 0.12.0 (commit `aab2c74`, not yet
tagged or published at the time of writing, 26 December 2026). 0.10.1 changes nothing here, and
0.10.2 keeps held deletes of a streaming source across a restart
([Deletes held on a streaming source](#deletes-held-on-a-streaming-source)). 0.11.0 can hold
changes that are out of the ordinary for a publication
([Holding unusual changes](#holding-unusual-changes)), guards every full read
([Every full read has a guard](#every-full-read-has-a-guard)), counts disables into the deletion
threshold's window and carries that window over an HA takeover
([Modification and add thresholds](#modification-and-add-thresholds)), and narrows what an
approval lets through ([Approving](#approving)). 0.12.0 writes nothing to any target until a new
source has been read once
([Exports wait for a new source's first read](#exports-wait)). Of the earlier releases, 0.7.1, 0.8.0, 0.8.1 and 0.9.0 change nothing on it (0.9.0's [master user
record](master-user-record.md) uses its thresholds: an `add_threshold` holds a first load's adds,
and a `modification_threshold` the values a hash key's change rewrites). 0.9.1
changes three things for a publication whose view asks a registry: the thresholds
judge a load's answers together, an approval covers the answers still on their way
([Approving](#approving), [Modification and add thresholds](#modification-and-add-thresholds)),
and the removal of an entry waits while the registry is asked about its entity
([Staged leaver policy](#staged-leaver-policy)). 0.9.2 adds `syncd push`, which writes a
publication's entries to a target that lost its data and goes round some of the guards
([How the guards combine](#how-the-guards-combine)). 0.9.3 keeps the thresholds' count across
a restart, does not keep an approval across one, and has a rebuild of a view's correlation hold
its publications' deletes ([Modification and add thresholds](#modification-and-add-thresholds),
[Approving](#approving)). 0.9.4 changes nothing here (it writes the thresholds' count once per
commit instead of once per exported change), and neither does 0.10.0, whose fixes to large groups
written in full (a drift revert, `syncd push`) are in [Connectors](connectors.md). 0.5.0 added group
reviews that reach a person, `placeholder_member`, leavers stripped of groups syncd does not
manage, unique `sAMAccountName`s, and held changes kept in the store; 0.5.1 checks deletion
thresholds as strictly as the others, follows `effective()` dates in group filters and join
rules, and has truncates in MySQL and Debezium sources go through the deletion threshold. Each
is marked where it is described. 0.5.2 and 0.5.4 change nothing here. 0.5.5 makes the guards
hold more: a leaver's disable or move aside counts under the deletion threshold, drift reverts
pass through the thresholds, the change window and the canary, a publication over its threshold
holds only its own deprovisions, an overdue change no longer releases the rest of the window,
groups follow their members' writes, and an entity added where a gone entity's entry is takes
that entry over. 0.6.0 adds the `dsml` target (see [Air-gapped synchronisation](air-gap.md)),
which takes the settings on this page except those that read the target back; 0.6.1 changes
nothing here. 0.7.0 adds database table, REST and SDK connector targets (see
[Connectors](connectors.md#sql-tables-as-targets)), which take the settings on this page
except moves (a staged leaver policy without `move_to`), `strip_unmanaged_groups` and computed
groups; and memberships granted by the console's governance layer, whose last member in a
`groupOfNames` or `groupOfUniqueNames` group gives way to `group_policy.placeholder_member`
(see [Group lifecycle](#group-lifecycle)).

Every setting on this page goes on a publication (or, for effective dates, in a rule), except
the `anomaly` section, which stands on its own.
[Configuration](configuration.md) lists each key in one line; this page explains how they work
together. The rule functions `effective()` and `effective_until()` are in
[Computed attributes and rules](rules.md).

| Setting | What it does | Held as |
|---|---|---|
| `change_window` | Changes are applied only at the times you allow | `window`, `overdue` |
| `modification_threshold`, `add_threshold` | A pass that changes or adds too many entries waits for an approval | `modifications`, `additions` |
| `deletion_threshold` | As before, for deletes and (since 0.5.5) a leaver's disable or move aside. Its holds now show among the held changes | `deletions` |
| `canary` | A few entities go first; the rest follows after a soak | `canary`, `canary_failed` |
| `mode: report` | Nothing is written; every planned change is recorded | `report` |
| `anomaly: { mode: enforce, hold: [...] }` | A change far from what the publication's changes normally bring waits for a decision (from 0.11.0; a section of its own, not a publication's setting) | `unusual` |
| `deprovision: { disable_after, ... }` | A leaver goes through stages, each at a set time | (timers) |
| `groups[].expires`, `group_policy` | Groups have owners, expire and are reviewed | `expired` |
| `sam_account_name: { on_conflict: unique }` | A second holder of a login gets a counter instead of a dead letter (new in 0.5.0) | |

## Held changes

A planned change that is not applied at once is held. The engine keeps one held change per
entity and publication in its store, with the reason, the kinds of change (`add`, `modify`,
`move`, `delete`, `disable`, `strip_groups`, `password`), the DN, a summary of the operations
without their values, when it was first held and when it was last planned. Held changes survive
a restart. From 0.5.0 they are kept in the store and only counted in memory, which saves memory
for a publication with many of them (40 MiB less at 475,000 held changes, in the release's
measurement) and makes passes over it slower (18 to 35% in a debug build). Since 0.5.1 those
counts cannot wrap round: in 0.5.0 a hold whose removal was counted twice (its write dropped
with a failed batch) could turn a count into a huge number that every threshold read as
crossed.

**A held change is never replayed.** When its hold ends (the window opens, the canary has
soaked, someone approves), the entity is planned again from its current state, and whatever that
plan says is applied. A person who changed department twice while the window was closed gets
one change, to the second department. An entity that no longer needs a change loses its hold.

**Changes during long operations.** From 0.5.0 source changes that arrive during a
reconciliation, a full sync or a reload are taken in between its pages and go through the same
guards, instead of waiting for it to end. A pass also no longer drops a hold that was written for
an entity after the pass had gone by it (0.4.1 could lose such a hold): the change stays in
`syncd held` until it is applied. Source changes still wait during the end-of-pass checks of
thresholds and canaries, the release of held changes, the reconciliation `syncd approve` runs, a
full read's deletes, drift checks, dead-letter retries and write-back, and up to 0.11.0 during the
first export after an initial load. See
[Troubleshooting](troubleshooting.md#the-engine-at-work).

| Reason | Why it is held | How it ends |
|---|---|---|
| `window` | Outside the change window | By itself, when the window opens |
| `overdue` | Held longer than `max_delay`, with `on_overdue: hold` | An approval |
| `modifications` | The pass crossed `modification_threshold` | An approval, or a later pass under the threshold |
| `additions` | The pass crossed `add_threshold` | An approval, or a later pass under the threshold |
| `deletions` | The pass crossed `deletion_threshold` | An approval, or a later pass under the threshold |
| `canary` | Waiting for the canary entries to soak | By itself, at the end of a clean soak |
| `canary_failed` | A canary entry dead-lettered or drifted | An approval |
| `unusual` | From 0.11.0. Out of the ordinary for the publication, with `anomaly.mode: enforce` | An approval of its decision (`syncd approve ... --decision`), or the source put right. See [Holding unusual changes](#holding-unusual-changes) |
| `report` | The publication is in report mode | Switching to `mode: apply` |
| `expired` | A computed group expired with `on_expiry: report` | A review of the group, not an approval |

### Where held changes show

| Where | What |
|---|---|
| `syncd status` | A `held:` line under the publication: the count by kind and reason and the oldest, when the window opens next, the canary under way, and the approval to give. A report-mode publication prints `report mode: N adds, M modifies, K moves, L deletes would be sent` instead |
| `syncd held <publication> [--kind K] [--reason R] [--limit N]` | The held changes, one per line, in entity id order. `--kind` is one of `add`, `modify`, `move`, `delete`, `disable`, `strip_groups`, `password`; `--reason` one of the reasons above (`window`, `overdue`, `modifications`, `additions`, `deletions`, `canary`, `canary_failed`, `expired`, `report`, and from 0.11.0 `unusual`, which the command's help does not list). `--limit` is 100 by default. (The 0.4.0 help left out `password` and `expired`, which it already accepted) |
| The console's engine page | A **Held** column per publication, and a **Held changes** card with the list and an **Approve and apply** button when an approval is needed (none for changes held as `unusual`, whose decision is approved on the command line) |
| Prometheus | `syncd_held_changes{publication,reason}` (every reason, so a hold that clears reads 0), `syncd_window_opens_timestamp_seconds{publication}`, `syncd_canary_failed{publication}`, `syncd_shadow_planned{publication,kind}` (report mode) |
| Alerts | `SyncdChangesNeedApproval` (warning: changes held as `modifications`, `additions`, `deletions`, `overdue` or `canary_failed`, and with the rules file of 0.12.0 also `unusual`, which 0.11.0's left out) and `SyncdCanaryFailed` (critical). See [Alert rules](operator-guide.md#alert-rules) |
| Webhooks | `hold.created` and `hold.released`. See [Webhooks](webhooks.md) |
| Reports | Held changes and would-dos are rows of the [reconciliation report](reports-and-data-quality.md) |

From 0.12.0, where a publication builds its DNs from a sensitive attribute, its held changes show
`<hidden>` in place of the DN, with the entity's id beside it: open the entity in the explorer,
which reveals the value to those who may see it. The entity of a delete that waits may be gone,
and then has no page there.

### Approving

```bash
syncd held people_to_ad --reason modifications     # look first
syncd approve "publication people_to_ad"           # then release
```

An approval releases every held change of the publication except report-mode would-dos,
expired groups and, from 0.11.0, changes held as `unusual`, which wait for their own
[decision](#holding-unusual-changes). The entities are planned again from their current state and applied as one pass,
window, thresholds and canary notwithstanding. The publication is then reconciled, so deletes
held by its deletion threshold go through once too. The approval is used up by that release:
the thresholds stay in force for later changes.

**What an approval lets through** is narrower from 0.11.0:

- **Only the changes it releases.** Up to 0.10.2, every change of the publication that arrived
  while the release ran went through with it, past a closed window too. Now those are judged by
  the guards as usual, and a hold that arrives during the release is kept. The same goes for what
  a passed canary or an opened window releases.
- **No more deletes than were held.** Up to 0.10.2, approving 100 held deletes let through
  whatever number the reconciliation that followed found. Now more than were held are held again,
  as a new hold, for a new approval.

**While exports wait for a new source** (from 0.12.0) approvals of held changes are refused, with
the source's name: see [Exports wait for a new source's first read](#exports-wait).

**An approval while a registry's answers come in** (from 0.9.1). With the
[master user record](master-user-record.md), a registry's answers arrive after the sources are
quiet, a commit each. In 0.9.0 an approval releases what is held, and what the next answers
bring a moment later is held again. From 0.9.1 an approval of a publication given while the
registry is asked about records also lets through what those answers bring, for ten minutes at
most from the approval; what comes after is judged anew. With no record being asked about and
the sources quiescent, it releases what is held, as before. A load whose answers take longer
than ten minutes is judged in windows of ten minutes: an approval covers the rest of its
window, and what arrives after is held again.

**An approval is not kept across a restart** (from 0.9.3). The thresholds' count is
([Modification and add thresholds](#modification-and-add-thresholds)), but an approval is not:
what was approved went through, and what the same change still brings after a restart is held
again and needs `syncd approve` again. The log line at the start says so
(`thresholds: carrying on with the last run's window (an approval given in it is not kept)`).

**After a rebuild** (from 0.9.3). [`syncd correlation rebuild`](master-user-record.md#rebuilding-a-views-correlation)
makes every publication of the view hold its deletes, whatever its own `deletion_threshold`:
`syncd status` lists `publication <name>` among the deletes held back. Once the registry has
answered the rebuilt view's records, approve them (`syncd approve "publication <name>"`) if they
are intended; later deletes are judged by the publication's own threshold again. A
reconciliation after the rebuild that finds nothing to delete lets the hold go by itself (the
log says `the rebuild's deletion hold is let go of`).

In the console, an operator or administrator uses **Approve and apply** on the Held changes card.
It is the same approval (`POST /api/v1/engines/{id}/approvals` with the scope
`publication <name>`), and API tokens need `runs:run`. From 0.5.0 an operator's role may be
limited to an environment or to engines: it approves only there.

Since 0.5.5 an approval, like any other control command, waits at most ten seconds while the
engine is busy (releasing held changes, a full sync, a drift check), then is refused with
`the engine is busy (...); try again when it is done`; it was queued behind the work.

!!! note "Approvals under the license"
    A license that blocks publishing (see [Licensing](licensing.md#what-publishing-is-blocked-blocks))
    never blocks approving or rejecting held changes, dead-letter retries and discards, or joins:
    held changes can always be released. Nor does it block publishing again a version that ran on the
    engine before: a rollback is always allowed, and is audited as one.

## Holding unusual changes { #holding-unusual-changes }

New in 0.11.0. The thresholds on this page are numbers you choose. The engine also keeps
**baselines**: what each source's full reads and each publication's changes normally bring. A
change far outside its baseline is *unusual*. By default syncd only says so. With
`mode: enforce` it also holds the kinds of change you name until someone approves them.

```yaml
anomaly:
  mode: enforce                        # observe (the default), enforce or off
  hold: [deprovisions, protected]      # what enforce holds; required with it
  protected:                           # accounts whose every change is unusual
    - publication: people_to_ad
      under: ["OU=Admins,DC=corp,DC=example,DC=com"]
      dns: ["CN=svc-backup,OU=Services,DC=corp,DC=example,DC=com"]
  expected:                            # a planned change, said in advance
    - scope: publication people_to_ad
      metric: deprovisions
      max: 300
      until: "2027-01-31T00:00:00Z"
      reason: CHG-1234 site closure
```

| Key | Default | What |
|---|---|---|
| `mode` | `observe` | `observe` keeps baselines and reports. `enforce` also holds what `hold` names. `off` keeps no baselines |
| `hold` | none | Any of `adds`, `modifications`, `deprovisions` (disables, moves aside and deletes) and `protected`. Required with `enforce`; with `observe` the status says what would be held |
| `min_history` | 14 | Complete runs a baseline needs before it judges |
| `history` | 60 | Runs a baseline keeps, 365 at most |
| `multiplier` | 3 | A count is unusual above this many times the median of its runs ... |
| `floor` | 50 | ... and above this many changes, so a publication that normally changes two entries does not alert on eight |
| `rate_floor` | 0.05 | For the share of a source's records that lost an attribute's value: unusual above the median plus this share, and above `multiplier` times the median |
| `season`, `season_zone` | `none`, UTC | `weekday` keeps a baseline per day of the week, in the zone named (an IANA name) |
| `protected` | none | Accounts any change of which is unusual, history or not: per publication, at or `under` a base, or named in `dns`. Accounts only: a change to a group is not held |
| `expected` | none | Up to `max` of a `metric` in a `scope` (`publication <name>` or `source <connector>/<object>`) until a time is reported as planned, and not learnt from |
| `approval_expires_after` | `1h` | How long a first approval waits for the second, for protected accounts; `5m` to `7d` |

- **What is judged.** For a publication, the change from one moment the sources are quiet to the
  next, when a full read or a reconciliation took part. A change that only streamed in is judged
  for protected accounts alone. For a source, each full read: the records found gone, attributes
  whose values went missing (`missing:<attribute>`) and attributes it never carried before
  (`schema`). What is unusual in a source is reported and never held here: its deletes have
  [a guard of their own](#every-full-read-has-a-guard). Nor is the number of group memberships
  that change.
- **Before there is history** the status says `learning` and nothing is unusual, with two
  exceptions: changes to protected accounts, and deprovisions above `floor`. So a truncated feed
  is held by an enforcing engine from its first day.
- **What a baseline learns from.** Complete runs that nothing held. A change of the publication's
  rules, its view or its source starts a new baseline; a change of its thresholds does not. A
  change held as unusual is learnt once its decision is approved, so a large change that comes
  back every month is held once.
- **A termination** from [governance](governance.md) is never held by the baselines.

Run `mode: observe` with `hold` set for a month or more first, a month end included. The status
and the log then say of each change `would be held (mode enforce)`. If a publication's ordinary
changes come in bursts, try `season: weekday` or a larger `multiplier` before you enforce.

### A decision

What is held as unusual on a publication is one **decision**, with an id. `syncd status` shows it,
with the risk, what approving would do and up to five of the changes; `syncd held <publication>
--reason unusual` lists them all.

```text
baselines: enforce, holding what `hold` names: 3 normal, 1 unusual, 0 planned, 0 learning
  decision 7f3a9c0e12b4d566 on publication out, open 4m10s: 250 changes held as unusual (250 deprovisions against a normal of up to 50); approve with: syncd approve "publication out" --decision 7f3a9c0e12b4d566
```

Look at the source first: a file cut short, a renamed column, a feed run twice. Then:

| | |
|---|---|
| The change is wrong | Put the source right. What the next read no longer needs is dropped from the hold. When the rest is back within the normal range the hold ends by itself (`cleared`); when nothing is left the decision is `withdrawn` |
| The change is right | `syncd approve "publication <name>" --decision <id>`. The changes are planned again from the current state, and every other guard still judges them: a deletion threshold they exceed holds them |
| The change is wrong, and that should be on record | `syncd reject "publication <name>" --decision <id> --reason "..."`. The changes stay held, that id can no longer be approved, and nothing of it is released by itself. `--withdraw` takes a rejection back, and the record keeps both |

- **An approval is for what you looked at.** The id changes when the held changes, their values or
  the publication's configuration do, and an older id is refused. A plain `syncd approve
  "publication <name>"` does not release unusual changes, and says so.
- **The console** says on the engine's page that changes wait for a decision, and offers no button
  for them.
- **Changes to protected accounts** need two different approvers, and never clear by themselves.
  Each approver calls with a client certificate of their own, listed under
  [`api.access.approvers`](configuration.md#approvers); in strict
  [control API access](operator-guide.md#control-api-access) it also needs the `operate` tier.
  List certificates one person holds, never the console's or the command line's. The control
  socket does not count, so an engine without that list cannot release such a decision. The first
  approval releases nothing, and lapses after `approval_expires_after`. Name your certificate
  with `--api-cert` and `--api-key`.
- **Protected accounts and the other guards.** With `hold: [protected]`, a change to a protected
  account that a threshold, the window or a canary held is held again, for its own decision, when
  that hold is released.
- **If an approved change turns out wrong**, `syncd status` keeps the last decision with what to
  do, in order. Every export its release wrote begins `decision <id>` in the entity's history
  (`syncd lineage`), and the change listed before it holds the earlier values. syncd keeps no copy
  of what it does not manage: before approving many deletes, take the target's own backup.
- **Changing the mode does not release anything.** With `mode: observe` or `off`, without the
  section, or with the publication in report mode, what is held stays held for its decision.

The commands need an engine of 0.11.0 or later, and refuse an older one before they send
anything.

!!! warning "Before going back to 0.10.2 or earlier"
    Those releases do not open a store that holds an `unusual` change. Approve or wait out every
    decision first, until `syncd held <publication> --reason unusual` lists nothing.

## Change windows

```yaml
publications:
  - name: people_to_ad
    change_window:
      timezone: Europe/London          # an IANA name; UTC by default
      allow:                           # when changes may be applied
        - "Mon-Fri 18:00-06:00"        # overnight, past midnight
        - "Sat"                        # the whole day
        - "Sun 00:00-12:00"
      immediate: [disable, password]   # applied at once anyway (the default)
      max_delay: 7d                    # held longer than this: applied anyway
      on_overdue: apply                # or hold, for an approval
```

| Key | Default | What |
|---|---|---|
| `timezone` | `UTC` | The zone of the times in `allow`, as an IANA name (`Europe/London`, `America/New_York`) |
| `allow` | none (always open) | When changes may be applied. Each entry is days, a time range, or both |
| `immediate` | `[disable, password]` | Kinds of change applied at once even outside the window: `add`, `modify`, `move`, `delete`, `disable`, `strip_groups`, `password` |
| `max_delay` | none | A change held longer than this is overdue. A span: `7d`, `12h`, `1d12h` |
| `on_overdue` | `apply` | `apply` applies an overdue change, window or not. `hold` keeps it for an approval. `hold` needs `max_delay` |

Writing `allow` entries:

| Entry | Means |
|---|---|
| `"Sat"`, `"Saturday"` | The whole day. Days are English names or their first three letters, in any case |
| `"Mon-Fri 18:00-06:00"` | Each of those days from 18:00, on past midnight to 06:00 the next morning (so Friday night runs into Saturday) |
| `"Fri-Mon 20:00-23:00"` | A range of days may wrap the week |
| `"Mon,Wed,Fri 09:00-17:00"` | A list of days, with no spaces |
| `"22:00-04:00"` | A time range alone means every day |
| `"Sun 00:00-24:00"` | `24:00` ends a day. Times are `HH:MM` or `HH:MM:SS` |

The window follows the zone across clock changes. A start the clocks skip opens when they have
moved on; a start that happens twice opens the first time. Validation names the entry at fault.

What happens outside the window:

- Every planned change of the publication is held as `window`, unless all its kinds are in
  `immediate`. A change that touches nothing in the target is never held.
- **`disable` is immediate by default, so a leaver is locked on time.** Take it off the list
  only if a late lock is acceptable.
- **Passwords are never held**, whatever `immediate` says. Captured passwords are delivered as
  they come. An initial password rides with its add: a held add holds its password too, and gets
  a fresh one when it is planned again. From 0.5.0 an initial password an LDAP or Active Directory
  target refuses is tried again, three attempts in all, and then the entry is held in the
  dead-letter queue (see [Troubleshooting](troubleshooting.md#passwords)). See
  [Password synchronisation](password-sync.md).
- When the window opens, the held entities are planned again and applied as one pass, through
  the thresholds and the canary.
- A change held longer than `max_delay` is applied anyway (`on_overdue: apply`) or becomes
  `overdue` and waits for an approval (`on_overdue: hold`). Since 0.5.5 only the overdue changes
  go through the closed window, each judged against `max_delay` on its own; 0.5.4's overdue
  release let through every change the window held.

The console's publication form has the window under **Change safety**, with the other settings
on this page.

## Modification and add thresholds

```yaml
    deletion_threshold:     { percent: 5,  count: 50 }
    modification_threshold: { percent: 20, count: 500 }   # modifies, moves, strips
    add_threshold:          { percent: 50, count: 1000 }
```

They have the same shape as the deletion threshold: `percent` of the publication's exported
entries, `count`, or both. More than either crosses the threshold. At least one must be set, and
`percent` is between 0 and 100. Since 0.5.1 validation holds `deletion_threshold` to the same
rule, on a publication and on a source connector alike: an empty one (`{}`), which nothing could
ever cross, or a `percent` outside 0 to 100 is refused. 0.5.0 accepted both, so check a
configuration with `syncd validate` and the new binary before the upgrade.

- A **reconciliation** judges its whole pass at once. Over a threshold, that class of change is
  held (`modifications` or `additions`) until `syncd approve`, or until a later pass stays under
  the threshold, which applies them.
- A **stream of changes** is judged batch by batch, counting what is held already and what went
  through since the sources were last quiet. So a mass change that arrives in small pieces is
  caught too.
- **Across a restart** (from 0.9.3). That count used to start again at each start, so a mass
  change streamed across a restart (an upgrade, a crash, a configuration reload) was judged in
  two halves, each of which could stay under the threshold. Each commit that counts a delete, a
  modification or an add into a publication's thresholds now stores the counts, and the next
  start carries on with them if they changed less than an hour before, logging `thresholds:
  carrying on with the last run's window` with each publication's counts. Not carried on: a
  window older than an hour (what comes after a long stop is a new change), up to 0.10.2 one
  after an HA takeover, and an approval ([Approving](#approving)). `syncd run --once` starts its own count: its run is its
  own change. The first start of 0.9.3 finds no stored count and counts from zero.
- **Across an HA takeover** (from 0.11.0). The engine that takes over carries on with the other
  engine's counts, from the snapshot it was sent, by the same hour; the two hosts' clocks are not
  compared. Up to 0.10.2 they were dropped, so 60 leavers before a takeover and 50 after it passed
  a limit of 100. When the counts are not known, whatever a threshold judges for the publication
  is held until `syncd approve "publication <name>"` or until the sources go quiet, and the log
  says `the thresholds' window is not known`. That happens after a takeover from an engine older
  than 0.9.3, and for a view with a Debezium source until its
  [recovery is approved](operator-guide.md#failover). Upgrade the passive engine of a pair first,
  then stop the active one.
- **A registry's answers count with their load** (from 0.9.1). A registry's answers
  ([master user record](master-user-record.md)) arrive after the sources went quiet. In 0.9.0
  every commit of answers is a change of its own, judged alone. From 0.9.1 the count is kept
  open while records with no answer for their current values are being asked about (a request
  for one is out, staged records are still looked through, or one is due and requests were
  handed out in the last ten seconds): the adds, modifications and deletes the answers bring
  count as one change, ten minutes at most from when the sources went quiet or from an
  approval. A load whose every commit of answers stayed under a threshold in 0.9.0 may now
  cross it, and wait for `syncd approve`. A registry that is down keeps nothing open: a call
  that failed and waits for its retry, a resolver that takes no request, a person the registry
  does not know, and a known answer asked for again (`refresh_after`) do not count.
- **Entities that merge are deletes** (from 0.9.1). When two entities of one person
  become one as the registry's answers arrive, the one left empty is deleted: many at once
  cross `deletion_threshold` and wait for approval. The
  [rehearsal](master-user-record.md#the-rehearsal-for-sources-already-loaded) counts them
  beside each threshold beforehand.
- Deletes still go through `deletion_threshold`. Its holds now also show among the held changes
  as `deletions` when a reconciliation finds them.
- **Leavers count as deletes** (since 0.5.5). A leaver's entry disabled or moved aside
  (`disable`, `move_to`, `disable_and_move_to`, and the stages of a staged policy that disable or
  move) counts under `deletion_threshold`, not `modification_threshold`: a mass disable from a
  bad read is the same mistake as a mass delete. 0.5.4 counted them as modifications. Up to
  0.10.2 only the batch counted them so: a mass disable spread over several batches was judged a
  batch at a time. From 0.11.0 the count between two quiet moments has them too, each entry once
  whatever its later stages.
- **Each publication on its own** (since 0.5.5). A batch that crosses one publication's deletion
  threshold holds that publication's deprovisions only; the batch's changes to other
  publications go through. 0.5.4 held the whole batch.
- **A pass with no deletes clears the hold** (since 0.5.5). A reconciliation of a held publication
  that finds nothing to delete clears its deletion hold, and drops an approval given for it.
- Writes to computed group entries are not counted and not held.
- **A rebuild holds every delete** (from 0.9.3). After `syncd correlation rebuild`, each
  publication of the view holds its deletes until they are approved or a reconciliation finds
  none to make (see [Approving](#approving)): an entry is deleted only for an entity the old
  join rules made and the new ones do not, or for a record still waiting for the registry,
  and the second is not what the rebuild was for.

### Every full read has a guard

From 0.11.0 a source connector without a `deletion_threshold` is judged as if it set
`deletion_threshold: { percent: 50 }`. When one full read finds more than half of an object's
records gone, nothing is deleted: the deletes are held as `source <connector>/<object>`, `syncd
status` shows them, and `syncd approve "source <connector>/<object>"` lets them through once. Up
to 0.10.2 such a connector deleted whatever a full read did not find, so a file cut short or a
view that returned a fraction of its rows could empty a directory.

- A threshold the connector sets is used instead of the guard.
- A source that does lose most of its records in the ordinary course (a list emptied and filled
  again) needs `deletion_threshold: { percent: 100 }` on its connector, best set before the
  upgrade.
- The guard also judges the full read of a stream that starts over, and a truncated table.
- A read that stops part way deletes nothing, whatever the threshold.

### Deletes held on a streaming source

A stream (syncrepl, a change log, DirSync, a database stream) reads in full only when it starts
without a position. While the deletes of such a read are held, its later changes still flow.

**From 0.10.2** its position is not stored meanwhile: a restart during the hold reads the source
in full again and judges the deletes again. `syncd approve "source <connector>/<object>"` restarts
the stream, which reads in full and applies what that read finds gone; a PostgreSQL stream reads
its table again without a restart. **Up to 0.10.1** the hold vanished at the next restart while the
records stayed in the targets, and an approval applied nothing, except on a PostgreSQL stream.

**Deletes that 0.10.0 or 0.10.1 lost.** Those two could also forget deletes a stream had sent and a
publication's own `deletion_threshold` had stopped: the entries stay in the target and nothing
lists them. Once you run 0.11.0 or later, `syncd reconcile` finds them and holds them for your
approval.

### Deletes put right, and tables emptied

**A mass delete put right at the source** (since 0.5.5). When a source came back empty and its
deletes were held, fix the source: the next full read, or the next reconciliation of the held
publication, clears the hold. Records restored at the source come back as new entities, and each
takes over the entry its gone entity left at its DN (see
[Staged leaver policy](#staged-leaver-policy)): the entry is updated, not added again, and the
gone entity's record is never deleted over it. In 0.5.4, approving the hold after such a restore
could delete the live entry the new entity had taken.

**A source taken out of a view** (since 0.5.1). At the full sync that follows the publish,
the view's entities lose their records of that source and are computed again without them; an
entity left with no projecting source is deleted. Both go through the deletion thresholds like
any other delete. 0.5.0 left those records on the entities.

**A truncated PostgreSQL table** (new in 0.5.0). A `TRUNCATE` of a table a PostgreSQL stream
follows is read as a full read that finds every row gone (rows the same transaction put back
excepted), so its entities are deleted in the targets, subject to the deletion thresholds; 0.4.1
ignored a `TRUNCATE`. An emptied table is held for approval as `source <connector>/<object>`: from
0.11.0 always, unless the connector turns [the guard](#every-full-read-has-a-guard) off, and up to
0.10.2 only when the source connector sets a `deletion_threshold`. The stream has no next full read to clear the
hold, so `syncd approve "source <connector>/<object>"` reads the table in full at once and applies
what it finds gone; after repairing the table, the same command finds nothing gone and clears the
hold. The PostgreSQL publication must publish truncates (`truncate` in its `publish` list,
PostgreSQL's default): the engine warns at start when one made by hand leaves it out.

**Truncates in other sources** (since 0.5.1):

- **MySQL and MariaDB.** A `TRUNCATE`, `DROP TABLE` or `RENAME TABLE` (or `ALTER TABLE ...
  RENAME`) of a table a stream follows makes the stream read the object in full, so rows no
  longer there are deleted, subject to the deletion thresholds. A dropped table fails the read,
  and the stream with it, until the table is back. 0.5.0 did not notice these statements.
- **Debezium.** A truncate event deletes every row staged from the table, as a full read that
  finds nothing would, under the source connector's `deletion_threshold` (or, from 0.11.0, the
  default guard). 0.5.0 logged it and
  left the rows for a full read, which a Debezium object never makes. **Known limitation:** a
  Debezium truncate held by the threshold cannot be released with `syncd approve`, because the
  object never reads in full; its deletes wait for the next truncate. From 0.11.0 the default guard
  holds such a truncate on every Debezium connector: set `deletion_threshold: { percent: 100 }` on
  one whose truncates should go through.

## Exports wait for a new source's first read { #exports-wait }

From 0.12.0. When a configuration adds a source to a view, or an engine starts for the first
time, **nothing is written to any target until every source the views use has been read in full
once**. `syncd status` says so, and names the source:

```text
health: catching up
  exports wait for the first full read of hr/person; every publication is reconciled once it ends
```

Without that source, what the views compute would clear the attributes it is to give and delete
the entries only it keeps in a publication. Up to 0.11.0 the engine did just that when a new
source could not be read: it went on without it.

**What waits.** Every export to every target, also for people the new source has nothing to do
with, leavers and time-limited access that runs out included. The other sources are read and
stored meanwhile, and all of it follows once the read has ended, through the guards on this page.
`syncd reconcile`, `push`, `retry`, `check-drift`, `adopt`, a group's review and approvals of held
changes are refused with the same message. Joins decided by hand are carried out, and exported
afterwards.

**What still goes out at once:**

- a termination, whole, as at any other time;
- what a grant gave, when the grant is revoked or ended by a command: its group membership, its
  values, and the entry itself when only the grant kept it;
- what a person had only through a [relationship](relationships.md) that is ended;
- password changes.

Nothing else of the person is written with these. Computed groups and entries that name the person
follow after the read. When that cannot wait, terminate the person.

**When it does not end**, the source is failing, or its read brings nothing:

1. Find the source in `syncd status` and look at its last error: a missing file, a refused
   credential, a database that does not answer. A read that fails does not count, and nor does one
   that ends without a record.
2. If the source is rightly empty, say so where its type allows it: `allow_empty: true` for a CSV
   file with only its header, or for a `dsml` inbox.
3. If exports cannot wait for it, publish the previous configuration, or this one without the new
   source. Nothing has been written with the new one yet. Do not go back to 0.11.0 meanwhile: it
   would go on without the source.

Two kinds of source end their first read in their own way. A **`dsml` inbox** has been read once
no readable file is left in it and it holds an entry. Two engines that read each other's files
wait for each other at their first start: set `allow_empty: true` on one side until its first file
has come. A **Debezium** object has been read with the last row of Debezium's snapshot, or with
the first change after it. An incremental snapshot marks no row as its last: once it is through,
change a row of the table.

**Before you upgrade to 0.12.0**, look for a source the running engine has never read in full: it
would stop all exports. In `syncd status` it is `FAILED` or `RETRYING` with `last=never`, or a CSV
source with the warning `the file has no rows`. Repair it, set `allow_empty`, or take it out of
the configuration first.

A source that has been read in full before does not hold exports like this: after a start they
wait for its read for 30 minutes at most, and not once it fails. No alert is raised for the wait
itself; `SyncdSourceDown` fires when the source fails.

## Canary publishing

```yaml
    canary:
      count: 25                        # or percent: 1 (how many entities go first)
      soak: 15m                        # how long they are watched
      on: { percent: 5, count: 100 }   # only for a pass that changes more than this
```

When a pass changes more entities than `on` (every pass without `on`), the thresholds are checked
first. Then the first `count` (or `percent` of the exported entries; at least one) of the
remaining changes, in entity id order, are applied, and the rest are held as `canary`. Changes
arriving during the soak wait with the rest.

At the end of `soak` the engine checks the entries that went first: none may be in the
dead-letter queue and, when the publication has `drift`, none may have drifted when read back.

- **Clean:** the rest is planned again and applied.
- **Not clean:** the rest becomes `canary_failed` with a summary of what failed.
  `syncd_canary_failed` reads 1 and `SyncdCanaryFailed` fires. Check `syncd dlq` and the entries
  in the target, then fix the source or approve.

A canary only runs while the change window is open. Outside it, the window holds the whole pass
and the canary runs at the opening. Since 0.5.5 a canary whose timer a stopped run had taken is
armed again at the next start; it held every change of its publication until an approval.

## Report mode

```yaml
    mode: report        # apply by default
```

The publication is planned on every pass exactly as in apply mode, but nothing is written. Each
plan is recorded as a would-do (reason `report`), replacing the entity's earlier one, and nothing
is recorded as exported.

- The engine still reads the target, for adoption and drift checks, but a guard refuses every
  write for the publication, and drift checks write no reverts.
- Captured passwords are not delivered to it (they are dropped and counted). Initial passwords
  are not generated.
- `syncd status` prints the would-do counts, `syncd held` lists them, the console shows a
  **Report** badge and the list, and `syncd_shadow_planned{publication,kind}` counts them.
- **Switching to `mode: apply`** makes the next reconciliation apply everything for real.
  Switching back to `report` stops writes at once and leaves the existing entries alone.
- An approval does not release would-dos.

Use it to try a new publication against a production directory, or to watch what a changed rule
would do for a week before it writes.

## How the guards combine

For each batch or pass the engine applies report mode first, then the thresholds, then the
canary, and the change window last: what the thresholds let through may still wait for the
window. Since 0.5.5 the reverts a drift check writes go through the same guards; 0.5.4 wrote them
at once.

Writes to computed group entries are never held by a window or counted by a threshold; the
entries of the people in them are. Since 0.5.5 a member joins or leaves a group when its own
change is written (at once when it has nothing of its own to write): a held delete, a change
waiting for a window or a canary, a failed export or a quarantined entity no longer moves it in
or out of groups meanwhile.

`syncd simulate`, the console's preview and golden-file tests ([Configuration as
code](config-as-code.md)) leave change safety out: they show what a configuration would do, not
when. From 0.11.0 there is one exception: a simulation holds the deletes a publication's
`deletion_threshold` would hold, and shows them as `held back` rather than among its deletes. A
simulation counts nothing for a publication in report mode, and from 0.12.0 a note says so:
simulate it with `mode: apply` to see what it would send.

The baselines of [unusual changes](#holding-unusual-changes) are judged beside the thresholds:
what a fixed guard holds is held for that guard, and an approved decision's changes go through the
fixed guards again.

**A push** (`syncd push`, from 0.9.2; see [Commands](operator-guide.md#commands)) writes a
publication's exported entries to its target again, for a target that lost its data. It
reconciles the publication first, so the changes it owes go through the thresholds, the
canary, the change window and approvals as usual. What it then writes again
does not count against the modification or add threshold or a canary, and does not wait for
the change window: it re-asserts what syncd already recorded as exported and decides nothing
new. It leaves out quarantined entities, entities with a change still held or pending, and
leavers: a leaver's disabled or moved-aside entry is not added again. A publication in report
mode is refused. An entry it adds again gets the publication's initial password
(`passwords.initial`), as a new entry does; on Active Directory an account is added disabled
and enabled once it has one.

## Persisted timers

The engine keeps due times in its store and acts at each one, whether it ran throughout or was
restarted in between. A stage falls due at its time by the engine's clock, not after an uptime.
A timer found overdue after a stop fires at the next start, once the initial export is done.
`syncd run --once` fires the timers due before its final reconciliation.

Timers drive effective dates, leaver stages, change window openings and `max_delay`, canary
soaks and group expiry, and from 0.5.0 group reviews and the retries of a refused initial
password. A timer that fires and finds nothing to do (a start date moved later, a
rehire) does nothing, and the next one is armed from what the rules say then.

| Where | What |
|---|---|
| `syncd status` | `timers: N pending, next due in ...` |
| The console's engine page | The same line |
| Prometheus | `syncd_timers_pending`, `syncd_timers_next_due_timestamp_seconds` |

!!! warning "Rolling back to 0.3.0"
    syncd 0.3.0 opens a 0.4.0 store but ignores its timers and knows nothing of held changes:
    staged leaver steps, effective dates, change windows, canaries and group expiry stop. It also
    refuses settings it does not know, so publish a configuration without the 0.4.0 settings
    before rolling back with the store kept. See [Installation](install.md).

Timers and held changes survive the upgrades. syncd 0.4.1 kept the 0.4.0 store format; 0.5.0
migrates the store to format 2 at its first start (each view keeps its own links from records to
entities), and a 0.4.1 engine refuses the migrated store, so a rollback from 0.5.0 to 0.4.1
restores the backup taken before the upgrade (`syncdctl rollback`): timers and held changes go
back to what they were then. 0.5.1 keeps format 2, and a 0.5.0 engine opens a 0.5.1 store. 0.5.2
to 0.7.0 keep it too. 0.7.0 keeps the console's grants in column families of their own, which
0.6.1 opens and leaves alone: after a rollback to 0.6.1 with the store kept, granted access is
no longer enforced, and holds again on 0.7.0. A `dsml` target (0.6.0) keeps the exports waiting for its next file beside
the data, which 0.5.5 ignores: before rolling such an engine back to 0.5.5, run `syncd reconcile`,
which writes them out. See [Installation](install.md).

## Effective dates

A rule can give a value that applies from, or until, an instant:

```yaml
views:
  - name: person
    computed:
      - name: status
        output: 'effective(timestamp(e.startDate) - duration("3d"), "active", "pending")'
publications:
  - name: people_to_ad
    filter: 'effective(timestamp(e.startDate) - duration("3d"), true, false)'
    attributes:
      mail: 'effective_until(e.contractEnd, e.mail, null)'
```

With this, the account appears in the target three days before the start date, at that instant,
whether or not anything else about the person changed. The engine notes the next instant each
entity's rules change their result and arms a timer for it. A full recompute at that instant
gives the same values, so the result depends on the engine's time, not on when it ran. All rules
of one pass share one `now()`.

Since 0.5.1 a computed group's `filter` and a view's join rules follow `effective()` dates on
time too: an entity joins or leaves the group at the instant its filter's answer changes, and a
record whose join rule gives other keys from an instant is correlated again then (an unjoined
record tries to join; a joined one is checked against its entity). 0.5.0 evaluated them again
only when something else about the entity or the record changed.

The functions, their arguments and examples are in [Computed attributes and rules](rules.md).

## Staged leaver policy

`deprovision` written as a mapping of any of these keys is a policy in stages. Each stage is a
time after the entity left the publication's scope or was deleted.

```yaml
publications:
  - name: people_to_ad
    deprovision:
      disable_after: 0d                          # at once
      strip_groups_after: 7d                     # out of every group syncd manages
      strip_unmanaged_groups: true               # and the others (0.5.0; LDAP and AD)
      keep_groups: ["OU=Distribution Lists,DC=corp,DC=example,DC=com"]
      move_to: "OU=Leavers,DC=corp,DC=example,DC=com"
      delete_after: 90d                          # hard delete
```

| Key | What |
|---|---|
| `disable_after` | Disable the account the way the target does it: `userAccountControl` on Active Directory, the profile's lock on LDAP, `active: false` on SCIM, `accountEnabled: false` on Entra ID. Needs a target that can disable (an LDAP target needs a `profile`). Since 0.5.5 counted under the deletion threshold |
| `strip_groups_after` | Take the entry out of the publication's computed groups, and out of the reference attributes of other publications that list it. The entry itself is not changed |
| `move_to` | Move the entry under this fixed container, with the earliest of the disable and the strip, or at once when neither is set. Since 0.5.5 counted under the deletion threshold |
| `delete_after` | Delete the entry. The deletion threshold still applies, and `remove_empty_containers` as for any delete |
| `strip_unmanaged_groups` | New in 0.5.0. With the strip, also take the entry out of the groups in the target that syncd does not manage (made by hand or by another tool): every group of the entry's naming context that lists it as `member` or `uniqueMember`, except `keep_groups` and the computed groups of the publications to the same target. Needs `strip_groups_after`. LDAP and Active Directory targets. Off by default |
| `keep_groups` | New in 0.5.0. Groups `strip_unmanaged_groups` never touches: a group's DN, or a container whose groups are all kept |

- Spans are `0d`, `7d`, `90d`, `12h`, `30m`, `45s` or combinations such as `1d12h` (whole
  units, largest first). At least one stage is needed, and `disable_after` and
  `strip_groups_after` must not come after `delete_after`.
- The older forms (`delete`, `disown`, `disable`, `{ move_to }`, `{ disable_and_move_to }`) are
  unchanged.
- **The clocks are in the store, never in the target.** The engine records when the entity
  left, with its exported entry, and each stage falls due at that time plus its span, whether
  the engine ran throughout or was restarted. A stage found overdue after a stop is applied at
  the next plan. Each stage is applied once.
- A stage whose write fails goes to the dead-letter queue and is retried like any other export.
- With a change window, `disable` is immediate by default, but a strip, a move and a delete wait
  for the window unless listed in `immediate`.
- **A rehire** (the entity comes back into scope) moves the entry back, updates and enables it,
  puts it back in its groups and clears the clocks. Leaving again starts new clocks.
- **A removal waits while the registry is asked** (from 0.9.1; for a view whose
  records get an identifier from a [registry](master-user-record.md#adding-a-registry-to-sources-already-loaded)).
  An entity that leaves the publication's `filter` keeps its entry, and no clock starts, while
  the registry is asked about one of its records: one with no answer for its current values
  (also while the registry is down), or one of a source whose staged records are still looked
  through. The log says how many a pass left (`removals held back: their entities wait for the
  registry`); they are not among the held changes, and `syncd status` does not show them. When
  the answer comes the entity is planned again, and deprovisioned then if it is still out of
  the filter. So **a leaver the filter takes out keeps the entry for as long as one of their
  records waits for the registry**. A deleted entity (its records gone), an emergency
  termination and an entry already leaving by a staged policy are not held: they go on by
  their clocks. In 0.9.0 the removal is planned at once, which deprovisions entries whose
  entities only lack an identifier the registry has not given yet.
- **An entry recreated under a new entity** (new in 0.5.0): an entity added at the DN of a leaver's
  disabled entry takes the entry over and enables it, and the log says `a leaver's disabled entry
  is taken over by the entity added at its DN, and enabled`. 0.4.1 converged onto the entry and
  left it disabled. Since 0.5.5 this goes for the entry of any gone entity, not only a leaver's
  (a record re-keyed, or restored at the source after a held mass delete): the new entity's plan
  is made against the entry, and the gone entity's record goes without deleting it. A leaver
  moved aside (`move_to`) is not taken over.
- **A leaver's entry missing from the target** (from 0.9.2): a write that meets an entry the
  target lost adds it again, but not a leaver's, which someone may have deleted by hand (`a
  leaver's entry is not in the target; it is not added again`); `syncd push` leaves leavers out
  too.
- **Groups syncd does not manage** keep the leaver unless `strip_unmanaged_groups` is set. A
  group that cannot lose its last member (a `groupOfNames` must have one) is left as it is, with a
  warning.

| Where | What |
|---|---|
| `syncd status` | `leavers: N to disable, N to strip of groups, N to move, N to delete` under the publication. A leaver waiting for several stages counts in each |
| The console | A **Leavers** column on the engine page. The publication form offers **is deprovisioned in stages** with the four fields |
| Prometheus | `syncd_deprovision_pending{publication,stage}`, with `stage` one of `disable`, `strip_groups`, `move`, `delete` |
| Reports | The leaver counts are columns of the reconciliation report |

**Limitations.** Stripping groups syncd does not manage was tested on OpenLDAP only. A leaver's
entry that was moved aside is not taken over by a new entity at its old DN.

## Unique `sAMAccountName`

New in 0.5.0. Active Directory refuses a second entry with a `sAMAccountName` already taken, and
before 0.5.0 the second person's export went to the dead-letter queue. With `on_conflict: unique`
the second holder gets a counter from 2, in place of the name's last characters when both do not
fit in `max_length`:

```yaml
publications:
  - name: people_to_ad
    sam_account_name: { from: e.uid, max_length: 20, on_conflict: unique }
```

- The name is kept in the engine's store as an attribute of the entity and claimed among the
  publications of the same target that use the option. A name stays while `from` gives the same
  value, and stays taken while its entry is in the directory, after the entity is gone too (a
  disabled leaver keeps their name).
- Names already written are claimed by their entries first, so turning the option on renames
  nobody.
- `max_length` must be at least 2. Without the option (`on_conflict: fail`, the default) a
  duplicate still dead-letters.
- **Limitation:** uniqueness is among the names syncd claims; the directory is not searched for
  them, so a name taken by an account made outside syncd is not known to it, and the directory
  refuses the write as before.

## Group lifecycle

Computed groups have publication-wide defaults under `group_policy`, and every setting can be
overridden on a group.

```yaml
publications:
  - name: people_to_ad
    deprovision: { disable_after: 0d, delete_after: 90d }
    group_policy:
      manual_members: revert        # revert | keep | report
      owner_attribute: owner
      expires_after: 180d           # from the creation or the last review
      on_expiry: report             # report | empty | delete
      review_every: 90d
      reviewers: [it-ops@example.gov]   # told when a review falls due (0.5.0)
    groups:
      - name: engineering
        filter: e.department == "Engineering"
        dn: cn=engineering,ou=Groups,dc=example,dc=gov
        manual_members: keep
        owner: cn=it-ops,ou=Groups,dc=example,dc=gov
      - name: project-x
        filter: e.project == "X"
        dn: cn=project-x,ou=Groups,dc=example,dc=gov
        owner_from: 'size(group.members) > 50 ? "cn=it-ops,ou=Groups,dc=example,dc=gov" : "cn=team-leads,ou=Groups,dc=example,dc=gov"'
        expires: 2027-01-01
        on_expiry: empty
```

| Key | Default | What |
|---|---|---|
| `manual_members` | `revert` | A member in the target that the filter does not produce: `revert` removes it, `keep` leaves it and keeps it through full writes, `report` leaves it and counts it as drift |
| `owner` | none | The owner, a fixed DN, written with the members |
| `owner_from` | none | The owner as an expression over `group` (`group.name`, `group.dn`, `group.members`), instead of `owner` |
| `owner_attribute` | `owner` | Where the owner is written. Not the member attribute |
| `expires` | none | A date (`2027-01-01`, the start of that day in UTC) or an RFC 3339 timestamp |
| `expires_after` | none | A span from the group's creation by the engine, or from its last review. Not with `expires` |
| `on_expiry` | `report` | `report`, `empty` or `delete` |
| `review_every` | none | A review is due this long after the creation or the last review |
| `reviewers` | none | New in 0.5.0. Mail addresses the console writes to when the group's review falls due. Needs `review_every` |
| `placeholder_member` | none | New in 0.5.0. A fixed DN written to the group while it has no other member and its entry is kept (`on_expiry: empty`, or `when_empty: keep`), for object classes that must have a member (`groupOfNames`, `groupOfUniqueNames`). Taken out again with the first real member. LDAP and Active Directory targets. From 0.7.0 `group_policy`'s also serves groups the console grants members of (below) |

### Manual members and owners

The drift check now reads the group entries back too. A leaver being stripped of its groups is
never taken for a manual member. Kept members survive a full write of the group. A kept member
removed by hand is forgotten at the next check, and changing `keep` or `report` back to `revert`
removes the recorded members at the next check. Members missing from the target and a changed
owner follow the publication's `drift.default`. Since 0.5.5 the check compares member DNs
unescaped (`\,` and `\2C` alike, a multi-valued RDN's values in any order), so a member the
directory spells in hex is no longer taken for a manual member and removed; manual members
already recorded are re-keyed at the first start. It also skips a group with changes not yet
written.

An `owner_from` that depends on the members is evaluated again as members change. It cannot read
lookup tables or other entities. One that gives nothing, or fails, writes no owner and is logged.

### Expiry

At expiry the policy applies once:

- **`report`**: nothing changes in the target. The group shows as a held change with the reason
  `expired`, which needs no approval and which `syncd approve` does not clear. A review does.
- **`empty`**: every member is removed and the entry is kept, whatever `when_empty` says.
  Members joining meanwhile are not written. This suits object classes that allow an empty group,
  such as Active Directory's `group`. A `groupOfNames` or `groupOfUniqueNames` must have a member:
  with `placeholder_member` it holds that DN while emptied; without one the directory refuses the
  write and the group dead-letters. From 0.5.0 that combination (or `when_empty: keep` on such a
  group without a placeholder) is warned about at validation and at engine start; it will be an
  error in a later release.
- **`delete`**: the entry is deleted, subject to the deletion threshold, and not added again
  while the group stays expired. Validation refuses it unless the publication's `deprovision`
  deletes (`delete`, or a staged policy with `delete_after`).

### Review

```bash
syncd group review people_to_ad project-x
```

A review restarts the expiry and review clocks, clears the expired state and brings an expired
group back (members restored, or the entry added again). In the console, operators use the
**Review** button on the engine page's Groups card. It is recorded in the group's history and
audited as `group.reviewed`; API tokens need `runs:run`.

**A due review reaches a person** (new in 0.5.0). When `review_every` falls due, a timer fires
and:

- the engine logs
  `computed group review is due: review it (syncd group review <publication> <group>)`, and again
  at a start while it stays due;
- the console raises the webhook event `group.review-due` (whether or not anyone is named), and
  mails the group's `reviewers` (or the publication's `group_policy.reviewers`) once each time the
  review falls due. The mail needs the console's mail settings, and the addresses must be inside
  `CONSOLE_REPORTS_RECIPIENT_DOMAINS`: one outside is left out and named in the console's log;
- `SyncdGroupReviewsDue` fires once a review has been due for a day.

Nothing changes in the target when a review falls due.

| Where | What |
|---|---|
| `syncd status` | `groups: N (N with manual members, N expired, N reviews due)` and a line per group with its owner, expiry and review |
| The console | The engine page's **Groups** card, and the publication form's **Group policy** section and per-group **Lifecycle** fields |
| Prometheus | `syncd_groups`, `syncd_groups_manual_members`, `syncd_groups_expired`, `syncd_groups_review_due` (all by `publication`), and `syncd_held_changes{reason="expired"}` |
| Alerts and webhooks | `SyncdGroupsExpired`, `SyncdGroupReviewsDue` (0.5.0); the webhook events `group.expired` when a publication's expired count rises from 0, and `group.review-due` (0.5.0) |

**Limitations.**

- Reviews are per group: there is no "review every group of the publication".
- An `on_expiry: empty` group whose object class needs a member (`groupOfNames`) and that has no
  `placeholder_member` is refused by the directory and dead-letters. Set `placeholder_member`, use
  `delete`, or an object class that allows an empty group.
- `placeholder_member` has no console form field: write it in the configuration.

### Groups the console grants members of

From 0.7.0 the console's [governance](governance.md) layer can grant memberships of groups a
publication does not compute (`grants.memberships`; see
[Grants](configuration.md#grants-grants)). Such a group is not computed, so the lifecycle
above does not apply to it, but the same rule of LDAP holds: a `groupOfNames` or
`groupOfUniqueNames` group must keep a member. When the grant of its last member ends, the
engine writes the publication's `group_policy.placeholder_member` in that member's place, in
one modify, and takes the placeholder out again, in the same modify, when a member is granted.
Without a placeholder the directory refuses the removal and the grant fails, its error saying
how to set one: set `group_policy.placeholder_member` on a publication whose granted groups
can empty. A `memberUid` group takes no placeholder. On such a publication the placeholder is
checked as a fixed DN even when the publication computes no groups.

## Worked examples

### A production Active Directory publication

Changes go overnight and at weekends. A leaver is locked at once, whatever the time. A rule
mistake that touches a fifth of the directory waits for a person, and any large change goes to
25 people first.

```yaml
publications:
  - name: people_to_ad
    # ... view, target, dn, attributes ...
    deletion_threshold:     { percent: 2,  count: 50 }
    modification_threshold: { percent: 20, count: 2000 }
    add_threshold:          { count: 500 }
    canary: { count: 25, soak: 30m, on: { count: 200 } }
    change_window:
      timezone: America/New_York
      allow: ["Mon-Fri 19:00-06:00", "Sat", "Sun"]
      max_delay: 3d
      on_overdue: hold
    deprovision:
      disable_after: 0d
      strip_groups_after: 14d
      move_to: "OU=Leavers,DC=corp,DC=example,DC=com"
      delete_after: 90d
```

At 10:00 on a Tuesday, HR moves a department of 40 people. The modifies are held as `window`; the
leaver disabled in the same batch is not. At 19:00 the window opens and the 40 entities are planned
again from their current state. The pass is under the thresholds and under the canary's `on`, so
it is applied at once. Had a broken join touched 3,000 people, the pass would have been held as
`modifications`, `SyncdChangesNeedApproval` would fire, and nothing would be written until
`syncd approve`.

### Trying a new publication in report mode

```yaml
  - name: people_to_scim
    mode: report
```

Publish it, let it run for a few days, then check what it would do:

```bash
syncd status                                   # report mode: 1200 adds, 0 modifies, ...
syncd held people_to_scim --kind delete        # would it delete anything?
syncd report --publication people_to_scim --format csv --out would-do.csv
```

When the would-dos look right, publish the configuration with `mode: apply`. The next
reconciliation applies them all, through any thresholds and canary the publication has.

### A joiner three days early, a contractor until their end date

```yaml
  - name: people_to_ad
    filter: 'effective(timestamp(e.startDate) - duration("3d"), true, false)'
    attributes:
      description: 'effective_until(e.contractEnd, "Contractor", "Contract ended")'
```

Each person appears in Active Directory three days before their start date, at that instant, and
their description changes at their contract end, without a change in the source and across
restarts. A person who leaves scope then goes through the staged leaver policy.

### A time-boxed project group

```yaml
    groups:
      - name: project-apollo
        filter: e.project == "Apollo"
        dn: cn=project-apollo,ou=Groups,dc=example,dc=gov
        object_classes: [group]
        owner: cn=apollo-leads,ou=Groups,dc=example,dc=gov
        expires_after: 90d
        on_expiry: empty
```

Ninety days after syncd created it, the group is emptied and `SyncdGroupsExpired` fires. If the
project carries on, `syncd group review people_to_ad project-apollo` puts the members back and
starts another ninety days.

## Known limitations

- **Held changes** are kept in the store from 0.5.0 but still counted in memory per
  publication, and passes over a publication with very many of them are slower.
- **A registry's answers** (0.9.1): a load whose answers take longer than ten
  minutes is judged in windows of ten minutes, and an approval covers the rest of its window
  only; removals held back while the registry is asked are in the log, not in `syncd status`
  or `syncd held`; and only the removal waits, not a DN, an attribute or a computed group's
  filter that reads the identifier.
- **Thresholds across a restart** (0.9.3): the count is carried on for an hour after its last
  change, over an HA takeover from 0.11.0 only, and an approval is not carried on at all.
- **Unusual changes** (0.11.0): a decision is approved on the command line, not in the console;
  groups cannot be protected; and up to 256 attributes of a source are followed.
- **A new source** (0.12.0) that cannot be read stops every export, not only those of its view.
- **A push** goes round the modification and add thresholds, canaries and the change window
  for what it writes again, by design: it is an operator's command, taken when the target
  needs it.
- **Long operations:** source changes still wait during the end-of-pass checks of thresholds and
  canaries, the release of held changes, `syncd approve`'s reconciliation, a full read's deletes,
  drift checks, dead-letter retries and write-back, and up to 0.11.0 during the first export
  after an initial load.
- **A canary's drift check** follows the publication's drift policy, reverts included. There is
  no stricter "flag only" check for canaries.
- **Leavers:** a leaver moved aside is not taken over by a new entity at its old DN;
  `strip_unmanaged_groups` was tested on OpenLDAP only.
- **Groups:** reviews are per group; an `on_expiry: empty` group whose object class needs a member
  still dead-letters without `placeholder_member`; `placeholder_member` has no console form field.
- **`sAMAccountName`:** `on_conflict: unique` is uniqueness among the names syncd claims, not
  checked in the directory.
- **Initial passwords:** the number of attempts (three) and the delay between them are fixed.
- **Truncates in Debezium sources:** a truncate held by the deletion threshold cannot be released
  by approving it; its deletes wait for the next truncate.
- **Rollback:** syncd 0.3.0 ignores the timers and held changes that 0.4.0 keeps, and refuses the
  0.4.0 settings (see the warning under [Persisted timers](#persisted-timers)); 0.4.1 refuses the
  store 0.5.0 migrates, so a rollback from 0.5.0 restores the backup taken before the upgrade.
  0.10.2 and earlier refuse a store that holds an `unusual` change.
