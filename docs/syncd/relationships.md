# Relationships

This page describes relationships as they are in 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the
latest release published), which brought them, and in 0.12.0 (commit `aab2c74`, not yet tagged or
published at the time of writing, 26 December 2026).

A person can be several things to an organisation at once: a contractor who is also a reservist,
an employee who is also a student. Each of these is a **relationship** (an affiliation): it has
its own dates, its own source of truth and, often, its own account. When one ends, the person's
other relationships, and the access they justify, stay.

syncd keeps each relationship as an entity of one **relationship view**. The rules of the people's
view read the relationships that are active now with `relationships(e)`. Nothing changes for a
configuration that has no such view.

| Part | License |
|---|---|
| The relationship view, `relationships(e)` and `justified_by` in the engine's configuration | Core |
| The **Relationships** card on a person's page in the console, and ending a relationship there | The Governance pack (see [Licensing](licensing.md)), reading included |

An engine or a console of 0.10.2 or earlier does not know them: the older engine refuses a
configuration that has the settings below.

## Configuring them

```yaml
views:
  - name: people
    sources:
      - connector: hr
        object: person
        project: true
        flows:
          personId: source.person_id
    computed:
      - name: contractAccount
        output: relationships(e).filter(r, r.persona == "contract").map(r, r.account)

  - name: relationships
    references:
      person: { view: people, match: personId }
    relationship:
      person: person            # the reference to the person
      affiliation: affiliation  # the view's attributes that hold each part
      persona: persona
      account: account
      starts: start
      ends: end
      reason: reason
      authority: { contractor: contracts, reserve: reserve }
    sources:
      - connector: contracts
        object: affiliation
        project: true
        duplicates: hold
        join:
          - all:
              - { entity: person, source: source.person_id }
              - { entity: affiliation, source: source.affiliation }
              - { entity: persona, source: source.persona }
              - { entity: account, source: source.account }
              - { entity: start, source: source.start }
        flows:
          person: source.person_id
          affiliation: source.affiliation
          persona: source.persona
          account: source.account
          start: source.start
          end: source.end
          reason: source.reason
      - connector: reserve
        # ... the same, for the reserve system's records
```

`examples/relationships-to-openldap.yaml` in syncd is a whole configuration, with golden cases
before and after a contract ends.

- **One relationship is one entity**, and its ID is the entity's. It stays the same across
  repeated imports, restarts and restores, because the join rules match the same record to the
  same entity.
- **Dates.** `starts` is included and `ends` is excluded: a relationship is active while
  `starts <= now < ends`. Each is a time value or an instant with its offset, such as
  `2026-01-15T12:00:00Z` or `2026-01-15T07:00:00-05:00`. Without `starts` it has always been
  active; without `ends` it is open.
- **Authority.** Each affiliation has one connector whose records alone may assert it. A record of
  another source that asserts it, or one that asserts an affiliation with no authority, waits for
  review and changes nothing.
- **Matching.** The source's join rules decide which record is which relationship. With the start
  date among the join keys, as above, a rehire with a new start is a new relationship with a new
  ID, and a changed end on the same row is a correction. With `duplicates: hold` a second record
  of the same relationship from the same source waits, and the first one's relationship stays as
  it is.

### What waits for review

A record that cannot become a relationship waits, with the reason shown on the console's
Correlation page and in `syncd correlation suggest --view <view>`. A corrected record gets
through by itself.

| Reason | When |
|---|---|
| `require:relationship-person` | The record names no person |
| `require:relationship-authority` | Its source is not the authority for the affiliation it asserts, or no source is |
| `require:relationship-dates` | A date has no offset, is not a date or has several values, or `ends` is not after `starts` |
| `duplicate` | Another record of the same source has the same join keys (`duplicates: hold`) |

### What the configuration check refuses

- More than one view with `relationship:`.
- A `person` that is not one of the view's references to another view, and two parts that name the
  same attribute.
- An empty `authority`, or one that names a connector which is not a source of the view. Each
  connector has one source in the view.
- A source that does not project, does not flow the person and the affiliation, or is the
  authority for no affiliation, and a join rule that does not match on the affiliation: such a
  source's record could join, and change, another source's relationship.

## Access from relationships

