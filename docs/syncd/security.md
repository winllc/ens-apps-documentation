# Security

This page summarises syncd's security controls and the settings that affect them: the
console's sign-in, sessions, roles and API tokens, its HTTPS, the engine's control API,
secrets, password synchronisation, webhooks and other outbound connections, files carried across
an air gap, the audit trail, backups, high availability, the systemd hardening, the container
images and Helm chart, and the supply chain. It describes syncd 0.7.0 (tag `v0.7.0`, commit
`6de2fa1`). 0.5.1 fixes what a review of 0.5.0 found; for the console that includes one critical
fix (0.5.0 showed the engine's environment secrets in the running configuration to every reader:
see [Authorization](#authorization)) and several checks that refuse what 0.5.0 allowed (changes
from another site, the API tokens of single sign-on accounts that stopped signing in, a version
approved by its own author through a token or a Git commit). 0.5.2 and 0.5.4 change no security
control; 0.5.4 updates dependencies (see [Supply chain](#supply-chain)). 0.5.5 fixes what an
in-depth review of the engine, the console and the packaging found (3 critical, 34 high, 73 medium
and 45 low findings, most of them fixed; its release notes list what is not). Among them: a
password agent's submission could undo a revocation made while it ran; a password reset now
revokes the account's API tokens, and a one-time password expires; read-only callers of the
engine's control API no longer get its environment's secret values; and no audit output can be
wedged. Each is marked where it is described. 0.6.0 adds the `dsml` connector, which carries
identities across an air gap in files (see [DSML files across an air gap](#dsml-files-across-an-air-gap)),
and moves `wasmi` to 2.0.2. 0.6.1 changes only the host installer. 0.7.0 adds the governance
layer (see [Authorization](#authorization)), with grants delivered to the engines over the control
API and new calls in its tiers ([Access tiers](#access-tiers)), password reset after a fresh
sign-in or with a link, and unlock ([Password reset and unlock](#password-reset-and-unlock)), and
moves `url` to 2.5.9 (RUSTSEC-2026-0592) and `wasmi` to 2.0.3 ([Supply chain](#supply-chain)). A
review of the governance code before the release found defects, among them scoped
administrators acting outside their scope, one person proposing and approving a role version, and
a password reset accepting a silent single sign-on; 0.7.0 ships with them fixed, each with a test.
0.7.1 changes no security control. 0.8.0 brings the fixes of a second review of governance
(about 130 defects; its notes are 0.7.2's): among them, the person who submits a request on
someone's behalf can no longer approve it, a scope is its people and its systems together, a
replayed portal or RSA event is refused under any event id, stored credentials never follow a
changed address, removing an engine no longer erases governance's records without saying so,
and an emergency termination ends the person's console sessions (see
[Authorization](#authorization)). This page has not otherwise been read through again for 0.8.0.

0.8.1 (tag `v0.8.1`, commit `f102341`) changes no security control: it bounds
every wait in the console (a request that cannot get what it needs in time answers `503`
"busy", and transactions left idle end after 10 minutes), keeps the lease of an HA pair on
connections of its own, and offers HTTP/2 on the console's own HTTPS listener (the nginx example
listens with `http2` too). 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`) adds the
[master user record](master-user-record.md), with these controls: correlation decisions approved
by a second operator and **signed by the console**, which the engine checks
([Signed approvals](#signed-approvals-of-correlation-decisions)); national IDs kept and joined as
**keyed hashes**, and an identity ledger that keeps its fingerprint only as a keyed hash
([Hash keys](#hash-keys-and-the-ledgers-fingerprint-key)); **anchors masked** when they are
sensitive themselves ([Sensitive attributes and reveal](#sensitive-attributes-and-reveal));
escalation tickets that carry no attribute value; and errors of the registry's SQL Server that
never quote the values asked about. 0.9.1 (tag `v0.9.1`, commit `7919791`)
changes no security control; it accepts a second finding of the images' scan (see
[Supply chain](#supply-chain)).

0.9.2 (tag `v0.9.2`, commit `fb61cab`) brings the fixes of a review of the whole engine, three
of them to controls: **Active Directory passwords were sent in clear after a failover** to a
plain-LDAP server, because the writer judged by the first URL (see
[Cryptography](#cryptography), "Writing to targets"); **entity history** showed every view's
entries for an entity id, masked as the view the caller named, so a read-tier caller naming a
view without sensitive attributes saw another view's sensitive values (see
[Sensitive attributes and reveal](#sensitive-attributes-and-reveal)); and **SCIM and Entra ID
creates took over an account** whose user name or UPN collided with a new one, whatever
identity it belonged to: they now take over only an account whose key is empty or syncd's, and
fail the others as a naming collision. 0.9.3 (tag `v0.9.3`, commit `5379f8b`) is a security
update: `p521` 0.14.1 for RUSTSEC-2026-0662 ([Supply chain](#supply-chain)). It also adds
Windows authentication (Kerberos) for SQL Server connections, which links the system's Kerberos
library and is refused in FIPS mode (see [Connections](#connections)). 0.9.4 (tag `v0.9.4`,
commit `d124a62`) changes no security control. Among its fixes from a
production-readiness review: the control API's gRPC servers send HTTP/2 keepalives and limit TLS
handshakes in progress to 256 ([The engine control API](#the-engine-control-api)), REST and
Entra ID response bodies are capped at 64 MiB, a secret store that cannot be read no longer
holds up every read ([Engine secrets](#engine-secrets)), a reload refuses a changed Kerberos
keytab, and rotating the agent CA no longer stalls agents' handshakes.

0.10.0 (tag `v0.10.0`, commit `987581d`) brings the fixes of a full-stack
audit, and of a follow-up review of the governance scope filters; the source repository's
`docs/audit/SECURITY_REPORT.md` has each finding (SEC-001 to SEC-013), its fix and its test.
The controls it changes:

- **Single sign-on names an account only by a claim the provider vouches for** (SEC-001): `email`
  only when `email_verified` is true, and as a fallback only with `CONSOLE_OIDC_EMAIL_FALLBACK`;
  no fallback to `sub`; a sign-in whose name no longer matches the account's is refused; and
  self-service reset and unlock need an administrator's confirmation of each account
  ([Authentication](#authentication), [Password reset and unlock](#password-reset-and-unlock)).
  Before, a name a person could choose at some providers was fixed at the first sign-in and
  reached that name's governance records and directory password.
- **Four eyes between people** (SEC-005): accounts an administrator links to the same person are
  one person to every approval rule ([Configuration approval](#configuration-approval-four-eyes)).
- **Clients that never sign in are bounded** (ASY-001, SEC-004): at most four password checks at
  once, connections and slow clients limited; the sign-in limiter, once full, shares entries by
  network rather than with everyone (SEC-003); an RSA portal event is taken once by what it
  signs (SEC-006); and the generated `admin` password is one-time and no longer in the log
  (SEC-007).
- **Governance scopes** (SEC-008 to SEC-013): a scoped administrator can no longer name a
  workgroup owner, learn whether a login outside the scope exists, or see an out-of-scope
  entitlement named in a refusal; a system's settings change and a manual inventory run are
  audited as such ([Authorization](#authorization), [Audit trail](#audit-trail)). SEC-011 is
  accepted: the separation-of-duties check counts access in every system.
- **Supply chain**: each accepted risk carries an end date that CI checks
  ([Supply chain](#supply-chain)).

0.10.2 (tag `v0.10.2`, commit `021e3bd`) changes no security control. Two of its fixes are near
one: two administrators who change one account's roles no longer overwrite each other (the second
is refused with `409`), and a search text with a NUL character is a `400` instead of an error.

0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest release published) adds controls and closes
gaps:

- **New**: [two approvers for protected accounts](#two-approvers-for-protected-accounts), DSML
  packages that are signed ([DSML files across an air gap](#dsml-files-across-an-air-gap)), and
  the role of a registry's steward ([Authorization](#authorization)).
- **Simulations need the `operate` tier** of the control API, where they needed `read`
  ([Access tiers](#access-tiers)).
- **A configuration being tried could send the engine's credentials to another server**, up to
  0.10.2 ([What a designer can reach](#what-a-designer-can-reach)).
- **Attributes made from a sensitive source field were shown** in previews, simulations and the
  explorer, up to 0.10.2 ([Sensitive attributes and reveal](#sensitive-attributes-and-reveal)).
- **Support bundles carried DNs** in error texts, up to 0.10.2 ([Support bundle](#support-bundle)).
- **An account linked to a person counts as that person** for an emergency termination, and its
  sessions end with it.

0.12.0 (commit `aab2c74`, not yet tagged or published at the time of writing, 26 December 2026)
adds the [assistant](#the-assistant), off by default, and closes what a review of the whole code
found. Four of its findings leave something to do after the upgrade:

| What was possible up to 0.11.0 | What to do |
|---|---|
| A designer, or a caller of the control API with the `operate` tier, could read files on the engine's host that the engine's account can read, passwords and keys included | If anyone could edit configurations whom you would not give the engine's passwords: change the passwords and keys the engine uses, and run `syncd password rotate-key` once `syncd-capture` is upgraded |
| A designer could get the secret values of an environment through a dry run | Require [configuration approval](#configuration-approval-four-eyes) first, then replace the values that designers must not know |
| After `CONSOLE_CONFIG_GIT_URL` was changed, a console that still had its clone went on using the old repository and sent the token to the old host | If you changed an `https://` address together with the token: replace the token |
| With `HTTP_PROXY` set, and no `NO_PROXY` for 169.254.169.254, the engine asked the proxy for its cloud machine's credentials | The credentials are short-lived. If the proxy is not one you trust with them, look at what the role allowed and at what was done with it |

The first two are described in [What a designer can reach](#what-a-designer-can-reach), the third
in [Git sync credentials](#git-sync-credentials) and the last under [Connections](#connections).
0.12.0 also hides DNs built from sensitive attributes, and more that derives from them
([Sensitive attributes and reveal](#sensitive-attributes-and-reveal)); keeps a terminated person
from getting a new password ([Terminated people and passwords](#terminated-people-and-passwords));
and tightens governance ([Authorization](#authorization)). How to upgrade is in
[Upgrading from 0.11.0 to 0.12.0](install.md#upgrading-from-0110-to-0120).

The source repository's `SECURITY.md` says how to report a vulnerability (GitHub's private
vulnerability reporting) and that fixes go to the latest minor version only; its
`docs/SUPPORT.md` says what each kind of version number promises. 0.5.0 also adds a threat model
of password synchronisation, `docs/security/password-sync-threat-model.md`, which is a draft; 0.7.0
adds password reset and unlock to it, and a threat model of governance,
`docs/security/governance-threat-model.md`, a draft for sign-off. Neither is signed off, and no
penetration test of either has been done.

## Trust model

- **The engine holds the credentials.** It connects to every source and target with the
  accounts its configuration names. The configuration never holds a secret: each password or
  token is a reference to an environment variable (`password: { env: NAME }`), a file
  (`{ file: /path }`) or, from 0.5.0, a secret store the engine asks itself (`vault`,
  `aws_secret`, `azure_keyvault`; see [Engine secrets](#engine-secrets)). On a packaged install,
  the variables are in `/etc/syncd/engine.env`, readable by root and the `syncd` group only. On
  Kubernetes, they come from a Secret you name (`engine.envFromSecret`).
- **The engine also holds the password keys.** With password synchronisation on, the engine's
  data directory holds the private keys that open every captured password change, and the key
  of the CA that admits capture agents. From 0.4.1 they can be sealed with a passphrase
  (`SYNCD_PASSWORD_KEY_PASSPHRASE_FILE`), and from 0.5.0 that passphrase can itself be wrapped by
  a KMS key; without a passphrase they are files in the clear, protected by their mode (0600)
  only. See [Password synchronisation](#password-synchronisation).
- **The console holds no source or target passwords.** It stores configuration versions
  (references only), accounts, sessions, the audit trail, API tokens (as hashes), the license
  (signed, not secret), and, sealed with the console's master key, each engine's control API
  client key, each webhook's URL and signing secret, the secret values of its environments and,
  from 0.5.0, its configuration signing key.
- **The control API is the engine's front door.** Anyone who can call its commands can run,
  approve, queue password changes, take a backup of the whole store, or read sensitive values,
  and, with the `configure` tier, apply a configuration. Off loopback it requires mutual TLS.
  From 0.5.0 each client certificate gets a tier (`read`, `operate` or `configure`) in
  `api.access`: a new install is **strict**, so only the console's certificate may apply a
  configuration, while an install upgraded from 0.4.1 stays **compatible** (every certificate
  of the CA may do everything) until its administrator opts in. See
  [The engine control API](#the-engine-control-api).
- **Editing configuration is privileged.** A configuration decides which systems the engine
  connects to and which of the host's secret references it sends them. Give the designer role
  accordingly (from 0.5.0 it can be limited to an environment or an engine), and consider
  [configuration approval](#configuration-approval-four-eyes), the
  [pre-publish hook](#the-pre-publish-hook), [signed configurations](#signed-configurations), and
  who may push to a repository the console takes configuration from
  ([Git sync](#git-sync-credentials)).
- **Trying a configuration is less than publishing it**, from 0.12.0: a configuration that is not
  published reaches only the files, credentials and secret values the engine uses already
  ([What a designer can reach](#what-a-designer-can-reach)). A published one gets them all.

## Authentication

The console has local accounts; single sign-on through OpenID Connect and, from 0.5.0,
SAML 2.0; from 0.5.0, sign-in with an X.509 client certificate (a CAC or PIV card); and, from
0.4.0, [API tokens](#api-tokens) for other systems. From 0.5.0 a notice-and-consent banner, the
lockout, the password rules and session limits are settings (the
[sign-in baseline](#sign-in-baseline)).

| Control | Implementation |
|---|---|
| First sign-in | The first start creates `admin` with a random 24-character password, written to `$CONSOLE_DATA_DIR/initial-admin-password` (mode 0600); up to 0.9.4 it was also printed once to the log, and from 0.10.0 the start-up banner names only the file (SEC-007), since the log goes on to log stores that keep it long after it is changed. An installer can supply one with `CONSOLE_ADMIN_PASSWORD` or `CONSOLE_ADMIN_PASSWORD_FILE`; `admin`, empty, and passwords failing the policy are refused at startup. The first sign-in must set a new password, and the file is then deleted. From 0.10.0 a generated password is one-time: refused if not changed within 7 days |
| Notice and consent | With `ENS_CONSENT_BANNER_ENABLED=true` (from 0.5.0) every sign-in method refuses until the browser has acknowledged the notice (`POST /api/v1/auth/consent`) in the last 15 minutes; the server enforces it, not the page. See [Sign-in baseline](#sign-in-baseline) |
| Forced password change | An account with a one-time password can call nothing but `POST /api/v1/auth/password` (and `GET /api/v1/auth/me` and sign-out) until it sets a new one; 0.5.0's message of the day and previous sign-in (`/api/v1/auth/message-of-the-day`, `/api/v1/auth/session`) answered it too, 0.5.1's do not. Every other call answers 403 `password_change_required`. From 0.5.0 an account whose password is older than `ENS_PASSWORD_MAX_AGE_DAYS` is held to the same (`user.password_expired` in the trail). From 0.5.5 a one-time password an administrator issues (a new account, a reset on **Users** or on the host) is good for 7 days: past that, a sign-in with it is refused with 403, saying so, once the password has been checked, and an administrator issues a new one. The first admin's initial password had no such end up to 0.9.4; from 0.10.0 a generated one has (a supplied one still has none) |
| Password policy | By default at least 12 characters; not the username and not `admin` (case-insensitive); not the current password. From 0.5.0 `ENS_PASSWORD_MIN_LENGTH`, the minimum of each character class, `ENS_PASSWORD_HISTORY`, `ENS_PASSWORD_MAX_AGE_DAYS` and `ENS_PASSWORD_REJECT_USERNAME` add to it. There is no minimum password lifetime |
| Password hashing | Argon2id (the `argon2` crate's defaults), or PBKDF2-HMAC-SHA512 with 210 000 iterations and a 16-byte salt in FIPS mode, stored as PHC strings. Salts and generated passwords come from aws-lc-rs. In FIPS mode Argon2id hashes are not accepted, so those accounts need a reset |
| Password checks at once | From 0.10.0 at most four password hashes or verifications run at once (an Argon2id call holds about 19 MiB for its whole run); a check that gets no turn within 2 seconds is refused as busy (503), before the account is looked at, so the lockout does not count it. A turn is held until the work ends, even when its request was dropped. 100 sign-ins at once stayed within 26 MiB of the console's memory before them, in the audit's measurement (ASY-001) |
| Connections and slow clients | From 0.10.0 the console serves at most `CONSOLE_MAX_CONNECTIONS` (512) connections, and closes one whose headers, or the next part of whose body, do not arrive within `CONSOLE_CLIENT_TIMEOUT_SECONDS` (30); the packaged unit's `LimitNOFILE=8192` leaves room above that (SEC-004). While every slot is held by clients that do not finish their requests, a new connection can wait up to the timeout: limit connections per address in the proxy in front |
| Per-address throttle | 20 sign-in attempts per client address in 5 minutes, then 429 `too_many_requests`, audited as `auth.login` denied (`rate limited`). From 0.5.1 an IPv6 client counts by its /64, and changing the current password (`POST /api/v1/auth/password`) is held to the same limit. From 0.5.5 the OpenID Connect callback and the SAML assertion consumer service are held to it too, refusals past the limit are recorded once a minute per address, and a user name longer than 256 characters is refused, so callers without an account cannot fill the audit trail. The counters are in memory, bounded in size, and reset when the console restarts. From 0.10.0, once the table is full, a new address shares an entry with the others of its network (an IPv4 /24, an IPv6 /48) rather than one with every client (SEC-003). Not a setting |
| Account lockout | By default 5 failed password sign-ins lock a local account for 15 minutes, audited with `"locked": true` (an `alert` in the trail); a successful sign-in resets the count. From 0.5.0 `ENS_LOCKOUT_ATTEMPTS`, `ENS_LOCKOUT_WINDOW` and `ENS_LOCKOUT_DURATION` set them (`0` duration: until an administrator unlocks the account on **Users**, or resets its password). From 0.5.1 a wrong current password on the password change counts toward the lock too, and an account's password checks take turns, each taking one of its attempts before the password is checked: attempts made at the same time, through several consoles too, check no more passwords than the lockout allows, and a right password no longer lifts a lock set meanwhile |
| Uniform refusals | Every failed sign-in gets the same 401 `sign_in_failed`, whether the account is unknown, disabled, locked, has no local password, or is outside break-glass. An unknown account spends as long as a real password check. The audit trail records the real reason |
| Account recovery | `syncd-console admin reset-password [--user NAME]` on the host issues a one-time password. It needs the console's database settings (`console.env`). It refuses an account that signs in with single sign-on, as the **Users** page does, since a password would let it sign in without the identity provider (and its MFA). `--allow-single-sign-on` gives it one anyway, for recovery while the provider is down; the audit entry (`user.password_reset`) then records `"single_sign_on": true`. From 0.5.5 a reset, here or on **Users**, also signs the account out and revokes the API tokens it created (the **Users** reset lists them in its audit entry, `tokens_revoked`), and the one-time password lasts 7 days |
| Single sign-on | OpenID Connect authorization code flow with PKCE, state and nonce; ID token signature (asymmetric algorithms only), issuer, audience and expiry checked. From 0.5.0, SAML 2.0 (the Web Browser SSO profile; signed responses only, with defences against signature wrapping, comment injection, DTDs and replay; tested against Keycloak only). Accounts are bound to the provider's subject or `NameID`, never taken over by username (from 0.10.0 in any letter case). Role assignments come from a claim or attribute at every sign-in. From 0.10.0 (SEC-001) an OpenID Connect account is named only by `CONSOLE_OIDC_USERNAME_CLAIM`, or by an `email` the token marks verified (`email_verified`), with no fallback to `sub`; a token without the claim is refused; and a sign-in, by any method, whose name differs from the account's is refused until an administrator removes the account, since the name decides whose governance records and directory password the account reaches. See [Single sign-on](single-sign-on.md) |
| Certificate sign-in | From 0.5.0, an X.509 client certificate (a CAC or PIV card) on the console's own HTTPS or through a trusted proxy's header: path validation to `ENS_X509_CA_FILE`, then OCSP and the CRL in the configured order, **failing closed** when the status cannot be learned. Tested with test PKIs only, never a real card or the DoD PKI. See [Single sign-on](single-sign-on.md#certificate-sign-in-cacpiv) |
| Break-glass | With OpenID Connect, SAML or certificate sign-in configured, an admin can limit local sign-in to accounts marked break-glass (**Users** → Local sign-in). At least one enabled break-glass console administrator with a password must remain; switching signs out the local accounts that can no longer sign in, and from 0.5.1 so does unmarking one account while the limit is on |
| Previous sign-in | From 0.5.0 the dashboard tells each account its sign-in before the current one (when, how, from which address) and how many password sign-in attempts on it were refused since (a wrong password, or the account locked or disabled), as a warning. **Users** lists each account's last sign-in. Every sign-in method records it; an account's newest session at the upgrade to 0.5.0 stands for its last sign-in until the next |
| Disabling an account | Takes effect at the account's next request: its sessions are refused, single sign-on and certificate sign-in cannot sign it in, and its API tokens stop working (within a minute) |

### Sign-in baseline

From 0.5.0 the console has the ENS family's sign-in baseline, under the family's `ENS_*` names.
Each is read at startup from `console.env`; unset, the console behaves as 0.4.1 did. **Users** →
Local sign-in shows the policy in effect, read-only.

| Setting | Default | Meaning |
|---|---|---|
| `ENS_CONSENT_BANNER_ENABLED` | `false` | A notice that must be acknowledged before any sign-in. `ENS_CONSENT_BANNER_TEXT` or `_TEXT_FILE` replace the standard DoD notice. The acknowledgement is audited as `auth.consent`, and the sign-in it leads to carries the same `consent` id and the session's id. Scripts that sign in with a password call `POST /api/v1/auth/consent` first; API tokens are not affected |
| `ENS_SESSION_MAX_PER_USER` | `0` (no limit) | Sessions one account may hold; one more ends its oldest (`auth.session.ended`). From 0.5.1 sign-ins of one account at the same moment leave it its newest sessions, never ending each other's |
| `ENS_SESSION_ADMIN_IDLE_TIMEOUT` | unset | A shorter idle limit for console administrators (`admin` on everything) |
| `ENS_LOCKOUT_ATTEMPTS`, `_WINDOW`, `_DURATION` | `5`, `0`, `15` | Failed local sign-ins before a lock, the window they must fall in (`0`: until a sign-in succeeds), and the lock's length (`0`: until an administrator unlocks) |
| `ENS_PASSWORD_MIN_LENGTH` | `12` | At least 8 |
| `ENS_PASSWORD_MIN_UPPERCASE`, `_MIN_LOWERCASE`, `_MIN_DIGITS`, `_MIN_SPECIAL` | `0` | The fewest characters of each kind |
| `ENS_PASSWORD_HISTORY`, `ENS_PASSWORD_MAX_AGE_DAYS` | `0`, `0` | Recent passwords a new one must differ from; days after which a password must be changed |
| `ENS_PASSWORD_REJECT_USERNAME` | `false` | Refuse a password containing the username |
| `ENS_HSTS_MAX_AGE`, `ENS_HSTS_INCLUDE_SUBDOMAINS` | `31536000`, `false` | `Strict-Transport-Security` on the console's own HTTPS (see [CSRF and browser security headers](#csrf-and-browser-security-headers)) |

The lockout and password rules apply to local accounts only: accounts that sign in through an
identity provider or a certificate have no console password. The values a STIG review usually
asks for are in [FIPS 140-3 and DISA STIG](fips-and-stig.md#disa-stig-settings). Most of the
`ENS_*` names were chosen in syncd 0.5.0 and have not yet been compared with the other ENS
products' settings.

### Configuration approval (four eyes)

An admin can require it (**Users** → Configuration approval). A version is then published only
after a designer or admin other than its author approves it. The database enforces it: a
constraint refuses an approval by the author, and a trigger refuses any change to an approval
once given.

From 0.10.0 the rule compares people, not accounts (SEC-005): an account is a person of its own,
named by its username, until an administrator links it to a person (the directory login) on
**Users**; accounts linked to the same login, or an account linked to another account's
username, are one person to configuration versions, custom function modules, role versions,
correlation proposals and request overrides. Nothing changes until accounts are linked.

From 0.5.1 the author is the person accountable for the version (`accountable` in the versions
list), not only the name it was saved under: who saved it, the creator of the API token that saved
it, or, for a version from Git sync, the account whose username is the commit author's e-mail
address or the part of it before the `@`. In 0.5.0 a version saved with a token (`api-token:<id>`)
or taken from Git (`git`) could be approved by the person behind it. A commit's author is whatever
the commit says, and a commit whose address matches no account has no one accountable, so protect
the branch (reviews, signed commits) where that matters. Approvals given before the upgrade stand.
WebAssembly modules follow the same rule: a module uploaded with a token is not approved by the
token's creator. Versions published before can be published again without one, so a rollback is
never held up. Approvals and changes of the setting are audited (`config.approve`,
`settings.config_approval`).

Approval applies to every way the console publishes: the **Publish** button, the API with an
API token (`configs:publish` can publish, never approve), a promotion (the version then waits
on each target engine) and Git sync's `publish` mode (the version waits for approval).
Approval is the console's gate, so it holds only if configurations reach the engine through the
console alone. From 0.5.0 the engine enforces that: in strict access mode only the console's
certificate may apply a configuration, and with [signed configurations](#signed-configurations)
the engine applies only what the console signed. On an engine still in compatible mode (an
install upgraded from 0.4.1 that has not opted in), `syncd apply-config`, or any holder of a
client certificate, can still apply a configuration directly; the console then reports it
(`config.unpublished-running`). The second pair of eyes must be a designer or admin whose role
reaches the version's engine.

## API tokens

From 0.4.0, scripts, pipelines and SIEM collectors call the console's API with a bearer token
(`Authorization: Bearer sdt_…`) instead of a session. Administrators create and revoke them on
**Integrations**; auditors see the list. The scopes, settings and endpoints are in the
[API reference](api-reference.md#api-tokens).

| Control | Implementation |
|---|---|
| The token | `sdt_` and 32 random bytes (base64url), from aws-lc-rs. Shown once, when it is created. The database keeps its SHA-256 and a four-character prefix; the token is never written to a log, the audit trail or a session |
| Scopes | `engines:read`, `configs:read`, `configs:write`, `configs:publish`, `runs:run`, `audit:read`, `environments:read` (from 0.4.1), from 0.7.0 `governance:read` (also the SCIM interface), `governance:write`, `governance:delegate` (the Directory Services Portal) and `governance:request` (a service-desk tool), and `admin`. Each needs a role of the creator, to be granted and at every use |
| Limits | From 0.5.0 a token can be limited to an environment or to named engines. The creator must be an administrator of all the token reaches (everything, for a token without a limit). A limited token does nothing on the console as a whole (no audit pull or export, no Git sync), and an engine outside its limit answers `404` |
| Never more than its creator, now | Each use reads the creator's account and role assignments (a good answer is reused for at most a minute and dropped when the account changes; a refusal never is): a creator that is gone or disabled refuses the token, a demoted creator's token loses what the new roles cannot do, and one whose creator was moved to another environment reaches nothing |
| Endpoints that stay with people | Accounts, settings, tokens, webhooks, changes to environments, approvals (of versions and of WebAssembly modules), simulations, previews, connector checks, the object explorer and lineage, from 0.11.0 comparisons of join rules, key profiles, parity comparisons, drafts of an assessment, the approval of a registry's proposals and the explanation of an entity, from 0.12.0 the assistant, scheduled reports, the license, the support bundle and every sign-in take a session only: a token gets `403 insufficient_scope` |
| Lifetime | At most `CONSOLE_API_MAX_TOKEN_LIFETIME` (`365d`): the expiry of a token created without one, the most that may be asked for, and the age at which any token stops working |
| Creators who sign in through single sign-on | From 0.5.1 a token whose creator signs in through single sign-on stops working (`401`) once the creator has not signed in for `CONSOLE_API_SSO_CREATOR_MAX_IDLE` (`35d` by default, the inactivity after which NIST SP 800-53 AC-2(3) disables an account; counted from the token's creation at the earliest; `0` turns it off), and works again after their next sign-in. The identity provider decides who may use the console, and the console hears it only at a sign-in: someone it removed never signs in again. Disabling the account still stops its tokens at once |
| Rate limit | `CONSOLE_API_REQUESTS_PER_MINUTE` (300) per token, per console process; then `429` with `Retry-After` |
| No session, no cookie | A bearer request never reads or sets the session cookie, so tokens are not exposed to cross-site request forgery |
| Turning tokens off | `CONSOLE_API_TOKENS_ENABLED=false` refuses every token without deleting any |
| Audit | `api.token-created`, `api.token-revoked`, `api.token-refused` (at most once a minute per token or client address), `api.request` for every request that changes something, `api.token-used` once an hour per token for reads. The actor is `api-token:<id>`, of type `service` |

Treat a token like a password: keep it in a secret store or a file readable by the job that uses
it (`syncd config promote --token-file`), give each system its own with the narrowest scopes and
an expiry, and revoke it when the system goes. A token's creator is an account: disabling the
account disables its tokens, from 0.5.5 a reset of its password revokes them (so a recovery reset
of an account that creates tokens for other systems means new tokens for them), and a creator who
signs in through single sign-on must keep signing in for them to work. What a token saves is the creator's for
[configuration approval](#configuration-approval-four-eyes): they cannot approve it.

## Sessions

- A session is a random 32-byte token in the cookie `syncd_session`: `HttpOnly`,
  `SameSite=Strict`, `Path=/`, and `Secure` except in development mode (`SYNC_DEV_MODE`). The
  database keeps only the token's SHA-256, so reading the `sessions` table hands out no live
  session. The audit trail names a session by a further hash of that, so one session's events can
  be grouped without naming it.
- A session ends after `CONSOLE_SESSION_IDLE_MINUTES` without activity (default 30) or
  `CONSOLE_SESSION_MAX_HOURS` after sign-in (default 12). Activity extends the idle window. From
  0.5.1 what the web UI asks on its own (status polls, lists that refresh themselves, its status
  stream) is marked as background (`X-Syncd-Background: 1`, or `?background=1` on the status
  stream, which cannot set headers): it is answered, but is no activity, so a tab left open no
  longer keeps its session alive.
- Signing out deletes the session; from 0.5.1 the UI says so when the console did not confirm a
  sign-out, rather than show the sign-in page over a session that still works, and clears what it
  had fetched, so the next account to sign in on the tab does not see the previous one's pages.
  Changing a password signs out the account's other sessions.
- Live status streams re-check their session every 30 seconds and end when it is over.
- From 0.5.0 `ENS_SESSION_MAX_PER_USER` limits the sessions one account may hold (a sign-in
  beyond it ends the oldest), and `ENS_SESSION_ADMIN_IDLE_TIMEOUT` gives console
  administrators a shorter idle limit, in the UI and on the live status stream alike. Both are
  off by default. There is no warning before a session ends.
- A change at an identity provider (or to what a certificate maps to) reaches an account at its
  next sign-in, when its role assignments are set again; disabling the account in the console
  cuts it off at once.
- Browsers keep `Secure` cookies only over HTTPS or on localhost. The console warns at startup
  when it listens beyond loopback over plain HTTP, with no certificate of its own
  (`CONSOLE_TLS_CERT`) and no `https://` `CONSOLE_PUBLIC_URL`, and the sign-in page says so
  when the browser drops the cookie.

## CSRF and browser security headers

- **No CSRF token.** The first defence is the session cookie's `SameSite=Strict`: browsers do
  not send it on requests that another site starts. Calls that take a body accept JSON only
  (`Content-Type: application/json`), which a cross-site form cannot send without a CORS
  preflight, and the console sends no CORS headers.
- **The request's origin** (from 0.5.1). A request that would change something (`POST`, `PUT`,
  `PATCH`, `DELETE`) and carries the session cookie is refused with `403` when the
  browser says it comes from elsewhere: its `Sec-Fetch-Site` header is anything but
  `same-origin` or `none`, or, when the browser sends no `Sec-Fetch-Site`, its `Origin` is not
  the console's own (the `Host` the request was sent to, an `X-Forwarded-Host`, or the host of
  `CONSOLE_PUBLIC_URL`; an `Origin` of `null` is refused). This holds where `SameSite` does not:
  a sibling site under the same registrable domain, an older browser. A request with neither
  header is not from a browser's page and passes, as do requests without the session cookie
  (sign-in, scripts) and requests with an API token, which carry no cookie and so are not
  exposed. Current browsers send `Sec-Fetch-Site`; for one that does not, behind a proxy that
  rewrites `Host`, keep `X-Forwarded-Host` or set `CONSOLE_PUBLIC_URL`, or its changes are
  refused.
- **Headers** on every response:

| Header | Value |
|---|---|
| `Content-Security-Policy` | `default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'` (inline styles are allowed because the Monaco editor sets them at run time; scripts only from the console) |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `no-referrer` |
| `Cache-Control` | `no-store`, except the UI's hashed assets (cached for good) and its other files (`no-cache`) |

- **HSTS.** From 0.5.0 the console sends `Strict-Transport-Security` on its own HTTPS
  (`CONSOLE_TLS_CERT`), never over plain HTTP: `max-age` from `ENS_HSTS_MAX_AGE` (a year by
  default; `0` sends none), with `includeSubDomains` when `ENS_HSTS_INCLUDE_SUBDOMAINS=true`.
  Behind a TLS proxy the proxy sends it: the shipped nginx configuration now has the line
  (`max-age=31536000`); an ingress controller needs it configured.
- **SAML's cookie.** The cookie that ties a SAML sign-in to the browser that started it is
  `Secure; SameSite=None`, because the provider's answer is a cross-site POST; the request it
  answers is kept for 10 minutes and used once.
- Exports (reports, lineage, the audit trail, the support bundle) are always downloads
  (`Content-Disposition: attachment`). A CSV export guards against formula injection: a cell
  starting with `=`, `+`, `-`, `@`, a tab or a carriage return gets a leading apostrophe.
- Error responses carry a code and a message only. Internal errors answer `internal error`; the
  details go to the console's log.

## Authorization

From 0.5.0 an account holds **role assignments**: each a role and what it applies to. Before
0.5.0 every account had one role on everything; an upgrade gives each account its former role
on everything. Assignments are checked on every API call, before the handler runs and before
the body is read; every operation of the API is declared once with its rule, so none can exist
without one. An API token is checked against its scopes, its limit and its creator's
assignments.

From 0.7.0 two roles are about people rather than engines, and are held on everything only:
`governance_admin` (governance: the catalog, assignments, campaigns, policies, roles, lifecycle
rules, password reset links) and `participant` (their own access, requests, approvals and review
tasks under `/my`, and nothing else; it sees no engine). Auditors read governance. Governance
changes need the Governance pack in the license (`409`, naming the pack, otherwise; nothing is
locked during the evaluation or the grace period), reads never.

A `governance_admin` may instead be held on a **governance scope**
(`governance_admin@governance:<scope>`), a population chosen by a CEL filter over people and a
list of systems. Every governance route then filters by the caller's scopes in the database:
a person, an account, an entitlement, a system or a request outside them answers `404`, as for
one that does not exist, and what has no scope of its own answers `403`: campaigns (reading them
included), changes to roles, policies, workflows and lifecycle rules, governance reports and the
risk settings. Workgroups, scopes and the identity source are changed only at scope `all`, and
from 0.8.0 so are the portals whose reports of group changes are taken for whoever they name.
From 0.8.0 a scope is its people and its systems together: what is about a person and a system
needs both in one and the same scope, so two scopes do not combine into one scope's people in
the other's systems, and a person named by login outside the scope is answered as a login
nobody has.

0.10.0 fixes what a follow-up review of the scope filters found (SEC-008 to SEC-013; the review
found no way for a scoped administrator to read or change a person's access outside the scope
directly):

- **Workgroup owners** (SEC-008, medium): a scoped administrator could make any workgroup the
  owner of a system or entitlement in their scope, and its members, who could be anyone, then
  approved and fulfilled access there. Only an administrator on everything names a workgroup
  owner now (`403` otherwise); naming a person was already held to the scope.
- **Logins outside the scope** (SEC-009): a requester named by login (`on_behalf_of`) outside the
  scope is answered as a login nobody has, also when the beneficiary is named by id; before,
  the different answer showed whether the login existed.
- **Remediation** (SEC-010): the entitlements named in a remediation are checked against the
  scope before a refusal names any of them; before, an out-of-scope entitlement's name came back
  in the `403`.
- **Separation of duties** (SEC-011, accepted): the preventive check counts what a person holds
  in every system, so its `409` ("it would violate the policy ...") can tell a scoped
  administrator that one of their people holds, or is being given, the other side of a policy
  in a system outside the scope. Narrowing it to the scope would let a conflict through; the
  governance threat model records it (AC9).
- **Audit** (SEC-012, SEC-013): a system's settings change is recorded as
  `governance.system.updated`, not `governance.system.created`, and a manual inventory run
  records `governance.inventory.requested` with who asked, before the run, whose own events stay
  the system actor's.

Four eyes in governance: a role version is approved by someone other than the person who
proposed it (and, from 0.8.0, other than a reviewer whose decision narrowed it); the requester,
the beneficiary and, from 0.8.0, the administrator who submitted a request on someone's behalf
are never chosen to approve it, and are refused (`403`) whenever they decide, claim or hand on
its approval, also after a hand-over was given back; forwarding never gives a delegate a task
about their own access; nobody decides a certification item about their own access, whatever
task holds it; and the person in violation of a policy does not approve their own exception. An administrator's
override of an approval is allowed and audited (`governance.request.overridden`). See
[Governance](governance.md#delegated-administration).

The governance layer has its own threat model (`docs/security/governance-threat-model.md`
in the source repository). Its status at 0.7.0: **a draft for sign-off, not signed off**, and
**no penetration test of governance has been done**. It covers the trust boundaries (the console
to the engines' `ApplyGrants`, the ingest endpoints, the participant role, delegated tokens,
outbound products) and the abuse cases with the code that controls each: self-approval, a
hostile inventory causing mass revocation (an inventory that would mark more than
`max_gone_percent` of a system's accounts gone is suspect and changes nothing), replayed
webhooks and a compromised service-desk token. 0.8.0 adds to it: a captured portal or RSA
delivery sent again under a new event id is taken as a repeat; a stored credential of a ticket
system or a connected product is never sent to a changed address; changing an identity source
marks nobody gone; a console administrator's forced removal of an engine is audited before it
erases governance's records for it; and a person terminated in an emergency has their console
sessions ended and is refused on their own pages, while their sign-in and API tokens are
revoked where the account lives (at the identity provider or directory, or on **Users** and
**Integrations** for an account kept in the console).

**0.12.0 corrects more in governance.** Up to 0.11.0:

- somebody who submitted an access request for another person, from an account linked to a person
  with another login, could approve it or override a policy for it. The console now looks at the
  person, not at the account's name. A request submitted with an API token still counts as the
  token's: whoever created the token is not kept from approving it;
- in the web pages, a reason typed to override a policy for one person or entitlement was sent for
  the next one chosen as well, which then got the access with nobody shown that a policy forbids
  it. Look through the audit events `governance.policy.overridden` for access given this way;
- two administrators who saved the same policy, lifecycle rule, workgroup, governance scope or
  environment undid each other's change without a word. The second is now told (`409`);
- renaming a secret of an environment saved it empty: type such a secret again.

| Role | Can |
|---|---|
| `viewer` | Read engines, status, held changes, dead letters, data quality, configuration versions, diffs and the environments' names, the object explorer and lineage exports, the reconciliation report export, rule previews and the function catalogue |
| `auditor` | What a viewer can, plus the audit trail (its verification, export and outputs), the lists of API tokens, webhooks and their deliveries, scheduled reports, and the environments' values (secret values never) |
| `operator` | What a viewer can, plus runs (reconcile, full sync), approvals of held deletions and changes, group reviews, drift checks, unmanaged-entry checks and adopting an entry, dead-letter retry and discard, joining, unjoining and accepting correlation suggestions, and scheduled reports of their own |
| `designer` | What a viewer can, plus validating, saving, importing, simulating, previewing, approving, publishing and promoting configuration versions, uploading and approving WebAssembly modules (never one's own), connector checks, and **Sync now** for Git |
| `admin` | Everything, including accounts, sign-in settings, configuration approval, banners, registering and removing engines, environments and their values, API tokens, webhooks, the license, everyone's scheduled reports and the support bundle. From 0.7.0 only an admin, with a session, publishes a version that changes a `passwords` block (`manage_passwords`) or manages the capture agents in the console |
| `governance_admin` | From 0.7.0: governance (`govern`), reading it, and sending password reset links (`reset_passwords`); no engine and no configuration |
| `participant` | From 0.7.0: their own page (`/my`): their access, requests, approvals and review tasks |

| Scope | Written | Covers |
|---|---|---|
| everything | `operator` or `operator@*` | Every engine and environment, and the console itself |
| an environment | `operator@prod` | The engines running in it, and its values |
| engines | `designer@engine:hr-1` (several: `designer@engine:hr-1,hr-2` in a role map) | Those engines, wherever they run; not their environment's values |
| an identity registry (from 0.11.0, `operator` only) | `operator@registry:people` | Decisions on the people of the registry with that authority, through whichever engine; no engine, and nothing else on it. An operator or administrator of an engine or an environment does not decide on a registry; one of everything does. See [Master user record](master-user-record.md#stewards) |

- **An engine outside every assignment does not exist** for the caller: `404`, as for an id
  never used, and it is in no list. What the caller's roles could not do on any engine is `403`.
- **Global only, on purpose:** accounts, settings, webhooks, Git sync, registering, moving and
  removing engines, the license, and the audit trail as a whole (its verification, export and
  pull API, because a chain cannot be verified in part). A **console administrator** is an
  account with `admin` on everything; only those manage accounts and settings and count for the
  last-admin and break-glass rules. Views are not a scope: the smallest scope is an engine.
- **Auditors of an environment or an engine** see on the Audit log page the entries recorded
  about it, from 0.5.0 on. Sign-ins, account changes, background tasks' events and everything
  recorded before 0.5.0 carry no engine and show to auditors of everything only.
- **Assignments come from the identity provider** for accounts that sign in through one, or a
  certificate: role maps take scopes (`syncd-prod-ops=operator@prod`), and from 0.5.0 **every
  entry that matches adds its role** (in 0.4.1 the first match won; review maps that relied on
  their order). See [Single sign-on](single-sign-on.md#roles).
- **Each decision is recorded** with the assignment it was made under (`details.assignment`,
  inside the hashed event), and sign-in records carry the account's `roles`.

Before 0.4.1 every role, and any token with `configs:read`, could read the environments' plain
values through the API (#145). From 0.4.1 they need the admin or auditor role, as the console's
pages showed them, or a token with `environments:read`; every role still reads the names
(`GET /api/v1/environment-names`). A configuration rendered for display (the editor's check,
the Compare tab) still shows the plain values it uses, never the secret ones.

**What an engine runs** holds its environment's secret values in clear, since it was sent the
rendered text. **0.5.0 showed them to every reader** of the running configuration (`GET
/api/v1/engines/{id}/configs/running`, the editor of an engine with no versions), and Compare
against it masked only the values of the environment the comparison was rendered for. From 0.5.1
the console masks them as `<secret name>` there and in Compare, whatever the comparison is rendered
for, and an import of what the engine runs (**Import running**, the host sections of a file import)
puts them back as placeholders (`{{ env.name }}`), so no version holds them. The values looked for
are the engine's environment's secret values now and the last five of each sent with its publishes
(kept sealed with the master key), so a value changed since the last publish is masked too. A
running configuration that holds a secret value but does not parse is not imported. On a console
that ran 0.5.0, consider every secret environment value known to whoever could read
configurations there.

From 0.5.5 the engine does the same for callers of its own control API below the `configure`
tier: they get the running configuration without the values its environment marks secret, and
their simulations run without those values, reading rule packages only inside the configuration's
directory (see [Access tiers](#access-tiers)). Before, a `read` certificate (a monitoring system's,
say) got the rendered text whole.

### What a designer can reach

A designer may try a configuration before anyone publishes it: a connector check, schema
discovery, a preview, a simulation, a first-load dry run, from 0.11.0 a comparison of join rules,
a replay with another version, or a draft of an assessment. The engine does this with its own
account, files and credentials. What such a configuration reaches was narrowed in two releases;
the same limits hold for a certificate with the `operate` tier.

| | Up to | From | Now |
|---|---|---|---|
| **Credentials** | 0.10.2: a candidate had to name secrets that the running configuration uses, but could change where a connection sent them | 0.11.0 | A secret goes only where the running connector sends it, `hash_keys` are the running configuration's, and errors do not quote secret values |
| **Secret values of `--env` (`SYNCD_ENVIRONMENT`)** | 0.11.0: a connector check looked at the connection, not at the path, query or filter of its objects, so such a value could go to another server | 0.12.0 | Both are looked at; the rest is refused (`403`) |
| **Files on the engine's host** | 0.11.0: any file that the engine's account can read, its passwords and keys included, with nothing saved or approved | 0.12.0 | The files the running configuration reads, others in the same directories, and what is below `api.probe_paths`. Refused always, listed or not: the engine's data directory, the directory of its configuration, and the password and key files the running configuration names |
| **Secret values of the console's environments** | 0.11.0: a dry run was given all of them, could show them, and could have them sent to another server | 0.12.0 | A value is used only where the engine uses it already: for a connector with the same server and security settings, and in the `engine`, `api`, `passwords` and `hash_keys` sections. Elsewhere it reads `<secret name>`, and what would have to connect without it answers `403` |

`api.probe_paths` lists directories that designers may browse. It is empty by default and belongs
to the `api` section of the engine's own file, which a published configuration cannot change. Keep
it to directories of data files ([Configuration](configuration.md#probe-paths)).

**Limits that remain:**

- **A publish gives the engine every value and every file its account can read.** Have somebody
  else approve versions, and look at what their rules do with secret values.
- An environment file or another file of secrets kept outside the configuration's directory is not
  recognised: do not keep it beside data files, and do not list its directory.
- An engine with `api.assessment_drafts: true` still reads any other data file that a draft or a
  check names, but nothing below `/etc` or `/run` that its own configuration does not read
  ([Read-only assessment](assessment.md)).
- An error that an assessment or a replay reports later is not masked, and neither says when a
  secret value was left out of a rule.
- The audit log shows who ran a dry run, not whether it showed a value, and it does not name every
  file that was read.

`syncd test-connection` and `syncd discover`, run by an administrator on the engine's host, have
none of these limits.

Revealing sensitive values is separate: see [Sensitive attributes](#sensitive-attributes-and-reveal).
The per-route roles and token scopes are in the [API reference](api-reference.md#console-rest-api).

## HTTPS for the console

The console serves plain HTTP unless it is given a certificate. For access from other
machines it needs HTTPS, for its `Secure` session cookie: its own, or a TLS proxy in front of
it.

### The console's own HTTPS

With `CONSOLE_TLS_CERT` and `CONSOLE_TLS_KEY`, the console serves HTTPS itself on
`CONSOLE_LISTEN`. Each needs the other.

| Aspect | Behaviour |
|---|---|
| Files | `CONSOLE_TLS_CERT`: a PEM certificate followed by its chain. `CONSOLE_TLS_KEY`: its private key, PEM. Readable by `syncd-console` (on a packaged install, `root:syncd-console`, key mode 0640) |
| Protocols | TLS 1.2 and 1.3 (rustls's safe defaults), on the process crypto provider, so FIPS mode applies. HTTP/1.1 only (ALPN `http/1.1`); no HTTP/2 |
| Client certificates | None requested, unless certificate sign-in is on in direct mode (`ENS_X509_ENABLED=true`, `ENS_X509_MODE=direct`): the console then asks each browser for a certificate, optionally, and judges it only at the sign-in endpoint (path, revocation, the account), so a browser without one still connects |
| Handshakes | 10 seconds each, in a task of its own, so a client that stalls holds up no other connection |
| Startup | A certificate or key that does not load, or a key that does not match, stops the console |
| Renewal | The files are checked every minute and loaded again when either changes, without a restart (certbot's deploy hook, cert-manager). A renewal that does not load (half-written, say) is logged as a warning and the previous certificate kept, until the next check |
| Port | The packaged console does not run as root, so it cannot listen on 443. Use a port such as 8443, or nginx for 443 |
| HSTS | From 0.5.0, sent (`ENS_HSTS_MAX_AGE`, a year by default; see above) |

Set `CONSOLE_PUBLIC_URL` to the `https://` address for single sign-on. See
[Installation](install.md).

### Behind a reverse proxy

Put nginx with TLS in front of the console for port 443, a certificate shared with other
sites, or HTTP/2. The release ships `share/nginx/syncd.conf`, which redirects HTTP to HTTPS,
allows TLS 1.2 and 1.3, sends HSTS (from 0.5.0), sets `X-Forwarded-For` to the connection's
address (replacing whatever the client sent), and passes server-sent events through
unbuffered. For certificate sign-in through it, uncomment its three certificate lines (they
ask for a certificate, leave the verdict to the console, and always set the
`X-SSL-Client-Cert` header so that one a client sends never arrives) and set
`ENS_X509_MODE=proxy` with `ENS_X509_TRUSTED_PROXIES`. On Kubernetes, the Helm chart's ingress
does the same job. See [Installation](install.md).

`CONSOLE_TRUSTED_PROXIES` lists the proxies (addresses or CIDR ranges) whose `X-Forwarded-For`
names the client. The console reads the header from the right, past trusted proxies, to the first
address that is not one. A connection from anywhere else is taken at its own address, whatever
header it sends. The client address goes to the audit log and to the per-address sign-in limit;
without the setting, every request seems to come from the proxy and all users share one sign-in
budget. List only proxies you run.

Keep `CONSOLE_LISTEN` on `127.0.0.1` when nginx runs on the same host.

## Secrets

### Engine secrets

Source and target passwords, SCIM, Entra ID and REST credentials, bridge and Debezium tokens,
the HA lease's database URL and S3 keys are read from where their reference points at the
moment they are needed; they never appear in the configuration, in `GetConfig`, in
configuration exports, in `syncd config diff`, or in a support bundle. A configuration moved
between consoles lists the variables and files the new host must provide.

From 0.5.0 a reference can also name a secret store, which the engine asks itself, over HTTPS
on the process's TLS provider (the FIPS module in a FIPS build) and without a vendor SDK:

| Reference | Store | How the engine signs in (settings in `engine.env`) |
|---|---|---|
| `{ vault: { path, key } }` | HashiCorp Vault, KV 1 or 2, with namespaces | `VAULT_ADDR`, `VAULT_CACERT`, and a token file (`SYNCD_VAULT_TOKEN_FILE`), AppRole (`SYNCD_VAULT_ROLE_ID`, `SYNCD_VAULT_SECRET_ID_FILE`) or Kubernetes auth (`SYNCD_VAULT_KUBERNETES_ROLE`) |
| `{ aws_secret: { id, key } }` | AWS Secrets Manager | The usual `AWS_*` variables, a web identity token (IRSA), the shared credentials file, or the EC2 instance's role. **EKS Pod Identity does not work**, though this page said so until 0.12.0: with only that association the engine goes on to the role of the node. Use IRSA |
| `{ azure_keyvault: { vault, name } }` | Azure Key Vault | A federated token (AKS workload identity) or the VM's managed identity |

- A value read is reused for the reference's `cache_secs` (300 by default) and dropped when a
  connection made with it fails, so a rotated credential is picked up without a restart. Open
  database connections keep their credential until the database closes them; SCIM's bearer
  token and basic password are not read again on a `401`.
- From 0.5.5 a store that cannot be read once a value's `cache_secs` have passed leaves the last
  value read in use, with a warning, rather than failing a reload or a reconnect. A value dropped
  because a connection made with it failed is read for real, and the store's error shows.
- From 0.9.4 a read that fails while a store is out is not tried again for 30 seconds, and
  concurrent reads of one key share one request; before, every read waited out the network
  timeout. From 0.10.0 secrets are fetched off the runtime's workers, so a slow store holds up no
  other work.
- An engine that cannot read a reference at start does not start. Values are never logged.
- **Tested against doubles of Vault, AWS and Azure only**, never against the services
  themselves. Google Secret Manager is not built; Vault's dynamic secrets and certificate auth
  are not supported.

The passphrase of the password keys can be **wrapped by a KMS key**
(`SYNCD_PASSWORD_KEY_PASSPHRASE_KMS`, made with `syncd secrets wrap`): AWS KMS
(`awskms:<key>`), an Azure Key Vault key (`azurekv:https://<vault>/keys/<name>`) or Vault
transit (`vaulttransit:<mount>/<key>`). The KMS is asked at every start; if it cannot be asked,
or does not unwrap the file, the engine does not start: there is no fallback.

### Console secrets and the master key

The console encrypts stored secrets with envelope encryption:

- each secret gets its own random 256-bit data key, and is sealed with AES-256-GCM;
- the data key is wrapped with the master key (AES-256-GCM);
- both carry the secret's location (for example `engine:<name>:client_key`,
  `webhook:<id>:secret`, `environment:<name>:<key>`) as additional data, so a ciphertext copied
  to another row does not open;
- all of it goes through aws-lc-rs, so FIPS mode covers it.

What it seals: each engine's control API client key; each webhook's URL and signing secret;
the values marked secret in the console's environments (see
[Configuration as code](config-as-code.md#environments)); from 0.5.0, the private half of
its [configuration signing key](#signed-configurations); and, from 0.5.1, the secret values sent
to each engine with its publishes (the last five of each key, bound to the engine's id), which the
console looks for to mask what the engine runs (see [Authorization](#authorization)). None is
returned by the API once saved.

The master key is 32 bytes, from `CONSOLE_MASTER_KEY` (base64) or `$CONSOLE_DATA_DIR/master.key`
(`/var/lib/syncd/console/master.key` on a packaged install), which the console creates (mode 0600)
on first start and logs a warning to back it up. On Kubernetes, the Helm chart generates it into
the `syncd-console` Secret and passes it as `CONSOLE_MASTER_KEY`. **Without it, stored secrets
cannot be decrypted.**

**Wrapped by a KMS key** (from 0.5.0, `CONSOLE_MASTER_KEY_KMS`): `master.key` then holds the
master key wrapped by an AWS KMS key, an Azure Key Vault key or a Vault transit key (written as
for the engine's passphrase, above), and the console asks the KMS to unwrap it at every start.
`syncd-console admin wrap-master-key --kms <key>` wraps an existing plain key file in place, with
the console stopped. If the KMS cannot be reached or does not unwrap the file, the console does
not start: it never falls back to another key, and makes no new one. A wrapped file without the
setting, the setting with a plain file, and `CONSOLE_MASTER_KEY` beside the setting are refused.
Back up the wrapped file and the access to the KMS key; a copy of the plain key kept offline is
the way back if the KMS key is lost. Tested against a double of AWS KMS only, and the Helm chart
has no values for it.

At every start the console checks the key against **one sealed secret of each kind** the
database holds (from 0.5.0): an engine's client key, a webhook's URL, a webhook's signing
secret, a secret environment value, the configuration signing key and, from 0.5.1, the secret
values sent to an engine (the first of each, not every secret of a kind). 0.4.1 stopped at the first one it found, so a database with secrets
sealed under two keys that 0.4.1 started may now refuse to start.

- if `master.key` is missing while the database holds sealed secrets, it does not create a new key
  over them;
- if the key does not open one of them (the wrong file, or the wrong `CONSOLE_MASTER_KEY`), it
  is refused, and the error names each kind it did not open.

Either way the console does not start, and says to restore the key. To start over on purpose, set
`CONSOLE_NEW_MASTER_KEY=true` (`--new-master-key`; Helm `console.newMasterKey`): the console starts
(with a new key if there is none), and the stored secrets are lost. Engines registered with mTLS
must then be registered again: `syncd-console admin register-engine --update` (or `replace: true`
on `POST /api/v1/engines`) seals a new client key over the one that no longer opens, keeps the
engine's id, and is audited as `engine.re-registered`. Without `--update`, the registration is
refused with that reason rather than reported as done. Webhooks need their URL saved again and a
new secret, secret environment values typing again, and the configuration signing key rotating
(`syncd-console admin config-signing-key`), with its new public key given to every engine that
requires signed configurations. The secret values sent to engines are written again at each
engine's next publish; until then the console masks only the environments' current values in what
those engines run.

### Other secret files of the console

None appears in the support bundle. Most are read from their file each time they are used, so
they can be rotated without a restart:

| Setting | For | Read |
|---|---|---|
| `CONSOLE_OIDC_CLIENT_SECRET_FILE` | The single sign-on client secret | Once, at startup: restart the console after rotating it |
| `CONSOLE_PUBLISH_HOOK_SECRET_FILE` | The pre-publish hook's HMAC secret | At each use |
| `CONSOLE_CONFIG_GIT_SSH_KEY_FILE`, `CONSOLE_CONFIG_GIT_TOKEN_FILE` | Git sync's deploy key, or its HTTPS token | At each `git` command |
| `CONSOLE_SMTP_PASSWORD_FILE` | The mail server account's password | At each use |
| `ENS_AUDIT_SPLUNK_TOKEN_FILE` | The Splunk HTTP Event Collector token (or `ENS_AUDIT_SPLUNK_TOKEN`) | When the output connects, and again after a failed send |

### Git sync credentials

With `CONSOLE_CONFIG_GIT_URL` set, the console takes configuration from a Git repository, and with
`CONSOLE_CONFIG_GIT_PUSH_BACK=true` pushes to it. Whoever can push to that branch can propose
configuration, and with `CONSOLE_CONFIG_GIT_AUTO_PUBLISH=publish` publish it through the usual
gates (approval, test cases and golden tests, the ticket pattern, the hook): protect the branch
accordingly. The golden tests come from the same repository, so whoever can push can change
them too, and from 0.5.1 the commit's author is who [approval](#configuration-approval-four-eyes)
takes to be the version's author.

- From 0.5.1 Git sync walks only the branch's first-parent line (`git log --first-parent`): a
  merge is taken in as one version, with the files as the merge left them, not commit by commit.
- From 0.5.1 a commit the console pushed back is never published by Git sync: it is a version of
  the engine it was saved for already, and the other engines the repository is for get it as a
  version to publish by hand, so a draft saved for one engine is never published to another. The
  file is written into Git as a blob, never through the clone's work tree, so a path in the
  repository that is a symbolic link is replaced, not followed.
- Golden tests that cannot be read from Git (a commit no longer in the clone after history was
  rewritten, Git not answering) count as failing from 0.5.1, so the publish is refused, saying
  why; 0.5.0 took them as no tests.

- Plain `http://` is refused at startup. Give either a deploy key (`ssh://`, with
  `CONSOLE_CONFIG_GIT_KNOWN_HOSTS_FILE` so the server's host key is checked) or a token
  (`https://`), not both.
- The credentials never go on a command line or into the clone: the token reaches `git` as an
  `Authorization` header through git's own configuration variables, and the SSH key and known
  hosts through an SSH configuration in a home directory of git's own under the clone
  (`<data dir>/git/home`).
- **Secrets never come from Git.** An environment file in the repository that holds a value
  marked secret, or a plain value for a key the console keeps as a secret, is refused
  (`config.git-refused`, in the trail with the keys, never the values, and as a webhook event).
- Git sync uses the host's (or image's) `git` and `ssh`, not syncd's crypto module: see
  [FIPS 140-3 and DISA STIG](fips-and-stig.md).
- **A changed `CONSOLE_CONFIG_GIT_URL` takes effect from 0.12.0**: the console makes a new clone
  when the setting names another repository, and records it (`config.git-synced` with
  `cloned_anew`). Up to 0.11.0 a console that still had its clone, as on hosts, went on reading,
  publishing from and pushing to the old repository, and sent the token to the old host, while the
  Git card showed the new address. If you changed an `https://` address and the token on such a
  console, replace the token.

## The engine control API

The engine serves its gRPC control API on `api.listen` (default `127.0.0.1:7443`).

| Listener | Allowed |
|---|---|
| Plain text on a loopback address (no `api.tls`) | Read-only by default: status, the status stream, dead letters, held changes, quality failures, the running configuration, the object explorer and lineage without sensitive values, the reconciliation report, the password public key. `api.local_control: true` also allows commands; `api.local_reveal: true` also allows sensitive values. Any local account on the host can connect. In strict mode it stops at `operate` and may not set passwords |
| mTLS (`api.tls`: `cert_file`, `key_file`, `client_ca_file`) | Clients whose certificate chains to `client_ca_file`, each with the tier `api.access` gives it (below). Required for any address that is not loopback; the engine refuses to start otherwise |
| `api.control_socket` (a Unix socket path) | The engine's own user and root only: the socket is created under a temporary name, set to mode 0600, then moved into place. The packaged unit creates `/run/syncd` for it (`RuntimeDirectory`, mode 0750). In compatible mode it may do everything; in strict mode it reads, operates and sets passwords, and applies no configuration. The console can be registered at it (`unix:/run/syncd/control.sock`, without mTLS) only when it runs as a user that may open it; the packaged console runs as `syncd-console`, so it keeps mTLS |

From 0.9.4 the control API's gRPC servers send HTTP/2 keepalives, so a client gone half-open
(a `WatchStatus` stream whose peer vanished) is dropped, and they limit the TLS handshakes in
progress to 256.

### Access tiers

From 0.5.0 every RPC belongs to one of three tiers, each including the one before, checked in
one place before the handler runs (`RPC_TIERS` in `engine/crates/api/src/access.rs`; an RPC
missing from the table is refused to everyone):

| Tier | What it allows |
|---|---|
| `read` | The status, the lists (dead letters, held changes, quarantine, data quality, unjoined records, queued password changes), the running configuration, up to 0.10.2 simulations, the reconciliation report. From 0.5.5 the running configuration comes without its environment's secret values, and simulations run without them, below `configure`. From 0.7.0 also `ListGrantStates` (the grants' states, read back by the console) and `GetPasswordPolicy`. From 0.11.0 also the assessments and their findings, relationships and the preview of ending one, the registry's records and reviews, what replays cover, and the explanation of an entity over an interval |
| `operate` | Runs, approvals, drift and unmanaged-entry checks, adopting an entry, dead-letter actions, joins, group reviews, a person's own password change (the self-service page), revoking a capture agent, backups and HA snapshots, connector checks, schema discovery and previews, and sensitive values (`reveal`). From 0.7.0 also `ListInventory` (the accounts, groups and members of a target, for the entitlement catalog). From 0.11.0 also **simulations** (`SimulateConfig`), rejecting an anomaly decision, starting, cancelling and expiring an assessment, key profiles, comparisons of join rules, replays and their results, and `ApplyRegistryDecision`, which takes only an approval the console signed |
| `operate` and `passwords` | Setting a password of the caller's choosing, and deciding who else can: `SubmitPasswords`, adding or binding a capture agent, rotating the password key or the agent CA, and `ForwardPasswordIngest` (the passive engine of a pair speaking for agents); from 0.7.0 `ResetPassword` and `UnlockAccount`. From 0.5.1, on an engine that holds password key material, also the calls that hand the keys out with the store: `Backup`, `PullSnapshot`, `PullSnapshotFiles` and `FollowPasswordQueue` |
| `configure` | `ApplyConfig` (the console's publish, `syncd apply-config`) and `SetLicense`; from 0.7.0 `ApplyGrants` (access the governance layer grants and ends, which the engine writes to its targets); from 0.11.0 `EndRelationship`, which ends access for good |

`api.access` in `engine.yaml` names who has which tier:

```yaml
api:
  access:
    mode: strict
    configure: [syncd console]         # the console's certificate
    operate: [syncd command line]      # the command line's (cli.crt)
    read: []                           # e.g. a monitoring system's certificate
    passwords: []                      # who may set passwords, besides the control socket
    approvers: []                      # from 0.11.0: whose approvals count for protected accounts
```

- **Identities** are a client certificate's subject common name, one of its URI subject
  alternative names with a `uri:` prefix, or `*` for every certificate the client CA signed. A
  certificate has the highest tier it is listed under.
- **Simulations moved from `read` to `operate` in 0.11.0.** They hold the engine's one slot for
  work on the whole store, so a caller who may only read could hold off every dry run, and a
  configuration can be written to tell whether two people's values of a sensitive attribute are
  equal. A certificate listed under `read` in strict mode that simulated, a monitoring system's for
  example, is refused (`PERMISSION_DENIED`): list it under `operate` if it should.
- **Strict mode**: a certificate gets the tier it is listed under, and nothing, not even the
  status, when it is listed nowhere. Each refusal is logged with the caller and the RPC. Setting
  passwords is a permission of its own: a certificate must also be listed under `passwords`
  (nobody is by default, and the console's certificate does not need to be, unless the console
  is to reset passwords and unlock accounts, from 0.7.0). The control socket
  may set passwords (it is the engine's own user, who can read the password key itself); the
  plain-text loopback listener may not.
- **Compatible mode**, or no `access` section: every certificate the client CA signed may do
  everything, as before 0.5.0, including `cli.crt`, which the `syncd` group can read. The engine
  warns at every start, `syncd status` says `control API access: COMPATIBLE`, and the console
  says so on the engine's page.
- **A new install is strict** (the installer's `engine.yaml` and the container image's initial
  configuration), so `syncd apply-config` is refused there and configurations go through the
  console. **An upgraded install stays compatible** until `sudo syncdctl api-access strict` on
  the engine's host (which edits `engine.yaml`, validates, restarts, and puts the previous file
  back if the engine does not start strict); then import the running configuration in the
  console, since the engine refuses a publish that would take the `api` section away. The
  command does not edit an `api` section written on one line, and has no way back to compatible
  mode other than the copy it keeps. The Helm chart cannot set `api.access`.
- **Without the console**, a configuration can still be changed by root on the engine's host,
  by editing the file and restarting: the status then says the engine runs the file on the host,
  and the console reports it. There is no `--break-glass` flag on `syncd apply-config`.
- **Commands** are logged with their caller (the address and certificate common name, or the uid
  and pid on the control socket).
- **`Backup`, `PullSnapshot`** and the incremental snapshot calls hand out the whole store, the
  password keys and the agent CA's key (sealed, when a passphrase is set). They need `operate`
  and a listener that both takes commands and reveals: mTLS, the control socket, or, from 0.5.1,
  `api.local_control` **and** `api.local_reveal` on the loopback listener (0.5.0 let
  `api.local_reveal` alone serve backups, HA snapshots and the password queue). In strict mode,
  on an engine that holds password keys, they also need `api.access.passwords` or the control
  socket, since the keys open every change captured or queued: list the passive engine's
  certificate there in a pair that delivers passwords, and enable `api.control_socket` for
  `syncd backup`.
- **The passive engine of an HA pair** refuses commands, naming the active one.
- TLS goes through rustls on the process crypto provider, with its safe default protocol
  versions (TLS 1.2 and 1.3), and TLS handshakes time out after 10 seconds.

Switching an installation to strict mode is in the [Install guide](install.md#control-api-access) and the [Operator guide](operator-guide.md#control-api-access).

### Two approvers for protected accounts

From 0.11.0 `anomaly.protected` names accounts whose changes the engine treats with more care
([Holding unusual changes](change-safety.md#holding-unusual-changes)). A decision that holds
changes to them, whatever held it, is released only once **two different people** have approved it:

- Each calls the engine with a client certificate of their own, and both certificates are listed
  under `api.access.approvers`, by common name or, for a URI name, with `uri:`. `*` is refused, and
  so is a name listed twice. The list works in strict and in compatible mode
  ([Configuration](configuration.md#approvers)).
- The control socket, a certificate that is not listed and a caller without one never count. An
  engine without the list cannot release such a decision at all.
- The first approval releases nothing, and stops counting after `anomaly.approval_expires_after`
  (`1h` by default, `5m` to `7d`) or when the decision changes or is rejected.
- **The console cannot approve these decisions**: use `syncd approve --decision`.

Two approvals prove two certificates, not two people: issue each approver their own, and keep the
key where only that person can use it. The command line's shared `cli.crt` is no approver.

### Signed configurations

Tiers decide which certificate may apply a configuration; a signature decides which
configuration. From 0.5.0 the console signs every configuration it publishes, after its gates
passed, with an ECDSA P-256 key of its own (made on first use, sealed with the master key). An
engine with `engine.require_signed_config: true` and the console's public key in
`engine.config_signing_keys` applies nothing else, whoever sends it:

```yaml
engine:
  require_signed_config: true
  config_signing_keys: [/etc/syncd/pki/console-signing.pub]
```

- The signature covers the configuration's SHA-256, its version label and a random value the
  engine issues anew at every start and reload: it is for that text, on that engine, once.
- `sudo syncdctl api-access signing-key --from-console` installs the console's key on a
  single-host install (`--require` then refuses unsigned configurations); with the console
  elsewhere, `syncd-console admin config-signing-key --out FILE` on its host writes the key, and
  admins can read it from `GET /api/v1/settings/config-signing-keys`. On Kubernetes the chart
  mounts it (`engine.configSigning`). `config_signing_keys` without `require_signed_config`
  checks a signature when there is one and still takes unsigned configurations.
- **Rotation** takes no downtime: `--rotate` stages a key, the engines get it beside the old one,
  `--activate` switches; `--replace` makes a new key at once, for one that is lost or exposed
  (engines that require signatures refuse publishes until they have it).
- `syncd status` shows `signed by key <id>` for what runs.
- Signatures do not protect against root on the engine's host, who can edit the configuration
  file, the key file or the engine itself. The console's database and master key hold both the
  client key and the signing key: whoever has them is the console.

### Signed approvals of correlation decisions

From 0.9.0. On a view with `correlation.four_eyes`, the engine applies a correlation
decision (a join by hand, a new identity, an unjoin or a split, a bulk accept, a confirmation of
an identity key) only with an approval the console signed with the same configuration signing
key, so `four_eyes` needs `engine.config_signing_keys` (validation refuses it without).

- The console signs (ECDSA P-256) a versioned message naming the engine's current challenge, the
  view, the action, the record, the target entity or key, a SHA-256 over a batch's decisions, the
  proposal, the proposer, the approver, the reason's SHA-256, an expiry and a nonce. It signs only
  when a signed-in operator other than the proposer approves; the console's database refuses a
  decider who is the proposer, and any change to what was proposed.
- The engine refuses (`PERMISSION_DENIED`, "the decision's approval is refused: ...") an approval
  unsigned or signed by a key it does not trust, for another record, action, entity, batch,
  reason or engine run, expired (10 minutes; at most 15 ahead), approved by its proposer, or with
  a nonce it has seen. Nonces are kept in memory until they expire (at most 10,000); a reload
  changes the challenge. The entity's history records the proposer, the approver and the key.
- The command line cannot approve: under four-eyes, `syncd correlation` decisions and
  `syncd identity confirm` are refused, whatever the caller's tier. Identity merges and
  erasures (`syncd identity erase`, the `operate` tier) are not under four-eyes.
- As with configurations, whoever holds the console's database and master key holds the signing
  key, and root on the engine's host can change what the engine trusts.

### Hash keys and the ledger's fingerprint key

From 0.9.0. A national ID has few enough values that its plain hash is turned back
into it in minutes, so syncd keeps them only as keyed hashes where it can: `hmac_sha256(value,
"<name>")` with a key of `hash_keys`, for join keys and stored values, and the identity ledger's
fingerprint with `identity.fingerprint_key`. Both are secret references (a file, an environment
variable, Vault, AWS Secrets Manager or Azure Key Vault) to at least 32 bytes; an inline value
does not parse, and a short or missing key stops the engine's start.

- **Keep the keys apart from what they protect.** `syncdctl backup` archives `/etc/syncd` with the
  store, so keep the key files elsewhere (`/etc/syncd-keys/`, readable by `syncd` only) or in a
  vault, and back them up apart: a copy of the store, a backup or an HA snapshot then gives away
  no national ID through its hashes, and without the key the hashes cannot be checked again.
  `syncdctl backup` does not leave out a key kept in `/etc/syncd`.
- The keys are never shown: `syncd status` and the console show an identifier of each (an HMAC of
  a fixed label), the configuration diff, a support bundle and the console's catalog only that a
  reference changed, and the console's configuration check reads no hash key.
- They do not protect against someone who can read the engine's memory or its secrets, and the
  store still keeps the source records as the sources give them, national IDs included, unless
  the flows hash them.
- A new hash key changes every value made with it: see
  [Changing a hash key](master-user-record.md#changing-a-hash-key-rekeying). Both engines of an HA
  pair need the same keys.

### What the console reports

From 0.5.0 the engine's status says who applied the configuration it runs (the caller, when, the
text's SHA-256 and whether it was signed), or that it is the file on the host. The console
compares that with the version it last published to the engine. When they differ (a
configuration applied with `syncd apply-config` or another client, or a file edited on the
host) it records `config.unpublished-running` in its audit trail, raises the
[webhook event](webhooks.md) of the same name, and shows a warning on the engine's page until a
version is published from the console again. It is told once per configuration. Engines before
0.5.0 report no hash and are compared by version label.

### The packaged certificates

The installer creates a CA of the host's own in `/etc/syncd/pki` (ECDSA P-256, valid for 10 years;
nothing outside the host trusts it) and issues:

| File | For | Readable by |
|---|---|---|
| `ca.crt`, `ca.key` | The control API's CA | `ca.key`: root only |
| `engine.crt`, `engine.key` | The engine's server certificate (`localhost`, `127.0.0.1`, `::1`) | `engine.key`: root and the `syncd` group |
| `console-client.crt`, `console-client.key` | The console's client certificate (common name `syncd console`, the `configure` tier in strict mode). The installer registers the engine with it, so the console holds the key sealed in its database | root and the `syncd-console` group |
| `cli.crt`, `cli.key` | The command line's client certificate (`syncd command line`, the `operate` tier in strict mode); also what the passive engine of an HA pair pulls snapshots with, unless `engine.ha.peer.cert_file` names another | root and the `syncd` group |

The packaged `engine.yaml` listens on `127.0.0.1:7443` with mTLS, so the console and the command
line both use certificates even on loopback. `sudo syncd status` (as root or a member of the
`syncd` group) finds `cli.crt` itself; `sudo syncdctl cli-cert` issues it on a host that lacks one.
`--api-cert`, `--api-key` and `--api-ca` (or `SYNCD_API_CERT`, `SYNCD_API_KEY`, `SYNCD_API_CA`) name
other files. `--api-key` is the certificate's private key file, not a token.

Membership of the `syncd` group therefore grants what `cli.crt` may do: in strict mode, reading
and operating the engine (runs, approvals, sensitive values, and backups of the whole store when
the engine holds no password keys), but not applying a configuration, setting passwords or, from
0.5.1, taking the password keys away in a backup or snapshot; in compatible mode, full control. Keep it to
administrators either way. On an HA pair in strict mode, the certificate the passive engine
uses must also be listed under `passwords` on both hosts, so that agents' changes can be handed
on; a certificate of its own for the pair (`engine.ha.peer.cert_file`) keeps that power away
from the `syncd` group.

An HA pair on two hosts needs both hosts' certificates from one CA, each engine certificate
naming its host (see [Installation](install.md)): a certificate from that CA reaches either engine.

### Renewing the certificates

`syncdctl status` shows when the first of the control API's certificates expires
(`certificates:`), and warns within 60 days. The console's engine page warns from 60 days
before the console's client certificate for that engine expires (and shows it as expired
after), and the console API returns the date (`certificate_expires_at`).

```sh
sudo syncdctl renew-certs            # new certificates from the same CA
sudo syncdctl renew-certs --new-ca   # a new CA too
```

It issues the engine's certificate and the console's and the command line's client
certificates again (and the CA with `--new-ca`; it warns when the CA itself expires within
400 days), restarts the engine, gives the console its new credentials
(`syncd-console admin register-engine --update`, audited as `engine.update`; from 0.4.1 the
engine keeps its environment, where 0.4.0 moved it back to `default`), and restarts the console. The previous files are kept in `/etc/syncd/pki/before-renewal-<time>` (mode
0700), and put back if the engine does not start with the new ones. A `syncdctl restore` or
rollback that keeps the console database also keeps the current certificates, which the
database's credentials match.

### Certificates on Kubernetes

The Helm chart issues the control API's certificates itself, at install, with Helm's own
functions (ECDSA P-256 keys since chart 0.4.0; an install made with an older chart keeps its RSA
keys until the Secret is deleted), into the `syncd-pki` Secret (for a release named `syncd`;
otherwise `<release>-syncd-pki`):

| Key | For |
|---|---|
| `ca.crt`, `ca.key` | The chart's CA (`syncd control API CA`) |
| `engine.crt`, `engine.key` | The engine's server certificate, for its Service's names, `localhost` and, with `engine.ha.enabled`, each pod |
| `console.crt`, `console.key` | The console's client certificate (`syncd console`) |

They last `pki.days` (3650 by default) and are kept across upgrades and when the release is
uninstalled (`helm.sh/resource-policy: keep`), as the console's Secret is. The engine mounts only
`ca.crt`, `engine.crt` and `engine.key`, and the registration Job only `ca.crt`, `console.crt` and
`console.key` (mode 0440). The certificates' common names are `syncd console` and `syncd
engine`, which the image's initial configuration lists in its strict `api.access` (the engines'
own certificate under `passwords` too, for an HA pair); a release first installed before 0.5.0
keeps the configuration it has, and the chart cannot set `api.access`. The CA key stays in the
Secret, so anyone who can read Secrets in the namespace can issue a certificate with any name,
and so any tier: restrict that with RBAC. To
renew, delete the Secret and run `helm upgrade`; the engine restarts with the new certificates,
and the registration Job updates the console. There is no command-line client certificate:
`kubectl exec … -- syncd status` uses the engine's control socket.

## Password synchronisation

From 0.4.0 the engine delivers password changes to the accounts it manages: from capture points
in the directories (from 0.5.0: an OpenLDAP overlay and a 389 Directory Server plugin, with the
`syncd-capture` agent), from the console's self-service page, and as initial passwords of new
accounts. See [Password synchronisation](password-sync.md#security-properties) for how to run
it, and the source repository's `docs/security/password-sync-threat-model.md` for the threat
model, which is **a draft, not signed off**. **No penetration test** of password
synchronisation has been done; the plan makes both release gates for it.

### Cryptography

| Part | Implementation |
|---|---|
| Envelope | HPKE (RFC 9180, base mode): DHKEM(P-256, HKDF-SHA256), HKDF-SHA256, AES-256-GCM, implemented by syncd on aws-lc-rs primitives (so the FIPS module in a FIPS build). The key's id is the additional data; captured changes and self-service requests use different HPKE `info` strings, so one can never be taken for the other. Checked against the RFC 9180 test vector. Base mode with a static recipient key: no per-change forward secrecy |
| The engine's password keys | A P-256 key pair, created on first start as `password.key` in the data directory (`passwords.key_file`, from 0.5.1 a host setting that a published configuration may not change), mode 0600 (from 0.5.1 also when written by a restore or an HA snapshot, and a key file found readable by others is made 0600 when it is read), sealed with the passphrase when one is set (below). Capture points get only the public half (`GetPasswordKey`). From 0.5.0 `syncd password rotate-key` makes a new current key; each previous one is kept beside it as `password.key.<id>` to open what was sealed to it, until it is retired after `passwords.rotation_overlap_days` (7) with nothing queued under it, or by `rotate-key --retire`. Nothing rotates on a schedule; `SyncdPasswordKeyOld` fires after a year |
| The agent CA | A P-256 key and a ten-year self-signed certificate (`password-agent-ca.key`, mode 0600, and `.crt` beside the password key), made with `rcgen` on aws-lc-rs. Its key is sealed like the password key. It issues each agent's client certificate (client authentication only, the subject is the agent's name whatever the request asked, `passwords.ingest.agent_cert_days`, 365 by default) and, at every start, the ingest listener's own server certificate. From 0.5.0 `syncd password rotate-agent-ca` makes a new one; the previous CA stays trusted for the overlap, and agents renew their certificates with the one they hold (`Renew`), keeping their key |
| The keys at rest | From 0.4.1, with `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE` (a file holding the passphrase; `SYNCD_PASSWORD_KEY_PASSPHRASE`, the passphrase itself, is read when the file variable is unset), the key files are **sealed**: PBKDF2-HMAC-SHA256 (600,000 iterations, a random 16-byte salt) derives an AES-256-GCM key from the passphrase, both through aws-lc-rs, so a FIPS build uses its FIPS module. The file's format line and derivation parameters are the additional data. A sealed file without the passphrase, or with the wrong one, stops the engine with an error naming the variable. From 0.5.0 `syncd password rekey` changes the passphrase (the previous one keeps opening files until they are sealed again), and the passphrase file can be wrapped by a KMS key (`SYNCD_PASSWORD_KEY_PASSPHRASE_KMS`). **Without a passphrase the keys are stored in the clear** (the password key as hex, the CA key as PEM), protected by the file mode only: the engine warns at start and `syncd status` says `password keys: stored in the clear`. The status API's `keys_sealed` and the console's engine page say which |
| Enrollment tokens | `syncd password agent add <name> --source <connector>` prints a one-time token, good for an hour. The engine keeps only its SHA-256 and compares in constant time. The agent makes its own key, which never leaves its host, and sends a signing request with the token; the token is then spent, and an earlier certificate of the same agent stops working |
| Agent access | The ingest listener is mutual TLS with the agent CA. Every call but `Enroll` needs a certificate whose fingerprint the engine recorded and has not revoked. `syncd password agent revoke` refuses it at once; the check is the fingerprint, not a CRL. A revoked name cannot be enrolled again. From 0.5.0 **an agent speaks for the sources it is bound to only**: the engine opens each change an agent submits, in memory, and refuses one for another source before it is queued (`syncd_password_changes_refused_total`). An agent enrolled before 0.5.0 is bound to no source and may submit for any until it is bound (`syncd password agent bind`); the engine warns about it at every start. From 0.5.5 a revocation or a change of bindings is never undone by a submission under way: before, an agent's submission could put back a revocation made while it ran (one of 0.5.5's critical findings) |
| Who submitted it | From 0.5.0 each queued change records its submitter: the agent, the person and control API caller of a self-service change, or the control API's caller. `syncd password queue`, the delivery log lines (`submitted_by=`), the entity's history and lineage show it. The DN that made the change in the source directory stays in the agent's own log |
| Setting passwords through the control API | `SubmitPasswords` (`syncd password set`), adding and binding agents and the rotations, and from 0.7.0 `ResetPassword` and `UnlockAccount` (`syncd password reset`, `syncd password unlock`): in strict mode a certificate must be listed under `api.access.passwords`, or the caller be on the control socket. In compatible mode, any control certificate can (see [The engine control API](#the-engine-control-api)) |
| Passwords in memory | Opened in memory only, just before delivery, and zeroized when dropped. Never logged, never in `Debug` output, status, metrics, lineage or history. The LDAP library's encoding buffers are not zeroized, and there is no locked memory or core-dump suppression in the engine (the agent's sample unit sets `LimitCORE=0`) |
| Echo suppression | A change captured right after syncd wrote the same password is dropped, recognised by a keyed hash kept for 10 minutes, with a random key per process; from 0.5.5 up to eight per account, kept across a configuration reload. The agent also drops what the account named in its `ignore_actor` set |
| Writing to targets | Password Modify (RFC 3062), `userPassword` replace, or Active Directory's `unicodePwd`, which is refused unless the connection is LDAPS or StartTLS. From 0.5.0 **clear text to any LDAP directory is refused**: a configuration that delivers passwords, initial passwords or self-service changes to an LDAP directory on another host over `ldap://` without `starttls` no longer validates, unless `passwords: { allow_cleartext: true }` (with a warning at every start and in `syncd status`); loopback and `ldapi://` are exempt, and Active Directory never takes passwords without TLS. Up to 0.9.1 the writer judged Active Directory's connection by its first URL, so after a failover to a plain-LDAP server it sent passwords in clear; from 0.9.2 it judges by the URL actually connected, and a publication that sets passwords on Active Directory is refused when any of its target's URLs, failover URLs included, is plain LDAP without `starttls`. SCIM targets get `password` over HTTPS |

- **Seal the keys, and keep the passphrase apart.** Whoever reads the key files and the queued
  changes in the store can open the changes; with the keys sealed, they also need the passphrase.
  Backups and HA snapshots carry every live key file as it is on disk: sealed, or in the clear
  (see [Backups](#backups)). Both engines of an HA pair, and an engine restored from a backup,
  need the passphrase the keys were sealed with; a lost passphrase cannot be recovered (start
  with new keys, and enroll the agents again).
- **Rotate the keys** now and then, and the passphrase when it may have leaked: after a
  retirement, a later theft of the engine's files no longer opens older captures, but copies of
  the old key in backups and snapshots taken before it do, for as long as those are kept.
- **Protect the data directory** as you would the passwords themselves, sealed or not.
- The ingest listener (`passwords.ingest.listen`) is a network port of its own. Open it only to
  the directory servers' hosts (on Kubernetes, `networkPolicy.passwordIngestFrom`). From 0.5.0
  both engines of an HA pair listen on it: the passive one hands each call to the active one.
- **Keep privileged accounts out of publications that take passwords from a less protected
  directory.** Whoever administers a directory with a capture hook can set, in every target
  that takes passwords `from` it, the password of any account joined to one of its records.
- **What was tested**: the OpenLDAP overlay (slapd 2.6.10) and the 389 DS plugin (389-ds-base
  2.4.5) end to end, on Ubuntu 24.04 only, with no SELinux or AppArmor policy for the agent's
  socket. **The Windows password filter, service and installer are compile-checked only**:
  never loaded by LSASS, never run on a domain controller, not signed. From 0.5.1 the filter
  sends a password only to a pipe whose serving process runs as LocalSystem, as the service does
  (any local user could otherwise create the pipe while the service is stopped); that check is
  compile-checked only too. An agent can set any
  account of its source; there is no per-agent rate limit; whoever may call
  `ForwardPasswordIngest` can act as any enrolled agent.

### Self-service password change

With `CONSOLE_SELF_SERVICE_ENGINE`, the console's public page `/password` lets people change their
own directory password without a console account.

- The console checks nothing but rate (per client address, as for sign-in), seals the request
  (user name, current and new password) to the engine's password key, and sends it with
  `ChangeOwnPassword` over its control API connection. It keeps nothing of the passwords; the
  audit trail records who, from where, and the outcome (`password.self_service`). From 0.4.1,
  when the named engine is one of an HA pair, the request goes to the member that holds the
  lease.
- The engine checks its policy (`passwords.self_service`: `min_length` 12, `min_classes` 3 of
  lower case, upper case, digits and others; not the current password; not containing the user
  name), finds the person's entry with the source connection's account, and **binds as the
  person** to prove the current password. An empty password is refused outright, never sent as
  an anonymous bind. It then changes the password **as the person**, so the directory's own
  policy, history and minimum age apply. From 0.4.1 the page shows the engine's `min_length`
  and `min_classes` (0.4.0 showed a fixed 12).
- A wrong user name, several matches and a wrong password all get the same answer (`401
  wrong_credentials`). After 5 failures in 15 minutes a user name is refused for the rest of that
  time, whatever the password, on top of the per-address limit. From 0.5.5 each attempt counts
  before the bind, so guesses made in parallel cannot all pass the check.
- The page is public: put it behind the same TLS as the console, and consider who may reach it.
  A forgotten password is reset as below, from 0.7.0, not on this page.
- From 0.5.1 a user name holding control characters is refused (`400`) before anything is asked,
  and recorded escaped.
- `ChangeOwnPassword` needs only the `operate` tier, not `api.access.passwords`: the engine
  proves the person's current password before it changes anything. The source people sign in
  to is held to the clear-text rule above.

### Password reset and unlock

From 0.7.0 a person who forgot their password, or whose account is locked, can set a new one
without the current password, after proving who they are another way. See
[Password synchronisation](password-sync.md#forgotten-passwords-and-locked-accounts).

- **A fresh sign-in.** The console's **My password** page resets and unlocks only within five
  minutes of a sign-in that was not the directory password: single sign-on or SAML with the
  provider authenticating the person again, or a client certificate. The console asks for it
  (OpenID Connect: `max_age=0` and `prompt=login`; SAML: `ForceAuthn="true"`) and **requires the
  provider's proof**: the ID token's `auth_time`, or the assertion's `AuthnInstant`, no older
  than the console's request. A provider that sends neither is refused, with the reason. A
  session started with a password is refused (`403`, audited), and sessions from before the
  upgrade to 0.7.0 must sign in again before a reset. The account reset is the session's own.
  **From 0.10.0 an administrator must first confirm the account** (SEC-001): that its console
  username, which comes from the identity provider's claim and which some providers let people
  choose, is the person's directory login (**Users**, the **Self-service** column;
  `self_service_confirmed` on `PATCH /api/v1/users/{id}`, recorded with who confirmed it and
  when, and audited in `user.update`). Until then a reset or an unlock is refused (`403`).
  Accounts from 0.9.4 and earlier start unconfirmed.
- **A link.** The person's manager, or a holder of `reset_passwords` (admins and governance
  administrators), never for themselves, can have the console mail a link to the address in
  the projected attribute `gov_settings.reset_mail_attribute`, within the allowed recipient
  domains: 32 random bytes, valid 15 minutes, used once, at most three a day per person (`429`
  for the fourth). Only its SHA-256 is stored. The token is in the URL's fragment
  (`/password-reset#<token>`), so no server or proxy logs it, and the public endpoints that
  take it are rate limited per address. The link needs `CONSOLE_PUBLIC_URL`.
- **The engine** opens the request, sealed to its password key with an HPKE `info` of its own
  (so it is never taken for a self-service change or a captured one), checks its policy, sets
  the password in the `passwords.self_service` source with its own account (Active Directory's
  `unicodePwd` over LDAPS or StartTLS only), and queues it, sealed, for the publications that
  take passwords from that source. An unlock clears only the failed-sign-in lockout (Active
  Directory's `lockoutTime`, ppolicy's non-permanent `pwdAccountLockedTime`, 389's
  `accountUnlockTime` and `passwordRetryCount`); a disabled account, a permanent lock and
  `nsAccountLock` are left alone.
- **Access.** `ResetPassword` and `UnlockAccount` are password calls: in strict mode the
  console's certificate must be listed under `api.access.passwords` for them, which it is not
  by default. A console allowed them can reset anyone the self-service source holds.
- **Audit:** `password.reset` (with the proof, and a link's initiator), `password.reset_link.created`,
  `account.unlocked` (the outcome per directory). No security questions.
- **Tested** end to end against OpenLDAP 2.6 with the password policy overlay and Samba Active
  Directory; not against Microsoft Active Directory in a run so far (the nightly job skips
  without its credentials). Covered by the password-sync threat model's draft (T-RS-1 to
  T-RS-5), which is not signed off; no penetration test.

### Terminated people and passwords

An emergency termination ends the person's console sessions and holds their access
([Governance](governance.md)). **Up to 0.11.0 they could still get a new directory password**: with
a reset link, on their own password page after a single sign-on that still worked, and on the
public page if they knew the current one. From 0.12.0:

- no link is made for them (`409`), and a link mailed before the termination stops working for good
  (`410`);
- a reset or an unlock of their own account is refused (`403`);
- the public page answers `401`, as for a wrong password, with the reason in the audit log.

This also holds for a console account that has their login but is linked to somebody else, and
after the person is gone from the identity source. **Two limits remain:** the public page
recognises the login only in the form that the identity source uses, and a change sent in the very
moment of the termination can still get through. Sign-in is not syncd's to end: disable the person
at the identity provider or in the directory too, and look for API tokens they created.

For somebody terminated under an earlier release, look in the audit log for `password.reset`,
`account.unlocked` and `password.self_service` after the time of the termination.

## The pre-publish hook

Publishing a configuration can be made to carry a change-ticket reference
(`CONSOLE_PUBLISH_TICKET_PATTERN`) and to ask a change-management system first
(`CONSOLE_PUBLISH_HOOK_URL`). Both are off unless set.

- With a hook URL, the console posts `config.publish-requested` (the ticket, note, version,
  engine, a diff summary and who asked) after the approval and test-case checks and before
  anything is recorded or sent to the engine, with the same headers as a webhook:
  `X-Syncd-Signature: t=<time>,v1=<hex HMAC-SHA256 of "<t>.<body>">` under the secret in
  `CONSOLE_PUBLISH_HOOK_SECRET_FILE` (required with a URL, read at each use). The receiver
  verifies it as a [webhook](webhooks.md#verifying-a-delivery) is verified.
- The URL must be `https://`, and its address is held to the
  [webhook address rules](webhooks.md#where-a-webhook-may-go) (`CONSOLE_WEBHOOKS_ALLOWED_HOSTS`,
  `CONSOLE_WEBHOOKS_BLOCK_PRIVATE_NETWORKS`, `CONSOLE_WEBHOOKS_CA_FILE`). Redirects are not
  followed, and from 0.5.1 no proxy from the environment (`HTTPS_PROXY`, `HTTP_PROXY`) is used,
  since it would resolve the name again past those rules.
- Only a 2xx with `{"decision":"allow"}` or an empty body lets the publish go. A deny (or a 4xx)
  refuses it with `409` and the reason (kept to 1,000 characters), and raises `config.rejected`.
  Anything else is the hook failing, not an answer: a timeout (`CONSOLE_PUBLISH_HOOK_TIMEOUT`,
  10 s), a 5xx, a connection failure, and from 0.5.1 also a 2xx with another decision (`Deny`,
  `rejected`), no decision, a body that is not that JSON (an HTML page) or one not read whole
  (over 64 KiB, cut off, stalled); 0.5.0 let those 2xx answers through. A failing hook refuses
  the publish with `503 hook_unavailable`, **failing closed**, unless
  `CONSOLE_PUBLISH_HOOK_ON_ERROR=allow`.
- From 0.5.1 one publish to an engine runs at a time, across consoles sharing the database: a
  publish holds its engine from the send until its outcome is recorded, and one that waits more
  than 150 seconds for the one before it is refused (`409`).
- The ticket, note and decision are kept on the version and in the `config.publish.start` and
  `config.publish` audit events. The hook applies to publishes from the console, the API,
  promotions and Git sync; not to `syncd apply-config` on the engine, which strict access mode
  and [signed configurations](#signed-configurations) refuse.

## Webhooks and other outbound connections

### Webhook signing and address checks

Webhooks are signed with HMAC-SHA256 (`X-Syncd-Signature`, the ENS family's scheme) under a
per-webhook secret (`whsec_` and 32 random bytes) shown once. The URL and the secret are sealed
with the master key. Only administrators see a whole URL; auditors and the audit trail see its
scheme and host.

So that an administrator cannot turn the console into a proxy onto its own network, a webhook's
host is resolved before it is saved and again at every send, and every address is checked:
loopback, link-local and cloud metadata addresses (169.254.0.0/16, fe80::/10, fd00:ec2::254,
100.100.100.200, 168.63.129.16), unspecified, multicast and broadcast addresses, from 0.5.5
reserved ranges (192.0.0.0/24, 198.18.0.0/15, 240.0.0.0/4), and IPv6 forms that embed or
translate them, are always refused. Private ranges are refused for new webhooks
unless `CONSOLE_WEBHOOKS_ALLOWED_HOSTS` lists the host, or `CONSOLE_WEBHOOKS_BLOCK_PRIVATE_NETWORKS`
is `false`. The post goes to the address that was checked (no DNS rebinding), through no proxy
(from 0.5.1), verifies the certificate against the URL's host, and never follows a redirect. See
[Webhooks](webhooks.md#where-a-webhook-may-go).

From 0.12.0 names that end up in a Slack message are escaped; up to 0.11.0 somebody who could name
an account or a group could put a link into an alert or call everybody in the channel. Names in
Teams cards are still not escaped.

### Connections

| Connection | Protection |
|---|---|
| PostgreSQL, MySQL, SQL Server, MongoDB sources | `tls: disable` (the default), `require` (encrypted, server not verified), or `verify_full` (chain and host name checked, with `ca_file` or the Mozilla root set). From 0.9.3 a SQL Server connection can sign in with Kerberos instead of a SQL Server login (`auth: kerberos`, a keytab readable by the engine only), through the system's Kerberos library (`libgssapi_krb5`), whose encryption is not syncd's crypto module: an engine in FIPS mode refuses it. The Kerberos login is mutually authenticated, but SQL Server neither encrypts nor signs the session after it, so keep `tls: verify_full`; `syncd validate` warns about `tls: disable`. NTLM is not offered |
| LDAP and Active Directory | `ldaps://`, or `starttls: true`, checked against the host's trust store, or from 0.5.0 only against the CAs in the connector's `connection.ca_file` (read at each connection) |
| SCIM 2.0 targets, Entra ID (Microsoft Graph) | HTTPS through rustls on the process provider. SCIM: a bearer token, basic credentials, or OAuth 2.0 client credentials, from 0.5.0 also with a signed assertion (`private_key_jwt`). Entra ID: a client secret, or from 0.5.0 a certificate (a client assertion, PS256 or RS256), a federated token (workload identity) or a managed identity. Only the client secret has run against a real tenant |
| REST/OData sources, Workday, SuccessFactors, UKG Pro | From 0.5.0: HTTPS through rustls on the process provider, with a bearer token, basic credentials, an API key header, OAuth 2.0 (client credentials, `private_key_jwt`, refresh token, JWT and SAML bearer) or a client certificate. Tested against fakes only, never a real tenant |
| Secret stores and KMS | From 0.5.0: Vault, AWS Secrets Manager and KMS (SigV4), Azure Key Vault, over HTTPS through rustls on the process provider; the engine's and the console's own clients, no vendor SDK. Tested against doubles only |
| CSV sources | Files on the engine's host or a mounted share; nothing on the network |
| DSML files (from 0.6.0) | A directory on the engine's host or a mounted share, or an SFTP server trusted by its pinned host key only, signed in to with a password or an Ed25519 or ECDSA key; SFTP is refused in FIPS mode. See [DSML files across an air gap](#dsml-files-across-an-air-gap) |
| JDBC bridge | A token (`--token-file` on the bridge) is required unless the bridge is on loopback; beyond loopback it must be `https://` |
| Debezium Server sidecar | The engine listens for its HTTP sink. Beyond loopback a token, which the sink puts in its URL path, is required. From 0.10.0 the token is checked before any of a request's body is read, at most 4 requests are read and handled at once (the rest wait before their bodies are read), a body may take at most 120 seconds to arrive, and a request may be up to 64 MiB (an event with a large column was refused at 2 MiB, and the sink retried it for ever) |
| Password ingest listener | Mutual TLS with the engine's agent CA (see [Password synchronisation](#password-synchronisation)) |
| HA lease and snapshots | The lease's PostgreSQL connection with TLS (`tls_verify`, `ca_file`) when the URL asks for it, or from 0.5.0 a Kubernetes Lease through the API server with the engine's service account token (met only a fake API server so far); snapshots, the password queue and forwarded agent calls over the control API, mTLS |
| S3 backups | HTTPS with SigV4 signing on the process provider; `--s3-ca` or `engine.backup.ca_file` for a private CA |
| Prometheus `/metrics` | Plain HTTP, no authentication, counters and states only. Keep `api.metrics_listen` on loopback or a management network |
| Single sign-on provider | HTTPS (plain HTTP only to loopback), checked against the Mozilla root set plus `CONSOLE_OIDC_CA_FILE`; redirects are not followed; 10-second timeout. A SAML metadata URL the same, with `CONSOLE_SAML_CA_FILE` (its signature is not checked: it is as trusted as its TLS certificate) |
| OCSP responders and CRL distribution points (certificate sign-in) | Plain HTTP by design (the answers are signed and checked), to the addresses the certificates name or `ENS_X509_OCSP_URL` and `ENS_X509_CRL_URL`; `ENS_X509_REVOCATION_TIMEOUT` (10 s); a CRL at most `ENS_X509_CRL_MAX_BYTES` |
| Webhooks and the pre-publish hook | HTTPS only, the address checks above, the Mozilla root set plus `CONSOLE_WEBHOOKS_CA_FILE`, no proxy (from 0.5.1 `HTTPS_PROXY` and `HTTP_PROXY` are ignored; 0.5.0 used them) |
| Splunk HTTP Event Collector | HTTPS, checked against the public roots, unless `ENS_AUDIT_SPLUNK_INSECURE=true` (test systems only) |
| syslog | `ENS_AUDIT_SYSLOG_PROTOCOL`: `tls` (checked against the public roots), or `tcp` and `udp` in plain text |
| SMTP (scheduled reports, group review mail) | STARTTLS by default, or from 0.5.0 TLS from the first byte (`CONSOLE_SMTP_IMPLICIT_TLS`, SMTPS), checked against the public roots or `CONSOLE_SMTP_CA_FILE`; AUTH PLAIN or, from 0.5.0, AUTH LOGIN (`CONSOLE_SMTP_AUTH`), only over TLS. `CONSOLE_SMTP_STARTTLS=false` sends in plain text: a relay on the host or a private network only. Mail goes only to `CONSOLE_REPORTS_RECIPIENT_DOMAINS`, checked again at every run |
| Git sync | `https://` or `ssh://` through the `git` and `ssh` programs (not syncd's crypto module) |
| The assistant's model provider (from 0.12.0, only when it is configured) | HTTPS only, to the one address set, checked against the Mozilla root set plus `SYNCD_ASSISTANT_CA_FILE`; no redirect followed, no proxy used. See [The assistant](#the-assistant) |

**A proxy set for the engine** (`HTTP_PROXY`, `HTTPS_PROXY`). Up to 0.11.0 the engine also asked
the proxy for the credentials of its cloud machine (the EC2 instance role, the Azure managed
identity), unless `NO_PROXY` named 169.254.169.254. Usually that failed, and backups to S3 or a
secret store with it; a proxy that did answer could see short-lived credentials, or give the engine
those of its own machine, and they crossed the network unencrypted. From 0.12.0 the engine asks the
metadata service directly, and other hosts still go through the proxy. This was not tried on a real
EC2 or Azure machine.

## The assistant

From 0.12.0 the console can offer an [assistant](assistant.md) that explains and prepares changes
with a language model that you provide. It is **off** until somebody configures it, and an upgrade
does not turn it on; while it is off, nothing is sent and the provider's name is not even looked
up. The engine has no part in it.

| Question | Answer |
|---|---|
| What can it change? | Nothing by itself. It cannot approve, publish, grant, revoke or start anything. A person saves or proposes what it prepared, in a new request, and the console works everything out again first. Four eyes then refuse that person as the approver |
| Who may use it? | Signed-in people only: an API token is refused, whatever its scope. Every step asks for the role that the page itself asks for, and asks again when it is carried out |
| What leaves the console? | The names of common attributes, labels that mean something in one run only, counts, and the console's own codes. What people type only with `SYNCD_ASSISTANT_FREE_TEXT=true` (off by default). Never a configuration's text, connections, environment values, records, names or logins ([What is sent](assistant.md#what-is-sent-and-what-never-is)) |
| What does the check of typed text miss? | A first or last name alone, a name the console does not know, an engine's name, and on an engine's configuration page every person's name. Leave the setting off where that matters |
| Where is the provider's key? | In a file (`SYNCD_ASSISTANT_API_KEY_FILE`), read at every run; never shown, logged or sent to a browser |
| What is kept? | No questions or answers. A prepared change waits sealed with the console's master key, and runs, requests and tokens are counted by day and account for 40 days |
| What is audited? | `assistant.run`, `assistant.proposal.create`, `.confirm` and `.discard`, and `settings.assistant` |
| How is it stopped? | On **Users**, or with `syncd-console admin assistant --set off`: for every console of the database, without a restart. A restore of an older backup brings the switch back as it was |

What the provider keeps, where and for how long is between you and the provider: syncd can neither
see nor limit it. The assistant was tested against scripts that speak a provider's protocol, and
against no real provider.

## DSML files across an air gap

From 0.6.0 a `dsml` connector carries identities between networks that are not connected. On the
connected side it is a target: the changes the engine exports are written as DSML v2 files, which
whatever carries files across (a data diode, a transfer appliance, removable media) takes to the
far side. There a `dsml` source reads them, and that side's engine publishes them to its own
directories. [Air-gapped synchronisation](air-gap.md) is the guide, with a security section of its
own; the settings are in [Connectors](connectors.md#dsml-files-air-gap).

| Control | Implementation |
|---|---|
| Where the files are | A directory on the engine's host (a mounted transfer volume, an appliance's inbox), or an SFTP server. A file is written under a temporary name and renamed into place when complete, so nothing sees half a file |
| The SFTP server | Trusted by its **pinned host key only** (`host_keys`: a `.pub` or `known_hosts` line, or the `SHA256:` fingerprint `ssh-keygen -lf` prints). There is no trusting a key on first use, and a host certificate is not taken; a server that presents another key is refused, and the refusal names the key it presented |
| Signing in to it | A password, or an OpenSSH **Ed25519 or ECDSA** key (with its passphrase). RSA keys are not taken: the SSH client is built without RSA. Every secret is a secret reference (a file, an environment variable, a vault), as for other connectors. In FIPS mode an `sftp://` location is refused: see [FIPS 140-3 and DISA STIG](fips-and-stig.md) |
| Integrity | Each file has a `.sha256` beside it, written first, as `sha256sum` prints it. The source checks it (`require_checksums: true` waits for one), and a file that does not match stops the source, with an error naming it, until it is replaced. **A checksum detects damage, not tampering**: whoever can write a file can write its checksum. Without signed packages (below), integrity across the gap rests on the transfer path: the diode or appliance, the media, and who can write to the outbox and the inbox |
| Signed packages (from 0.11.0, opt in with `transfer:`) | The sending side signs a manifest for each file (ECDSA P-256 and SHA-256, the only kind of key taken) that names its writer, destination, stream, number, expiry, length and SHA-256. The receiving side applies a file only once its manifest verifies against a key it trusts and every attribute in it is one it accepts, in the order of the manifests, once each; it never falls back to unsigned files. The sending side releases only the attributes it lists, and never writes a value that looks like a password hash or a private key. Set it on both sides ([Signed packages](air-gap.md#signed-packages)) |
| Order | A file's name carries the target's sequence number. A missing file holds the ones after it (`on_gap: wait`, the default) until it arrives, or until a snapshot from the same target supersedes it |
| What the reader refuses | A document type declaration (so no entity expansion and no external entities), an `anyURI` value, a request a file cannot carry (a search), and a file over `max_bytes`: each stops the source with an error naming the file. A file of changes is read whole before anything in it is applied |
| Passwords | The files carry no passwords: validation refuses `passwords` on a publication to a `dsml` target. An attribute mapped like any other is written as it is, so keep password hashes and other secrets out of those publications |
| Confidentiality | **The files hold the exported attributes in clear text** (XML, binary values in base64); syncd does not encrypt them. Protect the outbox, the inbox (the directory's permissions, the SFTP account), the transfer media and the appliance as you would the target directory's data. A source keeps the files it has read unless `after_read` is `delete` or `move` (into `processed/`) |
| Exports waiting for the next file | Kept in the engine's store until the interval's file is written, so they are in its backups and HA snapshots like the rest of the store |

The DSML support was tested against OpenSSH 9.6 and OpenLDAP 2.6, with a script carrying the files
across; not against a commercial DSML gateway or a data diode's transfer software.

Signed packages are **signed, not encrypted**, and they are not an approved cross-domain solution:
the transfer's approval, the custody of the keys and the list of attributes released are for the
authority of your deployment to decide. No transfer appliance has been tested. The rules about old
values (`freshness:`) go by the host's clock, so keep it synchronised; from 0.11.0 the packaged
engine starts after `time-sync.target`.

## Sensitive attributes and reveal

`attributes.sensitive` in the engine configuration lists attributes whose values are personal
data (a national ID, a birth date). Their values are withheld, and not searched, in the object
explorer, previews, simulations, connector samples, entity history, lineage exports, correlation
suggestions and the reconciliation report (which names a sensitive attribute that differs, without
its values). Data-quality failures carry the check's message, never a value. What derives from
sensitive attributes is hidden too: computed attributes that read them, source fields that flow
into them, and target attributes built from them. Golden-file test output masks them as well.

What counts as derived has grown, and earlier releases showed the difference to people who may not
reveal:

| Shown up to | What | Now |
|---|---|---|
| 0.10.2 | A second attribute made from the same source field (`nid: national_id` beside a sensitive `ssn: national_id`), and a field compared with a sensitive attribute to join, in previews, simulations and the explorer | Hidden from 0.11.0 |
| 0.11.0 | **DNs built from a sensitive attribute**, to everybody who may read the engine: in an entity's history, dead letters, held changes, decisions on unusual changes, drift findings, group owners and the reconciliation report (0.11.0 hides them in an entity's exports, in previews and partly in simulations; 0.10.2 and earlier nowhere) | `<hidden>` from 0.12.0, also in `syncd status`, `syncd held` and `syncd report`. The entity's id stands beside it, so entries can be told apart; a script that read the DN has to go by the id |
| 0.11.0 | References matched on a sensitive attribute, target attributes such as `manager` or `member` that hold DNs built from one, and a computed attribute that takes a value from another entity's sensitive attribute | Hidden from 0.12.0, and not found by a search without a reveal |
| 0.11.0 | Sensitive values in connector checks, schema discovery and previews of a configuration that shows them under another name, as an anchor or in an error text, to a designer who may not reveal | Left out from 0.12.0, with a note that says why, wherever the names cannot tell what is sensitive (a new query, a new REST field, a CSV file read another way, another database on the same server) |
| 0.11.0 | The text of a CSV cell that did not fit its column's type, in the source's status, the engine's log and warnings | The line and the column only, from 0.12.0. **Logs written before still hold such values** |

**It is still better not to build DNs from sensitive attributes.** The entries that syncd does not
manage, the accounts that governance lists from a target and the engine's own log still name DNs;
who may reveal sees them in the explorer and the history, and `syncd dlq` on the engine's host
shows them. When a designer tries a configuration, the names in the running configuration's own
queries are trusted, the tables and columns of another database are still listed, and a filter can
still tell something about a value. With nothing in `attributes.sensitive`, none of this changes
anything.

| Layer | Who may reveal |
|---|---|
| Console | Roles in `CONSOLE_REVEAL_ROLES` (default `admin`; `none` for nobody), with a session only, on the engines the account's assignment of that role reaches. From 0.5.0 an entry can limit where its role reveals: `admin,auditor@prod` lets auditors reveal on production's engines only, `operator@engine:lab` on one engine. A reveal is recorded before the values are returned, with the names of the attributes it showed; if the audit trail cannot be written, the reveal is refused. A refused attempt is audited too |
| Engine | Callers on mTLS or the control socket, or on loopback with `api.local_reveal: true`, with the `operate` tier (from 0.5.0; a `read` certificate gets no values). Each reveal is logged with its caller |

A search that reveals is audited with the SHA-256 of its text rather than the text itself, which
may be a sensitive value; an ordinary search is audited with its text. From 0.5.1 the text stays
out of other places too: the console traces requests without their query string, so it is not in
the debug log, and the object explorer keeps a revealing search's text out of the address bar and
the browser's history. A connector's schema discovery with values (`reveal`) is refused, from
0.5.1, when its record cannot be written, as other reveals are. Attributes the running
configuration treats as sensitive stay hidden in a simulation even if the simulated version
drops them.

From 0.9.0, **anchors** are masked when they are sensitive themselves (an employee
number, a national ID): when a source's anchor field is in `attributes.sensitive`, or flows into
a sensitive attribute, its records' anchors are left out of each value's provenance (entities,
search results, suggestions, the identity page, lineage) and of the source mismatch report and
its CSV, unless revealed. The identity pages, the mismatch report and the duplicates list follow
the explorer's reveal rules, and the duplicates list names the attributes a shared key joins on,
never its values. Escalation tickets carry no attribute value, and name the record by a
reference (an HMAC under a key of the installation) and its anchor only when the route asks.
Errors of a registry's procedures keep SQL Server's error number and line and drop any message
that quotes the values asked about.

**Entity history** (fixed in 0.9.2): up to 0.9.1 it showed every view's entries for an entity
id, masked as the view the caller named, so a caller of the read tier who named a view without
sensitive attributes saw the sensitive values of another view's entries with that id. From
0.9.2 it shows the named view's entries only, masked as that view.

## Audit trail

From 0.4.0 the console records its trail in the ENS family's format, `ens-audit/1`: one JSON
object per event, with a gapless `seq`, the family's categories (`authentication`,
`authorization`, `account`, `configuration`, `data`, `system`, `audit`), severities (`info`,
`notice`, `warning`, `alert`) and actors (`user`, `service` for an API token, `system`,
`anonymous`). It records every sign-in and refusal, sign-out, account change, settings change,
engine registration, configuration action (save, import, export, approval, simulation, publish,
promotion, Git sync), engine operation, connector check, explorer search, entity view and reveal,
export, token, webhook and environment change, and self-service password change, with the actor,
target, outcome, details, client address and user agent. From 0.5.0 also the acknowledgement of
the consent banner (`auth.consent`), SAML and certificate sign-ins (`auth.saml.login`,
`auth.x509.login`, the latter with the certificate's subject, issuer, serial and fingerprint and
how revocation was checked), sessions ended by the per-account limit (`auth.session.ended`), the license,
WebAssembly module uploads and approvals (whose `wasm_module.*` actions have their ENS category
and severity from 0.5.1), the message of the day (`settings.message_of_the_day`) and
`config.unpublished-running`. From 0.5.1 a request the access rules refuse a signed-in account
(`403`) is recorded as `access.denied`, with the method, the path and the reason, at most once a
minute per session (a token's refusals are `api.token-refused`). See
[Audit logging](../audit-logging.md).

From 0.12.0 a request for something outside the scope of an account's roles is always recorded as
`access.denied` (up to 0.11.0 some were refused without a record), still at most once a minute per
session. New actions of 0.11.0 and 0.12.0 are named beside the routes that write them in the
[API reference](api-reference.md#console-rest-api).

- **Roles in the record (from 0.5.0).** Sign-in records carry the account's `roles` (a list of
  assignments) instead of `role`, `actor.roles` lists them, and each event written for a request
  carries `details.assignment`, the assignment the request was allowed under. **Update SIEM
  parsers** that read `role`.
- **The Audit log page** filters by time, category, action, actor and outcome, server-side, and
  exports what it lists as CSV (`GET /api/v1/audit/csv`, at most 100,000 rows, recorded as
  `data.exported` first). An auditor of an environment or engine sees the entries recorded about
  it; the NDJSON export, the verification and the pull API are for auditors of everything.

- **Append-only.** Triggers on `audit_log` refuse `UPDATE`, `DELETE` and `TRUNCATE`. The only
  deletion they let through is the retention prune, inside its own transaction.
- **Hash-chained.** `hash = SHA-256(prevHash + "\n" + <the event's JSON without its hash>)`,
  over the exact text the console emits; the first event's `prevHash` is 64 zeros. Appends are
  serialised with a transaction-scoped advisory lock. The family's checker,
  `tools/audit/verify_chain.py`, verifies an export, an audit file or the pull API's output
  without the console.
- **Verification.** `GET /api/v1/audit/verify` (admins and auditors, or **Verify chain** on the
  Audit log page) recomputes the chain in place and returns the entries checked, the first broken
  one if any, and the head. A broken chain is itself recorded, as an `alert`.
  Up to 0.11.0 it could report a break that was not one, when retention removed old events while it
  ran; from 0.12.0 it goes on from where the kept log starts.
- **Entries removed from the end.** Removing the newest entries leaves a chain that still
  verifies. So the console writes the chain's head to its log as `audit log head`, at startup and
  every hour when it has changed: keep those lines outside the database. Verifying against a
  recorded head (`anchor_id` and `anchor_hash`) reports whether that entry is still there with
  that hash. The outputs below keep copies outside the database too.
- **Recorded first where it matters.** A publish (`config.publish.start`), a reveal, an export
  (`data.exported`), settings and account changes, and token and webhook changes are refused
  when their record cannot be written; other events log an error and carry on.
- **Entries from before 0.4.0** keep their earlier chain. At the first start on 0.4.0 the console
  records `audit.format-upgraded`, and the first new event continues the old chain's head, so
  verification checks both. They are not in the pull API or exports.

### Outputs and the pull API

Every event is stored in the database first, then sent by one sender per output from its own
cursor: at least once, in order, never lost while a receiver is down. After 15 minutes of failures
the console records `audit.delivery-failed` (an `alert`), and `audit.delivery-recovered` when the
output catches up.

From 0.5.5:

- **No output is wedged** by one event or a receiver that stalls. What a caller sends is cut when
  it is recorded (a name, a path or a user agent to 256 characters, each text in the details to
  8,192), Splunk gets requests of at most 512 KB, and a syslog connection, its TLS handshake and
  each write have 30 seconds. An event an output still cannot take (larger than a UDP datagram, or
  refused by Splunk as too large) is passed over, so the events after it go out, and recorded as
  an `audit.delivery-failed` alert naming it (`details.skippedSeq`).
- **One console at a time sends each output**, with several consoles on one database: it holds
  the output's turn, renewed while it runs, and another takes over within two minutes of it
  stopping. So the stdout and file outputs hold the whole trail on whichever console sends them,
  not a part of it on each, and Splunk and syslog get each event once (at least once across a
  takeover). Before, every console sent every output from the one cursor.

From 0.12.0 the console looks at a syslog connection over TCP or TLS before each batch and opens a
new one when it was closed or unused for a minute. Up to 0.11.0, after a restart of the receiver or
a firewall that dropped a quiet connection, the next events went to the dead connection and counted
as delivered: a gap in `seq` at the receiver shows them, and an export of the audit log has them as
far back as retention kept them. Syslog acknowledges nothing, so what is on its way while a receiver
goes down can still be lost.

| Output | Setting |
|---|---|
| Standard output (the journal, the pod log) | On by default (`ENS_AUDIT_STDOUT`) |
| A file, rotated daily or at 100 MB | `ENS_AUDIT_FILE`, `ENS_AUDIT_FILE_KEEP` (30 days) |
| Splunk HTTP Event Collector | `ENS_AUDIT_SPLUNK_URL`, `ENS_AUDIT_SPLUNK_TOKEN_FILE`, `_INDEX`, `_SOURCETYPE` |
| syslog (RFC 5424, octet-counted over TCP and TLS) | `ENS_AUDIT_SYSLOG_HOST`, `_PORT`, `_PROTOCOL`, `_FACILITY` |
| The pull API | `GET /api/audit/events?after=<seq>`, with an API token with `audit:read` |

`ENS_AUDIT_RETENTION_DAYS` (0, keep forever) removes events older than that, once a day, but only
events every enabled output has delivered, never the newest; each run is recorded as
`audit.pruned` (from 0.5.1 in the same transaction as the delete, so events never go without the
record), and the chain still verifies from the oldest kept event. From 0.5.1 verification also
flags events missing from the start of the trail that no `audit.pruned` accounts for: deleted
around retention, not by it. From 0.5.5 retention removes events only up to the first one that is
not old enough: a prefix of the chain, never a hole. Before, with consoles whose clocks differed,
an event could go while an earlier one stayed, a hole that verification takes for tampering.

The engine itself does not write an audit trail: its control requests, refusals by access tier,
reveals, backups and password deliveries go to its journal with their caller (a delivery with who
submitted the change). From 0.5.0 its status also says who applied the configuration it runs.

## Backups

- **Governance: restore the console and the engines to the same point.** From 0.7.0 the
  console's database holds what governance decided and how far each engine has been sent;
  each engine's store holds the grants it applies. A host-local backup and an upgrade's
  rollback keep the two together. An engine whose store was replaced (a restore from a backup,
  an HA takeover) reports a new **store generation**, and the console then sends it every grant
  again on its own (audited as `governance.delivery.redelivered`), so a takeover no longer loses
  the grants taken in the last snapshot interval. After restoring the console's database alone,
  run `syncd-console governance redeliver --engine <name>`, the same by hand; when the database
  went back further than the engine, the engine may hold grants the console has no record of:
  list them with `syncd grants` and end them (see
  [Rolling back once governance is in use](install.md#rolling-back-once-governance-is-in-use)).

- **What a backup holds.** An engine backup (`syncd backup`, `engine.backup`) holds the store,
  which carries entity data, the configuration file, and every live password key and agent CA
  key **as they are on disk**: sealed with the passphrase from 0.4.1 when one is set, otherwise in
  the clear. Any password changes still queued are in it too (sealed to the password key). A
  `syncdctl backup --to` adds a dump of the console's database (with the sealed secrets and the
  audit trail), an archive of all of `/etc/syncd` (the service settings, the PKI with its keys,
  `engine.env` with the source and target secrets, and anything else kept there), and, from
  0.4.1, the console's master key. An HA snapshot holds what an engine backup holds.
- **Protect the destination accordingly.** syncd does not encrypt backups itself. Protect a
  directory destination, and the share it is on, as you would the data directory. For S3, ask for server-side
  encryption (`--sse AES256` or `aws:kms[:key]`, `engine.backup.sse`), restrict the bucket's
  policy, and prefer an IAM role (IRSA; EKS Pod Identity does not work) to static keys. S3 credentials come
  from the engine's environment (`AWS_*` in `/etc/syncd/engine.env`), the shared credentials
  file or, from 0.5.0, last, the EC2 instance's role (`AWS_EC2_METADATA_DISABLED=true` skips
  it). From 0.5.5 a backup written to a directory (the archive and every file beside it) is
  readable by its owner only.
- **The console's master key** is in an off-host backup from 0.4.1 (#141): `syncdctl backup
  --to` writes it as `<name>.console-master.key` beside the database dump, or, when it is set as
  `CONSOLE_MASTER_KEY` in `/etc/syncd/console.env`, says it is in the `/etc/syncd` archive. A
  master key wrapped by a KMS (from 0.5.0) is useless without access to the KMS key.
  `syncdctl restore --from` puts it back (the key it replaces is kept as `master.key.previous`).
  A 0.4.0 off-host backup lacks it: without the key, a restored console database cannot open
  what it sealed. So whoever can read the destination can open every secret the console seals.
  The host-local `syncdctl backup` (`/var/lib/syncd/backups`, root only) has always held it.
- **The password-key passphrase** is kept out of off-host backups from 0.5.0: a passphrase file
  inside `/etc/syncd` is left out of the `syncdctl backup --to` archive, with a warning (0.4.1
  archived it with the rest of `/etc/syncd`). Keep it outside `/etc/syncd`
  (`/etc/syncd-keys/password-key.passphrase`) and back it up apart; a restore needs it.
  `SYNCD_PASSWORD_KEY_PASSPHRASE` in `engine.env`, the passphrase itself, is still in the
  archive, and the command warns about it. Backups taken before the keys were sealed hold them in
  the clear.
- **Integrity.** Every file of a backup is listed in its manifest with its SHA-256; a restore
  refuses a backup whose files do not match, or whose store format is newer than it reads. The
  manifest is not signed: it catches damage, not a deliberate change by someone who can write
  the destination. From 0.5.5 a restore checks an archive's files against the manifest before it
  writes them, and `syncd restore --replace` fetches and checks the backup before it moves the
  store in place aside.
- **A restore of sealed keys needs the passphrase** of the engine they came from: without it the
  restored engine does not start. 0.4.0's documentation said the key files were already
  encrypted; they were not, and an unsealed engine's backups still hold them in the clear.

### Support bundle

`syncd support-bundle`, `syncdctl support-bundle` and the console's
`GET /api/v1/admin/support-bundle` (admins, session only, audited as `support.bundle-exported`)
collect what support asks for first: versions, status, the configuration, held changes and dead
letters as counts and error texts, metrics, store statistics, host limits and journals.

- **Redacted.** Every secret in the configuration, and every path to one, becomes `<redacted>`
  (fields named `password`, `secret`, `token`, `key`, `*_file`, and URLs carrying `password=`);
  a test covers every secret field of every connector type. Environment variables are listed
  with their values redacted (`PASSWORD`, `SECRET`, `TOKEN`, `KEY`, `_URL`, `CREDENTIAL`); the
  console's database URL counts as a secret.
- **No entity data**: no attribute values, no DNs, no anchors, no entity ids, no store, no keys
  or certificates. **Up to 0.10.2 it broke that promise for DNs**: the error texts of dead letters
  and sources, and a held change's detail, were copied as they were, and a dead letter's error
  starts with its entry. From 0.11.0 the entry's DN, anything shaped like a DN and anything quoted
  become `<dn>` and `<value>` there. Two limits remain: a target's message that repeats a value
  without quotes is not recognised, and a DN whose last value has spaces keeps the words after the
  first.
- The journals can still hold DNs and the names of accounts (in error messages): **look inside a
  bundle before you send it.**

## High availability

An [active/passive pair](architecture.md#high-availability) is fenced so that two engines never
write at once:

- the lease is taken or renewed by one statement that only its holder, or a taker of an expired
  lease, can win, with expiry judged by the database's clock (the `file` backend judges by the
  hosts' clocks: keep them in NTP sync). From 0.5.0 the lease can also be a Kubernetes Lease
  object (`engine.ha.lease.kind: kubernetes` in the chart), renewed with the engine's service
  account token under a Role limited to that one Lease; it has met only a fake API server in
  tests;
- every export batch and every password delivery checks the lease first and is refused when it
  is not held for more than another second, counted from when the renewal was sent;
- an engine that loses the lease steps down to passive.

The lease's database URL (`SYNCD_HA_LEASE_URL`) holds a database password: keep it in
`engine.env`, as a secret reference. Its role needs to read and write `syncd_lease` (and to create
it, unless the console's migrations already did). The
passive engine pulls the whole store and key material from the active one over mTLS (from 0.5.0
only the files it lacks), so the two hosts' certificates come from one CA and their control API
port (7443) is open between them only. With sealed password keys, both engines need the same
passphrase. From 0.5.0 the passive engine also follows the queue of sealed password changes
between snapshots, and its ingest listener hands agents' calls to the active engine with the
fingerprint of the certificate the agent presented; in strict mode the certificate it uses for
that, and from 0.5.1 for pulling snapshots and following the queue from an engine that holds
password keys, must be listed under `api.access.passwords`. An agent enrolled, or a key rotated, after the
last snapshot is lost with the active engine. From 0.7.0 grants are in the store and so in the
snapshots; a grant taken after the last snapshot is sent again by the console, which sees the
new store generation of the engine that took over (see [Backups](#backups)).

## systemd hardening

Both units (`syncd.service`, `syncd-console.service`) run as their own system accounts (`syncd`,
`syncd-console`) and set:

| Setting | Effect |
|---|---|
| `ProtectSystem=strict`, `ReadWritePaths=` | The file system is read-only except the service's own data: `/var/lib/syncd/engine` and `/etc/syncd/engine` (the engine rewrites its configuration when one is published), or `/var/lib/syncd/console` |
| `ProtectHome=yes`, `PrivateTmp=yes`, `PrivateDevices=yes` | No home directories, a private `/tmp`, no devices |
| `NoNewPrivileges=yes`, empty `CapabilityBoundingSet=` and `AmbientCapabilities=` | No privileges can be gained; no capabilities |
| `ProtectKernelTunables`, `ProtectKernelModules`, `ProtectKernelLogs`, `ProtectControlGroups`, `ProtectClock`, `ProtectHostname` | Kernel settings, modules, logs, cgroups, the clock and the host name are out of reach |
| `RestrictSUIDSGID`, `RestrictNamespaces`, `RestrictRealtime`, `LockPersonality`, `MemoryDenyWriteExecute` | No set-uid files, namespaces, real-time scheduling, personality changes or writable executable memory |
| `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX` | IP and Unix sockets only |
| `SystemCallArchitectures=native`, `SystemCallFilter=@system-service ~@privileged` | A system call allow-list |
| `UMask=0027` (engine), `UMask=0077` (console) | Files the services create are not world-readable |
| `MemoryMax=80%` (engine) | The kernel stops the engine, and systemd restarts it from its last commit, before the host runs out of memory |
| `MemoryMax=2G`, `OOMScoreAdjust=500`, `LimitNOFILE=8192` (console, from 0.10.0) | Past 2G the kernel ends the console and systemd starts it again; when memory is short anyway, the console is ended before the engine; open files allow the console's 512 connections and its database connections |

`/etc/syncd/console.env` and `/etc/syncd/engine.env` are readable by root and the service's group
only. Backups under `/var/lib/syncd/backups` are readable by root only.

## Container images and the Helm chart

The engine and console images (`deploy/container/Dockerfile`) and the Helm chart
(`deploy/helm/syncd`) are hardened as follows:

| Control | Implementation |
|---|---|
| Base | `gcr.io/distroless/cc-debian12:nonroot`, pinned by digest: glibc and the C++ runtime, no shell, no package manager. The console's image adds Debian's `git` and `ssh` for Git sync. From 0.9.3 the engine's image adds the system's Kerberos libraries (`libgssapi_krb5` and the five libraries it needs, taken from Debian 12, where the engine is built), for SQL Server's Windows authentication. The binaries are stripped up to 0.9.4; from 0.10.0 only their debug information is, and they keep their symbols, so a backtrace or a profile names its functions. From 0.10.0 the console's image runs the console under `tini` (PID 1), which reaps an `ssh` or `git-remote-https` that a `git` ended at its timeout leaves behind |
| User | uid and gid 65532, set in the images (`USER 65532:65532`); CI checks it. The chart also sets `runAsNonRoot`, `runAsUser`/`runAsGroup`/`fsGroup` 65532 |
| File system | `readOnlyRootFilesystem: true` in the chart. Writes go only to volumes: the engine's store and configuration (`/var/lib/syncd`), its control socket (`/run/syncd`, in memory), and `/tmp`; the console's data directory and `/tmp` (`emptyDir`) |
| Privileges | `allowPrivilegeEscalation: false`, all capabilities dropped, seccomp `RuntimeDefault`, no service account token mounted (`automountServiceAccountToken: false`), except the engine's when an HA pair's lease is a Kubernetes Lease (from chart 0.5.0; its Role reaches that one Lease). From chart 0.5.0 `engine.serviceAccount` and `console.serviceAccount` name accounts of the chart's own, for a vault role or a workload identity to be bound to |
| Secrets | The console's database URL, master key and initial admin password come from Secrets, as environment variables; the single sign-on client secret from a Secret of your own, mounted as a file (`console.oidc.existingSecret`); the engine's source and target secrets from a Secret you name (`engine.envFromSecret`); from chart 0.4.1, the password-key passphrase from a Secret of your own, mounted as a file (`engine.passwordKeyPassphrase.existingSecret`, key `passphrase`; from chart 0.5.0 also `previousKey` during a passphrase change); from chart 0.5.0, the license from `console.license.existingSecret`, and the console's public signing key for the engine (`engine.configSigning`). Other secret files (a Splunk token, a Git key) come in through `console.extraVolumes`; for secrets from a vault, mount them as files (the External Secrets Operator or the Secrets Store CSI driver). The chart has no values for the KMS settings |
| Network | The engine listens on `0.0.0.0:7443` (control API, mTLS required) and `0.0.0.0:9464` (metrics, plain HTTP, unauthenticated); the console on `0.0.0.0:8080`. With `networkPolicy.enabled`, one NetworkPolicy per component lets only the console and the registration Job reach 7443, only the namespaces and pods you select reach 9464 (`monitoringNamespaceSelector`, `monitoringPodSelector`) and 8080 (`ingressNamespaceSelector`, `ingressControllerSelector`, `console.extraIngressFrom`), and, for an HA pair, the engines reach each other. From chart 0.4.1, `engine.passwordIngest.enabled` opens the password ingest port (7445 by default) on a Service of its own (`<release>-syncd-engine-ingest`), reached from `networkPolicy.passwordIngestFrom` (from anywhere when that is empty; agents still need a certificate the engine issued); from 0.5.0 both engine pods of a pair answer behind it. Egress stays open unless `networkPolicy.egress.enabled`, which closes it to DNS and the control API plus your `networkPolicy.egress.extra` rules (add the console's database, sources and targets, the identity provider, webhook receivers and the audit outputs). Your CNI must enforce them |
| TLS to browsers | Through the chart's Ingress and your controller. With `console.tls.existingSecret` the console also serves HTTPS itself, so the hop from the controller is encrypted |

Set `console.trustedProxies` to the ingress controller's addresses, so that the audit trail and
the sign-in limit see client addresses.

## Supply chain

- **Dependencies.** `cargo-deny` runs on every change (`deny.toml`): licences on an allow-list,
  yanked crates denied, crates only from crates.io, no git or unknown registries, no wildcard
  versions. `cargo-audit` checks advisories; the few advisories ignored are each justified in
  `deny.toml` or `.cargo/audit.toml`, and CI checks that the code they concern stays unbuilt.
  From 0.5.5 the advisory checks (cargo-deny's `advisories` and `cargo-audit`) run in a workflow
  of their own, `.github/workflows/advisories.yml`: every day on `main`, where a failure opens an
  issue (or comments on the open one), and on every pull request that changes the dependencies
  (`Cargo.lock`, a `Cargo.toml`, `deny.toml`, `.cargo/audit.toml`), which they gate. CI's
  `cargo-deny` job still checks licences, bans and sources on every pull request that changes
  code. Before, the advisories ran on every pull request and weekly. In 0.5.4, and still at
  0.7.0:
    - `libz-sys` is 1.1.33 in the lock file, for RUSTSEC-2026-0544 (a heap overflow). syncd does
      not build it: the RocksDB build leaves zlib out;
    - `chrono` and `chrono-tz` are reported unmaintained (RUSTSEC-2026-0543, RUSTSEC-2026-0555),
      with no vulnerability. Both advisories are ignored, with the reason in `deny.toml`: the
      rules, schedules, change windows and licence dates use them, and the CEL parser (`cel`
      0.15) depends on both. `chrono-tz`'s time zone rules stay as in its 0.10.4, so a zone whose
      rules change later is computed by the old ones until the planned move to `jiff`;
    - `wasmi`, which runs rule packages' WebAssembly functions, was 2.0.1 in 0.5.4 and 0.5.5
      (2.0.0 was withdrawn from crates.io), and 2.0.2 in 0.6.0 and 0.6.1 (2.0.1 was yanked
      upstream on 2026-11-17, and the advisory check refuses a yanked crate). From 0.7.0 it is
      2.0.3: 2.0.2 was yanked upstream in turn. The example custom-functions module is byte for
      byte what it was (`66671f41…`);
    - `url` is 2.5.9 from 0.7.0 (0.6.1 had 2.5.8), for RUSTSEC-2026-0592, a stack overflow in
      `Url::origin` on nested `blob:` URLs;
    - `p521` is 0.14.1 from 0.9.3 (0.9.2 had 0.14.0), for RUSTSEC-2026-0662: 0.14.0 could leak
      private keys through its digest and prehash signing APIs. syncd has it through `russh`,
      the SSH library behind the `dsml` connector's SFTP. 0.9.3 changes no other dependency
      for it; it adds `libgssapi` 0.11.0 and `libgssapi-sys` 0.3.4 (with `bindgen` to build
      them), for SQL Server's Kerberos sign-in, which link the system's `libgssapi_krb5` (the
      `.deb` depends on `libgssapi-krb5-2`, the `.rpm` on `krb5-libs`, and the engine image
      carries it). 0.9.2 moved `ecdsa` from 0.17.0, which was yanked upstream, to 0.17.1, and 0.9.4 moves
      no dependency;
    - 0.10.0 moves `rustix` from 1.1.5 to 1.1.6, for RUSTSEC-2026-0486 (rustix's xattr functions,
      reached through `tempfile` and the backups' `tar`, which never calls them), and
      `monaco-editor`, the console's code editor, to 0.58.0. It accepts `lru` 0.16's
      RUSTSEC-2026-0253 (`LruCache::pop` is not panic-safe) until 2027-03-31, with its reason in
      `deny.toml`: only `mysql_async`'s prepared-statement cache uses it, with `u32` keys whose
      `Drop` cannot panic, and the fix is in `lru` 0.18, which `mysql_async` does not accept yet.
      It drops three `zstd` advisory ignores (RUSTSEC-2026-0391, -0398, -0403) that no longer
      matched: the locked `zstd` 0.13.4 and `zstd-safe` 7.4.0 are listed as patched. `npm audit`
      reports two DOMPurify advisories for its `SAFE_FOR_TEMPLATES` mode, which the code editor
      does not use; no editor release ships the fixed version yet.
    - 0.10.2, 0.11.0 and 0.12.0 move no third-party crate and no package that ships in the console's
      web pages; 0.12.0 moves tools the web pages are built with (`vite`, `rolldown`, `postcss`).
    - **Accepted risks have an end date** from 0.10.0: every entry of `.trivyignore`, and every
      ignore in `deny.toml` or `.cargo/audit.toml` written "until" a date, carries one, and
      `scripts/check-accepted-risks.sh`, run by the advisories workflow and by the container
      workflow's image job, fails once a date has passed.

  From 0.6.0 the SFTP client of the `dsml` connector (`russh`) is built without RSA, so the `rsa`
  crate, whose timing advisory (RUSTSEC-2023-0071) has no fixed release, stays out of the build;
  it is in `Cargo.lock` only through an optional driver nothing enables, its advisory is ignored
  in `.cargo/audit.toml` for that reason, and the advisory workflow checks that it is not built.
- **Fuzzing.** The decoders of what sources send (`pgoutput`, DirSync, syncrepl) and, from
  0.5.0, of what WebAssembly modules return are fuzzed in CI.
- **Releases.** A release is built in CI from a `v*` tag (Rocky Linux 9, and Rocky Linux 8 for
  the RHEL 8 `.rpm`), after the package lifecycle tests and the upgrade test from the previous
  release pass. Releases are tagged from 0.5.0 on (`v0.5.0`, `v0.5.1`, `v0.5.2`, `v0.5.4`,
  `v0.5.5`, `v0.6.0`, `v0.6.1`, `v0.7.0`). For 0.5.4 the release job succeeded (on its second attempt): it
  uploaded the files to the ENS licensing portal's release bucket (the **Downloads** page), then
  to the source repository's GitHub release, which holds every file (marked pre-release, with no
  notes text); the images and chart were pushed to GHCR and signed with cosign. 0.5.5, 0.6.0,
  0.6.1 and 0.7.0 were published the same way, as final releases with their notes: the bundles,
  `.deb` and `.rpm` files are on the GitHub release and the portal. The files of every release so far are
  **not GPG-signed** (no release key was set), so there is no `SHA256SUMS.asc` and no apt or dnf
  repository yet. From 0.5.5 the release job refuses to publish without the signing key, before
  it publishes anything, unless the repository variable `ALLOW_UNSIGNED_RELEASE` is `true`: 0.5.5,
  0.6.0, 0.6.1 and 0.7.0 were published unsigned that way. 0.6.1's images and chart were not
  published, and 0.7.0's chart was not (see below). 0.5.2 was published as images and a chart only, its packages having failed to
  build; there is no 0.5.3. For 0.5.1 the GitHub release held only the images' SBOMs. A release carries the x86_64
  and aarch64 bundles, `.deb` and `.rpm` (aarch64 only when the repository's arm64 runners are
  enabled, which from 0.5.0 is the default), the RHEL 8 `.rpm`, x86_64 and (from 0.5.0) aarch64 FIPS bundles, and from 0.5.0 the
  `syncd-capture` packages, with:
    - `SHA256SUMS` over every file as published, and its **GPG signature** `SHA256SUMS.asc`, made
      in a protected `release` environment that holds the key. From 0.5.0 the `.rpm` files are
      signed with the same key. Without the key the release job fails before it publishes
      anything (from 0.5.5; before, it warned and published unsigned), unless
      `ALLOW_UNSIGNED_RELEASE` is `true`: it then publishes unsigned, and its summary says so in
      bold. Verify the signature, where there is one, and the checksums before installing (see
      [Installation](install.md));
    - **CycloneDX SBOMs** of the engine, the console and (from 0.5.0) the capture agent, and from
      0.5.0 the images' SPDX SBOMs as release files too;
    - from 0.5.0, `TESTED-<version>.md`: what CI ran the release against, and what was a
      stand-in.

    Inside the bundle, `MANIFEST.sha256` lists every file, and the installer checks it. From 0.5.0
    a signed release is also published to **signed apt and dnf repositories** on GitHub Pages
    (`InRelease` and `repomd.xml.asc` signed with the release key). The packaging scripts fetch
    the pinned nfpm and check its SHA-256.
- **Container images and chart.** A `v*` tag also pushes `ghcr.io/winllc/syncd:<version>`,
  `ghcr.io/winllc/syncd-console:<version>`, their `<version>-fips` variants and the chart
  (`oci://ghcr.io/winllc/charts/syncd`). The newest published images and chart are **0.11.0's**,
  signed with cosign, the images with their SBOM
  attestations. 0.6.1's images and chart were not published: the tag's Container workflow failed
  building the amd64 binaries, so its push-and-sign job was skipped (0.6.1 changes only the host
  installer). 0.7.0's push-and-sign job pushed and signed the images, then failed uploading a
  file on GitHub's Actions storage quota, before the chart; the images' SPDX SBOMs were not
  attached to the GitHub release either. To run 0.7.0 itself, use the chart from the
  source repository at `v0.7.0`, or chart 0.6.0 with the 0.7.0 image tags, whose templates and
  values are the same (see [Installation](install.md#1-install-the-chart)). From 0.7.1 the
  images and the chart of each release are published, except 0.10.1, a tag without files. There are
  none of 0.12.0 yet.
    - **Multi-arch:** `linux/amd64` and `linux/arm64` (amd64 alone when the arm64 runners are
      off); from 0.5.0 the FIPS images too. Tagged by version only (no `latest`).
    - **Signed:** each image and the chart are signed with cosign (keyless, the release
      workflow's GitHub identity, by digest). Verify with `cosign verify` against the workflow
      identity before mirroring.
    - **SBOM:** an SPDX SBOM of each image, per platform, attached as a signed cosign
      attestation (`cosign verify-attestation --type spdxjson`).
    - **Scanned:** on every pull request CI builds the standard and FIPS images, amd64 and (with
      arm64 runners) arm64, and scans the amd64 ones, standard and FIPS, with Trivy (at 0.12.0 also
      the arm64 ones, on `main` and at a release); a fixable
      HIGH or CRITICAL finding fails the build. Accepted risks are listed in `.trivyignore`, each with its reason, who accepted
      it and until when. At 0.5.4, and still at 0.7.0, it holds one: CVE-2026-84782 (OpenSSL's
      DTLS, in the distroless base's `libssl3`, which syncd does not link), accepted until
      2026-12-08; the fix is not in the distroless image yet. 0.9.1 adds a
      second: CVE-2026-136270 (glibc passes `OUTPUT_CHARSET` on to setuid programs, in the
      base's `libc6`; the images hold no setuid program, have no shell and run as uid 65532),
      published on 2026-12-08 and accepted until 2027-01-08. 0.9.2, 0.9.3 and 0.9.4 change
      neither entry. 0.10.0 renews the first until 2027-01-13: the images' pinned base has not
      moved, so the fix is not in them yet. 0.11.0 and 0.12.0 change neither entry. The accepted-risk check (above) fails CI once either
      date has passed.
    - **Pinned:** the base images are referenced by digest, and Dependabot proposes updates.

    CI also checks that the images run as uid 65532 and that only the FIPS images accept
    `SYNCD_FIPS_MODE`, lints the chart, renders it with every production option on, and installs,
    upgrades, restarts and uninstalls it in a kind cluster (`tests/helm/kind.sh`). Mirror the
    images to your own registry and pin them by digest.

See [Releases](../releases.md) for the suite's release process.

## FIPS 140-3 and DISA STIG

See [FIPS 140-3 and DISA STIG](fips-and-stig.md) for the optional FIPS mode, what it changes, what
is not validated, and the settings a STIG deployment needs.

## Hardening checklist

- [ ] HTTPS for the console: its own certificate (`CONSOLE_TLS_CERT`, `CONSOLE_TLS_KEY`), or the
      shipped nginx configuration with `CONSOLE_LISTEN` on `127.0.0.1`; and `CONSOLE_PUBLIC_URL`
      set to the `https://` address
- [ ] `CONSOLE_TRUSTED_PROXIES` set to your proxy only
- [ ] `SYNC_DEV_MODE` unset in production
- [ ] The initial admin password changed, and further admins named rather than shared
- [ ] Single sign-on (OpenID Connect or SAML) or certificate sign-in with a role map, reviewed
      now that every matching entry adds its role, and local sign-in limited to break-glass
      accounts
- [ ] The sign-in baseline your policy asks for: the consent banner, session limits, lockout and
      password rules (`ENS_*`), and HSTS from the console or the proxy
- [ ] Role assignments scoped to the environments and engines each person works on
- [ ] Configuration approval required where more than one person designs configurations, and
      the Git branch protected when Git sync is on (a commit's author is who approval takes to be
      the version's author); a ticket pattern and pre-publish hook where change management
      requires them
- [ ] After an upgrade from 0.11.0 or earlier: the passwords, keys and secret environment values
      that designers could reach replaced, where they must not know them
      ([What a designer can reach](#what-a-designer-can-reach))
- [ ] `api.probe_paths` empty, or limited to directories of data files with no secret below them,
      and `api.assessment_drafts` off unless drafts are in use
- [ ] With accounts that matter most: `anomaly.protected` naming them, and at least two people,
      each with a certificate of their own, under `api.access.approvers`
- [ ] `CONSOLE_REVEAL_ROLES` as narrow as your policy allows (`none` if nobody needs to see values),
      and `attributes.sensitive` listing every personal-data attribute
- [ ] API tokens with the narrowest scopes, limited to an environment or engines where they can
      be, with an expiry, one per system, revoked when unused; `CONSOLE_API_SSO_CREATOR_MAX_IDLE`
      left on
- [ ] Webhooks limited with `CONSOLE_WEBHOOKS_ALLOWED_HOSTS`, and private networks left blocked
- [ ] With governance: governance administrators scoped to their part of the people where they
      can be, the console's certificate under `api.access.passwords` only if it is to reset
      passwords and unlock accounts, and the single sign-on provider checked to send `auth_time`
      (OpenID Connect) or `AuthnInstant` (SAML) on a forced sign-in, without which resets are
      refused
- [ ] The control API on loopback with mTLS (as packaged), `local_control` and `local_reveal` off,
      and the `syncd` group kept to administrators
- [ ] Nothing but reading under `api.access.read`: a client that simulates is listed under
      `operate` (from 0.11.0)
- [ ] An upgraded engine switched to strict access (`sudo syncdctl api-access strict`), and,
      where configurations must only come through the console, signed configurations required
      (`engine.require_signed_config`)
- [ ] With password synchronisation: the keys sealed (`SYNCD_PASSWORD_KEY_PASSPHRASE_FILE`, its
      file outside `/etc/syncd` and kept where a restore can find it), the engine's data directory
      readable by the engine only, the ingest listener open only to the directory servers, every
      agent bound to its source, unused agents revoked, the keys rotated now and then (once
      `syncd-capture` is at 0.12.0 on every directory server), and no `passwords.allow_cleartext`
- [ ] The master key (`/var/lib/syncd/console/master.key`) stored securely, with a copy kept
      apart from the backups
- [ ] Off-host backups to a protected destination: S3 with server-side encryption and a narrow
      bucket policy; they hold entity data, the password keys, the engine's secrets and the
      console's master key
- [ ] Source and target connections with `tls: verify_full`, `ldaps://` or `starttls: true`
- [ ] With SQL Server's Windows authentication (`auth: kerberos`): the keytab readable by the
      engine only (`root:syncd`, mode 0640), renewed when the service account's password
      changes, and `tls: verify_full` on the connection
- [ ] With DSML files across an air gap: SFTP host keys pinned, the outbox, the inbox and the
      transfer media protected (the files hold the exported attributes in clear text), signed
      packages on both sides from 0.11.0 (`transfer:`), or `require_checksums: true` on the far
      side where they are not used, and no secret attributes in publications to a `dsml` target
- [ ] The assistant left off, or its provider, what it may keep and `SYNCD_ASSISTANT_FREE_TEXT`
      decided first ([The assistant](#the-assistant))
- [ ] `api.metrics_listen` on loopback or a management network
- [ ] The console database reached over TLS when it is on another host
      (`sslmode=require` or stricter in `CONSOLE_DATABASE_URL`), and its owner role kept private
- [ ] Release signatures (once releases carry them) and checksums verified before every install
      and upgrade; image and chart signatures verified with cosign
- [ ] The control API certificates renewed before they expire (`syncdctl status` shows when)
- [ ] The audit trail sent off the host (a file collected, Splunk or syslog over TLS, or the pull
      API), and the chain verified regularly
- [ ] On Kubernetes: the images mirrored and pinned by digest, `networkPolicy.enabled`, read
      access to the namespace's Secrets restricted, and the `syncd-console` Secret backed up
