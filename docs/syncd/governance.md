# Governance

This page describes syncd 0.8.0 (tag `v0.8.0`, commit `5fc0d9f`), with what 0.8.1 (tag `v0.8.1`,
commit `f102341`), 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`), 0.9.2 (tag `v0.9.2`, commit
`fb61cab`), 0.9.4 (tag `v0.9.4`, commit `d124a62`), 0.10.0 (tag `v0.10.0`, commit `987581d`),
0.10.2 (tag `v0.10.2`, commit `021e3bd`), 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest
release published) and 0.12.0 (commit `aab2c74`, not yet tagged or published at the time of
writing, 26 December 2026) change noted below;
0.9.1 (tag `v0.9.1`, commit `7919791`), 0.9.3 (tag `v0.9.3`, commit `5379f8b`) and 0.10.1 change
nothing on it.
The governance layer is
new in 0.7.0; 0.7.1 wired its setup to what the engine runs. Its writes need the
**Governance** pack (`governance`); during the evaluation every pack is enabled, this one too
(see [Licensing](licensing.md#the-governance-pack)). What has not been run against real
systems yet is listed under [Tested, and not yet](#tested-and-not-yet).

!!! note "What 0.8.0 changes"
    0.8.0 brings two pieces of work. A review of the governance layer (its notes are in the
    source repository as `docs/releases/0.7.2.md`; 0.7.2 was never tagged or published on its
    own) fixed about 130 defects and changed some behaviour on purpose; and the governance
    pages were reworked. What changes for you:

    - **The pages**: one [section navigation](#getting-around), one set of status words and
      colours, forms checked as you fill them in, a [setup checklist](#the-setup-checklist) on
      the Overview, a [page for each person](#people), an entitlement's workflow and limits set
      in the [Catalog](#the-entitlement-catalog), workflow approvers chosen from a list, and
      four settings that needed the API before.
    - **Removing an engine** that governance has records for is refused unless forced (see
      [Removing an engine](#removing-an-engine)).
    - **Changing an identity source** no longer leaves its people active without a source:
      they are marked, for an administrator to relink or mark gone (see
      [When an identity source changes](#when-an-identity-source-changes)).
    - **Emergency termination** is ended only by **Reinstate**, ends the person's console
      sessions and moves their tasks; sign-in and API tokens are still revoked at the identity
      provider, and the connected products' offboarding still starts when the person leaves
      (see [Emergency termination](#emergency-termination)).
    - **Approvals, roles and policies** close the gaps the review found: the person who
      submitted a request on someone's behalf never approves it, a blocking policy cannot be
      split across requests, access taken from one holder of a role is not given back by
      its next version, and disabling a policy closes its violations.
    - **Scopes**: a governance administrator on two scopes needs the person and the system in
      the same scope.
    - **The database**: schema 58 (52 at 0.7.1); see
      [Upgrading from 0.7.1 to 0.8.0](install.md#upgrading-from-071-to-080).

!!! note "What 0.8.1 and 0.9.0 change"
    **0.8.1** fixes lock-ups and slowdowns under load that kept the governance pages from
    loading on a large estate (see
    [Upgrading from 0.8.0 to 0.8.1](install.md#upgrading-from-080-to-081)):

    - the first projection pass over many people, which ran for hours (by the square of the
      people), and the configuration saves that waited on it, are fixed; scope refresh, the
      joiners waiting for their access, policy scans (run once per inventory pass, outside their
      policy's transaction), role rules, reminders and the grant states read back are linear
      or batched;
    - nothing in the console waits without end: a change that cannot take the audit log's lock
      within 10 s, a termination, reinstatement or password action that cannot lock the person
      within 10 s, and any request without a database connection for 15 s answer `503` "busy",
      to try again;
    - the governance Overview reads its counts every 5 minutes, and the dashboard of a
      governance administrator on a scope is counted at most every 5 minutes;
    - the people holding an entitlement or a role show 200 at a time, a large selection of
      approvals can be stopped part way, and governance scopes read only governance holders;
    - [ServiceNow's done states](#ticket-systems) are the table's own unless the adapter sets
      some (#198); an account inventoried before its person was known is linked when the
      person joins; a system read long ago no longer shows "never read"
      (`GET /api/v1/governance/inventory-runs?last=true`);
    - the schema goes from 58 to 60 (indexes only).

    **0.9.0** adds one governance setting, **SCIM externalId**
    (`external_id_attribute`): an attribute governance keeps, such as a registry's master
    identifier, that SCIM gives as a User's `externalId` and filters on (see
    [The identity source](#the-identity-source) and the
    [Master user record](master-user-record.md#finding-the-record-by-its-muid)). Escalation
    routes for the records that wait to be correlated use the ticket adapters set up here (see
    [Escalation](master-user-record.md#tickets)). The schema goes from 60 to 62.

!!! note "What 0.9.2 and 0.9.4 change"
    **0.9.2** adds `syncd push`, which writes a publication's entries to a target that lost its
    data: the memberships governance delivered are written with each entry it adds again (see
    [Connectors](connectors.md#a-target-that-lost-its-data)). Nothing else in governance changes.

    **0.9.4** keeps the console responsive under load, with the same results:

    - reading SecurID and certificate details from the
      [connected products](#securid-tokens-and-certificates) no longer holds a database
      connection while it calls them (a few slow products could take the whole pool of 16 and
      stall the console), and offboarding holds none across its calls;
    - a [manual system](#manual-systems-and-tickets)'s CSV import is parsed off the request's
      worker and checks for repeated rows with a set (80,000 rows in about half a second; 50,000
      took over 13 seconds before);
    - a role losing entitlements ends its holders' assignments in one statement, with the same
      removals, tasks, events and exclusions, rather than one by one inside the request; role
      mining counts in one statement and finds identical sets with a hash set;
    - a campaign report's CSV download whose client stops reading ends after 60 seconds without
      progress, rather than keeping a database connection for good.

    The schema stays at 62.

!!! note "What 0.10.0 changes"
    **0.10.0** brings the fixes of a full-stack audit and of a follow-up review of the
    governance scope filters (SEC-008 to SEC-013 in the source repository's
    `docs/audit/SECURITY_REPORT.md`). The review found no way for a scoped administrator to read
    or change a person's access outside their scope directly. What changes:

    - **A governance administrator on a scope cannot name a workgroup an owner** (403, SEC-008):
      its members, who could be anyone, then approved and fulfilled access in that scope. Only
      an administrator on everything names a workgroup the owner of a system, an entitlement, a
      role or a policy; the owner forms offer a scoped administrator no workgroup, and show one
      that already owns something read-only ([Delegated administration](#delegated-administration)).
    - **A scoped administrator learns nothing more outside the scope**: a requester named by
      login outside the scope is answered as a login nobody has, also when the person the
      access is for is named by id (SEC-009), and a refused remediation names no entitlement
      outside the scope (SEC-010). The separation-of-duties check still counts access in every
      system, so its refusal can reflect access outside a scope: accepted and documented
      (SEC-011, [Delegated administration](#delegated-administration)).
    - **Audit** ([Audit](#audit)): a system's settings change is recorded as
      `governance.system.updated`, not `governance.system.created` (SEC-012); SIEM rules or saved
      filters for it need the new action. A manual inventory run records
      `governance.inventory.requested` with who asked, before the run (SEC-013).
    - **Four eyes between people.** "Not your own" rules, the request overrides and the role
      versions compare people once an administrator links an account to its person on
      **Users**, and **My access** finds the person by the linked login
      ([Admin guide](admin-guide.md#configuration-approval-four-eyes)).
    - **Lists sorted on the server**: the people of **People and assignments** and the
      **Catalog**'s entitlements are sorted by a column over the whole list, not only the rows loaded (`sort` and `order` on
      `GET /api/v1/governance/identities` and `/entitlements`; a cursor from another order is
      refused, 400).
    - **A manual system's CSV import** is read a record at a time, and a file over 1,000
      columns, a row with more fields than the header, or more than 4,000,000 attribute values
      and entitlements in all is refused (400, naming the line); such files were accepted before
      ([Importing accounts](#importing-accounts)).
    - **Reports and limits**: at most two governance reports are built at once for a request (a
      third is answered 503, "try again in a moment"), a request's database statement may run 60
      seconds (`CONSOLE_DB_STATEMENT_TIMEOUT_SECONDS`), and the long passes (scoring, scheduled
      reports) have limits of their own. The leavers report reads through an index of its own
      (7 seconds to 15 to 17 ms for 50 leavers over 200,000 people, in the audit's
      measurement).
    - **Grants** are delivered to the engines in parallel, in a bounded pass.

    The schema goes from 62 to 66 (see
    [Upgrading from 0.9.4 to 0.10.0](install.md#upgrading-from-094-to-0100)).

!!! note "What 0.10.2 and 0.11.0 change"
    **0.10.2**: six identical access requests submitted at once were all accepted, each with its
    approvals and tasks; now one is, and the others are answered 409. A cursor of the people list
    from another sort or direction is refused (400).

    **0.11.0**:

    - an [emergency termination](#emergency-termination) shows what it will reach before it is
      made, reaches the other engines where the person has an account, gives what no engine can
      do to a named owner, and shows system by system what is confirmed. **Only an administrator
      or governance administrator of everything may make or end one**; up to 0.10.2 one on a
      scope could;
    - a person's [relationships](relationships.md) show on their page, and one can be ended early;
    - an account that an administrator linked to a person counts as that person for a
      termination: up to 0.10.2 it could end or reinstate its own person, and kept its sessions;
    - **My team** lists every report. It stopped at the first 500.

!!! note "What 0.12.0 changes"
    Read [Upgrading from 0.11.0 to 0.12.0](install.md#upgrading-from-0110-to-0120) first: several
    of these need a look after the upgrade. What changes for you:

    - **Reading people stops** when the engine withholds the login, manager, manager key or status
      attribute as sensitive ([The identity source](#the-identity-source)).
    - **An inventory or CSV import is held as `suspect`** by the accounts that are missing, not by
      how many were read, and when it finds no membership at all
      ([The entitlement catalog](#the-entitlement-catalog)).
    - **Tickets are told** when their task is withdrawn, or done in the console. The ServiceNow and
      Jira accounts need more rights ([Ticket systems](#ticket-systems)).
    - **Terminated people** are given no reviews or approvals, and can set no password
      ([Access certifications](#access-certifications),
      [Emergency termination](#emergency-termination)).
    - **Whoever submitted a request for somebody else** cannot approve or override it, also from an
      account linked to a person with another login ([Access requests](#access-requests)).
    - **Approving a role version** counts the people who lose the role by its rule
      ([Versions](#versions)).
    - **A second save does not undo the first** ([Two people, one change](#two-people-one-change)).
    - [The assistant](assistant.md), which is off, and **Sync and governance evidence**.

    The schema goes to 112 (75 at 0.11.0, 66 at 0.10.x).

!!! note "Changed by the review before 0.7.0"
    This page was first written from the development branch. The review before 0.7.0 changed
    these, and the page now describes them as released:

    - After an engine's failover or restore the console sends every grant again on its own;
      `syncd-console governance redeliver` is no longer needed after a failover
      ([After a failover or a restore](#after-a-failover-or-a-restore)).
    - Starting a campaign answers `202` with the campaign as a `draft`, prepared in the
      background ([Access certifications](#access-certifications)).
    - Scoped governance administrators get 404 outside their scope on every route, and 403 on
      what has no scope ([Delegated administration](#delegated-administration)).
    - Assignments and role assignments end in the console at their end date.
    - The engine forgets ended grants seven days after they ended; ended grants and revokes
      no longer count against `max_per_entity`.
    - A granted group's last member gives way to the publication's
      `group_policy.placeholder_member`.
    - People and accounts are searched from the start of a login, name, mail or account
      name; list cursors changed. `GET /api/v1/governance/entitlements` returns a page.
    - The dashboard's counts are at most about five minutes old; Excel and PDF campaign
      reports have size limits.
    - Four eyes on role versions compares people, a token counting as its creator; a team's
      approval cannot be claimed or handed on by its requester or beneficiary.
    - SCIM: `meta.lastModified`, at most 10,000 group members a response,
      `excludedAttributes=members`.

Governance answers who should have what, and why. The console decides; the engine
carries the decision out and keeps it, so access is enforced, and ends on time, while
the console is down.

- **People** come from one view of one engine. The console keeps a copy of a few
  attributes of each person (the *projection*), refreshed every 15 minutes by default.
- A **system** is a publication of an engine: the target whose access is governed. A
  **manual system** is one syncd does not write to: its accounts come from CSV imports and
  people make its changes, through tasks or tickets.
- An **entitlement** is something a person can hold in a system: a group membership,
  an attribute value, or a *scope* (a key the publication's filter can test).
- An **assignment** is the decision that a person holds an entitlement, from a date to a
  date, for a reason. The engine fulfils it through a **grant**.
- A **role** bundles entitlements across systems (and other roles): holding the role is
  holding each of them.

## What is built

| Part | Where |
|---|---|
| Grants the engine enforces on LDAP, Active Directory, Entra ID, SCIM, SQL and REST targets: `grants` on a publication, `granted()` and `grants()` in its filter and attributes, `ApplyGrants` and `ListGrantStates`, `syncd grants` | The engine |
| Roles `governance_admin` and `participant`; permissions `govern`, `view_governance`, `participate` | The console |
| The identity source and its projection; people left without a source, relinked or marked gone (from 0.8.0) | Console: **Settings and systems** (`/governance/settings`) |
| Systems, entitlements, assignments | Console: **Settings and systems** and **People and assignments** (`/governance/assignments`), with a page for each person (from 0.8.0); API under `/api/v1/governance` |
| A setup checklist (from 0.8.0) | Console: the Overview (`/governance`) |
| A person's own page | Console: My access (`/my`); API under `/api/v1/my` |
| The entitlement catalog: each system's accounts, groups and holdings, read daily from its target (`ListInventory`, `syncd inventory`) | Console: Catalog page, and **Found in the systems** on a person's page |
| Access certifications: campaigns, reviewer queues, revocations the engine carries out, sign-off and the evidence report | Console: Access reviews (`/governance/campaigns`) and My reviews (`/my/reviews`) |
| Access requests: approval workflows, requests for oneself or a direct report, approvals, end dates, overrides | Console: Request access, My requests, My approvals, My team; Workflows and Requests for administrators |
| The Directory Services Portal: its group requests decided here (governed mode), and its owners' changes reported here | `governance:delegate` tokens; `POST /api/v1/governance/ingest/dsp` |
| Policies: separation of duties and rules over the person, a scan, violations, remediation and exceptions, and the check when access is asked for | Console: Policies, Violations, My policy violations |
| Lifecycle: rules for joiners, movers and leavers; emergency termination and reinstatement | Console: Lifecycle; **Terminate** on a person's page; the engine's reserved `terminated` scope |
| Manual systems: CSV imports, fulfilment tasks for the system's owner, tickets in ServiceNow, Jira or a webhook receiver | Console: Settings and systems (**Import CSV**), Fulfilment, My tasks |
| Roles: versions a second person approves, membership rules, requests for roles, certifications of roles, role mining | Console: Roles (`/governance/roles`), Role mining |
| Access history and search, risk scores, the governance report set, the summary dashboard | Console: Governance (`/governance`), Access search, Reports, Risk; see [Risk, access search and reports](#risk-access-search-and-reports) |
| A person's relationships, with their own dates and accounts (from 0.11.0) | Console: a card on a person's page; see [Relationships](relationships.md) |
| The assistant (from 0.12.0, off until it is set up) | Console: on Access search, a role, Policies, Access reviews, My access and Request access; see [The assistant](assistant.md) |
| The Governance pack (`governance`): grants (`grants` on a publication) and the console's governance writes | Licensing |

## Getting around

From 0.8.0 the governance pages (`/governance/...`) and the self-service pages (`/my/...`) each
have a **section navigation**: a column beside the page on a wide screen, and a button above it
on a narrow one ("Governance: Catalog") that opens the list. The page you are on is marked.

| Group | Pages |
|---|---|
| (top) | **Overview** |
| **Access** | **People and assignments**, **Requests**, **Roles**, **Role mining**, **Catalog**, **Access search** |
| **Reviews** | **Access reviews** |
| **Policies and risk** | **Policies**, **Violations**, **Risk** |
| **Setup** | **Settings and systems**, **Workflows**, **Workgroups**, **Scopes**, **Lifecycle**, **Fulfilment**, **Connected products**, **Parallel run** |
| **Reports** | **Governance reports** |

- **Each account sees only the pages it may use.** Role mining, Access reviews and Governance
  reports are about everyone: a governance administrator on a
  [scope](#delegated-administration) does not get them. A line under the list says what the
  account's role allows: an auditor reads "Read only: your role shows governance, it changes
  nothing.", and an administrator on scopes is told which scopes their role covers.
- **The self-service pages** are grouped the same way: **My access**, **Request access** and
  **My requests**; under **Asked of you**, **My approvals**, **My reviews**, **My tasks** and
  **My policy violations**, each with the number still open; under **You**, **My team**, **While
  I am away** and **My password**. A page is listed once it applies to the person: My team to a
  manager, My approvals once something was asked of them, and so on (see the
  [User guide](user-guide.md#requesting-access-myrequest)).
- **Detail pages** (a person, a role, an access review, a request) have a breadcrumb back to
  their list.
- **The header** names the account's roles in words, in an account menu under the person's
  name (for example "Governance administrator for scope sales"), with **Sign out**. On a phone
  the main navigation folds into a **Menu** button.

The pages share one way of doing things:

- **Status words and colours.** Every state, severity and kind the API returns has one label
  and one colour on every page: green for in force or finished as meant, blue for under way
  or waiting for someone, amber for worth a look (nothing broken), red for failed, refused or
  serious (high and critical severity are red everywhere), violet for privileged, grey for
  ended, cancelled or not in play. The label always says it too: colour is never the only
  sign. Raw values such as `pending_approval` are not shown.
- **Forms** mark what is required, check what you enter before anything is sent, show each
  problem under its field and move the focus to the first. A button that cannot be used yet
  says beside it why ("Choose a system first.").
- **Dialogs** name what they act on, have a close button, and keep their buttons in view when
  they are long. Every destructive action asks first, in the same way, and says what follows;
  some ask for a reason, or for a name typed out.
- **People and entitlements** are picked from a field that searches as you type: arrow keys
  move through the matches, Enter chooses, Escape closes the list.
- **Tables** keep their row actions on screen on a phone, show that they scroll, and sort where
  that helps. **Dates** drop the seconds; lists show relative times ("2 hours ago") with the
  full date on hover. Empty pages say what would fill them and how, and lists say when they
  are cut off (from 0.12.0 also one's own approvals, 250, one's own requests, 200, and the
  catalogue of what can be asked for, 200 roles and 500 entitlements).
- **Files** (from 0.12.0): a report or export that is refused leaves you on the page, which says
  why there is no file. Before, the console was replaced by the raw answer.

### Two people, one change

A policy, a lifecycle rule, a workgroup, a governance scope and an
[environment](configuration.md) are each saved as a whole. Up to 0.11.0 the second of two people
to save put back what the first had changed, and neither was told. From 0.12.0 the second is told
that it was changed meanwhile (409), nothing is saved, and what they typed stays in the dialog:
open the item again to see it as it is now. If the answer to your own save is lost, saving again
says the same; open the item to see that it was saved.

An API client gets the same check by sending `was`, the fields as it read them, with the `PUT`.
Without it the call works as before. The workflow and catalog dialogs have no such check.

## Setting a publication up for grants

A publication takes grants only with a `grants` section. Memberships need the subtrees
whose groups may be granted; values and scopes need nothing more.

```yaml
publications:
  - name: people_to_ad
    view: people
    target: corp_ad
    # Active people, and anyone the governance layer grants the account.
    filter: e.status == "active" || granted("account")
    attributes:
      sAMAccountName: e.uid
      eduPersonEntitlement: grants("eduPersonEntitlement")
    grants:
      memberships:
        member_attribute: member          # uniqueMember, memberUid
        bases: ["OU=Groups,DC=corp,DC=example,DC=com"]
        max_per_entity: 500               # 1 to 5,000
