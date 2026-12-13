# Webhooks

CertAlert can tell other systems what happened by posting signed HTTPS requests: to an integration
of your own, to a Slack channel or to a Microsoft Teams workflow. Webhooks are managed on
**Administration › Integrations** (`/admin/integrations`): administrators add, change, test and delete them;
auditors can look.

Nothing is sent until an administrator adds a webhook.

## Adding a webhook

An administrator enters an `https://` URL, picks the events and a format, and is shown the
endpoint's **signing secret** (`whsec_…`) once. **New secret** replaces it (the new one is shown
once); **Send a test** posts a `webhook.test` event. The page shows each endpoint's delivery log.

**Disable** stops a webhook without deleting it or its delivery log; **Enable** starts it again.
From 0.0.4, disabling also gives up on what is still queued for it (the delivery log shows *The
webhook is disabled*); earlier releases kept posting queued deliveries for up to a day. **Send a
test** still reaches a disabled webhook. Disabling or renaming a webhook does not look its host up
again, so a webhook whose host name no longer resolves, or that a tightened `allowed-hosts` no
longer covers, can still be disabled. Changing the URL checks the new address as for a new
webhook.

| Event | When |
|---|---|
| `certificate.expiring` | A certificate moved into its warning window (the same alert the e-mail channel sends). From 0.0.4 it is sent once more for the same certificate, with `data.severity` `CRITICAL` instead of `WARNING`, when the certificate comes inside `critical-threshold-days` (7): a receiver that de-duplicates on the fingerprint should take the severity into account. From 0.0.4 none is sent for a certificate its entry has already renewed |
| `certificate.expired` | A certificate expired. From 0.0.4 not sent for one already renewed |
| `job.completed`, `job.failed` | Any run of a job, scheduled or started by hand, ended |
| `webhook.test` | **Send a test** on the Integrations page |

| Format | Body |
|---|---|
| **CertAlert JSON** | `{"id","type","createdAt","summary","data":{…}}`, for an integration |
| **Slack** | An incoming-webhook `text` message |
| **Microsoft Teams** | An Adaptive Card message, for a Teams workflow's "When a webhook request is received" |

From 0.0.9 a Slack or Teams message is the summary as **plain text, on one line**: names in it come
from the directory, so for Slack `&`, `<` and `>` are sent as `&amp;`, `&lt;` and `&gt;` (no
`<!channel>`, mention or labelled link), and for Teams `\ [ ] ( ) * _` are escaped with a
backslash (no Markdown link or emphasis). Both show the same words as before; a Teams workflow that
reads the card's text itself sees the backslashes. Before 0.0.9 a name such as `<!channel>` in the
directory notified a whole Slack channel. CertAlert JSON sends the summary and data as they are.

**The URL is a secret too.** A Slack or Teams webhook URL is its own credential, so only
administrators see a webhook's whole URL. Auditors, and the audit trail, see its scheme and host
(`https://hooks.slack.com/[redacted]`).

## Verifying a delivery

Each post carries:

```text
X-CertAlert-Event: certificate.expiring
X-CertAlert-Delivery: 3f0b9c1e-…        # the event id; the same on every retry: de-duplicate on it
X-CertAlert-Timestamp: 1792569600
X-CertAlert-Signature: t=1792569600,v1=5f2c…   # hex HMAC-SHA256 of "<t>.<raw body>" under the secret
```

Check the HMAC over the **raw bytes** of the body, compare in constant time, and refuse a timestamp
more than five minutes from now:

=== "Python"

    ```python
    import hashlib, hmac, time

    def verify(secret: str, header: str, body: bytes, tolerance: int = 300) -> bool:
        parts = dict(p.split("=", 1) for p in header.split(","))
        t, given = int(parts["t"]), parts["v1"]
        if abs(time.time() - t) > tolerance:
            return False
        expected = hmac.new(secret.encode(), f"{t}.".encode() + body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, given)
    ```

=== "Java"

    ```java
    Mac mac = Mac.getInstance("HmacSHA256");
    mac.init(new SecretKeySpec(secret.getBytes(UTF_8), "HmacSHA256"));
    String expected = HexFormat.of().formatHex(mac.doFinal((t + "." + body).getBytes(UTF_8)));
    boolean ok = MessageDigest.isEqual(expected.getBytes(US_ASCII), given.getBytes(US_ASCII))
            && Math.abs(Instant.now().getEpochSecond() - t) <= 300;
    ```

