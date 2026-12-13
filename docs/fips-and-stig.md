# FIPS 140-3 and DISA STIG

This page gives the suite-wide picture: where the applications get their cryptography, what
changes in FIPS mode, the state of the license check, and which DISA STIG controls each
application implements. Each product's own page has its settings in full:

- [CertAlert](cert-alert/fips-and-stig.md)
- [Directory Services Portal](directory-services-portal/fips-and-stig.md)
- [ReadyRoom](readyroom/fips-and-stig.md)
- [RSA Operations Portal](rsa-operations-portal/fips-and-stig.md)
- [syncd](syncd/fips-and-stig.md)

!!! note "No ENS validation"
    ENS Solutions does not supply or claim a FIPS 140-3 validated cryptographic module, and none of
    the applications has been validated or certified. Whether a deployment meets FIPS 140-3
    depends on the Java runtime, the operating system and their validated modules, which you choose
    and configure.

## FIPS 140-3

### Where the cryptography comes from

No application's own code implements cryptography. TLS, certificate and revocation checking,
hashing, random numbers and the license signature check go through the Java runtime's providers
(JCA and JSSE). The Directory Services Portal's web tier uses the operating system's OpenSSL, through
nginx. The Directory Services Portal and ReadyRoom use BouncyCastle in their tests only; it is not
in their images. CertAlert's image carries it, because OpenSAML references it, and from 0.0.7
CertAlert's post-quantum module calls it directly to read algorithm identifiers and to make the
throwaway key shares of its TLS test (see [CertAlert's page](cert-alert/fips-and-stig.md)). The RSA Connector also carries RSA's Authentication Manager SDK
(`am-client`) and the WebLogic client (`wlfullclient`), which RSA supplies; what cryptography they
use is RSA's to state.

| Product | Image base | Java |
|---|---|---|
| CertAlert | Red Hat UBI 9, `ubi9/openjdk-21-runtime` | Red Hat OpenJDK 21 |
| Directory Services Portal | `ubi9/openjdk-21-runtime` (API), `ubi9/nginx-126` (web tier). The native package uses the host's Java 21 | Red Hat OpenJDK 21 |
| ReadyRoom | `ubi9/openjdk-21-runtime` | Red Hat OpenJDK 21 |
| RSA Operations Portal | `ubi9/ubi` with `java-17-openjdk-headless`, for the Portal and the Connector | Red Hat OpenJDK 17 |

**syncd** is the exception: it is written in Rust, its images are distroless rather than UBI (with `-fips`
images for amd64 and, from 0.5.0, arm64), and it takes its cryptography from rustls with aws-lc-rs (AWS-LC). A FIPS build (`-fips` in the release
file's name; the release workflow builds one for x86_64 and, from 0.5.0, aarch64, and each release since 0.5.4 carries both), installed with `--fips`, uses the AWS-LC FIPS 140-3 module and refuses to start in
FIPS mode on a standard build. The console then hashes passwords with PBKDF2-HMAC-SHA512 instead of
Argon2id, and its own HTTPS (when it serves it rather than a proxy) uses the same FIPS provider. Its license
check (from 0.5.0) verifies ECDSA P-256 through the same module, so it needs no re-signed file. Custom
functions in WebAssembly are refused in FIPS mode unless `SYNCD_FIPS_ALLOW_WASM_FUNCTIONS` is set. The optional JDBC bridge is Java and takes its cryptography from its Java runtime. See
[syncd's page](syncd/fips-and-stig.md).

**Turning FIPS mode on.** Run the images on a RHEL host with FIPS mode enabled
(`fips-mode-setup --enable`), or on an OpenShift cluster installed in FIPS mode. At start-up, Red
Hat's OpenJDK asks NSS whether the system is in FIPS mode, which follows the kernel's FIPS flag, and
if so replaces its providers with its FIPS configuration (`SunPKCS11-NSS-FIPS` over the NSS FIPS
module, with the system crypto policy). The applications need no setting of their own for this.
Running `update-crypto-policies --set FIPS` inside a container does not switch it on; the host's
FIPS mode does.

**What the applications use:**

- SHA-256 for the audit hash chain and the stored hashes of audit API tokens, and (CertAlert) the
  certificate fingerprints it shows;
- HMAC-SHA256 for the RSA Operations Portal's stored help-desk e-mail codes;
- SHA-1 only to name a certificate in an OCSP request (the CertID of RFC 6960), which is an
  identifier, not a signature;
- the runtime's `SecureRandom` for session ids, CSRF tokens, CSP nonces and API tokens;
- Ed25519 to check the license signature: see [The license check](#the-license-check).

**Key stores and trust stores** must be in a form the FIPS provider can open: in RHEL's FIPS mode,
PKCS#12 files made with approved algorithms (AES, SHA-256), or as your provider requires.

**Databases.** The release packages, and the Helm charts' embedded databases, run images that are
not built on UBI: `postgres:17.12-alpine` (CertAlert, pinned by digest from 0.0.9; 17.11 before),
`postgres:16` (ReadyRoom) and `mysql:8.4.11` (RSA Operations Portal). For a FIPS deployment, use a database server you have configured for FIPS
(with Helm, an external server). The Directory Services Portal has no database.

### TLS settings

No application sets a cipher list: the JDK's (or, for nginx, OpenSSL's) defaults and the system
crypto policy apply. Where an application sets TLS protocols, it allows TLS 1.2 and 1.3:

- CertAlert's own HTTPS (`server.ssl.enabled-protocols: TLSv1.3,TLSv1.2`);
- the Directory Services Portal's nginx in its client-certificate (`mtls`) configuration;
- the RSA Connector's HTTPS (its `server.xml`) and its TLS to Authentication Manager
  (`-Dhttps.protocols=TLSv1.3,TLSv1.2`);
- the RSA Operations Portal's outgoing TLS (`-Dhttps.protocols=TLSv1.3,TLSv1.2
  -Djdk.tls.client.protocols=TLSv1.3,TLSv1.2` in its image's and chart's `JAVA_OPTS`).

ReadyRoom sets no protocols, so the JDK's defaults apply.

| Connection | Default |
|---|---|
| Browsers | TLS at the application (its key store) or at your proxy or ingress |
| Directory | `ldaps://` in the CertAlert, Directory Services Portal and ReadyRoom templates (CertAlert's chart has no default URL). The RSA Operations Portal's optional Active Directory connection takes the URL you give |
| Mail | ReadyRoom requires STARTTLS by default. CertAlert uses STARTTLS when you set `SPRING_MAIL_PROPERTIES_MAIL_SMTP_STARTTLS_ENABLE=true`. The RSA Operations Portal's templates configure no TLS for SMTP |
| Database | RSA Operations Portal: `sslMode=REQUIRED`. CertAlert and ReadyRoom: the PostgreSQL JDBC driver's default unless you add `sslmode` to the URL (CertAlert's chart: `database.params`, for example `sslmode=verify-full`) |
| Splunk HEC and syslog | The certificate is checked against the JVM trust store. Syslog defaults to `tcp`, which is plain text; use `tls`. Syslog delivery is best effort over any protocol: see [Audit logging](audit-logging.md#sending-events-to-splunk-or-another-siem) |
| Portal to Connector (RSA) | HTTPS on 8443, with mutual TLS in new installations (an upgraded one keeps what it had) |
| RSA Connector to Authentication Manager | TLS 1.3 or 1.2, with AM's certificate checked against `trust.jks` and its host name checked |

### Options that are not FIPS-appropriate

Use these in test setups only.

| Setting | Products | What it does |
|---|---|---|
| `ENS_AUDIT_SPLUNK_INSECURE=true` | All | Skips the Splunk HEC certificate check |
| `ENS_AUDIT_SYSLOG_PROTOCOL` `udp` or `tcp` (`tcp` is the default) | All | Audit events in plain text. Use `tls` |
| `ldap://` directory URLs, without StartTLS | All | Passwords and directory data in plain text |
| `LDAP_TLS_REJECT_UNAUTHORIZED=false` | Directory Services Portal | Trusts any directory server certificate |
| `cert-alert.revocation.allow-unverified-crl` | CertAlert (**`true` by default**) | Believes a CRL whose signature could not be checked. Set `false` and configure `issuer-directory` |
| `SPRING_MAIL_PROPERTIES_MAIL_SMTP_STARTTLS_ENABLE=false`, or `SPRING_MAIL_PROPERTIES_MAIL_SMTP_SSL_TRUST` | ReadyRoom | Mail in plain text, or a mail server certificate that isn't checked |
| `CONNECTOR_HTTP_ADDRESS=0.0.0.0` with an `http://` `CONNECTOR_URL` | RSA Operations Portal | Plain HTTP between the Portal and the Connector (demo stack only) |
| `RSA_TLS_VERIFY_HOSTNAME=false` | RSA Operations Portal | The Connector accepts any certificate from AM's CA, whatever host it names |
| `GOVERNANCE_ALLOW_HTTP=true` | Directory Services Portal (from 0.0.14) | Accepts an `http://` `GOVERNANCE_URL`, the syncd governance console the portal sends group requests and its token to, where something else (a service mesh, a tunnel) is to encrypt the traffic. Without it the API refuses to start with an `http://` address other than a loopback one |
| `ENS_X509_REVOCATION=off`, `ENS_X509_REVOCATION_FAIL=open` | CertAlert, Directory Services Portal, ReadyRoom | Revoked or unchecked certificates sign in |
| A PostgreSQL URL without `sslmode=verify-full` | CertAlert, ReadyRoom | Unencrypted, or encrypted without checking the server |
| `ENS_X509_SOURCE=header` (CertAlert, ReadyRoom), or TLS ended at an ingress or edge Route in front of any product | See the setting | The browser's TLS ends at the proxy, so the proxy's cryptographic module is the one that has to be validated |

CertAlert's server-endpoint probe trusts every certificate chain on purpose: it reads and reports
the certificates a server presents, and relies on none of them.

### Not tested in FIPS mode

No application has a CI job that runs it on a Java runtime in FIPS mode. The only FIPS-mode test is
the license library's own (below). In particular:

- **RSA Operations Portal:** the RSA Authentication Manager SDK (`am-client` 8.8, and the WebLogic
  client it uses for `t3s`), and the Connector's start script, which uses `openssl` to build its
  key store;
- **ReadyRoom:** Windows (Kerberos) sign-in, and the Windows client on workstations with Windows'
  FIPS policy;
- **Directory Services Portal:** the native package on a FIPS-enabled host's own Java;
- **CertAlert:** the UnboundID LDAP SDK in its jar, used only by the demo mode;
- **every product:** the whole application, end to end, on a FIPS-enabled host.

### The license check

All four applications carry license library 1.2.0, which accepts a license's ECDSA P-256
signature when the runtime has no Ed25519, as Red Hat's OpenJDK in FIPS mode does not. The check
goes through the runtime's FIPS provider.

!!! warning "Get a re-signed license before moving to FIPS mode"
    A license issued before ENS Solutions enabled P-256 signing carries only the Ed25519 signature,
    so on a FIPS-enabled host it is refused and the application is **unlicensed**. Ask ENS
    Solutions for a re-signed file of the same license and upload it first. Don't work around it
    with `-Dcom.redhat.fips=false`: that takes the whole JVM out of FIPS mode.

The details, and the results of the library's FIPS tests, are in
[Licensing → FIPS 140-3](licensing.md#fips-140-3).

## DISA STIG

All four applications implement the same ENS platform baseline: a notice-and-consent banner,
session limits, security headers, an audit trail, and (where certificates sign in) revocation
checking. Most of it is on by default. The settings that need a decision are below; each
product's page has the full table.

| Control | CertAlert | Directory Services Portal | ReadyRoom | RSA Operations Portal |
|---|---|---|---|---|
| Notice and consent banner (`ENS_CONSENT_BANNER_ENABLED`, off by default) | Yes | Yes | Yes | Yes |
| Idle, administrator idle and absolute timeouts, sessions per user (`ENS_SESSION_*`: `30m`, the idle value, `12h`, no limit) | Yes | Yes | Yes | Yes |
| Failed sign-in lockout | The directory's password policy | `LOGIN_MAX_FAILURES` (8) in `LOGIN_LOCKOUT_WINDOW` (15m), plus the directory's own; from 0.0.14 also a limit on sign-in attempts per client address, whatever the user name: 30 a minute in the API (`LOGIN_RATE_LIMIT_PER_MINUTE`) and 60 in the web tier (`WEB_SIGN_IN_LIMIT_PER_MINUTE`) | The directory's password policy, plus, from 0.0.11, a limit on failed password sign-ins a minute: 30 per client address and 5 per user name (`application.login.address-failures-per-minute`, `application.login.username-failures-per-minute`) | Authentication Manager's lockout policy, plus the Portal's rate limits and backoff (`rsa.rate-limit.*`) |
| Client-certificate revocation checking (`ENS_X509_REVOCATION`, off by default) | Yes | Yes | Yes | Not applicable: SecurID sign-in |
| Allowed certificate issuers (`ENS_X509_ALLOWED_ISSUERS`) | Yes | Yes | Yes | Not applicable |
| Security headers, CSRF protection (`ENS_CSP_REPORT_ONLY` must stay `false`) | Yes | Yes | Yes | Yes |
| Secure session cookie behind a TLS proxy (`ENS_COOKIE_SECURE`) | Yes | Yes | Yes | Yes |
| Hash-chained audit trail, forwarded to a SIEM ([Audit logging](audit-logging.md)) | Yes | Yes | Yes | Yes |
| Prometheus metrics on a separate management port (`MANAGEMENT_SERVER_PORT`) | Yes | Yes | Yes | Yes |
| Helm chart: non-root, read-only root file system, no capabilities | Yes | Yes | Yes | Yes |

syncd implements part of this baseline. From 0.4.0 its audit trail is the ENS one, with the
`ENS_AUDIT_*` settings and SIEM outputs. From 0.5.0 its console also takes a notice-and-consent banner
(`ENS_CONSENT_BANNER_ENABLED`), sessions per account and an administrators' idle limit
(`ENS_SESSION_MAX_PER_USER`, `ENS_SESSION_ADMIN_IDLE_TIMEOUT`), lockout and password rules
(`ENS_LOCKOUT_*`, `ENS_PASSWORD_*`), HSTS (`ENS_HSTS_*`) and X.509 (CAC/PIV) sign-in with revocation
checking (`ENS_X509_*`, with `ENS_X509_CA_FILE` rather than an issuer list). Those names were chosen in
syncd and not yet compared with the other applications', and syncd has no `ENS_CSP_REPORT_ONLY` or
`ENS_COOKIE_SECURE`. Its console keeps its own classification banners and idle (30 minutes) and
absolute (12 hours) session limits, and its services run as hardened systemd units or in a hardened
Helm chart; [its page](syncd/fips-and-stig.md) maps them to the STIG.

Settings worth fixing for every STIG deployment:

- `ENS_CONSENT_BANNER_ENABLED=true` (the standard DoD text is the default);
- `ENS_SESSION_ADMIN_IDLE_TIMEOUT=15m` and `ENS_SESSION_MAX_PER_USER=3` are the suggested values;
- `ENS_X509_REVOCATION` set to `ocsp`, `crl` or `ocsp-then-crl` wherever certificates sign in, with
  `ENS_X509_REVOCATION_FAIL=closed`;
- `ENS_COOKIE_SECURE=true` whenever TLS ends at a proxy;
- the audit trail forwarded to your SIEM, and `ENS_AUDIT_RETENTION_DAYS` set to your policy;
- the management port kept off every ingress, route and published port.

### Supply chain

| Product | Images and chart signed with cosign | SPDX SBOM | CI vulnerability scan (Trivy) | Release download |
|---|---|---|---|---|
| CertAlert | Yes, on release tags, from 0.0.5 by the digest the registry reports; the image also carries a build-provenance attestation | In the download, and attested on the image | Yes; from 0.0.9 also the operating-system packages of the bundled PostgreSQL image | `SHA256SUMS`, signed with GPG when the release key is set (no release so far: see [Releases](releases.md#checksums-not-signed-so-far)) |
| Directory Services Portal | Yes, on release tags | In the download, and attested on the images | Yes; from 0.0.14 also the API's Java libraries on every push to `main`, every pull request and weekly | `SHA256SUMS`, signed with GPG when the release key is set (no release so far) |
| ReadyRoom | Yes, on release tags | In the download, and attested on the image | Yes; from 0.0.13 also a weekly scan of the application's libraries | `SHA256SUMS`, signed with GPG when the release key is set (no release so far) |
| RSA Operations Portal | Yes, on release tags (both images) | In the download, and attested on the images | Yes, both images | `SHA256SUMS`, signed with GPG when the release key is set (no release so far) |
| syncd | Yes, on release tags (images keyless, from the workflow) | SPDX attested on the images; CycloneDX files in the release | Yes, plus `cargo-audit` and `cargo-deny` | `SHA256SUMS`, signed with GPG when the release key is set (no release so far) |

Each scan fails the build on a HIGH or CRITICAL vulnerability that has a fix; accepted risks are
listed in the repository's `.trivyignore`, each with its reason and a review date. From
CertAlert 0.0.9 and syncd 0.10.0, CI also fails once an accepted risk's date has passed, until
someone renews it with a reason or removes it. For the RSA
Operations Portal this includes the Connector image. Its accepted risks, all due for review by
2027-04-18, are the Spring Framework 3.2 and Spring Security 3.2 findings that the RSA
Authentication Manager SDK requires, and the commons-compress 1.19 shaded inside the SDK's
`jython-standalone.jar`, which the Connector never loads.

The download's `SHA256SUMS.asc` exists only when ENS's release signing key is set on the
product's repository; without it the checksums are published unsigned, as every release so far
has been. CertAlert 0.0.3 and 0.0.4
have no download, and their images on `ghcr.io` are unsigned: use 0.0.5 or later. How to check the
signatures is in [Releases and downloads](releases.md#verifying-the-images-and-the-chart).
