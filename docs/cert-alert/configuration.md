# Configuration

CertAlert is a Spring Boot application. Its defaults live in the `application.yml` packaged in
the image. You override them with environment variables:

| Install method | Where you set them |
|---|---|
| Release package | `.env` in the release directory (made from `env.template` by `install.sh`). Any setting below can be added as its environment variable. Run `docker compose up -d` after a change. |
| Helm chart | Your values file. Most settings have a named value (see the chart's `README.md`); any other goes in `extraEnv` as its environment variable. Run `helm upgrade` after a change. |

!!! tip "Environment variables"
    Some settings name an explicit environment variable in `application.yml` (shown in the
    **Env var** column below). Every other property can still be set from the environment through
    Spring Boot's relaxed binding: upper-case it and replace `.` and `-` with `_`. For example
    `cert-alert.ldap.changelog.enabled` → `CERT_ALERT_LDAP_CHANGELOG_ENABLED`, and
    `cert-alert.security.admin-identifiers` → `CERT_ALERT_SECURITY_ADMIN_IDENTIFIERS`
    (comma-separated for a list). The release package's `.env` uses exactly these forms.

Durations accept Spring Boot's formats (`10s`, `5m`, `6h`, `30d`). Cron expressions are Spring's
six-field form (`second minute hour day-of-month month day-of-week`) and are **evaluated in UTC**.

## Profiles

| Profile | File | What it does |
|---|---|---|
| *(none)* | `application.yml` | H2 file database at `./data/cert-alert`, LDAP at `ldap://localhost:389`. Not used by the release package or the Helm chart. |
| `postgres` | `application-postgres.yml` | PostgreSQL datasource from `CERT_ALERT_DB_*`, every session in UTC (from 0.0.8). The release package and the Helm chart both run this profile. |

The release package and the chart set `SPRING_PROFILES_ACTIVE=postgres` for you. Do not change it.
From 0.0.9 the jar and the image no longer carry the developers' `dev` profile or its sample
directory, so `SPRING_PROFILES_ACTIVE=dev` does nothing in a release.

!!! warning "PostgreSQL without the `postgres` profile must be in UTC (from 0.0.9)"
    Four revocation columns are stored without a time zone, and were shifted by the session's
    offset where the session was not in UTC. The `postgres` profile puts every session in UTC (from
    0.0.8), and the image's JVM is in UTC. A deployment that points at PostgreSQL without the
    profile, from a host in another zone, now refuses to start with *The PostgreSQL session time
    zone is ..., not UTC*. Use the profile, or set
    `SPRING_DATASOURCE_HIKARI_CONNECTION_INIT_SQL="SET TIME ZONE 'UTC'"`, or run the JVM with
    `-Duser.timezone=UTC`. `options=-c TimeZone=UTC` on the JDBC URL does not help: the driver's own
    time zone parameter overrides it.

## Database

| Property | Env var | Default | Description |
|---|---|---|---|
| `spring.datasource.url` | `CERT_ALERT_DB_URL` *(postgres profile)* | `jdbc:h2:file:./data/cert-alert;DB_CLOSE_DELAY=-1`; postgres profile: `jdbc:postgresql://localhost:5432/certalert` | JDBC URL. Before 0.0.9 the H2 default also had `AUTO_SERVER=TRUE`, which opened a TCP listener for the file |
| `spring.datasource.username` | `CERT_ALERT_DB_USER` *(postgres)* | `sa`; postgres: `certalert` | Database user |
| `spring.datasource.password` | `CERT_ALERT_DB_PASSWORD` *(postgres)* | empty | Database password |
| `spring.datasource.driver-class-name` | | `org.h2.Driver`; postgres: `org.postgresql.Driver` | JDBC driver |
| `spring.datasource.hikari.maximum-pool-size` | `CERT_ALERT_DB_POOL_SIZE` *(postgres)* | `10` | Connections per replica. Web requests (and their sessions), the scheduled jobs, the manual job workers, the outboxes and the changelog polls share it; see [Scheduler threads](#scheduler-threads). For a busy replica, the scheduler threads plus ten or so. Times the replicas, it must stay under PostgreSQL's `max_connections` (100 by default). Each export holds one while it writes |
| `spring.datasource.hikari.connection-timeout` | `CERT_ALERT_DB_CONNECTION_TIMEOUT_MS` *(postgres)* | `10000` | From 0.0.8: milliseconds a request waits for a connection before it fails (the pool's own default is 30 seconds). Helm `database.connectionTimeoutMs` |
| `spring.datasource.hikari.leak-detection-threshold` | `CERT_ALERT_DB_LEAK_DETECTION_MS` *(postgres)* | `0` (off) | From 0.0.8: log, with a stack trace, where a connection held this long was taken. A sweep's page or a round-up may hold one for a minute or two. Helm `database.leakDetectionMs` |
| `spring.datasource.hikari.connection-init-sql` | *(postgres)* | `SET TIME ZONE 'UTC'` | From 0.0.8: every session in UTC, whatever the JVM's time zone |
| `spring.flyway.enabled` | | `true` | Flyway migrates the schema on startup (`classpath:db/migration`, and from 0.0.8 the Java migrations that build indexes `CONCURRENTLY`) |
| `spring.flyway.postgresql.transactional-lock` | | `false` | From 0.0.8: Flyway's lock against two replicas migrating at once is held for the session, not in a transaction, wherever the database is PostgreSQL. A migration that builds an index `CONCURRENTLY` would otherwise wait for ever. Do not change it |
| `spring.jpa.hibernate.ddl-auto` | | `validate` | Hibernate only checks the mapping against the schema |
| `spring.jpa.properties.hibernate.jdbc.batch_size` | | `50` | JDBC batch size for sync writes |
| `spring.jpa.properties.hibernate.order_by.default_null_ordering` | | `last` | Makes "soonest to expire" sort identically on H2 and PostgreSQL |

!!! warning "Do not change `ddl-auto` or `default_null_ordering`"
    Flyway owns the schema. `validate` makes a drifted mapping fail at boot. The null-ordering
    setting keeps entries with no certificate at the end of expiry-sorted tables on both databases.

**TLS to PostgreSQL.** The release package's PostgreSQL is reachable only on the bundle's internal
Docker network, and the connection to it is not encrypted. Reach a PostgreSQL anywhere else over
TLS: add `?sslmode=verify-full` to `CERT_ALERT_DB_URL` (with Helm, `database.params:
sslmode=verify-full`), and `&sslrootcert=<path>` for a private CA. `sslmode=require` encrypts
without checking who answered. With no `sslmode`, the PostgreSQL driver tries TLS and falls back
to plain text without saying so.

### Faster search on a large directory (from 0.0.9)

The People and Servers tables search every visible column for the term typed, which no ordinary
index can answer: on a large directory each search reads the whole table. On PostgreSQL,
`CERT_ALERT_SEARCH_TRIGRAM_INDEXES=true` (`cert-alert.search.trigram-indexes`, default `false`)
keeps a trigram index on each of those columns. They are built in the background after startup
where missing (`CREATE INDEX CONCURRENTLY`, by one replica) and dropped again when it is turned
off. It needs the `pg_trgm` extension: where the database user may not create it, a database
administrator runs `CREATE EXTENSION pg_trgm;` once, and the next start builds the indexes.

It is off by default because it is not free. Measured on 201,268 people, a search for a rare term
went from 490 ms to 0.3 ms, but the indexes took 50 MB beside a 58 MB table, and an update of every
row (which a sweep does, marking each entry seen) took 14 to 16 s instead of 7 s and wrote about
four times the WAL. Turn it on where the directory is large and its tables are searched often. The
contact and algorithm filters need no setting: from 0.0.9 they use ordinary indexes (`V45`, `V46`).

## LDAP connection

| Property | Env var | Default | Description |
|---|---|---|---|
| `spring.ldap.urls` | `CERT_ALERT_LDAP_URL` | `ldap://localhost:389` | Directory URL(s); use `ldaps://` in production |
| `spring.ldap.base` | `CERT_ALERT_LDAP_BASE` | empty | Base DN; search bases below are relative to it |
| `spring.ldap.username` | `CERT_ALERT_LDAP_USER` | empty | Service account bind DN (empty = anonymous) |
| `spring.ldap.password` | `CERT_ALERT_LDAP_PASSWORD` | empty | Service account password |
| `spring.ldap.base-environment.*` | | none | Extra JNDI properties for every connection, e.g. `java.naming.ldap.attributes.binary` |
| `spring.ldap.base-environment.[com.sun.jndi.ldap.connect.timeout]` | `CERT_ALERT_LDAP_CONNECT_TIMEOUT_MS` | `10000` | Milliseconds to wait for a connection to the directory (sweeps, changelog, sign-in) |
| `spring.ldap.base-environment.[com.sun.jndi.ldap.read.timeout]` | `CERT_ALERT_LDAP_READ_TIMEOUT_MS` | `60000` | Milliseconds to wait for each answer: one page of a sweep, one bind. Raise it for a directory that takes longer than a minute to return a page |

### Scraping (`cert-alert.ldap`)

| Property | Env var | Default | Description |
|---|---|---|---|
| `page-size` | | `500` | Entries per LDAP page |
| `paged` | | `true` | Use the paged-results control. Turn off only for servers without it |
| `batch-size` | | `200` | Entries written per database transaction |
| `count-limit` | | `0` | Client-side cap on entries per search; `0` = none. With `0`, a search the directory cuts short at its own size limit **fails the sweep** (from 0.0.4) instead of ending early as if it had read everything. Above `0`, stopping at the limit is expected and is not an error |
| `search-timeout` | | `10m` | Per-search time limit |
| `binary-certificate-option` | `CERT_ALERT_LDAP_BINARY_CERTIFICATE_OPTION` | `true` | Request `userCertificate;binary` (RFC 4522). Set `false` for virtual directories (e.g. Radiant Logic FID 7.4) that return nothing for the qualified name |

!!! note "Renamed certificate attribute with the binary option off"
    If you map the certificate to a non-standard attribute name *and* turn
    `binary-certificate-option` off, declare it binary so it is not decoded as text:

    ```yaml
    spring:
      ldap:
        base-environment:
          java.naming.ldap.attributes.binary: myCertificateAttribute
    ```

### People mapping (`cert-alert.ldap.user`)

| Property | Default | Description |
|---|---|---|
| `search-base` | `""` | Relative to `spring.ldap.base`; empty = whole tree |
| `search-filter` | `(objectClass=icOrgPerson)` | Which entries are people |
| `email-precedence` | `[icEmail, mail, internetEmail, siprnetEmail, niprnetEmail]` | Which address is shown as primary. All addresses are indexed regardless |
| `additional-email-attributes` | `[]` | Extra attributes holding addresses (e.g. `alternateMail`). Values split on commas; non-addresses dropped and logged |
| `uid` | `uid` | |
| `common-name` | `cn` | |
| `display-name` | `displayName` | |
| `preferred-name` | `preferredName` | |
| `given-name` | `givenName` | |
| `surname` | `sn` | |
| `mail` | `mail` | |
| `ic-email` | `icEmail` | |
| `internet-email` | `internetEmail` | |
| `niprnet-email` | `niprnetEmail` | |
| `siprnet-email` | `siprnetEmail` | |
| `telephone-number` | `telephoneNumber` | |
| `title` | `title` | |
| `employee-type` | `employeeType` | |
| `rank` | `rank` | |
| `country-of-affiliation` | `countryOfAffiliation` | |
| `duty-organization` | `dutyOrganization` | |
| `duty-sub-organization` | `dutySubOrganization` | Not listed in `application.yml` but bound with this default |
| `admin-organization` | `adminOrganization` | |
| `ic-member` | `isICMember` | |
| `ic-networks` | `icNetworks` | |
| `resource-security-mark` | `resourceSecurityMark` | |
| `organization` | `o` | |
| `organizational-unit` | `ou` | |
| `certificate` | `userCertificate` | |

### Server mapping (`cert-alert.ldap.server`)

| Property | Env var | Default | Description |
|---|---|---|---|
| `search-base` | | `""` | Relative to `spring.ldap.base` |
| `search-filter` | | `(objectClass=icOrgServer)` | Which entries are servers |
| `require-email-poc` | `CERT_ALERT_LDAP_REQUIRE_EMAIL_POC` | `true` | A `serverPOC` value must be an email address; non-addresses are dropped and logged. Set `false` for directories that hold names (as the FSD spec says). Comma-separated values are split either way |
| `server-poc` | | `serverPOC` | Point-of-contact attribute |
| `common-name` | | `cn` | |
| `uid` | | `uid` | |
| `given-name` | | `givenName` | |
| `description` | | `description` | |
| `server-url` | | `serverURL` | Also the first choice of host for the endpoint probe |
| `ic-server-address` | | `icServerAddress` | Fallback probe host |
| `ato-status` | | `ATOStatus` | |
| `life-cycle-status` | | `lifeCycleStatus` | |
| `employee-type` | | `employeeType` | |
| `country-of-affiliation` | | `countryOfAffiliation` | |
| `duty-organization` | | `dutyOrganization` | |
| `duty-sub-organization` | | `dutySubOrganization` | Bound with this default; not in `application.yml` |
| `admin-organization` | | `adminOrganization` | |
| `ic-member` | | `isICMember` | |
| `ic-networks` | | `icNetworks` | |
| `resource-security-mark` | | `resourceSecurityMark` | |
| `organization` | | `o` | |
| `organizational-unit` | | `ou` | |
| `certificate` | | `userCertificate` | |

!!! warning
    A wrong attribute name yields an empty column, not an error. Confirm the mapping against your
    directory before the first sweep.

## Scheduled jobs

All schedules are UTC. See [Operator guide → Scheduled jobs](operator-guide.md#scheduled-jobs).

### Scheduler threads

| Property | Env var | Helm | Default | Description |
|---|---|---|---|---|
| `spring.task.scheduling.pool.size` | `CERT_ALERT_SCHEDULER_THREADS` | `schedulerThreads` | `8` | The threads the scheduled jobs share on each replica: the sweeps, refresh, revocation, round-up, prune and clean-ups, and the mail and webhook outboxes, the audit flush and the session sweep. From 0.0.4; earlier releases ran them all on one thread, so a long sweep held up the rest |

Each job that is running can hold a database connection, so raising the threads may need a larger
`CERT_ALERT_DB_POOL_SIZE` (Helm `database.poolSize`) too. A run started by hand reports that it is
still going from a thread of its own, outside this pool.

### Sweeps (`cert-alert.ldap.sync`)

| Property | Default | Description |
|---|---|---|
| `enabled` | `true` | **Master switch for the scheduler.** `false` disables *every* scheduled job (sweeps, refresh, revocation, round-up, prune, clean-up, audit retention); jobs can then only be triggered through the API. From 0.0.8 a startup warning names everything it turns off |
| `users-cron` | `0 0 2 * * *` | IC Person sweep |
| `servers-cron` | `0 0 4 * * *` | IC Non-Person Entity sweep |
| `refresh-cron` | `0 15 * * * *` | Re-evaluate cached expiry (no LDAP reads). From 0.0.7 it also classifies again, for post-quantum readiness, any certificate classified under another policy, and records the day's post-quantum counts |

### Prune (`cert-alert.ldap.prune`)

| Property | Default | Description |
|---|---|---|
| `enabled` | `false` | Whether the scheduled prune deletes stale entries |
| `cron` | `0 0 6 * * SUN` | Prune schedule |
| `after` | `30d` | How long an entry may go unseen by sweeps before deletion. Keep well beyond the sweep interval |
| `max-share` | `0.10` | The largest share of one kind of entry (people, or servers) one prune may delete. A prune that would delete more leaves that kind in place. From 0.0.4 |

From 0.0.4 a prune, scheduled or started by hand, deletes the unseen entries of a kind only when
both of these hold; otherwise it leaves that kind in place, logs a warning that says why, and the
run is recorded as `COMPLETED_WITH_ERRORS`:

- a sweep of that kind (`USERS` or `SERVERS`) has finished as `COMPLETED`, with no errors, since
  the newest of those entries was last seen, so every entry deleted was missing from a whole, clean
  sweep;
- the entries are no more than `max-share` of that kind.

`max-share` has no named environment variable or Helm value: set
`CERT_ALERT_LDAP_PRUNE_MAX_SHARE` in `.env` or `extraEnv`, like the other prune settings.

### Certificate clean-up (`cert-alert.ldap.certificate-cleanup`)

The only job that **writes to the directory**: it deletes finished certificates from entries.

| Property | Default | Description |
|---|---|---|
| `enabled` | `false` | Whether finished certificates are deleted (also gates the manual API call) |
| `cron` | `0 0 3 * * SAT` | Schedule |
| `remove-expired` | `true` | Delete certificates expired for longer than `expired-after` |
| `expired-after` | `90d` | Grace period after expiry |
| `remove-revoked` | `true` | Delete revoked certificates. From 0.0.8 only where the revocation is provably the authority's: an OCSP answer, or a CRL whose signature checked out against `revocation.issuer-directory`. One revoked only by a list nobody could verify is left in place and counted as `unverified` in the run's result; it still goes once expired for `expired-after` |
| `revoked-after` | `7d` | Grace period after a revocation is first found. From 0.0.4 it is counted from the check that first found the certificate revoked, not from the latest nightly check, so a revoked certificate that is still current becomes old enough to remove |
| `max-per-run` | `500` | Cap on removals per run; revoked certificates go first. From 0.0.4 a certificate a run could not remove (the entry gone from the directory, the modify refused) waits behind everything not yet tried, so such certificates cannot use up every run |

### Changelog connector (`cert-alert.ldap.changelog`)

| Property | Default | Description |
|---|---|---|
| `enabled` | `false` | Follow the directory's changelog continuously |
| `auto-start` | `true` | Start the polling loop with the application. Each poll takes a lock in the database, so with several replicas it runs on one at a time |
| `base-dn` | `cn=changelog` | Changelog suffix |
| `filter` | `(&(objectClass=changeLogEntry)(changeNumber>={0})(changeNumber<={1}))` | Search filter; `{0}` is the next change number and, from 0.0.8, `{1}` the last of the batch (`batch-size` numbers on), so every change a poll selects fits in one read. A filter of your own without `{1}` still works; give it the upper bound to save a second read |
| `poll-interval` | `10s` | Wait after a poll that found nothing |
| `batch-size` | `500` | Most changes read per poll |
| `start-from` | `LATEST` | `LATEST` or `BEGINNING`, used when no position is stored |
| `full-sync-on-first-run` | `true` | With no stored position, run a full sweep before following |
| `full-sync-on-gap` | `true` | Run a full sweep when the changelog has been trimmed past the stored position |
| `max-backoff` | `5m` | Ceiling on back-off after errors |
| `change-number-attribute` | `changeNumber` | |
| `target-dn-attribute` | `targetDN` | |
| `change-type-attribute` | `changeType` | |
| `new-rdn-attribute` | `newRDN` | |
| `new-superior-attribute` | `newSuperior` | |
| `first-change-number-attribute` | `firstChangeNumber` | Read from the root DSE / changelog bounds |
| `last-change-number-attribute` | `lastChangeNumber` | |

## Expiry thresholds (`cert-alert`)

| Property | Default | Description |
|---|---|---|
| `warning-threshold-days` | `30` | Inside this window a certificate is `EXPIRING_SOON` |
| `critical-threshold-days` | `7` | Inside this window alert severity becomes `CRITICAL`. From 0.0.4 a certificate alerted on as a `WARNING` when it came into the warning window is alerted on once more, as `CRITICAL`, when the hourly refresh finds it inside this window (unless it has been renewed) |

## Credentials and risk

| Property | Default | Description |
|---|---|---|
| `cert-alert.credentials.pair-window` | `7d` | How far apart a person's signing and encryption certificates may be issued and still count as one renewal (one credential) |
| `cert-alert.risk.max-subject-alt-names` | `20` | More SANs than this flags **Many names** |
| `cert-alert.risk.max-domains` | `3` | Names spanning more registrable domains than this flags **Many domains** |

## Revocation (`cert-alert.revocation`)

| Property | Env var | Default | Description |
|---|---|---|---|
| `enabled` | | `true` | Whether revocation is checked at all |
| `cron` | | `0 30 5 * * *` | Nightly check, after both sweeps |
| `issuer-directory` | | unset | Directory of CA certificates (PEM or DER). Needed for CRL signature verification and for OCSP |
| `default-ocsp-url` | `CERT_ALERT_DEFAULT_OCSP_URL` | unset | Responder for certificates that name none. The certificate's own always wins |
| `default-crl-url` | `CERT_ALERT_DEFAULT_CRL_URL` | unset | Distribution point for certificates that name none. Prefer this over the OCSP fallback |
| `workers` | | `8` | Concurrent OCSP requests (`1` = one at a time) |
| `allow-unverified-crl` | | `true` | Believe a CRL whose signature could not be checked because no issuer certificate is configured. `false` makes those results *Unknown*. Such a list must still name the certificate's issuer as its own, and a list whose signature fails against a configured issuer certificate is *Unknown* whatever this says (see below) |
| `crl-cache-ttl` | | `6h` | Ceiling on how long a fetched CRL is reused (also bounded by its `nextUpdate`); it is fetched again after that |
| `crl-cache-max-bytes` | | `67108864` | From 0.0.8: the most of the fetched lists held at once, counted as downloaded; the least recently used goes first. Nothing is held between runs |
| `crl-cache-max-heap` | | `0` | From 0.0.9: the most heap the fetched lists held at once may take parsed, estimated at 15 times their download; `0` is 15% of the maximum heap. Whichever of the two limits is passed first drops the least recently used. At most two lists are downloaded and parsed at once |
| `max-crl-bytes` | | `16777216` | Larger CRLs are refused |
| `connect-timeout` | | `10s` | Connecting to a distribution point or responder |
| `read-timeout` | | `30s` | Each wait for one to answer |
| `max-fetch-time` | | `60s` | The whole of one download, redirects included |
| `max-run-time` | | `20h` | From 0.0.8: a scheduled run that takes longer stops, and the next one starts from the beginning. A run still going holds its lock, and every later night's run would be skipped |
| `allowed-hosts` | `CERT_ALERT_REVOCATION_ALLOWED_HOSTS` | empty | When set, the only hosts CRLs and OCSP answers are fetched from, comma-separated: host names, `*.example.gov` (the domain and everything under it), or IP addresses and CIDR ranges such as `10.20.0.0/16` |
| `block-private-networks` | `CERT_ALERT_REVOCATION_BLOCK_PRIVATE_NETWORKS` | `false` | From 0.0.9: refuse private addresses (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10`, `fc00::/7`) unless `allowed-hosts` names them. Set it where every authority you watch publishes on the internet: a certificate naming a host inside the network is then refused rather than asked. An IPv6 address carrying a private one counts as private |

**When a CRL does not count (from 0.0.4).** A certificate that a list does not name is *Not
revoked* only if the list is the issuer's and still current. Otherwise the result is *Unknown*:

- the list is past its `nextUpdate` (a certificate the list does name is still *Revoked*);
- an issuer certificate is configured (`issuer-directory`) and the list's signature does not
  verify against it, whatever `allow-unverified-crl` says;
- no issuer certificate is configured and the list names another authority as its issuer, which
  is how a `default-crl-url` that belongs to a different CA is caught.

A distribution point that does not answer, or serves a list already past its `nextUpdate`, is left
alone for two minutes rather than asked again for every certificate that names it. A check that
needs a list another check is already downloading waits for that download no longer than a fetch
of its own would take. A check that gets no answer never clears a revocation already found: the
certificate stays *Revoked*, with its date and reason, and its detail says the last check got no
answer.

From 0.0.8 an **OCSP responder that has stopped answering** is left alone in the same way: after
five failures in a row it is not asked for five minutes, and the certificates that would have asked
it are recorded as unanswered at once, rather than each waiting out a timeout; then one request goes
through to see whether it is back. Authorities are asked with no database transaction open.

From 0.0.9 a certificate names at most **five** distribution points that are fetched; any after the
fifth are ignored. A distribution point or responder address holding a space, a control character
or anything outside printable ASCII is not read at all. A configured issuer certificate is matched
to a certificate by its key identifier **and** its issuer's name, so a certificate that copies an
authority's key identifier is not checked as if it were that authority's. What a certificate shows
when a responder could not be asked is general (*did not answer*, *not one this deployment fetches
from*); the specifics are in the log.

**What a certificate can make CertAlert fetch.** Distribution points and responder addresses come
out of certificates, so every fetch is limited:

- link-local and cloud metadata addresses are never fetched from (`169.254.0.0/16`, `fe80::/10`,
  `fd00:ec2::254`, `100.100.100.200`, `0.0.0.0/8`), whatever `allowed-hosts` says. From 0.0.9
  this is the list every outbound connection refuses (see
  [Security → Outbound connections](security.md#outbound-connections)): also Google's
  `fd20:ce::254`, Azure's `168.63.129.16` and Oracle's `192.0.0.192`, `::`, multicast and
  broadcast, an IPv6 address carrying one of those or loopback (NAT64, 6to4, IPv4-compatible),
  Teredo, local-use NAT64, and IPv4-mapped or SIIT addresses arriving as IPv6. Before 0.0.9
  revocation fetches decoded NAT64 only and did not refuse broadcast;
- loopback is fetched from only when its host is named in `allowed-hosts`;
- the hosts of `default-ocsp-url` and `default-crl-url` are always allowed;
- at most three redirects are followed, to `http` or `https` only, and each hop is checked the
  same way; an OCSP request follows none;
- a refused address is logged as a warning and the result is *Unknown*;
- from 0.0.8 a list read from a directory (`ldap://`) is read from exactly the addresses checked.
  An `http://` fetch looks the name up again; the JVM's address cache (thirty seconds by default)
  answers with what the check just got, but a name re-pointed at the moment its cached answer runs
  out is not ruled out. Where that matters, `allowed-hosts` is the control.

Address ranges match only addresses of their own family: an IPv4 range never matches an IPv6
address. An IPv4-mapped IPv6 address (`::ffff:10.0.0.1`) counts as the IPv4 address it carries.
The same rules apply to the revocation check at sign-in
([Client certificates](#client-certificates-ensx509)).

## Endpoint probe (`cert-alert.probe`)

| Property | Default | Description |
|---|---|---|
| `enabled` | `true` | `false` removes the Endpoint card and refuses the API. From 0.0.7 it also turns off the post-quantum TLS test, which refuses with `409` |
| `default-port` | `443` | Port offered when the entry's URL names none |
| `connect-timeout` | `5s` | TCP connect timeout |
| `read-timeout` | `5s` | TLS handshake timeout |
| `refused-networks` | loopback, link-local, unspecified, multicast and broadcast | From 0.0.8: CIDR ranges the probe never connects to, whatever the entry's `serverURL` says. Setting the list replaces the default (the same list as the post-quantum test's, below); from 0.0.9 link-local, the cloud metadata addresses, unspecified, multicast and broadcast are refused whatever it says |
| `concurrent` | `4` | From 0.0.9: probes at once on a replica; one more is refused as busy (`503`) |
| `cooldown` | `10s` | From 0.0.9: how soon the same server may be probed again, on any port (`409` until then) |

From 0.0.8 the host is resolved once, every address it resolves to is checked against
`refused-networks`, and the connection is made to the address checked; an entry naming a refused
address is answered *refused* without anything being opened. Before 0.0.8 the probe connected
wherever the entry pointed, `localhost` included. To probe loopback, set the list without it.

The post-quantum TLS test (from 0.0.7) uses the same switch and timeouts, and has settings of its
own under [`cert-alert.pqc.endpoint-test`](#post-quantum-compliance-cert-alertpqc).

## Notifications (`cert-alert.notifications`)

Per-person notifications and the daily expiry round-up email.

| Property | Env var | Default | Description |
|---|---|---|---|
| `enabled` | | `true` | Whether per-person notifications are written at all (alert channels are unaffected) |
| `allowed-base-dns` | `CERT_ALERT_NOTIFICATIONS_ALLOWED_BASE_DNS_0`, `_1`, ... | `[]` | From 0.0.8. Starts the list of [allowed base DNs](admin-guide.md#allowed-base-dns) when it is empty at startup, and is never applied again, so a base removed on the Notifications page stays removed. One variable per base DN, since a DN holds commas. Helm `notifications.allowedBaseDns`. **Nothing is notified about while the list is empty** |
| `repeat-after` | | `7d` | Do not repeat the same transition notification for the same certificate within this |
| `digest.enabled` | | `true` | Whether the scheduled round-up runs |
| `digest.cron` | | `0 0 7 * * *` | Round-up schedule |
| `digest.window` | | `30d` | Initial lead time. **Overridden** once an administrator sets it on the Notifications page (stored in `notification_setting`); clamped to 1–365 days |
| `digest.include-expired` | | `true` | Include already-expired certificates in the round-up. They are read separately from the ones about to expire, so they cannot crowd those out. A server's expired certificate is left out while the server holds a current one. A person's is left out only once it has been replaced (a newer certificate with the same subject and use): from 0.0.4, the half of a signing and encryption pair that lapsed and was not renewed stays in the round-up although the other half is current |
| `digest.scan-limit` | | `10000` | The most certificates one run reads of each kind: those about to expire (read first) and, with `include-expired`, expired ones still relied on. A run that reaches it logs a `WARN` naming which read it was, and leaves earlier round-ups in place rather than clearing them |
| `email.enabled` | | `false` | Send the round-up by email. Requires `spring.mail.*` |
| `email.from` | | `cert-alert@localhost` | Sender address |
| `email.subject-prefix` | | `"[cert-alert] "` | Subject prefix |
| `email.max-per-run` | | `500` | Cap on messages per run. From 0.0.4, where it binds, the soonest expiries are mailed first and the longest-expired wait; the run's result says how many messages were held back (`notMailed`) and a `WARN` is logged on every such run. Everybody is still told on the Notifications page |
| `email.dry-run` | `CERT_ALERT_EMAIL_DRY_RUN` | `false` | Build every message and send none; write no notifications |
| `email.template-directory` | `CERT_ALERT_NOTIFICATIONS_EMAIL_TEMPLATE_DIRECTORY` | **absent** | Directory of override templates (`<dir>/email/expiring-user.html` etc.). Must be absent, not empty, to be off. From 0.0.7 an edit made in the browser wins over it |
| `retention.enabled` | | `false` | Delete *read* notifications older than `retention.after` (runs after each round-up). From 0.0.8 also those addressed to nobody who can sign in to read them (a distribution list, a `serverPOC` that names no entry). From 0.0.9 both go only once older than `after` **and** `repeat-after`, so a read alert still stops the next sweep raising it again, and a round-up is never removed by retention: the round-up keeps its own up to date |
| `retention.after` | | `90d` | Age threshold for that deletion |

**Allowed base DNs (from 0.0.8).** Notifications (the round-up, the alerts as certificates cross
into a bad state, revocations) are sent only about an entry, person or server, whose DN is an
allowed base DN or is under one. The list is kept on the Notifications page; see
[Admin guide → Allowed base DNs](admin-guide.md#allowed-base-dns). The demo profile starts it with
its sample directory's base. The operator alert channels below, the log and webhooks are not
affected, and nor is an email template's test message.

```bash
CERT_ALERT_NOTIFICATIONS_ALLOWED_BASE_DNS_0=ou=servers,dc=example,dc=gov
CERT_ALERT_NOTIFICATIONS_ALLOWED_BASE_DNS_1=ou=people,dc=example,dc=gov
```

### Email templates

Packaged templates live in `templates/email/` in the jar:

| Template | Content |
|---|---|
| `expiring-user.html` / `.txt` | The recipient's own certificates |
| `expiring-server.html` / `.txt` | Certificates on servers the recipient is a contact for |
| `fragments.html` | The header, the table of certificates and the footer both HTML messages are built from (from 0.0.7). HTML only |

Every message goes out as both HTML and plain text, so change both halves of a message.

From 0.0.7 there are two ways to change them, and the packaged templates underneath both. Where
each template comes from, first match wins, for the HTML and the plain text separately:

1. **An edit made in the browser**, on **Administration › Email templates**, kept in the
   database with its history. See [Admin guide → Email templates](admin-guide.md#email-templates).
2. **A file in `email.template-directory`**, where one is configured and holds that template.
3. **The packaged template.**

Resetting a browser edit hands the template back to the directory's file, or the packaged one.
Templates edited in the browser need nothing configured here; the rest of this section is about
the template directory.

!!! warning "From 0.0.7 every template is sandboxed"
    Every email template, packaged, in the template directory or edited in the browser, is rendered
    in a [sandbox](admin-guide.md#the-sandbox) that can read the round-up and nothing else. A
    directory file that calls a method on the model, reaches for a bean or a type, uses `th:utext`
    or `[(...)]`, inserts from a template other than `email/fragments`, or uses preprocessing
    (`__${...}__`) was accepted before 0.0.7 and is refused from it. Check yours before upgrading:
    see [Operator guide → Upgrading to 0.0.7](operator-guide.md#upgrading-to-007).

#### Using your own templates

Put your templates in a directory and point `email.template-directory` at it. **Only the files
you provide are used**; any template that is missing still comes from the jar, so you copy and
maintain only the ones you change. Start from the packaged copy in
`src/main/resources/templates/email/` in the CertAlert repository: the model it renders is
`digest.recipientName`, `digest.headline`, `digest.entries` and each entry's fields (listed in
[Admin guide → The sandbox](admin-guide.md#the-sandbox)).

The files go in an `email` subdirectory of the template directory:

```
<template directory>/
└── email/
    ├── expiring-user.html      expiring-user.txt
    ├── expiring-server.html    expiring-server.txt
    └── fragments.html          (from 0.0.7)
```

=== "Release package"

    The package's `docker-compose.yml` already mounts `./email-templates` (next to `.env`) at
    `/etc/cert-alert/templates`.

    1. Put the files in `email-templates/email/`.
    2. In `.env`, uncomment
       `CERT_ALERT_NOTIFICATIONS_EMAIL_TEMPLATE_DIRECTORY=/etc/cert-alert/templates`.
    3. Run `./install.sh` again (or `docker compose up -d`).

    The container runs as uid 185: make the files readable with `chmod -R a+rX email-templates`
    (rootless Podman: `podman unshare chown -R 185:0 email-templates`). `upgrade.sh` copies
    `email-templates/` into each new release.

=== "Helm"

    Create a ConfigMap whose keys are the file names, and name it in your values:

    ```bash
    kubectl -n cert-alert create configmap cert-alert-email-templates \
        --from-file=expiring-user.html --from-file=expiring-user.txt
    ```

    ```yaml
    notifications:
      email:
        templatesConfigMap: cert-alert-email-templates
    ```

    The chart mounts it at `/etc/cert-alert/templates/email` and sets
    `CERT_ALERT_NOTIFICATIONS_EMAIL_TEMPLATE_DIRECTORY`. Keys that are missing fall back to the
    packaged templates. From 0.0.7 a `fragments.html` key overrides the shared parts.

=== "Your own Compose file or the jar"

    Mount the directory read-only and name it in the environment:

    ```yaml
    services:
      cert-alert:
        volumes:
          - ./email-templates:/etc/cert-alert/templates:ro
        environment:
          CERT_ALERT_NOTIFICATIONS_EMAIL_TEMPLATE_DIRECTORY: /etc/cert-alert/templates
    ```

    Running the jar directly, set `cert-alert.notifications.email.template-directory` instead.

**No restart needed (from 0.0.7).** The templates are read again as each round-up starts, so an
edit to a mounted file takes effect at the next run. (Before 0.0.7 they were read once and cached,
and an edit took effect at the next restart.) At startup a log line names the directory in use:
`Email templates will be read from /etc/cert-alert/templates before the packaged ones`.

**Off means absent.** To stop using your templates, remove the setting. An empty value is a
misconfiguration and is reported at startup.

**Check before sending.** The [dry run](admin-guide.md#notifications-administration) (or `CERT_ALERT_EMAIL_DRY_RUN=true`)
renders every message and sends none. A template that fails to render, for example because of a
typo in an expression or something the sandbox refuses, is shown in red at the top of the dry-run
results. From 0.0.7 the Email templates page also shows a directory file the sandbox refuses, with
the reason, and its **Preview** runs the same checks on any text you paste in, without saving it.

!!! note "Packaged email from 0.0.7"
    The packaged templates' grey for dates, serial numbers, DNs and the footer is now `#68727d`
    (4.9:1 on white) instead of `#7b8794` (3.7:1), and their `<html>` carries `lang="en"`. Copy
    both into templates of your own if you started from an earlier release's.

## Post-quantum compliance (`cert-alert.pqc`)

From 0.0.7. Which framework certificates are judged by, where its dates come from, and the limits on
the post-quantum TLS test. What it all means is in [Post-quantum compliance](post-quantum.md).

| Property | Env var | Default | Description |
|---|---|---|---|
| `framework` | `CERT_ALERT_PQC_FRAMEWORK` | `nist-ir-8547` | The framework in force until an administrator chooses another on the Post-quantum page: `nist-ir-8547`, `nist-ir-8547-high-impact` or `cnsa-2.0-web` (unverified). A value the standards file does not define stops the start |
| `standards-file` | `CERT_ALERT_PQC_STANDARDS_FILE` | empty | A standards file of your own, to follow guidance that moved after the release. Empty uses the one in the jar (`pqc/standards.yml`) |
| `backfill-on-startup` | | `true` | Classify what is already cached once the application has started. The hourly refresh does the same, so `false` only delays it |
| `page-size` | | `500` | Certificates classified per transaction |
| `report-for` | | `60s` | From 0.0.8: how long the report (the Post-quantum page, `/api/v1/pqc/summary`) is kept once worked out. A new policy or endpoint test shows at once, a sweep's reclassification within this. `0s` works it out on every view |
| `endpoint-test.refused-networks` | | loopback, link-local, unspecified, multicast and broadcast | CIDR ranges the TLS test never connects to, whatever a directory entry says. From 0.0.9 link-local, the cloud metadata addresses, unspecified, multicast and broadcast are refused whatever this says |
| `endpoint-test.cooldown` | | `30s` | The least time between two tests of one server. From 0.0.8 a server is not tested either while a test of it is running, on any replica |
| `endpoint-test.history` | | `50` | Results kept per server; older ones are removed |
| `endpoint-test.time-limit` | | `60s` | From 0.0.8: the longest one test asks questions for; each connection is also bounded by the probe's timeouts. Questions still unasked then are reported as not asked |
| `endpoint-test.concurrent` | | `4` | From 0.0.8: tests at once on one replica; one more is answered `503` |

The default `refused-networks` are `127.0.0.0/8`, `::1/128`, `169.254.0.0/16`, `fe80::/10`,
`0.0.0.0/8`, `::/128`, `224.0.0.0/4`, `ff00::/8` and `255.255.255.255/32`. Setting the list
replaces them, so keep the ones you still want.

The standards file is read once, at start-up. A file of your own is named in the log:
`Post-quantum standards read from <file> (revision ...)`. A file that cannot be read stops the
start.

Neither the release package's `.env` template nor the Helm chart has named entries for these.
With the release package, add the variables to `.env` (the container reads all of it), and mount
a standards file in a `docker-compose.override.yml`, which `upgrade.sh` carries into each new
release. With Helm, use `extraEnv`, and `extraVolumes` and `extraVolumeMounts` for a file.

## Operator alert channels (`cert-alert.alerts`)

Alert channels tell a fixed list of operators about **every** alert as it happens. They are
separate from per-person notifications.

| Property | Default | Description |
|---|---|---|
| `logging.enabled` | `true` | Write alerts to the application log (`WARN`, or `ERROR` for critical) |
| `email.enabled` | `false` | Email every alert. Requires `spring.mail.*` |
| `email.from` | `cert-alert@localhost` | Sender |
| `email.to` | `[]` | Recipients. If empty, the email channel logs a warning and skips |
| `email.subject-prefix` | `"[cert-alert] "` | Subject prefix |

### SMTP (`spring.mail.*`)

Both email features use Spring Boot's standard mail settings. The release package's
`env.template` lists them:

| Env var | Helm | Description |
|---|---|---|
| `SPRING_MAIL_HOST`, `SPRING_MAIL_PORT` | `mail.host`, `mail.port` | The mail server. No host: no mail |
| `SPRING_MAIL_USERNAME`, `SPRING_MAIL_PASSWORD` | `mail.username`, `mail.password` | If the server needs a sign-in |
| `SPRING_MAIL_PROPERTIES_MAIL_SMTP_AUTH` | `mail.smtpAuth` | `true` to sign in |
| `SPRING_MAIL_PROPERTIES_MAIL_SMTP_STARTTLS_ENABLE` | `mail.starttls` | `true` to use STARTTLS. CertAlert sets no STARTTLS default of its own |
| `CERT_ALERT_MAIL_CONNECT_TIMEOUT_MS` | | `30000`. Milliseconds to wait for a connection (`mail.smtp.connectiontimeout`, and `smtps`) |
| `CERT_ALERT_MAIL_READ_TIMEOUT_MS` | | `30000`. Each answer from the server (`mail.smtp.timeout`) |
| `CERT_ALERT_MAIL_WRITE_TIMEOUT_MS` | | `30000`. Each write to it (`mail.smtp.writetimeout`) |

The mail server's certificate is checked against the JVM's trust store; for a private CA, see
[Installation → Directory](install.md#directory).

### Mail outbox (`cert-alert.mail.outbox`)

Every email, round-ups and alerts alike, is written to the `outbound_email` table in the same
transaction as whatever decided to send it, and sent once that has committed. A mail server that
is slow holds no transaction open, and one that is down loses nothing: a message that cannot be
sent is tried again, a minute later and then twice as long each time.

| Property | Default | Description |
|---|---|---|
| `poll-interval` | `30s` | How often waiting mail is looked at |
| `retry-initial` | `1m` | Wait after the first failure; it doubles after each further one |
| `retry-max` | `1h` | Longest wait between two attempts |
| `give-up-after` | `3d` | How long a message keeps being tried before it is given up on, with an error in the log |
| `keep` | `7d` | How long sent, given-up and replaced messages stay in the table |

A newer round-up to the same address replaces one still waiting, so a mail server that comes back
after a weekend delivers the latest round-up rather than three. A notification is marked emailed
when its message is actually sent, not when it is queued.

From 0.0.8 an alert's message is written once the sweep or refresh page that raised it has
committed, in a short transaction of its own for each channel, so a channel that fails cannot roll
the page or the other channels back. A background pass sends at most 50 messages and then asks
for another, so a backlog after an outage goes out a batch at a time and a round-up waiting to
send its own is let in between. A message the mail server took but that could not then be recorded
as sent is tried three times over a few seconds; if it still cannot be, the log says at `ERROR`
that it will be sent again when its ten-minute claim lapses.

From 0.0.4 a round-up sends **one message per address**: where several entries publish the same
address (a person's second account, or a person and a contact added by address), their
certificates go out in one message, each credential once. A round-up's own delivery, like a
background pass, stops after three failures in a row and leaves the rest queued for the next pass
instead of waiting out every message's timeout.

## Security (`cert-alert.security`)

See [Security](security.md) for how these interact.

| Property | Default | Description |
|---|---|---|
| `enabled` | `true` | `false` removes the application's security configuration. Local development only: from 0.0.3 the application refuses to start with `false` unless the `dev` profile is active |
| `admin-identifiers` | `[]` | Values granting `ROLE_ADMIN`, matched against a person's `uid` and entry DN only. An e-mail address is ignored, with a startup warning naming the uid to use, and `cn`, `displayName` and `preferredName` never match. A DN contains commas: name it as a YAML list item, or as `CERT_ALERT_SECURITY_ADMIN_IDENTIFIERS_0`, `_1`, … with `CERT_ALERT_SECURITY_ADMIN_IDENTIFIERS` itself unset |
| `contact-editors` | `ADMIN` | `ADMIN` or `AUTHENTICATED`. Who may edit a person's added addresses and create/edit projects; also lets anyone signed in manage any server's contacts when `AUTHENTICATED` |
| `x509.enabled` | `true` | Accept client certificates |
| `x509.require-known-certificate` | `true` | Match the client certificate by SHA-256 fingerprint against the cache. A published certificate is still refused when revoked or outside its validity dates. `false` falls back to matching the subject's `uid` and email address and its `rfc822Name` SANs against a person's `uid` and published addresses (never the CN) |
| `ldap.enabled` | `true` | Offer the directory-password sign-in |
| `ldap.user-search-base` | `""` | Where to search for the username |
| `ldap.user-search-filter` | `(uid={0})` | How to search for it |
| `ldap.user-dn-patterns` | `[]` | Bind directly to these DN patterns instead of searching, e.g. `["uid={0},ou=people"]` |
| `auditor-identifiers` | `[]` | Values granting `ROLE_AUDITOR` (read everything, change nothing), matched as `admin-identifiers` is. Indexed variables: `CERT_ALERT_SECURITY_AUDITOR_IDENTIFIERS_0`, ... |
| `groups.admin`, `groups.auditor` | `[]` | Directory group DNs whose members get `ROLE_ADMIN` or `ROLE_AUDITOR` (`CERT_ALERT_SECURITY_GROUPS_ADMIN_0`, ...) |
| `groups.directory` | `true` | Read the person's groups (`memberOf`) from the directory at sign-in |
| `groups.member-of-attribute` | `memberOf` | The attribute listing a person's groups |
| `groups.cache-for` | `5m` | How long a certificate sign-in's groups are remembered. From 0.0.4 a read of `memberOf` that fails is remembered for 10 seconds only: that request gets no role from a group, and the roles are back soon after the directory is |

See [Single sign-on and roles](single-sign-on.md#roles) for how the roles combine.

### Standing in the directory at sign-in (`cert-alert.security.sign-in`)

From 0.0.9. Before a client certificate or a single sign-on is accepted, the entry it was matched
to in the cache is read from the directory itself: an entry that is gone, or disabled or locked
(the same tests as for an [API token's creator](api-reference.md#api-tokens)), is refused. See
[Security → Client certificate](security.md#client-certificate-x509).

| Property | Env var | Default | Description |
|---|---|---|---|
| `check-standing` | `CERT_ALERT_SIGN_IN_CHECK_STANDING` | `true` | `false` trusts the cached entry, as releases before 0.0.9 did |
| `standing-cache-for` | `CERT_ALERT_SIGN_IN_STANDING_CACHE_FOR` | `5m` | How long an answer that somebody stands is reused. A refusal is never reused |
| `when-unreachable` | `CERT_ALERT_SIGN_IN_WHEN_UNREACHABLE` | `refuse` | When the directory cannot be read: `refuse` the sign-in (recorded as `directory unreachable`), or `allow` it from the cached entry, with a warning in the log |
| `directory-timeout` | `CERT_ALERT_SIGN_IN_DIRECTORY_TIMEOUT` | `10s` | The longest a sign-in waits for the directory: this read, the groups that give roles, a single sign-on's lookup, a password bind. It caps `CERT_ALERT_LDAP_READ_TIMEOUT_MS` and `CERT_ALERT_LDAP_CONNECT_TIMEOUT_MS` for sign-in only; the sweeps keep theirs |

Neither the release package's `env.template` nor the Helm chart names these: add them to `.env`,
or to `extraEnv`.

## Single sign-on (`cert-alert.sso`)

OpenID Connect and SAML 2.0, each off until enabled. `cert-alert.sso.public-url`
(`CERT_ALERT_SSO_PUBLIC_URL`) is required with either. Every setting, the addresses to register at
the provider and walkthroughs for Entra ID, Okta and ADFS are in
[Single sign-on and roles](single-sign-on.md#settings).

## Exports and scheduled reports (`cert-alert.exports`)

| Property | Default | Description |
|---|---|---|
| `max-rows` | `200000` | The most rows one CSV or Excel download holds, the post-quantum inventory included (from 0.0.7) |
| `report-max-rows` | `50000` | The most rows a scheduled report's file holds |
| `report-recipient-domains` | `[]` | Domains a scheduled report may be e-mailed to (`example.gov`, `*.mil`). **Required for scheduled reports** |
| `max-reports-per-user` | `20` | Scheduled reports one administrator may own |
| `report-poll-interval` | `5m` | How often due reports are looked for |
| `max-concurrent` | `2` | From 0.0.9: downloads one replica writes at once (the inventory export and the post-quantum CSV, Excel and PDF files together). One more is answered `429` with `Retry-After: 30` and is not audited. `CERT_ALERT_EXPORTS_MAX_CONCURRENT`; the Helm chart takes it in `extraEnv`. Raise `CERT_ALERT_DB_POOL_SIZE` with it |

See [Exports, saved views and scheduled reports](exports-and-reports.md).

## Public API (`cert-alert.api`)

| Property | Default | Description |
|---|---|---|
| `tokens-enabled` | `true` | `false` refuses every API token without deleting any |
| `requests-per-minute` | `300` | Per token, per replica; `0` turns the limit off |
| `max-lifetime` | `365d` | The longest a token lives; `0` removes the limit |
| `use-audit-interval` | `1h` | A token's reads are audited once per interval |
| `max-page-size` | `500` | The largest page a list returns. From 0.0.4 it also caps a page of the People, Servers and audit tables (`/api/v1/datatables/*`) |
| `creator-roles-cache-for` | `1m` | How long a token creator's live directory check is reused. A refusal is never reused; from 0.0.4 a directory that cannot be read is asked again after 10 seconds rather than on every request |
| `table-total-kept-for` | `1m` | From 0.0.9: how long a search table's *of N total* figure (People, Servers, post-quantum certificates, the audit log) is kept before the whole table is counted again; `0s` counts on every draw |
| `table-query-timeout-seconds` | `30` | From 0.0.9 (`CERT_ALERT_API_TABLE_QUERY_TIMEOUT_SECONDS`): the longest the database may spend on one draw of a search table, page and count together |

`cert-alert.ldap.lockout.assumed-duration` (unset) is the lockout length to assume where the
directory does not say; see [API reference → API tokens](api-reference.md#api-tokens).

## Webhooks (`cert-alert.webhooks`)

`enabled` (`true`), `allowed-hosts` (empty), `block-private-networks` (unset from 0.0.3, which
refuses private addresses for webhooks saved from then on; `false` before) and `secret-key`
(unset; set it before creating webhooks; generated on new installs from 0.0.3), the egress proxy
(`proxy.*`, from 0.0.3), plus timeouts, retry and retention settings. All of them are in [Webhooks → Settings](webhooks.md#settings)
and [Webhooks → Private networks](webhooks.md#private-networks).

## Client certificates (`ens.x509`)

The ENS platform baseline's client-certificate settings, the same in every ENS product that signs
in with certificates. They add to `cert-alert.security.x509` above. See
[Security → Client certificate](security.md#client-certificate-x509) for how they fit together.

| Env var | Default | Helm | Description |
|---|---|---|---|
| `ENS_X509_REVOCATION` | unset (`ocsp-then-crl`, soft-fail) | `x509.revocation` | `off`, `ocsp`, `crl` or `ocsp-then-crl`: checked live for every certificate presented, before it is matched to anybody. Unset means `ocsp-then-crl`: a certificate found revoked is refused, and one no responder or CRL answers for signs in with a warning. With certificate sign-in on and revocation `off`, startup logs a warning that DISA STIG requires it |
| `ENS_X509_OCSP_RESPONDER_URL` | none | `x509.ocspResponderUrl` | Ask this responder instead of the one the certificate names, for example a local OCSP relay |
| `ENS_X509_CRL_DIR` | none | (`extraEnv`, with `extraVolumes`) | A directory of CRL files (DER or PEM), re-read when they change. With it set, no distribution point is fetched: the air-gapped option |
| `ENS_X509_REVOCATION_FAIL` | `open` while `ENS_X509_REVOCATION` is unset, otherwise `closed` | `x509.revocationFail` | `closed` refuses a certificate whose status cannot be found; `open` allows it, with a warning (and a startup warning when set explicitly) |
| `ENS_X509_REVOCATION_CACHE` | `10m` | `x509.revocationCache` | How long a good or revoked answer is reused, per issuer and serial number. No answer is reused for 30 seconds; from 0.0.4 that doubles while the certificate stays unanswered, up to 2 minutes, and requests for a certificate that is being checked wait for that check instead of asking again |
| `ENS_X509_ALLOWED_ISSUERS` | none: any issuer the trust store accepts | `x509.allowedIssuers` | Issuer DNs separated by `;`. A certificate from any other issuer is refused. Compared as names, so spacing and case don't matter |
| `ENS_X509_USER_FILTER` | none | `x509.userFilter` | An LDAP filter that finds the holder of a certificate the directory does not publish, with `{upn}`, `{edipi}`, `{email}` and `{uuid}` filled in, for example `(uid={edipi})`. Used only with `cert-alert.security.x509.require-known-certificate: false`, instead of the uid and address matching |
| `ENS_X509_SOURCE` | `servlet` | `x509.source` | `servlet`: the certificate comes from the TLS handshake CertAlert terminates. `header`: a proxy terminates TLS and forwards it |
| `ENS_X509_HEADER` | `X-SSL-Client-Cert` | `x509.header` | Header mode: the header holding the certificate, URL-encoded PEM as nginx's `$ssl_client_escaped_cert` sends it (ingress-nginx: `ssl-client-cert`) |
| `ENS_X509_TRUSTED_PROXIES` | `127.0.0.1/32,::1/128` | `x509.trustedProxies` (`""`: not set, so loopback; every private range before 0.0.4) | The addresses (CIDRs) of the proxy in front, separated by `,`, `;` or spaces. Header mode: the only addresses the certificate header is accepted from. From 0.0.4, in any source mode with `SERVER_FORWARD_HEADERS_STRATEGY=framework`: the proxies whose `X-Forwarded-For` hops are followed to find the client's address (see [The client's address behind a proxy](#the-clients-address-behind-a-proxy)). List only the proxy, never a whole private range. IPv4 ranges never match IPv6 addresses |
| `ENS_X509_PROXY_SECRET_FILE` / `ENS_X509_PROXY_SECRET` | none | `x509.proxySecret.*` | Header mode: the secret, at least 32 characters, that the proxy sends in `X-ENS-Proxy-Secret`. The file wins, and from 0.0.4 is read again when its modification time or size changes |
| `ENS_X509_TRUSTED_CA_FILE` | none | `x509.trustedCa.*` | PEM certificates of the CAs a forwarded certificate must chain to. Also searched for an issuer when checking revocation |

| Placeholder | Value |
|---|---|
| `{upn}` | The subject alternative name otherName UserPrincipalName |
| `{edipi}` | The digits of a `1234567890@mil` UPN, or else the trailing number of a `LAST.FIRST.MI.1234567890` common name |
| `{email}` | The rfc822Name subject alternative name, or else the subject's emailAddress |
| `{uuid}` | The `urn:uuid:` subject alternative name URI (the PIV FASC-N UUID) |

Every value is LDAP-escaped where it is put in. A filter naming a value the certificate does not
carry is not searched with, and a search that finds no entry, more than one, or one CertAlert has
not synced signs nobody in.

**CertAlert refuses to start in header mode** without a proxy secret of 32 characters or more,
without `ENS_X509_TRUSTED_CA_FILE`, or with `SERVER_FORWARD_HEADERS_STRATEGY=native` (use
`framework`). The Helm chart refuses to render header mode without `x509.proxySecret` and
`x509.trustedCa` and, from 0.0.4, without `x509.trustedProxies`.

### The client's address behind a proxy

With `SERVER_FORWARD_HEADERS_STRATEGY=framework`, the client's address (in the audit trail, an API
token's last-used address and the per-address limits) is worked out from `X-Forwarded-For` and
`ENS_X509_TRUSTED_PROXIES`. From 0.0.4 it is the **rightmost hop that is not a trusted proxy**:
starting from the connection's own address, the header is followed leftwards only while the
address in hand is in `ENS_X509_TRUSTED_PROXIES`. A connection from any other address is the
client, whatever the header says. Earlier releases took the leftmost value, which a client can
write.

| Deployment | Set `ENS_X509_TRUSTED_PROXIES` to | Until you do |
|---|---|---|
| Release package behind a proxy on the host, or a proxy container on the compose network | The compose network's subnet only, for example `172.18.0.0/16`. Find it with `docker network inspect cert-alert_default --format '{{(index .IPAM.Config 0).Subnet}}'` | The audit trail records the proxy's address (the Docker network's gateway) for every request |
| Helm behind an ingress or an edge or reencrypt Route | `x509.trustedProxies`: the ingress controller's or router's pod network, for example `10.42.0.0/16` | The audit trail records the controller's address; the chart's NOTES say so after each install or upgrade |
| No proxy, or TLS passed through to CertAlert | Leave it unset | |

!!! warning "List the proxy and nothing wider"
    A client whose own address is inside a trusted range is passed over for the hop to its left,
    which it wrote itself. That is why the Helm chart no longer trusts every private range by
    default, and why the release package's `env.template` suggests the Docker network's subnet
    rather than `172.16.0.0/12`. For the client's address, an entry that is not an address or a
    CIDR range is ignored, with a warning at startup.

## TLS (`server.ssl`)

| Property | Env var | Default | Description |
|---|---|---|---|
| `server.port` | `SERVER_PORT` | `8080` | Listening port (image sets `SERVER_PORT=8080`) |
| `server.ssl.enabled` | `CERT_ALERT_TLS_ENABLED` | `false` | Serve HTTPS (required for X.509 sign-in) |
| `server.ssl.enabled-protocols` | | `TLSv1.3,TLSv1.2` | TLS 1.2 and 1.3 only |
| `server.ssl.client-auth` | | `want` | Request but do not require a client certificate. Do **not** set `need`: it makes the password form unreachable |
| `server.ssl.key-store` | `CERT_ALERT_KEYSTORE` | empty | e.g. `file:/etc/cert-alert/tls/keystore.p12` |
| `server.ssl.key-store-password` | `CERT_ALERT_KEYSTORE_PASSWORD` | empty | |
| `server.ssl.key-store-type` | `CERT_ALERT_KEYSTORE_TYPE` | `PKCS12` | |
| `server.ssl.trust-store` | `CERT_ALERT_TRUSTSTORE` | empty | CAs whose client certificates are accepted at the handshake. Required with TLS on (the Helm chart refuses to render without one) |
| `server.ssl.trust-store-password` | `CERT_ALERT_TRUSTSTORE_PASSWORD` | empty | |
| `server.ssl.trust-store-type` | `CERT_ALERT_TRUSTSTORE_TYPE` | `PKCS12` | |
| (release package) | `CERT_ALERT_BIND_ADDRESS`, `CERT_ALERT_PORT` | `0.0.0.0`, `8080` | The host interface and port the UI is published on. `127.0.0.1` keeps it to the host, behind a reverse proxy of your own. With TLS off and every interface published, `install.sh` and `upgrade.sh` warn that passwords and cookies would cross the network in clear text |
| (release package, from 0.0.3) | `CERT_ALERT_ALLOW_PLAIN_HTTP` | `false` in a new `.env`; absent in an upgraded one | With TLS off on an address other than `127.0.0.1`, `install.sh` refuses to start CertAlert unless this is `true` (and warns every run when it is). An `.env` that does not mention it (written before 0.0.3) is only warned about. See [Install → Choose where it listens](install.md#4-choose-where-it-listens) |
| `server.forward-headers-strategy` | `SERVER_FORWARD_HEADERS_STRATEGY` | unset | `framework` behind a proxy that terminates TLS and sets `X-Forwarded-*` itself: redirects stay on https, HSTS and the `Secure` cookie follow the browser's request, and the audit trail records the client's address once `ENS_X509_TRUSTED_PROXIES` names the proxy (see [The client's address behind a proxy](#the-clients-address-behind-a-proxy)). Only `X-Forwarded-Proto` and `-Port` are believed as sent; `Forwarded`, `X-Forwarded-Host` and `X-Forwarded-Prefix` are ignored. The Helm chart sets it whenever its ingress or an edge or reencrypt Route terminates TLS. Never `native` with header mode |

## Security headers, banner and sessions

The ENS platform baseline, the same in every ENS product. See
[Security](security.md#security-headers-and-cookies) for what each does.

| Env var | Default | Helm | Description |
|---|---|---|---|
| `ENS_CSP_REPORT_ONLY` | `false` | (`extraEnv`) | `true` sends `Content-Security-Policy-Report-Only` instead of enforcing the policy: an escape hatch for a page the policy breaks, not a way to run |
| `ENS_COOKIE_SECURE` | `false` | (`extraEnv`) | Mark the session cookie `Secure` on every request. Without it, the cookie is `Secure` on any request that arrived over TLS, directly or through a proxy with `SERVER_FORWARD_HEADERS_STRATEGY=framework`. Set it for a proxy that terminates TLS and does not say so |
| `ENS_SESSION_IDLE_TIMEOUT` | `30m` | `session.idleTimeout` | A session nobody has used for this long ends. `SERVER_SERVLET_SESSION_TIMEOUT` still works as the same setting, and wins if both are set |
| `ENS_SESSION_ADMIN_IDLE_TIMEOUT` | empty: the idle timeout | `session.adminIdleTimeout` | The same for an administrator's session. DISA STIG suggests `15m` |
| `ENS_SESSION_ABSOLUTE_TIMEOUT` | `12h` | `session.absoluteTimeout` | A session ends this long after sign-in, however busy |
| `ENS_SESSION_MAX_PER_USER` | `0` (no limit) | `session.maxPerUser` | Sessions one person may hold at once. Signing in beyond it ends their oldest session. DISA STIG suggests `3` |
| `ENS_CONSENT_BANNER_ENABLED` | `false` | `consentBanner.enabled` | Show the DoD notice-and-consent banner before sign-in, enforced by the server. From 0.0.4 an agreement is recorded once per session, and one client address may agree at most 10 times a minute (a further one gets `429`) |
| `ENS_CONSENT_BANNER_TITLE` | empty: `U.S. Government (USG) Information System (IS) Notice and Consent` | `consentBanner.title` | Its heading |
| `ENS_CONSENT_BANNER_TEXT` | empty: the standard DoD notice-and-consent text | `consentBanner.text` | Plain text: blank lines separate paragraphs, lines starting `- ` make a list. Shown as written, never as markup |
| `ENS_CONSENT_BANNER_FILE` | none | (`extraEnv`, with `extraVolumes`) | Read the text from a file instead; wins over `_TEXT`. Read at startup: a file that can't be read stops CertAlert starting. In the release package, put it in `tls/` (mounted at `/etc/cert-alert/tls`) |
| `ENS_CONSENT_BANNER_PER_ADDRESS` | `10` | `consentBanner.perAddress` | From 0.0.8: agreements one client address may make a minute; beyond that, `429`. Behind a proxy not in `ENS_X509_TRUSTED_PROXIES` every browser has the proxy's address and shares this: list the proxy, or raise it. The Helm chart makes it `600` when `consentBanner.perAddress` is empty and an ingress or route is on while `x509.trustedProxies` is empty |

Durations are Spring durations (`15m`, `12h`, `90s`).

## Audit trail

CertAlert keeps the shared `ens-audit/1` trail in the database (`audit_event`). Its outputs and
retention are the `ENS_AUDIT_*` settings in [Audit logging](../audit-logging.md#settings); the
Helm chart's `audit.*` values set them.

From 0.0.9 the audit file's rotated copies also stop at a total size:
`ENS_AUDIT_FILE_MAX_TOTAL` (default `800MB`, Helm `audit.file.maxTotal`), the oldest going first,
as well as after `ENS_AUDIT_FILE_KEEP` (30) days. Keep it below the volume's size (the chart's is
`1Gi`). A write to the file that fails (a full or vanished volume), or a volume with under a
megabyte free, turns readiness (`auditLog`) `DOWN` until a line is written again; the lines it
missed are in the database. The Helm chart refuses `audit.file.persistence.enabled` with
`replicaCount` above 1, since every pod would write the same file on the one claim.

Two CertAlert settings remain:

| Property | Default | Description |
|---|---|---|
| `cert-alert.audit.enabled` | `true` | `false` stops the records of entry changes only. Security events (sign-ins, refusals, settings, the license, jobs) are always recorded |
| `cert-alert.audit.retention.enabled` | `false` | Prune old events on a schedule, while `ENS_AUDIT_RETENTION_DAYS` is `0` |
| `cert-alert.audit.retention.after` | `365d` | With `retention.enabled`: events older than this are pruned |
| `cert-alert.audit.retention.cron` | `0 30 3 * * *` | Daily, at 03:30 UTC |

`ENS_AUDIT_RETENTION_DAYS` above `0` takes precedence over `retention.enabled` and `after`.
Either way, pruning removes only events every forwarding output has delivered, and never the
newest. From 0.0.4 retention records how far it pruned, and **Verify integrity** reports events
missing from either end of the trail that retention did not remove. CertAlert has no `ENS_AUDIT_QUERY_MAX_SCAN`: the audit page's search runs in the
database, and **Export** takes up to 100,000 events of the current filter.

## Classification banner (`cert-alert.banner`)

| Property | Env var | Default | Description |
|---|---|---|---|
| `enabled` | `CERT_ALERT_BANNER_ENABLED` | `false` | Show fixed bars at the top and bottom of every page (nothing shows until `text` is set) |
| `text` | `CERT_ALERT_BANNER_TEXT` | empty | Marking text, e.g. `UNCLASSIFIED//FOUO` |
| `text-color` | `CERT_ALERT_BANNER_TEXT_COLOR` | `#ffffff` | Hex colour or CSS keyword; invalid values fall back to the default |
| `background` | `CERT_ALERT_BANNER_BACKGROUND` | `#1d273b` | Same rules |
| `height` | `CERT_ALERT_BANNER_HEIGHT` | `1.5rem` | Number + `px`, `rem`, `em`, `pt` or `vh`; invalid falls back |

## Server, actuator, logging

| Property | Default | Description |
|---|---|---|
| `server.shutdown` | `graceful` | Finish in-flight requests on SIGTERM |
| `spring.lifecycle.timeout-per-shutdown-phase` | `30s` | Graceful shutdown limit |
| `server.error.include-message` | `never` | Error pages never echo exception messages |
| `management.endpoints.web.exposure.include` | `health,info,metrics,loggers,prometheus` | Exposed actuator endpoints. Prometheus is served only on the management port |
| `management.server.port` (`MANAGEMENT_SERVER_PORT`) | unset | Give the actuator a port of its own, for example `9090`, plain HTTP. There, health and `/actuator/prometheus` are open without signing in. Unset, Prometheus is not served at all and the actuator stays on the application's port. The Helm chart sets it (`metrics.enabled`, default `true`, `metrics.port` `9090`); the release package publishes no port for it |
| `management.endpoint.health.show-details` | `when-authorized` | Health details only for administrators. Before 0.0.9 anybody signed in counted as authorized (`management.endpoint.health.roles: ADMIN` from 0.0.9) |
| `management.endpoint.health.probes.enabled` | `true` | Enables `/actuator/health/liveness` and `/readiness`, and `/livez` and `/readyz` on the application's port (which stay there when the actuator moves) |
| `management.endpoint.health.group.liveness.include` | `livenessState` | The process alone |
| `management.endpoint.health.group.readiness.include` | `readinessState,auditLog` (`readinessState,db,auditLog` before 0.0.9) | A writable audit log. Not the database, which every replica shares: a slow one, or a busy pool, would take every replica out of the load balancer at once; it is still in `/actuator/health`. Not the directory either. Add either (`MANAGEMENT_ENDPOINT_HEALTH_GROUP_READINESS_INCLUDE=readinessState,auditLog,db,ldap`) to make its outage take CertAlert out of service |
| `logging.level.com.winllc.certalert` | `INFO` | Application log level |
| `logging.structured.format.console` (`LOGGING_STRUCTURED_FORMAT_CONSOLE`) | unset | `ecs` writes the application log as one ECS JSON object per line. The Helm chart does so by default (`logFormat: json`). The audit trail's stdout lines are raw `ens-audit/1` JSON either way |
| `server.compression.enabled` (`CERT_ALERT_COMPRESSION`) | `true` | From 0.0.9: stylesheets and scripts go out gzipped where the browser accepts it (pages and JSON are left as they are). `false` if a proxy in front already compresses |
| `JAVA_OPTS` *(image env)* | `-XX:+UseG1GC -XX:MaxRAMPercentage=65.0 -XX:MaxMetaspaceSize=256m -XX:MaxDirectMemorySize=128m -XX:+ExitOnOutOfMemoryError -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/tmp` (from 0.0.9; before, `-XX:MaxRAMPercentage=75.0 -XX:+ExitOnOutOfMemoryError`) | JVM options in the container. Setting it replaces the default, so keep these. G1 is named because below about 1.8 GB the JVM picks SerialGC by itself, whose full collections paused for hundreds of milliseconds under load; the heap is 65% of the limit because G1 took about 280 MB beside a 1 GB heap. A heap dump goes to `/tmp` when the heap runs out. From 0.0.9 it is split at spaces and nothing else, so a `*` or `?` is passed as it is. For a flight recording to read after an incident, add `-XX:StartFlightRecording=disk=true,maxsize=100m,maxage=6h,settings=default,filename=/tmp/cert-alert.jfr,dumponexit=true` |
| `CERT_ALERT_CA_TRUSTSTORE_PASSWORD` *(image env)* | none | From 0.0.9: the password of the outbound trust store named by `-Djavax.net.ssl.trustStore` in `JAVA_OPTS` (a private CA for the directory, SMTP or Splunk). The application sets it itself, so it is not on the `java` command line, where anybody able to list the container's processes could read it. A `-Djavax.net.ssl.trustStorePassword` still in `JAVA_OPTS` keeps working, and wins. The Helm chart passes `caTruststore.password` this way |
| `CERT_ALERT_MEMORY` *(release package)* | `2g` | From 0.0.9: the cert-alert container's memory limit (`mem_limit`), which the heap is sized from. Before, the container had none and the heap was sized from the whole host's memory, beside the database. Leave room on the host for the database |
| `CERT_ALERT_START_WAIT` *(release package)* | `900` | From 0.0.9: seconds `install.sh` waits for CertAlert to report healthy. The container's health check allows a start 10 minutes (an upgrade's migrations on a large database), and a stop or upgrade waits 45 seconds for it to shut down |

## Example configurations

=== "Production (external application.yml)"

    ```yaml
    spring:
      profiles:
        active: postgres
      mail:
        host: smtp.example.gov
        port: 25

    server:
      ssl:
        enabled: true
        client-auth: want
        key-store: file:/etc/cert-alert/tls/keystore.p12
        key-store-password: ${CERT_ALERT_KEYSTORE_PASSWORD}
        trust-store: file:/etc/cert-alert/tls/truststore.p12
        trust-store-password: ${CERT_ALERT_TRUSTSTORE_PASSWORD}

    cert-alert:
      banner:
        enabled: true
        text: "UNCLASSIFIED//FOUO"
        background: "#006400"
      security:
        admin-identifiers: [alice, bob]
        ldap:
          user-search-base: ou=people
      ldap:
        user:
          search-base: ou=people
        server:
          search-base: ou=servers
        changelog:
          enabled: true
      revocation:
        issuer-directory: /etc/cert-alert/issuers
        default-crl-url: http://pki.example.gov/ca.crl
      notifications:
        email:
          enabled: true
          from: cert-alert@example.gov
          template-directory: /etc/cert-alert/templates
      alerts:
        email:
          enabled: true
          from: cert-alert@example.gov
          to: [pki-ops@example.gov]
    ```

=== "Environment variables (container)"

    ```bash
    SPRING_PROFILES_ACTIVE=postgres
    CERT_ALERT_DB_URL=jdbc:postgresql://db:5432/certalert
    CERT_ALERT_DB_USER=certalert
    CERT_ALERT_DB_PASSWORD=...
    CERT_ALERT_LDAP_URL=ldaps://directory.example.gov:636
    CERT_ALERT_LDAP_BASE=dc=example,dc=gov
    CERT_ALERT_LDAP_USER=cn=cert-alert,ou=services,dc=example,dc=gov
    CERT_ALERT_LDAP_PASSWORD=...
    CERT_ALERT_SECURITY_ADMIN_IDENTIFIERS=alice
    CERT_ALERT_SECURITY_LDAP_USER_SEARCH_BASE=ou=people
    CERT_ALERT_LDAP_CHANGELOG_ENABLED=true
    CERT_ALERT_TLS_ENABLED=true
    CERT_ALERT_KEYSTORE=file:/etc/cert-alert/tls/keystore.p12
    CERT_ALERT_KEYSTORE_PASSWORD=...
    CERT_ALERT_TRUSTSTORE=file:/etc/cert-alert/tls/truststore.p12
    CERT_ALERT_TRUSTSTORE_PASSWORD=...
    CERT_ALERT_BANNER_ENABLED=true
    CERT_ALERT_BANNER_TEXT=UNCLASSIFIED
    ENS_CONSENT_BANNER_ENABLED=true
    ENS_SESSION_ADMIN_IDLE_TIMEOUT=15m
    ENS_SESSION_MAX_PER_USER=3
    ENS_X509_REVOCATION=ocsp-then-crl
    ENS_X509_ALLOWED_ISSUERS='CN=DOD ID CA-70,OU=PKI,OU=DoD,O=U.S. Government,C=US'
    ENS_AUDIT_RETENTION_DAYS=400
    ```

=== "Certificate-only sign-in"

    ```yaml
    cert-alert:
      security:
        ldap:
          enabled: false        # no password path at all
        x509:
          require-known-certificate: true
    server:
      ssl:
        enabled: true
        client-auth: want
    ```

=== "Directory-writing jobs on"

    ```yaml
    cert-alert:
      ldap:
        prune:
          enabled: true
          after: 30d
          max-share: 0.10
        certificate-cleanup:
          enabled: true
          expired-after: 90d
          revoked-after: 7d
          max-per-run: 500
    ```

    Check `GET /api/v1/sync/prune/preview` and `GET /api/v1/sync/certificate-cleanup/preview`
    first (as an administrator or auditor). The service account needs write access to the
    certificate attribute for clean-up.
