# Security

How CertAlert authenticates people, what each role may do, and how to harden a deployment. All
settings referenced are in [Configuration → Security](configuration.md#security-cert-alertsecurity).

## Authentication

Three methods for people: a client certificate, the directory password and, when configured,
single sign-on through an identity provider. Integrations use [API tokens](#api-tokens). No passwords
are stored by CertAlert; there is no local user database.

### Client certificate (X.509)

The certificate reaches CertAlert in one of two ways (`ENS_X509_SOURCE`):

- **`servlet`** (the default): CertAlert terminates TLS itself (`CERT_ALERT_TLS_ENABLED=true`) with
  `server.ssl.client-auth: want` and a trust store holding the CAs whose client certificates are
  accepted at the handshake.
- **`header`**: a proxy in front terminates TLS, verifies the client certificate and forwards it
  in a header. See [Behind a TLS-terminating proxy](#behind-a-tls-terminating-proxy-header-mode).

Then, on every request that presents a certificate (a certificate is not remembered by the
session):

1. **Issuer.** With `ENS_X509_ALLOWED_ISSUERS` set, a certificate from any other issuer is refused
   (`issuer not allowed`).
2. **Live revocation.** With `ENS_X509_REVOCATION` on (`ocsp`, `crl` or `ocsp-then-crl`), the
   certificate's status is checked before it is matched to anybody. A revoked certificate is
   refused (`certificate revoked`); one whose status cannot be found is refused
   (`revocation unknown`) unless `ENS_X509_REVOCATION_FAIL=open`. Good and revoked answers are
   reused for `ENS_X509_REVOCATION_CACHE` (10 minutes), no answer for 30 seconds. From 0.0.4 that
   doubles while the certificate stays unanswered, up to 2 minutes, and requests for a certificate
   that is already being checked wait for that check rather than asking again.
3. **Fingerprint.** CertAlert computes the **SHA-256 fingerprint of its DER** and looks it up in
   `cached_certificate`. If it belongs to an **IC Person**, that person is signed in, unless
   step 4 refuses it. Certificates belonging to servers never authenticate. From 0.0.4 a
   certificate that **more than one person** publishes (a regular and a privileged account
   carrying one card, a shared mailbox certificate) is refused
   (`certificate published by more than one person`): nothing says which of them is holding it.
   Earlier releases signed in whichever of them the database returned first.
4. **Cached state.** A published certificate that the nightly
   [revocation check](configuration.md#revocation-cert-alertrevocation) has found **revoked**, or
   whose validity dates do not cover the present moment, is refused even though the directory
   still publishes it (`certificate revoked`, `certificate expired`, `certificate not yet valid`).
5. **Standing in the directory (from 0.0.9).** The person's entry is read from the directory
   itself: an entry that is gone, or disabled or locked (`nsAccountLock: true`, Active Directory's
   ACCOUNTDISABLE or a lockout, a password-policy lock: the tests listed for
   [API tokens](api-reference.md#api-tokens)), is refused (`directory entry gone`,
   `account disabled or locked in the directory`). The cache keeps a deleted entry until a prune
   and knows nothing of a disabled or locked account, which is why earlier releases signed such a
   person in. A good answer is reused for `CERT_ALERT_SIGN_IN_STANDING_CACHE_FOR` (5 minutes), a
   refusal never. While the directory cannot be read the sign-in is refused (`directory
   unreachable`) unless `CERT_ALERT_SIGN_IN_WHEN_UNREACHABLE=allow`; the wait is bounded by
   `CERT_ALERT_SIGN_IN_DIRECTORY_TIMEOUT` (10 seconds), and no database transaction is held open
   meanwhile. See [Configuration](configuration.md#standing-in-the-directory-at-sign-in-cert-alertsecuritysign-in).
6. **No match.** If no cached certificate matches and `x509.require-known-certificate` is `true`
   (default), the certificate is rejected and the browser is sent to the password form. With it
   `false`, see [Certificates the directory does not publish](#certificates-the-directory-does-not-publish).

This binds sign-in to the exact certificate the directory publishes for the person, not to a name.
Revoking access: deleting the person's entry, or disabling or locking their account, takes effect
at their next request (from 0.0.9; within the standing cache if they were seen in good standing
just before); their certificate's authority revoking it, at the next request the revocation check
cannot answer from its cache; removing only the certificate from an entry that stays, once the
cache learns of it, at the next changelog poll or sweep.

Each refusal is recorded as a failed `auth.login` (`details.method` `x509`) with its reason and
the certificate's fingerprint in `details.fingerprint`; a revoked certificate's refusal has
`alert` severity. A successful certificate sign-in is recorded once per session; from 0.0.8, for
requests that carry no session (a script with a certificate), once a minute per person and
address rather than on every request.

!!! warning "Revocation at sign-in is soft-fail by default"
    With `ENS_X509_REVOCATION` unset, step 2 runs as `ocsp-then-crl` but soft-fail: a certificate
    found revoked is refused, and one no responder or CRL answers for signs in with a warning. DISA
    STIG requires hard-fail: set the mode explicitly, which makes `ENS_X509_REVOCATION_FAIL`
    default to `closed`. With `ENS_X509_REVOCATION=off`, step 2 is skipped and step 4 uses the
    status the last nightly check cached: a certificate whose status is *Not checked* or *Unknown*
    still signs in, and a newly revoked one signs in until the next check; startup logs a warning
    while certificate sign-in is on and revocation is off.

**The revocation check at sign-in** needs the certificate's issuer. It is taken from the chain
the browser presented, `ENS_X509_TRUSTED_CA_FILE`, `cert-alert.revocation.issuer-directory` or
the TLS trust store, whichever holds a certificate whose key verifies it. OCSP answers are checked
by the JDK's path validator; a CRL counts only if it is signed by the issuer and not past its next
update. Fetches have 5 s to connect, 10 s to answer and 20 s in all, are subject to the same
[fetch policy](configuration.md#revocation-cert-alertrevocation) as the nightly check, and share
its CRL cache. `ENS_X509_OCSP_RESPONDER_URL` sends every OCSP request to one responder;
`ENS_X509_CRL_DIR` reads CRLs from files and fetches nothing. From 0.0.4 the check runs before
the database transaction that matches the certificate to a person, so a slow responder holds no
database connection; a sign-in that needs a CRL the nightly check is downloading waits for it no
longer than a fetch of its own would take; and under soft-fail the warning is logged once per
answer, not on every request.

!!! warning "`client-auth: want`, never `need`"
    With `need`, a browser without a certificate fails the TLS handshake and never reaches the
    password form.

!!! note "First sync before certificate sign-in"
    Fingerprints are matched against the cache, so certificate sign-in works only after the first
    sweep has cached people's certificates.

#### Certificates the directory does not publish

With `x509.require-known-certificate: false`, an unknown certificate falls back to matching the
`uid` and email address in its subject, and its `rfc822Name` SANs, against each person's `uid` and
the addresses the directory publishes for them. The subject's common name is never matched, nor are
addresses added in CertAlert. A certificate whose values name more than one person signs in nobody.
This trusts a name rather than a key and is off by default. Before 0.0.9 the subject's
`emailAddress` and `mail` attributes were never matched (only its `uid` and the SAN addresses
were); from 0.0.9 they are.

`ENS_X509_USER_FILTER` replaces that matching with an LDAP filter, for example `(uid={edipi})`
for a directory keyed on the DoD EDIPI. The placeholders are in
[Configuration → Client certificates](configuration.md#client-certificates-ensx509). The search
must find exactly one entry that CertAlert has synced, or nobody signs in. Fingerprint matching
stays the first and preferred way.

#### Behind a TLS-terminating proxy (header mode)

With `ENS_X509_SOURCE=header`, a proxy (an ingress or load balancer) terminates TLS, verifies the
client certificate and forwards it as URL-encoded PEM in `ENS_X509_HEADER`
(`X-SSL-Client-Cert`), with a shared secret in `X-ENS-Proxy-Secret`. CertAlert believes the
header only when:

- the connection itself comes from an address in `ENS_X509_TRUSTED_PROXIES` (never an address a
  forwarded-for header claims);
- it carries the secret, compared in constant time (from 0.0.4 a secret file is read again when
  its modification time or size changes, so it can be rotated without a restart);
- the certificate chains to a CA in `ENS_X509_TRUSTED_CA_FILE`, is in date, and is not restricted
  to a use other than client authentication. From 0.0.4 a chain that validated is reused for the
  same header for a minute, never past the expiry of a certificate in it or a change to the CA
  file.

Anything else is refused and audited as a failed `auth.login` (`certificate header not from a
trusted proxy`, `certificate not trusted`). In header mode a certificate from CertAlert's own TLS
handshake is ignored. From 0.0.9 the proxy's secret and certificate headers are hidden from
everything after the filter that checks them, so a request saved in the session (to return to
after signing in) no longer keeps them. Let nothing but the proxy reach CertAlert's port, and have the proxy set
both headers itself and drop any copy a client sends. With nginx:

```nginx
ssl_verify_client optional;
ssl_client_certificate /etc/nginx/dod-cas.pem;
proxy_set_header X-SSL-Client-Cert  $ssl_client_escaped_cert;
proxy_set_header X-ENS-Proxy-Secret "<the secret>";
proxy_set_header X-Forwarded-Proto  $scheme;
```

!!! warning "Trusted proxies: the proxy's addresses only"
    `ENS_X509_TRUSTED_PROXIES` also decides whose `X-Forwarded-For` hops are believed for the
    client's address (see [The client's address behind a proxy](#the-clients-address-behind-a-proxy)),
    so list the proxy's own addresses and nothing wider. From 0.0.4 the Helm chart's
    `x509.trustedProxies` is empty by default (it was `10.0.0.0/8,172.16.0.0/12,192.168.0.0/16`),
    and the chart refuses to render header mode until it names the ingress controller's pod
    network. IPv4 ranges match only IPv4 addresses: if your ingress controller reaches pods over
    IPv6, list its IPv6 range.

### Directory password (LDAP bind)

For browsers presenting no accepted certificate, the `/login` form binds to the directory as the
person signing in, either by searching (`ldap.user-search-base` + `ldap.user-search-filter`,
default `(uid={0})`) or by binding to `ldap.user-dn-patterns` directly when anonymous search is not
permitted. Set `cert-alert.security.ldap.enabled: false` to remove the password path entirely.

The sign-in is resolved to the cached person at the DN the bind used, and to nobody else. An entry
the cache does not hold yet (not swept yet, or one the sweep does not reach) signs in under the
username typed, without a cached person, and is never matched to someone else by name.

### Single sign-on (OIDC and SAML)

Off until configured. The identity provider says who somebody is; CertAlert then matches that value
to exactly one directory entry, by uid or DN (never an e-mail address or a name), and refuses anybody
the directory does not hold. Roles come from the directory as for any other sign-in, plus the
provider's own `admin-groups` and `auditor-groups`. OIDC uses the authorization code flow with PKCE
and checks the ID token's signature, issuer, audience, authorized party, expiry and nonce. SAML
requires a signed response or assertion that answers a request this browser started, once. Every
address given to the provider is built from `cert-alert.sso.public-url`, never from request headers.
From 0.0.3, an Entra ID sign-in whose groups were left out of the token (group overage)
is refused rather than signed in without the roles its groups grant, and
`cert-alert.sso.oidc.provider-logout` also signs the person out at an OIDC provider, and
`cert-alert.sso.saml.single-logout` does SAML single logout both ways (signed messages, a
`LogoutRequest` from the provider honoured only for the NameID the session signed in with). From
0.0.4 the SAML identity provider's metadata is read again every hour, and at once (at most every
five minutes) when a response's signature does not verify, so a rolled signing certificate is
followed without a restart. From 0.0.8 every request to an identity provider (SAML metadata from a
URL; OIDC discovery, token, user info and key set) has 5 seconds to connect and 10 seconds for each
read, so a provider that stops answering fails a sign-in rather than holding it. From 0.0.9 the
entry a single sign-on matched must be in good standing in the directory, as for a certificate
(step 5 above), checked when the sign-in is made. See [Single sign-on and roles](single-sign-on.md).

### API tokens

`Authorization: Bearer cat_…` on `/api/v1/**` authenticates an integration. Tokens are created by
administrators with scopes and an expiry (a year at most by default), stored as SHA-256, shown once,
re-checked against the creator's live directory entry on every use (fail-closed on disabled or
locked accounts), rate-limited per token, and never kept in a session; no token can manage tokens or
webhooks. Token requests have no session and need no CSRF token. From 0.0.4 a write that a token's
scopes do not cover is audited as denied under the token (`api.request` with outcome `denied`, and
`access.denied` with the actor `api-token:<id>`); earlier releases recorded it as a successful
request. See [API reference → API tokens](api-reference.md#api-tokens).

### Notice and consent banner

With `ENS_CONSENT_BANNER_ENABLED=true`, every request from a browser session that has not pressed
**I agree** is sent to `/consent` before any sign-in filter runs, so no sign-in of any kind, form
or certificate, succeeds first. An API call gets a 401 instead. The agreement is kept in the
session, so signing out shows the banner again. It is audited as `auth.consent-acknowledged`.

`/consent` is open to anybody, so from 0.0.4 an agreement is recorded once per session (a session
that has already agreed is sent on without a new record), and one client address may agree at most
10 times a minute (from 0.0.8 `ENS_CONSENT_BANNER_PER_ADDRESS`), counted on each replica. Beyond
that the agreement is refused with `429` rather than accepted unrecorded. The address is the
client's as CertAlert sees it: behind a proxy that is not in `ENS_X509_TRUSTED_PROXIES` it is the
proxy's, shared by every browser, so list the proxy, or raise the limit; the Helm chart makes it
`600` behind its ingress or route while `x509.trustedProxies` is empty. From 0.0.8 the counters
cannot be reset by flooding them.

Exempt: `/consent` itself, the static files, `/favicon.ico`, `/error`, the health endpoints
(`/actuator/health/**`, `/livez`, `/readyz`), `/actuator/prometheus` on the management port, and
the SIEM pull API (`/api/audit/**`, bearer tokens). From 0.0.9 also `/actuator/info`, the OpenAPI
document (`/api/v1/openapi.yaml`) and SAML's service provider metadata
(`/saml2/service-provider-metadata/**`, which an identity provider fetches by URL): before, with
the banner on, they were answered with a redirect to the banner or a `401`.

### Sessions and API calls

- Sign-in creates a session; **Sign out** (account menu) logs out to `/login?logout`. A sign-in by
  password, OpenID Connect or SAML gives the session a new id as it signs in, so an id fixed on the
  browser beforehand is not the one that ends up signed in. From 0.0.8 a certificate holder's
  session keeps its id: the certificate is never read back from the session, so whoever holds that
  id without the certificate holds nothing signed in. (Before 0.0.8 the first signed-in request of
  every session gave it a new id, and with sessions in the database a page's own requests could
  leave the browser holding an id the session no longer had, signing it out.)
- Sessions end after `ENS_SESSION_IDLE_TIMEOUT` (`30m`) idle, or `ENS_SESSION_ADMIN_IDLE_TIMEOUT`
  for administrators, and `ENS_SESSION_ABSOLUTE_TIMEOUT` (`12h`) after sign-in. With
  `ENS_SESSION_MAX_PER_USER` set, signing in beyond it ends the person's oldest session. An ended
  session goes to `/login?expired`; an API call in one gets a 401. Each is audited as
  `auth.session-expired` with its reason, `idle`, `absolute` or `concurrent`.
- For someone signing in with a certificate, an ended session means a new one on the next request
  (and, with the consent banner on, agreeing to it again).
- From 0.0.4, somebody else signing in on a session that is already signed in (a password over
  another person's live session, or another certificate with that session's cookie) takes the
  session over: its limits, its place in `ENS_SESSION_MAX_PER_USER` and its audit records are the
  new person's from then on. Earlier releases kept the first person's idle limit and name.
- With `cert-alert.session.store=jdbc`, the default with PostgreSQL that the chart and the release
  package use, sessions are kept in the database (`spring_session`): any replica serves any
  request, the session controls are enforced across replicas, and a restart or rolling update signs
  nobody out. Stored attributes are read back through an allow-list of the types CertAlert keeps;
  anything else (a deserialization gadget such as `java.util.PriorityQueue`) is refused, logged,
  and reads as absent. A client certificate's authentication is kept without the certificate.
  `memory` keeps sessions in the process, for one instance only. From 0.0.8 CertAlert's own
  principals declare their serialized version, so an upgrade that changes them signs nobody out;
  Spring Security's classes carry its version, so a release that moves Spring Security to another
  minor version signs everybody out once. From 0.0.9 flash messages (*That license was not
  installed.*) survive the redirect with sessions in the database.
- From 0.0.9 `ENS_SESSION_MAX_PER_USER` holds when one person signs in several times at once on
  one replica; a session signed in again as somebody else stops counting for the first person.
  With sessions in the database, two sign-ins at the same instant on two replicas can still both
  be kept until the next sign-in.
- Unauthenticated calls under `/api/**` get **401** (not a redirect); pages redirect to `/login`.
- CSRF protection is on; the pages send the token from the `_csrf` meta tags, and the tables send
  it with their own requests.
- Two kinds of bearer token exist, and neither opens a session: [API tokens](#api-tokens) on
  `/api/v1/**`, scoped and never more than their creator, and the SIEM pull API's tokens on
  `/api/audit/**`, which read the audit trail and nothing else. There is no HTTP Basic. From 0.0.4
  a wrong or revoked token on the pull API is recorded as a failed `auth.login` (`details.method`
  `api-token`, with the client's address and never the token), collapsed per address.
- Every `403` is audited as `access.denied`. From 0.0.4 the first refusal is recorded at once;
  identical ones (same actor, path and reason) in the next 60 seconds are one more event with
  `details.count` and `details.collapsed`. Earlier releases wrote one event when the minute ended.
  From 0.0.9 refusals for somebody not signed in are collapsed by source address and reason
  whatever the path (`details.anyPath` when the paths differed), in at most 1,000 windows and past
  that one per reason, so anonymous traffic cannot drive thousands of audit writes a minute.
  Failed password and single sign-on sign-ins are collapsed the same way by name, address and
  reason; the first, and the first `alert` for repeated failures, are still written at once.
- From 0.0.9 a successful sign-in clears the failed-sign-in count under the name typed in the form
  and under the person's uid, so one later typo is no longer recorded as an `alert`.

### The client's address behind a proxy

The audit trail's `source.ip`, an API token's last-used address and the per-address limits use the
connection's own address unless `SERVER_FORWARD_HEADERS_STRATEGY=framework` is set. With it, from
0.0.4, the client's address is the rightmost `X-Forwarded-For` hop that is not a trusted proxy:
starting from the connection's address, the header is followed leftwards only while the address in
hand is in `ENS_X509_TRUSTED_PROXIES`. A connection from anywhere else is the client, whatever it
says. Earlier releases took the leftmost value, which a client behind an appending proxy can
write, and so could choose the address the trail recorded.

- `ENS_X509_TRUSTED_PROXIES` is loopback by default. Until it names the proxy in front, the trail
  records the proxy's address.
- Name the proxy's addresses and nothing wider: a client inside a trusted range is passed over for
  the hop to its left, which it wrote.
- Only `X-Forwarded-Proto` and `-Port` are believed as sent. `Forwarded`, `X-Forwarded-Host` and
  `X-Forwarded-Prefix` are ignored.

What to set for the release package and the Helm chart is in
[Configuration → The client's address behind a proxy](configuration.md#the-clients-address-behind-a-proxy).

### Security headers and cookies

- **Content-Security-Policy** on every response: `default-src 'self'; script-src 'self';
  style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:;
  connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self';
  object-src 'none'`. No page has an inline script. `ENS_CSP_REPORT_ONLY=true` sends it as
  report-only, an escape hatch only.
- `Strict-Transport-Security: max-age=31536000; includeSubDomains` on secure requests,
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: strict-origin-when-cross-origin`, and
  `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()`.
- The session cookie is `HttpOnly` and `SameSite=Lax`, and `Secure` on any request that arrived
  over TLS; `ENS_COOKIE_SECURE=true` makes it `Secure` always.
- CertAlert's own HTTPS allows TLS 1.2 and 1.3 only.

## Roles

| Role | Granted to | May |
|---|---|---|
| `ROLE_USER` | Everyone who authenticates | Read tables, the certificate inventory, details, metrics, notifications; keep saved views; contextual rights below |
| `ROLE_AUDITOR` | `cert-alert.security.auditor-identifiers`, a directory group in `security.groups.auditor`, or a single sign-on provider's `auditor-groups` | Read everything an administrator reads, and change nothing |
| `ROLE_ADMIN` | `cert-alert.security.admin-identifiers`, a directory group in `security.groups.admin`, or a single sign-on provider's `admin-groups` | Everything |

Somebody who is both an auditor and an administrator is an administrator. An auditor is refused
(`403`, audited as `access.denied`) on every request but `GET`, `HEAD` and `OPTIONS`, with a short
list of exceptions that only read or concern the session; see
[Single sign-on and roles](single-sign-on.md#the-auditor-changes-nothing).

`admin-identifiers` (and `auditor-identifiers`) is matched against two things only: the person's `uid` and their entry DN.
An address is never matched, not even one the directory publishes: many directories let people
edit their own `mail`, so matching it would let anybody take an administrator's address and the
role with it. An address in the list is ignored, and startup logs a warning naming the uid or DN
to list instead (see [Configuration](configuration.md#security-cert-alertsecurity)). It is never
matched against `cn`, `displayName` or `preferredName` either, which two people can share. A DN
contains commas, so name one as a YAML list item rather than in the comma-separated
`CERT_ALERT_SECURITY_ADMIN_IDENTIFIERS`.

On an empty cache, roles for a password sign-in are resolved from the directory entry just bound
against (its DN and `uid`, never its addresses or the username typed), so an administrator can run
the first sync.

Two further, **per-server** rights derive from data rather than configuration:

- **Point of contact**: you are named in the server's `serverPOC` by any value that names you, or
  you were added as a contact in CertAlert.
- **Project administrator**: you run a project containing the server (granted by an administrator).

## Permissions matrix

| Action | Reader | Point of contact (that server) | Project admin (servers in project) | Auditor | Admin |
|---|:-:|:-:|:-:|:-:|:-:|
| View People, Servers, Certificates, details, Metrics, own Notifications | ✓ | ✓ | ✓ | ✓ | ✓ |
| Keep saved views of the Certificates page | ✓ | ✓ | ✓ | ✓ | ✓ |
| Export the inventory (CSV, Excel; auditors from 0.0.3, audited as `inventory.exported`) | ✓ | ✓ | ✓ | ✓ | ✓ |
| View an entry's audit history | ✓ | ✓ | ✓ | ✓ | ✓ |
| View the post-quantum report, policy and TLS results (from 0.0.7; needs `risky-names`) | ✓ | ✓ | ✓ | ✓ | ✓ |
| Export the post-quantum inventory and entity summary (from 0.0.7), and from 0.0.8 the PDF report (audited as `inventory.exported`; auditors from 0.0.8) | ✓ | ✓ | ✓ | ✓² | ✓ |
| See the allowed base DNs (from 0.0.8) | ✓ | ✓ | ✓ | ✓ | ✓ |
| View the Administration pages (overview, Integrations), the audit log (`/admin/audit`) and the license screen | | | | ✓ | ✓ |
| View and preview the email templates (from 0.0.7) | | | | ✓ | ✓ |
| View Integrations (API tokens, webhooks, deliveries) and scheduled reports | | | | ✓ | ✓ |
| Verify the audit chain | | | | ✓ | ✓ |
| Create or revoke API tokens; add, change or delete webhooks; manage scheduled reports | | | | | ✓ |
| Manage a server's contacts (one at a time or in bulk) | `AUTHENTICATED`¹ | ✓ | ✓ | | ✓ |
| Run the endpoint probe, and from 0.0.7 the post-quantum TLS test | `AUTHENTICATED`¹ | ✓ | ✓ | | ✓ |
| Add/remove a person's addresses | `AUTHENTICATED`¹ | `AUTHENTICATED`¹ | `AUTHENTICATED`¹ | | ✓ |
| Create/rename/delete projects; add/remove members | `AUTHENTICATED`¹ | `AUTHENTICATED`¹ | `AUTHENTICATED`¹ | | ✓ |
| Grant/revoke project administrator | | | | | ✓ |
| Read editable attribute values | ✓ | ✓ | ✓ | ✓ | ✓ |
| Define editable attributes / set values | | | | | ✓ |
| Trigger sync, refresh, prune, clean-up, changelog poll | | | | | ✓ |
| View job runs started by hand (`/api/v1/jobs`) | | | | ✓ | ✓ |
| View sweep runs and the prune and clean-up previews (`/api/v1/sync/runs`, `/sync/prune/preview`, `/sync/certificate-cleanup/preview`; any signed-in user before 0.0.4) | | | | ✓ | ✓ |
| See the changelog connector's last error (`lastError` in `/api/v1/changelog`; the status itself is open to everyone) | | | | ✓ | ✓ |
| Run revocation check | | | | | ✓ |
| Run / dry-run the round-up | | | | | ✓ |
| Change round-up lead days | | | | | ✓ |
| Add or remove an allowed base DN (from 0.0.8) | | | | | ✓ |
| Edit, revert, reset and send a test of the email templates (from 0.0.7) | | | | | ✓ |
| Change the post-quantum policy (from 0.0.7) | | | | | ✓ |
| `/actuator/health`, `/health/**`, `/info`, `/livez`, `/readyz` | public | public | public | public | public |
| The health components in `/actuator/health` (before 0.0.9, anybody signed in) | | | | | ✓ |
| Other actuator endpoints (`metrics`, `loggers`) on the application's port | | | | | ✓ |

¹ Only when `cert-alert.security.contact-editors: AUTHENTICATED` (default `ADMIN`). An auditor is
refused these whatever `contact-editors` says.

² In 0.0.7 an auditor's session was refused the two post-quantum exports (`403`): the rule that
kept auditors read-only let through the certificate export's `POST` but not these. From 0.0.8 they
are let through like it. From 0.0.9 a read-only license lets them through too, with the email
template preview: the license check and the auditor's rule share one list of the `POST`s that only
read.

From 0.0.8 an auditor is not offered contact editing, the endpoint probe or the post-quantum TLS
test on a server's page, and from 0.0.9 no address edits on a person's page, even with
`contact-editors: AUTHENTICATED`; they were refused before, but the buttons showed.

Refusals are **403** with a problem-detail body for API calls. The UI hides controls a user cannot
use (it asks the API whether the current user may edit a given server). From 0.0.9 a `HEAD`
request is held to the same rule as a `GET` on every path an administrator's or auditor's rule
covers; before, a reader's `HEAD` on the sweep runs and the two previews got the answer.

## Public paths

`/login`, `/consent`, `/css/**`, `/js/**`, `/img/**`, `/webjars/**`, `/favicon.ico`, `/error`,
`/actuator/health`, `/actuator/health/**`, `/actuator/info`, `/livez`, `/readyz` and the OpenAPI
document `/api/v1/openapi.yaml`. With single sign-on on, also `/oauth2/authorization/**`,
`/login/oauth2/code/**`, `/saml2/authenticate/**`, `/login/saml2/sso/**` and
`/saml2/service-provider-metadata/**`. On the management port (`MANAGEMENT_SERVER_PORT`), health and
`/actuator/prometheus` are open; never publish that port beyond your monitoring network.
`/api/audit/**` takes a SIEM bearer token instead of a session, and `/api/v1/**` accepts an API
token as well as a session. Everything else requires signing in.

## Outbound connections

| Destination | Why | Control |
|---|---|---|
| LDAP directory | Sweeps, changelog, password bind, attribute writes, clean-up | `spring.ldap.*` |
| SMTP | Round-up and alert email | `cert-alert.notifications.email.enabled`, `cert-alert.alerts.email.enabled` |
| CRL distribution points / OCSP responders (HTTP or `ldap://`) | The nightly revocation check, and the check at sign-in | `cert-alert.revocation.enabled`, `ENS_X509_REVOCATION`, and the fetch policy (`cert-alert.revocation.allowed-hosts`) |
| Server TLS endpoints | Endpoint probe and, from 0.0.7, the post-quantum TLS test (both user-initiated) | `cert-alert.probe.enabled`; `cert-alert.probe.refused-networks` (from 0.0.8) and `cert-alert.pqc.endpoint-test.refused-networks` |
| Splunk HEC, syslog | Audit outputs | `ENS_AUDIT_SPLUNK_*`, `ENS_AUDIT_SYSLOG_*` |
| Identity provider | OIDC discovery document and signing keys; SAML metadata (when given as a URL; from 0.0.4 read again every `cert-alert.sso.saml.metadata-refresh`, an hour) | `cert-alert.sso.*` |
| Webhook receivers (HTTPS) | Expiry alerts and job results, signed | Administration › Integrations; `cert-alert.webhooks.*` (see [Webhooks](webhooks.md#where-a-webhook-may-go)) |

**One address rule for every outbound connection (from 0.0.9).** The endpoint probe, the
post-quantum TLS test, revocation fetches and webhooks connect where somebody else's data says, so
all four refuse the same addresses whatever is configured: link-local (`169.254.0.0/16`,
`fe80::/10`, where cloud metadata services listen), the metadata addresses that are not
link-local (`fd00:ec2::254`, `fd20:ce::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`),
unspecified (`0.0.0.0/8`, `::`), multicast and broadcast; an IPv6 address carrying one of those or
loopback (NAT64 `64:ff9b::/96`, 6to4 `2002::/16`, IPv4-compatible); and Teredo (`2001::/32`),
local-use NAT64 (`64:ff9b:1::/48`) and IPv4-mapped or SIIT addresses arriving as IPv6. Loopback and
private networks stay each one's setting: the probe's and the test's `refused-networks`,
revocation's `allowed-hosts` and `block-private-networks`, the webhooks' rules. Before 0.0.9 the
four disagreed: the probe and the test decoded no IPv6 form and missed the metadata addresses that
are not link-local, and revocation decoded NAT64 only.

Every distribution point and responder address comes out of a certificate, so fetches never go to
those addresses, go to loopback only when it is named in `allowed-hosts`, follow at most three
redirects (http and https only), and are limited in size and time. With `allowed-hosts` set,
nothing else is fetched from; from 0.0.9 `block-private-networks` refuses private addresses unless
`allowed-hosts` names them, and only the first five distribution points a certificate names are
fetched. See [Configuration → Revocation](configuration.md#revocation-cert-alertrevocation).

`serverURL` is free text from the directory. From 0.0.4 a server's page links it (the **Open**
button) only when it is an `http://` or `https://` address, so a value with another scheme cannot
become a link that runs in CertAlert's origin.

The endpoint probe connects only to the host named by the entry (`serverURL`, then
`icServerAddress`); a caller chooses only the port. The handshake deliberately accepts any chain
(an expired or self-signed certificate is what it reports) and sends no application data; the
result is judged against the directory. From 0.0.8 it resolves the name once, checks every address
against `cert-alert.probe.refused-networks` (loopback, link-local, unspecified, multicast and
broadcast by default) and connects to the address it checked; before 0.0.8 it connected wherever
the entry pointed, `localhost` included. From 0.0.9 at most `cert-alert.probe.concurrent` (4) run
at once on a replica, and one server is probed again only after `cert-alert.probe.cooldown` (10
seconds). Disable it where reaching servers from CertAlert is not acceptable.

From 0.0.7 the **post-quantum TLS test** goes to the same host, on a port the caller chooses. It
resolves the name once, checks every address against
`cert-alert.pqc.endpoint-test.refused-networks` (loopback, link-local and cloud metadata,
unspecified, multicast and broadcast by default) and connects only to the address it checked, so
the name cannot be re-pointed between check and connection. It sends TLS ClientHellos with
throwaway key shares and reads only the server's first reply to each, then makes one ordinary
handshake like the endpoint probe to read the chain; it sends no application data. One server can
be tested at most once in 30 seconds (`endpoint-test.cooldown`), and from 0.0.8 not while a test
of it is running on any replica, with at most 4 tests at once on a replica and 60 seconds for each
(`endpoint-test.concurrent`, `.time-limit`). Every test is audited as `endpoint.probed`, and
`cert-alert.probe.enabled: false` turns it off with the probe. See
[Post-quantum compliance → Testing a TLS endpoint](post-quantum.md#testing-a-tls-endpoint).

## Email templates

From 0.0.7 an administrator can change the round-up's templates in the browser, and a template is
code the server runs. So every email template (edited in the browser, in the template directory or
packaged) is rendered by a template engine of its own, separate from the pages', in a sandbox:

- expressions are evaluated with no bean resolver, no type locator and no constructors, and read
  only the round-up's own properties, by their getters (never `getClass()`). The only methods are a
  few string helpers (`#strings.listJoin`, `abbreviate`, `isEmpty`, `toUpperCase`,
  `toLowerCase`) and a collection's `size()` and `isEmpty()`;
- the engine resolves the email templates by name and nothing else (no file, classpath or URL), so
  `th:insert` and `th:replace` reach `email/fragments` at most; link (`@{...}`) and message
  (`#{...}`) expressions are refused, and so is preprocessing (`__${...}__`);
- in HTML nothing may be written out unescaped (`th:utext`, `[(...)]`), so a name or subject from
  the directory is always text;
- a template is checked before it is saved and whenever it is loaded. Each half is at most 65,536
  characters and each expression 1,000; from 0.0.9 an inline list is refused;
- from 0.0.8 a rendering is held to two million expressions and 32 MB written, and from 0.0.9 to
  1,000 operations per expression, 32 MB produced by expressions, a joined list of 1 MB and a time
  limit (5 seconds for a preview or a save's check, 60 for a message being sent), with two
  previews or saves at once per replica. Before 0.0.9 a draft of about 1.5 KB, previewed by
  anybody allowed to preview (an auditor, or in the demo anybody), could exhaust the memory and
  stop the application.

A save is also rendered against every sample round-up before it is kept, and is refused with every
reason if any fails. The preview shows the rendered HTML in a sandboxed frame with scripts off.
Every save, revert, reset and test is audited (`email-template.*`), and each version is kept with
who saved it. See [Admin guide → Email templates](admin-guide.md#email-templates).

## Directory permissions for the service account

| Need | Access |
|---|---|
| Sweeps | Read people and server entries, including the certificate attribute |
| Certificate and single sign-on sign-in (from 0.0.9), and API tokens | Read people's entries and the lock attributes (`nsAccountLock`, `userAccountControl`, `msDS-User-Account-Control-Computed`, `lockoutTime`, `pwdAccountLockedTime`, `pwdPolicySubentry`, `accountUnlockTime`) and the lockout policy; see [API reference → API tokens](api-reference.md#api-tokens) |
| Changelog connector | Read `cn=changelog` (usually a separate grant) |
| Editable attributes | Write exactly the attributes defined on the Administration overview |
| Certificate clean-up | Write the certificate attribute (and nothing else) |

## FIPS 140-3 and DISA STIG

See [FIPS 140-3 and DISA STIG](fips-and-stig.md).

## Fixed in 0.0.9

0.0.9 is the result of a security and code review of 0.0.8. What it fixed, for a reader deciding
how urgently to upgrade from 0.0.8 or earlier:

| Fault in 0.0.8 and earlier | Who could cause it | Fixed |
|---|---|---|
| A certificate whose distribution-point or key-identifier extension claimed a huge length, or nested very deep, made the application try to allocate about 2 GB or overflow its stack, and the JVM exited | Anybody able to publish a certificate on their own directory entry | Lengths and nesting are bounded; such a certificate is cached without its endpoints, and the sweep goes on |
| An email template draft of about 1.5 KB, previewed, exhausted the memory and the JVM exited; nested selections held a thread for minutes | Anybody allowed to preview: administrators, auditors, and in the demo anybody | Limits on work, output and time (see [Email templates](#email-templates)) |
| A certificate or single sign-on still signed in an entry the directory had deleted, disabled or locked, until the next prune | A person whose access had been withdrawn in the directory | Sign-in reads the entry's standing from the directory ([step 5](#client-certificate-x509)) |
| A certificate sign-in waited on the directory inside a database transaction, so a directory brown-out could exhaust the connection pool | Any directory slowdown | No transaction is held while the directory answers, and sign-in waits at most `CERT_ALERT_SIGN_IN_DIRECTORY_TIMEOUT` |
| Every sweep deleted from the cache, with its contacts, any entry whose DN holds `/` or `\` (such as `cn=HTTP/web01`); the changelog then deleted it again on every change | Ordinary data | DNs are passed to the directory as names, not strings |
| Nine directory columns on the People and Servers tables, and three on the post-quantum table, were written into the page as HTML | Anybody able to write an attribute of their own entry | Every column that does not render itself is escaped |
| A `HEAD` request got past the administrators' and auditors' rule on the sweep runs and the two previews | Anybody signed in | Every method is held to the rule |
| The demo's generated directory listened on every interface and accepted anonymous writes, and the demo's administrator could change log levels with a `POST` to `/actuator/loggers` | Anybody who could reach the demo's port, or its published admin account | The demo's directory listens on loopback and refuses every write; the demo's administrator rule is `GET`, `HEAD` and `OPTIONS` only |
| A Slack or Teams webhook carried names from the directory as markup: `<!channel>`, a labelled link, emphasis | Anybody able to set their own name in the directory | Chat messages are escaped plain text |
| The endpoint probe and the post-quantum test reached cloud metadata addresses that are not link-local, and loopback through a NAT64 address | Anybody able to set a server entry's address | [One address rule](#outbound-connections) for every outbound connection |
| A distribution point or responder address with a line break wrote log lines of its own; other directory values in logs did the same | Anybody able to publish a certificate or write a name | Such an address is not read; logged values are kept on one line, C1 control characters included |
| An audit pull token revoked while a pull was being answered worked again | A pull client racing a revocation | The use is recorded without writing the revocation back |
| Anonymous requests could drive about 10,000 audit writes a minute per replica through the audit chain's lock | Anybody who could reach the sign-in page | Collapsed per address and reason (see [Sessions and API calls](#sessions-and-api-calls)) |
| A CSV export opened in Excel with `;` as its list separator split a value such as `x;=HYPERLINK(...)` into a formula cell | Anybody able to write a value that is exported | Text after a `;` or a tab is neutralised as well, and such a value quoted; the audit export too |
| The audit export was a `GET`, so another site could start one in a signed-in administrator's name | Another site an administrator visited | It is a `POST` with the CSRF token |
| Health details (the directory, the mail server, the audit outputs) were shown to anybody signed in | Anybody signed in | Administrators only |
| The trust store password for outbound TLS was on the `java` command line | Anybody able to list the container's processes | It is passed in `CERT_ALERT_CA_TRUSTSTORE_PASSWORD` |
| A release image still carried the `dev` profile, whose sample accounts share one password, an open actuator and the H2 console | Whoever could set `SPRING_PROFILES_ACTIVE` | The profile is left out of the jar |
| The default H2 database opened a TCP listener on every interface | Anybody on the network, where H2 was used | `AUTO_SERVER` is off |

The review's reports, with how to reproduce each fault on 0.0.8, are in the CertAlert repository
under `docs/audit/`. The audit trail's hash chain has no key, so it does not stand against somebody
who can write the database: they can rewrite events, the hashes after them and the chain head
together, and verification still passes. Keep at least one copy of the trail where the database's
administrators cannot change it: the SIEM, the file, or a collector reading stdout.

## Hardening checklist

- Use the `postgres` profile with credentials from the environment or a secret, and
  `sslmode=verify-full` to a PostgreSQL outside the release package.
- Use `ldaps://` for the directory.
- Enable TLS; keep `client-auth: want`; prefer certificate sign-in. Consider
  `ldap.enabled: false` for certificate-only deployments.
- With certificates in use: `ENS_X509_REVOCATION` other than `off`, `ENS_X509_REVOCATION_FAIL`
  left `closed`, and `ENS_X509_ALLOWED_ISSUERS` if only some trusted CAs issue user certificates.
- For DoD systems: `ENS_CONSENT_BANNER_ENABLED=true`, and session limits as your policy requires
  (DISA STIG suggests `ENS_SESSION_ADMIN_IDLE_TIMEOUT=15m` and `ENS_SESSION_MAX_PER_USER=3`).
- Behind a TLS-terminating proxy: `SERVER_FORWARD_HEADERS_STRATEGY=framework`, and
  `ENS_COOKIE_SECURE=true` if the proxy does not send `X-Forwarded-Proto`. In the release package,
  `CERT_ALERT_BIND_ADDRESS=127.0.0.1`. Never set `CERT_ALERT_ALLOW_PLAIN_HTTP=true` outside a lab.
- Behind any proxy, set `ENS_X509_TRUSTED_PROXIES` (Helm `x509.trustedProxies`) to the proxy's own
  addresses: the compose network's subnet, or the ingress controller's pod network. Never a whole
  private range.
- In header mode, let only the proxy reach CertAlert, and keep the proxy secret in a file or
  Secret.
- Keep the management port off every ingress, route and published port.
- Set `cert-alert.revocation.allowed-hosts` to your PKI's hosts where you can, and from 0.0.9
  `cert-alert.revocation.block-private-networks: true` where every authority publishes on the
  internet.
- Leave `CERT_ALERT_SIGN_IN_CHECK_STANDING` on and `CERT_ALERT_SIGN_IN_WHEN_UNREACHABLE` at
  `refuse` (from 0.0.9).
- Give the outbound trust store's password in `CERT_ALERT_CA_TRUSTSTORE_PASSWORD`, never in
  `JAVA_OPTS` (from 0.0.9).
- Keep a copy of the audit trail outside the database (a SIEM, the file or stdout).
- Keep `x509.require-known-certificate: true`.
- Keep `admin-identifiers` short; keep `contact-editors: ADMIN` unless servers' owners are expected
  to curate projects and addresses themselves.
- Never set `cert-alert.security.enabled: false` outside local development. From 0.0.3 the
  application refuses to start with it unless the `dev` profile is active.
- Keep keystores out of the image: in the release package's `tls/` directory (mounted
  read-only), or in Kubernetes Secrets with Helm.
- Set `revocation.allow-unverified-crl: false` once `issuer-directory` is populated.
- Leave prune's safeguards as they are (`cert-alert.ldap.prune.max-share`), and keep people who
  share one certificate out of certificate sign-in: such a certificate is refused.
- Leave `server.error.include-message: never`.
- Configure the classification banner where policy requires it.
- With single sign-on, map on a claim people cannot change, and serve CertAlert over HTTPS (SAML
  requires it).
- Before creating webhooks, set `cert-alert.webhooks.secret-key` (the same on every replica; new
  installations of 0.0.3 and later get one generated), keep it with your backups, and narrow
  their destinations with `allowed-hosts`. Leave `block-private-networks` unset or `true`, and
  name internal receivers in `allowed-hosts` instead of setting it to `false`.
- With OIDC single sign-on, turn on `cert-alert.sso.oidc.provider-logout` (from 0.0.3) so signing
  out also ends the session at the provider; with SAML, `cert-alert.sso.saml.single-logout` with a
  signing key.
- Give API tokens the fewest scopes and the shortest expiry that serve the integration; revoke the
  ones nobody uses (the Integrations page shows each token's last use).
- The container runs as non-root uid 185.