```

| Setting | Default | |
|---|---|---|
| `grants.memberships.bases` | none (required on LDAP and Active Directory) | Groups outside them are refused. LDAP and Active Directory only: SCIM and Entra ID name a group by its id |
| `grants.memberships.member_attribute` | `member` | `member`, `uniqueMember` or `memberUid`. LDAP and Active Directory only |
| `grants.memberships.max_per_entity` | 500 | Standing membership grants beyond it are refused. An ended grant and a revoke hold no membership and do not count |
| `grants.memberships.table`, `entity_column`, `group_column` | none | SQL targets only, all three: the table listing who is in which group, one row per member and group |

On a SQL target (PostgreSQL, MySQL, SQL Server, or Oracle and Db2 through the JDBC bridge) a
granted membership is a row of that table; on a REST target it is the `members` calls of the
publication's `rest` block. See [Connectors](connectors.md).

A `dsml` target takes no grants: access granted across an air gap is the far side's to
enforce. One of the publication's own computed groups cannot be granted: its filter
decides its members.

### What the engine does with a grant

- It adds a membership a grant gives, and records that it did.
- It removes a membership only when the grant that covered it ends, or when a grant
  with the effect `revoke` names it. **A member someone added by hand is never removed
  otherwise**, not even by a reconciliation.
- A grant's end time is enforced by the engine's own timers.
- A leaver (an entry whose entity left the publication's scope) loses its granted
  memberships with its entry; the grant reads `pending` and applies again if the person
  comes back.
- Each grant succeeds or fails on its own: a missing group fails that grant, not the
  person's export.
- **A publication whose `grants.memberships` section was taken out** cannot take its memberships
  back. From 0.12.0 a grant that ends there reads `failed` and says that the membership was not
  removed, the console sends `governance.grant-failed`, and the engine warns of each such
  publication at every start. Up to 0.11.0 the grant read `applied` and the person kept the
  access. Put the section back, and the engine removes the memberships of ended grants, or remove
  the members by hand. Changing `member_attribute` still loses track of the memberships given
  before: end those grants first.
- **After a rename**, from 0.12.0, the new name is added to a granted group first. While the old
  one cannot be taken out, the grant reads `failed` and the removal is tried again each time the
  person is exported. Earlier releases recorded nothing: look once for old names in groups that
  list logins.
- **An account that somebody deleted in the target and that syncd made again** gets its granted
  memberships back from 0.12.0, and its grants read `pending` until then. A target that gives an
  entry no id of its own, such as a SQL table, is not covered.
- While [exports wait](change-safety.md#exports-wait) for a new source (from 0.12.0), a revoke, a
  termination and a grant ended by a command still go out; access whose end date passes meanwhile
  is taken away only after the read.
- A `groupOfNames` or `groupOfUniqueNames` group must keep a member. When a grant's end
  would remove its last member, the publication's `group_policy.placeholder_member` takes
  its place in the same modify, and an add to a group holding the placeholder takes the
  placeholder out. Without one, that removal fails and says so: set one where granted
  groups can empty.
- The engine forgets an ended grant seven days after it ended, once the console has read
  that it ended (at most 1,000 at each `ApplyGrants`). Ending it again is still answered
  `ended`.
- From 0.8.0 the engine answers every removal of a grant: when it cannot carry one out, it
  answers `failed`, with what stays in the target. While an engine is still at 0.7.1, the
  console marks a removal it leaves unanswered `failed`, with the reason: upgrade the console
  and the engines together.
- A **revoke** is one instruction, not a standing fact. Once the engine has applied it, its
  assignment ends (`governance.assignment.revoked`, "the engine carried the revocation out"),
  so the next revocation of the same access, by a later certification, a second termination,
  a policy remediation or a removal request, is a new instruction. (Before 0.8.0 such a later
  revocation was silently dropped.)
- While an adopted assignment explains a membership (see
  [The entitlement catalog](#the-entitlement-catalog)), ending another assignment of the same
  person and group does not take the membership away.

`syncd grants` lists the grants and their states; `syncd grants --apply FILE` submits a
JSON file of grants, for tests and recovery.

### After a failover or a restore

The engine's store has a **generation**, renewed whenever the engine runs on a store that
replaced its own: an HA takeover, a restore from a backup, a snapshot swapped in.
`ApplyGrants` and `ListGrantStates` answer it. When an engine answers a generation other
than the one the console recorded, the console sends it every grant again on its own, each
standing one as an upsert and each ended one as a remove (audited as
`governance.delivery.redelivered`); the engine takes what it holds already as no change. From
0.8.0 a revocation the engine has not carried out yet is sent again, and one it has carried out
is sent as a remove, so it is not carried out a second time. So
a grant the active engine took in its last snapshot interval before it failed reaches the
engine that took over, with nothing to run.

After restoring the console's database alone, or to do the same by hand:

```sh
sudo -u syncd syncd-console governance redeliver --engine <name>
```

When the database was restored to an earlier point than the engine, the engine may hold
grants the console has no record of: list them with `syncd grants` on the engine and end
them there, or restore the engine to match. Restoring both to the same point (a host-local
backup, an upgrade's rollback) needs neither.

## Setting the console up

1. Give the people who run governance the role `governance_admin` (scope everything).
   Auditors read governance too.
2. To let every employee reach their own page, make `participant` the default role of
   single sign-on (`CONSOLE_OIDC_DEFAULT_ROLE=participant`, or the SAML or certificate
   equivalent). A participant sees no engine and no configuration.
3. Follow the checklist on the **Overview** (below): the identity source, the systems, their
   inventories and owners, then what people may ask for, workflows, lifecycle rules,
   policies and access reviews.

### The setup checklist

New in 0.8.0. Until every step is done, the **Overview** (`/governance`) shows an administrator
on everything **Set up governance**: the steps in the order they build on each other, each
marked **Done**, **To do** or **Could not be checked**, the next one highlighted, and each with
a link to the page where it is done.

| Step | Done when | Where |
|---|---|---|
| 1. Read people from an engine | The identity source names an engine. With no engine registered yet, the step says to register one (**Register an engine**, for an account that may) | Settings and systems |
| 2. Check the people read | At least one person has been read | Settings and systems |
| 3. Add the systems people have access in | There is a system | Settings and systems |
| 4. Read each system's inventory | Every system has a complete inventory run; the step names the systems not read yet | Catalog |
| 5. Name owners | Every system, and every entitlement people can ask for, has an owner (a person or a workgroup) | Catalog |
| 6. Let people ask for access | At least one entitlement is requestable | Catalog |
| 7. Set the approval workflow | There is a default workflow; the step says when it has no fallback approver | Workflows |
| 8. Act on joiners, movers and leavers | An enabled lifecycle rule acts on leavers | Lifecycle |
| 9. Write policies | There is a policy | Policies |
| 10. Plan access reviews | There is a review definition | Access reviews |

The list goes once every step is done. **Hide this list** hides it in this browser before
then. Each setup page also says what it needs first, and an empty page says what would fill it.

### The identity source

On **Settings and systems** (`/governance/settings`, titled **Governance settings**), an admin
names the engine and the view whose entities are the people, and the attributes to keep:
login (matched to the console sign-in name, without regard to case), display name, mail,
manager, status, and up to 20 more. The console never asks the engine for sensitive values.

The page reads the engine's running configuration (from 0.7.1) instead of taking every name as
typed:

- **The view** is picked from the engine's views. Each attribute field suggests the view's
  attributes and says what the name is: where its values come from (a source's flow, or a
  computed rule), a reference (a manager, say), multi-valued (the first value is kept), or what
  is wrong with it (not in the view, sensitive). The further attributes are toggles; sensitive
  ones cannot be picked. When the manager attribute is a reference, the attribute it matches is
  offered as the manager key.
- **SCIM externalId** (from 0.9.0; `external_id_attribute`) names one of the
  attributes kept, such as a registry's master identifier (MUID), that SCIM then gives as a
  User's `externalId` and filters on with `externalId eq`. A person without a value keeps the
  entity id; unset, `externalId` is the entity id, as before. Setting it fills the value for
  every person in one statement.
- **Check and preview** checks the names against the view and reads five people at random,
  shown as governance would keep them, with what is wrong (**Error**), worth a look
  (**Warning**) or to know (**Note**): a view or attribute the engine does not have, a sensitive
  one (including one the engine marks sensitive because it is computed from a sensitive
  attribute, which the configuration does not list), a manager key that does not fit the
  view's reference, people with no login or mail, mail that is not an address (from 0.8.0),
  none active. Nothing is saved. While the check finds an error in what is on the form,
  **Save** is refused ("Not saved while the check finds N to fix").
- Every field has a **?** beside its label: what it is for, with examples, on hover, keyboard
  focus or a tap (Escape closes it). Worked examples (an HR system merged with OpenLDAP, Active
  Directory as the source, entitlements of each kind) are folded under **Examples**.
- When the engine's configuration cannot be read (the engine is down, or runs none), the
  fields take names as typed, and say so.

**An attribute the engine withholds** (from 0.12.0). When the engine treats the login, manager,
manager key or status attribute as sensitive, because it is in `attributes.sensitive` or made from
something that is, reading people from that source stops and nobody is changed. The page names the
attribute under **The last read stopped: nobody was changed**, and
`governance.projection.halted` is recorded with `withheld`. Up to 0.11.0 such an attribute was read
as missing: people lost their manager, or counted as active whatever their status said. 0.12.0
counts more values as sensitive, so this can begin with the upgrade: run **Check and preview** right
after it, then name another attribute or change what makes this one sensitive.

What 0.8.0 adds to the page:

- **Status.** A line at the top says where people are read from, how many were read (and how
  many are active) at the last pass, when, and when the next is due, and how many have left
  the view since governance began. Before anything is set it says **Not set up: governance
  knows nobody yet**; after a save, that the first read starts within seconds; when the last
  pass stopped on the gone limit (below), **The last read stopped: nobody was changed**, with
  how many people would have gone; and when the view holds nobody, so. The same is
  `GET /api/v1/governance/settings/status`.
- **Suggested names are placeholders.** Before the first save, `uid`, `displayName`, `mail`,
  `manager`, `status` and `active` show in empty fields as suggestions, not as saved values;
  a field left empty takes its suggestion when the settings are first saved.
- **Who is active** is an explicit choice: **A status attribute says who is active** (the
  attribute and its **Active values**, compared without regard to case), or **Everyone in the
  view is active**, for a view that holds only the people to govern: then only someone removed
  from the view is a leaver. The API takes an empty status attribute to mean the same. The
  **Lifecycle** page says which applies ("Leavers are people removed from ...", or "Leavers
  are people whose ... is no longer ...").
- **Four settings that needed the API**, under **Reading people** and **Password resets and
  roles**:

    | Field | Setting | Default |
    |---|---|---|
    | **Read every (minutes)** | `projection_interval_secs` | 15 |
    | **Stop a read that would mark more than (%) gone** | `max_gone_percent` | 10 |
    | **Reset links go to** | `reset_mail_attribute`: one of the further attributes kept, or **Off** (see [Password reset links](#password-reset-links)) | Off |
    | **Grants a role version may remove without confirmation** | `role_removal_limit` (see [Versions](#versions)) | 1,000 |

- **Those who may only read** (governance administrators, auditors) get a summary of the
  settings and are told that only a console administrator changes the identity source. They
  can still add systems and entitlements on the same page.

A projection pass that would mark more than `max_gone_percent` of the people gone stops and
changes nothing, and records `governance.projection.halted`: an engine answering with half its
view must not look like half the company leaving. If the people really left, raise the limit.

### Systems and entitlements

Register each governed publication as a system, and its entitlements, under **Systems and
entitlements** on the same page:

- **Add a system** picks the engine and the publication from the engine's, says whether its
  `grants` section makes group memberships grantable and reports the inventory, and shows the
  YAML to add for the target's type when it has no `grants` (from 0.7.1). A manual system
  takes an owner and, optionally, a ticket system. Registering a system is for a governance
  administrator on everything.
- **Add an entitlement** explains each kind (group, attribute, publication key), with
  examples, and for an attribute value suggests the attributes the system's publication
  writes.
- **Edit** on a system (new in 0.8.0) changes it after it was added: its **Owner** (a person,
  or a workgroup whose members do the work and review for the team), its **Approval
  workflow** (for its entitlements that name none of their own) and, for a manual system, its
  **Ticket system**. Open fulfilment tasks follow a new owner (audited as
  `governance.fulfilment.reassigned`).

The engines a governance administrator can pick come from `GET /api/v1/governance/engines`
(new in 0.8.0: ids and names only, for a governance administrator on everything), so they need
no role that sees engines.

### Giving access

On a [person's page](#people), **Give an entitlement**, with a reason. Its state follows the
engine: pending, then active, or failed with the engine's reason. Ending it has the engine
remove what it added. An assignment (or a role assignment) with an end date ends in the console
at that date too: the governance clock, once a minute, ends it, queues the removal (on a manual
system, opens a removal task) and records `governance.assignment.revoked`
(`governance.role.unassigned`), while the engine's own timer ends the grant on time. Nothing
that gives access is made for a person who is terminated (409, "the person is terminated").

## People

**People and assignments** (`/governance/assignments`) finds a person: the search matches the
start of a login, name or mail address, and the list shows each person's status and risk
score. From 0.8.0 each person has a page of their own, `/governance/assignments/<id>`, which
violations, requests, the access search, a role's holders and the Risk page link to:

- **The header**: the person's status (or **Terminated** with the date and reason), mail and
  manager (a link to the manager's page), with **Give an entitlement** and **Terminate** (or
  **Reinstate**) for those who may.
- **Risk score**: the score and its four parts (see [Risk](#risk-access-search-and-reports)).
- **Assignments**: what governance gave them now, each with why (its origin and who made it),
  its state and dates, and **End** (with a reason). Ended assignments are apart, under
  **Ended**, with when, by whom and why they ended.
- **Found in the systems**: what the last inventory found on their accounts, as of that
  inventory's date (and how many assignments were made since), each holding with why they hold
  it, or **Unexplained**. **Adopt** records unexplained access as held on purpose, one holding
  or all of them.
- **SecurID tokens and certificates**, when [connected products](#securid-tokens-and-certificates)
  are set up.
- **Relationships** (from 0.11.0): the person's affiliations, each with its dates, state and
  account, and **End early** (see [Relationships](relationships.md#ending-one-by-hand)).
- **Emergency hold** (from 0.11.0), or **Last emergency hold**: what a termination reached, system
  by system (see [What a termination reached](#what-a-termination-reached)).

When several people have the same login (two engines, or two views), a login in a request, an
owner in a catalog file or an account's name means, from 0.12.0, the active one first, then the one
seen first.

### When an identity source changes

New in 0.8.0. Pointing an identity source at another engine or view, disabling it or deleting
it (the `primary` one through the settings, with no engine or view) no longer leaves its
people active without a source, and no longer makes them again as joiners. Nothing is done to
them on its own: they are not marked gone, no leaver or joiner rule fires, and nothing they
hold or asked for ends.

- **They are marked unsourced**, by the save itself. Each such change raises one task for the
  governance administrators, saying how many people and what to do, and is audited as
  `governance.identity_source.unsourced`. The Overview shows **People without an identity
  source** with the count, and **Settings and systems** lists them (**People without an
  identity source**), with the change that left them so. People a source reads again (the
  change undone) are unmarked. People left without an enabled source before 0.8.0 were marked
  by the upgrade, with one task.
- **No duplicates.** A source that meets a newcomer with the login of an unsourced person
  (without regard to case) holds the newcomer back as a relink candidate instead of making a
  second person, and writes no joiner event.
- **Relink** (a governance administrator on everything): choose the source under **Relink
  to**, then **Preview the relink**, which lists, changing nothing, who matches (one unsourced
  person and one candidate with the same login, from the same engine) and who matches nobody,
  and why. **Relink** them: each keeps their id, history, assignments, requests and tasks, and
  takes the source's engine, view and entity. Their grants are sent again for the new entity
  (the assignments wait for the engine again), and the next pass refreshes their attributes.
  Audited per person as `governance.identity.relinked`. A relink never moves a person to
  **another engine** (409): their grants and linked accounts belong to their own engine.
- **Mark gone**, for someone who matches nobody (and only for an unsourced person; 409 for one a
  source reads): with a reason, the person becomes `gone` with a `left` event, so the leaver
  rules act on them (the default one ends what they hold). Audited as
  `governance.identity.marked_gone`. Until then they stay unsourced and listed.

### Removing an engine

New in 0.8.0. An engine governance acts through (open assignments, grants it holds, undelivered
instructions, open requests, approvals, reviews, tasks or violations) or keeps records for (its
people, systems, ended assignments, request and review items) is not removed:
`DELETE /api/v1/engines/{id}` answers 409, naming what is in the way, and the engine's
**Remove** dialog says so.

**Remove anyway** then removes it, once the engine's name is typed out
(`?force=true&confirm=<name>`; for an administrator of everything, with a session; a wrong or
missing name is 400). It erases what governance kept for the engine: its people, systems,
entitlements, assignments and grants, the requests for its people or only for its
entitlements, and the review items about them (a signed-off campaign's included); open tasks
about them are erased or cancelled, and accounts of other systems linked to its people are
unlinked. One audit event, `engine.remove` with `forced: true` and the counts, is written
before anything is erased, and the answer (200) gives the same counts. **The grants already at
the engine stay there**: the console can no longer tell it to remove them. End the assignments
before removing an engine, or take the grants away at the engine (`syncd grants`).

## The entitlement catalog

To know what people hold now, and not only what governance gave them, the console reads
each system's target once a day: every account, every group and its members, and the
values of attributes that are entitlements. The publication says where to look:

```yaml
grants:
  memberships:
    bases: ["OU=Groups,DC=corp,DC=example,DC=com"]
  inventory:
    account_bases: ["OU=Staff,DC=corp,DC=example,DC=com"]  # default: the dn's fixed end
    group_bases: []                     # default: memberships.bases
    attributes: [title, department]     # kept with each account, at most 20
    entitlement_attributes: [eduPersonEntitlement]
