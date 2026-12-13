# Administrator guide

Portal administrators set up what end users see. They manage the schema, forms, directory
definitions, permissions, metric dashboards and data analyses, and they review the audit log. Everything in this
guide is stored in the portal's configuration store (`portal-config.json`), not in LDAP. The only
exception is the entry data itself.

## Who is an administrator

A signed-in user is an administrator when:

- their username (the value of `LDAP_USERNAME_ATTRIBUTE`) is listed in `ADMIN_USERS`, or
- they are a member of a group listed in `ADMIN_GROUPS`. Membership comes from `memberOf` on the user entry plus the
  `LDAP_GROUP_FILTER` search, or
- they signed in by [single sign-on](single-sign-on.md) and the identity provider lists them in a group named in
  `SSO_OIDC_ADMIN_GROUPS` or `SSO_SAML_ADMIN_GROUPS`. Such a session ends after `SSO_IDP_ADMIN_SESSION_LIFETIME`
  (default `1h`), because the provider is not asked again during it.

With [several directories](configuration.md#several-directories) (v0.0.6), each directory
has its own `ADMINUSERS` / `ADMINGROUPS`, matched against users and groups of that directory only; an
administrator from any of them administers the whole portal. So whoever controls a secondary
directory's administrators group (or can create an entry its `ADMINUSERS` names) can make portal
administrators: connect only directories you trust as much as the primary for this, or leave their
administrator settings empty.

See [Configuration → Users, groups and administrators](configuration.md#users-groups-and-administrators).
Administrators see an **Admin** section in the sidebar with **Directory definitions**, **Forms**,
**Schema**, **Permissions**, **Data analysis**, **Integrations** and **Audit log**. Every `/api/admin/**` call
requires the administrator role.

!!! info "Administrators and data access"
    Administrators have full read/write access to every **read/write** definition. They still
    cannot write through a **read-only (white pages)** definition. Every directory operation runs
    as the portal's LDAP service account, so the service account's own ACLs still apply.

## Integrations: API tokens and webhooks

*Administration → Integrations* lets other systems in and tells them about changes.

- **API tokens** give a system access to the [integration API](api-reference.md#integration-api-apiv1)
  (`/api/v1`). Choose a name, scopes (`entries:read`, `entries:write`, `entries:delete`, `groups:read`,
  `groups:write`), an expiry, and optionally the directories it may use and its own rate limit. The token is
  shown once. It acts as you, with your rights as the directory has them at each call, so it stops working if
  you lose them or your account is disabled. Revoke tokens nobody uses; the list shows each one's last use.
  From v0.0.14 a token is not created while the audit trail can't be written, and one whose
  `api.token-created` event fails is revoked at once.
- **Webhooks** post signed events (`entry.changed`, `group.membership_changed`, `form.submitted`) to an HTTPS
  receiver, optionally for some directories only. The signing secret is shown once; **Send test event** checks
  the receiver, and the delivery log shows what was sent. From v0.0.9 **New secret** asks before it replaces a
  webhook's secret (the receiver rejects every delivery until it has the new one), and the dialog that shows a
  new secret closes only with **Done**. See [Webhooks](webhooks.md).

## Getting started

```mermaid
flowchart LR
    S[1. Schema<br/>Pull from directory] --> F[2. Form<br/>object classes + fields]
    F --> D[3. Directory definition<br/>base DN, scope, filter, mode]
    D --> P[4. Permissions<br/>users / groups → view / edit]
    D --> M[5. Metrics & analysis<br/>dashboards, comparisons, checks]
```

1. **Schema**: pull the server schema so that forms can suggest attributes and catch mistakes.
2. **Forms**: describe how one object type is displayed and edited.
3. **Directory definitions**: publish a form over a namespace of the directory.
4. **Permissions**: decide who can view or edit each definition.
5. Optionally, build **dashboards** and **analyses**.

!!! tip "Seeded example"
    With `SEED_DEMO_CONFIG=true` (the default in memory mode), an empty store is seeded with four
    forms (*Employee*, *Managed device*, *Group*, *Partner contact*), five definitions (*Staff
    Directory*, *White Pages*, *Devices*, *Groups*, *Partners*), example grants, two dashboards
    and two analyses. They are a good template for your own setup.

## Schema

*Admin → Schema*

| Action | What it does |
|---|---|
| **Pull from directory** | Reads the schema from the root DSE's `subschemaSubentry` (RFC 4512), including non-standard object classes and attribute types. The result is cached in the config store |
| **Import** | Paste OpenLDAP `.schema` files, `cn=config` LDIF (`olcAttributeTypes` / `olcObjectClasses`) or raw schema descriptions. Definitions that can't be parsed are reported. Imports are limited to about 2 MB of text, and the bundled nginx accepts 5 MB request bodies |
| **Customize / create** | Edit any attribute type or object class, or create a new one. Custom definitions override server elements with the same OID or name. For example, add a **Display name (portal only)**, or describe a schema the server doesn't publish |
| **Export custom** | Download the custom definitions as a `.schema` file to load into the server |
| **Create form** | One-click form for the selected object class |

The browser filters by name, OID and description and by source (**All sources**, **Server**,
**Custom**). It shows the kind (structural / auxiliary / abstract), inheritance (SUP), MUST/MAY
attributes, syntax, equality rule, single/multi-value, and which classes use an attribute.

From v0.0.14:

- Typing in the filter stays responsive with a schema the size of Active Directory's: the list
  follows the typed text a step behind and is marked busy meanwhile.
- An imported `cn=config` LDIF file keeps long names and OIDs whole where LDIF folded a line inside
  a word (they were joined with a space before).
- A directory whose schema can't be read is asked again after 60 seconds, not by every request that
  needs it; **Pull from directory** always asks at once.

Attribute type fields: **OID** (use your private enterprise arc, for example
`1.3.6.1.4.1.99999.1.10`), **Names** (the first is primary, the others are aliases), **Description**,
**Display name (portal only)**, **Superior attribute (SUP)**, **Syntax**, **Equality matching rule**,
**Single value**, **No user modification**.

Object class fields: **OID**, **Names**, **Kind**, **Superior classes (SUP)**, **Required attributes
(MUST)**, **Optional attributes (MAY)**.

!!! note
    The portal never writes schema to the LDAP server. **Export custom** gives you the file; load it
    into the server with your directory's own tools.

## Forms

*Admin → Forms*

A form describes how entries of one object type are displayed and edited. A form can't be deleted
while a directory definition uses it ("Form is used by: ...").

### Object type

| Setting | Description |
|---|---|
| **Form name**, **Description** | Shown to administrators and in "New ..." buttons |
| **Object classes** | Written to new entries. Include the structural class and any auxiliary classes; custom schemas are welcome |
| **Naming attribute (RDN)** | Names new entries (for example `uid=jdoe,ou=people,...`). Must be one of the form's fields |

**Add attributes from the schema** suggests the classes' MUST/MAY attributes.

### Fields

| Setting | Description |
|---|---|
| **LDAP attribute** | Attribute name (each attribute can appear in only one field) |
| **Label**, **Help text**, **Placeholder** | Display text |
| **Section** | Fields with the same section are grouped |
| **Input type** | Free text, text area or drop down |
| **Multiple values** | Single- or multi-valued |
| **Required** | Must have a value |
| **Read only** | Shown, never written |
| **Self-service** | Users may edit this field on their own entry through **My profile** |
| **Format** | Any text, e-mail address, phone number, URL, number, distinguished name or, from v0.0.13, **Date** (`yyyy-mm-dd`; a generalized time is read too), which [entry expiry](configuration.md#entry-expiry) needs |
| **Pattern (regular expression)** | The whole value must match. From v0.0.14 patterns that a time budget can't stop are refused when the form is saved: repetition counts above 1000, a repeated part that can match nothing (such as `(a*)+`), and back-references. Patterns saved before keep working, with a time budget per value |
| **Max length** | 1–65536 characters |

Use the arrows to reorder fields, and the buttons to duplicate or remove them. A live **Preview**
shows the create form. Directory-backed drop-downs load their options only when the form is used in a
directory.

**Checked alike in the browser and on the server** (v0.0.14). The browser checks a field's pattern
by translating the server's (Java) pattern into one that matches the same values, and checks URLs,
dates, e-mail addresses and phone numbers by the server's rules, so a value the form accepts as it
is typed is not refused on save, and the other way round. A pattern the browser can't translate
exactly (flags such as `(?i)`, possessive quantifiers, atomic groups, class intersections,
`\Q…\E`, POSIX and script properties) is checked only when the entry is saved; the
form editor warns about it instead of refusing it. DNs are parsed in the browser as the server
parses them.

### Drop-down options

=== "Fixed list"

    One option per line, each with a stored value and an optional label. **Allow values not in the
    list** accepts free entries as well.

=== "Directory search"

    | Setting | Description | Default |
    |---|---|---|
    | Base DN, scope (`one` / `sub`), filter | Where options come from | — |
    | Value attribute | What is stored. `dn` stores the entry DN (for example a manager) | — |
    | Label attribute | What is shown | — |
    | Mode | **Load all options** (small sets) or **Search as you type** (people, devices, other large sets) | Load all |
    | Match typed text against | Up to 10 attributes. Each typed word must match one of them, as *contains*, *starts with* or *exact* | label (and value) attribute; contains |
    | Minimum characters | Before searching (search mode) | 2 in search mode, 0 otherwise |
    | Most options shown | 1–2000 | 25 in search mode, 500 otherwise |
    | Sort by, second line | Sort attribute, and a description line under each option (for example `title` or `mail`) | — |
    | Label template | For example `{cn} ({uid})`; overrides the label attribute | — |
    | Cache | How long loaded lists are reused, 0–3600 seconds | 30 |

    **Test search** runs the settings while you edit and shows the matches, the timing and the
    exact LDAP filter. Submitted values are always checked against the directory, including values
    beyond the display limit.

    From v0.0.14:

    - A directory's options are listed and searched only for someone who can set the field (it is
      editable for them, in the directory or on their own profile); others get just the labels of
      the values they are shown.
    - A password attribute (`userPassword`, `unicodePwd`, ... by any name, option or OID) can't be
      the value, label, sort, search or second-line attribute, nor in a template.
    - A value many entries share (a department) is no longer refused on save as missing from the
      source.

### Schema checks

The editor checks the form against the schema. **Errors** block saving; **warnings** are shown and
returned with the save.

| Errors (block saving) | Warnings |
|---|---|
| Missing form name, object classes, fields or naming attribute | Attribute not defined in the schema |
| Naming attribute not one of the fields | Unknown object class(es) |
| Same attribute used by more than one field | No STRUCTURAL object class (the directory will reject new entries) |
| Drop down without an option source or options | Attribute required by the object classes but not in the form |
| Invalid regular expression | Attribute not allowed by the selected object classes |
| Multi-valued field on a `SINGLE-VALUE` attribute | `NO-USER-MODIFICATION` attribute not marked read-only |
| Directory search without a search base, or invalid label template | Exact matching, or a large "load all" list (consider *Search as you type*) |
| A pattern the checks refuse, or a drop-down attribute that is a password attribute (v0.0.14) | A pattern the browser can't check as it is typed: checked when the entry is saved (v0.0.14) |

## Directory definitions

*Admin → Directory definitions*

A definition exposes one form within a namespace of the directory. All reads and writes through
the definition are confined to entries **below the base DN that match the filter**. The server
compares parsed DNs (RFC 4514), so string tricks cannot escape the namespace. From v0.0.9 the filter
also holds for what is written: a create or a change after which the entry would no longer match
the filter is refused (400, *... it would not match the directory's filter*), judged by the
attributes the write sets. So with the filter `(department=Sales)`, nobody can save an entry of this
definition with another department. From v0.0.14 the same holds for a change of a group's members or
owners through group access, a sponsor's renewal and an approval.

| Section | Setting | Description |
|---|---|---|
| General | **Name**, **URL slug**, **Description**, **Icon** | The slug is used in `/d/<slug>`: lower-case letters, digits and dashes, and unique across definitions |
| | **Form (object type)** | The form to use |
| Namespace | **Base DN** | With a DN browser. Example: `ou=people,dc=example,dc=com` |
| | **Scope** | *One level (direct children)* or *Subtree (all descendants)* |
| | **Filter** | Optional LDAP filter, for example `(objectClass=inetOrgPerson)` |
| | **Test namespace** | Previews the entries that match |
| Access mode | **Read / write directory** | Users with write permission can create, edit and delete entries |
| | **Read-only white pages** | Nobody can write through this definition, not even administrators |
| | **Every signed-in user can read** | Grants view access to all signed-in users |
| Display | **List columns** | In display order (1–20). The first column links to the entry |
| | **Quick search attributes** | Substring-matched by the search box (up to 20) |
| | **Title attribute** | Entry title, and the default sort |
| | **Containers for new entries** | Parent DNs where users can create entries (must be within the base DN) |
| Find the signed-in user | **Self match** | How **My profile** finds the user's own entries: *none*, *entry DN equals the user's DN*, or *entry attribute equals the user's attribute* (for example `member` = user `dn`, `acmeAssignedTo` = user `dn`, `uid` = user `uid`) |
| Group access (v0.0.7) | **Let users find these groups and request access**, and its settings | For definitions of groups on a read/write directory. See [Group access](#group-access) |
| Entry expiry (v0.0.13) | **End date field**, **Sponsor field**, **Days of warning**, **Longest extension (days)** | For entries that end on a date, such as contractors: each day the sponsor of every entry ending soon is mailed and the `entry.expiring` webhook event is sent, and sponsors move the end date out under **Sponsored entries** without write access. Off until both fields are chosen. See [Configuration → Entry expiry](configuration.md#entry-expiry) |

From v0.0.14 a definition whose list, search or title attributes include a password attribute is
not saved (400). Definitions saved before are refused when next saved, and such attributes are
ignored meanwhile.

Deleting a definition also removes all its permission grants. The audit log records how many grants
were removed.

!!! info "Several directories (v0.0.6)"
    With [more than one LDAP directory](configuration.md#several-directories), the **Namespace**
    section starts with **LDAP directory**: the directory this definition reads and writes. The
    base DN, the DN browser and **Test namespace** then work in that directory, and choosing
    another directory moves a base DN still at the old directory's suffix to the new one's. The
    definitions list shows each definition's directory, and marks a directory the license doesn't
    enable (**Not licensed**) or one no longer configured. Definitions saved before have the
    directory `default`, which is the first directory when none has that id. With one directory
    nothing changes on these pages.

    A definition of a disabled directory stays listed here but nobody can open it (403
    `feature_not_licensed`). **My profile** shows a user only definitions of their own directory.

!!! warning "Attribute matching must be safe (from v0.0.4)"
    Matching by an attribute (*entry attribute equals the user's attribute*) is only as strong as
    those attributes. A user who can edit `mail` in self service could set it to a colleague's and
    match the colleague's entry. So, from v0.0.4, **My profile** refuses a definition's
    attribute matching, with a message, while:

    - users can edit the **entry attribute** in this definition's own form (a **Self-service**
      field); or
    - users can edit the **user attribute** in any self-service form (unless it is `dn`); or
    - the user's value matches **more than one entry**. Matching by the user's `dn` may still find
      several, for example the user's devices.

    The form linter warns before a form makes a match attribute self-editable. Check definitions
    that match by `mail` or similar: make the field not self-editable, or match on an attribute
    users can't change. Matching by DN (*entry DN equals the user's DN*) is not affected.

    From v0.0.14 it is also refused for a user who can change the user attribute on their own
    entry through an ordinary **Can view and edit** grant on another definition (one holding their
    entry whose form lets them edit it), unless they may write the matching definition anyway: they
    would otherwise be one `mail` change away from a colleague's entry. The message names both
    definitions. Prefer an attribute nobody can change, such as the DN or `entryUUID`.

!!! example "Demo definitions"
    | Name | Base DN | Scope | Mode | Everyone reads | Self match |
    |---|---|---|---|---|---|
    | Staff Directory | `ou=people,dc=example,dc=com` | one | read/write | no | entry DN |
    | White Pages | `dc=example,dc=com` | sub | read-only | yes | entry DN |
    | Devices | `ou=devices,dc=example,dc=com` | one | read/write | no | `acmeAssignedTo` = user DN |
    | Groups | `ou=groups,dc=example,dc=com` | one | read/write | yes | `member` = user DN |
    | Partners | `ou=partners,dc=example,dc=com` | sub | read/write | no | entry DN |

## Permissions

*Admin → Permissions*

Grant **Can view** (`read`) or **Can view and edit** (`write`) on a definition to a **user** or a
**group**. Find subjects by searching the directory. The users and groups found come from
`LDAP_USER_SEARCH_BASE` / `LDAP_GROUP_SEARCH_BASE`. An overview matrix shows all grants.

A user's effective access to a definition is calculated like this:

```mermaid
flowchart TD
    A{Administrator?} -- yes --> W[write]
    A -- no --> E{Every signed-in<br/>user can read?}
    E -- yes --> R0[read] --> G
    E -- no --> N0[none] --> G
    G[Take the highest matching grant:<br/>user grant by username or DN,<br/>group grant by group DN] --> RO
    W --> RO{Read-only<br/>white pages?}
    RO -- yes --> CAP[capped at read]
    RO -- no --> OUT[effective access]
```

- Users are matched by username (case-insensitive) or DN. Groups are matched by DN, using the
  groups resolved at sign-in and read again every `GROUP_REFRESH_INTERVAL` (5 minutes by default).
  Group membership changes therefore take effect within that interval, while grant changes take
  effect immediately.
- A grant for the same definition and subject replaces the previous access level. From v0.0.9
  **Revoke** asks for confirmation, naming the user or group and the directory.
- Read-only definitions accept only view grants.
- **Grants stored under a definition's slug** (v0.0.14). A grant saved under the definition's URL
  slug instead of its id was kept but never took effect. From v0.0.14 such grants are accepted and
  stored under the id; grants already stored under a slug stay without effect until they are saved
  again on this page.
- **Several directories (v0.0.6)**: a grant names the directory of its user or group. The
  **Grant access** form then has a directory list, set to the definition's directory; pick another
  to grant to users or groups of another directory (for example a partner forest), and the search
  looks there. A grant matches only users who signed in to that directory, and groups of that
  directory, so `uid=alice` of one directory never gets another directory's grant. Grants made
  before name `default`. **Every signed-in user can read** covers users of every directory.
- **Self-service**: users can always see definitions that can locate them (self match) on
  **My profile**, and edit their own entry's **Self-service** fields there, even without a grant.
  From v0.0.4, attribute matching must find exactly one entry (unless it matches by the
  user's `dn`) and neither attribute may be self-editable; see
  [Directory definitions](#directory-definitions).

### What the license changes

Two license features decide whether these grants can be used at all:

| Feature | Without it |
|---|---|
| `directory-editor` | Nobody, administrators included, can browse, search or edit directories: `/api/definitions` and `/api/directories/**` answer 403 `feature_not_licensed`, and the **Directories** menu is hidden. **My profile** still works with `self-service-profile` |
| `white-pages` | Read access for users who are not administrators is removed: "Every signed-in user can read" definitions, **Can view** grants and read-only white pages definitions. Such users keep only the definitions they hold **Can view and edit** on. Administrators keep everything |

`white-pages` only widens access inside the directory editor, so it needs `directory-editor` as
well: a license with `white-pages` but without `directory-editor` gives nobody a directory to
browse.

[Group access](#group-access) has no feature of its own: either `directory-editor` or
`self-service-profile` turns it on, and neither grants nor `white-pages` decide who may look groups
up. See [Group access → License](#group-access-license).

## Group access

*Admin → Directory definitions → Group access* (v0.0.7; owners managing owners, expiring requests,
open groups and time-limited membership from v0.0.11; owners of organizational units from v0.0.12;
[governed mode](configuration.md#governed-mode) from v0.0.13)

Group access lets the people in a directory find its groups, ask to join one, and have the group's
owners decide, without anyone holding edit access to the whole definition. It is off until you turn
it on for a definition whose entries are groups. The definition must be **Read / write**.

| Setting | Default | Description |
|---|---|---|
| **Let users find these groups and request access** | off | Turns group access on for this definition |
| **Member field** | *Automatic (member, uniqueMember or memberUid)* | The form's member field: the first of `member`, `uniqueMember` or `memberUid` the form has, or another multi-valued DN field you choose. The form must have one. Approving adds the requester's DN to it, or their login name for `memberUid` |
| **Owner attribute** | `owner` | The DN-valued attribute naming who approves: people, or groups whose members all approve |
| **Groups that take requests** | every group | An LDAP filter, for example `(!(cn=domain admins))`. Other groups can be looked up but not requested |
| **Open groups** (v0.0.11) | none | An LDAP filter, for example `(cn=social-*)`. Among the groups that take requests, those that match are joined at once with **Join**, without a request or approval. Use it only for groups that give no access worth guarding |
| **Requests expire after (days)** (v0.0.11) | empty: never | An open request nobody answered in this many days is closed as *expired*, and the requester can ask again. 1 to 365 |
| **Longest membership (days)** (v0.0.11) | empty: no limit | Every membership the portal grants here (an approved request, a join, a member an owner adds) gets an end date no later than this many days ahead, and the portal removes the member when it has passed. Empty: an end date is optional. 1 to 3650 |
| **Require a reason** | off | A request must say why |
| **Members may leave on their own** | off | Members can remove themselves; otherwise they ask the owners |
| **Owners may add and remove owners** (v0.0.11) | off | A group's owners change its owners on the group's page, without write access to the definition. The owner attribute must then be a multi-valued field of the form; otherwise the definition is not saved (*Owners can only change owners the form holds*) |
| **Owner attribute of organizational units** (v0.0.12) | empty: off | The DN-valued attribute of an organizational unit (or other container) in this namespace that names its owners: people, or groups whose members all count. They create groups directly in their unit and delete the groups directly in it. There is no default, because the standard `organizationalUnit` class has no owner attribute: Active Directory has `managedBy`, other directories need a schema that allows one |

Definitions saved before v0.0.11 keep working as they did: the new settings are off or empty
until you set them.

How it works:

- **Who sees what.** Signed-in users see the group directories of the LDAP directory they signed in
  to, under **Group access** in the menu (shown once a definition has it on). Looking groups up needs
  no grant on the definition: users see names, descriptions and owners; only owners and editors see
  members.
- **Who decides.** A group's owners, and anyone who may edit the definition (administrators
  included). Nobody decides their own request. *To review* lists what each person can decide, and
  the menu shows how many are waiting. Rejecting leaves the group as it is; the requester sees the
  decision and the owner's note either way. A group without owners is decided by those who may
  edit the definition.
- **Several requests at once** (v0.0.11). In *To review*, and under **Requests to join** on a
  group's page, requests can be ticked (or **Select all shown**) and decided together with
  **Approve selected** or **Reject selected** and one note, at most 50 at once. Each request is
  still decided on its own, with its own audit event: the answer lists those that could not be
  decided and why (for example one that somebody else answered meanwhile).
- **Owners manage members** on the group's page: find people by name, login or e-mail to add them,
  and remove members. This is the only write group access allows; owners can't edit the group's
  other attributes unless they hold **Can view and edit** on the definition. From v0.0.14 owners add
  only people (entries under the user search base that the sign-in filter matches, or for
  `memberUid` a person's login); adding a group or another entry as a member takes write access to
  the definition. Members that aren't people are listed and exported by their DN's first value
  (RDN), not their name. From v0.0.11:
    - **Add from a list** takes pasted logins, e-mail addresses or DNs, one per line (at most 200).
      A line must name exactly one person of the directory, by login name, e-mail address or DN.
      The owner sees who was found (and who is **Already a member**), which lines nobody matches
      and which several people match, and then adds the people found in one step, with an end date
      if they want. Nothing is added before that.
    - **Export CSV** downloads the group's members: name, login, e-mail, DN and end date. Like the
      directory's member export it needs the `directory-editor` license feature (the button is
      hidden without it), guards cells against spreadsheet formulas, holds at most
      `EXPORT_MAX_ENTRIES` members (10,000), is recorded as `data.exported` and also works while
      the license is read-only.
    - The member list of a group the directory returns in parts (Active Directory, over 1,500
      members) shows every member (v0.0.9).
- **Open groups** (v0.0.11). A group that takes requests and matches the **Open groups** filter
  shows **Open to join**, and **Join** adds the user at once. The change is recorded like any
  other (`details.via` `group-join`). A request for an open group is refused; one the user made
  before the group became open is withdrawn when they join.
- **Requests expire** (v0.0.11), where **Requests expire after (days)** is set. A job checks every
  15 minutes and closes requests that waited that long. *My requests* then says *Nobody answered
  within N days. You can ask again.* Closing is recorded as `group.access-expired`, by the system.
- **Time-limited membership** (v0.0.11).
    - A request can ask for access until a date (**Access until**). The approver may shorten it,
      not extend it. Owners can give the members they add an end date (**End date for people you
      add**), and set, change or remove one later with **End date** in the member list.
    - Dates are whole days in UTC. The member belongs to the group through that day; an hourly job
      removes them once it has passed, so within the hour after. The member list, the group's page
      and *My groups* show the date.
    - With **Longest membership (days)** set, every membership the portal grants ends within it:
      a request, an added member or a join without a date gets the longest, and an end date can be
      moved but not removed. Lowering the setting does not shorten memberships already granted.
    - The portal knows only the end dates it granted. Members added elsewhere (the entry form, an
      import, a bulk change, the integration API, the directory itself) have none. A record whose
      member is no longer in the group is dropped, and adding the person again without a date
      clears it.
    - From v0.0.14 a member removed anywhere in the portal (the directory editor, the bulk tool,
      the integration API, an import) loses the end date at once, so being added again later
      doesn't bring it back. Renaming a group or a member in the portal keeps the end dates with
      them; deleting a group drops its end dates. A group the definition no longer shows (its
      filter or base changed) keeps its end dates until it is back; they are dropped, and recorded
      as `group.membership-end-date` by the system with `details.why`, only when the group is gone
      from the directory, or the directory or its group access is removed. When the directory's
      answer to an approval or a member change is lost, the portal reads the group again: if the
      change is there, the end date stays and the request is approved. A group or record the hourly
      job can't read or act on is logged and skipped, and the others are handled.
    - Approving a request of someone who is already a member (an owner added them meanwhile)
      leaves their membership and its end date as they are (v0.0.14); the audit event says
      `alreadyMember: true`.
    - A member the directory won't let go (for example the last member of a group whose form
      requires one) stays: `group.membership-expired` is recorded as failed, and the portal tries
      again a day later.
- **Owners manage owners** (v0.0.11), where **Owners may add and remove owners** is on. On the
  group's page, under **Owners**, those who manage the group add people as owners (**Make owner**)
  and remove any owner, a person or a group. Only people of the directory can be added there; to
  make a group an owner, edit the group's entry. The last owner can't be removed. With the setting
  off, owners change only through the entry form, by those who may edit the definition.
- **Past requests** (v0.0.11). On the group's page, those who manage it see its closed requests,
  newest first, 20 a page: who asked and why, who approved or rejected it (or that it was withdrawn
  or expired), when, and the note. As long as the portal keeps them (a year).
- **Owners of an organizational unit create and delete its groups** (v0.0.12), where **Owner
  attribute of organizational units** is set. The units are the base DN's own entry and, with scope
  *sub*, the containers below it (`organizationalUnit`, `organization`, `container`, `domain`,
  `builtinDomain`, `locality`, `country`, `nsContainer`). The attribute names people, or groups
  whose members all count, as a group's owner attribute does. Their owners don't need write access
  to the definition for this.
    - **New group** on the Group access page, for someone who owns a unit: they pick the unit if
      they own several and fill in the directory's own form for a new entry, so its required
      fields, its validation and the definition's filter apply. The group goes directly into that
      unit, and the server refuses any other parent. The creator becomes the group's owner and,
      where the form or the object class requires a member, its first member, unless they name
      others.
    - **Delete group** on the page of a group directly in a unit they own, after a confirmation that
      names the group. The directory is asked who owns the unit at that moment. Owning a unit gives
      nothing over the groups of the units below it. Open requests to join the group are closed as
      rejected with the note *The group was deleted.*, and its end dates dropped.
    - Owning a unit gives nothing else: no access to the directory's other pages, and no say over
      the members of groups one doesn't own. Those who may edit the definition keep creating and
      deleting in the directory editor. Both need the `directory-editor` license feature, and a
      license that isn't read-only.
    - Owning a unit does mean control of every group directly in it, owned or not: an owner can
      delete one and create a group of the same name, which they then own, with the members they
      choose (administrators' groups excepted, below). Give a unit's ownership only to people you
      would let own each group in it.
- **A group deleted or renamed elsewhere** (v0.0.14). A group deleted in the directory editor, the
  bulk tool or the integration API has its open requests closed as rejected, by the portal
  (`group.access-rejected` by the system, `details.via` `group-change`); a group renamed there keeps
  them, under its new name. Approving a request for a group deleted outside the portal closes it
  (409, *The group no longer exists.*) instead of leaving it open.
- **Administrators' groups are guarded** (v0.0.14). A group whose members are portal administrators
  (a directory's `ADMIN_GROUPS`, or an `SSO_*_ADMIN_GROUPS` entry given as a DN) is never open, and
  only an administrator or someone who may edit the definition can approve a request for it, add
  members or owners, change an end date, or delete or create it as an owner of its unit (403 for
  anyone else). Requests can still be made, and removing members works as for other groups. If the
  **Open groups** filter matches such a group, the API logs a warning at startup.
- **Governed mode** (v0.0.13). With the ENS identity governance console configured for a directory,
  its groups' requests are decided by the console's approval workflows instead of the owners. See
  [Configuration → Governed mode](configuration.md#governed-mode).
- **Audit and webhooks.** Requests and decisions are audited (see [Audit log](#audit-log)). A
  membership change is the usual `entry.update` event, and its `details.via` says why someone
  without write access could make it: `group-access-request`, `group-owner`, `group-leave` or,
  from v0.0.11, `group-join` (an open group). It also sends the `group.membership_changed`
  [webhook](webhooks.md). From v0.0.11 a change of owners by an owner is an `entry.update` with
  `details.via` `group-owners`; an end date set, changed or removed is
  `group.membership-end-date`; and a member removed after their end date is an `entry.update` by
  the system with `details.via` `group-membership-expired`, the webhook, and a
  `group.membership-expired` event. From v0.0.12 a group created or deleted by an owner of its
  organizational unit is the usual `entry.create` or `entry.delete`, with `details.via`
  `group-container-owner` and the `entry.changed` webhook an editor's create or delete sends; the
  open requests closed with a deleted group are `group.access-rejected` with the same `via`.
- **Storage.** Requests are kept in `group-access-requests.json` in the data directory, or in the
  shared database when one is configured: from v0.0.14 in the table `dsp_access_request`, one row
  per request (Flyway V15; before, one shared document written whole on every change). Closed
  requests are kept for a year (at most 5,000); the audit trail keeps them for good. End dates are
  kept in `group-membership-expiries.json`, or in the shared database's table
  `dsp_group_membership_expiry`. A file found at the first start with the database is imported
  once (from v0.0.14 renamed `*.json.imported`).

!!! warning "Expiry pauses unless the license is in full effect"
    The two jobs that close expired requests and remove members after their end date run only
    while the license is valid (or in its grace period) and includes `directory-editor` or
    `self-service-profile`. While the portal is read-only or unlicensed, **members stay in their
    groups past their end date**; the first run after the license is back removes them. With
    several API instances, one instance runs each job, and each request or membership is closed
    once. See [Operator guide → Scheduled jobs](operator-guide.md#scheduled-jobs).

### License { #group-access-license }

| License | Group access |
|---|---|
| `directory-editor` and `self-service-profile` | Available |
| `directory-editor` only | Available |
| `self-service-profile` only | Available: users look groups up, ask to join and leave, and owners decide and manage members, although the **Directories** menu is hidden. Administrators and editors still approve. **Export CSV** on a group's page, and creating and deleting groups as an owner of an organizational unit (v0.0.12), are not offered: they need `directory-editor` |
| Neither | Off: `/api/groups/**` answers 403 `feature_not_licensed`, and **Group access** is not in the menu |
| Several directories without `multi-directory` | Only the first directory's group directories take part; users of other directories see none |

So a license sold for self service alone (*My profile*) also covers group requests and owner
approval. Grants and `white-pages` don't change who may look groups up or ask to join.

!!! example "Demo"
    The demo turns group access on for **Groups**. Carol Chen co-owns *engineering* (and, from
    v0.0.11, may change its owners), *directory-admins* doesn't take requests, *social-club* is
    open to join, and requests expire after 30 days. From v0.0.12 Carol Chen also owns the unit
    `ou=groups` (the demo names a unit's owners in `seeAlso`, the one DN attribute the standard
    class allows), so she creates and deletes groups there.

## Metrics dashboards

*Metrics → Dashboards* (creating and editing requires an administrator)

Out of the box, every directory has an **overview** generated from its form: entry count, new
entries per month (`createTimestamp`), a breakdown for every drop-down field and e-mail domain,
containers (for subtree directories), values per entry for multi-valued links, and field
completeness. Administrators can combine charts from any directories into **dashboards**:

- **Name**, **Description** and **Share with all signed-in users** (otherwise the dashboard is listed only for
  administrators, as *Admins only*).
- Up to 48 charts per dashboard. Each chart has a width (a third, half, two-thirds or full) and can
  be edited, duplicated, moved earlier or later, and removed.
- Charts are also added from the **Explorer** (**Add to dashboard**, to an existing or new dashboard).
- A viewer sees charts from directories they can't read as locked.

Chart settings:

| Setting | Values |
|---|---|
| Measure | **Count**, **Breakdown** (distribution), **Completeness**, **Over time** (timeline), **Numbers** (numeric) |
| Chart | number (stat), bars, columns, stacked bars, donut, line, area, table, depending on the measure |
| Attribute(s), split by | Attributes to measure; breakdowns can be split by a second attribute |
| Grouping (transform) | none, lower/upper case, e-mail domain, name in a DN (RDN value), parent container, first N characters, regex first group, date year/quarter/month/week/day |
| Top N, include "(none)", sort by count or label | Breakdown options (top 1–100, the rest as "Other") |
| Bucket, running total | Timeline: day/week/month/quarter/year, optionally cumulative |
| Measure values / values per entry, bins | Numbers: statistics plus a histogram with 2–50 bins |
| Extra filter | LDAP filter that narrows the chart |

!!! note "What can be charted"
    Administrators may chart any attribute of a directory's object classes. Other users are limited
    to the attributes the directory shows them (form fields, list columns and the title attribute) and
    to entry timestamps. The same rule applies to extra filters. Password attributes can never be
    charted or filtered on. User-supplied regular expressions run with a time budget (from v0.0.14
    50 ms per value and 2 seconds per chart), so a pathological pattern fails that chart instead of
    tying up the server. From v0.0.14 patterns the budget can't stop are refused when they are
    entered: repetition counts above 1000, a repeated part that can match nothing (such as
    `(a*)+`), and back-references. Values longer than 4096 characters are not matched.

Creating, changing and deleting dashboards is recorded in the audit log.

From v0.0.14:

- **Dates are grouped in UTC**, whatever the browser's or server's time zone, and weeks start on
  Monday.
- **A breakdown tells apart at most 20,000 distinct values**; values first seen after that are
  counted under "Other" (shown as, say, "Other (19995+)"), and the chart says so. An "over time"
  chart shows at most its last 1000 periods; a running total still includes earlier entries.
- **A chart that can't be computed** from the entries shows an error on its own; the dashboard's
  other charts are unaffected. Identical charts on one dashboard are computed once, and when several
  people ask for the same chart at the same time it is computed once for all of them.
- **Moving, renaming or resizing a chart in the dashboard editor**, or changing its chart type,
  doesn't compute the charts again; changing what a chart measures does.

From v0.0.11 a dashboard's results stay as they are, for each viewer, until that viewer clicks
**Refresh** (or reloads the page in the browser): opening the dashboard again shows them with the time they were computed and does not
compute them again. Saving a dashboard recomputes that dashboard for you; other pages keep what they
show. See [User guide → Metrics](user-guide.md#metrics).

## Data analysis

*Admin → Data analysis*

Saved analyses run on demand against live data, always as [background tasks](user-guide.md#background-tasks).
The list shows each analysis's sources and last run.

=== "Comparison"

    Compares **2–6 sources**. A source is a directory definition, optionally narrowed by a filter
    and given a label. Entries are matched by a **key attribute** per source (for example `uid`,
    `mail` or `employeeNumber`). A run reports:

    - keys missing from some sources
    - keys used by more than one entry in a source
    - compared attributes whose values differ, for keys present everywhere

    **Compared attributes** (up to 50) can use one attribute name for all sources or a different
    name per source. Options, all on by default: **Ignore case**, **Ignore extra spaces**,
    **Ignore the order of multiple values**, **Match keys regardless of case**. DN values always
    compare in normalized form. With no attributes, the run checks only whether each key exists in
    every source.

=== "Quality check"

    Checks **1–6 sources** against up to 100 rules. Each rule applies to one attribute and has a
    severity of **Error** or **Warning**:

    | Rule | Finds |
    |---|---|
    | Is present (`required`) / has a single value (`singleValue`) | Missing or multiple values |
    | Is unique (`unique`) | Values used by another entry, **within each source** or **across all sources**, optionally ignoring case |
    | Matches a pattern (`pattern`) | Values that don't match a regular expression (whole value), for example `B-\d{4}` |
    | Has a valid format (`format`) | Not a valid e-mail, phone, URL, number, integer, date or DN |
    | Is one of a list (`allowedValues`) | Values outside a comma-separated list |
    | Has a length between (`length`) | Values that are too short or too long |
    | Refers to existing entries (`dnExists`) | DN values (`manager`, `member`, ...) that point at entries that don't exist |

    **Check every form field's rules** adds the rules already configured on each directory's form
    (required, single value, format, pattern, maximum length and drop-down options). This checks the
    data against what the portal would accept today.

Running and results:

- **Run** returns at once. The page shows progress ("Reading Devices", entries read, and
  how far along the run is when the source has been read before). You can leave the page or cancel the run.
- The latest result of each saved analysis is kept on disk (`DATA_DIR/analysis-results/`) and
  reopens later. It is marked out of date when the analysis settings change afterwards.
- Running with unsaved changes keeps the saved result and shows the draft's result separately
  (*Results of an unsaved analysis*). From v0.0.14 each administrator keeps one draft result, which
  their next draft run replaces once it succeeds (whichever analysis it was for), and a saved
  analysis's task keeps only the run's summary: its findings are the stored result's until the
  analysis runs again.
- Counts cover every entry read. The list of individual findings is capped at
  `ANALYSIS_MAX_ISSUES` (default 50,000). The server pages, filters (by rule, severity, source and
  status) and searches the findings. From v0.0.14, when a quality check finds more than that, it
  keeps the worst (errors before warnings), not the first ones found; comparison rows are still
  capped in the order they are found. A value a rule's pattern can't be checked against within its
  limits is reported as a finding (*Could not be checked against ...*).
- **CSV download** includes every finding that matches the current filters, not just the page shown.
  Each export is recorded in the audit log (`analysis.export`).
- Each finding links to the entry.

Each source reads at most `METRICS_MAX_ENTRIES` entries.

## Audit log

*Admin → Audit log*

Every write goes to the directory as the service account, so the directory's own logs can't say
who made a change. The portal records it instead, in the `ens-audit/1` format shared by every ENS
application. The format, the outputs to Splunk and syslog, and integrity checking are described in
[Audit logging](../audit-logging.md).

| Recorded | Activity names | Includes |
|---|---|---|
| Entries created, updated, renamed, deleted (through a directory or **My profile**) | `entry.create`, `entry.update`, `entry.self_update`, `entry.delete` | Each changed attribute's values before and after. A delete keeps everything the entry held; a rename records `previousDn`. From v0.0.9 an update whose rename the directory refused after its other changes were made is recorded as what was done (a success), with `partial` saying that it was not renamed. `details.via` says why someone without write access could make a change (group access, and from v0.0.13 `sponsor-renewal`). From v0.0.14 each entry an import writes names the request the import came from (address, user agent, request id and session), also when the import runs as a background task |
| Entries ending soon (v0.0.13) | `entry.expiring` | The daily notice to an entry's sponsor ([entry expiry](configuration.md#entry-expiry)) |
| Imports | `data.imported` | From v0.0.14 an import with rows that failed is recorded with severity `warning` and the reason *N of M rows failed*; its outcome stays **Success**, since the other rows were written |
| Sign-ins and sign-outs (password or certificate) | `auth.login`, `auth.logout`, `auth.lockout` | For failures: the name tried, or the certificate subject, serial and issuer, and the reason. From v0.0.9 a wrong or revoked token presented to the audit pull API (`/api/audit/events`) is recorded as a failed `auth.login` with `method` `api-token` and the source address, never the token; repeats from one address within a minute are folded into one more event with a count. A certificate header that did not come from the portal's proxy is recorded with `reasonCode` `untrusted_certificate_header` and the connecting `peerAddress`. A revoked certificate, or one whose status is unknown, is recorded with `certificate_revoked` or `revocation_unknown`. A sign-in before the consent banner was acknowledged is recorded with `consent_required`. From v0.0.14 sign-in attempts refused by `LOGIN_RATE_LIMIT_PER_MINUTE` are one failed event per network block and minute, with `details.count`, and of the attempts refused after a lockout only the first in its window is recorded |
| Sessions ending | `auth.session-expired` | The reason: `idle`, `absolute`, `concurrent`, `account-removed`, from v0.0.9 `account-disabled` (the directory marks the account disabled or locked) or, from v0.0.14, `replaced-by-sign-in` (another user signed in in the same browser) |
| The consent banner | `auth.consent-acknowledged` | The client address |
| Password changes | `auth.password-changed`, `auth.password-reset` | A password attribute changed by the user themselves (`changed`), or by someone else through a directory (`reset`). The value is never recorded |
| Refused requests | `access.denied` | Method, path and reason (role, license, feature, CSRF header, the portal's own permission checks). Identical denials within 60 seconds are folded into one event with a count. From v0.0.9, when a client is refused on very many different paths at once, further denials are folded per person and reason whatever the path (`anyPath`). From v0.0.14 refusals of requests that are not signed in are folded per reason and network block (`details.network`, the /24 or /64) whatever the path, with a sample in `details.paths` and `details.distinctPaths` |
| Configuration changes | `grant.save`, `grant.revoke`, `definition.*`, `form.*`, `schema.import`, `schema.attribute_type.save/delete`, `schema.object_class.save/delete`, `dashboard.*`, `analysis.*` | The settings that changed, before and after |
| Group access requests (v0.0.7) | `group.access-requested`, `group.access-cancelled`, `group.access-approved`, `group.access-rejected` and, from v0.0.11, `group.access-expired` (by the system) | The group; for a decision also the request, the requester and the owner's note. From v0.0.11 also `until`: the end date asked for, or the one an approval granted; and for an expired request `afterDays`. The membership change itself is an `entry.update` with `details.via`. From v0.0.13 a governed request says `governed` and `governanceRequest`. From v0.0.14 an approval of someone already a member says `alreadyMember: true`, and the requests closed because their group was deleted outside group access are `group.access-rejected` by the system with `details.via` `group-change` |
| Group membership end dates (v0.0.11) | `group.membership-end-date`, `group.membership-expired` (by the system) | `group.membership-end-date`: the group and the member with the date before and after, or, for members added with an end date, the members, their number and the date. `group.membership-expired`: the group, the member and the date; **Failed** when the directory refused to remove the member. The removal itself is an `entry.update` by the system with `details.via` `group-membership-expired` |
| The license | `license.installed`, `license.rejected`, `license.mode-changed` and, from v0.0.14, `license.clock-reset` | The reason for a rejection; the old and new mode; for a reset of the recorded time, the time before and after (see [Configuration → License checks](configuration.md#license-checks)) |
| Exports | `analysis.export`, `data.exported`, `audit.exported` | Which analysis, run or filter |
| The audit trail itself and the system | `audit.*`, `system.started`, `system.stopped`, `job.*` | See [Audit logging](../audit-logging.md#what-is-recorded). From v0.0.14 also `audit.retention-blocked` (**Audit retention blocked**): events older than the retention period had to stay, because an output has not delivered them or a long run of events carries later times (a clock that was ahead) |

Every event records who did it (with their DN and sign-in method), the client address, an outcome
(**Success**, **Denied** or **Failed**) and a severity. Requests that fail validation and saves that
change nothing are not recorded. Password attributes, tokens, keys and license text are recorded
as `[redacted]`.

The page searches all retained history, newest first, by time range, category, activity, outcome,
severity, person, target, source address and free text. It shows 50 events per page. An entry's
**History** button opens the log filtered to that entry, including events from before a rename. A
search reads at most `ENS_AUDIT_QUERY_MAX_SCAN` events (2,000,000 by default) and says when it
stopped there. From v0.0.14:

- a search also stops after 20 seconds, and says so;
- the page counts matches only up to ten pages past the one shown (for example "551+ events · page 1 of 12+");
- two searches or exports run at once per API instance; a third waits up to 5 seconds, then is
  refused (*busy*, 429);
- the search, person, target and source address boxes follow the address when it changes by
  navigation (Back, a link), instead of keeping the old text.

From the page you can also:

- **Export** the current filter (up to 100,000 events) as CSV or NDJSON;
- **Verify integrity** of the hash chain. After retention has deleted old events, the oldest
  retained event must be the one right after the last event retention deleted, and chained to
  it (v0.0.9): events removed from the start of the store by any other means are reported as
  missing. Retention records how far it deleted next to the events (the file `audit-pruned`, or
  a row in the shared database), so this shows a deletion that left that record alone; someone
  able to rewrite both the events and the record is caught only by the copies your SIEM holds.
  The portal keeps no separate record of its newest event, so events removed from the end of
  the store are not reported either (see
  [what Verify integrity checks](../audit-logging.md#what-verify-integrity-checks)). From v0.0.14
  one check runs at a time (a second is refused while it runs), and events added while it runs no
  longer make it report a broken chain;
- see each output's **Delivery** status;
- create and revoke **API tokens** for a SIEM to pull events. From v0.0.14 a token expires: **Expires
  after (days)** when it is created, 90 by default (or `API_TOKEN_MAX_DAYS` if lower), at most
  `API_TOKEN_MAX_DAYS`; tokens made before
  v0.0.14 expire 90 days after the upgrade. The list shows each token's expiry and an **Expired**
  badge. Only an administrator by the directory (`ADMIN_USERS` / `ADMIN_GROUPS`, not a single
  sign-on provider's groups) can create one, and each pull checks, at most once a minute, that the
  token's creator still is one: once they are not (or their account is gone, disabled or locked),
  pulls get 401; while the directory can't be read, 503. When retention removed events a client had
  not read yet, the pull's answer says so (`X-Audit-Pruned-Through`); see the
  [API reference](api-reference.md#audit-log).

The page works whatever the license says. How long events are kept is an operator setting,
`ENS_AUDIT_RETENTION_DAYS` (default: keep everything); see the
[Operator guide](operator-guide.md#data-and-backups).

!!! note "Syslog over `tcp` and `tls` is best effort"
    These protocols have no delivery acknowledgement. From v0.0.9 the forwarder checks before each
    batch that the collector has not closed the connection, opens a new one after 30 seconds
    unused, and sends the batch last written on a connection that turned out broken again, so a
    collector restart can repeat up to one batch (the same event `id`s). A batch the collector
    does not take within 10 seconds fails and is retried. Where no event may be missing, use Splunk
    HEC or the pull API.

## LDAP directories (v0.0.6)

*Admin → LDAP directories*

A read-only view of the directories the portal connects to (they are configured in its environment;
see [Configuration → Several directories](configuration.md#several-directories)). For each: its
name and id, the base DN, its servers in the order they are tried (or **Round robin**), the server
the latest connection went to, whether it answers now (**Reachable** / **Unreachable** with the
error; **Check again** asks again), and whether the license enables it. Without the license feature
`multi-directory` only the first directory is enabled, and a notice says so. The same is available
as `GET /api/admin/directories`.

The order of the directories matters for certificate sign-in and single sign-on: an account found in
several directories signs in to the first in this list (two accounts in that directory still refuse
the sign-in). Such sign-ins are logged at WARN, and their `auth.login` audit record names the other
directories in `alsoMatched`: search the audit log for it to find accounts that exist in more than
one directory.

## Site-wide settings

Some settings are environment variables rather than admin-UI settings, so an operator changes them:

- login page text: `LOGIN_HINT`
- classification banner: `BANNER_TEXT`, `BANNER_FOREGROUND`, `BANNER_BACKGROUND`
- the DoD notice-and-consent banner: `ENS_CONSENT_BANNER_ENABLED` and its text
- session timeouts and limits: `ENS_SESSION_*`
- certificate-only sign-in: `PASSWORD_LOGIN_ENABLED=false`
- administrators: `ADMIN_USERS`, `ADMIN_GROUPS` (or each directory's `PORTAL_DIRECTORIES_<n>_ADMINUSERS` /
  `_ADMINGROUPS`)
- the directories and their servers: `LDAP_URL` (several servers for failover) or `PORTAL_DIRECTORIES_<n>_*`

See [Configuration](configuration.md).
