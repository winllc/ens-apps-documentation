# User guide

A walkthrough of every CertAlert screen for everyone who signs in. Administrator-only controls are
marked; they are described fully in the [Admin guide](admin-guide.md).

## Concepts in one minute

- CertAlert reads **people** (IC Persons) and **servers** (IC Non-Person Entities) from the
  directory and caches every certificate they publish. Nothing you see is fetched live from the
  directory; it is as current as the last sweep (or the changelog connector, if enabled).
- Every certificate has a **status**:

    | Status | Meaning |
    |---|---|
    | **Valid** | Expires beyond the warning window (30 days by default) |
    | **Expiring soon** | Expires within the warning window |
    | **Expired** | Past its *not after* date |
    | **None** | (entries only) Publishes no certificate |

- An entry's status is a **roll-up** of the certificates it still stands on. Old, already-expired
  certificates left behind by a correct renewal are ignored while something newer is still valid.
  A **person** needs every current certificate (their signing *and* encryption certificate), so
  the worse one counts. A **server** needs one good certificate, so the best one counts.
- A server's **points of contact** come from the directory's `serverPOC` plus contacts **added
  here**. They are who gets told about that server's certificates.

## Signing in

Some deployments first show a **notice and consent** page (the DoD banner). Read it and press
**I agree**; nothing signs you in until you do, and it is shown again for every new session.

CertAlert then offers up to three ways in:

1. **Client certificate**: if your browser presents a certificate that the directory publishes for
   you, you are signed in without a form. A certificate that the directory publishes for more than
   one person signs in nobody (from 0.0.4): use the password form or single sign-on, and ask your
   administrator.
2. **Directory password**: otherwise you see the **Sign in** page. Enter your directory username
   and password; they are checked by binding to the directory and never stored.
3. **Single sign-on**: where your organization has set it up, the **Sign in** page also shows a
   button for its identity provider (for example *Sign in with Entra ID*). You sign in there and
   come back signed in, provided the directory holds an entry for you. Signing out of CertAlert
   signs you out of the identity provider only where your organization has turned that on (from
   0.0.3); otherwise you stay signed in there.

From 0.0.9 a certificate or a single sign-on also needs your directory entry to be in good
standing: an entry that has been deleted, disabled or locked in the directory signs nobody in, and
while the directory cannot be reached such sign-ins are usually refused too (your organization
decides). Try again later, or use the password form, which the directory checks itself.

Messages on the sign-in page:

| Message | Meaning |
|---|---|
| *No client certificate was accepted…* | Always shown on the form: no usable certificate was presented |
| *That username and password were not accepted by the directory.* | Bind failed |
| *You have been signed out.* | After **Sign out** |
| *Your session has ended. Sign in again to carry on.* | Your session timed out after a period of inactivity, reached its maximum length, or was ended because you signed in elsewhere |

Your name is on the bar at the top right. Press it (or your initial, on a narrow screen) for the
account menu: your name and username, your role (**Administrator**, **Auditor** or **Reader**) and
how you signed in (**signed in via X509**, **LDAP**, **OIDC** or **SAML**), your directory DN, and
**Sign out**. An **Auditor** can read everything an administrator can and change nothing.

!!! note "Classification banner"
    Some deployments show a coloured bar with a classification marking across the top and bottom
    of every page. It is set by the operators.

## Navigation

From 0.0.7 the bar holds the inventory everybody uses, with administration in a menu of its own:

