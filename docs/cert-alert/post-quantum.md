# Post-quantum compliance

From 0.0.7 CertAlert reports how far every certificate it caches has got towards post-quantum
cryptography, judged against a published transition schedule, and can test what a server's TLS
endpoint actually negotiates.

A quantum computer able to run Shor's algorithm breaks RSA, elliptic-curve and finite-field
Diffie-Hellman keys, so every certificate on one of them has to move to a post-quantum algorithm
(ML-DSA, SLH-DSA, ML-KEM) on a schedule the government has set. The **Post-quantum** page
(`/pqc`) tracks how far each certificate, server, person, project and organization has got. A
server's page can test its TLS endpoint.

!!! warning "The CNSA 2.0 values are unverified"
    Every date and parameter set in the `cnsa-2.0-web` framework is marked **unverified**: the
    NSA's documents could not be fetched when the standards file was written (`media.defense.gov`
    and `nsa.gov` refused every request), so the values are the ones secondary sources
    consistently give. The page shows a warning whenever that framework is in force, and marks each
    unverified value. **Confirm the CNSA 2.0 values against the NSA documents before relying on
    them.** See [Sources](#sources-and-how-far-each-was-verified).

| | |
|---|---|
| Page | **Post-quantum** in the navigation bar (`/pqc`), for anybody signed in |
| On other pages | A **Post-quantum readiness** card on each person's, server's and project's page; a **Post-quantum TLS** card on a server's page |
| Licensed feature | `risky-names` (risk analysis) for the page, the cards, the exports and the API; `endpoint-checks` for the TLS test. See [Licensing](#licensing) |
| Data | `pqc/standards.yml` in the jar, or a file of your own (`cert-alert.pqc.standards-file`) |
| Audit | Policy changes as `settings.changed`; exports as `inventory.exported`; TLS tests as **Endpoint probed** on the server |

## Where every certificate stands

Each cached certificate is classified:

- when a sweep caches it, new or already cached;
- by the hourly refresh, which classifies again anything classified under another policy: never
  classified, the framework changed, a date moved, or a milestone's date has passed since. It
  also records the day's counts for the page's trend;
- in the background, as soon as an administrator changes the policy;
- once the application has started, for what was cached before 0.0.7, in pages of
  `cert-alert.pqc.page-size` (500) certificates (`cert-alert.pqc.backfill-on-startup`).

While that runs, the page says how many certificates have not yet been classified under the
policy in force; until then each counts as it was last classified, and one never classified as
*not yet classified* (`UNCLASSIFIED` in the API).

Nothing here reads the directory. The classification reads the key's and the signature's
algorithm identifiers (OIDs, read from the certificate itself with Bouncy Castle), the key size,
the key's use, the expiry date and the policy in force. Certificates cached before 0.0.7 have no
OIDs stored until a sweep sees them again, and are classified meanwhile from the algorithm names
already cached; run **Sync directory** after upgrading to record them.

| Class | What it means |
|---|---|
| **Non-compliant** | Quantum-vulnerable and past the policy's deadline for it, or weaker than the policy accepts at all (for NIST, below 112 bits of classical strength, such as RSA 1024) |
| **Quantum-vulnerable** | RSA, ECDSA, EdDSA, DSA or DH: allowed for now, with a *migrate by* date, the next deadline the policy sets for it |
| **Unknown** | An algorithm CertAlert does not recognise (from 0.0.9: the key's, or the signature on a post-quantum key): check it by hand |
| **Hybrid / transitional** | A composite ML-DSA key (RFC 10073), a post-quantum key its issuer still signs classically, or a post-quantum parameter set the policy does not accept, from 0.0.9 in the key or in the signature, a composite signature's post-quantum half included (CNSA 2.0 accepts only ML-DSA-87 and ML-KEM-1024) |
| **Quantum-safe** | ML-DSA, SLH-DSA or ML-KEM, signed post-quantum, key and signature both in a parameter set the policy accepts (the signature's set from 0.0.9) |

The **key** decides more than the signature does: the key is what an attacker with a quantum
computer recovers, so a classical key under a post-quantum signature is still quantum-vulnerable.
A post-quantum key under a classical signature is transitional: the key is right, and the chain
above it is only as strong as its issuer's signature. In order:

1. A key algorithm CertAlert does not recognise is **Unknown**.
2. A classical key below the framework's floor is **Non-compliant** now, whatever the quantum
   dates. NIST's floor is 112 bits of classical strength (NIST SP 800-57 Part 1, Table 2: RSA 2048
   and P-224 give 112 bits). CNSA 2.0 accepts RSA 3072, EC P-384 and DH 3072 at the least, and no
   other classical family, so an EdDSA or DSA key is non-compliant under it at once.
3. Any other classical key is **Quantum-vulnerable**, with the next applicable milestone as its
   *migrate by* date, and becomes **Non-compliant** once a milestone that disallows it has passed.
4. A composite key, a post-quantum key under a classical signature, or a post-quantum parameter set
   the framework does not accept is **Hybrid / transitional**. Under NIST IR 8547 no date applies
   to these; under CNSA 2.0 they become non-compliant after 2033-12-31, when CNSA 2.0 is to be used
   exclusively.
5. Anything else is **Quantum-safe**.

From 0.0.9 the signature on a post-quantum key is held to the policy as the key is: a signature
algorithm CertAlert does not recognise makes it **Unknown**, never quantum-safe, and a signature in
a parameter set the policy does not accept (for a composite signature, its post-quantum half) makes
it **Hybrid / transitional**. Before 0.0.9 the signature was checked only when it was purely
post-quantum and the key was not a key-establishment key, so under CNSA 2.0 an ML-KEM-1024 key
signed with ML-DSA-65, or an ML-DSA-87 key under a composite signature whose post-quantum half is
ML-DSA-44, or under a signature CertAlert does not recognise, counted as quantum-safe. The upgrade
classifies every certificate again in the background. Also from 0.0.9, a classification run that meets a policy
change made while it runs starts again under the new policy rather than finishing under the old
one.

A milestone applies to a certificate by the key's use: under the high-impact framework, a signing
certificate is due by the post-quantum signatures date and an encryption certificate by the key
establishment date; a certificate for both, or one whose use is not known, by every milestone
that could apply.

Every certificate carries the reason in words, on the page, the details pages and the exports, for
example *RSA 2048 (112-bit classical strength) is quantum-vulnerable. Migrate by 2030-12-31:
Quantum-vulnerable algorithms deprecated (after 2030) (NIST IR 8547).* A certificate that expires
before its deadline says so (*It expires on ..., before then, so it is its replacement that has
to change*): renewing it onto a post-quantum key is the migration.

## The policy

The dates and algorithms are data, in the standards file, not code. Three frameworks ship:

| Framework (`cert-alert.pqc.framework`) | Milestones | Status |
|---|---|---|
| `nist-ir-8547` (default) | Support TLS 1.3 by 2030-01-02; quantum-vulnerable algorithms **deprecated after 2030** (2030-12-31); **disallowed after 2035** (2035-12-31). Any ML-DSA, SLH-DSA or ML-KEM parameter set accepted; TLS groups X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024, MLKEM768 and MLKEM1024 accepted | Verified |
| `nist-ir-8547-high-impact` | For high value assets, high-impact and other high-sensitivity systems, as IR 8547 records EO 14412 and OMB M-26-15: TLS 1.3 by 2030-01-02; post-quantum key establishment by 2030-12-31; post-quantum signatures by 2031-12-31; disallowed after 2035 | Verified against IR 8547; M-26-15 itself was not read |
| `cnsa-2.0-web` | NSA CNSA 2.0, web browsers, servers and cloud services: support and prefer CNSA 2.0 by 2025 and new NSS acquisitions compliant from 2027-01-01 (both for information only), use CNSA 2.0 exclusively by 2033 (2033-12-31, after which anything else is non-compliant), all NSS quantum-resistant by 2035 (for information). ML-DSA-87 and ML-KEM-1024 only; in TLS, MLKEM1024 alone, the hybrid groups counted as transitional (from a draft TLS profile) | **Unverified** |

A date written as "after 2030" is read as from 1 January 2031, so its deadline is 2030-12-31. A
milestone can deprecate (the algorithm may still be used, with a *migrate by* date), disallow
(non-compliant after the date), require something by the date (the TLS 1.3 milestones, which
apply to the TLS test only), or be for information (shown, but it changes no certificate's
standing).

### Choosing the framework and moving its dates

The deployment starts on `cert-alert.pqc.framework`. On the Post-quantum page, the **Policy** card
shows the framework in force, its milestones with their effect, source, checked date and status,
and (behind **Sources**) every document the standards file cites. Under **Change the policy** an
administrator:

- chooses another **Framework**;
- may move a milestone's date where the organization has committed to another one: the published
  date stays beside the moved one (*Set here, published ...*). Clear a date to go back to the
  published one. Dates must be between 2020-01-01 and 2060-12-31;
- presses **Save the policy**, or **Back to the configured policy** to return to
  `cert-alert.pqc.framework` and its published dates.

Every certificate is then classified again in the background, and the change is audited as
`settings.changed` (`framework` and `overrides`, old and new). A policy changed on one replica
reaches the others within a minute. Auditors and readers see the policy and every source and
change nothing.

### A standards file of your own

When guidance moves after a release, point `cert-alert.pqc.standards-file`
(`CERT_ALERT_PQC_STANDARDS_FILE`) at a newer copy of the file, without waiting for a new release.
Start from `src/main/resources/pqc/standards.yml` in the CertAlert repository: every date,
algorithm, OID and TLS codepoint names the document it was read from, the date it was checked,
and its status (`verified`, `draft` or `unverified`), and the page shows that status beside each
value it uses.

- The file is read once, at start-up, and the log names it:
  `Post-quantum standards read from <file> (revision ...)`. A file that does not read, or that
  does not define the configured framework, stops the start:
  `cert-alert.pqc.framework is '...', which the standards file does not define; it defines [...]`.
- A framework an administrator chose that the new file no longer defines is replaced by the
  configured one, with a warning in the log.
- Release package: mount the file into the container in a `docker-compose.override.yml` (which
  `upgrade.sh` carries across) and set the variable in `.env`. Helm: mount it with `extraVolumes`
  and `extraVolumeMounts`, and set the variable in `extraEnv`.

## Sources, and how far each was verified

Checked on 2026-12-03 (standards file revision `2026-12-03`):

| Source | What was read from it | Status |
|---|---|---|
| [NIST IR 8547 (final, October 2026)](https://doi.org/10.6028/NIST.IR.8547) | Deprecation after 2030, disallowance after 2035; the TLS 1.3 date; the high-impact dates; EdDSA strength | Verified |
| [NIST SP 800-57 Part 1 Rev. 5, Table 2](https://doi.org/10.6028/NIST.SP.800-57pt1r5) | Classical security strength by key size (RSA 2048 = 112 bits, P-256 = 128, ...) | Verified |
| [NIST Computer Security Objects Register](https://csrc.nist.gov/projects/computer-security-objects-register/algorithm-registration) | ML-DSA, HashML-DSA, SLH-DSA and ML-KEM OIDs (2.16.840.1.101.3.4.3.17 to .34, 2.16.840.1.101.3.4.4.1 to .3) | Verified |
| [RFC 9881](https://www.rfc-editor.org/rfc/rfc9881), [RFC 9909](https://www.rfc-editor.org/rfc/rfc9909), [RFC 9935](https://www.rfc-editor.org/rfc/rfc9935) | ML-DSA, SLH-DSA and ML-KEM in X.509 | Verified |
| [RFC 10073](https://www.rfc-editor.org/rfc/rfc10073) | Composite ML-DSA OIDs 1.3.6.1.5.5.7.6.37 to .54 | Verified |
| [IANA TLS Supported Groups](https://www.iana.org/assignments/tls-parameters/tls-parameters.xhtml#tls-parameters-8) | X25519MLKEM768 = 4588 (0x11EC), SecP256r1MLKEM768 = 4587 (0x11EB), SecP384r1MLKEM1024 = 4589 (0x11ED), MLKEM512/768/1024 = 512/513/514, the classical groups | Verified |
| [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024) | The hybrid groups' key-share layouts | Verified |
| [IANA TLS SignatureScheme](https://www.iana.org/assignments/tls-parameters/tls-parameters.xhtml#tls-signaturescheme) | The classical schemes; mldsa44/65/87 = 0x0904 to 0x0906 | Verified; the ML-DSA schemes are **draft** ([draft-ietf-tls-mldsa](https://datatracker.ietf.org/doc/draft-ietf-tls-mldsa/)) |
| [draft-ietf-tls-mlkem](https://datatracker.ietf.org/doc/draft-ietf-tls-mlkem/) | The pure ML-KEM groups' specification (their codepoints are registered) | **Draft** |
| [RFC 8446](https://www.rfc-editor.org/rfc/rfc8446) | TLS 1.3 messages, the HelloRetryRequest value, extension numbers | Verified |
| [NSA CNSA 2.0 advisory](https://media.defense.gov/2025/May/30/2003728741/-1/-1/0/CSA_CNSA_2.0_ALGORITHMS.PDF) and [FAQ](https://media.defense.gov/2022/Sep/07/2003071836/-1/-1/0/CSI_CNSA_2.0__FAQ_v2.2.PDF) | Every CNSA 2.0 date and parameter set | **Unverified**: the NSA's sites refused every request from where the file was written |
| [draft-becker-cnsa2-tls-profile](https://datatracker.ietf.org/doc/draft-becker-cnsa2-tls-profile/) | CNSA 2.0 TLS: ML-KEM-1024 alone, hybrids transitional | **Draft** (Independent Submission, not IETF-endorsed) |

Some of the TLS codepoints the endpoint test uses therefore rest on drafts: the ML-DSA signature
schemes it offers, and the specification of the pure ML-KEM groups it asks about. They can change
before those drafts become RFCs; a newer standards file is the way to follow them.

## The Post-quantum page

`/pqc`, **Post-quantum** in the navigation bar, for anybody signed in where the license includes
`risky-names`. Its title says which framework it judges by. From the top:

- **The warning** about a framework with values that are not all verified (CNSA 2.0), and a line
  saying how many certificates are not yet classified under the policy in force.
- **Overall readiness**: the number of certificates, the share quantum-safe, the share that needs
  migrating, and the number non-compliant now. From 0.0.8 the report behind the page is worked out
  at most once a minute (`cert-alert.pqc.report-for`); a new policy or TLS test shows at once.
- **By readiness**: certificates by class, people and servers apart.
- **Due by milestone**: what each of the policy's milestones catches, and how many of those
  certificates will still be valid after its date, so have to be replaced early rather than at
  their next renewal.
- **By key** and **By issuer's signature**.
- **Trend**: the daily counts the hourly refresh records.
- **Worst first**: the ten servers, people, projects, organizations (`dutyOrganization`) and
  sub-organizations (`dutySubOrganization`) with the most to do, worst first, with an **Export**
  menu for all of them.
- **TLS endpoint tests**: the latest test of each server. From 0.0.9 the counts of outcomes cover
  every tested server; before, they stopped at 1,000.
- **Certificates**: a drill-down table of every certificate, with its class and reason. Its
  **Filters** (Class, Key, Due by, Held by) show as chips, and every *Show* link elsewhere on the
  page fills them in. **Export inventory** exports what the table shows, as CSV or Excel, and from
  0.0.8 as a **PDF report** of the whole page.
- **Policy**: see [above](#choosing-the-framework-and-moving-its-dates).

Only the policy can be changed here, and only by an administrator.

## On the details pages

- **A person's, a server's and a project's page** each have a **Post-quantum readiness** card,
  after the certificates: the counts by class, each certificate with its class, key, signature,
  *migrate by* date and reason, and **On the Post-quantum page**, which opens the drill-down
  filtered to that entry. The project card needs the `projects` feature as well.
- **A server's page** has a **Post-quantum TLS** card after the **Endpoint** card: the latest test
  with every check, the groups and the served chain behind **Groups and served chain**, earlier
  tests behind **Earlier tests (n)**, and, for whoever may run it, a **Port** and **Test**. See
  [Testing a TLS endpoint](#testing-a-tls-endpoint).
- On the **Certificates** page the **Key** column marks a non-compliant key with a red
  **PQ non-compliant** badge, and a hybrid or quantum-safe one with a quiet **PQ hybrid** or
  **Quantum-safe**; each links to those certificates on the Post-quantum page, with the reason
  as its tooltip.

## Exports

Two files, each as CSV or Excel, and from 0.0.8 the whole report as a PDF, from the Post-quantum
page or the API. Each is a `POST`, audited as `inventory.exported` (with `report` saying which)
before a byte is sent, carrying the CSRF token from the page. From 0.0.9 they count against
`cert-alert.exports.max-concurrent` (2 downloads at once per replica, with the certificate export):
one more is answered `429` with `Retry-After: 30`. They are written like the [certificate export](exports-and-reports.md#export-csv-and-export-excel):
always an attachment, `X-Content-Type-Options: nosniff`, formula-injection guard, UTF-8 CSV with a
byte-order mark, and an **About** sheet in the workbook that also names the framework (with its
status) and the standards file's revision.

- **Inventory** (`POST /api/v1/pqc/export/certificates`, **Export inventory**): one row per
  certificate, in the style of the OMB M-23-02 cryptographic inventory. Columns: holder type,
  holder, holder DN, duty organization and sub-organization, points of contact, subject DN, issuer
  DN, serial number, SHA-256 fingerprint, not before and not after (UTC), function (digital
  signature, key establishment, ...), public key algorithm, key size and OID, signature algorithm
  and OID, hash algorithm, post-quantum readiness, key and signature, *migrate by* date, milestone,
  reason, framework, and when it was classified. Soonest *migrate by* first. It takes the
  drill-down's filters, so it exports what the table shows, and is capped at
  `cert-alert.exports.max-rows` (200,000) like the certificate export (`X-CertAlert-Truncated: true`
  when cut).
- **Entity summary** (`POST /api/v1/pqc/export/entities`, the **Export** menu on **Worst first**):
  every server, person, project, organization and sub-organization with certificates, its counts by
  class, its earliest *migrate by* date and its worst class. From 0.0.9 it stops at
  `cert-alert.exports.max-rows`, saying so in `X-CertAlert-Truncated`.
- **Report** (from 0.0.8; `POST /api/v1/pqc/export/report`, **Export inventory › PDF report** above
  the drill-down table): the report to hand on, on landscape US Letter. It opens with what it is
  (when it was exported, in UTC, by whom, the framework, the standards revision, the filters and
  how many certificates it lists), then the page's headline counts (certificates, quantum-safe,
  need migrating, non-compliant now), by class (people, servers, all) and what is due by each
  milestone; then the entities, worst first, in the entity summary's columns (from 0.0.9 the worst
  50 of each kind); then the certificates in eight of the inventory's columns (holder, subject DN,
  public key and size, signature algorithm, class, *migrate by* date, milestone, not after), in the
  inventory export's order. The counts and entities cover every certificate; the drill-down's
  filters apply to the certificate table, which is capped as the inventory is, at
  `cert-alert.exports.max-rows` (200,000), saying so on its first page and with
  `X-CertAlert-Truncated: true` when it was cut. Table headers are shaded and repeat on every page,
  a row is never split across pages unless it is taller than one, and every page says *Page n of
  m*; with the classification banner on, the marking is in every page's header and footer. The
  reason for each verdict, the OIDs and the other columns are in the CSV and Excel inventory.

    The PDF is written by CertAlert itself, with no PDF library: PDF 1.4 in the standard Helvetica
    fonts, so no font is embedded, streamed page by page. **Its text is WinAnsi
    (Windows-1252)**: Latin-1 plus curly quotes, dashes, the euro sign and a few more, so any other
    character (Greek, Cyrillic, CJK, emoji) in a name or a DN is printed as `?`; the CSV and Excel
    files carry every character. It is not a tagged PDF.

File names are `certalert-pqc-inventory-<UTC time>.csv`, `certalert-pqc-entities-<UTC time>.xlsx`
and, from 0.0.8, `certalert-pqc-report-<UTC time>.pdf`.

!!! note "Auditors and the post-quantum exports"
    In 0.0.7 an auditor's session was refused (`403`, `access.denied`) on the two post-quantum
    exports: the rule that kept auditors read-only exempted the certificate export's `POST` but not
    these. From 0.0.8 auditors may download them, and the PDF report. From 0.0.9 a read-only
    license allows them too.

## Testing a TLS endpoint

A server's **Post-quantum TLS** card tests what its TLS endpoint negotiates. Choose a **Port**
(the URL's port, or `cert-alert.probe.default-port`, 443) and press **Test**. It needs the
`endpoint-checks` feature (and `risky-names` for the card), the endpoint probe switched on
(`cert-alert.probe.enabled`), and an entry that names an address (`serverURL`, then
`icServerAddress`).

### What it sends

Only TLS ClientHellos, and it reads only the server's first reply to each (a ServerHello, a
HelloRetryRequest or an alert), never going beyond it:

1. TLS 1.3 offering only classical groups (x25519, P-256, P-384);
2. each of X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024, MLKEM768 and MLKEM1024 **on its
   own**, with a real key share, to learn which it supports;
3. post-quantum groups first but an **x25519 key share only**: a server that prefers post-quantum
   answers with a HelloRetryRequest asking for one, and one that does not settles for x25519;
4. X25519MLKEM768 and x25519 shares together, as current browsers send;
5. TLS 1.2 alone.

The hellos also offer the ML-DSA signature schemes, so that a server whose only certificate is an
ML-DSA one does not refuse them for want of a scheme it can sign with. Then the test reads the
served certificate chain with one ordinary handshake, as the [endpoint probe](user-guide.md#endpoint-probe)
does, and classifies each certificate in it.

### The verdict

The result is **Pass**, **Partial** or **Fail**, with every check written out (or **Error**
where it could not run, with the reason). Any failed check fails the test; otherwise any that falls
short makes it partial; a note changes nothing.

| Check | Pass | Falls short, fails or note |
|---|---|---|
| Negotiates TLS 1.3 | Answers a TLS 1.3 hello with TLS 1.3 | **Fails** without it: post-quantum key exchange in TLS needs TLS 1.3 |
| Post-quantum key exchange | Supports a group the framework accepts | **Falls short** with transitional groups only (CNSA 2.0 counts the hybrids so); **fails** with none: traffic recorded today can be decrypted later ("harvest now, decrypt later") |
| Prefers post-quantum | Asks for one with a HelloRetryRequest, or chooses one, when offered post-quantum first | **Falls short** when it takes one only if the client leads with a share for it, or chose a classical group; a note when it supports none |
| Classical-only key exchange | Refuses a TLS 1.3 handshake offering only classical groups | A **note** while the framework still allows it (with the date it stops); **fails** once a milestone disallowing classical key exchange has passed |
| TLS 1.2 | Does not answer a TLS 1.2 hello | As for classical-only: every TLS 1.2 key exchange is classical |
| Certificate | Quantum-safe, and so is every issuer in the chain | **Falls short** when quantum-vulnerable, hybrid or unknown, or when an issuer still needs migrating; **fails** when non-compliant; a **note** when the chain could not be read |

### Limits

- **The address comes from the directory.** The host is the entry's (`serverURL`, then
  `icServerAddress`); the caller chooses only the port. The name is resolved once, every address
  it resolves to is checked against `cert-alert.pqc.endpoint-test.refused-networks`, and the
  connections go to that checked address, so the name cannot be re-pointed in between. By default
  the refused networks are loopback (`127.0.0.0/8`, `::1/128`), link-local, where cloud metadata
  services listen (`169.254.0.0/16`, `fe80::/10`), unspecified (`0.0.0.0/8`, `::/128`), multicast
  (`224.0.0.0/4`, `ff00::/8`) and broadcast (`255.255.255.255/32`). A refused address is a result
  of **Error** that names the range. From 0.0.9 link-local, the cloud metadata addresses,
  unspecified, multicast and broadcast are refused whatever the list says, and so is an IPv6
  address carrying one of them or loopback (see
  [Security → Outbound connections](security.md#outbound-connections)); a setting that removed one
  of them to test it no longer does.
- **The probe's rules apply**: `cert-alert.probe.enabled` and its connect and read timeouts.
- **One test per server per 30 seconds** (`cert-alert.pqc.endpoint-test.cooldown`): a second one
  sooner is refused with `409` and when it can be tried again. From 0.0.8 a server is not tested
  either while a test of it is running, on any replica.
- **Bounded in time and number (from 0.0.8).** A test runs in the request that asked for it, so
  each connection is bounded by the probe's connect and read timeouts together, however slowly the
  endpoint drips its answer, and the whole test by `endpoint-test.time-limit` (60 seconds); the
  questions not yet asked by then are reported as not asked. At most `endpoint-test.concurrent` (4)
  tests run at once on a replica; another is answered `503`.
- **Checks kept whole (from 0.0.9).** Each check's explanation is bounded, and the column holds up
  to 100,000 characters (`V48`). Before, a test that quoted a long issuer name was cut to fit and
  read back as no checks at all.
- **The last 50 results per server are kept** (`cert-alert.pqc.endpoint-test.history`); older ones
  are removed as new ones arrive. They are shown, latest first, on the server's page and the
  Post-quantum page.
- **Who may run it**: whoever may run the endpoint probe on that server, which is its points of
  contact, administrators of a project containing it and administrators (anyone signed in with
  `contact-editors: AUTHENTICATED`); with an API token, the `admin` scope. Auditors cannot. The
  results are readable by anybody who can see the server.
- **Audited**: each test is recorded on the server's audit trail as **Endpoint probed**
  (`endpoint.probed`, *Post-quantum TLS test of host:port - summary*), by whoever asked.
- **No schedule.** Tests run when somebody asks: the endpoint probe has no schedule, so neither
  does this.

!!! warning "A server with only an ML-DSA certificate"
    Java 21, which CertAlert runs on, cannot complete a handshake with a server whose only
    certificate is ML-DSA, nor with one that refuses classical key exchange altogether. The key
    exchange checks still run (they need no complete handshake), but the **Certificate** check
    says *The served certificate could not be read: ..., so it is not judged here*, rather than
    judging it.

## Settings

| Property (`cert-alert.pqc.`) | Env var | Default | Description |
|---|---|---|---|
| `framework` | `CERT_ALERT_PQC_FRAMEWORK` | `nist-ir-8547` | The framework in force until an administrator chooses another: `nist-ir-8547`, `nist-ir-8547-high-impact` or `cnsa-2.0-web` |
| `standards-file` | `CERT_ALERT_PQC_STANDARDS_FILE` | empty (the bundled file) | A [standards file of your own](#a-standards-file-of-your-own) |
| `backfill-on-startup` | | `true` | Classify what is already cached once started. The hourly refresh does the same, so `false` only delays it |
| `page-size` | | `500` | Certificates classified per transaction |
| `report-for` | | `60s` | From 0.0.8: how long the report is kept once worked out; a new policy or endpoint test shows at once. `0s` works it out on every view |
| `endpoint-test.refused-networks` | | loopback, link-local, unspecified, multicast, broadcast | Never connected to, whatever a directory entry says. From 0.0.9 link-local, metadata, unspecified, multicast and broadcast are refused whatever this says |
| `endpoint-test.cooldown` | | `30s` | Between two tests of one server |
| `endpoint-test.history` | | `50` | Results kept per server |
| `endpoint-test.time-limit` | | `60s` | From 0.0.8: the longest one test asks questions for |
| `endpoint-test.concurrent` | | `4` | From 0.0.8: tests at once on one replica |

The Helm chart has no named values for these: set them in `extraEnv`.

## API

| Method | Path | Scope | What |
|---|---|---|---|
| `GET` | `/api/v1/pqc/summary` | `certificates:read` | The whole report: counts by class (`UNCLASSIFIED` for any not yet classified), by key, by signature, milestones, trend, the ten worst of each kind, endpoint tests, the policy |
| `GET` | `/api/v1/pqc/policy` | `certificates:read` | The policy in force, every value with its source, checked date and status (`Verified`, `Draft`, `Unverified`) |
| `GET` | `/api/v1/pqc/entities?type=&page=&size=` | `certificates:read` | Entities' counts by class, worst first; `type` is `server`, `person`, `project`, `organization` or `sub-organization`, all of them when absent. From 0.0.9 a page of each kind (100 by default, `size` up to `cert-alert.api.max-page-size`), still one array, with a `Link: <...>; rel="next"` header while any kind has more; before, every entity at once |
| `GET` | `/api/v1/pqc/servers/{id}` | `certificates:read` | One server's certificates and tests |
| `GET` | `/api/v1/pqc/people/{id}` | `people:read` | One person's certificates |
| `GET` | `/api/v1/pqc/endpoint-tests?limit=` | `certificates:read` | The newest TLS tests across every server (`limit` 1 to 500, default 50). Needs `endpoint-checks` |
| `GET` | `/api/v1/servers/{id}/pqc-tests` | `certificates:read` | One server's TLS tests, newest first. Needs `endpoint-checks` |
| `POST` | `/api/v1/servers/{id}/pqc-test?port=` | `admin` | Run a test now; in a session, whoever may run the probe. `409` where probing is off, the entry names no address, or the server was tested within the cooldown or (from 0.0.8) is being tested now; from 0.0.8 `503` while `endpoint-test.concurrent` tests are running. Needs `endpoint-checks` |
| `POST` | `/api/v1/pqc/export/certificates?format=csv\|xlsx` | `certificates:read` | The inventory, with the certificate filters |
| `POST` | `/api/v1/pqc/export/entities?format=csv\|xlsx` | `certificates:read` | The entity summary |
| `POST` | `/api/v1/pqc/export/report` | `certificates:read` | From 0.0.8: the report as a PDF (`application/pdf`), with the certificate filters for its certificate table |
| `GET` | `/api/v1/admin/pqc/policy` | `admin` | The policy, for changing it (auditors may read it in a session) |
| `PUT` | `/api/v1/admin/pqc/policy` | `admin` | Choose: `{"framework": "nist-ir-8547", "overrides": {"deprecated": "2029-12-31"}}`. A date equal to the published one is not an override. Returns the policy and the background reclassification run (`reclassification`) to poll at `/api/v1/jobs/{id}` |
| `DELETE` | `/api/v1/admin/pqc/policy` | `admin` | Back to the configured framework and its published dates; returns the same |

`GET /api/v1/certificates` (and its export, and the post-quantum inventory export) also takes:

| Parameter | Example | Meaning |
|---|---|---|
| `pqc` | `pqc=VULNERABLE&pqc=NON_COMPLIANT` | Post-quantum class: `NON_COMPLIANT`, `VULNERABLE`, `UNKNOWN`, `HYBRID`, `QUANTUM_SAFE`; repeat for more than one |
| `pqcKey` | `pqcKey=RSA 2048` | The key as the report groups it (`RSA 2048`, `EC 256`, `ML-DSA-65`; exact, case aside); repeat for more than one |
| `pqcDueBy` | `pqcDueBy=2030-12-31` | Due to migrate on or before this day under the policy in force |

Its rows carry `pqcReadiness`, `pqcKey`, `pqcSignature`, `pqcMigrateBy` and `pqcReason` where
`risky-names` is licensed (null where it is not, or not yet classified). The filters are ignored
where risk analysis is not licensed.

## Licensing

| Feature | Covers |
|---|---|
| `risky-names` | Risk analysis: the risky-name badges, filters and metrics, and post-quantum readiness: the Post-quantum page, its API, the exports and the readiness cards. Classes are computed during sweeps and refreshes either way, so they appear at once when the feature is licensed |
| `endpoint-checks` | The endpoint probe, and the post-quantum TLS test: `POST /api/v1/servers/{id}/pqc-test`, its results and the **Post-quantum TLS** card |

What the license does not include is left off the bar and the pages rather than offered and
refused. See [Licensing](../licensing.md).

## Demo data

The [demo](install.md#trying-it-out-the-demo) has something in every class:

- **Post-quantum certificates on three healthy servers**: ML-DSA-65 under an ML-DSA-65 authority
  (quantum-safe), ML-DSA-44 under the RSA authority (a post-quantum key, classically signed), and a
  composite ML-DSA-65 + ECDSA P-256 (RFC 10073).
- **Two post-quantum TLS results**: one server negotiating the ML-KEM hybrids, and one classical
  throughout. The demo's servers do not exist, so these are *stated*, not measured, and say so in
  who ran them (*demo (stated result, not a live test)*). They are judged exactly as a live test
  is, and are not audited as probes.

## Not included

- No expiry-style alerts for post-quantum deadlines: the dates are years away and the round-up is
  about weeks. The page and the exports are the report.
- No scheduled TLS tests.
- No tagged (accessible) PDF: the PDF report (from 0.0.8) is not tagged, and prints only WinAnsi
  characters. Before 0.0.8 there was no PDF at all.