```

`syncd inventory --publication people_to_ad --kind groups` shows what a run will read.
The engine reads the target and never writes it.

Each account is linked to its person: the engine's own export links it (`managed`);
otherwise a correlation rule may match exactly one person (`rule`); otherwise someone
links it on the **Catalog** page (`manual`, kept by later runs). Accounts nobody owns are
listed there for review. The Catalog's search matches the start of an account's name, or of
its DN's first value (`jdoe` finds `uid=jdoe,ou=People,...`); within one person's accounts,
any part of the name.

Each holding is **explained** when an open assignment gives it, or when a rule of the
engine's configuration decides the group (a computed group). On go-live, what was found
in place is unexplained; under **Found in the systems** on a [person's page](#people),
**Adopt** records it as the baseline (an assignment with origin `import`), without changing
the system (`POST .../assignments/adopt-all` adopts every unexplained holding of a system, a
person or an entitlement at once). Only what the catalog shows the person holding now is
adopted: not access a rule decides, not access a revoke is open for, not access an assignment
gave that ended since the system's last complete inventory, and nothing for a terminated
person; what is left out is counted as skipped. Ending an adopted membership later has the
engine remove it once.

A run that would mark more than 20 % of a system's accounts gone marks nothing gone, completes no
removal task and is shown as **suspect** (`governance.inventory.suspect`). From 0.12.0:

- what counts is **the known accounts that are missing**, not how many were read. Up to 0.11.0 a
  file with as many accounts of another system passed, marked every known account gone and
  recorded removals as done that nobody had made;
- a run that finds **no membership at all** where 20 or more were known is suspect too (unless the
  limit is 100). One that loses some memberships but not all is not noticed;
- in a system of four accounts or fewer, one leaver holds the run.

After a real mass change, raise the limit for one run: set the column `max_gone_percent` of the
system's row in the database table `gov_system` (100 lets every run through), and set it back. No
page and no API call does this.

A run that cannot read the target,
or fails while the catalog is written, is **failed** and changes nothing. One run of a system
is under way at a time (a second one asked for meanwhile is answered 409), and a run left
**running** by a console that stopped no longer holds the schedule.

### Entitlements: owners, workflows and limits

The **Catalog** (`/governance/catalog`) lists the entitlements, with their system, owner,
how requests for them go ("Requestable · the default workflow · 30 days at most · end date
required") and risk; the columns sort, and the search matches part of the name, native id
or value. **Details** opens an entitlement. From 0.8.0 an administrator sets there, where
before only the API could:

- **Name**, **Description**, **Risk** (0 to 100; empty for the default) and **Privileged**;
- under **Requests**: **People can ask for it**, its **Approval workflow** (empty: the
  system's, else the default), **Longest time it is given for (days)** (empty: no limit) and
  **An end date is required**;
- its **Owner**, a person or a workgroup.

The dialog also lists **Who holds it**. Figures that come from the inventory say "As of the last
inventory, <date>", and how many assignments were made since. **Workflows** links each
workflow to the entitlements that use it (`/governance/catalog?workflow=<id>`).

## Access certifications

A **campaign** asks reviewers to keep or revoke what people hold. A **campaign definition**
says what is reviewed and by whom:

- **Reviewers**: each person's manager, each entitlement's owner (then the system's), or
  each system's owner. For roles, each role's owner reviews either **who holds the role**
  (revoking takes it away; a holder the membership rule gave it to can be kept or flagged
  only) or **what the role holds** (revoking proposes a version without it, which somebody
  other than the reviewer approves), for the roles chosen or every active role. When that reviewer is missing or is the person reviewed, the
  person's manager reviews, then the definition's **fallback reviewer**. Nobody reviews
  their own access; a campaign with an item nobody can review does not start (it is
  cancelled, saying why). From 0.12.0 a **terminated** reviewer counts as missing, and items
  cannot be handed to one (400): they cannot open their reviews, so up to 0.11.0 nobody decided
  those items and the campaign's default kept or removed the access. A manager campaign without a
  fallback reviewer therefore does not start when one of the managers is terminated.
- **Scope**: some systems or all, privileged entitlements only, only access nothing
  explains, and the people a CEL expression selects, over `login`, `display_name`, `mail`,
  `status` and the projected attributes (for example `e.department == "Finance"`).
  Computed groups are left out unless included, and then can be kept or flagged only: a
  rule would add a revoked member again.
- **Timing**: days to review, reminder days, what an item nobody decides becomes (keep or
  revoke), whether revocations are carried out as each is decided or all at the close, and
  an optional schedule (start every so many days).

Starting a campaign snapshots the [catalog](#the-entitlement-catalog) as the last inventory
read it: run an inventory first. From 0.8.0 the **Start** dialog counts the items, people and
reviewers as it opens, writing nothing ("Counting the items: you can start without waiting"),
and does not start a campaign that would have nothing to review, or items nobody can review:
it says so, and what to change (a fallback reviewer in the definition, the inventory, the
systems chosen). The definition dialog has help and examples for each field.

**A campaign is prepared in the background.** Starting one (`POST
/api/v1/governance/campaigns`) answers `202 Accepted` at once, with the campaign in the state
`draft`; the pages show it as *preparing*. Its items are written a few reviewers at a time.
A draft is in nobody's queue, no reminder reads it and nothing in it can be decided. When
every reviewer has their items the campaign becomes `active`, its due date counted from
then, and the reviewers are mailed. A campaign with nothing to review, or an item nobody can
review, becomes `cancelled`, with why (`prepare_error`). A preparation that stopped (the
console restarted, another replica took over) is resumed by the governance clock. A
lifecycle rule's review of one mover starts at once. A campaign's progress by reviewer is
paged (**More reviewers**; `GET .../campaigns/{cid}/reviewers`).

What each decision does:

| Decision | Access an assignment explains | Access nothing explains |
|---|---|---|
| Keep | Recorded | Also recorded as an assignment with origin `certification`, so it reads as explained from then on |
| Revoke | The assignments that give it end; the engine removes what it added | The engine removes the group membership once (a revoke grant). Other kinds of access cannot be revoked this way: flag them |
| Flag | Recorded and listed in the report for whoever designs the configuration | The same |

**Reassign** on a campaign's page hands a reviewer's undecided items to somebody else; those already
decided stay where they are, and from 0.12.0 the page says how many of each. After the upgrade to
0.12.0, use it for the items of terminated reviewers in campaigns that were already running. A
review of more than 200 items could say that every item was decided while more were waiting; from
0.12.0 it offers the rest.

A revocation needs a reason, and so does keeping a privileged entitlement. The reviewer's
task says when revocations take effect: at once, or when the campaign closes, by its due date
at the latest. Nobody decides an item about their own access, whatever task holds it (403). A
decision that replaces an earlier one takes back what the earlier one did: a keep changed to a
flag or a revocation ends the assignment the keep made. A leaver's undecided items move to
their manager's own task of the campaign; what the leaver decided stays decided.

A revocation that would ask nothing of anyone is **failed** at once, with why, a task for the
governance administrators and `governance.review.revocation_failed`: access found in place
that is not a group membership the engine governs (an attribute value, say), access nothing
gives any more, or, at the close, a revocation the engine cannot be asked for (the person
comes from another engine than the system's, is gone, or a rule decides the group now).
Before the close, with revocations carried out as each is decided, such a decision is refused
with the reason instead: flag the item.

When a campaign closes (by hand, or by itself seven days after its due date), undecided
items take the definition's default and queued revocations are carried out. Each
revocation is confirmed twice: by the engine's grant states, then by the next inventory of
its system. If the inventory still finds the access although the grants say the engine
carried the revocation out, the revocation is marked failed,
`governance.review.revocation_failed` is recorded, and a task appears under **Needs
attention** on the Access reviews page. A revocation the engine has not carried out yet
(an engine that is down, a change window) stays `sent` for a later inventory, and a later
inventory that no longer finds the access of a failed one marks it applied and closes its
task. When an assignment made after the revocation gives the access again, the revocation
counts as carried out. On a manual system, a complete import that no longer lists the access
confirms the revocation; one that still lists it once the owner's removal task is done marks
it failed, with a task, so it no longer holds up the sign-off. **Sign off** is possible once
every revocation is confirmed or failed; after it, the database refuses any change to the
campaign's items. Closing a campaign expires its review tasks only: the administrators' tasks
about revocations that did not take effect stay open.

**Needs attention** lists the open tasks that are the administrators' own (not a team's or a
person's): those about a campaign with **Open the campaign**, the others folded under one line,
each with a link to where it is settled. **Mark handled** (`POST .../tasks/{tid}/done`) closes a
to-do (a revocation that did not take effect, what a leaver owned); a task that stands for
something else is settled where it belongs, and is refused (409) saying where: a review task whose reviewer is gone (reassign its items on the
campaign's page, or close the campaign), an approval (decide or override the request), a
violation (remediate it or grant an exception).

The campaign's report has one row per item: person, account, entitlement, system,
explained, privileged, reviewer, decision, who decided and when, the reason, and the
revocation's state. CSV downloads at any size (streamed); Excel is refused above 200,000
items and PDF above 20,000, saying so.

Reviewers are mailed when a campaign starts, on each reminder day while items are
undecided, and their manager once when their task is overdue. Mail goes only to the
allowed recipient domains, and links to the console when `CONSOLE_PUBLIC_URL` is set. The
webhook events `governance.campaign-started` and `governance.review-overdue` are raised as
well.

## Access requests

People ask for access on **Request access** (`/my/request`): for themselves, or, as a
manager, for a direct report. A governance administrator may ask for anyone. Each item goes
through an **approval workflow** (**Workflows**): the entitlement's, else its system's, else
the default one. With no workflow at all, requests are refused. An entitlement's and a
system's workflow are chosen in the [Catalog](#entitlements-owners-workflows-and-limits) and on
the system's **Edit** (from 0.8.0).

A workflow is a list of at most ten steps, each with:

| Field | What |
|---|---|
| **Name of step** | Shown to approvers and requesters, for example "Manager" |
| **Who approves step** | **The person's manager**, **The entitlement's owner**, **The system's owner**, **The role's owner**, **A workgroup** or **A named person**. From 0.8.0 the workgroup is chosen from a list and the person from a field that searches as you type, instead of typing internal ids (`workgroup:<id>`, `identity:<id>` in the API) |
| **When several approve** | **Any one of them decides**, or **All of them must approve** |
| **Skip step when** | A CEL condition over the person (`login`, `display_name`, `mail`, `status`, projected attributes) and `privileged`, `self_request`, `duration_days` and, from 0.8.0, `permanent` (true when there is no end date). `duration_days` is `0` without an end date, so a rule for short access says both: `!e.privileged && !e.permanent && e.duration_days <= 30` |
| **Days to decide**, **Then** | Then **Add the approver's manager** beside them, or **Reject the request** |

The default workflow also has the **fallback approver**, who decides when nobody else can.
**Workflows** says what uses each workflow (**Used by**: entitlements, linked to the Catalog
filtered by it, roles and systems). The default workflow cannot be deleted or made an ordinary
one (409): make another the default first. Deleting another workflow sends what used it to the
default; requests already submitted keep their steps.

**Nobody approves a request they made, submitted or benefit from.** The requester, the
beneficiary and, from 0.8.0, the administrator who submitted the request on someone's behalf
are replaced by their manager, then by the default workflow's fallback approver; only active
people are chosen, and from 0.12.0 a team whose only possible approvers are terminated is passed
over for the fallback approver. From 0.12.0 it is the *person* who is compared, not the account's
name: up to 0.11.0 somebody who submitted a request for another person from an account linked to a
person with another login could approve or override it. A request submitted with an API token
counts as the token's, so whoever created the token may still approve it. Whoever decides is checked again when they decide, whatever the approval
says: as a member of the approving workgroup, or after the approval was handed to someone and
given back, they are refused (403); the database refuses it besides. A rejection needs a
comment and ends the item. An end date given with the request is enforced by the engine. An
entitlement can require an end date and limit the duration. Removing access one holds needs no
approval.

**The last approval** (an approver's, or an administrator's override) makes an assignment
(origin `request`) and the engine carries it out. Time has passed since the request was made,
so from 0.8.0 the item **fails** instead, with why, when its end date has passed, when the
person has gone from the identity source (at any step: nobody else is asked), or when a
blocking policy now refuses it (see [Policies](#policies)). The approver's answer is 200 with
`item_state: "failed"` and a `detail`, and the requester is mailed. Two decisions on one item
wait for each other: a cancellation or an override that comes during the last approval finds
the item already approved (409), and of two approvers deciding one step at once, the second
gets 409.

**Escalation.** A step past its days to decide goes to the approver's manager, or, when there
is none who may approve (a workgroup's approval, an approver without a manager), to the
fallback approver, who is mailed; it is audited as `governance.request.escalated`. One that
finds nobody is tried again at every pass until a fallback approver is set. From 0.12.0, in a step
where **All of them must approve**, an approver whose time ran out is no longer waited for: the
person the step was escalated to settles it in their place. A decision made as its deadline passes
stands. A team counts as one approver, so one member's approval is its approval. Requests that an
earlier version left waiting this way are not moved: override them, as those that wait for a
manager who has left or is terminated.

**Deciding.** Approvers decide on **My approvals**, which from 0.8.0 shows one card per
request (its reason, its ticket and the person's risk score once, then a row per item) with
**Approve**, **Reject** or **Hand to someone else** for each item, and **Approve all** and
**Reject all** for a request of several items; then what they decided, with their decision and
where each item stands now. A request reads as a timeline of named steps ("Waiting for a member
of Identity team", "Approved by ... on ..."). Requesters and the people the access is for follow
**My requests**, and can cancel what still waits. Managers see their reports' access, roles
included, on **My team**. See the [User guide](user-guide.md#requesting-access-myrequest).

**Requests** (`/governance/requests`) shows governance administrators every request, with its
ticket, how long it has waited, and links to the person and the entitlement. They can approve
or reject what waits in place of the approvers, with a reason, recorded as an override; never
on a request they made, submitted on someone's behalf or benefit from, and the page does not
offer it there. It shows the newest 200; filtered by entitlement, only those are searched, and from
0.12.0 the page says so when none matches.

### The Directory Services Portal

- **Governed mode:** the portal asks for groups here on its users' behalf with a token of the
  scope `governance:delegate`, and its owners no longer decide. See
  [Governed mode](../directory-services-portal/configuration.md#governed-mode).
- **Changes its owners make:** add the portal under **Workflows** (**Portals reporting group
  changes**, **Add a portal**) for the system whose groups it changes; the console shows a
  signing secret once. Adding one is for a governance administrator on everything (from 0.8.0
  a scoped one is refused, 403: its reports are taken for whoever they name). In the portal,
  add a webhook for `group.membership_changed` to `<console>/api/v1/governance/ingest/dsp`
  with that secret. A member added there becomes an assignment with the origin `dsp` (a
  `conflict` in a group a syncd rule computes, because the engine will take the member out
  again); a member removed there ends it. Repeated deliveries are ignored, and from 0.8.0 so
  is a signed delivery sent again under another event id. From 0.12.0 a member is found by DN
  first, then by uid among the accounts that still exist: before, a uid that had been given to
  somebody else could still mean its former holder. A uid that two people have counts as
  `unknown` in the answer, and a member whose person comes from another engine is counted in the
  new field `refused` while the others are recorded (before, the whole event failed).
- **Tokens:** only the portal's `governance:delegate` token may say a request was made in the
  portal (`source: "dsp"`); a service desk's `governance:request` token must name its
  `ticket` (400 otherwise). See [Service-desk integration](service-desk.md).

## Roles

A **role** (**Roles**) holds entitlements, in any systems, and may include other
roles (at most five deep; never in a cycle). A person holding the role holds each
entitlement of what it expands to, as an assignment of the origin `role`; one who also holds
an entitlement directly, or through another role, keeps it when the role goes.

| Setting | What |
|---|---|
| Kind | Business (a job, a team) or IT (a technical bundle business roles include) |
| Owner | Approves requests for the role, and reviews it in role certifications |
| Requestable | People can ask for it on Request access |
| Longest duration | Days it is given for; a request then needs an end date within it |
| Approval workflow | The workflow requests for it go through; the default otherwise |

### Versions

What a role holds changes only by a **version**: someone proposes it (**Propose a change**:
entitlements, included roles, a membership rule, a comment) and **somebody else approves
it**. The proposer cannot, and the database refuses it besides. Proposer and approver are
compared as people: a change made through an API token counts as the token's creator's, so
nobody proposes in a session and approves with their own token (role mining's **Make a
role** counts the same way). From 0.8.0 a reviewer whose access-review decision narrowed the
proposal does not approve it either (`contributors` on the version). The role's page shows a
proposed version beside the one in effect: what it removes struck through, what it adds
marked **Added**, each said in words as well as colour, and the rule as it was and as it would
be. From 0.8.0 a proposal says in one line what it changes ("Adds 1 entitlement, removes 2;
the membership rule is unchanged"); one that changes nothing is refused (409), and the page
says **Same as version N**. A role is a draft until its first version is approved.

Deciding a proposal (from 0.8.0):

- **Approve**; only the newest proposal can be approved, and none older than the version in
  effect (409): an older one would take a later change back.
- **Reject** needs a reason, which the proposer reads. The proposer is not offered Approve,
  and withdraws their own proposal instead (**Withdraw my proposal**).

On approval the change reaches everyone who holds the role: assignments are added for what
it gained and ended for what it lost. When that would end more assignments than the **role
removal limit** (1,000 by default; **Grants a role version may remove without confirmation**
on the settings page), the approval is refused until the approver ticks **Approve although it
removes that much access** (in the API: 409 until the call carries `confirm_removals`). From
0.12.0 that count includes the people who lose the role because its membership rule changed or was
removed, also when they stop matching because of what the version itself takes out, and the page
says who loses the role and when. Up to 0.11.0 they were not counted, and the page said that
holders keep what they hold. What people lose through the rule of another role that includes this
one is still not counted. A version whose entitlements alone violate a policy that blocks
requests cannot be approved, and from 0.8.0 neither can one that would make a holder (of the
role, or of a role that includes it) or someone its rule gives it to newly violate such a
policy (409, naming the policy and how many people). A holder who has gone or is terminated
is given nothing new.

**Access taken from one holder stays taken** (from 0.8.0). When an assignment a role gave ends
for that person alone (a policy remediation, a certification's revocation, a request to
remove it, an administrator ending it), it is recorded as an exclusion
(`governance.role.access_excluded`): later versions of the role give that holder everything
but this. The role's holders list says so ("Taken from them and not given back by the role:
..."), and the API shows it as `excluded` on the role's members. It lasts as long as the role
assignment: end it and give the role again, and the person gets all of it. An assignment that
ends because the role lost the entitlement is no exclusion.

When the owner of a role leaves, the governance administrators get a task to name a new one (from
0.12.0).

**Retiring** a role ends every assignment of it; a role another active role includes cannot
be retired until that role no longer includes it.

### Membership rules

A version may give the role by a **rule**: CEL over the person `e`, with the attributes rule
policies read (see [Policies](#policies)), for example `e.department == "Sales"`. **Try the
rule** counts who would gain and lose the role, with some of their logins, writing nothing (from
0.12.0 the result goes once the rule is changed: try it again).
On approval the rule applies to everyone; after that, each joiner, mover and returner the
projection sees is looked at once: who matches gains the role, and who no longer matches
loses it after the version's **grace days** (0 by default). From 0.8.0 the rule's fields list
the identity source's attributes.

**A rule skips a blocked combination** (from 0.8.0). A person the role would make newly
violate an enabled policy that blocks at request time (and who has no unexpired exception of
it) is skipped: nothing of the role is given to them, and the others the rule matches get it.
The skip is audited (`governance.role.rule_skipped`) with one task for the role's owner (its
person, its workgroup, or the governance administrators when it has neither or the owner is the
person skipped), naming the role, the person and the policy and what to do: grant the person
an exception, change the role or the policy, or give the role by hand with a policy override.
Every pass tries again, without a second task; once the role can be given, it is, and the task
closes, as it does when the person no longer matches or holds the role by hand
(`governance.role.rule_skip_closed`). Policies that warn or require an exception do not stop a
rule: the role is given and the scan raises the violation.

### Giving and asking

A governance administrator gives a role on its page (a person, a reason, an optional end
date), or takes it away. People ask for requestable roles on **Request access**, where they
are listed before entitlements: the request goes through the role's workflow, the
entitlement owner's step is the role's owner, and when it is approved the person holds the
role. Giving up a role one holds needs no approval. Leavers and terminated people lose every
role, and giving a role to someone who has gone or is terminated is refused (409).

Giving a role, by request or by hand, is checked against the policies over everything the
role expands to, as giving an entitlement is.

### Role or computed group?

Both give access to groups of people. Choose by who decides and how the rule is governed:

| | A role | A computed group |
|---|---|---|
| Lives in | The console | The engine's configuration |
| Changes by | A version a second person approves in the console | A configuration version, through config approval and promotion |
| Holds | Entitlements in any systems, other roles | Membership of one group in one target |
| Given by | Administrators, requests, a membership rule over the projected person | A filter over the view's entity, every time it changes |
| Ends | When taken away, by its end date, or after the rule's grace days | As soon as the filter no longer matches |
| Reviewed in | Role certifications (who holds it, what it holds) | Not reviewed item by item: a rule decides it (kept or flagged only) |
| Use it for | Jobs and teams whose access spans systems, exceptions people ask for, anything an owner should answer for | Groups that must follow an attribute exactly and at once, such as all staff, a department's list, or a location |

A computed group cannot be part of a role: the rule in the configuration already decides who
is in it.

### Role mining

**Role mining** (**Role mining**, under Access) proposes roles from what people hold now:

1. For each value of a person attribute (`department` by default) with enough people (5),
   the entitlements most of them (80 %) hold, with the share holding all of them.
2. Sets of two or more entitlements that enough people hold exactly alike.

Each run replaces the candidates nobody acted on. **Make a role** turns a candidate into a
draft role with its first version proposed: nothing changes until somebody else approves it.
From 0.8.0 the page shows the settings of the run you are looking at, and grouping by an
attribute nobody has is refused (400), naming the attributes people do have.

## Policies

A **policy** says what nobody should hold (**Policies**):

- **Separation of duties** (`sod`): one entitlement of the first set *with* one of the
  second, e.g. creating payments with approving them.
- **Rule** (`rule`): a CEL condition over the person. It reads `e` with these attributes:

| Attribute | What |
|---|---|
| `e.login`, `e.display_name`, `e.mail`, `e.status` | From the identity source |
| `e.<attribute>` | Every attribute the settings keep (`extra_attributes`), e.g. `e.employeeType` |
| `e.entitlements` | A list: what the person holds, as `<system>:<native id>` (`=<value>` for an attribute value), e.g. `"Directory:cn=vpn,ou=Groups,dc=x"` |
| `e.privileged` | The same, only privileged entitlements |
| `e.roles` | The roles the person holds, by name |

  For example `e.employeeType == "contractor" && size(e.privileged) > 0`. A condition that
  does not compile is refused when the policy is saved, with where. **Try it** shows how many
  people a policy would find, and up to 50 of them, without saving anything.

From 0.12.0 a separation-of-duties policy that names an entitlement the catalog does not have is
refused when it is saved (400). Before, it was saved and the unknown entitlement never matched
anybody. Policies saved earlier are not reported: check those that were made through the API. They
can still be changed and switched off.

What a person holds is **effective access**: what the inventory found on their accounts, and
open assignments the engine may not have carried out yet.

The **scan** runs after each complete inventory, every night, and on **Scan now**. A new
violation is **open**: its owner gets a task and mail (`governance.violation-opened` webhook
for high and critical policies). One an unexpired exception covers is **excepted**; when the
exception runs out it is open again. One no longer found is **remediated**, and from 0.8.0 an
exception it had ends with it (`governance.policy.exception_ended`): the same access given
again later is a new violation.

**Disabling** a policy (from 0.8.0) closes its open and excepted violations, as remediated,
with the reason in `resolution` ("the policy was disabled"), and cancels their tasks; the risk
score counts violations of enabled policies only. Enabled again, the next scan finds anew who
violates it. **Changing** what a policy finds (its kind, sets or condition) ends the exceptions
granted for what it found before; a change of its name, owner or severity does not.

The owner (on **My policy violations**; from 0.8.0 also the members of a workgroup that owns
it, and whoever the owner forwards their tasks to) or a governance administrator either
**removes access** (**Remove access**: each entitlement chosen is removed as a certification
revocation removes it) or **grants an exception** (**Grant an exception**) until a date, at
most the policy's longest exception, with a reason. Nobody excepts or remediates their own
violation; through an API token, the token's creator is who is checked. From 0.8.0 a
remediation removes only what the violation is about (403 otherwise): for a separation of
duties, one side of it is enough, and the dialog says where each entitlement came from; an
exception the violation had ends with the remediation.

From 0.8.0 **Policies** shows each policy's owner and its open violations, and
**Violations** shows the counts by state (`GET /api/v1/governance/violations/summary`), the
last scan, each violation's severity in words, and, for an exception, why it was granted and
by whom ("Exception until ..., granted by ...: ..."). A closed violation says how it was
resolved.

When access is **asked for**, the request is checked against every enabled policy the
person would newly violate. From 0.8.0 what the person "would hold" counts everything on its
way: what they hold, every open assignment (one that has not started yet included), and what
their other requests still ask for. So a conflict cannot be split over two requests, nor
hidden behind a start date in the future. The check runs again at the item's last approval,
where a blocking hit, or one that requires an exception this request did not ask for, fails
the item (see [Access requests](#access-requests)).

| The policy's setting | The request |
|---|---|
| Block | Refused, naming the policy |
| Warn | Goes ahead; every approver sees the warning |
| Require an exception | Gains an approval step for the policy's owner (a workgroup that owns it, or, with no owner, the default workflow's fallback approver); their approval grants the exception. Such a policy's owner cannot be cleared |

A role is checked by everything it expands to. Giving an assignment or a role directly that
would violate a policy is refused unless the call says `override_policy` with a reason,
recorded as `governance.policy.overridden`; the page shows the refusal, naming the policy, and
asks for the reason (**Give it anyway, because**). From 0.12.0 choosing another person or
entitlement clears the refusal and the reason. Up to 0.11.0 the reason typed for the first was sent
along with the next one, who then got the access without the page showing the policy: look through
the audit events `governance.policy.overridden` for reasons that do not fit. A policy deleted while an item waits at its
exception step leaves nothing to except: the step is skipped
(`governance.request.exception_dropped`). For a role's membership rule, see
[Membership rules](#membership-rules).

## Lifecycle

The projection notes what happens to each person: **joined**, **changed** (with each
attribute's old and new value), **left**, **returned**. Who counts as a leaver follows the
identity source's settings: someone whose status is no longer active, or, when everyone in the
view is active, someone removed from the view; from 0.8.0 the **Lifecycle** page says which.
**Lifecycle rules** (**Lifecycle**) act on these events, each once per event:

| Action | What happens |
|---|---|
| Review (for movers) | The person's (new) manager reviews the access they keep, in a one-person campaign of everything no rule gives; what is undecided after the grace period (14 days) is revoked. From 0.8.0 a mover with no manager gets a task for the governance administrators instead, and from 0.12.0 so does one whose manager is terminated. From 0.12.0 the review covers only the person who moved: with several engines or views, another person with the same login was reviewed too, and lost access when nobody decided |
| Tell the manager (for joiners) | Once the person has an account and nothing of theirs is pending, or after a day, their manager is mailed the accounts by system and what is still being set up. Never a password |
| End assignments (for leavers) | Every assignment ends, each recorded as `governance.assignment.revoked`, except an emergency termination's own (only **Reinstate** ends those). From 0.8.0 the requests still waiting for approval for the person are cancelled. The person's open tasks go to their manager (undecided review items to the manager's own task of the campaign, never to their subject; an approval only where the manager may approve, and from 0.12.0 a violation never to the person it is about), or to the governance administrators, from 0.12.0 also when the manager has left, is inactive or is terminated (before, nobody noticed such tasks); whatever they owned (entitlements, systems, policies, a workflow's fallback) gets a task for a new owner |
| Offboard in the RSA portal (for leavers) | The person's SecurID account is disabled and each token asked back; the run finishes when the portal's webhooks say every request is done. See [SecurID tokens and certificates](#securid-tokens-and-certificates) |
| Offboard in CertAlert (for leavers) | A task for the governance administrators lists the person's unexpired certificates to have revoked by the CA and the servers that need a new point of contact |

A rule may have a condition: CEL over the person as `e`, and for a change
`e.previous_<attribute>` too. For example a mover rule on **changed** with
`e.department != e.previous_department`. Every installation starts with one rule: leavers'
assignments end. **What they did** lists each run. Events are handled every 30 seconds, in
batches, leavers' before the rest, so a leaver never waits behind a crowd of joiners;
events no enabled rule triggers on are set aside at once. From 0.8.0 an action that fails is
not tried again, so it also opens a task for the governance administrators naming the person,
the rule and the error. An offboarding whose product is removed while it waits fails, saying
so.

A person who **returns** gets back what rules give (with roles); access they had asked for is
not restored: they ask again.

### Emergency termination

**Terminate** on a [person's page](#people) acts everywhere at once. From 0.11.0 it is for an
administrator or governance administrator **of everything**: a termination reaches systems outside
any [scope](#delegated-administration), so one on a scope is not offered it and is refused (403).
The dialog shows **What the hold reaches** before anything is done: how many assignments end, and
each system and emergency action, with who acts there (this engine, another engine, or its owner by
hand). It needs a reason and the person's login typed out, and when that list has changed since it
was shown, nothing is done and it is shown again (409). In one transaction:

- every assignment ends (each recorded as `governance.assignment.revoked`), and group
  memberships found in place are revoked;
- for every governed publication of the engine the person comes from (from 0.8.0, whether or
  not an inventory has seen an account of theirs there), the engine is sent a `terminated`
  scope grant, which takes the person out of the publication's scope whatever its filter
  says, so the leaver policy applies (under a staged policy the account is disabled at once).
  A publication without a `grants` section refuses it, and that assignment reads failed, with
  the reason. From 0.11.0 the account is disabled and **kept** where the target can disable
  (Active Directory, an LDAP directory with a `profile`, SCIM, Entra ID), whatever the leaver
  policy says; other targets follow it. A publication of **another engine** that exported an
  account of theirs is told in the same way. Up to 0.10.2 it was skipped, for someone to act there
  by hand;
- from 0.11.0, an account that no engine can act on (a manual system's, or one that no engine
  exported) goes to the system's owner as a task and is named in the answer (`skipped_systems`),
  and each [emergency action](#what-a-termination-reached) goes to its owner;
- from 0.8.0 the person's open review, approval and fulfilment tasks move as a leaver's do,
  and the console sessions of the account with the person's login end (from 0.11.0 also those of
  every account an administrator linked to them); the answer says how
  many (`tasks_moved`, `sessions_ended`);
- it is recorded as `governance.identity.terminated` with the severity **alert**, and raises
  the webhook event `governance.identity-terminated`.

**While terminated** (from 0.8.0) the person is given no new access: not by hand, not by a
request approved late (the item fails), not by adoption, not by a role or a role's rule. Their
own pages (`/my`) refuse them (403), and so does anything that asks who an administrator is as
a person. New tasks that would be theirs go to the governance administrators. The leaver rule
does not end the termination when the identity source later reports the person gone, and the
termination's own assignments cannot be ended one by one (409, "Reinstate the person
instead").

From 0.12.0 no password is set for them either: no reset link is made (409), links mailed before
the termination stop working for good (410), their own reset and unlock are refused (403), and the
public password page answers 401 as for a wrong password, with the reason in the audit log. Up to
0.11.0 a terminated person could still get a new password these ways. This also holds for a console
account that has their login but is linked to somebody else, and after they are gone from the
identity source. Two limits remain: the public page recognises the login only in the form the
identity source uses, and a change sent in the very moment of the termination can still get through.

Access given in the very moment of a termination is ended by the governance clock at its next pass
(from 0.12.0). It looks back 24 hours: what an earlier version left with a terminated person has to
be ended by hand.

**What it does not do:**

- **Sign-in and API tokens.** The console does not refuse the account's next sign-in, nor
  revoke the API tokens the person created. Revoke them where the account lives: disable it at
  the identity provider or directory the console signs people in with, so that it no longer
  maps to a console role, or, for an account kept in the console, disable it on **Users** and
  revoke its tokens on **Integrations**. Until then the person can sign in again, and is
  refused on their own pages. An [emergency action](#what-a-termination-reached) (from 0.11.0) gives this
  to somebody by name each time.
- **The connected products' offboarding.** The RSA portal and CertAlert offboarding is a
  lifecycle action of the leaver rule: it starts when the identity source reports the person
  gone, not at the termination, and there is no console action to start it sooner for one
  person. When it cannot wait, do it in the products: in the RSA portal, disable the user and
  ask for their tokens back; for CertAlert, have the CA revoke the person's unexpired
  certificates, and give their servers a new point of contact. The person's page lists their
  tokens and certificates.

**Reinstate** ends the `terminated` grants: the engine brings the accounts back as it does for
a rehire, with only the access that is active and approved then. Assignments that ended with the
termination stay ended, and an account whose reason ended meanwhile (an expired grant, a
[relationship](relationships.md) that ended) does not come back. Nobody reinstates themself
(403).

#### What a termination reached

From 0.11.0 the person's page has a card **Emergency hold**, which stays as **Last emergency hold**
once the person is reinstated. It lists each system and emergency action with how it stands:

| Result | Means |
|---|---|
| Pending | Sent to the engine and not answered, held there, or applied and not read back since |
| Confirmed | An inventory that started after the engine applied it found the account disabled, locked or gone |
| Failed | The engine refused or failed it, or the target still shows the account enabled |
| No account | Read back: the person has no account there |
| Owner's task | A task for the system's or the action's owner; done once they say so, shown as **Done (their word)** |
| Unknown | The engine has not answered, or the target does not say whether the account is enabled |

Nothing is confirmed from a command sent. **Run an inventory of each system after a termination**:
until then the card says how many systems are not confirmed. Owners find their part on **My tasks**
under **Emergency holds** and press **Mark done**; an administrator of everything can do it for
them on the card.

**Emergency actions** are what a termination needs where no engine writes: tokens, certificates, an
external identity provider, an application the console does not manage. Each has a name, a kind
(`token`, `certificate`, `idp` or `application`), instructions and an owner, a person or a
workgroup, and is given to its owner at every termination. They are kept through the API
(`/api/v1/governance/emergency-actions`); no page sets them up. The console does none of them
itself.

A publication must have a `grants` section for the engine to take the grant (see
[Setting a publication up for grants](#setting-a-publication-up-for-grants)).

### Contractors

Contractors are often not in the HR system. The [Directory Services
Portal](../directory-services-portal/configuration.md#entry-expiry) can keep their records in a
container, with an end date and a sponsor who is told before the end and can extend it; syncd
reads the container as a source and ends their accounts on the date with `effective_until`.
`examples/contractors-from-ldap.yaml` in syncd shows the configuration.

## Manual systems and tickets

Some systems syncd does not write to: an application without an API, a mainframe, a SaaS
product an administrator changes by hand. Add one as a **manual system** (**Settings and
systems** → **Add a system**, kind manual), with an owner and, optionally, a ticket system;
from 0.8.0 both can be changed later with **Edit**.

### Importing accounts

**Import CSV** on the system reads a file with a header row and one row per account (or per
account and entitlement):

| Column | |
|---|---|
| `account` | The account's name in the system: required |
| `login` | The person's login, to link the account (never over a link made by hand). Of several people with the login, an active one, the same at every import |
| `state` | `enabled`, `disabled`, `locked` or empty |
| `entitlement` | What the account holds; several split by `;`. An entitlement of the catalog with the same name in another case is that entitlement. Without this column, who holds what is left as it is |
| anything else | An attribute of the account, which correlation rules can match |

```csv
account,login,state,entitlement,department
jdoe,jdoe,enabled,Payroll Admin;Viewer,Finance
svc-batch,,disabled,Batch,
```

An import is an inventory run: what is in the file is upserted, and accounts, entitlements
and holdings that are not are marked gone, unless that would be too much of what is known: more
than the system's limit of the known accounts (20 % by default) are not in the file, or, from
0.12.0, the file has an `entitlement` column and nobody in it holds anything while 20 or more
holdings were known. Then nothing is marked gone, no removal task is completed and the run is
`suspect`; the page says which of the two it was, and the API's answer gives it as `reason`. A file
that names other entitlements than those known is not held back (see
[The entitlement catalog](#the-entitlement-catalog) for the limit). Files up to 64 MiB and 200,000 rows; the API takes the file
as a `text/csv` body, so a script or a scheduled job can send it. From 0.10.0 the file is read a
record at a time, and is refused (400, naming the line) past 1,000 columns, at a row with more
fields than the header, or past 4,000,000 attribute values and entitlements held in all; the
largest file accepted takes about 700 MiB of the console's memory while it is read. Behind
nginx, the shipped file takes such an import up to 64 MiB from 0.10.0 (see
[nginx in front of the console](install.md#nginx-in-front-of-the-console)); behind
ingress-nginx, set `proxy-body-size` (see [Reaching the console](install.md#5-reaching-the-console)). An import that fails while
the catalog is written leaves it as it was.

From 0.8.0 the **Import into <system>** dialog reads the file first and imports nothing until
you press **Import**: it shows the accounts in the file, those known now, how many would be
marked gone (naming the first ten) and the entitlements named, and says when the file has no
entitlement column. When known accounts are missing from the file, the button says so
(**Import, marking N accounts gone**): if the file is partial, choose the whole export
instead. The preview compares the first 5,000 known accounts, the import all of them; from 0.12.0
the dialog says "Over" and "At least" where there are more. **Download a sample CSV** gives the columns.

### Tasks

Access granted on a manual system (by an administrator, an approved request, or a policy's
remediation) is a **task** for the system's owner, or for the governance administrators when
it has none: "Give Payroll Admin to jdoe in Payroll". From 0.8.0 it also goes to the
administrators when the owner is the person the access is for, or has gone or is terminated;
open tasks follow a new owner. Access ended is a task to remove it; ending access whose task to
give it is still open cancels that task. The owner sees their tasks on **My tasks** and marks
each done, with a note; the assignment becomes active and the request completes. Nobody
completes a task about their own access (403): someone else, a ticket or an import does.

From 0.12.0 a task for access that starts later says so: its title ends with `from YYYY-MM-DD`
(UTC). It is still made as soon as the access is approved, and **completing it early makes the
access active early**, so whoever does the work has to keep the date.

When the last two grants of the same access ended at the same moment, nobody was asked to remove it
(up to 0.11.0). From 0.12.0 the removal is asked for; access missed before shows as unexplained
after the next import. Tasks that an earlier version left with a manager who has left or is
terminated are not moved: complete them on **Fulfilment**.

The next import that finds the change made also completes the task: an add once the person
holds the entitlement. From 0.8.0 a removal is completed by an import only on evidence: the
import swept what is held (a complete run of a file with an `entitlement` column), the person
has an account of the system linked to them, and none of their accounts still holds the
entitlement. **Fulfilment** lists every task.

### Ticket systems

With a **ticket system** on the system (**Fulfilment** → **Add a ticket system**), each task is
also opened as a ticket within a minute:

| Kind | Settings | Done when |
|---|---|---|
| ServiceNow | The instance URL, the **Table** (`sc_task`), **Done when the state is**, a user and password or an OAuth token | The ticket's state is one of the done states |
| Jira | The site URL, the project key, the issue type (Task), an account email and API token (Cloud) or a personal access token (Data Center) | The status category is Done, and neither the resolution nor the status says the work was not done |
| Webhook | The receiver's URL and a signing secret | The receiver completes the task through the API |

**A ticket closed without the work done** does not complete its task (from 0.8.0): the task
stays open and says so ("closed without the work being done"), for its assignee to do the work
and complete it, or have the ticket reopened. What counts depends on the table:

| ServiceNow table | Done | Closed without the work |
|---|---|---|
| `sc_task` and the other task tables | 3 (Closed Complete) | 4 (Closed Incomplete), 7 (Closed Skipped) |
| `incident` | 6 (Resolved), 7 (Closed) | 8 (Canceled) |

Those are the defaults of an adapter that sets no done states (on `incident`, 3, On Hold, used
to count as done). An adapter's own done states replace them, and a state listed there counts
as done. From 0.8.1 the page's **Done when the state is** and **Not done when the state is**
fields start empty ("The table's defaults") and an empty field saves nothing, so the table's
defaults apply (#198). In 0.8.0 the first started at `3, 6, 7` and saved what it showed, so on
a task table 7 (Closed Skipped) completed the fulfilment task: after upgrading, clear the field
of an adapter saved from 0.8.0's page, unless you meant those states. In Jira, a done
status whose resolution or name is Won't Do, Won't Fix, Rejected, Declined, Cancelled,
Duplicate, Cannot Reproduce, Incomplete, Not Done or Abandoned is not done.

**When the task ends first** (from 0.12.0). Up to 0.11.0 the ticket of a task that was cancelled, or
completed in the console or by an import, stayed open and said nothing, so the help desk could
still give access that had been withdrawn. Now the ticket is told:

| | The task was withdrawn (cancelled) | The task was done in the console or by an import |
|---|---|---|
| ServiceNow | The record is closed as not done, with a note: the first of `mapping.not_done_states` (by default 8 on `incident`, 4 on the task tables) that `mapping.done_states` does not also name. If no such state is left, it only gets the note | The record is closed as done with `mapping.resolve_state` (by default 6 on `incident`, 3 on the task tables) |
| Jira | The issue gets a comment and stays open | The issue gets a comment, and is closed only when `mapping.close_transition` names a transition's id |
| Webhook | The receiver gets a signed `POST` of the type `governance.fulfilment-task-withdrawn` | Nothing: the receiver completes tasks itself |

- A withdrawn task's ServiceNow or Jira ticket is read until it is closed, for 30 days at most. If
  it is closed **as done** all the same, somebody gave the access, and the console makes a task to
  remove it (`governance.fulfilment.given_after_withdrawal`).
- **The ServiceNow and Jira accounts need more rights** than for creating and reading: to change the
  ServiceNow record (`PATCH`), to comment on the Jira issue, and to move it where
  `close_transition` is set. Without them the task still ends, the ticket stays as it is, the task
  on **Fulfilment** shows the error, and the console tries again every ten minutes for 30 days. An
  adapter also used for [escalations](service-desk.md#escalation-tickets-from-090) has these
  rights already.
- `mapping.resolve_state` and `mapping.close_transition` are set through the API; the page has no
  field for them.
- Tickets of tasks that ended before the upgrade are not told. Look through the open tickets of
  tasks that were cancelled lately. To have the console tell one, set `ticket_checked_at` of its row
  in the database table `gov_task` to `NULL` within 30 days after the task ended.
- A Jira issue or a webhook receiver is not told when the creation of the ticket was never
  answered. ServiceNow is asked for the record first.

ServiceNow and Jira tickets are read back every ten minutes; a ticket done completes its task
and the request. From 0.12.0 the ticket systems take turns in a pass, so that one that does not
answer no longer holds up the others. A webhook receiver gets a `POST` signed as [webhooks](webhooks.md) are
(`X-Syncd-Signature`), with `type: governance.fulfilment-task` and the task (from 0.12.0 with
`task.starts_at` and `task.ends_at`; a ticket's text says "Not before" and "Until"); it may answer
`{"id", "url"}` to show its ticket on the task. Ticket systems are held to the same address
rules as webhooks (`https://` only, no private addresses unless allowed). Credentials are
encrypted with the console's master key and never shown again. From 0.8.0 a change of a ticket
system's address or kind must give its credentials again (400), so stored credentials never
follow a changed address, and a webhook adapter without a signing secret sends nothing. From 0.12.0
the page wants a user with its password, and an email with its token, together or not at all: typing
only a renewed one replaced the working pair with half of it. A Jira token without an email has to
be ticked as a personal access token. The API still takes what it is sent. A
ticket that cannot be opened keeps its error on the task and is tried again ten minutes later;
one adapter that cannot be loaded fails its own tasks, not the others'. After a failed try, and
from 0.12.0 before every ticket (one more read request each),
ServiceNow is first asked for a record with the task's id as its correlation id, so a ticket
the failed try made is not made twice, and the webhook receiver is told it is a retry
(`task.retry`); Jira has no such field, so a second issue can still be made there.

