# Exports, saved views and scheduled reports

The **Certificates** page (`/certificates`, in the navigation bar for everybody signed in) lists
every certificate the directory publishes, with who holds it. Its filters drive the table, the
[API](api-reference.md#public-api)'s `/api/v1/certificates`, the CSV and Excel exports, saved views and
scheduled reports alike, so each of them is exactly what is on screen.

## Filters

Text (subject, issuer, serial, fingerprint, names, owner), state, holder (people or servers), expiry
window, issuer, key algorithm, key size, hash algorithm, revocation, and, where licensed, risky
names. In the API the same filters are query parameters, for example
`?status=EXPIRING_SOON&expiresWithinDays=30&issuer=DigiCert&keyAlgorithm=RSA&keySizeMax=2047&hashAlgorithm=SHA-1&ownerType=SERVER&q=web`.

From 0.0.7 the search box sits in a filter bar above the table; **Filters** opens the rest, and
each filter applied is shown as a chip beside it (press a chip to take it off). **Apply filters**
and **Clear** are at the foot of the panel. The API also takes the post-quantum filters `pqc`,
`pqcKey` and `pqcDueBy` (see [API reference](api-reference.md#public-api)).

## Export CSV and Export Excel

The **Export** menu (**CSV** or **Excel**; before 0.0.7, two buttons **Export CSV** and **Export
Excel**) downloads the filtered inventory without the paging: one row per certificate with its
holder, DN, points of contact, subject, issuer, serial, fingerprint, validity, days left, state, key,
signature and hash algorithms, names, use, revocation and risk flags. In the API:
`POST /api/v1/certificates/export` with `format=csv` or `format=xlsx` and the filters, in the query
string or a form body.

- **A `POST`, because it is audited.** Each export is recorded as `inventory.exported`, with the
  format, the filters and the row count, before a byte is sent. The menu submits a form carrying
  the CSRF token, so another site cannot make a signed-in browser export. Exporting works in a
  read-only license and in the demo: it changes nothing but the audit trail. From 0.0.3 an
  auditor may export too, like the rows the export contains; before that an auditor is
  refused (`403`).
- **Always a file**: `text/csv` or the Excel type, `Content-Disposition: attachment` and
  `X-Content-Type-Options: nosniff`.
- **Streamed** from a database cursor, so a large export does not sit in memory. Capped at
  `cert-alert.exports.max-rows` (200,000); a capped download carries `X-CertAlert-Truncated: true`.
  From 0.0.8 the inventory is read in short transactions rather than one held for the whole
  download, and a download that fails part way ends the connection, so the browser or script
  reports a failed download instead of saving a short file that looks whole.
- **A few at a time (from 0.0.9).** Each replica writes at most `cert-alert.exports.max-concurrent`
  (2) of these downloads at once: the inventory export and the post-quantum CSV, Excel and PDF
  files together. One more is refused straight away with `429 Too Many Requests` and
  `Retry-After: 30`, and is not audited; asked again once one has finished, it goes through. Each
  export holds a database connection for as long as it writes, and several 200,000-row files or
  PDF reports at once would otherwise take the connection pool and the processor from everything
  else. Scheduled reports and the audit log's export are not counted.
- **Formula-injection guard.** A text cell that starts with a tab or a carriage return, or whose
  first character after any white space is `=`, `+`, `-` or `@`, is written with a leading
  apostrophe, in CSV and in Excel. Numbers and dates are typed cells. From 0.0.9, in CSV, the same
  goes for each part of a value after a `;` or a tab, and such a value is quoted: Excel where the
  list separator is `;` splits a CSV line there, so `x;=HYPERLINK(…)` would otherwise open as a
  cell of its own. Values with neither are written as before.
- **CSV** is UTF-8 with a byte-order mark (so Excel reads it as UTF-8), RFC 4180 quoting, times in
  ISO-8601 UTC.
- **The workbook** has a frozen header row, real date cells (UTC), and an **About** sheet saying
  when, by whom and with which filters it was exported. With the
  [classification banner](configuration.md#classification-banner-cert-alertbanner) on, the marking is
  on the About sheet and in every printed page's header and footer.

## Saved views

**Saved views…**, in the filter bar, applies a view. To keep the current filters, open **Filters**,
type a name in **Save these filters as** and press **Save view**; **Delete the chosen view**
removes the one chosen. A view is for the person who saved it only (`/api/v1/saved-views`). Saving under a name already used replaces it. Only a filter is ever kept:
every key and value is checked when it is saved. Auditors, who otherwise change nothing, keep views of
their own. From 0.0.9 a filter of exactly the longest length allowed (2,000 characters) is kept
rather than failing.

## Bulk point-of-contact assignment

Tick server certificates in the table (the line above it says *tick servers to add a point of
contact to them*) and a form appears: **Add a point of contact to the selected servers** and **Add
to selected** add one contact to all their servers at once (`POST /api/v1/servers/contacts/bulk`). Each server is checked under the usual rule
(see [Admin guide → Server contacts](admin-guide.md#server-contacts)): a server the person may not
manage is reported as refused and left alone. Each addition is audited as a single one would be.
Auditors are not offered it. From 0.0.9 a person who is not in the directory is refused once,
rather than every server being reported as not found, and a server where the contact was added at
the same moment is reported as already having it.

## Scheduled reports

The **Scheduled reports** card at the foot of the Certificates page (**New scheduled report** opens
the form) e-mails the current filters' export as CSV or Excel, daily, weekly (Monday) or monthly (the 1st), at an hour in UTC, to up to 20
addresses (`/api/v1/admin/reports`). Administrators create, pause, send now and delete them;
auditors can see them.

- Every five minutes each replica looks for reports that are due, under the same database lock
  (ShedLock) every scheduled job takes, so one replica sends each report once.
- **Every run checks again** that the report's owner is still an administrator in the live
  directory (entry present, not disabled or locked, administrator by `admin-identifiers` or a
  directory group; an identity provider's group does not count) and that every recipient is inside
  the allowed domains. A run that fails a check sends nothing, and says why on the page and in the
  audit trail.
- The e-mail goes through the [mail outbox](configuration.md#mail-outbox-cert-alertmailoutbox): sent
  after the commit, retried while the mail server is down.
- A report holds at most `cert-alert.exports.report-max-rows` (50,000) rows and 15 MB; the e-mail
  says when it was cut.
- **Send now** (from 0.0.8) sends one outside its schedule, in the background: the button is
  disabled until the send has finished, and the page says whether it went or why not (a recipient
  outside the domains, an owner no longer an administrator, a file too large). Before 0.0.8 the page
  said *Queued to send* whatever happened. Each send, scheduled or by hand, holds a lock of that
  report's own, so pressing it twice, or while the schedule is sending the same report on any
  replica, sends it once.
- From 0.0.9 each recipient is at most 254 characters and all of them together at most 2,000.
- Audited: `report.created`, `report.deleted`, and `report.sent` with the recipients and row count.

!!! warning "Recipient domains are required"
    A report sends the inventory to the addresses typed, so **nothing can be scheduled or sent**
    until `cert-alert.exports.report-recipient-domains` names your own domains (`example.gov`, or
    `*.mil`). Scheduled reports also need a mail server (`spring.mail.host`).

## Post-quantum exports

From 0.0.7 the [Post-quantum](post-quantum.md) page exports, as CSV or Excel, a cryptographic
inventory (one row per certificate, with its algorithms, OIDs, post-quantum class, *migrate by* date
and reason) and a summary per server, person, project, organization and sub-organization. From
0.0.8 the whole report also downloads as a PDF (**Export inventory › PDF report**). They are
written and audited like the certificate export, capped by the same `max-rows` (from 0.0.9 the
entity summary too) and, from 0.0.9, counted against the same `max-concurrent`. In 0.0.7 an
auditor's session was refused them; from 0.0.8 auditors may download them. See
[Post-quantum compliance → Exports](post-quantum.md#exports).

## Settings

| Property (`cert-alert.exports.`) | Env var | Helm | Default | Description |
|---|---|---|---|---|
| `max-rows` | `CERT_ALERT_EXPORTS_MAX_ROWS` | `exports.maxRows` | `200000` | The most rows one download holds |
| `report-max-rows` | `CERT_ALERT_EXPORTS_REPORT_MAX_ROWS` | `exports.reportMaxRows` | `50000` | The most rows a scheduled report's file holds |
| `report-recipient-domains` | `CERT_ALERT_EXPORTS_REPORT_RECIPIENT_DOMAINS` | `exports.reportRecipientDomains` | empty | Domains a scheduled report may be sent to. Required for scheduled reports |
| `max-reports-per-user` | | | `20` | Scheduled reports one administrator may own |
| `report-poll-interval` | | | `5m` | How often replicas look for due reports |
| `max-concurrent` | `CERT_ALERT_EXPORTS_MAX_CONCURRENT` | (`extraEnv`) | `2` | From 0.0.9: downloads one replica writes at once. Raise `CERT_ALERT_DB_POOL_SIZE` with it |