`relationships(e)` gives the person's active relationships as a list, ordered by start. Each has
`id`, `source` (the affiliation's authority), `affiliation`, `persona`, `account`, `reason`,
`starts` and `ends`:

```text
relationships(e).map(r, r.affiliation)                                 # affiliations held now
relationships(e).filter(r, r.persona == "military").map(r, r.account)  # the military account
relationships(e).filter(r, r.account == "u_shared").map(r, r.id)       # what justifies u_shared
```

`syncd validate` warns that a rule which uses `r.id` "reads id of view relationships's entities, which
no flow or computed attribute of that view sets; it reads as absent". For `r.id` you can ignore the
warning: the ID is there.

Give each persona a publication of its own, and let each computed group say which relationships
justify its members:

```yaml
views:
  - name: people
    computed:
      - name: contractAccount
        output: relationships(e).filter(r, r.persona == "contract").map(r, r.account)
      - name: contractOnlyBy
        output: relationships(e).filter(r, r.affiliation == "contractor").map(r, r.id)
publications:
  - name: contract
    view: people
    target: directory
    filter: size(e.contractAccount) > 0
    deprovision: disable
    groups:
      - name: contract-only
        filter: "true"
        justified_by: contractOnlyBy   # a member needs at least one value here
```

- **`justified_by`** names an attribute of the publication's view. A member must have at least one
  value in it, whatever the group's `filter` says; without one the membership ends at once. A
  justification whose rule fails justifies nothing under `on_error: skip`, the default: the
  memberships end until it evaluates again. `on_error: quarantine` holds the entity's exports
  instead.
- **One account, several relationships.** While any relationship that binds the account is active,
  the account and its groups stay, and nothing is written when another ends.
- **An administrative account** should need a relationship and an explicit assignment, for example
  `filter: size(e.adminAccount) > 0 && granted("admin")`. It goes when either ends.

## When a relationship ends

- **On time, by the engine's own timer.** The person is evaluated again at the instant `ends`
  passes. No console, no new event from the source and no operator is needed, and the timer
  survives a restart. What only that relationship justified is taken away as each publication's
  `deprovision` says.
- **Late and corrected dates.** An end that arrives after it has passed ends access when it
  arrives. A correction that moves an end into the past ends access at once, and a later one that
  moves it back restores it.
- **A binding is not reused.** Somebody who comes back is a new relationship.
- **While exports wait for a new source** (from 0.12.0, see
  [Exports wait](change-safety.md#exports-wait)), an ended relationship still takes away what it
  alone gave.

An [emergency termination](governance.md#emergency-termination) holds all of a person's accounts,
whatever their relationships say. When it ends, only accounts that are still in scope come back:
one whose relationship ended meanwhile stays disabled, or is removed by its leaver policy.

## Ending one by hand

The source stays the authority for the dates. A person can only end a relationship **earlier**,
for a reason: a contractor leaves before the contract's end, for example, and HR has not caught
up. Nothing starts a relationship by hand or moves its end later, and **there is no undo**: access
comes back only through the source, as a new relationship.

**In the console**, a person's page in governance (**People and assignments**, then the person)
has a **Relationships** card. It groups the person's relationships by affiliation, each with its
persona, dates, state now (active, not started, ended), the account it binds and how the last
inventory found that account, its source, and who ended it early and why. Times are in the
browser's time zone; hovering shows UTC.

1. **End early** on a relationship, for a governance administrator. Choose **Now, when I confirm**
   or **At a time**, then **Preview**.
2. The preview says what ends, which other relationships stay, and for each system and computed
   group whether the person is in it before and after, and what justifies it.
3. Write the **Reason** and confirm. If anything the preview showed has changed since, nothing is
   ended (409): preview it again.

A governance administrator on a [scope](governance.md#delegated-administration) sees account names
only in their scope's systems, and may end a relationship only when every system whose access it
changes is in their scope (403 otherwise, naming none of the others). The end is recorded as
`governance.relationship.ended`, and in the entity's history with who ended it.

A `503` can mean that the end was made although the engine did not answer in time: look at the
person's relationships before you try again. A second try on the old preview is refused if the
first went through.

The engine keeps an end with its store, so a backup, a restore and a takeover keep it, and a
source that sends the record again, or deletes it and sends it anew, does not bring it back.

| Route | Who |
|---|---|
| `GET /api/v1/governance/identities/{gid}/relationships` | governance readers, `governance:read` |
| `POST /api/v1/governance/identities/{gid}/relationships/{rid}/preview` | governance administrators, `governance:write` |
| `POST /api/v1/governance/identities/{gid}/relationships/{rid}/end` | the same; body `{"at", "reason", "revision"}`, `at` an RFC 3339 instant or left out for now |

All three need the Governance pack. An engine that does not support them (before 0.11.0) is
answered 409.

## A view with one affiliation per person

A people's view whose entities each carry one affiliation in their own attributes can give it to
`relationships(e)` without a second view:

```yaml
views:
  - name: people
    affiliation:
      attribute: employeeType   # an entity without it has no relationship
      ends: contractEnd         # optional: starts, ends, persona, account, reason
```

It gives at most one relationship per person, with the ID `affiliation:<name>`, and changes no
entity's ID, key or DN. A relationship view can be added beside it; a person then has both. A date
that cannot be read gives no relationship, as if it had ended, and nothing waits for review: check
the dates before you add `starts` or `ends`.

## Limits

- One relationship view in a configuration, and one authority for each affiliation.
- A directory without a `profile`, and other targets that cannot disable an account, follow the
  leaver policy under an emergency termination instead of disabling. With `profile: openldap` the
  directory must load the ppolicy overlay: where it refuses the disable, the account stays enabled
  until the write succeeds, and the write is listed with the failed ones. Try a termination on a
  test entry first.
- The [Explain](replay.md) page shows relationships at both ends of an interval as today's records
  and rules give them, not as they were recorded.

## Taking them out again

Set the publications that read `relationships(e)` to `mode: report` first: nothing is written, and
the relationships and their history stay. Removing `justified_by` from a group leaves its
membership to the `filter` alone. Removing the relationship view makes every rule that calls
`relationships()` refuse to compile, so replace those rules in the same change. Do not replace
several relationships by one affiliation per person where that would give somebody access that one
of theirs no longer justifies.

An engine of 0.10.2 or earlier refuses the settings on this page: take them out before you go back
to one.
