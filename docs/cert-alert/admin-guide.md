# Admin guide

This guide is for **application administrators**: people holding `ROLE_ADMIN` inside CertAlert.
It covers everything an administrator can do in the UI and API. Deployment-level tasks
(configuration files, backups, upgrades) are in the [Operator guide](operator-guide.md).

## Becoming an administrator

CertAlert has no user database and no role-management screen. Roles come from configuration and
the directory:

| Role | Who gets it |
|---|---|
| `ROLE_USER` | Everyone who signs in successfully |
| `ROLE_AUDITOR` | Anyone matching `cert-alert.security.auditor-identifiers`, in a directory group listed in `security.groups.auditor`, or in an identity provider group listed in that provider's `auditor-groups`. Reads everything an administrator reads and changes nothing |
| `ROLE_ADMIN` | Anyone matching a value in `cert-alert.security.admin-identifiers`, in a directory group listed in `security.groups.admin`, or in an identity provider group listed in that provider's `admin-groups` |
| *Project administrator* | Granted per project, in the UI, by an administrator (see [Projects](#projects-and-project-administrators)) |
| *Point of contact* | Derived from the directory's `serverPOC` and contacts added in CertAlert; grants rights over that server |

`admin-identifiers` is matched against a person's `uid` or their entry's DN, and nothing else.
An e-mail address, even one the directory publishes, is ignored, with a startup warning naming the
uid to list instead; common, display and preferred names never count. A DN contains commas, so
give it its own YAML list item:

```yaml
cert-alert:
  security:
    admin-identifiers:
      - bob
      - "uid=carol,ou=people,dc=example,dc=gov"
```

Changing the identifier lists means changing configuration and restarting. Group membership
counts at the person's next sign-in; see [Single sign-on and roles](single-sign-on.md#roles). On a fresh deployment, when
the cache is still empty, a password sign-in resolves roles from the directory entry just bound
against, so the first administrator can run the first sync.

You can tell your role from the account menu (press your name, top right), which reads
**Administrator**, **Auditor** or **Reader**, followed by how you signed in (**signed in via X509**,
**LDAP**, **OIDC** or **SAML**). From 0.0.7 the administration pages are under one
**Administration** menu on the bar, for administrators and auditors: **Overview** (`/admin`),
**Integrations**, **Audit log** and, where the license includes notifications, **Email
templates**. (Before 0.0.7 they were three items on the bar: **Admin**, **Integrations** and
**Audit log**.) An auditor sees the same pages with every control that would change something
hidden.

The full matrix of who may do what is in [Security → Permissions](security.md#permissions-matrix).

## Syncing the directory

The **Sync directory** button sits in the page header of the **People**, **Servers**,
**Certificates** and **Administration** (overview) pages, for administrators only. (From 0.0.7 it
is no longer on the Audit log and Integrations pages.) It runs both sweeps (people, then servers) and shows a
badge per job, for example `users: 104 seen, 3 new` (red if the job had errors). Tables refresh
automatically. From 0.0.4 a job's errors are the entries that could not be stored (each is named
in the log), and a sweep the directory cut short at its size limit fails rather than showing a
partial count; see [Troubleshooting → Syncing](troubleshooting.md#syncing).

Sweeps also run nightly on a schedule. A sweep you trigger is recorded in the audit trail as
yours. For prune, refresh, certificate clean-up and changelog polls, use the
[API](api-reference.md#sync-and-jobs).

When the changelog connector is enabled, the header also shows its state: **Live · change N**,
**N changes behind**, from 0.0.9 **Ahead of the directory** (the directory's changelog was reset
and the connector is catching up with its new numbering), or **Connector stopped**. From 0.0.9
the badge appears only while the connector is switched on.

## The Administration overview (`/admin`)

**Administration › Overview**: administrators, and auditors read-only. It has four parts, and a
line at the foot saying what the license allows, with **Manage the license**.

### 1. Audit counts

One strip: **Records kept**, **Last 24 hours**, **Last 7 days**, and **People and jobs** (distinct
actors). Together they say whether anything is running at all. From 0.0.9 they are worked out at
most once a minute, and **People and jobs** counts distinct actor ids (events from before actor ids
were recorded have none).

### 2. Revocation

Shows revocation counts and the **Refresh revocation statuses** button, which runs the nightly
revocation check now. It downloads every authority's CRL and asks an OCSP responder about
certificates no CRL covers, so on a large directory it takes a while; the button disables itself
while running and reports how long it took.

| Status | Meaning |
|---|---|
| **Revoked** | The authority lists this serial |
| **Not revoked** | The authority was asked and does not list it |
| **Unknown** | Asked, no usable answer (unreachable, unparseable, or nowhere to ask). From 0.0.4 also when the only CRL available is past its next update and does not list the certificate, or is not the certificate's issuer's |
| **Not checked** | Never asked |

A certificate found revoked is recorded in its entry's audit trail and its contacts are notified
once. From 0.0.4 it stays **Revoked**, with its date and reason, through a later check that gets
no answer (its detail then says *Still revoked; the last check got no answer*); earlier releases
turned it **Unknown** and announced it again when the authority answered. Configuration (`issuer-directory`, `default-crl-url`, `default-ocsp-url`, …) is described
in [Configuration → Revocation](configuration.md#revocation-cert-alertrevocation).

### 3. Editable directory attributes

CertAlert is normally read-only toward the directory. Here an administrator can name **server
entry attributes** that may be edited from each server's page. Values are not stored in
CertAlert: they are read from the entry when shown and written back with an LDAP modify when
changed.

To make an attribute editable, press **Add an attribute**, fill in the form and press **Make
editable**:

| Field | Meaning |
|---|---|
| **Directory attribute** | The LDAP attribute name, e.g. `ATOStatus` (required) |
| **Shown as** | Label on the server page; defaults to the attribute name |
| **What it is for** | Help text shown under the control |
| **Kind** | **Free text**, **Drop-down** (one of the listed choices) or **Yes or no** |
| **Values** | **One** or **Several** (Yes/No is always one) |
| **Choices, one per line** | Options for a drop-down |

Existing definitions are listed above the form and can be edited (the form switches to edit mode
with **Cancel**) or removed. Removing a definition only stops it being offered; the directory keeps
whatever values it holds.

From 0.0.9:

- **Some attributes cannot be made editable**: those that hold certificates, contacts, identity or
  access control (`objectClass`, `userCertificate` and the other certificate and CRL attributes,
  `cn`, `uid`, `member`, `uniqueMember`, `memberOf`, `aci`, `userPassword`, `nsAccountLock`,
  `serverPOC`, the operational attributes, and whichever attributes this deployment maps
  certificates, contacts and server names from). Saving a managed `userCertificate` empty would
  have deleted a server's certificates with the clean-up switched off. Such a definition is
  refused with the reason.
- **Labels and attribute names are unique whatever their case**: a second `ATOStatus` spelled
  `atostatus` is refused, as are two definitions saved at the same moment with the same name.
- A label, description, attribute name or choice longer than it can be kept, or a definition with
  no kind, is refused with the limit rather than failing.

Rules worth knowing:

- **Yes or no** writes `TRUE`, and "no" means the attribute is absent.
- Clearing any value removes the attribute from the entry.
- Writes go out as a single replace; the entry is read back so the cached row (for example the
  `ATOStatus` column) updates without waiting for a sweep.
- The directory's schema and ACLs have the last word: a refusal is shown as the directory
  returned it. If CertAlert binds anonymously, the page says it can read but not write.
- **The service account needs write access to exactly these attributes.**
- Only administrators can set values (`PUT /api/v1/servers/{id}/attributes/{defId}`); anyone signed
  in can read them.
- Every write is recorded on the server's audit trail (**Attribute set** / **Attribute cleared**).

### 4. System audit log

A card that says what the audit trail holds and how far back it goes, with **Open the audit log**.
The trail itself, in the `ens-audit/1` format, with sign-ins, refusals, settings, the license and
job runs as well as entry changes, is on **Administration › Audit log** (`/admin/audit`): search
and filters (shown as chips: **From**, **To**, **Category**, **Action**, **Outcome**, **Severity**,
**Actor contains**, **Target contains**, **Source IP**), an **Export** menu (**CSV** or
**NDJSON**), **Verify integrity**, delivery status and SIEM API tokens (**New token**). From 0.0.4
**Verify integrity** also reports events missing from the start or the end of the trail that
retention did not remove (*Broken at seq N: seq N to M are missing …*). See
[Audit logging](../audit-logging.md).

On a large trail, from 0.0.8 and 0.0.9:

- **Free-text search needs a From date** and covers at most 92 days (0.0.9): it reads every event in
  its window, so typing in it fills **From** with 30 days ago, and a wider window is refused with
  the reason. **Next** reads below the last record shown rather than counting past the pages
  before, and the total and the header figures are worked out at most once a minute. In the search
  terms, `_` and `%` are literal characters (0.0.9; before, they matched any character).
- **Verify integrity** runs one at a time across every replica (0.0.8): pressing it while a
  verification is running says so, and the running one's result is recorded as `audit.verified`.
  A verification that meets retention pruning at the same moment no longer reports the trail
  broken (0.0.9).
- **Export** submits a form with the CSRF token (0.0.9; the API is a `POST`).
- **Delivery** shows *n/a* as the backlog of stdout and the file (0.0.9): each replica writes them as
  its events commit, so nothing waits for them, and their last sequence number and error are those
  of the replica serving the page. Before, a replica just restarted showed the whole trail as
  waiting there. A Splunk event that HEC refuses on its own is set aside, recorded as
  `audit.delivery-skipped`, and the rest still arrive (0.0.9).
- A row opens from the keyboard, with a button in its time cell (0.0.9).

What happened to one entry is also on its own page, under **Audit records**: discovered, pruned,
certificates published, withdrawn, deleted, revoked or changing status, contacts, addresses and
project roles added and removed, attributes set and cleared, endpoint probes (and, from 0.0.7,
post-quantum TLS tests), and alerts sent or failed. Only *changes* are recorded: a sweep that
finds the directory unchanged writes nothing. Records outlive what they describe; after a prune
the record keeps the entry's DN and name. Retention is off by default (see
[Configuration → Audit trail](configuration.md#audit-trail)).

## Integrations: API tokens and webhooks

**Administration › Integrations** (`/admin/integrations`) is where other systems are let in and
told about events. Administrators manage it; auditors can look.

- **API tokens**: press **New API token**, give it a name, scopes and an optional expiry; the token
  is shown once.
  The list shows each token's scopes, expiry and last use, and **Revoke** stops it at once. A token
  is never more than its creator's directory roles today. From 0.0.9 each token's state is the one
  its next use would meet: **revoked**; **expired** (past its own expiry, or older than
  `cert-alert.api.max-lifetime`); **out-ranked** (its creator's roles, as their sign-ins have
  narrowed them, allow none of its scopes; it never gets them back); otherwise **active**. Before,
  the last two were listed as active although every use was refused. A creator gone from the
  directory or disabled since shows only when the token is used. See
  [API reference → API tokens](api-reference.md#api-tokens).
- **Webhooks**: press **New webhook**, give an `https://` URL, choose events (`certificate.expiring`,
  `certificate.expired`, `job.completed`, `job.failed`) and a format (CertAlert JSON, Slack or
  Microsoft Teams); the signing secret is shown once. **Send a test**, **New secret** and the
  **Deliveries** log help set up the receiver. **Disable** stops a webhook and, from 0.0.4, gives
  up on what is still queued for it; it works even when the webhook's host no longer resolves.
  From 0.0.9 a webhook whose URL the current secret key cannot read (the key changed or is
  missing) is listed as such rather than breaking the list, can still be renamed, disabled, given
  a new secret or deleted, and offers **Enter the URL again**. See [Webhooks](webhooks.md).
- **Copy** beside a token or a secret shown once says *Copied* only when the copy worked (from
  0.0.9); otherwise it leaves the field selected and says to press Ctrl+C.

Ask your operators to set `cert-alert.webhooks.secret-key` before you add the first webhook, so the
secrets and URLs are stored encrypted.

## Scheduled reports

On the **Certificates** page, set the filters, then press **New scheduled report** in the
**Scheduled reports** card to e-mail that export as CSV or Excel daily, weekly or monthly to up to 20 addresses. Each run checks again that you are
still an administrator in the directory and that every recipient is in
`cert-alert.exports.report-recipient-domains`; until your operators set that, nothing can be
scheduled. From 0.0.8 **Send now** sends the report once, in the background: the button is
disabled until the send has finished, and the page says whether it went or why not. Pressing it
twice, or while the schedule is sending the same report, sends it once. See
[Exports, saved views and scheduled reports](exports-and-reports.md#scheduled-reports).

## Notifications administration

On the **Notifications** page administrators get extra controls, in the **Expiry round-up** card:

| Control | Effect |
|---|---|
| **Email the round-up this many days before expiry** + **Save** | Sets how far ahead the daily round-up looks (1–365 days). Everyone sees the value and who set it; only administrators can change it. Overrides `cert-alert.notifications.digest.window`. |
| **Dry run** | Builds every round-up message and sends none, writes no notifications, and shows who would hear and the rendered messages in **What the round-up would send** (up to 25 shown; the count gives the total). Works whether or not email is enabled. A message that failed to build (for example a template the sandbox refuses) is shown in red at the top. If nothing would be sent, a note says why. From 0.0.7 it runs in the background, so a large directory does not hold the page; see below. |
| **Run it now** | Runs the round-up now: writes notifications and, if email is enabled, sends mail. The line beside the button gives the result (*N expiring, N told, N emailed*) and, where it applies, a note. (Before 0.0.7 the button read **Run the expiry round-up**.) |

The lead-days setting decides the round-up only. The page and the operator alert channels still
report a certificate crossing into `EXPIRING_SOON` (based on `warning-threshold-days`) regardless.

From 0.0.4:

- **One message per address.** Where several entries publish the same address (a person's second
  account, or a person and a contact added by address), their certificates go out in one message,
  each credential once. Each entry still has its own round-up on the page.
- **The message cap.** A run sends at most `cert-alert.notifications.email.max-per-run` (500)
  messages. Where that binds, the soonest expiries are mailed first and the longest-expired wait,
  and the note says *Stopped at the 500 message cap for one run …; N message(s) were not sent this
  run*. A dry run counts them the same way. Ask your operators to raise the cap.
- **A lapsed half of a pair stays.** A person whose signing certificate expired and was not
  renewed keeps being told, although their encryption certificate is current (and the other way
  round).
- **Escalation.** A certificate reported as a `WARNING` when it came into the warning window is
  reported once more, as `CRITICAL`, when it comes inside `critical-threshold-days` (7 by
  default). A certificate its entry has already renewed raises no alert when it lapses.

From 0.0.7:

- **A faster round-up.** The round-up reads in batches: the points of contact of a few hundred
  servers at a time rather than one server at a time, the round-ups already held once rather than
  per person, and a real run lets go of what it has read before it writes. Measured over 20,000
  people holding a pair each, 5,000 servers and 50,000 certificates (4,845 people to tell, an
  in-memory database), a real run went from about 23 seconds and 15,411 database statements to
  about 2.6 seconds and 2,673; a dry run from 6,953 statements to 60. Over a database across a
  network, the statements are what cost.
- **The dry run in the background.** **Dry run** asks for a rehearsal as a job (the card fills
  in when it has finished), one at a time and under a lock of its own, so it never holds up the
  real round-up. It reads in a read-only transaction and still builds every message within the
  cap, so it cannot disagree with a real run about which would fail to build. It is not recorded
  as a run of the round-up: no `job.completed` record, metric or webhook says it went. It leaves
  a run (`GET /api/v1/jobs/{id}`) and the `job.requested` audit record of who asked.
- **What the messages say** is edited under **Administration › Email templates**: see
  [Email templates](#email-templates).

From 0.0.8:

- **A rehearsal at a time.** A dry run asked for while another is running, either way and on any
  replica, is answered *409 Conflict* rather than run beside it.
- **The note says what was left out**: a round-up run from the page says how many entries it left
  out for being outside the [allowed base DNs](#allowed-base-dns), and why nothing went where the
  list is empty.

From 0.0.9:

- **Messages left to another replica.** A round-up run while another replica is sending the outbox
  leaves its messages to that replica's pass, and the line says *N message(s) queued; another
  replica is sending* rather than counting them as emailed.
- **A dry run is not counted** in `ens_certalert_digest_truncated_total` when it reaches
  `digest.scan-limit`; it still logs the warning, marked `(dry run)`.

### Allowed base DNs

From 0.0.8 the **Allowed base DNs** card on the Notifications page decides **who is notified about
at all**. Notifications (the round-up, the alerts as certificates cross into a bad state,
revocations) are sent only about an entry, a person or a server, whose DN is one of these or is
under one. For an allowed entry nothing else changes: every point of contact is told, addresses
with nobody behind them, project administrators and the person themselves included. An entry
outside the list has nobody told about it.

!!! danger "Nothing is sent while the list is empty"
    No email, and nothing on the Notifications page, about anybody. A new installation and one
    upgraded from 0.0.7 or earlier both start that way. Add the base DN of each part of the
    directory you are answerable for, for example `ou=servers,dc=example,dc=gov` and
    `ou=people,dc=example,dc=gov`, before relying on notifications.

- **Adding one.** Type it in **Add a base DN** and press **Add**. (In 0.0.8 the button did nothing,
  because of a script error; from 0.0.9 it works. In 0.0.8 the list could be started from the
  configuration, below, or through the API.) The same base spelled twice is refused, and so is
  something that is not a DN, with what is wrong with it. Each row has a remove button, and you
  are asked to confirm before removing the last one.
- **How it matches.** Against the entry the certificate belongs to, never against the people being
  told. DNs are compared a component at a time: case and the spaces around `=` and `,` do not
  matter, an escaped comma is part of a value, and `cn=x,ou=OtherServers,dc=example,dc=gov` is not
  under `ou=Servers,dc=example,dc=gov`, however its text ends.
- **Who sees it.** Anybody signed in sees the list, who added each base and when, and how many
  servers and people are outside it (an indication, counted on the DN as the directory spells it).
  Only an administrator can add or remove one; each change is audited as `allowed-base-dn.added`
  or `allowed-base-dn.removed`, and applies to the next notification on every replica.
- **While it is empty** it is hard to miss: a warning in the log at startup and at every round-up,
  a red warning at the top of the Notifications page, and a notice under the bar on every page an
  administrator opens. Round-ups already on the page are left alone meanwhile.
- **From the configuration.** `cert-alert.notifications.allowed-base-dns`
  (`CERT_ALERT_NOTIFICATIONS_ALLOWED_BASE_DNS_0`, `_1`, ...; Helm `notifications.allowedBaseDns`)
  starts the list when it is empty at startup, and is never applied again, so a base removed here
  stays removed. See [Configuration → Notifications](configuration.md#notifications-cert-alertnotifications).
- **Not affected**: the operator alert channels, webhooks, and a test of an email template, which
  goes to the administrator asking.

## Email templates

From 0.0.7, **Administration › Email templates** (`/admin/email-templates`) is where the round-up's
wording is changed, in the browser, without a template directory or a restart. It is on the menu
where the license includes notifications. Administrators edit; auditors open, read and preview,
and save nothing. In the demo everybody can preview and nobody can save.

### The templates

| Template | What it is |
|---|---|
| **Your certificates** (`expiring-user`) | To a person, about the certificates issued to them |
| **Servers you are a contact for** (`expiring-server`) | To a point of contact, about the certificates on the servers they look after |
| **Shared parts** (`fragments`) | The header, the table of certificates and the footer both messages are built from. HTML only, and not a message on its own |

Each message has an HTML half and a plain-text half. The **Templates** table says, for each half,
where its text comes from now:

| Source | Meaning |
|---|---|
| **Edited here** | Saved on this page; it wins over both of the others |
| **Override directory** | A file in the operators' template directory (`cert-alert.notifications.email.template-directory`) |
| **Packaged** | The template that ships with CertAlert |

The two halves are decided separately: saving a change to the HTML alone leaves the plain text
coming from wherever it came from. **Reset to default** takes this page's edit away and hands the
template back to the directory, or to the packaged one. The subject line is not a template: it is
`subject-prefix` from the configuration followed by the round-up's headline, and the page says so.

### Editing, previewing and saving

Press **Edit** (**Open** for an auditor) beside a template. The editor holds the **HTML** and
**Plain text** halves and an optional **Note for the history**. Then:

- **Preview** renders what is in the boxes, saved or not, and saves and sends nothing. Choose what
  to render it against: **The sample, greeted by name**, **The sample, without a name**, or
  **Somebody in the directory** (find a person or a server, and choose **Who**), to see the
  message they would get from the next round-up. From 0.0.9 that message holds exactly what the
  round-up would report: not renewed certificates, not a server's leftovers beside the one it
  stands on, and expired ones only as `include-expired` and the look-back allow; where none is due
  it shows the soonest to expire and says so. Before, it showed every certificate the entry held.
  For the shared parts, **Show the shared parts in** chooses which message to show them in. The HTML is shown in a sandboxed frame with scripts off,
  with the plain text under it.
- **Save** checks the template against the [sandbox](#the-sandbox) and renders it against every
  sample (a person named and unnamed, a signing and encryption pair, certificates expired and
  expiring; for the shared parts, both messages) before anything is saved. If any of that fails,
  nothing is saved and the page lists every reason under *The sandbox will not take this:*, with
  its line number.
- **Send a test to me** mails the preview (what is in the boxes, against what you chose to render
  it against) to your own directory address, through the outbox, with *[Test]* before the subject.
  It is offered only where a mail server is configured.
- **Discard changes** puts back what is saved.

Templates are read again at the start of every round-up, so a save reaches every replica at the
next run. From 0.0.9 the page reads the saved text afresh too, so another replica's page no longer
shows an old text under the new version number, and a save made after somebody else saved a newer
version is refused (nothing is written; load the template again and redo the change). A version and
its audit record are written together: an edit that cannot be audited is not saved.

### History

Every save is kept as a version, with what it was (edited, reverted or reset), who, when and the
note. **Load into editor** puts a version's text in the boxes to look at or preview; **Revert to
this** saves it again as a new version, after the same checks as any save. A reset is a version
too, and holds no text.

Each save, revert, reset and test is audited: `email-template.changed`, `email-template.reverted`,
`email-template.reset` and `email-template.test-sent`.

### The sandbox

Every email template is rendered in a sandbox that can read the round-up and nothing else:
templates edited here, files in a template directory and the packaged ones alike. It is checked
when a template is saved and whenever one is loaded.

Allowed:

- `${...}` and `*{...}` expressions that read the round-up's properties (`${digest.headline}`,
  `${entry.ownerName}`, and a `th:each` loop's status), with indexing, literals (inline lists such
  as `{1, 2, 3}` only before 0.0.9), comparisons,
  `and`/`or`/`not`, arithmetic, conditionals (`? :` and `?:`), selection and projection;
- of the helpers, `#strings.listJoin`, `#strings.abbreviate`, `#strings.isEmpty`,
  `#strings.toUpperCase` and `#strings.toLowerCase`, and a collection's `size()` and `isEmpty()`;
- in the two messages, `th:insert` and `th:replace` of a fragment from `email/fragments`, named
  outright.

Refused: types (`T(...)`), `new`, beans (`@name`), functions and any other variable or method,
assignment, regular expressions (`matches`), message and link expressions (`#{...}`, `@{...}`),
preprocessing (`__${...}__`), inserting from anything but `email/fragments` or from a computed
name, unescaped output in HTML (`th:utext` and `[(...)]`), an empty template, a half over 65,536
characters, an expression over 1,000 characters, and from 0.0.9 an inline list. The renderer
resolves only these templates by name; it cannot read a file, the classpath or a URL.

A rendering is also held to how much work it does, so a short template that loops inside loops
cannot hold a thread or exhaust the memory. From 0.0.8 it stops at two million expressions
evaluated or 32 MB written. From 0.0.9 also at 1,000 operations in any one expression, 32 MB
produced by expressions (kept in a `th:with` or not), a joined list of 1 MB, and a time limit: 60
seconds for a message being sent, 5 seconds for a preview or the check before a save. Past any of
these the template is refused as one that *does too much*. Two previews or saves render at once on
each replica; a third is turned away and can be tried again a moment later. Before 0.0.9 a short
draft previewed by an auditor could stop the application. From 0.0.8 the checks read `th:`
attributes in any case (`TH:UTEXT`, `data-th-utext`), as Thymeleaf does; before, a capitalised one
got past them.

!!! tip "Braces in CSS"
    `${`, `*{`, `#{`, `@{` and `~{` are read as expressions wherever they appear, inside `<style>`
    too. Write a CSS rule as `* { ... }`, with a space, not `*{ ... }`.

What a template can read:

| Name | What it is |
|---|---|
| `${digest}` | The round-up: `recipientName` (may be empty), `headline`, `total`, `expired`, `expiring`, `certificateCount`, `ownerType`, `entries` |
| Each entry (`th:each="entry : ${digest.entries}"`) | `ownerName`, `ownerDn`, `subjectDn`, `issuerDn`, `serialNumber`, `serialNumbers`, `useSummary`, `pair`, `certificateCount`, `keyDescription`, `hashAlgorithm`, `days`, `daysAbsolute`, `expired`, `day`, `notAfter`, `summary`, `datedSummary` |

A name the round-up does not have in scope reads as empty; a property it does not have is an error
the save reports. The packaged templates are the best starting point: open one and press **Edit**.

## Post-quantum policy

From 0.0.7, the **Policy** card at the foot of the **Post-quantum** page is where an administrator
chooses the framework every certificate is judged by (NIST IR 8547, its high-impact deadlines, or
CNSA 2.0, whose values are unverified), and moves a milestone's date where the organization has
committed to another one. Every certificate is classified again in the background, and the change
is audited as `settings.changed`. See
[Post-quantum compliance → The policy](post-quantum.md#the-policy).

## Projects and project administrators

Projects group people and servers that belong together (see the [User guide](user-guide.md#projects-projects)).
Who may create, rename, delete and change membership of projects is governed by
`cert-alert.security.contact-editors`: administrators only by default (`ADMIN`), or anyone signed
in (`AUTHENTICATED`).

**Project administrator** is a role only an administrator can grant, whatever `contact-editors`
says. On a project's page each member has a **Make admin** / **Step down** button (administrators
only); a star marks members who run the project. A project administrator:

- may manage the points of contact on **every server in the project**, and run the endpoint probe
  (and, from 0.0.7, the post-quantum TLS test) on them;
- is **notified** when those servers' certificates are expiring, on the page and in the round-up.

Making someone a project administrator also makes them a member. Stepping down leaves them a
member; leaving the project gives up the role. Both are recorded on the person's audit trail.

From 0.0.9 project names are unique whatever their case: creating or renaming a project to a name
that differs from another only in case is refused (projects that already did keep their names).
The buttons that change a project are offered only to those who may use them, so readers and
auditors are no longer shown buttons that fail. Joining or leaving a large project no longer
loads the whole project.

## Managing points of contact and addresses

### Server contacts

On a server's expanded row or details page, the **Points of contact** editor shows the directory's
`serverPOC` (read-only) beside contacts **added here**. Add a person (pick from the list) or type
an email address; an address the directory knows is linked to its owner. Contacts added here
survive sweeps and receive alerts like directory contacts.

Who may edit a given server's contacts:

| May edit | How |
|---|---|
| A point of contact for that server | Named in `serverPOC` by any value that names them, or added here |
| A project administrator of a project containing it | Granted by an administrator |
| An administrator | Always |
| Anyone signed in | Only when `contact-editors: AUTHENTICATED` |

Anyone else receives a 403 and the UI hides the controls. An auditor is not offered contact
editing, the endpoint probe or the post-quantum TLS test (from 0.0.8), or address edits (from
0.0.9), even with `contact-editors: AUTHENTICATED`.

A bulk addition from the Certificates page for a person who is not in the directory is refused as
a whole (from 0.0.9), and a server where the same contact was added at the same moment is reported
as already having it.

### Addresses a person answers to

On a person's page, **Addresses this person answers to** lists their directory addresses and
addresses **added here** (personal or **Group address**, such as a team list). An added address
joins the set a `serverPOC` is matched against, so servers named after it become theirs
immediately. A group address can be added to several people; each becomes a contact for the
servers named after it.

Editing addresses is governed by `contact-editors` (administrators by default), because an address
binds a person to every server named after it.

An added address never makes anyone an administrator: `admin-identifiers` is matched only against
what the directory publishes. An address that `admin-identifiers` names cannot be added at all; the
request is refused with a 400 that says so. An address added before it was named there stays: it
still binds servers and grants nothing.

## Directory-writing jobs

Two jobs change data permanently. Both are off by default and both have previews.

| Job | Preview | Run now | Notes |
|---|---|---|---|
| **Prune** (deletes cached entries unseen for `prune.after`) | `GET /api/v1/sync/prune/preview` → `{"prunable": N}` | `POST /api/v1/sync/prune` | The manual call runs regardless of `prune.enabled`. Deletes from CertAlert's cache only; audit records survive. From 0.0.4 it deletes the unseen people, or servers, only after a sweep of that kind has completed without errors since they were last seen, and only when they are at most 10% of that kind (`prune.max-share`); otherwise the run ends `COMPLETED_WITH_ERRORS` and the log says why |
| **Certificate clean-up** (deletes expired/revoked certificates **from the directory**) | `GET /api/v1/sync/certificate-cleanup/preview` | `POST /api/v1/sync/certificate-cleanup` | Does nothing unless `certificate-cleanup.enabled: true`. Capped at `max-per-run`; revoked first; one audit record per certificate removed. Needs write on the certificate attribute. From 0.0.4 a revoked certificate becomes removable `revoked-after` (7 days) after it was first found revoked, and one that could not be removed is tried again behind the rest |

From 0.0.4 the two previews, and the run log (`GET /api/v1/sync/runs`), are for administrators and
auditors; before, any signed-in user could read them. From 0.0.9 a `HEAD` request on them is held to
the same rule; before, it got past it. A pruned entry takes the contacts and addresses added here
and its project memberships with it.

From 0.0.8 certificate clean-up deletes a revoked certificate only where the revocation is provably
the authority's: an OCSP answer, or a CRL whose signature checked out against
`revocation.issuer-directory`. A certificate revoked only according to a list nobody could verify
(every list, while no issuer certificates are configured) is left in the directory, logged and
counted as `unverified` in the run's result; it still goes once it has been expired for
`expired-after`. Nor is one whose latest check went unanswered. Each removal's audit record is
committed as soon as the directory accepts the change, so a cache update that fails afterwards
cannot take it back; that entry counts as `failed`, and the next sweep tidies the cache.

!!! danger
    Certificate clean-up removes values from somebody else's system of record and cannot be undone
    from CertAlert. Review the preview, keep the grace periods, and grant the service account write
    on the certificate attribute and nothing else.
