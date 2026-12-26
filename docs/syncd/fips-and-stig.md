# FIPS 140-3 and DISA STIG

This page says what syncd relies on for FIPS 140-3, how its optional FIPS mode is turned on and
what it changes, what has not been tested or validated, and which settings a DISA STIG
deployment needs. It describes syncd 0.8.1 (tag `v0.8.1`, commit `f102341`) and 0.9.0 (tag
`v0.9.0`, commit `4a9a6ab`); 0.7.1, 0.8.0 and 0.8.1 change nothing on it, nor do 0.9.1 (tag
`v0.9.1`, commit `7919791`), 0.9.2 (tag `v0.9.2`, commit `fb61cab`) and 0.9.4 (tag `v0.9.4`,
commit `d124a62`). 0.10.0 (tag `v0.10.0`, commit `987581d`) changes nothing
in FIPS mode, and adds STIG-relevant behaviour that needs no setting (see
[DISA STIG settings](#disa-stig-settings)). 0.9.3 (tag `v0.9.3`, commit `5379f8b`) adds Windows
authentication (Kerberos) for SQL Server connections, whose cryptography runs in the system's
Kerberos library, not in the FIPS module: an engine in FIPS mode refuses `auth: kerberos` (see
[What changes in FIPS mode](#what-changes-in-fips-mode)). The engine links that library in every
build, the FIPS bundle's and the FIPS images' included, so a host that runs the FIPS bundle needs
it installed (`libgssapi-krb5-2`, `krb5-libs`) even though FIPS mode never signs in with it.
0.9.3 also moves `p521` to 0.14.1 (RUSTSEC-2026-0662), which only the SSH client of the `dsml`
connector uses, and SFTP is refused in FIPS mode. 0.9.0's keyed hashes (`hmac_sha256()`, the
identity ledger's fingerprint: HMAC-SHA256) and the console's signed approvals of correlation
decisions (ECDSA P-256, with the configuration signing key) use the same cryptography module as
the rest of syncd; its registry resolvers connect to SQL Server with the same TLS settings as a
SQL Server source. 0.5.5 changes no
cryptography; 0.6.0 adds the `dsml` connector for air gaps, whose SFTP access is refused in FIPS
mode (see [Engine to an SFTP server](#what-syncd-relies-on)); 0.6.1's installer finishes a FIPS
installation with a FIPS build only. 0.7.0 adds governance, password reset and unlock, and SQL,
REST and SDK connector targets, with no cryptography of its own and no new cryptographic
dependency: their connections use rustls on the process provider, the reset links' tokens are
made and hashed as session tokens are, and a reset is sealed in the same HPKE envelope as a
self-service change (see the table below). None of it has been run in FIPS mode. The suite-wide picture is in
[FIPS 140-3 and DISA STIG](../fips-and-stig.md).

0.10.2 (tag `v0.10.2`, commit `021e3bd`) changes nothing on this page. 0.11.0 (tag `v0.11.0`,
commit `feca3d6`, the latest release published) and 0.12.0 (commit `aab2c74`, not yet tagged or
published at the time of writing, 26 December 2026) change nothing in the FIPS build, in how FIPS
mode is turned on or in what it refuses, and move no third-party dependency. What they add uses
the same module:

- **Signed DSML packages** (from 0.11.0; see [Air-gapped synchronisation](air-gap.md#signed-packages))
  are signed and verified with ECDSA P-256 and SHA-256. P-256 is the only kind of key accepted: a
  trusted key of another kind is refused at the start, naming its file. Packages are signed, not
  encrypted. In FIPS mode they go through a mounted directory, since `sftp://` is refused there.
- **The assistant** (from 0.12.0, off unless you set it up; see [The assistant](assistant.md)) makes
  the console call one more service. A STIG deployment has something to decide about it: see
  [The assistant in a STIG deployment](#the-assistant-in-a-stig-deployment).
- **The throw-away passwords of new Entra ID users** (from 0.12.0) come from the engine's random
  source, the FIPS module's in a FIPS build. Up to 0.11.0 they were derived another way, seeded by
  the operating system; no weakness was shown. When the random source fails, the user is not
  created and the write is reported as failed.

None of these has been run in FIPS mode either.

!!! note "No ENS validation"
    ENS Solutions does not supply or claim a FIPS 140-3 validated cryptographic module, and
    syncd has not been validated or certified. syncd's FIPS build links the AWS-LC FIPS
    module; its validation status is AWS's to state. Whether a deployment meets FIPS 140-3
    depends on that module, the operating system, the TLS proxy and the database server you
    choose and configure.

## FIPS 140-3

### What syncd relies on

syncd is written in Rust and does not use the operating system's OpenSSL or a Java runtime.
Its cryptography goes through **aws-lc-rs**, AWS's Rust binding of AWS-LC, in both programs:

- **TLS** is rustls with the aws-lc-rs provider. `engine/crates/crypto` installs one provider
  for the whole process at startup, and the control API (server and client), the console's
  connections to engines and to the OpenID Connect provider, the connectors and, from 0.5.0, the
  clients of Vault, AWS and Azure (secrets and KMS) are built on it. The capture agent
  (`syncd-capture`, from 0.5.0) installs the same provider.
- **Hashing, encryption and randomness** in the console also use aws-lc-rs: SHA-256 for
  session tokens, API tokens, the audit hash chain, PKCE challenges and explorer search digests,
  and from 0.7.0 password reset links' tokens;
  HMAC-SHA256 for webhook and pre-publish hook signatures; AES-256-GCM for envelope encryption
  under the master key; PBKDF2-HMAC-SHA512 for local passwords in FIPS mode; random bytes for
  tokens, signing secrets, salts, keys and generated passwords.
- **Password synchronisation** in the engine uses aws-lc-rs too: P-256 key generation and
  ECDH, HKDF-SHA256 (built from aws-lc-rs's HMAC-SHA256) and AES-256-GCM for the HPKE envelopes;
  the agent CA's and agents' certificates are made with `rcgen` on aws-lc-rs; enrollment tokens
  are hashed with SHA-256. From 0.4.1 the password key and the agent CA's key can be sealed at
  rest with PBKDF2-HMAC-SHA256 and AES-256-GCM, from aws-lc-rs too. See
  [HPKE in FIPS mode](#hpke-in-fips-mode).
- **S3 backups** are signed with SigV4 (SHA-256 and HMAC-SHA256 from aws-lc-rs) by syncd's own
  client, over rustls on the process provider.
- **ID token signatures** (single sign-on) are checked by `jsonwebtoken` on its aws-lc-rs
  backend. Only asymmetric algorithms are accepted (RSA, RSA-PSS, ECDSA P-256 and P-384,
  EdDSA).
- **From 0.5.0, signatures of the console's own making and checking** go through aws-lc-rs
  too: SAML response signatures (RSA and ECDSA with SHA-256 or better; SHA-1 refused; the XML
  canonicalization around them is the console's own code), the certificate path of a
  certificate sign-in (rustls-webpki with the process provider's algorithms, no SHA-1) and its
  OCSP and CRL signatures, the configuration signing key (ECDSA P-256), the **license file's
  signature** (ECDSA P-256 with SHA-256, verified offline, so the license check works in FIPS
  mode), and the Entra ID and SCIM client assertions (RSA or P-256). OCSP requests name the
  certificate by SHA-1 hashes of its issuer's name and key, as RFC 6960 has it: an identifier, not
  a signature.

The **FIPS build** turns on the `fips` feature (`aws-lc-fips-sys` 0.14.3, which needs CMake and
Go to build). The FIPS module is then linked into the whole process. ADR-0006 in the source
repository records the decision.

| Connection or operation | Notes |
|---|---|
| Browsers to the console, the console's own HTTPS | With `CONSOLE_TLS_CERT` and `CONSOLE_TLS_KEY`, the console terminates TLS itself, with rustls on the process provider (TLS 1.2 and 1.3): in FIPS mode, the FIPS module and its approved cipher suites. The certificate's key is generated outside syncd (by your CA, certbot or cert-manager) |
| Browsers to the console, through a proxy | TLS ends at your proxy. With the shipped nginx configuration, that is nginx with the host's OpenSSL (TLS 1.2 and 1.3), not syncd's module: validate the proxy, or the host's OpenSSL in FIPS mode. On Kubernetes, it is your ingress controller's TLS |
| Console to engine (control API) | mTLS through rustls on the process provider, on loopback in the packaged layout |
| Console to its PostgreSQL | `sqlx` with rustls on aws-lc-rs, when `CONSOLE_DATABASE_URL` asks for TLS. The packaged `--local-database` setup uses the local Unix socket, with no TLS |
| Console to the OpenID Connect provider, a SAML metadata URL | rustls on the process provider |
| Console to the assistant's model provider (from 0.12.0, only when it is configured) | rustls on the process provider (TLS 1.2 and 1.3), HTTPS only, trusting the Mozilla root set and `SYNCD_ASSISTANT_CA_FILE`. No proxy is used and no redirect followed. The provider's own cryptography is outside syncd |
| Console to OCSP responders and CRL distribution points (certificate sign-in) | Plain HTTP by design; the answers' signatures are checked with aws-lc-rs |
| Browsers' client certificates (certificate sign-in, direct mode) | The console's own HTTPS asks for them; the path is validated at sign-in with rustls-webpki on the process provider. In proxy mode the proxy's TLS takes the certificate: validate the proxy |
| Engine and console to Vault, AWS Secrets Manager and KMS, Azure Key Vault (from 0.5.0) | rustls on the process provider; SigV4 and the Azure client assertion from aws-lc-rs |
| Console to webhook receivers, the pre-publish hook, Splunk HEC, a syslog server over TLS, the mail server (STARTTLS) | rustls on the process provider |
| Console to its Git repository | **Not syncd's module**: the `git` and `ssh` programs of the host, or of the console image (Debian's), with their own TLS and SSH cryptography |
| Engine to sources and targets | rustls with aws-lc-rs for PostgreSQL, MySQL and MariaDB, SQL Server, MongoDB, LDAP and Active Directory, SCIM 2.0 and Entra ID (Microsoft Graph), and an `https://` JDBC bridge, when TLS is configured for them; from 0.7.0 the same for SQL tables and REST services as targets |
| Engine to a connector written with the SDK (`external`, from 0.7.0) | gRPC over rustls on the process provider, with the connector's CA (`ca_file`) and optionally a client certificate (mutual TLS). A remote endpoint needs TLS and a token or a client certificate; the connector's own TLS is outside syncd |
| Console to ticket systems (ServiceNow, Jira, a webhook receiver), the RSA operations portal and CertAlert, and governance webhooks (from 0.7.0) | rustls on the process provider, through the webhook sender's HTTP client |
| Engine to S3, and to the HA lease's PostgreSQL | rustls on the process provider |
| Engine to an SFTP server (the `dsml` connector, from 0.6.0) | **Refused in FIPS mode**: the SSH client (`russh`) takes part of its cryptography from aws-lc-rs and the rest from RustCrypto crates, so the SSH transport's ciphers are not the validated module's, and an `sftp://` location is refused. Use a mounted directory there (NFS, SMB, the appliance's share). The files' SHA-256 checksums come from aws-lc-rs. See [Air-gapped synchronisation](air-gap.md) |
| Engine to SQL Server with Windows authentication (`auth: kerberos`, from 0.9.3) | **Refused in FIPS mode**: the Kerberos sign-in goes through the system's GSSAPI library (MIT krb5's `libgssapi_krb5`), which encrypts and checksums the tickets in `libk5crypto`, outside the FIPS module. An engine started with `--fips` refuses a configuration with `auth: kerberos` at start, and an applied one (`auth: kerberos is not available with --fips`). Sign in with a SQL Server login over `tls: verify_full` there |
| Capture agents to the engine's ingest listener, and HA snapshot pulls | Mutual TLS through rustls on the process provider. The `syncd-capture` agent in the FIPS bundle takes `--fips` (or `SYNCD_FIPS=true`: not `SYNCD_FIPS_MODE`, which the engine and the console read) |
| The capture hooks (OpenLDAP overlay, 389 DS plugin, Windows filter) | No cryptography: they hand the clear password to the agent on the same host, over a Unix socket (a named pipe on Windows) |
| Control API certificates | Issued by `syncdctl` at install time and by `syncdctl renew-certs` with the host's `openssl` command (ECDSA P-256 keys); on Kubernetes, by the Helm chart with Helm's own Go cryptography (ECDSA P-256 keys since chart 0.4.0). Either way, key generation happens outside syncd's module |
| The agent CA, agents' and the ingest listener's certificates | Generated by the engine with `rcgen` on aws-lc-rs (P-256): in FIPS mode, the FIPS module. An agent's key is generated by the agent (`syncd password agent enroll`, the same code) |
| Local account passwords | Argon2id normally; PBKDF2-HMAC-SHA512 (210 000 iterations) in FIPS mode |
| SHA-256 | Session and API tokens and enrollment tokens (only their hash is stored), the audit chain, PKCE, search digests, the export file and backup checksums, from 0.6.0 the DSML files' checksums, and from 0.7.0 password reset links' tokens (only their hash is stored) |
| HMAC-SHA256 | Webhook and pre-publish hook signatures (`X-Syncd-Signature`), SigV4 for S3, AWS Secrets Manager and KMS |
| AES-256-GCM | Stored secrets (engine client keys, webhook URLs and secrets, secret environment values, the configuration signing key), under the master key; the HPKE envelopes of password changes, and from 0.7.0 of password resets (an HPKE `info` of their own); the sealed password keys (from 0.4.1) |
| ECDSA P-256 with SHA-256 | From 0.5.0: the console's configuration signatures and the engine's check of them; the license's signature; from 0.11.0 the signatures of DSML packages and the console's signed approvals of registry decisions |
| PBKDF2-HMAC-SHA256 | From 0.4.1, the key that seals the password key and the agent CA's key at rest, derived from `SYNCD_PASSWORD_KEY_PASSPHRASE_FILE`'s passphrase (600,000 iterations, a random 16-byte salt) |
| ECDH P-256, HKDF-SHA256 | The HPKE key encapsulation and key schedule of password changes |

Non-security hashing is unaffected by FIPS mode: the engine detects record changes with xxh3.

### Turning FIPS mode on

FIPS mode needs **both** a FIPS build **and** the runtime switch. The host's own FIPS mode
(`fips-mode-setup --enable`) does not switch syncd on: syncd does not read the kernel's FIPS
flag.

1. **Get a FIPS build.** From 0.4.0 a release carries an x86_64 FIPS bundle
   (`syncd-<version>-linux-x86_64-fips.tar.gz`), and from 0.5.0 an aarch64 one too
   (`syncd-<version>-linux-aarch64-fips.tar.gz`); the images have `<version>-fips` variants, from
   0.5.0 for `linux/amd64` and `linux/arm64` (the arm64 ones only while the repository's arm64
   runners are on). Releases are tagged from 0.5.0 on (`v0.5.0`, `v0.5.1`, `v0.5.2`, `v0.5.4`,
   `v0.5.5`, `v0.6.0`, `v0.6.1`, `v0.7.0`). For 0.5.4, 0.5.5, 0.6.0, 0.6.1 and 0.7.0 the x86_64
   and aarch64 FIPS bundles were built and are on the ENS licensing portal's **Downloads** page
   and the source repository's GitHub release, unsigned like the other files (no
   `SHA256SUMS.asc`: check them against `SHA256SUMS`). FIPS images are pushed to GHCR and signed
   with cosign; the newest release published there is 0.11.0 (see
   [Getting the release](install.md#getting-the-release)). There is nothing of 0.12.0 yet. 0.7.0's
   Helm chart was not published. 0.6.1's images were not published (its
   Container workflow failed building the amd64 binaries), and 0.6.1 changes only the host
   installer. 0.5.2 has FIPS images but no FIPS
   bundles (its packages failed to build). When the build you need is not there, build it
   yourself:

    ```sh
    scripts/package.sh --fips                      # bundle, .deb and .rpm, with -fips in the name
    deploy/packaging/build.sh --fips --packages    # the same, called directly
    docker build -f deploy/container/Dockerfile --target engine \
      --build-arg FEATURES=syncd/fips,syncd-console/fips -t syncd:0.7.0-fips .   # the FIPS image
    ```

    The bundle carries a `FIPS` marker file and, from 0.5.0, a FIPS build of the capture agent
    (`bin/syncd-capture`). There is no FIPS `.deb` or `.rpm` on a release (they would have the
    standard package's name); the `syncd-capture` packages are standard builds too.

2. **Install** with `--fips`:

    ```sh
    sudo ./install.sh --local-database --fips     # or: sudo syncdctl install ... --fips
    ```

    The installer refuses `--fips` on a build without the marker. It writes
    `SYNCD_FIPS_MODE=true` to both `/etc/syncd/engine.env` and `/etc/syncd/console.env`. Upgrades
    keep it. From 0.6.1 an installation that did not finish (the installer run again, or
    `syncdctl register`) is finished with the installer's own release, and an installation for
    FIPS mode (`SYNCD_FIPS_MODE=true` in `engine.env`) only with a FIPS build: a standard bundle's
    installer refuses it ("finish it with a FIPS build of syncd").

3. **Or set it by hand** on an existing FIPS build: `SYNCD_FIPS_MODE=true` in both files (or
   `--fips` on `syncd` and `syncd-console`), then restart both services. The `syncd` command
   line reads `engine.env` too, so its commands run in the same mode.
4. **The capture agent** on a directory server, from the FIPS bundle, takes `--fips` or
   `SYNCD_FIPS=true` (its own variable, not `SYNCD_FIPS_MODE`).
5. **On Kubernetes**, use the `-fips` image tags for both components and set
   `SYNCD_FIPS_MODE=true` in `engine.env` and `console.env` in the chart's values. The standard
   images refuse the variable at startup.

At startup each program installs its provider:

- On a standard build, FIPS mode is a startup error ("FIPS mode requested, but this is not a
  FIPS build"). There is no silent fallback.
- On a FIPS build, the provider must report that it runs in FIPS mode, or startup fails ("the
  provider does not report FIPS operation").

`syncd status` shows `fips on` or `fips off`, as does the console's engine status
(`fips_mode`), and `GET /api/v1/system` says whether the console runs in FIPS mode.

!!! warning "The configuration setting in ADR-0006 does not exist"
    ADR-0006 and the plan describe a configuration setting `security.fips_mode = true`. The
    code has no such setting: FIPS mode is the `--fips` flag or `SYNCD_FIPS_MODE=true`, as
    above.

### What changes in FIPS mode

| Area | Standard | FIPS mode |
|---|---|---|
| TLS provider | aws-lc-rs default provider | The FIPS provider; a test checks that every cipher suite it enables is FIPS-approved (so no ChaCha20-Poly1305) |
| New local passwords | Argon2id | PBKDF2-HMAC-SHA512, 210 000 iterations |
| Existing Argon2id hashes | Accepted | **Refused**: those accounts cannot sign in until their password is reset |
| PBKDF2 hashes | Accepted | Accepted |
| Single sign-on accounts | | Unaffected: they have no local password |
| Password synchronisation, webhooks, API tokens, backups, SAML and certificate sign-in, signed configurations, the license check | aws-lc-rs | The same algorithms, from the FIPS module |
| SQL Server's Windows authentication (`auth: kerberos`, from 0.9.3) | Allowed | **Refused**: the engine does not start with such a configuration, and an applied one is not taken (the previous configuration is put back). Use a SQL Server login with `tls: verify_full` |
| Custom functions in WebAssembly (from 0.5.0) | Allowed | **Refused** (a configuration whose packages carry a module does not validate, and the console refuses the upload), unless `SYNCD_FIPS_ALLOW_WASM_FUNCTIONS=true` (or `--fips-allow-wasm-functions`) on both the engine and the console. See [Custom functions in WebAssembly](rules.md#custom-functions-in-webassembly). A module's own code runs outside the validated module and could carry cryptography of its own; allow them only for modules that do no security-relevant cryptography. Modules get no host functions either way |

**Switching an existing installation to FIPS mode** therefore needs local passwords reset. Before
switching, make sure an admin will be able to get in:

```sh
sudo runuser -u syncd-console -- env -C / \
  $(sudo grep -E '^[A-Za-z_][A-Za-z0-9_]*=' /etc/syncd/console.env) \
  CONSOLE_DATA_DIR=/var/lib/syncd/console \
  /opt/syncd/current/bin/syncd-console --fips admin reset-password --user admin
```

The one-time password it prints is hashed with PBKDF2, and must be changed at the first sign-in
(from 0.5.5 within 7 days, as every one-time password an administrator issues).
That admin can then reset the other local accounts (**Users** → Reset password).

### What is not validated or tested

!!! warning "Not tested in FIPS mode"
    - **syncd itself.** The CI `fips` job builds the FIPS module and runs the crypto crate's
      tests (`cargo test -p syncd-crypto --features fips`): the provider reports FIPS
      operation and enables only approved cipher suites. The release workflow checks that the
      FIPS bundle's `syncd` accepts `SYNCD_FIPS_MODE=true`, and the image workflow that the FIPS
      images accept it and the standard ones refuse it (from 0.5.0 also the FIPS bundle's
      capture agent, and the aarch64 bundle and arm64 binaries). No end-to-end suite runs the
      engine or the console as a FIPS build: no connector (the `dsml` connector's directory
      access included, and from 0.7.0 the SQL, REST and SDK connector targets), password
      synchronisation (from 0.7.0 reset and unlock included), signed DSML packages
      (from 0.11.0), the assistant (from 0.12.0), governance and its grants, webhook, backup, HA pair, SAML or certificate sign-in, license check or WebAssembly
      function is tested in FIPS mode. A unit test checks
      that an `sftp://` location is refused in FIPS mode.
    - **The aarch64 FIPS bundle and the arm64 FIPS images** were new in 0.5.0. They are built by
      the release workflows (0.5.4 to 0.7.0 have aarch64 FIPS bundles, and 0.6.0 and 0.7.0 arm64
      FIPS images), with the startup checks above and nothing more.
    - **Argon2id** comes from the `argon2` crate, not from AWS-LC. It is not used in FIPS mode.
    - **The XML canonicalization of SAML, and the DER parsing of OCSP responses and CRLs**, are
      the console's own code around the module's primitives, outside the module's validation.

Outside syncd, and outside what it can vouch for:

- **nginx** or an ingress controller, when one terminates browsers' TLS;
- the certificate tooling that generates the console's own HTTPS key, and **Helm**, which
  generates the control API's keys on Kubernetes;
- the **distroless base image** (Debian 12's glibc and C++ runtime), which takes no part in
  syncd's cryptography;
- **PostgreSQL**, the console's database server;
- the **JDBC bridge** (Java) and a **Debezium Server** sidecar (Java), when used: their
  cryptography is the Java runtime's;
- the **host's `openssl`**, which generates the control API's keys at install time;
- **`git` and `ssh`**, which Git sync runs for the console;
- the **directory servers** and their capture hooks (C code that does no cryptography), and the
  **Windows password filter**, which is compile-checked only;
- **Vault, AWS and Azure**, at the far end of the secret and KMS clients;
- from 0.9.3, the **system's Kerberos library** (MIT krb5), which SQL Server's Windows
  authentication uses outside FIPS mode, and the Active Directory domain controllers it gets
  tickets from;
- a **TLS proxy** that takes browsers' client certificates for certificate sign-in in proxy
  mode;
- from 0.12.0, the assistant's **model provider**, when one is configured;
- **S3's server-side encryption**, and the mail, Splunk, syslog and webhook receivers at the far
  end of the console's connections.

### HPKE in FIPS mode

Password changes travel and wait sealed with HPKE (RFC 9180, base mode): DHKEM(P-256,
HKDF-SHA256), HKDF-SHA256, AES-256-GCM. syncd implements the HPKE construction itself
(`engine/crates/password`) from aws-lc-rs primitives, so in a FIPS build every primitive (P-256
key generation and ECDH, HMAC-SHA256 under HKDF, AES-256-GCM, random numbers) comes from the FIPS
module. The construction around them is syncd's own code, checked against the RFC 9180 test
vector; it is not part of the module's validation, and it has not been tested in FIPS mode. The
same holds for the self-service requests the console seals, and for what the `syncd-capture`
agent seals on a directory server.

From 0.4.1 the engine's password key and the agent CA's key can be sealed at rest with a
passphrase (`SYNCD_PASSWORD_KEY_PASSPHRASE_FILE`): PBKDF2-HMAC-SHA256 with 600,000 iterations
derives an AES-256-GCM key, both FIPS-approved algorithms and both from aws-lc-rs, so from the
FIPS module in a FIPS build. The sealed-file format around them is syncd's own code, and like the
rest it has not been tested in FIPS mode. Without a passphrase the keys are stored in the clear,
protected by their file mode (0600) only, and backups carry them as they are; choose a long
random passphrase, since its strength bounds the keys'. From 0.5.0 the passphrase can be
changed (`syncd password rekey`), wrapped by a KMS key (`SYNCD_PASSWORD_KEY_PASSPHRASE_KMS`),
and the password key and the agent CA rotated (`syncd password rotate-key`,
`rotate-agent-ca`). See [Security](security.md#password-synchronisation) and
[Password synchronisation](password-sync.md).

### Options that are not FIPS-appropriate

| Setting | Default | Why | Instead |
|---|---|---|---|
| `tls: disable` on a PostgreSQL, MySQL, SQL Server or MongoDB connector | **`disable`** | Credentials and data in plain text | `tls: verify_full`, with `ca_file` for a private CA |
| `tls: require` on those connectors | | Encrypted, but the server is not checked | `tls: verify_full` |
| `ldap://` without `starttls: true` | | Bind passwords and directory data in plain text | `ldaps://`, or `starttls: true` (with `connection.ca_file` for a private CA, from 0.5.0) |
| `passwords: { allow_cleartext: true }` (from 0.5.0) | off | Synchronised passwords sent to an LDAP directory on another host in plain text | TLS to every directory that takes passwords |
| The control API on loopback without `api.tls`, especially with `api.local_control` or `api.local_reveal` | Packaged: mTLS on loopback | Commands and sensitive values in plain text, to any local account | `api.tls` (as packaged), or `api.control_socket` |
| `api.access` in compatible mode (from 0.5.0) | New installs strict; upgraded installs compatible | Every certificate of the control API's CA may apply a configuration and set passwords | `sudo syncdctl api-access strict`, and signed configurations |
| `api.metrics_listen` beyond loopback | off | Plain HTTP | Loopback, a management network, or a TLS proxy |
| A JDBC bridge at `http://` | | Database credentials and rows in plain text (allowed on loopback only) | `https://` with `ca_file` |
| A Debezium sink listener | | Plain HTTP, with the token in the URL path | Keep it on loopback |
| `CONSOLE_DATABASE_URL` to another host without `sslmode=require` (or stricter) | | Console data, including password hashes and the audit log, in plain text | TLS to a PostgreSQL server you have configured for FIPS |
| The console on plain HTTP beyond loopback, with no certificate of its own and no TLS proxy | Packaged: `127.0.0.1` | Session cookies and passwords in plain text (browsers also drop the `Secure` cookie) | `CONSOLE_TLS_CERT` and `CONSOLE_TLS_KEY`, or a TLS proxy |
| `SYNC_DEV_MODE=true` | off | `admin`/`admin`, cookies without `Secure`, the password change skippable | Leave it off |
| `ENS_AUDIT_SPLUNK_INSECURE=true` | off | The audit trail sent to Splunk without checking its certificate | A certificate the public roots trust, or a TLS proxy |
| `ENS_AUDIT_SYSLOG_PROTOCOL` `udp` or `tcp` | `tcp` | The audit trail in plain text | `tls` |
| `CONSOLE_SMTP_STARTTLS=false` | on | Report mail and the mail account's password in plain text | STARTTLS (the default), or `CONSOLE_SMTP_IMPLICIT_TLS=true` |
| `ENS_X509_REVOCATION_FAIL_OPEN=true`, or `ENS_X509_REVOCATION=none` | off; `ocsp,crl` | Certificates whose revocation is unknown, or not checked, are accepted | Leave both at their defaults; mirror the CRLs (`ENS_X509_CRL_URL`) where responders cannot be reached |
| `SYNCD_FIPS_ALLOW_WASM_FUNCTIONS=true` (from 0.5.0) | off | WebAssembly modules run code outside the validated module | Leave it off, or allow only reviewed modules that do no security-relevant cryptography |
| Git sync (`CONSOLE_CONFIG_GIT_URL`) | off | TLS or SSH by the host's `git` and `ssh`, outside syncd's module | Configure the host's OpenSSL and OpenSSH for FIPS, or publish without Git sync |
| A `dsml` connector at an `sftp://` location (from 0.6.0) | | SSH ciphers outside the validated module; refused in FIPS mode | A mounted directory (NFS, SMB, the transfer appliance's share), with its own transport configured for FIPS |
| `auth: kerberos` on a SQL Server connection (from 0.9.3) | `password` | Kerberos cryptography in the system's library, outside the validated module; refused in FIPS mode | A SQL Server login (`user`, `password`) over `tls: verify_full` |
| `SYNCD_ASSISTANT_ENABLED=true` (from 0.12.0) | off | The console sends to a model provider whose cryptographic module, storage and authorization are not syncd's | Leave it off, or use a provider your authorization covers ([below](#the-assistant-in-a-stig-deployment)) |

### The license check in FIPS mode

From 0.5.0 syncd checks a signed license file (see [Licensing](licensing.md)). The check is
offline: the license's signature is ECDSA over P-256 with SHA-256, verified against public keys
compiled into the release, through aws-lc-rs, so in a FIPS build it is the FIPS module that
verifies it and the check works in FIPS mode the same way as outside it. Nothing about licensing
changes in FIPS mode. The check has not been run in FIPS mode end to end.

## DISA STIG settings

From 0.5.0 the console has the ENS platform baseline's notice-and-consent banner, session limits,
configurable lockout and password policy, HSTS, and certificate (CAC/PIV) sign-in, under the
family's `ENS_*` names (see [Security](security.md#sign-in-baseline)). Unset, each keeps 0.4.1's
behaviour, so an upgrade changes nothing until they are set. 0.5.1 adds checks that need no
setting: changes made with a session from another site are refused (an `Origin` and
`Sec-Fetch-Site` check besides `SameSite=Strict`), what the web UI asks on its own no longer keeps a
session from its idle timeout, wrong current passwords on the password change count toward the
lockout, refusals of a signed-in account are audited (`access.denied`), and the API tokens of a
single sign-on account expire with its inactivity (below). 0.5.5 adds more, again with no
setting: a one-time password an administrator issues is refused after 7 days, a password reset
signs the account out and revokes the API tokens it created, the single sign-on callbacks are held
to the per-address sign-in limit, and the audit outputs can no longer be wedged or duplicated
(below). 0.6.0 and 0.6.1 change nothing here. 0.7.0 adds no setting here, but a password reset
on the console's **My password** page needs a sign-in less than five minutes old that was not the
directory password (single sign-on or SAML with the provider's proof of a fresh authentication,
`auth_time` or `AuthnInstant`, or a client certificate), and two roles about people
(`governance_admin`, `participant`; see [Security](security.md#authorization)). 0.10.0 adds,
with no setting needed: the generated first `admin` password is refused if not changed within 7
days, and the start-up log names only the file that holds it; single sign-on names an account
only by a claim the provider vouches for, and refuses a sign-in whose name changed; self-service
reset and unlock on **My password** need an administrator's confirmation of each account;
configuration approval and the other four-eyes rules compare people, once accounts are linked to
their person; and the console bounds password checks (four at once), connections
(`CONSOLE_MAX_CONNECTIONS`, 512), slow clients (`CONSOLE_CLIENT_TIMEOUT_SECONDS`, 30) and database
statements (`CONSOLE_DB_STATEMENT_TIMEOUT_SECONDS`, 60) (see
[Security](security.md#authentication)). 0.11.0 and 0.12.0 change no value in the table below.
0.11.0 adds a second approver for changes to protected accounts (`api.access.approvers`; see
[Security](security.md#two-approvers-for-protected-accounts)). 0.12.0 limits, with no setting
needed, which files of the engine's host and which secret values of an environment a designer can
reach: a site that ran an earlier release has secrets to replace
([Security](security.md#what-a-designer-can-reach)). This table lists what to decide for a STIG
deployment. The console settings are environment variables in `/etc/syncd/console.env`;
see [Configuration](configuration.md).

| Control | Setting | Default | STIG deployment |
|---|---|---|---|
| Notice and consent banner (AC-8) | `ENS_CONSENT_BANNER_ENABLED`, `ENS_CONSENT_BANNER_TEXT` or `_TEXT_FILE` | off; the standard DoD notice when on | `true`. Enforced by the server for every sign-in method, and audited (`auth.consent`, then the session it led to) |
| Classification marking | **Users** → Banners (top and bottom, shown on every page and the sign-in page) | off | Your system's marking, for example `UNCLASSIFIED//FOUO`. Colours below 4.5:1 contrast are refused. The top banner's text is also printed on every page of a PDF report |
| Idle timeout (AC-11, AC-12) | `CONSOLE_SESSION_IDLE_MINUTES`; `ENS_SESSION_ADMIN_IDLE_TIMEOUT` for console administrators | `30`; unset | `15`, and `10` for administrators, or your policy's values. From 0.5.1 the UI's own polls and status stream are no activity (`X-Syncd-Background`), so an unattended tab reaches the timeout; in 0.5.0 a dashboard left open kept its session alive |
| Absolute session lifetime | `CONSOLE_SESSION_MAX_HOURS` | `12` | Your policy's value |
| Concurrent sessions per user (AC-10) | `ENS_SESSION_MAX_PER_USER` | `0` (no limit) | `3`, or your policy's value; a sign-in beyond it ends the oldest session |
| Failed password sign-ins (AC-7) | `ENS_LOCKOUT_ATTEMPTS`, `ENS_LOCKOUT_WINDOW`, `ENS_LOCKOUT_DURATION` | `5`, `0`, `15` (minutes); 20 attempts per address (an IPv6 client by its /64 from 0.5.1) in 5 minutes, not a setting | `3`, `15`, `0` (locked until an administrator unlocks the account). From 0.5.1 wrong current passwords on the password change count too, and attempts made at the same moment, through several consoles too, check no more passwords than the lockout allows |
| Previous logon notification (AC-9) | none (always on, from 0.5.0) | on | The dashboard shows each account its previous sign-in (when, how, from which address) and the password sign-in attempts refused since, and **Users** lists each account's last sign-in |
| Password complexity and lifetime (IA-5(1)) | `ENS_PASSWORD_MIN_LENGTH`, `_MIN_UPPERCASE`, `_MIN_LOWERCASE`, `_MIN_DIGITS`, `_MIN_SPECIAL`, `ENS_PASSWORD_HISTORY`, `ENS_PASSWORD_MAX_AGE_DAYS`, `ENS_PASSWORD_REJECT_USERNAME` | 12 characters minimum; no complexity, history or expiry | `15`, `1` of each class, history `5`, `60` days, `true`; better, single sign-on or certificates, with local sign-in limited to break-glass accounts. A minimum password lifetime and a minimum of changed characters are not enforced. From 0.5.5 a one-time password an administrator issues must be changed within 7 days (not a setting); the first admin's initial password has no such end |
| CAC/PIV sign-in (IA-2(12), IA-5(2)) | `ENS_X509_ENABLED`, `ENS_X509_CA_FILE`, `ENS_X509_REVOCATION`, `ENS_X509_REVOCATION_FAIL_OPEN` | off | On, with the issuing CAs you accept, revocation `ocsp,crl`, and fail-open left `false`. Tested with test PKIs only: try it with a real card and your PKI first ([Single sign-on](single-sign-on.md#certificate-sign-in-cacpiv)) |
| Organisational sign-in and MFA (IA-2, IA-8) | `CONSOLE_OIDC_*`, `CONSOLE_SAML_*` | off | Through your OpenID Connect or SAML provider, with its MFA; SAML is tested against Keycloak only ([Single sign-on](single-sign-on.md)) |
| Local sign-in | **Users** → Local sign-in | everyone | Break-glass accounts only, once single sign-on or certificate sign-in works |
| Least privilege | role assignments scoped to environments or engines, `CONSOLE_REVEAL_ROLES` | roles on everything; `admin` may reveal | Assign the narrowest role at the narrowest scope; `CONSOLE_REVEAL_ROLES=none` if nobody needs sensitive values |
| Separation of duties | **Users** → Configuration approval; `api.access` strict and `engine.require_signed_config` on the engine | off; strict on new installs, compatible on upgraded ones | Approval required where more than one designer works; strict access and signed configurations, so that only what the console's gates passed reaches the engine |
| Two-person control of privileged accounts (from 0.11.0) | `anomaly.protected`, `api.access.approvers` on the engine | off | The accounts whose changes need two people, and the certificates of those people. The approvals are made with `syncd approve`, not in the console ([Security](security.md#two-approvers-for-protected-accounts)) |
| Data sent to an outside service (from 0.12.0) | `SYNCD_ASSISTANT_ENABLED`, `SYNCD_ASSISTANT_FREE_TEXT` | off | Off, unless the provider is inside your authorization boundary ([below](#the-assistant-in-a-stig-deployment)) |
| Secure session cookie | `SYNC_DEV_MODE` | off (cookie `Secure`) | Keep development mode off |
| Cross-site request forgery (SC-23) | none; `CONSOLE_PUBLIC_URL` names an origin of the console's own | `SameSite=Strict`, and from 0.5.1 changes made with the session refused when `Sec-Fetch-Site` or `Origin` says they come from another site | Nothing to set behind a proxy that keeps `Host` or sends `X-Forwarded-Host`; otherwise set `CONSOLE_PUBLIC_URL`. See [Security](security.md#csrf-and-browser-security-headers) |
| Transport encryption to browsers (SC-8) | The console's own HTTPS (`CONSOLE_TLS_CERT`, `CONSOLE_TLS_KEY`), or nginx `ssl_protocols`; `ENS_HSTS_MAX_AGE`, `ENS_HSTS_INCLUDE_SUBDOMAINS` | Plain HTTP on loopback; TLS 1.2 and 1.3 with either; HSTS for a year on the console's own HTTPS | Either. The console's protocols are not configurable: where a narrower list is required, use nginx (or an ingress). The shipped nginx file sends HSTS |
| Audit trail format (AU-2, AU-12) | the console's audit trail | `ens-audit/1`, hash-chained, in PostgreSQL | The family's format: categories, severities (lockouts, a broken chain and failing delivery are `alert`), actors with their role assignments, client address and user agent; sign-ins, refusals, lockouts, consent and ended sessions are recorded, and from 0.5.1 requests refused to a signed-in account (`access.denied`, at most once a minute per session). Verify it with **Verify chain** or `tools/audit/verify_chain.py` over an export |
| Audit off-loading to a SIEM | `ENS_AUDIT_STDOUT`, `ENS_AUDIT_FILE`, `ENS_AUDIT_SPLUNK_*`, `ENS_AUDIT_SYSLOG_*`; the pull API | stdout (the journal) on; the others off | At least one off-host output: Splunk HEC, syslog over `tls`, a collected audit file, or the pull API (`GET /api/audit/events`) with an API token scoped `audit:read`. Delivery is at least once and in order; events queue while a receiver is down, and 15 minutes of failures raise an `audit.delivery-failed` alert in the trail. From 0.5.5 one console at a time sends each output, and an event an output cannot take at all (larger than a UDP datagram, refused by Splunk as too large) is passed over with an `audit.delivery-failed` alert naming it, so the events after it still go out: prefer TCP or TLS syslog to UDP. See [Security](security.md#outputs-and-the-pull-api) and [Audit logging](../audit-logging.md) |
| Audit retention | `ENS_AUDIT_RETENTION_DAYS` | `0` (keep forever) | Your policy's period. Only events every enabled output has delivered are pruned, and each prune is recorded (`audit.pruned`, from 0.5.1 in the same transaction as the delete); from 0.5.1 verification flags events missing from the start that no `audit.pruned` accounts for; from 0.5.5 the prune removes a prefix of the chain, never a hole |
| Audit integrity | the hash chain, the hourly `audit log head` lines | on | Keep the head lines (or an output) outside the database, and verify the chain against a recorded head regularly |
| Non-person accounts | API tokens | none until created | One token per system, with the narrowest scopes, limited to an environment or engines where it can be, and an expiry (`CONSOLE_API_MAX_TOKEN_LIFETIME`, `365d` at most by default); each stops when its creator is disabled, and from 0.5.5 is revoked when its creator's password is reset. Every state-changing token request is audited |
| Inactive accounts' tokens (AC-2(3)) | `CONSOLE_API_SSO_CREATOR_MAX_IDLE` | `35d` (from 0.5.1) | Keep it on. A token whose creator signs in through single sign-on or a certificate stops working once the creator has not signed in for that long, and works again after their next sign-in. Local accounts are not disabled for inactivity by the console: review them |
| Client addresses in the audit log | `CONSOLE_TRUSTED_PROXIES` | none | Your proxy's address |
| FIPS 140-3 | `SYNCD_FIPS_MODE` with a FIPS build | off | See [Turning FIPS mode on](#turning-fips-mode-on) |

The values above are those the console's own documentation proposes for a review against the
DISA Application Security and Development STIG, mapped to NIST SP 800-53 control families, not
to STIG rule ids: check them against the STIG release you are assessed with. Most of the `ENS_*`
names were chosen in syncd 0.5.0 and have not yet been compared with the other ENS products'.

Remaining gaps, as of 0.12.0 (0.5.2 to 0.12.0 close none of them): no minimum password lifetime or minimum of changed characters, no
warning before a session ends, SAML tested against Keycloak only (no encrypted assertions,
signed requests, single logout or metadata signatures), certificate sign-in tested with test
PKIs only (no delta or indirect CRLs; the delegated OCSP responder's own revocation is not
checked), the per-address sign-in limit fixed, and no STIG rule mapping.

### The assistant in a STIG deployment

From 0.12.0 the console can call a language model that you provide ([The assistant](assistant.md)).
It is off, and while it is off the console neither resolves the provider's name nor reads its key.
Before it is turned on, a STIG site has to decide:

- **Whether the provider is within the authorization boundary.** The console sends it names of
  common attributes, labels and counts, and with `SYNCD_ASSISTANT_FREE_TEXT=true` what people type
  ([What is sent](assistant.md#what-is-sent-and-what-never-is)). How long the provider keeps it,
  and where, is not something syncd can see or limit. A provider on your own network is
  configured like any other, with TLS and a key file.
- **Free text.** Leave `SYNCD_ASSISTANT_FREE_TEXT` off: the check for names and secrets in typed
  words has limits, among them the names of people on an engine's configuration page.
- **The way out.** The console connects to that one host directly and does not use `HTTPS_PROXY`,
  so a site that sends all outbound traffic through an inspecting proxy has to open an exception,
  or put a gateway of its own at the address the console is given. On Kubernetes with
  `networkPolicy.egress.enabled` the address belongs in `networkPolicy.console.extraEgress`.
- **The key**, in a file (`SYNCD_ASSISTANT_API_KEY_FILE`) that only the console's account can read.
- **Who may stop it**, and that they know `syncd-console admin assistant --set off`.

A run is audited (`assistant.run`) without what was asked. The assistant was tested against
scripts that speak a provider's protocol, against no real provider, and not in FIPS mode.

### Host settings for the systemd deployment

Already in place on a packaged install, without settings:

- both services run as unprivileged system accounts, with the systemd sandbox described in
  [Security](security.md#systemd-hardening): read-only file system apart from their data, no
  capabilities, no new privileges, a system call filter, private `/tmp` and devices;
- `/etc/syncd/*.env` readable by root and the service's group only; private keys in
  `/etc/syncd/pki` readable by root and the service that uses them; the CA key by root only;
- backups under `/var/lib/syncd/backups` readable by root only;
- the console on `127.0.0.1:8080` and the control API on `127.0.0.1:7443` with mTLS;
- `/run/syncd` created by systemd for the engine's control socket (mode 0750), when you turn
  the socket on, and removed when the engine stops;
- logs to the journal (`journalctl -u syncd -u syncd-console`).

For a STIG host, also:

- keep the host's own STIG settings (SELinux enforcing on RHEL, with
  `httpd_can_network_connect` for nginx as [Installation](install.md) describes; the
  firewall opening HTTPS only);
- forward the journal to your log collection, since the engine's control requests and reveals
  are logged there;
- run PostgreSQL configured to your database STIG, with TLS if it is on another host;
- keep the `syncd` group (which can read the command line's client key, and so operate the
  engine, or control it fully in compatible mode) to administrators; from 0.5.1, in strict mode,
  that key no longer takes backups or snapshots of an engine that holds password keys unless it
  is listed under `api.access.passwords` (use the control socket for `syncd backup`);
- protect the `syncdctl` backups, which hold the console's master key (off-host too, from 0.4.1)
  and the secrets in `/etc/syncd`, and keep a copy of the master key apart from them; an engine
  backup or off-host backup also holds the entity data and the password keys (in the clear unless
  they are sealed), so encrypt its destination (S3 server-side encryption, an encrypted share);
- with password synchronisation, seal the keys with a passphrase kept outside `/etc/syncd`
  (from 0.5.0 an off-host backup leaves a passphrase file found there out, with a warning, and a
  restore then needs it from where you keep it), keep the engine's data directory to the
  engine's user, open the ingest listener only to the directory servers' hosts, bind every
  capture agent to its source, and rotate the keys now and then (`SyncdPasswordKeyOld` fires
  after a year);
- switch an upgraded engine to strict control API access (`sudo syncdctl api-access strict`), and
  require signed configurations where only the console may change what the engine does;
- renew the control API's certificates before they expire (`syncdctl status` shows when;
  `syncdctl renew-certs`), and choose `--new-ca` when your policy limits the CA's lifetime.

### Containers and the Helm chart

The chart's defaults already meet the usual Kubernetes STIG and benchmark checks for workloads:

- non-root (uid and gid 65532, `runAsNonRoot`), a read-only root file system, no privilege
  escalation, all capabilities dropped, seccomp `RuntimeDefault`, and no service account token
  mounted;
- a distroless base, with no shell or package manager;
- resource requests and memory limits on both containers;
- secrets in Kubernetes Secrets, not in the values or the images.

Decide, for a STIG cluster:

- **Images:** a tagged release's images and chart are signed with cosign, carry SPDX SBOMs as
  signed attestations, and were scanned with Trivy in CI (see
  [Security](security.md#supply-chain)); none is published until a release is tagged. The newest
  published images and chart are 0.11.0's (see
  [Installation](install.md#1-install-the-chart)); there is none of 0.12.0 yet. 0.6.1's images and
  chart and 0.7.0's chart were not published. Verify the signatures, mirror the images into a registry you trust, scan
  them yourself, and pin them by digest (`image.engine.repository`, `image.engine.tag`, and the
  same for `console`).
- **FIPS:** the `<version>-fips` images, amd64 and, from 0.5.0, arm64 (above).
- **TLS to browsers:** at your ingress controller (`console.ingress.tls`), configured to your
  policy, with HSTS if required. Set `console.tls.existingSecret` so the console serves HTTPS on
  the hop from the controller too, and `console.trustedProxies` to the controller's addresses.
- **Network:** `networkPolicy.enabled` makes NetworkPolicies that let only the console (and the
  registration Job, and the other engine of an HA pair) reach the engine's port 7443, and only the
  monitoring namespace you select its port 9464 (and, from chart 0.4.1, the sources in
  `networkPolicy.passwordIngestFrom` the password ingest port, with `engine.passwordIngest`). Turn on `networkPolicy.egress.enabled` to close
  egress too, and list what the pods may reach in `networkPolicy.egress.extra`.
- **Secrets:** the `syncd-pki` Secret (for a release named `syncd`) holds the control API's
  CA key, the `syncd-console` Secret the master key, and with password synchronisation your
  `engine.passwordKeyPassphrase.existingSecret` the passphrase that seals the password keys. Restrict who can read Secrets in the namespace, use
  encryption at rest for Secrets, and back up the console Secret.
- **Logs:** collect the pods' logs: the engine's control requests and reveals, and the console's
  audit trail, which it writes to its log as one JSON line per event (filter on
  `"schema":"ens-audit/1"`), or send the trail to Splunk or syslog with the `ENS_AUDIT_*`
  variables.
- **Banners, sessions and sign-in:** as above, in the console's environment (the `console.env`
  list in the chart's values, for example `CONSOLE_SESSION_IDLE_MINUTES`, `ENS_CONSENT_BANNER_ENABLED`
  or `ENS_X509_ENABLED`); the chart has no values of its own for them. Files they name (the
  notice's text, the allowed issuers, a SAML provider's metadata) come in through
  `console.extraVolumes`.
- **Control API access:** the image's initial configuration is strict; a release first installed
  before 0.5.0 keeps its configuration, and the chart cannot set `api.access`: edit the engine's
  file on its volume. `engine.configSigning` mounts the console's signing key for signed
  configurations.