The ServiceNow and Jira adapters follow those products' documented APIs and are tested
against stand-ins; try them against your instance before relying on them, and add any field
your instance requires (an assignment group, a component) under the adapter's `fields`
mapping.

## Risk, access search and reports

**Who held what, when.** Each inventory run records when it first sees a membership and
when a complete run no longer does, so a membership has one spell per time it was held.
The **Access search** page (`/governance/search`, `GET /api/v1/governance/search/access`)
answers "who holds this entitlement" and "what did this person hold on that date" from
the same filters: person (login or id), entitlement, system, explained or not, and a
time (now when empty).

!!! note "A past answer is as precise as the inventory's schedule"
    With the default daily inventory, a membership held for two hours between two runs
    is not recorded, and one removed in the morning reads as held until the next run.
    Run a system's inventory more often (its interval, from 5 minutes) where that
    matters. The person shown for a past holding is the account's link now.

**Risk.** Each entitlement has a risk from 0 to 100: 80 when privileged and 10 when not,
unless set on the entitlement (Catalog) or by the entitlement import. Each person has a
score, the sum of four parts up to a cap, recomputed nightly and whenever the weights
change (**Risk** page, `/governance/risk`):

| Part | Default weight |
|---|---|
| What the person holds | 25 % of the sum of the risks of the entitlements held |
| Open policy violations | 5, 10, 20 or 40 points each, for a low, medium, high or critical policy (from 0.8.0, enabled policies only) |
| Access nothing explains | 5 points per holding |
| Access no review kept within 365 days | 2 points per holding (from 0.8.0 a keep counts only when a reviewer decided it, not when a close kept an item nobody decided) |
| Cap | 100 |

