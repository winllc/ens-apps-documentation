# Troubleshooting

Symptoms, likely causes and fixes. Start with the application log (stdout) and
`GET /api/v1/sync/runs`. Settings referenced are in [Configuration](configuration.md).

## Startup

??? failure "Application fails at boot with a Hibernate schema validation error"
    Hibernate runs with `ddl-auto: validate` and Flyway owns the schema. The database schema does
    not match the code: usually a migration failed or the database was modified by hand. Restore
    from backup or fix the failed Flyway migration; do not switch `ddl-auto` to `update`.

??? failure "Startup stops: `Validate failed: ... Detected failed migration to version NN` after an upgrade"
    A migration that builds an index `CONCURRENTLY` on PostgreSQL (`V42`, `V43`, `V46`, `V49`) was
    interrupted (a lock timeout, a cancelled query, a pod killed mid-build), and Flyway recorded it
    as failed. Nothing needs removing by hand: run `flyway repair` against the database (or, in
    `psql` as the application's user, `DELETE FROM flyway_schema_history WHERE success = false;`
    once you have checked that the only failed row is that migration's), then start CertAlert
    again. See [Operator guide → Upgrades](operator-guide.md#upgrades).

??? failure "Startup stops: `The PostgreSQL session time zone is ..., not UTC` (from 0.0.9)"
    CertAlert points at PostgreSQL without the `postgres` profile, from a host whose time zone is
    not UTC. Start it with `SPRING_PROFILES_ACTIVE=postgres`, or set
    `SPRING_DATASOURCE_HIKARI_CONNECTION_INIT_SQL="SET TIME ZONE 'UTC'"`, or run the JVM with
    `-Duser.timezone=UTC`. `options=-c TimeZone=UTC` on the JDBC URL does not work. The release
    package and the Helm chart are not affected.

??? failure "Helm: `database.password or database.existingSecret: without access to the cluster ...` (from 0.0.9)"
    The chart is rendered without cluster access (`helm template`, `--dry-run=client`, Argo CD)
    with the embedded database and no password. It cannot generate one and keep it there: give
    `database.password` or `database.existingSecret`. Before 0.0.9 each such render made a new
    password, which the database (still on its first) refused, and every sync rolled the pods.

??? failure "Helm refuses `audit.file.persistence.enabled` with more than one replica (from 0.0.9)"
    Every pod would write the same file on the one claim. Turn `audit.file.persistence` off, so
    each pod writes to an `emptyDir` of its own for a forwarder to tail, or use stdout.

??? failure "Startup error about the email template directory"
    `cert-alert.notifications.email.template-directory` is set but **empty**. The setting must be
    absent to be off. Remove it, or point it at a directory.

??? failure "Startup fails: `cert-alert.pqc.framework is '...', which the standards file does not define` (from 0.0.7)"
    `CERT_ALERT_PQC_FRAMEWORK` names a framework the standards file does not have. The message
    lists the ones it does: `nist-ir-8547`, `nist-ir-8547-high-impact` and `cnsa-2.0-web` in the
    file that ships. With a standards file of your own (`CERT_ALERT_PQC_STANDARDS_FILE`), check it
    defines the framework you named. A file that cannot be read at all also stops the start: check
    the path and that the container (uid 185) can read it. See
    [Post-quantum compliance → A standards file of your own](post-quantum.md#a-standards-file-of-your-own).

??? failure "Release package: `set CERT_ALERT_... in .env`"
    `docker compose` stops before starting anything when a required setting is empty. Fill in the
    named setting in `.env` and run `./install.sh` (or `docker compose up -d`) again.

??? failure "Helm: the install stops with a message about a required value"
    `ldap.url`, `ldap.base` and either `database.host` or `database.embedded.enabled` are
    required. With `tls.enabled`, so are `tls.keystore.existingSecret` and
    `tls.truststore.existingSecret`; with `x509.source: header`, `x509.proxySecret` (32 characters
    or more), `x509.trustedCa` and, from 0.0.4, `x509.trustedProxies`. Add the named value to your
    values file and run the command again.

??? failure "Helm: `x509.source=header needs x509.trustedProxies` after upgrading"
    From 0.0.4 the chart's `x509.trustedProxies` is empty by default; before, it was every private
    range. A header-mode release that relied on the default no longer renders. Set
    `x509.trustedProxies` to the ingress controller's pod network (CIDRs, for example
    `10.42.0.0/16`) and run `helm upgrade` again. See
    [Install → Upgrade](install.md#6-upgrade).

??? failure "Startup fails: `ENS_X509_SOURCE=header needs ...` or `cannot be combined with SERVER_FORWARD_HEADERS_STRATEGY=native`"
    Header mode needs a proxy secret of at least 32 characters (`ENS_X509_PROXY_SECRET_FILE` or
    `ENS_X509_PROXY_SECRET`) and the CA file (`ENS_X509_TRUSTED_CA_FILE`), and cannot be used with
    the `native` forwarded-headers strategy. Supply them, and use
    `SERVER_FORWARD_HEADERS_STRATEGY=framework`. See
    [Configuration → Client certificates](configuration.md#client-certificates-ensx509).

??? failure "Startup fails reading the consent banner file"
    `ENS_CONSENT_BANNER_FILE` names a file CertAlert can't read. In the release package, put it in
    `tls/` and name it as `/etc/cert-alert/tls/<file>`; with Helm, mount it with `extraVolumes`.

??? failure "`install.sh` refuses to start: plain HTTP to other hosts (from 0.0.3)"
    TLS is off and `CERT_ALERT_BIND_ADDRESS` is not `127.0.0.1`, and `.env` says
    `CERT_ALERT_ALLOW_PLAIN_HTTP=false` (as every new `.env` from 0.0.3 does). Turn TLS
    on, bind to `127.0.0.1` behind your own TLS-terminating proxy, or, for a lab, set
    `CERT_ALERT_ALLOW_PLAIN_HTTP=true`. See [Install → Choose where it listens](install.md#4-choose-where-it-listens).

??? failure "Startup stops: `cert-alert.security.enabled=false` ... allowed only with the 'dev' profile (from 0.0.3)"
    `cert-alert.security.enabled=false` leaves every page and API open to anybody, and from 0.0.3
    it is refused outside the `dev` profile. Remove the setting, or set it to `true`.

## Health

??? warning "`/actuator/health` is DOWN but the UI works"
    The aggregate includes the LDAP indicator and goes `DOWN` when the directory is unreachable,
    while cached data is still served. Use `/actuator/health/liveness` and `/readiness` for
    probes. The release package and the Helm chart already do. See
    [Operator guide → Health checks](operator-guide.md#health-checks).

??? warning "Container or pod is unhealthy after enabling TLS"
    With TLS on, CertAlert serves HTTPS on 8080. The release package's health check tries `/livez`
    over HTTP and then HTTPS, so it keeps working. With Helm, the probes use the metrics port
    (plain HTTP) while `metrics.enabled` is on; with it off, set `tls.enabled: true` in your values
    rather than passing the TLS settings in `extraEnv`, so the probes switch to HTTPS too.

??? warning "Readiness is DOWN: `auditLog` (from 0.0.9 also when the volume is full)"
    The audit file (`ENS_AUDIT_FILE`) cannot be written: its permissions, or from 0.0.9 a full or
    vanished volume, or one with under a megabyte free. The log says which write failed, and the
    delivery panel on the audit log page shows the error. The lines it missed are in the
    database. Free space, or set `ENS_AUDIT_FILE_MAX_TOTAL` (800 MB by default) below the volume's
    size; readiness comes back when a line is written again.

??? info "A database outage does not take pods out of the Service (from 0.0.9)"
    By design: readiness no longer includes the database, which every replica shares. It is still
    `DOWN` in `/actuator/health`; alert on that. See
    [Operator guide → Health checks](operator-guide.md#health-checks).

??? warning "Prometheus gets nothing from `/actuator/prometheus`"
    Prometheus is served only on the management port. Set `MANAGEMENT_SERVER_PORT` (Helm:
    `metrics.enabled`, port 9090) and scrape that port. The release package does not publish it:
    add it to `docker-compose.yml`, bound to an interface only your Prometheus reaches.

## Signing in

??? failure "Single sign-on is refused: the provider left your groups out (`sso_error=groups`, from 0.0.3)"
    The person is in more groups than Entra ID puts in a token (group overage), so the roles their
    groups grant cannot be known and the sign-in is refused, recorded as a failed `auth.login`. In
    the app registration's **Token configuration**, send only the groups assigned to the
    application (`groupMembershipClaims: ApplicationGroup`). See
    [Single sign-on → Microsoft Entra ID](single-sign-on.md#microsoft-entra-id-oidc).

??? warning "Signing out with SAML stays local although `single-logout` is on (from 0.0.3)"
    The startup log says why. SAML single logout needs the service provider's signing key and
    certificate (`CERT_ALERT_SSO_SAML_SIGNING_KEY_LOCATION` and `_CERTIFICATE_LOCATION`, Helm
    `sso.saml.signingSecret`) and identity provider metadata that names a `SingleLogoutService`.
    Once both are there, give the provider the service provider metadata again so it knows
    `<public-url>/logout/saml2/slo`. See [SAML single logout](single-sign-on.md#saml-single-logout).

??? failure "SAML sign-ins fail after the identity provider changed its signing certificate"
    Before 0.0.4 the provider's metadata is read once, at the first sign-in after a start: restart
    CertAlert. From 0.0.4 it is read again every `cert-alert.sso.saml.metadata-refresh` (an hour),
    and at once, at most every five minutes, when a response's signature does not verify, so the
    next sign-in after that works. If the log shows `Could not read the SAML identity provider's
    metadata from ... again`, CertAlert cannot reach the metadata address and is still using the
    old copy: restore the route, or with a `file:` location replace the file. A
    `metadata-refresh` of `0` turns the re-reading off.

??? failure "Nobody can trigger the first sync / no Administration menu"
    `cert-alert.security.admin-identifiers` is empty (the default) or does not name your `uid` or
    your entry's DN. Add your uid (or your entry's DN, as a YAML list item) and restart. An e-mail
    address and a `cn` do not count. See [Security → Roles](security.md#roles).

??? failure "I lost the Administration menu after upgrading"
    `admin-identifiers` named you by something that no longer grants the role: an e-mail address
    (the startup log warns about each one and names the uid to use), a `cn`, display name or
    preferred name. Replace it with your `uid` or your entry's DN, and restart.

??? failure "Client certificate is ignored; I always get the password form"
    - TLS must be enabled with a trust store containing the issuing CA and `client-auth: want`,
      or, behind a proxy, header mode must be set up (`ENS_X509_SOURCE=header`).
    - The certificate must be one the directory publishes **for a person**, and it must already be
      cached: run a sync first.
    - The log shows `Rejecting client certificate '...': the directory publishes no such certificate`
      when the fingerprint is unknown.
    - Server certificates never authenticate.

??? failure "Client certificate refused: `certificate published by more than one person`"
    From 0.0.4. Two or more people's entries publish the certificate presented (a regular and a
    privileged account carrying one card, a shared mailbox certificate), so it cannot say which of
    them is signing in. The log shows `Refusing client certificate '...': N different directory
    entries publish it`, and the audit trail a failed `auth.login` with that reason and the
    certificate's fingerprint. Earlier releases signed in whichever entry the database returned
    first, which could change between requests. Publish the certificate on one person's entry
    only (find the entries by the fingerprint on the **Certificates** page), or have those people
    sign in with the password form or single sign-on.

??? failure "Certificate or single sign-on refused: `directory entry gone`, `account disabled or locked in the directory` or `directory unreachable` (from 0.0.9)"
    Sign-in now reads the matched entry from the directory itself (see
    [Security → Client certificate](security.md#client-certificate-x509)).

    - `directory entry gone`, `account disabled or locked in the directory`: the person's access
      was withdrawn in the directory. That is the point of the check. If the account is not
      locked, check that the service account may read the lock attributes and the lockout policy:
      a lockout whose length cannot be read counts as still locked (set
      `cert-alert.ldap.lockout.assumed-duration` on OpenLDAP with `olcPPolicyDefault`).
    - `directory unreachable`: CertAlert could not read the directory within
      `CERT_ALERT_SIGN_IN_DIRECTORY_TIMEOUT` (10 seconds). Restore the route, or, to sign people in
      from the cache during an outage as before, set `CERT_ALERT_SIGN_IN_WHEN_UNREACHABLE=allow`.

    A password sign-in is not affected by the check: the directory refuses the bind itself.

??? failure "Client certificate refused although the directory publishes it"
    The certificate is revoked or outside its validity dates. The log shows
    `Refusing client certificate '...' published by '...': its authority revoked it`,
    `...: it expired on ...` or `...: it is not valid until ...`, and the audit trail has a failed
    `auth.login` with the reason `certificate revoked`, `certificate expired` or
    `certificate not yet valid`. Sign in with a current certificate or the password form, and have a
    revoked or expired certificate removed from the directory. See [Security → Client certificate](security.md#client-certificate-x509).

??? failure "Client certificate refused: `certificate revoked`, `revocation unknown` or `issuer not allowed`"
    The check at sign-in refused it (see the failed `auth.login` in the audit trail and the
    `Refusing client certificate` line in the log).

    - `certificate revoked`: the CA has revoked it. Use a current certificate.
    - `revocation unknown`: no OCSP or CRL answer. From 0.0.4 such an answer is reused for 30
      seconds, then a minute, then two minutes while the certificate stays unanswered, so allow up
      to two minutes after fixing the cause. Check that CertAlert can reach the responder or
      distribution point (and that `cert-alert.revocation.allowed-hosts` allows it), that the
      issuer's certificate is available (the presented chain, `ENS_X509_TRUSTED_CA_FILE`,
      `issuer-directory` or the trust store), or use `ENS_X509_OCSP_RESPONDER_URL` or
      `ENS_X509_CRL_DIR`. `ENS_X509_REVOCATION_FAIL=open` lets such certificates in, which DISA
      STIG does not allow.
    - `issuer not allowed`: the issuer's DN is not in `ENS_X509_ALLOWED_ISSUERS`. The log names
      it.

??? failure "Header mode: `certificate header not from a trusted proxy` or `certificate not trusted`"
    - The proxy's address is not in `ENS_X509_TRUSTED_PROXIES`, or it did not send the secret in
      `X-ENS-Proxy-Secret`. IPv4 ranges don't match IPv6 addresses: add the proxy's IPv6 range if
      it connects over IPv6.
    - The forwarded certificate does not chain to a CA in `ENS_X509_TRUSTED_CA_FILE`, is out of
      date, or is restricted to another use.

??? failure "An API token answers 401: *The person who created this API token no longer holds a role its scopes need*"
    The creator no longer has the role in the directory (`admin-identifiers`,
    `auditor-identifiers` or a group in `security.groups`; an identity provider's groups do not
    count), or the token was narrowed at one of their sign-ins. Before 0.0.4 a sign-in during
    which the directory could not return the creator's groups narrowed every token they had
    created, for good. From 0.0.4 a sign-in narrows tokens only to the roles the live directory
    gives the creator, and never when it cannot be read. A token is never widened again: create a
    new one and revoke the old.

??? warning "An API token answers 401: *The directory cannot be read to check this API token's creator; try again*"
    Every use of a token reads its creator's entry from the directory. From 0.0.4 a directory that
    cannot be read is asked again after 10 seconds, so the token works again within seconds of the
    directory answering.

??? info "*Your session has ended. Sign in again to carry on.*"
    The session reached its idle or absolute limit, or the person signed in elsewhere beyond
    `ENS_SESSION_MAX_PER_USER`. The audit trail has `auth.session-expired` with the reason. See
    [Configuration → Security headers, banner and sessions](configuration.md#security-headers-banner-and-sessions).

??? failure "A page says a change was not allowed (from 0.0.9)"
    You are still signed in, and the server refused that change for your role (an auditor, or
    a reader where `contact-editors` is `ADMIN`). Before 0.0.9 such a refusal sent you to the
    sign-in page. The refusal is in the audit trail as `access.denied`.

??? info "The consent page appears again after signing out"
    By design: the agreement is kept in the session, so a new session asks again.

??? failure "**I agree** on the consent page answers 429"
    From 0.0.4 one client address may agree at most 10 times a minute (from 0.0.8
    `ENS_CONSENT_BANNER_PER_ADDRESS`; the Helm chart makes it `600` behind its ingress or route
    while `x509.trustedProxies` is empty). If ordinary users see this, CertAlert is seeing one
    address for all of them: a proxy in front that is not in `ENS_X509_TRUSTED_PROXIES`, or
    `SERVER_FORWARD_HEADERS_STRATEGY=framework` not set behind it. Set both, and try again a
    minute later. See
    [Configuration → The client's address behind a proxy](configuration.md#the-clients-address-behind-a-proxy).

??? warning "The audit trail shows the proxy's address for every request"
    From 0.0.4, with `SERVER_FORWARD_HEADERS_STRATEGY=framework`, `X-Forwarded-For` is followed only
    through the proxies listed in `ENS_X509_TRUSTED_PROXIES`, which is loopback by default (and,
    from 0.0.4, in the Helm chart too). Set it to the proxy's own addresses: the compose
    network's subnet for the release package, the ingress controller's or router's pod network
    (`x509.trustedProxies`) with Helm. Without `SERVER_FORWARD_HEADERS_STRATEGY=framework` the
    header is not read at all. See
    [Configuration → The client's address behind a proxy](configuration.md#the-clients-address-behind-a-proxy).

??? failure "A page doesn't work and the browser console reports a Content-Security-Policy violation"
    The page tried to run something the policy blocks. As a temporary escape hatch, set
    `ENS_CSP_REPORT_ONLY=true` and restart, and report the page to ENS Solutions. Don't leave it on.

??? failure "Browsers without a certificate cannot reach the site at all"
    `server.ssl.client-auth` is `need`. Set it to `want`.

??? failure "*That username and password were not accepted by the directory.*"
    The bind failed. Check `cert-alert.security.ldap.user-search-base` / `user-search-filter`, or use
    `user-dn-patterns` if the directory does not permit the service account to search. Confirm
    `cert-alert.security.ldap.enabled` is not `false`.

## Syncing

??? failure "Entries sync but no certificates do"
    Every attribute is populated but every certificate column is empty, with no error. The
    directory does not answer requests for `userCertificate;binary`, which is typical of virtual
    directories (for example Radiant Logic FID 7.4). Set
    `CERT_ALERT_LDAP_BINARY_CERTIFICATE_OPTION=false`. Check with:

    ```bash
    ldapsearch -H "$CERT_ALERT_LDAP_URL" -b "$CERT_ALERT_LDAP_BASE" "(uid=someone)" "userCertificate;binary"
    ldapsearch -H "$CERT_ALERT_LDAP_URL" -b "$CERT_ALERT_LDAP_BASE" "(uid=someone)" userCertificate
    ```

    If you mapped the certificate to a custom attribute name, also declare it under
    `spring.ldap.base-environment.java.naming.ldap.attributes.binary`.

??? failure "Columns are empty for some attributes"
    The attribute names under `cert-alert.ldap.user.*` / `server.*` do not match your directory. A
    wrong name produces an empty column, not an error.

??? failure "Sweep finds zero entries"
    Check `spring.ldap.base`, the `search-base` values (relative to it) and the `search-filter`
    object classes (`icOrgPerson` / `icOrgServer` by default).

??? warning "Servers have no points of contact; log shows `serverPOC value(s) that are not email addresses`"
    `cert-alert.ldap.server.require-email-poc` is `true` and the directory holds names in
    `serverPOC`. Set it to `false` (names then resolve through the identifier index), or fix the
    data at source.

??? warning "A `serverPOC` matches nobody"
    The value may be a team list or an old address. Add it to the right person under
    **Addresses this person answers to** (tick **Group address** for a list), or add contacts on the
    server directly. If the directory stores it in a non-schema attribute, list that attribute in
    `cert-alert.ldap.user.additional-email-attributes`.

??? warning "`Skipping the scheduled ... job: it is running, or has just run, on this replica or another`"
    A run outlasted its interval, or another replica took this firing. Normal occasionally on very
    large directories; if persistent, space the crons further apart or tune `page-size` /
    `batch-size` / `search-timeout`.

??? failure "A sweep ends `FAILED` with `SizeLimitExceededException`"
    From 0.0.4. The directory cut the search short at its size limit, and CertAlert no longer
    treats the part it got as the whole directory (earlier releases ended such a sweep as a
    success, never alerted on anybody past the limit, and with prune on deleted them later).
    Paging does not help where the server counts the limit across all the pages of a search (389
    Directory Server has `nsslapd-pagedsizelimit` and OpenLDAP `size.prtotal` for this; check your
    server's documentation). Raise or lift the size limit for CertAlert's service account in the directory,
    then run **Sync directory**. `cert-alert.ldap.count-limit` above `0` is the one case where
    stopping at a limit is not an error.

??? warning "A sweep ends `COMPLETED_WITH_ERRORS`; the log shows `Failed to write ... entry '<dn>'`"
    That entry could not be stored and was skipped; from 0.0.4 its neighbours in the batch are
    written (the run's `errors` counts entries). The log line carries the database's reason.
    While a sweep of a kind keeps ending with errors, the prune leaves that kind in place.

??? warning "Prune deleted nothing: the run is `COMPLETED_WITH_ERRORS`, the log shows `Prune: left ... in place`"
    From 0.0.4 a prune deletes the unseen people, or the unseen servers, only when a sweep of that
    kind has finished `COMPLETED` (no errors) since they were last seen, and only when they are at
    most `cert-alert.ldap.prune.max-share` (10%) of that kind. The log line says which applies.
    Get the sweep to complete cleanly first. If the directory really has lost more than a tenth of
    its people or servers, raise `max-share` (`CERT_ALERT_LDAP_PRUNE_MAX_SHARE`, for example
    `0.5`) for one run and set it back. See
    [Operator guide → What a prune will not delete](operator-guide.md#what-a-prune-will-not-delete).

??? failure "`GET /api/v1/sync/runs` or a preview answers 403"
    From 0.0.4 the run log and the prune and certificate clean-up previews need an administrator
    or auditor (an API token: `jobs:read` for the runs, `admin` for the previews). A run's
    message can carry the directory's own error text.

??? failure "No scheduled jobs run at all"
    `cert-alert.ldap.sync.enabled` is `false`. That switch disables the
    whole scheduler, including revocation and the round-up. From 0.0.8 a startup warning names
    every job it turns off.

??? failure "A sweep ends `FAILED` because a paged search cannot move on (from 0.0.9)"
    A server, or a proxy or virtual directory in front of one, dropped the paged results response
    control or handed back the same page again. Earlier releases read the same entries for ever.
    Check whatever sits between CertAlert and the directory. A cookie that stays the same from page
    to page is fine (389 Directory Server pages that way).

??? info "Entries whose DN holds `/` or `\` disappeared, or lost their added contacts (before 0.0.9)"
    In 0.0.8 and earlier, every sweep removed such an entry (`cn=HTTP/web01`, an entry under
    `ou=R&D/Eng`) from the cache, with its added contacts, and the changelog connector did so on
    every change to it. From 0.0.9 they are cached and kept. The contacts added to them before are
    gone: add them again.

??? warning "*Use not known* on credentials, or missing revocation/risk data after an upgrade"
    These are read when a certificate is parsed. Rows cached by an earlier version lack them until
    a sweep re-reads them. Run **Sync directory**.

## Changelog connector

??? failure "Connector errors in a loop / always empty"
    - The directory may not publish `cn=changelog`, or it uses a different suffix (`base-dn`).
    - Reading `cn=changelog` is usually a **separate ACL grant**: an account that reads every entry
      can still see an empty changelog.
    - Check `GET /api/v1/changelog` for `lastError`.

??? warning "`changeNumber` comparisons look wrong"
    Directories without an integer ordering index on `changeNumber` may compare it as a string.
    CertAlert re-checks each change number against its cursor, so changes are not applied out of
    order, but index the attribute for efficiency.

??? info "A full sweep started on its own"
    Either the first start with no stored position (`full-sync-on-first-run`) or the changelog was
    trimmed past the stored position (`full-sync-on-gap`; counted in `gapsDetected`), or from
    0.0.9 the stored position is past the directory's `lastChangeNumber` (a changelog
    re-initialised or restored, or another server's numbering).

??? info "The badge says *Ahead of the directory* (from 0.0.9)"
    The stored position is past the directory's newest change, and the connector is sweeping to
    follow the new numbering. It clears once it does; `lag` is negative meanwhile.

??? warning "The log warns that the directory publishes no changelog bounds (from 0.0.9)"
    The directory does not publish `firstChangeNumber` and `lastChangeNumber` on its root DSE, or
    does not show them to the service account. The connector follows the changelog without them,
    but cannot detect gaps or resets. Grant the service account read access to them.

## Notifications and email

??? failure "Nobody is notified about anything after upgrading (from 0.0.8)"
    The **allowed base DNs** list is empty, and while it is, nobody is notified about anything: no
    round-up, no alert on the Notifications page, no email to a point of contact. The log says
    `No allowed base DNs are set, so no notifications are sent to anybody` at startup and at every
    round-up, and administrators see a notice under the bar. Add the base DN of each part of the
    directory you are answerable for on the Notifications page, or start the list with
    `CERT_ALERT_NOTIFICATIONS_ALLOWED_BASE_DNS_0`, `_1`, ... (Helm `notifications.allowedBaseDns`)
    and restart. In 0.0.8 the page's **Add** button did nothing (a script error); use the setting
    or the API there, or upgrade to 0.0.9. See
    [Admin guide → Allowed base DNs](admin-guide.md#allowed-base-dns).

??? info "Some people or servers are never notified about (from 0.0.8)"
    They are outside every allowed base DN. The Allowed base DNs card says how many are, and a
    round-up run from the page says how many entries it left out. A base matches by DN component,
    so `ou=OtherServers,dc=example,dc=gov` is not under `ou=Servers,dc=example,dc=gov`.

??? failure "Round-up email is not sent"
    - `cert-alert.notifications.email.enabled` must be `true` and `spring.mail.*` configured.
    - `cert-alert.notifications.email.dry-run` (`CERT_ALERT_EMAIL_DRY_RUN`) may be `true`.
    - `cert-alert.notifications.digest.enabled` may be `false`, or the scheduler is off.
    - Use **Dry run** on the Notifications page: it shows who would hear, the messages, any build
      failures in red, and a note explaining an empty result.

??? failure "Operator alert emails are not sent"
    Check `cert-alert.alerts.email.enabled: true`, `cert-alert.alerts.email.to` (an empty list logs
    *Email alerts are enabled but no recipients are configured*) and `spring.mail.*`. The audit trail
    records **Alert failed** per channel when a send throws.

??? warning "The round-up reports certificates beyond 30 days / not enough"
    The window is set on the Notifications page (stored in the database) and overrides
    `cert-alert.notifications.digest.window`. It is independent of `warning-threshold-days`, which
    controls the *Expiring soon* status.

??? warning "Log says `Expiry digest: more than N ...`"
    One of the round-up's reads stopped at `cert-alert.notifications.digest.scan-limit` (10,000 by
    default). If the message is about certificates that `expire in the next D day(s)`, the round-up
    reports the soonest N and the rest wait for a later run. If it is about `expired certificate(s)`,
    it reports the most recently expired and leaves out older ones. Raise
    `cert-alert.notifications.digest.scan-limit`, or remove expired certificates that are no longer
    needed from the directory. Until a run completes within the limit, round-ups that no longer apply
    are left in place.

??? info "A renewed certificate still appears"
    It drops out once the entry publishes a newer, unexpired certificate with the **same subject
    and the same use**. Check that the renewal was published to the directory and synced. From
    0.0.4 a person's expired signing or encryption certificate that was **not** renewed stays in
    the round-up although the other half of the pair is current.

??? warning "The round-up says *Stopped at the 500 message cap for one run*"
    More messages were due than `cert-alert.notifications.email.max-per-run` allows. From 0.0.4
    the soonest expiries are mailed first and the longest-expired wait; the note gives the number
    held back, and everybody is still told on the Notifications page. Raise `max-per-run`, or
    remove long-expired certificates nobody needs from the directory.

??? info "Two alerts arrived about the same certificate"
    From 0.0.4 a certificate is alerted on when it comes into the warning window (`WARNING`) and
    once more when it comes inside `cert-alert.critical-threshold-days` (`CRITICAL`, 7 days by
    default), on every alert channel, as a notification and as a `certificate.expiring` webhook.

??? info "Somebody gets one round-up email for several entries"
    From 0.0.4 the round-up sends one message per address. Where several entries publish the same
    address, their certificates are in the one message. Each entry still has its own round-up on
    the Notifications page.

??? info "The round-up says *N message(s) queued; another replica is sending* (from 0.0.9)"
    Another replica was sending the outbox, so this run left its messages to that replica's pass.
    They go with it; nothing to do. Before 0.0.9 they were counted as emailed.

??? warning "Email is late or doesn't arrive; the log shows `Could not send the ... email`"
    The mail server refused it or did not answer. The message stays in the outbox and is tried
    again (a minute later, doubling up to an hour apart) for three days, then given up on with
    `Gave up on the ... email`. Check `SPRING_MAIL_*`, the timeouts and the server's reason in the
    log. `ens_certalert_mail_outbox{state="pending"}` shows how many are waiting.

??? failure "Custom template edits have no effect"
    - From 0.0.7 an edit made on **Administration › Email templates** wins over the template
      directory. The **Templates** table says where each half comes from now (*Edited here*,
      *Override directory*, *Packaged*); **Reset to default** hands a template back to the
      directory.
    - Files must be under an `email/` subdirectory of the configured directory.
    - From 0.0.7 templates are read again as each round-up starts, so an edit takes effect at the
      next run. Before 0.0.7 they were read once and cached: restart.

??? failure "A template is refused after upgrading to 0.0.7, or the dry run shows a message that could not be built"
    From 0.0.7 every email template is rendered in a sandbox, template directory files included. A
    file that calls a method on the model, reaches for a bean or a type, uses `th:utext` or
    `[(...)]`, inserts from a template other than `email/fragments`, or uses preprocessing
    (`__${...}__`) is refused where it used to render. The **Email templates** page shows it with
    the reason, line by line. Paste the file into the editor and press **Preview** to see every
    reason without saving anything, change the expression to read the round-up's own properties
    (see [Admin guide → The sandbox](admin-guide.md#the-sandbox)), and save it there or in the
    directory. A CSS rule written `*{` reads as an expression: write `* {`.

??? failure "Saving an email template: *The sandbox will not take this*"
    Every reason is listed with its line, and nothing was saved. The save also renders the template
    against every sample round-up, so a property the round-up does not have (`${digest.nmae}`) is
    refused here rather than at the next run.

??? failure "Saving an email template is refused because another version was saved (from 0.0.9)"
    Somebody saved, reverted or reset the template after you opened it. Nothing of yours was
    saved. Load the template again, redo your change and save.

??? failure "A template preview or save says the template *does too much*, or is turned away as busy"
    From 0.0.8 a rendering stops past two million expressions or 32 MB written, and from 0.0.9
    also past 1,000 operations in one expression, 32 MB produced by expressions, a joined list of
    1 MB or the time limit (5 seconds for a preview or a save's check). A real round-up is far
    inside these: look for loops inside loops. From 0.0.9 an inline list (`{1, 2, 3}`) is refused,
    and two previews or saves render at once on each replica: try a third again a moment later.

??? info "No **Send a test to me** on the Email templates page"
    It is offered only where a mail server is configured (`spring.mail.host`), and only to
    administrators. The test goes to your own address in the directory; an account the directory
    publishes no address for cannot be sent one.

??? failure "Webhook deliveries fail through the egress proxy (from 0.0.3)"
    - The proxy answers `CONNECT` with something other than 2xx: a 407 means it wants credentials
      (`CERT_ALERT_WEBHOOKS_PROXY_USERNAME` with `_PASSWORD_FILE` or `_PASSWORD`); a 403 usually
      means its rules allow names only. CertAlert asks for a tunnel to the receiver's **address**,
      never its name, so allow the receivers' addresses (Squid `dst`, not `dstdomain`).
    - CertAlert still resolves the receiver's name itself: the host or pod needs DNS for it, even
      behind the proxy.
    - With the Helm chart's NetworkPolicy on, the pod must reach the proxy
      (`networkPolicy.egress.extra`).
    See [Webhooks → Through an egress proxy](webhooks.md#through-an-egress-proxy).

??? info "A webhook's deliveries end with *The webhook is disabled*"
    From 0.0.4, disabling a webhook gives up on what was still queued for it. Enable it again for
    new events; what was given up on is not sent later.

## Revocation

??? warning "Many certificates are *Unknown*"
    No reachable CRL/OCSP for them. Configure `cert-alert.revocation.default-crl-url` (preferred)
    or `default-ocsp-url` for certificates that name none, and populate `issuer-directory` (OCSP
    needs issuer certificates). Check outbound access from CertAlert to the distribution points.

    From 0.0.4 the certificate's revocation detail also says when a list was fetched but does not
    count:

    - `... is out of date: its next update was due ...`: the authority is serving a CRL past its
      `nextUpdate`. Certificates on it are still *Revoked*; the rest are *Unknown* until the
      authority publishes a current list;
    - `The CRL from ... is issued by ..., not by the certificate's issuer`: with no issuer
      certificates configured, the list (often `default-crl-url`) belongs to another authority;
    - `The CRL from ... is not signed by the certificate's issuer`: an issuer certificate is in
      `issuer-directory` and the list's signature does not verify against it.

    A distribution point that fails, or serves an out-of-date list, is asked again after two
    minutes.

??? info "A revoked certificate's detail says *Still revoked; the last check got no answer*"
    From 0.0.4 a check that gets no answer does not undo a revocation already found. The
    certificate stays *Revoked* with its date and reason until an authority says otherwise.

??? warning "A CRL or responder is refused: the log warns about a refused address"
    The fetch policy does not allow it:

    - link-local and cloud metadata addresses are never fetched from (from 0.0.9 the list every
      outbound connection refuses, IPv6 forms carrying them included: see
      [Security → Outbound connections](security.md#outbound-connections));
    - loopback (`localhost`, `127.0.0.1`, `::1`) only when named in
      `cert-alert.revocation.allowed-hosts`;
    - with `allowed-hosts` set, any host not in it;
    - from 0.0.9, with `cert-alert.revocation.block-private-networks: true`, a private address
      that `allowed-hosts` does not name;
    - an IPv4 range in `allowed-hosts` does not match a host that resolves to an IPv6 address.

    Add the host (or its range, in the right address family) to
    `CERT_ALERT_REVOCATION_ALLOWED_HOSTS`. The hosts of `default-ocsp-url` and `default-crl-url`
    are always allowed. The result is *Unknown* until the fetch succeeds.

??? info "Results say `(signature not verified)`"
    No issuer certificate was available to verify the CRL. Populate `issuer-directory`; set
    `allow-unverified-crl: false` to treat such results as *Unknown*. From 0.0.8 certificate
    clean-up does not delete a certificate revoked only by such a list: the run counts it as
    `unverified`.

??? info "A certificate's revocation detail says only *did not answer* or *not one this deployment fetches from* (from 0.0.9)"
    What a certificate shows is general, since anybody who can see the certificate sees it and the
    address is whatever its issuer wrote. The specifics (the status, the refused connection, the
    timeout) are in the log.

??? warning "The revocation run stopped after 20 hours (from 0.0.8)"
    It reached `cert-alert.revocation.max-run-time`. The next run starts from the beginning. A run
    that long usually means responders that do not answer: from 0.0.8 one that fails five times in
    a row is left alone for five minutes, but a large directory with many such certificates can
    still take long. Set `default-crl-url` or `allowed-hosts`, or check the outbound route.

## Endpoint probe

??? info "No Endpoint card on a server page"
    Shown only when `cert-alert.probe.enabled` is `true`, the entry has a `serverURL` or
    `icServerAddress`, and you may manage that server (point of contact, project administrator or
    admin). From 0.0.8 it is not shown to auditors.

??? failure "The probe answers *refused* for an entry pointing at `localhost` or a private host (from 0.0.8)"
    The host resolves to an address in `cert-alert.probe.refused-networks` (loopback, link-local,
    unspecified, multicast and broadcast by default). Before 0.0.8 the probe connected wherever the
    entry pointed. To probe loopback, set the list without it; from 0.0.9 link-local, cloud
    metadata, unspecified, multicast and broadcast addresses are refused whatever it says.

??? failure "The probe answers `409` or `503` (from 0.0.9)"
    `409`: the same server was probed less than `cert-alert.probe.cooldown` (10 seconds) ago, on
    any port. `503`: `cert-alert.probe.concurrent` (4) probes are running on this replica. Try again
    a moment later.

??? info "An endpoint given as an IP address said *Name does not match the certificate* (before 0.0.9)"
    From 0.0.9 an address endpoint is matched by an IP-address SAN holding the same address
    (`[2001:db8::1]` matches `2001:db8:0:0:0:0:0:1`), and never by a DNS name or the common name.

## Post-quantum

??? info "No **Post-quantum** on the bar, or no readiness cards (from 0.0.7)"
    Post-quantum readiness is part of risk analysis: the license must include `risky-names`. The
    certificates are classified either way, so the page is complete as soon as the feature is
    licensed.

??? info "No **Post-quantum TLS** card on a server page"
    It needs both `risky-names` and `endpoint-checks` in the license. It is then shown to whoever
    may run the test on that server (point of contact, project administrator or administrator), and
    to everybody else once the server has results.

??? failure "The TLS test answers *Probing unavailable*, *Nowhere to test*, *Tested moments ago* or *Busy*"
    - *Probing unavailable*: `cert-alert.probe.enabled` is `false`.
    - *Nowhere to test*: the entry publishes neither a `serverURL` nor an `icServerAddress`.
    - *Tested moments ago*: one test per server per `cert-alert.pqc.endpoint-test.cooldown`
      (30 seconds); the message says when it can run again. From 0.0.8 also while a test of the
      same server is running, on any replica.
    - From 0.0.8, busy (`503`): `cert-alert.pqc.endpoint-test.concurrent` (4) tests are running on
      this replica. A test takes at most `endpoint-test.time-limit` (60 seconds); questions not
      asked by then are reported as not asked.

??? failure "A TLS test is an **Error**: *... resolves to ..., in ..., which cert-alert.pqc.endpoint-test.refused-networks refuses*"
    The entry's host resolves to an address in a refused range: loopback, link-local (where cloud
    metadata services listen), unspecified, multicast or broadcast by default. That is deliberate:
    the directory decides the address, not the person pressing **Test**. Correct the entry, or, if
    a range is genuinely yours to test, set `refused-networks` without it (the list replaces the
    default). Other errors are the connection's own: a timeout, refused connection or unknown host.

??? info "The **Certificate** check says *The served certificate could not be read*"
    Java 21, which CertAlert runs on, cannot complete a handshake with a server whose only
    certificate is ML-DSA, or with one that refuses classical key exchange altogether. The key
    exchange checks still ran; the certificate is not judged. Its class from the directory's copy
    is on the server's **Post-quantum readiness** card.

??? info "*N certificate(s) have not yet been classified under the policy in force*"
    After an upgrade or a policy change the classification runs in the background, a page at a
    time; the log says `Post-quantum classification under ...: N examined, M changed` when it
    finishes. Certificates cached before 0.0.7 are classified from their algorithm names until a
    sweep records their OIDs: run **Sync directory** once after upgrading.

??? warning "The Post-quantum page warns that the framework's values are unverified"
    The CNSA 2.0 framework's dates and parameter sets could not be checked against the NSA's
    documents when the standards file was written, and are marked unverified. Confirm them against
    the NSA documents before relying on them, or use a NIST framework. See
    [Post-quantum compliance](post-quantum.md).

??? failure "An auditor's post-quantum export is refused (`403`) (0.0.7)"
    In 0.0.7 the rule that keeps auditors read-only lets the certificate export through but not the
    two post-quantum exports. Fixed in 0.0.8. On 0.0.7 an auditor can read the same rows on the
    page; an API token with `certificates:read` can download the files.

??? info "A post-quantum TLS test kept before 0.0.9 shows no checks"
    Its checks quoted a long issuer name, and were cut to fit the column and read back as none.
    From 0.0.9 (`V48`) the column holds them whole and each check's text is bounded. Run the test
    again.

??? info "Certificates moved from *Quantum-safe* after upgrading to 0.0.9"
    From 0.0.9 the signature is held to the policy for every post-quantum key (a composite
    signature by its post-quantum half), and an unrecognised signature is never quantum-safe. The
    upgrade classifies every certificate again; the reason on each says why. See
    [Post-quantum compliance](post-quantum.md#where-every-certificate-stands).

## Exports

??? failure "An export answers `429 Too Many Requests` (from 0.0.9)"
    The replica is writing `cert-alert.exports.max-concurrent` (2) downloads already: certificate
    exports and post-quantum files together. Wait for `Retry-After` (30 seconds) and ask again.
    Nothing was exported or audited. To allow more, raise `CERT_ALERT_EXPORTS_MAX_CONCURRENT`, and
    `CERT_ALERT_DB_POOL_SIZE` with it.

??? info "A download breaks off part way (from 0.0.8)"
    The database or the cursor failed after the first rows were sent. From 0.0.8 the connection is
    closed without ending the response, so the browser or script reports a failed download.
    Before, a short file that looked whole was saved. Try again; the log has the cause.

## Directory writes

??? failure "Certificate clean-up or attribute edits are refused"
    The directory's access control has the last word. Grant the service account write access to
    the certificate attribute (clean-up) or to exactly the editable attributes. If CertAlert binds
    anonymously, edits are not possible.

??? info "Manual certificate clean-up did nothing"
    It is a no-op unless `cert-alert.ldap.certificate-cleanup.enabled` is `true`.

## License

??? failure "*That license was not installed. This license starts on …*"
    From 0.0.4 a license that is not yet valid, or has already expired, is not installed while the
    installed license is in full effect, so an early upload of next term's license no longer
    leaves CertAlert unlicensed until its start date. The installed license stays in force, and
    the refusal is recorded as `license.rejected`. Upload the new license on or after its start
    date.

??? warning "The license message says this server's clock is behind"
    From 0.0.4 CertAlert records the latest time it has seen, about once an hour. When the host's
    clock is more than a day behind that, licenses are checked as of the recorded time less a
    day, so setting the clock back does not bring an expired license back. Correct the host's
    clock (NTP); ordinary corrections of less than a day change nothing.

??? failure "A license is treated as expired early, after a clock ran ahead"
    The recorded time only goes up, and every replica shares it. If any replica's clock was ever
    more than a day **ahead** when it recorded the time (a bad hardware clock or NTP, a virtual
    machine restored from a snapshot, a test that set the clock forward), every replica checks
    licenses as of that future time until real time catches up, and a license that expires before
    then is treated as expired (read-only, then unlicensed). Keep every replica's clock in sync.
    Once the clocks are right, set the recorded time to now in the database (PostgreSQL or H2):

    ```sql
    UPDATE ens_license_installation
       SET latest_seen_ms = CAST(EXTRACT(EPOCH FROM CURRENT_TIMESTAMP) * 1000 AS BIGINT)
     WHERE product = 'certalert';
    ```

    Each replica reads it again within the hour, or at once when it restarts.

## Audit trail

??? failure "**Verify integrity** reports events missing after upgrading"
    From 0.0.4 verification checks both ends of the trail: the oldest retained event must be seq 1
    or the one right after the last event retention pruned, and the newest must be the chain
    head. Messages such as `seq N to M are missing; retention has pruned nothing` or
    `seq N to M are missing (the chain head is at seq M)` mean events were removed from
    `audit_event` by something other than CertAlert's retention (rows deleted by hand, a table
    restored without `audit_chain_head`). Earlier releases reported such a trail as intact.
    Compare with the copies in your SIEM. A restore must bring back `audit_event` and
    `audit_chain_head` together, from the same backup. See [Audit logging](../audit-logging.md).

??? info "Two `access.denied` events for one burst of refusals"
    From 0.0.4 the first refusal is recorded at once (`details.count` 1). Identical refusals in
    the next 60 seconds are recorded as one more event, with their number in `details.count` and
    `details.collapsed` set. From 0.0.9 refusals for somebody not signed in are collapsed by
    address and reason whatever the path (`details.anyPath`).

??? failure "The audit log's search answers that it needs a From date (from 0.0.9)"
    A free-text search reads every event in its window, so it needs **From**, at most 92 days
    before **To** (or today), on the page, the events API and the export. The page fills **From**
    with 30 days ago as you type; a script sends `from` (and `to`).

??? failure "`GET /api/v1/admin/audit/export` answers `405` (from 0.0.9)"
    The audit export is a `POST`, with the same filter fields as query or form fields. Change the
    script's method.

??? info "**Verify integrity** says a verification is running already (from 0.0.8)"
    One runs at a time across every replica; its result will be recorded as `audit.verified`. Try
    again once it has finished.

??? info "The delivery panel shows *n/a* as stdout's and the file's backlog (from 0.0.9)"
    By design: each replica writes them as its events commit, so nothing waits for them. Before
    0.0.9 a replica just restarted showed the whole trail as waiting there.

??? info "A SIEM pull reader is told `prunedThrough` above its cursor (from 0.0.9)"
    Retention waits for HEC and syslog, not for pull readers, and has deleted the events between
    the reader's `after` and `prunedThrough`. Pull more often, or keep events longer
    (`ENS_AUDIT_RETENTION_DAYS`).
