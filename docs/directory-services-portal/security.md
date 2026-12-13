# Security

This page summarises the portal's security controls and the settings that affect them.

## Trust model

- The API performs **every directory operation as one service account** (`LDAP_BIND_DN`). The
  portal enforces its own permissions on top of it. Give the service account read access to the
  schema and the exposed namespaces, and write access only where portal users should be able to
  edit.
- User passwords are used only to verify identity through an LDAP bind. They are not stored.
- Because the LDAP server sees only the service account, the portal keeps its own
  [audit log](admin-guide.md#audit-log) of who changed what.
- Connections to the directory over `ldaps://` or StartTLS verify the server's certificate and host
  name (`LDAP_TLS_REJECT_UNAUTHORIZED=true`, the default) against the trust store given to the JVM,
  or the JDK's own `cacerts` when none is given. Up to v0.0.9 only `cacerts` counted, so a
  directory whose CA was in the given trust store alone could not be verified; from v0.0.10 give
  the API a trust store with that CA instead of turning verification off. See
  [Configuration → LDAPS with a private CA](configuration.md#ldaps-with-a-private-ca).
- **Every directory's administrators administer the whole portal.** With several directories, each
  one's `ADMIN_USERS` / `ADMIN_GROUPS` name portal administrators: whoever controls a secondary
  directory's administrators group (or can create an entry its `ADMIN_USERS` names) can make
  portal administrators. Connect only directories you trust as much as the primary for this, or
  leave their administrator settings empty.
- **While the directory can't be read, signed-in users keep the rights they had.** The group
  refresh (`GROUP_REFRESH_INTERVAL`) keeps them and tries again one interval later, rather than
  ending sessions during an outage; the session's absolute timeout bounds how long.
- **Certificate revocation is checked at sign-in only, and only for the user's certificate.** A
  session started before a certificate was revoked lasts until it ends (idle or absolute timeout),
  and intermediate CAs are not checked for revocation: should one be revoked, stop trusting it
  (take it out of `X509_TRUSTED_CA_FILE`, or its DN out of `ENS_X509_ALLOWED_ISSUERS`) and restart.

## Authentication

| Control | Implementation |
|---|---|
| Password sign-in | Service-account search with `LDAP_USER_FILTER` (exactly one match), then an LDAP bind as the user |
| Anonymous bind prevention | Empty passwords are rejected before any bind |
| Username validation | Letters, digits and `. _ @ + -`, at most 128 characters; values are filter-escaped |
| Brute-force throttling | `LOGIN_MAX_FAILURES` failures (default 8) per client address and username within `LOGIN_LOCKOUT_WINDOW` (default 15 minutes) → HTTP 429, audited as `auth.lockout` (severity alert). Relies on the real client address, so set `SERVER_FORWARD_HEADERS_STRATEGY=framework` behind a proxy, and `WEB_TRUSTED_PROXIES` when another proxy is in front of the web tier (see [Network exposure](#network-exposure)). Without a shared database the counters are in memory, so a restart clears them; with one (`DSP_DATABASE_URL`) they are in `dsp_login_failure` (keys stored as SHA-256), whichever instance a request reaches |
| Sign-in rate limit (v0.0.14) | `LOGIN_RATE_LIMIT_PER_MINUTE` (default 30) sign-in attempts per client address a minute whatever the user name (an IPv6 client by its /64), checked before anything is recorded or the directory is asked, across replicas with the shared database; the web tier refuses more than `WEB_SIGN_IN_LIMIT_PER_MINUTE` (60) first. Refusals are audited once per network block and minute. The lockout's user name is compared as directories compare it, so case or compatibility forms don't give more attempts, and its in-memory counters are bounded (50,000) |
| Unknown user names (v0.0.14) | A name no entry matches is answered after a bind of its password to a DN no entry has, so it costs the same directory work as a wrong password and the answer's timing doesn't tell which names exist. A directory that hashes passwords slowly may still answer existing names more slowly |
| Notice and consent banner | `ENS_CONSENT_BANNER_ENABLED=true`: no sign-in of any kind succeeds until the browser session has acknowledged the DoD banner. Enforced by the API (403 `consent_required`), audited as `auth.consent-acknowledged`. See [Configuration](configuration.md#notice-and-consent-banner) |
| Certificate-only mode | `PASSWORD_LOGIN_ENABLED=false` |
| Administrator role | `ROLE_ADMIN` from `ADMIN_USERS` / `ADMIN_GROUPS`; required for `/api/admin/**`. Read again from the directory every `GROUP_REFRESH_INTERVAL` (default 5 minutes) |
| Disabled and locked accounts | From v0.0.9 the same re-read ends the sessions of an account the directory marks disabled or locked (`nsAccountLock: true`, Active Directory's ACCOUNTDISABLE flag, or `pwdAccountLockedTime`), within `GROUP_REFRESH_INTERVAL`, audited as `auth.session-expired` with the reason `account-disabled`. Before, such an account kept its session, administrator rights included, until the idle or absolute timeout. API tokens of such an account are refused as before |
| Single sign-on | OIDC (authorization code with PKCE, state, nonce; ID token signature, issuer, audience, expiry) and SAML 2.0 (signed response or assertions, issuer, audience, recipient, times, `InResponseTo`; IdP-initiated responses and replayed assertions refused). The asserted identity must match exactly one directory entry through `SSO_*_USER_FILTER`; unverified e-mail claims are not used. Roles come from the directory, plus administrator through `SSO_*_ADMIN_GROUPS` only, bounded by `SSO_IDP_ADMIN_SESSION_LIFETIME`. Every address given to the provider is built from `PORTAL_PUBLIC_URL`. No provider token is kept. From v0.0.4 signing out can also end the provider's session (`SSO_OIDC_PROVIDER_LOGOUT`, without `id_token_hint`; `SSO_SAML_SINGLE_LOGOUT`, signed, HTTP-Redirect). See [Single sign-on → Signing out](single-sign-on.md#signing-out). From v0.0.9 the SAML identity provider's metadata (its signing certificates) is read again every `SSO_SAML_METADATA_REFRESH` and at once after a signature failure, so a certificate the provider withdraws stops being trusted, and a new one is trusted, without a restart |
| Audit pull API tokens | Tokens of their own for `/api/audit/events`, kept as SHA-256. From v0.0.9 a wrong or revoked token is recorded as a failed `auth.login` (`method` `api-token`, the source address, never the token), folded per address, so token guessing shows in the audit trail. From v0.0.14 they expire (90 days by default, at most `API_TOKEN_MAX_DAYS`; older tokens 90 days after the upgrade), only an administrator by the directory can create one (not by a single sign-on provider's groups, which can't be checked again), and a pull is refused once the token's creator is gone, disabled, locked or no longer an administrator. Only `GET /api/audit/events` is open to them |
| API tokens | `dspat_` and 32 random bytes, kept as SHA-256 and compared in constant time; scoped, expiring, optionally limited to some directories; act as their creator with the creator's rights re-read from the directory, refused when the creator is disabled or locked. Accepted on `/api/v1` only, which accepts nothing else. From v0.0.14 no token exists without its `api.token-created` audit event. See [API reference → API tokens](api-reference.md#api-tokens) |

## Sessions and CSRF

- Spring Security `HttpSession`, cookie `DSP_SESSION`: `HttpOnly`, `SameSite=Strict`, and `Secure`
  over direct TLS or when `ENS_COOKIE_SECURE=true` (always under the `mtls` profile). The session ID
  is rotated at sign-in and the session is invalidated at sign-out. From v0.0.14 every sign-in
  (password, certificate, single sign-on) ends the browser's old session and starts a new one,
  carrying over only the consent banner's acknowledgement; before, the session kept what it held,
  so a second person signing in in the same browser could keep the first one's single sign-on
  administrator mark until the next group refresh. With the shared database, pending single sign-on
  requests read back from the database accept only the classes such requests are made of.
- **Certificate auto sign-in only from the portal's own page** (v0.0.14): `GET /api/auth/me` signs in
  with a client certificate only when the request carries `X-DSP-Request` or the browser sends
  `Sec-Fetch-Site: same-origin`, so another site's page can't start a session with it (and, under
  `ENS_SESSION_MAX_PER_USER`, end one of the user's own).
- **Timeouts and limits** (DISA STIG): an idle timeout (`ENS_SESSION_IDLE_TIMEOUT`, default `30m`),
  a shorter one for administrators if you set `ENS_SESSION_ADMIN_IDLE_TIMEOUT`, an absolute
  lifetime (`ENS_SESSION_ABSOLUTE_TIMEOUT`, default `12h`) and an optional limit on concurrent
  sessions per user (`ENS_SESSION_MAX_PER_USER`; over it the oldest session ends). The web client's
  background polling is marked `X-DSP-Background: 1` and does not keep a session alive. Each expiry
  is audited as `auth.session-expired` with the reason `idle`, `absolute`, `concurrent`,
  `account-removed` or (from v0.0.9) `account-disabled`.
- **Group refresh**: a signed-in user's groups and administrator status are read again every
  `GROUP_REFRESH_INTERVAL`. Removing someone from `ADMIN_GROUPS` takes effect within that
  interval. If the account was deleted or, from v0.0.9, disabled or locked in the directory, its
  sessions end; if the directory is down, the session keeps its groups.
- **CSRF defence**: every state-changing `/api/` request (anything except GET, HEAD, OPTIONS and TRACE)
  must carry `X-DSP-Request: 1`, or it is refused with 403 *Missing request verification header*.
  Browsers can't add custom headers to cross-site requests without a CORS preflight, which the API
  never approves. The `SameSite=Strict` cookie is a second layer. Spring Security's own CSRF token
  is turned off because this header check replaces it. The integration API (`/api/v1`) needs no
  such header: it accepts only a bearer token, never a session cookie, so a browser cannot be made
  to call it.
- **Security headers**: the ENS baseline set (Content-Security-Policy without inline scripts,
  HSTS on HTTPS, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy:
  strict-origin-when-cross-origin`, `Permissions-Policy`). nginx sends them and hides the API's
  copies on `/api`; the API sends the same set to anyone who reaches it directly. See
  [Configuration → Security headers](configuration.md#security-headers).
- Without a shared database, sessions are held in memory: run a single API instance. With
  `DSP_DATABASE_URL` they are Spring Session JDBC sessions in PostgreSQL (`spring_session`), with
  the same cookie, timeouts and per-user limit across instances, and a restart signs nobody out.
  See [High availability](availability-and-sizing.md#high-availability).

## Authorization

- Access levels per directory definition are **none**, **read** and **write**. See
  [Permissions](admin-guide.md#permissions).
- **Read-only (white pages)** definitions can never be written through, not even by administrators.
  Write grants on them are rejected.
- **Namespace confinement**: every read and write is limited to entries below the definition's base
  DN, within its scope, that match its filter. DNs are parsed and compared with RFC 4514 rules.
  From v0.0.9 a create or update after which the entry would no longer match the filter is refused
  (400) before anything is written, judged by the attributes the write sets; what the filter
  tests beyond those, and ordering or extensible matches, are left to the directory.
- Writes are limited to the form's writable fields. The server re-checks required fields,
  single-value rules, options (including directory-search options, which are looked up directly),
  formats and patterns (`FormValidator`, which mirrors the client rules in `shared/`).
- Self-service edits are limited to `selfEditable`, non-read-only fields on entries that the
  definition's self match resolves to the signed-in user. From v0.0.4, a self match by an
  attribute is refused while users can edit either of its attributes in self service, or when the
  user's value matches more than one entry (matching by the user's `dn` may still find several), so
  a user cannot claim another person's entry by editing their own `mail`.
- **Drop-down lookups in self service** (v0.0.9): a user without read access to a definition can ask
  for a field's options (`GET /api/directories/{id}/options/{fieldId}`) only when the definition
  finds an entry of their own. They can search and list options only for fields they may edit in
  self service; for other fields they get only the labels of values their own entry holds, as
  **My profile** shows them. A definition's people pickers therefore can't be used to look up
  names, logins or e-mail addresses without a grant.
- **Group access** gives a group's owners exactly these writes without a grant on the definition:
  the group's member field and, where the definition allows it (v0.0.11), its owner attribute,
  always keeping one owner. Each such change says so in the audit trail (`details.via`). Groups an
  administrator marks open (v0.0.11) can be joined by any signed-in user of that directory without
  approval: use that only for groups that give no access. From v0.0.12 the owners of an
  organizational unit (where a definition names the units' owner attribute) create and delete the
  groups directly in it, which means control of every group there: they can delete one and create a
  group of the same name with the members they choose. Give a unit's ownership only to people you
  would let own each group in it. From v0.0.14:
    - owners without write access to the definition add only people (entries the sign-in filter
      matches under the user search base), never groups or other entries;
    - a group whose members are portal administrators (a directory's `ADMIN_GROUPS`, or an
      `SSO_*_ADMIN_GROUPS` entry given as a DN) is never open, and only an administrator or an
      editor of the definition approves requests for it, adds its members or owners, changes its end
      dates, or deletes or re-creates it as a unit owner. Before, a unit's owner could delete the
      administrators' group and create it again with themselves as a member;
    - a change of members or owners, an approval and a sponsor's renewal are refused when the group
      or entry would no longer match the definition's filter, as an editor's save is.

    See [Admin guide → Group access](admin-guide.md#group-access).
- **Sponsors** (v0.0.13) move the end date of the entries that name them as sponsor, later only and
  within the definition's longest extension, without a grant; the change is audited with
  `details.via` `sponsor-renewal`. See [Configuration → Entry expiry](configuration.md#entry-expiry).
- **Self-service matching** (v0.0.14): matching by an attribute is also refused for a user who can
  change that attribute on their own entry through a write grant on another definition, unless
  they may write the matching definition anyway, so a `mail` change elsewhere can't claim a
  colleague's entry.
- **Drop-down options** (v0.0.14): an LDAP drop-down's options are listed and searched only for
  someone who can set the field (it is editable for them in the directory, or on their own
  profile); readers get only the labels of the values they are shown, so a people picker can't be
  used to list names, logins or e-mail addresses.
- **Edit conflicts** (v0.0.14): a save over a field changed by someone else since it was read is
  refused (412), and where the directory supports the assertion control (RFC 4528) a change made
  between the portal's read and its write is refused by the directory (409), so two owners removing
  each other at once leave the group one owner.
- Metrics and analyses read through the same permission checks. Non-administrators may chart and
  filter only the attributes the directory shows them. Password attributes can never be charted or
  filtered on. Comparisons and quality checks are for administrators only.

## LDAP injection and input handling

- LDAP filters are built with the UnboundID filter API, which escapes every user-supplied value.
  Admin-configured filter templates (`{{username}}`, `{{dn}}`, `{{cn}}` ...) get their values escaped
  with `Filter.encodeValue`.
- DNs are parsed and built with RFC 4514 escaping. Special characters in naming values are escaped.
- Admin-supplied filters and DNs are validated (`@LdapFilter`, `@ValidDn`). Attribute names, slugs,
  page sizes and search lengths are bounded.
- User-supplied regular expressions (metrics transforms, analysis patterns) run with a time budget,
  so a pathological pattern fails only that chart or rule. From v0.0.14 the budget is 50 ms per
  value and 2 seconds per chart, values over 4096 characters are not matched, and patterns the
  budget can't stop (repetition counts above 1000, a repeated part that can match nothing, back-
  references) are refused when they are entered, in charts, analyses and form fields. Before, a
  chart's pattern could keep a metrics thread busy past its budget, which was the audit's one
  critical finding.
- **Filter templates** (v0.0.14): all placeholders of a filter template (`{{username}}`, `{{dn}}`,
  ...) are filled in one pass, so a value containing another placeholder (a user name `{{dn}}`) is
  never filled in again.
- **Password attributes** (`userPassword`, `unicodePwd`, `sambaNTPassword`, `sambaLMPassword`,
  `krbPrincipalKey` and the others) are never returned to the browser, and are recorded as
  `[redacted]` in the audit log. From v0.0.9 they are recognised by their standard OIDs and by any
  other name or OID the schema gives them, not only by name, and never read at all by metrics,
  analyses and the administrators' **Test namespace** preview: such an attribute can't be charted,
  compared, returned or used in a filter there, whichever way it is named. From v0.0.14 they also
  can't be a drop-down's value, label, sort, search or second-line attribute, nor a definition's
  list, search or title attribute, so a search can't test their values.
- **Case and locale** (v0.0.14): case conversion and formatting no longer depend on the server's
  language. Under a Turkish locale, access levels and attribute names such as `objectGUID` were
  converted wrongly before.

## X.509 client certificates

Before a certificate is accepted, the API checks that:

1. it is within its validity period
2. it is allowed for TLS client authentication (extended key usage / key usage)
3. when `ENS_X509_ALLOWED_ISSUERS` is set, its issuer is one of those DNs
4. when `X509_TRUSTED_CA_FILE` is set, it chains to a trusted CA and is not revoked
   (`ENS_X509_REVOCATION`). In header mode the chain check is mandatory: a forwarded certificate is
   refused without `X509_TRUSTED_CA_FILE`

**Revocation checking** is configured per sign-in: the JDK's PKIX validator runs with its own
revocation checker, and no global JDK security property is changed. The API fetches OCSP responses
and CRLs itself with fixed limits: http or https only, 5 s to connect and 10 s to read, at most 3
redirects, 1 MB per OCSP response and 32 MB per CRL, and never to link-local, multicast or
cloud-metadata addresses. Up to v0.0.13 it checked the target address before connecting, so a host
name that changed its answer between that check and the connection (DNS rebinding) was not ruled
out. From v0.0.14 it looks a host up once and connects to the address it checked, redirects stay on
the same host, a certificate's responder or distribution point may not be a loopback address unless
listed in `ENS_X509_REVOCATION_ALLOWED_HOSTS`, and a check gives up after 15 seconds with at most 4
fetches at once. On an air-gapped network, use a CRL directory (`ENS_X509_CRL_DIR`) or a local OCSP
responder (`ENS_X509_OCSP_RESPONDER_URL`). With `ENS_X509_REVOCATION_FAIL=closed`, a certificate
whose status can't be determined is refused; with both revocation settings unset (the default) the
check is soft-fail, which DISA STIG doesn't accept. See
[Configuration → Revocation checking](configuration.md#revocation-checking).

The API then maps the certificate to **exactly one** directory user, with `X509_USER_FILTER` or the
subject DN. With `X509_REQUIRE_CERTIFICATE_MATCH=true`, the certificate must also be published in
the user's `userCertificate` attribute.

In header mode:

- the certificate header is honoured **only** when the TCP peer is in `X509_TRUSTED_PROXIES`
  **and** the request carries the proxy secret in `X-DSP-Proxy-Secret`, compared in constant time.
  An address alone is not enough: other pods or local processes can share it, and users'
  certificates are public, so whoever can send the header could sign in as anyone. The address
  check uses the actual connection, never `X-Forwarded-For`, so use
  `FORWARD_HEADERS_STRATEGY=framework` or `none`, not `native`
- the API does not start without the proxy secret (`X509_PROXY_SECRET_FILE` or
  `X509_PROXY_SECRET`, at least 32 characters) or `X509_TRUSTED_CA_FILE`
- the bundled nginx always overwrites `X-DSP-Proxy-Secret`, removes or overwrites certificate
  headers sent by clients, forwards only certificates it verified, and sends them only to
  `/api/auth/x509` and `/api/auth/me`. With `X509_EDGE_TERMINATION=true` it passes on the header
  that the TLS proxy in front of it sets
- with the Helm chart's edge termination, only the ingress controller may reach the web pods: the
  chart requires `networkPolicy.enabled` and `networkPolicy.webIngressFrom` (or
  `x509.allowUnrestrictedWebIngress`)
- a refused header is logged and audited as a failed `auth.login` with
  `details.reasonCode` `untrusted_certificate_header` and the connecting `details.peerAddress`
- `X509_EDGE_TERMINATION=true` trusts the certificate header from the proxy in front of the web
  tier: that proxy must verify client certificates and always set or remove `X509_HEADER`, and
  nothing else may be able to reach the web tier

Certificate sign-ins and rejections are logged and audited with the certificate subject, serial and
issuer.

## Network exposure

- The compose files never publish the API. Only the web proxy can reach it, which is why
  `FORWARD_HEADERS_STRATEGY=framework` is safe there. Behind a proxy, `none` would make every
  request seem to come from the proxy, so the per-address limits (sign-in lockout, bad API tokens,
  single sign-on starts; from v0.0.4 the last two are counted across replicas with the
  shared database) would let one client get everybody refused; from v0.0.4 the API
  warns at startup when it is evidently behind a proxy (`X509_SOURCE=header`, or `SERVER_ADDRESS`
  on loopback) with `none`.
- **Plain HTTP stays on the host by default (v0.0.4).** The Docker package's `install.sh`
  writes `WEB_BIND=127.0.0.1` for plain HTTP (with `--https`, `0.0.0.0`), and the native package's
  nginx site listens on `NGINX_LISTEN=127.0.0.1:8080`. Upgraded installations keep their address;
  the installers warn about plain HTTP reachable from the network.
- **The built-in demo directory (v0.0.4).** `DIRECTORY_MODE=memory`, whose administrator
  password is public, starts only with `DEMO_MODE=true` or an API on loopback only.
- The web proxy overwrites `X-Forwarded-For` with the address it sees, so clients can't spoof
  their address. That is the client's own address unless another proxy (an ingress controller, a
  load balancer, a TLS proxy) is in front of the web tier: then it is that proxy's, for everyone,
  in the audit trail and for the per-address limits. From v0.0.9 `WEB_TRUSTED_PROXIES` (Helm
  `web.trustedProxies`) lists the proxies whose `X-Forwarded-For` the web tier believes. List only
  proxies: whatever connects from a listed address can name any client, which would defeat the
  sign-in lockout. A catch-all (`/0`) is refused. Unset, the API warns at startup while single
  sign-on is on, and the single sign-on start limit's default is `600` a minute per address (`30`
  before v0.0.9) so that users sharing one address are not turned away. See
  [Configuration → Behind another proxy](configuration.md#behind-another-proxy).
- The native package binds the API to `127.0.0.1` and runs it as the unprivileged `dsp` user under a
  hardened systemd unit (`NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`,
  and write access only to the data directory). Any local process can reach `127.0.0.1`, which is
  why forwarded certificates also need the proxy secret. Its file is readable only by root and
  `dsp`; nginx gets it through an include that only root can read.
- The container images run as unprivileged users (uid 185 / 1001, group 0) on unprivileged ports,
  and are compatible with the OpenShift `restricted` SCC.

- The native package's systemd unit also sets `ProtectKernelTunables`, `ProtectKernelModules`,
  `ProtectControlGroups`, `RestrictSUIDSGID`, `LockPersonality`, an empty capability set,
  `PrivateDevices`, `SystemCallFilter=@system-service` (a denied call fails with `EPERM`),
  `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX`, `RestrictNamespaces`, `RestrictRealtime` and
  `UMask=0077`, so the files the API creates are private to it.
- The Docker package runs both containers with all capabilities dropped, `no-new-privileges`, a
  read-only root file system and a memory limit. The Helm chart does the same through the pod
  security contexts (`readOnlyRootFilesystem`, no privilege escalation, `RuntimeDefault` seccomp).
- With the Helm chart, the LDAP bind password and the X.509 proxy secret are mounted as files, not
  set as environment variables. The Splunk HEC token and the trust store password are passed as
  environment variables from Secrets.
- The management port (`MANAGEMENT_SERVER_PORT`) serves health and Prometheus without sign-in. It
  is never published by the compose files, the ingress or the route; the native package binds it to
  `127.0.0.1`.

## Webhooks

Outbound webhook requests are the portal's only connections to addresses an administrator chooses.
They are HTTPS only; every address the host resolves to must be public (private, loopback,
link-local, carrier-grade NAT, reserved and documentation ranges, and IPv6 forms embedding them, are
refused) unless the host is listed in `WEBHOOK_ALLOWED_HOSTS`, and cloud metadata addresses are
refused regardless (from v0.0.14 also all of 169.254.170.0/24, Azure's 168.63.129.16,
fd00:ec2::/32 and fd20:ce::/32; see [Webhooks](webhooks.md#where-a-webhook-may-go-ssrf-guard)). The check runs when a webhook is saved and again at every delivery, which
connects to exactly the address it checked, with no redirects and an overall deadline. Requests are
signed with HMAC-SHA256 over a timestamp and the body. **Signing secrets are stored unencrypted**
up to v0.0.3, readable only by the portal's user (in `DATA_DIR/webhooks.json` or the
shared database): protect backups accordingly. From v0.0.4, with `DSP_SECRETS_KEY` (generated
for new installations) they are stored encrypted (AES-256-GCM, each with its own key wrapped by
`DSP_SECRETS_KEY`); keep the key apart from the backups. See
[Webhooks → Encrypted signing secrets](webhooks.md#encrypted-signing-secrets).
From v0.0.9, while `WEBHOOKS_ENABLED=false`, changes are not queued for later, so no backlog of
events (with entry names and DNs) builds up unattended.

## Audit trail and license

- Every event is chained to the one before by its hash (see [Audit logging](../audit-logging.md)).
  **Verify integrity** recomputes the chain. From v0.0.9 retention records how far it deleted, and
  verification requires the oldest retained event to follow that point and to be chained to the
  last deleted event's hash: events removed from the start of the store by other means are
  reported. The record is kept with the events (the file `audit-pruned`, or the row `audit/pruned`
  of `dsp_document` in the shared database), so it does not protect against someone who can
  rewrite both, such as a database administrator. The portal also keeps no separate record of its
  newest event, so events removed from the end of the store are not reported (see
  [what Verify integrity checks](../audit-logging.md#what-verify-integrity-checks)). Forward the
  trail to a SIEM for a copy outside their reach.
- Syslog over `tcp` or `tls` has no delivery acknowledgement and is best effort; where no event
  may be missing, use Splunk HEC or the pull API.
- Identical refusals (`access.denied`) are folded into one event per person, path and reason a
  minute. From v0.0.9 at most 10,000 such windows are open at once; beyond that, refusals are folded
  per person and reason whatever the path, so a client walking through paths can't exhaust memory.
- From v0.0.14 refusals of requests that are not signed in are folded per reason and network block
  (the /24 or /64) whatever the path, so a client sweeping many paths makes one event a minute, not
  one per path.
- The license (v0.0.9): setting the host's clock back by more than a day no longer brings an
  expired license back, because the installation records the latest time it has seen. An upload
  that is not yet valid or already expired is refused while the installed license is in full
  effect, so a wrong file can't take a working portal out of service. From v0.0.14, with the shared
  database, the recorded time is held to the database's clock (at most an hour past it), so one
  server whose clock runs ahead can't move every server's license checks forward; an administrator
  can reset a recorded time that is more than a day ahead once the clocks are right (audited as
  `license.clock-reset`). A license upload over 64 KB is refused before it is read.

## Supply chain

- Every GitHub Action in the build is pinned to a commit SHA and every base image to a digest.
  Dependabot proposes weekly updates.
- Every push and pull request runs CodeQL (Java and TypeScript), `npm audit --omit=dev
  --audit-level=high`, and a Trivy scan of both images that fails on fixable HIGH or CRITICAL
  findings. Accepted risks, with their reason and a review date, are listed in the source
  repository's `.trivyignore`.
- From v0.0.14 the API jar's Java libraries are also scanned with Trivy as soon as the jar is
  built, and with the `npm audit` every Monday, so an advisory against a library that hasn't changed
  fails a run without waiting for the next change.
- **Two Jackson generations.** The API uses Jackson 3; OpenSAML, for SAML sign-on, brings Jackson 2
  (2.21.x) as well. Both are in the API jar and scanned; advisories for both apply until OpenSAML
  moves to Jackson 3.
- On a release tag, both images (by digest) and the Helm chart are signed with cosign (keyless,
  GitHub OIDC), and each image gets its SPDX SBOM as a signed attestation. Verify an image before
  you deploy it:

    ```bash
    cosign verify ghcr.io/winllc/directory-services-portal-api@<digest> \
      --certificate-identity-regexp 'https://github.com/winllc/directory-services-portal/.github/workflows/.*' \
      --certificate-oidc-issuer https://token.actions.githubusercontent.com
    ```

    Do the same for `ghcr.io/winllc/directory-services-portal-web` and
    `ghcr.io/winllc/charts/directory-services-portal`, and use `cosign verify-attestation --type
    spdxjson` for the SBOMs. The release download itself is verified with `SHA256SUMS.asc`; see
    [Releases](../releases.md).

## Code audit and remediation (v0.0.14)

v0.0.14 is the remediation of a full-stack audit of v0.0.13 (revision `5792c26`, December 2026):
the backend, the web client, the shared code, the database migrations, the deployment files and CI,
reviewed by component and checked with runtime measurements and reproductions. All five phases of
its remediation plan are done in v0.0.14, with regression tests: its one critical finding (user
regular expressions that could keep the metrics threads busy) is fixed, and the security limits it
listed that are not code changes are documented (the trust-model notes at the top of this page).
The changes are described on these pages, marked v0.0.14. The reports are kept in the portal's
source repository under `docs/audit/`:

| Document | Contents |
|---|---|
| `EXECUTIVE_SUMMARY.md` | Scope, method, overall health and the status of the remediation |
| `SECURITY_REPORT.md`, `BUG_REPORT.md`, `PERFORMANCE_REPORT.md`, `ARCHITECTURE_REVIEW.md`, `FRONTEND_PLUGIN_AUDIT.md` | The findings, as they stood in the audited revision |
| `REMEDIATION_PLAN.md` | The plan and its implementation log: what changed, how it was tested, measurements, and what could not be verified |
| `TESTING_AND_BENCHMARK_PLAN.md` | The tests and benchmarks, with before-and-after measurements |
| `AUDIT_COVERAGE.md` | What the audit covered, and what it could not verify |

Not verified by the audit or its remediation, because no such systems were available: the container
image builds and scans (left to CI), Active Directory, 389 Directory Server and OpenLDAP at
production scale, a real Kubernetes rolling upgrade, several API instances behind a load balancer
under load, and a real governance console, SIEM or certificate authority. Ask ENS Solutions for the
reports when a review needs them.

## FIPS 140-3 and DISA STIG

See [FIPS 140-3 and DISA STIG](fips-and-stig.md) for what the portal relies on, the settings a STIG
deployment needs, and the options that are not FIPS-appropriate.

## Hardening checklist

- [ ] `DIRECTORY_MODE=ldap` with a dedicated, least-privilege service account, and `DEMO_MODE`
      unset or `false`
- [ ] The bind password in a file (`LDAP_BIND_PASSWORD_FILE`) rather than the environment, where the
      deployment allows it
- [ ] `ldaps://` or `LDAP_STARTTLS=true`, with `LDAP_TLS_REJECT_UNAUTHORIZED=true`; for a private CA,
      a trust store given to the JVM (v0.0.10 or later)
- [ ] HTTPS in front of the portal and `ENS_COOKIE_SECURE=true`
- [ ] `SERVER_FORWARD_HEADERS_STRATEGY=framework` only when the API is reachable solely through your
      proxy
- [ ] With an ingress controller, load balancer or TLS proxy in front of the web tier:
      `WEB_TRUSTED_PROXIES` set to its addresses, and to nothing else
- [ ] `ADMIN_GROUPS` set to a small, controlled group
- [ ] With OIDC single sign-on, `SSO_OIDC_USERNAME_CLAIM` an immutable claim held in the directory
      (`sub`, Entra ID `oid`); the API warns at startup otherwise (v0.0.4)
- [ ] Self matches by attribute use attributes users can't edit in self service
- [ ] Group access: **Open groups** only for groups that give no access worth guarding, and a
      **Longest membership** where access should not outlive its reason
- [ ] Group access: an **Owner attribute of organizational units** (v0.0.12) only where each unit's
      owners may control every group in it
- [ ] With several directories: administrator settings only on directories trusted as much as the
      primary
- [ ] `LOGIN_RATE_LIMIT_PER_MINUTE` and `WEB_SIGN_IN_LIMIT_PER_MINUTE` left on (v0.0.14)
- [ ] Governed mode: an https `GOVERNANCE_URL` (v0.0.14 refuses http unless `GOVERNANCE_ALLOW_HTTP`)
- [ ] With the shared database on another host: `sslmode=verify-full` in `DSP_DATABASE_URL`
- [ ] Audit pull tokens renewed before they expire, and revoked when their SIEM is retired (v0.0.14)
- [ ] `SEED_DEMO_CONFIG=false` in production
- [ ] Session limits as your policy requires (DISA STIG suggests `ENS_SESSION_ADMIN_IDLE_TIMEOUT=15m`,
      `ENS_SESSION_MAX_PER_USER=3` and `LOGIN_MAX_FAILURES=3`)
- [ ] For DoD systems: `ENS_CONSENT_BANNER_ENABLED=true`
- [ ] For X.509: `ENS_X509_REVOCATION` other than `off` with `ENS_X509_REVOCATION_FAIL=closed`, and
      `ENS_X509_ALLOWED_ISSUERS` if only some trusted CAs issue user certificates
- [ ] For X.509 in header mode: the proxy secret kept private (`.env` mode `600`, or the secret
      file), `X509_TRUSTED_CA_FILE`, and tight `X509_TRUSTED_PROXIES`
- [ ] With Helm edge termination: `networkPolicy.webIngressFrom` limited to the ingress controller
- [ ] The management port kept off user networks
- [ ] Audit store protected and forwarded (`ENS_AUDIT_*` → SIEM), with `ENS_AUDIT_RETENTION_DAYS` set
      to your policy
- [ ] Images verified with `cosign verify`, and kept current to pick up UBI security updates