Answer 2xx quickly and do the work afterwards; a receiver slower than the read timeout is retried.
Delivery is **at least once**, so de-duplicate on `X-CertAlert-Delivery`.

## Delivery

An event is written to `webhook_delivery` in the same transaction as whatever raised it (from
0.0.8, for an expiry alert, a transaction of its own once the page that raised it has committed),
and posted after the commit by one replica (claimed in the database, under a lock), with a
5-second connect and 10-second read timeout. From 0.0.8 the enabled webhooks are read once every 30
seconds rather than for every event: a change made on one replica is seen by the others within
those 30 seconds.

- A **2xx** answer is delivered. Anything else (a timeout, a 5xx, a redirect, which is never
  followed) is retried after `retry-initial` (1 minute), doubling up to `retry-max` (1 hour), until
  the delivery is `give-up-after` (a day) old.
- From 0.0.4 the answer is taken from its status line and headers as soon as they arrive. A
  receiver, or a proxy in front of it, that answers 2xx and then keeps the connection open is
  delivered to; earlier releases waited for the connection to close, recorded such a try as
  unanswered and posted the same event again.
- Delivered and failed rows are kept for `keep` (14 days).
- **A dead receiver holds up nobody else.** A pass of the sender starts no try after `run-budget`
  (40 seconds); one endpoint gets at most `endpoint-tries-per-run` (10) tries and `endpoint-budget`
  (20 seconds) of a pass. A try an endpoint does not answer at all puts that endpoint's other waiting
  deliveries back to the same retry time, and the endpoint is left alone for the rest of the pass.
  What a pass does not reach waits for the next one (`poll-interval`, 30 seconds).
- A watchdog closes the connection at `delivery-timeout` (30 seconds), whatever it is waiting on.

## Where a webhook may go