| Item | Page |
|---|---|
| **People** | `/users`: the people table (also the home page `/`) |
| **Servers** | `/servers`: the servers table |
| **Certificates** | `/certificates`: every certificate, with filters, exports and saved views |
| **Projects** | `/projects` |
| **Metrics** | `/metrics` |
| **Post-quantum** | `/pqc`: how ready every certificate is for a quantum computer (from 0.0.7). See [Post-quantum compliance](post-quantum.md) |
| **Administration** | A menu, for administrators and auditors: **Overview** (`/admin`), **Integrations** (`/admin/integrations`), **Audit log** (`/admin/audit`) and, from 0.0.7, **Email templates** (`/admin/email-templates`) |
| Bell icon | `/notifications`, with your unread count |
| Your name | The account menu (see [Signing in](#signing-in)) |

What your license does not include is left off the bar rather than offered and refused: Projects
needs the `projects` feature, Metrics `metrics`, Post-quantum `risky-names`, and Email templates
`notifications`. The page you are on is marked on the bar.

**One notice strip** under the bar says what you need to know about this copy before anything
else, on every page: a **Demo**, an **Evaluation** copy (and for how many more days), a
**Read-only** license (with **Install a license** for administrators) or a license due for renewal
(**Renew it**, for administrators).

**Sync directory** is at the top right of People, Servers, Certificates and the Administration
overview, for administrators. Each page has at most one other main action beside it, such as
**Mark all read** on Notifications or **New project** on Projects.

### Tables

From 0.0.7 the People, Servers and Certificates tables share one filter bar:

- **Search all columns**, a search box that searches every column, shown or not.
- **Filters**, which opens the filters; its badge counts those applied.
- **Chips**, one for each filter applied, beside the button. Press a chip to take that filter off;
  the focus moves to the next chip, or back to **Filters**.
- **Columns**, to choose the columns shown, with **Back to the default columns**. A hidden column still searches and sorts, and its value is in the expanded row. The
  choice is kept in your browser, for you, per table. From 0.0.9 a column shown after the table
  was built is searched by its own box in the footer too.

The *of N total* figure under a table is counted at most once a minute (from 0.0.9), so it can lag
a sync by up to a minute.

Status reads at a glance: what needs attention (**Expiring soon**, **Expired**) is a tinted
badge; what does not (**Valid**) is a plain word with a dot.

## People (`/users`)

### Status cards

Across the top: **Total**, **Valid**, **Expiring soon**, **Expired**: how many people are in each
rolled-up state.

### Filters

| Filter | What it does |
|---|---|
| **Certificates** | Any · Has an expired certificate · No expired certificate · Expiring soon · Valid only · Holds no certificate |
| **Show expired** switch | Off by default: people whose certificates have all lapsed are hidden (the chip says **Expired hidden**). Turn on to include them |
| **Expiring within** N days | The *next* certificate runs out within N days |
| **Last certificate expires** from / to | The day the *last* of their certificates runs out, as a date range |
| **Point of contact name** | People a `serverPOC` value containing this text could name: matches every address and form of their name |
| **Risky names** | Any · Anything flagged · Wildcard · Broad wildcard · Many names · Many domains · Bare hostname |
| **Project** | Only members of one project |

The filters applied are shown as chips beside **Filters**.

### The table

Columns shown by default (from 0.0.7): **Name**, **Email**, **Duty organization**, **Certs**,
**Status** and **Expires** (soonest). **UID**, **Title**, **Employee type**, **Country**, **Last
expires**, **Last synced** and **DN** can be added under **Columns**. It opens **soonest to expire
first**. The search box searches all columns, including hidden ones; the footer has per-column
search boxes for Name, UID, Email and Duty organization.

- Click a **name** to open the person's [details page](#person-details-usersid).
- The **link icon** next to the email opens the Servers table filtered to servers this person is a
  point of contact for.
- Click **+** to expand a row: extra attributes (DN, employee type, admin organization, telephone,
  IC networks…), the cached certificates in detail, and the last ten audit records with a link to
  all of them.

## Servers (`/servers`)

The same layout as People, for servers.

### Filters

| Filter | What it does |
|---|---|
| **Certificates** | **Hide expired** (default) · Any, expired included · Has an expired certificate · Holds one, none expired · Expiring soon · Valid only · Holds no certificate |
| **Only mine** switch | Servers you are a point of contact for (from the directory or added here). Shown only if your account has a directory entry |
| **Expiring within** N days | Next certificate expiring within N days |
| **Point of contact** | A contact whose name or address contains this text: searches `serverPOC`, contacts added here, and the identifiers of linked people |
| **Responsible** | When you followed a person's link, a chip **Responsible: *name*** says whose servers you are looking at; press it to clear it |
| **Last certificate expires** | Date range |
| **Risky names** | As on People |
| **Project** | Servers in one project |

A link can override the default with `?certState=`; the Metrics page uses this to show servers
holding risky names, lapsed ones included.

### The table

Columns shown by default (from 0.0.7): **Name**, **Points of contact**, **Lifecycle**, **Certs**,
**Status** and **Expires**. **URL**, **IP address**, **ATO**, **Duty organization**, **Last
expires**, **Last synced** and **DN** can be added under **Columns**.

The **Points of contact** cell shows the first contact, a **+n more** count, and **+n added** for
contacts added in CertAlert. Hover the count to see everyone. Expanding a row shows details,
certificates, the contacts editor and recent audit records.

## Certificates (`/certificates`)

Every certificate the directory publishes, one row each, with who holds it. Filter by text
(subject, issuer, serial, fingerprint, names, owner), state, people or servers, expiry window,
issuer, key algorithm and size, hash algorithm, revocation and, where licensed, risky names.

The columns shown by default are **Holder**, **Subject**, **Expires**, **State** and **Key**;
**Issuer** and **Hash** can be added under **Columns**. Where post-quantum readiness is licensed,
the **Key** column also marks a non-compliant, hybrid or quantum-safe key, linking to the
[Post-quantum](post-quantum.md) page.

- **Export** (a menu: **CSV** or **Excel**) downloads everything the filters match, without the
  paging. Each export is recorded in the audit trail.
- **Saved views…**, beside the search box, applies filters you kept under a name, for you only.
  Keep the current ones under **Filters** with **Save these filters as** and **Save view**.
- Tick server certificates and a form appears: **Add a point of contact to the selected servers**
  and **Add to selected** add one contact to all their servers, where you may manage them.
- Administrators can e-mail the current view on a schedule (**Scheduled reports**, **New scheduled
  report**).

See [Exports, saved views and scheduled reports](exports-and-reports.md).

## Person details (`/users/{id}`)

From 0.0.7 a details page leads with what it is about (the state of the certificates) and keeps
the directory's record of the entry for last. In order:

| Card | Contents |
|---|---|
| Header | Name, DN, and **Servers they are the contact for** |
| Summary | **Certificate status** (the roll-up), **Certificates published**, **First to expire**, **Last to expire** |
| **Current credentials** | The signing and encryption certificates currently held, issue gap, and flags |
| **Certificates** | Every cached certificate, soonest to expire first |
| **Post-quantum readiness** | Where licensed, each certificate's [post-quantum class](post-quantum.md#where-every-certificate-stands) and reason (from 0.0.7) |
| **Addresses this person answers to** | Directory addresses plus addresses **added here**. If you are allowed, add another address or a team list (tick **Group address**) and press **Add**. An administrator's identifier cannot be added |
| **Known to servers as** | Every value a `serverPOC` could use to name this person |
| **Projects** | Projects they are in; green badges mark projects they run |
| **Directory entry** | The directory's record, in three columns: **IC Person** (attributes), **Addresses** (the five schema addresses `mail`, `icEmail`, `internetEmail`, `niprnetEmail`, `siprnetEmail`) and **Organization** (duty organization and sub-organization, admin organization, country, IC member, last synced, ...) |
| **Audit records** | The entry's full history (searchable, filter by **Kind**) |

### Current credentials flags

| Flag | Meaning |
|---|---|
| **No signing certificate** | Nothing current signs |
| **No encryption certificate** | Nothing current can be encrypted to |
| **Issued apart** | Signing and encryption certificates issued more than the pair window (7 days) apart: one was renewed, the other was not |
| **Use not known** | Cached before key usage was read; the next sweep fills it in |

### Certificate details

Each certificate shows **Status**, **Valid from / to**, **Key** (algorithm and size), **Use**
(Signing, Encryption, Signing and encryption, Other, Unspecified) with key-usage bits, **SANs** with
a count and any risk badges, and **Revocation** status (with date, reason and detail). From 0.0.7
the **Serial**, the algorithms and the **SHA-256** fingerprint are behind **Serial, algorithms and
fingerprint**.

Risk badges:

| Badge | Meaning |
|---|---|
| **Wildcard** | One key answers for every name under a domain |
| **Broad wildcard** | A wildcard over a shared suffix such as `*.gov` or a bare `*` (shown red) |
| **Many names** | More SANs than the configured threshold (20) |
| **Many domains** | Names span more registrable domains than the threshold (3) |
| **Bare hostname** | A name with no domain, e.g. `web01` |

## Server details (`/servers/{id}`)

In order, from 0.0.7:

| Card | Contents |
|---|---|
| Header | Name, DN, and **Open** (the server's URL). From 0.0.4 the button is shown only when the directory's `serverURL` is an `http://` or `https://` address; any other value is shown as text among the attributes |
| Summary | As for people |
| **Certificates** | As for people |
| **Post-quantum readiness** | Where licensed, as for people (from 0.0.7) |
| **Points of contact** | Directory `serverPOC` (read-only) and contacts **added here**; editor if you may manage this server |
| **Projects** | Projects the server is in |
| **Endpoint** | The endpoint probe (see below) |
| **Post-quantum TLS** | Where licensed, the [post-quantum TLS test](post-quantum.md#testing-a-tls-endpoint) and its results (from 0.0.7) |
| **Directory attributes** | Attributes an administrator made editable; only shown if any are defined. Administrators can change values here; they are written to the directory |
| **Directory entry** | The directory's record: **IC Non-Person Entity** and **Organization** |
| **Audit records** | As for people |

### Managing contacts

If you are a point of contact for the server, run a project containing it, or are an
administrator, you can add contacts: start typing a name and pick a person, or type an email
address, and press Enter. Remove a contact added here with its close button. Each contact shows
whether it is linked to a directory entry, where alerts go, and who added it.

### Endpoint probe

Shown to people who may manage the server, when the entry has a `serverURL` or `icServerAddress`
and the probe is enabled (from 0.0.8 not to auditors). Choose a **Port** (defaults to the URL's
port, or 443) and press **Check**. CertAlert opens a TLS connection, reads what the server presents
and compares it with the newest certificate the directory publishes.

- From 0.0.8 an entry whose host is a loopback, link-local or cloud metadata address, or another
  address the deployment refuses, is answered *refused* without anything being opened.
- From 0.0.9 the same server can be checked again only after 10 seconds, on any port, and at most
  four checks run at once on each CertAlert replica; another is turned away as busy for a moment.
- From 0.0.9 an endpoint given as an IP address is matched only by a certificate naming that
  address (an IP-address SAN), never by a DNS name or the common name. Before, an IPv6 endpoint
  named that way was reported as **Name does not match the certificate**.

| Finding | Meaning |
|---|---|
| **Serving the current certificate** | All good |
| **Serving a superseded certificate** | It is published, but an older one: the renewal was never installed |
| **Certificate not published by the directory** | The directory has never held what is being served |
| **Nothing published to compare with** | The entry publishes no certificate |
| **Presented certificate has expired** / **is not valid yet** | The served certificate's own dates |
| **Name does not match the certificate** | The host is not a name on the certificate |
| **Self-signed** | Issuer equals subject |
| **No intermediate certificates sent** | Only the leaf was sent |

The result also shows the presented certificate (subject, issuer, serial, dates, names, key,
chain length), protocol and cipher. Nothing is stored; the audit trail records that the probe was
run and by whom.

From 0.0.7 the **Post-quantum TLS** card below it tests whether the endpoint negotiates
post-quantum key exchange, and keeps the results: see
[Testing a TLS endpoint](post-quantum.md#testing-a-tls-endpoint).

## Projects (`/projects`)

A project is a name, a description, and a set of people and servers: "what these are for", which
the directory cannot say.

- The list shows each project with its description, number of people and servers, and creation
  date.
- **New project**, at the top right: enter a name and description and press **Create**
  (administrators by default; anyone if the deployment allows it).
- Click a project to open it (`/projects/{id}`): its **People** and **Servers** cards, **Find a
  person** / **Find a server** boxes to add members, close buttons to remove them, and links to
  **Its people in the table** / **Its servers in the table** (the search tables filtered to the
  project).
- A star marks **project administrators**. Administrators see **Make admin** / **Step down**.
  Project administrators manage contacts on the project's servers and are told when their
  certificates are expiring.
- From 0.0.9 the controls that change a project are shown only to those who may use them, and two
  projects cannot have names that differ only in case.
- From 0.0.9 the **Find a person** and **Find a server** boxes work from the keyboard: Tab or the
  down arrow reaches the suggestions, the arrows move through them and Escape closes them.

Removing an entry from a project, or deleting a project, changes nothing about the entry itself.

## Notifications (`/notifications`)

Reached through the **bell** in the navigation bar, which shows your unread count.

The table lists your notifications with **When**, **Severity**, **Kind**, **What**, **About**
and **Email** columns, paged with **Previous** / **Next**. Kinds:

| Kind | When it appears |
|---|---|
| **Certificate status** | A certificate you are responsible for crossed into *expiring soon* or *expired*. Not repeated for the same certificate and state within a week. From 0.0.4 you are told once more, with **Severity** *critical*, when an expiring certificate comes within the critical window (7 days by default), and not at all about an old certificate that has already been renewed |
| **Expiry summary** | The daily round-up: everything of yours expiring within the configured number of days. You have **one** of these; it is updated when something changes (and becomes unread again), and removed when everything in it has been dealt with |
| **Certificate revoked** | The revocation check found one of your certificates revoked |

Mark one read from its row, or all with **Mark all read** at the top right. **Previous** and
**Next** go back 10,000 notifications at most (from 0.0.8). The **About** column names the entry a
round-up covers, linked to its page, or says how many it covers (from 0.0.3; before, it showed the
reader's own name).

!!! warning "Nothing here? Check the allowed base DNs"
    From 0.0.8 nobody is notified about an entry outside the **Allowed base DNs** listed on this
    page, and nobody about anything while the list is empty: the page then opens with a red
    warning, *No notifications are being sent to anybody*. Only an administrator can add a base
    DN; see [Admin guide → Allowed base DNs](admin-guide.md#allowed-base-dns).

You are responsible for a certificate if it is your own, or if it belongs to a server where you
are a point of contact (directory or added here, including via a group address), or to a server in
a project you run. A person's signing/encryption pair is reported as **one** line, dated by the
sooner of the two. A certificate that has been replaced by a newer one with the same subject and
use drops out of the round-up. From 0.0.4 one that expired and was **not** replaced stays in it,
even when the other half of your pair is still current, and the round-up email is one message per
address: if several entries share your address, their certificates arrive together.

The **Expiry round-up** card shows **Email the round-up this many days before expiry**
and who set it, and the **Allowed base DNs** card below it lists the parts of the directory
notifications are sent about, who added each and when, and how many people and servers are
outside them. If email sending is off, the card says so: the round-up then appears only on this
page. Administrators also see **Save**, **Dry run** and **Run it now** (see the
[Admin guide](admin-guide.md#notifications-administration)).

## Metrics (`/metrics`)

Directory-wide reporting, all computed by the database, and from 0.0.8 worked out at most once a
minute, so a sync shows within the minute. From 0.0.7 a strip across the top is
followed by three sections: **Expiry** (Issued against expiring, Falling due, Notifications),
**Certificates** (keys, digests, signature algorithms, issuing authorities, issuance, revocation,
risky names) and **Directory** (the directory, people and servers by organization).

| Card | Shows |
|---|---|
| Top strip | **Certificates cached**, **Valid**, **Expiring soon**, **Expired** |
| **Issued against expiring** | Bar chart, one bar per month for a year either side of today: certificates issued (left) and expiring (right). Bars right of the marker are renewals not yet done |
| **Key algorithms and sizes** | Count per key algorithm and size |
| **Signature digests** | Count per hash (for weak-hash reports) |
| **Falling due** | Already expired, within 7 / 30 / 90 days, within a year |
| **Notifications** | People told, still unread, emailed, channel deliveries, deliveries that failed |
| **The directory** | IC Persons and IC Non-Person Entities (and how many publish no certificate), projects |
| **Risky names** | Certificates flagged per risk, with a link to **the servers holding them** |
| **Issuance** | Issued in the last 30 / 90 days and year; average validity (over the last year) |
| **Issuing authorities** | Counts by issuer |
| **Revocation** | Counts by state, recent revocations, reasons, staleness of the oldest answer |
| **People by organization** / **Servers by organization** | Breakdown by duty organization, sub-organization and employee type; *not stated* where the directory has no value |
| **Signature algorithms** | Counts per signature algorithm |

## Error pages

| Page | When |
|---|---|
| Not found | The entry is not in the cache (the directory may have stopped publishing it). **Back to the directory** returns to People |
| Error | Anything else, worded by HTTP status. A 401 offers a sign-in link |

A change that you are not allowed to make is refused where you made it. From 0.0.9 such a refusal
no longer sends you to the sign-in page while your session is still good: the page says the change
was not allowed. The warning two minutes before your session would time out (from 0.0.8) counts
your activity in every tab of CertAlert, and says *Your session has ended* as soon as the server has
ended it.

Need more? See [Troubleshooting](troubleshooting.md).
