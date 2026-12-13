# Directory Services Portal

The **Directory Services Portal** (DSP) is a web front end for LDAP directories, including
directories that use custom (non-standard) schemas. Browsers cannot speak LDAP, so a Spring Boot
API sits between the React web client and the directory server. The API connects with a pooled
service account and enforces the portal's own permissions.

Administrators design **forms** for any object class and publish them as **directory definitions**.
Each definition is scoped to a namespace (base DN, scope and filter) and is either read/write or a
read-only "white pages" listing. Administrators then grant **view** or **view and edit** access
to users and directory groups. Every user gets a **My profile** page that shows where they
appear across the directories and lets them edit fields marked as self-service. **Metrics** turn any directory
into statistics and charts. **Data analysis** compares directories with each other and checks
their data for correct and unique values.

## Key features

| Area | What it does |
|---|---|
| Schema | Pull the schema from the server's `subschemaSubentry`, import OpenLDAP `.schema` / `cn=config` LDIF / raw descriptions, customise or add elements, and export the custom schema |
| Forms | Custom create/read/update/delete (CRUD) screens for any object class: text, text area or drop-down fields, single- or multi-valued, with validation (required, format, regex pattern, max length) and self-service flags |
| Directory definitions | A form bound to a base DN, scope (one level / subtree) and optional filter. Read/write or read-only white pages |
| Permissions | View or view-and-edit grants per definition, for users or LDAP groups. A definition can also be readable by every signed-in user |
| End users | Search, sort, page, view, create, edit (including rename) and delete entries. **My profile** lists the user's own entries. From v0.0.14 the list sorts and pages every match of a search (by the directory where it can), and a save over someone else's newer change is refused rather than overwriting it |
| Group access | Users look groups up and ask to join; the groups' owners approve and manage members without edit access to the directory. From v0.0.11 also: open groups joined without approval, requests that expire, memberships with an end date that the portal removes when it has passed, owners managing owners, adding members from a pasted list, and a member export. From v0.0.12 owners of an organizational unit create and delete its groups; from v0.0.13 a governance console can decide the requests ([governed mode](configuration.md#governed-mode)). Licensed by `directory-editor` or `self-service-profile` ([Admin guide](admin-guide.md#group-access)) |
| Entry expiry (v0.0.13) | Entries that end on a date, such as contractors and guests: their sponsors are mailed daily before the end and extend the entries still needed ([Configuration](configuration.md#entry-expiry)) |
| Metrics | Out-of-the-box overviews for every directory, shared dashboards, and an explorer for building ad-hoc charts. Every chart has a table view and CSV download. Pages keep their results until the user refreshes them (v0.0.11) |
| Data analysis | Saved comparisons (2–6 sources) and quality checks (1–6 sources), run as background tasks, with paged findings and CSV export |
| Background tasks | Long metrics and all analyses run on the server, with progress, cancellation and notifications |
| Audit log | Every change and sign-in, with before/after values, in the hash-chained `ens-audit/1` format, with delivery to Splunk or syslog (see [Audit logging](../audit-logging.md)) |
| Sign-in | LDAP bind with username and password, X.509 client certificates (smart cards such as CAC/PIV) with OCSP/CRL revocation checking, and single sign-on by OpenID Connect or SAML 2.0 ([Single sign-on](single-sign-on.md)). Optional DoD notice-and-consent banner, session timeouts and limits |
| Integration API | A versioned REST API (`/api/v1`) with an OpenAPI document, for scoped, expiring API tokens that never exceed their creator ([API reference](api-reference.md)) |
| Webhooks | HMAC-signed HTTPS events for entry changes, group membership changes, form submissions and (v0.0.13) entries ending soon, with an SSRF guard and a delivery log ([Webhooks](webhooks.md)) |
| Import and export | CSV and LDIF export of entries and group members, CSV and LDIF import with a dry run, bulk membership changes ([Import and export](import-export.md)) |
| Page banners | Optional fixed top/bottom banner, for example a classification marking |

## Architecture at a glance

```mermaid
flowchart LR
    B[Browser] -- "HTTPS / HTTP<br/>one origin" --> W["web<br/>nginx + React build<br/>:8080 (:8443 mTLS)"]
    W -- "/api/* proxied<br/>X-Forwarded-*, X-SSL-Client-Cert,<br/>X-DSP-Proxy-Secret" --> A["api<br/>Spring Boot 4 / Java 21<br/>:3001"]
    A -- "LDAP / LDAPS / StartTLS<br/>pooled service account" --> L[(LDAP server)]
    A -- "read/write" --> D[("DATA_DIR<br/>portal-config.json<br/>audit/*.jsonl<br/>analysis-results/")]
```

- The **web** tier serves the static React build and forwards `/api` to the API. The browser
  therefore sees a single origin, so the `SameSite=Strict` session cookie and the CSRF header
  work without any CORS configuration.
- The **API** serves only `/api/**`. It authenticates users by LDAP bind (or certificate). By default
  it keeps sessions in memory and stores the portal's own configuration in a JSON file; with a shared
  PostgreSQL database (`DSP_DATABASE_URL`), sessions, configuration and the audit store are kept
  there instead, and several API instances can run.
- The **LDAP server** holds all directory data. The portal stores only its configuration,
  audit log and saved analysis results.

See [Architecture](architecture.md) for components, request flow and data storage in detail.

## Tech stack

| Layer | Technology |
|---|---|
| API | Java 21, Spring Boot 4.1 (Web MVC, Security, Validation, Actuator), Micrometer with Prometheus, UnboundID LDAP SDK 7.0. Cryptography comes from the JDK's own providers |
| Web client | React 19, React Router 7, TanStack Query 5, Vite 8, TypeScript 7, lucide-react icons, hand-written SVG charts |
| Shared code | `shared/` TypeScript workspace: types, DN utilities, validation and schema helpers used by the client |
| Container images | Red Hat UBI 9: `openjdk-21-runtime` (API, uid 185) and `nginx-126` (web, uid 1001) |
| Demo directory | Embedded UnboundID in-memory LDAP server, or a demo OpenLDAP (`slapd`) container |
| Tests | JUnit + MockMvc against the embedded LDAP server (Bouncy Castle for test certificates and a test OCSP/CRL server), and Vitest + Testing Library for the client. See [what is tested](install.md#directory-servers-what-is-tested) |

## Documentation map

| Page | For | Contents |
|---|---|---|
| [Installation](install.md) | Operators | Prerequisites, the Docker and native packages (including HTTPS and the demo directory), the Helm chart, verification |
| [Configuration](configuration.md) | Operators | Every environment variable and property, grouped by area, with examples |
| [Operator guide](operator-guide.md) | Operators | Start/stop, health, logs, backups, scheduled jobs, monitoring, upgrades, troubleshooting runbook (including LDAPS certificate errors) |
| [Sizing, availability and recovery](availability-and-sizing.md) | Operators | Sizing, what high availability is possible, disaster recovery, rolling back an upgrade |
| [Administrator guide](admin-guide.md) | Portal administrators | Schema, forms, directory definitions, permissions, group access, dashboards, data analysis, audit log |
| [User guide](user-guide.md) | Everyone | Signing in, browsing directories, entry CRUD, My profile, group access, metrics, background tasks, import and export |
| [Single sign-on](single-sign-on.md) | Operators | OIDC and SAML setup, Entra ID, Okta and AD FS, administrators from provider groups |
| [Import and export](import-export.md) | Everyone | CSV and LDIF export and import, bulk membership, limits |
| [Webhooks](webhooks.md) | Integrators | Events, signatures, delivery, where webhooks may go |
| [Accessibility](accessibility.md) | Buyers / accessibility reviewers | What is checked, and the conformance documents' status |
| [Architecture](architecture.md) | Engineers | Components, request flow, persistence, background jobs, code layout |
| [Security](security.md) | Security reviewers | Authentication, sessions, CSRF, X.509, LDAP injection defences, supply chain, audit |
| [FIPS 140-3 and DISA STIG](fips-and-stig.md) | Security reviewers | What the portal relies on for FIPS, and the settings a STIG deployment needs |
| [API reference](api-reference.md) | Integrators | The integration API (`/api/v1`, tokens, scopes, OpenAPI) and every portal endpoint under `/api` |

!!! tip "Try it with the demo directory"
    Unpack the Docker package and run `./install.sh --demo --bind 127.0.0.1 --start`. Then open
    <http://localhost:8080>, sign in as `admin` / `password` and install your evaluation license.
    See [Installation → Trying it out: the demo](install.md#trying-it-out-the-demo).