- `https://` only, with no credentials in the URL.
- When a webhook is added or its URL changed, and again at every send, the host is resolved and
  every address it resolves to is checked (from 0.0.4 a save that keeps the URL, such as disabling
  or renaming, does not resolve it again). Never allowed: loopback; link-local (169.254.0.0/16 and fe80::/10, so never a cloud
  metadata service); the other metadata addresses (AWS's fd00:ec2::254, Alibaba's 100.100.100.200,
  Azure's 168.63.129.16, and from 0.0.9 Google's fd20:ce::254 and Oracle's 192.0.0.192);
  unspecified, multicast or broadcast addresses; an IPv6 address carrying one of those or
  loopback (IPv4-compatible, 6to4, NAT64); Teredo (2001::/32); the local-use NAT64 prefix
  (64:ff9b:1::/48); and IPv4-mapped or translated (::ffff:0:0/96) addresses. From 0.0.9 these are
  the addresses the endpoint probe, the post-quantum TLS test and revocation fetches refuse too
  ([Security → Outbound connections](security.md#outbound-connections)).
- The post goes to the address that was checked, with TLS SNI and certificate host-name verification
  against the URL's host and the JVM's trust store. A name that later resolves somewhere internal
  (DNS rebinding) is refused at the send.
- **Private addresses** (10/8, 172.16/12, 192.168/16, 100.64/10, fc00::/7) are governed by
  `cert-alert.webhooks.block-private-networks` and `allowed-hosts`; see
  [Private networks](#private-networks) below.
- Narrow it further with `cert-alert.webhooks.allowed-hosts` (names, `*.suffix`, CIDR ranges):
  once set, a webhook may go only to the hosts it lists.
- **Webhooks connect directly**, unless an [egress proxy](#through-an-egress-proxy) is set (from
  0.0.3). The JVM's `https.proxyHost` and `HTTPS_PROXY` are not used. With the Helm
  chart's NetworkPolicy on, `networkPolicy.egress.web` must reach the receivers.

### Through an egress proxy

!!! info "From 0.0.3"
    Earlier releases always connect directly. The proxy settings are unset by default: webhooks
    keep connecting directly until you set them.

Where the only way out is an HTTP forward proxy, set `cert-alert.webhooks.proxy.host` and
`cert-alert.webhooks.proxy.port` (`CERT_ALERT_WEBHOOKS_PROXY_HOST` and `_PORT`; Helm
`webhooks.proxy.host` and `.port`, port default `3128`). The address rules above still hold through it:

- CertAlert still resolves the receiver's name itself and checks every address, then asks the proxy
  for a tunnel to the address it checked, as an address literal (`CONNECT 203.0.113.10:443`), never
  to the name, so the proxy has nothing to resolve again. TLS, with SNI and certificate verification
  against the URL's host, runs end to end through the tunnel.
- **So the CertAlert host still needs DNS for the receivers' names**, and a proxy whose rules allow
  only names (Squid `dstdomain`) must allow the receivers' addresses instead (`dst`).
- Anything but a 2xx answer to `CONNECT` (a 407, a 403, a redirect) is a failed delivery, retried
  like any other.
- The proxy itself is yours and is not held to the address rules. With the Helm chart's
  NetworkPolicy on, let the pod reach it with `networkPolicy.egress.extra`.

If the proxy wants credentials (HTTP Basic): `cert-alert.webhooks.proxy.username`
(`CERT_ALERT_WEBHOOKS_PROXY_USERNAME`) with either `cert-alert.webhooks.proxy.password-file`
(`CERT_ALERT_WEBHOOKS_PROXY_PASSWORD_FILE`, a file holding the password, read at each connection so it
can be rotated) or `cert-alert.webhooks.proxy.password` (`CERT_ALERT_WEBHOOKS_PROXY_PASSWORD`). Helm:
`webhooks.proxy.username` and `webhooks.proxy.password`, or `webhooks.proxy.existingSecret` with
`.existingSecretKey` (default key `webhooks-proxy-password`); the chart's default values carry no
password. The credentials are never logged, and reach the proxy in clear, as with any HTTP proxy.

A proxy setting that cannot work stops CertAlert starting: a host without a port, a password
without a user, both a password and a password file, or an unreadable password file.

### Private networks

!!! info "From 0.0.3"
    Earlier releases allow private addresses unless `block-private-networks: true` is set. 0.0.3
    changed the default as described here.

`cert-alert.webhooks.block-private-networks` (`CERT_ALERT_WEBHOOKS_BLOCK_PRIVATE_NETWORKS`, Helm
`webhooks.blockPrivateNetworks`) has three states:

| Setting | Private addresses |
|---|---|
| Unset (the default from 0.0.3) | Refused for webhooks saved from now on. A webhook that existed at the upgrade keeps its address until its URL is changed, and is named in a warning at every start |
| `true` | Refused for every webhook |
| `false` | Allowed for every webhook, as releases before 0.0.3 did. A warning is logged at every start |

Which webhooks keep their address is recorded by migration `V29`
(`webhook_endpoint.private_networks_allowed`), which marks every webhook that exists when 0.0.3
or later first starts. Once such a webhook's URL is changed, the new address is checked like any new
webhook's. Nothing stops working on the upgrade.

A receiver inside your network, such as a chat bridge or a ticketing relay, is let in by
`allowed-hosts`: a host it names, or an address in a CIDR range it lists, may be private whatever
`block-private-networks` says. This is the way to keep an internal receiver for good. Loopback,
link-local and the metadata addresses stay refused whatever `allowed-hosts` says.

## Secrets at rest

The signing secret has to be kept to sign with, and the URL to send to. Set
`cert-alert.webhooks.secret-key` to a base64 AES key (`openssl rand -base64 32`) and both are stored
AES-GCM encrypted. Without one they are stored as they are, and a warning is logged at startup.

- Helm: `webhooks.secretKey`, or `webhooks.existingSecret` / `webhooks.existingSecretKey`.
  Release package: `CERT_ALERT_WEBHOOKS_SECRET_KEY` in `.env`.
- **New installations get a key (from 0.0.3).** The release package's `install.sh`
  writes a random key into a new `.env`. The Helm chart generates one into its own Secret on a new
  install (`webhooks.generateSecretKey`, default `true`) and keeps it across upgrades by `lookup`.
  It cannot do so under `helm template` or Argo CD, which render without cluster access: give the
  key yourself there. An upgraded installation without a key is unchanged: it keeps storing
  secrets unencrypted, with the warning, until you set one.
- **Back the key up** with `.env` or your values. The database backups do not contain it, and
  without it the stored secrets and URLs cannot be read.
- Secrets and URLs saved before the key was set are encrypted at the next start (once, under the job
  lock, safe with several replicas).
- **Changing the key** makes the stored secrets unreadable: press **New secret** and save the URL
  again on each webhook afterwards. From 0.0.9 the Webhooks list says so on each webhook it affects
  (*Cannot be decrypted with the current key: enter the URL again*), and such a webhook can still
  be renamed, disabled, given a new secret or deleted; press **Enter the URL again** and **New
  secret** on each (or `PUT` it with its `url`, and `POST .../secret`). Before 0.0.9 one such
  webhook broke the list for everybody and every way of fixing it failed. The audit trail records
  such a URL as *(cannot be decrypted with the current key)*.
- **Give every replica the same key.** A replica started without it leaves deliveries to encrypted
  webhooks to a replica that has it, and logs a warning each pass naming those webhooks.

## Settings

| Property (`cert-alert.webhooks.`) | Env var | Default | Description |
|---|---|---|---|
| `enabled` | `CERT_ALERT_WEBHOOKS_ENABLED` | `true` | `false` queues and posts nothing |
| `allowed-hosts` | `CERT_ALERT_WEBHOOKS_ALLOWED_HOSTS` | empty | Hosts a webhook may go to: names, `*.suffix` or CIDR ranges. Empty: any host the address rules allow. From 0.0.3, a host listed here may be on a private network |
| `block-private-networks` | `CERT_ALERT_WEBHOOKS_BLOCK_PRIVATE_NETWORKS` | unset from 0.0.3; `false` before | Unset: private addresses refused for webhooks saved from now on, existing ones keep theirs. `true`: refused for all. `false`: allowed for all. See [Private networks](#private-networks) |
| `secret-key` | `CERT_ALERT_WEBHOOKS_SECRET_KEY` | none (generated on new installs from 0.0.3) | Base64 AES key that encrypts signing secrets and URLs in the database |
| `proxy.host`, `proxy.port` (from 0.0.3) | `CERT_ALERT_WEBHOOKS_PROXY_HOST`, `_PORT` | none (direct) | An HTTP forward proxy webhooks go through with `CONNECT`. See [Through an egress proxy](#through-an-egress-proxy) |
| `proxy.username`, `proxy.password-file`, `proxy.password` (from 0.0.3) | `CERT_ALERT_WEBHOOKS_PROXY_USERNAME`, `_PASSWORD_FILE`, `_PASSWORD` | none | HTTP Basic credentials for the proxy: a user with a password file or a password, never both |
| `connect-timeout`, `read-timeout` | | `5s`, `10s` | Per try |
| `delivery-timeout` | | `30s` | All of one delivery; the connection is closed at it |
| `poll-interval` | | `30s` | How often the sender looks for due deliveries |
| `run-budget`, `endpoint-tries-per-run`, `endpoint-budget` | | `40s`, `10`, `20s` | Limits of one pass |
| `retry-initial`, `retry-max`, `give-up-after` | | `1m`, `1h`, `1d` | Backoff and when to give up |
| `keep` | | `14d` | How long delivered and failed rows are kept |

The Helm chart sets the first four from `webhooks.enabled`, `webhooks.allowedHosts`,
`webhooks.blockPrivateNetworks` and `webhooks.secretKey`. From 0.0.3,
`webhooks.blockPrivateNetworks` defaults to `""` (unset), and `webhooks.generateSecretKey`
(`true`) generates a key on a new install when neither `secretKey` nor `existingSecret` is given.
A release whose own values set `false` keeps it; one that relied on the chart's old default
(`false`) moves to unset.
From 0.0.3, `webhooks.proxy.host`, `.port`, `.username`, `.password`,
`.existingSecret` and `.existingSecretKey` set the proxy settings; `webhooks.proxy` is empty, so an
upgrade keeps connecting directly.

## Audit

Recorded in the [audit trail](../audit-logging.md): `webhook.created`, `webhook.changed`,
`webhook.deleted`, `webhook.secret-rotated`, and `webhook.secrets-encrypted` when stored secrets are
encrypted at a start after the key was set. URLs appear in the trail as scheme and host only.

!!! info "Not built yet"
    A ServiceNow or Jira connector that opens one ticket per certificate. A webhook to a ticketing
    system's inbound REST endpoint, de-duplicating on the certificate's fingerprint, covers most of
    it today.