Access a rule decides counts in neither of the last two. A [person's page](#people) shows
the four parts. The score puts the riskiest people first in a
reviewer's queue (by their score when the campaign started), is shown to approvers with its
parts, and can scope a campaign ("Risk score above").

**The entitlement import** (`POST /api/v1/governance/entitlements/import`, CSV) describes
entitlements the catalog already holds, in bulk: columns `system` and `entitlement` (its
native id) and `value` find it; `display_name`, `description`, `owner` (a login),
`privileged`, `requestable` (yes or no) and `risk` (0 to 100, or `default`) change it; an
empty cell changes nothing. A file with an error changes nothing; rows naming an
entitlement the catalog does not hold are listed.

**Service accounts.** On the Catalog page, an account nobody owns can be marked a service
account and given an owner (`PATCH /api/v1/governance/accounts/{acid}`), which the Service
accounts report lists.

**Reports.** Ten reports of the catalog, as CSV, Excel or PDF, from the **Governance
reports** page (`/governance/reports`) or on a schedule from the **Reports** page. From 0.10.0
at most two are built at once for people asking on the page or the API: a third is answered
503 ("2 governance reports are being built; try again in a moment"). From 0.12.0 a report of more
than 20,000 rows is refused as PDF (400: take CSV or Excel), and a scheduled file stops at 15 MB, a
PDF also at 20,000 rows, and says that it was cut (see
[Reports and data quality](reports-and-data-quality.md)). Each
download is recorded as `governance.report.exported`, and holds at most
`CONSOLE_EXPORTS_MAX_ROWS` rows (200,000 by default; a capped file carries
`X-Syncd-Truncated: true`). The certification status report takes `campaign` (one
campaign's rows), and it and the request and provisioning history reports take `days` (the
last so many days). From 0.8.0 the request history includes requests for roles. Their
columns are listed under
[Governance reports](reports-and-data-quality.md#governance-reports).

**The summary.** `/governance` shows people, unlinked accounts, unexplained access,
open violations by severity, campaigns in progress and how much is decided, approvals
past their timeout, failed grants and high-risk people, with their daily trend and the
ten riskiest people. Each count leads to the page where it is handled. The counts are served
from the last measurement, at most about five minutes old, and the page shows when they were
counted ("As of ..."; `measured_at` in the API). A failed grant is one of an open assignment
the engine failed or refused, or a removal that failed or got no answer. From 0.8.0 a
governance administrator on a scope sees the counts of their scope only ("Counts of your scope
..."; `scoped` in the API), and no trends, which are kept for the whole organisation only. The
Overview also holds the [setup checklist](#the-setup-checklist) and the notice of
[people without an identity source](#when-an-identity-source-changes). The identity source and
systems are on **Settings and systems** (`/governance/settings`).

## SecurID tokens and certificates

Governance connects to the [RSA Operations Portal](../rsa-operations-portal/index.md) and
[CertAlert](../cert-alert/index.md) (**Connected products**, `/governance/products`). Each
needs its https address and an API token; the portal also the secret of its webhook. Both are
encrypted with the console's master key and never shown again. From 0.8.0 a change of a
product's address or kind must give the token again (400), so a stored token never follows a
changed address. The page and the lifecycle rules that use a product refer to each other. **Test** checks that the product answers and takes the token. *A person's key in the
product* says what to look them up by: `login` (the default), `mail` or a projected
attribute.

| Product | Token | What governance asks |
|---|---|---|
| RSA Operations Portal | an API token with `users:read`, `users:status`, `tokens:unassign` | a person's tokens; disable their account; take each token back |
| CertAlert | an API token with `people:read`, `certificates:read` | the person, their certificates, the servers they are point of contact for (`GET /api/v1/servers?pocUserId=`) |

A person's tokens (serial, enabled, disabled or lost, expiry) and certificates (subject,
revocation status, expiry) show on their [page](#people) and on their own **My access** page.
CertAlert is read for the first 20 matches of a person's certificates. They are read from the products again after five minutes.

For leavers, add a lifecycle rule on **left** with the action `rsa_offboard`,
`certalert_offboard`, or one rule of each:

- **RSA portal**: governance disables the account and asks for each token back, citing the
  lifecycle run as the ticket. The portal turns these into help-desk requests; the tokens
  show *unassignment requested*. Point the portal's webhook at
  `https://<console>/api/v1/governance/ingest/rsa` with the same secret as the product (see
  [the portal's webhooks](../rsa-operations-portal/webhooks.md)): its `user.disabled`,
  `token.unassigned` and `token.deprovisioned` events complete the requests, and a rejected
  or failed request fails the offboarding. An event signed with any other secret, or more
  than five minutes old, is refused (401); each event is taken once, and from 0.8.0 so is
  each signed message, whatever event id it is sent under.
- **CertAlert**: CertAlert neither revokes certificates nor changes servers' points of
  contact, so governance opens one fulfilment task listing the unexpired certificates and
  the servers, for an administrator to act on.

The run shows *waiting* until every offboarding is complete. The offboardings are listed on
the Connected products page. From 0.8.0 a step that fails for a passing reason (the product
does not answer, or answers 5xx, 429 or 408; for CertAlert, any failure) is tried again five
minutes later, then ten, and so on, up to five tries, going on from the help-desk requests the
earlier tries made; the offboarding fails after the last. A user the portal does not know
leaves nothing to disable, and the offboarding completes.

The offboarding starts with the leaver rule, when the identity source reports the person gone.
An [emergency termination](#emergency-termination) does not start it.

## Delegated administration

**Workgroups** (`/governance/workgroups`) are teams. A workgroup can own a system, an
entitlement, a role or a policy in place of a person (**Change the owner**, or
`POST /api/v1/governance/owner`); a person named the owner later, on any page, takes it over
from the workgroup. From 0.10.0 only an administrator on everything names a workgroup the owner:
a governance administrator on a scope is refused (403), and the owner forms offer them no
workgroup and show one that already owns something read-only. Naming a person was already held
to the scope. From 0.8.0 **Workgroups** shows what each workgroup owns. A step that asks
the owner then asks the team, as does a step whose approver is a workgroup: every member sees
the approval, the first to decide settles it and is recorded as the approver, and a member who
asked for the access, submitted the request, or whom it is for, is refused (403) whether they
approve, reject, claim it or hand it to someone else: another member decides. An approval a
member released is the team's again and names nobody until a member decides it. An approval
past its time that no member decided goes to the fallback approver. Deleting a workgroup hands
its waiting approvals to the member who had taken each, or to the fallback approver, and is
refused (409) when there is neither. Fulfilment tasks of a system a team owns, and violation
tasks of a policy it owns, are the team's: a member **claims** one, which takes it off the
others' lists, and can **release** it. Reviews go to one person: the workgroup's owner reviews
what the team owns.

**While I am away** (`/my/delegation`): a person forwards their new tasks to someone until
a date (at most a year). Approvals, fulfilment and violation tasks made meanwhile go to the
delegate and show whose they were; one about the delegate's own access stays with the
person. Review tasks are not forwarded. From 0.8.0 the page says what forwarding is in place
("Your new tasks go to ... from ... until ...") and what it covers.

**Governance scopes** (`/governance/scopes`) limit a governance administrator to some
people (a CEL filter, such as `e.department == "Finance"`, refreshed after each projection)
and some systems. Give the role on the **Users** page as `governance_admin` on a governance
scope (in role maps, `governance_admin@governance:finance`). From 0.8.0 such an administrator
has **Governance** in the navigation (0.7.1 locked them out of the governance pages), and the
section navigation says which scopes their role covers. They are held to the scope on every
route:

- **A scope is its people and its systems together** (from 0.8.0). What is about a person and
  a system (an assignment, a holding, an item of a request, a linked account, a role given:
  every entitlement it expands to) needs both inside one and the same scope. An administrator
  of Finance in the directory sees a Finance person, but not what that person holds or is
  given in Payroll; one holding two scopes reaches each scope's people in that scope's
  systems, not one scope's people in the other's. Lists and reads leave out the rows of a
  system outside the scope. Terminating and reinstating a person is not for an administrator on a
  scope at all (403, from 0.11.0): it reaches every system.
- **Lists and totals are of the scope** (from 0.12.0). The members of a role, the catalog and the
  requests were cut to their limit before the scope was applied, so a list could be empty although
  there was more; the parallel-run report counts only the people of the scope. The members of a
  role (5,000) or of an entitlement (10,000) and the catalog of the API (200 roles, 500
  entitlements) are still cut, and the answer then has the header `x-syncd-truncated: true`.
- **404 outside the scope**: people (and what they hold), their relationships (from 0.11.0),
  their assignments, accounts, systems, entitlements and their members, requests, fulfilment
  tasks, violations, role members, the list of portals reporting changes, lifecycle runs, the
  access search, the parallel run and the dashboard's riskiest people. An owner or a person
  named in a change who is outside the scope answers 404 too, and a person named by login who
  is outside it is answered as a login nobody has; from 0.10.0 also a requester named by login
  (`on_behalf_of`) when the person the access is for is named by id. From 0.10.0 a remediation
  refused because an entitlement is outside the scope does not name it.
- **What the scope does not hide** (accepted in 0.10.0, SEC-011): the separation-of-duties
  check counts what a person holds in every system, so its refusal (409, "it would violate the
  policy ...", on an assignment, a role given or a request's approval) can tell a scoped
  administrator that one of their people holds, or is being given, the other side of a policy
  in a system outside the scope. Narrowing the check to the scope would let a conflict through.
- **403, whatever the scope**: what has no scope of its own or reaches everyone. Campaigns
  and changes to campaign definitions (campaigns' reads included), the administrators'
  tasks, changes to roles (versions, rule simulations, role mining), policies (simulations
  and scans too), workflows and lifecycle rules, registering a system and the list of engines
  to register one for, imports (a system's CSV, the entitlement import), adding a portal that
  reports changes (from 0.8.0), ticket systems, connected products, workgroups and scopes,
  relinking people without a source, the governance reports, and the risk settings and
  scoring; from 0.11.0 also terminating and reinstating, and the emergency actions.

Definitions (roles, policies, workflows, lifecycle rules, campaign definitions, products)
are still listed to a scoped administrator. From 0.8.0 the dashboard's counts are of the
administrator's scopes (before, they were across every scope).

**Identity sources**: besides the settings' own (named `primary`), an admin can add other
engines' or views' people (`/api/v1/governance/identity-sources`). Each is projected on its
own; one person in two sources is two people. What happens when a source changes is in
[When an identity source changes](#when-an-identity-source-changes).

## API

From 0.12.0 a `PUT` of a policy, a lifecycle rule, a workgroup or a governance scope takes an
optional `was` (the same fields as they were read) and answers 409, changing nothing, when somebody
else saved meanwhile (see [Two people, one change](#two-people-one-change)).

| Method and path | Who | What |
|---|---|---|
| `GET /api/v1/governance/settings` | governance readers, `governance:read` | The identity source |
| `PUT /api/v1/governance/settings` | admins | Change it. From 0.8.0 an empty `status_attribute` is accepted, and means that everyone in the view is active |
| `GET /api/v1/governance/settings/status` | governance readers | New in 0.8.0. Whether the identity source is set up, the people read (active and gone), the last pass and a pass held back by the gone limit |
| `POST /api/v1/governance/settings/check` | admins | New in 0.7.1. Check identity-source settings against the engine and preview five people: `findings` (`field`, `level`, `message`) and `sample`. Nothing is saved |
| `GET /api/v1/governance/engines/{id}/schema` | governance administrators, `governance:write`; not one scoped to part of the people (403) | New in 0.7.1. What the engine's running configuration offers: its views and their attributes (`origin`, `sources`, `sensitive`, `multi_valued`, `reference`), and its publications (`target`, `target_type`, `attributes`, `grants`). Names only, never a value; 503 when the engine cannot be reached or runs no configuration |
| `GET /api/v1/governance/engines` | governance administrators on everything, `governance:write` | New in 0.8.0. The registered engines, ids and names only, to register a system or an identity source for |
| `GET /api/v1/governance/identities`, `/identities/{gid}` | governance readers | People (`q`: the start of a login, name or mail; `status`, `min_risk`, `after`: the opaque `next_after` of the page before, `limit` up to 500), with their risk score and its parts. From 0.10.0 `sort` (`login`, the default, `name`, `manager` or `risk`) and `order` (`asc`, the default, or `desc`) order the whole list; `after` must come from a request with the same `sort` and `order` (400, "after: not a cursor this API gave", otherwise) |
| `GET`, `POST /api/v1/governance/systems` | readers; writers, `governance:write` | Systems; from 0.8.0 with `owner_name` and `workflow_id` |
| `GET`, `POST /api/v1/governance/entitlements` | readers; writers | Entitlements. `GET` answers a page, `{entitlements, next_after}` (`system`, `q`, `ids` up to 500, `requestable`, from 0.8.0 `workflow` and `privileged`, `after`, `limit` 1 to 500, 100 by default), not a list; from 0.8.0 each with `owner` (a person's or a workgroup's name) and `owner_workgroup_id`. From 0.10.0 `sort` (`system`, the default, `name`, `owner`, `requests` or `risk`) and `order` (`asc` or `desc`), with `after` from a request with the same two |
| `GET`, `POST /api/v1/governance/assignments` | readers; writers | Assignments (`identity`, `open`, from 0.8.0 `entitlement`); from 0.8.0 with `ended_at`, `ended_by`, `end_reason` and `origin_name`. Creating one for a terminated person is 409 |
| `POST /api/v1/governance/assignments/{aid}/end` | writers | End one, with a reason. From 0.8.0, 409 for an emergency termination's own assignment ("Reinstate the person instead") |
| `GET /api/v1/governance/accounts` | readers | Accounts found (`system`, `identity`, `link`, `kind`, `gone`, `after`, `limit`; `q`: the start of the account's name or of its DN's first value, any part of the name with `identity`) |
| `PATCH /api/v1/governance/accounts/{acid}` | writers | An account's kind (`person`, `service`, `unknown`) and a service account's owner |
| `POST /api/v1/governance/accounts/{acid}/link`, `/unlink` | writers | Link an account to a person by hand, or unlink it |
| `PATCH /api/v1/governance/entitlements/{eid}` | writers | Describe an entitlement: name, description, owner, privileged, requestable, risk (`risk_default` to go back) |
| `POST /api/v1/governance/entitlements/import` | writers | Describe entitlements in bulk, from CSV |
| `GET /api/v1/governance/search/access` | readers | Who holds what, now or `at` a past time (`entitlement`, `identity`, `system`, `explained`, `cursor`, `limit`) |
| `GET`, `PUT /api/v1/governance/risk/settings`; `POST /api/v1/governance/risk/score` | readers; writers | How the risk score is made; score everyone now |
| `GET /api/v1/governance/dashboard` | readers | The summary: counts as last measured (`measured_at`, at most about five minutes old), daily trend (`days`), the riskiest people. From 0.8.0 a governance administrator on a scope gets the counts of their scope only, with `scoped` |
| `GET /api/v1/governance/reports`; `GET .../reports/{report}?format=csv\|xlsx\|pdf` (`campaign`, `days`) | readers | The governance report set, and one report as a file |
| `GET /api/v1/governance/entitlements/{eid}/members` | readers | Who holds it, explained or not |
| `GET /api/v1/governance/identities/{gid}/access` | readers | What a person holds everywhere |
| `POST /api/v1/governance/systems/{sid}/inventory` | writers | Run a system's inventory now. From 0.10.0 recorded first as `governance.inventory.requested`, with the caller |
| `GET /api/v1/governance/inventory-runs` | readers | Inventory runs, newest first |
| `POST /api/v1/governance/assignments/adopt` | writers | Adopt up to 1,000 holdings found in place |
| `POST /api/v1/governance/assignments/adopt-all` | writers | Adopt every unexplained holding a filter selects (`system_id`, `identity_id`, `entitlement_id`, with a `reason`) |
| `GET`, `POST /api/v1/governance/campaign-definitions`; `PUT`, `DELETE .../{did}` | readers; writers | Campaign definitions |
| `POST /api/v1/governance/campaign-definitions/{did}/preview` | readers | What a campaign would hold now |
| `GET`, `POST /api/v1/governance/campaigns`; `GET .../{cid}`, `.../{cid}/reviewers` | readers; writers | Campaigns; starting one answers `202` with a `draft`; one campaign, and its progress by reviewer a page at a time |
| `POST /api/v1/governance/campaigns/{cid}/reassign`, `/close`, `/sign-off` | writers | Move a reviewer's items, close, sign off |
| `GET /api/v1/governance/campaigns/{cid}/report?format=csv\|xlsx\|pdf` | readers | The evidence report |
| `GET /api/v1/governance/tasks`; `POST .../tasks/{tid}/done` | readers; writers | The governance administrators' own tasks (not a team's or a person's). From 0.8.0 `done` answers 409, saying where, for a task settled elsewhere: a review task with undecided items, an approval, a violation |
| `GET /api/v1/my/reviews`, `/my/reviews/{tid}/items` | every signed-in role | The signed-in person's review tasks (from 0.8.0 with `apply_revocations` and `campaign_due_at`) and their items |
| `POST /api/v1/my/reviews/{tid}/decisions`, `/delegate`, `/complete`; `GET /api/v1/my/people` | every signed-in role | Decide, hand items to someone else, finish |
| `GET`, `POST /api/v1/governance/workflows`; `PUT`, `DELETE .../{wid}`; `PATCH /api/v1/governance/systems/{sid}` | readers; writers | Workflows (from 0.8.0 with `used_by`), and a system's workflow and owner. From 0.8.0 deleting the default workflow, or making it an ordinary one, is 409, and `PUT` of a workflow that does not exist is 404 |
| `GET /api/v1/governance/requests`, `.../{rid}`; `POST .../{rid}/override` | readers; writers | Requests, and overriding their approvers. From 0.8.0 a request reads with `requester_name` and `beneficiary_name`, and each approval with `approver_name`, `workgroup` and `due_at`; an override that comes during the last approval is 409 |
| `POST /api/v1/governance/requests`; `GET .../{rid}/state`; `GET /api/v1/governance/entitlements/lookup` | administrators, or `governance:delegate` | Asking on a person's behalf (`on_behalf_of`) |
| `GET /api/v1/governance/catalog`; `POST /api/v1/governance/requests`; `GET /api/v1/governance/requests/{rid}` | `governance:request` (a service-desk tool), or `governance:delegate` | What can be requested; asking on a person's behalf with a ticket; reading back its own requests ([Service-desk integration](service-desk.md)) |
| `GET /api/v1/scim/v2/Users`, `/Groups`, ... | `governance:read` | People and roles over SCIM 2.0, read-only ([API reference](api-reference.md#scim-20-read-only)). `meta.lastModified` is when the person's data last changed; a group's members come at most 10,000 to a response (more is refused, `tooMany`), and `excludedAttributes=members` leaves them out |
| `GET`, `POST /api/v1/governance/ingest-sources`; `POST /api/v1/governance/ingest/dsp` | readers, writers on everything (from 0.8.0 a scoped one gets 403); the portal's signature | Portals reporting group changes |
| `GET /api/v1/my/catalog`, `GET`, `POST /api/v1/my/requests`, `GET .../{rid}`, `POST .../{rid}/cancel` | every signed-in role | Asking, and one's requests |
| `GET /api/v1/my/approvals`, `POST .../{tid}/approve`, `/reject`, `/delegate`; `GET /api/v1/my/team` | every signed-in role | Approving, and a manager's team. From 0.11.0 `/my/team` answers a page of at most 500 reports (`limit`, `after`; the next page's start in the header `x-syncd-next-after`), and `member` asks for one report. From 0.8.0 each approval task has `decision`, `decided_by`, `decided_at`, `comment`, `item_state`, `item_step` and `risk_cap`; an approval that fails the item answers 200 with `item_state: "failed"` and a `detail`; the second of two approvers deciding one step at once gets 409. A team member has `assignments` |
| `GET`, `POST /api/v1/governance/policies`; `PUT`, `DELETE .../{pid}` | readers; writers | Policies |
| `POST /api/v1/governance/policies/simulate`, `.../{pid}/simulate` | readers | Whom a policy would find, writing nothing |
| `POST /api/v1/governance/policies/scan` | writers | Scan now |
| `GET /api/v1/governance/violations`; `POST .../{vid}/remediate`, `/exception` | readers; writers | Violations (`policy`, `state`, `severity`, `identity`); from 0.8.0 with `resolution`, `exception_reason` and `exception_by`. A remediation naming access the violation is not about is 403 |
| `GET /api/v1/governance/violations/summary` | readers | New in 0.8.0. The violations counted by state and by policy, the last scan and how many policies are on, for the people the caller governs |
| `GET /api/v1/my/violations`; `POST .../{vid}/remediate`, `/exception` | the policy's owner | Their policies' violations |
| `GET`, `POST /api/v1/governance/lifecycle-rules`; `PUT`, `DELETE .../{lid}`; `GET /api/v1/governance/lifecycle-runs` | readers; writers | Lifecycle rules and what they did |
| `POST /api/v1/governance/identities/{gid}/terminate`, `/reinstate` | writers | Emergency termination, with a reason; from 0.8.0 the answer has `skipped_systems`, `tasks_moved` and `sessions_ended`, from 0.11.0 also `other_engines`, `actions` and `incomplete`. From 0.11.0 for writers on everything only (403), with an optional `revision` from the preview (409 when what it showed has changed). Reinstating oneself is 403 |
| `GET /api/v1/governance/identities/{gid}/terminate/preview` | writers on everything | New in 0.11.0. What a termination would reach, changing nothing, with its `revision` |
| `GET /api/v1/governance/identities/{gid}/hold`; `POST .../hold/{tid}/done` | readers (a scoped one: their systems only); writers on everything | New in 0.11.0. What a termination reached, system by system; mark an owner's part done, never an engine's (400) |
| `GET /api/v1/my/hold-tasks`; `POST .../{tid}/done` | the system's or the action's owner | New in 0.11.0. Their part of terminations |
| `GET`, `POST /api/v1/governance/emergency-actions`; `DELETE .../{aid}` | readers; writers on everything | New in 0.11.0. The emergency actions given to their owners at every termination |
| `GET /api/v1/governance/identities/{gid}/relationships`; `POST .../{rid}/preview`, `/end` | readers; writers | New in 0.11.0. A person's relationships, and ending one early ([Relationships](relationships.md)). The pack is needed for reading them too |
| `GET /api/v1/governance/freshness` | readers | New in 0.12.0. When people and each system's accounts were read, and whether their engine got another configuration since |
| `GET /api/v1/governance/unsourced` | readers on everything | New in 0.8.0. The people no enabled identity source reads any more, and the changes that left them so |
| `POST /api/v1/governance/identity-sources/{isid}/relink-preview`, `.../relink` | writers on everything | New in 0.8.0. Who of them would be relinked to the source, changing nothing; then relink the `identity_ids` previewed (409 for someone who no longer matches, or comes from another engine) |
| `POST /api/v1/governance/identities/{gid}/mark-gone` | writers | New in 0.8.0. Mark a person without a source gone, with a reason; the leaver rules act. 409 for a person a source reads |
| `POST /api/v1/governance/systems/{sid}/import` | writers | A manual system's CSV (`text/csv`). From 0.10.0 refused (400, naming the line) past 64 MiB, 200,000 rows, 1,000 columns, a row with more fields than the header, or 4,000,000 attribute values and entitlements in all |
| `GET`, `POST /api/v1/governance/ticket-adapters`; `PUT`, `DELETE .../{aid}` | readers; writers | Ticket systems. From 0.8.0 a change of address or kind without the credentials is 400 |
| `GET /api/v1/governance/fulfilment-tasks`; `POST .../{tid}/complete` | readers; writers | Tasks of manual systems (`state`, `system_id`) |
| `GET /api/v1/my/tasks`; `POST .../{tid}/complete` | the system's owner | Their tasks |
| `GET`, `POST /api/v1/governance/roles`; `GET`, `PUT .../{rid}`; `POST .../{rid}/retire` | readers; writers | Roles; from 0.8.0 with `owner_workgroup_id` |
| `GET`, `POST /api/v1/governance/roles/{rid}/versions`; `POST .../versions/{ver}/approve` (`confirm_removals`), `/reject` | readers; writers | Versions: propose, approve (never one's own, nor one a reviewer narrowed: `contributors`), reject. From 0.8.0 a proposal that changes nothing is 409, as is approving any but the newest proposal, or one that would make people newly violate a blocking policy |
| `POST /api/v1/governance/roles/{rid}/simulate`, `.../versions/{ver}/simulate` | readers | Who a membership rule would add and remove, writing nothing |
| `GET`, `POST /api/v1/governance/roles/{rid}/members`; `POST .../members/{maid}/end` | readers; writers | Who holds a role (`all` for ended ones too; from 0.8.0 each with `excluded`); give it (`override_policy`), take it |
| `POST /api/v1/governance/role-mining`; `GET /api/v1/governance/role-candidates`; `POST .../{cid}/accept`, `/dismiss` | writers; readers | Role mining. From 0.8.0 grouping by an attribute nobody has is 400, naming the attributes people have |
| `GET /api/v1/my/identity`, `/my/access` | every signed-in role | The signed-in person, and what they hold |
| `GET /api/v1/my/password`; `POST /api/v1/my/password/reset`, `/my/account/unlock` | every signed-in role, within five minutes of a sign-in the identity provider proves fresh (`auth_time`, `AuthnInstant`) or a client certificate | Reset one's password, unlock one's account ([Password synchronisation](password-sync.md#forgotten-passwords-and-locked-accounts)) |
| `POST /api/v1/governance/identities/{gid}/password-reset-link` | the person's manager, or `reset_passwords` | Mail the person a single-use reset link |
| `POST /api/v1/password-reset/check`, `/password-reset` | anyone with the link | The public reset page |
| `GET`, `POST /api/v1/governance/workgroups`; `PUT`, `DELETE .../{wid}`; `POST /api/v1/governance/owner` | readers; writers on everything | Workgroups (from 0.8.0 with `owner_name` and `owns`), and who owns a system, an entitlement, a role or a policy. From 0.8.0 deleting a workgroup with approvals waiting and no fallback approver is 409. From 0.10.0 `owner_workgroup_id` on `POST /api/v1/governance/owner` from a governance administrator on a scope is 403 |
| `GET`, `POST /api/v1/governance/scopes`; `POST .../preview`; `PUT`, `DELETE .../{sid}` | readers; writers on everything | Governance scopes, and how many people a filter selects |
| `GET`, `POST /api/v1/governance/identity-sources`; `PUT`, `DELETE .../{isid}` | readers; admins | Identity sources other than the settings' own |
| `GET`, `POST /api/v1/governance/products`; `PUT`, `DELETE .../{pid}`; `POST .../{pid}/test` | readers; writers | Connected products (the RSA portal, CertAlert). From 0.8.0 a change of address or kind without the token is 400 |
| `GET /api/v1/governance/identities/{gid}/credentials` (`fresh`); `GET /api/v1/my/credentials` | readers; every signed-in role | A person's SecurID tokens and certificates |
| `GET /api/v1/governance/offboards` (`identity`) | readers | Leavers' offboardings in the products |
| `POST /api/v1/governance/ingest/rsa` | the portal's signature | The RSA portal's webhook |
| `GET`, `PUT /api/v1/my/delegation`; `GET /api/v1/my/team-tasks`; `POST /api/v1/my/tasks/{tid}/claim`, `/release` | every signed-in role | Forwarding while away; one's teams' tasks |

`DELETE /api/v1/engines/{id}` (administrators of everything) is refused (409) while governance
has records for the engine; see [Removing an engine](#removing-an-engine) and the
[API reference](api-reference.md#engines).

Writes need the Governance pack. Reads never do: what was recorded stays visible after
a license lapses.

## Audit

| Action | Category |
|---|---|
| `governance.settings.changed` | configuration |
| `governance.system.created`, `governance.entitlement.created` | configuration. Up to 0.9.4 a change of a system's settings was recorded as `governance.system.created` too; from 0.10.0 it is `governance.system.updated` |
| `governance.assignment.granted`, `governance.assignment.revoked` | authorization |
| `governance.entitlement.updated`, `governance.account.linked`, `governance.account.unlinked` | configuration |
| `governance.campaign_definition.saved`, `governance.campaign_definition.deleted` | configuration |
| `governance.campaign.created`, `governance.campaign.started` (once its preparation is done), `governance.campaign.closed`, `governance.campaign.approved` (sign-off) | authorization |
| `governance.review.decided` (one per submission), `governance.review.delegated` | authorization |
| `governance.review.revocation_failed` | system |
| `governance.workflow.updated`, `governance.ingest_source.saved` | configuration |
| `governance.request.created`, `.approved`, `.rejected`, `.cancelled`, `.completed`, `.overridden`; from 0.8.0 `.delegated` (an approval handed over), `.escalated`, `.exception_dropped` | authorization |
| `governance.assignment.conflict` | authorization |
| `governance.policy.created`, `.updated`, `.deleted` | configuration |
| `governance.role.created`, `.updated`, `.proposed`, `.approved`, `.rejected`, `.retired`; `governance.role_mining.ran`, from 0.8.0 `.dismissed` | configuration |
| `governance.role.assigned`, `.unassigned`, `.rule_applied`; from 0.8.0 `.access_excluded`, `.rule_skipped`, `.rule_skip_closed` | authorization |
| `governance.violation.detected`, `.remediated`, `.excepted`; `governance.policy.overridden`, from 0.8.0 `governance.policy.exception_ended` | authorization |
| `governance.lifecycle.updated` | configuration |
| `governance.lifecycle.triggered`, `governance.identity.reinstated` | authorization |
| `governance.identity.terminated` (severity alert) | authorization |
| `governance.ticket_adapter.saved` | configuration |
| `governance.system.imported` | data |
| `governance.fulfilment.completed`; from 0.8.0 `governance.fulfilment.reassigned` (a system's open tasks follow its new owner) | authorization |
| `governance.identity_source.unsourced`, `governance.identity.relinked` (from 0.8.0) | configuration |
| `governance.identity.marked_gone` (from 0.8.0) | authorization |
| `governance.fulfilment.ticket_opened`; from 0.12.0 `governance.fulfilment.ticket_withdrawn` (the ticket of a withdrawn task was told) and `governance.fulfilment.given_after_withdrawal` (the access was given all the same, and a task to remove it was made) | system |
| `governance.relationship.ended`, `governance.hold.done` (from 0.11.0) | authorization |
| `governance.emergency-action.created`, `governance.emergency-action.deleted` (from 0.11.0) | configuration |
| `governance.projection.halted`, `governance.inventory.completed`, `governance.inventory.suspect` | system |
| `governance.inventory.requested` (from 0.10.0: a manual inventory run, with who asked; the run's own events stay the system actor's) | data |
| `governance.risk.scored` | system |
| `governance.risk.settings_changed`, `governance.entitlements.imported`, `governance.account.updated` | configuration |
| `governance.report.exported` (each download of a governance report, the campaign report too) | data |
| `governance.workgroup.created`, `.updated`; `governance.scope.created`, `.updated`; `governance.system.updated` | configuration |
| `governance.task.claimed`, `governance.delegation.updated` | authorization |
| `governance.product.connected`, `governance.product.removed` | configuration |
| `governance.offboard.requested`, `.completed`, `.failed` | authorization |
| `governance.iiq.imported` ([Migrating from IdentityIQ](migrating-from-iiq.md)) | data |
| `governance.delivery.redelivered` (every grant of an engine sent again: a new store generation, or `syncd-console governance redeliver`) | system |

From 0.8.0 the access changes behind other actions are recorded one by one as well:
`governance.assignment.revoked` for each assignment a leaver rule, a termination, a request to
remove access or a certification ends (and each revoke a certification makes for the engine),
`governance.assignment.granted` for each adoption a keep makes, each with what caused it in its
detail. A forced engine removal is `engine.remove` with `forced: true` and what was erased
counted (see [Removing an engine](#removing-an-engine)).

## Password reset links

A manager can send each direct report a link to set a new password (**My team**), and so can
a holder of the console permission `reset_passwords` (admins and governance
administrators), once the governance setting `reset_mail_attribute` (from 0.8.0 **Reset
links go to** on the [settings page](#the-identity-source)) names a projected attribute (one
of `extra_attributes`) holding an address that does not depend on the forgotten password. See [Password synchronisation](password-sync.md#forgotten-passwords-and-locked-accounts).

## What the console stores about people

Until governance is set up, the console's database holds no identity data. Once it is,
it holds, for each person of the identity view: the engine's entity id, login, display
name, mail, the manager reference, a status (active, inactive, gone), the further
attributes named in the settings, and when the person was first and last seen; and for
each change the projection saw, the attributes' old and new values. From the risk work,
it also holds each person's risk score and its four parts, and the history of what each
account held (from when to when, as the inventory saw it). From 0.8.0 it also notes when a
person was left without an identity source and by which change, holds a source's newcomers
whose login is an unsourced person's as relink candidates (the source, the entity id and the
login), and records the entitlements of a role taken from one holder.

## Tested, and not yet

- The engine's grants: unit tests, and an end-to-end script against OpenLDAP 2.6 (with a
  one-member `groupOfNames` and its placeholder). On SQL targets, end-to-end tests against
  PostgreSQL, MySQL, MariaDB and SQL Server, and through the JDBC bridge against Oracle
  23ai Free and Db2 12.1; on REST targets, against a stand-in application only. Not run yet
  against a real Active Directory, SCIM provider or Microsoft Graph.
- The console: 339 integration tests against PostgreSQL at 0.8.0 (173 at 0.7.0), most with a
  stand-in engine (an assignment becomes a grant and is delivered; ending it removes it; a
  participant reaches only their own page; a projection that would lose most people stops; an
  inventory fills the catalog, links accounts, adopts found access, and stops when a run
  reads far less). Each finding of the review behind 0.8.0 was reproduced by a test before it
  was fixed (`console/server/tests/console/review_*.rs`), with a walk of every governance
  route for each role, token scope and governance scope.
- In a browser, against two real engines, PostgreSQL and OpenLDAP (`e2e/run.sh`, new with
  0.8.0's review): settings and adding a system; giving and ending access, down to the
  directory group; a policy's refusal and its override; a request and its approval, and an
  entitlement's workflow and limits set in the Catalog and then requested; terminate and
  reinstate; an access review to sign-off; a role version under four eyes; a person's page
  reached from a violation; the section navigation and the client-side form checks; the
  governance pages as each of five accounts. **Remove anyway** on an engine's page and the
  relink pages are not covered by a browser test.
- The inventory: an end-to-end script against OpenLDAP 2.6; not yet against Active
  Directory, SCIM providers or Microsoft Graph.
- Certifications: integration tests (a manager campaign end to end with the stand-in
  engine, revocations at the close, the clock; a preparation stopped after one reviewer,
  invisible until the clock finishes it; a campaign that cannot start cancelled; the
  counters against the items). Before the review moved preparation to the background, a
  campaign of 200,000 items was made in about 9 seconds in one request, and a page of a
  reviewer's queue answered in about 25 ms (a debug build); not measured since. Not yet an
  end-to-end script with OpenLDAP.
- Requests: integration tests (an approval chain to applied access, no self-approval,
  rejection, a manager for a report, end dates and limits, timeouts, overrides, the portal's
  signed webhook and delegated requests), and the portal's own test of governed mode against a
  stand-in console. Not yet an end-to-end script.
- Policies: integration tests (a person with one entitlement of each set is found and one
  with one set only is not; an exception hides a violation until it runs out; remediation
  resolves it; simulation writes nothing; a broken condition is refused; a request is
  blocked, warned or gains the owner's step; a direct assignment needs an override).
- Lifecycle: integration tests (leaver, mover review and its grace period, joiner mail,
  termination and reinstatement), engine tests of the `terminated` scope, and a termination
  case in the engine's end-to-end script against OpenLDAP.
- Manual systems: integration tests (an import fills a system, links by login, sweeps or
  stops as an inventory does, and finds tasks done; owners' tasks; tickets opened, read back
  and closed against stand-ins for ServiceNow, Jira and a webhook receiver). Not yet run
  against real ServiceNow or Jira instances.
- Roles: integration tests (three entitlements in two systems; four eyes through the API
  and in the database; a version reaching its holder; the removal limit; a role's end keeping
  access held directly; includes and a refused cycle; a rule following a mover and a
  joiner; a request for a role; both role certifications; mining nine of ten people holding
  the same three entitlements), and two grants of one group in the engine's end-to-end
  script against OpenLDAP.
- Risk, search and reports: integration tests (a membership in the second of three
  inventories is found for a time between the second and the third and not after the
  third, and a membership lost and regained has two spells; a person's four parts add up
  to the score, which a lower cap caps; each of the ten reports runs with its documented
  columns as CSV, Excel and PDF and each download is recorded; a scheduled governance
  report arrives through the mail outbox). Not yet with a real inventory schedule over
  days.
- Delegated administration: integration tests (an administrator scoped to one department
  lists only its people, gets 404 outside it and cannot assign there; a walk of the
  governance writes as a scoped administrator against records outside the scope changes
  nothing, and the same routes work inside it; a team approves, a member who asked is
  refused, also when handing it on, a claimed task leaves the others' lists and returns on
  release; an approval goes to the delegate while the approver is away; a person moves
  between scopes after the projection).
- SecurID tokens and certificates: integration tests against stand-ins that answer as the
  RSA portal's and CertAlert's APIs are documented (a leaver's account disabled, one
  unassignment per token, the run completed by signed webhooks, a repeated event ignored, a
  bad signature refused; a task listing the unexpired certificate and both servers). Not yet
  against a running portal or CertAlert.
- Scale: a benchmark with a stand-in engine at 10,000, 100,000 and 1,000,000 people
  (ten memberships each), release build, on a shared 4 vCPU VM with PostgreSQL on its
  default settings. At 1,000,000 people: the projection takes 5.3 minutes, a full
  inventory 33 minutes, a manager campaign over 10,000,000 items 15 minutes, a scan of
  50 policies 68 seconds; grants are applied at about 4,000 a second, and a page of a
  reviewer's queue answers in 4.3 ms at the 95th percentile. Up to 100,000 people each
  measure grows no faster than the people; from 100,000 to 1,000,000 the inventory and the
  campaign grow about 18 times. **These figures were measured before the fixes after the
  review** (campaign preparation in the background, counters, paged lists, batched writes)
  and have not been measured again. Not yet run on the reference hardware, with PostgreSQL
  tuned for that size, or with a real engine reading a real directory. See
  `docs/GOVERNANCE-BENCHMARKS.md` in the source repository.
- Resilience: integration tests of two console replicas on one database with the one
  delivering killed in the middle of a batch (1,500 grants, none lost or applied twice),
  of the console and the engine restored to different points, and of an older console
  refusing a database a newer one migrated; an end-to-end script of engine failover after a
  grant and of backup and restore against OpenLDAP. The failover found that a grant the
  active engine takes in its last snapshot interval before it dies is not on the standby;
  the console now sends every grant again when the engine's store generation changes (see
  [After a failover or a restore](#after-a-failover-or-a-restore)). That is tested with the
  stand-in engine and the store's own tests; the end-to-end failover script does not
  exercise it.
- Real systems: scripts for Active Directory (grants to a nested group, inventory, reset
  and unlock), an Entra tenant, a SCIM application and ServiceNow and Jira, run nightly
  where their credentials are set. The Entra and SCIM scripts pass against stand-ins; none
  has run against its real system yet.
- Security and accessibility: a threat model of the governance layer, not yet signed off,
  and no penetration test. Every governance page is checked by axe in both themes; the
  screen-reader pass of the reviewer's and the requester's pages has not been done.
- Not built yet: holding grants in change windows and thresholds, correlation rules in
  the API, and roles as policy sets (a role is checked by what it expands to). Left for later
  by 0.8.0: a **Test** action for ticket systems, a target and trend for the parallel run, the
  workflows a workgroup approves in, an items tab on a campaign, checking rule syntax as you
  leave the field, and removing a portal source or giving it a new secret from the page.
- Known limits at 0.8.0: an emergency termination does not start the connected products'
  offboarding; a relink moves grants to the person's new entry, and the account links the
  inventory made by the old entry follow at the next inventory; the state read-back starts
  ten minutes before the newest change it saw, so a change the engine commits more than ten
  minutes after stamping it can still be missed; the assignments list has no cursor and no
  state filter, and an entitlement's members stop at 10,000; CertAlert is read for the first
  20 matches of a person's certificates. For accounts that are not people of the identity
  source (administrators, auditors), My access and Request access say so, and the other
  self-service pages are left out of the navigation.
