# Read-only assessment

This page describes the assessment as it is in 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the
latest release published), which brought it, and in 0.12.0 (commit `aab2c74`, not yet tagged or
published at the time of writing, 26 December 2026). It is part of Core
([Licensing](licensing.md)).

An assessment reads the systems that say who your people are and an inventory of accounts, and
reports what does not fit: accounts nobody accounts for, privilege without an approval, accounts
still enabled for people who left. **It writes nothing**: not to a target, a source, a registry,
the engine's own data or a ticket system. Each finding names an action for a person to look at and
carry out in the usual way.

There are three ways to run one, and a [demonstration](#the-demonstration) with made-up people.

| | Runs | For |
|---|---|---|
| [`syncd assess`](#with-syncd-assess) | In the command itself. No engine and no console needed | A first look, or a host apart from production |
| [On a running engine](#on-a-running-engine) | In the engine, which keeps the runs and their findings | Runs to repeat and compare |
| [In the console](#in-the-console) | In the engine, set up step by step without writing YAML | Designers, and anyone who reads the results |

## What it finds

| Rule | Raised for |
|---|---|
| `account_without_source` | A person's account whose person no source has, or that names nobody. Service accounts are set aside |
| `unexplained_privilege` | A privileged account that the inventory does not mark as approved |
| `terminated_enabled` | An enabled account of a person who left |
| `missing_identifier` | A source record without the key that ties it to a person |
| `duplicate_candidate` | Different people with the same name, compared loosely. Advice only, never a reason to merge them |
| `department_conflict` | A person whose sources disagree on the department |
| `stale_department` | A person whose department was last confirmed longer ago than `stale_after_days` |

A finding carries its evidence, the people and accounts it is about, why it was raised and what to
do. The same data gives the same findings, with the same keys, run after run.

**What it could not judge is said, too.** Each rule reports its coverage as `complete`, `partial`
or `unknown`, with how many subjects it could not judge. A source that was not read in full, or
something the inventory does not say, never reads as "nothing found". Service accounts and the
exceptions you list are counted apart.

## What it reads

Only **CSV files** and **LDAP or Active Directory** directories, read in full (`mode: scrape`). A
configuration whose view or inventory uses anything else is refused before anything is read: a
database or a stream, a CSV file with a `done_file` (reading deletes it), or a source that asks a
[registry](master-user-record.md).

What it reads goes into a scratch store that is deleted when the run ends. An assessment on an
engine never opens the engine's live data. Every run also reports, for each kind of effect on
another system, how many were attempted: all are zero, as a run has nothing that could write.

## The `assessment` section

```yaml
assessment:
  view: people               # the view whose entities are the people
  person:
    key: personId            # ties a record to a person
    name: name               # for duplicates
    status: status           # compared with `terminated`
    department: department
    observed_at: observedAt  # when the department was last confirmed
  terminated: [terminated]   # status values that mean the person left
  stale_after_days: 30
  inventory:                 # the accounts
    connector: directory
    object: account
    account: source.uid
    person: 'has(source.employeeNumber) ? source.employeeNumber : ""'
    service: source.employeeType == "service"
    enabled: '!source.disabled'
    privileged: source.memberOf.exists(g, g.startsWith("cn=admins,"))
    approved: has(source.privilegeTicket)
  exceptions:
    - { account: break-glass, reason: "emergency account, held in the vault" }
  hash_key: evidence
  retention_days: 30
```

- **The view** is an ordinary [view](configuration.md): its sources and join rules say which records
  are one person.
- **The inventory's entries** are expressions over the account's record, `source`
  ([Computed attributes and rules](rules.md)). `privileged` and `approved` may be left out:
  privilege is then *unknown* for every account, not absent.
- **Keys are compared as the view's joins compare them**, so an account that names `p01` belongs to
  the person who joined as `P01` unless every join on that attribute is exact. A key that two
  people hold is not guessed at.
- **`exceptions`** match account names in any case for a directory, and exactly for a CSV file.

| Key | Default | What |
|---|---|---|
| `terminated` | | Status values that mean the person left, in any case |
| `stale_after_days` | 30 | 1 to 36,500 |
| `hash_key` | none | A key under `hash_keys`, needed when the person key or a record's anchor is sensitive |
| `retention_days` | 30 | How long an engine keeps a run's findings, 1 to 36,500 |
| `max_records` | 2,000,000 | The most a run reads, sources and inventory together. Past it the run is partial |
| `max_minutes` | 240 | How long a run reads. Past it the run is partial |

**Sensitive attributes** (`attributes.sensitive`) are never shown as they are. A person key or an
anchor among them is shown as `#` and 32 hexadecimal digits: a hash with your `hash_key`, the same
in every run, so that findings can be compared. Without `hash_key` such a run is refused before it
reads. Other sensitive values read `(masked)`.

## With `syncd assess`

```bash
syncd assess assessment.yaml                                     # a text report
syncd assess assessment.yaml --format json > assessment.json
syncd assess assessment.yaml --people P01,P02 --as-of 2027-01-15T12:00:00Z
```

| Option | What |
|---|---|
| `--format text\|json` | Text by default |
| `--as-of TIME` | When the rules judge (RFC 3339), now by default. Fixed, two runs over the same data give the same findings |
| `--people KEY,...` | Only these people, their records and the accounts linked to them |
| `--scratch-dir DIR` | Where the scratch store goes. The system's temporary directory by default (`SYNCD_DRY_RUN_DIR`) |
| `--min-free-mb N` | What to leave free on that disk, 1,024 MiB by default (`SYNCD_DRY_RUN_MIN_FREE_MB`) |

It exits 0 only when every input was read in full and every rule could judge everything. Ctrl-C
stops it at its next step.

## On a running engine

With the `assessment` section in the engine's configuration:

```bash
sudo syncd assessment start --wait                   # exits 0 only when complete
sudo syncd assessment list
sudo syncd assessment show asm_0123456789abcdef
sudo syncd assessment findings asm_0123456789abcdef --rule terminated_enabled --format json
sudo syncd assessment cancel asm_0123456789abcdef
sudo syncd assessment expire asm_0123456789abcdef    # deletes its findings now
```

Starting, cancelling and expiring need the `operate` tier of
[control API access](operator-guide.md#control-api-access), and reading needs `read`. The engine
runs one at a time, and none during a simulation or a dry run: a new run waits as `queued`.

| State | Means |
|---|---|
| `queued`, `running` | Waiting for the engine, or under way |
| `canceling`, `canceled` | Asked to stop, then stopped. What it had read is thrown away |
| `complete` | Everything was read and judged |
| `partial` | It has findings, and something was not read or could not be judged; `reason` says what. Not a clean bill of health |
| `failed` | It could not run, or a reload or a stop of the engine interrupted it. It has no findings: start it again |
| `expired` | Its findings are deleted. The record that it ran is kept |

A start carries a request id (`--request-id`; the command prints the one it makes): sent again with
the same id, the same start gives the same run. `--replaces` links a new run to one that failed or
was cancelled.

**Results expire** `retention_days` after the run ends: the findings are deleted, and the record
one period later. Copy out what you want to keep.

## In the console

Open the engine, then **Assessments**. The page lists the engine's runs; a run shows its totals,
its coverage and its findings, the most severe first, each with its evidence.

### Set up an assessment

**Set up an assessment** walks a designer through one without YAML: the sample data or your own
files and directories, each checked for being readable from the engine; the fields; who is in
scope and when to judge, with a preview of a few people; and a review of exactly what will be
read. The draft is saved, and only the account that saved it sees it. Nothing in the setup can
apply or publish a configuration.

An engine runs such drafts only when its own configuration allows it, on its host:

```yaml
api:
  assessment_drafts: true      # false by default; restart the engine
```

Without it a draft can be saved, but not started, and the setup says so on its first page. The
engine does not need an `assessment` section of its own for drafts.

!!! warning "What a draft can read"
    A draft is a designer's configuration, so what it reads is the designer's choice. An engine that
    takes drafts reads **any data file its account can read** when a draft or a connector check
    names it. Turn this on only on an engine whose account reads nothing its designers should not
    see. From 0.12.0 the engine's own files, `/etc`, `/run`, `/proc`, `/sys` and `/dev` are refused,
    unless the engine's own configuration reads the file. An engine that takes no drafts is
    stricter: see [`api.probe_paths`](configuration.md#probe-paths).

The engine sets the limits of a draft's run:

- **Passwords** are named (an environment variable or a file on the engine's host), never written
  in the draft, and are used only for a connection the engine's own configuration has with them:
  the same server and TLS settings.
- **What the engine treats as sensitive** stays so, whatever the draft lists.
- `hash_key` must be one of the engine's, and the shorter of the two retention periods counts.

### Reports

| Download | What |
|---|---|
| Summary (PDF, CSV) | The PDF is one page: the totals, each rule with its count, first action and who usually takes it, and what the run could not look at |
| Findings (PDF, CSV) | Each finding with its evidence. The PDF holds the 500 most severe, the CSV up to 100,000 |

**Downloads are masked** unless you ask otherwise. People, accounts and records are numbered
("account 3"), and no key, name or value is in the file. Masked is not anonymous: someone who knows
who was in scope can work out some of the numbers, so handle the file as your organisation's own.
A **detailed** file has the values. Only a signed-in account with a reveal role
(`CONSOLE_REVEAL_ROLES`, `admin` by default) can download one, never an API token. The pages of the
console show the values to anyone who may view the engine, as the explorer does.

### Who may do what

| Action | In the console | API token |
|---|---|---|
| Read runs, findings and masked reports | Whoever can view the engine | `engines:read` |
| Start the engine's own assessment, cancel or expire any run | Operators of the engine | `runs:run` |
| Save a draft | Designers of the engine | |
| Start a draft | Designers who are operators too | |

Starts, cancels, expiries, each page of findings read and each download are in the audit trail
(`engine.assessment.start`, `.cancel`, `.expire`, `.findings`, and `data.exported`). The routes are
in the [API reference](api-reference.md).

## The demonstration

One command shows all of this with made-up people, on one Linux host and without installing
anything:

```bash
tar -xzf syncd-0.11.0-linux-x86_64.tar.gz
./syncd-0.11.0-linux-x86_64/share/demo/demo.sh up
```

It starts a throwaway PostgreSQL, an engine that reads two synthetic HR feeds, and the console,
runs an assessment, and prints where the reports are and where to sign in. On a host with the
release installed the script is `/opt/syncd/current/share/demo/demo.sh`.

| Command | What it does |
|---|---|
| `demo.sh up` | Starts it. The console is at `http://127.0.0.1:8095`, user `admin`, with the password in `admin-password` in the demo's folder |
| `demo.sh status` | What still runs |
| `demo.sh examples` | Two configurations: two HR feeds joined, and a CSV file written to a throwaway OpenLDAP |
| `demo.sh down` | Stops what it started and deletes its folder, reports included. Copy them out first |
| `demo.sh offline` | The same without a network, to show that none is needed. Needs root, and leaves the reports in `./syncd-demo-offline-reports` |

- **It needs** x86_64 or aarch64 Linux with glibc 2.34 or newer, PostgreSQL's server programs, 13
  or newer (`apt install postgresql`, `dnf install postgresql-server`; `PG_BIN` names another
  folder), `curl` and `python3`. The LDAP example also needs `slapd` and `ldap-utils`.
- **It takes** a few seconds to start, about 250 MB of memory and 130 MB of disk.
- **Everything is in one folder**, `/tmp/syncd-demo-<your user id>`, or `SYNCD_DEMO_DIR`. The ports
  are 8095, 7470 and, for the LDAP example, 3960 (`DEMO_CONSOLE_PORT`, `DEMO_ENGINE_PORT`,
  `DEMO_LDAP_PORT`), all on 127.0.0.1. From another machine, use an SSH tunnel.
- **To try the guided setup** in it, type the sample folder the demo printed.

!!! warning "Run it under your own account, on a host you do not share"
    The demo's engine answers every account of the host without a certificate: any of them could
    have it read a file your account can read. For that reason it refuses to start as root, unless
    `SYNCD_DEMO_AS_ROOT=1` is set. Never use its settings for a real installation.

The walk through the console was tested with Chromium only.

## Limits

- At most four runs are queued or running at once, and a start names at most 10,000 people. The
  engine keeps the 200 newest runs.
- What a run read is held in memory while it judges. A debug build of `syncd assess` used about
  640 MB for 200,000 people with three records each; a release build was not measured. Bound it
  with `max_records`.
- Two downloads run at once; a third is refused with 503. One that stalls for a minute or takes over
  15 minutes ends incomplete.
- Entries of a directory without a value for the anchor attribute are skipped, and the run is then
  partial, saying how many.
- **To turn it off**, remove the `assessment` section, and `api.assessment_drafts` on the host. The
  runs already made stay until they expire.
